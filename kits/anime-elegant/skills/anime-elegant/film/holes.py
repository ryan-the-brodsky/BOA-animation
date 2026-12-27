#!/usr/bin/env python3
"""holes.py: does the room show through somebody? A shoulder that does not meet its sleeve leaves an eye of light in the coat, and a lifted chin with no neck under it a wedge of wall. (Five poses of one dance had such holes, after every other question had passed them. In another film a cape floated above its skirt, with the wall between them: every bone was right.)

  holes.py ID ... | all     what it says about these shots
  check(id)                 the gate's question `holes`: from REFUSE points on it refuses, a smaller place is a hint and wants an answer
  holes.py proof            planted holes, and gaps that are right

  a hole     a piece of a figure's drawing that is empty, shut in on all sides, larger than SMALL points of the finished picture, and nobody stands before it. Most of them are right: an arm on a hip, the air between two legs, a ribbon beside a neck. What tells them apart is the body under the drawing:
             named is only a hole that lies where a posed body has flesh (arms, shoulders, neck, trunk, all a little slimmer than they are painted) or inside the face of a portrait. What is framed by hair is a gap, for hair hangs free
  two pieces a gap right through the trunk, with something painted above it and below it. It is open at both sides, so it is no hole: a cape, and a skirt that begins below it
  a lock     hair that lies ON a hat or a bonnet: an island of hair above the face, with cloth all round it. A loose lock that is drawn last lies on whatever she wears that day

Of a drawing without a posed body nobody knows where its flesh is, and its holes are not asked about: `traced` asks why there is no body. coverage.py paints the moments of a shot in names anyway, and this looks at the same pictures.
Meant so? FILM/meant.json: {"holes 104": "a glass: one sees through it"}, for the whole shot, or for one person {"holes 104 lady": "her feather stands free of her turban"}."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
import labels as L
REFUSE = 400                                                      # points of a picture 1920 wide: from here on it is a fault. All shots of three films were asked: the fault that everybody saw had 936, a slit in a ribbon 784, one behind an ear 648; the largest place that was no fault had 296
RULER = 2                                                         # goes up whenever this file sees or refuses more than before: gate.py then asks every shot again that a duller one has passed. 2: it refuses, and knows two pieces and a lock on a hat
SMALL, LARGE = 40, 9000                                           # a smaller hole nobody sees in a moving picture, a larger one is the space between two things and no slip of a line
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


def parted(w, before, F, k=2.):
    """Is somebody in two pieces? From the shoulders down to a little below the hips, row by row: does one see the room across the middle of the trunk, and is something painted above it and below it? F: flesh()
    -> [(points, middle, who and part, sure?)]. Not sure: the trunk leaves the picture before anything is painted again. That is a cape without a dress, or somebody behind a table that is painted into the wall"""
    out = []; h, b = w.shape
    for who, part, P, _ in F:
        if part != 'trunk': continue
        L, R = np.asarray(P[:3], float), np.asarray(P[:2:-1], float); axis = (L[2] + R[2] - L[0] - R[0]) / 2; n = int(1.3 * np.hypot(*axis))
        if n < 24: continue
        s = np.linspace(0, 1.3, n); side = lambda Q: np.stack([np.interp(s, (0, .55, 1), Q[:, i]) for i in (0, 1)], 1) + np.maximum(0, s - 1)[:, None] * axis; l, r = side(L), side(R)      # both sides of the trunk; at 1 are the hips
        x, y = np.round(l[:, None] + (r - l)[:, None] * np.linspace(.2, .8, 25)[None, :, None]).astype(int).transpose(2, 0, 1); on = (x >= 0) & (y >= 0) & (x < b) & (y < h); full = np.zeros(on.shape, bool); full[on] = (w[y[on], x[on]] > 0) | before[y[on], x[on]]
        gap, cloth, out_ = ((q.mean(1) >= .5) for q in (on & ~full, full, ~on)); e = np.flatnonzero(np.diff(np.r_[0, gap, 0]))
        for a, z in zip(e[::2], e[1::2]):
            if s[a] >= 1 or not cloth[:a].any() or not (cloth[z:].any() or z < n and s[z] < 1 and out_[z]): continue
            m = solid(w.shape, [(who, part, [*l[a:z], *r[a:z][::-1]], 0)]) > 0; m &= (w == 0) & ~before; q = int(m.sum() * k * k)
            if q >= SMALL: out.append((q, tuple(np.argwhere(m).mean(0)[::-1]), (who, part), bool(cloth[z:].any())))
    return out


def on_hat(w, before, k=2., face=0):
    """Hair that lies on a hat or a bonnet -> [(points, middle)]: an island of hair above the face with cloth all round it. The mass of the hair itself, a braid, whatever hangs beside the cheek, and the thin line of hair between a ribbon and a frill are none.
    face: how large the face is, in points of the map, if somebody knows it: a cap may hide nearly all of her hair, and then a small lock is no longer small beside it"""
    skin, hair = w == L.N['skin'], w == L.N['hair']; out = []
    if skin.sum() < 150 or not hair.any(): return out
    top, low = np.percentile(np.nonzero(skin)[0], (4, 96)); n, lab, st, _ = cv2.connectedComponentsWithStats(hair.astype(np.uint8), connectivity=8); big = max(range(1, n), key=lambda i: st[i][4])
    for i in range(1, n):
        x, y, c, d, a = (int(v) for v in st[i]); q = lab == i
        if i == big or a * k * k < 2 * SMALL or a > .1 * max(st[big][4], face) or y + d / 2 > top + .12 * (low - top) or before[q].mean() >= .5 or cv2.distanceTransform(q.astype(np.uint8), cv2.DIST_L2, 3).max() < 2.5: continue
        v = w[(cv2.dilate(q.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~q]; v = v[(v != L.N['line']) & (v < len(L.KIND))]
        if len(v) and np.isin(v, [L.N[m] for m in ('cloth', 'neckwear', 'metal')]).mean() >= .72: out.append((int(a * k * k), (x + c / 2, y + d / 2)))
    return out


def see(cam, t, best):
    """Every figure of picture t, for coverage.py. best: {'ruler': RULER, 'asked': so many, 'at': {who, part and drawing: [points, in words, sure?]}}"""
    import coverage as V, cut as M; K, own, D = cam.names(t); k = 1920 / cam.w
    for i, Q, src, A, got, _, w in D:
        if Q['kind'] != 'figure' or w is None or (w > 0).sum() < 400: continue
        name = V.source(Q)[0]; over = own > i; F = flesh(cam, Q, src, A, t, got); p = V.portrait(cam, Q, src, A, t) if not F else None
        def put(who, part, a, at, say, sure=True):
            if (key := f'{who}|{part}|{name}') not in best['at'] or a > best['at'][key][0]: best['at'][key] = [a, dict(who=who, what=f'{say}: {a} points at {int(at[0] * k)}, {int(at[1] * k)} in the drawing {name}', real='', picture=t + 1, pictures=cam.T.n), sure]
        skin = w == L.N['skin']; round_ = lambda mid, r: cv2.circle(np.zeros(w.shape, np.uint8), tuple(int(v) for v in mid), int(r), 1, -1) > 0; heads = [(who, (chin + crown) / 2, V.far(chin, crown)) for who, part, (chin, crown), _ in V.bodies_on(cam, Q, src, A, t, got) if part == 'face']
        for who, mid, r in heads or [(Q['who'] if isinstance(Q['who'], str) else name, None, 0)]:                       # of several people everybody is asked for himself
            for a, at in on_hat(np.where(round_(mid, 1.3 * r), w, 0) if len(heads) > 1 else w, over, k, int((skin & (round_(mid, .6 * r) if r else p[0] if p else False)).sum())): put(who, 'hat', a, at, 'a lock of hair lies on the hat')
        if not F and p is None: continue
        best['asked'] += 1; two = parted(w, over, F, k); [put(*q, a, at, 'in two pieces, and the room shows between them' if sure else 'the clothes end above the edge of the picture, and below them one sees the room', sure) for a, at, q, sure in two]
        for a, at, q in judge(w, over, solid(w.shape, F) if F else p[0].astype(np.uint8), [f[:2] for f in F] or [(Q['who'], 'face')], k): q in [z[2] for z in two] or put(*q, a, at, f'the room shows through ({q[1]})')


def check(id, T=None, used=None, path=None, eyes=None):
    import coverage; f = f'{FILM}/out/gate/parts/{id}-coverage.json'; read = lambda: (json.load(open(f)) if os.path.exists(f) else {}).get('holes') or {}
    if read().get('ruler', 1) < RULER: coverage.check(id)          # nobody has asked this yet, or a duller ruler has
    B = read(); F, H = ([d for a, d, sure in B.get('at', {}).values() if (sure and a >= REFUSE) == no] for no in (True, False)); B or F.append(dict(who='this shot', what='nobody could look for holes', real='', picture=1, pictures=1))
    return {'pass': (not F) if F or H or B['asked'] else None, 'limit': REFUSE, 'asked': B.get('asked', 0), 'found': F, 'near': H}


def proof():
    """Drawn here for the purpose: what is wrong is named, and what only looks like it is not"""
    ok = True; N = L.N; a = np.zeros((200, 200), np.uint8); none = np.zeros(a.shape, bool); a[40:160, 40:160] = N['cloth']; b = a.copy(); b[90:102, 90:102] = 0; hair = b.copy(); hair[60:130, 60:98] = np.where(b[60:130, 60:98] > 0, N['hair'], 0); F, arm = [('somebody', 'trunk', [(140, 60), (130, 104), (134, 140), (66, 140), (70, 104), (60, 60)], 0)], [('somebody', 'arm', [(50, 50), (50, 150)], 6)]
    two = a.copy(); two[96:112] = 0; legs = a.copy(); legs[142:158, 80:120] = 0; bust = a.copy(); bust[96:] = 0
    face, low, crown = ((c, r, a_, z) for c, r, a_, z in (((100, 120), (46, 56), 0, 360), ((100, 78), (62, 44), 0, 360), ((100, 52), (70, 34), 180, 360))); hat = np.zeros((200, 200), np.uint8); [cv2.ellipse(hat, *q[:2], 0, *q[2:], N[m], -1) for q, m in ((face, 'skin'), (low, 'hair'), (crown, 'cloth'))]; lock, lip, thin = hat.copy(), hat.copy(), hat.copy(); lock[30:44, 84:112] = N['hair']; cap = np.where((lock == N['hair']) & (np.arange(200)[:, None] > 60) & (np.arange(200)[None] < 142), N['cloth'], lock).astype(np.uint8); lip[150:156, 80:96] = N['hair']; thin[40:43, 70:120] = N['hair']
    J = lambda w, F=F, over=none: len(judge(w, over, solid(w.shape, F), [f[:2] for f in F])); P = lambda w, over=none, h=200: [q[3] for q in parted(w[:h], over[:h], F)]
    for name, got, want in (('a hole in the trunk', J(b), 1), ('no hole', J(a), 0), ('the hole, and somebody stands before it', J(b, over=~none), 0), ('the hole, framed by hair', J(hair), 0), ('the hole beside the body: air', J(b, arm), 0),
                            ('a cape, and a skirt that begins below it', P(two), [True]), ('the same, and a table stands before it', P(two, ~none), []), ('one piece', P(a), []), ('the air between two legs', P(legs), []), ('a bust', P(bust), []), ('a cape, and nothing down to the edge of the picture: a hint', P(two, h=110), [False]),
                            ('a lock on a hat', len(on_hat(lock, none)), 1), ('a lock on a cap that hides her hair', len(on_hat(cap, none, face=8000)), 1), ('the hat alone', len(on_hat(hat, none)), 0), ('a moustache', len(on_hat(lip, none)), 0), ('a thin line of hair under the ribbon', len(on_hat(thin, none)), 0)): ok &= got == want; print(('  ' if got == want else '  WRONG ') + f'{name}: {got}')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A[0] == 'proof': sys.exit(proof())
    import coverage, cut as M; M.load(); n = [0, 0]
    for i in M.ORDER if A == ['all'] else A: coverage.check(i); q = check(i); n[0] += len(q['found']); n[1] += len(q['near']); print(i, f"{q['asked']} drawings asked", *[f"\n     {h}{w['who']}: {w['what']} (picture {w['picture']})" for h, W in (('', q['found']), ('(hint) ', q['near'])) for w in W])
    print(n[0], 'faults,', n[1], 'hints'); sys.exit(bool(n[0]))
