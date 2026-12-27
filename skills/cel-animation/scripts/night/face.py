"""The face of a held drawing: it reads where eyes, brows and mouth lie from the parts of the drawing, and bends the lines there.

Nothing is drawn twice, so nothing can slip out of place: the lid that shuts IS the line of the lid that was drawn open.
All numbers are millimetres of a real head, 225 from crown to chin without the hair, so they fit every drawing in every size.

One face is a dictionary. What is not named stays as it was drawn:

    mouth    a name of MOUTHS, or [name, strength]          smile    -1 ... 1, corners of the mouth down or up
    lids     0 as drawn ... 1 shut, -.25 wide open           squint   0 ... 1, the lower lids come up
    brow     a name of BROWS, or [name, strength]            look     [x, y], -1 ... 1 each: right and down in the picture
    turn     degrees to the right in the picture, up to 10   nod      degrees down, up to 6
    listen   a name of LISTEN: worked out from what is drawn, because a stern drawing needs another change than a mild one
"""
import math

import numpy as np
import skia as sk

from .drawing import HEAD, Clip, Op, filled, outlines, play

# width of the drawn mouth. up, low: how far the lips open from the line between them. jaw: the chin goes down.
# teeth, below, tongue: how much of the upper teeth, the lower teeth and the tongue shows. blunt, full: the shape of the ends. drop: the corners go down. pout: lips pushed forward
# Measured on studio shouts: an O stands upright, almost twice as high as wide, a fifth of the head. From the top: teeth 9, dark 37, tongue 42, lower teeth 9 percent. An empty hole looks like a mistake
MOUTHS = {n: dict(dict(up=0., low=0., jaw=0., teeth=0., below=0., tongue=0., blunt=2.3, full=.72, drop=0., pout=0.), **q) for n, q in dict(
    rest=dict(width=1.),
    seal=dict(width=.94, jaw=-1.2),                                                                 # m b p
    teeth=dict(width=1.02, up=2.4, low=4.2, jaw=2., teeth=9., blunt=3.2),                           # s z ch ee
    fv=dict(width=.92, up=3.2, low=1.6, jaw=1., teeth=9., blunt=2.4),
    small=dict(width=.80, up=2.2, low=5.4, jaw=4.5, teeth=2.6, blunt=2.4, drop=1.2),
    open=dict(width=.76, up=4.4, low=13., jaw=11.5, teeth=4.6, tongue=6., drop=4.2),
    wide=dict(width=.79, up=5.4, low=21., jaw=19., teeth=6., tongue=10., below=2., blunt=2.4, full=.66, drop=5.4),
    round=dict(width=.46, up=6., low=13., jaw=10.5, teeth=2.8, tongue=7.6, blunt=2., full=.5, drop=1.8),          # o
    purse=dict(width=.30, up=.9, low=1.5, jaw=.8, blunt=2., full=.5, pout=1.),                     # u w: lips, not a hole
    tongue=dict(width=.82, up=3.2, low=8.5, jaw=7., teeth=4., tongue=8.2, full=.8, drop=2.),        # l th
    shout=dict(width=.52, up=11., low=32., jaw=23., teeth=4.2, tongue=18., below=4., blunt=2.7, full=.46, drop=2.),              # a shouted o
    yell=dict(width=.92, up=8., low=24., jaw=18., teeth=6., tongue=11.5, below=6.5, blunt=2.8, full=.6, drop=2.6),              # a shouted a e i
).items()}
# inner end, middle, outer end of a brow: (towards the nose, down)
BROWS = dict(
    rest=((0, 0), (0, 0), (0, 0)),
    angry=((2.6, 7.), (1., 2.4), (0, -2.4)),
    worried=((.6, -7.), (0, -2.6), (0, 3.2)),
    surprised=((0, -6.5), (0, -9.), (0, -6.)),
    doubt=((0, -1.), (0, -6.5), (0, -5.)),                     # only the brow that is nearer to us
)
LISTEN = dict(interest="the brows go up a little, the eyes open", against="brows down, eyes narrow, corners down", hurt="inner ends of the brows up, lids and corners down",
              glad="cheeks and corners up", startled="everything up")
CHANGES = dict(mouth="rest", smile=0., lids=0., squint=0., brow="rest", look=(0., 0.), turn=0., nod=0.)

bell = lambda x: np.exp(-np.square(x))
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0., 1.))
norm = lambda v: v / (np.hypot(*v) or 1.)


# -------------------------------------------------------------------- words to numbers
def mix(a, b, t):
    """The face a fraction t of the way from a to b. For the drawing in between."""
    if isinstance(a, dict):
        return {k: mix(a[k], b[k], t) for k in a}
    return a + (b - a) * t


def _shut(t):
    """How much of the eye the upper lid covers. The line of a shut lid lies on the lower one."""
    return t * (.94 + .08 * float(smooth((t - .8) / .2)))


def _strength(v):
    return (v[0], float(v[1])) if isinstance(v, (list, tuple)) else (v, 1.)


def _known(name, table, what):
    if name not in table:
        raise ValueError(f"no {what} is called {name!r}. There are: {', '.join(table)}")
    return table[name]


def numbers(words=None, reading=None):
    """A face in words as a face in numbers. reading: the Face it is for, needed for 'listen'."""
    w = dict(words or {})
    if w.get("listen"):
        w = {**listening(w["listen"], reading), **{k: v for k, v in w.items() if k != "listen"}}
    w.pop("listen", None)
    bad = set(w) - set(CHANGES)
    if bad:
        raise ValueError(f"a face knows no {', '.join(sorted(bad))}. It knows: {', '.join(CHANGES)}, listen")
    w = {**CHANGES, **w}
    name, k = _strength(w["mouth"])
    mouth = mix(MOUTHS["rest"], _known(name, MOUTHS, "mouth"), k)
    mouth.update({q: MOUTHS[name][q] for q in ("blunt", "full")})
    name, k = _strength(w["brow"])
    brow = np.array(_known(name, BROWS, "brow"), float) * k
    return dict(mouth=mouth, near=brow, far=brow * (name != "doubt"), look=np.array(w["look"], float), **{q: float(w[q]) for q in ("smile", "lids", "squint", "turn", "nod")})


def listening(word, face):
    """What somebody's face does while another person speaks. t: how far the inner end of the drawn brow lies below the outer one, o: how open the drawn eyes are."""
    _known(word, LISTEN, "way to listen")
    t, o = (face.frown, face.open) if face is not None else (-3., .4)
    clip = lambda v, a, b: float(np.clip(v, a, b))
    if word == "interest":
        brow = ("worried", .5) if t > 1 else ("angry", .4) if t < -9 else ("surprised", .5)
        return dict(brow=brow, lids=clip(1 - .37 / o, -.2, .25), smile=.15)
    if word == "against":
        return dict(brow=("angry", clip((6 - t) / 9.4, .45, 1.4)), lids=clip(1 - .25 / o, 0, .5), squint=.4, smile=-.7)
    if word == "hurt":
        return dict(brow=("worried", clip((t + 13) / 10.2, .7, 1.5)), lids=.18, smile=-.7)
    if word == "glad":
        return dict(brow=("surprised", .25), squint=.45, smile=.85)
    return dict(brow=("surprised", 1.), lids=-.22, mouth=("small", .6))


# -------------------------------------------------------------------- where things are
class Lens:
    """The shape of an eye, a brow or a shut mouth, measured along the line from its left to its right end."""

    def __init__(self, op, ex):
        self.op = op
        p = max(op.lines, key=lambda q: np.ptp(q @ ex))
        i, j = int(np.argmin(p @ ex)), int(np.argmax(p @ ex))
        self.o, self.length = p[i], float(np.hypot(*(p[j] - p[i]))) or 1.
        self.e = norm(p[j] - p[i])
        self.n = np.array((-self.e[1], self.e[0]))             # down, when the line runs to the right
        ring = np.vstack([p, p])
        one, two = ring[i:(j if j > i else j + len(p)) + 1], ring[j:(i if i > j else i + len(p)) + 1][::-1]
        self.grid, edges = np.linspace(0, 1, 41), []
        for q in (one, two):
            a, v = self.local(q)
            edges.append(np.interp(self.grid, np.maximum.accumulate(a), v))
        self.up, self.low = sorted(edges, key=lambda v: v.mean())

    def local(self, p):
        """Along the line from 0 to 1, and how far below it."""
        q = p - self.o
        return q @ self.e / self.length, q @ self.n

    def world(self, a, v):
        return self.o + np.outer(np.asarray(a) * self.length, self.e) + np.outer(v, self.n)

    def edges(self, a):
        return np.interp(a, self.grid, self.up, 0, 0), np.interp(a, self.grid, self.low, 0, 0)

    def line(self, a):
        return np.interp(a, self.grid, (self.up + self.low) / 2)


LIDS = 18., 46., .85                                           # degrees by which a head is seen from above: from here on the upper lids come down, there they are down as far as the last number says


class Face:
    """Reads a drawing and says what each step of it becomes in another face."""

    def __init__(self, drawing):
        h, ops = drawing.places["head"], drawing.ops
        self.told, self.crown, self.chin = h, h["crown"], h["chin"]
        self.mm, self.ey, self.middle = drawing.head / 225, h["down"], drawing.middle
        self.ex = np.array((self.ey[1], -self.ey[0]))
        self.bowed((getattr(drawing, "told", None) or {}).get("face") or {})
        blocks = {}
        for op in ops:
            if op.kind == "fill" and op.part in HEAD:
                op.lines = outlines(op.path, 2.2 * self.mm)
                if op.lines:
                    blocks.setdefault((op.part, op.block), []).append(op)
            for q in op.clips:
                if q.part in HEAD and q.lines is None:
                    q.lines = outlines(q.path, 2.2 * self.mm)
        shapes = lambda part: [Lens(v[0], self.ex) for (p, _), v in blocks.items() if p == part]
        self.eyes = sorted(shapes("eye"), key=lambda q: q.o @ self.ex)
        self.brows = shapes("brow")
        mouths = shapes("mouth")
        self.mouth = mouths[0] if mouths else None
        self.irises, self.after = {}, {}                       # each block of an iris: its eye and its middle. After which step does the lid of an eye come?
        for (part, block), v in blocks.items():
            if part in ("eye", "iris") and self.eyes:
                p = np.vstack(v[0].lines)
                m = (p.min(0) + p.max(0)) / 2
                eye = min(self.eyes, key=lambda q: np.hypot(*(q.world([.5], [0])[0] - m)))
                if part == "iris":
                    self.irises[block] = eye, m
                last = max([v[-1]] + [o for o, e in self.after.items() if e is eye], key=ops.index)
                self.after = {**{o: e for o, e in self.after.items() if e is not eye}, last: eye}
        first = min([ops.index(o) for o in ops if o.part in ("eye", "iris")], default=0)
        self.skin = [o for o in ops[:first] if o.part == "face" and o.kind == "fill"]      # what a lid is painted with: the skin that lies under the eyes
        self.drawn_lids = [o for o in ops if o.part == "lid"]
        for op in ops:
            op.role = self._role(op) if op.part == "face" and op.lines and op not in self.skin else None
        self.after_mouth = next((o for o in reversed(ops) if o.part == "mouth"), None)
        dark = lambda o: sk.ColorGetR(o.paint.getColor()) + sk.ColorGetG(o.paint.getColor()) + sk.ColorGetB(o.paint.getColor())
        self.lip_ink = min((o for o in ops if o.part == "mouth" and o.kind == "fill"), key=dark, default=self.after_mouth)      # the line, not the shade below the lip, which comes last
        eyes = np.mean([q.world([.5], [0])[0] for q in self.eyes], 0) if self.eyes else self.middle + self.ey * 6 * self.mm
        lips = self.mouth.world([.5], [self.mouth.line(.5)])[0] if self.mouth else self.middle + self.ey * 70 * self.mm
        self.nose = eyes + (lips - eyes) * .62
        self.inner = {}                                        # which end of a brow lies at the nose?
        for b in self.brows:
            m = b.world([.5], [0])[0]
            side = (m - eyes) @ self.ex if len(self.eyes) > 1 else (eyes - lips) @ self.ex
            self.inner[id(b)] = 0. if side > 0 else 1.
        self.brows.sort(key=lambda b: -b.length)               # the longest one is nearest to us
        if self.mouth:                                         # the middle of the mouth lies above the chin, also in a head that is turned
            a = float(self.mouth.local(self.chin[None])[0][0])
            self.centre = float(np.clip(a, .34, .66))
        near = self.brows[0] if self.brows else None
        self.frown = -3.
        if near is not None:
            v = [float((near.world([a], [near.line(a)])[0] - near.o) @ self.ey) for a in (.04, .96)]
            self.frown = (v[int(self.inner[id(near)])] - v[1 - int(self.inner[id(near)])]) / self.mm
        self.open = max([float((q.low - q.up).max() / q.length) for q in self.eyes], default=.4) or .4

    def _role(self, op):
        """Is this line a lid, the fold above it, or a line below the eye? A lid moves as a whole, or it would get thin on its way."""
        p = np.vstack(op.lines)
        for eye in self.eyes:
            a, v = eye.local(p)
            mid = (a > .12) & (a < .88)
            tall = float((eye.low - eye.up).max())
            if mid.sum() < 6 or a.min() < -.6 or a.max() > 1.6 or np.abs(v).max() > 2.2 * tall + 4 * self.mm:
                continue
            up, low = eye.edges(a[mid])
            for name, d in (("lid", v[mid] - up), ("lower", v[mid] - low)):
                spread = (np.percentile(d, 90) - np.percentile(d, 10)) / 2
                if abs(np.median(d)) - spread < 1.2 * self.mm:
                    line = Lens(op, eye.e)                     # its middle line, and where that lies when the eye is shut: on the lower lid
                    a, v = eye.local(line.world(line.grid, line.line(line.grid)))
                    shut = np.where(a < 0, v[0] * a / min(a[0], -1e-6), np.where(a > 1, v[-1] * (a - 1) / max(a[-1] - 1, 1e-6), eye.edges(a)[1]))
                    return name, eye, a, shut - v
            return ("fold" if np.median(v[mid] - up) < 0 else "below"), eye, None, None
        return None

    # ---------------------------------------------------------------- the bending
    def bowed(self, q):
        """How far the lids of this head are down because it is bent. A take knows how its head is turned: degrees up, and to the side."""
        self.bent = LIDS[2] * float(np.clip((-float(q.get("up") or 0) - LIDS[0]) / (LIDS[1] - LIDS[0]), 0, 1)) * float(np.cos(np.radians(float(q.get("turn") or 0)))) ** 2

    def _lids(self, s):
        """How far the upper lids are down and the lower lids up. A look down takes the lid along, a look up lifts it."""
        y = float(s["look"][1])
        t = s["lids"] + (1 - max(0., s["lids"])) * (.38 * y if y > 0 else .22 * y)
        if self.bent and y > -.25:                             # a head that is bent, or seen from above, shows its lids: open eyes under it look sly. Who looks up from below keeps them open
            t = max(t, self.bent * min(1., 1 + 4 * min(y, 0.)))
        t = float(np.clip(t, -.28, 1))
        return t, float(np.clip(s["squint"] * .45, 0, max(0., .96 - t)))

    def _on_lids(self, p, s, role):
        name, eye, line, down = role
        t, q = self._lids(s)
        a, _ = eye.local(p)
        up, low = eye.edges(a)
        if name == "lid" and t > 0:
            return np.outer(_shut(t) * np.interp(a, line, down), eye.n)
        return np.outer((low - up) * dict(lid=t, fold=.16 * t, lower=-q, below=-.3 * q)[name], eye.n)

    def _on_brows(self, p, s, own=None):
        """own: the lines of this brow itself. They move as they are, or the brow would get thinner."""
        out = np.zeros_like(p)
        for i, b in enumerate(self.brows):
            push = s["near"] if i == 0 else s["far"]
            if not push.any() or own is not None and own is not b:
                continue
            a, v = b.local(p)
            inner = self.inner[id(b)]
            c = np.clip(np.abs(a - inner), 0, 1)
            w = np.stack([2 * (c - .5) * (c - 1), 4 * c * (1 - c), 2 * c * (c - .5)], 1) @ push * self.mm
            nose = b.e if inner == 1. else -b.e
            k = np.ones(len(p))
            if own is None:
                k = bell((v - b.line(a)) / (12 * self.mm)) * bell(np.maximum(np.maximum(-a, a - 1), 0) / .3)
                for eye in self.eyes:                          # and it fades out before the lid, which has its own work
                    q, d = eye.local(p)
                    k = np.where((q > -.1) & (q < 1.1), k * smooth((eye.edges(q)[0] - d - 2 * self.mm) / (5 * self.mm)), k)
            out += np.outer(w[:, 0] * k, nose) + np.outer(w[:, 1] * k, b.n)
        return out

    def _along(self, a):
        """Along the mouth: -1 at the left end, 0 in the middle, 1 at the right end. And how long that side is."""
        side = np.where(a < self.centre, self.centre, 1 - self.centre)
        return (a - self.centre) / side, side * self.mouth.length

    def _corners(self, u, h, s):
        """The smile: the corners go out and up, the cheeks go along. A mouth that is drawn as an arch, as one sees it from below or on a serious face, is made straight first: else a full smile was a flat line."""
        near = bell(np.maximum(np.abs(u) - 1, 0) / .5) * bell(h / (13 * self.mm))
        k = np.clip(np.abs(u), 0, 1) ** 1.6 * near * s["smile"] * self.mm
        half = np.where(u < 0, self.centre, 1 - self.centre) * self.mouth.length / (24 * self.mm)
        flat = 0.
        if s["smile"] > 0:
            a = np.clip(self.centre + u * np.where(u < 0, self.centre, 1 - self.centre), .06, .94)
            ends = self.mouth.line(np.array([.06, .94]))
            flat = -np.minimum(self.mouth.line(a) - np.interp(a, (.06, .94), ends), 0) * min(1., s["smile"]) * near
        return np.sign(u) * 4.4 * k * np.clip(half, .3, 1.2), flat - 6.4 * k

    def _on_mouth(self, p, s, own=False):
        """own: the line of the mouth itself. The small hooks at its ends turn down on a serious face; in a smile they turn up."""
        if self.mouth is None:
            return np.zeros_like(p)
        m, z = s["mouth"], self.mm
        a, v = self.mouth.local(p)
        u, half = self._along(a)
        h = v - self.mouth.line(np.clip(a, 0, 1))
        f = (1 - np.clip(np.abs(u) / m["width"], 0, 1) ** m["blunt"]) ** m["full"]
        reach = max(float((self.chin - self.mouth.world([self.centre], [0])[0]) @ self.mouth.n), 20 * z)
        b = smooth(h / (.62 * reach))
        side = smooth((1.9 - np.abs(u)) / .9)
        jaw = m["jaw"] * smooth((86 - np.abs((a - self.centre) * self.mouth.length) / z) / 70)      # it hangs from the ears: the chin goes furthest
        y = np.where(h < 0, -m["up"] * f * bell(h / (7.5 * z)), m["low"] * f * (1 - b) * side + jaw * b) * z
        glad = min(1., max(0., s["smile"]))
        y += m["drop"] * (1 - glad) * z * np.clip(np.abs(u), 0, 1) ** 2 * side * bell(h / (11 * z))
        if own and glad:
            y -= 1.5 * glad * np.maximum(h, 0) * smooth((np.abs(u) - .84) / .1)
        x = -(1 - m["width"]) * .75 * np.clip(u, -1, 1) * half * bell(h / (11 * z)) * side
        dx, dy = self._corners(u, h, s)
        return np.outer(x + dx, self.mouth.e) + np.outer(y + dy, self.mouth.n)

    def _on_head(self, p, s):
        """A small turn: the head is an egg with a nose. What lies nearer to us moves further."""
        if not s["turn"] and not s["nod"]:
            return np.zeros_like(p)
        q = (p - self.middle) / self.mm
        x, y = q @ self.ex, q @ self.ey
        n = (self.nose - self.middle) / self.mm
        deep = 98 * np.clip(1 - (x / 80) ** 2 - (y / 119) ** 2, 0, 1) ** .8 + 20 * bell(np.hypot(x - n @ self.ex, y - n @ self.ey) / 14)
        a, b = math.radians(s["turn"]), math.radians(s["nod"])
        inside = smooth((1.35 - np.hypot(x / 80, y / 119)) / .3)
        return self.mm * (np.outer(deep * math.sin(a) + x * (math.cos(a) - 1) * inside, self.ex) + np.outer(deep * math.sin(b), self.ey))

    def bend(self, p, part, block, s, role=None):
        """Where the points of one part go."""
        d = np.zeros_like(p)
        if part in ("face", "lid"):
            d = self._on_brows(p, s) + self._on_mouth(p, s)
            if role:
                d += self._on_lids(p, s, role)
        elif part == "eye" and self._lids(s)[0] < 0:           # eyes wide open need more white than was drawn
            eye = min(self.eyes, key=lambda q: np.hypot(*(q.world([.5], [0])[0] - p.mean(0))))
            a, v = eye.local(p)
            up, low = eye.edges(a)
            d = np.outer((low - up) * self._lids(s)[0] * np.clip((low - v) / np.maximum(low - up, self.mm), 0, 1), eye.n)
        elif part == "brow":
            m = p.mean(0)
            own = min(self.brows, key=lambda b: np.hypot(*(b.world([.5], [b.line(.5)])[0] - m)))
            d = self._on_brows(p, s, own)
        elif part == "mouth":
            d = self._on_mouth(p, s, own=True)
        elif part == "iris" and block in self.irises:
            d = d + self.gaze(block, s)
        q = p + d
        return q + self._on_head(p, s)

    def gaze(self, block, s):
        """An iris may travel until it touches the corner of the eye, no further."""
        eye, m = self.irises[block]
        a, v = (float(q[0]) for q in eye.local(m[None]))
        up, low = (float(q[0]) for q in eye.edges(np.array([a])))
        x, y = (float(q) for q in s["look"])
        gap = max(low - up, 1e-6)
        to = np.clip(a + x * .36, min(.17, a), max(.83, a))
        return eye.e * (to - a) * eye.length + eye.n * y * .30 * gap

    # ---------------------------------------------------------------- what is new in the picture
    def is_open(self, s):
        return self.mouth is not None and s["mouth"]["up"] + s["mouth"]["low"] > .7

    def opening(self, s, pen):
        """The open mouth: the hole, the teeth, the lower teeth, the tongue with its middle line, the lines of both lips, and what pushed lips add around them."""
        m, z = s["mouth"], self.mm
        u = np.linspace(-1, 1, 41)
        half = np.where(u < 0, self.centre, 1 - self.centre) * self.mouth.length
        a = self.centre + u * m["width"] * half / self.mouth.length
        f = (1 - np.abs(u) ** m["blunt"]) ** m["full"]
        dx, dy = self._corners(u, np.zeros_like(u), s)
        base = self.mouth.line(np.clip(a, 0, 1)) + m["drop"] * (1 - min(1., max(0., s["smile"]))) * z * np.abs(u) ** 2 + dy

        def lay(v):
            p = self.mouth.world(a, v) + np.outer(dx * m["width"], self.mouth.e)
            return p + self._on_head(p, s)
        up, low = base - m["up"] * f * z, base + m["low"] * f * z
        hole = np.vstack([lay(up), lay(low)[::-1]])
        k = np.clip(1 - np.abs(u / .86) ** 4, 0, 1)
        teeth = np.vstack([lay(up - z), lay(np.maximum(up, up + m["teeth"] * z * k))[::-1]]) if m["teeth"] > .5 else None
        k = np.sqrt(np.clip(1 - (u / .74) ** 2, 0, 1)) * (1 - .10 * bell(u / .12))
        tongue = middle = None
        if m["tongue"] > .5:
            back = low - m["tongue"] * z * k
            tongue = np.vstack([lay(back), lay(low + z)[::-1]])
            if m["tongue"] > 5.:                               # one short line down its middle, thin at the end
                v = np.linspace(0, 1, 9)
                one = np.interp(.04, u, a), np.interp(.04, u, back), np.interp(.04, u, low)
                line = self.mouth.world(np.full(9, one[0]), one[1] + (one[2] - one[1]) * (.02 + .42 * v)) + np.outer(np.full(9, np.interp(.04, u, dx) * m["width"]), self.mouth.e)
                middle = stroke(line + self._on_head(line, s), pen * .55)
        k = np.clip(1 - np.abs(u / .80) ** 3, 0, 1)
        below = np.vstack([lay(low - m["below"] * z * k), lay(low + z)[::-1]]) if m["below"] > .5 else None
        lips = None
        if m["pout"] > .3:                                     # the lips themselves, pushed forward: a bow above, fuller below
            b = np.clip(self.centre + u * 1.45 * m["width"] * half / self.mouth.length, 0, 1)
            r, mid = np.sqrt(np.clip(1 - u ** 2, 0, 1)), self.mouth.line(b) + dy
            wide = lambda v: (lambda p: p + self._on_head(p, s))(self.mouth.world(b, v) + np.outer(dx * m["width"], self.mouth.e))
            over, under = wide(mid - (4.8 * r - 1.1 * bell(u / .22)) * z * m["pout"]), wide(mid + 6.2 * r * z * m["pout"])
            lips = np.vstack([over, under[::-1]]), stroke(over, pen * .5), stroke(under, pen * .62)
        return hole, teeth, below, tongue, middle, stroke(lay(up), pen), stroke(lay(low), pen * .72), lips

    def lid_shape(self, eye, s):
        """The skin that the lids lay over the eye, upper and lower."""
        t, q = self._lids(s)
        a, gap, out = eye.grid, eye.low - eye.up, []
        for on, edge, way in ((t > .02, eye.up, _shut(t)), (q > .02, eye.low, -q)):
            if on:
                p = np.vstack([eye.world(a, edge - math.copysign(.7 * self.mm, way)), eye.world(a, edge + gap * way)[::-1]])
                out.append(p + self._on_head(p, s))
        return out

    # ---------------------------------------------------------------- all together
    def span(self, ops):
        """From which step to which step a face changes the drawing. A see-through group is never cut in two."""
        mine = [i for i, o in enumerate(ops) if o.part in HEAD]
        if not mine:
            return 0, 0
        i, j, deep, opened = mine[0], mine[-1] + 1, 0, []
        for n, o in enumerate(ops):
            if o.kind == "layer":
                opened.append(n)
            elif o.kind == "end":
                a = opened.pop()
                if a < i <= n:
                    i = a
                if a < j <= n:
                    j = n + 1
        return i, j

    def _clip(self, q, s):
        if q.lines is None or q.part not in HEAD:
            return q
        return Clip(filled([self.bend(v, q.part, 0, s) for v in q.lines], q.path), q.how, q.part)

    def _step(self, op, s, clips):
        new = Op(op.kind, op.part, op.block, clips, op.paint, op.path, op.what, op.matrix)
        if op.lines:
            new.path = filled([self.bend(p, op.part, op.block, s, op.role) for p in op.lines], op.path)
        return new

    def _white(self, eye, s):
        return Clip(filled([self.bend(p, "eye", 0, s) for p in eye.op.lines], eye.op.path), sk.ClipOp.kIntersect, "eye")

    def steps(self, ops, s):
        """The steps of the drawing with this face, ready for play()."""
        cuts = {}                                              # neighbours that shared a cut go on sharing it

        def clips(op):
            if id(op.clips) not in cuts:
                cuts[id(op.clips)] = tuple(self._clip(q, s) for q in op.clips)
            return cuts[id(op.clips)]
        gone = self.is_open(s)
        for op in ops:
            if op.part not in HEAD:
                yield op
            elif op.part == "mouth" and gone:
                if op is self.after_mouth:
                    yield lambda c: self._paint_mouth(c, s)
            elif op.part != "lid":
                new = self._step(op, s, clips(op))
                if op.part == "iris" and op.block in self.irises:      # an iris never leaves the white of its eye
                    new.clips += (self._white(self.irises[op.block][0], s),)
                yield new
            if op in self.after:                               # here the lid has to come: over the eye, under its own line
                shapes = self.lid_shape(self.after[op], s)
                if shapes:
                    skin = [self._step(o, s, clips(o)) for o in self.skin + self.drawn_lids]
                    yield lambda c, area=filled(shapes), skin=skin: self._paint_lid(c, area, skin)

    def _paint_mouth(self, c, s):
        told = self.told
        ink = self.lip_ink.paint
        hole, teeth, below, tongue, middle, upper, lower, lips = self.opening(s, told.get("pen", 1.9 * self.mm))
        colour = lambda k, usual: sk.Paint(AntiAlias=True, Color=int(told.get(k, usual), 16) | 0xff000000)
        if lips is not None:                                   # skin with a little more blood in it
            flesh = colour("lips", "b1524f")
            flesh.setAlphaf(.40)
            c.drawPath(filled([lips[0]]), flesh)
        c.save()
        c.clipPath(filled([hole]), True)
        c.drawPath(filled([hole]), colour("inside", "4d1419"))
        if tongue is not None:
            c.drawPath(filled([tongue]), colour("tongue", "b1524f"))
        if middle is not None:
            c.drawPath(filled([middle]), colour("tongue line", "7a2c30"))
        if below is not None:
            c.drawPath(filled([below]), colour("lower teeth", "dcd4c7"))
        if teeth is not None:
            c.drawPath(filled([teeth]), colour("teeth", "efe9de"))
        c.restore()
        for line in (upper, lower, *(lips[1:] if lips else ())):
            c.drawPath(filled([line]), ink)

    @staticmethod
    def _paint_lid(c, area, skin):
        """The skin once more, with its shadows, but only where the lid is."""
        c.save()
        c.clipPath(area, True)
        play(c, skin)
        c.restore()


def stroke(p, pen):
    """A pen line along points: thick in the middle, thin at both ends."""
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(*d.T)[:, None] + 1e-9)
    t = np.linspace(0, 1, len(p))
    w = pen / 2 * (.34 + .66 * np.sin(math.pi * t) ** .55)
    return np.vstack([p + n * w[:, None], (p - n * w[:, None])[::-1]])
