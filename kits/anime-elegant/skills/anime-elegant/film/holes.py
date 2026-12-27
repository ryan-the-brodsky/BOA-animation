#!/usr/bin/env python3
"""holes.py: does the room show through somebody? A shoulder that does not meet its sleeve leaves an eye of light in the coat, and a lifted chin with no neck under it a wedge of wall. (Five poses of one dance had such holes, after every other question had passed them.)

  holes.py ID ... | all     what it says about these shots
  check(id)                 the gate's question `holes`. It refuses nothing: every place that it names is a hint and wants an answer
  holes.py proof            planted holes, and gaps that are right

A hole is a piece of a figure's drawing that is empty, shut in on all sides, larger than SMALL points of the finished picture, and nobody stands before it. Most of them are right: an arm on a hip, the air between two legs, a ribbon beside a neck.
What tells them apart is the body under the drawing. Named is only a hole that lies where a posed body has flesh (arms, shoulders, neck, trunk, all a little slimmer than they are painted) or inside the face of a portrait. What is framed by hair is a gap, for hair hangs free.
Of a drawing without a posed body nobody knows where its flesh is, and its holes are not asked about: `traced` asks why there is no body. coverage.py paints the moments of a shot in names anyway, and this looks at the same pictures."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
import labels as L
SMALL, LARGE = 40, 9000                                           # points of a picture 1920 wide: a smaller hole nobody sees in a moving picture, a larger one is the space between two things and no slip of a line
INSIDE, HAIR = .5, .25                                            # so much of a hole has to lie in the flesh; from this share of hair in its frame on it is a gap in the hair


def flesh(cam, Q, src, A, t, got):
    """[(who, part, points in the small picture, half width)] of the posed bodies of a layer. How thick somebody is, his own upper arm says: the arm of a child is none of an adult. The forearm goes only to where the wrist begins: between a hand on a hip and the dress there is air"""
    import coverage as V; out = []; to = V.onto(cam, Q, src, A, t)
    for b, m in got:
        f = V.through(A, m) if m is not None else lambda p, b=b: to((1920 - p[0] if b.mirror else p[0]) - 960, p[1] - 540); at = lambda p, f=f: np.asarray(f(p), float)
        try: J, J3, who = b.J, b.J3, b.who; S = {s: [at(J[f'{s} {n}']) for n in ('shoulder', 'elbow', 'wrist')] for s in ('left', 'right')}
        except (AttributeError, KeyError): continue
        k = V.far(at((0, 0)), at((100, 0))) / 100; metre = lambda n: k * float(b.metre(J3[n])); arm = float(np.mean([math.dist(J3[f'{s} shoulder'], J3[f'{s} elbow']) for s in S]))
        for s, (sh, el, wr) in S.items(): out += [(who, f'{s} upper arm', [tuple(sh), tuple(el)], .125 * arm * metre(f'{s} elbow')), (who, f'{s} forearm', [tuple(el), tuple(el * .16 + wr * .84)], .095 * arm * metre(f'{s} wrist'))]
        a, z = S['left'][0], S['right'][0]; mid = (a + z) / 2; out += [(who, 'shoulders', [tuple(mid + (a - mid) * .94), tuple(mid + (z - mid) * .94)], .16 * arm * metre('neck')), (who, 'neck', [tuple(at(J['spine top'])), tuple(at(b.foot))], .15 * arm * metre('neck'))]
        if 'left hip' in J and 'right hip' in J: p, q = at(J['left hip']), at(J['right hip']); w = (p + q) / 2 * .55 + mid * .45; out.append((who, 'trunk', [tuple(v) for v in (mid + (a - mid) * .86, w + (a - mid) * .56, p, q, w + (z - mid) * .56, mid + (z - mid) * .86)], 0))
    return out


def solid(shape, F):
    """The flesh as one map: 0 nothing, n the n-th piece"""
    m = np.zeros(shape, np.uint8); cut = lambda p: tuple(int(np.clip(round(float(v)), -4000, 4000)) for v in p)
    for n, (_, _, P, r) in enumerate(F, 1): cv2.line(m, cut(P[0]), cut(P[1]), n, max(1, int(round(2 * r)))) if len(P) == 2 else cv2.fillPoly(m, [np.array([cut(p) for p in P], np.int32)], n)
    return m


def judge(w, before, S, names, k=2.):
    """w: a figure in names (labels.KIND), 0 where nothing is drawn; before: where somebody stands in front of it; S: its flesh, solid(); k: so many points of the picture are one of this map -> [(points, middle, who and part whose flesh it is)]"""
    n, lab, st, _ = cv2.connectedComponentsWithStats((w == 0).astype(np.uint8), connectivity=4); h, b = w.shape; out = []
    for i in range(1, n):
        x, y, c, d, a = (int(v) for v in st[i])
        if not SMALL <= a * k * k <= LARGE or x < 1 or y < 1 or x + c >= b or y + d >= h: continue      # one that touches the edge of the picture is not shut in
        q = lab == i
        if before[q].mean() >= .5: continue
        v = w[(cv2.dilate(q.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~q]; v = v[(v != L.N['nothing']) & (v != L.N['line']) & (v < len(L.KIND))]
        if len(v) and (v == L.N['hair']).mean() >= HAIR: continue
        m = np.bincount(S[q], minlength=len(names) + 1)[1:]
        if len(m) and m.sum() >= INSIDE * q.sum(): out.append((int(a * k * k), (x + c / 2, y + d / 2), names[int(m.argmax())]))
    return out


def see(cam, t, best):
    """Every figure of picture t, for coverage.py. best: {'asked': so many, 'at': {(who, part, drawing): [points, the hint]}}"""
    import coverage as V, cut as M; K, own, D = cam.names(t); k = 1920 / cam.w
    for i, Q, src, A, got, _, w in D:
        if Q['kind'] != 'figure' or w is None or (w > 0).sum() < 400: continue
        name = V.source(Q)[0]; F = flesh(cam, Q, src, A, t, got); p = V.portrait(cam, Q, src, A, t) if not F else None
        if not F and p is None: continue
        best['asked'] += 1; S = solid(w.shape, F) if F else p[0].astype(np.uint8)
        for a, (x, y), (who, part) in judge(w, own > i, S, [f[:2] for f in F] or [(Q['who'], 'face')], k):
            if (key := f'{who}|{part}|{name}') not in best['at'] or a > best['at'][key][0]: best['at'][key] = [a, dict(who=who, what=f'the room shows through ({part}): a hole of {a} points at {int(x * k)}, {int(y * k)} in the drawing {name}', real='nobody has a hole', picture=t + 1, pictures=cam.T.n)]


def check(id, T=None, used=None, path=None, eyes=None):
    import coverage; f = f'{FILM}/out/gate/parts/{id}-coverage.json'; seen = lambda: (json.load(open(f)) if os.path.exists(f) else {}).get('holes')
    if seen() is None: coverage.check(id)                          # an answer from before this question
    B = seen(); H = [d for _, d in B['at'].values()] if B else [dict(who='?', what='nobody could look for holes in this shot', real='', picture=1, pictures=1)]
    return {'pass': True if H or B and B['asked'] else None, 'limit': SMALL, 'asked': B['asked'] if B else 0, 'found': [], 'near': H}


def proof():
    ok = True; a = np.zeros((200, 200), np.uint8); a[40:160, 40:160] = L.N['cloth']; b = a.copy(); b[90:102, 90:102] = 0; hair = b.copy(); hair[60:130, 60:98] = np.where(b[60:130, 60:98] > 0, L.N['hair'], 0); hip = b.copy(); F = [('somebody', 'trunk', [(60, 60), (140, 60), (140, 140), (60, 140)], 0)]; S = solid(a.shape, F); none = np.zeros(a.shape, bool); beside = solid(a.shape, [('somebody', 'arm', [(50, 50), (50, 150)], 6)])
    for name, w, before, s, want in (('a hole in the trunk', b, none, S, 1), ('no hole', a, none, S, 0), ('the hole, and somebody stands before it', b, ~none, S, 0), ('the hole, framed by hair', hair, none, S, 0), ('the hole beside the body: air', hip, none, beside, 0)):
        got = len(judge(w, before, s, [('somebody', 'trunk')])); ok &= got == want; print(('  ' if got == want else '  WRONG ') + f'{name}: {got}')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A[0] == 'proof': sys.exit(proof())
    import cut as M; M.load(); n = 0
    for i in M.ORDER if A == ['all'] else A: q = check(i); n += len(q['near']); print(i, f"{q['asked']} drawings asked", *[f"\n     {w['who']}: {w['what']} (picture {w['picture']})" for w in q['near']])
    print(n, 'places to look at')
