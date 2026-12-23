"""Mira behind her table, both hands on the dough. The drawing ends at the hip: the table hides the rest. state flour: after the sack has landed."""
from cast import *

# flour lies on what is level: along the shoulders, ragged below
SHOULDERS = ["-84,14 -112,24 -140,38 -168,58 -194,82 -204,96 -190,99 -172,82 -156,80 -138,60 -118,54 -100,38 -84,32 -76,20 z",
             "72,12 94,20 116,35 138,52 158,70 174,92 166,98 152,88 142,74 124,66 112,50 94,44 82,30 70,24 z"]


def draw(c, state):
    pen_for(c)
    flour = state.get("flour")
    p = Mira("mira", 0, 0, turn=.30, lean=3)
    p.up, p.fore = 222, 198
    p.arm("L", "rest", touch=(-84, 438), aim=166)
    p.arm("R", "rest", touch=(104, 442), aim=-164)
    p.under(c, mira_head, flour=flour)
    if flour:
        blots(c, [(-20, 66, 24), (30, 132, 46), (-34, 150, 30), (74, 196, 26)], 2)
    with c.part("front"):
        dough(c, 10, 470)
        p.reach(c)
        if flour:
            for v in SHOULDERS:
                wash(c, v, "flour", .86)
            blots(c, [(-176, 150, 17), (188, 150, 19), (-150, 118, 12), (166, 128, 11), (-128, 330, 13), (150, 336, 12)], 3)
