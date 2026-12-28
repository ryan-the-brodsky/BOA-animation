"""ladies.py: a lady with her hair pinned up, as an example of a woman's head on this construction. Three-quarter view, looking left; units of parts.py.

    head(c, P, look, open, mouth, brow, sway)      the head alone, for a posed body: with b.head(c): ladies.head(c, P)
    draw(c, light, ...)                            a portrait, with the bare neck of throat.py and the neckline of her gown
    P = Pal(LADY, light)                           her colours; a new person is a new list of numbers and colours, never a new construction

She has nobody's face: these are the middle numbers of face34.WOMAN. Her head is built from the skull (skull.py), SHE is all there is to it."""
import sys
from parts import *
from face34 import WOMAN
import facefront
from skull import other
import skull, throat, wear

LADY = dict(skin=['#f6e0d2', '#d8a798', '#a86c68', '#5a2b30'], lip=['#c25a60', '#8d3646', '#5a1c2e', '#48142a'], lid=['#d8a094', '#ad716a', '#7c4850'], hair=['#7a4a35', '#4e2c28', '#321b1e', '#1c0f14'], shine=['#c98f62'], lash=['#24121a', '#24121a', '#24121a'],
            eye=['#5f8a86'], eyelight=['#a9cbbf'], eyedark=['#2f5054'], eyerim=['#1a2c30'], eyepupil=['#0f1a1e'], eyewhite=['#f4eff2', '#bcaec4'], glint=['#ffffff'], pearl=['#f7f2ef', '#c0b0c2', '#8f7f9c', '#4b3a5a'], gold=['#e6c27a', '#a5733c', '#6b4527', '#392212'], gem=['#6fa3b8', '#44718a', '#2d4d63', '#182a3a'],
            dress=['#86a9a2', '#587a76', '#3d5858', '#213233'], lace=['#f6f0f2', '#b9abc6', '#8d7ea2', '#4b3a5a'], glove=['#f8f2ea', '#c6b4c4', '#95829f', '#4b3a5a'], shoe=['#efe3cf', '#c0a893', '#91765f', '#57422f'], stocking=['#f3e9e2', '#cdb6b2', '#a08a8c', '#5a4448'])
M = dict(WOMAN, sex='woman', under=42, skull="428,560 448,330 390,160 130,120 -60,220!", ear=(50, 30, 77, 78), mouth=(56, 198, 869), sockets=(), fold=6.8, lidshade=3.8,      # about thirty, quick, somebody who counts and does not say so. A short lower face with a round chin; the far outline breaks at brow, socket and cheekbone
    contour="-90,280 -106,390 -113,470 -97,558 -112,631 -113,688 -96,759 -66,834 -26,905 22,966 62,1009 104,1028 146,1021 200,997 254,957 304,909 344,853 373,786 393,715 412,639", shade="346,180! 358,400 356,560 358,642 366,704 342,800 272,899 182,982 92,1080! 480,1080! 480,180!",
    near=dict(up="174,607 195,573 237,552 294,555 327,580", lo="180,614 208,638 253,644 301,627 327,583", iris=(243, 599, 10.4, 13.8), lash=(.6, 2.6, 4.8, 6.0, 2.6), wing=(5.4, -2.2)),
    far=dict(up="35,609 22,578 -3,557 -32,560 -57,585", lo="32,616 15,637 -9,643 -37,629 -57,588", iris=(-11, 600, 6.8, 13.2), lash=(.5, 2.4, 4.2, 4.6, 1.8), wing=(1.2, .2)),
    brows=("150,507 210,483 278,477 334,503", "34,506 -2,483 -38,476 -70,493"), browfat=((2.0, 3.3, 2.6, .4), (1.8, 2.9, 2.1, .4)), nose="72,652 54,694 35,727 47,759 62,767")
PIVOT = (28, 122)

# ---- her head, built from the skull (skull.py says what each number is): a parting a little to the far side, two waves back over the temples to a knot high at the back
SHE = dict(M=M, cast=(-96, 372, 60), lines=("186,656 214,670 254,670",), soft=("160,592! 162,562 182,536! 178,560 172,582 168,604!", "44,592! 42,566 26,542! 28,564 32,584 38,604!"), parting="98,292! 108,226 126,160 148,100", loose=(("424,456 444,546 416,628 434,706 412,796", 26), ("408,436 428,524 416,610", 13), ("-116,470 -150,560 -132,660 -158,760", 20), ("500,690 540,780 512,880 540,960", 22)), hair=[
    dict(behind=True, groups=[("440,440 500,570 500,740", (120, 160, 110), 0, None, 'thick2')]),
    dict(behind=True, dark=False, groups=[("530,120 596,30 680,10 732,90 690,270", (120, 190, 200, 180, 110), 0, None, 'tied', (.55, .50)), ("500,70 516,-44 606,-116 722,-100 792,-10 776,120 676,236", (50, 82, 94, 94, 90, 80, 30), 10, (.36, .32), 'tied', (.66, .60)),
                                          ("560,96 576,10 640,-38 708,-12 724,70 690,156", (40, 64, 72, 68, 52, 24), 11, (.40, .36), 0, (.72, .66)), ("612,130 632,64 680,56 690,120", (24, 46, 44, 10), 6, None, 0)]),
    dict(groups=[("100,290 10,312 -60,372 -104,450 -118,540", (20, 50, 64, 56, 20), 8, None, 0, (.58, .50)), ("118,226 -6,236 -94,312 -140,420 -140,540", (60, 92, 96, 76, 30), 14, (.40, .36), 0, (.72, .62)), ("132,158 0,150 -104,222 -160,350 -162,500", (70, 84, 84, 66, 26), 10, (.42, .38), 0, (.80, .70)),
                 ("150,96 20,76 -96,136 -168,262 -180,420", (60, 72, 74, 60, 24), 12, (.44, .40), 0, (.88, .78))]),
    dict(roots=False, groups=[("484,752 540,668 612,530 664,384 700,250", (6, 70, 114, 104, 66), 10, None, 'tied', (.0, .0)), ("548,724 632,620 696,460 714,330 706,216", (8, 84, 96, 84, 56), 12, None, 'tied', (.10, .05)),
                              ("102,292 214,312 322,386 420,456 520,444 612,356 684,250", (24, 44, 58, 66, 74, 72, 60), 10, None, 'tied', (.66, .60)), ("112,232 240,240 360,308 458,358 548,324 616,248 652,186", (70, 96, 116, 116, 104, 88, 76), 16, (.36, .40), 'tied', (.78, .70)),
                              ("126,164 262,154 386,196 476,230 548,208 596,150 612,118", (76, 92, 98, 96, 86, 76, 70), 10, (.38, .36), 'tied', (.86, .80)), ("146,104 280,78 392,90 460,106 510,92 536,66 548,50", (56, 72, 84, 88, 84, 76, 70), 12, (.42, .38), 'tied')])])


def head(c, P, look=(-.6, -.1), open=.80, mouth='shut', brow=(-14, 4), sway=0, who=None, **k):                                 # brow: with the inner ends as the model has them she looks stern
    skull.head(c, P, who or SHE, look, open, mouth, brow, sway, **k)
    if (who or SHE).get('pearls', True): pearls(c, line("64,-89 80,-80 95,-67 107,-48 111,-40", step=1.), 11, 3.4, P, 5, '#ffffff')      # a string of small pearls binds the knot


def body(c, P, tilt=0, dx=0, dy=0):
    """The portrait's neck, shoulders and the neckline of her gown."""
    T = lambda x, y: turn((x, y), tilt, PIVOT, dx, dy); S, far, near = throat.body(T, [(-98, 258, 0), (-104, 330, 1), (-104, 430, 1), (206, 430, 1), (204, 300, 1), (190, 256, 0)]); fill(c, S, P['skin'])
    with inside(c, S): throat.shade(c, T, P['skin2'])
    cline(c, far + [(-98, 258, 0)], P['skin_'], None, .1, .1); cline(c, near + [(190, 256, 0)], P['skin_'], None, .1, .1); throat.lines(c, P['skin_']); wear.strung(c, throat.string(step=1.), P, 1., S)      # the pearls that she wears on a posed body, too
    D = "-84,236! -74,270 -52,300 -18,312 24,312 74,300 116,276 142,238! 168,234 194,252 208,286 212,330 208,430! -112,430! -114,340 -108,284 -98,250!"; fill(c, D, P['dress'])
    with inside(c, D): fill(c, "142,238! 134,280 116,312 104,350 112,430! 220,430! 220,240!", P['dress2']); [fill(c, q_, P['dress2']) for q_ in ("-40,310! -34,350 -36,392! -30,350!", "-6,314! 2,352 -2,396! 6,350!", "32,314! 42,352 36,396! 46,348!", "68,304! 76,344 68,386! 80,340!")]
    E = "-88,232! -78,266 -55,295 -18,306 24,306 73,294 113,271 140,234! 146,240! 119,278 76,303 25,315 -20,315 -58,303 -82,272 -93,240!"; fill(c, E, P['gold']); shade(c, E, "44,304! 73,294 113,271 140,234! 152,244! 120,284 78,306 44,316!", P['gold2']); cline(c, E, P['gold_'], .8, closed=True)
    cline(c, "-98,250 -108,284 -114,340 -112,430", P['dress_'], None, .1, .02); cline(c, "142,238 168,234 194,252 208,286 212,330 208,430", P['dress_'], None, .1, .02)


def draw(c, light='room', tilt=5, dx=12, dy=9, lean=-3, base=None, **k):
    P = Pal(base or LADY, light); dy += throat.DOWN                                                                                        # the head sits as deep on this neck as on a posed body
    with posed(c, lean, (30, 260)): body(c, P, tilt - lean, dx, dy)
    with posed(c, tilt, PIVOT, dx, dy): head(c, P, **k)


# ---- from the front: turned by a few degrees, nothing is mirrored; the parting off the middle, the knot looks out on one side
FRONT = dict(facefront.WOMAN, sex='woman', skull="250,190 180,130 0,120 -180,130 -240,190", sockets=(), fold=6.8, lidshade=3.8, lift=-5, mouth=(-70, 68, 872), shade="208,170! 216,330 222,430 218,500 216,560 208,650! 176,764! 170,808 166,850! 150,902 120,972! 200,1140! 480,1140! 480,170!",
    left="-238,262 -250,380 -250,476 -238,562 -249,632 -245,692 -231,760 -204,832 -166,900 -118,962 -72,1006 -38,1026 -6,1032", right="250,262 264,380 265,476 253,562 264,632 260,692 247,760 222,832 186,900 138,962 86,1006 42,1026 -6,1032", ears=((-.238, .522, -.294, .752), (.254, .518, .322, .756)),
    lefteye=dict(up="-65,608 -85,574 -125,553 -179,556 -223,581", lo="-70,615 -97,638 -143,644 -193,628 -223,584", iris=(-137, 599, 9.6, 13.4), lash=(.6, 2.4, 4.4, 5.4, 2.4), wing=(3.2, -.4)),
    righteye=dict(up="66,607 86,572 126,551 179,554 223,579", lo="71,614 98,637 143,644 190,627 223,582", iris=(140, 598, 10.2, 13.8), lash=(.6, 2.6, 4.8, 6.0, 2.6), wing=(3.8, -.6)),
    brows=("-51,508 -113,484 -175,478 -229,500", "52,504 116,479 182,473 240,497"), browfat=((1.8, 3.0, 2.3, .4), (2.0, 3.3, 2.6, .4)))
SHE_FRONT = dict(M=FRONT, cast=(-258, 262, 58), parting="-40,288! -34,222 -24,156 -10,104", lines=("-100,658 -130,670 -168,668", "78,656 110,670 148,668"), loose=(("-256,470 -288,560 -258,650 -282,750", 20), ("246,470 272,562 246,650 262,760", 24)), hair=[
    dict(behind=True, groups=[("-200,420 -280,520 -262,640 -196,720", (110, 110, 80, 0), 0, None, 'thick'), ("210,420 292,520 276,650 214,740", (110, 120, 90, 0), 0, None, 'thick2')]),
    dict(behind=True, dark=False, groups=[("150,140 190,40 260,10 310,70 290,180", (100, 150, 160, 150, 90), 0, None, 'tied'), ("120,120 136,10 212,-50 300,-30 344,70 320,190", (40, 72, 82, 84, 78, 40), 10, (.38, .34), 'tied', (.62, .56)), ("170,110 190,30 250,14 290,70 270,150", (30, 54, 60, 50, 20), 10, (.46, .40), 0)]),
    dict(roots=False, groups=[("-38,288 -116,306 -190,364 -238,442 -262,540", (20, 50, 62, 56, 24), 8, None, 0, (.74, .80)), ("-32,224 -136,236 -234,312 -286,416 -300,540", (72, 104, 110, 88, 34), 15, (.44, .40), 0), ("-16,130 -140,122 -256,184 -326,298 -336,440", (80, 94, 94, 78, 30), 12, (.46, .42), 0)]),
    dict(roots=False, groups=[("-38,290 58,308 146,362 212,436 252,536", (24, 48, 60, 56, 26), 8, None, 0, (.52, .46)), ("-30,226 104,234 222,308 288,414 312,540", (80, 118, 128, 104, 38), 17, (.38, .42), 0, (.62, .54)), ("-14,130 118,122 250,180 334,292 350,430", (78, 92, 96, 82, 32), 12, (.42, .38), 0, (.68, .60))])])


def head_front(c, P, look=(0, 0), open=.80, mouth='shut', brow=(-8, 3), sway=0, who=None, **k): return skull.head(c, P, who or SHE_FRONT, look, open, mouth, brow, sway, **k)


def draw_front(c, light='room', tilt=4, base=None, who=None, dx=0, dy=8, **k):
    """The portrait from the front. The head leans against the shoulders, and those are not level"""
    P = Pal(base or LADY, light); T = lambda x, y, e=0: (*turn((x, y), tilt, (0, 128), dx, dy)[:2], e); S = [T(-33, 70, 1), T(-33, 116), (-34, 158, 0), (-39, 184, 0), (-56, 199, 0), (-92, 210, 0), (-138, 222, 0), (-186, 250, 0), (-202, 320, 1), (-206, 470, 1), (206, 470, 1), (204, 316, 1), (188, 244, 0), (140, 217, 0), (94, 206, 0), (58, 196, 0), (41, 181, 0), (36, 156, 0), T(35, 116), T(35, 70, 1)]
    with posed(c, -2, (0, 260)):
        fill(c, S, P['skin'])
        with inside(c, S): fill(c, [T(-60, 90, 1), T(-33, 128), T(-12, 146), (4, 166, 0), (18, 184, 0), (44, 196, 1), (80, 196, 1), T(80, 60, 1), T(-60, 60, 1)], P['skin2'])
        cline(c, S[:9], P['skin_'], None, .1, .1); cline(c, S[11:][::-1], P['skin_'], None, .1, .1); [inner(c, s, P['skin_'], None, .35, .7) for s in ("8,220 26,215 52,213 78,216", "-10,221 -26,216 -48,214")]; wear.strung(c, line("-37,176 -28,196 0,206 30,196 40,174", step=1.), P, 1., S)
        D = "-142,226! -124,262 -86,292 -36,308 10,308 62,294 108,264 132,224! 166,223 196,246 212,300 218,470! -218,470! -212,308 -198,256 -170,227!"; fill(c, D, P['dress'])
        with inside(c, D): fill(c, "132,224! 126,270 108,312 98,370 104,470! 240,470! 240,200!", P['dress2']); [fill(c, q_, P['dress2']) for q_ in ("-72,300! -66,346 -70,392! -60,348!", "-30,310! -22,352 -28,398! -16,350!", "20,310! 30,354 24,398! 36,350!", "62,296! 70,342 62,386! 76,338!")]
        E = "-146,222! -128,260 -89,289 -37,304 11,304 61,290 105,261 129,220! 136,227! 111,267 63,298 11,313 -37,313 -92,297 -134,265 -151,229!"; fill(c, E, P['gold']); shade(c, E, "30,300! 61,290 105,261 129,220! 144,230! 112,272 64,304 30,314!", P['gold2']); cline(c, E, P['gold_'], .8, closed=True)
        cline(c, "-142,226 -170,227 -198,256 -212,308 -218,470", P['dress_'], None, .1, .02); cline(c, "132,224 166,223 196,246 212,300 218,470", P['dress_'], None, .1, .02)
    with posed(c, tilt, (0, 128), dx, dy): head_front(c, P, who=who, **k)


def person(name, who=SHE, base=LADY, **body):
    """cast/anna.py, whole: from ladies import *; M, BASE, draw, posed, behind = person('anna', other(SHE, M=dict(mouth=(50, 180, 850))), dict(LADY, hair=['#3a3f4c', '#24272f', '#17191f', '#0b0c0f']), age=45)"""
    return skull.person(name, who, base, sys.modules[__name__], **body)


def person_front(name, who=SHE_FRONT):
    """cast/anna_front.py, whole: from ladies import *; M, BASE, draw = person_front('anna')      her colours come from cast/anna.py"""
    return skull.person_front(name, who, sys.modules[__name__])
