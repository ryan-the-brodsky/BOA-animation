"""The two people of the film, once. Every drawing of them takes its head and its clothes from here, so skin, line and face are the same in every shot.

Heads are drawn in millimetres: (0, 0) is the middle of the skull, crown at -113, chin at 113. Both are turned 25 degrees, that is why the
features lie to the right of the middle and the far eye is narrower. Bodies come from the drawing kit: trunk, arms and hands."""
import style

style.LOOKS["bakery"] = dict(
    ink="2b2027", line=1., second=0, rough=.10, wash=0, grain=0, shadow=("43305c", .30), shade=.95, shine=("fff4dc", .30),
    paint=dict(style.LOOKS["warm"]["paint"], skin="e8bd9b", skin2="d49b74", hair="9c9793", curls="4a3530", white="f7f1e6", iris="5b6b52", iris2="4b3226", lip="c9826e", blush="d98a72",
               apron="efe8dc", shirt="7f9cb5", rain="d9a640", hood="c08f34", tee="5d6472", flour="fbf6ea", sack="d8c4a0", band="8c4a45", dough="ecd9b4"))
style.S.use("bakery")

import math

import hands
import limbs
import numpy as np
import pen
import people
import skia as sk
from pen import *
from people import CAST, Person

CAST["mira"] = dict(skin="skin", hair="hair", style="bun", streak=None, jaw=0, chin=0, nose=1, brow=8, blush=.3, age=1, belly=14, wide=.96, arm=.90, hand=.84,
                    wear=dict(main="shirt", trim="shirt", cuff="shirt", top="apron", shirt="shirt", apron="apron", sleeve=1.12))
CAST["timo"] = dict(skin="skin2", hair="curls", style="bun", streak=None, jaw=0, chin=0, nose=1, brow=8, blush=.3, age=0, wide=1., arm=.86, hand=.82,
                    wear=dict(main="rain", trim="hood", cuff="shirt", top="jumper", shirt="tee", sleeve=2))
MM = .867                                                      # one millimetre of a head in the units of the kit's bodies


def pen_for(c, unit=1.):
    """Lines that stay thin: in a wide shot wider than the drawing says, in a close-up narrower. The lines of the kit are made for a larger pen.
    unit: how many units of this drawing are one unit of a body."""
    S.line = .54 * unit * (c.zoom * unit * MM) ** -.62


def soft(skin):
    return mix(skin, "ink", .55)


def eye(c, white, iris, color, lash, fold, narrow=1.):
    """White, iris, then the lines of the lid. In this order the tool can shut it."""
    with c.part("eye"):
        p = wash(c, white, "white")
        with inside(c, p):
            wash(c, shape(white).moved(0, -11), tone("white", -.8))        # the shadow of the lid
        with c.part("iris"):
            x, y, r = iris
            wash(c, ell(x, y, r * narrow + .6, r + .6), "ink")
            wash(c, ell(x, y, (r - .5) * narrow, r - .5), color)
            wash(c, ell(x, y + .2, r * .48 * narrow, r * .48), "1d1418")
            wash(c, ell(x - r * .34 * narrow, y - r * .40, r * .27 * narrow, r * .27), "fffaf0")
    with c.part("face"):
        ink(c, lash, 2.9, seed=3, taper=(.8, .5))
        ink(c, fold, 1.2, mix("skin", "ink", .62), seed=5)


def blots(c, spots, seed=0, a=.85):
    """Flour where it has hit: a ragged spot and some grains round it. spots: x, y, size."""
    for i, (x, y, r) in enumerate(spots):
        ring = [(x + math.cos(.7 * j) * r * (.62 + .6 * rnd(seed, i, j)), y + math.sin(.7 * j) * r * (.26 + .3 * rnd(seed, j, i))) for j in range(9)]
        wash(c, Shape(ring, None, True), "flour", a)
        for j in range(6):
            q, far = 6.28 * rnd(seed, i, j, 3), r * (1.2 + .7 * rnd(seed, i, j, 4))
            wash(c, ell(x + math.cos(q) * far, y + math.sin(q) * far * .6, r * (.05 + .07 * rnd(seed, i, j, 5))), "flour", a)


def dusted(c, shapes, a=.86):
    for v in shapes:
        wash(c, v, "flour", a)


def mira_head(c, flour=False):
    """Sixty, round face, short nose, heavy lids, two lines between the brows, grey hair in a knot."""
    c.head((0, -113), (38, 113), pen=1.7)
    line = soft("skin")
    skin = "52,-92 70,-62 77,-32 76,-15 73,0 79,17 82,37 80,61 71,86 56,104 38,113 18,111.5 -6,105 -32,92 -51,72 -59,47 -61,20 -62,-10 -60,-50 -40,-88 0,-104 z"
    with c.part("face"):
        form(c, "-60,-6 -70,-14 -81,-8 -83,12 -77,34 -67,48 -58,42 z", "skin", 1.5, 2, 6)
        ink(c, "-64,-4 -73,-6 -76,8 -71,26 -65,34", 1.1, line, 4)
        ink(c, "-66,6 -69,14 -66,22", 1.1, line, 6)
        p = wash(c, skin, "skin")
        with inside(c, p):
            wash(c, ell(-16, 36, 25, 13, -10), "blush", .17)
            wash(c, ell(68, 37, 12, 12), "blush", .17)
            if flour:                                          # it came from the right, so the ear side stays clean. Folds and lids stay skin
                dusted(c, ["-40,-74 -30,-34 -44,-8 -34,20 -46,44 -30,66 -38,84 -10,104 40,130! 110,120! 110,-110! -20,-110! z"])
                wash(c, "-20,14 0,19 16,17 24,10 18,20 0,24 -14,20 z", "skin", .75)
                wash(c, "15,36 6,48 2,63 -1,61 3,46 11,36 z", "skin", .75)
            wash(c, "60,-96 63,-62 68,-34 63,-18 70,2 69,20 66,38 69,58 60,80 49,97 30,107 -4,101 -34,86 -52,64 -70,80! 40,130! 110,120! 110,-96! z", tone("skin", -1), .8 if flour else 1.)
            wash(c, "25,30 34,38 45,39 53,31 53,38 45,44 32,43 z", tone("skin", -1))                       # under the nose
            wash(c, "27,77 38,80 48,76 45,83 36,85 29,82 z", tone("skin", -.8))
        ink(c, "75,-44 77,-31 76,-15 73,0 79,17 82,37 80,61 71,86 56,104 38,113 18,111.5 -6,105 -32,92 -51,72 -58,50", 1.9, seed=8, taper=(.3, .6))
    eye(c, "-14,2! -7,-3.4 3,-5.8 12,-3.4 19,3.4! 11,6.6 1,7.4 -8,5.6 z", (6, .2, 7.2), "iris", "-18.5,4.6 -14,1 -7,-3.7 3,-6.1 12.5,-3.6 19.5,3.8", "-18,-3 -9,-8.6 3,-11 13,-8.4 20,-3")
    eye(c, "47,3.4! 52,-2.8 59,-5.4 66,-3.6 70.5,1.4! 66,5.6 58,7 51,5.8 z", (60.5, .2, 7.2), "iris", "46,3.8 52,-3.1 59,-5.7 66,-3.9 72,2", "47,-4 53,-8.4 60,-10.4 68,-8.4", .78)
    with c.part("face"):
        for i, v in enumerate(("-7,6 1,8 11,7", "52,6.4 59,7.6 66,6", "31.5,-22 33,-16 32.5,-10", "39.5,-22 38.5,-16 39.5,-11", "17,36 7,48 3,63", "61,37 66,48 65,60", "28,78 37,80 46,77.5")):
            ink(c, v, 1.1, line, 9 + i)
        for i, v in enumerate(("-12,11 0,16 14,14 21,9", "50,14 58,15 67,11", "-21,4 -28,2 -33,3", "-20,7 -27,8 -31,11", "30,97 38,99 46,96")):
            ink(c, v, .95, line, 19 + i)
        ink(c, "45,-4 45.4,6 49,17 53.5,26 52,34 46,38 40,38", 1.7, seed=15, taper=(1, .4))                   # the nose: ridge and tip
        ink(c, "26,24 21.5,30 23.4,37 29,38", 1.4, seed=16)                                                  # its near wing
        wash(c, ell(34.4, 37.6, 4.2, 1.5, -6), "ink", .85)
        wash(c, "12,67 24,62.5 34,60 40,62 45,60 52,62.5 56,66 50,72 41,75 30,74.5 20,71.5 z", "lip", .34 if flour else .62)
    for i, b in enumerate(("24,-21! 12,-26.5 -4,-28 -22,-18! -5,-23.4 11,-21.6 23,-16.5! z", "47,-21! 55,-27 65,-27.5 75,-17! 66,-22.4 56,-22 48,-16.5! z")):
        with c.part("brow"):
            wash(c, b, "e9e2d8" if flour else "b1aba6")
            ink(c, shape(b).p[:4], .9, mix("hair", "ink", .6), 21 + i)
    with c.part("mouth"):
        ink(c, "10,66 21,66.4 33,65.8 40,67.6 47,65.6 58,65.2", 2., seed=24, taper=(.5, .5))
    with c.part("hair"):
        thin = mix("hair", "ink", .5)
        form(c, ell(-56, -124, 33, 28, -24), "hair", 1.9, 30, 14)
        ink(c, "-82,-126 -62,-142 -38,-138", 1., thin, 31)
        ink(c, "-76,-112 -56,-126 -30,-124", 1., thin, 32)
        q = form(c, "-57,10 -50,-22 -40,-50 -14,-70 18,-79 48,-75 66,-59 75,-34 82,-52 77,-80 58,-106 26,-122 -10,-124 -48,-110 -76,-80 -88,-40 -87,-8 -77,0 -68,-13 -61,-6 z", "hair", 1.9, 33, 0)
        with inside(c, q):
            wash(c, "82,-34 60,-66 44,-80 56,-92 70,-84 90,-60 z", tone("hair", -1))
            wash(c, "-90,-30 -70,-34 -60,-10 -52,14 -90,20 z", tone("hair", -1))
            if flour:
                dusted(c, ["-24,-60 -20,-84 6,-92 20,-110 44,-104 58,-112 90,-90! 90,-30! 60,-50! 20,-72! z", ell(-22, -98, 7, 4, -30), ell(-2, -108, 5, 3)], .7)
            for i, v in enumerate(("-44,-46 -58,-78 -56,-104", "-14,-70 -36,-94 -46,-108", "18,-79 -8,-104 -34,-114", "48,-75 24,-106 -14,-120", "-55,-10 -72,-46 -66,-92")):
                ink(c, v, 1.05, thin, 40 + i, (.4, 1))
            for i, v in enumerate(("-30,-62 -48,-88 -52,-104", "4,-77 -20,-100 -38,-112")):
                ink(c, v, 2.2, tone("hair", 1), 50 + i)
        if not flour:                                          # three fingers wiped the temple
            for i, (v, w) in enumerate((("38,-60 48,-56 57,-46", 5.), ("44,-68 55,-62 64,-50", 6.5), ("54,-73 63,-65 70,-54", 5.))):
                ink(c, v, w, "flour", 60 + i, (1, 1), .62)


def timo_head(c, flour=False):
    """Seventeen, dark curls wet from the rain, long neck. Drawn as if he looked to the right and then turned round by timo(), so the light comes from the right here."""
    c.head((0, -113), (35, 113), pen=1.6)
    line = soft("skin2")
    skin = "50,-92 68,-62 74,-36 73,-15 69,0 74.5,16 76,34 72,57 64,79 52,98 40,110 28,113 12,108 -10,96 -34,78 -50,58 -57,36 -60,10 -61,-40 -40,-88 0,-104 z"
    with c.part("face"):
        form(c, "-58,-8 -69,-16 -81,-10 -83,10 -76,32 -65,45 -56,38 z", "skin2", 1.5, 2, 6)
        ink(c, "-62,-5 -72,-7 -75,8 -70,24 -63,31", 1.1, line, 4)
        p = wash(c, skin, "skin2")
        with inside(c, p):
            wash(c, "-70,-60 -34,-40 -30,0 -36,28 -28,52 -6,76 14,92 30,104 34,120! -70,120! z", tone("skin2", -1))
            wash(c, "22,35 30,43 44,43 53,36 51,43 42,47 30,47 z", tone("skin2", -1))
            wash(c, ell(56, 34, 12, 9), "blush", .25)
            if flour:
                dusted(c, [ell(8, 34, 9, 5, -20), ell(62, 46, 6, 9, 20), ell(20, -46, 5, 3), ell(-4, 48, 4, 2.4)], .75)
        ink(c, "72,-44 74,-32 73,-15 69,0 74.5,16 76,34 72,57 64,79 52,98 40,110 28,113 12,108 -10,96 -34,78 -50,58 -56,42", 1.8, seed=8, taper=(.3, .6))
    eye(c, "-14,2! -8,-6 2,-9.5 12,-7 19,2.5! 12,6.6 2,8 -8,6 z", (5.5, -.8, 7.8), "iris2", "-17,4 -13,-1 -7,-6.6 3,-10 12.5,-7.4 19.5,2.6", "-13,-12 -2,-16 10,-14.5 18,-8")
    eye(c, "46,2.5! 51,-6 58,-9 65,-6.5 69,1! 65,6.4 58,7.8 50,6 z", (59.5, -.8, 7.8), "iris2", "45.5,2.8 51,-6.6 58,-9.6 65,-7 70.5,1", "48,-10 55,-14.5 63,-13", .78)
    with c.part("face"):
        for i, v in enumerate(("-6,7 2,9 11,7.6", "52,7.6 58,9 64,7.6", "29,80 37,82 45,79.6")):
            ink(c, v, 1.05, line, 9 + i)
        ink(c, "43,-7 43.6,7 48.6,21 54.6,32 52,39 44,42 39,42", 1.6, seed=15, taper=(1, .4))
        ink(c, "26,29 21.6,35 23.4,41 28,42", 1.3, seed=16)
        wash(c, ell(33, 41.6, 4, 1.4, -6), "ink", .85)
        wash(c, "14,69 26,65.6 35,63.4 40,65 45,63.6 51,65.6 55,68.6 49,74 41,76.6 31,76 21,73 z", "b9705c", .5)
    for b in ("25,-24! 13,-30 -3,-32 -20,-23! -4,-26.4 12,-24.6 24,-18.4! z", "46,-24! 54,-31 64,-32 73,-22! 65,-26.4 55,-25.4 47,-18.4! z"):
        with c.part("brow"):
            wash(c, b, "3a2a28")
    with c.part("mouth"):
        ink(c, "13,69.6 23,69.4 33,68.6 40,70 46,68.4 55,68.4", 1.9, seed=24, taper=(.5, .5))
    with c.part("hair"):
        q = form(c, "-55,6! -56,-16 -47,-30 -52,-46! -38,-42 -28,-56! -22,-46 -8,-62! 0,-48 14,-68! 22,-54 36,-70! 44,-58 56,-68! 64,-56 73,-40! 84,-60 78,-84 86,-96 70,-106 66,-122 46,-122 34,-136 14,-129 "
                 "-6,-139 -22,-127 -44,-130 -54,-114 -74,-108 -76,-90 -92,-76 -88,-56 -96,-40 -86,-24 -84,-8 -74,-2 -66,-16 -60,-8 z", "curls", 1.9, 33, 0)
        with inside(c, q):
            wash(c, "-100,-60 -76,-66 -66,-90 -46,-78 -52,-46 -56,-16 -50,10 -100,10 z", mix("curls", "ink", .45))
            for i, v in enumerate(("-28,-56 -44,-84 -36,-108", "-8,-62 -22,-90 -8,-116", "14,-68 4,-96 18,-120", "36,-70 28,-96 42,-114", "56,-68 56,-88 66,-104", "-52,-46 -70,-60 -72,-84")):
                ink(c, v, 1.2, mix("curls", "ink", .55), 40 + i, (.4, 1))
            for i, v in enumerate(("26,-78 22,-100 36,-122", "46,-78 48,-96 62,-110", "4,-76 -4,-100 6,-124")):
                ink(c, v, 2.6, tone("curls", .7), 50 + i)


class Body(Person):
    """A body of the kit with a neck, a collar and a head of our own. The kit's own head is a third larger."""
    skull = 14, -150, 4                                        # the middle of the skull seen from the pit of the neck, and its tilt

    def collar_shapes(self):
        raise NotImplementedError

    def collar(self):                                          # the kit cuts the sleeves along it
        return path(*self.collar_shapes())

    def under(self, c, head, **how):
        """Trunk, neck, collar, head. The arms come later: arms(c)."""
        x, y, tilt = self.skull
        with self.place(c):
            people._torso(c, self)
            self.neck(c, x, y)
            self.clothes(c)
            with at(c, x, y, MM, tilt):
                S.line *= 2.5
                head(c, **how)
                S.line /= 2.5

    def reach(self, c, *sides):
        """Only these arms. So one hand can lie on the table while the other hangs behind it."""
        for s in sides or self.does:
            limbs.arm(c, self, s, **self.does[s])
            self.tell_hand(c, limbs.pose(self, s, **self.does[s]))

    def tell_hand(self, c, q):
        """Tell the gate whose hand this is, which side of it we see, and where fingers and thumb point. The gate finds a thumb on the wrong side."""
        m = c.getTotalMatrix()
        turned = m.getScaleX() * m.getScaleY() < m.getSkewX() * m.getSkewY()                      # drawn in a mirror: his left is his right
        a = math.radians(q["angle"])
        way = lambda x, y: (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a))
        tx, ty = np.array(q["d"]["T"][-1]) - q["d"]["T"][0]
        c.hand({"left": "right", "right": "left"}[q["own"]] if turned else q["own"], "palm" if q["palm"] else "back", way(0, -1), way(tx * hands.mirrored(q["own"], q["palm"]), ty))

    def neck(self, c, x, y):
        near, far = x - 44 * MM, x + 27 * MM
        f = wash(c, Shape([(near, y + 40), (near + 1, y + 86), (near - 8, -32), (-62, 6), (0, 52), (60, 8), (far + 5, -26), (far, y + 92), (far, y + 40)], [1, 0, 0, 1, 0, 1, 0, 0, 1], True), self.skin)
        with inside(c, f):                                     # the shadow of the chin
            wash(c, Shape([(near - 20, y + 60), (near + 20, y + 96), (x + 6, y + 124), (x + 22, y + 138), (far + 40, y + 122), (far + 40, y + 30), (near - 20, y + 30)], [1, 0, 0, 0, 1, 1, 1], True), tone(self.skin, -1))
        ink(c, [(near, y + 60), (near + 1, y + 86), (near - 8, -32), (-60, 4)], 4.4, seed=3, taper=(.2, .3))
        ink(c, [(far, y + 92), (far + 4, -28), (56, 6)], 4.4, seed=4, taper=(.2, .3))

    def clothes(self, c):
        raise NotImplementedError


class Mira(Body):
    skull = 14, -140, 4

    def collar_shapes(self):
        return [Shape([(-42, -28), (-62, -4), (-48, 42), (2, 26), (-22, 2)], [1, 0, 1, 1, 0], True), Shape([(46, -26), (66, 0), (54, 44), (6, 26), (30, 4)], [1, 0, 1, 1, 0], True)]

    def clothes(self, c):
        ink(c, [(-8, 6), (0, 28)], 2.6, soft(self.skin), 5)
        for i, v in enumerate(self.collar_shapes()):
            form(c, v, "shirt", 4.4, 3 + 2 * i, 9)


class Timo(Body):
    """A rain jacket with its hood down, half open over a grey shirt."""
    skull = 15, -152, 3

    def collar_shapes(self):
        return [Shape([(-40, -44), (-74, -24), (-92, 14), (-70, 48), (-20, 78), (-4, 66), (-30, 26), (-38, -8)], [1, 0, 0, 0, 1, 1, 0, 0], True), Shape([(44, -42), (72, -22), (86, 14), (66, 48), (22, 78), (8, 66), (32, 26), (40, -8)], [1, 0, 0, 0, 1, 1, 0, 0], True)]

    def clothes(self, c):
        with inside(c, Shape([(-60, -10), (60, -10), (30, 40), (4, 76), (-30, 40)], [1, 1, 0, 1, 0], True)):
            wash(c, box(-80, 26, 160, 70), "tee")
            ink(c, "-46,30 -20,36 4,38 26,36 48,30", 3, "ink", 7, (.1, .1))
        for i, v in enumerate(self.collar_shapes()):
            form(c, v, "hood", 4.4, 13 + 2 * i, 12)
        fold = mix("hood", "ink", .5)
        ink(c, "-46,-20 -62,8 -50,34 -26,54", 2.4, fold, 17)
        ink(c, "50,-18 62,8 50,34 30,54", 2.4, fold, 18)
        ink(c, [(4, 76), (12, 180), (16, 330), (14, 620)], 3.4, "ink", 19, (.1, .3))            # the zip
        ink(c, [(14, 84), (21, 182), (25, 330), (23, 620)], 2.2, mix("rain", "ink", .5), 20, (.1, .3))
        wash(c, box(4, 78, 14, 17, 3), "ddd6c8")
        for v in ("-22,70 -24,110 -20,150", "28,70 32,104 30,138"):                               # its strings
            ink(c, v, 4.6, "f1e9da", 21, (.1, .1))
        for s in (-1, 1):                                                                        # pockets
            ink(c, [(s * 62 + 16, 330), (s * 92 + 16, 420)], 4, mix("rain", "ink", .6), 24 + s)


def dough(c, x, y):
    """A lump of dough on the table, pressed in where the hands lie."""
    with at(c, x, y):
        wash(c, ell(14, 26, 190, 26), S.shadow[0], .32)
        form(c, "-176,18 -168,-26 -128,-52 -86,-46 -40,-64 8,-58 60,-66 104,-46 148,-50 182,-22 184,16 150,34 40,42 -90,40 -150,34 z", "dough", 4.4, 71, 20)
        ink(c, "-34,-28 0,-20 30,-30", 2.6, mix("dough", "ink", .5), 72)
