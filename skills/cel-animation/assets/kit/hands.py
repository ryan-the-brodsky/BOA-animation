"""Twenty-one hands, from the palm and from the back (over and rest: one side only).

    python hands.py find "she holds a glass"          which hand is it, and how is it called? Five lines at most
    python look.py one.jpg w=700 hand:stem@0          that hand, large
    python look.py out.jpg w=1400 cols=1 hands@0 hands@1 hands@2 uses@0 uses@1 uses@2      all hands, and people who use them (only when you want to choose by eye)

You normally never call this file. limbs.py puts the hand on its arm and works out the thumb:   p.arm("L", "stem", touch=(x, y), aim=75, held=glass)
touch (and held) is the place named here; (0, 0) of the thing lies there. aim is the direction of the fingers: 75 to 90 when the hand comes from the viewer's left, -75 to -90 from the right.

  open flat relaxed pinch point fist       free hands. flat also lies on a table or a chest
  hold       a mug or anything 80 to 110 wide, fingers right round it. The middle of the thing
  tumbler    a glass or can, 70 to 80 wide, fingers and thumb further apart. Its middle
  stem       a glass by its stem, between finger and thumb. The stem, 45 below the bowl
  cup        a cup by its handle, thumb on top. The outer bar of the handle, the cup stands 20 to 120 further on
  pen        writing. Between finger and thumb. The pen turns with the hand, its tip 50 further on. aim 125 to 150
  press      a finger on a button: hold it 30 above, let it touch, then to="pressed" with t from 0 to 1. The fingertip, which stays where it is while the finger bends
  receiver   the handle of a telephone, 38 thick, across the fingers: four fingers round its outer side, knuckles to us, the thumb along its inner side to the earpiece, which lies on the side of the
             thumb. Its middle. The thing turns with the hand. At the ear aim 20 to 35, the elbow hangs under it. Laid down: the wrist turns first, the fingers open only when it lies
  lever      a door handle or a rail, 26 thick, across the fingers. Its middle
  edge       a sheet or a folder at its edge. Palm: thumb in front, fingers behind it. Back: fingers in front. 44 from the edge. Palm and two hands: see shows_a_page in shots/sheets.py
  tray       a tray or a plate from the side, 14 thick: thumb on top, fingers under it. aim 88. For people in side view: elbow at the waist, forearm forward
  over       the hand is BEHIND an edge and only the ends of the four fingers come over it, towards us: a shoulder, the back of a chair, a door, the top of a wall. The edge.
             The forearm comes from below or from behind the thing. If it comes from above, as on a low chair, the hand lies on it: rest, aim 170.
             aim is square to the edge, 0 for a level one. Three steps:  p.arm("R", "over", touch=(x, y), behind=True); p.draw(c); draw the thing; p.ends(c)
  rest       lies on a shoulder, a table, a rail. Only the back is drawn. The middle of the hand
  shake      the hand nearer to us shows its back, the other its palm, both with the same touch, aim 88 and -92, thumbs on top. The near one gets held=hands.clasp(skin of the other)
  knock      the knuckles that touch the door

A hand is written down as points: wrist at (0, 0), fingers up, THUMB TO THE RIGHT. That is a right hand seen from the palm, or a left hand seen from the back.
hand() mirrors it when the other hand is wanted, so the thumb follows from `own` ('right' or 'left', the owner's own hand) and `palm` (do we see the palm?).

What keeps a hand from looking stuck together:
  thumb, ball of the thumb and web are ONE line with the hand (_thumb), and their shadow is worked out for the whole hand (_dark)
  folded fingers lie side by side without gaps; from the back we see knuckles and the first joint, never the tips; from the palm we see the nails
  the fingers reach round the far edge of the thing they hold

To add a hand: copy an entry of HANDS, change the points, look at it large, then small, then on an arm."""
import numpy as np
import pen
from pen import Shape, ink, wash, shadow, tone, inside, path, at
from timing import lerp

PALM = [(-26, 26), (-29, 0), (-38, -34), (-45, -66), (-41, -88), (-12, -101), (16, -103), (43, -90), (46, -62), (40, -30), (29, 0), (26, 26)]
SLIM = [(-26, 26), (-28, 0), (-35, -34), (-41, -64), (-39, -86), (-12, -97), (14, -98), (38, -88), (41, -62), (37, -30), (28, 0), (26, 26)]
FIST = [(-26, 26), (-29, 0), (-39, -34), (-46, -64), (-45, -86), (-16, -98), (14, -100), (42, -90), (47, -62), (41, -30), (29, 0), (26, 26)]

# Four points for each finger, root to tip. T thumb, I index, M middle, R ring, L little. P palm, O the thing in the hand. grip: the point that touches.
# order: what is painted first lies at the back. nails: fingers whose nail we see. shut: folded into the palm. fold: folded away from us, seen from the back.
# tucked: the end of the thumb is behind the fingers. webto: where the web ends on the thumb, 0 to 21. crease: where the line of the thumb starts in the palm. rim: how far down the edge of the hand is drawn, where the thing lies behind it.
# along: the thing turns with the hand, by this angle. plain: no knuckles, because we see the hand from its side. thick: half the thickness at root and tip.
OPEN = dict(T=[(20, -26), (54, -50), (78, -76), (94, -106)], I=[(29, -80), (43, -128), (53, -163), (60, -190)], M=[(9, -90), (13, -144), (16, -181), (18, -211)],
            R=[(-13, -88), (-19, -141), (-24, -176), (-28, -203)], L=[(-32, -78), (-46, -118), (-56, -144), (-64, -166)], P=PALM, grip=(2, -72))
FLAT = dict(T=[(20, -26), (50, -52), (66, -82), (72, -112)], I=[(28, -80), (35, -128), (38, -160), (39, -186)], M=[(9, -90), (11, -142), (12, -177), (12, -204)],
            R=[(-12, -88), (-13, -138), (-14, -171), (-14, -197)], L=[(-31, -78), (-36, -116), (-38, -141), (-39, -163)], P=PALM, grip=(2, -120))
RELAXED = dict(T=[(18, -26), (44, -54), (52, -84), (46, -110)], I=[(26, -78), (36, -120), (34, -149), (24, -171)], M=[(8, -88), (13, -134), (8, -165), (-5, -186)],
               R=[(-12, -86), (-11, -129), (-17, -157), (-29, -175)], L=[(-29, -76), (-33, -110), (-39, -131), (-49, -146)], P=SLIM, grip=(6, -176))
PINCH = dict(T=[(18, -24), (52, -46), (82, -74), (101, -101)], I=[(28, -80), (56, -122), (85, -131), (104, -112)], M=[(10, -90), (26, -138), (34, -170), (34, -197)],
             R=[(-11, -88), (-6, -137), (-2, -170), (-3, -196)], L=[(-31, -78), (-36, -118), (-37, -144), (-39, -166)], P=SLIM, grip=(106, -112))
# four fingers folded away from us, seen from the back: from the knuckle to the first joint
KNOB = dict(I=[(33, -80), (34, -95), (35, -108), (35, -120)], M=[(11, -84), (11, -100), (11, -115), (11, -128)], R=[(-12, -82), (-12, -98), (-13, -112), (-13, -125)], L=[(-34, -76), (-35, -90), (-36, -102), (-36, -113)])
_in = lambda x, y0, y1, d=0: [(x, y0), (x + d * .3, y0 + (y1 - y0) * .33), (x + d * .7, y0 + (y1 - y0) * .67), (x + d, y1)]
# four fingers folded into the palm: from the first joint, which is the top, down to the nail
CURL = dict(M=_in(10, -110, -62, -2), R=_in(-13, -107, -60, 0), L=_in(-35, -95, -56, 2))
UP, DOWN = "PLRMIT", "TPLRMI"                                  # TP together: thumb and hand are one piece of paint
HANDS = {
    "open": dict(palm=dict(OPEN, order=UP), back=dict(OPEN, order=DOWN, nails="TIMRL")),
    "flat": dict(palm=dict(FLAT, order=UP), back=dict(FLAT, order=DOWN, nails="TIMRL")),
    "relaxed": dict(palm=dict(RELAXED, order=UP), back=dict(RELAXED, order=DOWN, nails="TIM", tucked=1)),
    "pinch": dict(palm=dict(PINCH, order="PLRMIOT"), back=dict(PINCH, order="TOPLRMI", nails="TIMRL")),
    "point": dict(palm=dict(FLAT, **{**CURL, "I": [(28, -80), (32, -130), (34, -168), (35, -200)], "T": [(16, -22), (50, -48), (42, -76), (6, -84)], "P": FIST},
                            order="IPLRMT", shut="LRM", nails="T", grip=(35, -211)),
                  back=dict(KNOB, **{"I": [(30, -80), (34, -132), (36, -170), (37, -202)], "T": [(18, -24), (48, -52), (56, -80), (44, -106)], "P": FIST},
                            order="TPLRMI", tucked=1, fold="LRM", nails="I", grip=(37, -213))),
    "fist": dict(palm=dict(CURL, I=_in(32, -104, -64, -3), T=[(16, -22), (50, -46), (42, -73), (6, -82)], P=FIST, order="OPLRIMT", shut="LRMI", nails="T", grip=(0, -88)),
                 back=dict(KNOB, T=[(18, -24), (48, -50), (57, -76), (46, -100)], P=FIST, order="OTPLRMI", tucked=1, fold="LRMI", grip=(0, -88))),
    "hold": dict(palm=dict(I=_in(33, -140, -78, -3), M=_in(10, -146, -74, -2), R=_in(-13, -143, -70, 1), L=_in(-35, -130, -66, 3),
                           T=[(16, -22), (56, -42), (60, -76), (32, -98)], P=PALM, order="POLRMIT", shut="LRMI", nails="T", grip=(0, -98)),
                 back=dict(I=[(34, -80), (37, -104), (39, -126), (39, -145)], M=[(11, -84), (13, -112), (14, -135), (14, -154)], R=[(-12, -82), (-12, -110), (-13, -132), (-13, -150)], L=[(-34, -76), (-36, -100), (-38, -120), (-38, -136)],
                           T=[(18, -24), (50, -50), (64, -82), (60, -114)], P=PALM, order="TOPLRMI", rim=-56, fold="LRMI", grip=(0, -104))),
    "tumbler": dict(palm=dict(I=_in(38, -150, -92, -4), M=_in(13, -158, -90, -2), R=_in(-13, -156, -86, 1), L=_in(-37, -143, -84, 3),
                           T=[(18, -22), (62, -44), (78, -80), (64, -116)], P=PALM, order="POLRMIT", shut="LRMI", nails="T", grip=(4, -106)),
                 back=dict(I=[(34, -80), (42, -108), (46, -134), (46, -156)], M=[(11, -84), (15, -116), (18, -143), (18, -165)], R=[(-12, -82), (-12, -114), (-12, -141), (-12, -163)], L=[(-34, -76), (-38, -104), (-41, -128), (-41, -149)],
                           T=[(18, -24), (54, -48), (76, -80), (80, -118)], P=PALM, order="TOPLRMI", rim=-72, webto=14, thick=dict(I=(13, 12.8), M=(13.2, 13), R=(13, 12.6), L=(12.2, 11.4)), fold="LRMI", grip=(2, -112))),
    "stem": dict(palm=dict(I=[(28, -80), (32, -124), (52, -150), (76, -142)], M=[(9, -90), (14, -136), (34, -160), (58, -150)], R=[(-13, -88), (-10, -132), (6, -156), (30, -150)], L=[(-32, -78), (-34, -114), (-24, -138), (-4, -140)],
                           T=[(18, -24), (54, -44), (74, -76), (80, -110)], P=SLIM, order="PLRMIOT", nails="T", grip=(72, -124)),
                 back=dict(I=[(28, -80), (38, -124), (62, -146), (84, -134)], M=[(9, -90), (20, -136), (44, -158), (66, -146)], R=[(-12, -88), (-6, -134), (16, -158), (38, -150)], L=[(-32, -78), (-34, -116), (-20, -142), (0, -144)],
                           T=[(18, -24), (54, -44), (76, -74), (86, -106)], P=SLIM, order="TOPLRMI", nails="I", grip=(80, -122))),
    "cup": dict(palm=dict(I=_in(33, -140, -92, -4), M=_in(8, -122, -76, -2), R=_in(-15, -116, -70, 0), L=_in(-37, -102, -64, 2),
                          T=[(18, -24), (58, -46), (70, -82), (62, -120)], P=PALM, order="PLRMOIT", shut="LRMI", nails="T", grip=(34, -122)),
                back=dict(I=[(33, -80), (37, -102), (39, -122), (39, -140)], M=[(11, -84), (12, -102), (12, -118), (12, -133)], R=[(-12, -82), (-12, -98), (-13, -113), (-13, -127)], L=[(-34, -76), (-35, -90), (-36, -103), (-36, -115)],
                          T=[(18, -24), (54, -48), (72, -84), (68, -124)], P=FIST, order="OTPLRMI", webto=14, fold="LRMI", nails="T", grip=(36, -124))),
    "pen": dict(palm=dict(I=[(28, -80), (56, -116), (62, -150), (46, -178)], M=[(9, -90), (34, -130), (42, -156), (32, -180)], R=_in(-13, -124, -78, 6), L=_in(-35, -108, -70, 8),
                          T=[(18, -24), (56, -50), (66, -90), (48, -136)], P=PALM, order="PMRLOIT", shut="RL", crease=(5, -10, 16), nails="T", along=-8, grip=(40, -160)),
                back=dict(I=[(28, -80), (30, -124), (44, -156), (62, -180)], M=[(9, -90), (8, -132), (22, -162), (42, -182)], R=[(-12, -88), (-16, -124), (-8, -150), (10, -166)], L=[(-32, -78), (-39, -110), (-34, -134), (-18, -148)],
                          T=[(18, -24), (52, -50), (68, -90), (66, -140)], P=SLIM, order="TPLRMOI", nails="IMRL", along=8, grip=(64, -172))),
    "press": dict(palm=dict(CURL, I=[(28, -80), (36, -128), (30, -160), (16, -186)], T=[(16, -22), (52, -48), (54, -80), (28, -98)], P=FIST, order="IPLRMT", shut="LRM", nails="T", grip=(12, -196)),
                  back=dict(KNOB, I=[(30, -80), (27, -128), (31, -162), (40, -190)], T=[(18, -24), (48, -52), (62, -82), (60, -114)], P=FIST, order="TPLRMI", fold="LRM", nails="IT", grip=(43, -201))),
    "pressed": dict(palm=dict(CURL, I=[(28, -80), (48, -118), (42, -146), (16, -164)], T=[(16, -22), (52, -48), (54, -80), (28, -98)], P=FIST, order="IPLRMT", shut="LRM", nails="T", grip=(12, -176)),
                  back=dict(KNOB, I=[(30, -80), (8, -114), (16, -146), (27, -171)], T=[(18, -24), (48, -52), (62, -82), (60, -114)], P=FIST, order="TPLRMI", fold="LRM", nails="IT", grip=(30, -182))),
    "lever": dict(palm=dict(I=_in(34, -118, -70, -3), M=_in(11, -124, -68, -2), R=_in(-12, -121, -64, 1), L=_in(-34, -108, -60, 3), T=[(16, -22), (54, -44), (56, -76), (30, -96)], P=PALM,
                            order="POLRMIT", shut="LRMI", nails="T", grip=(0, -96)),
                  back=dict(I=[(34, -80), (38, -100), (40, -118), (40, -134)], M=[(11, -84), (13, -106), (14, -126), (14, -143)], R=[(-12, -82), (-12, -104), (-13, -123), (-13, -139)], L=[(-34, -76), (-37, -95), (-39, -112), (-39, -126)],
                            T=[(18, -24), (52, -48), (66, -76), (62, -104)], P=PALM, order="TOPLRMI", tucked=1, fold="LRMI", grip=(0, -112))),
    "receiver": dict(palm=dict(I=_in(34, -130, -78, -3), M=_in(11, -137, -76, -2), R=_in(-12, -134, -72, 1), L=_in(-34, -121, -68, 3), T=[(18, -24), (54, -44), (68, -74), (66, -108)], P=PALM,
                               order="POLRMIT", shut="LRMI", nails="T", along=0, grip=(0, -104)),
                     back=dict(I=[(34, -80), (38, -102), (40, -123), (40, -140)], M=[(11, -84), (13, -109), (14, -131), (14, -149)], R=[(-12, -82), (-12, -107), (-13, -128), (-13, -145)], L=[(-34, -76), (-37, -97), (-39, -115), (-39, -131)],
                               T=[(18, -24), (54, -46), (70, -74), (74, -104)], P=PALM, order="TOPLRMI", rim=-70, webto=12, fold="LRMI", along=0, grip=(0, -114))),
    "edge": dict(palm=dict(FLAT, T=[(18, -24), (48, -54), (54, -90), (42, -126)], order="PLRMIOT", nails="T", grip=(42, -118)),
                 back=dict(I=[(31, -80), (37, -122), (38, -150), (36, -173)], M=[(10, -88), (13, -134), (13, -165), (11, -190)], R=[(-12, -86), (-11, -130), (-12, -160), (-14, -183)], L=[(-33, -77), (-35, -111), (-36, -134), (-38, -154)],
                           T=[(18, -24), (50, -50), (64, -82), (62, -114)], P=PALM, order="TOPLRMI", nails="IMRL", grip=(6, -140))),
    "tray": dict(palm=dict(I=[(4, -78), (2, -122), (3, -152), (7, -177)], M=[(-4, -82), (-8, -132), (-7, -165), (-2, -191)], R=[(-12, -80), (-17, -126), (-17, -157), (-13, -181)], L=[(-20, -74), (-27, -108), (-28, -132), (-25, -152)],
                           T=[(14, -26), (44, -58), (52, -92), (40, -124)], P=SLIM, order="PLRMIOT", nails="T", grip=(22, -128)),
                 back=dict(I=[(4, -78), (2, -122), (3, -152), (7, -177)], M=[(-4, -82), (-8, -132), (-7, -165), (-2, -191)], R=[(-12, -80), (-17, -126), (-17, -157), (-13, -181)], L=[(-20, -74), (-27, -108), (-28, -132), (-25, -152)],
                           T=[(14, -26), (44, -58), (52, -92), (40, -124)], P=SLIM, order="OTPLRMI", nails="TI", plain=1, grip=(22, -128))),
    "rest": dict(back=dict(I=[(29, -80), (41, -122), (47, -148), (48, -170)], M=[(9, -90), (15, -138), (18, -168), (18, -192)], R=[(-12, -88), (-14, -134), (-16, -162), (-17, -184)], L=[(-32, -78), (-42, -112), (-49, -134), (-53, -152)],
                           T=[(20, -26), (52, -50), (68, -80), (68, -112)], P=PALM, order="TPLRMI", nails="TIMRL", grip=(2, -110))),
    "over": dict(palm=dict(I=[(28, -80), (32, -104), (34, -126), (35, -143)], M=[(9, -90), (10, -112), (11, -133), (11, -149)], R=[(-12, -88), (-13, -110), (-13, -130), (-13, -146)], L=[(-31, -78), (-35, -100), (-36, -120), (-36, -136)],
                           T=[(20, -26), (54, -50), (66, -82), (66, -114)], P=PALM, order=UP, grip=(0, -139),
                           ends=dict(I=_in(35, -141, -104, -1), M=_in(11, -147, -99, 0), R=_in(-13, -144, -102, 1), L=_in(-36, -134, -104, 2)))),
    "shake": dict(palm=dict(I=[(28, -80), (22, -122), (-6, -143), (-36, -142)], M=[(9, -90), (0, -118), (-20, -127), (-42, -123)], R=[(-12, -88), (-22, -106), (-34, -109), (-45, -104)], L=[(-32, -78), (-39, -87), (-44, -89), (-48, -87)],
                            T=[(20, -26), (54, -48), (62, -82), (42, -114)], P=PALM, order="LRMIPT", nails="T", grip=(4, -78)),
                  back=dict(I=[(28, -80), (26, -116), (14, -142), (-1, -158)], M=[(9, -90), (4, -124), (-9, -147), (-24, -161)], R=[(-12, -88), (-20, -119), (-33, -139), (-47, -149)], L=[(-32, -78), (-42, -103), (-53, -118), (-65, -126)],
                            T=[(20, -26), (62, -46), (84, -80), (84, -114)], P=PALM, order="TPLRMOI", nails="T", along=0, grip=(4, -78))),
    "knock": dict(palm=dict(I=_in(34, -128, -84, -5), M=_in(10, -134, -80, -4), R=_in(-13, -122, -72, 0), L=_in(-35, -106, -64, 3), T=[(16, -22), (54, -44), (64, -80), (52, -114)], P=FIST,
                            order="PLRMIT", shut="LRMI", nails="T", grip=(20, -146)),
                  back=dict(I=[(33, -80), (36, -102), (37, -121), (37, -138)], M=[(10, -84), (12, -108), (13, -128), (13, -146)], R=[(-13, -82), (-13, -99), (-13, -115), (-13, -130)], L=[(-35, -76), (-36, -90), (-37, -104), (-37, -116)],
                            T=[(18, -24), (50, -50), (62, -80), (56, -112)], P=FIST, order="TPLRMI", tucked=1, fold="LRMI", nails="T", grip=(24, -158))),
}
SHUT = dict(I=(13.5, 11.5), M=(13.5, 11.5), R=(13, 11), L=(12, 10))
THICK = dict(T=(19, 12.5), I=(15.5, 11.2), M=(16, 11.5), R=(15.5, 11), L=(13.5, 9.5))
FOLD = dict(I=(12.6, 12.2), M=(12.4, 12.2), R=(12.2, 11.8), L=(11.8, 11))


def bone(pts, r0, r1, thumb=False, fold=False):
    """A finger along four points: its middle line, direction, normal and half its width, at 22 places."""
    p = Shape(pts).line()
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = np.linspace(0, s[-1], 22)
    q = np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)
    g = np.gradient(q, axis=0)
    g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-9
    n, t = np.stack([g[:, 1], -g[:, 0]], 1), np.linspace(0, 1, 22)
    bump = lambda at, wide, k: k * np.exp(-((t - at) / wide) ** 2)
    if fold:
        k = bump(.88, .16, .08) - bump(.5, .2, .04)
    elif thumb:
        k = bump(.84, .13, .17) + bump(.62, .07, .08) - bump(.46, .09, .06) + bump(.24, .09, .05)
    else:
        k = bump(.86, .13, .10) + bump(.46, .1, .06) - bump(.67, .08, .05)
    return q, g, n, ((r0 + (r1 - r0) * t) * (1 + k))[:, None]


def _end(b, i, d, square=0.):
    """The round end of a finger, three points. square: 1 for a joint that is bent away from us."""
    q, g, n, r = b
    s, u = .70 + .20 * square, .70 - .06 * square
    return [q[i] + (n[i] * s + d * g[i] * u) * r[i], q[i] + d * g[i] * r[i] * .96, q[i] + (-n[i] * s + d * g[i] * u) * r[i]]


def _arc(a, da, b, db, k=.36, n=9):
    """A curve from a to b that leaves in the direction da and arrives in the direction db."""
    a, b, da, db = (np.asarray(v, float) for v in (a, b, da, db))
    d = np.hypot(*(b - a))
    da, db = da / np.hypot(*da), db / np.hypot(*db)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * (a + da * d * k) + 3 * (1 - t) * t * t * (b - db * d * k) + t ** 3 * b


def _thumb(d, web):
    """The thumb with everything it grows out of, as one line: from the web between thumb and index (seen from the back) or from the crease in the palm,
    round the tip, over the ball of the thumb down to the wrist. Returns its bone, the line, and the shape to paint."""
    b = q, g, n, r = _bone(d, "T")
    a, o = q + n * r, q - n * r                               # inner and outer edge
    P = np.asarray(d["P"], float)
    tip = np.array(Shape(np.vstack([a[-2:], _end(b, -1, 1), o[:-3:-1]])).line(5))
    k = 8
    ball = _arc(o[k], -g[k], P[-2], P[-1] - P[-2] + (0, 14), .38)
    if web:                                                   # the edge of the index finger runs down into the web and up again along the thumb
        z, i = _bone(d, "I"), d.get("webto", 12)
        start = _arc((z[0] - z[2] * z[3])[4], -z[1][4], a[i], g[i], .52)
        edge = a[i + 1:-2]
    else:
        i, x, y = d.get("crease") or ((8, -8, 16) if d.get("shut") else (5, -10, 16))
        start, edge = _arc(a[i] + (x, y), (.3, -1), a[i], g[i], .3, 5), a[i + 1:-2]
    line = np.vstack([start, edge, tip, o[-3:k:-1], ball, P[-1:]])
    return b, line, np.vstack([line, [(0, 26), (0, -20)] if not web else [(0, 26), (0, -70)]])


def _dark(c, clip, parts, color, size, turn=4, not_in=None):
    """The dark side of a hand, worked out for all its parts together, so that no edge of a shadow shows where two parts grow into each other."""
    (x, y), size = pen.to_light(c), size * pen.S.shade
    m = pen.sk.Matrix()
    m.setRotate(turn, 0, -70)
    m.postTranslate(x * size, y * size)
    with inside(c, clip):
        if not_in is not None:
            c.clipPath(not_in, pen.sk.ClipOp.kDifference, True)
        for p in parts:
            p = pen.sk.Path(p)
            p.transform(m)
            c.clipPath(p, pen.sk.ClipOp.kDifference, True)
        wash(c, clip, color)


def _rim():
    """How wide the shadow along the edge of a hand is. Heavy looks must not blacken a whole finger."""
    return 11 * min(1, 1.2 / pen.S.shade)


def _own_dark(c, b, color):
    """The dark side of one finger. It begins as a point at the root and gets wider: a shadow with a blunt end there would look like a seam."""
    q, g, n, r = b
    side = np.sign(n[11] @ pen.to_light(c)) or 1
    e = lambda i, k: q[i] + n[i] * r[i] * k * side
    f = path(np.vstack([q + n * r, _end(b, -1, 1), (q - n * r)[::-1]]))
    c.save()
    c.clipPath(path(np.array([e(0, 2.) - g[0] * 40, e(10, 2.), e(10, -.1), e(6, -.62), e(1, -1.1), e(0, -2.) - g[0] * 40])), pen.sk.ClipOp.kDifference, True)
    shadow(c, f, color, float(r[8, 0]) * min(.62, .8 / pen.S.shade), 0)
    c.restore()


def _nail(c, b, k, skin, seed, narrow=1., side=0., i=-3):
    q, g, n, r = b
    with at(c, *(q[i] + g[i] * r[i] * .35 + n[i] * r[i] * side), turn=float(np.degrees(np.arctan2(g[i][1], g[i][0])))):
        v = Shape([(-k * .62, -k * .5 * narrow), (k * .5, -k * .52 * narrow), (k * .86, 0), (k * .5, k * .52 * narrow), (-k * .62, k * .5 * narrow), (-k * .78, 0)], None, True)
        wash(c, v, pen.mix(skin, "white", .45))
        pen.outline(c, v, 2., pen.mix(skin, "ink", .6), seed)


def _light(c, b, skin, seed, w, start=4):
    """The light along a finger. Returns the side on which it is."""
    q, g, n, r = b
    side = np.sign(n[11] @ pen.to_light(c)) or 1
    ink(c, (q + n * r * side * .48)[start:-3], w, tone(skin, 1), seed + 3, a=.8, second=0)
    return side


def _wrinkle(c, b, t, side, skin, seed, two, wide=1.):
    """The crease of a joint: one in the palm of a finger, two small ones on its back."""
    q, g, n, r = b
    i = int(t * 21)
    for k in ((-2.6, 2.6) if two else (0,)):
        m = q[i] + g[i] * k
        ink(c, [m + n[i] * r[i] * -.75 * side * wide, m + g[i] * (-1.5 if two else 2.5), m + n[i] * r[i] * (.25 if two else .35) * side * wide], 2.2, pen.mix(skin, "ink", .5) if two else tone(skin, -1), seed, a=.9, second=0)


def _bone(d, k):
    fold = k in d.get("fold", "")
    return bone(d[k], *d.get("thick", {}).get(k, (FOLD if fold else SHUT if k in d.get("shut", "") else THICK)[k]), k == "T", fold or k in d.get("shut", ""))


def finger(c, d, k, skin, seed, palm, whole=(), joined=False, tip=False):
    """One finger. Its root is open, so that it grows out of the hand."""
    shut, fold = k in d.get("shut", ""), k in d.get("fold", "")
    b = q, g, n, r = _bone(d, k)
    r0, r1 = r[0, 0], r[-1, 0]
    a, o = q + n * r, q - n * r
    v = Shape(np.vstack([a, _end(b, -1, 1, fold), o[::-1], _end(b, 0, -1, shut)[::-1]]), None, True)
    f = wash(c, v, skin)
    if shut:
        shadow(c, f, tone(skin, -1), float(r[8, 0]) * min(.62, .8 / pen.S.shade), 0)
    else:
        if whole:
            root = pen.ell(*q[0], r0 * 1.2)
            if k == "L":                                      # the shadow on the edge of the hand runs on into the little finger
                _dark(c, pen.sk.Op(f, path(pen.ell(*q[0], r0 * 1.08)), pen.sk.PathOp.kUnion_PathOp), whole, tone(skin, -1), _rim())
            else:
                with inside(c, root):
                    _dark(c, f, whole, tone(skin, -1), _rim())
        _own_dark(c, b, tone(skin, -1))
    with inside(c, f):
        side = _light(c, b, skin, seed, r0 * .26)
        if tip and shut:
            _nail(c, b, r1 * .86, skin, seed)
        elif shut:                                            # folded into the palm: the last joint, and the nail that looks at us
            i = 11
            ink(c, [q[i] - n[i] * r[i] * 1.1, q[i] + g[i] * 3.5, q[i] + n[i] * r[i] * 1.1], 2.8, pen.mix(skin, "ink", .72), seed + 1, (.6, .6), .9, second=0)
            _nail(c, b, r1 * .92, skin, seed, .92, 0, -5)
        elif fold:
            for h in (3.5, 8):
                ink(c, [q[-1] - g[-1] * (h - 1) - n[-1] * r[-1] * .5, q[-1] - g[-1] * h, q[-1] - g[-1] * (h - 1) + n[-1] * r[-1] * .5], 2.2, pen.mix(skin, "ink", .5), seed, a=.8, second=0)
        else:
            for j, t in enumerate((.62,) if k == "T" else (.42, .70)):
                _wrinkle(c, b, t, side, skin, seed + j, not palm)
    if k in d.get("nails", "") and not shut:
        _nail(c, b, r1, skin, seed)
    if shut:
        pen.outline(c, v, 4., "ink", seed)
    else:
        z = v.line()                                          # the little finger runs on into the edge of the hand, the index into the web of the thumb
        ink(c, z[50 if k == "L" and not fold else 0:-80 if k == "I" and joined else -40], 4.2, "ink", seed, (.15 if k == "L" and not fold else .25, .1 if k == "I" and joined else .25))


def _inner(b):
    """The half of the thumb that looks at the fingers. It has a shadow of its own."""
    q, g, n, r = b
    return path(np.vstack([q[3:], q[-1:] + g[-1] * r[-1] * 2, q[-1:] + (g[-1] + n[-1]) * r[-1] * 2, (q + n * r * 1.5)[:2:-1]]))


def thumb(c, d, skin, seed, palm, web, paint=True):
    """The thumb, in one line with the hand."""
    b, line, v = _thumb(d, web)
    q, g, n, r = b
    f = path(v)
    if paint:
        wash(c, f, skin)
        _dark(c, f, [f, path(Shape(d["P"], [1] + [0] * 10 + [1], True))], tone(skin, -1), _rim(), not_in=_inner(b))
    with inside(c, f):
        _own_dark(c, b, tone(skin, -1))
    with inside(c, f):
        side = _light(c, b, skin, seed, 5, 9)
        _wrinkle(c, b, .62, side, skin, seed, not palm)
    if "T" in d.get("nails", ""):
        _nail(c, b, 12.5, skin, seed, *((.78, -.22) if web else (1., 0.)))
    ink(c, line[14 if "rim" in d else 9:] if web and ("rim" in d or d.get("tucked")) else line, 4.4, "ink", seed, (.25, .3))


def _back(c, d, skin, seed):
    """Knuckles, and the cords that run from them to the wrist."""
    dark = pen.mix(skin, "ink", .5)
    for i, k in enumerate("LRMI"):
        x, y = d[k][0]
        y += 2
        ink(c, [(x - 9, y + 5), (x, y - 2), (x + 9, y + 5)], 2.5, dark, seed + i, a=.8, second=0)
        if k != "L":
            ink(c, [(x * .9, y + 18), (x * .7, y + 46)], 2.2, dark, seed + 5 + i, a=.45, second=0)


def _palm(c, d, skin, seed):
    """The three lines of an open palm."""
    if d.get("shut"):
        return
    for i, v in enumerate(("40,-66 16,-52 6,-28 8,-8", "42,-72 10,-62 -28,-46", "-41,-63 -16,-66 6,-74")):
        ink(c, v, 2.5, pen.mix(skin, "ink", .45), seed + i, a=.75, second=0)


def clasp(skin="skin"):
    """For a handshake, as held= of the hand that is nearer to us: the thumb of the other one, and the ends of their fingers under the edge of the hand."""
    def draw(c):
        with at(c, *(-np.array(HANDS["shake"]["back"]["grip"], float))):
            d = dict(T=[(30, -130), (60, -108), (62, -74), (42, -42)], nails="T")
            for i, (x, y) in enumerate(((-34, -20), (-38, -38), (-42, -56), (-45, -72))):
                d["IMRL"[i]] = [(x - 17, y + 1), (x - 7, y), (x + 3, y), (x + 13 - 2 * i, y + 1)]
                finger(c, dict(d, shut="IMRL", thick=dict(I=(10, 9), M=(10.5, 9.3), R=(10.2, 9), L=(9, 8))), "IMRL"[i], skin, 40 + i, False, tip=True)
            finger(c, d, "T", skin, 47, False, tip=True)
    return draw


def ends(c, d, own, palm, skin="skin", seed=0):
    """The ends of four fingers that come over an edge, with their shadow on the thing. The hand itself was painted before the thing."""
    e = dict(d["ends"], shut="IMRL")
    with at(c, sx=mirrored(own, palm)):
        x, y = pen.to_light(c)
        with inside(c, pen.box(-70, d["grip"][1] + 3, 140, 90)), pen.layer(c, .45, pen.MULTIPLY):
            for k in "LRMI":
                b = _bone(e, k)
                c.drawPath(path(np.vstack([b[0] + b[2] * b[3], _end(b, -1, 1), (b[0] - b[2] * b[3])[::-1]]) - np.array((x, y)) * 9), pen.solid(pen.S.shadow[0]))
        for k in "LRMI":
            finger(c, e, k, skin, seed + "TIMRL".index(k) * 7, palm)


def side(name, palm):
    """The side that is to be seen, or the only one there is."""
    return palm if name not in HANDS or len(HANDS[name]) > 1 else "palm" in HANDS[name]


def look_up(name, palm):
    """The points of a hand. An unknown name says which ones there are."""
    if name not in HANDS:
        raise KeyError(f"no hand called {name!r}; there are {', '.join(HANDS)}")
    d, side = HANDS[name], "palm" if palm else "back"
    if side not in d:
        raise KeyError(f"the hand {name!r} is only drawn from the {'back' if palm else 'palm'}; leave palm= out")
    return d[side]


def _closing(open_, shut, t, folded):
    """A finger seen from the palm on its way from stretched to folded: first it gets shorter, then its end comes down."""
    root, top, tip = (np.asarray(v, float) for v in (open_[0], shut[0], shut[-1]))
    if not folded:
        half = [lerp(root, top + (0, -20), u) for u in (0, .4, .75, 1)]
        return [lerp(np.asarray(p, float), q, 2 * t) for p, q in zip(open_, half)]
    half = [lerp(top + (0, -8), lerp(top, tip, .9), u) for u in (0, .33, .67, 1)]
    return [lerp(p, np.asarray(q, float), 2 * t - 1) for p, q in zip(half, shut)]


def blend(a, b, t):
    """The hand between two hands, for the one or two drawings while it opens or closes."""
    d = dict(b if t >= .5 else a)
    for k in ("T", "I", "M", "R", "L", "P"):
        x, y = k in a.get("shut", ""), k in b.get("shut", "")
        d[k] = _closing(a[k], b[k], t, t >= .5) if y > x else _closing(b[k], a[k], 1 - t, t < .5) if x > y else [lerp(p, q, t) for p, q in zip(a[k], b[k])]
    d["grip"] = lerp(a["grip"], b["grip"], t)
    return d


def mirrored(own, palm):
    """-1 when the drawing has to be turned over, 1 when not. This one line is the thumb rule: right hand and palm, or left hand and back, have the thumb on the right."""
    return 1 if (own == "right") == bool(palm) else -1


OWNED, LOOSE = [False], []                                    # limbs.py says "this one has an arm"; a hand without an arm goes on the list that the gate reads


def hand(c, d, own, palm, skin="skin", held=None, seed=0):
    """Paint a hand with its wrist at (0, 0) and the fingers up. d comes from look_up() or blend(). held(c) paints the thing it holds, between fingers and thumb."""
    if not OWNED[0]:
        z = c.getTotalMatrix().mapXY(0, -80)
        LOOSE.append((z.x(), z.y()))
    OWNED[0] = False
    order, web = d["order"], not palm
    up = [q for q in "IMRL" if q in order and q not in d.get("shut", "")]
    with at(c, sx=mirrored(own, palm)):
        back = path(Shape(d["P"], [1] + [0] * 10 + [1], True))
        whole = [back] + ([path(_thumb(d, web)[2])] if "T" in order else [])                  # what the shadow of the hand is worked out from
        for q in up:
            b = _bone(d, q)
            whole.append(path(np.vstack([b[0] + b[2] * b[3], _end(b, -1, 1.6), (b[0] - b[2] * b[3])[::-1]])))
        if "I" in up and "T" in order:                        # the web between thumb and index throws no shadow
            i, t = _bone(d, "I")[0], _bone(d, "T")[0]
            whole.append(path(np.array([i[0], i[7], t[11], t[0]])))
        for k in order:
            if k == "O":
                if held:
                    held(c)
            elif k == "P":
                if web and "TP" in order:                     # thumb and hand are one piece of paint
                    body = pen.sk.Op(back, whole[1], pen.sk.PathOp.kUnion_PathOp)
                    wash(c, body, skin)
                    _dark(c, body, whole, tone(skin, -1), _rim(), not_in=_inner(_bone(d, "T")))
                    thumb(c, d, skin, seed, palm, web, False)
                else:
                    wash(c, back, skin)
                    _dark(c, back, whole, tone(skin, -1), _rim())
                p = np.asarray(d["P"], float)
                if "L" not in up:
                    ink(c, Shape(p[:5]).line()[4:], 4.4, "ink", seed + 20, (.2, .8))          # the side of the little finger
                if "T" not in order:
                    ink(c, Shape(p[7:]).line(), 4.4, "ink", seed + 21, (.8, .2))
                elif not web:
                    ink(c, Shape(p[7:10]).line(), 4.2, "ink", seed + 21, (.8, .8))
                if palm:
                    _palm(c, d, skin, seed + 30)
            elif k == "T":
                if not (web and "TP" in order):
                    thumb(c, d, skin, seed, palm, web)
            else:
                finger(c, d, k, skin, seed + "TIMRL".index(k) * 7, palm, whole, web and "T" in order and not d.get("tucked"))
                if k == "L" and k in up:                      # the edge of the hand and the edge of the little finger are one line
                    b, p = _bone(d, k), np.asarray(d["P"], float)
                    a = b[0] + b[2] * b[3]
                    ink(c, (Shape(np.vstack([p[:4], a[4:14:4]])).line() if k in d.get("fold", "") else np.vstack([Shape(np.vstack([p[:4], a[5:6]])).line(), a[6:9]]))[4:], 4.4, "ink", seed + 20, (.2, .15))
        if web and "rim" in d:                                # the edge of the hand, as far as the thing lies behind it
            b = _bone(d, "I")
            ink(c, [(b[0] - b[2] * b[3])[5], (47, -72), (46, d["rim"])], 4.2, "ink", seed + 21, (.1, 1.))
        if web and "plain" not in d:
            _back(c, d, skin, seed + 30)


# ------------------------------------------------------------------ which hand do I need?
# name: (words somebody might use, what we see, how it is called)
KNOW = {
    "open": ("wave greet hello stop halt surrender high five spread fingers show empty", "fingers spread. Raised beside the body the palm, in front of it the back", 'p.arm("R", "open", wrist=(x, y))'),
    "flat": ("chest heart swear stroke pat slap push lay lie table letter forehead cover belly", "fingers together, the back: lies on a chest, a table, a letter", 'p.arm("L", "flat", touch=(x, y), rests=True)'),
    "relaxed": ("hang nothing rest idle chin think lap listen side loose", "loose fingers, for a hand that does nothing", 'p.arm("L", "relaxed", touch=(x, y))'),
    "pinch": ("okay ok thread needle key coin small pick salt tiny leaf ring crumb hair", "thumb and index meet, for something tiny", 'p.arm("R", "pinch", touch=(x, y), held=thing)'),
    "point": ("point show there direction accuse you index touch leaf tap finger warn", "index stretched, the others folded", 'p.arm("R", "point", touch=(x, y))'),
    "fist": ("fist angry punch threaten carry bag suitcase lantern bucket rope stick strap umbrella rail pull drag", "closed. Seen from the back: a row of knuckles", 'p.arm("near", "fist", swing=(20, 60), held=lantern)'),
    "hold": ("mug cup warm bottle jar can box book phone hold grip grab apple", "fingers right round something 80 to 110 wide", 'p.arm("L", "hold", touch=(x, y), aim=80, held=mug)'),
    "tumbler": ("glass water whisky beer juice tumbler can beaker drink toast bottle hold", "fingers and thumb round a glass 70 to 80 wide", 'p.arm("L", "tumbler", touch=(x, y), aim=80, held=tumbler)       # drinks_water'),
    "stem": ("glass wine champagne stem goblet cheers toast clink drink flower candle hold", "the stem between thumb and finger ends", 'p.arm("L", "stem", touch=(x, y), aim=36, elbow=(ex, ey), held=wine)       # stem_glass'),
    "cup": ("cup tea coffee handle sip saucer espresso drink jug hold", "a cup by its handle, thumb on top", 'p.arm("near", "cup", touch=(x, y), aim=75, held=cup)       # cup_of_tea'),
    "pen": ("write pen pencil sign signature draw note paint brush letter form", "writing; the pen turns with the hand", 'p.arm("L", "pen", touch=(x, y), aim=122, held=pencil, rests=True)       # writes'),
    "press": ("press button bell doorbell switch key type keyboard lift elevator click push ring start phone piano typewriter computer", "index on a button; t bends the finger while the button goes down", 'p.arm("near", "press", to="pressed", t=t, touch=(x, y), aim=138)       # presses'),
    "lever": ("door handle lever open rail bar steering wheel bicycle brake pole banister", "fingers over a bar 26 thick, from above", 'p.arm("R", "lever", touch=(x, y), aim=122, elbow=(ex, ey))       # opens_door'),
    "receiver": ("telephone phone receiver call ring hang cradle handset listen speak hold", "the handle of a telephone: fingers round its outer side, thumb along the inner side to the earpiece",
                 'p.arm("near", "receiver", touch=(x, y), aim=28, held=receiver)       # telephones, hangs_up'),
    "edge": ("paper sheet page letter folder newspaper book read picture photo poster menu card show hold", "both hands on a sheet. palm=True: it is shown to us, thumbs in front. palm=False: somebody reads it, fingers in front",
             'p.arm("L", "edge", palm=True, touch=(x, y), aim=42, elbow=(ex, ey), between=left_half)       # shows_a_page, reads_a_letter'),
    "tray": ("tray plate carry serve waiter food board plank under", "from the side: thumb on top, fingers under it", 'p.arm("near", "tray", touch=(x, y), aim=88, held=tray)       # carries_tray'),
    "rest": ("shoulder comfort lay table lean chair rail sofa back lie", "lies on it, the back of the hand to us, fingers a little apart", 'p.arm("L", "rest", touch=(x, y), aim=170, rests=True)       # leans_on_a_chair'),
    "over": ("shoulder arm round around hug behind peek chair door wall edge fence curtain hide window sill climb cling", "the hand is behind an edge, only the finger ends come over it",
             'p.arm("R", "over", touch=(x, y), aim=24, behind=True); p.draw(c); thing(c); p.ends(c)       # round_the_shoulder, behind_a_chair, over_the_wall'),
    "shake": ("handshake shake greet welcome deal agree meet", "two right hands, thumbs on top; a (nearer) shows the back, b the palm",
              'b.arm("far", "shake", touch=P, aim=-92); a.arm("near", "shake", touch=P, aim=88, held=hands.clasp(b.skin)); b.draw(c); a.draw(c)       # shake_hands'),
    "knock": ("knock door rap bang", "knuckles that touch the door", 'p.arm("near", "knock", touch=(x, y), aim=62)       # knocks'),
}


def how(name):
    """One line: what this hand shows, and the code that draws it. The word after # is a function in shots/sheets.py to copy from."""
    name = "press" if name == "pressed" else name
    sides = " or ".join(HANDS[name])                          # an arm chooses the side by itself; palm=True or False says it by hand
    return f"{name} ({sides}{'' if ' or ' in sides else ' only'}): {KNOW[name][1]} | {KNOW[name][2]}"


def _stem(w):
    for e in ("ing", "es", "ed", "s"):
        if w.endswith(e) and len(w) - len(e) > 2:
            w = w[:-len(e)]
            break
    return w[:-1] if len(w) > 3 and (w[-1] == "e" or w[-1] == w[-2]) else w


def find(text, most=4):
    """The hands that fit a sentence, the best one first."""
    asked = {_stem(w) for w in "".join(x if x.isalpha() else " " for x in text.lower()).split()}
    words = {k: [_stem(w) for w in v[0].split()] + [_stem(k)] for k, v in KNOW.items()}
    often = lambda w: sum(w in v for v in words.values())
    score = {k: sum((1 + .3 * (_stem(k) == w)) / often(w) for w in asked if w in v) for k, v in words.items()}
    return [k for k in sorted(score, key=lambda k: -score[k]) if score[k] > .12][:most]


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3 or sys.argv[1] != "find":
        raise SystemExit('python hands.py find "she holds a glass"\nhands: ' + " ".join(HANDS) + "\nlook at one: python look.py one.jpg w=700 hand:stem@0")
    got = find(" ".join(sys.argv[2:]))
    print("\n".join(how(k) for k in got) if got else "nothing fits. The hands are: " + " ".join(HANDS))
    print(f"look at it: python look.py one.jpg w=700 hand:{got[0] if got else 'open'}@0     functions after # are in shots/sheets.py, to be copied")
