"""The pen: points on the contour, "!" marks a corner. Everything is drawn from such rows of points.

    row("100,200 150,260 180,300! 200,340")   -> list of (x, y, corner)
    path(row, closed=True)                    -> skia.Path through all points
    ink(c, row, 6, colour)                    -> one stroke that swells and tapers like a pen
    fill(c, row, colour), shade(c, base, row, colour): flat paint, shadow only inside the base
"""
import functools, struct
import math, random
import numpy as np, skia


def row(s):
    if not isinstance(s, str): return [tuple(p) if len(p) == 3 else (p[0], p[1], False) for p in s]
    out = []
    for w in s.split():
        corner = w.endswith('!')
        x, y = w.rstrip('!').split(',')
        out.append((float(x), float(y), corner))
    return out


def _tangents(P, closed):
    n = len(P); T = []
    for i in range(n):
        x, y, corner = P[i]
        if corner or (not closed and i in (0, n - 1)): T.append(None); continue
        a, b = P[i - 1], P[(i + 1) % n]
        d0 = math.hypot(x - a[0], y - a[1]) or 1e-6; d1 = math.hypot(b[0] - x, b[1] - y) or 1e-6
        k = d0 + d1
        vx = (x - a[0]) / d0 * d1 / k + (b[0] - x) / d1 * d0 / k
        vy = (y - a[1]) / d0 * d1 / k + (b[1] - y) / d1 * d0 / k
        l = math.hypot(vx, vy) or 1e-6
        T.append((vx / l, vy / l))
    return T


WARP = None          # points (n, 2) -> points: bends every shape once, at the moment it is drawn, while it is set (parts.bust). line() stays straight, whoever reckons with its points


SOLID = False        # LOOK 2, 'solid': on a small figure the pen neither swells in short waves nor leaves the paper (25 December: enlarged beside real frames our folds looked stitched)
HAND = 0.0           # LOOK 2, 'hand': how far a hand strays from the exact curve, in units (1 unit = 1/236 of a head). Critics on ours, 24 December, 21:35: "mechanically smooth", "vector-drawn", "nearly identical circles on a perfect arc"


def stray(q):
    """A slow, even drift that belongs to the place on the sheet, not to the stroke: line and paint move together, nothing comes apart, nothing trembles from picture to picture. Circles become a little egg-shaped, parallels lose their exact distance."""
    x, y = q[:, 0], q[:, 1]
    return q + HAND * np.stack([np.sin(x * .052 + y * .031 + 1.3) + .55 * np.sin(x * .021 - y * .117 + 4.1) + .34 * np.sin(x * .173 + y * .139 + .7), np.sin(-x * .037 + y * .058 + 2.2) + .55 * np.sin(x * .109 + y * .027 + .4) + .34 * np.sin(x * .151 - y * .183 + 5.0)], 1)


def bent(q):
    if WARP is None and not (HAND and PAPER): return q
    q = np.asarray(q, float)[:, :2]; q = WARP(q) if WARP is not None else q; return stray(q) if HAND and PAPER else q


def segments(P, closed=False):
    P = row(P); T = _tangents(P, closed); n = len(P); out = []
    for i in range(n if closed else n - 1):
        a, b = P[i], P[(i + 1) % n]; ta, tb = T[i], T[(i + 1) % n]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) / 2.75
        c1 = (a[0] + ta[0] * d, a[1] + ta[1] * d) if ta else None
        c2 = (b[0] - tb[0] * d, b[1] - tb[1] * d) if tb else None
        if c1 is None and c2 is None: c1 = (a[0] + (b[0] - a[0]) / 3, a[1] + (b[1] - a[1]) / 3); c2 = (a[0] + (b[0] - a[0]) * 2 / 3, a[1] + (b[1] - a[1]) * 2 / 3)
        elif c1 is None: c1 = ((a[0] + c2[0]) / 2, (a[1] + c2[1]) / 2)
        elif c2 is None: c2 = ((b[0] + c1[0]) / 2, (b[1] + c1[1]) / 2)
        out.append((a[:2], c1, c2, b[:2]))
    return out


def path(P, closed=True):
    if isinstance(P, skia.Path): return P
    p = skia.Path(); S = segments(P, closed)
    if WARP is not None or HAND and PAPER: Z = bent([q for s in S for q in s]); S = [tuple((float(x), float(y)) for x, y in Z[i:i + 4]) for i in range(0, len(Z), 4)]
    p.moveTo(*S[0][0])
    for a, c1, c2, b in S: p.cubicTo(*c1, *c2, *b)
    if closed: p.close()
    return p


EXACT = False        # LOOK 2, 'exact': paint follows the ink along its whole length


def _area(P):
    """A painted area whose edge is the very line that ink() draws round it. Until 25 December, 6:20, only the four points of each curve strayed with the hand: on a long edge paint and ink lay up to 6 pixels apart, with a line of 2.4."""
    if not EXACT or isinstance(P, (skia.Path, np.ndarray)) or WARP is None and not (HAND and PAPER): return path(P)
    return polygon(bent(line(P, True)))


@functools.lru_cache(4096)
def _basis(n): t = np.arange(n) / n; u = 1 - t; return np.stack([u**3, 3 * u * u * t, 3 * u * t * t, t**3], 1)


def line(P, closed=False, step=3.0):
    """Points along the curve, close together."""
    S = segments(P, closed); out = [_basis(max(3, int((math.dist(a, c1) + math.dist(c1, c2) + math.dist(c2, b)) / step))) @ np.array((a, c1, c2, b)) for a, c1, c2, b in S]
    return np.concatenate(out + [np.array([S[-1][3]])])


@functools.lru_cache(4096)
def _verbs(n): return b'\x00' + b'\x01' * (n - 1) + b'\x05'


def polygon(*Q, evenodd=False):
    """Closed polygons (arrays of points) as one path. The points go over in one block: 23 instead of 980 microseconds for 350 points, and half of all drawing time was spent there."""
    Q = [q for q in Q if len(q)]; v = b''.join(_verbs(len(q)) for q in Q); d = struct.pack('<4i', 5 | int(evenodd) << 8, sum(map(len, Q)), 0, len(v)) + b''.join(np.asarray(q)[:, :2].astype('<f4').tobytes() for q in Q) + v; p = skia.Path()
    if p.readFromMemory(d + b'\0' * (-len(d) % 4)): return p
    p = skia.Path(); [p.addPoly([skia.Point(*map(float, z[:2])) for z in q], True) for q in Q]; p.setFillType(skia.PathFillType.kEvenOdd if evenodd else skia.PathFillType.kWinding); return p


def paint(colour, alpha=None, blend=None):
    p = skia.Paint(AntiAlias=True, Color=col(colour, alpha))
    if blend: p.setBlendMode(getattr(skia.BlendMode, 'k' + blend))
    return p


def col(c, alpha=None):
    if isinstance(c, str):
        c = c.lstrip('#'); v = [int(c[i:i + 2], 16) for i in range(0, len(c), 2)]
    else: v = list(c)
    if len(v) == 3: v.append(255)
    if alpha is not None: v[3] = int(alpha * 255)
    return skia.Color(*v)


LIGHT = (-0.55, -0.84)          # where the light comes from: lines away from it are heavier


PAPER, BASE = False, 1.0        # cut.py switches this on while it draws a figure. BASE: how much larger than the frame the figure is painted


LINEK = 1.0                                                                                                           # for tests (critics/screen.py): a stronger pencil in everything smaller than a portrait


def onpaper(c, w):
    """The same pencil for everybody: in finished series the contour is about 2.4 pixels wide at 1080 lines, however small the figure is (20 stills, slope -1.1). Our heads are drawn at 2.75; in smaller ones the line grows
    relative to the face. Larger ones keep their line: finer lines in close-ups won only 4 of 10 blind looks, stronger lines in a group 5 of 5. Lines wider than 5 are shapes and stay; what is drawn for the frame itself (enlargement 1) stays too."""
    m = c.getTotalMatrix(); D = abs(m.getScaleX() * m.getScaleY() - m.getSkewX() * m.getSkewY()) ** .5 / BASE
    if D > 2.75 or .94 < D < 1.06 or w > 5: return w
    f = min(2.2, 2.75 / max(D, .01)); u = min(1, max(0, (w - 2.6) / 2.4)); return w * (f + (1 - f) * u) * (LINEK if w <= 2.6 else 1)


def thinlid(c, E, law):
    """Upper lid and its corner. law: men in finished series have a lid about twice as thin as ours once the face is large (18.6 thousandths of the head, slope -1.07 over size). Anatole near 5 of 5, Andrei near 3 of 5 blind looks;
    in medium shots it lost (4 of 10), and women keep theirs (3 of 5, slope only -.46)."""
    if not law or not PAPER: return dict(lash=E['lash'], wing=E['wing'])
    m = c.getTotalMatrix(); D = abs(m.getScaleX() * m.getScaleY() - m.getSkewX() * m.getSkewY()) ** .5 / BASE; f = min(1, (2.75 / max(D, .01)) ** law)
    return dict(lash=[v * f if i else v for i, v in enumerate(E['lash'])], wing=(E['wing'][0] * (.45 + .55 * f), E['wing'][1] * f))


def ink(c, P, w=5, colour='#24121f', start=0.22, end=0.35, thin=0.12, weight=0.28, closed=False, wob=0.05, seed=None, press=None):
    """One pen stroke. start, end: part of the length over which it swells and runs out. thin: width at the tips.
    weight: how much heavier the side away from the light. press: extra pressure [(place 0..1, factor), ...]."""
    if PAPER: w = onpaper(c, w)
    q = line(P, closed) if not isinstance(P, np.ndarray) else P
    if len(q) < 3: return
    q = bent(q)
    d = np.gradient(q, axis=0); l = np.hypot(d[:, 0], d[:, 1]); l[l == 0] = 1; d /= l[:, None]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); L = s[-1] or 1; s = s / L
    k = np.ones(len(q))
    if not closed:
        if start > 0: a = np.clip(s / start, 0, 1); k *= thin + (1 - thin) * np.sin(a * math.pi / 2)
        if end > 0: b = np.clip((1 - s) / end, 0, 1); k *= thin + (1 - thin) * np.sin(b * math.pi / 2)
    side = nrm @ np.array(LIGHT)
    k *= 1 + weight * np.abs(side) * 0.6
    r = random.Random(seed if seed is not None else int(q[0][0] * 7 + q[-1][1] * 13 + len(q)))
    ph = [r.uniform(0, 6.28) for _ in range(3)]
    k *= 1 + wob * (np.sin(s * L / 41 + ph[0]) + .6 * np.sin(s * L / 17 + ph[1]))
    if HAND and PAPER and w < 5:                                                                                        # the pressure of a hand: it swells and eases, and on a long stroke the pen nearly leaves the paper once
        m_ = c.getTotalMatrix(); D_ = abs(m_.getScaleX() * m_.getScaleY() - m_.getSkewX() * m_.getSkewY()) ** .5 / BASE; u_ = min(4., max(1., 2.75 / max(D_, .01))) if SOLID else 1.; v_ = 1 / u_ if SOLID else 1.          # the waves belong to the hand, not to the figure: the smaller it is drawn, the longer they are on it
        k *= 1 + .13 * v_ * np.sin(s * L / (13 * u_) + ph[2]) + .10 * v_ * np.sin(s * L / (6.1 * u_) + ph[0])
        if L > 46 and not closed and u_ < 1.5: k *= 1 - .62 * np.exp(-((s - r.uniform(.30, .72)) * L / 4.6) ** 2)
    if press:
        xs = [a for a, _ in press]; ys = [b for _, b in press]; k *= np.interp(s, xs, ys)
    h = (w / 2 * k)[:, None]
    A = q + nrm * h; B = q - nrm * h
    p = polygon(A, B, evenodd=True) if closed else polygon(np.concatenate([A, B[::-1]]))
    c.drawPath(p, paint(colour))


def fill(c, P, colour, alpha=None, blend=None):
    c.drawPath(_area(P), paint(colour, alpha, blend))


class inside:
    """with inside(c, shape): everything is cut off at the shape."""
    def __init__(self, c, *shapes): self.c, self.shapes = c, shapes
    def __enter__(self):
        self.c.save()
        for s in self.shapes: self.c.clipPath(_area(s), skia.ClipOp.kIntersect, True)
    def __exit__(self, *a): self.c.restore()


def shade(c, base, P, colour, alpha=None, blend=None):
    with inside(c, base): fill(c, P, colour, alpha, blend)


def moved(P, dx=0, dy=0, scale=1, about=None):
    if isinstance(P, skia.Path):
        m = skia.Matrix(); m.setScale(scale, scale, *(about or (0, 0))); m.postTranslate(dx, dy)
        q = skia.Path(P); q.transform(m); return q
    ax, ay = about or (0, 0)
    return [((x - ax) * scale + ax + dx, (y - ay) * scale + ay + dy, k) for x, y, k in row(P)]


def _op(a, b, how, rest):
    """Skia now and then cannot cut two curves that touch along an edge: moved by a hair it can. If not even then, the uncut shape is the smaller fault."""
    a, b = path(a), path(b)
    for d in (0, .013, -.021, .047):
        q = skia.Path(b); q.offset(d, d * .7)
        try: return skia.Op(a, q, how) or skia.Path()
        except RuntimeError: pass
    return rest(a)


def minus(a, b): return _op(a, b, skia.PathOp.kDifference_PathOp, lambda a: a)
def common(a, b): return _op(a, b, skia.PathOp.kIntersect_PathOp, lambda a: skia.Path())


def edge(c, base, dx, dy, colour):
    """Cel shadow along one side of a shape: the shape without itself moved by (dx, dy)."""
    c.drawPath(minus(base, moved(path(base), dx, dy)), paint(colour))


def hatch(c, a, b, n, length, angle, w=3, colour='#24121f', bend=6, seed=1, vary=.35):
    """Short parallel pen lines from a to b, as on a cheek in a loud moment."""
    r = random.Random(seed); ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    for i in range(n):
        t = i / max(1, n - 1); x = a[0] + (b[0] - a[0]) * t; y = a[1] + (b[1] - a[1]) * t
        L = length * (1 - vary * r.random()) * (0.55 + .45 * math.sin(math.pi * (0.12 + .76 * t)))
        x += r.uniform(-2, 2); y += r.uniform(-2, 2)
        ink(c, [(x, y), (x + ca * L / 2 - sa * bend, y + sa * L / 2 + ca * bend), (x + ca * L, y + sa * L)], w, colour, .3, .6, .1)


def surface(w, h, colour=None):
    s = skia.Surface.MakeRasterN32Premul(w, h)
    if colour: s.getCanvas().clear(col(colour))
    return s


def save(s, name):
    im = s.makeImageSnapshot() if hasattr(s, 'makeImageSnapshot') else s
    im.save(name, skia.kPNG if name.endswith('png') else skia.kJPEG)


def feather(c, edge, length=14, step=3.2, angle=None, w=1.6, colour='#1b1220', seed=2, back=3, shape=None, vary=.45):
    """Ink shading: strokes that start in the shadow at its edge and run out into the light, full at the root.
    edge: points along the border of the shadow. angle: one direction for all (degrees), or None: across the edge, to the right of it.
    shape(t): length factor along the edge, t 0..1."""
    q = line(edge, step=1.0); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); r = random.Random(seed); u = 0
    d = np.gradient(q, axis=0); d /= np.maximum(1e-6, np.hypot(d[:, 0], d[:, 1]))[:, None]
    while u < s[-1]:
        i = int(np.searchsorted(s, u)); i = min(i, len(q) - 1); t = u / s[-1]
        dx, dy = (math.cos(math.radians(angle)), math.sin(math.radians(angle))) if angle is not None else (-d[i][1], d[i][0])
        L = length * (1 - vary * r.random()) * (shape(t) if shape else math.sin(math.pi * (.08 + .84 * t)) ** .6)
        if L > 1.5:
            x, y = q[i]; b = r.uniform(-.06, .06) * L
            ink(c, [(x - dx * back, y - dy * back), (x + dx * L * .45 - dy * b, y + dy * L * .45 + dx * b), (x + dx * L, y + dy * L)], w * r.uniform(.8, 1.2), colour, 0, .95, .04, weight=0, wob=0)
        u += step * r.uniform(.75, 1.25)
