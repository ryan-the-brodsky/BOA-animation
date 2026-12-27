"""cravat.py: what a gentleman of about 1800 wears at his throat: a neckcloth wound up to the jaw and tied in a bow, the two points of his shirt collar, and the high velvet collar of the coat behind them. For coats.tail_coat (figures.gentleman shows how). Units of the head (parts.py)."""
from parts import *

PIVOT = (28, 118)          # where the head turns on the neck


def button(c, x, y, r_, P, m='gold'): c.drawPath(oval(x, y, r_ + .8, r_ + .8), paint(P[m + '_'])); c.drawPath(oval(x, y, r_, r_), paint(P[m + '2'])); c.drawPath(oval(x - r_ * .18, y - r_ * .18, r_ * .72, r_ * .72), paint(P[m]))

COLLAR = "88,140! 92,108 100,78! 121,82 136,114 142,156 132,194 102,229 66,252! 44,224! 74,186 85,162"


def collar(c, P):
    """The high velvet collar of the coat, from behind the neck; the hair falls over it."""
    fill(c, COLLAR, P['collar']); shade(c, COLLAR, "118,86! 122,138 100,196 62,242! 74,262! 160,220! 170,80!", P['collar2']); cline(c, COLLAR, P['collar_'], W * 1.05, closed=True); inner(c, "111,92 123,128 118,168 104,196", P['collar_'], .66, .3, .7)

EDGE = "106,106 88,121 64,131 38,134 12,131 -12,124 -40,112"          # upper edge of the cravat; the chin lies in front of it
BAND = "106,106! 88,121 64,131 38,134 12,131 -12,124 -40,112! -47,140 -51,168 -51,193 -34,211 -2,222 42,218 86,204 110,183! 111,156 110,130!"


def cravat(c, P, T):
    """Wound round and round up to the jaw. T(x, y): where a point of the leaning head lies, for its shadow."""
    n = [(*T(-30, 100), 1), (*T(-20, 132), 1), (30, 150, 1), (100, 140, 1), (*T(92, 60), 1), (*T(40, 40), 1)]; fill(c, n, P['skin2'])
    fill(c, BAND, P['linen'])
    with inside(c, BAND):
        fill(c, [(*T(-70, 90), 1), (*T(-52, 140), 1), (*T(-27, 154), 0), (*T(7, 151), 0), (*T(38, 139), 0), (*T(70, 122), 1), (*T(112, 96), 1), (*T(0, 40), 1)], P['linen2'])
        for s in ("112,136! 90,164 54,182 14,188! 56,187 94,174 114,154!", "112,162! 92,186 60,199 30,205! 66,205 100,196 114,180!", "-53,172! -38,187 -16,196! -38,195 -56,186!", "-50,148! -40,162 -24,170! -40,169 -53,162!"): fill(c, s, P['linen2'])
    cline(c, EDGE, P['linen_'], None, .1, .1); cline(c, "-40,112 -47,140 -51,168 -51,193 -34,211 -2,222 42,218 86,204 110,183", P['linen_'], None, .1, .1); cline(c, "110,183 111,156 110,130 106,106", P['linen_'], None, .1, .2)
    for s in ("110,133 88,163 52,181 12,188 -16,183", "110,160 90,185 58,199 26,205", "-51,172 -37,187 -12,197", "-49,148 -39,162 -18,171", "108,116 92,130 72,139"): inner(c, s, P['linen_'], .72, .15, .6)


def knotted(c, P, tails, loops, knot, fold):
    """A soft bow: tails behind, loops with their turned under-side, the knot. Each: (shape, under or None, darks, lines)."""
    L, S2 = P['linen_'], P['linen2']
    for shape, under, darks, lines in tails + loops:
        if under: fill(c, under, S2); cline(c, under, L, .84, closed=True)
        fill(c, shape, P['linen'])
        for d in darks: shade(c, shape, d, S2)
        cline(c, shape, L, .88, closed=True)
        for l in lines: inner(c, l, L, .66, .12, .6)
    fill(c, knot[0], P['linen']); shade(c, knot[0], knot[1], S2); cline(c, knot[0], L, .9, closed=True); inner(c, fold, L, .66, .2, .5)


def bow(c, P, sway=0):
    s = sway
    knotted(c, P, [(f"-20,218! -31,240 -45,266 {-58 + s * .6},296! {-45 + s * .6},299 {-31 + s * .6},309! -19,280 -10,250 -5,222!", None, ("-5,222! -15,254 -26,282 -33,312! -8,312! 6,240!",), ("-15,226 -26,254 -40,286",)),
                   (f"-6,222! 2,250 7,280 {4 + s * .8},314! {21 + s * .8},306 {41 + s * .8},305! 36,274 23,246 4,219!", None, ("4,219! 21,248 28,280 27,314! 52,314! 42,240!", "-6,222! 9,236 21,236! 12,214!"), ("0,227 13,256 19,291",))],
            [("-19,204! -33,192 -55,189 -76,197 -90,214! -76,223 -54,225 -35,222 -20,217!", "-28,216! -56,221 -78,221 -90,214! -95,226 -82,237 -58,236 -38,229 -20,219!", ("-19,206! -38,209 -54,216 -62,228! -40,230 -18,220!",), ("-22,208 -40,203 -58,203", "-22,213 -38,214 -50,219")),
             ("-1,203! 14,188 38,180 64,183 86,201! 72,214 47,221 20,221 0,218!", "18,218! 48,219 72,213 86,201! 92,215 80,229 54,233 26,229 2,220!", ("0,205! 24,204 44,210 52,224! 30,228 0,220!",), ("3,207 25,198 47,196", "3,213 24,212 40,216"))],
            ("-22,203! -11,199 1,201! 6,211 2,222! -10,226 -23,220! -26,211!", "-6,199! 0,212 -10,228! 14,228! 14,197!"), "-16,201 -13,210 -17,221")
    button(c, -9, 172, 4.4, P, 'pearl'); c.drawPath(oval(-10.6, 170.2, 1.3, 1.1), paint('#ffffff'))                               # the pearl pin


def point_far(c, P): N = "-24,146! -52,134 -80,99! -78,126 -66,150 -46,166!"; fill(c, N, P['linen']); shade(c, N, "-64,116! -60,142 -44,170! -10,150! -44,116!", P['linen2']); cline(c, N, P['linen_'], None, closed=True)


def point_near(c, P):
    """The shirt collar stands up before the jaw and the lobe of the ear; its foot is held by the cravat."""
    N = "31,135! 34,110 41,80! 60,97 80,88 97,62! 105,80 108,105! 88,121 64,131 38,135!"; fill(c, N, P['linen']); shade(c, N, "60,97! 80,88 98,58! 114,60! 114,112! 70,134! 76,112!", P['linen2']); cline(c, N, P['linen_'], None, closed=True); inner(c, "40,84 38,108 37,130", P['linen_'], .6, .1, .7)
