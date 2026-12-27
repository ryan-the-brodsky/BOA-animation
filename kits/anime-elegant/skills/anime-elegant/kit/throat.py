"""throat.py : the bare neck of the portraits in three-quarter view, looking left: the same outline as wear.neck draws on the posed bodies, so a close-up and a waist shot show the same neck. Measured on 14 real frames (rulers/neckruler.py); neckcheck.py portraits reads LAST and refuses what lies outside.
The near side leaves the jaw in front of the ear lobe, one easy curve down; the outline turns into the shoulder clearly below the chin; one hollow line out to the shoulder; it never swells outwards. The head sits DOWN units lower than in the old drawings: give that to dy.

man() is the neck of a man, between his jaw and an open or a shut collar; everything else here is a lady's.
T turns a point of the head (parts.turn), at = where the pit of this chest lies against a lady's (20,216), out = breadth of these shoulders."""
from parts import *
DOWN = 9; LAST = None
NOTES = None        # rulers/look.py lays a list here: every neck of a man on a posed body leaves its outline in it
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


# ---- men -------------------------------------------------------------------------------------------------------------
FRONT, NAPE = -.08, .80                                             # where the throat begins and where the nape goes down, from the tip of the chin, in E (middle of the eyes to the chin). 24 real men: -.25 to +.09, and .69 to 1.05 across


def man(c, P, M, T, low=212, at=(0, 0), nape=None, lit=True, line=1., on=None):
    """The bare neck of a man in three-quarter view, looking left. It begins under the TIP of the chin and goes straight down into the collar; the collar stands round it, not in front of a gap. As long as every portrait drew this by hand,
    "behind the chin", one saw a black hole under the jaw where a collar was open, and a thin column behind it. M: the measures of his head. T: the turn of the head: the upper end goes with it, the lower end stays in the collar. on: the posed body that wears it. -> its outline"""
    C = q(M['contour']); x, y = max(((a, b) for a, b, _ in C), key=lambda p: p[1]); e = [(M[k]['iris'][0] * .236 - 50, M[k]['iris'][1] * .236 - 98) for k in ('near', 'far')]; E = math.hypot(x - (e[0][0] + e[1][0]) / 2, y - (e[0][1] + e[1][1]) / 2)
    f, n = x + FRONT * E, x + (NAPE if nape is None else nape) * E; a, b, g = T(f + .01 * E, y - .09 * E), T(f, y + .06 * E), at[0]
    N = [(*a[:2], 1), (*b[:2], 0), (f + .02 * E + g, y + .30 * E, 0), (f - .01 * E + g, low, 1), (n + .24 * E + g, low, 1), (n + .07 * E + g, y + .27 * E, 0), (n + g * .5, y + .03 * E, 0), (*T(n + .01 * E, y - .20 * E)[:2], 0), (*T(n + .11 * E, y - .54 * E)[:2], 0), (*T(n + .13 * E, y - .93 * E)[:2], 1), (*T(x + .62 * E, y - .74 * E)[:2], 1)]
    if NOTES is not None and on is not None: NOTES.append(dict(who=on.who, u=on.u, M=M, T=T, N=N))
    fill(c, N, P['skin'] if lit else P['skin2'])
    if lit:                                                          # the jaw throws one shadow with a slanting edge; behind the muscle the nape catches the light
        with inside(c, N): fill(c, [(*T(x - .3 * E, y - .2 * E)[:2], 1), (f - .5 * E, low + 5, 1), (x + .44 * E + g, low + 5, 1), (x + .50 * E + g, y + .36 * E, 0), (x + .59 * E + g * .5, y + .07 * E, 0), (*T(x + .77 * E, y - .50 * E)[:2], 1), (*T(x + .72 * E, y - .83 * E)[:2], 1)], P['skin2'])
    cline(c, [N[1], N[2], (f + .005 * E + g, y + .52 * E, 0)], P['skin_'], W * line, .05, .4); cline(c, N[5:10], P['skin_'], W * 1.1 * line, .1, .1); return N
