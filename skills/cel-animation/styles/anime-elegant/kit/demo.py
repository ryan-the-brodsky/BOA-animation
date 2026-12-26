#!/usr/bin/env python3
"""demo.py OUT.png: what this kit can draw. Above: two people with hair and clothes, three-quarter view, four mouths (the shut one on the left). Below: the bare construction in three views, before anybody has put hair on it.

A head is not a picture that is bent. It is a list of measured places (MAN, WOMAN in face34, facefront, faceside: thousandths of the head, 0 = top of the skull, 1000 = chin) and a pen that draws through them."""
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("BOA_LOOK", "2")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
import numpy as np
import skia

import face34 as F34
import facefront as FF
import faceside as FS
import gentlemen
import pen
from parts import Pal, oval, paint

W, H = 1920, 1130


def cell(c, x, y, k, draw):
    c.save()
    c.translate(x, y)
    c.scale(k, k)
    pen.PAPER = True                                          # the line gets its measured width, however large the head is
    draw(c)
    pen.PAPER = False
    c.restore()


def bald(view, sex):
    """The construction alone: skull, ear, face."""
    P = Pal(gentlemen.DIPLOMAT if sex == "man" else dict(gentlemen.DIPLOMAT, skin=["#f4dfcc", "#d6a48e", "#a56d5e", "#5a2e2e"], lip=["#b8605e", "#8a4246", "#58262e", "#4a1f24"]), "salon")

    def draw(c):
        M = getattr({"34": F34, "front": FF, "side": FS}[view], "MAN" if sex == "man" else "WOMAN")
        if view == "34":
            c.drawPath(oval(12, -12, 94, 86), paint(P["skin"]))
            F34.face34(c, P, F34.axis(dict(M), sex), open=.8)
        elif view == "front":
            c.drawPath(oval(0, -12, 76, 86), paint(P["skin"]))
            FF.facefront(c, P, FF.rest(dict(M), sex), open=.8)
        else:
            c.drawPath(oval(4, -12, 98, 86), paint(P["skin"]))
            FS.faceside(c, P, dict(M), open=.8)
    return draw


PLACES = ((0, "top of the skull"), (528, "eyes"), (700, "tip of the nose"), (826, "mouth"), (1000, "chin"))              # thousandths of the head, the middle of the measured stills


def main(out):
    s = skia.Surface.MakeRasterN32Premul(W, H)
    c = s.getCanvas()
    c.clear(pen.col("#cfc6bb"))
    cell(c, 400, 260, 1.22, lambda c: gentlemen.draw(c, "salon", mouth="shut"))
    for i, mouth in enumerate(("half", "open", "wide")):
        c.save()
        c.clipRect(skia.Rect.MakeXYWH(850 + i * 356, 0, 356, 640))
        c.clear(pen.col("#c4bab1" if i % 2 == 0 else "#cfc6bb"))
        cell(c, 1218 + i * 356, 260, 1.22, lambda c: gentlemen.draw(c, "salon", mouth=mouth, only=("diplomat",)))
        c.restore()
    c.drawRect(skia.Rect.MakeXYWH(0, 640, W, H - 640), paint("#ece7df"))
    top, k = 715, 1.42                                        # where the skull begins, and pixels for one unit
    for y, name in PLACES:                                    # the ruler: every head is hung on the same lines
        Y = top + y * .236 * k
        c.drawRect(skia.Rect.MakeXYWH(170, Y - .75, W - 200, 1.5), paint("#7fa3c9"))
        c.drawString(name, 24, Y + 6, skia.Font(skia.Typeface("Arial"), 19), paint("#3a4a5e"))
    for i, (view, sex) in enumerate([(v, q) for q in ("man", "woman") for v in ("34", "front", "side")]):
        cell(c, 322 + i * 286, top + 98 * k, k, bald(view, sex))
    a = s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType)[:, :, :3]
    cv2.imwrite(out, np.ascontiguousarray(a))
    print(out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "kit.png")
