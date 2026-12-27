"""The three pairs of the proof sheet: a joint as parts are drawn one after the other, and the same drawing inside whole(). Each function draws in a field of 540 x 540."""
import numpy as np
from soft_brush import LINE, draw, ink, layer, path, shades, skin, wash
from soft_figure import curve, unit

SKIN, SHIRT, JACKET = 'e8b896', '9fb6c4', '93ab86'


def bar(p, q, a, b, n=16):
    """The outline of a limb with round ends from p to q, a and b its half widths."""
    p, q = np.array(p, float), np.array(q, float); u = unit(q - p); v = np.array([-u[1], u[0]]); t = np.linspace(0, np.pi, n)[:, None]
    return np.concatenate([p + a * (v * np.cos(t) - u * np.sin(t)), q + b * (-v * np.cos(t) + u * np.sin(t))])


def piece(c, shape, dark, col, shade, w=5.):
    """A part as everybody draws it first: its own fill, its own shadow, its own line round it."""
    draw(c, shape, wash(col))
    with layer(c, clipper=shape): draw(c, dark, wash(shade, .69))
    ink(c, path(shape), w, LINE, taper=.36)


def moved(shape, x, y): return np.asarray(shape) + (x, y)


def hand(c):
    """Forearm, back of the hand, thumb and four fingers."""
    col, sh = skin(SKIN); fore = bar((70, 470), (262, 300), 58, 43); piece(c, fore, moved(fore, 26, 44), col, sh)
    palm = curve([(232, 262), (300, 196), (372, 176), (412, 214), (398, 290), (340, 346), (268, 350), (226, 312), (232, 262)], 9); piece(c, palm, moved(palm, 20, 50), col, sh)
    for a, m, e, r in (((392, 262), (446, 262), (484, 282), 17), ((396, 240), (460, 228), (508, 240), 19), ((388, 216), (456, 190), (508, 190), 20), ((366, 196), (426, 154), (476, 138), 20)):
        f = np.concatenate([bar(a, m, r + 3, r, 9)]); g = bar(m, e, r, r - 4, 9); piece(c, f, moved(f, 4, 17), col, sh); piece(c, g, moved(g, 4, 17), col, sh)
    for a, e, r, s in (((272, 246), (300, 168), 30, 23), ((300, 168), (346, 120), 23, 17)): t = bar(a, e, r, s); piece(c, t, moved(t, 14, 16), col, sh)
    ink(c, 'M300 300 Q322 306 346 296', 3.2, sh)


def sleeve(c):
    """Trunk, shoulder and upper arm of a shirt."""
    q = shades(SHIRT); trunk = curve([(150, 90), (250, 70), (352, 96), (404, 150), (392, 300), (384, 530), (120, 530), (112, 300), (104, 140), (150, 90)], 9); piece(c, trunk, moved(trunk, 214, 40), q['main'], q['shade'])
    cap = bar((374, 158), (392, 190), 62, 60); piece(c, cap, moved(cap, 34, 40), q['main'], q['shade']); arm = bar((390, 190), (462, 400), 58, 46); piece(c, arm, moved(arm, 40, 22), q['main'], q['shade'])
    ink(c, 'M196 210 Q236 240 262 300', 3.2, q['shade'])


def elbow(c):
    """Upper arm and forearm of a sleeve that is bent."""
    q = shades(JACKET); up = bar((120, 110), (270, 402), 74, 58); piece(c, up, moved(up, 44, 40), q['main'], q['shade']); low = bar((272, 400), (470, 190), 60, 44); piece(c, low, moved(low, 30, 46), q['main'], q['shade'])
    ink(c, 'M252 348 Q276 356 292 376|M242 372 Q262 384 270 402', 3.4, q['shade'])


PAIRS = (('hand and wrist', 'skin', hand), ('sleeve and shoulder', 'cloth', sleeve), ('elbow', 'cloth', elbow))
