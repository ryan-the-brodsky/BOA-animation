#!/usr/bin/env python3
"""mix.py: all noises at their places, one stereo track without voices and music.   mix.py OUT.wav

FILM/sounds/effects/effects.json, a list. A row is a recording that lies beside it, a noise of the main plugin's sound kit, or the tone of a place:
  {"file": "river.wav", "cut": "102", "at": 0.4, "gain": -8, "pan": 0.3, "why": "the river in the morning"}
  {"noise": "cup", "how": "saucer", "cut": "102", "at": 1.25, "why": "he sets it down"}          the moment of contact lies on that second; the words: scripts/night/soundkit.py list
  {"room": "fireside", "cut": "101", "until": "106", "why": "a quiet room"}                       from the start of the one to the end of the other shot; the names: soundkit.py list room
at: seconds after the start of the shot `cut`; gain in dB; pan -1 to 1; fade_in, fade_out in seconds, inside the sound; length: seconds (left out: the whole sound).
"kind" says what it is for the ear, and the mix brings it to its place under the voices by itself (heard.py): "act", something that happens in the picture, a step, a glass (left out: this); "main", the one thing that this shot is about, hooves, a crash; "far", what lies behind the picture, a dog, a street, the wind. A room and whatever has "until" is far.
With "until": a bed, looped; its place in the loop follows the clock of the film, so two neighbouring pieces of the same bed join without a jump."""
import sys, os, json, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np, cut as M
M.load(); S, N = M.starts(); R = 48000; FILES = {}; HERE = M.FILM + '/sounds/effects'


def read(e, number=0):
    """(the sound, two columns; the second in it that lies on its place)"""
    k = json.dumps([e.get(x) for x in ('file', 'noise', 'how', 'room')]); Z = where.sounds()
    if k not in FILES:
        if e.get('room'): L = Z.rooms.room(e['room']); n = max(map(len, L)) if L else R; FILES[k] = sum(np.take(v, np.arange(n), 0, mode='wrap') for v in L) if L else np.zeros((n, 2), np.float32), 0.
        elif e.get('noise'): FILES[k] = Z.soundkit.make(e['noise'], e.get('how', ''), number)
        else: a = Z.own(HERE + '/..', 'effects/' + e['file']); FILES[k] = (a, 0.) if a is not None else sys.exit(f"CANNOT RUN: there is no sounds/effects/{e['file']}")
    return FILES[k]


def each():
    """Every noise by itself, as it is written down -> (its row, the sample of the film on which it begins, its sound)"""
    f = HERE + '/effects.json'; total = int(N / M.FPS * R)
    for number, e in enumerate(json.load(open(f, encoding='utf-8')) if os.path.exists(f) else ()):
        a, moment = read(e, number); t = S[e['cut']] / M.FPS + e.get('at', 0); i = int(round((t - moment) * R)); sec = e.get('length')
        if 'until' in e: sec = sec if sec is not None else (S[e['until']] + M.CUTS[e['until']]['n']) / M.FPS - t; a = a[(i + np.arange(int(round(sec * R)))) % len(a)]
        elif sec is not None: a = a[:int(round(sec * R))]
        a = a * 10 ** (e.get('gain', 0) / 20); n = len(a); k, q = min(n, int(e.get('fade_in', 0) * R)), min(n, int(e.get('fade_out', 0) * R))
        if k: a[:k] *= np.linspace(0, 1, k, dtype=np.float32)[:, None]
        if q: a[n - q:] *= np.linspace(1, 0, q, dtype=np.float32)[:, None]
        p = e.get('pan', 0); a = a * np.array([min(1.0, 1 - p), min(1.0, 1 + p)], np.float32); yield e, max(0, i), a[max(0, -i):][:max(0, total - max(0, i))]


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(print(__doc__) or 2)
    import heard, sound; out = sound.hold(heard.noises(*heard.voices()), 10 ** (-1.2 / 20)); sound.save(out, sys.argv[1]); print(sys.argv[1], f'{len(out) / R:.1f} s, peak {20 * np.log10(np.abs(out).max() + 1e-9):.1f} dBFS')
