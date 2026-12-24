"""A cartoon figure out of the joints of the stage: what a drawn body is made with. The joints say where everything is; the drawing decides what it looks like.

    from toon import figure, rig
    r = rig.load("stand")
    for name, draw in figure.plain(r): draw(c)       a plain person in shirt and trousers, back to front, in the points of the rig. To begin with: copy `plain`, `Tube` and `Shirt`, draw your own clothes
    figure.neck(r)                                   where the head belongs: at, turn, nod, tilt, k. The same words as the film machine wants from people/NAME.py (Toon.md)
    figure.furniture(c, things)                      the seats and tables of a chart, painted. This too is a function that people/NAME.py may have

    f = figure.Figure(r)                             the joints in the picture, and the line of action pushed a little: hip over the leg that carries, shoulders against it, elbows off the belly
    f.spot(t, u)   f.belt(t)   f.rim(t, side)        a place on the trunk (t: 0 hem, 1 neck; u: -1 left edge, 1 right edge), the ring round it, its edge. Another trunk: a class of yours with other ROWS
    a = figure.Limb(f, f.P["upperarm01.L"], f.P["lowerarm01.L"])      a piece of arm or leg. a.pt(.5, 12, 1): half way along, 12 units beside it. a.arc(.9, 12): the ring of a cuff there
    figure.bow(a, b, ...)                            the outline round an elbow or a knee: a corner on the outer side, one line that turns on the inner side
    figure.run(p, q, r, hard=(1,))                   one pulled line through a few decided points
    figure.crosses(limb, collar)                     does this upper arm pass before the collar, or does its shoulder grow out from under it?
    class Sleeve(figure.Part): ...                   one layer of the drawing. self.coat: paint. self.line: a line of the brush. self.seen: a line that is cut where a nearer form hides it.
                                                     self.fold, self.dab, self.dry: a fold, a light, a nearly dry brush

Sizes are head units (100 = crown to chin). In the picture x goes right, y down. `.L` is the person's own left. Each part is a silhouette out of a few points, one side straight, the other
curved; its lines start and stop. Lines that would lie under a nearer form are cut (`cut`), so a sleeve grows out of the shirt instead of lying on it."""
import math

import numpy as np
import skia as sk

from . import pen, style
from .pen import mix, noise, rnd, tone

LIFT = .24                                                     # hems, cuffs and collar are seen a little more from above than the camera does: round forms read
LIGHT = np.array(style.LIGHT) / math.hypot(*style.LIGHT)


# ------------------------------------------------------------------ numbers and points
def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def ease(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def left_of(a):
    """The normal of a way in the picture: for a way that goes down it points to the left."""
    return np.array([-a[1], a[0]])


def run(*pts, hard=(), n=7):
    """One pulled line through the points. hard: numbers of the points that are corners."""
    p = np.array(pts, float).reshape(-1, 2)
    k = np.zeros(len(p), bool)
    k[list(hard)] = True
    return pen.smooth(p, k, False, n)


def so_far(p):
    """How far along a line each of its points lies."""
    d = p[1:] - p[:-1]
    s = np.zeros(len(p))
    np.cumsum(np.hypot(d[:, 0], d[:, 1]), out=s[1:])
    return s


def even(p, step):
    """The same line with evenly spaced points."""
    p = np.asarray(p, float)
    s = so_far(p)
    n = max(int(s[-1] / step) + 1, 3)
    u = np.arange(n) * (s[-1] / (n - 1))
    u[-1] = s[-1]
    return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)


def length(p):
    d = p[1:] - p[:-1]
    return float(np.hypot(d[:, 0], d[:, 1]).sum())


def part_of(p, a, b):
    """The piece of a line from a to b (0 to 1 of its length)."""
    s = so_far(p)
    n, x, y = max(int(len(p) * abs(b - a)) + 2, 4), a * s[-1], b * s[-1]
    u = np.arange(n) * ((y - x) / (n - 1)) + x
    u[-1] = y
    return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)


def area(p):
    x, y = p[:, 0], p[:, 1]
    return float((x * np.concatenate((y[1:], y[:1])) - np.concatenate((x[1:], x[:1])) * y).sum()) / 2


def deep(poly, p):
    """How far points lie inside a closed shape: positive inside, negative outside."""
    a = np.asarray(poly, float)
    a = a[::2] if len(a) > 110 else a
    b = np.concatenate((a[1:], a[:1]))
    e = b - a
    ex, ey, x, y = e[:, 0], e[:, 1], p[:, 0], p[:, 1]
    dx, dy = x[:, None] - a[:, 0], y[:, None] - a[:, 1]
    t = dx * ex
    t += dy * ey
    t /= ex * ex + ey * ey + 1e-9
    np.minimum(np.maximum(t, 0, out=t), 1, out=t)
    dx -= ex * t
    dy -= np.multiply(ey, t, out=t)
    dx *= dx
    dy *= dy
    dx += dy
    d = np.sqrt(dx.min(1))
    up = np.concatenate((a[:, 1], a[:1, 1])) > y[:, None]
    i, j = np.nonzero(up[:, 1:] != up[:, :-1])                 # only the edges that cross the height of a point
    hit = x[i] < a[j, 0] + (y[i] - a[j, 1]) / (b[j, 1] - a[j, 1]) * ex[j]
    return np.where(np.bincount(i[hit], minlength=len(p)) % 2 == 1, d, -d)


def buried(poly, p, slack):
    """Which points lie further than slack inside a closed shape."""
    if slack < 0:
        return deep(poly, p) > slack
    a, out = np.asarray(poly, float), np.zeros(len(p), bool)
    i = np.flatnonzero(((p > a.min(0)) & (p < a.max(0))).all(1))      # the others lie outside the box round it
    if len(i):
        out[i] = deep(a, p[i]) > slack
    return out


def cut(p, under=(), into=(), reach=0., slack=.6):
    """What is seen of a line. under: nearer shapes that hide it. into: shapes it has grown together with; there it runs on for `reach` and ends.
    -> pieces as (points, starts inside, ends inside)"""
    p = even(p, 2.)
    hid = np.zeros(len(p), bool)
    for q in under:
        hid |= buried(q, p, slack)
    grown = np.zeros(len(p), bool)
    for q in into:
        grown |= buried(q, p, slack)
    if reach and grown.any() and not grown.all():
        s = so_far(p)
        free = s[~grown]
        grown &= np.abs(s[:, None] - free[None]).min(1) > reach
    off = hid | grown
    out, i = [], 0
    while i < len(p):
        if off[i]:
            i += 1
            continue
        j = i
        while j < len(p) and not off[j]:
            j += 1
        if j - i > 2:
            out.append((p[i:j], i > 0, j < len(p)))
        i = j
    return out


def poly(*ps):
    """Closed shapes as one path; where they overlap they are one."""
    ps = [np.asarray(p, float) for p in ps]
    return pen.path(*[p[::-1] if area(p) < 0 else p for p in ps])


# ------------------------------------------------------------------ the brush
def joined(*ps):
    """Shapes of the same cloth as one shape. Laid into one path as they are, two that turn against each other would cancel out: a hole, and one sees the background through it."""
    out = None
    for p in ps:
        p = p if isinstance(p, sk.Path) else poly(p)
        q = p if out is None else sk.Op(out, p, sk.PathOp.kUnion_PathOp)
        if q is None:                                          # that happens with shapes without a surface
            out.addPath(p)
        else:
            out = q
    return out


def outlines(path):
    """The closed lines round a shape, as points."""
    out, piece = [], []
    for verb, pts in path:
        if verb == sk.Path.kMove_Verb:
            piece = [(pts[0].x(), pts[0].y())]
        elif verb in (sk.Path.kClose_Verb, sk.Path.kDone_Verb):
            if len(piece) > 2:
                out.append(np.array(piece))
            piece = []
        else:
            piece += [(p.x(), p.y()) for p in list(pts)[1:]]
    return out


WAVES = np.concatenate([np.r_[v, v[:1]] for v in pen._TABLE])      # the end of each table meets its beginning


def waves(u, *rows):
    """Smooth noise along a line (pen.noise), several at a time. rows: (length, start, which)."""
    a, b, k = np.array(rows, float).T[..., None]
    x = u / a + b
    i = np.floor(x)
    t, i = x - i, i.astype(int) & 4095
    t, k = t * t * (3 - 2 * t), 4097 * (k.astype(int) % 4)
    i += k
    return WAVES[i] * (1 - t) + WAVES[i + 1] * t


def nib(p, w, seed, ends, out, press, rough):
    """The outline of one brush stroke: the pen of the kit (pen._nib) with a hand that presses on the side away from the light."""
    u, x, y, nx, ny = pen._even(p, max(2., w * .7))
    m, L, q = len(u), u[-1], seed * 7.13 + 3.1
    k = 1 - .40 * out * (nx * LIGHT[0] + ny * LIGHT[1]) if out else 1.
    if press is not None:
        k = k * np.interp(u / L, np.linspace(0, 1, len(press)), press)
    n = waves(u, (80, q, 0), (17, q * 1.7, 1), (13.5, q * 2.3, 2), (11.9, q * 3.1, 3), (37, q * .7, 1))
    r, back = .5 * w * k * (.94 + .28 * n[0] + .13 * n[1]), L - u
    if ends[0]:                                                # only the thin end needs the power
        k = min(w * 9 * ends[0], L * .48) + 1e-6
        i = int(u.searchsorted(k))
        r[:i] *= np.maximum(u[:i] / k, .05) ** .62
    if ends[1]:
        k = min(w * 9 * ends[1], L * .48) + 1e-6
        i = m - int(back[::-1].searchsorted(k))
        r[i:] *= np.maximum(back[i:] / k, .05) ** .62
    e = rough * min(1., .35 + w / 7)
    d = e * .9 * n[4] * np.minimum(np.minimum(u, back) / 16, 1)
    a, b, o = np.maximum(r + e * n[2], .12) + d, np.maximum(r + e * n[3], .12) - d, np.empty((2 * m, 2))
    o[:m, 0], o[:m, 1] = x + nx * a, y + ny * a
    o[m:, 0], o[m:, 1] = (x - nx * b)[::-1], (y - ny * b)[::-1]
    return o


def ink(c, p, w, seed=0, ends=(1, 1), out=0, press=None, color="ink", a=1., second=None):
    """One line of the brush. out: 1 or -1, on which side of the line there is air (1: right hand of somebody who walks up the picture along it is ... see `side`)."""
    p = np.asarray(p, float)
    if len(p) < 2 or length(p) < 1.5:
        return
    w = w * style.S.line
    second = (style.S.second if w > 2.1 else 0) if second is None else second
    if second:
        u, x, y, nx, ny = pen._even(p, 8)
        k = w * (.12 + .85 * noise(u / (w * 17) + seed * 3.7, 2))
        c.drawPath(pen.path(nib(np.stack([x + nx * k, y + ny * k], 1), w * .8, seed + 31, (1.2, 1.2), out, press, style.S.rough * 1.4)), pen.solid(color, a * second))
    c.drawPath(pen.path(nib(p, w, seed, ends, out, press, style.S.rough)), pen.solid(color, a))


# ------------------------------------------------------------------ the pose, as it is drawn
class Limb:
    """A piece of arm or leg in the picture. s: 0 where it begins, 1 where it ends. o: units to the side. side 1: to the left of its way, -1: to the right."""
    def __init__(self, f, A, B):
        self.f, self.A, self.B = f, np.asarray(A, float), np.asarray(B, float)
        self.a, self.b, self.ka, self.kb = f.at(A), f.at(B), f.size(A), f.size(B)
        v = self.b - self.a
        self.d = float(np.hypot(*v)) + 1e-6
        self.way = v / self.d
        self.n = left_of(self.way)
        self.long = float(np.linalg.norm(self.B - self.A)) / f.r.unit
        x = unit(f.r.C @ (self.B - self.A))
        ray = unit(f.r.C @ (f.r.eye - (self.A + self.B) / 2))
        self.us = float(x @ ray)                               # 1: it comes straight to us, -1: it goes away
        self.ring = float(x @ unit(ray - [0, LIFT, 0]))        # the same for the rings round it
        self.seen = self.d / (self.long * (self.ka + self.kb) / 2)

    def k(self, s):
        return self.ka + (self.kb - self.ka) * np.asarray(s, float)

    def pt(self, s, o=0., side=1):
        s, o = np.asarray(s, float), np.asarray(o, float)
        return self.a + self.way * (self.d * s)[..., None] + self.n * (side * o * self.k(s))[..., None]

    def back(self, u):
        """u units before its end, as s."""
        return 1 - np.asarray(u, float) / self.long

    def arc(self, s, r, a=0., b=1., slant=0., least=.10, n=13):
        """The ring round it at s, the half that we see, from a to b (0: side 1, 1: side -1). slant: units by which side 1 lies further along."""
        t = np.linspace(a, b, n) * math.pi
        q = self.ring if abs(self.ring) > least else math.copysign(least, self.ring)
        k = float(self.k(s))
        return self.pt(s) + k * (np.outer(r * np.cos(t), self.n) + np.outer(slant * np.cos(t) * self.seen - r * q * np.sin(t), self.way))


def sight(rig, X):
    """The camera as it meets the place X: rows right, down (in the picture) and to us, for directions of the room. Somebody who has walked out of the middle of the
    picture is seen from another side than the axis of the camera tells: after three metres of a walk these are 27 degrees."""
    q = rig.C @ (np.asarray(X, float) - rig.eye)
    return np.stack([rig.C[0] - q[0] / q[2] * rig.C[2], rig.C[1] - q[1] / q[2] * rig.C[2], unit(rig.eye - X)])


class Figure:
    """The joints of the rig in the picture, with the line of action pushed a little."""
    def __init__(self, rig, seed=None):
        self.r, self.seed = rig, 0 if seed is None else int(seed)
        self.k, self.C = rig.k, sight(rig, rig.P["spine01"])
        self.P, self.G = push(rig)
        self.tuck = {}                                         # {side: (heights from the neck down, points)}: where a shoulder looks out, the edge of the trunk is taken in under it
        self.trunk()

    # -- into the picture
    def at(self, X):
        return self.r.see(X)

    def size(self, X):
        return float(self.r.f / self.r.far(X)[0] * self.r.unit)

    def way(self, v):
        """A direction of the room: right and down in the picture, towards us."""
        return self.C @ np.asarray(v, float)

    def far(self, *names):
        """How far away these joints are, in metres along the line of sight."""
        return float(np.mean([(self.r.eye - self.P[n]) @ self.C[2] for n in names]))

    def m(self, u):
        return u * self.r.unit

    # -- the trunk: rings along a bent axis
    ROWS = np.array([                                          # height 0 hem .. 1 neck: half width, depth to the front, depth to the back
        (.000, 43, 31, 27), (.080, 45, 34, 28), (.100, 51.5, 41, 30.5), (.18, 54.5, 45.5, 30), (.32, 53, 44.5, 26.5), (.48, 48, 42, 28),
        (.64, 43, 40.5, 33), (.74, 40, 38.5, 35.5), (.82, 37, 34.5, 35), (.90, 32, 29, 31), (.95, 28, 26, 26.5), (1.0, 22, 20, 21)])

    def trunk(self):
        P, G = self.P, self.G
        self.hips = (P["upperleg01.L"] + P["upperleg01.R"]) / 2
        x, y, z = np.eye(3)
        g0, g1 = G["root"], G["spine01"]
        self.up0, self.up1, self.l0, self.l1 = g0 @ z, g1 @ z, g0 @ x, g1 @ x
        self.A0, self.A1 = self.hips - self.up0 * self.m(13), P["neck01"] - self.up1 * self.m(2)
        self.long = np.linalg.norm(self.A1 - self.A0)
        t = self.T = np.linspace(-.08, 1.12, 49)               # everything about the rings that the drawing asks for again and again, once and in the picture
        c, l, f = self.frame(t)
        S, F, B = self.row(t)
        e = 20 * self.r.unit
        L, D = ((self.flat(c, v * e) - self.flat(c, -v * e)) / 40 for v in (l, f))
        v = unit(self.C[2] + LIFT * -self.C[1])
        a, b = (l @ v) / S, f @ v
        look = np.degrees(np.unwrap(np.arctan2(b / np.where(b > 0, F, B), a)))
        self.table = np.column_stack([self.flat(c, 0 * l), L, D, S, F, B, look])

    def ask(self, t):
        x = np.clip((np.asarray(t, float) + .08) / 1.2 * 48, 0, 47.999)
        i = x.astype(int)
        w = (x - i)[..., None]
        return self.table[i] * (1 - w) + self.table[i + 1] * w

    def axis(self, t):
        t = np.asarray(t, float)[..., None]
        a, b, L = self.A0, self.A1, self.long
        u, v = self.up0 * L * .9, self.up1 * L * .9
        return a * (2 * t ** 3 - 3 * t ** 2 + 1) + u * (t ** 3 - 2 * t ** 2 + t) + b * (3 * t ** 2 - 2 * t ** 3) + v * (t ** 3 - t ** 2)

    def frame(self, t):
        """(middle, to the person's left, to the front) at height t."""
        t = np.asarray(t, float)
        e = 1e-3
        up = unit(self.axis(t + e) - self.axis(t - e))
        w = ease(0, 1, t)[..., None]
        l = self.l0 * (1 - w) + self.l1 * w
        l = unit(l - (l * up).sum(-1, keepdims=True) * up)
        return self.axis(t), l, np.cross(l, up)

    def row(self, t):
        return [np.interp(t, self.ROWS[:, 0], self.ROWS[:, i]) for i in (1, 2, 3)]

    def flat(self, c, q):
        """A spot q (metres) beside the middle c of a ring, in the picture. Rings are seen a little from above."""
        p = np.array(self.r.see(c + q))
        p[..., 1] += LIFT * (q @ self.C[2]) / self.r.unit * self.k
        return p

    def skin(self, t, phi, grow=0.):
        """A spot on the trunk: height t, phi degrees round it (0 the person's left, 90 in front) -> the picture."""
        phi = np.radians(np.asarray(phi, float))
        q, x, y = self.ask(t), np.cos(phi), np.sin(phi)
        x, y = (q[..., 6] + grow) * x, (np.where(y > 0, q[..., 7], q[..., 8]) + grow) * y
        return q[..., 0:2] + q[..., 2:4] * x[..., None] + q[..., 4:6] * y[..., None]

    def facing(self, t):
        """phi of the spot at height t that looks at us."""
        return self.ask(t)[..., 9]

    def rim(self, t, side):
        """The edge of the trunk in the picture at height t. side 1: right in the picture, -1: left."""
        if side in self.tuck and t >= self.tuck[side][0][-1]:
            T, p = self.tuck[side]
            return np.array([np.interp(-t, -T, p[:, 0]), np.interp(-t, -T, p[:, 1])])
        return self.skin(t, self.facing(t) - 90 * side)

    def axis2(self, t):
        """The middle of the trunk in the picture."""
        return self.ask(t)[..., :2]

    def belt(self, t, a=-1., b=1., n=25):
        """The visible half of the ring at height t, from a to b (-1 left edge in the picture, 1 right edge)."""
        return self.skin(np.full(n, float(t)), self.facing(t) - 90 * np.linspace(a, b, n))

    def spot(self, t, u, grow=0.):
        """A place on the visible side of the trunk: height t, u from -1 (left edge in the picture) to 1 (right edge)."""
        t = np.asarray(t, float)
        return self.skin(t, self.facing(t) - 90 * np.asarray(u, float), grow)

    def ring(self, h, R, a=-1., b=1., n=25):
        """A ring round the neck, for a collar: h units over the root of the neck; it lies 12 degrees lower in front. a, b as in belt, beyond 1 it goes on behind."""
        l, up = self.l1, self.up1
        f = np.cross(l, up)
        c = self.P["neck01"] + up * self.m(h - 3.) + f * self.m(3.)
        y = .93 * f - .21 * up
        L, Y, U = (self.flat(c, v * self.m(9)) - self.flat(c, -v * self.m(9)) for v in (l, y, up))
        phi = math.atan2(float(Y @ left_of(U)), float(L @ left_of(U))) + math.pi / 2 * (1 - np.linspace(a, b, n))      # from the outermost point at the right in the picture round to that at the left
        q = R * (np.outer(np.cos(phi), l) + np.outer(np.sin(phi), y))
        return self.flat(c, q * self.r.unit)


def push(rig):
    """The pose as a cartoonist sees it. The hip goes further to the side where it already is, over the leg that carries; the other knee gives way;
    shoulders and hips tilt more against each other; the shoulders slope, hanging elbows stand off the belly. Hands and feet stay where the stage put them.
    -> (P, G), copies."""
    P, G, U = dict(rig.P), dict(rig.G), rig.unit
    right, down, us = rig.C
    C = sight(rig, P["spine01"])
    flat = lambda v: C[:2] @ v / U                             # units in the picture
    hips, neck, front = (P["upperleg01.L"] + P["upperleg01.R"]) / 2, P["neck01"], G["spine01"] @ np.array([0, -1., 0])
    side = float(front @ C[0])
    thighs = [unit(P["lowerleg01" + e] - P["upperleg01" + e]) for e in (".L", ".R")]
    stands = float(np.prod([ease(.45, .85, -(q @ G["root"][:, 2])) for q in thighs]))
    far = [abs(flat(P["foot" + e] - hips)[0]) for e in (".L", ".R")]
    calm = stands * float(ease(75, 45, abs(flat(P["foot.L"] - P["foot.R"])[0]))) * float(ease(16, 6, abs(P["foot.L"][2] - P["foot.R"][2]) / U))      # stands on both feet, does not walk
    w = np.exp(-np.array(far) / 16) + .02
    w = w / w.sum()                                            # how much each leg carries
    feet = P["foot.L"] * w[0] + P["foot.R"] * w[1]
    a, b = flat(neck - hips), flat(feet - hips)
    t = float(np.clip(-a[1] / (b[1] - a[1]), 0, 1)) if b[1] - a[1] > 30 else 0.
    off = -(a[0] + (b[0] - a[0]) * t)                          # how far the hip stands beside the line from neck to foot
    over = flat(P["foot.L"] - P["foot.R"])[0] * (w[0] - w[1]) * .16
    hip = float(np.clip(.6 * off + over * calm, -11, 11)) * stands + 7. * side * calm
    lean = float(np.clip(.12 * a[0], -7, 7)) * (1 - .6 * calm) - .35 * hip * calm
    def turned(q):
        c, s = math.cos(q), math.sin(q)
        return c * (np.outer(right, right) + np.outer(down, down)) + s * (np.outer(down, right) - np.outer(right, down)) + np.outer(us, us)

    def tilt(l, r):
        q = flat(l - r)
        q = q if q[0] >= 0 else -q
        return math.atan2(q[1], q[0]) * float(ease(8, 26, q[0]))
    sway = .05 * (w[0] - w[1]) * calm * (1 if flat(P["upperleg01.L"] - P["upperleg01.R"])[0] >= 0 else -1)      # the hip is higher over the leg that carries
    R0 = turned(float(np.clip(.8 * tilt(P["upperleg01.L"], P["upperleg01.R"]) - sway, -.15, .15)) * stands)
    R1 = turned(float(np.clip(.7 * tilt(P["upperarm01.L"], P["upperarm01.R"]) + .8 * sway, -.15, .15)))
    for n in ("root", "spine05", "spine04", "pelvis.L", "pelvis.R", "upperleg01.L", "upperleg01.R"):
        P[n] = hips + R0 @ (P[n] - hips) + right * hip * U
    for n in ("spine01", "neck01", "neck02", "neck03", "head", "clavicle.L", "clavicle.R", "shoulder01.L", "shoulder01.R", "upperarm01.L", "upperarm01.R"):
        P[n] = neck + (R1 @ (P[n] - neck) if n[:4] in ("clav", "shou", "uppe") else P[n] - neck) + right * lean * U
    G["root"], G["spine01"] = R0 @ G["root"], R1 @ G["spine01"]
    up, left = G["spine01"][:, 2], G["spine01"][:, 0]
    for i, (e, sg) in enumerate(((".L", 1), (".R", -1))):
        q = unit(P["lowerarm01" + e] - P["upperarm01" + e])
        low = float(ease(.3, .95, -(q @ up)))
        P["upperarm01" + e] = P["upperarm01" + e] - up * (9. * low + 1.) * U - left * sg * 1.5 * U
        P["lowerarm01" + e] = P["lowerarm01" + e] + .45 * (P["upperarm01" + e] - rig.P["upperarm01" + e]) + (left * sg * 4.5 - front * 2.) * low * U
        ahead = G["lowerleg01" + e] @ np.array([0, -1., 0])
        give = float(ease(.62, .30, w[i])) * calm              # the leg that rests
        P["lowerleg01" + e] = P["lowerleg01" + e] + .45 * (P["upperleg01" + e] - rig.P["upperleg01" + e]) + (ahead * 7. * give + left * sg * (3. * give + 1.5)) * U * stands
    return P, G


# ------------------------------------------------------------------ what a layer is made of
def dark_edge(n):
    """Where on a round form the shade begins. n: a normal of its way. -> (1: the side of n is away from the light, -1: the other; part of the half width)."""
    a = -float(n @ LIGHT)
    a, s = abs(a), 1 if a >= 0 else -1
    return s, math.sin(math.acos(.32 / math.sqrt(.36 + .64 * a * a)) - math.atan2(.8 * a, .6))


def swing(a, b, v):
    """v, carried along when a is turned to b on the shortest way."""
    c, k = np.cross(a, b), max(1 + float(a @ b), .06)
    return v + np.cross(c, v) + np.cross(c, np.cross(c, v)) / k


def hull(*ps):
    """A tight skin round points."""
    import cv2
    q = cv2.convexHull(np.vstack(ps).astype("f4"))[:, 0].astype(float)
    return even(np.vstack([q, q[:1]]), 2.)[:-1]


def disc(p, r, k=1., n=24):
    t = np.linspace(0, 2 * math.pi * (1 - 1 / n), n)
    return np.stack([p[0] + r * k * np.cos(t), p[1] + r * k * np.sin(t)], 1)


def bow(a, b, tip, corner, ra, rb, lo, hi, reach):
    """The outline round an elbow or a knee. a, b: the limbs before and after it. Each side gets three points for either limb; on the outer side of the bend both
    limbs have the same three, so their lines meet in one corner. -> {side: (points of a, points of b, how much this is the outer side)}"""
    q, turn, out = (tip - a.b) / (reach * a.kb), float(b.way @ a.n), {}
    for s in (1, -1):
        lean = s * float(q @ a.n + q @ b.n) / 2
        w, one = float(ease(lo, hi, lean)), float(ease(.03, .30, max(lean, -s * turn)))
        p, r = [a.pt(x, ra, s) for x in (.95, 1., 1.05)], [b.pt(x, rb, s) for x in (-.04, 0., .05)]
        m = [p[0], unit(p[1] + r[1] - 2 * a.b) * (ra + rb) / 2 * a.kb + a.b, r[2]]
        out[s] = [lerp(lerp(x, y, one), z, w) for x, y, z in zip(p, m, corner)], [lerp(lerp(x, y, one), z, w) for x, y, z in zip(r, m, corner)], max(w, one)
    return out


def bridge(a, b, r):
    """The spot in a joint through which the edge of the shade goes, if the shade stays on the same side of both limbs; else None."""
    (d1, x1), (d2, x2) = dark_edge(a.n), dark_edge(b.n)
    m, n = a.n * d1, b.n * d2
    return a.b + unit(m + n) * (x1 + x2) / 2 * r * a.kb if float(m @ n) > .2 else None


def crosses(limb, collar, ra=17., rb=16.):
    """Does this upper arm pass before the collar, or does its shoulder grow out from under it? A thick collar lies over the shoulder, so its outline is cut out of a sleeve that is painted after the body.
    But not out of an arm that is raised before the neck, or the ribs of the collar lie across the sleeve:
        if not figure.crosses(limb, collar): c.clipPath(figure.poly(collar), sk.ClipOp.kDifference, True)
    Yes, when the arm comes towards us, most of what it covers of the collar lies under the half next to the elbow, and the elbow is no lower than the edge of the collar. That a shoulder is nearer to us
    than the collar does not count: there the collar stays whole. collar: its outline in the picture. ra, rb: half the width of the sleeve at shoulder and elbow."""
    f, collar = limb.f, np.asarray(collar, float)
    if float(f.way(limb.B - limb.A)[2]) < 34 * f.r.unit or limb.b[1] - collar[:, 1].max() > 12 * f.k:
        return False
    sleeve = [hull(disc(p, r, k), disc(limb.b, rb, limb.kb)) for p, r, k in ((limb.a, ra, limb.ka), (lerp(limb.a, limb.b, .5), (ra + rb) / 2, limb.k(.5)))]
    whole, half = (sum(abs(area(q)) for q in outlines(sk.Op(poly(collar), poly(p), sk.PathOp.kIntersect_PathOp) or sk.Path())) for p in sleeve)
    return whole > 0 and half > .5 * whole


class Part:
    """One layer of the drawing: what is painted, and the lines on it. Widths in head units."""
    def __init__(self, f):
        self.f, self.o = f, f.at(f.P["spine01"])               # the clouds of the paint go with the person

    def coat(self, c, path, color, a=1.):
        q = path if isinstance(path, sk.Path) else poly(path)
        q = sk.Path(q)
        q.offset(-float(self.o[0]), -float(self.o[1]))
        with pen.at(c, float(self.o[0]), float(self.o[1])):
            pen.wash(c, q, color, a)

    def line(self, c, p, w, seed, ends=(1, 1), out=0, press=None, color="ink", a=1., second=None):
        ink(c, p, w * self.f.k, seed + self.f.seed, ends, out, press, color, a, second)

    def seen(self, c, p, w, seed, under=(), into=(), reach=0., ends=(1, 1), out=0, press=None, color="ink", a=1., slack=.6):
        """A line, cut where nearer forms hide it."""
        for i, (q, s, e) in enumerate(cut(p, under, into, reach * self.f.k, slack)):
            self.line(c, q, w, seed + 5 * i, (.35 if s and not reach else ends[0], .35 if e and not reach else ends[1]), out, press, color, a)

    def fold(self, c, p, wide, side, seed, dark, light=None, w=1.15, inked=(0, .82), full=.3, glow=.5):
        """A fold: from where the cloth is pulled it runs out. A wedge of shade beside the line (side 1: right hand of a line that goes down... see left_of), a light edge on the other."""
        p, k = even(p, 1.8 * self.f.k), self.f.k
        u = np.linspace(0, 1, len(p))
        g = np.gradient(p, axis=0)
        n = unit(np.stack([-g[:, 1], g[:, 0]], 1)) * side
        h = np.where(u < full, .35 + .65 * np.sin(u / full * math.pi / 2), np.cos((u - full) / (1 - full) * math.pi / 2) ** .8) * wide * k
        self.coat(c, np.vstack([p, (p + n * h[:, None])[::-1]]), dark)
        if light:
            self.line(c, part_of(p - n * 1.15 * k, .06, .70), 1.0, seed + 3, (1, 2), color=light, a=glow)
        if inked:
            self.line(c, part_of(p, *inked), w, seed, (.4, 2.4))

    def dab(self, c, p, w, color, seed, a=.9):
        """Light, laid on with a full brush in two or three pieces."""
        x = [0, .42 + .1 * rnd(seed, 1), .50 + .1 * rnd(seed, 1), .80 + .08 * rnd(seed, 2), .86 + .08 * rnd(seed, 2), 1.]
        for i in (0, 2, 4):
            if x[i + 1] - x[i] > .05:
                self.line(c, part_of(p, x[i], x[i + 1]), w * (1, .8, .5)[i // 2], seed + i, (.5, .9), color=color, a=a, second=0)

    def dry(self, c, p, w, color, seed, a=.8, hairs=5):
        """A nearly dry brush: hairs that begin and end where they like."""
        p = even(p, 2 * self.f.k)
        g = np.gradient(p, axis=0)
        n = unit(np.stack([-g[:, 1], g[:, 0]], 1))
        for i in range(hairs):
            o = (i / max(hairs - 1, 1) - .5) * w + .3 * (rnd(seed, i) - .5)
            x, y = .28 * rnd(seed, i, 1), 1 - .32 * rnd(seed, i, 2)
            self.line(c, part_of(p + n * o * self.f.k, x, y), .55 + .5 * rnd(seed, i, 3), seed + i, (.8, 1.4), color=color, a=a, second=0)


# ------------------------------------------------------------------ stand-ins, and where the head belongs
def mitten(f):
    """A hand to stand in for the real one."""
    def hand(c, x):
        e = "." + x
        P = f.r.P
        o = P["wrist" + e]
        ps = []
        for i in range(1, 6):
            q = [o] + [P[f"finger{i}-{j}{e}"] for j in (1, 2, 3)]
            q = np.array(q)
            q = o + (q - o) * 1.25
            p = f.at(q)
            r = 5.2 * f.size(o)
            for a, b in zip(p[:-1], p[1:]):
                ps.append(pen.path(pen.ell(*b, r)))
                v = unit(b - a) * r
                n = left_of(v)
                ps.append(poly(np.array([a + n, b + n, b - n, a - n])))
        b = sk.OpBuilder()
        for p in ps:
            b.add(p, sk.PathOp.kUnion_PathOp)
        path = b.resolve()
        pen.wash(c, path, "skin")
        line = pen.solid("ink")
        line.setStyle(sk.Paint.kStroke_Style)
        line.setStrokeWidth(1.6 * f.k)
        c.drawPath(path, line)
    return hand


def neck(rig, f=None):
    """Where the head belongs: at (its middle in the picture), turn, nod, tilt in degrees, k points for one head unit."""
    f = f or Figure(rig)
    T = rig.turn("head")
    up = -T[:, 1]                                              # the way to the crown. As one holds a flat drawing: first turned round its own neck, then nodded to us, then tilted in the picture.
    t = math.atan2(up[0], -up[1])                              # In any other order a head that is seen from the side gets a large nod and a large tilt that cancel each other
    a = math.asin(float(np.clip(up[2], -1, 1)))
    side = np.array([math.cos(t), math.sin(t), 0.])            # to the right in the tilted drawing
    ahead = np.cross(side, up)
    b = math.atan2(float(T[:, 2] @ side), float(T[:, 2] @ (ahead if ahead[2] > 0 else -ahead)))
    k = f.size(f.P["head"])
    at = f.at(f.P["head"]) + k * (T @ np.array([0, -25., 5. - 4. * abs(math.sin(b))]))[:2]
    return dict(at=(float(at[0]), float(at[1])), turn=math.degrees(b), nod=math.degrees(a), tilt=math.degrees(t), k=k)


def oval(rig):
    """A head to stand in for the real one."""
    n = neck(rig)

    def head(c):
        with pen.at(c, *n["at"], n["k"], n["tilt"]):
            pen.wash(c, pen.ell(0, 0, 41, 50), "skin")
            pen.outline(c, pen.ell(0, 0, 41, 50), 1.8)
            x, y = 41 * math.sin(math.radians(n["turn"])), 50 * math.sin(math.radians(n["nod"]))
            if abs(n["turn"]) < 100:
                pen.ink(c, np.array([(x, y - 14), (x * 1.2, y + 4), (x, y + 6)]), 1.6)
                for q in (-14, 14):
                    pen.wash(c, pen.ell(x * .9 + q * math.cos(math.radians(n["turn"])), y - 10, 3, 5), "ink")
    return head


# ------------------------------------------------------------------ a plain person
class Tube(Part):
    """An arm or a leg in smooth cloth. joints: root, elbow or knee, end. r: half its width at these three, in head units. arm: "L" or "R", then it grows out of the shirt:
    its outer line comes from the collar over the shoulder, its inner one out of the armpit, and there is no line between sleeve and shirt. trunk: the shape of the shirt."""
    def __init__(self, f, joints, r, color, seed, arm=None, trunk=None):
        super().__init__(f)
        self.color, self.no, (ra, rb, rc) = color, seed, r
        A, B, C = (f.P[n] for n in joints)
        u, v = self.u, self.v = Limb(f, A, B), Limb(f, B, C)
        self.bend = math.degrees(math.acos(float(np.clip(unit(B - A) @ unit(C - B), -1, 1))))
        w, r = float(ease(20, 70, self.bend)), rb * (1 + .3 * float(ease(20, 75, self.bend)))
        tip = f.at(B - unit(unit(A - B) + unit(C - B)) * f.m(r)) if self.bend > 6 else u.b      # the elbow points away from the bend
        way = lambda l: l.way * min(1., l.seen * 1.3) * f.k
        joint = bow(u, v, tip, (tip - way(u) * (2 + 7 * w), lerp(tip, u.b, .12 * w), tip + way(v) * (2 + 6 * w)), rb, rb, .05, .72, r)
        self.edges, self.shapes, self.yoke, outer = [], [], None, 0
        if arm:
            sg, d = 1 if arm == "L" else -1, unit(B - A)
            up = float(ease(.15, .60, d @ f.up1))              # a raised arm: now its other side goes to the collar
            out = unit(swing(-f.up1, d, f.l1 * sg)) * (1 - up) + unit(f.P["neck01"] + f.up1 * f.m(14) - A) * up
            out = f.way(unit(out - d * (out @ d)))[:2]
            outer, aside = 1 if float(out @ u.n) > 0 else -1, float(ease(.15, .60, abs(out @ u.n)))      # aside 0: we look straight at this shoulder
            neck, ball = f.skin(.98, 0 if arm == "L" else 180), u.a + (u.n * outer * .72 - u.way * .62) * ra * 1.04 * u.ka
            self.trunk, self.round = trunk, up > .25 or u.seen < .6 or aside < .8      # raised, or pointing at us: the shoulder is a round of its own
            aside *= not self.round
            over = [u.pt(.04, ra * .9, outer) if self.round else neck, lerp(u.pt(.10, ra * .97, outer), ball, aside), u.pt(.22, ra * 1.05, outer)]
            up_out = left_of(unit(ball - neck)); up_out = up_out * (1 if up_out @ (u.n * outer - u.way) > 0 else -1)
            root = neck if self.round else neck - up_out * 4.5 * f.k          # the paint of a shoulder stays inside the line that runs over it
            self.yoke, self.root = (hull(disc(root, 4, f.k), disc(u.a, ra * q, u.ka)) for q in (1.02 if self.round else .95, 1.08))      # paint without a line: here sleeve and shirt are one cloth
        for l, a, b in ((u, ra, rb), (v, rb, rc)):
            if l.seen < .6:                                    # it comes to us or goes away: a round over a round
                q = hull(disc(l.a, a, l.ka), disc(l.b, b, l.kb))
                self.edges.append([np.vstack([q, q[:1]])])
            else:                                              # one side straight, the other a little fuller
                full = {s: 1.08 if s * l.n[0] > 0 else .98 for s in (1, -1)}
                pts = {s: [l.pt(.0, a, s), l.pt(.35, lerp(a, b, .35) * full[s], s), l.pt(.75, lerp(a, b, .75), s), *joint[s][0]] if l is u else [*joint[s][1], l.pt(.35, lerp(a, b, .35) * full[s], s), l.pt(1., b, s)] for s in (1, -1)}
                if l is u and arm:
                    pts[outer][:1], pts[-outer][:2] = over, [u.pt(.26, ra * .95, -outer), u.pt(.42, lerp(ra, rb, .45), -outer)]
                self.edges.append([run(*pts[1]), run(*pts[-1])])
                q = np.vstack([self.edges[-1][0], l.arc(1., b) if l is v else pts[1][-1:], self.edges[-1][1][::-1]])
            self.shapes.append(q)

    def cuff(self, c):
        """What one sees inside the sleeve, when it opens towards us. Before the hand."""
        if self.v.ring > .06:
            e = self.v.arc(1., self.v_end())
            self.coat(c, np.vstack([e, 2 * self.v.pt(1.) - e]), mix(self.color, "ink", .55))

    def paint(self, c):
        f, k = self.f, self.f.k
        if self.yoke is not None:
            self.coat(c, self.yoke, self.color)
        for l, q in zip((self.u, self.v), self.shapes):
            self.coat(c, q, self.color)
            d, x = dark_edge(l.n)
            with pen.inside(c, poly(q)):                       # the dark side: one shape with a clear edge
                self.coat(c, np.vstack([run(l.pt(-.2, 20 * x, d), l.pt(.3, 13 * x, d), l.pt(.8, 15 * x, d), l.pt(1.3, 17 * x, d)), [l.pt(1.3, 60, d), l.pt(-.2, 60, d)]]), tone(self.color, -1))
        up, low = self.shapes
        for i, p in enumerate(self.edges[0]):
            self.seen(c, p, 2., self.no + i, under=[low], into=[self.root] if self.yoke is not None and self.round else (), ends=(.4, .5))
        if self.yoke is not None:                              # whatever of it looks out of shirt and sleeve gets a line of its own
            for i, (p, *_) in enumerate(cut(np.vstack([self.yoke, self.yoke[:1]]), [low], [self.trunk, up])):
                if length(p) > 6 * k:
                    self.line(c, p, 2., self.no + 12 + i, (.5, .5))
        for i, p in enumerate(self.edges[1]):
            self.seen(c, p, 2., self.no + 3 + i, into=[up] if self.bend < 60 else (), reach=7., ends=(.5, .2))
        if self.v.seen > .6:
            self.line(c, self.v.arc(1., self.v_end()), 1.8, self.no + 6, (.2, .2))
        if self.bend > 35 and min(self.u.seen, self.v.seen) > .6:      # cloth is pressed together inside the bend
            s = 1 if float(self.v.way @ self.u.n) > 0 else -1
            for i, (a, b) in enumerate(((.02, 3), (.13, 7))):
                p, q = self.v.pt(a, 13, s), self.v.pt(a + .10, b - 6, s)
                self.fold(c, run(p, lerp(p, q, .5) + self.v.way * 2.4 * k, q), 2.6, -s, self.no + 8 + i, tone(self.color, -1))

    def v_end(self):
        a, b = self.edges[1][0][-1], self.edges[1][-1][-1]
        return float(np.hypot(*(a - b))) / 2 / self.v.kb


class Shirt(Part):
    """The trunk, and the neck in its collar."""
    def __init__(self, f, color, head):
        super().__init__(f)
        self.color, self.head = color, head
        T = (1., .95, .88, .76, .60, .42, .25, .10, .0)
        self.left, self.right = (run(*[f.rim(t, s) for t in T]) for s in (-1, 1))
        self.shape = np.vstack([self.left, f.belt(0.), self.right[::-1]])
        self.front = []                                        # shapes of the arms before it: its outline is cut there

    def paint(self, c):
        f, k, h = self.f, self.f.k, self.head
        a, b = f.ring(1., 17.), np.asarray(h["at"], float)
        throat = hull(f.ring(3., 13.5), disc(lerp(f.at(f.P["neck01"]), b, .62), 12.5, k))
        self.line(c, np.vstack([self.left[:1], self.right[:1]]), 4., 70, (.3, .3))      # the edge of the shirt beside the neck. Neck and shirt cover the rest of this line
        self.coat(c, throat, "skin")
        self.line(c, np.vstack([throat, throat[:1]]), 1.8, 61)
        self.coat(c, self.shape, self.color)
        d, x = dark_edge(unit(f.belt(.5)[-1] - f.belt(.5)[0]))
        with pen.inside(c, poly(self.shape)):
            edge = run(*[f.spot(t, d * u) for t, u in ((1.05, .2), (.85, .52), (.62, .40), (.40, .56), (.18, .46), (-.05, .6))], hard=(2, 4))
            self.coat(c, np.vstack([edge, [f.spot(-.05, d) + [d * 40 * k, 0], f.spot(1.05, d) + [d * 40 * k, 0]]]), tone(self.color, -1))
        for i, p in enumerate((self.left, self.right)):
            self.seen(c, p, 2.1, 63 + i, under=self.front, ends=(.8, .3), out=(1, -1)[i])
        self.line(c, f.belt(0.), 2., 66, (.3, .3))
        self.line(c, f.belt(.05, -.9, .8), .9, 67, (.6, 1.2), second=0)
        self.line(c, a, 3.6, 68, (.5, .5))


def shoe(f, x):
    """-> its outline. It turns with the bones of the foot: heel, instep and ball with one, the toes with the other."""
    J, T, P, G, e = f.r.J, f.r.T, f.r.P, f.r.G, "." + x
    out = []
    for bone, (a, back, up), r in (("foot", (J["foot" + e], .035, 7.), 9.), ("foot", (J["foot" + e], -.01, 14.), 11.), ("foot", (J["toes" + e], 0., 8.), 10.5), ("toes", (T["toes" + e], -.02, 6.5), 8.5)):
        at = np.array([a[0], a[1] + back, f.m(up)])            # at rest: y goes backwards, the floor is 0
        X = P[bone + e] + G[bone + e] @ (at - J[bone + e])
        out.append(disc(f.at(X), r, f.size(X)))
    return hull(*out)


def plain(rig, seed=0, shirt="wool", trousers="wool2", shoes="wood2", hand=None, head=None):
    """The simplest person that is drawn with these tools. -> [(name, draw), ...], back to front: legL, legR, body, armL, armR, head. hand: draw(c, "L"), head: draw(c), instead of the stand-ins."""
    f = Figure(rig, seed)
    hand, body = hand or mitten(f), Shirt(f, shirt, neck(rig, f))
    legs = {x: Tube(f, (f"upperleg01.{x}", f"lowerleg01.{x}", f"foot.{x}"), (25., 18.5, 17.), trousers, 10 if x == "L" else 25) for x in "LR"}
    arms = {x: Tube(f, (f"upperarm01.{x}", f"lowerarm01.{x}", f"wrist.{x}"), (17., 14., 11.), shirt, 40 if x == "L" else 80, x, body.shape) for x in "LR"}

    def leg(c, x):
        q = shoe(f, x)
        body.coat(c, q, shoes)
        body.line(c, np.vstack([q, q[:1]]), 2., 33)
        legs[x].paint(c)

    def arm(c, x):
        v = arms[x].v
        if v.us > 0 and v.seen < .6:                           # the arm comes to us: the hand lies before the sleeve
            arms[x].paint(c), hand(c, x)
        else:                                                  # else it comes out of the cuff
            arms[x].cuff(c), hand(c, x), arms[x].paint(c)
    middle = f.far("spine02", "spine03")
    behind = {x: f.far("lowerarm01." + x, "wrist." + x, "upperarm01." + x) - middle > .06 for x in "LR"}
    body.front = [q for x in "LR" if not behind[x] for q in arms[x].shapes]
    order = [("leg" + x, lambda c, x=x: leg(c, x)) for x in sorted("LR", key=lambda x: -f.far("lowerleg01." + x, "foot." + x))]
    arm_of = lambda x: ("arm" + x, lambda c: arm(c, x))
    over = {x: float(np.hypot(*(f.at(f.P["wrist." + x]) - np.asarray(body.head["at"])))) < 75 * f.k for x in "LR"}      # a hand at the face lies over the head
    return ([arm_of(x) for x in "LR" if behind[x]] + order + [("body", body.paint)] + [arm_of(x) for x in "LR" if not behind[x] and not over[x]]
            + [("head", head or oval(rig))] + [arm_of(x) for x in "LR" if not behind[x] and over[x]])


# ------------------------------------------------------------------ what a chart brings to sit on
def furniture(c, things, w=5.):
    """The seats and tables of a chart, painted. things: from the back to the front, each a dict(colour, faces=[[x, y, x, y, ...], how much light falls on it, -1 to 1]). w: the brush, in points of a take.
    In people/NAME.py:   from toon.figure import furniture"""
    for n, q in enumerate(things):
        edges = {}
        for j, (p, light) in enumerate(q["faces"]):
            v = np.reshape(p, (-1, 2))
            face = pen.Shape(v, [1] * len(v), True)
            pen.wash(c, face, tone(q["colour"], -.9 if light < .5 else .5))
            if light >= .5:                                    # the top: one broad pull of the brush along the longer side
                middle, a, b = v.mean(0), (v[0] + v[3]) / 2, (v[1] + v[2]) / 2
                off, way = (v[3] - v[0]) * .22, b - a
                with pen.inside(c, face):
                    pen.wash(c, pen.Shape([a + off + way * .08, middle + off * .6, b + off - way * .16, b + off * 1.7 - way * .3, middle + off * 1.5, a + off * 1.8 + way * .12], None, True), tone(q["colour"], 1.1))
            for a, b in zip(v, np.roll(v, -1, 0)):
                edges.setdefault(tuple(sorted((tuple(a), tuple(b)))), []).append(j)
        for i, ((a, b), faces) in enumerate(edges.items()):    # an edge between two faces is thinner than the outline
            a, b = np.array(a), np.array(b)
            way = (b - a) / (np.linalg.norm(b - a) + 1e-6)
            bow = np.array([-way[1], way[0]]) * (1.2 if i % 2 else -.9)
            pen.ink(c, pen.Shape([a - way * 1.5, (a + b) / 2 + bow, b + way * 2.]), w * (1. if len(faces) == 1 else .7), seed=31 + 7 * n + i)
