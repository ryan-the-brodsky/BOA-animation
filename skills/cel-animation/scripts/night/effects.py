"""Effects drawn by code: dust, sparks, rain, snow, leaves, bits, and the small life of a place (airs.py). Flat shapes, a new drawing on every second frame, the same on every print.
In a film whose places are painted (look.json like "cartoon") dust, bits and gust are painted with the brush: puffs.py.

In the table (or in a place, as EFFECTS): {"effect": "dust", "at": [x, y], "size": 3, "from": 14, "frames": 44, "colour": "fbf6ea"}
at is a point of the painting, size is counted in heads, from and frames in frames of the shot. Without frames it goes on.

    dust     a cloud that bursts from a surface, stands, breaks up into small puffs and is gone. (x, y) lies on the surface
    sparks   glowing bits that fly up and fall. size: how high they fly. amount: how many are in the air
    rain     falls in an area, for example behind a window: "area": [x0, y0, x1, y1]. amount: strokes for each drawing. slant: -1 ... 1
    snow     flakes that sink through an area and sway, each on its own way. slant: the wind. size: 1 where people stand, .4 far behind a window
    leaves   the same with leaves that rock and turn. amount: how many are in the air
    bits     something small falls from "at" to the ground and stays there: snow brushed off a sleeve, crumbs, petals. "floor": y of the ground, size: how wide the place is they come from, in heads. Dust is a cloud, this is not
    gust     leaves that lie on the ground, lift in the wind of the place, run, turn over and settle. "area": the piece of ground, "like": "paper" for sheets of paper. slant: 1 to the right, -1 to the left
             "out": [x, y] they blow out of a door that has its threshold there, one every 7 pictures ("every"), and come to lie all over the area
    smoke, steam, flame, fire      at: the mouth of the chimney, the rim of the cup, the wick, the middle of the hearth. size: how high
    iris     the end of a cartoon: from "from" on the picture closes in a circle round "at", stands for a moment, and after "frames" (36) it is shut and stays black to the end of the shot.
             size: radius of the hole in which one sees the last thing, in heads. "like": "opens": the other way round, black until "from". On ones, over everything
    birds    a few cross an area of the sky, now and then. size: from wing to wing
"""
import json
import math

import numpy as np
import skia as sk

from . import airs, by, puffs
from .acting import hash_of
from .drawing import filled, outlines

USUAL = dict(dust=dict(size=3., frames=44, colour="fbf6ea", dark="cfc0b4", line="6b5a55", amount=8),
             sparks=dict(size=2.2, frames=None, colour="ffd98a", dark="d1512b", line=None, amount=9),
             rain=dict(size=1.1, frames=None, colour="b9cbe0", dark=None, line=None, amount=70, slant=-.12),
             snow=dict(size=1., frames=None, colour="eef3fc", dark=None, line=None, amount=90, slant=.1),
             leaves=dict(size=1., frames=None, colour="c8792f", dark="8f4a22", line=None, amount=9, slant=.25),
             bits=dict(size=.7, frames=None, colour="eef3fc", dark="aab6cf", line=None, amount=22, slant=.15), **airs.USUAL)
OWN = dict(size=1., frames=None, colour="ffffff", dark=None, line=None)      # what a movement of a place has, if the table says nothing
AREA = ("rain", "snow", "leaves", "birds", "gust")
_looks = {}
METRE = 1 / .23                                                # heads. Snow sinks 1.1 m in a second, a leaf 1.3, small bits fall and are braked by the air at 3 m
FIELDS = {"effect", "at", "off", "area", "size", "from", "frames", "colour", "dark", "line", "amount", "slant", "layer", "seed", "alpha", "floor", "brush", "because", *airs.FIELDS}


def painted():
    """Are the places of this film painted? Its look says it: {"like": "cartoon"} in FILM/look.json."""
    f = by.HOME[0] / "look.json"
    if f not in _looks:                                        # not absolute: no film has been opened
        _looks[f] = f.is_absolute() and f.exists() and json.loads(f.read_text(encoding="utf-8")).get("like") == "cartoon"
    return _looks[f]


def paint(colour, a=1.):
    return sk.Paint(AntiAlias=True, Color=int(colour, 16) | int(round(255 * a)) << 24)


def _area(p):
    x, y = p[:, 0], p[:, 1]
    return abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) / 2


class Effect:
    """One effect of one shot, in points of the painting."""

    def __init__(self, row, head, seed, wind=None, acts=None):
        self.act = (acts or {}).get(row.get("effect"))         # a movement of this place alone: its file draws it (acts.py)
        if row.get("effect") not in USUAL and not self.act:
            raise ValueError(f"no effect is called {row.get('effect')!r}. There are: {', '.join([*USUAL, *(acts or ())])}")
        needs = "area" if row["effect"] in AREA else "at"
        if needs not in row and not self.act:
            raise ValueError(f"{row['effect']}: where? Say " + ('"area": [x0, y0, x1, y1]' if needs == "area" else '"at": [x, y]') + ", in points of the painting")
        self.name, self.row, self.head, self.said = row["effect"], {**(OWN if self.act else USUAL[row["effect"]]), **row}, head, row
        self.first = int(row.get("from", 0))
        self.seed = hash_of(f"{seed} {self.name} {row.get('seed', 0)} {row.get('at')}")
        self.wind = wind                                       # the wind of the place (life.py): what flies goes with the trees

    def blows(self, t, x=None, along=None):
        """How strong the wind is at second t, 0 to 1, at x of the painting or so many metres down the wind."""
        if self.wind is None:
            from .life import Wind
            self.wind = Wind(self.seed, .5)
        if along is not None:
            return np.array([self.wind(t, a)[0] for a in along])
        return float(self.wind(t, 0. if x is None else x / self.head * .23 * (1 if self.row.get("slant", 1) >= 0 else -1))[0])

    @property
    def ground(self):
        if not hasattr(self, "_ground"):
            self._ground = airs.Ground(self)
        return self._ground

    @property
    def brush(self):
        """Is it painted with the brush (puffs.py)? In a film whose places are painted, yes: there flat shapes are cut paper."""
        return self.name in puffs.DRAW and bool(self.row.get("brush", painted()))

    def drawing(self, f):
        """The number of the drawing on this frame, or None when there is nothing."""
        if self.name == "iris":                                # a diaphragm runs on ones. What is shut stays shut, and what opens was shut before
            i, last = f - self.first, self.row["frames"]
            return (max(i, 0) if i < last else None) if self.row.get("like") == "opens" else (None if i < 0 else min(i, last))
        n = self.row["frames"]
        return None if f < self.first or n is not None and f >= self.first + n else (f - self.first) // 2

    def draw(self, c, f):
        i = self.drawing(f)
        if i is not None and self.act:
            self.act(c, i, self)
        elif i is not None and self.brush:
            puffs.DRAW[self.name](self, c, i)
        elif i is not None and self.name in airs.DRAW:
            airs.DRAW[self.name](self, c, i, None)
        elif i is not None:
            getattr(self, "_" + self.name)(c, i, np.random.default_rng(self.seed))

    def _dust(self, c, i, r):
        q, (x, y) = self.row, self.row["at"]
        R, last = q["size"] * self.head / 2, max(q["frames"] // 2 - 1, 8)
        grown = (.40, .76, .94, 1.02)[i] if i < 4 else 1.02 + .02 * (i - 3)
        gone = max(0., (i - .34 * last) / (.66 * last))        # from here on it breaks up into single puffs
        lumps, whole, own = [], sk.OpBuilder(), np.random.default_rng(self.seed + 2)
        ball = lambda a, b, k: sk.Path().addCircle(float(a), float(b), float(k))

        def lump(a, b, k, stays):
            """One puff. stays: 1 lives to the end, 2 half as long. It gets smaller and stays round: a puff with a bite taken out of it looks like a moon."""
            left, right = own.uniform(3.4, 4.1), own.uniform(5.2, 6.1)
            out = min(1., 3 * gone * stays)                    # its two bumps come out when it is alone, or it would be a snowball
            k *= 1 - min(1., gone * stays) ** 1.8
            b = y - .8 * k if b is None else min(b, y - .05 * R - k)       # None: it rolls along the table. The others end higher, or they would show below the front row
            if k > .035 * R:
                one = ball(a, b, k * (1 - .06 * out))
                for u, big in ((left, .56), (right, .50)) if out else ():
                    one = sk.Op(one, ball(a + k * (.42 + .18 * out) * math.cos(u), b + k * (.42 + .18 * out) * math.sin(u), k * big), sk.PathOp.kUnion_PathOp)
                lit = sk.Path(one)                             # the light side is the same shape, moved towards the lamp. What is left over is the dark side
                lit.offset(-.17 * k, -.21 * k)
                lumps.append((one, sk.Op(one, lit, sk.PathOp.kDifference_PathOp)))
                whole.add(one, sk.PathOp.kUnion_PathOp)
        n = int(q["amount"])
        for j in np.argsort([abs(j - (n - 1) / 2) for j in range(n)]):       # the crown: from the middle to the sides
            a = math.pi * (1.06 + (.88 * (j + .5 + r.uniform(-.28, .28))) / n)
            far, big, stays = r.uniform(.60, .80) * grown + .34 * gone, r.uniform(.27, .42), r.uniform(1., 1.6)
            lump(x + math.cos(a) * R * far, y + math.sin(a) * R * far * .72 - R * (.06 + .16 * gone), R * big * grown, stays)
        lump(x + .05 * R, y - R * .40 * grown, R * .44 * grown, 1.9)
        for j in range(n - 1):                                 # and what rolls along the table, in front
            a, k = (j + .5 + r.uniform(-.2, .2)) / (n - 1) * 2 - 1, r.uniform(.17, .27)
            lump(x + a * R * (.92 * grown + .3 * gone), None, R * k * (.6 + .4 * grown), r.uniform(1.2, 1.9))
        if not lumps:
            return
        a, layer, cloud = float(q.get("alpha", 1.)), None, whole.resolve()
        if a < 1:                                              # see-through as a whole, or every lump would show through the next one
            layer = c.saveLayer(None, paint("000000", a))
        s = np.random.default_rng(self.seed + 1)
        for _ in range(16):                                    # single flecks fly out from behind the cloud, get smaller, and are gone when they are down
            way, far, high, big = s.choice((-1, 1)), s.uniform(1.25, 1.95) * R, s.uniform(.35, 1.45) * R, s.uniform(.007, .013) * R
            t = (i + 1) / int(s.integers(6, 13))
            if t < 1:
                c.save()
                c.translate(x + way * far * t ** .8, y - high * 4 * t * (1 - t))
                c.rotate(math.degrees(math.atan2(high * 4 * (2 * t - 1), way * far)))
                c.scale(big * 1.7 * (1 - t * t), big * (1 - t * t))
                c.drawCircle(0, 0, 1, paint(q["colour"]))
                c.restore()
        if q["line"]:
            edge = paint(q["line"])
            edge.setStyle(sk.Paint.Style.kStroke_Style)
            edge.setStrokeWidth(max(.018 * self.head, 1.5) * 2)
            c.drawPath(cloud, edge)                            # half of this line is covered by the paint: ink only outside
        c.drawPath(cloud, paint(q["colour"]))
        front, dark = None, paint(q["dark"])
        dark.setStyle(sk.Paint.Style.kStrokeAndFill_Style)     # a hair wider than it is, or a light seam shows where two dark sides meet
        dark.setStrokeWidth(.005 * R)
        c.save()
        c.clipPath(cloud, True)
        for one, shade in reversed(lumps):                     # each lump has its own dark side, so the cloud is round and not a paper cut
            if front is not None and shade is not None:
                shade = sk.Op(shade, front, sk.PathOp.kDifference_PathOp)
            front = one if front is None else sk.Op(front, one, sk.PathOp.kUnion_PathOp) or front
            pieces = [v for v in outlines(shade, .05 * R) if _area(v) > .004 * R * R] if shade is not None else []       # smaller rests look like scratches
            if pieces:
                c.drawPath(filled(pieces, shade), dark)
        c.restore()
        if layer:
            c.restore()

    def _sparks(self, c, i, r):
        q, (x, y), n = self.row, self.row["at"], int(self.row["amount"])
        for j in range(n):
            life, turn = int(r.integers(6, 13)), int(r.integers(0, 40))
            loop = life + int(r.integers(1, 9))
            t = (i + turn) % loop
            s = np.random.default_rng(self.seed + 7919 * j + (i + turn) // loop)       # each flight is another one
            if t >= life:
                continue
            up, side, h = s.uniform(.45, 1.), s.uniform(-.5, .5), q["size"] * self.head
            at = lambda k: (x + side * h * k, y - h * up * (2.1 * k - 1.35 * k * k))
            a, b = at(t / life), at(max(0, t - .7) / life)
            line = paint(q["colour"] if t < life * .55 else q["dark"], 1.)
            line.setStyle(sk.Paint.Style.kStroke_Style)
            line.setStrokeCap(sk.Paint.Cap.kRound_Cap)
            line.setStrokeWidth(self.head * (.034 if t < life * .55 else .020))
            c.drawLine(*a, *b, line)

    def _rain(self, c, i, r):
        q, (x0, y0, x1, y1) = self.row, self.row["area"]
        r = np.random.default_rng(self.seed + 104729 * (i % 24))                       # after 24 drawings it begins again
        long = q["size"] * self.head
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(x0, y0, x1, y1))
        for x, y, k in zip(r.uniform(x0 - long, x1 + long, int(q["amount"])), r.uniform(y0 - long, y1, int(q["amount"])), r.uniform(.45, 1, int(q["amount"]))):
            line = paint(q["colour"], float(q.get("alpha", .5)) * k)
            line.setStyle(sk.Paint.Style.kStroke_Style)
            line.setStrokeWidth(self.head * .014 * k)
            c.drawLine(x, y, x + q["slant"] * long * k, y + long * k, line)
        c.restore()

    def _sinking(self, i, r, sway, speed):
        """Where each one is on drawing i. It goes its own way from the upper edge to the lower one, and begins again above, somewhere else."""
        q, (x0, y0, x1, y1), t = self.row, self.row["area"], i / 12
        for j in range(int(q["amount"])):
            near, late, beat, turn = r.uniform(.55, 1.), r.uniform(), r.uniform(.5, 1.1), r.uniform(0, 6.28)
            m = self.head * METRE * q["size"] * near            # a metre at its distance
            high = y1 - y0 + .4 * m
            way = late * high + speed * m * t
            u = np.random.default_rng(self.seed + 6151 * j + int(way // high)).uniform()
            y = y0 - .2 * m + way % high
            x = x0 - .1 * m + u * (x1 - x0 + .2 * m) + sway * m * math.sin(turn + 6.28 * beat * t) + q["slant"] * (way % high - high / 2)
            yield j, x, y, near, math.cos(turn + 6.28 * beat * t)

    def _snow(self, c, i, r):
        q = self.row
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(*map(float, q["area"])))
        for j, x, y, near, _ in self._sinking(i, r, .06, 1.1):
            c.drawCircle(x, y, self.head * q["size"] * near ** 2 * (.028 + .022 * (j % 3)), paint(q["colour"], float(q.get("alpha", .95))))
        c.restore()

    def _leaves(self, c, i, r):
        q = self.row
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(*map(float, q["area"])))
        for j, x, y, near, tilt in self._sinking(i, r, .22, 1.3):
            k = self.head * q["size"] * near * .16
            c.save()
            c.translate(x, y)
            c.rotate(40 * tilt + 47 * j % 180)
            c.scale(k, k * (.25 + .6 * abs(math.sin(i * .45 + j))))      # it shows its flat side, then its edge
            leaf = sk.Path().moveTo(-1.2, 0).cubicTo(-.5, -.75, .5, -.6, 1., 0).cubicTo(.5, .6, -.5, .75, -1.2, 0)
            c.drawPath(leaf, paint(q["colour"] if j % 3 else q["dark"], float(q.get("alpha", 1.))))
            c.restore()
        c.restore()

    def _bits(self, c, i, r):
        q, (x, y), m = self.row, self.row["at"], self.head * METRE
        ground = float(q.get("floor", y + 1.2 * m))
        for j in range(int(q["amount"])):
            side, start, late, big, away = r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 5), r.uniform(.018, .045) * self.head, r.uniform(-1, 1)
            t = (i - late) / 12
            if t < 0:
                continue
            down = 3 ** 2 / 9.81 * math.log(math.cosh(min(9.81 * t / 3, 50))) * m        # a free fall that the air brakes at 3 m a second
            top, low = y + start * q["size"] * self.head, ground + away * .12 * self.head
            sink = min(1., down / max(low - top, 1))
            px, py = x + side * q["size"] * self.head + (q["slant"] + .35 * side) * .5 * m * sink, min(top + down, low)
            lies = py >= low
            c.save()
            c.translate(px, py)
            c.scale(big * (1.5 if lies else 1), big * (.5 if lies else 1))
            c.drawCircle(0, 0, 1, paint(q["dark"] if lies else q["colour"], float(q.get("alpha", 1.))))
            c.restore()
