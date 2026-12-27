"""Two people at a table, from the side: the view for whatever passes between two people, or between somebody and an empty chair.
   python look.py out.jpg w=640 cols=4 table@0:96:8

Why from the side: both faces look at each other and at the thing between them, so the picture tells it before anybody moves.
The floor lies below the picture. That makes faces and hands large, and nobody has to draw feet."""
from film import shot
from pen import *
from pen import W, H
from people import Person
from timing import twos, span, keys, blink, lerp

CUES = dict(eyes=6, push=16, there=34, lets_go=42, sees=48, back=60)      # the frames that matter
GROUND, K = 1240, 1.0                                         # K = 1: sitting, a person fills the height of the picture
FAR, NEAR = 752, 826                                          # the table top, its far edge and its near edge: as high as the elbows


def letter(c, x, y):
    with at(c, x, y, 1, -2):
        wash(c, "-84,14! 92,10! 96,30! -88,34! z", S.shadow[0], .35)
        form(c, "-74,-22! 70,-22! 92,20! -92,20! z", "paper", 4.4, 3, 0)
        ink(c, "-72,-20 -2,6 70,-20", 3.2, "ink", 4, (.2, .2), second=0)
        form(c, ell(0, 2, 11, 7), "check", 2.6, 5, 0)


def chair(c, x, seat, way):
    """way 1: whoever sits there looks to the right."""
    a, b = sorted((x - way * 142, x - way * 114))
    form(c, box(a, seat - 372, b - a, 700, 6), "wood", 5, 1, 9)
    a, b = sorted((x - way * 142, x + way * 96))
    form(c, box(a, seat + 4, b - a, 26, 6), "wood", 5, 2, 0)


@shot("table", 96, "Not yours", "She pushes a letter across to him, and he takes his hand away", cues=CUES, hold=[(74, 95)])
def table(c, f):
    t = twos(f)
    C = CUES
    wash(c, box(-60, -60, W + 120, H + 120), "wall")
    glow(c, 960, 250, 700, "glow", .6)                        # one lamp, over the thing they are here for
    ink(c, [(960, -40), (960, 60)], 7, "ink", 1, (0, 0), second=0)
    form(c, "912,52! 1008,52! 1076,168! 844,168! z", "lamp", 5.5, 2, 26)
    go = span(t, C["push"], C["there"])
    away = span(t, C["lets_go"], C["lets_go"] + 12)
    x = lerp(742, 946, go)                                    # the letter. Her hand counts from it, so the two can never come apart
    she = Person("mara", 440, None, K, view="right", lean=8 * go - 5 * away, nod=keys(t, (0, .5), (C["push"], .5), (C["there"], 0)),
                 look=(1, keys(t, (0, .7), (C["eyes"], .7), (C["eyes"] + 4, 0), (C["push"], 0), (C["push"] + 4, .5), (C["there"], .5), (C["there"] + 4, 0))), lids=blink(t, 30), brow=(.2 * go, .6 * go)).sit(GROUND)
    he = Person("teo", 1484, None, K, view="left", lean=-3 * span(t, C["back"], C["back"] + 10), nod=.7 * span(t, C["sees"], C["sees"] + 8),
                look=(-1, keys(t, (0, 0), (C["sees"] - 4, 0), (C["sees"], .8))), lids=max(blink(t, C["sees"] - 2), .3 * span(t, C["back"], C["back"] + 8)), brow=(0, .5 * span(t, C["sees"], C["sees"] + 6))).sit(GROUND)
    she.arm("near", "flat", touch=(lerp(x - 40, 690, away), lerp(784, 800, away)), rests=True)            # the far hands stay in the lap, under the table
    he.arm("near", "relaxed", touch=(lerp(1160, 1290, span(t, C["back"], C["back"] + 12)), 800), rests=True)
    he.arm("far", "flat", touch=(1310, 880))                  # his far hand lies deeper in his lap, or it would look over the edge of the table
    chair(c, she.x, she.seat, 1)
    chair(c, he.x, he.seat, -1)
    she.body(c)
    he.body(c)
    form(c, Shape([(588, FAR), (1340, FAR), (1392, NEAR), (536, NEAR)], [1] * 4, True), "wood", 6, 6, 0)      # the table top comes after the bodies …
    form(c, box(536, NEAR, 856, 46), "wood2", 6, 7, 0)
    letter(c, x, 788)
    she.arms(c)                                               # … and before the arms that lie on it
    he.arms(c)
