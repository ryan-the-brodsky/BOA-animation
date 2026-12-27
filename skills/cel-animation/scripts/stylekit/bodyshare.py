#!/usr/bin/env python3
"""bodyshare.py: for how much of the time does a body move? The first number to know about a style of animation: it separates limited animation from full animation more clearly than drawings a second do.

  bodyshare.py MOVIE [FIRST LAST] [--json OUT.json] [-v]       share of the time in which a body moves, drawings of a body a second, length of a movement; -v: shot by shot

Read with it in December 2026, all with the same ruler:
                                                        a body moves   only a face   only the camera   nothing   drawings of a body a second   one movement, then rest
  television anime, ordinary talk (44 shots, 161 s)         31 %           27 %             7 %          35 %              3.8                  4 drawings in 12 pictures, then 13
  four American cartoons, 1941 and 1942, talk (33, 165 s)   84 %           11 %             1 %           3 %             11.0                  22 drawings in 42 pictures, then 10
  our own anime, animated by the rules for western films    67 %           15 %             9 %          10 %              7.5                  10 drawings in 23 pictures, then 10
The last line is why this program exists: the drawings were anime, the time was not, and nobody could say what was wrong until it was counted.
The second line was wrong at first. Three minutes cut out of the middle of a cartoon hold its titles, planets, water and machines, and said 54 and 76 %. Compare the same KIND of scenes, and look at a contact sheet of a sample before you believe its numbers.

How: motion.py finds the camera and everything that was drawn anew. A new drawing counts as BODY when the changed spots are spread over more than 16 % of the picture height and cover more than .6 % of the picture; smaller = a face.
Drawings of a body at most 8 pictures apart are one movement; it lasts until 3 pictures after its last drawing. What it cannot tell apart: a body and a large effect (rays, petals, flames); in old prints a face and the grain, so there only the first number is safe. Movies count as 24 pictures a second.
Measure ordinary scenes. Clips that admirers have collected are the liveliest seconds of a series, and rules made from them are wrong for the other twenty minutes."""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import numpy as np
import motion as M
WIDE, COVER, FIRST, ALL, GAP, STAY = .16, .006, .0004, .45, 8, 3


def kinds(R, p, q):
    """For every picture of a shot: 0 nothing new, 1 something small (a face), 2 a body, 3 nearly everything."""
    k = [0]
    for i in range(p + 1, q + 1):
        v = R['new'][i]
        if v < FIRST: k.append(0); continue
        ys = np.nonzero((R['cell'][i] > 20).any(1))[0]; h = (ys[-1] - ys[0] + 1) / 36 if len(ys) else 0; k.append(3 if v > ALL else 2 if v > COVER and h > WIDE else 1)
    return np.array(k)


def moves(at, n):
    """[(first picture, length, drawings)] of the movements made of the drawings `at`, and which pictures they fill."""
    mv, on = [], np.zeros(n, bool)
    for i in at:
        if mv and i - mv[-1][-1] <= GAP: mv[-1].append(int(i))
        else: mv.append([int(i)])
    for m in mv: on[m[0]:min(n, m[-1] + STAY)] = True
    return [(m[0], m[-1] - m[0] + STAY, len(m)) for m in mv], on


def shot(R, p, q):
    k = kinds(R, p, q); n = len(k); cam = M.moving_camera(R, p, q); b = np.nonzero(k >= 2)[0]; mv, on = moves(b, n); small = np.zeros(n, bool)
    for i in np.nonzero(k == 1)[0]: small[i:i + STAY] = True
    return dict(n=n, body=float(on.mean()), face=float((~on & small).mean()), camera=float((~on & ~small & cam).mean()), nothing=float((~on & ~small & ~cam).mean()), drawings=len(b), a_second=24 * len(b) / n, moves=mv, rests=[b_[0] - a_[0] - a_[1] for a_, b_ in zip(mv, mv[1:])])


def piece(path):
    """One shot that lies in a file of its own."""
    R = M.scan(path, 0, 10 ** 9); return shot(R, 0, len(R['nr']) - 1)


def total(L):
    n = sum(s['n'] for s in L); w = lambda k: sum(s[k] * s['n'] for s in L) / max(1, n); mv = [m for s in L for m in s['moves']]
    return dict(shots=len(L), seconds=round(n / 24, 1), body=round(w('body'), 3), face=round(w('face'), 3), camera=round(w('camera'), 3), nothing=round(w('nothing'), 3), a_second=round(24 * sum(s['drawings'] for s in L) / max(1, n), 2), a_move=float(np.median([m[1] for m in mv])) if mv else 0., in_drawings=float(np.median([m[2] for m in mv])) if mv else 0., rest=float(np.median([r for s in L for r in s['rests']] or [0])))


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: print(__doc__); sys.exit()
    out = A[A.index('--json') + 1] if '--json' in A else None; loud = '-v' in A; A = [a for i, a in enumerate(A) if a not in ('-v', '--json') and (i == 0 or A[i - 1] != '--json')]; a, b = (int(A[1]), int(A[2])) if len(A) > 2 else (0, 10 ** 9)
    R = M.scan(A[0], a, b); L = [dict(shot(R, p, q), at=int(R['nr'][p])) for p, q in M.shots(R) if q - p > 12]; T = total(L)
    if loud: [print(f"{s['at']:6} {s['n']:4} pictures | body {100 * s['body']:3.0f} % | face {100 * s['face']:3.0f} | camera {100 * s['camera']:3.0f} | nothing {100 * s['nothing']:3.0f} | {s['a_second']:4.1f} a second") for s in L]
    print(' | '.join(f'{k} {v}' for k, v in T.items())); out and json.dump(dict(total=T, shots=L), open(out, 'w'))
