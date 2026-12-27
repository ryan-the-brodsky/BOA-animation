"""cravat.py: what a gentleman of about 1800 wears at his throat: a neckcloth wound up to the jaw and tied in a bow, the two points of his shirt collar, and the high velvet collar of the coat behind them. For coats.tail_coat (figures.gentleman shows how). Units of the head (parts.py)."""
import contextlib
import throat
from parts import *

PIVOT = (28, 118)          # where the head turns on the neck


def button(c, x, y, r_, P, m='gold'): c.drawPath(oval(x, y, r_ + .8, r_ + .8), paint(P[m + '_'])); c.drawPath(oval(x, y, r_, r_), paint(P[m + '2'])); c.drawPath(oval(x - r_ * .18, y - r_ * .18, r_ * .72, r_ * .72), paint(P[m]))

COLLAR = "76,150! 80,126 88,103! 98,105 104,120 110,146 117,176 128,204! 112,228 66,252! 44,224! 68,190 74,170"      # it stands close to the neckcloth and runs down to the shoulder in one slope. It was a round roll once, .64 E off the neck, like a travel pillow (film/collars.py)


def collar(c, P):
    """The high velvet collar of the coat, from behind the neck; the hair falls over it."""
    fill(c, COLLAR, P['collar']); shade(c, COLLAR, "97,103! 101,150 94,199 62,242! 74,262! 160,220! 160,96!", P['collar2']); cline(c, COLLAR, P['collar_'], W * 1.05, closed=True); inner(c, "92,112 98,144 101,176 98,202", P['collar_'], .66, .3, .7)

EDGE = "104,124 88,133 64,140 38,142 12,138 -12,131 -40,120"          # upper edge of the cravat; the chin lies in front of it
BAND = "104,124! 88,133 64,140 38,142 12,138 -12,131 -40,120! -47,142 -51,168 -51,193 -34,211 -2,222 42,218 86,204 110,183! 111,160 109,140!"


def neck(c, P, M, T, b=None):
    """What one sees between the jaw and the cloth: the inside of the collar, and before it the neck of throat.py, the same as in the portraits. M: the numbers of his head. T(x, y): where a point of the leaning head lies. -> its outline"""
    fill(c, "40,120! 90,112! 86,150 70,200! 40,200!", P['collar3']); return throat.man(c, P, M, T, low=168, on=b)


@contextlib.contextmanager
def wound(c, N):
    """Neckcloth and collar points, drawn from -51 to 111, on the width of this neck: they cover it from edge to edge."""
    x0, x1 = min(p[0] for p in N[1:4]) - 9, max(p[0] for p in N[4:7]) + 7; c.save(); c.translate(x0, 0); c.scale((x1 - x0) / 162, 1); c.translate(51, 0)
    try: yield
    finally: c.restore()


def cravat(c, P, T):
    """Wound round and round up to the jaw. T: for the shadow of the head."""
    fill(c, BAND, P['linen'])
    with inside(c, BAND):
        fill(c, [(*T(-70, 90), 1), (*T(-52, 140), 1), (*T(-27, 154), 0), (*T(7, 151), 0), (*T(38, 139), 0), (*T(70, 122), 1), (*T(112, 96), 1), (*T(0, 40), 1)], P['linen2'])
        for s in ("112,136! 90,164 54,182 14,188! 56,187 94,174 114,154!", "112,162! 92,186 60,199 30,205! 66,205 100,196 114,180!", "-53,172! -38,187 -16,196! -38,195 -56,186!", "-50,148! -40,162 -24,170! -40,169 -53,162!"): fill(c, s, P['linen2'])
    cline(c, EDGE, P['linen_'], None, .1, .1); cline(c, "-40,120 -47,142 -51,168 -51,193 -34,211 -2,222 42,218 86,204 110,183", P['linen_'], None, .1, .1); cline(c, "110,183 111,160 109,140 104,124", P['linen_'], None, .1, .2)
    for s in ("110,133 88,163 52,181 12,188 -16,183", "110,160 90,185 58,199 26,205", "-51,172 -37,187 -12,197", "-49,148 -39,162 -18,171", "106,133 92,142 72,149"): inner(c, s, P['linen_'], .72, .15, .6)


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


def point_far(c, P): N = "-26,150! -50,142 -70,120! -71,140 -62,157 -46,168!"; fill(c, N, P['linen']); shade(c, N, "-58,130! -56,148 -44,170! -10,150! -44,122!", P['linen2']); cline(c, N, P['linen_'], None, closed=True)


def point_near(c, P):
    """The shirt collar stands up before the jaw and the lobe of the ear; its foot is held by the cravat."""
    N = "33,143! 36,126 42,108! 58,120 78,113 94,96! 102,108 105,124! 88,133 64,140 38,143!"; fill(c, N, P['linen']); shade(c, N, "58,120! 78,113 95,92! 112,94! 112,128! 70,143! 74,128!", P['linen2']); cline(c, N, P['linen_'], None, closed=True); inner(c, "41,112 39,126 38,138", P['linen_'], .6, .1, .7)
