"""The bakery, an hour before dawn. Three layers: the street behind the window, the room, the long table in front.

One head is 300 points high here. So the table is 0.88 m high and the window 0.6 m wide: every measure of the room comes from this one number."""
from cast import *

SIZE = 3840, 2160
HEAD = 300
LAYERS = [("street", 2.4), ("room", 1.25), ("table", .92)]
LEDGES = dict(table=["table", [120, 3720], [1600, 1760]], sill=["room", [1560, 2380], [1086, 1112]])
SINGLES = dict(lamp=["room", 1790, 0, 2130, 232])              # what stands alone on the wall and could grow out of a head
LIGHT = dict(warm="ffe9c4", cold="b3addb", angle=52, strength=.62, shadow="33243a")
EFFECTS = [dict(effect="rain", layer="street", area=[1420, 200, 2520, 1200], amount=60, alpha=.55), dict(effect="sparks", layer="room", at=[500, 1230], size=1.5, amount=5)]
UNIT = HEAD / 196                                              # one unit of a body in this painting
WALL, WOOD, LINE = "a99d8b", "8a6248", "4b3a3d"
HOLE = 1560, 330, 820, 740                                     # the window


def lines(c, k=.8):
    pen_for(c, UNIT * k)


def street(c, state):
    lines(c)
    wash(c, box(0, 0, 3840, 2160), "26314f")
    wash(c, box(1300, 760, 1400, 900), "1c2440")
    for x, w, y, gable in ((1330, 350, 520, 90), (1690, 300, 430, 120), (2000, 330, 560, 70), (2340, 360, 470, 110)):       # the houses opposite
        wash(c, Shape([(x, 1300), (x, y), (x + w / 2, y - gable), (x + w, y), (x + w, 1300)], [1] * 5, True), "1f2a48")
        wash(c, Shape([(x - 14, y + 8), (x + w / 2, y - gable - 10), (x + w + 14, y + 8), (x + w + 14, y + 26), (x + w / 2, y - gable + 14), (x - 14, y + 26)], [1] * 6, True), "151c33")
        for i in range(2):
            for j in range(3):
                lit = (x, i, j) in ((2000, 1, 1), (2340, 0, 2))
                wash(c, box(x + 54 + i * (w - 170), y + 60 + j * 170, 62, 92, 4), "f3c56e" if lit else "2c3a5e")
    wash(c, box(1300, 1010, 1400, 400), "2b3654")
    glow(c, 1770, 770, 330, "f6cf86", .5)
    wash(c, box(1762, 770, 14, 460), "10162a")                 # a street lamp
    wash(c, Shape([(1732, 770), (1746, 720), (1794, 720), (1808, 770)], [1] * 4, True), "10162a")
    wash(c, ell(1770, 776, 27, 13), "ffe9b0")


def bricks(c, x0, y0, x1, y1, w, h, seed):
    """Not every brick: a few of them tell the eye the rest."""
    for r in range(int((y1 - y0) / h)):
        for i in range(-1, int((x1 - x0) / w) + 1):
            x, y = x0 + (i + .5 * (r % 2)) * w, y0 + r * h
            v = rnd(seed, r, i)
            if v < .42:
                wash(c, box(x + 6, y + 6, w - 12, h - 12, 7), tone("a3604a", (v - .2) * 2.2))
    for r in range(1, int((y1 - y0) / h)):
        if r % 2:
            ink(c, [(x0 + w * rnd(seed, r), y0 + r * h), (x0 + w * (1.6 + rnd(seed, r, 1)), y0 + r * h + 2)], 2.2, mix("a3604a", "ink", .45), seed + r, (.6, .6))


def oven(c):
    x0, x1, top = 70, 950, 520
    wash(c, box(x0 + 330, -10, 200, top + 40), tone("a3604a", -.55))
    ink(c, [(x0 + 330, -10), (x0 + 330, top)], 3.4, LINE, 3)
    ink(c, [(x0 + 530, -10), (x0 + 530, top)], 3.4, LINE, 4)
    body = Shape([(x0, 1700), (x0, top + 150), (x0 + 60, top + 40), (x0 + 200, top), (x1 - 200, top), (x1 - 60, top + 40), (x1, top + 150), (x1, 1700)], [1, 0, 0, 0, 0, 0, 0, 1], True)
    p = form(c, body, "a3604a", 3.6, 5, 90, line=LINE)
    with inside(c, p):
        bricks(c, x0, top + 10, x1, 1700, 118, 58, 11)
    mid, floor = (x0 + x1) / 2, 1290
    arch = lambda g: Shape([(mid - 280 - g, floor + g * .4), (mid - 276 - g, floor - 130), (mid - 190 - g * .7, floor - 270 - g * .7), (mid, floor - 322 - g), (mid + 190 + g * .7, floor - 270 - g * .7), (mid + 276 + g, floor - 130), (mid + 280 + g, floor + g * .4)],
                           [1, 0, 0, 0, 0, 0, 1], True)
    form(c, arch(56), "7b4a3d", 3.4, 6, 20, line=LINE)
    for i in range(9):                                         # the stones of the arch
        a = math.pi * (1.06 + .11 * i)
        ink(c, [(mid + 284 * math.cos(a), floor - 60 + 262 * math.sin(a)), (mid + 334 * math.cos(a), floor - 60 + 318 * math.sin(a))], 2.6, LINE, 20 + i, (.1, .1))
    q = wash(c, arch(0), "2c1a1f")
    with inside(c, q):
        wash(c, ell(mid, floor + 20, 300, 190), "7e2c20")
        wash(c, ell(mid, floor + 30, 250, 130), "d2542b")
        wash(c, ell(mid, floor + 40, 190, 92), "f49a3f")
        for x, h, w in ((-150, 90, 38), (-92, 150, 46), (-20, 190, 56), (62, 142, 46), (126, 100, 40)):       # flames, held
            wash(c, Shape([(mid + x - w, floor + 10), (mid + x - w * .5, floor - h * .5), (mid + x + w * .12, floor - h), (mid + x + w * .5, floor - h * .42), (mid + x + w, floor + 10)], [1, 0, 1, 0, 1], True), "f9b64e")
            wash(c, Shape([(mid + x - w * .5, floor + 10), (mid + x - w * .2, floor - h * .3), (mid + x + w * .08, floor - h * .58), (mid + x + w * .3, floor - h * .26), (mid + x + w * .5, floor + 10)], [1, 0, 1, 0, 1], True), "ffe9a6")
        wash(c, box(mid - 300, floor - 10, 600, 40), "3a2226")
    form(c, box(mid - 350, floor + 2, 700, 46, 8), "8f8378", 3.4, 7, 14, line=LINE)
    glow(c, mid, floor - 40, 640, "ff9c4a", .34)


def loaf(c, x, y, w, seed, color="c98a4d"):
    """A loaf from the side, three cuts on top."""
    h = w * .52
    form(c, Shape([(x - w / 2, y - 4), (x - w * .49, y - h * .5), (x - w * .3, y - h * .93), (x, y - h), (x + w * .3, y - h * .92), (x + w * .49, y - h * .5), (x + w / 2, y - 4), (x, y + 3)], [1, 0, 0, 0, 0, 0, 1, 0], True), color, 3, seed, h * .32, line=LINE)
    for i in (-1, 0, 1):
        ink(c, [(x + i * w * .22 - w * .06, y - h * .55), (x + i * w * .22 + w * .02, y - h * .74), (x + i * w * .22 + w * .09, y - h * .84)], 9, "ecd2a0", seed + i, (.7, .7))


def shelf(c, y, row):
    wash(c, box(2960, y + 34, 820, 60), tone(WALL, -.9), .8)
    for i, (x, w, what) in enumerate(row):
        if what == "jar":
            form(c, box(x - w / 2, y - w * 1.5, w, w * 1.5, 16), "b9c3b4", 3, 60 + i, w * .3, line=LINE)
            wash(c, box(x - w / 2 + 8, y - w * .95, w - 16, w * .9, 10), "e9dcc2")
            form(c, box(x - w * .56, y - w * 1.66, w * 1.12, w * .24, 8), WOOD, 3, 63 + i, 6, line=LINE)
        else:
            loaf(c, x, y, w, 40 + i + int(y), what)
    form(c, box(2930, y, 860, 34, 4), WOOD, 3.2, int(y), 9, line=LINE)
    for x in (3030, 3690):
        form(c, Shape([(x - 14, y + 34), (x + 14, y + 34), (x + 14, y + 130), (x - 6, y + 80)], [1, 1, 1, 0], True), WOOD, 2.8, int(x), 7, line=LINE)


def room(c, state):
    lines(c)
    x, y, w, h = HOLE
    c.save()
    c.clipPath(path(box(x, y, w, h)), sk.ClipOp.kDifference, True)
    wash(c, box(0, 0, 3840, 2160), WALL)
    wash(c, Shape([(1240, -20), (2680, -20), (3500, 1240), (420, 1240)], [1] * 4, True), tone(WALL, .8), .75)       # the light of the lamp, in two steps
    wash(c, Shape([(1560, -20), (2360, -20), (2900, 1240), (1020, 1240)], [1] * 4, True), tone(WALL, 1.6), .7)
    wash(c, box(0, 1240, 3840, 920), "76604f")
    for i in range(25):                                        # boards
        ink(c, [(i * 160 + 30, 1262), (i * 160 + 30, 2160)], 2.6, mix("76604f", "ink", .5), 100 + i, (.1, .1))
    form(c, box(-20, 1214, 3880, 44), WOOD, 3, 99, 12, line=LINE)
    c.restore()
    c.save()
    c.clipPath(path(box(x - 60, y - 60, w + 120, h + 160)), sk.ClipOp.kIntersect, True)
    for a, b, d, e in ((x - 44, y - 44, w + 88, 48), (x - 44, y - 44, 48, h + 60), (x + w - 4, y - 44, 48, h + 60), (x + w / 2 - 15, y, 30, h), (x, y + h * .40, w, 24)):
        form(c, box(a, b, d, e, 3), "d9cdb8", 3, int(a + b), 9, line=LINE)
    c.restore()
    form(c, box(x - 90, y + h, w + 180, 48, 6), "d9cdb8", 3.2, 140, 14, line=LINE)
    wash(c, box(x - 60, y + h + 48, w + 120, 26), tone(WALL, -1), .8)
    oven(c)
    shelf(c, 640, ((3080, 210, "c98a4d"), (3310, 220, "b97a40"), (3560, 96, "jar"), (3690, 84, "jar")))
    shelf(c, 980, ((3060, 96, "jar"), (3270, 230, "b97a40"), (3520, 220, "c98a4d")))
    ink(c, [(1960, -10), (1960, 80)], 5, LINE, 150, (0, 0))    # the lamp
    form(c, Shape([(1916, 74), (2004, 74), (2020, 102), (2112, 188), (2124, 214), (1796, 214), (1808, 188), (1900, 102)], [1, 1, 0, 0, 1, 1, 0, 0], True), "4f7468", 3.4, 151, 26, line=LINE)
    wash(c, ell(1960, 214, 160, 17), "fff3cf")
    ink(c, [(1796, 214), (1960, 231), (2124, 214)], 3, LINE, 152, (.1, .1))
    glow(c, 1960, 230, 780, "ffe2a6", .36)


def table(c, state):
    lines(c, .92)
    top = Shape([(-60, 1560), (3900, 1560), (3900, 1812), (-60, 1812)], [1] * 4, True)
    p = wash(c, top, "b98f63")
    with inside(c, p):
        wash(c, box(-60, 1560, 3960, 20), tone("b98f63", 1))
        for i, y in enumerate((1624, 1686, 1748)):
            ink(c, [(-60, y), (1300, y + 5 * (i - 1)), (2600, y - 3), (3900, y + 2)], 2.4, mix("b98f63", "ink", .35), 160 + i, (0, 0))
        for i in range(9):
            x, y = 200 + i * 420 + 160 * rnd(9, i), 1600 + 180 * rnd(8, i)
            ink(c, [(x, y), (x + 70, y - 6), (x + 170, y + 3)], 2, mix("b98f63", "ink", .3), 170 + i)
        for a, b, r in ((1290, 1690, 330), (960, 1726, 90), (1660, 1650, 70)):                                  # flour where she works
            wash(c, ell(a, b, r, r * .22), "flour", .5)
            wash(c, ell(a - 20, b + 4, r * .7, r * .13), "flour", .5)
        if state.get("flour"):                                 # and flour where the sack has landed
            for a, b, r, k in ((2150, 1690, 640, .55), (2120, 1700, 480, .6), (1640, 1640, 120, .5), (2990, 1650, 110, .5), (1180, 1770, 90, .4)):
                wash(c, ell(a, b, r, r * .19), "flour", k)
    ink(c, [(-60, 1560), (3900, 1560)], 3.6, LINE, 180, (0, 0))
    form(c, box(-60, 1812, 3960, 86), "94694a", 3.8, 181, 0, line=LINE)
    wash(c, box(-60, 1866, 3960, 32), tone("94694a", -1), .7)
    wash(c, box(-60, 1898, 3960, 400), "3b2c30")
    for x in (150, 3560):
        form(c, box(x, 1898, 130, 400), "7b563f", 3.4, int(x), 30, line=LINE)
    bowl(c, 640, 1720)
    tray(c, 3280, 1716)


def bowl(c, x, y):
    wash(c, ell(x + 26, y + 4, 196, 24), S.shadow[0], .34)
    form(c, Shape([(x - 180, y - 128), (x - 158, y - 50), (x - 96, y), (x, y + 8), (x + 96, y), (x + 158, y - 50), (x + 180, y - 128)], [1, 0, 0, 0, 0, 0, 1], True), "e4dccb", 3.8, 190, 46, line=LINE)
    ink(c, [(x - 170, y - 92), (x, y - 70), (x + 170, y - 92)], 7, "6f8fa8", 191, (.1, .1))
    form(c, ell(x, y - 128, 181, 26), "cfc5b2", 3.4, 192, 0, line=LINE)
    wash(c, ell(x, y - 124, 158, 18), "flour")
    ink(c, [(x + 40, y - 128), (x + 120, y - 230), (x + 176, y - 300)], 20, LINE, 193, (0, .1))                 # a wooden spoon
    ink(c, [(x + 40, y - 128), (x + 120, y - 230), (x + 175, y - 298)], 14, WOOD, 194, (0, .1))


def tray(c, x, y):
    wash(c, ell(x + 20, y + 12, 400, 24), S.shadow[0], .34)
    form(c, Shape([(x - 370, y - 14), (x + 370, y - 14), (x + 352, y + 14), (x - 352, y + 14)], [1] * 4, True), "8f9698", 3.4, 200, 8, line=LINE)
    for i in range(4):
        q = x - 264 + i * 176
        form(c, Shape([(q - 78, y - 14), (q - 74, y - 56), (q - 36, y - 82), (q + 8, y - 86), (q + 52, y - 74), (q + 78, y - 40), (q + 78, y - 14)], [1, 0, 0, 0, 0, 0, 1], True), "dough", 3, 201 + i, 22, line=LINE)
        ink(c, [(q - 28, y - 58), (q, y - 70), (q + 30, y - 66)], 2.4, mix("dough", "ink", .5), 206 + i)
