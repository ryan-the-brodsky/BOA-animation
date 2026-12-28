"""gentlemen.py: a gentleman with short hair and a side parting, as an example of a man's head on this construction. Three-quarter view, looking left; units of parts.py.

    head(c, P, look, open, mouth, brow)       the head alone, for a posed body: with b.head(c, x0=14): gentlemen.head(c, P)
    draw(c, light, ...)                       a portrait in a tail coat, with neck and neckcloth
    P = Pal(GENTLEMAN, light)                 his colours, from head to foot; a new person is a new list of numbers and colours, never a new construction

He has nobody's face: these are the middle numbers of face34.MAN. His head is built from the skull (skull.py), HE is all there is to it."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *
from face34 import MAN
import facefront
from skull import other
import contextlib, skull, throat, cravat as CR

GENTLEMAN = dict(skin=['#f0d8c5', '#cc9a86', '#9a6458', '#502a2b'], lip=['#a9625e', '#7b4042', '#4c222a', '#441d22'], hair=['#5f4738', '#3f2d28', '#281b1b', '#150d0f'], shine=['#a98668'], lash=['#241419', '#241419', '#241419'],
                 eye=['#6b7f90', '#4a5b6b'], eyelight=['#a8bccb'], eyedark=['#3c4e5f'], eyerim=['#1d2833'], eyepupil=['#0f151c'], eyewhite=['#f1ecee', '#bcb0c0'], glint=['#ffffff'], linen=['#f7f4f4', '#bfb7cf', '#8f86a6', '#4a4260'], pearl=['#f7f2ef', '#c0b0c2', '#8f7f9c', '#4b3a5a'],
                 coat=['#526a87', '#354761', '#212e43', '#0b111b'], collar=['#37496a', '#222f49', '#151e30', '#080c15'], vest=['#e8dfcd', '#b6a692', '#857464', '#443a33'], breeches=['#dcd5ca', '#a2999a', '#7c7379', '#453e46'], stocking=['#f1ece6', '#bbb2c1', '#90869c', '#4b4456'], shoe=['#37333f', '#201d27', '#15131b', '#0d0c12'],
                 gold=['#e8c06a', '#a27036', '#6b4423', '#3a2112'], brass=['#e8c06a', '#a27036', '#6b4423', '#3a2112'])
M = dict(MAN, sex='man', under=47, skull="430,560 460,330 400,150 130,110 -70,200!", ear=(50, 22, 80, 77), mouth=(38, 206, 832), sockets=(), lids=None, fold=6.0,      # about thirty, open, brave everywhere except before one door. The far outline breaks at brow, socket and cheekbone, the far eye is two thirds of the near one: the features turn with the skull
    contour="-104,270 -121,380 -127,456 -106,534 -118,594 -127,646 -113,706 -84,782 -51,854 -18,918 12,966 42,997 88,1008 136,991! 212,948 284,898 344,840! 372,770 396,694 414,606", shade="322,180! 334,320 336,430 330,520 326,590! 346,640 358,700 338,770 292,836 238,890 190,944 128,992 74,1040! 480,1040! 480,180!",
    near=dict(up="166,562 186,535 222,519 278,518 316,541", lo="174,569 204,585 250,589 294,577 316,544", iris=(240, 550, 8.4, 11.8), lash=(1.0, 3.2, 5.0, 5.6, 2.8), wing=(3.0, 1.4)),
    far=dict(up="22,563 9,538 -14,523 -41,524 -63,543", lo="18,568 -2,582 -28,585 -50,573 -63,546", iris=(-22, 551, 5.6, 11.2), lash=(.9, 3.0, 4.6, 4.6, 2.2), wing=(1.0, 1.0)),
    brows=("102,508 168,488 244,476 310,483 350,505", "26,503 -13,485 -58,477 -98,493"), browfat=((1.6, 3.6, 3.6, 2.4, .4), (1.8, 3.8, 3.0, .5)), nose="64,560 48,610 22,656 6,694 18,726 48,742")
PIVOT = (32, 124)

# ---- his head, built from the skull (skull.py says what each number is): parted over the near eye, one wave across the forehead to the far temple, the near side combed back over the ear
HE = dict(M=M, cast=(-110, 352, 66), lines=("172,596 198,609 230,614",), cheek="414,646! 390,702 352,748 312,792 284,840 234,902 166,956! 222,950! 288,900! 346,842! 376,770 404,696!",
    soft=("16,538! -8,522 -48,514 -86,526! -54,528 -24,531 2,548!", "158,560! 162,532 186,508! 182,530 176,548 172,566!"), parting="352,250! 366,190 396,106", hairs=("520,60 600,110 660,190",), loose=(("300,238 262,300 244,370 252,430", 13), ("196,250 142,312 110,390 106,462", 17), ("400,300 408,372 392,450", 12)), hair=[
    dict(behind=True, groups=[("440,400 520,520 540,680", (110, 150, 90), 0, None, 'tied'), ("500,340 640,440 660,590 588,770", (120, 180, 150, 0), 0, None, 'thick2'), ("470,420 580,530 596,680 536,820", (110, 140, 110, 0), 10, None, 'thick')]),
    dict(groups=[("356,250 262,208 140,226 30,290 -52,380 -96,470", (20, 74, 98, 84, 50, 0), 12, None, 3, (.66, .72)), ("376,184 262,112 110,134 -20,214 -100,324 -130,450", (44, 118, 162, 142, 84, 0), 26, (.36, .32), 'thick3'),
                 ("430,46 290,22 130,30 -20,106 -112,226 -144,340 -156,430", (92, 100, 114, 110, 86, 50, 0), 18, (.40, .44), 'thick2'), ("356,254 300,236 236,254 188,304 164,360", (8, 28, 32, 20, 0), 10, None, 0)]),
    dict(roots=False, groups=[("372,266 428,330 450,416 440,496 414,574", (12, 38, 46, 30, 0), 7, None, 0), ("384,268 414,316 418,376 402,430", (8, 20, 16, 0), 6, None, 0), ("358,262 440,264 524,330 572,430 580,548", (20, 84, 116, 96, 0), 13, None, 'thick', (.50, .44)),
                 ("376,190 480,170 586,258 640,394 640,540 590,672", (44, 114, 152, 144, 110, 0), 16, (.34, .28), 'thick3', (.60, .52)), ("372,56 500,62 614,142 678,280 684,430 654,580 594,706", (92, 100, 112, 110, 94, 66, 0), 14, (.38, .32), 'thick2', (.64, .56))])])


def neck(c, P, tilt, dx, dy, low=210, who=None):
    """low: where the cloth covers it. -> its outline"""
    return throat.man(c, P, (who or HE)['M'], lambda x, y: turn((x, y), tilt, PIVOT, dx, dy), low=low)


@contextlib.contextmanager
def on_the_neck(c, N):
    """Neckcloth and bow, drawn from -34 to 100, on the width of this neck (what neck() gives back): they cover it from edge to edge."""
    x0, x1 = min(p[0] for p in N[1:4]) - 6, max(p[0] for p in N[4:7]) + 5; c.save(); c.translate(x0, 0); c.scale((x1 - x0) / 134, 1); c.translate(34, 0)
    try: yield
    finally: c.restore()


def coat(c, P, s, darks, folds=()):
    fill(c, s, P['coat'])
    with inside(c, s):
        for d in darks: fill(c, d, P['coat2'])
    cline(c, s, P['coat_'], None, .02, .02)
    for f_ in folds: inner(c, f_, P['coat_'], .8, .2, .8)


def head(c, P, look=(-.8, 0), open=.80, mouth='shut', brow=(-4, 2), sway=0, who=None, **k): return skull.head(c, P, who or HE, look, open, mouth, brow, sway, **k)


def bust(c, P, open=.80, mouth='shut', look=(-.8, 0), brow=(-4, 2), tilt=4, lean=-2, dx=2, dy=6, who=None, **k):
    """The portrait: tail coat, waistcoat, and the neckcloth of the posed body (cravat.py): wound round the neck, tied, held by the points of the collar. rulers/neckcheck.py men measures the neck between jaw and cloth."""
    T = lambda x, y: turn((x, y), tilt - lean, PIVOT, dx, dy); back = lambda: posed(c, lean, (30, 260))
    with back():
        coat(c, P, "-34,190! -92,212 -142,240 -166,290 -178,364 -182,470! 278,470! 272,366 256,292 218,238 152,206 92,184! 78,160! -26,180!", ("150,206! 206,246 226,304 224,470! 300,470! 300,200!", "-126,236! -120,302 -130,384 -134,470! -200,470! -200,240!"), ("204,284 192,356 198,446", "-124,288 -114,352 -118,436", "150,214 178,236 196,270"))
        w = "-22,214! -30,280 -26,360 -10,470! 92,470! 84,360 76,280 70,206!"; fill(c, w, P['vest']); shade(c, w, "44,220! 56,300 60,470! 110,470! 100,200!", P['vest2']); cline(c, w, P['vest_'], .8, .02, .02)
        for y in (330, 366, 402, 438): c.drawPath(oval(16 + (y - 330) * .05, y, 3.4, 3.6), paint(P['gold_'])); c.drawPath(oval(16 + (y - 330) * .05, y, 2.6, 2.8), paint(P['gold']))
        for s, d in (("-24,170! -50,196 -78,240 -88,298 -56,340 -28,382! -22,300 -14,240 -10,206!", "-70,300! -50,304 -28,340! -28,390!"), ("84,140! 112,176 138,230 152,298 124,342 88,402! 78,324 62,264 38,214! 66,198 78,172!", "88,146! 104,196 114,256 98,330 88,402! 180,340! 170,150!")): fill(c, s, P['coat']); shade(c, s, d, P['coat2']); cline(c, s, P['coat_'], None, .02, .02, .5, closed=True)
        CR.collar(c, P); N = CR.neck(c, P, (who or HE)['M'], T)
        with CR.wound(c, N): CR.cravat(c, P, T); CR.bow(c, P)
    with posed(c, tilt, PIVOT, dx, dy): head(c, P, look, open, mouth, brow, who=who, **k)
    with back(), CR.wound(c, N): CR.point_near(c, P)                                                                          # it stands before the jaw


def draw(c, light='room', tilt=5, base=None, **k): bust(c, Pal(base or GENTLEMAN, light), tilt=tilt, **k)


# ---- from the front: turned by a few degrees, nothing is mirrored; the parting where it is in the other view
FRONT = dict(facefront.MAN, sex='man', skull="250,170 180,96 0,70 -180,96 -240,170", sockets=(), lids=None, fold=6.0, lift=6, mouth=(-78, 74, 834), shade="200,170! 208,300 214,400 210,480 208,560 200,640! 172,752! 166,804 162,850! 142,905 108,978! 200,1120! 480,1120! 480,170!",
    left="-246,262 -256,372 -254,452 -242,528 -250,594 -246,652 -236,712 -226,762 -212,812! -178,866 -134,916 -92,962 -54,994 -8,1004", right="256,262 268,372 266,452 254,528 264,594 259,652 248,712 238,762 224,812! 190,866 144,916 96,962 48,994 -8,1004", ears=((-.246, .496, -.312, .742), (.262, .494, .334, .746)),
    lefteye=dict(up="-66,566 -88,540 -124,524 -172,522 -210,544", lo="-73,572 -102,588 -146,592 -186,580 -210,547", iris=(-142, 554, 8.0, 11.6), lash=(1.0, 3.0, 4.6, 5.2, 2.6), wing=(2.4, 1.4)),
    righteye=dict(up="62,565 82,538 118,521 168,519 208,542", lo="69,571 99,587 144,591 184,579 208,545", iris=(136, 553, 8.4, 11.8), lash=(1.0, 3.2, 5.0, 5.6, 2.8), wing=(3.0, 1.5)),
    brows=("-52,508 -112,492 -176,484 -236,502", "42,507 104,489 170,481 232,500"), browfat=((1.6, 3.5, 3.5, 2.3, .4), (1.6, 3.7, 3.7, 2.4, .4)))
HE_FRONT = dict(M=FRONT, cast=(-262, 124, 64), parting="112,250! 126,190 150,108", lines=("-86,602 -114,615 -146,619", "80,600 110,614 142,618"), loose=(("62,236 20,298 0,368 10,426", 13), ("-50,250 -100,312 -128,390 -126,460", 17), ("212,300 222,372 206,446", 12)), hair=[
    dict(behind=True, groups=[("-190,300 -286,430 -292,570 -246,700", (120, 140, 96, 0), 0, None, 'thick'), ("200,300 300,420 312,570 262,716", (120, 150, 104, 0), 0, None, 'thick2')]),
    dict(groups=[("114,250 20,206 -96,222 -190,290 -246,382 -262,472", (20, 76, 100, 86, 52, 0), 12, None, 3), ("134,186 22,110 -120,130 -234,212 -292,330 -306,462", (44, 118, 160, 142, 86, 0), 24, (.36, .32), 'thick3'), ("176,52 44,24 -108,30 -236,108 -306,228 -324,350 -322,450", (92, 100, 114, 110, 88, 52, 0), 16, (.40, .44), 'thick2')]),
    dict(roots=False, groups=[("122,264 176,318 214,398 232,478 226,548", (12, 40, 48, 32, 0), 7, None, 0), ("120,258 196,270 262,340 294,430 290,530", (20, 80, 104, 84, 0), 12, None, 'thick', (.46, .40)), ("134,190 226,172 304,252 334,376 322,504", (44, 104, 124, 104, 0), 15, (.34, .28), 'thick3', (.58, .50)), ("128,56 240,66 326,146 362,274 356,404 326,520", (92, 98, 104, 98, 76, 0), 13, (.38, .32), 'thick2', (.62, .54))])])


def head_front(c, P, look=(0, 0), open=.80, mouth='shut', brow=(-4, 2), sway=0, who=None, **k): return skull.head(c, P, who or HE_FRONT, look, open, mouth, brow, sway, **k)


def draw_front(c, light='room', tilt=-5, base=None, who=None, dx=0, dy=4, **k):
    """The portrait from the front. The head never stands straight on straight shoulders: that is a mask"""
    P = Pal(base or GENTLEMAN, light); L, L2, LL = P['linen'], P['linen2'], P['linen_']; T = lambda x, y, e=0: (*turn((x, y), tilt, (0, 128), dx, dy)[:2], e)
    with posed(c, 1.5, (0, 260)):
        coat(c, P, "-58,184! -122,210 -180,240 -212,292 -226,366 -232,470! 230,470! 226,372 214,300 186,250 128,216 62,190!", ("120,214! 172,250 188,310 184,470! 260,470! 250,214!", "-196,262! -192,330 -200,470! -250,470! -240,262!"), ("-176,280 -168,350 -172,430", "160,292 152,360 158,436", "110,216 140,240 156,276"))
        w = "-18,212! -26,300 -30,470! 34,470! 30,300 16,212!"; fill(c, w, P['vest']); shade(c, w, "8,220! 14,320 12,470! 60,470! 60,200!", P['vest2']); cline(c, w, P['vest_'], .8, .02, .02)
        for y in (330, 366, 402, 438): c.drawPath(oval(-2, y, 3.4, 3.6), paint(P['gold_'])); c.drawPath(oval(-2, y, 2.6, 2.8), paint(P['gold']))
        for s, d in (("-54,172! -90,204 -112,250 -118,312 -78,352 -36,394! -30,312 -26,254 -14,214!", "-92,318! -66,322 -36,352! -36,400!"), ("54,176! 94,208 118,256 126,318 84,358 40,400! 34,316 28,256 14,216!", "60,182! 78,226 88,290 70,348 40,402! 160,340! 150,170!")): fill(c, s, P['coat']); shade(c, s, d, P['coat2']); cline(c, s, P['coat_'], None, .02, .02, .5, closed=True)
        fill(c, "-62,136! 62,134! 68,166 63,212! -63,210! -67,166", P['collar2'])      # the inside of the collar: between it and the neckcloth one does not see the room
        for s, d in (("-60,206! -64,164 -60,130! -73,121 -85,129! -101,164 -117,198 -132,224! -98,238 -74,226!", "-84,118! -92,160 -100,200 -112,240! -150,240! -120,118!"), ("61,208! 66,164 62,128! 76,119 89,127! 105,164 121,200 136,228! 102,242 76,228!", "74,116! 82,160 84,204 78,244! 150,244! 130,116!")): fill(c, s, P['collar']); shade(c, s, d, P['collar2']); cline(c, s, P['collar_'], None, .02, .02, .5, closed=True)
    N = [T(-46, 60, 1), T(-46, 104), (-46, 150, 1), (48, 150, 1), T(47, 104), T(48, 60, 1)]; fill(c, N, P['skin'])
    with inside(c, N): fill(c, [T(-70, 60, 1), T(-46, 112), T(-24, 134), (0, 148, 0), (10, 170, 1), (70, 170, 1), T(80, 60, 1)], P['skin2'])
    cline(c, N[:3], P['skin_'], W, .1, .1); cline(c, N[3:], P['skin_'], W * 1.1, .1, .1)
    B = "-54,122! -34,137 -4,143 28,138 52,120! 62,144 64,172 58,198 38,214 2,222 -34,214 -56,196 -63,170 -62,144!"; fill(c, B, L)
    with inside(c, B):
        fill(c, [T(-60, 100, 1), T(-46, 132), T(-20, 150), T(4, 156), T(30, 146), T(60, 112, 1), T(60, 60, 1), T(-60, 60, 1)], L2)
        for s in ("62,140! 44,164 16,180 -8,185! 20,186 48,176 66,158!", "64,166! 46,188 22,199 -4,203! 24,206 54,196 66,184!", "-62,166! -48,184 -28,194! -48,194 -64,182!", "30,130! 44,160 42,200 26,226! 80,220! 80,120!"): fill(c, s, L2)
    cline(c, B, LL, .95, .02, .02, closed=True); [inner(c, s, LL, .72, .12, .6) for s in ("-60,150 -40,170 -8,180", "62,138 44,163 14,180 -10,184", "64,164 46,187 20,199 -6,203", "-62,168 -46,185 -20,196")]
    c.save(); c.translate(8, -4); CR.bow(c, P); c.restore()
    with posed(c, tilt, (0, 128), dx, dy): head_front(c, P, who=who, **k)


def person(name, who=HE, base=GENTLEMAN, **body):
    """cast/karl.py, whole: from gentlemen import *; M, BASE, draw, posed, behind = person('karl', other(HE, M=dict(mouth=(50, 180, 850))), dict(GENTLEMAN, hair=['#3a3f4c', '#24272f', '#17191f', '#0b0c0f']), age=45)"""
    return skull.person(name, who, base, sys.modules[__name__], **body)


def person_front(name, who=HE_FRONT):
    """cast/karl_front.py, whole: from gentlemen import *; M, BASE, draw = person_front('karl')      his colours come from cast/karl.py"""
    return skull.person_front(name, who, sys.modules[__name__])
