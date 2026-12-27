"""A small sack of flour, ten kilos. state: "carried", "lands" (for the two drawings after the blow), "stands"."""
from cast import *

HEADS = 1.85                                                   # 42 cm. A head has 23
SHAPE = dict(carried="-112,-14 -122,-90 -112,-200 -108,-300 -96,-336 -40,-344 30,-342 92,-338 108,-300 114,-200 124,-90 114,-14 70,2 0,6 -72,2 z",
             lands="-158,-18 -176,-70 -150,-150 -122,-214 -104,-244 -44,-254 32,-250 98,-246 122,-212 150,-148 176,-68 158,-16 90,2 0,4 -92,2 z",
             stands="-126,-16 -142,-84 -128,-190 -110,-290 -92,-324 -40,-318 28,-334 90,-322 106,-288 124,-190 142,-84 126,-16 74,2 0,5 -78,2 z")
SQUASH = dict(carried=1., lands=.74, stands=.96)


def draw(c, state):
    pen_for(c)
    how = state.get("sack", "carried")
    k, fold = SQUASH[how], mix("sack", "ink", .5)
    ear = -318 * k                                             # the sewn edge on top
    form(c, SHAPE[how], "sack", 4.4, 80, 40)
    ink(c, [(-100, ear + 14), (-30, ear + 10), (40, ear + 12), (102, ear + 14)], 3, fold, 81, (.1, .1))
    for i in range(9):
        x = -88 + i * 22
        ink(c, [(x, ear + 6), (x + 8, ear + 20)], 2.2, "band", 82 + i, (.1, .1))
    for i, v in enumerate(("-104,-60 -78,-40 -40,-34", "106,-70 84,-46 52,-38", "-98,-240 -84,-214 -80,-180", "100,-236 88,-206 86,-176")):
        ink(c, shape(v).moved(0, 0, 1, k), 2.4, fold, 92 + i, (.3, 1))
    with at(c, 0, -165 * k):                                   # an ear of wheat in one colour: a print, no words
        c.scale(1, k)
        wash(c, ell(0, 0, 66, 66), "band", .92)
        for s in (-1, 1):
            for i in range(4):
                wash(c, ell(s * 15, -32 + i * 17, 6.5, 13, s * 34), "sack")
        wash(c, ell(0, -46, 6, 13), "sack")
        ink(c, "0,-40 0,48", 3, "sack", 98, (0, 0))
    c.grip(0, -176)


