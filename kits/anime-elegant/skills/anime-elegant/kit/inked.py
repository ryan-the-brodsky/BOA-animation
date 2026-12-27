"""inked.py: the hand of the posed body, inked as finished series ink it.

Read off sixteen real hands at the size of a waist shot, laid beside ours at the same size: theirs have round, blunt, thick fingers, one clean thin line between two fingers from the tips to
the web, nails, one shade on the side away from the light and a small dark triangle where two fingers part. Ours ended in points or squares and had frayed stripes between the fingers. No critic ever said it that way;
they said "wiry", "prongs", "blocks", "sausages" and asked for knuckles.

No stock drawing: every finger lies where the stage put it, before or behind its neighbour. The scene needs fingers=True.
inked(c, b, P, side, limb, dark, kind='woman', glove=None, size=1.2, nails=True, thing=None)
limb, dark: what bare_arm or wrist_limb returned. thing(c): draws what the hand holds; the fingers that close round it come after it."""
from body import *
import pen, whole as WH
from grown import has, dense, JOINTS
from parts import new

HALF = dict(woman=.0094, small=.0096, man=.0112, big=.0126)                                                          # half a finger at its root, metres
THICK = dict(index=1.0, middle=1.03, ring=.98, little=.86, thumb=1.12)
FOUR = ('index', 'middle', 'ring', 'little')
PROP = dict(thumb=(.84, .98), index=(.86, 1.07), middle=(.86, 1.08), ring=(.86, 1.08), little=(.86, 1.02))              # palm : middle finger = 1 : 1.1; at 1 : 1.3 the hands looked like rakes


def capsule(K, w, cap=9, sharp=1.):
    """A finger as one outline: a row of points with its half widths, a corner of the bone stays a soft corner, the end is round."""
    K, w = np.asarray(K, float), np.asarray(w, float)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]
    if s[-1] < .4: a = np.linspace(0, 2 * np.pi, 26, endpoint=False); return K[-1] + w.max() * np.stack([np.cos(a), np.sin(a)], 1), None
    t = np.linspace(0, s[-1], max(8, int(s[-1] / 1.5)))
    X = np.stack([np.interp(t, s, K[:, i]) for i in (0, 1)], 1)
    g = np.array([1, 2, 3, 2, 1.]) / 9
    r = max(1, int(.32 * w.mean() / (t[1] - t[0])))
    for _ in range(r): Y = np.pad(X, ((2, 2), (0, 0)), 'edge'); X = np.concatenate([X[:1], np.stack([np.convolve(Y[:, i], g, 'valid') for i in (0, 1)], 1)[1:-1], X[-1:]])
    d = np.gradient(X, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]
    n = np.stack([-d[:, 1], d[:, 0]], 1); h = np.interp(t, s, w)[:, None]
    e = d[-1]; a0 = np.arctan2(n[-1][1], n[-1][0]); a = np.linspace(0, -np.pi, cap)[1:-1] * (1 if np.cross(np.r_[n[-1], 0], np.r_[e, 0])[2] < 0 else -1)
    tip = X[-1] + h[-1] * np.stack([np.cos(a0 + a), np.sin(a0 + a)], 1)
    if sharp != 1.: tip = tip + e * ((tip - X[-1]) @ e)[:, None] * (sharp - 1)                                      # a lady's fingertip runs out longer than a half circle
    return np.concatenate([X + n * h, tip, (X - n * h)[::-1]]), len(X)


def contours(p, step=1.6):
    """A path as rows of points."""
    out = []; m = skia.PathMeasure(p, True)
    while True:
        L = m.getLength(); k = max(4, int(L / step))
        if L > 3 * step: Q = [m.getPosTan(L * i / k)[0] for i in range(k)]; out.append(np.array([[float(q.x()), float(q.y())] for q in Q]))
        if not m.nextContour(): break
    return sorted(out, key=len, reverse=True)


def runs(K, on):
    """The stretches of a closed row of points for which on is true, and whether it is the whole row."""
    if on.all(): return [(K, True)]
    i0 = int(np.flatnonzero(~on)[0]); K, on = np.roll(K, -i0, 0), np.roll(on, -i0); out, run = [], []
    for p, o in zip([*K, K[0]], [*on, False]):
        if o: run.append(p)
        else: len(run) > 5 and out.append((np.array(run), False)); run = []
    return out


def near(K, Q): return np.sqrt(((K[:, None] - np.asarray(Q)[None]) ** 2).sum(2)).min(1)


def put(*S):
    q = S[0]
    for s in S[1:]: q = skia.Op(q, s, skia.PathOp.kUnion_PathOp) or q
    return q


@WH.at_arm
def inked(c, b, P, side, limb, dark=(), kind='woman', glove=None, size=1.2, nails=True, thing=None, open=None, thumb=None, front=None, **_):
    """open: {finger: 0..1}, unbent towards the plane of the palm. thumb: a direction in the room along which it lies. thing(c, J, shape): what the hand holds, J the joints, shape what lies in front of it; front: the fingers in front of it (default: whatever closes round it)."""
    if new('whole'): limb = WH.own(limb)
    m_ = glove or 'skin'; lit, sh, dk, ln = P[m_], P[m_ + '2'], P[m_ + '3'], P[m_ + '_']
    h = b.d['hands'][side + ' hand']; W = np.asarray(b.J3[side + ' wrist'], float); a, n, g = (np.array(h[k], float) for k in ('thumb_side', 'palm', 'fingers')); r = HALF[kind] * size * (1.08 if glove else 1); tp = kind != 'man' and kind != 'big' and trial('taper'); size *= .74 if tp else 1; r *= .84 * .74 if tp else 1      # tp: measured on two real hands: a finger .13 E wide at the root, .07 at the tip, .6 E long
    eye = unit(b.c['at'] - W); see = float(n @ eye); m0 = b.metre(W); px = r * m0
    # ---- joints in the room: knuckle, two joints, tip. A studio hand has a shorter palm and longer fingers than a body
    J = {}
    for f in ('thumb', *FOUR):
        q = [np.asarray(b.J3[f'{side} {f} {i}'], float) for i in (1, 2, 3)]; q.append(q[2] + (q[2] - q[1]) * (.86 if f != 'thumb' else .80)); q = [W + (v - W) * size for v in q]; k_, l_ = PROP[f]; o = [W + (q[0] - W) * k_]
        for i in (1, 2, 3): o.append(o[-1] + (q[i] - q[i - 1]) * l_ * (1.08 if tp and f != 'thumb' else 1))
        J[f] = o
    for f, v in (('index', .62), ('middle', 1.), ('ring', 1.), ('little', .60)): J[f] = [J[f][0]] + [p - a * ((p - J[f][0]) @ a) * v for p in J[f][1:]]          # middle and ring finger lie together
    # the four roots stand side by side, one finger apart
    mid = sum(J[f][0] for f in FOUR) / 4
    for i, f in enumerate(FOUR): d = mid + a * (1.5 - i) * 1.86 * r + g * (0, .0045, .0010, -.0085)[i] * size - J[f][0]; d -= n * (d @ n); J[f] = [q + d for q in J[f]]
    for f, o in (open or {}).items():
        q = [J[f][0]]
        for i in (1, 2, 3): d = J[f][i] - J[f][i - 1]; l = np.linalg.norm(d); v = d / l * (1 - o) + unit(g + n * .10) * o; q.append(q[-1] + v / np.linalg.norm(v) * l)
        J[f] = q
    fold = float(np.mean([(J[f][2] - J[f][0]) @ n for f in FOUR])) / (r * 2)                                           # how far the fingers are curled into the palm, in finger widths
    if thumb is not None:                                                                                              # thumb(J): where its tip presses; the joints bow outwards on the way
        z = np.asarray(thumb(J), float); t0 = J['thumb'][0]; J['thumb'] = [t0, t0 + (z - t0) * .40 + a * r * 1.5 + n * r * .5, t0 + (z - t0) * .74 + a * r * 1.2 + n * r * .5, z]
    elif fold > .95:                                                                                                     # a closed hand: the thumb lies across the middle joints of index and middle finger, outside
        t0 = J['thumb'][0]; m1 = J['index'][1] * .5 + J['index'][2] * .5; m2 = J['middle'][1] * .45 + J['middle'][2] * .55; J['thumb'] = [t0, t0 * .50 + (m1 + a * r * 1.6) * .50 + n * r * .5, m1 + n * r * 1.45 + a * r * .9, m2 + n * r * 1.7 - a * r * .7]
    at, ang = b.at, lambda u, v: math.degrees(math.acos(max(-1, min(1, float(unit(u) @ unit(v))))))
    JOINTS.clear(); JOINTS.update({f: [at(p) for p in q] for f, q in J.items()})
    # ---- pieces
    T = []                                                                                                             # (name, piece, polygon path, points, widths, how far it stands before the palm towards the eye, attached to the palm?)
    for f, q in J.items():
        w = [px * THICK[f] * v for v in (((1.10, 1.08, .92, .62) if f == 'thumb' else (1.02, .98, .84, .56)) if tp else ((1.10, 1.10, .98, .76) if f == 'thumb' else (1.0, .98, .88, .68)) if kind == 'man' and trial('mtaper') else (1.10, 1.12, 1.02, .84) if f == 'thumb' else (1.0, 1.0, .94, .80))]; K = np.array([at(v) for v in q]); D = np.array([float((v - W) @ eye) for v in q])
        bent_ = f != 'thumb' and ang(q[1] - q[0], q[2] - q[1]) > 52
        root = K[0] + (K[1] - K[0]) * .12
        parts_ = [(np.array([root, K[1]]), w[:2], D[:2].mean(), True), (K[1:], w[1:], D[1:].mean(), False)] if bent_ else [(np.array([root, *K[1:]]), w, D[1:].mean(), True)]
        for i, (k, w_, d, base) in enumerate(parts_): p, j = capsule(k, w_, sharp=(1.7 if tp else 1.3 if kind == 'man' and trial('mtaper') else 1.) if i == len(parts_) - 1 else 1.); T.append(dict(f=f, i=i, S=skia.Op(polygon(p), polygon(p), skia.PathOp.kUnion_PathOp) or polygon(p), P=p, j=j, K=k, w=w_, d=d, base=base, last=i == len(parts_) - 1, q=q))
    palm_d = float(np.mean([(J[f][0] - W) @ eye for f in FOUR])) * .6
    # ---- the palm: wrist, ball of the thumb, knuckles; the forearm runs into it
    A, B = (dense(x) for x in limb); up = .30 * min(1., max(.35, abs(see) * 1.5)); disc = lambda q, rad: np.asarray(q) + rad * np.stack([np.cos(np.linspace(0, 6.2, 14)), np.sin(np.linspace(0, 6.2, 14))], 1)
    ax = unit((A[-1] + B[-1]) / 2 - (A[0] + B[0]) / 2); in_ = unit(B[-1] - A[-1]) * .8
    Q = [A[-1:], B[-1:], A[-1:] - ax * 3 + in_, B[-1:] - ax * 3 - in_] + [disc(at(J[f][0]), px * .98) for f in FOUR] + [disc(at(J[f][0] + (J[f][1] - J[f][0]) * up * (.8 if f == 'little' else 1)), px * .80) for f in FOUR] + [disc(at(W + g * .010 + a * s * .017), .010 * m0) for s in (-1, 1)]
    A_ = A if near(A[-1:], [at(J['thumb'][0])])[0] < near(B[-1:], [at(J['thumb'][0])])[0] else B; l_ = np.r_[np.cumsum(np.hypot(*np.diff(A_[::-1], axis=0).T))[::-1], 0]; heel = A_[max(1, int(np.argmin(np.abs(l_ - .024 * m0))))][None]      # the ball of the thumb grows out of the forearm in one line, without a notch
    th_ = next(q for q in T if q['f'] == 'thumb')                                                                                  # web: the ball is as thick as the thumb that grows out of it; before, the flat end of the thumb stood out over it, a square step of .8 cm
    ball = [disc(at(W + g * .012 + a * .017), .010 * m0), disc(th_['K'][0], th_['w'][0] * 1.03) if new('web') else disc(at(J['thumb'][0]), px * 1.02), disc(at(J['index'][0] - g * .010), px * .7), disc(at(W + g * .02), px), heel]
    hull = lambda L: polygon(cv2.convexHull(np.concatenate(L).astype(np.float32))[:, 0].astype(float)); palm = put(hull(Q), hull(ball)); stub = polygon(np.concatenate([A, B[::-1]]))
    one = new('whole'); hand_ = palm; unit_ = .00112 * m0 * size                                                      # one: forearm and hand are one skin (whole.py)
    if one:
        n_ = lambda X: max(0, len(X) - 1 - int(48 * unit_)); a5, b5 = A[n_(A):], B[n_(B):]; ring_ = [disc(at(W), 9 * unit_), a5[-1 - min(len(a5) - 1, int(9 * unit_)):], b5[-1 - min(len(b5) - 1, int(9 * unit_)):], disc(at(W + g * .012 + a * .014), 8 * unit_), disc(at(W + g * .012 - a * .014), 8 * unit_)]
        palm = WH.joint(put(palm, polygon(np.concatenate([a5, b5[::-1]])), hull(ring_)), [(a5[-1] + b5[-1]) / 2, at(W + g * .010)], unit_)
    root_ = next((t for t in T if t['f'] == 'thumb' and t['base'] and t['d'] >= palm_d - .025 * size), None) if new('web') else None
    bare_ = palm                                                                                                       # the palm without the web: its edge over a thumb that lies behind it
    if root_ is not None:                                                                                              # skin spans the root of the thumb: towards the wrist and towards the index finger the edge runs in a curve, not in a corner (67 degrees)
        two = pen.common(put(palm, root_['S']), polygon(disc(root_['K'][0], 5 * px))); web = pen.minus(WH.closed(two, 1.0 * px), two); thumb_ = np.concatenate(WH.rings(root_['S'], 1.)); palm = put(palm, *[polygon(K) for K in contours(web) if abs(cv2.contourArea(K.astype(np.float32))) > .03 * px * px and near(K, thumb_).min() < 1.5])      # and only where it touches the thumb: filling the gap leaves splinters at the end of the circle, one stood out under the wrist like a thorn
    if root_ is not None: root_['S'] = put(root_['S'], polygon(disc(root_['K'][0], root_['w'][0])))                         # and the thumb begins round: with a flat end its light lay like a sticking plaster on the shadow of the palm
    whole = put(palm, *[t['S'] for t in T])
    # ---- what lies behind the palm, what before it
    curled = lambda t: (sum(t['q'][1:]) / 3 - J[t['f']][0]) @ n > .012 * size
    behind = [t for t in T if t['d'] < palm_d - .010 * size]
    front_ = [t for t in T if not any(t is u for u in behind)]; key = lambda t: (round(t['d'] / .006), FOUR.index(t['f']) if t['f'] in FOUR else 9)
    behind.sort(key=key); front_.sort(key=key)
    L_ = np.array([.55 if b.mirror else -.55, -.84]); thin = INN * (1.0 if px > 7 else .8)

    before = ()

    def shade(S, e, colour=sh, rest=()):
        """What the light does not reach: the shape without the same shape moved towards the light. rest: what the shape grows out of; there it has no edge."""
        c.save(); c.clipPath(S, skia.ClipOp.kIntersect, True); c.clipPath(moved(put(S, *rest), *(L_ * e)), skia.ClipOp.kDifference, True); c.drawPath(S, paint(colour)); c.restore()

    def leaves(t):
        """Where the edge of this finger, on the side away from the light, comes out of the palm: point on its axis, direction, direction to that edge, half breadth. It may be behind the first joint (thumb and little finger)."""
        for i in range(len(t['K']) - 1):
            v = t['K'][i + 1] - t['K'][i]; d = unit(v); m = np.array([-d[1], d[0]]); m = m if m @ -L_ > 0 else -m
            for u in np.linspace(0, 1, 16):
                w = float(t['w'][i] * (1 - u) + t['w'][i + 1] * u); p = t['K'][i] + v * u
                if not palm.contains(*map(float, p + m * w * .9)): return p, d, m, w
        return None

    def outer(t):
        """Does this finger lie at the edge of the hand on the side away from the light? Asked of the outline: of a hand seen from the side all four roots lie one over the other."""
        z = leaves(t); return t['f'] != 'thumb' and z is not None and not whole.contains(*map(float, z[0] + z[1] * px * .4 + z[2] * (z[3] + px * .45)))

    def runs_out(t):
        """A finger grows out of the palm: its shadow begins there in a point at the edge and is broad only after two finger breadths. It began in a square block."""
        z = leaves(t)
        if z is None: return None
        p, d, m, w = z; E_ = lambda u, v: p + d * u + m * v; deep = px * (.34 if tp and glove else .62) * max(.25, abs(float(m @ L_))); far_ = px * 40
        if outer(t):                                                                                                   # the shadow of the palm runs on along it and gets narrower
            broad = px * (.55 if tp and glove else 1.0 if see < .25 else 1.3) * max(.25, abs(float(m @ L_))); return polygon(np.array([E_(-px * 1.5, w - broad), E_(0, w - broad), E_(px * .8, w - broad * .8 - deep * .2), E_(px * 2., w - broad * .3 - deep * .7), E_(px * 3., w - deep), E_(far_, w - deep), E_(far_, far_), E_(-px * 1.5, far_)]))
        return polygon(np.array([E_(0, w * 1.02 + far_), E_(0, w * 1.02), E_(px * .7, w - deep * .28), E_(px * 1.5, w - deep * .72), E_(px * 2.3, w - deep * 1.05), E_(px * 2.3, -far_), E_(far_, -far_), E_(far_, far_)]))

    def piece(t, below=None):
        out_ = runs_out(t) if t['base'] and new('ptail') else None
        if below is not None:                                                                                          # its shadow on what lies under it
            c.save(); c.clipPath(below, skia.ClipOp.kIntersect, True); t['base'] and c.clipPath(palm, skia.ClipOp.kDifference, True); out_ is not None and c.clipPath(moved(out_, *(-L_ * px * .50)), skia.ClipOp.kIntersect, True); c.drawPath(moved(t['S'], *(-L_ * px * .50)), paint(sh)); c.restore()
        c.drawPath(t['S'], paint(lit)); c.save()
        if out_ is not None: c.clipPath(out_, skia.ClipOp.kIntersect, True)
        if out_ is not None and outer(t): c.clipPath(t['S'], skia.ClipOp.kIntersect, True); c.drawPath(out_, paint(sh))
        else: shade(t['S'], px * (.34 if tp and glove else .62), rest=[palm] if t['base'] else ())
        c.restore()
        thin_ = CON * .92 if t['f'] in before else thin
        for K in contours(t['S'])[:1]:                                                                                 # no line across the root: skin runs on into the palm
            for k, whole_ in runs(K, (near(K, [t['P'][0], t['P'][-1], t['K'][0]]) > px * (1.15 if t['last'] else .5)) & (near(K, t['K'][:1]) > (t['w'][0] * 1.2 if t is root_ else 0)) if t['base'] else np.ones(len(K), bool)): con(c, [(*p, 0) for p in k], ln, thin_, .06, .06, .5, closed=whole_, weight=.1)
        if nails and not glove and t['last']: nail(t)

    def nail(t):
        q = t['q']; d = unit(q[3] - q[2]); lat = a if t['f'] != 'thumb' else unit(np.cross(d, n)); back = np.cross(d, lat); back = unit(back) * (1 if back @ (-n) >= 0 or t['f'] == 'thumb' else -1)
        if t['f'] != 'thumb':                                                                                          # the back of a bent finger turns with it
            d0 = unit(q[1] - q[0]); b0 = unit(-n - d0 * (-n @ d0)); x = np.cross(d0, b0); back = unit(np.cross(x, d))
        else: back = unit(-n * .45 + a * .8 - d * ((-n * .45 + a * .8) @ d))
        v = float(back @ eye)
        if v < .30: return
        w = t['w'][-1]; X = t['K'][-1]; e = at(q[3]) - at(q[2]); l = np.hypot(*e); e = unit(e) if l > .3 * px else None
        if e is None: return
        s = np.array([-e[1], e[0]]); off = (at(q[3] + back * r) - at(q[3])) * .45; f = min(1, l / px); y = lambda u, o: (*(X + off * .5 + e * w * u * f + s * w * o * (.4 + .6 * v)), 0)
        K = [y(.92, .50), y(.35, .60), y(-.35, .56), y(-.72, .28), y(-.80, 0.), y(-.72, -.28), y(-.35, -.56), y(.35, -.60), y(.92, -.50)]
        c.save(); c.clipPath(t['S'], skia.ClipOp.kIntersect, True); inn(c, K, blend(ln, lit, .35), INN * .55, .2, .2); c.restore()

    za, zb = A[-1], B[-1]; ax = unit((za + zb) / 2 - (A[0] + B[0]) / 2)

    arm_ = np.concatenate([A[:-2:2], B[:-2:2], A[0] + np.linspace(0, 1, 30)[:, None] * (B[0] - A[0])]); wrist_ = A[-1] + np.linspace(.04, .96, 24)[:, None] * (B[-1] - A[-1])

    cut_ = a5[2] + np.linspace(-.1, 1.1, 40)[:, None] * (b5[2] - a5[2]) if one else None

    def outline(S, w):
        """The outline of this shape; not along the forearm and not across the wrist. Holes smaller than a fingertip are no gaps between fingers, they are dirt. Where it is led onto the lines of the arm it begins and ends at full width: in a figure from head to foot a lifted pen was a notch of one or two pixels at every wrist."""
        for i, K in enumerate(contours(S)):
            if i and (abs(cv2.contourArea(K.astype(np.float32))) < 3.2 * px * px or i > 3): continue
            for k, whole_ in runs(K, (near(K, cut_) > 2.2) if one else (near(K, arm_) > 2.2) & (near(K, wrist_) > (4.5 if S is palm or S is bare_ else 1.5))): con(c, [(*p, 0) for p in (WH.onto(k, A, B, 6 * unit_) if one and dark and not whole_ else k)], ln, w, *((0, 0) if one and dark and (new('join') or S is palm or S is bare_) else (.04, .04)), closed=whole_)

    c.save(); held = [] if not thing or see < 0 else [t for t in T if (t['f'] in front if front else curled(t) and (t['i'] or t['f'] == 'thumb'))]; is_ = lambda t, L: any(t is u for u in L)
    if thing: behind = [t for t in behind if not is_(t, held)]
    for i, t in enumerate(behind): piece(t, put(*[u['S'] for u in behind[:i]]) if i else None)
    if thing and see < 0: thing(c, J, None)
    if behind:                                                                                                         # what the hand hides lies in its shadow
        c.save(); c.clipPath(put(*[t['S'] for t in behind]), skia.ClipOp.kIntersect, True); c.drawPath(moved(palm, *(-L_ * px * .55)), paint(sh)); c.restore()
    c.drawPath(palm, paint(lit)); shade(palm, px * (.55 if tp and glove else 1.0 if see < .25 else 1.3), rest=[*([] if one and not dark else [stub]), *[t['S'] for t in T if t['base']]])
    one and dark and (WH.run_out(c, dark, A, B, palm, unit_, sh), WH.stitch(c, dark, A, B, 48 * unit_, sh))
    if behind:
        c.save(); c.clipPath(put(*[t['S'] for t in behind]), skia.ClipOp.kIntersect, True); [c.clipPath(polygon(disc(t['K'][0], px * (2.6 if t is root_ else 1.5))), skia.ClipOp.kDifference, True) for t in behind if t['base']]; outline(bare_, thin); c.restore()
    if see > .30 and fold < .95 and not thing:                                                                         # the inside of the hand: the ball of the thumb and one line under the fingers
        k = {f: J[f][0] for f in FOUR}; inn(c, [(*at(q), 0) for q in (J['thumb'][1] * .30 + k['index'] * .70 - g * r * .9, W + (k['middle'] - W) * .55 + a * r * .9, W + (k['ring'] - W) * .16 + a * r * .3)], ln, INN * .85, .1, .4)
        fold < .5 and inn(c, [(*at(q), 0) for q in (k['little'] - a * r * .5 - g * r * 1.1, k['ring'] - g * r * 1.0, k['middle'] - g * r * .2 + a * r * .3)], ln, INN * .75, .2, .4)
    if fold > .95 and see > -.25: front_.sort(key=lambda t: t['f'] == 'thumb')                                          # a closed hand from the inside: the thumb lies over the fingers
    over, rest = {}, [t for t in front_ if not is_(t, held)]

    def lay(L, floor):
        for t in L: low = [u for u, d in over.values() if t['d'] - d > .0085 * size]; piece(t, put(*(([] if t['base'] or not floor else [palm]) + low)) if low or floor and not t['base'] else None); over[t['f'], t['i']] = (t['S'], t['d'])
    lay(rest, True); outline(put(palm, *([] if one else [stub]), *[t['S'] for t in (rest + ([] if thing and see < 0 else behind) if thing else T)]), CON)
    if held: thing(c, J, put(*[t['S'] for t in held])); before = {t['f'] for t in held}; over = {}; lay(sorted(held, key=lambda t: (t['f'] == 'thumb', key(t))), False)
    c.restore()
    return whole


@WH.at_arm
def fan_hold(c, b, P, side, limb, dark=(), size=1.2, turn=32., lean=-8., wide=122., radius=165., tip=.12, kind='woman', glove=None, **k):
    """The open fan: its rivet lies in the palm, index and middle finger behind the blades, the thumb in front along them, ring and little finger closed round the rivet end."""
    from fan import open_fan
    h = b.d['hands'][side + ' hand']; a, n, g = (np.array(h[q], float) for q in ('thumb_side', 'palm', 'fingers')); W = np.asarray(b.J3[side + ' wrist'], float)
    t = math.radians(turn); s = 1 if (b.at(W + a * .1) - b.at(W))[0] > 0 else -1; U = unit(np.array([0, tip, 1.])); V = np.array([math.cos(t) * s, -math.sin(t), 0.]); V = unit(V - (V @ U) * U); th = math.radians(lean + wide * .10)

    rivet = lambda J: J['index'][0] * .42 + J['ring'][0] * .58 + g * .002 * size + n * .026 * size

    def fan(c, J, S): q = rivet(J); open_fan(c, b, P, q, U, V, radius * b.u / b.metre(q), lean, wide, front=S)
    return inked(c, b, P, side, limb, dark, kind, glove, size, thing=fan, open=dict(index=.92, middle=.55), thumb=lambda J: rivet(J) + (U * math.cos(th) + V * math.sin(th)) * .036 * size + n * .012, front=('thumb', 'middle', 'ring', 'little'))


@WH.at_arm
def baton(c, b, P, side, limb, dark=(), size=1.2, swing=0., reach=.215, kind='woman', glove=None, m='ivory', **k):
    """The closed fan in the fist: a flat stick in space, out at the side of the thumb. swing: degrees out of its rest."""
    h = b.d['hands'][side + ' hand']; a, n, g = (np.array(h[q], float) for q in ('thumb_side', 'palm', 'fingers')); w = math.radians(swing + 9); d = a * math.cos(w) + g * math.sin(w); e = g * math.cos(w) - a * math.sin(w); lit, sh, _, ln = HA.tones(P, m); red = HA.tones(P, 'ribbon')[0]

    def stick(c, J, S):
        o = (J['index'][0] + J['middle'][0] + J['ring'][0] + J['little'][0]) / 4 + (n * .021 + g * .012) * size; X = lambda t, x: b.at(o + d * t + e * x); half = ((-.060, .0060), (-.052, .0085), (.02, .0092), (reach - .012, .0150), (reach, .0125))
        K = [(*X(t, -x), i == len(half) - 1) for i, (t, x) in enumerate(half)] + [(*X(t, x), i == 0) for i, (t, x) in enumerate(half[::-1])]; fill(c, K, lit)
        with inside(c, K):
            area(c, [(*X(t, x * .25), 1) for t, x in half] + [(*X(t, x * 1.4), 1) for t, x in half[::-1]], sh); area(c, [(*X(t, x), 1) for t, x in ((reach * .72, -.03), (reach * .80, -.03), (reach * .80, .03), (reach * .72, .03))], red)
            S is not None and c.drawPath(moved(S, 5, 7), paint(sh))
        for x in (-.0042, .0036): inn(c, [(*X(-.03, x * .5), 0), (*X(reach * .97, x), 0)], ln, INN * .7, .1, .1)
        con(c, K, ln, CON * .95, .02, .02, closed=True)
    return inked(c, b, P, side, limb, dark, kind, glove, size, thing=stick)
