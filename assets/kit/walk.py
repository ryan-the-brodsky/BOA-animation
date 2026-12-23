"""Walking. You say where somebody goes; the footsteps, the knees, the hips and the arms follow from that.

    WAY = Walk(x=200, ground=930, k=.5, faces="right").go(1200).stay(20).turn("back").stay(30)      # once, outside the shot
    p = WAY.person("teo", t)                  # inside the shot, t = twos(f): a Person in the right pose on the right spot
    p.arm("near", "fist", swing=(30, 75), held=lantern)     # one arm carries something, the other goes on swinging
    p.draw(c)

A plan of footprints is made first, and the body follows the feet. So a foot that is on the ground cannot slide, at any speed or size.
Draw walking people inside the same camera(…) as the ground they walk on.

go(to, step=12, stride=430)   walk to x. step: frames for one step; 8 is quick, 12 normal, 18 old. stride: length of a step for a person of size 1
                              kind="quick" or "old" chooses both, and the posture
stay(frames)                  stand still.       turn(view, frames=12)   turn on the spot to "right", "left", "front" or "back"
WAY.end                       the frame on which everything is done; WAY.now while you build: put it into your list of cues
WAY.steps                     [(frame, x)] for every footfall: hits for sound
WAY.prints(t)                 [(x, y, direction, own foot)] footprints that are left behind so far: draw them on the ground before the person
WAY.x(t)                      where the body is: let the camera or a light follow it"""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
import legs
from legs import BALL, HEEL, SOLE, foot, lowest
from people import Person
from timing import clip, lerp

KINDS = {                                                     # step, stride, lean, swing of the arms in degrees, bounce, how high the feet are lifted
    "easy": dict(step=12, stride=430, lean=3, arms=22, bounce=1., lift=46),
    "quick": dict(step=8, stride=520, lean=8, arms=34, bounce=1.15, lift=62),
    "old": dict(step=18, stride=250, lean=11, arms=10, bounce=.5, lift=16),
}
REACH = (legs.THIGH + legs.SHIN) * .996
AWAY = .2                                                     # the hind foot leaves the ground this part of a step after the other one has landed


class Walk:
    def __init__(self, x, ground, k=.5, faces="right", start=0):
        self.k, self.ground, self.now, self.end = k, ground, start, start
        self.kind = dict(KINDS["easy"])
        self.feet = {"left": [], "right": []}                 # for each foot: where it stands, and from when to when
        self.hips = [(start - 1, x), (start, x)]
        self.high = [(start - 1, legs.STAND), (start, legs.STAND)]
        self.views = [(-10 ** 6, faces, 0.)]
        self.modes = [(-10 ** 6, 0., self.kind)]              # from this frame on: how much of a walk it is, and which
        self.steps = []
        for own in self.feet:
            self.feet[own].append(dict(t0=-10 ** 6, t1=10 ** 6, x=x + self._stand(own, faces), face=faces, land=0, y=self._y(own, faces)))
        self._made = None

    # -------------------------------------------------- the plan
    def _near(self, face):
        return {"right": "right", "left": "left"}.get(face)

    def _stand(self, own, face):
        """Where a foot stands beside the middle of the body."""
        if face in ("right", "left"):
            return self.k * (1 if face == "right" else -1) * (10 if own == face else -26)
        return self.k * 64 * (1 if (own == "right") == (face == "back") else -1)

    def _y(self, own, face):
        return self.ground - (10 * self.k if face in ("right", "left") and own != face else 0)

    def _lift(self, own, t0, t1, x, face, land=0):
        """Take a foot up at t0 and put it down at t1."""
        self.feet[own][-1]["t1"] = t0
        self.feet[own].append(dict(t0=t1, t1=10 ** 6, x=x, face=face, land=land, y=self._y(own, face)))
        self.steps.append((int(round(t1)), x))

    @property
    def faces(self):
        return self.views[-1][1]

    def go(self, to, step=None, stride=None, kind="easy"):
        """Walk to x = to."""
        x0 = self.hips[-1][1]
        way = "right" if to > x0 else "left"
        if self.faces != way:
            self.turn(way)
        if kind not in KINDS:
            raise ValueError(f"no walk called {kind!r}; there are {', '.join(KINDS)}")
        m = dict(KINDS[kind])
        m["step"], m["stride"] = step or m["step"], stride or m["stride"]
        d, k, s = (1 if way == "right" else -1), self.k, m["step"]
        dist = abs(to - x0)
        n = max(2, int(round(dist / (m["stride"] * k))) + 1)
        size = dist / (n - 1)                                 # the steps come out even, and the last one brings the feet together
        t = self.now
        own = "left" if way == "right" else "right"           # the far foot, which stands behind, goes first
        self.modes += [(t, 0., m), (t + s, 1., m)]
        at = {o: self.feet[o][-1]["x"] for o in self.feet}
        for j in range(1, n + 1):
            here = t + (j - 1) * s
            x = x0 + d * (j * size if j < n else (n - 1) * size) + self._stand(own, way) * (1 if j == n else .3)
            self._lift(own, here + s * (AWAY if j > 1 else .25), here + s, x, way, 0 if j == n else -18 * min(1, size / k / 300))
            at[own] = x
            own = "right" if own == "left" else "left"
            gap = abs(at["left"] - at["right"]) / k / 2
            high = lambda leg, dx, sole=legs.SOLE: sole + math.sqrt(max(300. ** 2, leg ** 2 - dx ** 2))       # height of the hips over a leg that is stretched to this length
            b = m["bounce"] * min(1, gap / 200)
            old = 12 if kind == "old" else 0
            tall = high(605, max(0, gap - 16), 54 if j < n else legs.SOLE)
            self.hips.append((here + s, (at["left"] + at["right"]) / 2 if j < n else x0 + d * (n - 1) * size))
            self.high.append((here + s, (tall if j < n else legs.STAND) - old * (j < n)))
            if j < n:
                self.high += [(here + s * 1.18, high(605 - 24 * b, .64 * gap) - old), (here + s * 1.5, high(602, 0) - old), (here + s * 1.8, high(604, 0) + 6 * b - old)]
        self.now = t + n * s
        self.modes += [(self.now - s, 1., m), (self.now, 0., m)]
        self._close()
        return self

    def stay(self, frames):
        """Stand still."""
        self.now += frames
        self._close()
        return self

    def turn(self, view, frames=12):
        """Turn on the spot, foot by foot."""
        a, t, x = self.faces, self.now, self.hips[-1][1]
        side = {"right": 1, "left": -1}
        if view == a:
            return self
        if a in side and view in side:                        # right round: past the front
            self.turn("front", frames * 2 // 3)
            return self.turn(view, frames * 2 // 3)
        if a not in side and view not in side:
            self.turn("right", frames * 2 // 3)
            return self.turn(view, frames * 2 // 3)
        s = side.get(a) or side.get(view)                     # one of the two is a side view; between them lies a strong three-quarter view
        flat = view if a in side else a
        q = frames / 6
        self.views += [(t + q, flat, .9 * s), (t + 3 * q, flat, .45 * s), (t + 5 * q, flat, 0.)] if a in side else [(t + q, flat, .45 * s), (t + 3 * q, flat, .9 * s), (t + 5 * q, view, 0.)]
        first = "right" if (s > 0) == (flat == "back") else "left"
        for i, own in enumerate((first, "left" if first == "right" else "right")):
            self._lift(own, t + i * frames / 2, t + (i + 1) * frames / 2, x + self._stand(own, view), view)
        self.now = t + frames
        self._close()
        return self

    def _close(self):
        self.hips.append((self.now, self.hips[-1][1]))
        self.high.append((self.now, self.high[-1][1]))
        self.modes.append((self.now, self.modes[-1][1], self.modes[-1][2]))
        self.end, self._made = self.now, None

    def _curves(self):
        if not self._made:
            def curve(keys):
                keys = sorted(dict(keys).items())
                return PchipInterpolator(*zip(*keys))
            self._made = curve(self.hips), curve(self.high)
        return self._made

    # -------------------------------------------------- the pose
    def x(self, t):
        """Where the body is at frame t."""
        return float(self._curves()[0](clip(t, self.hips[0][0], self.end)))

    def view(self, t):
        """The view and the turn at frame t."""
        return [v[1:] for v in self.views if v[0] <= t][-1]

    def mode(self, t):
        """How much of a walk it is at frame t, 0 … 1, and the kind of walk."""
        a = [m for m in self.modes if m[0] <= t][-1]
        b = next((m for m in self.modes if m[0] > t), a)
        return lerp(a[1], b[1], clip((t - a[0]) / max(1, b[0] - a[0]))), a[2]

    def _planted(self, q, t, step):
        """A foot on the ground: first the heel, then the whole sole, then the ball."""
        a = 0.
        if q["land"]:
            a = q["land"] * clip(1 - (t - q["t0"]) / (.14 * step))
        if q["t1"] < 10 ** 6 and q.get("push", 1):            # it goes up on its ball before it leaves the ground, but not before it is seen from the side
            view = [v for v in self.views if v[0] <= q["t1"]][-1]
            begin = max(q["t1"] - .62 * step, q["t0"], view[0] if view[1] in ("right", "left") else q["t1"])
            if t > begin:
                a = 46 * ((t - begin) / (q["t1"] - begin)) ** 1.6
        return foot(q["x"], q["y"], self.k, q["face"], a)

    def feet_at(self, t):
        """Both feet at frame t, and the height of the hips above the ground, in the size of the person."""
        amount, m = self.mode(t)
        out, hx = {}, self.x(t)
        hy = float(self._curves()[1](clip(t, self.high[0][0], self.end)))
        for own, plan in self.feet.items():
            i = max(i for i, q in enumerate(plan) if q["t0"] <= t)
            q = plan[i]
            q["push"] = 0 if i + 1 < len(plan) and plan[i + 1]["face"] != q["face"] else 1
            if t <= q["t1"]:
                out[own] = self._planted(q, t, m["step"])
                continue
            r = plan[i + 1]                                   # in the air, on the way from q to r
            u = (t - q["t1"]) / (r["t0"] - q["t1"])
            a, b = self._planted(q, q["t1"], m["step"]), self._planted(r, r["t0"], m["step"])
            e = u * .5 + .5 * u * u * (3 - 2 * u)
            step = abs(r["x"] - q["x"]) / self.k
            up = (m["lift"] if q["face"] == r["face"] else 34) * min(1, .5 + step / 500)
            roll = np.interp(u, (0, .22, .55, .85, 1), (a["roll"], a["roll"] * 1.12, a["roll"] * .45, b["roll"] * .9, b["roll"]))
            y = lerp(a["A"][1], b["A"][1], e) - up * math.sin(math.pi * u ** .8) * self.k
            face = r["face"] if u > .4 else q["face"]
            y = min(y, lerp(q["y"], r["y"], u) - (lowest(roll) + 5 * math.sin(math.pi * u)) * self.k)
            out[own] = dict(A=(lerp(a["A"][0], b["A"][0], e), y), roll=roll if face in ("right", "left") else 0., on=None, ground=lerp(q["y"], r["y"], u), face=face)
        side = self.view(t)[0] in ("right", "left")
        # the hips never stand higher than the legs reach: a hind foot goes further up on its ball, and then the body comes down
        for own, f in out.items():
            if not f["on"] or f["face"] not in ("right", "left"):
                continue
            q = [q for q in self.feet[own] if q["t0"] <= t][-1]
            behind = (hx - q["x"]) * (1 if f["face"] == "right" else -1) > 0
            far = lambda f: math.hypot(hx - f["A"][0], self.ground - hy * self.k - f["A"][1]) / self.k
            if side and behind and far(f) > REACH - 1:
                for a in range(int(max(0, f["roll"])), 62):
                    f = foot(q["x"], q["y"], self.k, q["face"], a)
                    if far(f) <= REACH - 1:
                        break
                out[own] = f
        for f in out.values():
            if f["on"]:
                w = (hx - f["A"][0]) / self.k
                hy = min(hy, (self.ground - f["A"][1]) / self.k + math.sqrt(max(1, REACH ** 2 - w * w)))
        for own, f in out.items():                            # a foot in the air follows the leg if that is too short
            if not f["on"]:
                v = np.array(f["A"]) - (hx, self.ground - hy * self.k)
                f["A"] = tuple(np.array((hx, self.ground - hy * self.k)) + v * min(1, REACH * self.k / math.hypot(*v)))
        return out, hx, hy

    def person(self, who, t, **how):
        """The person at frame t. how: everything Person() takes, for example look=, mouth=, wear=."""
        feet, hx, hy = self.feet_at(t)
        amount, m = self.mode(t)
        view, turn = self.view(t)
        lean = how.pop("lean", 0.)
        p = Person(who, hx, self.ground - (hy + legs.HIP) * self.k, self.k, view=view, **dict(dict(turn=turn), **how))
        if turn:                                              # in the middle of a turn the body is seen at an angle, so it is narrower
            p.n = dict(p.n, wide=p.n["wide"] * (1 - .24 * abs(turn)))
            p.hips = 1 - .5 * abs(turn)
        p.legs, p.name = feet, how.get("name") or who
        d = p.dir
        p.lean += lean + m["lean"] * amount * d
        p.tilt -= p.lean * .6                                 # the head stays upright
        if d:
            swing, late = {}, self.feet_at(t - .7)[0]
            for side in ("near", "far"):                      # each arm goes against the leg on its own side, a little late
                own = p.own(side)
                q = clip((late[own]["A"][0] - late["left" if own == "right" else "right"]["A"][0]) * d / self.k / 460, -1.1, 1.1)
                q = q * amount * min(1, m["arms"] / 10)
                swing[side] = q
                up = -m["arms"] * q + (3 if side == "far" else -2)
                p.arm(side, "relaxed", swing=(up, up + 11 + 13 * max(0, -q)))
            p.swing = (-15 * swing["near"], 9 * swing["near"])
            before = self.person_legs(who, t - 3, view)
            p.late = before
        return p

    def person_legs(self, who, t, view):
        """How far the legs were spread a moment ago: the hem of a coat still hangs there."""
        import views
        if self.view(t)[0] != view:
            return None
        feet, hx, hy = self.feet_at(t)
        q = Person(who, hx, self.ground - (hy + legs.HIP) * self.k, self.k, view=view)
        q.legs = feet
        return views.spread(q, 330)

    def prints(self, t):
        """Footprints that are left behind at frame t."""
        return [(q["x"], q["y"], q["face"], own) for own, plan in self.feet.items() for q in plan if q["t1"] < t]
