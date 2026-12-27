"""The profile, looking left, shared by the whole cast. Same call, same expressions, same handwriting as face34.py.
A person is a model M in thousandths of the head (p of parts.py): x = distance behind the tip of the nose, y = the heights of face34, so that a cut between the views does not jump.
Measured on two kept stills, both set upright, and on the side view lesson csp 176083: iris .14 to .18 behind the tip of the nose,
lash .11 to .15 long, lips and chin step back on one slanting line, chin under the pupil, ear .49 to .62, corner of the jaw .45, neck from .34 to .74 and leaning forward, head .85 deep."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parts
from parts import *
import small as SM
from parts import _even, _mix, brow as _brow

SKULL = "540,690 590,600 590,470 520,330 400,200 240,150"
HINGE = (462, 712)                                                                      # the jaw turns here, just in front of the ear
JAW = dict(small=2.0, pout=2.0, half=3.8, round=6.4, open=7.4, wide=13.0, grit=1.6, laugh=9.4)               # degrees
LIFT = dict(open=.8, wide=3.0, laugh=2.2)                                               # the upper lip goes up with it, in units
CHIN = dict(small=0, pout=0, half=.06, round=.10, open=.14, wide=.42, grit=0, laugh=.30)               # how much of that the chin itself takes part in: measured on 20 real talking shots it stands still while somebody speaks and drops only for a shout

MAN = dict(top="104,190 82,262 60,342 46,420 40,468 46,510 74,558 60,606 35,666 10,722 1,744! 9,761 28,767 57,767! 58,792 52,822 46,838 52,848 63,852!",
           low="63,852! 55,864 59,882 76,901 82,915 76,938 72,962 80,991 106,1010 146,1012 230,996 322,960 404,914 448,880 470,836 484,788 497,742 506,712",
           shade="318,180! 334,330 356,430 398,522! 422,592 424,636 424,676 430,726 434,784 416,846! 362,906 300,950 232,1000! 240,1060! 600,1060! 600,180!",
           sockets=("46,510! 90,516 136,508 172,504! 136,518 110,528 100,552 86,574! 72,560 54,532!",), wedge=("30,767! 60,757 88,760! 74,776 60,784!",), under="86,896! 104,898 124,903! 106,908 92,906!",
           wing="95,740 96,756 86,767", nostril="42,763 52,757 63,761",
           eye=dict(up="116,538 128,520 154,513 184,521 214,545", shut="122,574 144,586 178,582 214,556", lo="134,591 156,594 188,580 214,547", iris=(141, 556, 5.2, 11.4), lash=(1.0, 3.6, 5.6, 6.0, 2.6), wing=(4.6, 1.2), front=(3.4, 2.0), spikes=0),
           fold=6.2, lidshade=3.8, brows=("52,509 108,488 168,467 210,474 238,498",), browfat=((2.6, 5.0, 4.6, 2.8, .4),), browcol='hair3', mouth=(156, 848), lips=False, ear=(19, 11, 49, 73))

if LOOK > 1:                                                                                                                     # Measured from the side: the tip of the nose lay 737 low and only 112 before the eye (real 629 to 727, 145 to 183). The jaw is lit to its lower edge, so that its angle shows against the neck
    MAN.update(top="110,190 88,262 64,342 48,420 41,466 47,508 72,552 54,604 22,662 -12,706 -28,724! -20,740 6,752 52,765! 54,790 47,820 40,838 47,848 60,852!",
               low="60,852! 51,864 55,882 72,901 77,915 70,938 64,962 70,990 96,1010 140,1013 224,1000 318,968 404,924 452,884 474,836 487,788 499,742 507,712",
               shade="330,180! 344,330 372,430 410,522! 438,592 442,676 446,756 436,818! 414,866 384,902 346,936! 360,1060! 600,1060! 600,180!", wedge=("10,757! 52,765 84,757! 66,776 50,784!",), wing="88,738 90,755 80,767", nostril="30,759 42,753 54,758")
# taken off four real profiles laid on the head grid (three series):
# the tip of the nose stands 43, 49, 66 (a big nose) before the upper lip, ours stood 82; the notch under the brow is shallow; the lip is ONE small point under the nose
if new('pnose'):
    MAN.update(top="110,190 88,262 68,342 56,420 52,468 60,510 80,548 65,604 32,664 0,703 -13,719! -8,734 14,749 44,763! 50,784 45,808 35,828! 50,838 66,846!",
               low="66,846! 56,858 55,874! 66,896 74,920 72,950 72,982! 90,1009 134,1017! 226,1000 318,966 402,918 446,876 470,830 486,784 498,742 507,712",
               wedge=("-2,740! 44,763 72,752! 60,770 48,782!",), wing="76,734 79,750 70,762", nostril="28,746 40,740 52,745", sockets=("78,543! 99,554 104,588 93,646! 78,622 65,603!",))
WOMAN = dict(top="104,200 78,280 58,360 47,440 44,490 52,546 73,600 61,650 39,704 15,746 5,764 6,777 14,785 26,789 41,792! 47,815 46,836 43,850 49,862 58,868!",
             low="58,868! 51,880 56,896 73,916 82,933 78,958 80,988 95,1015 124,1033 162,1034 242,1015 332,973 410,918 448,876 468,832 482,784 493,746 500,722",
             shade="298,200! 326,360 342,470 370,556! 390,626 406,690! 412,780 392,858! 342,922 290,970 224,1026! 240,1080! 600,1080! 600,200!",
             sockets=("50,520! 96,534 142,532 178,528! 140,544 116,560 104,586 92,610! 78,600 62,566!",), wedge=("28,789! 50,782 74,779! 64,793 47,801!",), under="90,915! 104,917 118,919! 106,925 96,923!",
             wing="90,764 89,779 79,789", nostril=None,
             eye=dict(up="118,596 129,573 155,561 189,567 221,592", shut="125,626 147,641 184,635 221,606", lo="138,645 160,647 194,631 221,596", iris=(146, 602, 5.2, 14.0), lash=(1.4, 4.0, 6.0, 6.8, 2.8), wing=(5.4, -1.0), front=(4.2, 1.2), spikes=2),
             fold=7.2, lidshade=4.0, brows=("56,502 114,470 178,453 246,484",), browfat=((3.0, 4.2, 2.8, .3),), browcol='hair2', mouth=(138, 862), lips=True, uplip="45,846 43,854 49,862", lowlip="51,879 56,894", ear=(16, 22, 44, 78))


def _u(v): return v * .236 - 98


def dropped(Q, deg, soft=None, chin=1.0):
    """The lower jaw swings down and back round its hinge. soft = (y0, y1) in thousandths: nothing moves above y0, everything below y1. chin = the part of the swing that reaches the chin: the lower lip takes all of it."""
    if not deg: return Q
    hx, hy = _u(HINGE[0]), _u(HINGE[1]); out = []
    for x, y, k in Q:
        low = max(0, min(1, (y - _u(896)) / (_u(985) - _u(896)))) if x < _u(300) else 1; low = low * low * (3 - 2 * low); share = 1 + (chin - 1) * low                                  # lip 1, chin and jaw = chin
        a = -math.radians(deg) * share * (1 if soft is None else max(0, min(1, (y - _u(soft[0])) / (_u(soft[1]) - _u(soft[0]))))); X, Y = x - hx, y - hy
        out.append((hx + X * math.cos(a) - Y * math.sin(a), hy + X * math.sin(a) + Y * math.cos(a), k))
    return out


def groove(A, B, lip=1, chin=6):
    """Where the lower lip comes down on a chin that stays, the hollow between them must flatten, or it closes to a sharp notch. A = the contour at rest, B = with the mouth open; points lip to chin of `low`."""
    d = (B[chin][1] - B[lip][1]) / max(1e-6, A[chin][1] - A[lip][1])
    if d > .97: return B
    s = min(.85, 1.25 * (1 - d)); (x0, y0), (x1, y1) = B[lip][:2], B[chin][:2]; out = list(B)
    for i in range(lip + 1, chin):
        x, y, k = B[i]; t = (y - y0) / max(1e-6, y1 - y0); out[i] = (x + (x0 + (x1 - x0) * t + 1.3 * math.sin(max(0, min(1, t)) * math.pi) - x) * s, y, k)
    return out


def earside(c, box, P, lean=4, lit=True):
    """The ear, flat to the eye, as ear34: rim, one hooked line, one flat hollow. It must never call louder than the eye."""
    x0, y0, x1, y1 = box; g = lambda s: [(x0 + u * (x1 - x0) + lean * (1 - v), y0 + v * (y1 - y0), k) for u, v, k in row(s)]; S = P['skin2'] if lit else P['skin3']
    O_ = g("0.10,0.42 0.08,0.17 0.34,0.01 0.72,0.03 0.98,0.23 0.96,0.50 0.79,0.73 0.60,0.93 0.38,1.0 0.18,0.92 0.10,0.80"); fill(c, O_ + g("-0.05,0.72 -0.04,0.52"), P['skin'] if lit else P['skin2'])
    fill(c, g("0.30,0.31! 0.47,0.20 0.74,0.26 0.81,0.45! 0.67,0.39 0.55,0.43! 0.62,0.57 0.52,0.71 0.31,0.84! 0.39,0.66 0.35,0.57 0.20,0.54!"), S)
    cline(c, O_, P['skin_'], None, .12, .22); inner(c, g("0.23,0.34 0.38,0.15 0.68,0.15 0.86,0.33 0.80,0.56"), P['skin_'], None, .3, .5); inner(c, g("0.15,0.49 0.27,0.55 0.23,0.66 0.13,0.70"), P['skin_'], .6, .4, .4)


def eyeside(c, P, M, look=(0, 0), open=1.0, wide=0, small=1.0, wet=0):
    """The eye from the side: a wedge. The iris stands at its front edge and is cut by it, the white narrows to the back, the lash begins before the ball.
    open 1 = as drawn, 0 = shut. Returns lid curve and lower lid."""
    E = M['eye']; U, S, L = _even(p(E['up'])), _even(p(E['shut'])), _even(p(E['lo'])); n = len(U); t = np.linspace(0, 1, n); z = np.zeros(n); arch = np.sin(t * np.pi) ** .8
    U = U - np.stack([z, wide * (1 - t ** 2.4)], 1); V = _mix(S, U, open); s = np.linspace(0, 1, 14)[1:-1]; B = L[:1] * (1 - s[:, None]) + V[:1] * s[:, None] - np.stack([1.7 * min(1, open) * np.sin(s * np.pi), 0 * s], 1)
    x, y, rx, ry = E['iris']; x = _u(x) + look[0] * .8; y = _u(y) + look[1]; kx = rx * small * (1 + .10 * max(-1.2, min(5, look[0]))); ky = ry * small
    g = _mix(V, U, .55) - np.stack([z, M['fold'] * (.60 + .40 * arch)], 1)
    deep = clear_eye(c) and new('deye')
    if 'lid' in P and not deep: k = int(n * .96); c.drawPath(poly(V[:k] - [0, 1], g[:k][::-1]), paint(P['lid'], .55))
    if open > .12:
        white = poly(V, L[::-1], B); c.drawPath(white, paint(P['eyewhite'] if not deep else blend(P['eyewhite'], P['skin'], .05)))
        with inside(c, white):
            c.drawPath(oval(x, y, kx * 1.10, ky * 1.04), paint(P['eyerim'])); I = oval(x + kx * .06, y, kx * .84, ky * .90); c.drawPath(I, paint(P['eye']))
            with inside(c, I):
                if deep: c.drawPath(oval(x, y, kx, ky), paint(blend(P['eye'], P['eyedark'], .22)))
                else: c.drawPath(oval(x + kx * .05, y + ky * .62, kx * .74, ky * .50), paint(P['eyelight']))
                fill(c, [(x - kx * 1.1, y - ky * 1.2, True), (x + kx * 1.1, y - ky * 1.2, True), (x + kx * 1.1, y + ky * (.24 if deep else .02), True), (x + kx * .3, y + ky * (.34 if deep else .15), False), (x - kx * 1.1, y + ky * (.20 if deep else -.02), True)], P['eyedark'] if not deep else blend(P['eyedark'], P['eyepupil'], .72))
            c.drawPath(oval(x - kx * .20, y + ky * .02, kx * .44, ky * .46), paint(P['eyepupil']))
            q_ = V + np.stack([z, M['lidshade'] * (.55 + .45 * arch)], 1); c.drawPath(poly(V - [0, 4], q_[::-1]), paint(P['eyewhite2'], .72, 'Multiply'))
            c.drawPath(oval(x + kx * .12, y - ky * .40, kx * .40, ky * .23, -8), paint(P['glint']))
            if wet: c.drawPath(oval(x + kx * .3, y + ky * .52, kx * .26, ky * .12), paint(P['glint'], .9)); ink(c, L[2:int(n * .8)] - [0, 1.5], 1.5, P['glint'], .2, .4, .2, weight=0)
    lc = P['lash']; d = np.gradient(V, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([d[:, 1], -d[:, 0]], 1); N[N[:, 1] > 0] *= -1
    th = np.interp(t, np.linspace(0, 1, len(E['lash'])), E['lash']) * (.80 + .20 * open); th = np.minimum(th, np.interp(t, (0, .3, .7, 1), (2.2, 2.7, 3.3, 3.2) if parts.SEX == 'w' else (1.8, 2.2, 2.4, 2.0))) if deep else th; top = V + N * th[:, None]; e = V[-1]; wx, wy = E['wing']; fx, fy = E['front']
    c.drawPath(poly(np.array([V[0] + [-fx, fy]]), V, np.array([[e[0] + wx * .25, e[1] + 1.1], [e[0] + wx, e[1] + wy + (1 - open) * 2.2]]), top[::-1]), paint(lc))
    for i in range(E['spikes']):                                                          # lashes that stand out before the eye
        a, b = top[2 + i * 4], V[4 + i * 4]; c.drawPath(poly(np.array([a, a + [-fx * (1.0 - .12 * i), -.2 - 1.9 * i], b])), paint(lc))
    j = int(n * .62); w_ = np.linspace(0, 1, n - j) ** 1.5 * 2.0 * (.5 + .5 * open); c.drawPath(poly(L[j:] - np.stack([0 * w_, w_ * .4], 1), (L[j:] + np.stack([0 * w_, w_ * .6], 1))[::-1]), paint(lc))       # the lash turns the corner
    if open > .12: ink(c, np.vstack([L[:1] + [-1.5, .2], L[1:int(n * .40)]]), W * .95, lc, .12, .7, .2, weight=0)
    ink(c, g[int(n * .03):int(n * .86)], W * .62, P['skin_'], .3, .45, .05, weight=0); return V, L


def mouthside(c, P, M, kind, J, A):
    """The mouth begins on the contour and runs back to its corner. Open mouths are a wedge: the jaw has dropped, the corner stays."""
    B = J([p(M['top'])[-1]])[0]; K = p('%g,%g' % M['mouth'])[0]; L = P['lip_'] if M['lips'] else P['skin_']; gap = B[1] - A[1]; le = lambda a, b, t, dy=0, k=0: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + dy, k)
    if kind in ('shut', 'smile', 'frown', 'grit'):
        e = [le(A, K, u, v * .236) for u, v, _ in row(dict(shut="0,0 .24,2 .52,0 .80,-2 1,1", smile="0,0 .26,4 .58,2 .88,-7 1.18,-22", frown="0,0 .24,-3 .54,-5 .82,1 1.03,13", grit="0,0 .24,-4 .52,-5 .8,-4 1,0")[kind])]; up, lo = e, e
        if kind == 'grit': lo = [B, le(B, e[-1], .4, 1.6), le(B, e[-1], .8, 1.0), e[-1]]
    else:
        u, v = dict(small=(.52, 0), pout=(.50, 0), half=(.82, 0), round=(.70, .4), open=(.98, .8), wide=(1.34, 2.0), laugh=(1.56, -6.5)).get(kind, (.82, 0)); q_ = le(A, K, u); C = (q_[0], A[1] + gap * .42 + v, True)
        up = [A, le(A, C, .34, -1.5), le(A, C, .72, -1.7), C]; lo = [B, le(B, C, .24, gap * .12), le(B, C, .62, gap * .17 + .5), C]
    if kind not in ('shut', 'smile', 'frown'):
        S_ = [(*A[:2], True)] + up[1:-1] + [(*up[-1][:2], True)] + lo[1:-1][::-1] + [(*B[:2], True), ((A[0] + B[0]) / 2 - .5, (A[1] + B[1]) / 2, False)]; fill(c, S_, P['lip3'])
        with inside(c, S_):
            if kind == 'grit': fill(c, S_, P['eyewhite']); inner(c, [le(A, B, .5), le(up[1], lo[1], .5), le(up[2], lo[2], .5)], L, .6)
            elif gap > 5:
                C = up[-1]; t0 = 5.4 / max(8, C[0] - A[0]); fill(c, [le(A, C, t0, -4, True), le(A, C, .5, -5), le(A, C, .86, -2, True), le(A, C, .80, .8, True), le(A, C, .46, 1.2 + gap * .06), le(A, C, t0 * 1.12, 1.6 + gap * .08, True)], P['eyewhite'])
                if gap > 9: o = le(B, C, .42, gap * .06); c.drawPath(oval(o[0], o[1], abs(C[0] - B[0]) * .40, gap * .20, -12), paint(P['lip']))
    if M['lips']:
        C = up[-1]; dy_ = A[1] - p(M['top'])[-1][1]; U0 = [(q_[0], q_[1] + dy_ * (.6 + .2 * i), i == 0) for i, q_ in enumerate(p(M['uplip']))]; L0 = J(p(M['lowlip'])); L0 = L0[:-1] + [(*L0[-1][:2], True)]; sh = kind in ('shut', 'smile', 'frown', 'grit'); R = lo[-2] if sh else le(B, C, .78); E = up[-2] if sh else C
        fill(c, U0 + [(*A[:2], True)] + up[1:-2 if sh else -1] + [(*E[:2], True), le(E, U0[0], .36, .5), le(E, U0[0], .76, .5)], P['lip2'])
        fill(c, [(*B[:2], True)] + L0 + [le(L0[-1], R, .36, 1.3), le(L0[-1], R, .74, .9), (*R[:2], True)] + lo[1:-2 if sh else -1][::-1], P['lip'], .92)
    ink(c, up, 1.05 if not M['lips'] else 1.2, L, .05, .22, .3)
    if up is not lo: ink(c, lo, .9, L, .05, .2, .3)
    if kind in ('laugh', 'wide'): x, y = up[-1][:2]; inner(c, [(x + 3.4, y - 7, 0), (x + 5.6, y - 1, 0), (x + 4.2, y + 6, 0)], P['skin_'], .62, .4, .5)


LENS = dict(small=(13, .5), pout=(11, .5), half=(19, 1.0), round=(13.5, .4), open=(21.5, .44))               # length in units, share of the opening that is teeth


def lensside(c, P, M, kind, J, A):
    """A speaking mouth from the side as real frames draw it: the lips stay together at the front, the opening is a closed lens INSIDE the cheek, a strip of teeth under a firm upper line, dark only below it."""
    B = J([p(M['top'])[-1]])[0]; gap = max(3.2, B[1] - A[1]); n, teeth = LENS[kind]; x0, y0 = A[0] + .6, A[1]; L = P['lip_'] if M['lips'] else P['skin_']; C = (x0 + n, y0 + gap * .26 - .8, True)
    up = [(x0, y0, True), (x0 + n * .26, y0 - 1.5, 0), (x0 + n * .66, y0 - 1.9, 0), C]; lo = [(B[0] + .8, y0 + gap, True), (x0 + n * .30, y0 + gap * 1.06, 0), (x0 + n * .74, y0 + gap * .80, 0), C]; S = up + lo[::-1][1:]
    fill(c, S, P['lip3'])
    with inside(c, S):
        h = gap * teeth; fill(c, [(x0 - 2, y0 - 4, True), (C[0] + 2, y0 - 4, True), (C[0] + 2, C[1] + .4, True), (x0 + n * .7, y0 + h * .80, 0), (x0 + n * .3, y0 + h, 0), (x0 - 2, y0 + h * .96, True)], P['eyewhite'])
        if kind == 'open' and gap > 8: c.drawPath(oval(x0 + n * .34, y0 + gap * 1.02, n * .34, gap * .22, -8), paint(P['lip']))
    ink(c, up, 1.7, L, .06, .10, .5); ink(c, lo, 1.0, L, .05, .2, .3); inner(c, [(x0, y0, 0), (x0 + .5, y0 + gap * .5, 0), (B[0] + .8, y0 + gap, 0)], L, .62, .05, .1)


CHEEK = dict(shade="500,560! 512,640 506,716! 540,800! 900,800! 900,120! 700,120! 628,300! 540,470!", jawline=1)      # lit as far as the ear, and then the jaw is a drawn line, as in real profiles: no edge of shadow says any more where it ends (parts.STARK)


def lit(M): return M if parts.STARK else dict(M, **CHEEK)


def faceside(c, P, M, look=(0, 0), open=1.0, mouth='shut', brow=(0, 0), fringe=None, wide=0, small=1.0, wet=0, blush=0, ear=True, **_):
    """Draws face, features and (ear=True) the ear. fringe = polygon (units) of the shadow the hair throws. Returns the face as a polygon, for everything that must stay inside it.
    With ear=False the caller lays the hair first and then draws earside(c, M['ear'], P) on it."""
    import parts; parts.SEX = 'w' if M.get('lips') else 'm'; M = lit(M); cornered = new('pjaw') and not M['lips'] and not M.get('jawline')
    L, S2 = P['skin_'], P['skin2']; d = JAW.get(mouth, 0); J = lambda Q, soft=None: dropped(Q, d, soft, CHIN.get(mouth, 1)); T, B = p(M['top']), groove(p(M['low']), J(p(M['low']))); b = next(i for i, q_ in enumerate(T) if q_[2]); up_ = LIFT.get(mouth, 0); T = [(x, y - up_ * max(0, (i - b) / (len(T) - 1 - b)), k) for i, (x, y, k) in enumerate(T)]; face = T + B + p(M.get('skull', SKULL))
    if SM.now(c): a_, k_ = T[-1], p('%g,%g' % M['mouth'])[0]; SM.face(c, P, M, 'side', [T, B], face, lambda s: J(p(s), (740, 900)), [(p(M['eye']['up']), p(M['eye']['lo']), 1)], [p(s) for s in M['brows']], ((a_[0] + k_[0]) / 2 + .8, k_[1], (k_[0] - a_[0]) / 2 + 1.5), None, look, open, mouth, brow, fringe); ear and earside(c, M['ear'], P); return face
    fill(c, face, P['skin'])
    with inside(c, face):
        if fringe: fill(c, fringe, S2)
        soft = 1 - parts.hard(P); fill(c, [(x + 92 * .236 * soft, y, k_) for x, y, k_ in J(p(M['shade']), (740, 900))], S2)          # ordinary light: lit cheek, dark neck
        for s in (*M['sockets'], *M['wedge']): fill(c, p(s), S2)
        if cornered: so = 92 * soft; fill(c, J(p(f"118,1024! 214,974 326,926 {398 + so * .5},884 {432 + so * .85},836 {438 + so},786! 560,786! 560,1080! 118,1080!")), S2)           # the underside of the jaw: a straight edge from the chin to the corner
        if M['under']: fill(c, J(p(M['under'])), S2)
        if blush:
            for i in range(3): x, y = _u(212 + i * 26), _u(700); inner(c, [(x + 3, y - 3.4, 0), (x - 3, y + 3.4, 0)], P.get('lid', P['lip']), 1.0, .4, .5)
    inner(c, p(M['wing']), L, .80, .35, .45, .06)
    if M['nostril']: inner(c, p(M['nostril']), L, .7, .4, .4)
    (lensside if new('pmouth') and mouth in LENS and not M['lips'] else mouthside)(c, P, M, mouth, J, T[-1]); chin = max(range(len(B)), key=lambda i: B[i][1])
    cline(c, T[:b + 1], L, W, .2, .12); cline(c, T[b:], L, W, .08, .15); 
    if cornered:                                                                            # the pencil lifts between chin and corner of the jaw; there the edge is only light against shadow
        K = line(B, step=.8); m = int(np.argmax(K[:, 1])); at = lambda x: m + int(np.argmax(K[m:, 0] > _u(x))); cline(c, K[:at(206)], L, W, .08, .3); cline(c, K[at(282):], L, W * .9, .42, .16)
    else: cline(c, B[:chin + 1], L, W, .08, .1); cline(c, B[chin - 1:], L, W * 1.05, .1, .34 if LOOK < 2 else .16)
    eyeside(c, P, M, look, open, wide, small, wet); i, o = brow
    for s, w_ in zip(M['brows'], M['browfat']): K = p(s); m = len(K) - 1; _brow(c, [(x, y + (i * (1 - a / m) + o * a / m) * .236, k) for a, (x, y, k) in enumerate(K)], w_, P[M['browcol']])
    if ear: earside(c, M['ear'], P)
    return face
