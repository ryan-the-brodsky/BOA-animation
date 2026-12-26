"""Glasses for a head (scripts/night/worn.py). Copy this file to FILM/things/glasses.py. In the storyboard: {"thing": "glasses", "held": [[0, "rose hair"], [96, "rose right"], [112, "rose eyes"]]}
Every point goes through c.see(right, down, deep), so they are right from every side. Not worn, in a hand or on a table, one sees them from the front."""
import math

import skia as sk

HEADS, SOLID = .24, 68                                         # a quarter of a head high, and these are 68 points of this drawing
RIM, GLASS = 0xff2b2027, 0x70cfe6ee


def draw(c, state):
    pen = sk.Paint(AntiAlias=True, Color=RIM, Style=sk.Paint.kStroke_Style, StrokeWidth=5, StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)
    line = lambda *p: c.drawPath(_path(c, p), pen)
    for side in (-1, 1):
        if state.get("folded"):
            line((-88, -8, 6), (88, -8, 6))
        elif c.away(side * 100, 0) < 20:                       # the bow runs back to the ear. The one on the far side is hidden by the head
            line((side * 92, -8, 0), (side * 100, -10, 60), (side * 104, -4, 128), (side * 100, 22, 156))
    for side in (-1, 1):
        ring = _path(c, [(side * 52 + 40 * math.cos(a / 12 * math.pi), 34 * math.sin(a / 12 * math.pi), 6 * abs(side * 52 + 40 * math.cos(a / 12 * math.pi)) / 92) for a in range(24)], True)
        c.drawPath(ring, sk.Paint(AntiAlias=True, Color=GLASS))
        c.drawPath(ring, pen)
    line((-14, -8, 0), (0, -14, -3), (14, -8, 0))


def _path(c, points, close=False):
    q = sk.Path()
    for i, p in enumerate(points):
        (q.lineTo if i else q.moveTo)(*c.see(*p))
    if close:
        q.close()
    return q
