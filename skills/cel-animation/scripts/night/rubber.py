"""Squash and stretch, the head that comes late, the smear: what a cartoon body does because it is made of rubber and not of bones.

Nobody has to ask for it in a chart. A take keeps the bones of every drawing and the picture on which it lies; from that alone rubber.on() works out how the body travels and lets
a spring follow it. The file of the take stays as it is: the film machine and the sheets of chart.py call on() when they open it, and everything they read from a drawing (head, hands,
joints) has gone along. So a thing stays in its hand, and takes that were made before get it too. For people whom a file of the film draws (night/by.py).

    cast/tom.json       "rubber": 1        0 (or nothing): off, not a hair changes. .3: a person whom one must still know, 7 percent at most. 1: a figure of rubber, .8 to 1.25, its head comes late
    charts/NAME.json    "rubber": {"12": .85, "15": 1.1}     on these pictures the animator knows better: so many times as tall. The spring goes on from there
                        "rubber": 0        not in this movement (or .5: half as much as the cast file says)
                        "smear": "off"     or {"8": "R"}: exactly this drawing, this hand

How it goes. ON THE GROUND the body is a spring that stands on its feet: going up makes it longer, going down and above all being stopped presses it together, it swings over once and is still.
What stands on the floor does not move at all, the change begins over the ankles (who sits: over the seat). IN THE AIR it is longer along its way, round its own middle. What it gets in height it
loses in width, so its volume stays. A drawing that is held is exactly as it was drawn. A HAND that holds on to something, or hangs still in the air, stays where it is, and its arm gives way.
No arm gets narrower than 70 percent for that (_whole)."""
import json
import math
import re
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk

SWING, CALM = 8.5, .38                                         # pictures for one swing to and fro; how fast it comes to rest (1: it never passes its rest)
UP, AIR, ALONG = .080, .150, .035                              # how much longer for a speed of one body height a second: going up on the ground, in the air, sideways
STOP = 2.60                                                    # and how hard a stop presses
WALKS = 1.05                                                   # heights a second: whoever is not faster only walks, and is not wider for it
HELD = 5                                                       # so many pictures with one drawing are a hold
STILL = .004                                                   # less than this nobody sees: then nothing is changed at all
LATE, CROWN, BACK = .16, 8., 6.5                               # how far a crown stays behind the chin (head units, for a speed of one a picture), at most, and the pictures of one swing
SIDE = {"L": "left", "R": "right"}
HAND = .115                                                    # a drawn hand, in heights of the body
WIDE = .70                                                     # an arm never gets narrower than this, whatever the body does
FAR = 1.5                                                      # who goes further than so many of its own lengths from one drawing to the next gets a smear


def amount(who, person, home=None):
    """"rubber" of the cast file, times that of the chart. home: the film. Without it the one that is at work."""
    from . import by
    f = Path(home) / "cast" / f"{who}.json" if home else None
    own = by.cast(who) if f is None else json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    word = person.get("rubber", 1.)
    return float((own if "by" in own else person.get("look") or {}).get("rubber") or 0) * (float(word) if isinstance(word, (int, float)) else 1.)


def wrong(chart):
    """[sentence, ...]: what is not right in "rubber" and "smear" of a chart."""
    r, s, at, out = chart.get("rubber"), chart.get("smear"), {str(q.get("at")) for q in chart.get("drawings") or ()}, []
    number = lambda v, a, b: isinstance(v, (int, float)) and not isinstance(v, bool) and a <= v <= b
    there = lambda q: isinstance(q, dict) and all(k in at or not at and str(k).isdigit() for k in q)
    if r is not None and not (number(r, 0, 1) or there(r) and all(number(v, .6, 1.5) for v in r.values())):
        out.append("\"rubber\" is {\"12\": 0.85, \"15\": 1.1}: the pictures on which drawings of this chart begin, and how many times as tall the body is there (0.6 to 1.5). Or one number: 0 not in this movement, 0.5 half as much")
    if s is not None and s != "off" and not (there(s) and all(str(v).upper() in ("L", "R", "LR") for v in s.values())):
        out.append("\"smear\" is \"off\", or {\"8\": \"R\"}: the pictures on which drawings of this chart begin, and the hand: L, R or LR")
    return out


OWN = set("own logo head face hair beard chin cheek cheeks mouth nose ear ears eye eyes neck chest belly heart hip hips knee knees thigh thighs elbow glove gloves finger fingers thumb palm sleeve sleeves jumper apron pocket".split())


def touching(contacts, t, side):
    """On which drawings this hand touches something, as "contacts" of the chart says it: a handle, a table, a door. What touches does not move. A hand on one's own nose goes along with the nose."""
    on = np.zeros(len(t), bool)
    for c in contacts or ():
        if c.get("part") == f"{side} hand" and not OWN & set(re.findall("[a-z]+", str(c.get("on", "")).lower())):
            on |= (t >= c.get("at", 0)) & (t <= c.get("until", c.get("at", 0)))
    return on


def contacts(home, name, who):
    """The same for a take that was made before takes kept their contacts: its chart still knows them."""
    try:
        c = json.loads((Path(home) / "charts" / f"{name}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return ()
    return next((q.get("contacts") or () for q in (c, *(c.get("and") or ())) if q.get("who") == who), ())


def limits(r):
    return -math.log(1 - .2 * min(r, 1.)), math.log(1 + .25 * min(r, 1.))


# -------------------------------------------------------------------- what the bones say
class Way:
    """How the body of one take travels. Lengths are heights of this body, right and up are those of the picture, times are pictures."""
    MASS = {"root": .40, "head": .32, "wrist.L": .14, "wrist.R": .14}      # a blow that ends shakes the whole body, so the hands weigh something

    def __init__(self, rows, drawings):
        t = [d["rig"] for d in drawings]
        names = t[0]["bones"]
        at = {n: i for i, n in enumerate(names)}
        self.t, self.n, self.H = np.array(rows, float), len(rows), float(t[0]["tall"])
        P = np.array([np.reshape(q["places"], (-1, 3)) for q in t]) / self.H
        J = np.reshape(t[0]["rest"], (-1, 3)) / self.H
        axes = np.array([np.reshape(q["axes"], (3, 3)) for q in t])
        X, Z = np.einsum("ijk,ik->ij", P, axes[:, 0]), P[..., 2]
        self.B = np.stack([sum(m * v[:, at[n]] for n, m in self.MASS.items()) for v in (X, Z)], 1)
        self.P, self.at = P, at
        d = np.diff(self.t)
        self.take = np.where(d >= HELD, 2., d) / 24            # a held drawing stands, and then the body goes in one step
        self.v = np.diff(self.B, axis=0) / self.take[:, None] if self.n > 1 else np.zeros((0, 2))
        fast = lambda n: (lambda s: np.minimum(np.r_[np.inf, s], np.r_[s, np.inf]))(np.linalg.norm(np.diff(P[:, at[n]], axis=0), axis=1) / self.take) if self.n > 1 else np.zeros(1)
        self.stands = {}                                       # which foot carries on which drawing
        for s in "LR":
            low = np.min([P[:, at[f"{n}.{s}"], 2] - J[at[f"{n}.{s}"], 2] for n in ("foot", "toes")], 0)
            speed = np.min([fast(f"{n}.{s}") for n in ("foot", "toes")], 0)
            self.stands[s] = (speed < .10) | (low < .022) & (speed < .8)
        feet = P[:, [at["foot.L"], at["foot.R"]]].mean(1)
        root = P[:, at["root"]]
        self.sits = (root[:, 2] < .80 * J[at["root"], 2]) & (np.linalg.norm((root - feet)[:, :2], axis=1) > .15) & (fast("root") < .35)
        self.lies = np.zeros(self.n, bool)
        for n in ("root", "head", "wrist.L", "wrist.R", "lowerleg01.L", "lowerleg01.R"):
            self.lies |= (P[:, at[n], 2] < .09) & (fast(n) < .35)
        self.ground = self.stands["L"] | self.stands["R"] | self.sits | self.lies
        moves = (lambda s: np.maximum(np.r_[0., s], np.r_[s, 0.]))(np.linalg.norm(self.v, axis=1)) if self.n > 1 else np.zeros(1)
        self.leans = {s: np.zeros(self.n, bool) for s in "LR"}      # a hand that stays where it is in the room while the body goes: it lies on a table, a door, a shoulder
        for s, on in self.leans.items():
            still, i = fast(f"wrist.{s}") < .07, 0
            while i < self.n:
                e = i
                while still[i] and e + 1 < self.n and still[e + 1]:
                    e += 1
                on[i:e + 1] = still[i] and moves[i:e + 1].max() > .14
                i = e + 1

    def stops(self):
        """What the floor takes from the body: (on a drawing, between it and the next one). Whoever stands lowest on a drawing has braked before it, so the drawing shows it pressed together.
        And nobody brakes in the air: if it looks so, the feet were down before the next drawing."""
        on, between = np.zeros((self.n, 2)), np.zeros((self.n, 2))
        for i in range(1, self.n - 1):
            for c, (m, n) in enumerate(zip(self.v[i - 1], self.v[i])):
                if self.ground[i] and m * n <= 0:
                    between[i - 1, c] += m
                elif m * n > 0 and abs(n) < abs(m):
                    if self.ground[i]:
                        on[i, c] += m - n
                    elif self.ground[i + 1]:
                        between[i, c] += m - n
        return on, between

    def spring(self, told=()):
        """(p, q) for every drawing: the body is e^p times as wide as drawn, q pulls it along the rising diagonal. told: {number of a drawing: how many times as tall}."""
        w, x, v = 2 * math.pi * 24 / SWING, np.zeros(2), np.zeros(2)
        out, h, told, (on, between) = [], 1 / 24 / 8, dict(told), self.stops()
        blow = lambda lost: np.array([-STOP * lost[1] - .45 * STOP * max(0., abs(lost[0]) - .5), 0.])

        def goal(i, stands):
            vx, vy = self.v[i]
            if stands:
                return np.array([ALONG * max(0., abs(vx) - WALKS) - UP * vy, 0.])
            fast, a = math.hypot(vx, vy), 2 * math.atan2(vy, vx)
            return AIR * max(0., fast - .3) * np.array([math.cos(a), math.sin(a)])
        for i in range(self.n):
            if i in told:
                x, v = np.array([-math.log(told[i]), 0.]), np.zeros(2)
            out.append(x.copy())
            if i == self.n - 1:
                break
            v = v + blow(on[i])
            wait, go = self.t[i + 1] - self.t[i] - self.take[i] * 24, self.take[i] * 24
            for _ in range(round(wait * 8)):
                v = v + (-w * w * x - 2 * CALM * w * v) * h
                x = x + v * h
            steps = max(2, round(go * 8))
            for k in range(steps):                             # it leaves the floor and lands half way between two drawings
                if k == steps // 2:
                    v = v + blow(between[i])
                v = v + (w * w * (goal(i, self.ground[i if k < steps // 2 else i + 1]) - x) - 2 * CALM * w * v) * h
                x = x + v * h
        return np.array(out)

    def late(self, middle, up, k):
        """How far the crown stays behind the chin on every drawing, in head units, at right angles to the axis of the head. middle: of the head, up: its axis, k: points for a head unit."""
        x, v, out, h = 0., 0., [], 1 / 8
        w = 2 * math.pi / BACK
        across = np.stack([-up[:, 1], up[:, 0]], 1)
        for i in range(self.n):
            out.append(CROWN * math.tanh(x / CROWN))
            if i == self.n - 1:
                break
            go = self.take[i] * 24
            wait = self.t[i + 1] - self.t[i] - go
            goal = -LATE * float((middle[i + 1] - middle[i]) @ (across[i] + across[i + 1]) / 2) / go / k
            for n in range(round((wait + go) * 8)):
                v += (w * w * ((goal if n >= wait * 8 else 0.) - x) - 2 * .42 * w * v) * h
                x += v * h
        return np.array(out)

    def quiet(self):
        """1 where a drawing may change, 0 where it is held, and a soft way there: the first, the last and every drawing that stands for a while are exactly as drawn."""
        d = np.r_[np.diff(self.t), 99]
        stop = (d >= HELD) | (np.arange(self.n) == 0)
        out = np.ones(self.n)
        for i in np.flatnonzero(stop):
            out = np.minimum(out, np.where(self.t <= self.t[i], np.clip((self.t[i] - self.t) / 4, 0, 1), 1))
        out[stop] = 0
        return out


# -------------------------------------------------------------------- one drawing
class Go:
    """Where the points of a drawing go. q: what on() has written into it.

    ground   under "low" nothing moves, over "high" everything is k times as tall and 1/k times as wide round "axis", between them it changes softly. lean: so much to the right for each point up
    air      one matrix"""

    def __init__(self, q):
        self.q = q
        if "m" in q:
            self.a = np.reshape(q["m"], (2, 3))
        else:
            self.low, self.high, self.axis, self.k, self.s = (float(q[n]) for n in ("low", "high", "axis", "k", "lean"))
            L = self.low - self.high
            k, s = self.k, self.s
            self.a = np.array([[1 / k, -s, self.axis * (1 - 1 / k) + s * (self.low - L / 2)], [0, k, self.low * (1 - k) + (k - 1) * L / 2]])      # over "high" it is a matrix too
        self.head = self.near(q["head"])
        if q.get("late"):                                      # the crown comes late, the chin stays on its neck
            chin, up, l = np.array(q["chin"]), np.array(q["up"]), q["late"]
            J = np.eye(2) + np.outer([-up[1], up[0]], up) * l / 100
            self.head = np.c_[self.head[:, :2] @ J, self.head[:, 2] + self.head[:, :2] @ (chin - J @ chin)]

    def points(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        if "m" in self.q:
            return p @ self.a[:, :2].T + self.a[:, 2]
        L = self.low - self.high
        u = np.maximum(0., self.low - p[:, 1])
        c = np.minimum(1., u / L)
        w, W = c * c * (3 - 2 * c), c ** 3 - c ** 4 / 2 + np.maximum(0., u / L - 1)
        y = np.where(u > 0, p[:, 1] - (self.k - 1) * L * W, p[:, 1])
        return np.stack([self.axis + (p[:, 0] - self.axis) / (1 + (self.k - 1) * w) + self.s * L * W, y], 1)

    def arm(self, side, p):
        """The points of an arm whose hand lies on something: the shoulder goes with the body, the hand stays, and what is between gives way."""
        p = np.asarray(p, float).reshape(-1, 2)
        x, y, X, Y, palm = self.q["stay"][side]
        if side in self.q.get("elbow", ()):
            return self.bones(side, p)
        u = np.clip((np.hypot(p[:, 0] - x, p[:, 1] - y) - palm) / max(math.hypot(X - x, Y - y) - palm, palm), 0, 1)
        return p + (self.points(p) - p) * (u * u * (3 - 2 * u))[:, None]

    def bones(self, side, p):
        """The same for an arm that has no room to give way evenly (the hand is near its shoulder, or the shoulder comes towards it): shoulder and hand are where they were for arm(), and between them
        upper arm and forearm turn and grow shorter like bones, each in one piece. So the two edges of the arm stay as far apart as they were drawn, and cannot change sides."""
        x, y, X, Y, palm = self.q["stay"][side]
        hand, S, E, W = np.array([x, y]), np.array([X, Y]), *np.reshape(self.q["elbow"][side], (2, 2))
        unit = lambda v: v / max(float(np.hypot(*v)), 1e-9)
        soft = lambda v, wide=.8: (lambda u: u * u * (3 - 2 * u))(np.clip(v / (wide * palm) + .5, 0, 1))[:, None]
        d2, long = unit(W - E), float(np.hypot(*(W - E)))
        a = float((E - hand) @ d2)
        root = a * a - float((E - hand) @ (E - hand)) + palm * palm
        end = 0. if (E - hand) @ (E - hand) <= palm * palm else min(max(-a - math.sqrt(root), 0.), long) if root > 0 else long      # from here on the forearm belongs to the hand, which stays
        d1, up, K = unit(E - S), float(np.hypot(*(E - S))), E + d2 * end
        D = self.points(S)[0] - S
        E1 = E + D * end / max(up + end, 1e-9)

        def bone(o, d, l, o1, e1):
            if l < 1e-6:
                return p + (o1 - o)
            d_, k = unit(e1 - o1), float(np.hypot(*(e1 - o1))) / l
            t, c = (p - o) @ d, (p - o) @ [-d[1], d[0]]
            u = np.clip(t, 0, l)
            return o1 + (u * k + t - u)[:, None] * d_ + c[:, None] * np.array([-d_[1], d_[0]])
        upper = bone(S, d1, up, S + D, E1)
        fore = bone(E, d2, end, E1, K)
        body = self.points(p)
        upper = body + (upper - body) * soft((p - S) @ d1)
        fore = fore + (p - fore) * soft((p - K) @ d2)
        new = upper + (fore - upper) * soft((p - E) @ unit(d1 + d2), .3)
        return new + (p - new) * soft(palm - np.hypot(*(p - hand).T), .4)      # and the hand itself in one piece, also where it lies over its own upper arm

    def width(self, side, way, half):
        """How much of its width an arm keeps at its narrowest: 1 as drawn, under 0 its edges have changed sides. way: shoulder, elbow, wrist as drawn, half: half the width of the arm."""
        out = [1.]
        for a, b in zip(way, way[1:]):
            d, long = b - a, float(np.hypot(*(b - a)))
            if long < 3 * half:                                # it comes straight at us
                continue
            d = d / long
            n, m = np.array([-d[1], d[0]]), a + (b - a) * np.linspace(.12, .88, 14)[:, None]
            l, r, t0, t1 = (self.arm(side, m + v) for v in (n * half, -n * half, -2 * d, 2 * d))
            t = t1 - t0
            t = t / (np.hypot(t[:, 0], t[:, 1]) + 1e-9)[:, None]
            out.append(float(((l - r) * np.stack([-t[:, 1], t[:, 0]], 1)).sum(1).min()) / (2 * half))
        return min(out)

    def near(self, c):
        """The matrix that does the same round the point c. A head and letters go along as a whole."""
        if "m" in self.q or c[1] <= self.high:
            return self.a
        e, c = .5, np.asarray(c, float)
        o, x, y = self.points([c, c + [e, 0], c + [0, e]])
        J = np.stack([(x - o) / e, (y - o) / e], 1)
        return np.c_[J, o - J @ c]


def matrix(a, mirror=False):
    s = -1. if mirror else 1.
    m = sk.Matrix()
    m.setAll(float(a[0][0]), float(s * a[0][1]), float(s * a[0][2]), float(s * a[1][0]), float(a[1][1]), float(a[1][2]), 0., 0., 1.)
    return m


@lru_cache(256)
def _gone(text):
    return Go(json.loads(text))


def go(d):
    return _gone(json.dumps(d["rubber"], sort_keys=True))


def head(d, mirror=False):
    """The matrix for the head of this drawing."""
    return matrix(go(d).head, mirror)


def carry(ops, d, mirror=False):
    """The painted steps of a drawing, longer or pressed together. What lies wholly over the ankles keeps its curves; only what crosses them (a trouser leg) is moved point by point."""
    from .drawing import Clip, Op, filled, outlines
    g, clips, seen = go(d), {}, {}
    flip = np.array([-1. if mirror else 1., 1.])
    whole, skull = matrix(g.a, mirror), matrix(g.head, mirror)

    def path(p, part):
        side = part[3:] if part in ("armL", "armR") and part[3:] in g.q.get("stay", ()) else ""
        k = id(p), part == "face", side
        if k not in seen:
            b = p.getBounds()
            if side:
                new = filled([g.arm(side, v * flip) * flip for v in outlines(p, 3.)], p)
            elif part != "face" and "m" not in g.q and b.top() >= g.low:
                new = p
            elif part == "face" or "m" in g.q or b.bottom() <= g.high:
                new = sk.Path(p)
                new.transform(skull if part == "face" else whole)
            else:
                new = filled([g.points(v * flip) * flip for v in outlines(p, 3.)], p)
            seen[k] = new, p                                   # p too: its number must not go to somebody else meanwhile
        return seen[k][0]

    def placed(o):
        if o.matrix is None:
            return None
        b = o.path.getBounds()
        return sk.Matrix.Concat(matrix(g.head if o.part == "face" else g.near((b.centerX() * flip[0], b.centerY())), mirror), o.matrix)
    out = []
    for o in ops:
        if id(o.clips) not in clips:
            clips[id(o.clips)] = tuple(Clip(path(q.path, q.part), q.how, q.part) for q in o.clips), o.clips
        out.append(Op(o.kind, o.part, o.block, clips[id(o.clips)][0], o.paint, None if o.path is None else path(o.path, o.part), o.what, placed(o)))
    for side in g.q.get("smear", ()):                          # behind the arm that flies, over everything that lies behind this arm
        i = next((i for i, o in enumerate(out) if o.part == f"arm{side}"), None)
        if i is not None:
            out[i:i] = _strokes(d, side, out, mirror)
    return out


# -------------------------------------------------------------------- the whole take
def _seen(rig, X):
    """Points of the room in the picture."""
    axes = np.reshape(rig["axes"], (3, 3))
    q = np.asarray(X, float) - np.array(rig["eye"])
    far = np.maximum(q @ axes[2], .05)
    return np.stack([q @ axes[0], -(q @ axes[1])], -1) * float(rig["f"]) / far[..., None] + np.array(rig["at"], float)


def _ground(way, i, d, p, q):
    """The change of a drawing that stands, sits or lies on something."""
    rig, P, H = d["rig"], way.P[i] * way.H, way.H
    see = lambda n: _seen(rig, P[way.at[n]])
    one = float(rig["f"]) / float((P[way.at["root"]] - np.array(rig["eye"])) @ np.reshape(rig["axes"], (3, 3))[2]) * H      # points for one height of the body
    low = [float(see("foot." + s)[1]) for s in "LR" if way.stands[s][i]]
    if way.sits[i]:
        low.append(float(see("root")[1]) + .03 * one)
    if not low:
        low = [float(see(n)[1]) for n in ("root", "head", "wrist.L", "wrist.R", "lowerleg01.L", "lowerleg01.R") if way.P[i][way.at[n], 2] < .09] or [float(see("root")[1])]
    axis = float(sum(m * see(n)[0] for n, m in (("root", .55), ("head", .45))))
    return dict(low=round(min(low), 2), high=round(min(low) - .20 * one, 2), axis=round(axis, 2), k=round(math.exp(-p), 4), lean=round(2 * q, 4) + 0.)


def _air(way, i, d, p, q):
    """The change of a drawing that flies: longer along its way, round its middle. But no foot goes through the floor for it."""
    rig, P = d["rig"], way.P[i] * way.H
    n = math.hypot(p, q)
    c, s = math.cosh(n), math.sinh(n) / max(n, 1e-9)
    M = np.array([[c + s * p, -s * q], [-s * q, c - s * p]])   # e^(p q / q -p) with y down
    mid = np.mean([_seen(rig, P[way.at[n]]) for n in ("root", "head")], 0)
    before = [j for j in range(i) if way.ground[j]]
    after = [j for j in range(i + 1, way.n) if way.ground[j]]
    down = 0.
    for s in "LR":
        k = way.at["toes." + s]
        z = P[k, 2]
        lands = [way.P[j][k, 2] * way.H for j in (before[-1:] + after[:1])] or [0.]
        under = max([v for v in lands if v <= z + .01] or [min(lands)])
        foot, floor = _seen(rig, P[k]), _seen(rig, [*P[k][:2], min(under, z)])
        down = max(down, float((M @ (foot - mid) + mid)[1] - floor[1]))
    t = mid - M @ mid - [0, down]
    return dict(m=[round(float(v), 5) for v in (*M[0], t[0], *M[1], t[1])])


def _box(g, box):
    """A box that holds the changed drawing."""
    x0, y0, x1, y1 = box
    u = np.linspace(0, 1, 9)
    edge = np.concatenate([np.stack([x0 + (x1 - x0) * u, np.full(9, y)], 1) for y in np.linspace(y0, y1, 9)])
    head = np.array([[x, y] for x in (x0, x1) for y in (y0, g.q["head"][1])], float) @ g.head[:, :2].T + g.head[:, 2]      # it goes along as a whole, and its crown may come late: a hat can reach over the edge of the body
    q = np.vstack([g.points(edge), head, [[x0, y1], [x1, y1]], *([[[x0, y0], [x1, y1]]] if "stay" in g.q else [])])
    return [round(float(v), 1) for v in (*(q.min(0) - 2), *(q.max(0) + 2))]


def changed(d, q):
    """The drawing, and every place in it that the film reads."""
    f = d["face"]["points"]
    q = {**q, "head": [round((a + b) / 2, 2) for a, b in zip(f["crown"], f["chin"])]}
    g = Go(q)
    goes = {f"{SIDE[s]} {n}": s for s in q.get("stay", ()) for n in ("elbow", "wrist", "hand", "")}
    one = lambda v, n="": [round(float(x), 1) for x in (g.arm(goes[n], v[:2]) if n in goes else g.points(v[:2]))[0]] + list(v[2:])
    face = lambda v: [round(float(x), 1) for x in g.head[:, :2] @ np.asarray(v[:2], float) + g.head[:, 2]]
    return {**d, "rubber": q, "face": {**d["face"], "points": {k: face(v) for k, v in f.items()}}, "joints": {k: one(v, k) for k, v in d["joints"].items()},
            "grip": {k: one(v, f"{k} ") for k, v in d["grip"].items()}, "box": _box(g, d["box"])}


def _whole(d, change, stay, there, head):
    """The change of a drawing in which hands stay where they are, so that no arm folds up. change(u): the change with u times the stretch, stay: {side: hand, shoulder, palm}, there: the sides
    that have something to stay at. An arm that keeps its width stays as it is. For the others: a hand that hangs in the air goes along with the body; an arm whose hand holds on to something
    turns in its joints; and if even that is too narrow, the body stretches less."""
    spots = {s: np.array([(d["joints"].get(f"{SIDE[s]} {n}") or d["grip"][f"{SIDE[s]} {n}"])[:2] for n in ("shoulder", "elbow", "wrist")], float) for s in stay}
    ok = lambda q, s: min(Go({"head": d["face"]["points"]["chin"], **q}).width(s, spots[s], k * head) for k in ((.028,) if s not in q.get("elbow", ()) else (.028, .085))) >= WIDE
    q = {**change(1.), "stay": stay}
    bad = [s for s in stay if not ok(q, s)]
    if not bad:
        return q
    if set(bad) - there:                                       # one hand in the air that lets go takes the other one along, or they would part
        stay = {s: v for s, v in stay.items() if s in there}
    for u in np.linspace(1, 0, 21):
        q = {**change(float(u)), **({"stay": stay} if stay else {})}
        turn = {s: [round(float(v), 1) for v in spots[s][1:].ravel()] for s in stay if not ok(q, s)}
        if turn:
            q["elbow"] = turn
        if all(ok(q, s) for s in turn):
            return q
    return q


def _same(d):
    """The change that changes nothing: for a drawing in which only the head comes late, or that only has a smear."""
    y = float(d["box"][3])
    return dict(low=y, high=y - 1., axis=0., k=1., lean=0.)


def on(take, home=None, name=None):
    """The take as it is shown. home: the film it belongs to, name: its own name there."""
    people = {}
    for who, p in take.get("people", {}).items():
        D = p.get("drawings") or ()
        if not D or "rig" not in D[0] or any("bend" in d or "rubber" in d for d in D) or (r := amount(who, p, home)) <= 0:
            continue
        try:
            people[who] = _person(who, p if "contacts" in p or not name else {**p, "contacts": contacts(home, name, who)}, r)
        except Exception as e:                                 # a stiff figure is better than none: the film goes on, and one sentence says why
            print(f"  LOOK {who} stays stiff here, scripts/night/rubber.py stops: {type(e).__name__}: {e}", flush=True)
    return {**take, "people": {**take["people"], **people}} if people else take


def _person(who, p, r):
    """Everybody whose cast file says "rubber": the same drawings, each with its change."""
    rows, D = p["rows"], p["drawings"]
    told = {rows.index(int(k)): float(v) for k, v in p["rubber"].items() if int(k) in rows} if isinstance(p.get("rubber"), dict) else {}
    if len(D) < 2 and not told:
        return p
    way, new, before = Way(rows, D), list(D), {}
    there = {}
    for s, side in SIDE.items():
        said = touching(p.get("contacts"), way.t, side)
        there[s] = said | (way.P[:, way.at[f"wrist.{s}"], 2] < .09)      # something to lean on: the chart names it, or it is the ground
        way.leans[s] |= said
    low, high = limits(r)
    quiet = way.quiet()
    x = way.spring(told) * r ** .5 * quiet[:, None]
    crown, chin = (np.array([d["face"]["points"][n] for d in D], float) for n in ("crown", "chin"))
    up = crown - chin
    tall = np.linalg.norm(up, axis=1)
    up = up / tall[:, None]
    late = way.late((crown + chin) / 2, up, float(tall.mean()) / 100) * quiet * min(1., max(0., (r - .4) / .6))      # the skull of a person who stays himself is hard
    for i, d in enumerate(D):
        a, b = (float(v) for v in x[i])
        if i in told:
            a, b = -math.log(told[i]), 0.
        else:
            size = math.hypot(a, b)
            most = high if a <= 0 else low                     # a < 0: taller
            k = most * math.tanh(size / most) / size if size > 1e-9 else 0.
            a, b = a * k, b * k
        def change(u, i=i, d=d, a=a, b=b):
            q = {} if math.hypot(a, b) * u < STILL else (_ground if way.ground[i] else _air)(way, i, d, a * u, b * u)
            if abs(late[i]) > .25:
                q = {**(q or _same(d)), "late": round(float(late[i]), 2), "chin": [round(float(v), 2) for v in chin[i]], "up": [round(float(v), 5) for v in up[i]]}
            return q
        q = change(1.)
        if q:
            stay = {s: [round(float(v), 1) for v in (*d["grip"][SIDE[s]][:2], *d["joints"][SIDE[s] + " shoulder"][:2], .9 * HAND * _one(way, i, d))] for s in "LR" if way.leans[s][i]}
            q, was = _whole(d, lambda u: change(u) or _same(d), stay, {s for s in stay if there[s][i]}, float(p["head"])) if stay else q, {**q, "stay": stay} if stay else q
            new[i] = changed(d, q)
            if q != was:
                before[i] = changed(d, was)
    far = FAR * (1.6 - .6 * min(r, 1.))                        # a person who stays himself has fewer of them
    old = [before.get(i, d) for i, d in enumerate(new)]        # an arm that was unfolded changes nothing in its neighbours
    for i, sides in smears(way, old, p.get("smear"), far).items():
        new[i] = smeared(new[i], (new if i in before else old)[i - 1], sides, _one(way, i, D[i]), who, rows[i])
    return {**p, "drawings": new, "fling": [round(FAR * (1.3 - .3 * min(r, 1.)), 3), round(HAND * float(np.mean([_one(way, i, d) for i, d in enumerate(D)])), 2)]}      # for a thing in the hand: how far is far, and how long a hand is


# -------------------------------------------------------------------- the smear


def smears(way, D, word=None, far_=FAR):
    """{number of a drawing: "L", "R" or "LR"}: which drawings get a smear. The furthest steps, never two drawings in a row, never one that is held."""
    if word == "off" or way.n < 2:
        return {}
    if isinstance(word, dict):
        at = way.t.tolist()
        return {at.index(int(k)): str(v).upper() for k, v in word.items() if int(k) in at[1:]}
    far = {}
    for s, side in SIDE.items():
        hand, arm = (np.array([v[:2] for v in q], float) for q in ([d["grip"][side] for d in D], [d["joints"][side + " shoulder"] for d in D]))
        for i in range(1, way.n):
            one = HAND * _one(way, i, D[i])
            go, own = np.linalg.norm(hand[i] - hand[i - 1]) / one, np.linalg.norm(hand[i] - hand[i - 1] - arm[i] + arm[i - 1]) / one
            if go > far_ and own > .8 * far_ and i < way.n - 1 and way.t[i + 1] - way.t[i] < 4 and way.t[i] - way.t[i - 1] < HELD:
                far.setdefault(i, {})[s] = go
    out = {}
    for i in sorted(far, key=lambda i: -max(far[i].values())):
        if i - 1 not in out and i + 1 not in out:
            out[i] = "".join(sorted(far[i]))
    return out


def _one(way, i, d):
    """Points of the drawing for one height of the body."""
    rig = d["rig"]
    return float(rig["f"]) / float((way.P[i][way.at["root"]] * way.H - np.array(rig["eye"])) @ np.reshape(rig["axes"], (3, 3))[2]) * way.H


def smeared(d, before, sides, one, who, t):
    """The drawing with what its smear is painted from: where shoulder, elbow, wrist and grip of this hand were a drawing ago, and where they are."""
    spots = lambda q, side: [[round(float(v), 1) for v in p[:2]] for p in (q["joints"][side + " shoulder"], q["joints"][side + " elbow"], q["joints"][side + " wrist"], q["grip"][side])]
    q = dict(d.get("rubber") or changed(d, _same(d))["rubber"])
    q["smear"] = {s: [spots(before, SIDE[s]), spots(d, SIDE[s])] for s in sides}
    q["hand"], q["seed"] = round(HAND * one, 2), zlib.crc32(f"{who} {t}".encode()) % 100003
    x0, y0, x1, y1 = d["box"]
    v = np.array([p for pair in q["smear"].values() for one_ in pair for p in one_])
    room = 1.2 * q["hand"]
    return {**d, "rubber": q, "box": [round(float(n), 1) for n in (min(x0, v[:, 0].min() - room), min(y0, v[:, 1].min() - room), max(x1, v[:, 0].max() + room), max(y1, v[:, 1].max() + room))]}


def calm(d):
    """The same drawing without its smear."""
    q = d.get("rubber")
    return {**d, "rubber": {k: v for k, v in q.items() if k != "smear"}} if q and "smear" in q else d


def later(told, f):
    """A smear lies on one picture only. Is this drawing there for its second picture? f counts from the first picture of the take. night/film.py and the clips of chart.py ask it."""
    from .takes import number
    i = number(told["rows"], f)
    return bool((told["drawings"][i].get("rubber") or {}).get("smear")) and f > told["rows"][i]


def swing(o0, o1, a, b, n=26):
    """The way of a point from a to b that hangs on something that goes from o0 to o1: an arc round it, not a straight line."""
    u = np.linspace(0, 1, n)[:, None]
    o0, o1, a, b = (np.asarray(v, float) for v in (o0, o1, a, b))
    p, q = a - o0, b - o1
    r, s = np.linalg.norm(p), np.linalg.norm(q)
    turn = (math.atan2(q[1], q[0]) - math.atan2(p[1], p[0]) + math.pi) % (2 * math.pi) - math.pi
    if min(r, s) < .2 * max(r, s, 1e-6) or abs(turn) > 2.7:    # through the shoulder itself: nearly straight
        way = b - a
        return a + way * u + np.array([-way[1], way[0]]) * .10 * 4 * u * (1 - u)
    w = math.atan2(p[1], p[0]) + turn * u
    return o0 + (o1 - o0) * u + (r + (s - r) * u) * np.hstack([np.cos(w), np.sin(w)])


def pull(way, wide, rng, hairs=6, tail=.3, short=0.):
    """One pull of a dry brush along a way: hairs side by side. They begin where they like and thin, break here and there, and run together where the hand is. Lines of points."""
    step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
    long = step[-1]
    if long < 2:
        return []
    out = []
    for j in range(hairs):
        x = ((j + .5) / hairs - .5 + rng.uniform(-.22, .22) / hairs) * wide
        a, b = short + tail * rng.uniform(.1, 1) ** 1.3, 1 - rng.uniform(0, .05)
        cuts = [(a, b)]
        if rng.random() < .55:                                 # here the brush was dry
            g = a + (b - a) * rng.uniform(.15, .55)
            cuts = [(a, g - rng.uniform(.01, .03)), (g + rng.uniform(.02, .06), b)]
        thick, wave, beat = .5 * wide / hairs * rng.uniform(.75, 1.35), rng.uniform(0, 6.28), rng.uniform(5, 11)
        for m, (c, e) in enumerate(cuts):
            if (e - c) * long < 3:
                continue
            u = np.linspace(c, e, max(6, int((e - c) * long / 5)))
            p = np.stack([np.interp(u * long, step, way[:, i]) for i in (0, 1)], 1)
            t = np.gradient(p, axis=0)
            n = np.stack([-t[:, 1], t[:, 0]], 1) / (np.linalg.norm(t, axis=1)[:, None] + 1e-9)
            grow = np.clip((u - a) / max(.45, b - a), 0, 1) ** .7
            h = thick * (.22 + .95 * grow) * (1 + .22 * np.sin(u * beat * 3 + wave)) * np.clip(np.minimum(u - c, (e - u) * (3 if m == len(cuts) - 1 else 1)) * long / (4 + 6 * thick), .08, 1)      # a hair begins and ends in a point
            y = x * (.72 + .28 * grow) + .05 * wide * np.sin(u * beat + wave)
            out.append(np.vstack([p + n * (y + h)[:, None], (p + n * (y - h)[:, None])[::-1]]))
    return out


def dash(way, off, w, rng, first, last):
    """A short ink line beside the way: it lands, swells and lifts."""
    step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))]
    u = np.linspace(first, last, 18)
    p = np.stack([np.interp(u * step[-1], step, way[:, i]) for i in (0, 1)], 1)
    t = np.gradient(p, axis=0)
    n = np.stack([-t[:, 1], t[:, 0]], 1) / (np.linalg.norm(t, axis=1)[:, None] + 1e-9)
    v = np.linspace(0, 1, 18)
    h = .5 * w * (np.sin(math.pi * v ** .7) ** .8 + .08) * (1 + .15 * np.sin(v * 9 + rng.uniform(0, 6)))
    y = off + .5 * w * np.sin(v * 3 + rng.uniform(0, 6))
    return np.vstack([p + n * (y + h)[:, None], (p + n * (y - h)[:, None])[::-1]])


def tones(ops, spot, r):
    """What colours one sees round a spot of painted steps: (the paint, its darker tone, the ink)."""
    from .drawing import play
    s = sk.Surface(48, 48)
    c = s.getCanvas()
    c.clear(0)
    c.scale(24 / r, 24 / r)
    c.translate(r - float(spot[0]), r - float(spot[1]))
    play(c, ops)
    a = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType).reshape(-1, 4).astype(int)
    a = a[a[:, 3] > 250][:, :3]
    if len(a) < 20:
        return None
    light = a @ [.3, .59, .11]
    ink = a[light <= np.percentile(light, 2) + 6].mean(0)
    a = a[light > max(60., light.max() * .3)] if (light > max(60., light.max() * .3)).sum() > 20 else a
    bins, many = np.unique(a // 20 @ [256, 16, 1], return_counts=True)
    first = bins[np.argsort(-many)]
    of = lambda b: a[(a // 20 @ [256, 16, 1]) == b].mean(0)
    paint = of(first[0])
    dark = min([of(b) for b in first[:4]], key=lambda v: v @ [.3, .59, .11])
    return paint, dark, ink


def _fill(lines, colour, part, a=1.):
    from .drawing import Op, filled
    p = filled(lines)
    p.setFillType(sk.PathFillType.kWinding)
    return Op("fill", part, -1, (), sk.Paint(AntiAlias=True, Color=sk.ColorSetARGB(round(255 * a), *(int(round(min(255., max(0., v)))) for v in colour))), p)


def _strokes(d, side, ops, mirror):
    """The smear of one hand as painted steps: the strokes of the hand, those of the sleeve further in, and ink on the outside."""
    q, part = d["rubber"], f"arm{side}"
    flip = np.array([-1. if mirror else 1., 1.])
    (s0, e0, w0, g0), (s1, e1, w1, g1) = (np.array(v, float) for v in q["smear"][side])
    rng, L = np.random.default_rng([q["seed"], ord(side)]), q["hand"]
    arm = [o for o in ops if o.part in (part, "front")]
    hand = tones(arm, g1 * flip, .55 * L) or (np.array([240, 236, 226.]), np.array([200, 192, 190.]), np.array([40, 30, 34.]))
    cuff = tones(arm, (e1 + .62 * (w1 - e1)) * flip, .45 * L) or hand
    way = swing(s0, s1, g0, g1)
    end = way[-1] - way[-4]
    n = np.array([-end[1], end[0]]) / (np.linalg.norm(end) + 1e-9)
    if n @ (g1 - s1) < 0:                                      # outside: away from the shoulder
        n = -n
    point = (g1 - w1) / (np.linalg.norm(g1 - w1) + 1e-9)
    broad = L * (.62 + .30 * abs(float(point @ n)))            # a hand that lies across its way sweeps more of the air
    out, first = [], way[3] - way[0]
    m = np.array([-first[1], first[0]]) / (np.linalg.norm(first) + 1e-9)
    m = m if m @ n > 0 or np.linalg.norm(way[-1] - way[0]) < 1 else -m
    for j, at in enumerate((-.34, .02, .36)):
        y = (at + rng.uniform(-.06, .06)) * broad
        out.append(_fill([v * flip for v in pull(swing(s0, s1, g0 + m * y * .7, g1 + n * y), broad * .36, rng, 5, .42, .10 + .12 * (j == 0))], hand[1] if j == 0 else hand[0], part))
    near = [e0 + .70 * (w0 - e0), e1 + .70 * (w1 - e1)]
    if np.linalg.norm(near[1] - near[0]) > .8 * L:
        out.insert(0, _fill([v * flip for v in pull(swing(s0, s1, *near), .40 * L, rng, 5, .40, .34)], cuff[0], part))
    a = rng.uniform(.28, .42)
    out.append(_fill([dash(swing(s0, s1, g0 + m * broad * .42, g1 + n * broad * .60), 0., .055 * L, rng, a, a + rng.uniform(.34, .46)) * flip], hand[2], part))
    if rng.random() < .7:
        a = rng.uniform(.40, .55)
        out.append(_fill([dash(way, rng.uniform(-.25, .05) * broad * (1 if n @ m > 0 else -1), .045 * L, rng, a, a + rng.uniform(.22, .32)) * flip], hand[2], part))
    return out


# -------------------------------------------------------------------- a thing in the hand (night/film.py, Thing)
def _place(thing, f):
    return thing.place(f // 2 * 2 if thing.path and thing.path[-1][0] - thing.path[0][0] > 16 else f)      # as Thing.key has it


def _swings(thing, who):
    """{picture: the way of the thing to where it is now}. Only where it goes further than 1.5 times what it measures along its way. What hangs in the hand goes from drawing to drawing, what flies on a path of the storyboard from picture to picture."""
    p, start = who.told, who.start
    rows, D, word = p["rows"], p["drawings"], p.get("smear")
    if word == "off" or len(D) < 3:
        return {}
    k = who.size / p["head"]                                   # points of the frame for one point of the take
    b, foot = thing.first.box, np.array(thing.foot, float)
    corners = np.array([(x, y) for x in (b.left(), b.right()) for y in (b.top(), b.bottom())], float) - foot
    turned = lambda v, a: np.asarray(v, float) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    first, last = thing.row.get("from", 0), thing.row.get("until", 10 ** 9)
    side = -1. if who.row.get("mirror") else 1.
    hands = ("left", "right") if thing.row.get("which") == "both" else (thing.row.get("which", "right"),)
    far, mine = {}, {i for i, d in enumerate(D) if (d.get("rubber") or {}).get("smear")}
    if thing.path:
        steps = [(f, who.number(f - 1), who.number(f)) for f in range(max(first, 0) + 1, min(last, thing.shot.n)) if who.there(f - 1)]
    else:
        steps = [(start + rows[i], i - 1, i) for i in range(1, len(D) - 1) if rows[i + 1] - rows[i] < 4 and rows[i] - rows[i - 1] < HELD]
    for f, j, i in steps:
        if f - 1 < max(first, 0) or f >= last or not 0 < i < len(D) - 1 or isinstance(word, dict) and i not in mine:
            continue
        (x0, y0, a0), (x1, y1, a1) = _place(thing, f - 1), _place(thing, f)
        h0, h1 = (np.array(thing.shot.camera.spot(x, y), float) for x, y in ((x0, y0), (x1, y1)))
        a0, a1 = math.radians(a0), math.radians(a1)
        a0 = a1 - ((a1 - a0 + math.pi) % (2 * math.pi) - math.pi)
        u = np.linspace(0, 1, 26)[:, None]
        spot = lambda j, n: np.array(D[j]["grip"][n][:2] if n in SIDE.values() else D[j]["joints"][n][:2], float) * [side, 1]
        hand = np.mean([swing(spot(j, h + " shoulder"), spot(i, h + " shoulder"), spot(j, h), spot(i, h)) for h in hands], 0) * k      # the arc of the hand or hands
        hand = hand + (h0 - hand[0]) * (1 - u) + (h1 - hand[-1]) * u
        way = lambda q, hand=hand, a0=a0, a1=a1: hand + np.vstack([turned(q, a0 + (a1 - a0) * float(v)) for v in u[:, 0]]) * thing.unit
        tip = max(((corners[a] + corners[c]) / 2 for a, c in ((0, 1), (2, 3), (0, 2), (1, 3))), key=lambda q: float(np.linalg.norm(np.diff(way(q), axis=0), axis=1).sum()))
        w = way(tip)
        t = (w[-1] - w[-3]) / (np.linalg.norm(w[-1] - w[-3]) + 1e-9)
        step = np.diff(w, axis=0)
        go = np.linalg.norm(step, axis=1)
        long = sum(np.ptp(turned(corners, a0 + (a1 - a0) * (n + .5) / len(go)) @ q) for n, q in enumerate(step)) / max(go.sum(), 1e-6) * thing.unit      # what it measures along its way, at every moment of it: it turns while it flies
        go = float(go.sum()) / max(p["fling"][1] * k, float(long))
        if go > p["fling"][0]:
            far[f] = go, way, t, a1, {f - 1, f + 1} if thing.path else {start + rows[i - 1], start + rows[i + 1]}
    out, hands = {}, {start + rows[i] for i in mine}
    for f in sorted(far, key=lambda f: -far[f][0]):
        if not far[f][4] & set(out) and (f in hands or not far[f][4] & hands):
            out[f] = far[f][1:4]
    return out


def sweep(thing, c, f):
    """What is painted behind a thing in a hand that swings: dry strokes in its own colours, and ink. night/film.py calls it before it lays the thing down."""
    who = thing.holder                                         # with "then" every take of this person has a row of the thing for itself
    if not (getattr(who, "told", None) or {}).get("fling") or not thing.seen(f):
        return
    if not hasattr(thing, "swings"):
        thing.swings, thing.swept = {}, {}
    if id(who) not in thing.swings:
        try:
            thing.swings[id(who)] = _swings(thing, who)
        except Exception as e:
            thing.swings[id(who)] = {}
            print(f"  LOOK {thing.name}: no smear, scripts/night/rubber.py stops: {type(e).__name__}: {e}", flush=True)
    way = thing.swings[id(who)].get(f)                         # for one picture only, however long the drawing lies there
    if not way:
        return
    from .film import lit, plate
    if f not in thing.swept:
        room, big = thing.shot.camera.room(thing.away)
        m = thing.matrix(*_place(thing, f))
        thing.swept[f] = lit(plate(_swept(thing, who, f, *way, zlib.crc32(f"{thing.name} {f - who.start}".encode()) % 100003), sk.Matrix(), room, thing.shot.out * min(big, 2.5)), m.mapRect(thing.first.box), thing.shot.light) or False
    if thing.swept[f]:
        thing.swept[f].lay(c)


def _swept(thing, who, f, way, t, a, seed):
    """The strokes, in points of the frame. The thing is looked at from its way: where it is broad there is much paint, where it is thin one hair."""
    from .drawing import play
    d, rng, size = thing.drawing(f), np.random.default_rng([seed, 7]), 72
    finger = who.told["fling"][1] * who.size / who.told["head"]      # the length of a hand here
    b, foot = d.box, np.array(thing.foot, float)
    ax, ay = math.cos(a) * t[0] + math.sin(a) * t[1], -math.sin(a) * t[0] + math.cos(a) * t[1]      # its way, seen from the thing
    along, across = np.array([ax, ay]), np.array([-ay, ax])
    corners = np.array([(x, y) for x in (b.left(), b.right()) for y in (b.top(), b.bottom())], float) - foot
    lo, hi = (corners @ across).min(), (corners @ across).max()
    l0, l1 = (corners @ along).min(), (corners @ along).max()
    s = sk.Surface(size, size)
    c = s.getCanvas()
    c.clear(0)
    m = sk.Matrix()                                            # its way goes to the right, across is down
    kx, ky = size / (l1 - l0), size / (hi - lo)
    m.setAll(float(along[0] * kx), float(along[1] * kx), float(-(foot @ along + l0) * kx), float(across[0] * ky), float(across[1] * ky), float(-(foot @ across + lo) * ky), 0., 0., 1.)
    c.concat(m)
    play(c, d.ops)
    a_ = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType).astype(int)
    out, many, step = [], 5, size // 5
    outer, light = None, np.array([.3, .59, .11])
    for n in range(many):
        rowsof = a_[n * step:(n + 1) * step]
        y, x = np.nonzero(rowsof[..., 3] > 200)
        if len(x) < 12:
            continue
        paint = rowsof[y, x, :3]
        bright = paint @ light
        body = paint[bright > max(55., np.percentile(bright, 90) * .35)]
        body = body if len(body) > 8 else paint
        bins, count = np.unique(body // 24 @ [256, 16, 1], return_counts=True)
        top = bins[np.argsort(-count)][:3]
        shades = sorted((body[(body // 24 @ [256, 16, 1]) == q].mean(0) for q in top), key=lambda v: -float(v @ light))
        thick = len(np.unique(y)) / step * (hi - lo) / many
        spot = along * (l0 + (x.mean() + .5) / kx) + across * (lo + (n * step + y.mean() + .5) / ky)
        w = way(spot + across * rng.uniform(-.1, .1) * thick)
        if np.linalg.norm(np.diff(w, axis=0), axis=1).sum() < 1.1 * finger:
            continue
        wide = .92 * thick * thing.unit
        out.append(_fill(pull(w, wide, rng, int(np.clip(round(wide / (.07 * finger)), 5, 15)), .5, .04 + .2 * float(rng.random())), shades[int(rng.integers(0, min(2, len(shades))))], "body"))
        dist = float(np.linalg.norm(spot))
        if outer is None or dist > outer[0]:
            outer = dist, spot, paint[bright <= np.percentile(bright, 3) + 6].mean(0)
    if outer:
        far = np.array(outer[1])
        rim = far * (1 + .5 * (hi - lo) / many / max(np.linalg.norm(far), 1e-6)) if np.linalg.norm(far) > 1e-6 else far
        w = .045 * finger + 1.2
        for q, first in ((rim, rng.uniform(.25, .4)), (far * .8, rng.uniform(.4, .55))):
            out.append(_fill([dash(way(q), 0., w, rng, first, first + rng.uniform(.3, .42))], outer[2], "body"))
    return out
