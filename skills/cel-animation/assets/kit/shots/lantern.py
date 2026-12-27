"""The first shot of the demo: somebody walks through the picture, stops, turns round and looks up. Copy it when you need a walk.

The feet, the footprints, the light and the sound all read one plan, COMING. Change `to` or the kind of walk, and everything follows."""
from demo import flakes
from film import shot
from pen import *
from pen import W, H
from timing import twos, span, lerp
from walk import Walk

GROUND = 962
ROUND = (1840, 232, 92)                                       # the round window under the roof: the light he looks at
COMING = Walk(x=30, ground=GROUND, k=.42, start=-26).go(1370).stay(6).turn("back")           # he is on his way before the shot begins
LOOKS = COMING.end + 2                                        # the frame on which he lifts his head
WARM = dict(top="coat", main="check", trim="wool2", cuff="coat", sleeve=2, low="stone")


def lane(c):
    """The street from close by, 2600 wide: a low house, far roofs, her house with the round window, the clock tower."""
    wash(c, box(-60, -60, 2800, H + 120), "night2")
    wash(c, "-60,300 400,230 900,290 1500,220 2100,300 2760,240! 2760,1200! -60,1200! z", "night")
    for i in range(30):
        c.drawCircle(rnd(i, 21) * 2600, rnd(i, 22) * 260, 1.6 + 2.2 * rnd(i, 23), solid("snow", .55))
    for i, (x, t) in enumerate(((520, 620), (760, 560), (1010, 640), (1230, 590))):
        wash(c, Shape([(x, t), (x + 150, t - 120), (x + 300, t), (x + 300, 1200), (x, 1200)], [1] * 5, True), mix("night", "roof", .6))
        ink(c, Shape([(x - 6, t + 4), (x + 150, t - 120), (x + 306, t + 4)], [1] * 3), 14, mix("snow", "night", .35), 60 + i, (.3, .3), second=0)
    form(c, "2330,-60! 2660,-60! 2660,1100! 2330,1100! z", "stone", 5, 11, 60)               # the clock tower: ten past four
    form(c, ell(2470, 236, 96), "lamp", 6, 14, 0)
    wash(c, ell(2470, 236, 96), "snow", .55)
    outline(c, ell(2470, 236, 100), 10, "ink", 14)
    for i in range(12):
        u = np.array((math.sin(i * math.pi / 6), -math.cos(i * math.pi / 6)))
        ink(c, [(2470, 236) + u * (70 if i % 3 else 60), (2470, 236) + u * 84], 7 if i % 3 else 10, "ink", i, (0, 0), second=0)
    for a, n, w in ((4 / 12 + 10 / 720, 44, 13), (10 / 60, 70, 8)):
        a *= 2 * math.pi
        ink(c, [(2470 - 10 * math.sin(a), 236 + 10 * math.cos(a)), (2470 + n * math.sin(a), 236 - n * math.cos(a))], w / S.line ** .5, "ink", 3, (0, .3), second=0)
    form(c, box(-60, 430, 520, 700), "wall2", 5.5, 20, 50)                                   # the low house on the left
    form(c, "-80,440! -80,150! 120,150 490,440! 500,476! -80,476! z", "roof", 5, 21, 20)
    form(c, "-80,150! 130,134 330,280 506,444! 420,410 250,276 100,196 -80,200! z", "snow", 4.6, 22, 14)
    for i, x in enumerate((60, 260)):
        form(c, box(x, 560, 100, 150), "night2", 4, 23 + i, 0)
        ink(c, [(x + 50, 564), (x + 50, 706)], 5, "wall", 25 + i, second=0)
        ink(c, [(x - 14, 716), (x + 114, 716)], 17, "snow", 27 + i, (.2, .2), second=0)
    form(c, "1530,-60! 2150,-60! 2170,1100! 1516,1100! z", "wall2", 5.5, 40, 80)             # her house. It goes on above the picture
    for i, (x, y) in enumerate(((1610, 520), (1950, 520))):
        form(c, box(x, y, 118, 180), "night2", 4.4, 45 + i, 0)
        ink(c, [(x + 59, y + 4), (x + 59, y + 176)], 5, "wall", 47 + i, second=0)
        ink(c, [(x - 14, y + 188), (x + 132, y + 188)], 18, "snow", 49 + i, (.2, .2), second=0)
    form(c, "1778,1000! 1778,720! 1800,690 1846,680 1892,690 1914,720! 1914,1000! z", "wood2", 5, 61, 16)      # the door
    ink(c, [(1846, 690), (1846, 930)], 3.4, "ink", 62, second=0)
    form(c, ell(1866, 826, 8), "brass", 3, 63, 3)
    x, y, r = ROUND
    glow(c, x, y, r * 4.4, "glow", .55)
    form(c, ell(x, y, r + 19), "wood", 6, 50, 13)
    form(c, ell(x, y, r), "lamp", 5, 51, 0)
    with inside(c, ell(x, y, r)):                             # she sits there, not looking out
        glow(c, x - 30, y - 38, r * .8, "white", .7)
        dark = mix("glow", "ink", .72)
        wash(c, ell(x + 36, y + 2, 25, 31), dark)
        wash(c, ell(x + 46, y - 34, 15, 13), dark)            # her bun
        wash(c, Shape([(x - 18, y + 110), (x - 14, y + 58), (x + 24, y + 40), (x + 26, y + 20), (x + 48, y + 20), (x + 52, y + 40), (x + 88, y + 56), (x + 96, y + 110)], None, True), dark)
        ink(c, [(x - 14, y - r), (x - 14, y + r)], 8, "wood2", 52, (0, 0), second=0)
        ink(c, [(x - r, y + 14), (x + r, y + 14)], 8, "wood2", 53, (0, 0), second=0)
    ink(c, [(x - r - 16, y + r + 18), (x, y + r + 30), (x + r + 16, y + r + 18)], 20, "snow", 54, (.3, .3), second=0)
    form(c, "-80,900 300,884 800,904 1300,886 1900,900 2740,880! 2740,1200! -80,1200! z", "snow", 5, 55, 0)
    wash(c, "-80,1030 500,1010 1100,1036 1800,1012 2740,1034! 2740,1200! -80,1200! z", tone("snow", -.4))


def lantern(c, sway=0.):
    """A lantern on its ring, upright, with (0, 0) in the fist that holds it."""
    with at(c, turn=sway):
        ink(c, "-30,62 -26,14 0,-4 26,14 30,62", 6, "ink", 1, (.2, .2), second=0)
        form(c, "-34,62! -16,42 16,42 34,62! z", "steel", 4.4, 2, 7)
        form(c, box(-31, 62, 62, 74), "lamp", 4.4, 3, 0)
        glow(c, 0, 104, 40, "white", .9)
        ink(c, [(-11, 64), (-11, 134)], 3.4, "ink", 4, (0, 0), second=0)
        ink(c, [(11, 64), (11, 134)], 3.4, "ink", 5, (0, 0), second=0)
        form(c, "-38,136! 38,136! 34,156! -34,156! z", "steel", 4.4, 6, 7)


def prints(c, t):
    """The trail behind him: each foot leaves one print, where it stood."""
    old = [(30 - 181 * i, GROUND - 4 * (i % 2), "right", "") for i in range(1, 4)]
    for x, y, face, own in old + COMING.prints(t):
        d = 12 if face == "right" else 0
        c.drawPath(path(ell(x + d, y + 1, 30, 7)), solid(mix("snow", "night", .55), .9))
        c.drawPath(path(ell(x + d + 3, y + 4, 26, 4)), solid(mix("snow", "night", .25), .9))


@shot("lantern", 126, "Somebody else is still awake", "A man on his way home sees the only other light in the street",
      cues=dict(stops=COMING.steps[7][0], turns=COMING.end - 12, looks=LOOKS), alive="snow falls and the camera goes along")
def lantern_shot(c, f):
    t = twos(f)
    pan = span(f, 0, COMING.end - 8, lambda u: u * (1.5 - .5 * u * u))                       # steady at first, then it comes to rest
    with camera(c, lerp(960, 1645, pan), H / 2):
        plate(c, "lane", lane, w=2620)
        prints(c, t)
        up = span(t, LOOKS, LOOKS + 12)
        p = COMING.person("teo", t, wear=WARM, look=(.3, .3), nod=-up, **({"turn": lerp(0, .42, up)} if t >= COMING.end else {}))
        hand = "near" if p.dir else "R"                       # his right hand carries the lantern, whichever way he stands
        low = span(t, COMING.end - 22, COMING.end - 13)       # he stands still: the arm comes down
        sway = 7 * math.sin(t / 12 * math.pi) * (t < COMING.end - 14)
        p.arm(hand, "fist", swing=(lerp(26, 16, low), lerp(80, 34, low)) if p.dir else (13, 30), held=lambda c: lantern(c, sway))
        x, y = p.grip(hand)
        y += 104 * p.k
        glow(c, x, y, 420, "glow", .62)                       # the light goes along with him: on the walls …
        with at(c, x, GROUND + 14, sx=1):
            c.scale(1, .22)
            glow(c, 0, 0, 430, "glow", .7)                    # … and on the snow
        p.draw(c)
        for q in p.legs.values():                             # he sinks in a little
            if q["on"]:
                d = 12 if q["face"] == "right" else 0
                wash(c, ell(q["A"][0] + d, q["ground"] + 5, 31, 5.5), mix("snow", "night", .10))
        glow(c, x, y, 150, "glow", .5)
    flakes(c, f, 46, 5, 5, seed=1)
    flakes(c, f, 18, 11, 9, seed=2)
    grade(c, S.shadow[0], .10, 0, 0, 500)
