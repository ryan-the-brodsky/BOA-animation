"""A small film in four shots, made to be copied.   python look.py out.jpg w=480 cols=6 0:326:12

The story in one sentence: at ten past four on a winter night a woman who has given up on her seeds sees one move, and dares to touch it.

  lantern  WHO ELSE: a man on his way home looks up at the only other light. (This shot is in lantern.py: copy it for a walk.)
  street   WHERE and WHEN: snow, a clock, one lit window. The camera goes towards the window.
  sprout   WHAT HAPPENS: she puts down her cup, sees the shoot, reaches with her whole arm and touches it.
  smile    WHAT IT MEANS: she takes the hand to her heart, and the picture holds.

The cut from street to sprout carries a shape and a colour: the round yellow window becomes the round yellow lamp, same place, same size (LAMP)."""
from film import shot
from pen import *
from pen import W, H
from people import Person
from timing import twos, span, keys, hold, spring, blink, lerp, fast_in, slow_in

LAMP = (500, 290, 118)                                        # x, y, radius of the lamp in the room, and of the window at the end of the first shot
TABLE = 800                                                   # the back edge of the table
POT = (500, 880)                                              # where the pot stands
SHOOT = (500, 768, 1.2)                                       # where the shoot leaves the soil, and its size

# ------------------------------------------------------------------ things
def flakes(c, f, n, size, speed, area=(0, 0, W, H), seed=0):
    """Falling snow. Every flake has its own place and speed, worked out from its number, never from chance."""
    x0, y0, w, h = area
    for i in range(n):
        v = speed * (.7 + .6 * rnd(seed, i, 1))
        x = x0 + (rnd(seed, i, 2) * w + 14 * math.sin(f / 17 + i) - f * v * .22) % w
        y = y0 + (rnd(seed, i, 3) * h + f * v) % h
        c.drawCircle(x, y, size * (.5 + .7 * rnd(seed, i, 4)), solid("snow", .9))


def sprout(c, x, y, grow, open_=0., sway=0.):
    """The shoot. (x, y) is where it leaves the soil. grow 0 … 1 lifts it, open_ 0 … 1 unfolds the second leaf, sway bends it, in degrees."""
    with at(c, x, y, turn=sway * .5):
        h = 10 + 170 * grow
        if grow < .05:
            return
        tip = np.array((-6 + sway * .6, -h))
        ink(c, [(4, 6), (12, -h * .45), tip], 13, "ink", 1, (0, .2), second=0)
        ink(c, [(4, 6), (12, -h * .45), tip], 7.5 / S.line, "leaf", 1, (0, .2), second=0)
        leaf = "0,0! 24,-26 66,-34 104,-10! 66,12 26,14 z"
        wash(c, ell(4, 6, 17, 6), "soil")
        for side, big, turn in leaves(grow, open_):
            with at(c, *tip, big, turn=-turn * side + sway, sx=side):
                form(c, leaf, "leaf", 4.6 / big ** .5, 3, 12)
                ink(c, "6,-2 50,-12 92,-10", 2.8, tone("leaf", -1), 4, second=0)


def leaves(grow, open_):
    """Side, size and lift in degrees of the two leaves. The right one opens last."""
    return (1, (.40 + .50 * open_) * grow, 50 - 26 * open_), (-1, grow, 60 * (1 - grow) - 4)


def leaf_tip(x, y, k, grow, open_, sway):
    """The point of the right leaf in the picture, so that a finger can land on it and stay on it."""
    _, big, turn = leaves(grow, open_)[0]
    turn_ = lambda q, a: np.array((q[0] * math.cos(a) - q[1] * math.sin(a), q[0] * math.sin(a) + q[1] * math.cos(a)))
    q = np.array((-6 + sway * .6, -10 - 170 * grow)) + turn_((100 * big, -10 * big), math.radians(sway - turn))
    return tuple(np.array((x, y)) + k * turn_(q, math.radians(sway * .5)))


def pot(c, x, y, k=1., seed=0):
    """A clay pot with soil, standing on (x, y)."""
    with at(c, x, y, k):
        c.drawPath(path(ell(20, 0, 98, 17)), solid(S.shadow[0], .45))
        form(c, "-66,-92! 66,-92! 50,-2 0,6 -50,-2 z", "clay", 5, seed, 30)
        form(c, ell(0, -112, 76, 15), "soil", 4, seed + 1, 0)
        form(c, "-78,-114! -40,-101 0,-98 40,-101 78,-114! 74,-82! 0,-70 -74,-82! z", "clay", 5, seed + 2, 11)


def packet(c, x, y, k=1.):
    """The paper bag the seeds came in, lying on the table."""
    with at(c, x, y, k, -8):
        c.drawPath(path(box(-50, -26, 116, 76)), solid(S.shadow[0], .4))
        form(c, "-62,-40! 54,-44! 66,36! -56,40! z", "paper", 4.4, 1, 8)
        wash(c, "-59,-18 60,-22 62,4 -58,8 z", "check")
        for i in range(5):
            a = i * 2 * math.pi / 5
            wash(c, ell(26 + 9 * math.cos(a), -6 + 7 * math.sin(a), 6, 5), "lamp")


def cup(c, stands=True):
    """Her cup, upright, with (0, 0) in the middle of what the hand holds. stands: it throws a shadow on the table."""
    c.scale(1.15, 1.15)
    if stands:
        c.drawPath(path(ell(10, 52, 62, 14)), solid(S.shadow[0], .45))
    form(c, Shape([(40, -26), (74, -30), (78, 18), (40, 26), (40, 13), (60, 6), (60, -14), (40, -13)], [1, 0, 0, 1, 1, 0, 0, 1], True), "china", 4, 3, 6)
    form(c, "-46,-54! 46,-54! 41,50 0,59 -41,50 z", "china", 4.6, 1, 22)
    ink(c, "-45,-26 0,-18 44,-26", 9, "check", 5, (0, 0), second=0)
    form(c, ell(0, -54, 46, 10), "soil", 4, 2, 0)


# ------------------------------------------------------------------ places. Scenery that does not move goes into a plate: painted once, laid down in every frame
WINDOW = (742, 452, 60)                                       # the round window in the street


def house(c, x, w, top, roof, color, seed):
    """One dark house front with snow on its roof."""
    form(c, box(x, top, w, 900), color, 5, seed, 40)
    p = [(x - 26, top + 10), (x + w * .5, top - roof), (x + w + 26, top + 10)]
    form(c, Shape(p + [(x + w + 20, top + 40), (x - 20, top + 40)], [1] * 5, True), "roof", 5, seed + 1, 20)
    form(c, Shape([(x - 34, top + 18), (x + w * .24, top - roof * .52), (x + w * .5, top - roof - 26), (x + w * .76, top - roof * .52), (x + w + 34, top + 18), (x + w * .80, top - roof * .22), (x + w * .5, top - roof + 24), (x + w * .22, top - roof * .20)],
                  [1, 0, 0, 0, 1, 0, 0, 0], True), "snow", 4.5, seed + 2, 12)
    for i in range(2):                                        # windows, all dark: everybody sleeps
        for j in range(3):
            a, b = x + w * (.2 + .38 * i), top + 110 + 170 * j
            form(c, box(a, b, w * .22, 92), "night2", 3.6, seed + 5 + i + j, 0)
            ink(c, [(a - 6, b + 95), (a + w * .22 + 6, b + 95)], 11, "snow", seed + 9 + i + j, (.2, .2), second=0)


def street_set(c):
    wash(c, box(-60, -60, W + 120, H + 120), "night2")
    wash(c, "-60,420 300,330 700,380 1200,300 1700,370 2000,330! 2000,1200! -60,1200! z", "night")
    for i in range(26):                                       # stars, few and uneven
        c.drawCircle(rnd(i, 1) * W, rnd(i, 2) * 330, 1.6 + 2.2 * rnd(i, 3), solid("snow", .55))
    peak = lambda *p: Shape(p, [1] * len(p))
    for i, (x, t) in enumerate(((-40, 560), (170, 610), (930, 590), (1130, 560), (1420, 600), (1640, 570))):        # far roofs: one dark shape with a white edge
        wash(c, Shape([(x, t), (x + 130, t - 100), (x + 260, t), (x + 260, 1200), (x, 1200)], [1] * 5, True), mix("night", "roof", .6))
        ink(c, peak((x - 6, t + 4), (x + 130, t - 100), (x + 266, t + 4)), 13, mix("snow", "night", .35), 60 + i, (.3, .3), second=0)
    # the clock tower: ten past four
    form(c, box(1290, 330, 220, 900), "stone", 5, 11, 46)
    form(c, "1262,338! 1400,120! 1538,338! z", "roof", 5, 12, 40)
    form(c, "1258,342! 1330,220 1400,104 1470,220 1542,342! 1466,268 1400,160 1334,268 z", "snow", 4.5, 13, 12)
    form(c, ell(1400, 450, 80), "lamp", 6, 14, 0)
    wash(c, ell(1400, 450, 80), "snow", .55)
    outline(c, ell(1400, 450, 84), 9, "ink", 14)
    for i in range(12):
        a = i * math.pi / 6
        u = np.array((math.sin(a), -math.cos(a)))
        ink(c, [(1400, 450) + u * (58 if i % 3 else 50), (1400, 450) + u * 70], 6 if i % 3 else 9, "ink", i, (0, 0), second=0)
    for a, n, w in ((4 / 12 + 10 / 720, 36, 11), (10 / 60, 58, 7)):       # the short hand a little past four, the long one on ten past
        a *= 2 * math.pi
        ink(c, [(1400 - 9 * math.sin(a), 450 + 9 * math.cos(a)), (1400 + n * math.sin(a), 450 - n * math.cos(a))], w / S.line ** .5, "ink", 3, (0, .3), second=0)
    ink(c, [(1284, 560), (1516, 560)], 16, "snow", 17, (.2, .2), second=0)
    house(c, 1560, 300, 640, 150, "stone", 20)
    house(c, 80, 330, 690, 170, "wall2", 30)
    # her house: tall, a little crooked, with the round window under the roof
    form(c, "560,330! 924,330! 940,1200! 548,1200! z", "wall2", 5.5, 40, 60)
    form(c, "836,120! 890,120! 890,280! 836,240! z", "stone", 5, 41, 16)
    ink(c, "828,116 863,106 898,116", 17, "snow", 42, (.2, .2), second=0)
    form(c, "508,372! 742,64! 976,372! 930,372! 742,140! 554,372! z", "roof", 5, 43, 16)
    form(c, "498,380! 560,260 650,150 742,34 834,150 924,260 986,380! 912,300 826,190 742,92 658,190 572,300 z", "snow", 5, 44, 16)
    wash(c, "560,372! 742,146! 924,372! z", "wall2")
    for i, (x, y) in enumerate(((610, 640), (800, 640), (610, 850), (800, 850))):
        form(c, box(x, y, 74, 120), "night2", 4, 45 + i, 0)
        ink(c, [(x + 37, y + 4), (x + 37, y + 116)], 4, "wall", 46 + i, second=0)
        ink(c, [(x - 10, y + 124), (x + 84, y + 124)], 14, "snow", 47 + i, (.2, .2), second=0)
    x, y, r = WINDOW
    glow(c, x, y, r * 4.6, "glow", .55)
    form(c, ell(x, y, r + 13), "wood", 5, 50, 9)
    form(c, ell(x, y, r), "lamp", 4.5, 51, 0)
    with inside(c, ell(x, y, r)):                             # somebody is awake
        glow(c, x - 20, y - 26, r * .8, "white", .7)
        wash(c, Shape([(x + 2, y + 70), (x + 4, y + 34), (x + 18, y + 25), (x + 13, y + 6), (x + 22, y - 12), (x + 30, y - 24), (x + 41, y - 14), (x + 46, y + 4), (x + 40, y + 24), (x + 58, y + 36), (x + 66, y + 70)], None, True), mix("glow", "ink", .72))
        ink(c, [(x - 9, y - r), (x - 9, y + r)], 5.5, "wood2", 52, (0, 0), second=0)
        ink(c, [(x - r, y + 9), (x + r, y + 9)], 5.5, "wood2", 53, (0, 0), second=0)
    ink(c, [(x - r - 12, y + r + 12), (x, y + r + 21), (x + r + 12, y + r + 12)], 15, "snow", 54, (.3, .3), second=0)
    form(c, "-80,1010 300,968 760,1000 1240,962 1700,1002 2010,976! 2010,1200! -80,1200! z", "snow", 5, 55, 0)       # the street
    wash(c, "-80,1050 420,1020 900,1052 1500,1016 2010,1040! 2010,1200! -80,1200! z", tone("snow", -.45))
    glow(c, 742, 1010, 240, "glow", .35)


def room_set(c):
    """The room, without lamp, table and people."""
    wash(c, box(-60, -60, W + 120, H + 120), "wall")
    for i in range(9):                                        # wallpaper: uneven stripes a tone apart
        x = 40 + i * 224 + 16 * rnd(i, 5)
        wash(c, box(x, -60, 92, 1000), tone("wall", -.22), .8)
    x, y, w, h = VIEW                                         # the window, with the night in it
    form(c, box(x - 26, y - 26, w + 52, h + 52), "wood", 5, 1, 12)
    wash(c, box(x, y, w, h), "night")
    wash(c, Shape([(x, y + 250), (x + 70, y + 190), (x + 150, y + 262), (x + 240, y + 196), (x + w, y + 260), (x + w, y + h), (x, y + h)], [1] * 7, True), "night2")
    form(c, box(x - 44, y + h + 20, w + 88, 26), "wood", 4.6, 3, 9)
    for i, x in enumerate((716, 820, 930)):                   # a shelf with pots in which nothing ever came up
        pot(c, x, 236, .60, 20 + i)
    form(c, box(650, 236, 350, 22), "wood2", 5, 5, 8)
    glow(c, *LAMP[:2], 900, "glow", .42)
    grade(c, S.shadow[0], .10, .42, 200, 900)


VIEW = (1530, 130, 300, 400)


def view(c, f):
    """What moves behind the window pane: snow. The bars go over it."""
    x, y, w, h = VIEW
    with inside(c, box(x, y, w, h)):
        flakes(c, f, 26, 5, 3.2, VIEW, 7)
    outline(c, box(x, y, w, h), 5, "ink", 2)
    ink(c, [(x + w / 2, y), (x + w / 2, y + h)], 13, "wood", 4, (0, 0), second=0)
    ink(c, [(x, y + h * .45), (x + w, y + h * .45)], 13, "wood", 5, (0, 0), second=0)


def lamp(c, x, y, r):
    """The hanging lamp: a globe of milk glass."""
    ink(c, [(x, -20), (x, y - r - 20)], 7, "ink", 1, (0, 0), second=0)
    glow(c, x, y, r * 3.4, "glow", .6)
    form(c, ell(x, y, r), "lamp", 5.5, 2, 0)
    glow(c, x - r * .2, y - r * .2, r * .8, "white", .75)
    form(c, Shape([(x - 34, y - r + 8), (x - 24, y - r - 24), (x + 24, y - r - 24), (x + 34, y - r + 8), (x, y - r + 17)], [1, 1, 1, 1, 0], True), "brass", 5, 3, 9)


def table(c):
    """The table top runs under everything that stands on it."""
    form(c, box(-80, TABLE, W + 160, 176), "wood", 5.5, 1, 0)
    for i in range(7):
        y = TABLE + 18 + i * 23
        ink(c, [(-60 + 300 * rnd(i, 1), y), (700 * rnd(i, 2) + 400, y + 5), (1500 + 400 * rnd(i, 3), y - 2)], 3, tone("wood", -.8), 5 + i, a=.6, second=0)
    form(c, box(-80, TABLE + 172, W + 160, 200), "wood2", 5.5, 2, 0)
    glow(c, LAMP[0], TABLE + 40, 620, "glow", .40)


# ------------------------------------------------------------------ the shots
@shot("street", 60, "Ten past four", "Where we are and what time it is; one window is awake", alive="snow falls and the camera moves")
def street(c, f):
    x, y, r = WINDOW
    zoom = keys(f, (8, 1.), (56, LAMP[2] / r))                # at the end the window is as large as the lamp …
    k = (zoom - 1) / (LAMP[2] / r - 1)
    end = (x - (LAMP[0] - W / 2) / zoom, y - (LAMP[1] - H / 2) / zoom)          # … and in the same place
    with camera(c, *lerp((W / 2, H / 2), end, k), zoom):
        plate(c, "street", street_set, k=2)
    flakes(c, f, 60, 5, 5, seed=1)
    flakes(c, f, 22, 11, 9, seed=2)


SPROUT = dict(cup=10, moves=20, sees=26, reach=38, touch=54, opens=62)            # every frame that matters, once. The sound reads the same list


@shot("sprout", 80, "The one that came up", "She has stopped believing in it. It moves. She has to feel whether it is real", cues=SPROUT, alive="snow behind the window")
def sprout_shot(c, f):
    t, q = twos(f), SPROUT                                    # people and plants on twos
    plate(c, "room", room_set)
    view(c, t)
    lamp(c, *LAMP)

    see = span(t, q["sees"] + 4, q["sees"] + 14)              # the head follows the eyes, the body follows the head
    go = span(t, q["reach"], q["touch"])
    p = Person("mara", 1262 - 30 * go, 500 + 10 * see, 1.2, turn=lerp(-.10, -.34, see), face=lerp(.05, -.55, see), lean=-5 * go, tilt=lerp(5, -4, see), nod=lerp(1.2, .5, see),
               look=hold(t, (0, (.35, .9)), (q["sees"], (-.95, .55))),        # eyes first, in one drawing
               lids=keys(t, (0, .42), (q["sees"] - 2, .46), (q["sees"] + 2, -.12, fast_in), (q["reach"], -.05), (q["touch"] + 10, .08)) if not blink(t, q["sees"] - 6) else blink(t, q["sees"] - 6),
               brow=(keys(t, (q["sees"], 0), (q["sees"] + 6, .9, fast_in), (q["touch"], .6)), keys(t, (q["sees"], .25), (q["touch"], .7))),
               mouth=hold(t, (0, "rest"), (q["sees"] + 8, "oh"), (q["touch"] + 4, "rest")))
    # the arm on the viewer's right puts the cup down and stays with it
    p.arm("R", "hold", touch=keys(t, (0, (1318, 706)), (q["cup"], (1318, 826), slow_in)), aim=-84, elbow=keys(t, (0, (1630, 730)), (q["cup"], (1612, 752))),
          held=lambda c: cup(c, t >= q["cup"]), rests=t >= q["cup"])
    # the arm on the viewer's left lies on the table, then goes to the leaf in an arc. Its hand becomes a pointing hand on the way
    leaf = leaf_tip(*SHOOT, *growth(t))
    p.arm("L", "flat", to="point", t=span(t, q["reach"], q["reach"] + 6), touch=keys(t, (q["reach"], (742, 884)), (q["reach"] + 6, (648, 760), slow_in), (q["touch"], leaf, fast_in)) if t < q["touch"] else leaf,
          aim=keys(t, (q["reach"], -98), (q["reach"] + 6, -76), (q["touch"], -74)),
          elbow=keys(t, (q["reach"], (1064, 822)), (q["reach"] + 6, (1046, 806)), (q["touch"], (890, 742), fast_in)), rests=t <= q["reach"], palm=False)
    p.body(c)
    table(c)
    pot(c, 212, 850, .86, 8)
    pot(c, *POT, 1., 4)
    packet(c, 352, 934)
    with at(c, *SHOOT):
        sprout(c, 0, 0, *growth(t))
    p.arms(c)
    grade(c, S.shadow[0], 0, .16, 500, H)


def growth(t):
    """How far the shoot is, for every frame of the second shot: it stirs, it is touched and gives way, it answers with a second leaf."""
    q = SPROUT
    return (span(t, q["moves"], q["moves"] + 14), span(t, q["opens"], q["opens"] + 10),
            spring(t, q["moves"] + 8, 6, 12) + spring(t, q["touch"], 9, 12, .10))


SMILE = dict(blink=12, smile=18, still=34)


@shot("smile", 60, "It is real", "The hand goes to her heart. Hold it long enough to be felt", cues=SMILE, hold=[(SMILE["still"], 59)])
def smile_shot(c, f):
    t, q = min(twos(f), SMILE["still"]), SMILE                # after the last pose t stands still, so the drawing does too
    with camera(c, 985, 452, 1.7):                            # the same room, closer: lamp and shelf stand where they stood
        plate(c, "room", room_set, k=1.7)
        lamp(c, *LAMP)
    grade(c, S.shadow[0], .12, .12)                           # the room steps back a little behind her
    s = span(t, q["smile"], q["smile"] + 14)
    p = Person("mara", 1220, 600 + 8 * s, 1.62, turn=-.3, face=lerp(-.55, -.42, s), look=(-.9, lerp(.75, .55, s)), lids=max(blink(t, q["blink"]), .30 * s), smile=s,
               brow=(lerp(.7, .35, s), lerp(.6, .45, s)), mouth=hold(t, (0, "oh"), (q["blink"] + 2, "rest"), (q["smile"] + 6, "smile")), tilt=lerp(-4, -9, s), nod=.5, breath=span(t, 4, 20), lean=lerp(-4, 0, s))
    p.arm("L", "flat", touch=keys(t, (0, (1086, 952)), (18, (1190, 850))), aim=keys(t, (0, 60), (18, 62)))
    p.draw(c)
    grade(c, S.shadow[0], 0, .2, 500, H)
    pot(c, 380, 1130, 2.1, 4)                                 # the plant, close to us and larger than her hand
    with at(c, 380, 900, 1.9):
        sprout(c, 0, 0, 1, 1, spring(t, 0, 4, 14))
