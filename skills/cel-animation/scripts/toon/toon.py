#!/usr/bin/env python3
"""The cartoon look: figures, places and letters drawn with a brush. How to use it in a film: Toon.md

    python3 scripts/toon/toon.py sheet OUT.png bench            the poses to try a drawing on, with their names. A bench file of your own: sheet OUT.png my-bench.json.gz
    python3 scripts/toon/toon.py sheet OUT.png letters          every letter of the brush, a sign, a title, a note
    python3 scripts/toon/toon.py sheet OUT.png gouache          every tool for painted places once
    python3 scripts/toon/toon.py sheet OUT.png cloth            more of them: curtains, strips of paper, grain, chalk, dust in a beam of light
    python3 scripts/toon/toon.py sheet OUT.png brush            every stroke for things, and a crate made of them
    python3 scripts/toon/toon.py sheet OUT.png hands            ten hands, bare and in gloves. More of them: demo(OUT, "turns"), "holds", "bodies" in hands.py
    python3 scripts/toon/toon.py sheet OUT.png figure           a plain person, drawn with the tools for figures, in every pose
    python3 scripts/toon/toon.py sheet OUT.png FILM tom         your own person (cast/tom.json says "by"), in every pose
    python3 scripts/toon/toon.py sheet OUT.png FILM tom faces hat=off       only the head: every mouth, every brow, from all sides. hat=off: a word of "state"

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


def letters(out):
    """Every letter that there is, and what one does with them."""
    from toon import pen
    from toon.letters import block, fit, title, title_width, write
    from toon.sheet import sheet
    W, H = 1160, 760
    rows = ("ABCDEFGHIJKLM", "NOPQRSTUVWXYZ", "abcdefghijklm", "nopqrstuvwxyz", "0123456789", ".,:;!?'\"-/%&()+#")

    def book(hand):
        def draw(c):
            pen.wash(c, pen.box(-20, -20, W + 40, H + 40), "paper")
            for i, r in enumerate(rows):
                write(c, " ".join(r), 40, 130 + 112 * i, 66, "ink", hand=hand, spread=.7)
        return draw

    def signs(c):
        pen.wash(c, pen.box(-20, -20, W + 40, H + 40), "wall2")
        title(c, "The Last Tram", W / 2, 300, 100 * 1000 / title_width("The Last Tram", 100), align="center")
        pen.form(c, pen.box(120, 450, 920, 200), "wood", 6, 3)
        h, lines = fit("Tea room. Back at five", 820, 150, lines=1)
        write(c, lines[0], W / 2, 550 + h / 2, h, "paper", align="center")

    def words(c):
        pen.wash(c, pen.box(-20, -20, W + 40, H + 40), "paper")
        y = block(c, "A long text is broken into lines, and the left edge wanders a little, as when somebody writes by hand.", 60, 130, 58, W - 120)
        write(c, "eee sss ttt: never the same letter twice", 60, y + 110, 58, "wool2", hand="note")
        write(c, "PLATFORM 2", 60, 690, 110, "accent", hand="title")
    sheet(out, [('hand="sign"', book("sign")), ('hand="note"', book("note")), ("title(), fit(), write()", signs), ("block(), write()", words)], W, H, 2)


def gouache(out):
    from toon.gouache import demo
    demo(out)


def cloth(out):
    from toon.cloth import demo
    demo(out)


CRATE = "-150,-215! -20,-222 146,-214! 152,-90 154,2! 10,6 -154,0! -156,-120 z"


def crate(c):
    """What one does with the strokes: paint, wood, one dark shape, light, the line last."""
    from toon import brush as B
    p = B.coat(c, CRATE, "wood", 1)
    B.grain(c, p, "wood", 2, 6, knots=2)
    B.dark(c, p, "wood", "70,-240! 180,-240! 180,20! 40,20! 58,-100 z")
    B.lit(c, p, "wood", "-150,-215! 60,-218! 40,-204 -140,-198! z")
    B.edge(c, CRATE, 7, 3)
    for y in (-150, -72):
        B.line(c, [(-148, y), (0, y + 5), (150, y - 2)], 4.5, y, B.tone("wood", -1.6))
    B.write(c, "TEA", -10, -88, 50, "paper", align="center")
    B.dry(c, "-130,-28 -60,-34 -20,-30", 16, "wall2", 7)


def brush(out):
    from toon import brush as B, pen
    from toon.sheet import sheet
    ball = "-90,0 0,-92 92,2 -4,90 z"
    leaf = "-150,60! -90,-60 40,-90 150,-70! 110,40 -30,80 z"

    def cell(draw):
        def one(c):
            c.translate(230, 190)
            draw(c)
        return one
    cells = [("edge(c, v, 8)", lambda c: B.edge(c, ball, 8, 1)), ("edge(c, corners, 8)", lambda c: B.edge(c, "-110,-80! 100,-90! 116,70! -104,84! z", 8, 2)), ('coat(c, v, "accent")', lambda c: (B.coat(c, leaf, "accent", 3), B.edge(c, leaf, 7, 4))),
             ("dark(...), lit(...)", lambda c: (B.coat(c, ball, "lamp", 5), B.dark(c, ball, "lamp", "20,-100! 100,-100! 100,100! -60,100! 30,50 60,-20 z"), B.lit(c, ball, "lamp", B.ell(-34, -40, 20, 14, -30)), B.edge(c, ball, 7, 6))),
             ("dry(c, v, 40)", lambda c: B.dry(c, "-150,20 0,-30 150,10", 40, "paper", 7, 9)), ("grain(c, v, knots=2)", lambda c: (B.coat(c, B.box(-150, -70, 300, 140), "wood", 8), B.grain(c, B.box(-150, -70, 300, 140), "wood", 9, 6, knots=2))),
             ("scribble(...)", lambda c: (B.coat(c, B.box(-150, -90, 300, 180), "paper", 10, 0), [B.scribble(c, -130, y, 120 - 50 * (y > 40), y, 9, 11 + y) for y in (-56, -20, 16, 52)])), ("all together: a crate", lambda c: (c.translate(0, 110), crate(c)))]
    sheet(out, [(n, cell(d)) for n, d in cells], 460, 380, 4)


def hands(out):
    from toon import hands as H
    H.demo(out)


def figure(out, file=None):
    """The plain person of figure.py in every pose. Half a minute."""
    from toon import figure as F, rig
    from toon.sheet import place, sheet

    def one(r):
        def draw(c):
            place(c, r, 430, 560)
            for _, d in F.plain(r):
                d(c)
        return draw
    sheet(out, [(n, one(r)) for n, r in rig.load(file=file).items()], 430, 560, 5)


FACES = [("at rest", {}), ("smiles", {"smile": .8}), ("sad", {"smile": -.7, "brow": "worried"}), ("angry", {"smile": -.6, "brow": "angry", "squint": .4}), ("startled", {"brow": "surprised", "lids": -.22, "mouth": ["small", .6]}),
         ("doubt", {"brow": "doubt"}), ("eyes half shut", {"lids": .5}), ("eyes shut", {"lids": 1.}), ("looks right", {"look": [.9, 0]}), ("looks left, down", {"look": [-.9, .7]})]
SIDES = [(0, 0), (30, 0), (60, 0), (90, 0), (135, 0), (180, 0), (-30, 0), (-60, 0), (-90, 0), (0, 18), (0, -18), (45, 15)]      # turn and nod, in degrees


def person(out, film, who, *words):
    """Somebody of a film whom a file of the film draws. words: faces (only the head), and words of "state" as NAME=VALUE."""
    import json
    from night import by
    from night.face import MOUTHS, numbers
    from toon import rig
    from toon.sheet import place, sheet
    by.film(film)
    value = lambda v: json.loads(v) if v.lstrip("-").replace(".", "", 1).isdigit() else v
    odd = [w for w in words if w != "faces" and "=" not in w]
    if odd:
        raise by.Wrong(f"{odd[0]!r} is no word of this command. There are: faces, and NAME=VALUE for a word of \"state\"")
    q = by.Somebody(who, state={k: value(v) for k, v in (w.split("=", 1) for w in words if "=" in w)})

    def whole(r):
        def draw(c):
            place(c, r, 430, 560)
            for _, d in q.parts(r, q.neck(r), numbers()):
                k = c.save()
                d(c)
                c.restoreToCount(k)
        return draw

    def head(face, turn=0, nod=0):
        return lambda c: q.head(c, dict(at=(160, 215), k=1.9, turn=turn, nod=nod, tilt=0), numbers(face))
    if "faces" not in words:
        return sheet(out, [(n, whole(r)) for n, r in rig.load().items()], 430, 560, 5)
    cells = [(n, head(f)) for n, f in FACES] + [(f"mouth: {n}", head({"mouth": n})) for n in MOUTHS if n != "rest"] + [(f"turn {t}, nod {n}", head({}, t, n)) for t, n in SIDES]
    return sheet(out, cells, 320, 360, 6)


SHEETS = dict(bench=bench, letters=letters, gouache=gouache, cloth=cloth, brush=brush, hands=hands, figure=figure)


def look():
    """The look of the film that is meant, else the cartoon one."""
    import os
    from toon import style
    if not os.environ.get("KIT_LOOK") and not style.of_film():
        style.S.use("cartoon")


def main(a):
    import os
    if len(a) > 3 and a[0] == "sheet" and os.path.isdir(a[2]):
        own = os.path.join(os.path.abspath(a[2]), "look.json")     # the colours of that film, wherever one stands
        if os.path.exists(own):
            os.environ.setdefault("KIT_LOOK", own)
        look()
        from night.drawing import Wrong
        try:
            return person(*a[1:])
        except Wrong as e:
            print(f"CANNOT DRAW: {e}")
            return 2
    if len(a) == 3 and a[0] == "sheet" and (a[2] in SHEETS or a[2].endswith(".json.gz")):
        look()
        return SHEETS[a[2]](a[1]) if a[2] in SHEETS else bench(a[1], a[2])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
