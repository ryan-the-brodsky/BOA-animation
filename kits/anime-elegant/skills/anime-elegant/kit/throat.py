"""throat.py : the bare neck of the portraits in three-quarter view, looking left: the same outline as wear.neck draws on the posed bodies, so a close-up and a waist shot show the same neck. Measured on 14 real frames (rulers/neckruler.py); neckcheck.py portraits reads LAST and refuses what lies outside.
The near side leaves the jaw in front of the ear lobe, one easy curve down; the outline turns into the shoulder clearly below the chin; one hollow line out to the shoulder; it never swells outwards. The head sits DOWN units lower than in the old drawings: give that to dy.

T turns a point of the head (parts.turn), at = where the pit of this chest lies against a lady's (20,216), out = breadth of these shoulders."""
from parts import *
DOWN = 9; LAST = None
ROW = "-15,186 -7,199 7,210 21,215 36,210 49,199 57,185"            # where a necklace lies, from outline to outline


def chest(at=(0, 0), out=1.):
    """Points of the chest. Near the neck a unit is a unit; from the slope of the shoulders outwards the breadth counts."""
    def B(x, y): d = x - 20; w = min(1., max(0., (abs(d) - 38) / 70)); return 20 + d * (1 + (out - 1) * w) + at[0], y + at[1]
    return B


def tubes(): return new('tube')


WHO = None          # whose portrait is being drawn: a name in tube.MODEL; None: the chin of tube.LADY


def tubed(T, at=(0, 0)):
    """The neck of this portrait after tube.py."""
    import tube
    return tube.shape(lambda x, y: T(x, y)[:2], lambda p: (p[0] - at[0], p[1] - at[1]), WHO)


def sides(T, at=(0, 0), out=1.):
    """(far side, near side), points with their corner mark, from the head down to the shoulders."""
    global LAST
    if tubes(): import tube; B = chest(at, out); q = tubed(T, at); far, near, tick, edge = tube.lines(q); far, near = ([(*B(x, y), e) for x, y, e in K] for K in (far, near)); LAST = dict(near=[p[:2] for p in near], far=[p[:2] for p in far], T=T, q=q, at=at); return far, near
    B = chest(at, out); mid = lambda p, q, f, bow: (p[0] + (q[0] - p[0]) * f + bow, p[1] + (q[1] - p[1]) * f); r = lambda *K: [(*p[:2], 0) for p in K]
    j, k = T(-12, 122), B(-13, 172); far = r(j, mid(j, k, .5, 1.0), k, B(-15, 187), B(-22, 199), B(-37, 209), B(-56, 217), B(-79, 226))      # a portrait's chin stands 12 further to the left over the chest than on the posed bodies
    j, k = T(50, 84), B(54, 168); near = r(j, mid(j, k, .33, -1.6), mid(j, k, .68, -1.4), k, B(57, 183), B(64, 196), B(77, 207), B(97, 217), B(128, 228), B(166, 241)); LAST = dict(near=[p[:2] for p in near], far=[p[:2] for p in far], T=T); return far, near


def body(T, low, at=(0, 0), out=1.):
    """The whole bare shape: down the far side, along low (the lower edge, far to near, with corner marks), up the near side."""
    far, near = sides(T, at, out); return far + low + near[::-1] + [(*T(62, 50)[:2], 1), (*T(20, 60)[:2], 1)], far, near


def shade(c, T, S2, at=(0, 0)):
    """The head's shadow, inside the neck: a shallow step under the chin, then down the near side to the foot of the trapezius; the shoulders stay in the light."""
    B = chest(at); H = lambda x, y: T(x, y)[:2]; h, b = H(28, 158), B(28, 167)
    if tubes(): import tube; edge = tube.lines(tubed(T, at))[3]; fill(c, [(*B(x, y), e) for x, y, e in edge] + [(*B(150, 200), 1), (*B(130, 160), 1), (*H(84, 90), 1), (*H(120, 20), 1), (*H(0, 60), 1), (*H(-60, 88), 1)], S2); return
    fill(c, [(*H(-60, 88), 1), (*H(-24, 141), 1), (*H(-6, 153), 0), (*H(16, 160), 0), ((h[0] + b[0]) / 2, (h[1] + b[1]) / 2, 0), (*B(38, 180), 0), (*B(48, 192), 0), (*B(61, 199), 1), (*B(96, 190), 1), (*B(100, 160), 1), (*H(84, 90), 1), (*H(120, 20), 1), (*H(0, 60), 1)], S2)


def lines(c, SL, at=(0, 0)):
    """The tendon to the pit of the throat and the two collar bones."""
    B = chest(at); k = lambda s: [(*B(x, y), e) for x, y, e in row(s)]
    if tubes(): [inner(c, k(s), SL, None, .30, .7) for s in ("38,222.5 50,218.5 65,216.5 84,217.5", "3,223.5 -7,221 -22,220.5")]; return
    inner(c, k("37,181 32,199 25,213"), SL, W * .66, .7, .3); inner(c, k("31,222 45,217 68,213 97,211"), SL, None, .10, .7); inner(c, k("11,223 -3,218 -21,216 -36,217"), SL, None, .10, .7)


def string(at=(0, 0), step=.5, text=ROW, dy=0):
    B = chest(at)
    if tubes() and text == ROW and LAST and 'q' in LAST: import tube; return line([(*B(x, y + dy), e) for x, y, e in tube.ring(LAST['q'], 215)], step=step)
    return line([(*B(x, y + dy), e) for x, y, e in row(text)], step=step)
