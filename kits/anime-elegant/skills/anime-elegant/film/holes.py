#!/usr/bin/env python3
"""holes.py: does the room show through somebody? A shoulder that does not meet its sleeve leaves an eye of light in the coat, and a lifted chin with no neck under it a wedge of wall. (Five poses of one dance had such holes, after every other question had passed them. In another film a cape floated above its skirt, with the wall between them: every bone was right.)

  holes.py ID ... | all     what it says about these shots
  check(id)                 the gate's question `holes`: from REFUSE points on it refuses, a smaller place is a hint and wants an answer
  holes.py proof            planted holes, and gaps that are right

  a hole     a piece of a figure's drawing that is empty, shut in on all sides, larger than SMALL points of the finished picture, and nobody stands before it. Most of them are right: an arm on a hip, the air between two legs, a ribbon beside a neck. What tells them apart is the body under the drawing:
             named is only a hole that lies where a posed body has flesh (arms, shoulders, neck, trunk, all a little slimmer than they are painted) or inside the face of a portrait. What is framed by hair is a gap, for hair hangs free
  two pieces a gap right through the trunk or the neck of a posed body, with something painted above it and below it: a cape, and a skirt that begins below it; a head that floats above its collar. It is open at both sides, so it is no hole. However small somebody stands, it is a fault
  a head by itself      the same without a posed body, out of the drawing alone: a piece with hair or eyes and no cloth, and under it, not joined to it, a body. In the crowds of one film some twenty heads floated like that, and only a person had seen it. A head that touches its neighbour is no piece by itself: that one only the posed body knows
  bare skin  that goes down from the neck over the breast towards the hips: a gown without its front, seen from the side, had passed twenty questions. A deep neckline ends at a quarter of the way from the shoulders to the hips. Arms, hands and heads before the breast do not count
  a lock     hair that lies ON a hat or a bonnet: an island of hair above the face, with cloth all round it. A loose lock that is drawn last lies on whatever she wears that day

Of a drawing without a posed body nobody knows where its flesh is, and its holes are not asked about: `traced` asks why there is no body. coverage.py paints the moments of a shot in names anyway, and this looks at the same pictures.
Meant so? FILM/meant.json: {"holes 104": "the wall shows through a carafe"}, for the whole shot, or for one person {"holes 104 lady": "the feather on her hat stands free"}."""
import json, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
import labels as L
REFUSE = 400                                                      # points of a picture 1920 wide: from here on it is a fault. All shots of three films were asked: the fault that everybody saw had 936, a slit in a ribbon 784, one behind an ear 648; the largest place that was no fault had 296
RULER = 3                                                         # goes up whenever this file sees or refuses more than before: gate.py then asks every shot again that a duller one has passed. 3: bare skin where a dress should be. 2: it refuses, and knows two pieces, heads by themselves and a lock on a hat
LOW, BARE = .22, .34                                              # how far down bare skin may go, as a share of the way from the shoulders to the hips: from LOW on a hint, from BARE on a fault. Gowns that an artist had drawn too low reached .29, repaired .13 to .17; the lady of this kit has at most .14 from six sides, and .74 and more without the front of her gown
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
    """Is somebody in two pieces? Along the trunk, from the shoulders to a little below the hips, and along the neck, from inside the collar up into the head, row by row: does one see the room right across, and is something painted on both sides of this gap? F: flesh()
    -> [(points, middle, who and part, sure?)]. However small somebody stands, two rows are a fault. Not sure: the trunk leaves the picture before anything is painted again. That is a cape without a dress, or somebody behind a table that is painted into the wall"""
    out = []; h, b = w.shape
    for who, part, P, r in F:
        P = np.asarray(P, float)
        if part == 'trunk': down = .3 * (P[2] + P[3] - P[0] - P[5]) / 2; L, R, at, edge, least, few = [*P[:3], P[2] + down], [*P[:2:-1], P[3] + down], (0, .55, 1, 1.3), .2, .5, 24      # at 0 the shoulders, at 1 the hips. The middle of its width is asked, for an arm may hang before the rest
        elif part == 'neck': d = P[1] - P[0]; q = .9 * r * np.array([-d[1], d[0]]) / max(1e-6, float(np.hypot(*d))); L, R, at, edge, least, few = [P[0] - .35 * d + q, P[1] + .25 * d + q], [P[0] - .35 * d - q, P[1] + .25 * d - q], (0, 1), 0., .78, 5
        else: continue
        L, R = np.array(L), np.array(R); n = int(np.hypot(*np.diff((L + R) / 2, axis=0).T).sum())
        if n < few: continue
        s = np.linspace(0, at[-1], n); l, r_ = (np.stack([np.interp(s, at, Q[:, i]) for i in (0, 1)], 1) for Q in (L, R)); x, y = np.round(l[:, None] + (r_ - l)[:, None] * np.linspace(edge, 1 - edge, 25)[None, :, None]).astype(int).transpose(2, 0, 1); on = (x >= 0) & (y >= 0) & (x < b) & (y < h); full = np.zeros(on.shape, bool); full[on] = (w[y[on], x[on]] > 0) | before[y[on], x[on]]
        gap, cloth, off = (on & ~full).mean(1) >= least, full.mean(1) >= .5, (~on).mean(1) >= .5; e = np.flatnonzero(np.diff(np.r_[0, gap, 0]))
        for a, z in zip(e[::2], e[1::2]):
            if z - a < max(2, .1 * n if part == 'neck' else 0) or s[a] >= 1 or not cloth[:a].any() or not (cloth[z:].any() or part == 'trunk' and z < n and s[z] < 1 and off[z]): continue
            m = solid(w.shape, [(who, part, [*l[a:z], *r_[a:z][::-1]], 0)]) > 0; m &= (w == 0) & ~before; m.any() and out.append((int(m.sum() * k * k), tuple(np.argwhere(m).mean(0)[::-1]), (who, part), bool(cloth[z:].any())))
    return out


def palms(cam, Q, src, A, t, got):
    """Where the hands of the posed bodies are: [(who, points in the small picture)]"""
    import coverage as V; out = []; to = V.onto(cam, Q, src, A, t)
    for b, m in got:
        f = V.through(A, m) if m is not None else lambda p, b=b: to((1920 - p[0] if b.mirror else p[0]) - 960, p[1] - 540)
        for side in ('left', 'right'):
            P = [np.asarray(f(q), float) for n, q in getattr(b, 'J', {}).items() if n.startswith(side + ' ') and n.split()[1] in ('wrist', 'hand', 'index', 'middle', 'ring', 'little', 'pinky', 'thumb')]
            if len(P) > 2: out.append((b.who, np.array(P)))
    return out


def bare(w, before, F, hands=()):
    """How far down does the bare skin of neck and breast go? -> [(who, share of the way from the shoulders (0) to the hips (1), its lowest place)]. F: flesh(); hands: palms()"""
    out = []; cut = lambda p: tuple(int(np.clip(round(float(v)), -4000, 4000)) for v in p); arr = lambda p: np.array(p, float); trunks = {who: arr(P) for who, part, P, _ in F if part == 'trunk'}; other = np.zeros(w.shape, np.uint8)
    middle = lambda P: ((P[0] + P[5]) / 2, (P[2] + P[3]) / 2)       # between the shoulders, between the hips
    for who, part, P, r in F:                                      # what may lie before a breast without being one: arms, wrists, heads
        if part.endswith('arm'):
            a, z = arr(P[0]), arr(P[1]); cv2.line(other, cut(a + (z - a) * (.18 if part.endswith('upper arm') else 0)), cut(z), 1, max(2, int(round(2.7 * r))))
            if part.endswith('forearm'): cv2.circle(other, cut(z + (z - a) * .30), max(3, int(round(4.6 * r))), 1, -1)
        elif part == 'neck' and who in trunks:
            a, z = arr(P[0]), arr(P[1]); long, size = float(np.hypot(*(z - a))), float(np.hypot(*np.subtract(*middle(trunks[who]))))
            if long > .5: cv2.circle(other, cut(z + (z - a) / long * .20 * size), max(3, int(.30 * size)), 1, -1)
    for _, P in hands: C = np.int32(np.clip(cv2.convexHull(P.astype(np.float32)), -4000, 4000)); cv2.fillPoly(other, [C], 1); cv2.polylines(other, [C], True, 1, 2 * max(3, int(.16 * np.ptp(P, 0).max())))
    for who, P in trunks.items():
        S, E = middle(P); long = float(np.hypot(*(E - S)))
        if long < 24: continue
        u = (E - S) / long; beside = np.zeros(w.shape, np.uint8); [cv2.fillPoly(beside, [np.array([cut(p) for p in q], np.int32)], 1) for n, q in trunks.items() if n != who]; Y, X = np.nonzero((w == L.N['skin']) & ~before & (other == 0) & (beside == 0))
        down = lambda X, Y: ((X - S[0]) * u[0] + (Y - S[1]) * u[1]) / long; on = (down(X, Y) > -.1) & (down(X, Y) < .95) & (np.abs((Y - S[1]) * u[0] - (X - S[0]) * u[1]) < .5 * long); m = np.zeros(w.shape, np.uint8); m[Y[on], X[on]] = 1; m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((max(3, int(.04 * long)),) * 2, np.uint8))      # a chain or a trim does not part it
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((max(3, int(.045 * long)),) * 2, np.uint8)); n, lab = cv2.connectedComponents(m, connectivity=8); Y, X = np.nonzero(m); top = np.full(n, 9.); np.minimum.at(top, lab[Y, X], down(X, Y)); keep = top[lab[Y, X]] < .10; Y, X = Y[keep], X[keep]      # a mere rim of an arm goes away, and only what begins at the neck counts
        if len(Y): s = down(X, Y); k = float(np.quantile(s, .985)); q = np.abs(s - k) < 2 / long; out.append((who, round(k, 3), (float(X[q].mean()), float(Y[q].mean())) if q.any() else tuple(S)))
    return out


def severed(w, before, k=2.):
    """Heads by themselves -> [(points of the gap, middle)]: a piece of the drawing with hair or eyes and hardly any cloth, that touches neither the edge of the picture nor somebody who stands before it, and under it, not joined to it, a body: a shoulder or a collar as wide as half the head.
    It goes by the drawing and asks no posed body: so it finds the guests in a crowd that is drawn line by line, too, and it is right where the drawing lies elsewhere than its body"""
    N, out, (H, W) = L.N, [], w.shape; n, lab, st, _ = cv2.connectedComponentsWithStats((w > 0).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, c, d, a = (int(v) for v in st[i])
        if a * k * k < 160 or x < 2 or y < 2 or x + c > W - 3 or y + d > H - 3: continue
        q = lab[y:y + d, x:x + c] == i; v = w[y:y + d, x:x + c][q]; has = lambda *K: int(np.isin(v, [N[m] for m in K]).sum())
        if has('hair', 'eye') < max(6, .06 * a) or has('skin', 'face') < .08 * a or has('cloth') > .22 * a: continue
        Y, X = np.nonzero(cv2.dilate(cv2.copyMakeBorder(q.astype(np.uint8), 4, 4, 4, 4, cv2.BORDER_CONSTANT), np.ones((7, 7), np.uint8))); Y, X = Y + y - 4, X + x - 4; on = (Y >= 0) & (Y < H) & (X >= 0) & (X < W)
        rows = np.nonzero((w[y + d // 2:min(H, y + d + int(1.1 * d)), x + c // 4:x + c - c // 4] == N['cloth']).mean(1) > .4)[0]
        if len(rows) and not before[Y[on], X[on]].any(): out.append((max(1, int((rows[0] + d // 2 - d) * k)), (x + c / 2, y + d / 2)))
    return out


def on_hat(w, before, k=2., face=0):
    """Hair that lies on a hat or a bonnet -> [(points, middle, sure?)]: an island of hair above the face with cloth all round it. The mass of the hair itself, a braid, whatever hangs beside the cheek, and the thin line of hair between a ribbon and a frill are none.
    face: how large the face is, in points of the map, if somebody knows it. A cap may hide nearly all of her hair, and then a lock is not small beside that: what is small beside the face is a hint"""
    skin, hair = w == L.N['skin'], w == L.N['hair']; out = []
    if skin.sum() < 150 or not hair.any(): return out
    top, low = np.percentile(np.nonzero(skin)[0], (4, 96)); n, lab, st, _ = cv2.connectedComponentsWithStats(hair.astype(np.uint8), connectivity=8); big = max(range(1, n), key=lambda i: st[i][4])
    for i in range(1, n):
        x, y, c, d, a = (int(v) for v in st[i]); q = lab == i
        if i == big or a * k * k < 2 * SMALL or a > .1 * max(st[big][4], face) or y + d / 2 > top + .12 * (low - top) or before[q].mean() >= .5 or cv2.distanceTransform(q.astype(np.uint8), cv2.DIST_L2, 3).max() < 2.5: continue
        small = a <= .1 * st[big][4]; v = w[(cv2.dilate(q.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & ~q]; v = v[(v != L.N['line']) & (v < len(L.KIND))]
        if len(v) and np.isin(v, [L.N[m] for m in ('cloth', 'neckwear', 'metal')]).mean() >= .72: out.append((int(a * k * k), (x + c / 2, y + d / 2), None if small else False))
    return out


def fault(a, sure): return a >= REFUSE if sure is None else sure


def see(cam, t, best):
    """Every figure of picture t, for coverage.py. best: {'asked': so many, 'at': {who, part and drawing: [points, in words, is it a fault? None: that depends on its size]}}"""
    import coverage as V, cut as M; K, own, D = cam.names(t); k = 1920 / cam.w
    for i, Q, src, A, got, _, w in D:
        if Q['kind'] != 'figure' or w is None or (w > 0).sum() < 400: continue
        name = V.source(Q)[0]; over = own > i; F = flesh(cam, Q, src, A, t, got); p = V.portrait(cam, Q, src, A, t) if not F else None
        def put(who, part, a, at, say, sure=None, much='{} points at'):
            key = f'{who}|{part}|{name}'; was = best['at'].get(key)                                                   # of several pictures the worst: a fault before a hint, however large that is
            if was is None or (fault(a, sure), a) > (fault(was[0], was[2]), was[0]): best['at'][key] = [a, dict(who=who, what=f'{say}: {much.format(a)} {int(at[0] * k)}, {int(at[1] * k)} in the drawing {name}', real='', picture=t + 1, pictures=cam.T.n), sure]
        skin = w == L.N['skin']; round_ = lambda mid, r: cv2.circle(np.zeros(w.shape, np.uint8), tuple(int(v) for v in mid), int(r), 1, -1) > 0; heads = [(who, (chin + crown) / 2, V.far(chin, crown)) for who, part, (chin, crown), _ in V.bodies_on(cam, Q, src, A, t, got) if part == 'face']
        for who, mid, r in heads or [(Q['who'] if isinstance(Q['who'], str) else name, None, 0)]:                       # of several people everybody is asked for himself
            for a, at, sure in on_hat(np.where(round_(mid, 1.3 * r), w, 0) if len(heads) > 1 else w, over, k, int((skin & (round_(mid, .6 * r) if r else p[0] if p else False)).sum())): put(who, 'hat', a, at, 'a lock of hair lies on the hat', sure)
        alone = {}
        for a, at in severed(w, over, k): who = min((q for q in heads if V.far(q[1], at) < q[2]), key=lambda q: V.far(q[1], at), default=(Q['who'] if isinstance(Q['who'], str) else name,))[0]; alone[who] = 1; put(who, f'head {int(at[0] / 12)}', a, at, 'the head floats by itself above the body, and the room shows between them', True)      # a crowd has many
        if not F and p is None: continue
        for who, down, at in bare(w, over, F, palms(cam, Q, src, A, t, got)):
            if down >= LOW: put(who, 'bare', int(1000 * down), at, f'bare skin goes down to {down:.2f} of the way from the shoulders to the hips, real necklines up to .29. Is the dress there from this side? Its lowest place', down >= BARE, 'at')
        best['asked'] += 1; two = [q for q in parted(w, over, F, k) if q[2][1] == 'trunk' or q[2][0] not in alone]; [put(*q, a, at, ('in two pieces, and the room shows between them' if q[1] == 'trunk' else 'the head floats above the body, and the room shows between them') if sure else 'the clothes end above the edge of the picture, and below them one sees the room', sure) for a, at, q, sure in two]
        for a, at, q in judge(w, over, solid(w.shape, F) if F else p[0].astype(np.uint8), [f[:2] for f in F] or [(Q['who'], 'face')], k): q in [z[2] for z in two] or put(*q, a, at, f'the room shows through ({q[1]})')


def check(id, T=None, used=None, path=None, eyes=None):
    import coverage; B = coverage.noted(id, 'holes', RULER) or {}; F, H = ([d for a, d, sure in B.get('at', {}).values() if fault(a, sure) == no] for no in (True, False)); B or F.append(dict(who='this shot', what='nobody could look for holes', real='', picture=1, pictures=1))
    return {'pass': (not F) if F or H or B['asked'] else None, 'limit': REFUSE, 'asked': B.get('asked', 0), 'found': F, 'near': H}


def no_front(c, b, B, P, **k):
    """In place of figures.gown: nobody has painted the front of her dress, and one sees her body from the shoulders to the waist"""
    import skia; from parts import rgb; ring = np.concatenate([b.at(b.ring('trunk', t, .012)[0]) for t in np.linspace(.96, .42, 9)]); hull = cv2.convexHull(ring.astype(np.float32))[:, 0]
    p = skia.Path(); p.addPoly([skia.Point(*map(float, q)) for q in hull], True); c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(P['skin']))))


SIDES = (-85, -55, -25, 5, 35, 65)                                # to where she faces, in degrees: 0 towards us, less to the left of the picture
def dressed(c, light='room', bodice=True, **k):
    """The lady of this kit from six sides, in one picture. bodice=False: the front of her gown is not there, one sees skin"""
    import posed, figures as F; from body import Body, mirrored, poses; import contextlib; N = [f'lady {i}' for i in range(len(SIDES))]; was = F.gown; import people, tube; [(people.PEOPLE.setdefault(n, people.PEOPLE['lady']), tube.MODEL.setdefault(n, F.ladies.M)) for n in N]
    res = poses(dict(people=[{'who': n, 'at': (1.05 * (i - 2.5), 0), 'pose': 'contrapposto', 'side': 'left', 'face': a, **posed.hangs('left', .24, .84), **posed.hangs('right', .24, .84)} for i, (n, a) in enumerate(zip(N, SIDES))], camera=dict(at=(0, -9.5, 1.2), to=(0, 0, 1.1), lens=50), light=posed.LIGHT, fingers=True))
    F.gown = was if bodice else no_front; c.save(); c.translate(-960, -540)
    try:
        for n, a in zip(N, SIDES):
            b = Body(res, n, 1, mirror=a > 5)
            with mirrored(c) if b.mirror else contextlib.nullcontext(): F.lady(c, b, F.Pal(F.ladies.LADY, light))
    finally: F.gown = was; c.restore()


def necklines(bodice):
    """How far down the bare skin of each of them goes"""
    import coverage as V, cut as M; T = M.Table(dict(id='999', n=6, lines=[])); T.figure(dressed, at=(960, 540), scale=1., blink=None, rim=False, bodice=bodice)
    with V.Watch() as w_, L.named(): cam = V.camera(T, w_); K, own, D = cam.names(0); i, Q, src, A, got, _, w = D[0]; return {who: k for who, k, _ in bare(w, own > i, flesh(cam, Q, src, A, 0, got), palms(cam, Q, src, A, 0, got))}


def proof():
    """Drawn here for the purpose: what is wrong is named, and what only looks like it is not"""
    ok = True; N = L.N; a = np.zeros((200, 200), np.uint8); none = np.zeros(a.shape, bool); a[40:160, 40:160] = N['cloth']; b = a.copy(); b[90:102, 90:102] = 0; hair = b.copy(); hair[60:130, 60:98] = np.where(b[60:130, 60:98] > 0, N['hair'], 0); F, arm = [('somebody', 'trunk', [(140, 60), (130, 104), (134, 140), (66, 140), (70, 104), (60, 60)], 0)], [('somebody', 'arm', [(50, 50), (50, 150)], 6)]
    two = a.copy(); two[96:112] = 0; small = [('a guest', 'neck', [(100, 40), (100, 28)], 4)]; guest = np.zeros(a.shape, np.uint8); guest[40:120, 80:120] = N['cloth']; guest[34:44, 96:104] = N['skin']; cv2.ellipse(guest, (100, 22), (9, 13), 0, 0, 360, N['skin'], -1); cv2.ellipse(guest, (100, 16), (10, 9), 0, 180, 360, N['hair'], -1); off = guest.copy(); off[35:40] = 0; off[40:44, 96:104] = N['cloth']; front = none.copy(); front[34:40, 90:110] = True; legs = a.copy(); legs[142:158, 80:120] = 0; bust = a.copy(); bust[96:] = 0
    face, low, crown = ((c, r, a_, z) for c, r, a_, z in (((100, 120), (46, 56), 0, 360), ((100, 78), (62, 44), 0, 360), ((100, 52), (70, 34), 180, 360))); hat = np.zeros((200, 200), np.uint8); [cv2.ellipse(hat, *q[:2], 0, *q[2:], N[m], -1) for q, m in ((face, 'skin'), (low, 'hair'), (crown, 'cloth'))]; lock, lip, thin = hat.copy(), hat.copy(), hat.copy(); lock[30:44, 84:112] = N['hair']; cap = np.where((lock == N['hair']) & (np.arange(200)[:, None] > 60) & (np.arange(200)[None] < 142), N['cloth'], lock).astype(np.uint8); lip[150:156, 80:96] = N['hair']; thin[40:43, 70:120] = N['hair']
    J = lambda w, F=F, over=none: len(judge(w, over, solid(w.shape, F), [f[:2] for f in F])); P = lambda w, over=none, h=200, F=F: [q[3] for q in parted(w[:h], over[:h], F)]
    for name, got, want in (('a hole in the trunk', J(b), 1), ('no hole', J(a), 0), ('the hole, and somebody stands before it', J(b, over=~none), 0), ('the hole, framed by hair', J(hair), 0), ('the hole beside the body: air', J(b, arm), 0),
                            ('a cape, and a skirt that begins below it', P(two), [True]), ('the same, and a table stands before it', P(two, ~none), []), ('one piece', P(a), []), ('the air between two legs', P(legs), []), ('a bust', P(bust), []), ('a cape, and nothing down to the edge of the picture: a hint', P(two, h=110), [False]), ('the head of a small guest floats above its collar', (P(off, F=small), len(severed(off, none))), ([True], 1)), ('it sits on its neck', (P(guest, F=small), len(severed(guest, none))), ([], 0)), ('it floats, and somebody stands before its neck', len(severed(off, front)), 0),
                            ('a lock on a hat', [q[2] for q in on_hat(lock, none)], [None]), ('a lock on a cap that hides her hair: a hint', [q[2] for q in on_hat(cap, none, face=8000)], [False]), ('the hat alone', len(on_hat(hat, none)), 0), ('a moustache', len(on_hat(lip, none)), 0), ('a thin line of hair under the ribbon', len(on_hat(thin, none)), 0)): ok &= got == want; print(('  ' if got == want else '  WRONG ') + f'{name}: {got}')
    on, off = necklines(True), necklines(False); a, z = (sorted(round(D.get(f'lady {i}', 0), 2) for i in range(len(SIDES))) for D in (on, off)); good = a[-1] < LOW and sum(v >= BARE for v in z) >= len(SIDES) - 1; ok &= good; print(('  ' if good else '  WRONG ') + f'the lady from six sides, bare skin down to {a}; without the front of her gown {z}')      # one may hide behind her own arm: a shot shows her at more than one moment
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A[0] == 'proof': sys.exit(proof())
    import coverage, cut as M; M.load(); n = [0, 0]
    for i in M.ORDER if A == ['all'] else A: coverage.check(i); q = check(i); n[0] += len(q['found']); n[1] += len(q['near']); print(i, f"{q['asked']} drawings asked", *[f"\n     {h}{w['who']}: {w['what']} (picture {w['picture']})" for h, W in (('', q['found']), ('(hint) ', q['near'])) for w in W])
    print(n[0], 'faults,', n[1], 'hints'); sys.exit(bool(n[0]))
