"""The three-quarter face, looking left, shared by the whole cast. A person is a model M in thousandths of the head (q of parts.py); an expression is look, open, mouth, brow.
Head height = top of the HAIR to the chin. Measured on kept stills: hair top to eyes = 1.15 x eyes to chin (women 1.25), hairline .28 from the top."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parts import *
import small as SM

SKULL = "410,560 440,330 380,140 120,110 -60,210!"
import mouths
from mouths import speaking
JAW = mouths.DROP

MAN = dict(contour="-101,270 -114,380 -120,465 -110,540 -115,615 -108,710 -90,805 -66,893 -44,958 -18,996 24,1008 92,997 184,952 276,898 338,846 370,784 384,706 392,612",
           shade="262,180! 292,320 296,430 276,500 246,552! 290,606 318,668 306,736 262,806 214,872 176,930 120,984 70,1040! 470,1040! 470,180!",
           wedge="0,634! 4,676 12,718 24,752! 2,760 -28,768! -14,738 -8,700 -6,664!", tip=None, nose="-10,622 -22,664 -42,712 -56,742 -44,763 -30,766", nostril=None,
           sockets=("28,524! 66,528 108,516 146,508! 108,526 80,542 54,560 38,568!", "-6,532! -32,518 -70,515! -42,533 -20,550!"), bags=(),
           near=dict(up="72,567 94,540 134,520 184,524 227,551", lo="76,573 108,588 156,592 199,581 227,553", iris=(139, 551, 8.4, 11.8), lash=(1.0, 3.8, 6.4, 7.0, 3.2), wing=(4.6, 1.6)),
           far=dict(up="-7,565 -17,543 -42,525 -71,527 -94,545", lo="-10,571 -31,586 -57,589 -81,577 -93,548", iris=(-55, 551, 5.7, 11.0), lash=(.8, 3.4, 5.4, 5.4, 2.4), wing=(1.6, 1.2)),
           lids=1.07, fold=6.4, lidshade=3.4, brows=("46,508 116,486 196,470 244,481 278,506", "-4,508 -40,490 -80,474 -109,487"), browfat=((2.8, 5.2, 4.6, 2.8, .4), (2.6, 4.6, 3.6, .8)), browcol='hair3',
           mouth=(-58, 94, 847), lips=False, ear=(45, 11, 74, 73))

WOMAN = dict(contour="-98,280 -112,400 -115,490 -108,572 -113,650 -106,730 -88,815 -62,905 -34,982 0,1027 42,1037 98,1026 190,973 288,887 351,794 380,708 396,636",
             shade="350,180! 357,400 341,560 349,680 328,784 260,884 172,964 86,1060! 470,1060! 470,180!",
             wedge="-20,762! 6,766 24,790! 2,797 -20,800!", tip=None, nose="-6,650 -22,700 -42,752 -54,777 -42,794 -28,797", nostril=None,
             sockets=("30,558! 62,566 100,552 146,544! 106,562 82,574 60,592 44,602!", "-4,566! -34,552 -76,548! -46,566 -20,584!"), bags=(),
             near=dict(up="77,606 98,571 141,551 201,555 257,578", lo="83,613 113,636 162,642 215,624 257,580", iris=(144, 598, 10.6, 13.8), lash=(1.0, 4.2, 7.0, 7.8, 3.8), wing=(5.8, -2.4)),
             far=dict(up="0,606 -15,574 -44,554 -78,557 -104,583", lo="-3,613 -23,634 -54,641 -85,627 -103,585", iris=(-59, 598, 7.8, 13.2), lash=(.8, 3.8, 6.0, 5.6, 2.4), wing=(1.5, .2)),
             fold=7.2, lidshade=3.8, brows=("60,509 134,474 210,456 274,482", "-8,509 -44,478 -84,462 -109,476"), browfat=((3.2, 4.2, 2.8, .3), (3.0, 3.8, 2.4, .3)), browcol='hair2',
             mouth=(-55, 91, 869), lips=True, ear=(46, 22, 73, 78))


AXIS = dict(man=dict(gap=124, near=144, far=110, room=20, nose=-4, mouth=85, chin=84), woman=dict(gap=128, near=148, far=113, room=20, nose=0, mouth=88, chin=92))
if LOOK > 1: AXIS['man']['chin'], AXIS['woman']['chin'] = 68, 80; WOMAN['ear'] = (46, 32, 72, 79)          # measured: real chins lie 23 to 96 (men) and 38 to 120 (women) from the inner corner of the far eye, all ours lay at the outer end; real women's ears begin at .54 to .60 of the head, ours at .49
REST = dict(man=dict(tip=692, base=745, mouth=822), woman=dict(tip=714, base=758, mouth=846))       # middle of 27 measured stills, thousandths of the head: tip and base of the nose, mouth
TAPER = ((.24, .045), (.37, .14), (.50, .26), (.68, .40), (.82, .59), (.93, .80))       # the far cheek from its widest point to the chin: down, inward


def axis(M, kind='man', taper=1.0, **k):
    """Puts eyes, nose, mouth and chin on ONE head. Distances from the inner corner of the far eye in thousandths of the head, measured on eight kept stills:
    gap between the eyes 94 to 152, tip of the nose -35 to 44, middle of the mouth 61 to 117, chin 36 to 140; the far eye is just as flat as the near one and .76 as long (the style bank says .55 to .78, my own seven stills .81 to .90, and five of six blind critics wanted ours at .83 narrower), with skin (room) outside it;
    at the height of the mouth the far cheek lies .10 inside its widest point (taper 1; less for stout people)."""
    A = dict(AXIS[kind], **k); M = dict(M, sex=kind); R = lambda s: [list(p) for p in row(s)]; T = lambda P: ' '.join(f"{x:.0f},{y:.0f}{'!' if k_ else ''}" for x, y, k_ in P)
    C = R(M['contour']); b = max(range(len(C)), key=lambda i: C[i][1]); low = C[b][1]; w = min((i for i in range(b) if 590 < C[i][1] < 730), key=lambda i: C[i][0]); wx, wy = C[w][:2]; edge = min(p[0] for p in C[:b] if 500 < p[1] < 620)
    n, f = dict(M['near']), dict(M['far']); nu, fu = R(n['up']), R(f['up']); ni, no = nu[0][0], nu[-1][0]; fi, fo = fu[0][0], fu[-1][0]
    F = lambda x: edge + A['room'] + (x - fo) * A['far'] / (fi - fo); f0 = F(fi); N = lambda x: f0 + A['gap'] + (x - ni) * A['near'] / (no - ni); near = lambda P: T([(N(x), y, k_) for x, y, k_ in P]); far = lambda P: T([(F(x), y, k_) for x, y, k_ in P])
    q1 = A['near'] / (no - ni); q2 = A['far'] / (fi - fo); n.update(up=near(nu), lo=near(R(n['lo'])), iris=(N(n['iris'][0]), n['iris'][1], n['iris'][2] * max(.92, min(1, q1)), n['iris'][3]))
    f.update(up=far(fu), lo=far(R(f['lo'])), iris=(F(f['iris'][0]), f['iris'][1], min(n['iris'][2] * .90, f['iris'][2] * max(1, q2)), f['iris'][3])); M['near'], M['far'] = n, f
    side = lambda s: near(R(s)) if sum(p[0] for p in R(s)) / len(R(s)) > 40 else far(R(s))
    for key in ('sockets', 'bags', 'brows'): M[key] = tuple(side(s) for s in M[key])
    P = R(M['nose']); d = f0 + A['nose'] - min(p[0] for p in P); M['nose'] = T([(x + d, y, k_) for x, y, k_ in P])
    for key in ('wedge', 'nostril', 'tip'):
        if M[key]: M[key] = T([(x + d, y, k_) for x, y, k_ in R(M[key])])
    x0, x1, y = M['mouth']; d = f0 + A['mouth'] - (x0 + x1) / 2; M['mouth'] = (x0 + d, x1 + d, y)
    cx = f0 + A['chin']; old = C[w:b + 1]; at = lambda y: float(np.interp(y, [p[1] for p in old], [p[0] for p in old])); d = cx - (C[b][0] + 14); mix = lambda t, y: (1 - taper) * (at(y) + d * max(0, (y - wy) / (low - wy)) ** 2) + taper * (wx + (cx - 26 - wx) * t)
    cheek = [[mix(u, wy + (low - wy) * v), wy + (low - wy) * v, 0] for v, u in TAPER]; s = lambda v: max(0, min(1, v)) ** 2 * (3 - 2 * max(0, min(1, v)))
    jaw = [[x + d * s((y - 700) / (low - 700)) * (1 - s((x - cx - 60) / 200)), y, k_] for x, y, k_ in C[b + 1:]]; jaw = [p for p in jaw if p[0] > cx + 78]
    if LOOK > 1 and taper > .2:                                                                                         # wall of 16 real heads: the far cheek runs nearly straight from the cheekbone to a SMALL chin with two corners, the near jaw straight up to its angle. Ours was an egg
        man = kind != 'woman'; g = min(1, taper); a_, b_ = (34, 54) if man else (24, 38); a_, b_ = a_ + (1 - g) * 26, b_ + (1 - g) * 40; dent = 7 * g
        head = [[x + (dent * math.exp(-((y - 548) / 34) ** 2)), y, k_] for x, y, k_ in C[:w + 1]]                      # a little more hollow beside the eye
        run = lambda v: .05 * v / .22 if v < .22 else .05 + .78 * ((v - .22) / .72) ** 1.12; X0, X1 = wx, cx - a_
        cheek2 = [[(1 - g) * mix(run(v), wy + (low - wy) * v) + g * (X0 + (X1 - X0) * run(v)), wy + (low - wy) * v, 0] for v in ((.20, .40, .62, .82, .925) if man else (.20, .40, .62, .84))]
        p_is = lambda p, x, y: abs(p[0] - x) < 1 and abs(p[1] - y) < 40
        jw = [p for p in jaw if p[0] > cx + b_ + 60]; ang = min(jw, key=lambda p: abs(p[1] - (838 if man else 790))); sx, sy = cx + b_, low - (12 if man else 15); out = []
        for x, y, k_ in jw:
            if y > ang[1] + 4:
                u = (x - sx) / max(1, ang[0] - sx); st_ = sy + (ang[1] - sy) * u; bow = (13 if man else 34) * math.sin(math.pi * max(0, min(1, u)) ** .8); y = y * (1 - .80 * g) + (st_ + bow) * .80 * g
            if man and new('jawk') and p_is(ang, x, y): k_ = 1                                                                 # the angle of a man's jaw is a corner, not a bend (cue.py: 'the cheek runs in one plump curve into a tiny chin')
            out.append([x, y, k_])
        if not man:                                                                                                    # women's near jaw after the measured heads (a third of the way into their range), scaled to her own width at .70 of the head
            wide = float(np.interp(700, [p[1] for p in jw[::-1]], [p[0] for p in jw[::-1]])) - f0; r_ = max(.90, min(1.06, wide / 388))
            real = [[f0 + r_ * a, low - h, 0] for a, h in ((184, 30), (238, 58), (284, 90), (315, 122), (350, 165), (372, 220))]; own_ = [p for p in out if p[1] < low - 285]
            out = [[x + (1 - g) * (float(np.interp(y, [p[1] for p in jw[::-1]], [p[0] for p in jw[::-1]])) - x), y, k_] for x, y, k_ in real] + own_
        M['contour'] = T(head + cheek2 + ([[cx - a_ * .52, low - 8, 0], [cx + 4, low, 0], [cx + b_ * .95, low - 10, 0]] if not man else [[cx - a_ * .62, low - 7, 0], [cx - 2, low, 0], [cx + b_ * .55, low - 2, 0], [sx + 8, sy + 1, 0]]) + out); return settle(M, kind)
    M['contour'] = T(C[:w + 1] + cheek + [[cx - 16, low - 2, 0], [cx + 20, low, 0], [cx + 56, low - 10, 0]] + jaw); return settle(M, kind)


def settle(M, kind):
    """The nose of the real stills: its tip lies a twentieth of the head ABOVE its base, and a short stroke runs from there back and down. Ours was a flat shelf at the height of the base, in the whole cast.
    Ten blind looks of ten chose this nose for two people. The averages also asked for lower brows and eyes farther apart: tried, and left alone, because the heads in the stills are turned differently and their average belongs to nobody."""
    Z = REST[kind]; R = lambda s: [list(p) for p in row(s)]; T = lambda P: ' '.join(f"{x:.0f},{y:.0f}{'!' if k_ else ''}" for x, y, k_ in P); N = R(M['nose']); i = min(range(len(N)), key=lambda j: N[j][0])
    top, tip, low = N[0][1], N[i][1], max(p[1] for p in N[i:]); t2 = tip + .85 * (Z['tip'] - tip) if tip > Z['tip'] else tip; b2 = max(low + .6 * (Z['base'] - low), t2 + 40)
    g = lambda y: float(np.interp(y, (top - 60, top, tip, low, low + 40), (top - 60, top + (t2 - tip) * .5, t2, b2, b2 + 40)))
    for key in ('nose', 'wedge', 'tip', 'nostril'):
        if M[key]: M[key] = T([(x, g(y), k_) for x, y, k_ in R(M[key])])
    M['under'] = b2 - t2; x0, x1, y = M['mouth']; M['mouth'] = (x0, x1, y + .25 * (Z['mouth'] - y)); return M


def _x(v): return v * .236 - 50
def _y(v): return v * .236 - 98


def ear34(c, box, P, lit=True):
    """Rim, one hooked line, one flat shadow. It must never call louder than the eyes."""
    x0, y0, x1, y1 = box; g = lambda s: [(x0 + u * (x1 - x0) + 3 * (1 - v), y0 + v * (y1 - y0), k) for u, v, k in row(s)]
    O_ = g("0.08,0.42 0.06,0.17 0.32,0.01 0.70,0.02 0.98,0.22 0.96,0.50 0.76,0.75 0.54,0.95 0.30,1.0 0.10,0.90"); fill(c, O_ + g("-0.6,0.95! -0.6,-0.1! 0.1,-0.1!"), P['skin'] if lit else P['skin2'])
    fill(c, g("0.30,0.30! 0.48,0.18 0.76,0.26 0.80,0.46! 0.66,0.40 0.54,0.44! 0.58,0.58 0.46,0.72 0.30,0.80! 0.34,0.62 0.22,0.52!"), P['skin2'] if lit else P['skin3'])
    cline(c, O_, P['skin_'], None, .12, .25); inner(c, g("0.24,0.34 0.40,0.15 0.70,0.18 0.84,0.36 0.78,0.56"), P['skin_'], None, .3, .5)


def mouth34(c, P, M, kind):
    x0, x1, y = M['mouth']; L = P['lip_'] if M['lips'] else P['skin_']; m = lambda s: [(_x(x0 + (x1 - x0) * u), _y(y + v), k) for u, v, k in row(s)]
    if kind in ('shut', 'smile', 'frown', 'grit'):
        if new('mark') and kind != 'grit': shutmouth(c, m, kind, P, L, M['lips']); return
        ln = dict(shut="0,0 .17,-4 .36,2 .56,0 .80,-4 1,1", smile="0,-3 .16,3 .36,7 .60,5 .84,-3 1,-15", frown="0,6 .18,-3 .38,-3 .62,-5 .84,0 1,10", grit="0,-2 .2,-7 .4,-4 .62,-7 .84,-4 1,2")[kind]
        if M['lips']:
            e = m(ln); up = -4 if kind == 'smile' else 0
            if LOOK > 1: fill(c, m(f".10,{-2 if kind == 'smile' else 0}! .22,-6 .33,-4.5 .43,-9 .66,-6 .90,{-8 if kind == 'smile' else 0}! .74,3 .50,5 .24,4!"), P['lip2']); fill(c, m(f".27,11! .44,14 .68,{10 + up}! .60,22 .44,26 .32,20!"), P['lip'], .9)
            else: fill(c, m(f".01,0! .17,-14 .30,-8 .42,-14 .68,-9 .98,{-13 if kind == 'smile' else 0}! .78,5 .50,8 .24,7!"), P['lip2']); fill(c, m(f".20,9! .44,13 .74,{7 + up}! .64,27 .44,32 .28,25!"), P['lip'], .9)
        else: fill(c, m(".22,50! .44,46 .66,49! .58,63 .36,65!"), P['skin2'])
        if kind == 'grit':
            G = m("0,-2! .2,-7 .4,-4 .62,-7 1,2! .86,20 .5,27 .14,20!"); fill(c, G, P['eyewhite']); cline(c, G, L, .9, closed=True); inner(c, m(".05,9 .5,11 .93,9"), L, .6); return
        ink(c, m(ln), 1.05 if not M['lips'] else 1.2, L, .3, .22, .2); return
    kind = kind if kind in mouths.SET['34'] else 'half'; speaking(c, '34', m, kind, P, M['lips'], L)
    if not M['lips']: d = mouths.below(kind); fill(c, m(f".24,{50 + d}! .44,{46 + d} .66,{49 + d}! .58,{62 + d} .36,{64 + d}!"), P['skin2'])


FULL = ((0, 0), (40, 8), (80, 8), (120, 26), (160, 26), (200, 34), (240, 38), (280, 26), (330, 10), (400, 0)); _full = {}      # how far the near jaw goes out, by height above the chin, thousandths of the head


def settled(M):
    """The eyes as real heads carry them (14 heads under the grid; parts of the span over both eyes): skin between the far eye and the cheek .08 to .09 (ours .04: the judges, four times: 'the far eye sits too close to the outer cheek'), the far eye .66 to .86 of the near one,
    middle .70 (ours .77). `feye`: the far eye gets narrower from its OUTER corner and leaves room, the near one gives a little. `lidp`: the upper lid is highest at .42 of its length from the nose (.37 to .52), ours at .56. Brow, socket and bag go with their eye."""
    n, f = M['near'], M['far']; T_ = lambda v: v if isinstance(v, str) else repr(v); k = (T_(n['up']), T_(n['lo']), n['iris'], T_(f['up']), T_(f['lo']), f['iris'], T_(M['brows']), T_(M['sockets']), T_(M['bags']), bool(M.get('lips')), new('feye'), new('lidp'))
    if k not in _full:
        w = bool(M.get('lips')); R = lambda s: [list(p) for p in (row(s) if isinstance(s, str) else s)]; S = lambda P: ' '.join(f"{x:.1f},{y:.1f}{'!' if e else ''}" for x, y, e in P); nu, fu = R(n['up']), R(f['up']); ni, no, fi, fo = nu[0][0], nu[-1][0], fu[0][0], fu[-1][0]
        room, a, b = ((12, .87, .97) if w else (14, .92, .975)) if new('feye') else (0, 1, 1); N = lambda x: no + (x - no) * b; F = lambda x: fo + room + (x - fo) * a
        def peak(P, p):
            x0, x1 = P[0][0], P[-1][0]; return [[x0 + (x1 - x0) * max(0, min(1, (x - x0) / (x1 - x0))) ** p, y, e] for x, y, e in P]
        if new('lidp'): nu, fu = peak(nu, 1.36), peak(fu, 1.10)
        g = lambda P, m: S([(m(x), y, e) for x, y, e in P]); side = lambda s: (lambda P: g(P, N if sum(p[0] for p in P) / len(P) > 60 else F))(R(s))
        _full[k] = (dict(n, up=g(nu, N), lo=g(R(n['lo']), N), iris=(N(n['iris'][0]), *n['iris'][1:])), dict(f, up=g(fu, F), lo=g(R(f['lo']), F), iris=(F(f['iris'][0]), f['iris'][1], f['iris'][2] * (.94 if new('feye') else 1), f['iris'][3])), *[tuple(side(s) for s in M[q_]) for q_ in ('brows', 'sockets', 'bags')])
    n, f, br, so, ba = _full[k]; return dict(M, near=n, far=f, brows=br, sockets=so, bags=ba)


def fuller(M):
    """A woman's near jaw in the MIDDLE of the measured range (16 real heads) and not a third of the way into it: the critics on a lady, every round: 'the face runs evenly into a very small chin'. The shadow at the jaw goes with it."""
    k = (M['contour'], M['shade'])
    if k not in _full:
        C = row(M['contour']); i = max(range(len(C)), key=lambda j: C[j][1]); low = C[i][1]; ys, xs = zip(*FULL); d = lambda y: float(np.interp(low - y, ys, xs)); t = lambda P: ' '.join(f"{x:.0f},{y:.0f}{'!' if e else ''}" for x, y, e in P)
        _full[k] = t([(x + (d(y) if j > i else 0), y, e) for j, (x, y, e) in enumerate(C)]), t([(x + (.92 * d(y) if 640 < y < 1040 and x < 460 else 0), y, e) for x, y, e in row(M['shade'])])
    c_, s_ = _full[k]; return dict(M, contour=c_, shade=s_)


def face34(c, P, M, look=(0, 0), open=1.0, mouth='shut', brow=(0, 0), fringe=None, wide=0, small=1.0, wet=0, blush=0, only=None):
    """Draws ear, face, features. fringe = polygon (units) of the shadow the hair throws. Returns the face as a polygon, for everything that must stay inside it."""
    import parts; parts.SEX = 'w' if M.get('lips') else 'm'
    if parts.SEX == 'w' and new('jawf'): M = fuller(M)
    if new('feye') or new('lidp'): M = settled(M)
    L, S2 = P['skin_'], P['skin2']; j = JAW.get(mouth, 0); C = [(x, y + max(0, min(1, (y - 98 + 98 - _y(800)) / 50)) * j * .236, k) for x, y, k in q(M['contour'])]; n = len(C); chin = max(range(n), key=lambda i: C[i][1])
    ear34(c, M['ear'], P); face = C + q(M.get('skull', SKULL))
    if SM.now(c): x0, x1, y_ = M['mouth']; tip = min(q(M['nose'])); return SM.face(c, P, M, '34', [C], face, q, [(q(M['near']['up']), q(M['near']['lo']), 1), (q(M['far']['up']), q(M['far']['lo']), -1)], [q(s) for s in M['brows']], (_x((x0 + x1) / 2), _y(y_), (x1 - x0) * .118), (tip[0], tip[1], 1), look, open, mouth, brow, fringe)
    fill(c, face, P['skin'])
    with inside(c, face):
        if fringe:
            fill(c, fringe, S2)
            if LOOK > 1:
                with posed(c, 0, (0, 0), 3.2, 6.0): fill(c, fringe, S2)
                if new('cast'):                                                                                       # in 8 of 20 real faces the shadow of the hair reaches the brows or the eyes
                    with posed(c, 0, (0, 0), 5.2, 13.5): fill(c, fringe, S2)
        soft = 1 - parts.hard(P); fill(c, [(x + 92 * .236 * soft, y, k) for x, y, k in q(M['shade'])], S2)
        for s in (M['sockets'] if not new('socket') or soft < .5 else ()): fill(c, q(s), S2)
        N = q(M['nose']); tx, ty, _ = min(N)        # the nose is said once: a line to the tip and from there a small shadow triangle (086, 1297). Only side light darkens its whole side
        u = M.get('under', 44) * .236; bx, by = tx + u * .98, ty + u
        if new('nose'): v_ = .62 if M['lips'] else .84; bx, by = tx + u * .98 * v_, ty + u * (.74 if M['lips'] else .90); u *= v_
        under_ = soft > .5 or new('wedge')
        if new('wedge') and not M['lips']: bx, by, u = tx + (bx - tx) * .86, ty + (by - ty) * .86, u * .86
        if new('mark'): i_ = N.index(min(N)); T0 = N[0]; h_ = .40 if M['lips'] else .22; nosemark(c, (T0[0] + (tx - T0[0]) * h_, T0[1] + (ty - T0[1]) * h_), (tx, ty), M.get('under', 44) * .236 * (.92 if M['lips'] else 1.05), S2, L, M['lips'], 1)
        elif under_: fill(c, [(tx, ty, 1), (tx + u * .34, ty + u * .54, 0), (bx, by, 1), (bx + u * .50, by - u * .20, 1), (tx + u * .74, ty + u * .30, 0)], S2)       # the underside, seen a little from below
        else: fill(c, q(M['wedge']), S2)
        if M['tip'] and not new('mark'): fill(c, q(M['tip']), S2)
        if blush:
            for x, y, w in ((sum(p[0] for p in row(M['near']['up'])) / 5 + 14, 700, 60), (-60, 700, 30)):
                for i in range(3): inner(c, [(_x(x + (i - 1) * w * .4 + 8), _y(y - 14), 0), (_x(x + (i - 1) * w * .4 - 6), _y(y + 14), 0)], P.get('lid', P['lip']), 1.0, .4, .5)
    N = q(M['nose']); i = N.index(min(N)); y0 = N[0][1] + (N[i][1] - N[0][1]) * (.24 if not new('nose') else .58 if M['lips'] else .34); N = [p for p in N[:i + 1] if p[1] > y0]; new('mark') or inner(c, N, L, .84, .85, .06, .05)        # begins below the brow, ends AT the tip: no hook
    if under_ and not new('mark'): inner(c, [(tx - .2, ty - .3, 0), (tx + u * .34, ty + u * .52, 0), (bx, by, 0)], L, .84, .05, .55); (not new('nose') or not M['lips']) and inner(c, [(bx + u * .72, by - u * .22, 0), (bx + u * .98, by - u * .16, 0)], L, .8 if LOOK < 2 else .6, .2, .5)       # and a tick for the nostril
    if M['nostril'] and not new('mark'): inner(c, q(M['nostril']), L, .62, .4, .5)
    cline(c, C[:5], L, W, .4, .25); cline(c, C[4:chin + 2], L, W, .05, .3); cline(c, C[chin:], L, W * 1.05, .15, .30)
    mouth34(c, P, M, mouth)
    for q_ in M['bags']: inner(c, q(q_), L, .6, .4, .6)
    for e, g in (('near', None), ('far', (-.2, -.42, .34, .24))):
        E = M[e]; x, y, rx, ry = E['iris']; k = dict(glint=g) if g else {}
        if new('lash'): socket(c, q(E['up']), P['skin2'], 1 if e == 'near' else -1); k.update(spikes=2 if M['lips'] and e == 'near' else 1 if M['lips'] else 0)
        if 'lid' in P and not new('eye') and not ((new('meye') and parts.size_of(c) < 2.2 or parts.clear_eye(c))): fill(c, [(a, b - 1.2, k_) for a, b, k_ in q(E['up'])] + [(a, b - M['fold'] * .95 * (.5 if i in (0, 4) else 1), k_) for i, (a, b, k_) in list(enumerate(q(E['up'])))[::-1]], P['lid'], .55)
        eye(c, q(E['up']), q(E['lo']), (_x(x), _y(y), rx, ry), P, **thinlid(c, E, M.get('lids')), look=look if e == 'near' else (look[0] * .8, look[1]), open=open if not isinstance(open, (tuple, list)) else open[e == 'far'], fold=M['fold'], shade=M['lidshade'], lashcol=P['lash'], lower=(.42, .92), wide=wide, small=small, wet=wet, **k)
    a, b = brow
    for s, w_ in zip(M['brows'], M['browfat']): K = q(s) if not new('brow') else calm_brow(q(s), .14 if M['lips'] else .04); n_ = len(K); globals()['brow'](c, [(x, y + (a * (1 - i / (n_ - 1)) + b * i / (n_ - 1)) * .236, k_) for i, (x, y, k_) in enumerate(K)], w_, P[M['browcol']], M.get('thick'))
    return face
