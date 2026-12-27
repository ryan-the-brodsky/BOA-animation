#!/usr/bin/env python3
"""speaks.py: does one see the mouth of whoever speaks move? (An outside viewer about a line in one film: "his mouth remains completely frozen as a thin closed line on every single frame". The table had given the drawing its mouth, the drawing had taken it, and nothing of it could be seen.)

  speaks.py ID ... | all      every line whose speaker stands in the picture, and how many points of the picture change between the shut and the widest mouth
  check(id, T, ...)           the gate's question `speaks`

Asked of the finished table: the picture is drawn twice at the same moment, once with the shut mouth of this line and once with its widest; nothing else differs. And no open mouth stands while the voice goes on. Somebody whose face one sees and whose mouth follows no line that they say is refused, too: mouth=C.lips('A1'), or lady_mouth=C.lips('A1') in a posed shot.
A line that nobody in the picture says is only a hint: one may hear a voice before one sees whose it is. Whose letter is "narrator" in style.json, "voices", has no mouth.
Turned away or out of focus on purpose? FILM/meant.json: {"speaks 104 lady": "why"}."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
LEAST, SIZE = 50, .5                                              # points of a picture 960 wide that must change, and the size at which it is drawn. Of 36 lines in one film the four mouths that this viewer had called frozen changed 8, 19, 25 and 44 points; the next one, with 60, and all others had not disturbed him
WIDE = dict(shut=0, thin=0, smile=.2, small=1, half=1.5, pout=1.5, round=2, open=3, laugh=3.2, wide=3.5)
wide = lambda w: WIDE.get(w, 1.2) if isinstance(w, str) else 0
OPEN, LONGEST = ('small', 'half', 'pout', 'round', 'open', 'wide'), 14      # so many pictures one of these mouths may stand while the voice goes on: the longest vowel of the sheets. In three films 28 lines had one that stood for 13 to 26, and a viewer called them frozen. A laugh may stand
RULER = 2                                                         # goes up whenever this file refuses more than before (gate.py). 2: an open mouth that stands


def faces(id):
    """Whose face does one see in this shot? What coverage.py has just found"""
    import coverage; P, N = (coverage.noted(id, k, 1) or () for k in ('pieces', 'near')); return {who for who, part, *_ in P if part == 'face'} | {q['who'] for q in N if q.get('part') == 'face'}


def moves(T, C, line, a, z):
    """(points that change, picture) between the shut and the widest mouth of this line; None if nobody's mouth follows it"""
    D = [(L, k) for L in T.layers if L['kind'] == 'figure' for k, v in L['state'].items() if any(l == line for l, _ in getattr(v, 'lines', None) or ())]; best = (0, max(0, a))
    for L, k in D:
        v = L['state'][k]; W = {t: v(t) for t in range(max(a, L['start']), min(z, L['end'], T.n))}
        if len(set(W.values())) < 2: continue
        t = max(W, key=lambda t: wide(W[t])); P = []
        for w in (min(set(W.values()), key=wide), W[t]): L['state'] = {**L['state'], k: w}; C.last = None; P.append(np.asarray(C.shot(t, grain=False))[:, :, :3].astype(np.int16).copy())
        L['state'] = {**L['state'], k: v}; best = max(best, (int((np.abs(P[0] - P[1]).max(2) > 22).sum()), t))
    return best if D else None


def stands(T, line, a, z):
    """(pictures, the first of them, which mouth): how long one and the same open mouth stands while this line is spoken"""
    best = 0, a, ''
    for L, k in [(L, k) for L in T.layers if L['kind'] == 'figure' for k, v in L['state'].items() if any(l == line for l, _ in getattr(v, 'lines', None) or ())]:
        run, was = 0, None
        for t in range(max(a, L['start']), min(z, L['end'], T.n)):
            now = T.state(L, t)[0].get(k); run = run + 1 if now == was else 1; was = now
            if now in OPEN and run > best[0]: best = run, t - run + 1, now
    return best


def check(id, T=None, used=None, path=None, eyes=None):
    import cut as M; T = T or M.table(id); C = M.Camera(T, SIZE); F, H, of = [], [], set(); voices, same = M.STYLE.get('voices', {}), M.STYLE.get('same', {}); said = []
    for line, _ in M.CUTS[id]['lines']:                           # first whatever has to be drawn; whose face one sees, coverage.py says, and it may still be looking
        L = M.LINES[line]; who = voices.get(L['who'], L['who']); a = T.at(line); z = a + int(L['words'][-1][2] * M.FPS) + 1 if L['words'] else T.n
        if who != 'narrator': said.append((who, f'"{L["text"][:40]}"', a, z, moves(T, C, line, a, z), stands(T, line, max(0, a), z)))
    there = faces(id) if said else set(); there |= {same.get(w, w) for w in there}
    for who, say, a, z, q, (long, since, shape) in said:
        d = dict(who=who, real='', picture=max(0, a) + 1, pictures=z - a)
        if q is None: (F if who in there else H).append(dict(d, what=f'{say} is spoken, one sees this face, and no mouth follows the line (C.lips)' if who in there else f'{say} is spoken, and nobody in the picture says it. Is the speaker elsewhere, or seen from behind?')); of |= {who} & there; continue
        of.add(who); q[0] < LEAST and F.append(dict(d, what=f'{say} is spoken, and one sees no mouth move: {q[0]} points change between shut and open, at least {LEAST}', picture=q[1] + 1))
        long > LONGEST and F.append(dict(d, what=f'{say} is spoken on, and one open mouth ({shape}) stands for {long} pictures, at most {LONGEST}', picture=since + 1))
    return {'pass': (not F) if of else None, 'limit': LEAST, 'asked': len(of), 'of': sorted(of), 'found': F, 'near': H}


if __name__ == '__main__':
    import cut as M; M.load(); bad = 0
    if len(sys.argv) < 2: sys.exit(print(__doc__) or 2)
    for i in M.ORDER if sys.argv[1:] == ['all'] else sys.argv[1:]:
        q = check(i); bad += q['pass'] is False; print(i, {None: 'nothing to ask', True: 'passes', False: 'REFUSED'}[q['pass']], *q['of'], *[f"\n     {w['who']}: {w['what']} (picture {w['picture']})" for w in q['found'] + q['near']])
    sys.exit(bool(bad))
