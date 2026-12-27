"""Small things that live in a place: smoke, steam, a flame, a fire, birds far away, the second hand of a clock, and what a gust drives over the ground.

They are drawn like the other effects: flat shapes, a new drawing on every second picture, the same on every print. places.py puts them where a plan has a chimney, a cup, a candle ...
Every one is quiet: small, close to the colour behind it, and never in step with its neighbour."""
import math

import numpy as np
import skia as sk

USUAL = dict(smoke=dict(size=11., frames=None, colour="e4e6e6", dark="c3c8cd", line=None, slant=.5, alpha=.72),
             steam=dict(size=.9, frames=None, colour="ffffff", dark=None, line=None, slant=.1, alpha=.34),
             flame=dict(size=.17, frames=None, colour="fff0b4", dark="ff9f38", line=None, slant=0., alpha=1.),
             fire=dict(size=1.7, frames=None, colour="ffe394", dark="c9482a", line=None, slant=0., alpha=1.),
             birds=dict(size=1., frames=None, colour="4a5563", dark=None, line=None, amount=5, alpha=.8),
             iris=dict(size=1.3, frames=36, colour="0b090c", dark=None, line=None, alpha=1.),
             tick=dict(size=.5, frames=None, colour="9c3a2c", dark=None, line=None, alpha=1.),
             gust=dict(size=1., frames=None, colour="c8792f", dark="8f4a22", line=None, amount=26, slant=1., alpha=1.))
FIELDS = {"like", "hand", "eye", "high", "shade", "deep", "out", "every"}
SPARE = 2.5                                                    # metres on both sides of the ground of a gust: what runs in and what has run out


def ink(colour, a=1.):
    v = int(colour, 16) if isinstance(colour, str) else int("%02x%02x%02x" % tuple(int(max(0, min(255, q))) for q in colour), 16)
    return sk.Paint(AntiAlias=True, Color=v | int(round(255 * a)) << 24)


def mix(a, b, k):
    a, b = (np.array([int(q[i:i + 2], 16) for i in (0, 2, 4)], float) for q in (a, b))
    return "%02x%02x%02x" % tuple(int(v) for v in a + (b - a) * k)


def noise(t, own):
    """A slow, uneven swing between -1 and 1 that never repeats soon."""
    return .5 * math.sin(2.1 * t + own) + .3 * math.sin(3.7 * t + 2.3 * own) + .2 * math.sin(6.9 * t + 1.7 * own)


def smoke(e, c, i, r):
    """Puffs come out of the chimney, grow, go with the wind, break up into small ones and are gone."""
    q, (x, y), t = e.row, e.row["at"], i / 12 + 40.
    S, beat, life = q["size"] * e.head, .27, 3.
    lean = q["slant"] * (.55 + .75 * e.blows(i / 12, x))
    whole, lumps = sk.OpBuilder(), []
    for j, a in enumerate((.0, .008, .024, .048, .078, .11)):  # a narrow foot that comes out of the pot: the first puffs do not hang in the air
        whole.add(sk.Path().addCircle(x + S * lean * a ** 1.35 + S * .004 * math.sin(1.9 * j - .8 * i), y - S * .62 * a ** .72, S * (.017 + .24 * a) * (1 + .16 * math.sin(2.3 * j - .9 * i))), sk.PathOp.kUnion_PathOp)
    for n in range(int((t - life) / beat) - 1, int(t / beat) + 1):
        own = np.random.default_rng(e.seed + 7919 * n)
        a = (t - (n + own.uniform(-.3, .3)) * beat) / (life * own.uniform(.75, 1.1))
        if not 0 < a < 1:
            continue
        thin = 1 - max(0., (a - .5) / .5) ** 1.5
        k = S * (.034 + .10 * a ** .9) * own.uniform(.7, 1.15) * thin
        px, py = x + S * lean * a ** 1.35 + S * .045 * a * math.sin(5 * a + 1.3 * n), y - S * .62 * a ** .72 - k * .5
        if k < .012 * S:
            continue
        one = sk.Path().addCircle(px, py, k)
        for _ in range(3):
            u = own.uniform(0, 6.28) + .8 * a
            one = sk.Op(one, sk.Path().addCircle(px + .62 * k * math.cos(u), py + .5 * k * math.sin(u), k * own.uniform(.5, .72)), sk.PathOp.kUnion_PathOp)
        lit = sk.Path(one)
        lit.offset(-.26 * k, -.34 * k)
        if n % 3 == 0:                                         # only a few lumps get a dark side, or it is popcorn
            lumps.append((py, sk.Op(one, lit, sk.PathOp.kDifference_PathOp)))
        whole.add(one, sk.PathOp.kUnion_PathOp)
    if lumps:
        cloud = whole.resolve()
        c.saveLayer(None, ink("000000", q["alpha"]))
        c.drawPath(cloud, ink(q["colour"]))
        c.clipPath(cloud, True)
        for _, d in lumps:
            c.drawPath(d, ink(q["dark"]))
        c.restore()


def steam(e, c, i, r):
    """Thin ribbons that leave the cup, wind upwards and get thin."""
    q, (x, y), t = e.row, e.row["at"], i / 12 + 40.
    S, beat, life = q["size"] * e.head, 1.15, 2.3
    p = ink(q["colour"], q["alpha"])
    p.setMaskFilter(sk.MaskFilter.MakeBlur(sk.kNormal_BlurStyle, max(.02 * S, .6)))
    for n in range(int((t - life) / beat) - 1, int(t / beat) + 1):
        own = np.random.default_rng(e.seed + 7919 * n)
        a = (t - (n + own.uniform(-.25, .25)) * beat) / life
        if not 0 < a < 1:
            continue
        low, high, side, far = max(0., (a - .42) / .58) ** 1.2, min(1., a / .5) ** .8, own.uniform(-.13, .13), own.uniform(.75, 1.)
        s = np.linspace(low, high, 14)
        mid = side * (1 - .4 * s) + (.03 + .10 * s) * np.sin(6.28 * (1.05 * s - .55 * t) + own.uniform(0, 6.28)) + q["slant"] * .5 * s ** 1.6
        wide = .040 * np.sin(np.pi * np.clip((s - low) / max(high - low, .05), 0, 1)) ** .8 * (1 - .45 * s) * min(1., 5 * (1 - a))
        left, right = (np.stack([x + S * (mid + g * wide), y - S * far * s], 1) for g in (-1, 1))
        b = sk.Path()
        b.addPoly([sk.Point(*map(float, v)) for v in np.concatenate([left, right[::-1]])], True)
        c.drawPath(b, p)


def tongue(x, y, w, h, lean):
    """One flame: round below, broadest at a third, a tip that leans and curls back."""
    tip, foot = x + lean * h, y + .10 * h
    p = sk.Path().moveTo(x, foot).cubicTo(x - w * .50, foot, x - w * .62, y - h * .24, x - w * .30 + lean * h * .16, y - h * .46)
    p.cubicTo(x - w * .10 + lean * h * .30, y - h * .64, x + lean * h * .35, y - h * .76, tip, y - h)
    p.cubicTo(tip + w * .04, y - h * .72, x + w * .26 + lean * h * .50, y - h * .58, x + w * .40 + lean * h * .12, y - h * .36)
    return p.cubicTo(x + w * .58, y - h * .12, x + w * .42, foot, x, foot).close()


def wisp(x, y, w, h, lean):
    """The bit that lets go: pointed above and below."""
    a, b = (x - lean * h, y + h), (x + lean * h, y - h)
    return sk.Path().moveTo(*a).cubicTo(x - w, y + .1 * h, x - .5 * w, y - .3 * h, *b).cubicTo(x + .8 * w, y - .2 * h, x + w * .6, y + .4 * h, *a).close()


def flame(e, c, i, r):
    q, (x, y) = e.row, e.row["at"]
    t = (i - i % 2 if e.blows(i / 12, x) < .2 else i) / 12     # calm: a new drawing only on every fourth picture
    H, own = q["size"] * e.head, e.seed % 97
    h, lean = H * (1 + .13 * noise(2.2 * t, own)), .13 * noise(1.7 * t, own + 9) + q["slant"] * .3 * e.blows(t, x)
    halo = ink("ffffff")
    halo.setShader(sk.GradientShader.MakeRadial(sk.Point(x, y - .5 * H), 6.5 * H, [0x40ffc46a, 0x18ffb050, 0x00ffa040], [0, .35, 1]))
    c.drawCircle(x, y - .5 * H, 6.5 * H, halo)
    c.drawPath(tongue(x, y, .52 * H, h, lean), ink(q["dark"]))
    c.drawPath(tongue(x, y, .34 * H, .72 * h, lean * .8), ink(q["colour"]))


def fire(e, c, i, r):
    """Tongues that rise out of the embers, get thin and let go of a last bit. Three flat tones, one inside the other; high ones in the middle, only small ones at the sides."""
    q, (x, y), t = e.row, e.row["at"], i / 12 + 40.
    H, beat, life = q["size"] * e.head, .085, 1.
    tones = [(q["dark"], 1.), (mix(q["dark"], q["colour"], .58), .72), (q["colour"], .42)]
    sets, bits = [sk.OpBuilder() for _ in tones], []
    for j in range(5):                                         # the glow they stand in never goes out
        u = j / 2 - 1
        for (_, k), s in zip(tones, sets):
            s.add(tongue(x + .52 * H * u * (.6 + .4 * k), y, .40 * H * k, H * k * (.20 + .06 * noise(3 * t, 5 * j)) * (1.25 - .5 * abs(u)), .2 * noise(2 * t, j)), sk.PathOp.kUnion_PathOp)
    for n in range(int((t - life) / beat) - 1, int(t / beat) + 1):
        own = np.random.default_rng(e.seed + 7919 * n)
        a = (t - n * beat) / (life * own.uniform(.6, 1.1))
        if not 0 < a < 1:
            continue
        side = float(np.clip(own.normal(0, .5), -1, 1))
        big, grow = (1 - .66 * side * side) * own.uniform(.5, 1.), math.sin(math.pi * min(1., .08 + a * .88))
        px, h, w, lean = x + side * .50 * H, H * big * grow, .36 * H * (1 - .45 * a) * own.uniform(.7, 1.1) * grow ** .4, .17 * math.sin(6.5 * t + 3 * side) - .22 * side
        for (_, k), s in zip(tones, sets):
            s.add(tongue(px, y, w * (.25 + .75 * k), h * k * (1 if k == 1 else 1.05 - .35 * a), lean), sk.PathOp.kUnion_PathOp)
        if a > .66 and big > .62:
            b = (a - .66) / .34
            bits.append(wisp(px + 1.2 * lean * H * big, y - H * big * (.88 + .42 * b), .045 * H * (1 - b), .10 * H * (1 - .7 * b), lean + .15))
    for (colour, _), s in zip(tones, sets):
        c.drawPath(s.resolve(), ink(colour, q["alpha"]))
    for b in bits:
        c.drawPath(b, ink(q["dark"], q["alpha"]))


def birds(e, c, i, r):
    """A few birds cross the sky, once in a while. They beat their wings a few times and glide."""
    q, (x0, y0, x1, y1) = e.row, e.row["area"]
    own, w, t = np.random.default_rng(e.seed), q["size"] * e.head, i / 12
    way, cross = (1 if q.get("slant", 1) >= 0 else -1), (x1 - x0 + 12 * w) / (11 * w)       # they fly eleven spans in a second
    t = (t + own.uniform(.15, .8) * cross) % (cross + own.uniform(5, 9))
    if t > cross:
        return
    high, line = own.uniform(.2, .7), ink(q["colour"], q["alpha"])
    for j in range(int(q["amount"])):
        o = np.random.default_rng(e.seed + 31 * j)
        px = -6 * w + 11 * w * t - o.uniform(0, 5.5) * w - .7 * w * j
        x, y = (x0 + px if way > 0 else x1 - px), y0 + (y1 - y0) * high + o.uniform(-1.6, 1.6) * w - .8 * w * math.sin(.35 * t + j)
        if not x0 - w < x < x1 + w:
            continue
        n = (i + int(o.integers(0, 17))) % int(o.integers(15, 22))
        up = (.42, .10, -.30, -.12, .30, .40, .02, -.30, -.08, .26)[n] if n < 10 else .16
        k = w / 2 * o.uniform(.85, 1.1)
        p = sk.Path().moveTo(x - k, y - up * k).quadTo(x - .45 * k, y - (.24 + .5 * up) * k, x, y).quadTo(x + .45 * k, y - (.24 + .5 * up) * k, x + k, y - up * k)
        c.drawPath(p.quadTo(x + .42 * k, y - (.08 + .4 * up) * k, x, y + .15 * k).quadTo(x - .42 * k, y - (.08 + .4 * up) * k, x - k, y - up * k).close(), line)


def tick(e, c, i, r):
    """The second hand. hand: where twelve and three lie, seen from the middle, in points. It goes on once a second and trembles once."""
    q, (x, y) = e.row, e.row["at"]
    (ax, ay), (bx, by) = q["hand"]
    a = 2 * math.pi * ((e.seed % 60 + i // 12 + (.22 if i % 12 == 0 else 0)) % 60) / 60
    dx, dy = ax * math.cos(a) + bx * math.sin(a), ay * math.cos(a) + by * math.sin(a)
    p = ink(q["colour"], q["alpha"])
    p.setStyle(sk.Paint.Style.kStroke_Style)
    p.setStrokeCap(sk.Paint.Cap.kRound_Cap)
    p.setStrokeWidth(max(.05 * math.hypot(ax, ay), 1.6))
    c.drawLine(x - .2 * dx, y - .2 * dy, x + .82 * dx, y + .82 * dy, p)


# ---------------------------------------------------------------- what a gust drives over the ground
LEAF = np.array([(-1.5, .02), (-1., .04), (-.55, .42), (0, .52), (.5, .34), (1., 0), (.5, -.36), (0, -.5), (-.55, -.40), (-1., -.04), (-1.5, -.02)])
SHEET = np.array([(-1., -.7), (-.33, -.7), (.33, -.7), (1., -.7), (1., .7), (.33, .7), (-.33, .7), (-1., .7)])


class Ground:
    """Leaves or paper that lie, lift, run, turn over and settle, worked out step by step in metres: x along the picture, d the distance (1 = the lower edge of the area), h above the ground."""

    def __init__(self, e):
        q, r = e.row, np.random.default_rng(e.seed)
        (x0, y0, x1, y1), n = q["area"], int(q["amount"])
        self.e, self.eye, self.high = e, float(q.get("eye") or y0 - 1.5 * e.head / .23), float(q.get("high") or 1.5)
        self.way = 1 if q["slant"] >= 0 else -1
        self.near, self.last = max(y1 - self.eye, 1.), max(y1 - self.eye, 1.) / max(y0 - self.eye, 1.)
        self.mid = (x0 + x1) / 2
        self.half = (x1 - x0) / 2
        self.paper = q.get("like") == "paper"
        self.d = self.last ** r.uniform(0, 1, n) ** .8         # more of them near than far, but not as many as there are on a real street: far ones are only dots
        self.x = r.uniform(-1, 1, n) * self.edge(self.d)
        self.h, self.v, self.up, self.off = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
        self.big = r.uniform(.034, .052, n) if not self.paper else r.uniform(.10, .15, n)
        self.light, self.dare = r.uniform(.65, 1.15, n), r.uniform(.16, .62, n)
        self.turn = np.stack([r.uniform(0, 6.28, n), r.normal(0, .12, n), r.normal(0, .12, n)], 1)       # round the upright axis, and how it is tipped
        self.spin, self.tone, self.curl = r.uniform(-1, 1, (n, 3)), r.integers(0, 4, n), r.uniform(-.5, .5, n)
        self.r, self.states = r, []
        self.states.append(self.now())

    def edge(self, d):
        """How many metres from the middle the area ends at this distance, with what lies ready outside."""
        return self.half / (self.near / d / self.high) + SPARE

    def now(self):
        return self.x.copy(), self.d.copy(), self.h.copy(), self.turn.copy(), self.v.copy()

    def step(self, t):
        r, n, dt = self.r, len(self.x), 1 / 12
        s = self.e.blows(t, None, self.x * self.way + 4)
        runs = (s > self.dare) & ((np.abs(self.v) > .2) | (r.random(n) < .30))
        want = np.where(runs, (.5 + 3.6 * s) * self.light * (.62 if self.paper else 1), 0) * self.way
        self.v += (want - self.v) * np.where(np.abs(want) > np.abs(self.v), .30, .26)
        on = self.h <= 0
        kick = on & runs & (r.random(n) < .20 + .3 * s)
        self.up = np.where(kick, r.uniform(.35, 1.25, n) * (.5 + s) * (1.25 if self.paper else 1), np.where(on, 0, self.up - 3.3 * dt))       # the air carries it: it falls three times slower than a stone
        self.h = np.maximum(self.h + self.up * dt, 0)
        self.off = np.where(runs, .75 * self.off + .25 * r.normal(0, .5, n), .6 * self.off)
        self.x += self.v * dt
        self.d *= np.exp(self.off * dt * .22)
        fast = np.clip(np.abs(self.v) / 2, 0, 1.3)[:, None]
        self.turn = self.turn + self.spin * (4.5, 7., 9.) * fast * dt * np.where(self.h[:, None] > 0, 1., .55)
        lies = (self.h <= 0) & (np.abs(self.v) < .35)          # it comes to rest flat, on the side that is nearer
        flat = np.round(self.turn[:, 1:] / np.pi) * np.pi
        self.turn[:, 1:] = np.where(lies[:, None], self.turn[:, 1:] + (flat - self.turn[:, 1:]) * .55, self.turn[:, 1:])
        out = self.x * self.way > self.edge(self.d)            # gone on the lee side: it comes again from the other one, far outside the picture
        self.x = np.where(out, -self.way * self.edge(self.d) + self.way * r.uniform(0, .8, n), self.x)
        self.d = np.clip(self.d, 1, self.last)
        self.states.append(self.now())

    def blown(self, i):
        """"out": [x, y], the threshold of a door. They come out of it one after the other, "every" so many pictures, fly over the ground of the area and lie down in it. No wind is needed for that."""
        q, r, n = self.e.row, np.random.default_rng(self.e.seed + 5), len(self.x)
        (x, y), (ax, ay, bx, by) = q["out"], q["area"]
        d0 = self.near / max(y - self.eye, 1.)
        x0 = (x - self.mid) / (self.near / d0 / self.high)
        t = (i / 12 - np.arange(n) * q.get("every", 7) / 24) / r.uniform(1.3, 2., n)
        u = np.clip(t, 0, 1)
        go, over = 1 - (1 - u) ** 2.2, r.uniform(.5, 1.3, n) * np.sin(math.pi * u) ** .8 * (1 + .18 * np.sin(9 * u + self.spin[:, 0] * 6))
        d1 = self.near / np.maximum(ay + (by - ay) * r.uniform(.12, .8, n) - self.eye, 1.)
        goal = ax + (bx - ax) * (r.permutation(n) + r.uniform(.25, .75, n)) / n      # all over the area, no two on one spot
        x1 = (goal - self.mid) / (self.near / d1 / self.high)
        turn = np.stack([self.turn[:, 0] + 5 * self.spin[:, 0] * go, 9 * self.spin[:, 1] * (1 - go), 7 * self.spin[:, 2] * (1 - go)], 1)
        return x0 + (x1 - x0) * go, np.where(t >= 0, d0 * (d1 / d0) ** go, np.inf), np.maximum(over, 0), turn, 0 * u

    def at(self, i):
        if self.e.row.get("out"):
            return self.blown(i)
        while len(self.states) <= i:
            self.step(len(self.states) / 12)
        return self.states[i]


def gust(e, c, i, r):
    q, g = e.row, e.ground
    X, D, H, T, V = g.at(i)
    light = [q["colour"], q["dark"], mix(q["colour"], "e0b050" if not g.paper else q["colour"], .6), mix(q["colour"], q["dark"], .5)]
    x0, _, x1, _ = q["area"]
    shape = SHEET if g.paper else LEAF
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(x0, g.eye, x1, q["area"][3] + 4 * e.head))
    for j in np.argsort(-D):
        m = g.near / D[j] / g.high                             # points for a metre there
        x, y = g.mid + X[j] * m, g.eye + g.near / D[j]
        s = g.big[j] * m * q["size"]
        if x < x0 - 3 * s or x > x1 + 3 * s or s < 1.2:
            continue
        if q.get("deep"):                                      # something on the ground stands before it
            far, one, wide = q["deep"]
            k = far.shape[1] / wide
            if far[int(min(max(y - H[j] * m, 0) * k, far.shape[0] - 1)), int(min(max(x, 0) * k, far.shape[1] - 1))] < one / m - .3:
                continue
        (a, b, k), flat = T[j], min(.62, .30 + .10 / D[j])     # flat: how much one sees of what lies, from above
        P = np.stack([shape[:, 0], shape[:, 1], (g.curl[j] * .5 if g.paper else .16) * shape[:, 0] ** 2 * (1 if g.paper else -.6)], 1)
        for u, (p, w) in ((k, (1, 2)), (b, (0, 2)), (a, (0, 1))):
            v = P.copy()
            v[:, p], v[:, w] = P[:, p] * math.cos(u) - P[:, w] * math.sin(u), P[:, p] * math.sin(u) + P[:, w] * math.cos(u)
            P = v
        P[:, 2] -= P[:, 2].min()
        lift = H[j] * m
        up = min(1., H[j] / .06)                                # what lies has only a thin line of shade under its rim
        shade = ink(q.get("shade", "1c2233"), (.16 + .10 * up) * max(.3, 1 - H[j] / .9))
        c.drawOval(sk.Rect.MakeLTRB(x - s * (.8 + .2 * up), y - s * flat * .34, x + s * (.95 + .1 * up), y + s * flat * (.42 + .08 * up)), shade)
        px, py = x + s * P[:, 0], y - lift - s * P[:, 2] * .9 + s * flat * P[:, 1]
        o = sk.Path()
        if g.paper:
            o.addPoly([sk.Point(float(u), float(v)) for u, v in zip(px, py)], True)
        else:                                                  # through the points in soft curves, the stem is a corner
            o.moveTo(float(px[0]), float(py[0]))
            for u in range(1, 10):
                o.quadTo(float(px[u]), float(py[u]), float((px[u] + px[u + 1]) / 2) if u not in (5,) else float(px[u]), float((py[u] + py[u + 1]) / 2) if u not in (5,) else float(py[u]))
            o.close()
        back = math.cos(b) * math.cos(k) < 0
        col = light[g.tone[j]]
        c.drawPath(o, ink(mix(col, "000000", .16) if back else col, q["alpha"]))
    c.restore()


def hole(u, small, far):
    """The radius of the iris, u from 0 to 1: it runs shut and slows down, stands round the last thing one has to see, breathes out a little, and is shut."""
    if u < .42:
        return small + (far - small) * (1 - u / .42) ** 2.4
    k = (u - .80) / .20
    return small if k <= 0 else small * (1 + .14 * math.sin(math.pi * k / .4)) if k < .4 else small * max(0., 1 - (k - .4) / .6)


def iris(e, c, i, r):
    """The old end of a cartoon: the picture closes in a circle. The edge is cut by hand, so it is not quite round, and it stays the same shape all the time, or it would boil."""
    q, (x, y) = e.row, e.row["at"]
    u = min(1., i / max(int(q["frames"]) - 1, 1))
    far = 1.03 * q.get("deep", 20 * e.head)
    R = hole(1 - u if q.get("like") == "opens" else u, q["size"] * e.head, far)
    p = sk.Path()
    p.setFillType(sk.PathFillType.kEvenOdd)
    p.addRect(sk.Rect.MakeLTRB(x - 3 * far, y - 3 * far, x + 3 * far, y + 3 * far))
    if R > 1:
        a = np.linspace(0, 2 * math.pi, 96, endpoint=False)
        d = R * (1 + .014 * np.sin(3 * a + e.seed % 7) + .009 * np.sin(5 * a + e.seed % 11))
        p.addPoly([sk.Point(float(x + k * math.cos(w)), float(y + k * math.sin(w))) for k, w in zip(d, a)], True)
    c.drawPath(p, ink(q["colour"], q["alpha"]))


DRAW = dict(iris=iris, smoke=smoke, steam=steam, flame=flame, fire=fire, birds=birds, tick=tick, gust=gust)
