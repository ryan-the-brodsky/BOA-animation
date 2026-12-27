#!/usr/bin/env python3
"""track.py: the voices of the film at their places.   track.py [all]     lines without a place, and gaps between two lines that are too short or too long (all: every gap)

A line that nobody has recorded yet (it stands in script.md and not in lines.json) is mumbled, word by word on the times that its mouth follows: the voice of the main plugin that has no words. So a film has a sound from the first minute.
Who speaks: style.json "voices": {"A": "lady", "B": "gentleman", "N": "narrator"}, the letter of a line and the name in cast/."""
import sys, os, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np, cut as M
M.load(); S, N = M.starts(); L = M.LINES; T = {l: (S[c['id']] / 24 + s, c['id']) for c in M.CUTS.values() for l, s in c['lines']}; RATE = 48000


def speaker(id): k = L[id]['who']; return M.STYLE.get('voices', {}).get(k, k)


def read(id):
    """(samples a second, the sound of this line)"""
    if L[id].get('guess'):
        from people import PEOPLE
        Z = where.sounds(); pitch = {'f': 205., 'm': 118.}.get(PEOPLE.get(speaker(id), {}).get('sex'), 150.); out = np.zeros(int((L[id]['seconds'] + .2) * RATE), np.float32)
        for w, a, b in L[id]['words']: v = Z.mumble(w, pitch, len(Z.mumble(w, pitch)) / RATE / max(.08, b - a)) * .5; i = int(a * RATE); v = v[:len(out) - i]; out[i:i + len(v)] += v
        return RATE, out
    with wave.open(f'{M.VOICE}/{id}.wav') as f: r, c, w = f.getframerate(), f.getnchannels(), f.getsampwidth(); a = np.frombuffer(f.readframes(f.getnframes()), {2: np.int16, 4: np.int32}[w]).reshape(-1, c).mean(1) / float(2 ** (8 * w - 1))
    return r, a.astype(np.float32)


if __name__ == '__main__':
    print('lines without a place:', [k for k in L if k not in T] or 'none'); print('nobody has recorded:', [k for k in T if L[k].get('guess')] or 'none'); O = sorted(T, key=lambda k: T[k][0]); real = lambda k: (T[k][0] + L[k]['words'][0][1], T[k][0] + L[k]['words'][-1][2]) if L[k]['words'] else (T[k][0], T[k][0] + L[k]['seconds'])
    for a, b in zip(O, O[1:]):
        g = real(b)[0] - real(a)[1]
        if g < .12 or g > 2.2 or 'all' in sys.argv: print(f'{a:4}-> {b:4} gap {g:5.2f} s  (shot {T[b][1]})')
