"""The cast. A person is a list of numbers (CAST) and one drawing that reads them. To add somebody, copy an entry of CAST and change the numbers and the clothes.

    p = Person("mara", 700, 560, 1.2, turn=.4, look=(.8, .3), mouth="smile")   # (700, 560) is the pit of the neck, 1.2 the size
    p.arm("R", "point", touch=(1200, 640))                                     # what an arm does (limbs.py explains the words)
    p.draw(c)                                                                  # everything: far arms, body, head, near arms

Something between body and hands, for example a table:   p.body(c);  table(c);  p.arms(c)
An arm that you do not mention hangs at rest. An arm that you mention twice does what you said last. So nobody ever has three arms, or one.

turn    -1 … 1   the whole person turns to the viewer's left or right; .4 is a good three-quarter view. face= turns the head alone
look    (x, y)   where the eyes look, -1 … 1 each, plus is right and down. Eyes move first, then the head, then the body
lids    0 open, .3 tired, 1 shut, -.3 wide open.   smile 0 … 1 pushes the cheeks up under the eyes
brow    (up, worry)   up 0 … 1 lifts the brows, worry 1 draws the inner ends up, worry -1 pulls them down: anger
mouth   rest smile ah ee oh mm
view    front, back, or side view: right, left. In side view the arms are called "near" and "far"
wear    other clothes for this shot: wear=dict(top="coat", main="night", cuff="coat", sleeve=2)
curve   degrees the back is round: how much further the neck leans than the hips, clockwise like lean. Bodies that push, reach, laugh or get up need lean AND curve; tilt then lifts the head again
shrug   how high the shoulders are pulled up: one number, or (first arm, second arm) as in (L, R) or (far, near). 15 is a deep breath, 26 a fright
Legs    p.stand(ground=930) p.sit(…) p.rise(ground, t) p.crouch(…) p.step_up(…) p.feet(…): legs.py. Without one of these the person is drawn without legs, for close shots. Walking: walk.py
tilt    degrees the head leans to the right.   lean  degrees the whole body leans.   breath 0 … 1 lifts the chest a little"""
import itertools
import math
from contextlib import contextmanager, nullcontext
import numpy as np
import legs
import limbs
import pen
import views
from pen import Shape, ink, wash, form, shadow, tone, mix, inside, path, at, ell, box
from timing import clip, lerp

CAST = {
    "mara": dict(skin="skin", hair="hair", style="bun", streak="hair2", jaw=0., chin=0, nose=1., brow=8, blush=.35, age=1,
                 wear=dict(main="wool", trim="wool", cuff="knit", top="cardigan", shirt="shirt", bottom="skirt", skirt="roof", sock="check", shoe="wood2"), wide=1., arm=1., hand=.92),
    # The same drawing with other numbers: broad jaw, big nose, a beard, bald under a cap, sleeves rolled up, an apron
    "teo": dict(skin="skin2", hair="hair2", style="cap", streak=None, jaw=.16, chin=8, nose=1.35, brow=13, blush=.2, age=1, beard=True,
                wear=dict(main="shirt", trim="shirt", cuff="shirt", top="apron", shirt="shirt", apron="apron", cap="wool2", sleeve=1.35, bottom="trousers", low="wall2", shoe="soil"), belly=14, wide=1.16, arm=1.12, hand=1.02),
}


HEM = dict(cardigan=486, jumper=470, apron=630, coat=758)       # where the clothes end, below the pit of the neck. The hip joints lie at 420

NUMBER = itertools.count()


class Person:
    up, fore = 205, 188                                       # length of the upper arm and of the forearm

    def __init__(self, who, x, y, k=1., turn=0., face=None, look=(0, 0), lids=0., smile=0., brow=(0, 0), mouth="rest", tilt=0., lean=0., breath=0., nod=0., name=None, view="front", wear=None, curve=0., shrug=0.):
        if who not in CAST:
            raise KeyError(f"nobody called {who!r} in CAST; there are {', '.join(CAST)}")
        self.n = CAST[who]
        self.name, self.x, self.y, self.k = name or who, x, y, k
        self.turn, self.t = turn, turn if face is None else face
        self.look, self.lids, self.smile, self.brow, self.mouth, self.tilt, self.lean, self.breath, self.nod = look, lids, smile, brow, mouth, tilt, lean, breath, nod
        self.skin, self.wear, self.hand, self.arm_width = self.n["skin"], dict(self.n["wear"], **(wear or {})), self.n["hand"], self.n["arm"]
        if view not in ("front", "back", "left", "right"):
            raise ValueError("view is 'front', 'back', 'left' or 'right': the way the person looks, as the viewer sees it")
        self.view, self.dir = view, {"right": 1, "left": -1}.get(view, 0)
        self.does, self.legs, self.swing, self.late = {}, {}, (0., 0.), None                 # swing: how far near shoulder and near hip stand before the far ones
        self.curve, self.shrug = curve, shrug if isinstance(shrug, (tuple, list)) else (shrug, shrug)
        self.id = next(NUMBER)                                # the gate tells people apart by it, also two with the same name
        self.hips = 1.                                        # how far apart the hips are; less in the middle of a turn

    # -------------------------------------------------- where things are
    def place(self, c):
        """The person's own coordinates: (0, 0) is the pit of the neck."""
        a = math.radians(self.lean)
        return at(c, self.x + 420 * self.k * math.sin(a), self.y + 420 * self.k * (1 - math.cos(a)), self.k, self.lean)

    def inward(self, q):
        """A point of the picture, in the person's own coordinates."""
        a = math.radians(self.lean)
        x, y = (q[0] - self.x) / self.k - 420 * math.sin(a), (q[1] - self.y) / self.k - 420 * (1 - math.cos(a))
        return np.array((x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)))

    def outward(self, q):
        """A point of the person's own coordinates, in the picture."""
        a = math.radians(self.lean)
        x, y = q[0], q[1] - 420
        return self.x + self.k * (x * math.cos(a) - y * math.sin(a)), self.y + self.k * (420 + x * math.sin(a) + y * math.cos(a))

    def grip(self, side):
        """Where the thing is that this hand holds: put the light of a lantern there."""
        q = limbs.pose(self, side, **self.does[side])
        return self.outward(q["W"] + legs.turned(q["grip"], q["angle"]))

    def bend(self, q):
        """Points of a straight trunk, and where the round back takes them. The spine is a piece of a circle that begins at the hips."""
        q = np.array(q, float).reshape(-1, 2)
        if abs(self.curve) < 1e-6:
            return q
        c, h = math.radians(self.curve), legs.HIP
        u = np.clip((h - q[:, 1]) / h, 0, None)
        a, over = c * np.minimum(u, 1), np.maximum(u - 1, 0) * h                                # above the pit of the neck it goes on straight
        x = h / c * (1 - np.cos(a)) + over * np.sin(a)
        y = h - h / c * np.sin(a) - over * np.cos(a) + np.maximum(q[:, 1] - h, 0)
        return np.stack([x + q[:, 0] * np.cos(a), y + q[:, 0] * np.sin(a)], 1)

    def spine(self, way=1):
        """For pen.bent(). way=-1: the trunk is drawn mirrored."""
        return (lambda q: self.bend(q * (way, 1)) * (way, 1)) if self.curve else None

    def shoulder(self, side):
        """Everything an arm needs to grow out of this body: joint, collar, slope of the shoulder, armpit."""
        j = self.straight(side)
        if not self.curve:
            return j
        S, top, pit = self.bend([j["S"], j["top"], j["pit"]])
        return dict(S=tuple(S), top=tuple(top), pit=tuple(pit), slope=tuple(legs.turned(j["slope"], self.curve * min(1, 1 - j["S"][1] / legs.HIP))))

    def straight(self, side):
        """The same, before the back bends."""
        j = self._shoulder(side)
        up = self.shrug[self.sides.index(side)]
        if up:
            (x, y), (a, b), (u, v) = j["S"], j["top"], j["pit"]
            j = dict(S=(x, y - up), top=(a, b - .15 * up), pit=(u, v - .6 * up), slope=j["slope"])
            if not self.dir:
                d = np.array((x - a, y - up - b + .15 * up))
                j["slope"] = tuple(d / np.hypot(*d))
        return j

    def _shoulder(self, side):
        if self.dir:
            d = self.dir
            x = d * (-6 + self.swing[0] * (1 if side == "near" else -1))
            return dict(S=(x, 78 - 5 * self.breath), top=(d * 8, 2.), slope=(-d * .84, .54), pit=(x + d * 46, 150))
        s = 1 if side == "R" else -1
        far = s * self.turn > 0
        x = s * 163 * self.n["wide"] * (1 - (.42 if far else 0) * abs(self.turn)) + 12 * self.turn      # turn = 1 is 45 degrees: the far shoulder is about half as far from the neck as the near one
        b = -5 * self.breath
        top = np.array((s * 60 + 10 * self.turn, -4 + b))
        d = np.array((x - top[0], 34.))
        return dict(S=(x, 72 + b), top=tuple(top), slope=tuple(d / np.hypot(*d)), pit=(x - s * 36, 142 + b))

    @property
    def sides(self):
        """The names of the two arms in this view, the far one first."""
        return ("far", "near") if self.dir else ("L", "R")

    def own(self, side):
        """Which of their own arms is that? Somebody who faces us has the left arm on the viewer's right. Somebody who walks to the right shows us the right side."""
        if self.dir:
            return "right" if (side == "near") == (self.dir > 0) else "left"
        return "left" if (side == "R") == (self.view == "front") else "right"

    # -------------------------------------------------- what they do
    def arm(self, side, hand="relaxed", **how):
        """Say what one arm does. side is the viewer's 'L' or 'R', or 'near' or 'far' in side view. See the top of limbs.py."""
        if side not in self.sides:
            raise ValueError(f"with view={self.view!r} the arms are called {self.sides[0]!r} and {self.sides[1]!r}")
        self.does[side] = dict(how, hand=hand)
        if side == "far":
            self.does[side].setdefault("behind", True)
        return self

    # what they do with their legs (legs.py)
    def stand(self, ground, weight=None):
        """Stand on the ground. weight 'L' or 'R': on that leg, in front and back view."""
        legs.stand(self, ground, weight)
        return self

    def sit(self, ground, seat=None):
        """Sit, feet on the ground. seat: height of the seat in the picture."""
        legs.sit(self, ground, seat)
        return self

    def crouch(self, ground):
        """Crouch down, in side view."""
        legs.crouch(self, ground)
        return self

    def step_up(self, ground, up=60):
        """One foot on a step that is `up` high, in side view."""
        legs.step_up(self, ground, up)
        return self

    def rise(self, ground, t, seat=None):
        """Get up from a chair, in side view. t = 0 sits, t = 1 stands; from 1 to 0 the person sits down. A calm adult needs 24 frames or more."""
        legs.rise(self, ground, t, seat)
        return self

    def feet(self, ground, first, second):
        """Both feet put down by hand; the knees follow. first is near (or L), second is far (or R): x, or (x, roll), or (x, roll, height above the ground).
        roll > 0: heel up, on the ball of the foot, side view only. The hips stay where they are, so put them within reach: see hip()."""
        for side, f in zip(self.sides[::-1] if self.dir else self.sides, (first, second)):
            x, roll, up = (*(f if isinstance(f, (tuple, list)) else (f,)), 0, 0)[:3]
            low = ground - (10 * self.k if side == "far" else 0)
            f = self.legs[self.own(side)] = legs.foot(x, low - up, self.k, self.view, roll)
            if up > .5:                                       # in the air: it may move, and its shadow stays on the ground
                f.update(on=None, ground=low)
        return self

    def hip(self, x, y):
        """Move the person so that the middle of the hips is at this point of the picture. Standing it lies 650 k above the ground, sitting 58 k above the seat."""
        self.x, self.y = x, y - legs.HIP * self.k
        return self

    def knee(self, side):
        """Where the knee of this side is in the picture, for a hand that leans on it."""
        q = legs.solve(self, self.own(side))[1]
        return self.x + q[0] * self.k, self.y + (legs.HIP + q[1]) * self.k

    def draw(self, c):
        """The whole person."""
        self.body(c)
        self.arms(c)

    def body(self, c):
        """Body, head, arms at rest and arms behind the body. The other arms come with arms(c), after whatever stands between."""
        if self.y is None:
            raise ValueError("how high does the person stand? Say p.stand(ground), or give a number for y")
        limbs.LOG.append(dict(kind="body", owner=self.name, id=self.id, waits=[s for s, a in self.does.items() if not a.get("behind")], marks=self.marks(c)))
        if self.legs:
            legs.shadows(c, self)
        for s, a in self.does.items():
            if a.get("behind"):
                limbs.arm(c, self, s, **a)
        if self.dir and "far" not in self.does:
            limbs.arm(c, self, "far", behind=True)
        near = self.own(self.sides[1])
        for own in sorted(self.legs, key=lambda o: o == near):
            legs.leg(c, self, own, far=bool(self.dir) and own != near)
        if self.view != "front":
            views.trunk(c, self)
        else:
            with self.place(c):
                _hair_back(c, self)
                with pen.bent(self.spine()):
                    _neck(c, self)
                    _torso(c, self)
        limbs.LOG.append(dict(kind="trunk", owner=self.name, id=self.id, side=bool(self.dir)))
        for s in self.sides:
            if s not in self.does and s != "far":
                limbs.arm(c, self, s)
        if self.view != "front":
            views.head(c, self)
        else:
            with self.place(c):
                with pen.bent(self.spine()):
                    _collar(c, self)
                _head(c, self)

    def collar(self):
        """The collar as a path, in the person's own coordinates."""
        with pen.bent(self.spine()):
            return path(*(collar_shapes(self) if self.view == "front" else views.collar_shapes(self)))

    def arms(self, c):
        """The arms that lie in front."""
        for s, a in self.does.items():
            if not a.get("behind"):
                limbs.arm(c, self, s, **a)

    def marks(self, c):
        """Eight points of head, shoulders, chest and hips where they are in the world, the camera taken out. marks.py sees from them whether a body bends."""
        head = [legs.turned(q, self.tilt) + (14 * self.t + 6 * self.turn, -186 - 5 * self.breath + 4 * self.nod) for q in ((0, -70), (-60, 10), (60, 10))]
        own = [*(legs.turned(q, self.curve) + self.bend([(0, 0)])[0] for q in head), *(self.shoulder(s)["S"] for s in self.sides), self.bend([(0, 190)])[0], (-60, legs.HIP), (60, legs.HIP)]
        with self.place(c):
            m, world = c.getTotalMatrix(), pen.sk.Matrix()
        if pen.CAMERA[0] is not None:
            pen.CAMERA[0].invert(world)
        spot = pen.sk.Matrix.Concat(world, m).mapXY
        return [(q.x(), q.y()) for q in (spot(float(x), float(y)) for x, y in own)]

    def ends(self, c):
        """The finger ends of a hand that is "over" an edge. First p.draw(c), then the thing or the other person, then this."""
        for s, a in self.does.items():
            limbs.ends(c, self, s, **a)


# ------------------------------------------------------------------ body
def _torso(c, p):
    w, b, t = p.wear, -5 * p.breath, p.turn
    L, R = p.straight("L"), p.straight("R")
    main = w["main"]
    (lx, _), (rx, _), (la, ay), (ra, _) = L["S"], R["S"], L["pit"], R["pit"]
    mid = 12 * t
    body = Shape([(-58 + mid, -6 + b), (lx * .70, 22 + b), (lx * .92, 62 + b), (la, ay), (la * 1.02 + 6, 300), (la * 1.1, 470), (la * 1.16, 900),
                  (ra * 1.16, 900), (ra * 1.1, 470), (ra * 1.02 - 6, 300), (ra, ay), (rx * .92, 62 + b), (rx * .70, 22 + b), (58 + mid, -6 + b)],
                 [1, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1], True)
    low = HEM[w["top"]] if p.legs else 900                     # with legs, the clothes end somewhere
    if p.legs:
        views.skirt(c, p)
        c.save()
        c.clipPath(path(Shape([(-400, -200), (400, -200), (400, low), (0, low + 12), (-400, low)], [1, 1, 1, 0, 1], True)), True)
    f = wash(c, body, main)
    shadow(c, f, tone(main, -1), 58, 3)
    if p.legs and w["top"] == "apron":
        q = box(-300, 440, 600, 400)
        with inside(c, f):
            wash(c, q, w.get("low", "roof") if w.get("bottom", "trousers") == "trousers" else w["skirt"])
            wash(c, box(-300, 432, 600, 22), "wood2")
    cx = lambda y: mid + t * 26 * clip(y / 200)               # the middle of the chest comes round with the turn
    with inside(c, f):
        crease = mix(main, "ink", .55)
        if w["top"] == "cardigan":
            v = Shape([(-52 + mid, -20 + b), (cx(196), 204), (54 + mid, -20 + b)], [1, 1, 1], True)
            q = wash(c, v, w["shirt"])
            shadow(c, q, tone(w["shirt"], -1), 26, 8)
            ink(c, [(cx(40), 30), (cx(100), 100), (cx(190), 196)], 2.6, mix("shirt", "ink", .5), 3, a=.8)
            for y in (74, 122):
                wash(c, ell(cx(y), y, 4.5), mix("shirt", "ink", .55))
            for s in (-1, 1):                                 # the knitted band along the opening
                x0 = s * 53 + mid
                ink(c, [(x0, -16 + b), (lerp(x0, cx(196), .55) + s * 5, 104), (cx(196), 204)], 15, tone(main, -.35), 5 + s, (0, 0), second=0)
                ink(c, [(x0 - s * 8, -16 + b), (lerp(x0, cx(196), .55) - s * 3, 104), (cx(196) - s * 5, 198)], 3.4, "ink", 7 + s, (.1, .1))
                ink(c, [(x0 + s * 9, -10 + b), (lerp(x0, cx(196), .55) + s * 13, 108), (cx(196) + s * 6, 210)], 2.6, crease, 9 + s, (.1, .1), .8, second=0)
            ink(c, [(cx(196), 204), (cx(300), 300), (cx(500), 520)], 3.8, "ink", 11, (.1, .5))
            for y in (232, 300, 368, 436):
                form(c, ell(cx(y) + 15, y, 9.5), "brass", 2.6, 4, 5)
            for i, (x, y) in enumerate(((-88, 196), (-70, 330), (96, 250))):
                ink(c, [(x + mid, y), (x + 26 + mid, y + 14), (x + 60 + mid, y + 10)], 3, crease, 14 + i, (.6, 1), .7, second=0)
            ink(c, [(-98, 96), (-74, 60), (-60, 44)], 7, tone(main, 1), 20, second=0)
        elif w["top"] == "apron":
            q = Shape([(-74 + cx(90), 96), (cx(90), 102), (78 + cx(90), 96), (100 + cx(200), 210), (150 + cx(300), 330), (160 + mid, 900), (-160 + mid, 900), (-146 + cx(300), 330), (-98 + cx(200), 210)], [1, 0, 1, 0, 0, 1, 1, 0, 0], True)
            for s in (-1, 1):
                ink(c, [(s * 58 + mid, -14 + b), (s * 72 + cx(60), 40), (s * 70 + cx(96), 104)], 17, tone(w["apron"], -.4), 5 + s, (0, 0), second=0)
                for k in (-8, 8):
                    ink(c, [(s * 58 + mid + k, -14 + b), (s * 72 + cx(60) + k, 40), (s * 70 + cx(96) + k, 104)], 3, "ink", 7 + s, (.1, .1))
            form(c, q, w["apron"], 4.4, 6, 46)
            form(c, Shape([(-52 + cx(240), 236), (52 + cx(240), 236), (48 + cx(240), 318), (-48 + cx(240), 318)], [1] * 4, True), w["apron"], 3.2, 9, 10)
            for i, (x, y) in enumerate(((-88, 66), (70, 58))):
                ink(c, [(x + mid, y), (x + 14 + mid, y + 20), (x + 16 + mid, y + 44)], 3, crease, 14 + i, (.6, 1), .7, second=0)
        elif w["top"] == "coat":                              # a winter coat, closed
            for s in (-1, 1):                                 # the lapels
                form(c, Shape([(s * 40 + mid, -10 + b), (s * 74 + mid, 40), (s * 60 + cx(120), 92), (cx(190), 190), (s * 6 + mid, 40)], [1, 1, 1, 1, 0], True), tone(main, .25), 3.6, 5 + s, 12)
            ink(c, [(cx(190), 190), (cx(300), 300), (cx(500) + 4, 760)], 3.8, "ink", 11, (.1, .1))
            for y in (232, 320, 408, 496):
                form(c, ell(cx(y) + 26, y, 11), "brass", 2.6, 4, 5)
            for s in (-1, 1):
                form(c, box(s * 82 + cx(430) - 30, 420, 60, 18), main, 3.4, 8 + s, 6)
        else:                                                 # a plain jumper
            for i, (x, y) in enumerate(((-88, 196), (-70, 330), (96, 250))):
                ink(c, [(x + mid, y), (x + 26 + mid, y + 14), (x + 60 + mid, y + 10)], 3, crease, 14 + i, (.6, 1), .7, second=0)
    for s, e in ((-1, L), (1, R)):                            # the side seam, from the armpit down. The shoulder's own line comes with the arm
        x, y = e["pit"]
        ink(c, [(x, y), (x * 1.02 - s * 6, 300), (x * 1.1, 470), (x * 1.16, 900)], 4.8, "ink", 16 + s, (.4, .1))
    if p.legs:
        c.restore()
        x = lambda y, s: (la if s < 0 else ra) * (lerp(1.1, 1.16, (y - 470) / 430))
        if w["top"] == "apron":
            x = lambda y, s: s * 156 + mid
        ink(c, [(x(low, -1), low), (0, low + 12), (x(low, 1), low)], 4.8, "ink", 18, (.1, .1))


def _neck(c, p):
    m, n = 12 * p.turn, 14 * p.t
    k = p.n["wide"]
    f = wash(c, Shape([(-48 * k + n * .6, -110), (48 * k + n * .6, -110), (46 * k + m, -30), (58 * k + m, 16), (m, 50), (-58 * k + m, 16), (-46 * k + m, -30)], [1, 1, 0, 1, 0, 1, 0], True), p.skin)
    with inside(c, f):
        wash(c, Shape([(-60 + n, -120), (60 + n, -120), (62 + n, -20), (30 + m, 22), (12 + n, -34), (-60 + n, -54)], [1, 1, 1, 0, 0, 1], True), tone(p.skin, -1))
    for s in (-1, 1):
        ink(c, [(s * 48 * k + n * .6, -100), (s * 46 * k + m, -30), (s * 58 * k + m, 14)], 4.6, "ink", 3 + s, (.2, .2))
    ink(c, [(-16 + m, 6), (-6 + m, 26)], 2.6, mix(p.skin, "ink", .5), 5, second=0)


def collar_shapes(p):
    """The collar as shapes. The sleeves are cut off along it, so that a shoulder never lies on top of a collar."""
    m, b, t, k = 12 * p.turn, -5 * p.breath, p.turn, p.n["wide"]
    if p.wear["top"] in ("cardigan", "apron", "coat"):        # two points of a shirt collar
        return [Shape([(s * 41 * k + m, -46 + b), (s * 66 * k + m, -14 + b), (s * 54 + m + 9 * t, 50 + b), (m + 16 * t + s * 5, 22 + b)], [1, 0, 1, 1], True) for s in (-1, 1)]
    return [Shape([(-46 * k + m, -46 + b), (m, -34 + b), (46 * k + m, -46 + b), (58 * k + m, 4 + b), (m, 24 + b), (-58 * k + m, 4 + b)], [1, 0, 1, 0, 0, 0], True)]     # a knitted roll neck


def _collar(c, p):
    m, b = 12 * p.turn, -5 * p.breath
    q = collar_shapes(p)
    if len(q) == 2:
        for i, v in enumerate(q):
            form(c, v, p.wear["trim"] if p.wear["top"] == "coat" else p.wear["shirt"], 4.4, 3 + 2 * i, 11)
    else:
        form(c, q[0], p.wear["trim"], 4.4, 4, 13)
        for i in range(9):
            x = (i - 4) * 11.5
            ink(c, [(x * .85 + m, -34 + b), (x * 1.08 + m, 10 + b)], 2.2, mix(p.wear["trim"], "ink", .5), i, a=.7, second=0)


# ------------------------------------------------------------------ head
FRONT = [(0, -138), (60, -122), (93, -68), (97, -14), (93, 34), (76, 86), (42, 122), (0, 132), (-42, 122), (-76, 86), (-93, 34), (-97, -14), (-93, -68), (-60, -122)]
TURNED = [(-2, -141), (56, -126), (84, -76), (79, -22), (87, 28), (76, 82), (56, 122), (22, 136), (-28, 120), (-74, 80), (-100, 26), (-109, -20), (-106, -74), (-70, -124)]      # a face turned to the right


def _skull(p, grow=0):
    t = abs(p.t)
    q = np.array([lerp(a, b, t) for a, b in zip(FRONT, TURNED)], float)
    low = np.clip(q[:, 1] / 120, 0, 1)
    q[:, 0] *= 1 + p.n["jaw"] * low
    q[:, 1] += p.n["chin"] * low ** 2
    q *= 1 + grow
    if p.t < 0:
        q = np.vstack([q[:1], q[:0:-1]]) * (-1, 1)
    return q


@contextmanager
def _in_head(c, p):
    """The head sits on the end of the spine and turns with it."""
    with at(c, *p.bend([(0, 0)])[0], turn=p.curve) if p.curve else nullcontext(), at(c, 14 * p.t + 6 * p.turn, -186 - 5 * p.breath + 4 * p.nod, turn=p.tilt):
        yield c


def _hair_back(c, p):
    if p.n["style"] != "bun":
        return
    t = p.t
    with _in_head(c, p):
        form(c, ell(-34 * t, -168, 56, 47, -8 * t), p.n["hair"], 5, 1, 14)
        for i, v in enumerate(([(-40, -180), (-8, -200), (30, -184)], [(-46, -160), (-6, -178), (40, -160)])):
            ink(c, np.array(v) + (-34 * t, 0), 3, tone(p.n["hair"], 1), 3 + i, second=0)
        q = _skull(p, .10)
        q[:, 1] = np.minimum(q[:, 1], 66) - 6
        form(c, Shape(q - (10 * t, 0), None, True), p.n["hair"], 5, 2, 20)


def _ear(c, p, s):
    t = p.t * s                                               # plus: the head turns towards this ear, and it goes out of sight behind the cheek
    x = s * (96 - (22 if t > 0 else 9) * abs(t))
    with at(c, x, 12, sx=s):
        form(c, "-14,-26 10,-34 25,-20 22,8 8,30 -12,28 z", p.skin, 0, 5, 6)
        ink(c, "-9,-24 10,-34 25,-20 22,8 8,30 -7,27", 4.4, "ink", 5, (.5, .5))             # open towards the cheek: an ear is not a button
        ink(c, "2,-18 14,-16 12,4 2,14", 2.8, mix(p.skin, "ink", .55), 6, second=0)


def _head(c, p):
    t, n, skin = p.t, p.n, p.skin
    hair, line = n["hair"], mix(skin, "ink", .55)
    fx = lambda x, d: x * (1 - .13 * abs(t)) + t * d           # features slide over the face as it turns: d is how far they stand out
    dy = 9 * p.nod
    with _in_head(c, p):
        for s in (-1, 1):
            if t * s > -.12:
                _ear(c, p, s)
        face = Shape(_skull(p), None, True)
        f = wash(c, face, skin)
        with inside(c, f):
            dark = tone(skin, -1)
            # one shadow shape for the whole head: temple, cheekbone, jaw, on the side away from the light
            e = 101 + 6 * t
            wash(c, Shape([(e - 26, -140), (e - 32 - 8 * t, -62), (e - 21 - 6 * t, -16), (e - 40 - 8 * t, 26), (e - 28, 62), (e - 66, 104), (-20, 122 + n["chin"]), (-40, 160), (160, 160), (160, -140)], [1, 0, 1, 1, 0, 0, 1, 1, 1, 1], True), dark)
            if n["blush"]:
                for s in (-1, 1):
                    wash(c, ell(fx(s * 52, 30), 46 + dy - 5 * p.smile, 25, 15, -s * 12), "blush", n["blush"] * (.45 + .4 * p.smile))
            if n.get("beard"):
                _beard(c, p, fx, dy)
        pen.outline(c, face, 5, "ink", 11)
        for s in (-1, 1):
            if t * s <= -.12:
                _ear(c, p, s)
        # eyes and brows
        up, worry = p.brow
        for s in (-1, 1):
            far = t * s > 0
            x, w = fx(s * 41, 27), 26 * (1 - (.26 if far else .02) * abs(t))
            _eye(c, x, -4 + dy, w, p.lids, p.look, p.smile, skin, line, s, n["age"])
            y = -44 + dy - 15 * up
            a, m, b = (x - s * w * .95, y + 3 - 13 * worry), (x + s * w * .05, y - 9 - 3 * worry), (x + s * w * 1.25, y + 5 + 4 * worry)
            ink(c, [a, m, b], n["brow"] * 1.6 ** (1 if pen.S.line < 1 else 0), hair if hair != "hair2" else mix(hair, "ink", .55), 21 + s, (.12, .8), second=.2)
            if worry > .5:
                ink(c, [(x - s * w * 1.02, y - 13), (x - s * w * .86, y - 24)], 2.4, line, 23, second=0)
        _nose(c, p, fx, dy, line)
        _mouth(c, fx(0, 30), 90 + dy + n["chin"] * .5, p.mouth, 1 - .14 * abs(t), line, bool(n.get("beard")))
        if p.smile > .25 or n["age"]:
            for s in (-1, 1):
                k = .5 + .5 * p.smile
                x = fx(s * 38, 30)
                ink(c, [(x - s * 4, 50 + dy), (x + s * 7 * k, 64 + dy), (x + s * 5, 78 + dy)], 2.8, line, 25 + s, (1, 1), .35 + .5 * p.smile, second=0)
        _hair_front(c, p, fx)


def _eye(c, x, y, w, lids, look, smile, skin, line, s, age):
    h = 19 * (1 - clip(lids, -.35, 1))
    low = 11 * (1 - .45 * smile)
    if lids > .86:                                            # shut: one curved line, upwards when smiling
        k = 9 if smile < .4 else -7
        ink(c, [(x - w, y + 3), (x, y + 3 + k), (x + w, y + 3)], 5.4, "ink", 3, (.5, .5))
        return
    o = Shape([(x - w, y + 3), (x - w * .5, y - h * .82), (x + w * .1, y - h), (x + w * .62, y - h * .74), (x + w, y + 2), (x + w * .45, y + low), (x - w * .5, y + low)], [1, 0, 0, 0, 1, 0, 0], True)
    f = wash(c, o, "white")
    with inside(c, f):
        ix, iy, r = x + clip(look[0], -1, 1) * w * .52, y - 3 + clip(look[1], -1, 1) * 8, 12.5
        c.drawPath(path(ell(ix, iy, r, r * 1.04)), pen.solid("iris"))
        c.drawPath(path(ell(ix, iy, r * .55)), pen.solid("ink"))
        pen.wash(c, Shape([(x - w * 1.1, y - h * 1.3), (x + w * 1.1, y - h * 1.3), (x + w * 1.1, y - h * .55), (x, y - h * .68), (x - w * 1.1, y - h * .3)], [1, 1, 1, 0, 1], True), tone("white", -1), .75)      # the lid throws a shadow on the eyeball
        c.drawPath(path(Shape([(ix - 7.5, iy - 9), (ix + 1, iy - 9.5), (ix - 3.5, iy - .5)], [1] * 3, True)), pen.solid("white"))     # one cut of light, always on the same side
    p = o.line()
    ink(c, p[:41], 6., "ink", 5, (.5, .5))
    ink(c, p[40:], 2.8, line, 6, (.8, .8), second=0)
    ink(c, [(x - w * .8, y - h - 5), (x + w * .1, y - h - 10), (x + w * .9, y - h * .6 - 6)], 2.6, line, 7, (1, 1), .8, second=0)
    if age:
        ink(c, [(x - w * .7, y + low + 7), (x, y + low + 11), (x + w * .6, y + low + 6)], 2.3, line, 8, (1, 1), .55, second=0)


def _nose(c, p, fx, dy, line):
    k, t = p.n["nose"], p.t
    x, y = fx(0, 47), 40 + dy                                 # the tip
    b = fx(0, 20)
    s = 1 if t >= 0 else -1                                   # the long edge is drawn on the side the nose points to
    dark = tone(p.skin, -1)
    wash(c, Shape([(b + 7, -14 + dy), (x + 8 * k, y - 16), (x + 21 * k, y + 6), (x + 12 * k, y + 13), (x - 14 * k, y + 13), (x + 1, y + 2), (x + 2, y - 22)], [1, 0, 0, 1, 1, 0, 0], True), dark)
    if abs(t) > .1:
        ink(c, [(b + s * 9, -18 + dy), (b + s * (12 + 4 * abs(t)), 0 + dy), (x + s * 12 * k, y - 10), (x + s * 17 * k, y + 2), (x + s * 9 * k, y + 13)], 3.8, "ink", 31, (1, .3))
    else:
        ink(c, [(b + 9, -12 + dy), (x + 8, y - 16)], 3, line, 31, (1, 1), second=0)
        ink(c, [(x + 17 * k, y - 4), (x + 22 * k, y + 6), (x + 14 * k, y + 12)], 3.6, "ink", 33, (.6, .6))
    ink(c, [(x - 13 * k, y + 11), (x, y + 17), (x + 11 * k, y + 12)], 4, "ink", 32, (.7, .7))
    ink(c, [(x - s * 17 * k, y - 4), (x - s * 23 * k, y + 6), (x - s * 14 * k, y + 12)], 3.4, "ink", 34, (.7, .6))


def _mouth(c, x, y, kind, k, line, beard):
    with at(c, x, y):
        q = lambda *v: [(a * k, b) for a, b in v]
        if kind == "rest":
            ink(c, q((-27, 1), (-8, 1), (0, 3), (9, 0), (27, 2)), 4.6, "ink", 41, (.7, .7))
            ink(c, q((-12, 13), (0, 16), (13, 12)), 2.8, line, 42, (1, 1), .7, second=0)
        elif kind == "smile":
            ink(c, q((-37, -9), (-22, 3), (0, 8), (22, 2), (37, -11)), 5, "ink", 41, (.5, .5))
            ink(c, q((-42, -13), (-35, -8)), 3.2, "ink", 43, second=0)
            ink(c, q((42, -16), (35, -10)), 3.2, "ink", 44, second=0)
            ink(c, q((-13, 20), (0, 23), (14, 19)), 2.8, line, 42, (1, 1), .7, second=0)
        elif kind == "mm":                                    # lips pressed together: worry, effort, m b p
            ink(c, q((-24, 5), (-12, -1), (0, 1), (12, -1), (24, 5)), 5.4, "ink", 41, (.6, .6))
            ink(c, q((-14, 13), (0, 10), (14, 13)), 2.8, line, 42, (1, 1), .8, second=0)
        else:
            v = {"ah": q((-27, -6), (-10, -10), (10, -10), (27, -7), (20, 18), (0, 28), (-20, 18)), "oh": q((-13, -4), (0, -11), (13, -4), (15, 10), (0, 22), (-15, 10)),
                 "ee": q((-35, -8), (-12, -7), (12, -7), (35, -9), (24, 9), (0, 14), (-24, 9))}.get(kind)
            if v is None:
                raise KeyError(f"no mouth called {kind!r}; there are rest smile ah ee oh mm")
            o = Shape(v, [1, 0, 0, 1, 0, 0, 0] if kind != "oh" else None, True)
            f = wash(c, o, mix("lips", "ink", .72))
            with inside(c, f):
                if kind != "oh":
                    wash(c, Shape(q((-40, -20), (40, -20), (30, 2 if kind == "ee" else -1), (0, 4 if kind == "ee" else 1), (-30, 2 if kind == "ee" else -1)), [1, 1, 1, 0, 1], True), "white")
                if kind == "ah":
                    wash(c, ell(0, 27, 15 * k, 10), "lips")
                if kind == "ee":
                    ink(c, q((-30, 6), (0, 9), (30, 6)), 2.4, "ink", 45, second=0)
            pen.outline(c, o, 4.6, "ink", 41)
            ink(c, q((-10, 32), (0, 35), (10, 32)), 2.8, line, 42, (1, 1), .7, second=0)


def _beard(c, p, fx, dy):
    h, y = p.n["hair"], p.n["chin"]
    q = Shape([(-130, 0), (-84, 22), (fx(-46, 26), 62 + dy), (fx(-16, 30), 66 + dy), (fx(0, 30), 72 + dy), (fx(16, 30), 66 + dy), (fx(46, 26), 62 + dy), (86, 20), (130, 0), (130, 180), (-130, 180)], [1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1], True)
    f = wash(c, q, h)
    with inside(c, f):
        wash(c, Shape([(40 + 20 * p.t, 40), (30, 96), (-10, 124 + y), (0, 170), (150, 170), (150, 0)], [1, 0, 1, 1, 1, 1], True), tone(h, -1))
    ink(c, q.p[1:8], 3.4, mix(h, "ink", .6), 51, (.8, .8), second=0)
    for i in range(7):
        x = (i - 3) * 21 + 20 * p.t
        ink(c, [(x, 102 + y * .5 - abs(i - 3) * 5), (x * .92, 122 + y - abs(i - 3) * 6)], 2.8, mix(h, "ink", .5), 52 + i, (.8, 1), .8, second=0)


def _hair_front(c, p, fx):
    n, t = p.n, p.t
    h = n["hair"]
    top = _skull(p, .035)
    if n["style"] == "bun":                                   # combed back from a hairline that dips at the temples
        part = fx(16, 6)
        ring = Shape(top, None, True).line()
        k = len(ring) - 1
        arc = np.vstack([ring[int(k * 10.6 / 14):k], ring[:int(k * 3.3 / 14)]])      # from the left temple over the crown to the right one
        l, r = arc[0], arc[-1]
        q = Shape(np.vstack([arc[::6], r, (fx(80, 6), -34), (fx(62, 12), -78), (part, -104), (fx(-40, 12), -88), (fx(-76, 8), -38), l]), [1] + [0] * (len(arc[::6]) - 1) + [1, 0, 0, 1, 0, 0, 1], True)
        f = form(c, q, h, 0, 1, 18)
        with inside(c, f):
            for i, k in enumerate((.12, .30, .55, .78)):       # comb marks: they start at the hairline and all run up to the bun
                for s in (-1, 1):
                    a = np.array(lerp((part, -104), (fx(s * 78, 8), -40), k))
                    e = np.array((-30 * t, -150))
                    m = (a + e) / 2 + (s * 14, -6)
                    ink(c, [a, m, e], 3.2, tone(h, 1) if (i + (s > 0)) % 2 == 0 else mix(h, "ink", .5), 60 + i * 2 + s, (.6, 1), .9, second=0)
            if n["streak"]:
                a = np.array((part + 4, -103))
                wash(c, Shape([a, (part + 10, -128), (-30 * t + 2, -160), (-30 * t + 22, -160), (part + 34, -124), (part + 21, -99)], [1, 0, 1, 1, 0, 1], True), n["streak"])
                ink(c, [(part + 13, -102), (part + 21, -126), (-30 * t + 12, -160)], 2.4, mix(n["streak"], "ink", .5), 59, second=0)
        pen.outline(c, q, 4.8, "ink", 3)
        ink(c, [(fx(-80, 6), -28), (fx(-86, 6), 0), (fx(-80, 6), 26)], 3.4, h, 71, (.3, 1), second=0)      # a loose strand
    elif n["style"] == "cap":
        w = p.wear["cap"]
        q = Shape([(-106 - 4 * t, -52), (-104, -112), (-58, -160), (10, -170), (72, -156), (106, -108), (104, -54), (0 + 20 * t, -74)], [1, 0, 0, 0, 0, 0, 1, 0], True)
        form(c, q, w, 5, 1, 24)
        ink(c, [(-60, -112), (0, -132), (66, -112)], 3, mix(w, "ink", .5), 72, (1, 1), .8, second=0)
        b = Shape([(fx(-84, 26), -58), (fx(0, 40), -80), (fx(86, 24), -58), (fx(70, 48), -44), (fx(0, 60), -56), (fx(-66, 48), -44)], [1, 0, 1, 0, 0, 0], True)
        form(c, b, tone(w, -.35), 4.6, 2, 7)
        for s in (-1, 1):                                     # short grey hair in front of the ears
            if t * s < .5:
                x = s * (90 - 14 * abs(t))
                form(c, Shape([(x - 13, -52), (x + 12, -52), (x + 8, -8), (x - 6, 8)], [1, 1, 0, 1], True), h, 3.4, 5, 4)
