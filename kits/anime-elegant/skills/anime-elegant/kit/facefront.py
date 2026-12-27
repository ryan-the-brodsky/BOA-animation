"""The face from the front, shared by the whole cast. Same interface and handwriting as face34.py; a person is a model M in thousandths of the head (f of parts.py: x 0 = middle of the face, minus = viewer's left).
Head height = top of the HAIR to the chin. Measured on eleven kept stills, in parts of the distance eyes to chin:
face width at the cheekbones 1.10 to 1.23, outer corners of the eyes .42 to .45 of the head apart, gap between the eyes .09 to .16, nose shadow from .13 to .46 below the eyes and .10 wide, mouth .62 below the eyes, ears .49 to .75 of the head.
Nothing is mirrored: light from the left, so the right half carries the shadow and the nose has one dark side. Left and right are written down separately in every model."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *
import small as SM
from parts import _even, _mix
import mouths
from mouths import speaking
from face34 import JAW

SKULL = "262,170 190,84 0,56 -190,84 -262,170"

MAN = dict(left="-262,262 -268,370 -266,452 -255,528 -261,602 -258,690 -249,758 -238,815 -219,863 -189,901 -141,945 -93,983 -50,1008 2,1016",
           right="266,262 272,370 270,450 259,526 264,600 262,686 253,754 241,813 223,863 195,899 148,942 99,980 56,1006 2,1016",
           ears=((-.252, .490, -.330, .740), (.256, .492, .328, .742)),
           shade="214,170! 227,300 233,400 229,480 239,530 249,590 245,644! 186,752! 177,804 173,850! 152,905 116,978! 200,1120! 480,1120! 480,170!",      # narrow at the temple, nothing on the cheekbone, one plane under it
           wedge="1,660! 13,696 27,734! 18,749 4,757 -8,762! 1,747 4,706!", ridge="14,696 28,735! 19,750 7,757", under="32,752 39,750 44,742", nostril="-15,757 -24,757 -30,749",      # compact, a third narrower than before, its under side turned, a small mark for each nostril: chosen blind 5 of 5 (one young man) and 5 of 5 (a man with steep brows); a long line for the bridge was refused, 1 of 5
           sockets=("42,523! 64,531 86,525! 73,540 59,558 47,569!", "-42,527! -62,532 -81,527! -70,540 -56,557!"), bags=(),
           lefteye=dict(up="-61,569 -91,545 -127,528 -167,522 -199,530 -219,549", lo="-66,575 -97,591 -143,597 -189,584 -219,551", iris=(-137, 553, 8.2, 11.4), lash=(.4, 1.8, 4.8, 6.6, 3.2), wing=(4.0, 1.4)),
           righteye=dict(up="64,568 93,543 128,526 167,521 198,529 217,547", lo="69,574 100,590 145,596 189,582 217,549", iris=(138, 552, 8.2, 11.4), lash=(.4, 1.8, 4.8, 6.4, 3.0), wing=(4.0, 1.6)),
           lids=1.07, fold=6.4, lidshade=3.4, brows=("-40,509 -106,487 -174,468 -219,475 -253,492", "43,511 108,491 176,474 219,482 253,499"), browfat=((2.4, 5.2, 4.6, 2.4, .3), (2.4, 5.0, 4.6, 2.4, .3)), browcol='hair3',
           mouth=(-74, 80, 848), lift=7, lidline=(.50, .95, .62), lips=False)

WOMAN = dict(left="-256,262 -264,380 -262,480 -251,566 -255,640 -249,716 -236,790 -211,853 -175,908 -128,958 -79,1004 -42,1030 3,1038",
             right="260,262 268,380 266,480 255,562 259,636 256,712 246,786 225,849 189,905 138,956 86,1002 46,1029 2,1038",
             ears=((-.248, .512, -.320, .742), (.252, .506, .316, .738)),
             shade="236,170! 240,330 238,430 233,500 246,556 253,608 248,652! 180,764! 173,808 171,850! 154,902 124,972! 200,1140! 480,1140! 480,170!",
             wedge="15,752! 25,771! 12,786 -9,786! 5,776!", ridge="14,708 12,730 15,752 24,770", under=None, nostril=None,
             sockets=("47,570! 61,575 76,570! 66,583 55,600!", "-46,572! -59,577 -72,572! -64,585 -54,600!"), bags=(),
             lefteye=dict(up="-62,609 -82,576 -124,555 -181,557 -230,581", lo="-67,616 -97,636 -143,643 -194,626 -230,583", iris=(-136, 597, 9.9, 13.2), lash=(.4, 1.6, 4.6, 7.3, 3.8), wing=(4.6, -2.2)),
             righteye=dict(up="64,608 84,574 126,553 183,555 232,579", lo="69,615 99,635 147,642 197,625 232,581", iris=(142, 596, 9.9, 13.2), lash=(.4, 1.6, 4.6, 7.5, 3.8), wing=(4.8, -2.4)),
             fold=7.2, lidshade=3.8, brows=("-48,509 -114,470 -186,446 -240,474", "51,514 118,476 190,453 243,481"), browfat=((1.8, 4.1, 3.0, .3), (1.8, 4.0, 3.0, .3)), browcol='hair2',
             mouth=(-71, 77, 870), lift=-6, lidline=(.24, .95, .80), lips=True)


# the middle of the kept stills, thousandths of the head: the whole cast had its eyes too wide and too near each other, the brows too long, too high and too near each other
REST = dict(man=dict(gap=162, wide=127, tilt=5, brow=55, apart=111, long=160, fall=15), woman=dict(gap=190, wide=124, tilt=0, brow=75, apart=118, long=158, fall=20)); PULL = .6


def rest(M, kind='man', pull=PULL):
    """Takes eyes and brows of a front face .6 of the way to the middle of the real stills. The outer corners of the eyes stay where they are; people stay different.
    Not for everybody: blind critics chose it for a lady (4 of 5) and refused it for a man with steep brows (0 of 5), whose steep brows are his character. Test a pair before you use it."""
    Z = REST[kind]; M = dict(M); R = lambda s: [list(p) for p in row(s)]; T = lambda P: ' '.join(f"{x:.0f},{y:.0f}{'!' if k_ else ''}" for x, y, k_ in P)
    L_, R_ = R(M['lefteye']['up']), R(M['righteye']['up']); gap = R_[0][0] - L_[0][0]; dg = max(0, pull * (Z['gap'] - gap)) / 2; S = {}; lids = []
    for w, sg, U in (('lefteye', -1, L_), ('righteye', 1, R_)):
        E = dict(M[w]); a, b = U[0][0], U[-1][0]; a2 = a + sg * dg; q_ = (b - a2) / (b - a); X = lambda x: b + (x - b) * q_; h = (U[0][1] + U[-1][1]) / 2; dh = 0
        tl = max(0, pull * ((U[0][1] - U[-1][1]) - Z['tilt'])); Y = lambda x, y: y + dh + tl * ((x - a) / (b - a) - .35); m_ = lambda s: T([(X(x), Y(x, y), k_) for x, y, k_ in R(s)]); x, y, rx, ry = E['iris']
        E.update(up=m_(E['up']), lo=m_(E['lo']), iris=(X(x), Y(x, y), rx * max(.93, q_), ry)); M[w] = E; S[sg] = (X, dh, tl, a, b); lids.append(min(p[1] for p in R(E['up'])))
    M['sockets'] = tuple(T([(x + (1 if x > 0 else -1) * dg, y + S[1][1], k_) for x, y, k_ in R(s)]) for s in M['sockets']); M['bags'] = tuple(T([(S[1 if x > 0 else -1][0](x), y + S[1][1], k_) for x, y, k_ in R(s)]) for s in M['bags'])
    B = [R(s) for s in M['brows']]; ap = min(abs(p[0]) for p in B[0]) + min(abs(p[0]) for p in B[1]); da = max(0, pull * (Z['apart'] - ap)) / 2; out = []
    for P_, lid in zip(B, lids if B[0][0][0] < 0 else lids[::-1]):
        sg = 1 if P_[0][0] > 0 else -1; i0, i1 = P_[0][0], P_[-1][0]; ln = abs(i1 - i0); l2 = ln - max(0, pull * (ln - Z['long'])); pk = min(p[1] for p in P_); h = lid - pk + 14; up = P_[0][1] - pk; f_ = 1 - max(0, pull * (up - Z['fall'])) / max(up, 1)
        dy = max(0, pull * (h - Z['brow'])) + S[sg][1] * 0; out.append(T([(i0 + sg * da + (x - i0) * l2 / ln, pk + dy + (y - pk) * f_, k_) for x, y, k_ in P_]))
    M['brows'] = tuple(out); return M


def _x(v): return v * .236
def _y(v): return v * .236 - 98


def earfront(c, box, P, lit=True):
    """The ear from the front: a leaf, widest in its upper third, the lobe runs into the jaw. One rim, one hooked line, one flat shadow. box: x at the face, y top, x outside, y lobe, in parts of the head."""
    x0, y0, x1, y1 = box; x0, x1, y0, y1 = _x(x0 * 1000), _x(x1 * 1000), _y(y0 * 1000), _y(y1 * 1000); g = lambda s: [(x0 + u * (x1 - x0), y0 + v * (y1 - y0), k) for u, v, k in row(s)]
    O_ = g("0,.20 .20,.06 .54,0 .85,.05 1,.21 .97,.42 .82,.62 .60,.80 .38,.94 .16,1 0,.93"); fill(c, O_ + g("-.6,.93! -.6,.20!"), P['skin'])
    fill(c, g("-.1,.36! .18,.25 .48,.19 .70,.27 .69,.42! .54,.37 .42,.46! .48,.58 .36,.75 .16,.88 -.1,.91!") if lit else g("-.1,.26! .22,.17 .56,.12 .80,.22 .80,.42 .64,.62 .46,.76 .30,.93 .10,.99 -.1,.95!"), P['skin2'])
    cline(c, O_, P['skin_'], None, .15, .22); inner(c, g(".04,.30 .30,.15 .64,.12 .83,.25 .80,.44 .67,.60"), P['skin_'], None, .3, .5)


def mouthfront(c, P, M, kind):
    x0, x1, y = M['mouth']; L = P['lip_'] if M['lips'] else P['skin_']; l_ = M.get('lift', 0); m = lambda s: [(_x(x0 + (x1 - x0) * u), _y(y + v - l_ * (u - .5)), k) for u, v, k in row(s)]      # lift: one corner higher, on the side to which the head usually leans
    if kind in ('shut', 'smile', 'frown', 'grit'):
        if new('mark') and kind != 'grit': shutmouth(c, m, kind, P, L, M['lips']); return
        ln = dict(shut="0,2 .16,-1 .34,-1.5 .44,1 .56,-1.5 .82,-2 1,0", smile="0,-9 .10,-1 .28,5 .47,8 .66,5 .88,-4 1,-16", frown="0,11 .13,1 .32,-5 .48,-2 .66,-6 .87,-1 1,8", grit="0,-3 .18,-8 .46,-4 .74,-8 1,-5")[kind]
        if M['lips']:
            up = -5 if kind == 'smile' else 0
            if LOOK > 1: fill(c, m(f".10,{dict(smile=-5, frown=6).get(kind, 0)}! .24,-5 .38,-8.5 .47,-5.5 .56,-8.5 .74,-5.5 .90,{dict(smile=-9, frown=5).get(kind, 0)}! .74,1 .50,4 .24,2!"), P['lip2']); fill(c, m(f".33,9! .48,12 .64,{8 + up * .4}! .59,17 .49,21 .39,17!"), P['lip'], .9)
            else: fill(c, m(f".02,{dict(smile=-8, frown=9).get(kind, 0)}! .20,-7 .37,-11.5 .47,-7.5 .57,-11.5 .78,-7.5 .97,{dict(smile=-14, frown=7).get(kind, -1)}! .78,1 .50,5 .24,2!"), P['lip2']); fill(c, m(f".31,8! .48,11 .67,{7 + up * .4}! .61,18 .49,22 .38,18!"), P['lip'], .9)
        else: fill(c, m(".36,45! .48,42 .61,45! .56,52 .41,53!"), P['skin2'])
        if kind == 'grit':
            G = m("0,-4! .18,-9 .46,-5 .76,-9 1,-6! .92,14 .72,23 .46,25 .22,22 .07,13!"); fill(c, G, P['eyewhite'] if 'teeth' not in P else P['teeth']); M['lips'] and cline(c, G, P['lip2'], 2.5, closed=True); cline(c, G, L, .9 if not M['lips'] else .7, closed=True); inner(c, m(".04,7 .48,10 .95,5"), L, .6); return
        ink(c, m(ln), 1.25 if not M['lips'] else 1.0, L, .3, .24, .14, press=[(0, .8), (.22, 1.2), (.46, .66), (.56, .66), (.80, 1.25), (1, .8)] if kind != 'smile' else None); return      # the pen rests on the corners, hardly touches the middle
    kind = kind if kind in mouths.SET['front'] else 'half'; speaking(c, 'front', m, kind, P, M['lips'], L)
    if not M['lips']: d = mouths.below(kind); fill(c, m(f".34,{45 + d}! .48,{42 + d} .63,{45 + d}! .57,{54 + d} .41,{55 + d}!"), P['skin2'])


def _lid(c, E, M, P, open, wide):
    """Colour on the lid. It comes down with the lid, so that a shut eye shows the whole of it."""
    U, L_ = _even(f(E['up'])), _even(f(E['lo'])); n = len(U); t = np.linspace(0, 1, n); a = np.sin(t * np.pi) ** .8; U = U - np.stack([0 * t, a * wide], 1); s = L_.copy(); s[:, 1] += a * .8
    e = _mix(s, U, open); top = _mix(e, U, .55) - np.stack([0 * t, M['fold'] * .95 * (.50 + .50 * a)], 1); c.drawPath(poly(e, top[::-1]), paint(P['lid'], .55))


def facefront(c, P, M, look=(0, 0), open=1.0, mouth='shut', brow=(0, 0), fringe=None, wide=0, small=1.0, wet=0, blush=0, low=1.0, only=None, **k):
    """Draws ears, face, features. fringe = polygon (units) of the shadow the hair throws, or a list of polygons. brow = (inner end, outer end) in thousandths, minus lifts. low < 1 raises the lower lids.
    Returns the face as a polygon, for everything that must stay inside it."""
    import parts; parts.SEX = 'w' if M.get('lips') else 'm'
    L, S2 = P['skin_'], P['skin2']; j = JAW.get(mouth, 0); down = lambda pts: [(x, y + max(0, min(1, (y - _y(800)) / 50)) * j * .236, q_) for x, y, q_ in pts]
    A, B = down(f(M['left'])), down(f(M['right'])); face = A + B[::-1][1:] + f(SKULL)
    for bx, lit in zip(M['ears'], (True, False)): earfront(c, bx, P, lit)
    if SM.now(c): x0, x1, y_ = M['mouth']; return SM.face(c, P, M, 'front', [A[2:] + B[-2:1:-1]], face, lambda s: down(f(s)), [(f(M[e]['up']), f(M[e]['lo']), 1 if e == 'righteye' else -1) for e in ('lefteye', 'righteye')], [f(s) for s in M['brows']], (_x((x0 + x1) / 2), _y(y_), (x1 - x0) * .118), (_x(9), _y(748), -.7), look, open, mouth, brow, fringe)
    fill(c, face, P['skin'])
    with inside(c, face):
        if fringe:
            for F in (fringe if isinstance(fringe, (list, tuple)) and isinstance(fringe[0], str) else [fringe]): fill(c, F, S2)
        soft = 1 - parts.hard(P); fill(c, [(x + 92 * .236 * soft, y, k_) for x, y, k_ in down(f(M['shade']))], S2)          # ordinary light: lit cheek, dark neck
        for s in (M['sockets'] if not new('socket') or soft < .5 else ()): fill(c, f(s), S2)
        if new('mark'): nosemark(c, (_x(9), _y(672 if M['lips'] else 640)), (_x(3), _y(752)), 10.2 if M['lips'] else 11.8, S2, L, M['lips'])
        else: fill(c, f(M['wedge']), S2)
        if blush:
            for x, y, w in ((-164, 702, 56), (168, 700, 52)):
                for i in range(3): inner(c, [(_x(x + (i - 1) * w * .4 + 8), _y(y - 14), 0), (_x(x + (i - 1) * w * .4 - 6), _y(y + 14), 0)], P.get('lid', P['lip']), 1.0, .4, .5)
    n = min(range(len(A)), key=lambda i: abs(A[i][1] - _y(690)))
    inner(c, A[2:n + 1], L, .58, .6, .5); inner(c, B[2:n + 1], L, .62, .5, .5)                                            # where the cheek lies before the ear: hardly there
    cline(c, A[n:] + B[-2:-4:-1], L, W, .10, .30); cline(c, B[n:-1], L, W * 1.12, .10, .22)
    for s, w_ in ((M['ridge'], .72), (M['under'], .72), (M['nostril'], .62)):
        if s and not new('mark'): inner(c, f(s), L, w_, .6, .3, .05)
    mouthfront(c, P, M, mouth)
    for q_ in M['bags']: inner(c, f(q_), L, .6, .4, .6)
    for e in ('lefteye', 'righteye'):
        E = M[e]; x, y, rx, ry = E['iris']
        if new('lash'): socket(c, f(E['up']), P['skin2'], 1 if e == 'righteye' else -1)
        if 'lid' in P and not new('eye') and not (new('meye') and parts.size_of(c) < 2.2 or parts.clear_eye(c)): _lid(c, E, M, P, open, wide)
        _, lo = eye(c, f(E['up']), f(E['lo']), (_x(x), _y(y), rx, ry), P, **thinlid(c, E, M.get('lids')), look=look, open=open, low=low, fold=M['fold'], shade=M['lidshade'], lashcol=P['lash'], lower=(.42, .92), wide=wide, small=small, wet=wet, **(dict(spikes=2) if new('lash') and M['lips'] else {}))
        if open > .3 and not new('eye') and not new('lash'): a_, b_, w_ = M['lidline']; inner(c, lo[int(len(lo) * a_):int(len(lo) * b_)], blend(L, P['lash'], .45), w_, .30, .25)                               # the lower lid holds the eyeball
    a, b = brow
    for s, w_ in zip(M['brows'], M['browfat']): K = f(s) if not new('brow') else calm_brow(f(s), .10 if M['lips'] else 0); n_ = len(K); globals()['brow'](c, [(x, y + (a * (1 - i / (n_ - 1)) + b * i / (n_ - 1)) * .236, k_) for i, (x, y, k_) in enumerate(K)], w_, P[M['browcol']], M.get('thick'))
    return face
