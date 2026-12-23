#!/usr/bin/env python3
"""The cartoon look: figures, places and letters drawn with a brush.

    python3 scripts/toon/toon.py sheet OUT.png bench            the poses to try a drawing on, with their names. A bench file of your own: sheet OUT.png my-bench.json.gz

In your own program:   from toon import pen, rig      from toon.sheet import sheet, place"""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; right_python.go()
    del sys.path[1]                                            # this folder itself: its files are toon.rig, toon.pen ... and never plain names
import sys


def bench(out, file=None):
    """Every pose as bones: the far ones pale, the head as an oval with the way it looks."""
    import numpy as np
    from toon import pen, rig
    from toon.sheet import place, sheet

    def one(r):
        def draw(c):
            place(c, r, 430, 560)
            see, k = lambda *n: np.array([r.see(r.P[q]) for q in n]), r.k
            limbs = [see(*(q + "." + s for q in v)) for s in "LR" for v in (("upperarm01", "lowerarm01", "wrist"), ("upperleg01", "lowerleg01", "foot", "toes"))]
            limbs += [np.array([r.see(r.P["wrist." + s]), r.see(r.P[f"finger{i}-2.{s}"]), r.see(r.tip(f"finger{i}-3.{s}"))]) for s in "LR" for i in range(1, 6)]
            depth = [r.far(r.P[q + "." + s])[0] for s in "LR" for q in ("lowerarm01", "lowerleg01")] + [r.far(r.P["wrist." + s])[0] for s in "LR" for _ in range(5)]
            middle = r.far(r.P["spine02"])[0]
            for i in np.argsort(depth)[::-1]:
                pen.ink(c, limbs[i], (3.4 if i < 4 else 1.2) * k, pen.mix("ink", "paper", .55 if depth[i] > middle + .02 else 0), int(i), (.3, .3))
            pen.ink(c, see("root", "spine04", "spine02", "neck01"), 4 * k, "accent", 21, (.3, .3))
            for v in (see("upperarm01.L", "upperarm01.R"), see("upperleg01.L", "upperleg01.R")):
                pen.ink(c, v, 2.2 * k, "accent", 23, (.3, .3))
            V, at = r.turn("head"), r.see(r.P["head"])
            middle = at - V[:2, 1] * 26 * k                    # the middle of the drawn head lies above the joint
            pen.form(c, pen.ell(*middle, 40 * k, 50 * k, float(np.degrees(np.arctan2(V[1, 1], V[0, 1])) - 90)), "skin", 1.8 * k, 5, 0)
            if V[2, 2] > -.2:                                  # the face is on our side
                pen.ink(c, np.array([middle, middle + V[:2, 2] * 58 * k]), 2.4 * k, "accent", 9, (.2, 1))
        return draw
    sheet(out, [(n, one(r)) for n, r in rig.load(file=file).items()], 430, 560, 5)


SHEETS = dict(bench=bench)


def look():
    """The look of the film that is meant, else the cartoon one."""
    import os
    from toon import style
    if not os.environ.get("KIT_LOOK") and not style.of_film():
        style.S.use("cartoon")


def main(a):
    if len(a) == 3 and a[0] == "sheet" and (a[2] in SHEETS or a[2].endswith(".json.gz")):
        look()
        return SHEETS[a[2]](a[1]) if a[2] in SHEETS else bench(a[1], a[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
