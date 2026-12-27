#!/usr/bin/env python3
"""sound.py OUT.wav [parts]: voices, music and noises of the whole film in one stereo mix that follows the shots by itself. parts: also writes voices, music and effects as files of their own.

Voices stay in the middle. A room answers with a short echo, a thought with a long one, the narrator stands close and dry, outside there is no room at all: FILM/sounds/rooms.json {"thought": ["A4"], "dry": ["105"], "door": ["B2"]}, lines, or every line of a shot.
Noises: effects.json (mix.py); what happens in the picture is brought up until one hears it, rooms and wind stay down (heard.py). Music: FILM/sounds/music/cues.json [{"file": "waltz.wav", "cut": "103", "at": 0.0, "gain": -6}], stereo or mono, 48000 a second.
Music goes 8 dB down shortly before somebody speaks and comes back slowly, noises 3 dB. At the end -16 LUFS and no peak above -2.0 dBFS (packing it for a film adds up to .4 dB; the line of the main plugin wants -1 in the finished file).
Nobody has listened: say so when you hand over, and name the places you trust least."""
import sys, os, json, wave, subprocess, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
import cut as M, track as TR
R = 48000; S, N = TR.S, TR.N; LEN = int(N / 24 * R); MUS = M.FILM + '/sounds/music'
ROOM = dict(room=(.42, -21), thought=(1.7, -12), dry=(0, 0), door=(.7, -17))                                   # seconds until it has died away, level in dB
PLACES = M.FILM + '/sounds/rooms.json'; PLACES = json.load(open(PLACES, encoding='utf-8')) if os.path.exists(PLACES) else {}
WHERE = lambda id, cut: 'dry' if TR.speaker(id) == 'narrator' else next((k for k, v in PLACES.items() if id in v or cut in v), 'room')


def hall(sec, seed=3):
    n = int(sec * 1.25 * R); t = np.arange(n) / R; r = np.random.RandomState(seed); a = r.randn(n, 2) * np.exp(-6.9 * t / sec)[:, None]; a[:int(.011 * R)] = 0; a = sosfilt(butter(2, [180, 4200], 'band', fs=R, output='sos'), a, 0); return (a / np.sqrt((a ** 2).sum(0))).astype(np.float32)


def voices():
    dry, wet = np.zeros((LEN, 2), np.float32), {k: np.zeros(LEN, np.float32) for k in ROOM}; talk = np.zeros(int(N / 24 * 100) + 2)
    for k, (t, cut) in TR.T.items():
        q, a = TR.read(k); a = np.interp(np.arange(0, len(a), q / R), np.arange(len(a)), a).astype(np.float32) if q != R else a; i = int(t * R); a = a[max(0, -i):]; i = max(0, i); a = a[:LEN - i]; dry[i:i + len(a)] += a[:, None]; wet[WHERE(k, cut)][i:i + len(a)] += a
        W = TR.L[k]['words']; talk[max(0, int((t + W[0][1]) * 100)):int((t + W[-1][2]) * 100) + 1] = 1 if W else 0
    for k, (sec, db) in ROOM.items():
        if sec and abs(wet[k]).max() > 0: h = hall(sec); dry += np.stack([fftconvolve(wet[k], h[:, c])[:LEN] for c in (0, 1)], 1).astype(np.float32) * 10 ** (db / 20)
    return dry, talk


def duck(talk, deep, before=.10, back=.30):
    n = int(before * 100); t = np.maximum.reduce([np.r_[talk[i:], np.zeros(i)] for i in range(n + 1)]); g = np.zeros(len(t)); x = 0.0
    for i, q in enumerate(t): x += (q - x) * (1 - np.exp(-1 / (100 * (.03 if q > x else back)))); g[i] = x
    return 10 ** (-deep * np.interp(np.arange(LEN) / R, np.arange(len(g)) / 100, g).astype(np.float32) / 20)[:, None]


def music():
    y = np.zeros((LEN, 2), np.float32); cues = MUS + '/cues.json'
    for c in json.load(open(cues, encoding='utf-8')) if os.path.exists(cues) else ():
        with wave.open(f"{MUS}/{c['file']}") as w: n = w.getnchannels(); a = np.frombuffer(w.readframes(w.getnframes()), {2: np.int16, 4: np.int32}[w.getsampwidth()]).reshape(-1, n).astype(np.float32) / (32768 if w.getsampwidth() == 2 else 2 ** 31); assert w.getframerate() == R, c['file']
        a = a if n == 2 else np.repeat(a, 2, 1); i = int((S[c['cut']] / 24 + c.get('at', 0)) * R); a = a[:LEN - i] * 10 ** (c.get('gain', 0) / 20); y[i:i + len(a)] += a
    return y


def lufs(a):
    p = subprocess.run([M.FFMPEG, '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(R), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=a.astype('<f4').tobytes(), capture_output=True).stderr.decode(); return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', p)[-1]) if abs(a).max(initial=0) > 1e-6 else -99.


def up(y, to): q = lufs(y); return y * 10 ** ((to - q) / 20) if q > -90 else y


def hold(y, top=10 ** (-2.0 / 20)):
    """A limiter that looks 5 ms ahead."""
    b = R // 400; p = np.abs(y).max(1); n = -(-len(p) // b); e = np.pad(p, (0, n * b - len(p))).reshape(n, b).max(1); g = np.minimum(1, top / np.maximum(e, 1e-9)); g = np.minimum.reduce([np.r_[g[i:], np.ones(i)] for i in range(3)]); x = 1.0
    for i, q in enumerate(g): x = q if q < x else x + (q - x) * .06; g[i] = x
    return y * np.interp(np.arange(len(y)), np.arange(n) * b, g).astype(np.float32)[:, None]


def save(a, f):
    with wave.open(f, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(R); w.writeframes(np.round(np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(print(__doc__) or 2)
    import heard; v, talk = heard.voices(); m = music() * duck(talk, 8.0); e = heard.noises(v, talk); y = hold(up(v + m + e, -16)); save(y, sys.argv[1])
    if 'parts' in sys.argv: [save(a, sys.argv[1][:-4] + f'_{n}.wav') for n, a in (('voices', v), ('music', m), ('effects', e))]
    print(f'{sys.argv[1]}  {LEN / R:.1f} s, {lufs(y):.1f} LUFS, peak {np.abs(y).max():.2f}; voices {lufs(v):.1f}, music {lufs(m):.1f}, noises {lufs(e):.1f}')
    ev = [(k, t, t + TR.L[k]['words'][-1][2]) for k, (t, c) in TR.T.items() if TR.L[k]['words']]; rms = lambda a, x, z: 20 * np.log10(np.sqrt((a[int(x * R):int(z * R)] ** 2).mean()) + 1e-9); low = sorted((round(float(rms(v, x, z) - rms(m + e, x, z)), 1), k) for k, x, z in ev if x >= 0); print('voice above everything else, the five closest (dB):', low[:5])
