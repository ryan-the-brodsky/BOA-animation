"""seat.py: a chair in ink, as a body in the room, seen through the camera of the people. It stands, tips over by any angle and lies.

chair(c, b, P, at=(x, y), deg=0, tip=0, over='back', slide=(0, 0))     b: anybody of the picture (his camera counts, not he); at: metres in the room, x to the right, y away from us; deg: 0 = its front to the camera, positive = to the right of the picture;
                                                         tip: degrees; over: 'back' over its hind feet, 'left' / 'right' (of the picture, if deg is small) over the feet of that side; P = Pal(SEAT, light)
shade(c, b, at, deg, tip, over)                          what it darkens on the floor: draw it first, below the people
LIES: the angle at which the back rests on the floor. 

seat.py OUT.jpg [light]      six positions on one sheet"""
import math, sys, os, types
import numpy as np, skia
from pen import path, polygon, paint
from coats import *
from inked import contours
from parts import new

SEAT = dict(wood=['#b07c5a', '#6e4836', '#452b24', '#241210'], silk=['#a45c4e', '#6a3832', '#432422', '#210f10']) if new('wood') else dict(wood=['#ecd9b4', '#b08a62', '#7a563e', '#3a2320'], silk=['#a9c6d6', '#7290a8', '#51697f', '#28323f'])
# the painted chairs of the room under candles are brown (light .15 to .39 of white, the best lit edges .54): ours stood among them in yellow and pale blue, .74 to .90. One step lighter than theirs, because he stands in the light


def rim(c, K, col):
    """A closed outline as a hand draws it: thin towards the light, strong on the side away from it."""
    if not new('wood'): con(c, [*K, K[0]], col, CON * .92, .02, .02); return
    con(c, [*K, K[0]], col, INN * 1.05, .02, .02); Q = np.array([k[:2] for k in K], float); D = np.roll(Q, -1, 0) - Q; turn = np.sign(np.dot(Q[:, 0], np.roll(Q[:, 1], -1)) - np.dot(Q[:, 1], np.roll(Q[:, 0], -1))); N = np.stack([D[:, 1], -D[:, 0]], 1) * turn; n = len(Q)
    dark = N @ np.array([.45, .89]) > .30 * np.maximum(np.hypot(*D.T), 1e-6)
    if dark.all() or not dark.any(): return
    i = next(j for j in range(n) if dark[j] and not dark[j - 1])
    for _ in range(n):
        if dark[i % n] and not dark[(i - 1) % n]:
            r = [i % n]
            while dark[r[-1]]: r.append((r[-1] + 1) % n)
            con(c, [(*Q[j], 1 if m in (0, len(r) - 1) else K[j][2]) for m, j in enumerate(r)], col, CON * 1.04, .10, .10)
        i += 1

LIES = 87.


def place(at, deg, tip=0., over='back', slide=(0, 0)):
    """The chair's own metres (to its left as we face it, up, to its front) -> the room."""
    f, s = math.radians(deg), math.radians(tip); F, X = np.array([math.sin(f), -math.cos(f), 0]), np.array([math.cos(f), math.sin(f), 0]); C, S = math.cos(s), math.sin(s); o = np.array([at[0] + slide[0], at[1] + slide[1], 0.])

    def T(q):
        q = np.asarray(q, float); x, y, z = q[..., 0], q[..., 1], q[..., 2]
        if over == 'back': z0 = -.236; x, y, z = x, S * (z - z0) + C * y, z0 + C * (z - z0) - S * y
        else: k = -1 if over == 'left' else 1; x0 = k * .188; x, y, z = x0 + C * (x - x0) + k * S * y, C * y - k * S * (x - x0), z
        return o + x[..., None] * X + z[..., None] * F + y[..., None] * np.array([0, 0, 1.])
    return T


def parts():
    """Every piece as ('limb', points, radii) or ('box', bottom ring, top ring, colour)."""
    ring = lambda x, z0, z1, y, r=0.: np.array([(-x + r, y, z1 - r), (x - r, y, z1 - r), (x - r, y, z0 + r), (-x + r, y, z0 + r)]); out = []
    for s in (-1, 1): out += [('limb', [(s * .192, .40, .188), (s * .186, .0, .192)], (.021, .0125)), ('limb', [(s * .182, .43, -.180), (s * .184, .22, -.196), (s * .188, .0, -.236)], (.020, .017, .013)), ('limb', [(s * .182, .43, -.180), (s * .188, .68, -.212), (s * .205, .935, -.288)], (.019, .017, .015))]
    out += [('box', ring(.216, -.200, .214, .372), ring(.216, -.200, .214, .436), 'wood'), ('box', ring(.210, -.194, .210, .436), ring(.206, -.190, .206, .476, .012), 'silk')]
    for y0, y1, bow, d0, d1 in ((.610, .655, .030, -.206, -.214), (.785, .930, .048, -.232, -.280)):
        x = np.linspace(-.200, .200, 7); z = lambda d: d - bow * (1 - (x / .200) ** 2); crown = .014 * (1 - (x / .200) ** 2) if y1 > .8 else 0 * x; out.append(('board', np.stack([x, 0 * x + y0, z(d0)], 1), np.stack([x, y1 + crown, z(d1)], 1), 'wood'))
    return out


def seen(b, Q): q = b.at(np.asarray(Q, float)); return b.flip(q) if b.mirror else q


def light_(b):
    s = np.array(b.made[0]['light'].get('sun', (.5, .5, -.7)), float); return -s / np.linalg.norm(s)


def chair(c, b, P, at=(0, 0), deg=0., tip=0., over='back', slide=(0, 0)):
    T = place(at, deg, tip, over, slide); L = light_(b); eye = np.asarray(b.c['at'], float); pieces = []
    for p in parts():
        R = [T(np.asarray(k, float)) for k in (p[1:2] if p[0] == 'limb' else p[1:3])]; pieces.append((float(np.mean([b.far(q).mean() for q in R])) + (.03 if p[0] == 'limb' else 0), p, R))
    for _, p, R in sorted(pieces, key=lambda t: -t[0]):
        if p[0] == 'limb':
            K = R[0]; m = np.array([b.metre(q) for q in K]); k = seen(b, K); d = np.gradient(k, axis=0); d /= np.maximum(np.hypot(*d.T)[:, None], 1e-6); n = np.stack([-d[:, 1], d[:, 0]], 1); r = (np.array(p[2]) * m)[:, None]; A, B = k + n * r, k - n * r
            G = [(*q, 1) if i in (0, len(A) - 1) else (*q, 0) for i, q in enumerate(A)]; H = [(*q, 1) if i in (0, len(B) - 1) else (*q, 0) for i, q in enumerate(B)][::-1]; area(c, G + H, P['wood']); right = n[:, 0].mean() > 0; E = A if right else B; M = k + (n if right else -n) * r * .05
            area(c, [(*q, 1) for q in E] + [(*q, 1) for q in M[::-1]], P['wood2']); rim(c, G + H, P['wood_']) if new('wood') else con(c, G + H + [G[0]], P['wood_'], CON * .86, .02, .02); continue
        lo, hi = R; name = p[3]
        if p[0] == 'board':                                                                                            # bent boards: one face, a light upper edge, the lower half in the shadow
            a, z = seen(b, lo), seen(b, hi); K = [(*q, int(i in (0, len(a) - 1))) for i, q in enumerate(a)] + [(*q, int(i in (0, len(z) - 1))) for i, q in enumerate(z[::-1])]; n = np.cross(hi[3] - lo[3], lo[-1] - lo[0]); n = n / np.linalg.norm(n); n = n if n @ (eye - lo[3]) > 0 else -n; G = path(R0(K)); area(c, K, P[name] if n @ L > .05 else P[name + '2'])
            with inside(c, G): f = .30 if n @ L > .05 else .42; mid = a * (1 - f) + z * f; area(c, [(*q, 1) for q in a + (a - z) * .2] + [(*q, 1) for q in mid[::-1]], P[name + '2'] if n @ L > .05 else P[name + '3'])
            rim(c, K, P[name + '_']); continue
        F = [(hi, 'top')] + [(np.array([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]]), 'side') for i in range(4)] + [(lo[::-1], 'under')]; ctr = np.concatenate([lo, hi]).mean(0); show = []
        for Q, kind in F:
            n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); n /= np.linalg.norm(n); n = n if n @ (Q.mean(0) - ctr) > 0 else -n
            if n @ (eye - Q.mean(0)) > 0: v = n @ L; show.append((Q, name if v > .35 else name + '2' if v > -.30 else name + '3'))
        whole = None
        for Q, col in show: k = [(*q, 1) for q in seen(b, Q)]; area(c, k, P[col]); g = polygon(seen(b, Q)); whole = g if whole is None else skia.Op(whole, g, skia.PathOp.kUnion_PathOp) or whole
        for Q, _c in show: k = seen(b, Q); [inn(c, [(*k[i], 1), (*k[(i + 1) % 4], 1)], P[name + '_'], INN * .8, .05, .05) for i in range(4)]
        for K in contours(whole)[:1]: rim(c, [(*q, 1) for q in K], P[name + '_'])


def shade(c, b, at=(0, 0), deg=0., tip=0., over='back', slide=(0, 0), dark='#1d1220', strong=.42):
    """The room is lit from above by candles: everything falls straight down."""
    import cv2; T = place(at, deg, tip, over, slide); drop = lambda Q: np.asarray(Q) * (1, 1, 0); c.saveLayer(None, skia.Paint(Alphaf=strong)); hull = lambda q: polygon(cv2.convexHull(np.asarray(q, np.float32))[:, 0].astype(float))
    for p in parts():
        R = np.concatenate([T(np.asarray(k, float)) for k in (p[1:2] if p[0] == 'limb' else p[1:3])]); q = seen(b, drop(R)); m = b.metre(drop(R).mean(0)); c.drawPath(hull(np.concatenate([q + np.array([math.cos(a) * m * .022, math.sin(a) * m * .008]) for a in np.linspace(0, 6.28, 10)])), paint(dark))
    c.restore()


if __name__ == '__main__':
    import cv2
    out, light = sys.argv[1], (sys.argv[2:] or ['candle'])[0]; P = Pal(SEAT, light); W, H = 1920, 1080; s = skia.Surface(W, H); c = s.getCanvas(); c.clear(skia.Color(70, 52, 50)); a = math.radians(-14); eye = np.array([0, -4.2, 1.45])
    cam = dict(at=eye, fwd=np.array([0, math.cos(a), math.sin(a)]), up=np.array([0, -math.sin(a), math.cos(a)]), right=np.array([1., 0, 0]), W=W, H=H, f=2050.)
    b = types.SimpleNamespace(c=cam, mirror=False, made=({'light': {'sun': (.5, .5, -.7)}},)); b.far = lambda q: (np.asarray(q, float) - eye) @ cam['fwd']; b.metre = lambda q: cam['f'] / float((np.asarray(q, float) - eye) @ cam['fwd'])
    def at(q): q = np.asarray(q, float) - eye; z = q @ cam['fwd']; return np.stack([W / 2 + cam['f'] * (q @ cam['right']) / z, H / 2 - cam['f'] * (q @ cam['up']) / z], -1)
    b.at = at
    for i, (deg, tip, over) in enumerate(((20, 0, 'back'), (55, 0, 'back'), (55, 40, 'back'), (55, LIES, 'back'), (-20, 32, 'left'), (150, 0, 'back'))): xy = (-1.05 + (i % 3) * 1.05, 1.1 - (i // 3) * 1.25); shade(c, b, xy, deg, tip, over); chair(c, b, P, xy, deg, tip, over)
    cv2.imwrite(out, cv2.cvtColor(s.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3], cv2.COLOR_RGB2BGR), [1, 90])
