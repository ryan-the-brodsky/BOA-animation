"""gentlemen.py: a gentleman with short hair and a side parting, as an example of a man's head on this construction. Three-quarter view, looking left; units of parts.py.

    head(c, P, look, open, mouth, brow)       the head alone, for a posed body: with b.head(c, x0=14): gentlemen.head(c, P)
    draw(c, light, ...)                       a portrait in a tail coat, with neck and neckcloth
    P = Pal(GENTLEMAN, light)                 his colours, from head to foot; a new person is a new list of numbers and colours, never a new construction

He has nobody's face: these are the middle numbers of face34.MAN. The hair is made as up.py says: one mass, wedges of shadow along the comb, a broken shine."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *
from face34 import face34, axis, MAN
import contextlib, up

GENTLEMAN = dict(skin=['#f0d8c5', '#cc9a86', '#9a6458', '#502a2b'], lip=['#a9625e', '#7b4042', '#4c222a', '#441d22'], hair=['#5f4738', '#3f2d28', '#281b1b', '#150d0f'], shine=['#a98668'], lash=['#241419', '#241419', '#241419'],
                 eye=['#6b7f90', '#4a5b6b'], eyelight=['#a8bccb'], eyedark=['#3c4e5f'], eyerim=['#1d2833'], eyepupil=['#0f151c'], eyewhite=['#f1ecee', '#bcb0c0'], glint=['#ffffff'], linen=['#f7f4f4', '#bfb7cf', '#8f86a6', '#4a4260'], pearl=['#f7f2ef', '#c0b0c2', '#8f7f9c', '#4b3a5a'],
                 coat=['#526a87', '#354761', '#212e43', '#0b111b'], collar=['#37496a', '#222f49', '#151e30', '#080c15'], vest=['#e8dfcd', '#b6a692', '#857464', '#443a33'], breeches=['#dcd5ca', '#a2999a', '#7c7379', '#453e46'], stocking=['#f1ece6', '#bbb2c1', '#90869c', '#4b4456'], shoe=['#37333f', '#201d27', '#15131b', '#0d0c12'],
                 gold=['#e8c06a', '#a27036', '#6b4423', '#3a2112'], brass=['#e8c06a', '#a27036', '#6b4423', '#3a2112'])
M = axis(dict(MAN), 'man')
PIVOT = (32, 124)

# ---- his hair: parted over the near eye, one wave across the forehead to the far temple, the near side combed back over the ear
CAP = "-79,4! -86,-18 -89,-48 -77,-79 -47,-100 -5,-108 40,-105 78,-90 103,-62 113,-28 111,2 102,28 90,50 79,69! 77,60 78,50! 79,38 75,22 66,11 55,8! 54,18 52,28 48,38! 44,30 42,20! 44,4 42,-14 36,-32! 33,-40 30,-47! 16,-36 -4,-29 -22,-27! -26,-18 -34,-8! -34,-18 -38,-25! -48,-20 -57,-10 -62,2! -62,-8 -65,-15! -72,-8!"
NAPE = "76,2! 100,-4 104,26 94,50 82,70! 77,66 74,56! 72,42 70,24!"
K = dict(D=("130,-40! 112,-34 97,-22! 113,-17 101,-6 86,0! 105,5 94,17 80,22! 95,30 86,42 79,46! 84,54 80,72! 130,72!", "-79,4! -80,-14 -80,-32! -86,-50! -100,-40! -100,8!"),
         W=(("28,-52 4,-70 -30,-71 -64,-52", 6.4), ("24,-47 -4,-58 -36,-56 -68,-34", 6.0), ("16,-41 -8,-46 -34,-42 -58,-23", 4.4), ("36,-56 60,-67 88,-53 106,-26", 6.4), ("38,-42 60,-46 84,-30 98,-4", 6.0), ("43,-24 60,-27 76,-13 88,12", 5.0), ("46,-4 56,-6 68,-1 76,10", 3.4)),
         L=(("31,-47 29,-64 34,-84 44,-98", 1.05, .02, .6), ("20,-60 -6,-78 -40,-80", .9, .06, .7), ("42,-60 62,-77 84,-74", .9, .06, .7), ("40,-34 58,-37 74,-26", .9, .06, .7), ("6,-50 -16,-53 -40,-47", .9, .06, .7), ("-14,-44 -24,-38 -30,-24", .9, .1, .5), ("-44,-46 -56,-32 -60,-14", .9, .1, .5)),
         S=(("-34,-86 -18,-92 0,-94", 4.8), ("-54,-73 -46,-79 -38,-83", 3.2), ("60,-88 73,-79 82,-68", 4.6), ("86,-62 91,-54 94,-46", 2.6)))
UNDER = (("14,-35 0,-30 -14,-28", 3.0, -1), ("-40,-24 -48,-20 -54,-13", 2.2, -1))


def neck(c, P, tilt, dx, dy, stout=0, low=210):
    """It begins behind the chin and stands directly under the lobe of the ear: .58 to .88 of the way from eye to chin, in eight men of real frames (rulers/neckcheck.py men). The jaw throws one shadow with a slanting edge; behind the muscle the nape catches the light. stout: units more on the near side. low: where the cloth covers it."""
    T = lambda x, y: turn((x, y), tilt, PIVOT, dx, dy); a, b, w = T(-14, 122), T(-11, 142), stout
    N = [(*a, 0), (*b, 0), (-8, 170, 0), (-10, low, 1), (60 + w + max(0, low - 168) * .43, low, 1), (60 + w, min(low - 6, 168), 0), (54 + w, 142, 0), (55 + w, 118, 0), (*T(63 + w, 82), 0), (*T(65 + w, 40), 1), (*T(30, 60), 1)]; fill(c, N, P['skin'])
    with inside(c, N): fill(c, [(*a, 1), (-30, 215, 1), (12 + w, 215, 1), (19 + w, 178, 0), (28 + w, 146, 0), (*T(47 + w, 86), 1), (*T(42 + w, 50), 1)], P['skin2'])
    cline(c, N[5:9], P['skin_'], None, .1, .1)


@contextlib.contextmanager
def on_the_neck(c, x, k):
    """Neckcloth and collar on the width of this neck: narrower by k, away from their far edge x."""
    c.save(); c.translate(x, 0); c.scale(k, 1); c.translate(-x, 0)
    try: yield
    finally: c.restore()


def coat(c, P, s, darks, folds=()):
    fill(c, s, P['coat'])
    with inside(c, s):
        for d in darks: fill(c, d, P['coat2'])
    cline(c, s, P['coat_'], None, .02, .02)
    for f_ in folds: inner(c, f_, P['coat_'], .8, .2, .8)


def head(c, P, look=(-.8, 0), open=.80, mouth='shut', brow=(-9, 3), **k):                                             # brow: with the inner ends as the model has them he looks angry
    HL = P['hair_']; fill(c, NAPE, P['hair2']); cline(c, NAPE, HL, W * .9, .0, .0, closed=True); inner(c, "94,6 92,30 84,54", HL, None, .3, .6)
    face34(c, P, dict(M, skull="410,560 440,330 380,140 120,70 -40,130!"), look, open, mouth, brow, fringe="-94,14! -80,12! -73,0 -66,-4! -62,11! -57,-1 -47,-13 -38,-17! -35,1! -27,-11 -20,-20! -2,-22 16,-29 31,-40! 38,-28 46,-8! 60,4! 90,0! 70,-70! -90,-60!", **k)
    up.mass(c, CAP, P, K, w=0); up.underside(c, CAP, P, UNDER); cline(c, CAP, HL, W * .98, .0, .0, closed=True)


def bust(c, P, open=.80, mouth='shut', look=(-.8, 0), brow=(-9, 3), tilt=4, lean=-2, dx=2, dy=6):
    """The portrait: tail coat, waistcoat, neckcloth. Between jaw and collar one sees the neck, and rulers/neckcheck.py men measures it."""
    L, L2, LL = P['linen'], P['linen2'], P['linen_']
    with posed(c, lean, (30, 260)):
        coat(c, P, "-30,196! -74,214 -108,240 -124,290 -130,360 -132,460! 222,460! 218,360 206,284 178,236 122,208 88,184! 78,160! -26,180!", ("120,206! 168,244 184,300 180,460! 240,460! 240,200!", "-96,236! -88,300 -92,380 -100,460! -140,460! -140,240!"), ("164,290 156,360 162,440", "-92,290 -84,350 -88,430"))
        w = "-22,214! -30,280 -26,360 -10,460! 92,460! 84,360 76,280 70,206!"; fill(c, w, P['vest']); shade(c, w, "44,220! 56,300 60,460! 110,460! 100,200!", P['vest2']); cline(c, w, P['vest_'], .8, .02, .02)
        for y in (330, 366, 402, 438): c.drawPath(oval(16 + (y - 330) * .05, y, 3.4, 3.6), paint(P['gold_'])); c.drawPath(oval(16 + (y - 330) * .05, y, 2.6, 2.8), paint(P['gold']))
        for s, d in (("-24,170! -46,196 -66,236 -74,290 -46,330 -28,372! -22,300 -14,240 -10,206!", "-66,300! -46,300 -28,330! -28,380!"), ("84,140! 108,176 126,226 138,290 114,330 86,392! 76,320 60,262 38,214! 66,198 78,172!", "84,140! 98,190 106,250 92,320 84,392! 160,330! 150,150!")): fill(c, s, P['coat']); shade(c, s, d, P['coat2']); cline(c, s, P['coat_'], None, .02, .02, .5, closed=True)
        fill(c, "44,146! 83,141! 80,172 66,200! 40,206!", P['coat3']); neck(c, P, tilt - lean, dx, dy, low=164)      # behind the nape one looks into the collar of the coat
        with on_the_neck(c, -30, .76):
            n = "-30,128! -34,160 -26,190 0,206 36,206 74,190 98,160 100,122! 70,132 20,140!"; fill(c, n, L); shade(c, n, "-30,120! 10,152 44,156 66,206! 120,206! 110,110!", L2); cline(c, n, LL, None, 0, 0, .5, closed=True); inner(c, "-32,158 0,176 40,174 98,146", LL, .7, .1, .4); inner(c, "-28,180 4,192 44,188 82,170", LL, .7, .1, .5)
            for s, d in (("4,204! -16,192 -38,196 -44,212 -34,226 -12,224!", "-40,216! -20,212 4,206! -4,230! -40,230!"), ("6,204! 24,190 46,192 54,206 46,222 24,222!", "10,208! 30,210 54,204! 54,230! 20,230!"), ("-4,214! -18,244 -14,268! 2,262! 12,270! 16,240 12,214!", "6,216! 8,244 4,272! 24,272! 24,214!")): fill(c, s, L); shade(c, s, d, L2); cline(c, s, LL, .85, 0, 0, .5, closed=True)
    with posed(c, tilt, PIVOT, dx, dy): head(c, P, look, open, mouth, brow)


def draw(c, light='room', tilt=0, **k): bust(c, Pal(GENTLEMAN, light), tilt=4 + tilt, **k)
