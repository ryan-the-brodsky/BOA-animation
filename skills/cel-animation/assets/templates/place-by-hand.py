"""The last stop, evening. Three layers: sky and town, trees, the pavement on which people stand.

One head is 230 points high where people stand, so 1 metre is 1000 points. The eye is 1.35 m over the ground, so the horizon (EYE) lies 1350 points over the feet (1950). The charts say "high": 1.35 for the same reason."""
import style
from pen import *

style.S.use("warm")
S.wash, S.second, S.rough, S.grain = 0, 0, .1, 0               # even paint, one clean line: a cel
SIZE = 3840, 2160
HEAD = 230
LAYERS = [("sky", 6.), ("trees", 2.6), ("pavement", 1.)]
LEDGES = dict(pavement=["pavement", [0, 3840], [1850, 2100]])
SINGLES = dict(sign=["pavement", 2010, 560, 2130, 1960])
LIGHT = dict(warm="ffe7c2", cold="b9b6dc", angle=20, strength=.55, shadow="2c2440")
FEET, EYE = 1950, 600


def sky(c, state):
    for i, k in enumerate(("e9b48c", "e3a58b", "cf9390", "a98399", "7f7499", "5f658f")):       # flat bands, darker upwards
        wash(c, box(0, EYE + 60 - 190 * (i + 1), 3840, 200 if i < 5 else 900), k) if i < 5 else wash(c, box(0, -400, 3840, 400 + EYE + 60 - 190 * i), k)
    wash(c, box(0, EYE + 40, 3840, 700), "e9b48c")
    for x, w, h in ((-60, 420, 330), (330, 300, 480), (610, 520, 260), (1120, 260, 420), (1390, 460, 300), (1880, 330, 520), (2220, 540, 310), (2790, 280, 450), (3080, 420, 280), (3480, 460, 400)):
        wash(c, box(x, EYE + 210 - h, w, h + 300), "6d6588")
        for i in range(int(w // 90)):
            for j in range(int(h // 120)):
                if rnd(x, i, j) < .33:
                    wash(c, box(x + 34 + i * 88, EYE + 250 - h + j * 112, 34, 50), "f5cf8c")


def trees(c, state):
    for x, r in ((160, 330), (720, 260), (1180, 300), (1700, 240), (2460, 320), (2950, 260), (3420, 350)):
        wash(c, box(x - 24, EYE + 40, 48, 520), "433a52")
        for i in range(7):
            wash(c, ell(x + (rnd(x, i) - .5) * r * 1.5, EYE - 60 + (rnd(x, i, 1) - .6) * r, r * (.42 + .2 * rnd(x, i, 2)), r * (.34 + .16 * rnd(x, i, 3))), "4f5a6a" if i % 2 else "586475")
    wash(c, Shape([(-40, EYE + 330), (900, EYE + 290), (1900, EYE + 320), (2900, EYE + 285), (3900, EYE + 325), (3900, 1500), (-40, 1500)], [1, 0, 0, 0, 1, 1, 1], True), "455062")


def pavement(c, state):
    wash(c, box(-40, 1150, 3920, 1100), "8f8794")              # the road
    wash(c, box(-40, 1330, 3920, 34), "b9afb2")
    wash(c, box(-40, 1364, 3920, 900), "a69da3")               # the pavement: joints run to the eye
    for i in range(-14, 15):
        x = 1920 + i * 330
        ink(c, [(1920 + (x - 1920) * .56, 1364), (x + (x - 1920) * .22, 2200)], 3, "847b88", 5 + i, (0, 0))
    for y in (1450, 1590, 1800, 2080):
        ink(c, [(-20, y), (3860, y)], 3, "847b88", y, (0, 0))
    form(c, box(2052, 620, 34, 1330), "5b6377", 4, 3, 10)      # the sign of the stop
    form(c, box(1960, 540, 220, 220, 26), "d9b04c", 4, 4, 10)
    wash(c, box(2010, 600, 120, 70, 12), "4a4356")
    wash(c, ell(2036, 684, 13), "4a4356")
    wash(c, ell(2104, 684, 13), "4a4356")
    wash(c, ell(2069, 1955, 70, 16), "7d7482")

