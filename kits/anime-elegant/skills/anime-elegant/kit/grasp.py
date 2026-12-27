"""grasp.py: the hand that holds a thing, from the side that the posed arm really shows.

handwork.py had both grips of a fan (rod, fanhold) from the palm only; where the arm turns the back of the hand to us one saw a hand that cannot be on that arm.
What grips in television anime have in common (looked at under a grid):
  - closed fingers run together towards the ball of the thumb, they are not parallel; their tops lie on an arc, the little finger is a quarter shorter
  - ONE hard edge of shadow across all fingers at the last joint, no crescent on each of them
  - the thumb comes from the other side and lies across index and middle finger; from the back it lies along the thing
  - from the back: one large calm plane, short lines between low bumps, small pointed wedges at the knuckles
  - a hand bent against its forearm by more than 60 degrees is a closed shape with a round wrist IN FRONT of the arm, with one crease from the inner side (folded)
  - the end of a rod disappears in the fist; the edge of the palm ends where the forearm ends (bent)
Units as in handwork.py: hand upright, wrist at 0,0, thumb on the left, 160 to the tip of the middle finger.

In a shot: right=dict(what=grasp.baton, swing=...) instead of what='fan_point', right=dict(what=grasp.fan, wide=...) instead of what='fan'; all other arguments as before.
draw(c, P, pose, at, size, turn, flip, limb, dark, back=False, thing=...): the drawing itself, pose rod or fanhold        seen(b, side): +1 the palm looks at us, -1 the back"""
import cv2
import handwork as HW, whole
from body import *
from inked import contours, runs, near

HEEL = "-15,6 -18,-9 -28,-26 -35,-46 -35,-66 -30,-74! -12,-80 8,-80 27,-72! 36,-60 34,-36 25,-12 15,6"
HEEL_ = "-28,-26 -35,-46 -35,-66 -30,-74! -12,-80 8,-80 27,-72! 36,-60 34,-36 25,-12"                               # the same without its wrist, for `folded`
BACK = "-14,6 -18,-10 -28,-27 -34,-46 -37,-64 -37,-80! -20,-86 4,-87 24,-81 38,-68! 36,-46 26,-14 15,6"
GRIPS = dict(                                                                                                          # the palm looks at us
    rod=dict(heel='rod_heel', order=('little', 'ring', 'middle', 'index'), hold=(0, -71),
             index="-37,-66 -38,-84 -34,-95! -25,-99 -15,-97! -11,-86 -11,-66 -13,-55 -19,-50 -28,-52 -34,-58",
             middle="-13,-60 -14,-88 -10,-100! -1,-104 8,-101! 11,-88 8,-62 4,-50 -3,-45 -10,-49",
             ring="6,-58 9,-87 12,-98! 21,-99 28,-95! 30,-83 24,-57 18,-46 11,-43 6,-48",
             little="21,-53 27,-74 29,-86! 38,-86 43,-80! 43,-68 36,-49 29,-41 22,-40 18,-45",
             thumb="-19,-14 -28,-26 -37,-38! -47,-53 -49,-67! -38,-80 -16,-86 1,-87 9,-80 6,-70 -8,-66 -24,-63 -30,-57! -25,-46 -17,-36 -8,-26", root=(-13, -20), bare=30, knuckle="-42,-60 -35,-65", nail=(-1, -78, 8, 6, 8),
             edge="-52,-68 -12,-70 9,-68 27,-61 50,-52", fill="-32,-62! -20,-57 -4,-54 14,-52 27,-50! 36,-66! 14,-80 -10,-82 -32,-80!"),
    fanhold=dict(heel='rod_heel', order=('little', 'ring', 'middle'), hold=(-7, -66),
                 middle="-3,-58 -5,-80 -1,-92! 7,-97 15,-93! 18,-81 14,-60 9,-49 2,-46 -2,-50",
                 ring="12,-55 15,-78 18,-89! 27,-90 34,-84! 35,-73 29,-53 23,-44 16,-42 12,-47",
                 little="25,-50 31,-67 34,-76! 42,-76 47,-70! 46,-60 39,-45 32,-38 25,-38 21,-43",
                 thumb="-19,-14 -28,-26 -35,-38! -41,-52 -42,-66! -34,-82 -21,-96 -10,-101 -2,-96 -4,-86 -15,-74 -23,-64! -23,-53 -17,-41 -8,-29", root=(-13, -20), bare=30, knuckle="-37,-61 -29,-65", nail=(-11, -91, 7, 6, -46),
                 edge="-20,-70 14,-68 32,-60 54,-49", fill="-3,-60! 4,-54 18,-50 30,-46! 40,-58! 22,-74 4,-78 -3,-74!"))
BACKS = dict(                                                                                                          # the back looks at us: the thing lies behind the hand
    rod=dict(heel='back_heel', order=('little', 'ring', 'middle', 'index'), hold=(0, -71), near=True,
             index="-34,-60 -38.5,-87 -36,-98! -27,-103 -17,-99! -14,-88 -14,-66", middle="-16,-66 -16,-92 -12,-104! -2,-108 7,-103! 8,-90 6,-66", ring="5,-66 7,-90 11,-99! 20,-101 27,-94! 28,-82 23,-62", little="22,-60 27,-81 31,-90! 37,-88 41,-80! 40,-66 36,-46 30,-44",
             thumb="-15,-10 -28,-26 -42,-39! -58,-49 -73,-58! -87,-66 -93,-74 -88,-81 -74,-79 -58,-71! -46,-65 -35,-60 -22,-46 -12,-30", root=(-13, -22), bare=30, knuckle="-66,-56 -63,-64", nail=None,
             gaps=("-14.6,-92 -14,-80 -13,-73", "7.8,-94 7.2,-81 6,-72", "27.8,-85 26.2,-74 23,-66"), knots=("-30,-86! -25,-80 -25,-70! -29,-77", "-5,-90! 1,-81 0,-68! -5,-78")),
    fanhold=dict(heel='back_heel', order=('little', 'ring', 'middle', 'index'), hold=(-7, -66), near=False,
                 index="-33,-60 -36.5,-84 -37,-105! -32,-126 -25,-142 -18,-147 -13,-141 -15,-124 -19,-104! -16,-84 -15,-64", middle="-17,-64 -17,-86 -16,-107! -10,-130 -3,-147 5,-152 10,-145 7,-127 3,-106! 6,-86 6,-64", ring="5,-66 7,-88 11,-98! 20,-99 27,-92! 28,-80 23,-62", little="22,-60 27,-79 31,-88! 37,-86 41,-78! 40,-64 36,-46 30,-44",
                 thumb="-15,-10 -28,-26 -39,-40! -47,-56 -50,-74! -48,-92 -43,-104 -36,-104 -33,-92 -34,-74 -34,-60 -24,-46 -12,-30", root=(-13, -22), bare=30, knuckle=None, nail=None,
                 gaps=("-16.4,-92 -15.6,-80 -14,-72", "5.6,-94 6,-80 4,-71", "27.6,-83 26,-73 23,-65"), knots=("-29,-81! -24,-74 -24,-63! -28,-71", "-6,-86! 0,-77 -1,-64! -6,-74")))
# ---- the slim grip. The blind critics named a hand in two of five of our pictures, most often this fist ("four equal parallel bars", "mitten"). Measured on real hands (unit = the length H of the hand, here 160):
# the visible part of a closed finger is .26, .28, .28, .23 H long and 2.5 times as long as wide (ours were .31 to .37 and as wide as sausages); the four axes run together towards the wrist, index and little finger 20 to 40 degrees apart (ours 14);
# the middle joints lie on an arc; one finger stands off. Here it is the little one. It lies behind the thing that the others hold (`apart`). The ball of the thumb has its own line (`ball`).
SLIM = dict(
    rod=dict(GRIPS['rod'], apart=('little',),
             index="-26,-60 -33,-77 -35,-90! -29,-98 -19,-97! -15,-86 -11,-70 -9,-58 -13,-51 -21,-52",
             middle="-10,-58 -13,-78 -15,-97! -9,-105 1,-105! 5,-95 7,-77 7,-58 3,-49 -3,-48 -8,-52",
             ring="6,-56 5,-76 5,-92! 10,-100 20,-98! 24,-88 22,-70 18,-54 13,-47 8,-49",
             little="20,-56 21,-72 25,-89! 30,-101 33,-113! 36,-121 41,-123! 45,-120 45,-110 42,-95! 38,-79 36,-64 29,-52",
             thumb="-17,-13 -28,-24 -38,-37! -45,-48 -46,-61! -38,-72 -21,-78 -6,-80 2,-75 1,-67 -9,-62 -22,-58 -29,-52! -27,-43 -19,-32 -9,-23", nail=(-5, -73, 7, 5, 6), knuckle="-40,-55 -33,-59",
             edge="-50,-66 -12,-68 9,-66 27,-60 50,-52", fill="-32,-62! -20,-55 -4,-52 14,-50 22,-49! 26,-66! 14,-80 -10,-82 -32,-80!", ball="-21,-46 -10,-38 -5,-26 -7,-12"))
SLIM['fanhold'] = dict(GRIPS['fanhold'], middle="-4,-57 -6,-78 -4,-91! 2,-98 11,-97! 15,-88 14,-72 12,-57 7,-47 0,-46 -3,-50", ring="11,-54 13,-74 15,-87! 21,-92 30,-88! 32,-77 28,-58 23,-46 16,-42 12,-46",
                       little="24,-49 27,-65 33,-81! 38,-92 41,-103! 44,-111 49,-113! 53,-110 53,-100 50,-86! 45,-70 41,-56 32,-44", ball="-21,-46 -11,-38 -6,-26 -8,-12")
SLIM['firm'] = dict(SLIM['rod'], apart=(), little="20,-53 21,-69 25,-82! 30,-88 37,-86! 41,-78 40,-66 36,-52 31,-44 24,-45")                                   # a hand that pulls with all its strength: the little finger holds on too
GRIPS['firm'] = GRIPS['rod']
if new('slim'): GRIPS = dict(GRIPS, **SLIM)                                                                          # only where the palm looks at us: from the back, thumb and little finger both standing out read as a surfer's greeting
HW.POSES.update(rod_heel=dict(palm=HEEL, order=(), gaps=[], creases=[], far=(.40, .26, .30, .24, .24)), back_heel=dict(palm=BACK, order=(), gaps=[], creases=[], far=(.34, .20, .22, .20, .20)))
DIM = (.70, .60, .66)                                                                                                  # what the shadow of the hand leaves of the light on the thing


def seen(b, side): h = b.d['hands'][side + ' hand']; W = np.array(h['wrist'], float); return float(np.array(h['palm'], float) @ unit(np.asarray(b.c['at'], float) - W))


def union(*S):
    q = skia.Path()
    for s in S: q = skia.Op(q, s, skia.PathOp.kUnion_PathOp) or q
    return q


def bent(k, limb, T, s):
    """The outline of a palm whose hand is bent towards the little finger: its edge ends where the forearm ends, otherwise the outline has a step there."""
    if limb is None: return k
    E = [np.asarray(x[-1][:2], float) for x in limb]; o, x_, y_ = T([(0, 0), (100, 0), (0, 100)]); ex, ey = (x_ - o) / np.linalg.norm(x_ - o), (y_ - o) / np.linalg.norm(y_ - o); e = max(E, key=lambda q: float((q - o) @ ex)); x, y = float((e - o) @ ex) / s, float((e - o) @ ey) / s
    w = float(np.clip(np.linalg.norm(E[0] - E[1]) / (30 * s), .80, 1.25)); g = 1 + (w - 1) * float(np.clip((y + 40) / 40, 0, 1)); a, b = k.rsplit(' ', 1); bx, by = map(float, b.split(','))            # handwork.draw widens the palm by g
    return k if x < bx * w + 1.5 or abs(y - by) > 16 else f'{a} {x / g:.1f},{y:.1f}'


def folded(limb, ax, s, over=60.):
    """A hand bent against its forearm by more than `over` degrees lies in front of it. -> the forearm as a path, the middle and half the width of its end, the end of its inner side; or None."""
    if limb is None: return None
    A, B = (np.asarray(x, float)[:, :2] for x in limb); d = unit((A[-1] + B[-1] - A[-min(len(A), 12)] - B[-min(len(B), 12)]) / 2)
    if math.degrees(math.acos(float(np.clip(d @ ax, -1, 1)))) < over: return None
    m = (A[-1] + B[-1]) / 2; return polygon(np.concatenate([A, B[::-1]])), m, max(14.5 * s, float(np.linalg.norm(A[-1] - B[-1])) / 2 * 1.03), max((A[-1], B[-1]), key=lambda e: float((e - m) @ ax))


def round_crook(S, a, b, top, w):
    """The shadow along the edge of a hand whose wrist is bent towards that side: a strip that follows the outline of S from a (on the hand) round the crook to b (on the forearm) and ends there in a point. top: where the strip begins, up the hand; w: its width at a. None if the outline does not lead from a to b."""
    K = contours(S)[0]; i, j = (int(np.hypot(*(K - p).T).argmin()) for p in (a, b)); n = len(K); E = min((np.take(K, range(i, i + (j - i) % n + 1), 0, mode='wrap'), np.take(K, range(i, i - (i - j) % n - 1, -1), 0, mode='wrap')), key=len)
    if len(E) < 8 or np.hypot(*(K[i] - a)) > w or np.hypot(*(K[j] - b)) > w: return None
    d = np.gradient(E, axis=0); m = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.hypot(*d.T))[:, None]; m = m if S.contains(*map(float, E[len(E) // 2] + m[len(E) // 2] * .3 * w)) else -m
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(E, axis=0).T))]; x = np.clip((l / l[-1] - .30) / .70, 0, 1); inner = E + m * (w * (1 - x * x * (3 - 2 * x)))[:, None]; return polygon(np.concatenate([[top], inner, (E - m * 6.)[::-1], [top - m[0] * (w + 6.)]]))


def draw(c, P, pose='rod', at=(0, 0), size=1., turn=0., flip=False, limb=None, dark=(), kind='woman', glove=None, light=(-.55, -.84), thing=None, back=False, through=False, **_):
    """through: the thing goes through the fist and comes out under the little finger."""
    arm_, limb = limb, whole.plain(limb); kind = kind or 'woman'; s = size * HW.KIND[kind][0]; T = HW._frame(at, s, turn, flip); D = (BACKS if back else GRIPS)[pose]; R = lambda k, closed=False: T(HA.trace(row(k), closed)[0]); bare = not glove and P.get('nail') != P.get('skin')
    lit, sh, dk, ln = HA.tones(P, glove or 'skin'); L = np.array(light, float); ax = T([(0, -100)])[0] - T([(0, 0)])[0]; ax /= np.linalg.norm(ax); nn = np.array([-ax[1], ax[0]]); nn = nn if nn @ L < 0 else -nn; far = -ax if ax @ L > 0 else ax; lw = INN * 1.02
    if back: HW.POSES['back_bent'] = dict(HW.POSES[D['heel']], palm=bent(BACK, limb, T, s))
    fold = None if back else folded(limb, ax, s); fold and isinstance(arm_, whole.Limb) and arm_.finish(); limb = whole.own(arm_)      # a fist bent back lies before the end of its arm, any other makes one skin with it
    if fold:                                                                                                            # its own closed shape with a round wrist, its shadow on the forearm
        ring = fold[1] + fold[2] * np.array([(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 60, endpoint=False)]); heel = union(polygon(R(HEEL_, True)), polygon(cv2.convexHull(np.concatenate([T([(-34, -42), (-28, -26), (25, -12), (33, -34)]), ring]).astype(np.float32))[:, 0].astype(float)))
        c.save(); c.clipPath(fold[0], skia.ClipOp.kIntersect, True); c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDarken)); c.drawPath(moved(heel, *(far * 7 * s + nn * 5 * s)), paint(sh)); c.restore(); c.restore()
        away = moved(heel, *(-nn * 9 * s))
        if new('whole'):                                                                                                # the dark edge of the hand grows narrower upwards, where it meets the shadow of the thumb: it began as a block
            o = fold[1] - ax * fold[2]; r_ = skia.Matrix(); a_ = math.degrees(math.atan2(6.5, 62)); r_.setRotate(a_ if np.array([-ax[1], ax[0]]) @ nn > 0 else -a_, *map(float, o)); away = skia.Path(away); away.transform(r_)
        c.drawPath(heel, paint(lit)); c.save(); c.clipPath(heel, skia.ClipOp.kIntersect, True); c.clipPath(away, skia.ClipOp.kDifference, True); c.drawPath(heel, paint(sh)); c.restore()
        if new('whole'): k_ = paint(sh); k_.setStyle(skia.Paint.kStrokeAndFill_Style); k_.setStrokeWidth(1.6); c.save(); c.clipPath(fold[0], skia.ClipOp.kIntersect, True); c.clipPath(away, skia.ClipOp.kDifference, True); c.drawPath(heel, k_); c.restore()      # two shadows that meet leave no hairline of light
    else: heel = HW.draw(c, P, 'back_bent' if back else D['heel'], at, size, turn, flip, limb, dark, kind=kind, glove=glove, light=light, lines=False, shade=not back)
    arm = union(*[q if isinstance(q, skia.Path) else polygon(HA.trace(q, True)[0]) for q in dark]) if back else skia.Path(); O = {f: R(D[f], True) for f in (*D['order'], 'thumb')}; F = {f: polygon(K) for f, K in O.items()}; four = union(*[F[f] for f in D['order']]); th = F['thumb']

    def rim_(S, own, ball=False):
        """The outline round everything that is not the arm. ball: also round the ball of the thumb, where hand and thumb meet. Seen from the back, with the side of the little finger in the shade, it begins below that finger: the strip of shade covers the inner half of the line there (found by seamcheck.py)."""
        own = np.concatenate(own)
        for K in contours(S)[:1]:
            for k, all_ in runs(K, (near(K, own) < 1.2) & ((K - T([(0, 0)])[0]) @ ax > (0 if ball else 80) * s) | (ball and np.hypot(*(K - T([(-28, -27)])[0]).T) < 15 * s) | (back and lee and ((K - T([(0, 0)])[0]) @ ax > 26 * s) & ((K - T([(0, 0)])[0]) @ ax < 82 * s) & ((K - m) @ nn > .6 * hi))): con(c, [(*p, 0) for p in k], ln, CON, .02, .02, closed=all_)

    def finger(f, on, fill=True, free=False):
        """One finger: light, shadow, its line where no other finger lies before it."""
        fill and c.drawPath(F[f], paint(lit))
        with inside(c, F[f]): on()
        K = O[f]; c.save(); [c.clipPath(F[g], skia.ClipOp.kDifference, True) for g in D['order'][D['order'].index(f) + 1:]]; (back or free) and c.clipPath(heel, skia.ClipOp.kDifference, True); con(c, np.concatenate([K, K[:len(K) // 9]]), ln, lw, .1, .1, .3); c.restore()

    def thumb():
        """It grows out of the ball of the hand; there it has no line."""
        c.drawPath(th, paint(lit)); r = T([D['root']])[0]; K = O['thumb']; i = int(np.hypot(*(K - r).T).argmin()); n = len(K)
        d = -far * 5. * s - nn * 2.5 * s; whole = union(heel, th, four); minus = lambda A, B: skia.Op(A, B, skia.PathOp.kDifference_PathOp) or skia.Path()
        with inside(c, th): c.drawPath(minus(whole, moved(whole, *d)), paint(sh)); c.clipPath(oval(*r, 38 * s, 38 * s), skia.ClipOp.kDifference, True); c.drawPath(minus(th, moved(th, *d)), paint(sh))
        with inside(c, union(heel, th)): c.clipPath(oval(*T([(-28, -27)])[0], 13 * s, 13 * s), skia.ClipOp.kIntersect, True); c.clipPath(arm, skia.ClipOp.kDifference, True); c.drawPath(whole, paint(lit)); c.drawPath(minus(whole, moved(whole, *d)), paint(sh))      # where the two outlines ran side by side
        W_ = contours(whole)[0]; D.get('near', True) and [con(c, [(*p, 0) for p in k], ln, lw, .12, .30, .4) for k, _ in runs(np.roll(K, -i, 0), (near(np.roll(K, -i, 0), W_) > 1.6) & (np.hypot(*(np.roll(K, -i, 0) - r).T) > D['bare'] * s))]
        D['knuckle'] and inn(c, R(D['knuckle']), ln, INN * .8, .2, .6)
        if back:
            with inside(c, heel): c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDarken)); c.drawPath(arm, paint(sh)); c.restore()      # the shadow of the forearm lies over the root of the thumb too
        if not D.get('near', True): rim_(union(heel, th), [O['thumb']], ball=True)                                       # behind the open fan: its outline comes before the fan
        if bare and D['nail']: x, y, w, h, a = D['nail']; a = math.radians(a); inn(c, T([(x + w * math.cos(t) * math.cos(a) - h * math.sin(t) * math.sin(a), y + w * math.cos(t) * math.sin(a) + h * math.sin(t) * math.cos(a)) for t in np.linspace(-2.3, 2.3, 24)]), blend(ln, lit, .3), INN * .6, .2, .2)

    def held(*front, clip=None):
        """The thing, with the shadow that the hand throws on it."""
        if not thing: return
        c.save(); clip and c.clipPath(clip, skia.ClipOp.kDifference, True); c.saveLayer(); thing(c, T([D['hold']])[0], s); p = skia.Paint(Color4f=skia.Color4f(*DIM, 1.), BlendMode=skia.BlendMode.kModulate, AntiAlias=True); c.drawPath(moved(union(*front), *(far * 5 * s + nn * 4 * s)), p); c.restore(); c.restore()

    if back:
        m = T([(0, -45)])[0]; v = (R(BACK) - m) @ nn; hi, wide = v.max(), v.max() - v.min(); q = m + nn * (hi - wide * .20); lee = float((T([(100, 0)])[0] - T([(0, 0)])[0]) @ nn) > 0; one = any(arm.contains(*map(float, T([(0, y)])[0] + nn * x * s)) for x in (8, 13) for y in (4, 12))      # one: the shadow of the forearm lies on the same side, then the strip runs into it; otherwise it tapers off on the edge
        bent_ = None
        if new('crook') and lee and limb is not None:
            A, B = (np.asarray(x, float)[:, :2] for x in limb); f = (A[0] + B[0] - A[-1] - B[-1]) / 2; f = f / max(1e-6, float(np.hypot(*f))); up = max((A, B), key=lambda X: float((X[-1] - m) @ ax + (X[0] - m) @ ax)); l = np.r_[np.cumsum(np.hypot(*np.diff(up[::-1], axis=0).T))[::-1], 0]
            e = up[int(np.abs(l - 20 * s).argmin())]; dark_ = arm.contains(*map(float, e + ((A[-1] + B[-1]) / 2 - up[-1]) * .3))      # is the forearm itself dark along this edge? then the strip runs on into that shadow
            if f @ nn > .35 and not dark_: bent_ = round_crook(heel, m + nn * hi - ax * 12 * s, e, q + ax * 20 * s, wide * .20)      # until now the strip was a rectangle that lay over half of the forearm and stopped in a square block
        with inside(c, heel): c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDarken)); c.drawPath(arm, paint(sh)); lee and c.drawPath(bent_ if bent_ is not None else polygon(np.array([q + ax * 20 * s, q - ax * 28 * s, *([q - ax * 52 * s] if one else []), m + nn * hi * 1.02 - ax * 52 * s, m + nn * (hi + 60 * s) - ax * 52 * s, m + nn * (hi + 60 * s) + ax * 20 * s])), paint(sh)); c.restore()
        if not D['near']: thumb()                                                                                       # behind the open fan
        held(four, *([th] if D['near'] else []), clip=union(heel, four)); D['near'] and thumb(); rim = union(heel, four)
        if thing and not D['near']:                                                                                     # where the thing passes behind the hand, the hand needs its whole outline; the root of the thumb had covered it
            K = contours(rim)[0]; c.saveLayer(); [con(c, [(*p, 0) for p in k], ln, CON, .02, .02, closed=a) for k, a in runs(K, ((near(K, np.concatenate([O[f] for f in D['order']])) >= .8) | ((K - T([(0, 0)])[0]) @ ax < 82 * s)) & ((K - T([(0, 0)])[0]) @ ax > 30 * s))]
            c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDstIn)); thing(c, T([D['hold']])[0], s); c.restore(); c.restore()
        long = [f for f in D['order'] if float(((O[f] - T([(0, 0)])[0]) @ ax).max()) > 125 * s]; side = polygon(np.array([q - ax * 9 * s, q + ax * 150 * s, q + ax * 150 * s + nn * 90 * s, q - ax * 9 * s + nn * 90 * s])); fist = [f for f in D['order'] if f not in long]
        def on(f):
            if f not in long: return
            c.clipPath(heel, skia.ClipOp.kDifference, True); c.drawPath(skia.Op(F[f], moved(F[f], *(-nn * 5.5 * s - far * 1.5 * s)), skia.PathOp.kDifference_PathOp) or skia.Path(), paint(sh))
        c.drawPath(union(*[F[f] for f in fist]), paint(lit))
        if lee:                                                                                                         # only when the side of the little finger lies in the shade; beside the thumb the strip fell to pieces
            with inside(c, union(heel, *[F[f] for f in fist])): c.drawPath(side, paint(sh))                                 # one edge of shadow down the far side of the closed hand
        for f in D['order']: finger(f, lambda: on(f), f in long)
        with inside(c, rim):
            for i, q in enumerate(D['gaps']): K = R(q); w, w0 = ((5.5, 5.5) if D['order'][3 - i] in long else (3.6, .3)); w *= s; w0 *= s; h = len(K) // 2; area(c, [(*(K[0] - nn * w0), 1), (*(K[h] - nn * w * .8), 0), (*K[-1], 1), (*K[h], 0), (*K[0], 1)], sh); inn(c, K, ln, INN * .9, .1, .6)      # on the side of the finger that lies behind, where its own shadow runs down
            for q in D['knots']: c.drawPath(polygon(R(q, True)), paint(sh))
    else:
        off = D.get('apart', ()); shut = union(*[F[f] for f in D['order'] if f not in off]) if off else four
        for f in off: finger(f, free=True, on=lambda: c.drawPath(skia.Op(F[f], moved(F[f], *(-nn * 5. * s - far * 2. * s)), skia.PathOp.kDifference_PathOp) or skia.Path(), paint(sh)))      # it stands in the light, only its far edge is dark
        with inside(c, heel): c.drawPath(moved(shut, *(-ax * 7 * s + nn * 2 * s)), paint(sh)); D.get('ball') and inn(c, R(D['ball']), ln, INN * .85, .15, .5)
        held(shut, th, clip=heel if pose in ('rod', 'firm') and not through else None)                                                            # the end of a rod disappears in the fist; without this it stood between fingertips and palm like a splinter
        with inside(c, union(four, heel)): c.drawPath(polygon(R(D['fill'], True)), paint(dk))
        e = R(D['edge']); low = polygon(np.concatenate([e, (e + far * 90 * s)[::-1]]))                                  # everything beyond the last joint lies in the shadow, and so does what the thumb covers
        for f in D['order']: f in off or finger(f, lambda: (c.drawPath(low, paint(sh)), c.drawPath(moved(th, *(far * 6 * s + nn * 3 * s)), paint(sh))))
        thumb()
    if through and thing and not back and D.get('apart'):                                                               # what stands behind the thing has no line over it
        c.saveLayer(); rim_(union(heel, four, th), [O[f] for f in D['apart']]); c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDstOut)); thing(c, T([D['hold']])[0], s); c.restore(); c.restore()
        rim_(union(heel, four, th), [O[f] for f in O if f not in D['apart']], ball=True)
    else: fold or rim_(union(heel, four, *([th] if D.get('near', True) else [])), [O[f] for f in O if f != 'thumb' or D.get('near', True)], ball=D.get('near', True))
    if fold:                                                                                                            # its whole outline, open only where the outer side of the forearm runs into the wrist
        K = contours(union(heel, four, th))[0]; on = np.array([fold[0].contains(*map(float, p)) for p in K]); [con(c, [(*p, 0) for p in k], ln, CON, .02, .02, closed=a) for k, a in runs(K, ~on)]
        if on.any(): k = max((k for k, _ in runs(K, on)), key=len); k = k if np.hypot(*(k[0] - fold[3])) < np.hypot(*(k[-1] - fold[3])) else k[::-1]; k = k[:max(4, int(len(k) * .5))]; con(c, [(*p, 0) for p in k], ln, CON * .85, .02, .5)
    return union(heel, four, th)


def placed(b, side, back, arm=False):
    """Where the posed hand is in the picture: wrist, turn, flip, light. arm: fingers that point at us have no direction in the picture; then the hand goes on in the line of its forearm (it tipped over sideways)."""
    h = b.d['hands'][side + ' hand']; turn = b.hand_turn(side); v = b.J[side + ' wrist'] - b.J[side + ' elbow']
    if arm and np.hypot(*v) > .10 * b.m1: k = float(np.clip((abs(float(np.array(h['fingers'], float) @ unit(np.asarray(b.c['at'], float) - np.array(h['wrist'], float)))) - .60) / .30, 0, 1)); turn += k * ((math.degrees(math.atan2(v[0], -v[1])) - turn + 180) % 360 - 180)
    return tuple(b.J[side + ' wrist']), turn, ((side == 'right') != bool(back)) != bool(b.mirror), (.55 if b.mirror else -.55, -.84)      # a right hand from the back has its thumb on the left


@whole.at_arm
def baton(c, b, P, side, limb, dark=(), size=1.12, swing=0., kind='woman', glove=None, back=None, **_):
    """The closed fan as a baton. In a shot: right=dict(what=grasp.baton, swing=...) instead of what='fan_point'. back: None = whatever side the arm shows in this drawing; True or False for a whole shot in which the hand passes the edge."""
    back = seen(b, side) < -.3 if back is None else back; at, tu, flip, light = placed(b, side, back); thr = new('slim') and not back and abs(swing) < 35; return draw(c, P, 'rod', at, b.u * size, tu, flip, limb, dark, kind, glove, light, back=back, through=thr, thing=lambda c, h, z: HW.closed_fan(c, P, at, z, tu, flip, swing=swing, tail=20 if thr else 0))


@whole.at_arm
def fan(c, b, P, side, limb, dark=(), size=1.25, turn=32., lean=-8., wide=122., radius=165., tip=.12, kind='woman', glove=None, back=None, **_):
    """The open fan (fan.py), its rivet in this hand. In a shot: right=dict(what=grasp.fan, wide=...) instead of what='fan'."""
    from fan import open_fan
    back = seen(b, side) < -.3 if back is None else back; at, tu, flip, light = placed(b, side, back, arm=True); s = b.u * size * .92; h = b.d['hands'][side + ' hand']; W = b.J3[side + ' wrist']
    q = HW._frame(at, s * HW.KIND[kind][0], tu, flip)([(BACKS if back else GRIPS)['fanhold']['hold']])[0]; X = W + np.array(h['fingers'], float) * .05 + np.array(h['palm'], float) * .03; m = b.metre(X); d = (q - b.at(X)) * np.array([-1 if b.mirror else 1, 1]); X = X + np.asarray(b.c['right'], float) * d[0] / m - np.asarray(b.c['up'], float) * d[1] / m
    t = math.radians(turn); g = 1 if (b.at(X + np.array(h['thumb_side'], float) * .1) - b.at(X))[0] > 0 else -1; U = unit(np.array([0, tip, 1.])); V = np.array([math.cos(t) * g, -math.sin(t), 0.]); V = unit(V - (V @ U) * U)
    return draw(c, P, 'fanhold', at, s, tu, flip, limb, dark, kind, glove, light, back=back, thing=lambda c, h_, z: open_fan(c, b, P, X, U, V, radius * b.u / b.metre(X), lean, wide))
