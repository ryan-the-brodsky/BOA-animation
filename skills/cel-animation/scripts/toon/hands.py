"""Cartoon hands out of the finger joints of the stage: three fingers and a thumb, large, inked with a brush.

    from toon import hands
    hands.hand(c, rig, "R")                      a bare hand from the wrist on. "R", "L": the person's own right and left. Paint of the look: "skin", or kind="skin2" ...
    hands.hand(c, rig, "L", ring=True)           with a ring, only on the left hand. Paint: "ring", else "brass"
    hands.hand(c, rig, "L", kind="glove")        a cotton glove, puffy, with a rolled cuff and three darts on its back. Paint: "glove", else "white"
    hands.hand(c, rig, "R", holds=draw)          draw(c) paints a thing, and it lies between the fingers and the thumb
    hands.fingers(c, rig, "R")                   only what lies in front of a held thing: when the whole person is painted first, then the thing, then this

    with hands.in_hand(c, rig, "R"): ...         inside draw: (0, 0) is the middle of the grip, 1 is a head unit, up is the working end of the thing: the nib, the thumb's side of a stick
    hands.thickness(rig, "R")                    how thick it must be there, in head units, so that the fingers lie round it. The pose says it: "hold": 0.03
    hands.grip(rig, "R")                         the same place as (x, y, degrees), in points of the rig. 0 degrees: a stick stands upright, the thumb's side up
    hands.wrist(rig, "R")                        for whoever draws the sleeve: where it ends, how wide, and which of the two is painted first

Everything is in the points of the rig (rig.see), sizes come from rig.k. A hand takes about .15 s.

How it is made. The bones say which side we see, where the thumb is, how far each finger is bent (class Bones). From that comes the pose of a DRAWING, clearer than life:
fingers that differ, a fist that closes, a thumb that locks a grip, no hand exactly from its edge. Each finger is then one flat shape with a back, an inner side and a tip
of its own (finger), the palm melts with their roots so that the webs become a U (palm), and every line asks "is something in front of me?" before it is inked (hidden).
Heavy where the form ends, thin where forms overlap.

The words of a pose make the shapes: "shape": relaxed, resting, flat, spread, fist, thumb up, on the chin, point, pinch, cup, claw, and for somebody who counts
"spread, first finger bent" (middle, little finger, thumb); or "hold": the thickness of the thing in metres, best up to 0.04.
Sheets to look at: toon.py sheet OUT.png hands, or hands.demo(OUT, "turns"), "holds", "bodies". Test: selftest_hands.py"""
import math
from pathlib import Path

import cv2
import numpy as np
import skia as sk

from . import pen
from .pen import S, noise, tone, wash

# The stretched hand in head units (100 = the head), seen in the hand itself: (towards the fingers, towards the thumb, out of the palm)
KNUCKLE = {2: (24., 9.3, 0.), 3: (25.6, -.8, -.8), 5: (22., -10.3, .3)}         # 2 forefinger, 3 the middle one, 5 the little one
LONG = {2: (14.2, 10.6, 10.), 3: (15.4, 11.6, 10.4), 5: (11.8, 9., 8.6), 1: (13., 11.5, 10.8)}
FAT = {2: 5.3, 3: 5.5, 5: 4.7, 1: 5.6}                         # half the thickness
THUMB = (6., 6.4, 2.5)
BODY = [((3.5, 1.2, 0), 5.4), ((3.5, -1.8, 0), 5.4), ((8.2, -7.6, 1.), 5.8), ((8.2, 5.4, 2.), 6.3), ((20.6, 8.8, 0), 5.7), ((22.4, -.8, -.8), 6.), ((19., -9.8, .2), 5.2)]
NEAR = .0036                                                   # what is nearer to us is larger: a little more than in life

# How the edges of a finger run, at seven places from root to tip, as parts of half its thickness: its back, its inner side, both edges from the front
SKIN = ((.92, .88, 1.04, .93, 1.02, .90, .80), (.92, 1.09, .93, 1.08, .95, 1.12, .92), (.84, .96, 1.04, 1.02, .97, 1.01, .84))
SKIN_THUMB = ((1.0, .94, 1.0, .84, .98, .92, .76), (1.2, 1.2, .94, .96, 1.04, 1.22, .96), (1.06, 1.0, .98, .90, .97, 1.08, .84))
GLOVE = ((.88, .98, 1.05, 1.06, 1.05, 1.02, .90), (.88, 1.06, 1.02, 1.12, 1.05, 1.08, .94), (.86, 1.0, 1.06, 1.09, 1.05, 1.04, .90))      # padding, no joints
GLOVE_THUMB = ((1.0, 1.0, .98, .95, 1.0, 1.0, .86), (1.15, 1.18, 1.0, 1.02, 1.08, 1.16, .96), (1.05, 1.04, .98, .96, 1.02, 1.08, .88))


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def ease(a, b, x):
    t = min(1., max(0., (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def melt(a, b, k):
    """Two distances become one, and the corner between the shapes is filled."""
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


# ------------------------------------------------------------------ what the bones say
class Bones:
    """One hand: where it is, how it is turned, and the pose of its drawing in the measures of our hands."""

    def __init__(self, rig, side, kind="skin"):
        P, e = rig.P, "." + side
        W = P["wrist" + e]
        F = {i: np.array([P[f"finger{i}-{j}{e}"] for j in (1, 2, 3)] + [rig.tip(f"finger{i}-3{e}")]) for i in range(1, 6)}
        g = unit(np.mean([F[i][0] for i in (2, 3, 4, 5)], 0) - W)
        a = F[2][0] - F[5][0]
        a = unit(a - (a @ g) * g)
        n = np.cross(a, g) if side == "R" else np.cross(g, a)
        room = np.stack([g, a, n])
        self.side, self.k, self.at = side, rig.k, rig.see(W)
        self.axes = room @ rig.C.T                             # fingers, thumb side, out of the palm: each as (right, down, towards us)
        self.forearm = unit(W - P["lowerarm01" + e]) @ rig.C.T   # its way as (right, down, towards us)
        self.fan, self.bend, self.joint, self.back = {}, {}, {}, {}
        self.fat = dict(FAT) if kind != "glove" else {i: r * 1.16 for i, r in FAT.items()}
        self.long = {i: np.array(v) * (1. if kind != "glove" else .97) for i, v in LONG.items()}
        dip = [math.degrees(math.atan2(q @ n, q @ g)) for q in (F[3][1] - F[3][0], F[4][1] - F[4][0])]
        w = .5 + .5 * ease(9, 20, abs(dip[1] - dip[0])) * (1 if dip[1] > dip[0] else -1)                 # our middle finger stands for two. If only one of them bends, it goes with that one
        for i, q in ((2, F[2]), (3, F[3] * (1 - w) + F[4] * w), (5, F[5])):
            d = unit(np.diff(q, axis=0)) @ room.T
            fan = math.atan2(d[0, 1], max(d[0, 0], .3))
            f = np.degrees(np.unwrap(np.arctan2(d[:, 2], d @ (math.cos(fan), math.sin(fan), 0.))))
            if i == 3:
                self.round_what = f.sum()                      # the more they bend, the thinner is the thing they hold
            f[2] = f[1] + np.clip(f[2] - f[1], .2 * (f[1] - f[0]), .8 * abs(f[1] - f[0]) + 4)      # the last joint follows the one before it
            self.fan[i], self.bend[i] = math.degrees(fan), f
        self.thumb = unit(np.diff(F[1], axis=0)) @ room.T
        self.gap = np.linalg.norm(F[1][3] - F[2][3]) / rig.unit                 # from the tip of the thumb to the tip of the forefinger
        self.pose()
        self.turn()
        self.build()

    def pose(self):
        """The same gesture, said more clearly."""
        f, wide = self.bend, min(45., max(0., self.fan[2] - self.fan[5]))
        curl = np.mean([f[i][2] for i in f])
        x, y = f[3][0], f[3][1] - f[3][0]
        self.holds = ease(-8, 8, x - 1.05 * y) * ease(38, 52, x)               # the fingers lie round a thing ...
        self.thick = float(np.interp(self.round_what, [181, 243, 297, 341, 383, 404, 427], [26.8, 18.4, 13.4, 10., 6.7, 5., 3.3]))      # ... so thick is it
        self.shut = ease(150, 200, min(f[3][2], f[5][2])) * (1 - self.holds)    # a fist, or a hand that points
        self.pinch = (1 - ease(4.5, 8.5, self.gap)) * ease(60, 90, f[2][2]) * (1 - self.shut) * (1 - self.holds)
        calm = ease(20, 45, curl) * (1 - ease(110, 160, curl)) * ease(.1, .28, f[3][0] / max(f[3][2], 1)) * (1 - ease(40, 60, f[3][0])) * (1 - self.pinch) * (1 - self.holds)
        self.calm, self.curl = calm, curl
        self.way = {2: .42 * wide + 2 + 2 * calm, 3: -1. - calm, 5: -.62 * wide - 4 - 5 * calm}
        for i in self.way:
            self.way[i] *= 1 - .8 * ease(100, 200, f[i][2])
        easy = 1 - .28 * ease(50, 85, y + x)                   # a hand at rest is no claw
        for i, q in ((2, .62), (3, .92), (5, 1.08)):           # and each finger is bent a little more than its neighbour
            f[i] = f[i] * (1 + (q * easy - 1) * calm)
        for i, q in ((2, -5.), (3, 1.), (5, 9.)):              # stretched fingers bend back a little at the end, and do not lie in one plane
            f[i] = f[i] + (1 - ease(12, 40, f[i][2])) * (np.array([2., 0., -9.]) + q)
        fan = ease(.6, .95, self.axes[1, 2]) * (1 - ease(12, 40, curl)) * (.35 + wide / 60)
        for i, q in ((2, -13.), (3, 2.), (5, 21.)):            # seen from the side of the thumb an open hand would be a stick: there the fingers stand apart
            f[i] = f[i] + fan * q
        low = ease(.7, .97, -self.axes[1, 2]) * (1 - ease(12, 40, curl))         # and from the side of the little finger the others and the thumb look out behind it
        for i, q in ((2, -24.), (3, -10.), (5, 2.)):
            f[i] = f[i] + low * (.35 + wide / 60) * q
        r = self.thick / 2
        self.thing = np.array([19.5 + .25 * r, 0., 5.2 + r])   # the middle of what it holds
        for i in f:
            if self.holds:
                f[i] = f[i] + (self.round(i, r) - f[i]) * self.holds
        loose = (1 - self.shut) * (1 - self.holds) * (1 - self.pinch)
        turn = math.radians(12) * loose * (1 - ease(.6, .9, self.thumb[0, 1])) * ease(.12, .3, self.thumb[0, 1])      # the thumb stands off, so that one sees it
        c, s = math.cos(turn), math.sin(turn)
        self.thumb = self.thumb @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
        self.thumb = unit(self.thumb + (0, 0, .55 * low * loose))
        along = ease(.86, .93, self.thumb[0, 0])               # a thumb that lies along the forefinger stays there
        self.stands = self.shut * ease(.6, .85, self.thumb[0, 1])                # and one that stands away from the fist says: well done
        if self.stands:                                        # its ball stays in the palm, and from there it goes straight up
            self.thumb = unit(self.thumb + .8 * self.stands * (unit([(.62, .76, .2), (.10, .99, -.05), (-.12, .98, -.1)]) - self.thumb))
        edge = ease(.35, .8, self.axes[1, 2])                  # seen from its own side it goes up first and then across, so that the curl of the forefinger stays free
        fist = np.array([(12.5, 12.6, 9.), (19.5, 8.8, 18.2), (20.6, -1.4, 20.6)]) * (1 - edge) + np.array([(17., 12., 5.), (18.4, 12.3, 16.3), (16.8, 3.5, 22.)]) * edge
        for w, q in ((self.shut * (1 - along) * (1 - self.stands), fist),
                     (self.holds, ((12.2, 12.4, 9.5 + .2 * r), (16.8 + .2 * r, 11.2, 17.5 + r), (24. + .4 * r, 5.5, 22.5 + 1.1 * r)))):
            if w:                                              # it lies across the fist, or closes the grip
                self.thumb = unit(self.thumb + (unit(np.diff(np.vstack([THUMB, q]), axis=0)) - self.thumb) * w)

    def turn(self):
        """Nobody can read a hand exactly from its edge. So it is drawn a little more from the palm or from the back than it is. It turns on its own axis: where
        the fingers point stays true, and so does everything it holds."""
        a, n = self.axes[1].copy(), self.axes[2].copy()
        at = math.atan2(n[2], a[2])                            # 0: we look at the thumb, 90 degrees: at the palm, 180: at the little finger, -90: at the back
        d = math.radians(21) * math.sin(2 * at) * ease(0, .5, math.hypot(a[2], n[2])) * (1 - self.holds) * (1 - self.pinch)
        self.axes[1], self.axes[2] = a * math.cos(d) - n * math.sin(d), a * math.sin(d) + n * math.cos(d)
        self.arm = self.forearm @ self.axes.T                  # the way of the forearm, seen in the hand

    def round(self, i, r):
        """The bends of a finger whose three bones lie against a round thing."""
        p, out, was = np.array(KNUCKLE[i])[[0, 2]], [], -10.
        for j, long in enumerate(self.long[i]):
            d = self.thing[[0, 2]] - p
            far = r + self.fat[i] * (.98 - .06 * j)
            v = math.degrees(math.atan2(d[1], d[0])) % 360 - math.degrees(math.asin(min(1., far / max(np.hypot(*d), 1e-6))))
            v = min(max(v, was + (30, 12, 8)[j] if j else 20), was + (100, 100, 62)[j])
            out.append(v)
            was, p = v, p + long * np.array([math.cos(math.radians(v)), math.sin(math.radians(v))])
        return np.array(out)

    def build(self):
        """The joints: three bones for each finger."""
        lean = {2: (5, -3, -12), 3: (1, -2, 2), 5: (-6, 4, 13)} if self.side == "R" else {2: (3, -2, -9), 3: (-1, -1, 3), 5: (-5, 5, 10)}      # from the front a finger is not straight either
        for i in (2, 3, 5):
            f, w = np.radians(self.bend[i]), np.radians(self.way[i] + np.array(lean[i]) * (1 - ease(90, 180, self.bend[i][2])))
            u, out = np.stack([np.cos(w), np.sin(w), 0 * w], 1), np.array([0, 0, 1.])
            self.back[i] = np.sin(f)[:, None] * u - np.cos(f)[:, None] * out
            self.joint[i] = np.vstack([KNUCKLE[i], KNUCKLE[i] + np.cumsum((np.cos(f)[:, None] * u + np.sin(f)[:, None] * out) * self.long[i][:, None], 0)])
        m = np.array([-.35, .75, -.55])                        # the nail of the thumb looks away from the palm
        d = self.thumb.copy()
        if self.stands:
            m = m + self.stands * (np.array([-.72, .1, -.45]) - m)
            d[1] = unit(d[1] + .22 * self.stands * unit(m - (d[1] @ m) * d[1]))
        d[2] = unit(d[2] + (.30 * (1 - self.shut) * (1 - self.holds) * (1 - self.pinch) + .55 * self.stands) * unit(m - (d[2] @ m) * d[2]))      # and its tip bends back
        self.joint[1] = np.vstack([THUMB, THUMB + np.cumsum(d * self.long[1][:, None], 0)])
        self.touch = (self.joint[1][3] + self.joint[2][3]) / 2 + (-1.5, 0, 0)
        if self.pinch:                                         # finger tips that meet: each comes half of the way
            t, q = self.joint[1], self.joint[2]
            self.touch = self.touch + (0, 7. * self.pinch, 0)  # out to the side of the thumb, so that one sees the ring they make
            for J, to in ((t, self.touch + (-3.6, .4, .8)), (q, self.touch + (4.6, 0, .4))):
                J += np.array([0, .15, .5, 1.])[:, None] * (to - J[3]) * self.pinch
            d = unit(np.diff(t, axis=0))
        self.back[1] = unit(m - (d @ m)[:, None] * d)
        if self.holds > .5:
            self.reach()

    def reach(self):
        """A finger tip that would end just at the edge of the thing it holds: neither before it nor beside it. It reaches a little further, clearly over it."""
        o, z, _ = self.see(self.thing)
        v = unit(self.axes[1, :2])
        n = np.array([v[1], -v[0]])
        for i in (2, 3, 5):
            p, tip, m = self.see(self.joint[i][3])
            e = (p - o) @ n
            over = self.thick / 2 + self.fat[i] * .9 * m - abs(e)              # how far the tip lies over the edge
            if tip > z + self.thick / 4 and -3 < over < 3.6:
                more = (3.6 - over) * ease(-3, -.5, over) * -np.sign(e) * n
                self.joint[i] = self.joint[i] + np.array([0, 0, .5, 1.])[:, None] * (np.r_[more, 0] @ self.axes.T)

    def over_thing(self, p, more=1.3):
        """Which places of the picture (units) lie on the thing in the hand, as far as one can know it: on a band along its axis, and a little beside it."""
        q, way, wide = (self.touch, self.touch - (18, 11, 3), 3.) if self.pinch > .5 else (self.thing, np.array([0, 1., 0]), self.thick)
        o, v = self.see(q)[0], unit((way @ self.axes)[:2])
        return np.abs((p - o) @ np.array([v[1], -v[0]])) < wide / 2 + more

    def see(self, q):
        """Places in the hand -> places in the picture (units, the wrist is 0, 0), how far towards us, how much larger that makes them."""
        v = np.asarray(q, float) @ self.axes
        m = 1 + NEAR * v[..., 2]
        return v[..., :2] * m[..., None], v[..., 2], m

    def put(self, q):
        """Units -> points of the rig."""
        return self.at + self.k * np.asarray(q, float)


# ------------------------------------------------------------------ shapes
class Piece:
    """One flat shape: a row of discs (middle, radius, depth, place along the finger) and the line round them."""

    def __init__(self, name, C, R, Z, s):
        self.name, self.C, self.R, self.Z, self.s = name, np.asarray(C, float), np.asarray(R, float), np.asarray(Z, float), np.asarray(s, float)

    def field(self, X, Y):
        n = np.r_[0:len(self.C) - 1:2, len(self.C) - 1]            # every second disc is enough
        C, R = self.C[n].astype("f4"), self.R[n].astype("f4")
        d = ((X[0] - C[:, :1]) ** 2)[:, None] + ((Y[:, 0] - C[:, 1:]) ** 2)[:, :, None]
        np.sqrt(d, out=d)
        d -= R[:, None, None]
        return d.min(0)

    def trace(self):
        self.p = outline(self.field, (self.C - self.R[:, None]).min(0), (self.C + self.R[:, None]).max(0))
        return self.label()

    def label(self):
        """For each point of the line: how deep it lies and where along the finger it is."""
        e = apart(self.p, self.C) - self.R
        self.j = np.where(e < e.min(1, keepdims=True) + .5, self.Z[None], -1e9).argmax(1)
        self.z, self.where = self.Z[self.j], self.s[self.j]
        return self

    def has(self, q):
        return within(np.atleast_2d(q), self.p)

    def out(self):
        """For each point of the line: the way out of the shape."""
        t = np.roll(self.p, -2, 0) - np.roll(self.p, 2, 0)
        return unit(np.stack([t[:, 1], -t[:, 0]], 1))

    def there(self, q):
        """Which disc of this shape one sees at these places."""
        e = apart(np.atleast_2d(q), self.C) / self.R
        return np.where(e < np.maximum(1.02, e.min(1, keepdims=True) + 1e-6), self.Z[None], -1e9).argmax(1)

    def depth(self, q):
        """How far towards us the middle of this shape lies at these places."""
        return self.Z[self.there(q)]

    def part(self, m):
        return Piece(self.name, self.C[m], self.R[m], self.Z[m], self.s[m])


def outline(field, lo, hi, h=.8):
    """The line where a field of distances is zero, as points .8 units apart. The outside is on the left of its way."""
    lo, hi = np.asarray(lo) - 3, np.asarray(hi) + 3
    d = field(*np.meshgrid(np.arange(lo[0], hi[0] + h, h, "f4"), np.arange(lo[1], hi[1] + h, h, "f4"))).astype("f4")
    found, _ = cv2.findContours((cv2.resize(d, None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR) < 0).view("u1"), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    p = soften(lo + h * ((max(found, key=len)[:, 0].astype(float) + .5) / 4 - .5), 5)
    q = np.concatenate((p, p[:1]))
    e = q[1:] - q[:-1]
    s = np.zeros(len(q))
    np.cumsum(np.hypot(e[:, 0], e[:, 1]), out=s[1:])
    n = max(12, int(s[-1] / h))
    u = np.arange(n) * (s[-1] / n)
    p = np.stack([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])], 1)
    x, y = p[:, 0], p[:, 1]
    return p if (x * np.concatenate((y[1:], y[:1])) - np.concatenate((x[1:], x[:1])) * y).sum() > 0 else p[::-1]


def soften(p, m):
    """A closed line without its smallest corners."""
    w = np.hanning(2 * m + 3)[1:-1]
    w = w / w.sum()
    q = np.concatenate((p[-m:], p, p[:m]))
    return np.stack([np.convolve(q[:, 0], w, "valid"), np.convolve(q[:, 1], w, "valid")], 1)


def within(q, poly):
    """Which points lie inside a polygon."""
    out = ((q > poly.min(0)) & (q < poly.max(0))).all(1)       # most points lie outside the box round the polygon
    some = np.flatnonzero(out)
    if len(some):
        x, y = q[some, 0], q[some, 1]
        a, b = poly, np.concatenate((poly[1:], poly[:1]))
        up = np.concatenate((poly[:, 1], poly[:1, 1])) > y[:, None]
        i, j = np.nonzero(up[:, 1:] != up[:, :-1])             # only the edges that cross the height of a point: two or four of a hundred and fifty
        a, b = a[j], b[j]
        dy = b[:, 1] - a[:, 1]
        hit = x[i] < a[:, 0] + (y[i] - a[:, 1]) * ((b[:, 0] - a[:, 0]) / np.where(np.abs(dy) < 1e-9, 1e-9, dy))
        out[some] = np.bincount(i[hit], minlength=len(some)) % 2 == 1
    return out


def apart(p, q):
    """The distance of every point of p from every point of q."""
    d, e = p[:, :1] - q[:, 0], p[:, 1:] - q[:, 1]
    d *= d
    e *= e
    d += e
    return np.sqrt(d, out=d)


def finger(b, i, edges, n=34):
    """A finger or the thumb. Its back and its inner side have edges of their own, its end is an egg and not a ball."""
    q, fat = b.joint[i], b.fat[i]
    long = np.linalg.norm(np.diff(q, axis=0), axis=1)
    S0 = np.r_[0, np.cumsum(long)]
    end = S0[-1] - fat * 1.15
    s = np.linspace(0, end, n)
    m = max(2, int(round(.12 * end / s[1])))
    ext = np.arange(-m, n + m) * s[1]
    line = np.stack([np.interp(ext, S0, q[:, j]) for j in range(3)], 1)
    line[:m] = q[0] + ext[:m, None] * (q[1] - q[0]) / long[0]
    bk = np.stack([np.interp(ext, [S0[1] / 2, (S0[1] + S0[2]) / 2, (S0[2] + S0[3]) / 2], b.back[i][:, j]) for j in range(3)], 1)
    w = np.hanning(2 * m + 3)[1:-1]
    line, bk = (np.stack([np.convolve(v[:, j], w / w.sum(), "valid") for j in range(3)], 1) for v in (line, bk))      # joints are bends, not breaks
    p, z, near = b.see(line)
    t = unit(np.gradient(p, axis=0) + .1 * (p[-1] - p[0]) / n + 1e-7)
    left = np.stack([t[:, 1], -t[:, 0]], 1)
    side = np.einsum("ij,ij->i", unit(bk) @ b.axes[:, :2], left)               # 1: its back is on the left
    at = np.array([0, S0[1] * .5, S0[1], (S0[1] + S0[2]) / 2, S0[2], (S0[2] + end) / 2 + .4, end])
    bb, pp, ee = (np.interp(s, at, v) for v in edges)
    pick = lambda x: np.where(x > 0, ee + (bb - ee) * x, ee + (pp - ee) * -x)
    wl, wr = fat * near * pick(side), fat * near * pick(-side)
    C, R = p + left * ((wl - wr) / 2)[:, None], (wl + wr) / 2
    on = b.see(line[-1] + unit(q[3] - q[2]))[0] - p[-1]
    f = Piece(i, np.vstack([C, C[-1] + on * R[-1] * .32]), np.r_[R, R[-1] * .80], np.r_[z, z[-1] + 1e-3], np.r_[s, end + fat * .3])
    f.S0, f.line, f.t, f.left, f.wl, f.wr, f.mid = S0, line, t, left, wl, wr, p
    f.deep = unit(np.gradient(line, axis=0)) @ b.axes[:, 2]                    # how much it points towards us
    return f.trace()


def palm(b, fingers, big=1., stub=9.):
    """The palm, the wrist, and the webs to the roots of the fingers."""
    C, z, near = b.see([q for q, r in BODY])
    R = np.array([r for q, r in BODY]) * near * big
    th = np.linspace(0, 2 * math.pi, 56, endpoint=False)
    N = np.stack([np.cos(th), np.sin(th)], 1).astype("f4")
    ends = np.array([(0, 2.4, 0), (0, -2.4, 0)])
    w0, wz, wn = b.see(np.vstack([ends, ends - b.arm * stub]))
    wR = 4.6 * wn
    h, h2 = ((c @ N.T + r[:, None]).max(0).astype("f4")[:, None, None] for c, r in ((C, R), (w0, wR)))
    root = [(f.part(f.s < (.55 if i != 1 else .95) * f.S0[1]), 2.6 if i != 1 else 5.) for i, f in fingers.items()]

    def field(X, Y):
        a = (N[:, :1] * X[0])[:, None] + (N[:, 1:] * Y[:, 0])[:, :, None]
        b = np.subtract(a, h)
        d = b.max(0)
        d = melt(d, np.subtract(a, h2, out=b).max(0), 7.)
        for r, k in root:
            d = melt(d, r.field(X, Y), k)
        return d
    g, a = np.meshgrid(np.linspace(2, 23, 6), np.linspace(-9, 8.5, 5))
    q = np.stack([g.ravel(), a.ravel() * (.55 + .45 * g.ravel() / 23), 0 * g.ravel()], 1)
    Cf, Zf, nf = b.see(q)
    p = Piece(0, np.vstack([Cf, w0]), np.r_[5.8 * nf, wR], np.r_[Zf, wz], np.r_[q[:, 0], 0, 0, -stub, -stub])
    every = [(C, R), (w0, wR)] + [(r.C, r.R + 2) for r, k in root]
    p.p = outline(field, np.min([(c - r[:, None]).min(0) for c, r in every], 0), np.max([(c + r[:, None]).max(0) for c, r in every], 0))
    p.label()
    p.open = (apart(p.p, w0[2:]) - wR[2:]).min(1) < .5      # the end that lies in the sleeve has no line
    return p


# ------------------------------------------------------------------ lines
def hidden(i, j, inside, near=4.2):
    """Which points on the line of shape i are covered by shape j, or lie where i grows into it. inside: those that lie in j."""
    out = inside.copy()
    if not out.any():
        return out
    at = j.there(i.p[out])
    d = i.z[out] - j.Z[at]
    if i.name == 0:                                            # the edge of the palm runs over a finger only if that finger goes away behind it, or over the tip of one that comes back to it
        out[out] = d < (near if j.name == 1 else np.where(j.s[at] > j.S0[2], 0, near + 9 * (1 - ease(.55, .85, -j.deep[0]))))
    elif j.name == 0:                                          # a finger grows out of the palm: no line at its root, however it is bent
        out[out] = (d < np.where(i.where[out] < i.S0[2], near, -1.)) | (i.where[out] < (.45 if i.name != 1 else .55) * i.S0[1])
    elif abs(d.mean()) > 2.5:
        out[out] = d < 0
    else:                                                      # side by side: one line between them, that of the finger nearer to the thumb
        out[out] = np.full(len(d), (i.name if i.name > 1 else 0) > (j.name if j.name > 1 else 0))
    return out


def nib(c, p, w, seed, thick=None, color="ink", taper=(1., 1.), a=1., second=None):
    """One pull of the brush. The outside of the form is on the left: the line is heavy where that side looks away from the light."""
    if len(p) < 2:
        return
    u, x, y, nx, ny = pen._even(np.asarray(p, float), max(1.2, w * .4))
    L, q = u[-1], seed * 7.13 + 3.1
    if L < 1.5:
        return
    lx, ly = pen.to_light(c)
    r = .5 * w * (.95 + .26 * noise(u / 88 + q, 0) + .12 * noise(u / 19 + q * 1.7, 1)) * (1 - .44 * (nx * lx + ny * ly))
    if thick is not None:
        r = r * np.interp(u, np.linspace(0, L, len(thick)), thick)
    for t, d in ((taper[0], u), (taper[1], L - u)):
        if t:
            r = r * np.clip(d / (min(w * 6 * t, L * (.45 if t < 2 else .95)) + 1e-6), .05, 1) ** .6
    e = S.rough * min(1., .35 + w / 7)
    l, m = (np.maximum(r + e * noise(u / k + q * j, 2 + i), .15) for i, (k, j) in enumerate(((13.5, 2.3), (11.9, 3.1))))
    d = e * .8 * noise(u / 41 + q * .7, 1)
    second = S.second if second is None else second
    if second and w > 2 and L > 12 * w:                        # the hand has gone over a part of it twice
        m0, m1 = np.searchsorted(u, L * np.array([.12 + .2 * pen.rnd(seed, 5), .62 + .3 * pen.rnd(seed, 6)]))
        k = w * (.25 + .7 * noise(u / (w * 17) + seed * 3.7, 2))
        c.drawPath(pen.path(pen._nib(np.stack([x + nx * k, y + ny * k], 1)[m0:m1:4], w * .42, seed + 31, 1, 1, S.rough * 1.5)), pen.solid(color, a * second * 1.25))
    c.drawPath(pen.path(np.vstack([np.stack([x + nx * (l + d), y + ny * (l + d)], 1), np.stack([x - nx * (m - d), y - ny * (m - d)], 1)[::-1]])), pen.solid(color, a))


def runs(ok):
    """Where a closed row of yes and no says yes: lists of numbers, in order."""
    n = len(ok)
    if ok.all():
        return [np.arange(n + 1) % n]
    if not ok.any():
        return []
    out, now = [], []
    for j in (np.arange(n) + int(np.flatnonzero(~ok)[0])) % n:
        if ok[j]:
            now.append(j)
        elif now:
            out.append(np.array(now))
            now = []
    return out + ([np.array(now)] if now else [])


def arc(a, m, b, n=11):
    """A curve from a over m to b."""
    t, (a, m, b) = np.linspace(0, 1, n)[:, None], (np.asarray(v, float) for v in (a, m, b))
    return a * (1 - t) ** 2 + (4 * m - a - b) * t * (1 - t) + b * t * t


# ------------------------------------------------------------------ the hand
class Drawing:
    """All shapes of one hand and what lies in front of what."""

    def __init__(self, rig, side, kind):
        self.b = b = Bones(rig, side, kind)
        self.glove, self.paint = kind == "glove", kind if kind in S.paint else "white"      # a look without a colour called glove
        self.f = {i: finger(b, i, (GLOVE_THUMB if self.glove else SKIN_THUMB) if i == 1 else GLOVE if self.glove else SKIN) for i in (2, 3, 5, 1)}
        near = (b.arm @ b.axes)[2]                             # 1: the forearm comes straight at us. Then the wrist is short, for the sleeve lies behind it
        self.at_us = near > .55
        self.base = palm(b, self.f, 1.06, 2.) if self.glove else palm(b, self.f, 1., 9 - 7 * ease(.45, .7, near))
        self.every = [self.base] + [self.f[i] for i in (5, 3, 2, 1)]
        for f in self.every:
            f.no, f.inner, f.over, f.by = np.zeros(len(f.p), bool), np.zeros(len(f.p), bool), [], {}
            f.path = pen.path(b.put(f.p))
            for g in self.every:
                if g is not f:
                    inn = g.has(f.p)
                    f.by[g.name] = hidden(f, g, inn)
                    f.no |= f.by[g.name]
                    f.inner |= inn
                    if inn.sum() > 4 and (g.depth(f.p[inn]) - f.z[inn]).mean() > (0 if f.name else 1.5):
                        f.over.append(g)
        if not (self.glove and self.at_us):
            self.base.no |= self.base.open

    def free(self, q, z, me):
        """Which of these places on shape `me` (units, and their depth) one can see."""
        z = np.asarray(z, float)
        out = me.has(q)
        for g in self.every:
            out &= ~(g.has(q) & (g.depth(q) > z + (4. if g is me else 1.5)))
        return out

    def line(self, c, q, me, w, seed, taper=(1, 1), a=1., color="ink", least=5):
        """A mark on the skin: q are places in the hand. Only the longest part that one can see is drawn."""
        p, z, _ = self.b.see(q)
        found = [r for r in runs(np.r_[self.free(p, z, me), False]) if len(r) >= least]
        if found:
            nib(c, self.b.put(p[max(found, key=len)]), w * self.b.k, seed, None, color, taper, a, 0)
        return bool(found)


def hand(c, rig, side, kind="skin", ring=False, seed=0, holds=None):
    """Paints one hand. holds: a function draw(c) for the thing between fingers and thumb, in the points of the rig (see grip)."""
    D = Drawing(rig, side, kind)
    seed += 0 if side == "R" else 37
    if hasattr(c, "hand"):                                     # the film machine keeps a list of all hands for its gate
        tell(c, D)
    far, near = roll(D.b) if D.glove else (None, None)
    if far:
        paint_roll(c, D, far, seed + 70)
    if near and D.at_us:                                       # the arm points at us: then the whole cuff lies behind the hand
        paint_roll(c, D, near, seed + 80, True)
        D.base.inner |= near.has(D.base.p)
    front = {f.name: before(D.b, f) for f in D.every} if holds else {}
    over = holds is None or front[0].mean() > .5               # the palm or the back of the hand hides the thing
    if holds is None:
        layer(c, D, seed)
    else:
        layer(c, D, seed, {i: ~m for i, m in front.items()})
        if near and not D.at_us and not over:
            paint_roll(c, D, near, seed + 80, True)
        holds(c)
        layer(c, D, seed, front, True)
    if over:
        marks(c, D, seed)
    if ring and side == "L" and not D.glove and (holds is None or front[3][:12].all()):
        paint_ring(c, D, seed)
    if near and not D.at_us and over:
        paint_roll(c, D, near, seed + 80, True)


def fingers(c, rig, side, kind="skin", ring=False, seed=0):
    """Only what lies in front of a held thing. For whoever cannot use holds: paint the whole hand, then the thing, then this over it."""
    D = Drawing(rig, side, kind)
    seed += 0 if side == "R" else 37
    front = {f.name: before(D.b, f) for f in D.every}
    layer(c, D, seed, front, True)
    if front[0].mean() > .5:
        marks(c, D, seed)
        if D.glove and not D.at_us:
            paint_roll(c, D, roll(D.b)[1], seed + 80, True)
    if ring and side == "L" and not D.glove and front[3][:12].all():
        paint_ring(c, D, seed)


def before(b, f):
    """Which discs of a shape lie in front of the thing the hand holds."""
    if b.pinch > .5:                                           # a pencil: seen from the side of the thumb, the thumb lies over it
        return np.full(len(f.Z), b.axes[1, 2] > .2) if f.name == 1 else f.Z > b.see(b.touch)[1] + 1
    p, z, _ = b.see(b.thing)
    v = b.axes[1]
    if math.hypot(*v[:2]) < .3:                                # the thing points at us: it lies in front of everything
        return np.zeros(len(f.Z), bool)
    m = f.Z > z + b.thick / 4 + (f.C - p) @ v[:2] / (v[:2] @ v[:2]) * v[2]                     # beside it is not in front of it
    return np.full(len(m), m[f.s > f.S0[1]].mean() > .5) if f.name == 1 else m      # fingers go round the thing, the thumb lies on one side of it


def shade(D, f, light, seed):
    """The dark side of a shape: a strip along its edge, as wide as the edge turns away from the light. It grows out of nothing where a finger grows out of the hand."""
    n = f.out()
    size = (5.6 if f is D.base else 3.9) * (1 + .22 * noise(np.arange(len(f.p)) / 17. + seed, 1))
    w = size * np.clip(.10 - n @ light, 0, 1)
    if f is D.base:
        w *= np.where(f.inner, 0, 1) * np.interp(f.where, [-7, 3, 10], [0, .35, 1])
    else:
        w *= np.interp(f.where / f.S0[1], [.3, 1.2], [0, 1])
    m = 6
    w = np.convolve(np.r_[w[-m:], w, w[:m]], np.hanning(2 * m + 3)[1:-1] / np.hanning(2 * m + 3).sum(), "valid")
    out = sk.Path()
    for r in runs(w > .12):
        if len(r) > 3:
            q = D.b.put(np.vstack([f.p[r] + n[r], (f.p[r] - n[r] * w[r, None])[::-1]]))
            out.addPath(pen.path(q))
    return out


def cast(D, g, f, light):
    """The shadow that shape g throws on shape f behind it: the higher it lies above it, the further away."""
    high = np.clip(g.Z - f.depth(g.C) - 2.5, 0, 9)
    if high.max() < 1:
        return None
    m = high > .6
    q = Piece(9, (g.C - light * high[:, None] * .34)[m], g.R[m] * .98, g.Z[m], g.s[m]).trace()
    return pen.path(D.b.put(q.p))


def pinholes(shapes, most=16., h=.4):
    """Small gaps that several shapes leave between them (lists of points; most: square units)."""
    lo = np.min([p.min(0) for p in shapes], 0) - 2
    m = np.zeros(tuple(np.ceil((np.max([p.max(0) for p in shapes], 0) + 2 - lo) / h).astype(int)[::-1]), "u1")
    for p in shapes:
        cv2.fillPoly(m, [np.round((p - lo) / h).astype("i4")], 1)
    found, tree = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return [lo + h * q[:, 0] for q, t in zip(found, tree[0] if tree is not None else ()) if t[3] >= 0 and len(q) > 4 and cv2.contourArea(q) * h * h < most]


def layer(c, D, seed, only=None, front=False):
    """Paint, shadow and line of the hand, or of those parts that lie on one side of a held thing."""
    b, k, base, kind = D.b, D.b.k, D.base, D.paint
    parts, edge = {}, {}
    for f in D.every:
        m = np.ones(len(f.Z), bool) if only is None else only[f.name]
        if f is base:
            m = np.full(len(m), m.mean() > .5)
        if m.all():
            parts[f.name], edge[f.name] = f.path, f
        elif m.any():
            edge[f.name] = f.part(m).trace()
            parts[f.name] = pen.path(b.put(edge[f.name].p))
    if not parts:
        return
    whole = sk.Path()
    for q in parts.values():
        whole = sk.Op(whole, q, sk.PathOp.kUnion_PathOp)
    light, dark = np.array(pen.to_light(c)), tone(kind, -1)
    for q in pinholes([edge[n].p for n in edge]) if front else ():             # nobody leaves a crumb of the thing in a gap as large as a pencil point
        wash(c, pen.path(b.put(q)), "ink")
    whole.offset(*map(float, light * .3 * k))                  # paint and line do not meet quite exactly
    wash(c, whole, kind)
    for f in D.every:
        if f.name in parts:
            c.save()
            c.clipPath(parts[f.name], True)
            over = [g for g in f.over if g.name in parts]
            for g in over:
                c.clipPath(parts[g.name], sk.ClipOp.kDifference, True)
            wash(c, shade(D, f, light, seed + f.name), dark)
            for g in over:
                q = cast(D, g, f, light) if g is not base else None
                if q is not None:
                    wash(c, q, dark)
            c.restore()
    if not D.glove and only is None:
        shine(c, D, light, seed)
    here = [f for f in sorted(D.every, key=lambda f: -f.Z.mean()) if f.name in parts]
    ink = {f.name: ~f.no if only is None or f is base else ~f.no & only[f.name][f.j] for f in here}
    bare = {f.name: np.zeros(len(f.p), bool) for f in here}
    if front:                                                  # what lies on the thing is hidden only by what lies on it too
        for f in here:
            on = b.over_thing(f.p, 1.3 if f is base else 5.) & (~base.open if f is base else only[f.name][f.j])
            for g in here:
                if g is not f:
                    on &= ~f.by[g.name] & ~edge[g.name].has(f.p + 1.6 * f.out())
            bare[f.name] = on
            ink[f.name] = ink[f.name] | on
    for i, f in enumerate(here):                               # nobody inks two lines side by side with a hair between them: the one inside the hand gives way
        others = [g.p[ink[g.name] & (~g.inner | (j < i))] for j, g in enumerate(here) if g is not f]
        if sum(map(len, others)):
            for r in runs(ink[f.name] & f.inner & (apart(f.p, np.vstack(others)).min(1) < 2.2)):
                if len(r) > 6:
                    ink[f.name][r[2:-2]] = False
    for f in here:
        ok, m = ink[f.name], len(f.p)
        for run in runs(ok):
            if len(run) < 5 or f.inner[run].all() and len(run) < 8:
                continue
            if len(run) < m:
                run = np.r_[(run[0] - np.arange(2, 0, -1)) % m, run, (run[-1] + np.arange(1, 3)) % m]
            nib(c, b.put(f.p[run]), 1.55 * k, seed + 5 * f.name, np.where(f.inner[run] & ~bare[f.name][run], .72, 1.))
    if front:                                                  # where a finger goes behind the thing, the part in front of it needs an edge of its own
        done = np.vstack([f.p[ink[f.name]] for f in here])
        for n, q in edge.items():
            ok = apart(q.p, done).min(1) > 1.4
            for g in edge.values():
                if g is not q:
                    ok &= ~g.has(q.p) & ~g.has(q.p + 1.6 * q.out())
            if n == 0:
                ok &= ~base.open
            ok &= b.over_thing(q.p)
            for run in runs(ok):
                if 5 < len(run) < len(q.p):
                    nib(c, b.put(q.p[run]), 1.45 * k, seed + 5 * n + 2)


def shine(c, D, light, seed):
    """Two strokes of a dry brush in the light, on the forefinger and on the thumb."""
    k = D.b.k
    for f, a, b_, w in ((D.f[2], .75, 2.05, 1.5), (D.f[1], .9, 2.2, 1.3))[int(D.b.bend[2][1] > 100):]:
        x = f.left @ light
        s = np.interp(np.linspace(a, b_, 12), [0, 1, 2, 3], f.S0)
        i = np.interp(s, f.s[:len(f.mid)], np.arange(len(f.mid)))
        at = lambda v: np.stack([np.interp(i, np.arange(len(f.mid)), v[:, j]) for j in range(2)], 1)
        side = 1 if x.mean() > 0 else -1
        p = at(f.mid + f.left * side * (np.where(side > 0, f.wl, f.wr) * .46)[:, None])
        ok = D.free(p, np.interp(i, np.arange(len(f.mid)), f.Z[:len(f.mid)]) + 4, f) & (np.interp(i, np.arange(len(f.mid)), np.abs(x)) > .3)
        for r in runs(np.r_[ok, False]):
            if len(r) > 6:
                q = f.name + seed
                nib(c, D.b.put(p[r[:-3]]), w * k, q + 60, None, tone(D.paint, 1), (1.6, .8), .85, 0)
                nib(c, D.b.put(p[r[-2:]]), w * .8 * k, q + 61, None, tone(D.paint, 1), (.3, .3), .8, 0)


def marks(c, D, seed):
    """What tells the back from the palm: knuckles or darts on the one side, the lines of the palm on the other."""
    b, up = D.b, D.b.axes[2, 2]                                # up = 1: the palm looks at us, -1: the back
    if up < -.15:
        shut = {i: ease(48, 72, b.bend[i][0]) for i in (2, 3, 5)}
        if D.glove:
            for j, (a0, g1, g0) in enumerate(((6.2, 25.2, 16.4), (-1.6, 26.2, 15.6), (-8.6, 22.6, 15.8))):      # three darts, not quite the same length
                x = 5.2 * shut[(2, 3, 5)[j]]
                D.line(c, arc((g1 - x, a0, -6.), ((g1 + g0) / 2 - x, a0 * .97 + .5, -6.4), (g0 - x, a0 * .82, -6.)), D.base, 1.9, seed + 40 + j, (.25, 2.2))
        else:
            for j, i in enumerate((2, 3)):                     # two knuckles: the brush goes round their dark side
                if max(shut[2], shut[3]) < .3:
                    g, a0, _ = KNUCKLE[i]
                    s = -1 if (b.axes[1, :2] @ np.array(pen.to_light(c))) > 0 else 1
                    D.line(c, arc((g + 2.4 - j, a0 + s * 1.6, -5.2), (g + .2 - j, a0 + s * (3.3 - .3 * j), -5.4), (g - 2.8 + .5 * j, a0 + s * (2.2 - .5 * j), -5.4)), D.base, 1.05 - .12 * j, seed + 44 + j, (1.2, .8), .92)
        for i, j in ((2, 3), (3, 5)):                          # a fist from the back: short lines between the knuckles
            if min(shut[i], shut[j]) > .3:
                m = (np.array(KNUCKLE[i]) + KNUCKLE[j]) / 2
                q = arc(m + (4., 0, -1.), m + (0, .3, -5.), m + (-4. - i, -m[1] * .08, -5.6))
                nib(c, b.put(b.see(q)[0]), 1.25 * b.k, seed + 50 + i, None, "ink", (.1, 1.5), 1., 0)
    elif up > .2 and b.holds < .5:
        ball = arc((19.4, 7.4, 3.6), (12.2, -.3, 3.6), (3.6, 1.8, 3.4), 17)      # the ball of the thumb: only where the line of the thumb itself has ended
        p = b.see(ball)[0]
        t = D.f[1]
        seen = t.p[~t.no & t.inner]
        if len(seen):
            ball = ball[apart(p, seen).min(1) > 3.4]
        D.line(c, ball, D.base, .95, seed + 46, (2.4, 1.4), .9, least=8)
        if not D.glove and b.shut < .5:
            D.line(c, arc((15.8, -13., 2.), (18.2, -6.4, 3.6), (22.2, -.6, 3.4), 15), D.base, .9, seed + 47, (.2, 2.4), .85)
    for i in (2, 3, 5, 1):                                     # a finger that points at us: its tip lies in front, and a line goes round it from the dark edge
        f = D.f[i]
        z, d = f.deep[-1], f.C[len(f.C) // 2] - f.C[-1]
        if z > .8 and np.hypot(*d) > 4:
            lx, ly = pen.to_light(c)
            s = 1 if d[1] * lx - d[0] * ly > 0 else -1
            t = math.atan2(d[1], d[0]) + s * np.linspace(1.75, -.25, 16)
            p = f.C[-2] + f.R[-2] * (.98 - .10 * np.linspace(0, 1, 16)[:, None]) * np.stack([np.cos(t), np.sin(t)], 1)
            for r in runs(np.r_[D.free(p * .96 + f.C[-2] * .04, np.full(16, f.Z[-1] + 1.), f), False]):
                if len(r) > 6 and r[0] < 5:
                    nib(c, b.put(p[r]), (.7 + .5 * ease(.8, .95, z)) * b.k, seed + 55 + i, None, "ink", (.2, 2.4), 1., 0)


def ring_at(D):
    """The ring on the finger next to the little one: (place on the finger, angles round it, its middle line, half its width), or None where nobody can see it.
    Two questions, and either may say yes: is the finger free from above, or does the ring look out beside the hand, as on a fist? Each of them alone makes it go on and off while a hand turns."""
    f = D.f[3]
    i = int(np.abs(f.s - .74 * f.S0[1]).argmin())
    if abs(f.deep[i]) > .9:                                    # the finger points at us, or straight away
        return None
    t = np.linspace(-1.5, 1.5, 15)
    r = np.where(t < 0, f.wr[i], f.wl[i]) * 1.10
    up = -np.cos(t) * (f.wl[i] + f.wr[i]) / 2 * (.18 + .8 * f.deep[i] if f.deep[i] > -.2 else .8 * f.deep[i] + .1)
    mid = f.mid[i] + np.outer(np.sin(t) * r, f.left[i]) + np.outer(up, f.t[i])
    w = 1.25 * (1 + .12 * np.cos(t))[:, None] * f.t[i]
    if D.free(f.mid[i:i + 1], [f.Z[i] + 2.5], f)[0] and (D.free(mid, np.full(15, f.Z[i] + 3.), f) | (np.abs(t) > 1.2)).mean() >= .6:
        return i, t, mid, w
    root = np.abs(f.where - f.s[i]) < 1.5
    if root.any() and f.by[D.base.name][root].mean() > .5:     # the back of the hand hides the edge of the finger, so it hides the ring too
        return None
    over = np.any([g.has(mid) & (g.depth(mid) > f.Z[i] + (7. if g is f else 4.5)) for g in D.every if g is not D.base], 0)
    return (i, t, mid, w) if (~over).mean() >= .3 else None    # less than a third: a crumb of gold


def paint_ring(c, D, seed):
    """The gold ring: on the finger next to the little one, where a cartoon hand has its only finger left for it."""
    f, b, k, at = D.f[3], D.b, D.b.k, ring_at(D)
    if at is None:
        return
    i, t, mid, w = at
    band = b.put(np.vstack([mid + w, (mid - w)[::-1]]))
    c.save()
    for g in f.over:
        if g is not D.base:
            c.clipPath(g.path, sk.ClipOp.kDifference, True)
    gold = "ring" if "ring" in S.paint else "brass"
    wash(c, pen.path(band), gold)
    d = -1 if f.left[i] @ np.array(pen.to_light(c)) > 0 else 1
    q = t * d > .35
    wash(c, pen.path(b.put(np.vstack([(mid + w)[q], (mid - w)[q][::-1]]))), tone(gold, -1))
    nib(c, b.put((mid + w)[::-1]), .95 * k, seed + 64, None, "ink", (.2, .2), 1., 0)
    nib(c, b.put(mid - w), .95 * k, seed + 65, None, "ink", (.2, .2), 1., 0)
    q = np.flatnonzero((t * d < -.2) & (t * d > -.8))
    nib(c, b.put(mid[q]), .8 * k, seed + 66, None, tone(gold, 1), (.3, .3), 1., 0)
    c.restore()


def tell(c, D):
    """The hand as it is DRAWN, for the gate of the film machine: does the thumb sit on the right side?"""
    b = D.b
    if abs(b.axes[2, 2]) > .5 and b.pinch < .5:                # from the edge, or with the thumb across the palm, nobody can judge it
        mid = D.base.C[:30].mean(0)
        c.hand("left" if b.side == "L" else "right", "palm" if b.axes[2, 2] > 0 else "back", tuple(map(float, D.f[3].mid[0] * b.k)), tuple(map(float, (D.f[1].mid[17] - mid) * b.k)), tuple(map(float, b.put(mid))))


# ------------------------------------------------------------------ the glove's cuff
def roll(b):
    """The rolled cuff, a fat ring round the wrist. The far half lies behind the hand, the near half in front of its root."""
    way = b.arm @ b.axes
    u = unit(way[:2])
    e = np.array([u[1], -u[0]])
    o, z, near = b.see(-b.arm * 1.2)
    out = []
    for far in (True, False):
        t = np.linspace(-1.5, 1.5, 25)
        r = 8.3 * near
        C = o + np.outer(np.sin(t) * r, e) + np.outer(np.cos(t) * r * way[2] * (.66 if far else -.66 - .4 * ease(.5, .6, way[2])), u)
        R = 3.35 * near * (.86 + .26 * np.cos(t) + .05 * np.sin(4.3 * t + 1))
        out.append(Piece(9, C, R, z + np.cos(t) * r * (-1 if far else 1) * math.hypot(*way[:2]), t).trace())
    return (out[0] if way[2] > .12 else None), out[1]


def paint_roll(c, D, f, seed, front=False):
    b, k = D.b, D.b.k
    path, light = pen.path(b.put(f.p)), np.array(pen.to_light(c))
    wash(c, path, D.paint)
    pen.shadow(c, path, tone(D.paint, -1), 1.9 * k, 2)
    nib(c, b.put(np.vstack([f.p, f.p[:3]])), 1.45 * k, seed)
    if front:
        i = int(np.abs(f.s - .55).argmin())                    # one small fold where the cotton is rolled
        way = unit(f.C[i + 1] - f.C[i - 1])
        n = np.array([way[1], -way[0]])
        n = n if n @ (b.arm @ b.axes)[:2] > 0 else -n
        nib(c, b.put(arc(f.C[i] + n * f.R[i] * .95, f.C[i] + n * f.R[i] * .62 + way * .5, f.C[i] + n * f.R[i] * .25)), .8 * k, seed + 4, None, "ink", (.2, 1.8), 1., 0)


# ------------------------------------------------------------------ for whoever draws the sleeve and the things
def wrist(rig, side):
    """Where the hand begins, for whoever draws the sleeve. at: points of the rig, way: from the elbow to the hand, length 1, width: points, deep: the arm points at us or away,
    over: the arm comes at us, so paint the sleeve first and the hand over it. Otherwise first a bare hand and then its sleeve, for it brings a piece of wrist without an edge.
    A glove has a cuff of its own: always the sleeve first."""
    b = Bones(rig, side)
    v = b.arm @ b.axes
    way = unit(v[:2])
    cross = np.array([way[1], -way[0]])
    a, n = b.axes[1, :2] @ cross, b.axes[2, :2] @ cross
    return dict(at=(float(b.at[0]), float(b.at[1])), way=(float(way[0]), float(way[1])), width=float(2 * b.k * math.hypot(7. * a, 4.8 * n)), deep=bool(abs(v[2]) > .8), over=bool(v[2] > .55))


def grip(rig, side):
    """Where a held thing sits, and its turn in degrees: 0 = a stick stands upright, its upper end on the side of the thumb."""
    b = Bones(rig, side)
    q, way = (b.touch, b.touch - (18, 11, 3)) if b.pinch > .5 else (b.thing, np.array([0, 1., 0]))
    p = b.put(b.see(q)[0])
    d = way @ b.axes
    return float(p[0]), float(p[1]), math.degrees(math.atan2(d[0], -d[1]))


def in_hand(c, rig, side):
    """with in_hand(c, rig, side): draw a thing. (0, 0) lies in the middle of the grip, 1 is a head unit, up is its working end."""
    x, y, a = grip(rig, side)
    return pen.at(c, x, y, rig.k, a)


def thickness(rig, side):
    """How thick the thing is, in head units, round which the fingers lie. A pencil in a pinch: about 3."""
    b = Bones(rig, side)
    return 3. if b.pinch > .5 else b.thick


# ------------------------------------------------------------------ sheets to look at
def _cell(rig, side, high, w, h, kind="skin", thing=False):
    """One hand in the middle of a cell. high: how long the stretched hand would be, in points."""
    import copy
    q, m = copy.copy(rig), high / 62 / rig.k
    q.f, q.k = rig.f * m, rig.k * m

    def held(c):
        x, y, a = grip(q, side)
        b = Bones(q, side)
        r = 1.6 if b.pinch > .5 else b.thick / 2
        with pen.at(c, x, y, b.k, a):
            pen.form(c, pen.box(-r, -44, 2 * r, 88, min(r, 2)), "wood", 1.4, 3, r * .8)
            pen.form(c, pen.box(-r - .8, -50, 2 * r + 1.6, 9, 1), "accent", 1.4, 4, r * .8)

    def draw(c):
        b = Bones(q, side)
        p = np.vstack([b.put(g.p) for g in Drawing(q, side, kind).every])
        m = (p.min(0) + p.max(0)) / 2
        with pen.at(c, w / 2 - m[0], h / 2 + 8 - m[1]):
            hand(c, q, side, kind, True, 0, held if thing else None)
    return draw


def _sleeves(r, w, h, zoom):
    """A figure of sticks with simple sleeves, to see whether size and direction of the hands fit."""
    def draw(c):
        at = lambda *n: np.mean([r.see(r.P[q]) for q in n], 0)
        stick = lambda *n: c.drawPath(pen.path(pen._nib(np.array([at(q) for q in n]), 7., 3, .3, .3, .5)), pen.solid("paper", .75))
        X = np.array([at(q) for q in ("head", "spine01", "wrist.L", "wrist.R", "lowerarm01.L", "lowerarm01.R")])
        m = (X.min(0) + X.max(0)) / 2
        with pen.at(c, w / 2 - m[0] * zoom, h / 2 + 30 - m[1] * zoom, zoom):
            arms = sorted("LR", key=lambda x: -r.far(r.P["wrist." + x])[0])
            behind = [x for x in arms if r.far(r.P["wrist." + x])[0] > r.far(r.P["spine03"])[0] + .06]

            def arm(x):
                stick("upperarm01." + x, "lowerarm01." + x)
                v, e = wrist(r, x), at("lowerarm01." + x)
                p, way = np.array(v["at"]), np.array(v["way"])
                n, q = np.array([way[1], -way[0]]), max(v["width"] / 2 + 2 * r.k, 8 * r.k)
                sleeve = lambda: pen.form(c, pen.shape(np.array([e + n * q * 1.3, p + n * q, p - n * q, e - n * q * 1.3])), "shirt", 2.6, 5, 5)
                for step in (sleeve, lambda: hand(c, r, x, ring=True))[::1 if v["over"] else -1]:
                    step()
            for x in behind:
                arm(x)
            stick("upperarm01.L", "upperarm01.R")
            stick("neck01", "spine05", "spine03", "spine01")
            for x in "LR":
                stick("upperleg01." + x, "lowerleg01." + x, "foot." + x)
            pen.form(c, pen.ell(*(at("head") - (0, 34 * r.k)), 38 * r.k, 50 * r.k), "paper", 3, 1, 0)
            for x in arms:
                if x not in behind:
                    arm(x)
    return draw


def demo(out, name="shapes"):
    """A sheet to look at after every change. name: shapes (every shape, bare and in gloves), turns, holds, bodies (on sticks with sleeves). The poses lie beside this file."""
    from . import rig as R
    from .sheet import sheet
    H = R.load(file=Path(__file__).with_name("bench-hands.json.gz"))
    n = list(H)
    if name == "shapes":
        rows = [(kind, q) for i in range(0, len(n), 3) for kind in ("skin", "glove") for q in n[i:i + 3]]
        sheet(out, [(f"{q}, {'right' if e == 'R' else 'left'}", _cell(H[q], e, 330, 432, 420, kind)) for kind, q in rows for e in "RL"], w=432, h=420, cols=6)
    if name == "turns":
        sheet(out, [(f"{q}, {'right' if e == 'R' else 'left'}, {d}", _cell(H[q].around(d), e, 262, 320, 330, kind)) for q, e, kind in (("relaxed", "R", "skin"), ("point", "L", "skin"), ("spread", "L", "skin"), ("relaxed", "L", "glove"), ("point", "R", "glove"), ("spread", "R", "glove")) for d in range(0, 360, 45)], w=320, h=330, cols=8)
    if name == "holds":
        sheet(out, [(f"{q}, right, {d}", _cell(H[q].around(d), "R", 225, 320, 330, kind, True)) for q, kind in (("hold", "skin"), ("hold", "glove"), ("pinch", "skin")) for d in range(0, 360, 45)], w=320, h=330, cols=8)
    if name == "bodies":
        sheet(out, [(q, _sleeves(r, 500, 600, 1.1)) for q, r in R.load().items()], w=500, h=600, cols=5)
