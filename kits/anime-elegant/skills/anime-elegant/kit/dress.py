"""dress.py: a skirt on somebody who sits, and hands that lie flat or are seen from far away. Over the rings of body.py, everything in points of the frame."""
from coats import *


def stud(c, p, r, P, m='lace'): x, y = map(float, p[:2]); c.drawPath(oval(x, y, r, r), paint(P[m + '_'])); c.drawPath(oval(x - .1 * r, y - .1 * r, r * .72, r * .72), paint(P[m]))


# ---- a hand that lies flat -------------------------------------------------------------------------------------------------
def laid(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='man', arm=120, thumb='up', curl=0.):
    """A hand that lies on something, seen from the back, its fingers to the left. thumb: 'up' (on a breast, on a sleeve before the body), None (it is behind the edge of a door), 'down'. curl 0..1: the fingers bend round what they lie on. Origin: the wrist."""
    with HA.Hand(c, P, at, size, turn, flip, glove, kind) as h:
        if thumb == 'up': h.thumb("-10,-12 -32,-30 -56,-37 -78,-35", back=1, trim=(.3, .12))
        h.body("4,-19 -20,-23 -46,-22 -68,-16 -80,-2 -76,13 -54,23 -26,25 4,17", (0, arm, 44), edge=6); d = 26 * curl
        for J, f, t in (("-56,14 -84,22 -104,29 -118,36", .86, (.36, .10)), ("-66,8 -102,13 -126,19 -141,26", .97, (.36, .34)), ("-70,-2 -110,-2 -137,3 -153,11", 1.0, (.36, .34)), ("-68,-11 -104,-15 -130,-13 -146,-5", .97, (.10, .36))): K = row(J); K = [(x + d * i * .55, y + d * i * i * .30, k) for i, (x, y, k) in enumerate(K)]; h.finger(K, f, -1, trim=t, root=0, ticks='1a')
        h.line("-60,-13 -66,-7 -64,1", .6); h.line("-52,-4 -58,2 -56,9", .6)
        if thumb == 'down': h.thumb("-14,8 -36,27 -58,35 -78,34", back=-1, trim=(.36, .14))


FAR_HAND = dict(                                                                                                        # a whole hand in one outline: far away one sees a block of fingers and a thumb, not ten sausages
    flat=("4,-19 -20,-23 -46,-23 -72,-19 -104,-17 -132,-11 -148,1! -141,12 -122,19 -94,26 -60,27 -26,25 4,17", ("-86,-3 -112,-3 -138,1", "-80,11 -106,11 -128,10"), dict(up="-10,-12 -30,-32 -54,-41 -76,-40", down="-14,10 -34,30 -56,40 -78,40")),
    grip=("4,-19 -20,-24 -46,-28 -68,-28 -86,-20! -92,-4 -90,16 -80,30! -52,31 -24,27 4,17", ("-62,-14 -76,-15 -89,-12", "-62,0 -78,1 -92,2", "-60,14 -76,16 -88,17"), dict(up="-10,-12 -30,-32 -54,-40 -74,-34", down="-16,18 -38,36 -60,40 -78,33")),
    hang=("4,-19 -20,-22 -46,-22 -72,-15 -98,-2 -118,16 -126,32! -114,36 -98,30 -78,28 -54,29 -26,25 4,17", ("-82,2 -100,14 -116,28", "-72,14 -88,20 -102,28"), dict(up="-8,-12 -26,-30 -46,-40 -68,-36", down="-14,16 -36,34 -58,46 -76,50")))


def simple(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='man', arm=120, pose='flat', thumb='down'):
    """The hand of a small figure: one outline, two lines, a thumb. Fingers to the left. Origin: the wrist."""
    R, L, T = FAR_HAND[pose]
    with HA.Hand(c, P, at, size, turn, flip, glove, kind) as h:
        if thumb == 'up': h.thumb(T['up'], back=1, trim=(.3, .1))
        h.body(R, (0, arm, 44), edge=6)
        for q in L: h.line(q, .62)
        if thumb == 'down': h.thumb(T['down'], back=-1, trim=(.36, .12))


# ---- somebody who sits, seen from the front ------------------------------------------------------------------------------
def along(K):
    """A curve as a function of 0..1, by its length."""
    q = line([(*map(float, p[:2]), p[2] if len(p) > 2 else 0) for p in K], step=2.); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; d /= d[-1]; return lambda f: np.array([np.interp(f, d, q[:, 0]), np.interp(f, d, q[:, 1])])


def seated(c, b, P, m='dress', trim='bow', t0=.62, hem=.205, wide=.014, over=()):
    """A long skirt on somebody who sits: from the band over belly and thighs to the knees; there the cloth breaks and falls. hem: metres above the floor. over: shapes that throw a shadow on it. Returns its shape."""
    lit, sh, dk, ln = cloth(P, m); cm = b.m1 / 100; X3, F3, Z = b.c['right'] * (-1 if b.mirror else 1), -b.c['fwd'] * (1, 1, 0), np.array([0, 0, 1.]); F3 = F3 / np.linalg.norm(F3); band = b.front('trunk', t0, .018); l0, r0 = band[0], band[-1]
    S = sorted(('left', 'right'), key=lambda s: b.J[s + ' knee'][0]); (Ha, Hz), (Ka, Kz), (Aa, Az) = ([b.J3[s + j] for s in S] for j in (' hip', ' knee', ' ankle')); p = lambda Q, x=0., z=0., f=0.: b.at(Q + X3 * x + Z * z + F3 * f); M = (Aa + Az) / 2 * (1, 1, 0); w = abs((Az - Aa) @ X3) / 2 + .092 + wide
    side = lambda H, K, A, o: [p(H, o * .125, .050), p(H, o * .168, -.005, .03), p(H, o * .180, -.066, .07), None, p(K, o * (.094 + wide * .4), -.004, .05), p(K, o * (.096 + wide), -.085, .055), p(K * .5 + A * .5, o * (.080 + wide), -.02, .05)]
    Lx, Rx = side(Ha, Ka, Aa, -1), side(Hz, Kz, Az, 1)
    for E, o in ((Lx, -1), (Rx, 1)):                                                                                       # hip and knee are one line: the cloth lies on the cushion between them and bulges a little
        d = E[5] - E[2]; l = float(np.hypot(*d)); q = np.array([d[1], -d[0]]) / l; q = q if q @ (b.rt * o - b.up) > 0 else -q
        if (E[4] - E[2]) @ q < .6 * cm: E[4] = E[2] + d * .70 + q * min(1.4 * cm, .12 * l)                                   # a knee that lies inside the line would leave a notch
        E[3] = (E[2] + E[4]) / 2 + q * min(1.2 * cm, .10 * l)
    hm = along([(*p(M, x * w, hem + .007 * math.sin(i * 2.3), .02 + .07 * math.sqrt(max(0, 1 - x * x))), 0) for i, x in enumerate(np.linspace(-1, 1, 19))])
    knee = along([(*Lx[4], 0), (*p(Ka, -.045, .058, .045), 0), (*p(Ka, .028, .058, .05), 0), (*p((Ka + Kz) / 2, 0, .022, .035), 0), (*p(Kz, -.028, .058, .05), 0), (*p(Kz, .045, .058, .045), 0), (*Rx[4], 0)]); crease = along([(*q, 0) for q in b.front('trunk', .10, .03)[::8]])
    fall = lambda f, y, k=0: (*(knee(min(max(f, 0), 1)) * (1 - y) + hm(min(max(f, 0), 1)) * y + b.rt * (f - min(max(f, 0), 1)) * 60 * cm), k); lap = lambda f, y, k=0: (*(crease(min(max(f, 0), 1)) * (1 - y) + knee(min(max(f, 0), 1)) * y + b.rt * (f - min(max(f, 0), 1)) * 60 * cm), k)
    K = [(*q, 0) for q in band[::6]] + [(*r0, 1)] + [(*q, k) for q, k in zip(Rx, (0, 0, 0, 0, 0, 0, 0))] + [(*hm(1), 1)] + [(*hm(f), 0) for f in np.linspace(.96, .04, 20)] + [(*hm(0), 1)] + [(*q, k) for q, k in zip(Lx[::-1], (0, 0, 0, 0, 0, 0, 0))] + [(*l0, 1)]; shape = path(R0(K)); area(c, K, lit)
    with inside(c, shape):
        # the thighs lie in the light; at the knees the cloth breaks, and what falls from there is dark except along the two shins
        area(c, [(*(band[int(len(band) * .70)]), 1), lap(.78, .0), lap(.87, .42), lap(.83, .80), (*knee(.80), 1)] + [(*knee(.735), 0), fall(.66, .055), fall(.58, .115), fall(.50, .135), fall(.42, .100), fall(.36, .045)] + [(*knee(.325), 1), fall(.355, .22), fall(.325, .52), fall(.345, .78), fall(.290, 1.06, 1), fall(1.5, 1.06, 1), fall(1.5, 0, 1), lap(1.5, 0, 1), (*(r0 + b.rt * 20 * cm), 1)], sh)
        area(c, [fall(.600, .095, 1), fall(.65, .05), (*knee(.70), 0)] + [(*knee(.755), 1), fall(.735, .20), fall(.690, .50), fall(.655, .90, 1), fall(.628, .52), fall(.592, .22)], lit)
        area(c, [fall(.165, .16, 1), fall(.150, .50), fall(.085, 1.06, 1), fall(.185, 1.06, 1), fall(.192, .55)], sh); area(c, [lap(.505, .22, 1), lap(.480, .62), lap(.470, 1.02, 1), lap(.560, 1.02, 1), lap(.530, .60)], sh)      # one fold; the hollow between the thighs
        area(c, [(*q, 0) for q in band[::6]] + [(*(q - b.up * (1.8 + 1.2 * math.sin(i * 1.9)) * cm), 0) for i, q in list(enumerate(band[::6]))[::-1]], sh)
        for q in over: c.drawPath(moved(q, 1.6 * cm, 3.4 * cm), paint(sh))
        q = [fall(f, y) for y, F in ((.875, np.linspace(-.03, 1.03, 16)), (.925, np.linspace(1.03, -.03, 16))) for f in F]; area(c, q, P[trim])
        with inside(c, R0(q)): area(c, [fall(.735, .8, 1), fall(.727, 1, 1), fall(1.4, 1, 1), fall(1.4, .8, 1)], P[trim + '2']); area(c, [fall(.375, .8, 1), fall(.365, 1, 1), fall(.54, 1, 1), fall(.535, .8, 1)], P[trim + '2'])
    c.save(); c.clipPath(shape, skia.ClipOp.kIntersect, True)                                                              # with a body turned by 30 degrees the folds of the far knee ran out over the edge of the skirt
    for q in ((fall(.215, .02), fall(.180, .42), fall(.125, .86)), (fall(.815, .05), fall(.850, .45), fall(.900, .85)), (fall(.470, .99), fall(.475, .72), fall(.485, .40)), (fall(.690, .99), fall(.700, .84), fall(.705, .70)),
              (lap(.93, .02), lap(.87, .40), lap(.80, .74)), (fall(.335, .05), fall(.42, .175), fall(.52, .205)), (fall(.315, .10), fall(.40, .275), fall(.50, .330)), (fall(.715, .04), fall(.66, .135), fall(.585, .190))): inn(c, q, ln, INN, .04, .75)
    inn(c, [(*knee(f), 0) for f in np.linspace(.27, .475, 7)], ln, INN, .5, .10); inn(c, [(*knee(f), 0) for f in np.linspace(.735, .53, 7)], ln, INN, .6, .10)          # the edge of each knee towards the hollow
    for E, o in ((Lx, 1), (Rx, -1)): inn(c, [(*E[2], 0), (*(E[2] + (b.rt * 3.6 * o + b.up * .5) * cm), 0), (*(E[2] + (b.rt * 7.0 * o + b.up * 2.2) * cm), 0)], ln, INN, .03, .8)          # it lies folded on the cushion
    c.restore(); k = (0, 0, 0, 0, 0, 0, 0); con(c, [(*l0, 0)] + [(*q, j) for q, j in zip(Lx, k)] + [(*hm(0), 0)], ln, CON, .05, .02); con(c, [(*r0, 0)] + [(*q, j) for q, j in zip(Rx, k)] + [(*hm(1), 0)], ln, CON, .05, .02); con(c, [(*hm(f), 0) for f in np.linspace(0, 1, 26)], ln, CON, .02, .02); return shape
