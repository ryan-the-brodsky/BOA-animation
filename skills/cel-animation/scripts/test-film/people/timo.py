"""Timo, looking to the left. state hands: "carry" (his arms round a sack), "up" (caught), "rest" (one hand on the sack that stands on the table)."""
from cast import *


def draw(c, state):
    pen_for(c)
    how, flour = state.get("hands", "carry"), state.get("flour")
    with at(c, sx=-1):                                         # everything in this drawing is made looking to the right
        p = Timo("timo", 0, 0, turn=.30, lean=2)
        p.up, p.fore = 226, 208
        if how == "carry":
            p.arm("L", "flat", touch=(44, 338), aim=98)
            p.arm("R", "flat", touch=(-40, 404), aim=-96)
            c.grip(6, 268)                                     # the middle of the sack
        elif how == "up":
            p.arm("L", "open", touch=(-272, 6), elbow=(-214, 262), aim=-14, palm=True)
            p.arm("R", "open", touch=(286, 10), elbow=(232, 264), aim=14, palm=True)
        else:
            p.arm("L", "relaxed")
            p.arm("R", "rest", touch=(326, 206), aim=112, rests=True)
        p.under(c, timo_head, flour=flour)
        if flour:
            blots(c, [(60, 230, 34), (-30, 262, 24), (30, 330, 30), (-66, 180, 18), (74, 130, 16)], 4)
        front = {"carry": ("L", "R"), "rest": ("R",)}.get(how, ())          # only what lies on something is drawn after it
        for s in "LR":
            if s not in front:
                p.reach(c, s)
        with c.part("front"):
            if front:
                p.reach(c, *front)
