"""medallion.py: the portrait of somebody in an oval gold frame on a dark ribbon, as a loose sheet that a shot lays over its picture: whoever is only talked about gets a face. People of 1800 showed each other miniatures like this one, when a marriage was talked about.
    C.over(portrait('lady', '34', at=(430, 380), high=430, mouth='soft'), start=a, hold=2, at=keys((a, (0, -640)), (a + 6, (0, 0)), ease='out'))
The gate knows it as a sheet: it may not lie over the face of somebody else (cardfree.py)."""
import math
import numpy as np, skia
from parts import arr, surface
import cut as M
W, H = 1920, 1080


def portrait(who, view='34', at=(430, 400), high=430, light=((1.0, .97, .90), (.70, .64, .72)), ground=('#5d7a86', '#31454f'), zoom=1.0, down=.02, turn=-4, flip=False, **state):
    """-> a picture over time. high: height of the oval inside the frame; zoom, down: how large the head is in it and how far below the middle."""
    memo = {}
    def make():
        s = surface(W, H); c = s.getCanvas(); c.clear(0); x, y = at; h, w = high, high * .78; b = high * .062; R = lambda g: skia.Rect.MakeXYWH(x - w / 2 - g, y - h / 2 - g, w + 2 * g, h + 2 * g)
        c.save(); c.rotate(turn, x, y); hexa = lambda q: skia.Color(*(int(q[i:i + 2], 16) for i in (1, 3, 5))); paint = lambda q, **k: skia.Paint(Color=hexa(q), AntiAlias=True, **k)
        top = y - h / 2 - b * 1.9
        for d in (-1, 1): p = skia.Path(); p.moveTo(x + d * b * .35, top); p.lineTo(x + d * (b * 1.5 + 60), -40); p.lineTo(x + d * (b * 1.5 + 60) + b * 1.1, -40); p.lineTo(x + d * b * 1.35, top + b * .3); p.close(); c.drawPath(p, paint('#4a1f2c' if d < 0 else '#6b2c3d'))       # the ribbon it hangs on
        c.drawOval(R(b * 1.0).makeOffset(b * .55, b * .8), skia.Paint(Color=skia.Color(30, 10, 10, 90), AntiAlias=True))                                                       # its flat shadow
        c.drawCircle(x, top + b * .5, b * .95, paint('#c98f32')); c.drawCircle(x, top + b * .5, b * .5, paint('#4a1f2c')); c.drawOval(R(b), paint('#8a5a1c')); c.drawOval(R(b * .82), paint('#e9b84e')); c.drawOval(R(b * .30), paint('#8a5a1c'))
        for k in range(44):                                                                                                                                                  # pearls in the frame, brighter where the light is
            a = 2 * math.pi * k / 44; px, py = x + (w / 2 + b * .56) * math.cos(a), y + (h / 2 + b * .56) * math.sin(a); up = -math.cos(a) * .5 - math.sin(a) * .8; c.drawCircle(px, py, b * .15, paint('#fff0c0' if up > .25 else '#b57a28'))
        c.save(); o = skia.Path(); o.addOval(R(0)); c.clipPath(o, skia.ClipOp.kIntersect, True); c.drawRect(R(0), paint(ground[0])); g = skia.Path(); g.addOval(R(0).makeOffset(-w * .24, -h * .16)); c.save(); c.clipPath(g, skia.ClipOp.kDifference, True); c.drawRect(R(0), paint(ground[1])); c.restore()
        z = high / 430 * 1.18 * zoom; c.translate(x, y + down * h); c.scale(-z if flip else z, z); M.paint_figure(c, M._drawer(who, view), light, state); c.restore(); c.drawOval(R(0), paint('#5a3a14', Style=skia.Paint.kStroke_Style, StrokeWidth=3.2)); c.restore()
        return arr(s)
    def f(t):
        if 'a' not in memo: memo['a'] = make()
        return memo['a']
    f.sheet, f.portrait = 'miniature', (who, view, state); return f
