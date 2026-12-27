"""PEOPLE WHO TALK AND LISTEN: a held drawing gets a body that breathes, thinks and answers. One word in the row of the person, in the storyboard:

    {"who": "ann", "take": "ann-waits", "lives": true}
    {"who": "ben", "take": "ben-waits", "lives": {"mood": "tired", "beats": [[40, "swallow"], [96, "nod"]]}}

Every line of the drawing is drawn anew on a body that has moved a little, with the same pen; nothing slides as one piece. It works on every take while it is held (also between two takes of "then", and it
steps back while a take moves by itself), and on people drawn in code (people/NAME.py). A picture from another program (people/NAME.png) stays as it is.

What comes by itself, never in a rhythm
    breath      before a sentence somebody breathes in, and the breath goes with the words: chest, collar bones, shoulders, neck; the cloth 2 to 4 pictures later. Between sentences nobody breathes by the clock
    eyes first  the head follows a look of "changes" 3 pictures later, the chest after it. Eyes that rest wander a few points
    a thought   8 pictures before every sentence the head comes up. After it, if there is time, a look aside
    stress      a small nod on the loud vowels, one of the sentence carries a turn of the shoulders
    listening   an answer 5 to 9 pictures after the strongest word of a sentence, by the mood: a nod, a swallow, a sinking, a start

Words of {"lives": {...}}, none is needed
    mood        calm tired afraid proud hurt angry eager cold
    beats       [[picture of the shot, "what"], ...]. One to three in three seconds, where a word or a thought is: nod no up sink left right tilt forward back shrug swallow start jaw breathe
                A number behind the word makes it larger or smaller: "nod 1.5"
    much        1; how large everything is. A face that fills the picture gets less by itself, somebody small in the picture more
    drift       0. Until December 2026 it was 1: everybody breathed by the clock, and in every rest longer than a second one small thing moved, head, weight or chest. On a whole film that read as "everyone constantly swaying for no reason". Movement needs a reason, rest needs none
    hands       "go" with the body or "stay" where they are. Without it a hand stays that holds something, touches something, or lies on a table or a knee. A hand that hangs goes along

A drawing bears about 9 degrees of turn and 8 of nod: more is held back, and wants another drawing (chart.py). Your own drawing program may use the numbers alone: score() gives every channel for every picture."""
import math
import re
import zlib

import numpy as np

from . import by, takes
from .drawing import HEAD, Clip, Drawing, Op, Wrong, extent, filled, outlines
from .face import Face

import bend

WORDS = {"mood", "beats", "much", "drift", "hands"}
BEATS = "nod no up sink left right tilt forward back shrug swallow start jaw breathe".split()
CHANNELS = ("turn", "nod", "roll", "up", "side", "down", "lean", "tip", "twist", "shrug", "breath", "swallow", "jaw")      # degrees for turn, nod, roll, tip, twist; heads for up, side, down, shrug; 0 to 1 for the last three
MOST = dict(turn=9., nod=8., roll=9., tip=4., twist=12., side=.08, down=.08, lean=.05, shrug=.10, up=.04)
SMALL = dict(turn=1.8, nod=1.6, roll=1.3, side=.014, twist=1.6, tip=.7)      # one small movement of a rest
OTHERS = 1.                                                    # how much of it all somebody gets whom a file of the film draws (night/by.py): these heads are large, and the same angle goes further
EARLY = 8                                                      # so many pictures before the shot are known: cloth looks back
MOODS = dict(      # pictures of one breath, how deep; size of the small movements; do the accents go down (1) or up (-1); how large they are; how a strong word is taken
    calm=dict(breath=84, deep=1., drift=1., way=.6, accent=1., hit="nod"), tired=dict(breath=92, deep=1.25, drift=.85, way=1., accent=.8, hit="sink"),
    afraid=dict(breath=50, deep=.8, drift=1.3, way=-.2, accent=.9, hit="start"), proud=dict(breath=88, deep=1.1, drift=.75, way=-.3, accent=.85, hit="up"),
    hurt=dict(breath=70, deep=1.2, drift=1., way=.9, accent=.8, hit="swallow"), angry=dict(breath=62, deep=1.2, drift=.8, way=.9, accent=1.3, hit="jaw"),
    eager=dict(breath=66, deep=1., drift=1.3, way=.2, accent=1.2, hit="nod"), cold=dict(breath=96, deep=.7, drift=.6, way=.5, accent=.7, hit="tilt"))


def ease(u):
    u = np.clip(u, 0., 1.)
    return u * u * (3 - 2 * u)


# -------------------------------------------------------------------- what the body does, in numbers
class Score:
    """Every channel is a sum of soft steps. go: to a value, a little past it, and settled some pictures later. bump: there and back."""

    def __init__(self, n):
        self.n, self.f = n, np.arange(-EARLY, n + EARLY, dtype=float)
        self.v, self.now, self.busy, self.acts = {c: np.zeros(len(self.f)) for c in CHANNELS}, dict.fromkeys(CHANNELS, 0.), [], []

    def add(self, c, at, much, long, past=0., rest=8):
        u = (self.f - at) / long
        self.v[c] += much * np.where(u < 1, ease(u) * (1 + past), 1 + past * (1 - ease((self.f - at - long) / rest)))

    def go(self, c, at, to, long=12, past=0.):
        self.add(c, at, to - self.now[c], long, past)
        self.now[c] = float(to)

    def bump(self, c, peak, much, rise=8, fall=14, stay=0):
        self.add(c, peak - rise, much, rise)
        self.add(c, peak + stay, -much, fall)

    def act(self, a, z, say):
        self.busy.append((a, z))
        self.acts.append((int(a), say))

    def free(self, a, z):
        return not any(a < y and z > x for x, y in self.busy)

    def at(self, f):
        i = int(np.clip(round(f) + EARLY, 0, len(self.f) - 1))
        return {c: float(v[i]) for c, v in self.v.items()}


def score(n, said=(), heard=(), looks=(), mood="calm", beats=(), much=1., drift=0., seed="", calm=()):
    """said, heard: sentences as (first, stop, [stressed pictures]). looks: [(picture, right, down)] where the eyes go, by how much, each -2 to 2. calm: pictures on which the body is moved by somebody else, a take."""
    if mood not in MOODS:
        raise ValueError(f"no mood is called {mood!r}. There are: {', '.join(MOODS)}")
    s, m, r, k = Score(n), MOODS[mood], np.random.default_rng(zlib.crc32(str(seed).encode())), float(much)
    some = lambda a, z: float(r.uniform(a, z))
    # what somebody says
    for j, (a, z, stress) in enumerate(said):
        if a > 3:                                              # the thought comes before the words
            s.go("nod", a - 8, s.now["nod"] - 1.8 * k * m["accent"], 9)
            s.go("up", a - 8, .010 * k, 9)
            s.act(a - 8, a + 1, "a thought before the sentence")
        home, big = s.now["nod"] + (1.1 * k if a > 3 else 0), stress[int(r.integers(len(stress)))] if stress else None
        for i, x in enumerate(stress):
            way = 1 if r.random() < .5 + .5 * m["way"] else -1
            s.bump("nod", x, way * k * m["accent"] * some(2.3, 3.4) * (1. if i == 0 else .75), int(r.integers(7, 10)), int(r.integers(13, 18)))
            s.act(x - 7, x + 13, "on the vowel")
            if r.random() < .6:
                s.go("roll", x - 5, r.choice([-1, 1]) * 1.3 * k, 13)
        if big is not None:
            side = -np.sign(s.now["twist"]) or r.choice([-1, 1])
            s.go("twist", big - 7, side * 3.4 * k, 14, .1)
            s.go("side", big - 6, side * .012 * k, 14)
            s.bump("shrug", big, .016 * k, 9, 18)
            s.act(big - 7, big + 10, "the shoulders carry one word")
        s.go("nod", z + 2, home, 14)
        s.go("up", z + 2, 0, 16)
        after = said[j + 1][0] if j + 1 < len(said) else n
        if after - z > 34:
            d = r.choice([-1, 1]) * 2.4 * k
            s.add("turn", z + 6, d, 12)
            s.add("turn", min(after - 14, z + 28), -d, 13)
            s.act(z + 6, z + 18, "a look aside")
    # what somebody hears: an answer to the strongest word, 5 to 9 pictures later, and not to every sentence
    last = -99
    for a, z, stress in heard:
        if stress and (x := stress[-1] + int(r.integers(5, 10))) - last > 44 and x < n - 6:
            _beat(s, x, m["hit"], k * (1. if r.random() < .6 else .7), r)
            last = x
    # the head follows the eyes
    for f, right, down in looks:
        if abs(right) > .15:
            s.go("turn", f + 3, float(np.clip(s.now["turn"] + 4.2 * right * k, -7, 7)), 12, .1)
            s.go("twist", f + 7, s.now["twist"] + 1.4 * np.sign(right) * k, 15)
        if abs(down) > .15:
            s.go("nod", f + 3, s.now["nod"] + 3. * down * k, 12)
        s.act(f + 2, f + 16, "the head follows the eyes")
    for f, words in sorted(beats, key=lambda b: b[0]):
        one, _, size = str(words).partition(" ")
        if one not in BEATS:
            raise ValueError(f"no beat is called {one!r}. There are: {', '.join(BEATS)}")
        _beat(s, f, one, k * float(size or 1), r)
    # the rests: always one thing, never two, never the same one twice, never as long as the last one
    f, before, at = some(-9, -3), None, {}
    while drift > 0 and f < n:
        nxt = min([a for a, z in s.busy if a > f] or [n + 40])
        long = min(some(12, 18), max(nxt - f + 3, 0))
        if long < 9 or not s.free(f + 1, f + long - 4):
            f += 3
            continue
        c = r.choice([q for q in SMALL if q != before])
        to = some(.6, 1.) * SMALL[c] * (-1 if at.get(c, 0) > 0 or c not in at and r.random() < .5 else 1) * k * m["drift"] * drift
        s.add(c, f, to - at.get(c, 0.), long, .05)
        if c == "side":                                        # the weight goes over, the head stays upright
            s.add("roll", f + 2, -(to - at.get(c, 0.)) * 50, long + 2)
        at[c], before, f = to, c, f + long + some(-6, 1)
    _breath(s, said, beats, m, r, k, drift)
    for a, z in calm:                                          # a take moves the body now: only the breath goes on
        w = 1 - .75 * ease((s.f - a + 8) / 8) * (1 - ease((s.f - z) / 10))
        for c in CHANNELS:
            if c != "breath":
                s.v[c] *= w
    for c, most in MOST.items():                               # softly held inside what a drawing bears
        q = np.abs(s.v[c]) / most
        s.v[c] = np.where(q > .7, np.sign(s.v[c]) * most * (.7 + .3 * np.tanh((q - .7) / .3)), s.v[c])
    return s


def _breath(s, said, beats, m, r, k, drift):
    """Who speaks breathes in before the sentence and lets it go with the words. By the clock (in over 38 parts of a hundred, out over 47, a rest) only with "drift": it reads as swaying."""
    keys, f = [(-EARLY - 60, .05), (s.n + 90, .05)], -float(r.uniform(.1, .7)) * m["breath"] - EARLY
    own = sorted([(max(a - 12, 0), "said", z) for a, z, _ in said] + [(a, "deep", a + 40) for a, w in beats if str(w).startswith("breathe")])
    while f < s.n + 40:
        q = next((o for o in own if o[0] >= f - 6), None)
        long = m["breath"] * float(r.uniform(.86, 1.14))
        high = m["deep"] * float(r.uniform(.85, 1.12))
        if q and q[0] < f + long * .7:
            own.remove(q)
            f = max(q[0], f)
            keys += [(f, .12), (f + 11, 1.15 * m["deep"] * (1.3 if q[1] == "deep" else 1)), (max(q[2], f + 26), .08)]
            f = max(q[2], f + 26) + 4
        else:
            keys += [] if drift <= 0 else [(f, .05), (f + .38 * long, high), (f + .44 * long, .97 * high), (f + .88 * long, .05)]
            f += long
    x, y = np.array(sorted(keys)).T
    i = np.clip(np.searchsorted(x, s.f, side="right") - 1, 0, len(x) - 2)
    b = y[i] + (y[i + 1] - y[i]) * ease((s.f - x[i]) / np.maximum(x[i + 1] - x[i], 1e-6))
    s.v["breath"] = b
    s.v["nod"] -= .55 * k * b                                  # the head floats on it


def _beat(s, f, one, a, r):
    now, side = s.now, r.choice([-1, 1])
    long = 18
    if one == "nod":
        s.bump("nod", f + 9, 3.8 * a, 9, 15)
        long = 24
    elif one == "no":
        for at, d, t in ((0, 1., 9), (9, -1.9, 12), (21, .9, 13)):
            s.add("turn", f + at, d * side * 3.4 * a, t)
        long = 34
    elif one == "up":
        s.go("nod", f, now["nod"] - 3.4 * a, 12, .1)
        s.go("up", f, .012 * a, 13)
    elif one == "sink":
        s.go("nod", f, now["nod"] + 3.6 * a, 16, .08)
        s.add("shrug", f + 4, -.012 * a, 18)
        s.add("down", f + 4, .010 * a, 20)
        long = 22
    elif one in ("left", "right"):
        d = -1 if one == "left" else 1
        s.go("turn", f, now["turn"] + d * 4.5 * a, 12, .1)
        s.go("twist", f + 4, now["twist"] + d * 2. * a, 15)
    elif one == "tilt":
        s.go("roll", f, (now["roll"] and -np.sign(now["roll"]) or side) * 3. * a, 13, .08)
    elif one == "forward":
        s.go("lean", f, now["lean"] + .03 * a, 16)
        s.go("nod", f + 3, now["nod"] - 1.4 * a, 13)
    elif one == "back":
        for i, c in enumerate(("turn", "nod", "roll", "twist", "lean", "side", "up")):
            s.go(c, f + i // 2, 0., 14)
    elif one == "shrug":
        s.bump("shrug", f + 9, .06 * a, 9, 16, 3)
        s.bump("nod", f + 10, -1.6 * a, 9, 15)
        long = 28
    elif one == "swallow":
        s.bump("swallow", f + 7, min(1.2, a + .3), 7, 9)
        s.bump("nod", f + 7, 1.4 * a, 8, 13)
        long = 20
    elif one == "start":
        s.bump("shrug", f + 7, .05 * a, 7, 20, 2)
        s.bump("nod", f + 7, -3. * a, 7, 18)
        s.bump("lean", f + 6, -.010 * a, 6, 20)
        long = 26
    elif one == "jaw":
        s.bump("jaw", f + 5, 1., 5, 14, 20)
        s.bump("nod", f + 11, 1.6 * a, 12, 18, 10)
    elif one == "breathe":
        s.bump("shrug", f + 14, .02 * a, 13, 24)
        s.bump("nod", f + 15, -1.4 * a, 14, 22)
        long = 36
    s.act(f - 1, f + long, one)


# -------------------------------------------------------------------- on which pictures there is a new drawing
def speed(s):
    """How far the head goes on every picture, in degrees; a hundredth of a head counts like half a degree."""
    d = lambda c: np.abs(np.diff(s.v[c], prepend=s.v[c][0]))
    return d("turn") + d("nod") + d("roll") + 50 * (d("side") + d("down") + d("up") + d("shrug")) + 1.2 * d("breath") + .4 * (d("twist") + d("tip")) + 2 * d("swallow") + 60 * d("lean")


def pictures(s, phase=0, own=(), least=.16, fast=.62):
    """For every picture of the shot the moment that is drawn on it: on twos, a whole quick stretch on ones, and nothing new where nothing has moved. own: pictures on which the take itself changes; then only there."""
    v = speed(s)[EARLY:EARLY + s.n]
    way, quick = np.cumsum(v), v > fast
    ones, i = np.zeros(s.n, bool), 0
    while i < s.n:
        j = i
        while j < s.n and quick[j]:
            j += 1
        if j - i >= 4:
            ones[max(0, i - 1):j + 1] = True
        i = max(j, i + 1)
    own, out, last = sorted(own), [], 0
    near = lambda f: any(abs(f - q) <= 2 for q in own)
    for f in range(s.n):
        due = f in own or (not near(f) and (ones[f] or (f - phase) % 2 == 0) and way[f] - way[last] >= least)
        last = f if f == 0 or due else last
        out.append(last)
    return out


# -------------------------------------------------------------------- the drawing on a body that has moved
def _bones(state, turn, side, k=1.):
    """The channels as bend.py wants them. A nod is seen as a turning in the picture from the side, and as a face that goes down from the front; a tilted head the other way round. side: -1 for a drawing that is laid the other way round."""
    a = math.radians(min(abs(turn), 90))
    b = state["breath"]
    return dict(lean=state["lean"], tip=state["tip"], down=state["down"] - .004 * b - .6 * state["up"], side=state["side"] * side, breath=.013 * b, shrug=state["shrug"] + .014 * b, nod=state["nod"] * math.sin(a),
                hang=.75, roll=state["roll"] * side * math.cos(a), twist=state["twist"] * side, swallow=state["swallow"])


def late(t, x):
    """So many pictures after the bones the cloth goes: the seam on the shoulder 1, the front 2 to 3, armpit and sleeve 4. t: heads below the middle of the head, x: heads beside it."""
    return 1.2 * ease((t - .75) / .25) + 1.4 * ease((t - 1.) / .5) + 1.4 * ease((np.abs(x) - .6) / .45) * ease((t - .8) / .4)


def _through(b, q, bones, arm, stay):
    """Points of one kind (trunk, arm, hair, face) through the body; what is cloth goes where the body was some pictures ago."""
    q = np.asarray(q, float).reshape(-1, 2)
    if not len(q):
        return q
    l = late((q - b.head) @ b.down / b.T, (q - b.head) @ np.array([b.down[1], -b.down[0]]) / b.T) if arm != "hair" else np.zeros(len(q))
    out = np.zeros_like(q)
    for i in range(int(l.min()), int(np.ceil(l.max())) + 1):
        w = np.clip(1 - np.abs(l - i), 0, 1)
        if (on := w > 0).any():
            out[on] += w[on, None] * b.go(q[on], bones(i), arm, stay)
    return out


GIANT = 180                                                    # pieces of an edge, forty heads: on no figure (drawing.GIANT)


def fine(text, most):
    """The same path with more points on its long pieces. Only points are moved: a shadow with two corners far apart would no longer reach the edge of the cloth that it covers."""
    out, now, begin = ["E"] if text.startswith("E") else [], None, None      # the mark of a shape with a hole (dressed.py): without it the opening of a cuff was filled with wool
    for sign, numbers in re.findall(r"([MLCQZ])([^MLCQZ]*)", text):
        v = [float(x) for x in bend.NUMBER.findall(numbers)]
        P = [np.array(v[i:i + 2]) for i in range(0, len(v), 2)]
        step = {"M": 1, "L": 1, "Q": 2, "C": 3}.get(sign, 0)
        if sign == "Z":
            if now is not None and begin is not None and 0 < (n := int(np.hypot(*(begin - now)) // most)) < GIANT:
                out += ["L" + " ".join(f"{x:g}" for x in now + (begin - now) * (i + 1) / (n + 1)) for i in range(n)]
            out.append("Z")
            now = begin
            continue
        for i in range(0, len(P), step):
            q = P[i:i + step]
            if sign == "M" and i == 0:
                begin = q[0]
                out.append("M" + " ".join(f"{x:g}" for x in q[0]))
            else:
                K = [now, *q]
                n = 1 + int(sum(np.hypot(*(b - a)) for a, b in zip(K, K[1:])) // most)
                n = n if n < GIANT else 1
                for j in range(n):                             # the piece from j / n to (j + 1) / n, cut out by halving at both ends
                    L, u = K, j / n
                    if u:
                        L = _cut(L, u)[1]
                    L = _cut(L, (1 / n) / (1 - u))[0] if j < n - 1 else L
                    out.append(("L", "Q", "C")[len(K) - 2] + " ".join(f"{x:g}" for p in L[1:] for x in p))
            now = q[-1]
    return "".join(out)


def _cut(p, u):
    """A line or a curve cut in two at u."""
    a, b = [p[0]], [p[-1]]
    while len(p) > 1:
        p = [x + (y - x) * u for x, y in zip(p, p[1:])]
        a.append(p[0])
        b.insert(0, p[-1])
    return a, b


def bent(d, bones, stays=(), lines=True):
    """A drawing of a take, drawn anew: every point of every line on the moved body, the pen as wide as before. bones(i): the body i pictures ago. stays: "L", "R", the hands that lie on something.
    lines=False: only its joints, grips and the points of the face, forty times as fast."""
    if not lines and "_body" not in d:
        d["_body"] = bend.Body(d, np)
    if lines and "_kinds" not in d:                                      # once for each drawing: which points belong to what, and the text between them
        paths, d["_ops"], kinds = bend.by_parts(d)
        d["_kinds"] = [(kinds.get(i), bend.NUMBER.split(p), np.array([float(x) for x in bend.NUMBER.findall(p)]).reshape(-1, 2)) for i, p in enumerate(fine(q, .22 * d["head"]) for q in paths)]
        d["_body"] = d.get("_body") or bend.Body(d, np)
    b, K = d["_body"], d["_kinds"] if lines else []
    texts = [None] * len(K)
    for kind in {k for k, _, _ in K}:
        mine = [i for i, q in enumerate(K) if q[0] == kind]
        q = _through(b, np.concatenate([K[i][2] for i in mine]), bones, kind, kind in tuple(stays))
        at = 0
        for i in mine:
            text, m = K[i][1], len(K[i][2])
            v = np.round(q[at:at + m].reshape(-1), 2).tolist()
            at += m
            texts[i] = "".join(x for pair in zip(text, (f" {y:g}" for y in v)) for x in pair) + text[-1]
    limb = lambda n: n.split()[0][0].upper() if n.split()[-1] in ("elbow", "wrist") else None
    one = lambda p, kind=None: _through(b, p, bones, kind, kind in tuple(stays))[0].tolist()
    way = lambda n: lambda p: _through(b, p, bones, n[0].upper(), n[0].upper() in tuple(stays))      # what goes with the hand of that side
    hands = {**({"held": {n: {**h, "line": [one(p, n[0].upper()) for p in h["line"]]} for n, h in d["held"].items()}} if "held" in d else {}),
             **({"fronts": {n: bend.path(fine(p, .22 * d["head"]), way(n)) if p else p for n, p in d["fronts"].items()}} if lines and "fronts" in d else {})}
    return {**{k: v for k, v in d.items() if k not in ("_kinds", "_body", "_paths", "_ops")}, **({"paths": texts, "ops": d["_ops"]} if lines else {}), **hands, "face": {**d["face"], "points": {n: one(p) for n, p in d["face"]["points"].items()}},
            "joints": {n: one(p, limb(n)) for n, p in d["joints"].items()}, "grip": {n: one(p[:2], n[0].upper()) for n, p in d["grip"].items()}}


def bent_ops(d, bones):
    """The same for a drawing in code (people/NAME.py). It knows only its head; the body under it is taken as a usual one. Arms on a table (the part "front") stay where they lie."""
    if not hasattr(d, "points"):
        h = d.places["head"]
        down, T = h["down"], d.head
        d.body = bend.Body({"head": T, "face": {"points": {"crown": h["crown"], "chin": h["chin"]}, "turn": 0}, "joints": {"skull on neck": h["chin"] - .10 * T * down, "spine bottom": d.middle + 3.3 * T * down}}, np)
        d.points = {}
        for x in [q for o in d.ops for q in (o, *o.clips)]:
            if x.path is not None and getattr(x, "kind", "fill") == "fill":
                d.points[id(x)] = outlines(x.path, .035 * T)
    kind = lambda part: "hair" if part == "hair" else None if part in HEAD else "body"
    done = {}

    def path(x):
        if id(x) not in d.points:
            return x.path
        if id(x) not in done:
            L = d.points[id(x)]
            if not L:
                return x.path
            q = np.split(_through(d.body, np.concatenate(L), bones, kind(x.part), False), np.cumsum([len(v) for v in L])[:-1])
            done[id(x)] = filled(q, x.path)
        return done[id(x)]
    cuts, ops = {}, []
    for o in d.ops:
        if id(o.clips) not in cuts:                            # neighbours that shared a cut go on sharing it
            cuts[id(o.clips)] = tuple(Clip(path(q), q.how, q.part) for q in o.clips)
        ops.append(Op(o.kind, o.part, o.block, cuts[id(o.clips)], o.paint, path(o), o.what, o.matrix))
    new = object.__new__(Drawing)
    new.__dict__.update({k: v for k, v in d.__dict__.items() if k not in ("points", "body")}, ops=ops, reading=None)
    head = lambda p: _through(d.body, p, bones, None, False)[0]
    new.places = {**d.places, "head": {**d.places["head"], "crown": head(d.places["head"]["crown"]), "chin": head(d.places["head"]["chin"])}}
    v = new.places["head"]["chin"] - new.places["head"]["crown"]
    old = d.places["head"]["chin"] - d.places["head"]["crown"]
    a = math.atan2(v[1], v[0]) - math.atan2(old[1], old[0])
    x, y = d.places["head"]["down"]
    new.places["head"]["down"] = np.array((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)))
    new.box = extent(ops + d.front) or d.box
    return new


# -------------------------------------------------------------------- one person of one shot
def sentences(line, start):
    """A line as sentences: (first, stop, [stressed pictures]) in pictures of the shot. A rest of a quarter of a second ends one."""
    parts, loud, out = line["parts"], np.asarray(line["loud_at"], float), []
    for a, z in parts:
        if out and a - out[-1][1] < 6:
            out[-1][1] = z
        else:
            out.append([a, z])
    done = []
    for a, z in out:
        q, stress = loud[int(a):int(z)], []
        for i in sorted(range(len(q)), key=lambda i: -q[i]):
            if q[i] > .55 * q.max() and all(abs(i - j) >= 13 for j in stress) and len(stress) < 1 + len(q) // 22:
                stress.append(i)
        done.append((start + a, start + z, sorted(start + a + i for i in stress)))
    return done


class Life:
    """What lives of one person during one shot. Two rows of one person ("then") get the same numbers, so nothing jumps where one take hands over to the next."""

    def __init__(self, shot, person, told, phase):
        told = {} if told is True else {"mood": told} if isinstance(told, str) else dict(told)
        where = f"shot {shot.name}, {person.who}"
        if bad := set(told) - WORDS:
            raise Wrong(f"{where}: \"lives\" knows no {', '.join(sorted(bad))}. It knows: {', '.join(sorted(WORDS))}")
        self.phase, self.hands, row = phase, told.pop("hands", None), person.row
        said, heard = [], []
        for line, start in shot.film.lines_in(shot):
            (said if line["who"] == person.who else heard).extend(q for q in sentences(line, start) if q[1] > 0 and q[0] < shot.n)
        mine, looks = [p for p in shot.persons if p.who == person.who], set()
        for p in mine:                                         # the looks of "changes": the head follows them
            now = {**p.row.get("state", {}), **p.row.get("face", {})}
            for f, change in sorted((q for q in p.row.get("changes", ()) if q[0] != "hears"), key=lambda q: q[0]):
                a, z = now.get("look", (0, 0)), change.get("look", now.get("look", (0, 0)))
                if tuple(a) != tuple(z):
                    looks.add((int(f), float(z[0]) - float(a[0]), float(z[1]) - float(a[1])))
                now.update(change)
        self.own = own = sorted({p.start + r for p in mine if hasattr(p, "told") and p.row.get("take") for r in p.told["rows"][1:] if 0 < p.start + r < shot.n and p.there(p.start + r)})
        calm = []
        for f in own:                                          # a take that moves by itself
            if calm and f - calm[-1][1] <= 6:
                calm[-1][1] = f
            else:
                calm.append([f, f])
        size = person.size * 900 / shot.film.h                 # a face that fills the picture moves less, somebody small in it more
        if by.is_by(getattr(person, "told", {})):
            size *= by.big(person.told)                        # their heads are larger than the measure they stand on
        told["much"] = float(told.get("much", 1)) * float(np.clip((430 / max(size, 1)) ** .55, .33, 1.7))
        told["drift"] = float(told.get("drift", 0)) * float(np.clip((430 / max(size, 1)) ** .4, 1., 1.6))
        try:
            self.score = score(shot.n, sorted(said), sorted(heard), sorted(looks), seed=f"{shot.name} {person.who}", calm=calm, **told)
        except ValueError as e:
            raise Wrong(f"{where}, \"lives\": {e}") from None
        self.at = pictures(self.score, phase, own)
        self.eyes = self._wander(shot.n, f"{shot.name} {person.who} eyes", {q[0] for q in looks}, said)

    def _wander(self, n, seed, looks, said):
        """Eyes that rest wander a few points, two or three times in five seconds, never close to a look that is ordered."""
        r, out, now, f = np.random.default_rng(zlib.crc32(seed.encode())), [], (0., 0.), 0
        nxt = int(r.integers(14, 36))
        for f in range(n):
            if any(-4 <= f - q <= 14 for q in looks):
                now, nxt = (0., 0.), max(nxt, f + 12)
            elif f >= nxt:
                now = (float(r.choice([-1, 1]) * r.uniform(.07, .16)), float(r.uniform(-.06, .08))) if now == (0., 0.) or r.random() < .5 else (0., 0.)
                nxt = f + int(r.choice([r.integers(12, 24), r.integers(34, 62)]))
            out.append(now)
        return out

    def face(self, words, f, turned=0.):
        """The face with what the head does. turned: how far the drawn head looks to a side, degrees. None: somebody drawn by a file of the film, whose head nods with the bend (night/by.py, nodded)."""
        s, look = self.score.at(f), self.eyes[min(max(f, 0), len(self.eyes) - 1)]
        a = math.radians(min(abs(turned), 90)) if turned is not None else math.pi / 2
        out = {**words, "turn": float(np.clip(words["turn"] + s["turn"], -10, 10)), "nod": float(np.clip(words["nod"] + s["nod"] * math.cos(a), -8, 6)), "look": np.clip(words["look"] + look, -1, 1)}
        if s["jaw"] > .05:                                     # the jaw sets: lips pressed, lower lids up
            out["squint"] = max(out["squint"], .4 * s["jaw"])
            out["mouth"] = {**out["mouth"], "width": out["mouth"]["width"] - .05 * s["jaw"], "jaw": out["mouth"]["jaw"] - 1.6 * s["jaw"]}
        return {**out, "turn": round(out["turn"], 2), "nod": round(out["nod"], 2)}

    def bones(self, f, turned, side):
        kept = {}

        def at(i):
            if i not in kept:
                kept[i] = _bones(self.score.at(f - i), turned, side)
            return kept[i]
        return at

    def bend(self, d, f, mirror, stays):
        """A drawing of somebody whom a file of the film draws, as it is on picture f: only bones, so it learns how it is bent, and night/by.py bends what it has painted once. None: this trunk cannot be bent."""
        a, side = math.radians(float(d["face"].get("turn") or 0)), -1 if mirror else 1

        def bones(i):                                          # by.py sees by itself what of a nod is a turn in the picture. There is no larynx under these chins
            s = {c: v * (1. if c in ("breath", "jaw") else OTHERS) for c, v in self.score.at(f - i).items()}
            return {**_bones(s, 0., side), "nod": s["nod"], "roll": s["roll"] * side * abs(math.cos(a)), "swallow": 0.}
        try:
            return by.bent(bend, d, bones(0), stays, [bones(i) for i in range(1, 6)])
        except ValueError:
            return None

    def spots(self, person, i, f, mirror, stays):
        """What drawing() would say about the joints and grips of drawing i on picture f, or None. Nothing is drawn."""
        d = person["drawings"][i]
        if d.get("_tight"):
            return None
        try:
            return bent(d, self.bones(f, float(d["face"].get("turn") or 0), -1 if mirror else 1), stays, lines=False)
        except (ValueError, KeyError):
            return None

    def drawing(self, home, name, person, i, f, mirror, zoom, front, stays):
        """Drawing i of a take as it is on picture f."""
        d = person["drawings"][i]
        if "_tight" not in d:                                  # from above, or far bent: this trunk cannot be moved, the head and the face still can
            try:
                bent(d, self.bones(-EARLY, 0., 1), ())
                d["_tight"] = False
            except (ValueError, KeyError):
                d["_tight"] = True
        if d["_tight"]:
            return None
        new = bent(d, self.bones(f, float(d["face"].get("turn") or 0), -1 if mirror else 1), stays)
        zoom = 2 ** (round(np.log2(max(zoom, 1e-3)) * 8) / 8)
        out = Drawing(home, "people", name, None, mirror, zoom, paint=lambda c: takes.figure().draw(c, new, person["look"], front))
        out.told, out.side = new, -1 if mirror else 1
        return out


def lay(d):
    """Which hands lie on something? A hand that hangs beside the body goes with it."""
    j, out = d["joints"], ""
    for w in ("left", "right"):
        g, s, hips = d["grip"][w], j.get(f"{w} shoulder"), j.get("hips middle")
        if s and hips and not (g[1] > hips[1] - .3 * d["head"] and abs(g[0] - s[0]) < .5 * (g[1] - s[1])):
            low = g[1] > hips[1] - 1.1 * d["head"]             # a hand at belt height or lower: on a knee, a table, a rail. Higher ones are carried by the body
            out += w[0].upper() if low else ""
    return out


def apply(shot):
    """Gives every person with "lives" in the row a body that lives. Who speaks first is drawn on the even pictures, the next one on the odd ones: so the picture is never quite still."""
    who = [p.who for p in shot.persons if p.row.get("lives")]
    if not who:
        return
    first = [q["who"] for q, _ in sorted(shot.film.lines_in(shot), key=lambda q: q[1])]
    order = sorted(dict.fromkeys(who), key=lambda w: first.index(w) if w in first else 99)
    for p in shot.persons:
        if p.row.get("lives"):
            p.life = Life(shot, p, p.row["lives"], order.index(p.who) % 2)
