"""Sheets to look at. All with the same ground, the same paper and the same size of label, so that the sheets of a film can be compared.

    from toon.sheet import sheet, place
    sheet("out/ann.png", [("stands", draw), ("sits", draw2)], w=640, h=760, cols=4)

cells: [(label, draw), ...]. draw(c) paints one cell; (0, 0) is its upper left corner, w x h its size in points.
paper=True prints the sheet like a finished picture (the tooth of the paper). big=2 draws everything twice as large: for faces and hands. back: colour of the ground.

    c.save(); place(c, rig, w, h); ...; c.restore()        moves and scales the canvas so that the whole person of a rig stands in a cell of w x h"""
from pathlib import Path

import numpy as np
import skia as sk

from . import _kit, pen

BACK = "8fae9c"                                                # a calm middle green: white, skin and dark lines are all seen on it


def sheet(out, cells, w=640, h=760, cols=4, back=BACK, paper=True, big=1.):
    """Writes the picture and says how large it is."""
    import cv2
    from night.drawing import font
    rows, letters = -(-len(cells) // cols), font(20)
    s = sk.Surface.MakeRasterN32Premul(round(w * cols * big), round(h * rows * big))
    c = s.getCanvas()
    c.scale(big, big)
    pen.wash(c, pen.box(-20, -20, w * cols + 40, h * rows + 40), back)
    for i, (label, draw) in enumerate(cells):
        _kit.next_please()                                     # a large sheet does not hold its place on the computer for a quarter of an hour
        c.save()
        c.translate(i % cols * w, i // cols * h)
        c.clipRect(sk.Rect.MakeWH(w, h))
        before = c.save()
        draw(c)
        c.restoreToCount(before)                               # whatever the drawing has moved: the label stands where it belongs
        c.drawString(label, 12, 26, letters, sk.Paint(AntiAlias=True, Color=0xff2a1a1c))
        c.restore()
    im = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3]
    if paper:
        im = pen.develop(im)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), im[..., ::-1]):
        raise ValueError(f"{out} cannot be written. A name like sheet.png or sheet.jpg is needed")
    print(out, im.shape[1], "x", im.shape[0])


def place(c, rig, w, h, k=None, feet=.93, x=.5):
    """feet: how far down the lowest point stands, x: how far to the right the middle, as parts of the cell. k: a scale of your own. Returns the scale."""
    P = rig.see(np.array(list(rig.P.values())))
    a, b = P.min(0), P.max(0)
    top = rig.see(rig.P["head"])[1] - 75 * rig.k               # the drawn head is larger than the skull of the body
    k = k or min(h * .86 / (b[1] - min(a[1], top)), w * .9 / max(b[0] - a[0], 1))
    c.translate(w * x - k * (a[0] + b[0]) / 2, h * feet - k * b[1])
    c.scale(k, k)
    return k
