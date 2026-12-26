"""Hair as the picked stills draw it: a smooth cap, tufts that end in two to four forked points of different length,
inner lines and long shadow spindles that begin in the gaps between the points, few clusters of shine. Units of parts.py."""
import math, random
import numpy as np, skia
from pen import line, ink, fill, inside, paint, path
from parts import poly, blend


class Tuft:
    """spine from root to tip, w = half width, n = points at the end. Positions on it: t along (0 root, 1 longest tip), u across (-1 left edge, 1 right edge)."""
    def __init__(self, spine, w, n=3, z=0, root=.55, depth=.27, lean=None, reach=None, seed=None, start=.22, tail=.68, veins=None, dark=1.0, edge=.34):
        self.S = line(spine, step=1.2); d = np.hypot(*np.diff(self.S, axis=0).T); self.L = d.sum(); self.T = np.r_[0, np.cumsum(d)] / self.L
        r = random.Random(seed if seed is not None else int(abs(self.S[0][0] * 7 + self.S[-1][1] * 13 + w * 31))); self.w, self.root, self.tail, self.z, self.start, self.dark, self.edge = w, root, tail, z, start, dark, edge
        a, b = self.S[len(self.S) // 3] - self.S[0], self.S[-1] - self.S[2 * len(self.S) // 3]; turn = np.sign(a[0] * b[1] - a[1] * b[0]) or 1
        lean = .55 * turn if lean is None else lean
        e = np.linspace(-1, 1, n + 1); e[1:-1] += [r.uniform(-.16, .16) * 2 / n for _ in range(n - 1)]; self.e = e
        if reach is None:
            reach = [r.uniform(.74, .93) for _ in range(n)]; reach[r.choice([n // 2, max(0, n // 2 - 1)])] = 1.0
        self.tips = [(reach[i], (e[i] + e[i + 1]) / 2 + lean * (e[i + 1] - e[i]) / 2 * r.uniform(.7, 1.2)) for i in range(n)]
        self.notch = [min(reach[i], reach[i + 1]) - depth * r.uniform(.75, 1.35) for i in range(n - 1)]; self.n, self.depth = n, depth
        self.vein = [r.uniform(.10, .30) for _ in range(n)] if veins is None else [veins] * n; self.r = r

    def width(self, t):
        t = np.clip(t, 0, 1.2); k = np.clip(t / .42, 0, 1); k = k * k * (3 - 2 * k); g = np.clip((t - .42) / .58, 0, 1.3); return self.w * (self.root + (1 - self.root) * k) * (1 - (1 - self.tail) * g ** 1.4)

    def at(self, t, u):
        t = np.atleast_1d(np.asarray(t, float)); u = np.broadcast_to(np.asarray(u, float), t.shape); q = np.clip(t, 0, 1)
        x = np.interp(q, self.T, self.S[:, 0]); y = np.interp(q, self.T, self.S[:, 1]); e = .03
        dx = np.interp(np.clip(q + e, 0, 1), self.T, self.S[:, 0]) - np.interp(np.clip(q - e, 0, 1), self.T, self.S[:, 0]); dy = np.interp(np.clip(q + e, 0, 1), self.T, self.S[:, 1]) - np.interp(np.clip(q - e, 0, 1), self.T, self.S[:, 1])
        l = np.hypot(dx, dy) + 1e-9; dx, dy = dx / l, dy / l; W = self.width(t) * u; o = np.maximum(t - 1, 0) * self.L; return np.c_[x + dy * W + dx * o, y - dx * W + dy * o]

    def _side(self, i, right, k=22):
        R, c = self.tips[i]; edge = self.e[i + 1] if right else self.e[i]; outer = (i == self.n - 1) if right else (i == 0)
        a = (R - self.depth * 1.9) if outer else self.notch[i if right else i - 1]; s = np.linspace(0, 1, k); p = 2.3 if (c - (self.e[i] + self.e[i + 1]) / 2 > 0) == right else 1.45
        return self.at(a + (R - a) * s, edge + (c - edge) * s ** p), a

    def outline(self):
        out = []; L0, a0 = self._side(0, False); out += [self.at(np.linspace(0, a0, 26)[:-1], -1)]
        for i in range(self.n): out += [self._side(i, False)[0], self._side(i, True)[0][::-1]]
        out += [self.at(np.linspace(self._side(self.n - 1, True)[1], 0, 26)[1:], 1)]; return np.vstack(out)

    def shape(self, dx=0, dy=0): return poly(self.outline() + [dx, dy])

    def strokes(self):
        """Pen strokes of the outline: each ends sharp in a point."""
        for right, i in ((False, 0), (True, self.n - 1)):
            s, a = self._side(i, right); yield np.vstack([self.at(np.linspace(min(self.start, a), a, 24)[:-1], 1 if right else -1), s]), 'edge'
        for i in range(self.n):
            if i: yield self._side(i, False)[0], 'gap'
            if i < self.n - 1: yield self._side(i, True)[0], 'gap'
        for i, n in enumerate(self.notch): t = np.linspace(n - self.vein[i], n, 18); yield self.at(t, self.e[i + 1] * np.linspace(.86, 1, 18)), 'vein'

    def shadows(self, side):
        for i, n in enumerate(self.notch):                                             # a spindle from every gap, up along the hair
            t = np.linspace(max(.04, n - self.vein[i] * 1.3), n, 22); s = np.linspace(0, 1, 22); u = self.e[i + 1]; b = .36 * self.dark * np.sin(np.pi * s ** .8) ** .9; yield np.vstack([self.at(t, u + 0 * s), self.at(t, u - side * b)[::-1]])
            tip, a = self._side(i + 1 if side < 0 else i, side > 0, 22)
        i = self.n - 1 if side > 0 else 0; s, a = self._side(i, side > 0); t = np.linspace(.12, a, 24); k = np.linspace(0, 1, 24); E = np.vstack([self.at(t, side), s]); b = self.edge * self.dark * np.sin(np.pi * np.r_[k * .8, .8 + .2 * np.linspace(0, 1, 22)]) ** .8
        c = self.tips[i][1]; un = np.r_[np.full(24, side), self.e[i + (side > 0)] + (c - self.e[i + (side > 0)]) * np.linspace(0, 1, 22) ** 1.6]; tn = np.r_[t, a + (self.tips[i][0] - a) * np.linspace(0, 1, 22)]; yield np.vstack([E, self.at(tn, un - side * b)[::-1]])


def union(S):
    o = skia.Path()
    for s in S: o = skia.Op(o, s, skia.PathOp.kUnion_PathOp) or o
    return o


def coif(c, tufts, base, dark, line_, cap=None, w=.8, side=1, drop=(2.2, 4.6), under=(), light=None, streaks=(), gloss=None, rim=None, capline=True, seed=3, vein=.62, back=False):
    """Draw tufts, back to front. cap = smooth mass they grow from. streaks = ((x, n, length), ...) on the arc gloss(x). rim = colour of thin light lines on the lit edges."""
    T = sorted(tufts, key=lambda t: t.z); r = random.Random(seed); done = path(cap) if cap is not None and not isinstance(cap, skia.Path) else (cap or skia.Path())
    if cap is not None:
        c.drawPath(done, paint(base))
        with inside(c, done):
            for u in under: fill(c, u, dark)
        if capline: ink(c, cap, w, line_, .0, .0, .5, closed=True)
    for t in T:
        S = t.shape()
        with inside(c, done): c.drawPath(t.shape(drop[0] * side, drop[1]), paint(dark))
        c.drawPath(S, paint(base))
        with inside(c, S):
            for h in t.shadows(side): c.drawPath(poly(h), paint(dark))
            if rim: ink(c, t.at(np.linspace(.10, .80, 30), -side * .80), w * 1.1, rim, .5, .6, .05)
        for s, kind in t.strokes(): ink(c, s, w * (1.0 if kind == 'edge' else .82 if kind == 'gap' else vein), line_, .5 if kind == 'edge' else .3 if kind == 'gap' else .8, .16 if kind != 'vein' else .1, .06)
        done = union([done, S])
    if light and gloss:
        with inside(c, done):
            for x0, n, size in streaks:
                for j in range(n):
                    x = x0 + (j - (n - 1) / 2) * 2.5 + r.uniform(-.5, .5); y = gloss(x) + r.uniform(-.12, .12) * size; h = size * (.55 + .45 * math.sin(math.pi * (j + .7) / (n + .4))); k = (gloss(x + 3) - gloss(x - 3)) / 6
                    ink(c, [(x - k * -h * .2, y - h / 2, 0), (x, y, 0), (x + k * h * .2, y + h / 2, 0)], 1.5, light, .5, .5, .05)
    return done


def cast(c, face, tufts, colour, dx=2.4, dy=6.5):
    """The shape the fringe throws on the forehead."""
    with inside(c, face):
        for t in tufts: c.drawPath(t.shape(dx, dy), paint(colour))


def swept(c, shape, flows, base, dark, line_, w=.8, spindles=(), light=None, shine=(), out=True):
    """Hair that is combed back or pinned up: one mass, lines and spindles that follow the combing, no loose ends.
    flows = curves from the hairline to the knot. spindles = ((flow, t0, t1, width, side), ...). shine = ((flow, t0, t1, offset), ...)."""
    fill(c, shape, base); F = [line(f, step=1.2) for f in flows]
    def cut(f, a, b, n=26):
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(f, axis=0).T))]; d /= d[-1]; t = np.linspace(a, b, n); return np.c_[np.interp(t, d, f[:, 0]), np.interp(t, d, f[:, 1])]
    def off(P, k):
        T = np.gradient(P, axis=0); T /= np.hypot(*T.T)[:, None] + 1e-9; return P + np.c_[-T[:, 1], T[:, 0]] * np.reshape(k, (-1, 1))
    with inside(c, shape):
        for i, a, b, wd, sd in spindles: P = cut(F[i], a, b); c.drawPath(poly(P, off(P, sd * wd * np.sin(np.pi * np.linspace(0, 1, 26) ** .8))[::-1]), paint(dark))
        for i, a, b, o in shine: ink(c, off(cut(F[i], a, b), np.full(26, o)), 1.5, light, .5, .5, .05)
        for f in F: ink(c, cut(f, .0, .93), w * .8, line_, .12, .75, .05)
    if out: ink(c, shape, w, line_, .0, .0, .5, closed=True)


def roots(c, edge, colour, length=6, step=2.2, lean=(0, 1), w=.9, seed=3):
    """Fine short strokes where the hair grows out of the skin."""
    E = line(edge, step=step); r = random.Random(seed)
    for x, y in E[1:-1]:
        l = length * r.uniform(.35, 1.1); ink(c, [(x - lean[0] * 2, y - lean[1] * 2, 0), (x + lean[0] * l * .5 + r.uniform(-.5, .5), y + lean[1] * l * .5, 0), (x + lean[0] * l, y + lean[1] * l, 0)], w * r.uniform(.7, 1.2), colour, .02, .9, .04)


def saw(c, edge, colour, flow, seed=1, lo=2.0, hi=5.0, step=3.1):
    """The hairline at a temple: small unequal teeth of hair over the skin, all leaning the way the hair is combed (real frames 1195, 1263, 1374). edge: points along the hairline; flow: (dx, dy) of the teeth."""
    r = random.Random(seed); K = np.asarray(edge, float)[:, :2]; S = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; f = np.asarray(flow, float); f = f / np.hypot(*f); t = r.uniform(0, 2)
    while t < S[-1] - 1:
        p = np.array([np.interp(t, S, K[:, 0]), np.interp(t, S, K[:, 1])]); q_ = np.array([np.interp(min(S[-1], t + 1), S, K[:, 0]), np.interp(min(S[-1], t + 1), S, K[:, 1])]); d = (q_ - p) / max(1e-6, np.hypot(*(q_ - p))); b = r.uniform(1.0, 1.9); L = r.uniform(lo, hi) * (1 if r.random() < .75 else .4); g = f * L + d * r.uniform(-.8, .8)
        c.drawPath(poly(np.array([p - d * b - f * 1.2, p + g * .55 - d * b * .45, p + g, p + g * .5 + d * b * .5, p + d * b - f * 1.2])), paint(colour)); t += step * r.uniform(.55, 1.7)


def combed(c, shape, base, dark, line_, light, darks=(), lines=(), shines=(), w=.82, lit=()):
    """Neat or pinned hair: one clean outline; darks = designed shadow shapes; lines = (curve, start taper, end taper[, width]); shines = short light streaks that follow the comb."""
    fill(c, shape, base)
    with inside(c, shape):
        for d in darks: fill(c, d, dark)
        for d in lit: fill(c, d, light)
        for l in lines: ink(c, l[0], (l[3] if len(l) > 3 else w * .88), line_, l[1], l[2], .05)
        for s in shines: ink(c, s, 1.7, light, .5, .5, .05)
    ink(c, shape, w, line_, .0, .0, .5, closed=True)
