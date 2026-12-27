"""grown.py: a hand drawn from the joints of the posed body, for whole figures: no stock drawing that is turned, but this palm, these fingers, seen from here. (The blind critics named hands and wrists in every round: "tube", "flattened palm", "splayed".)

grown(c, b, P, side, limb, dark, size, kind, glove)     limb, dark: what bare_arm or wrist_limb returned. The scene needs fingers=True.
WHEN: wherever a whole arm is posed on the stage. Blind, five looks each: a lady's open palm waist-up 5 to 0 for this hand against the drawn one of hands.py, nothing else changed. What loses is a gesture that does not do its job: a man's hand lying flat over the lever 1 to 4 against a (drawn) fist that grips it; one hand laid across the other at the belly 0 to 5, twice, against two hands hanging folded (all ten answers named the hands).

Wrist and palm are one piece: the bones with their flesh, and the hollows between palm and forearm filled as skin fills them. Then the fingers, each in its place before or behind. One closed outline round everything, thin lines between the fingers."""
from body import *
from parts import new                                                                                                 # 'hands': the straight fingers

JOINTS = {}                                              # {finger: [knuckle, two joints, tip]} of the hand that was drawn last, here or by inked.py, on the canvas: film/handmap.py asks for it
FINGERS = dict(index=1.0, middle=1.03, ring=.97, little=.84)
PROP = dict(thumb=(.84, 1.06), index=(.80, 1.20), middle=(.80, 1.22), ring=(.80, 1.21), little=(.80, 1.14))                       # palm shorter, fingers longer: (distance of the knuckle from the wrist, length of the bones)
HALF = dict(woman=.0080, small=.0084, man=.0094, big=.0112)                                                             # half the thickness of a finger at its root, metres


def has(b, side): return f'{side} index 3' in b.J3


def dense(K, step=1.):
    K = np.asarray([p[:2] for p in K], float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; t = np.linspace(0, s[-1], max(3, int(s[-1] / step))); return np.stack([np.interp(t, s, K[:, i]) for i in (0, 1)], 1)


def soft(K, sigma):
    """A closed row of points, smoothed like a line of the hand."""
    r = max(1, int(3 * sigma)); g = np.exp(-.5 * (np.arange(-r, r + 1) / max(sigma, .3)) ** 2); g /= g.sum(); n = len(K)
    if n < 4 * r: return K
    Q = np.concatenate([K[-r:], K, K[:r]]); return np.stack([np.convolve(Q[:, i], g, 'valid') for i in (0, 1)], 1)


def grown(c, b, P, side, limb, dark=(), size=1.14, kind='woman', glove=None, nails=False, close=1., open=0., thumb=None, over=None, front=('thumb',)):
    """open: 0..1 or a number for each finger. thumb: a direction in the room along which it lies. over(shape): draws what the hand holds, after the hand and before the fingers named in front."""
    lit, sh, dk, ln = HA.tones(P, glove or 'skin'); W = b.J3[side + ' wrist']; h3 = b.d['hands'][side + ' hand']; a, n, g = (np.array(h3[k], float) for k in ('thumb_side', 'palm', 'fingers')); G = lambda q: W + (np.asarray(q) - W) * size; r = HALF[kind] * (1.12 if glove else 1); wide = r / .0080
    J = {f: [b.J3[f'{side} {f} {i}'] for i in (1, 2, 3)] for f in ('thumb', *FINGERS)}; J = {f: [G(q) for q in k + [k[2] + (k[2] - k[1]) * (.98 if f == 'thumb' else .94)]] for f, k in J.items()}
    if new('hands'):                                                                                                   # drawn hands (measured on four real ones): palm : middle finger = 1 : 1.0 to 1.35, a body's is 1 : .8
        for f in J:
            q = J[f]; k_, l_ = PROP[f]; o = [W + (q[0] - W) * k_]
            for i in (1, 2, 3): o.append(o[-1] + (q[i] - q[i - 1]) * l_)
            J[f] = o
    for f, more in (('index', .16), ('middle', .02), ('ring', -.08), ('little', -.16)) if open else ():                       # open 0..1: the fingers unbend towards the plane of the palm, the index finger most, the little finger least
        o = open.get(f, 0.) if isinstance(open, dict) else min(1., open + more); q = [J[f][0]]
        for i in (1, 2, 3): d = J[f][i] - J[f][i - 1]; l = np.linalg.norm(d); v = d / l * (1 - o) + g * o; q.append(q[-1] + v / np.linalg.norm(v) * l)
        J[f] = q
    if thumb is not None:
        q = [J['thumb'][0]]
        for i, o in ((1, .35), (2, .9), (3, 1.)): d = J['thumb'][i] - J['thumb'][i - 1]; l = np.linalg.norm(d); q.append(q[-1] + unit(d / l * (1 - o) + unit(thumb) * o) * l)
        J['thumb'] = q
    for f, v, q in (('index', .55, 0), ('middle', 1., 0), ('ring', 1., .0022), ('little', .5, .0012)):                   # a hand at ease: middle and ring finger lie together, index and little finger a little apart
        J[f] = [J[f][0]] + [p - a * ((p - J[f][0]) @ a) * v * close + a * q * size for p in J[f][1:]]
    m0 = b.metre(W); m = m0 * size; at = b.at; see = n @ unit(b.c['at'] - W); JOINTS.clear(); JOINTS.update({f: [at(q) for q in k] for f, k in J.items()}); K = {f: np.array([at(q) for q in ([k[0] + (k[1] - k[0]) * (.14 if new('hands') else .36) * min(1., max(0., see * 1.6))] if f != 'thumb' else k[:1]) + k[1:]]) for f, k in J.items()}; far = {f: float(np.mean([b.far(q) for q in k[:3]])) for f, k in J.items()}; t_ = lambda v: size * wide * v
    k1 = {f: J[f][0] for f in FINGERS}; lit1 = G(W + (b.J3[f'{side} little 1'] - W) * (.40 if new('hands') else .50)) - a * t_(.010); th = J['thumb'][0] * .45 + J['thumb'][1] * .55
    web = (.20 if new('hands') else .46) * min(1., max(0., see * 1.6))                                                                              # seen from the palm, the fingers begin at the webs, almost halfway up their first bone; from the back, at the knuckles
    Q = [W + g * t_(.012) + a * i * t_(.0175) + n * j * t_(.009) for i in (-1, 1) for j in (-1, 1)] + [q + n * j * t_(.0085) for q in k1.values() for j in (-1, 1)] + [k1['index'] + a * t_(.0085), k1['little'] - a * t_(.0085), lit1 + n * t_(.009), lit1 - n * t_(.007), th + n * t_(.012), th - n * t_(.006), th + a * t_(.006)]; Q += [J[f][0] + (J[f][1] - J[f][0]) * web * (.86 if f == 'little' else 1.) + a * i * t_(.0078) + n * j * t_(.0070) for f in FINGERS for i in (-1, 1) for j in (-1, 1)] if web else []; H = cv2.convexHull(np.array([at(q) for q in Q], np.float32))[:, 0].astype(float)
    # the end of the forearm belongs to it
    A, B = (dense(x) for x in limb); l = .075 * m0; A, B = (x[np.r_[np.cumsum(np.hypot(*np.diff(x[::-1], axis=0).T))[::-1], 0] <= l] for x in (A, B)); stub = np.concatenate([A, B[::-1]])
    # fingers as they lie in the picture
    F = {}; back = b.at(W - n * .02) - b.at(W)
    for f, k in K.items():
        w = [v * 2 * r * m * FINGERS.get(f, 1.) for v in (((1.15, 1.18, 1.06, .62) if f == 'thumb' else (1.0, .98, .84, .50 if kind in ('woman', 'small') else .60)) if new('hands') else (1.15, 1.22, 1.08, .84) if f == 'thumb' else (1.0, .95, .86, .68))]; e = k[-1] - k[0]; k, w = HA.tidy(k, w); side_ = 1 if e[1] * back[0] - e[0] * back[1] > 0 else -1; R, tip = HA.straight(k, w, side_) if new('hands') else HA.contour(k, w, side_, False, .55); D, i_ = HA.trace(R, step=.5); F[f] = (D, i_[tip], k, w)
    # skin fills the hollow between ball and forearm
    X = np.concatenate([H, stub] + [v[0] for v in F.values()]); lo, hi = X.min(0), X.max(0); z = float(np.clip(520 / (hi - lo).max(), 1.5, 8)); rad = max(1, int(.026 * m0 * z)); pad = 2 * rad + 4; px = lambda K: np.int32(np.round((np.asarray(K) - lo) * z * 16 + pad * 16)); Z = lambda: np.zeros((int((hi - lo)[1] * z) + 2 * pad, int((hi - lo)[0] * z) + 2 * pad), np.uint8); disc = lambda q: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * q + 1, 2 * q + 1))
    M = Z(); [cv2.fillPoly(M, [px(q)], 255, cv2.LINE_8, 4) for q in (H, stub)]; M = cv2.morphologyEx(M, cv2.MORPH_CLOSE, disc(rad)); M = cv2.morphologyEx(M, cv2.MORPH_OPEN, disc(max(1, int(.006 * m * z))))
    def rows(M_, s): return [soft(k[:, 0].astype(float), s * m * z) / z - pad / z + lo for k in cv2.findContours(M_, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0] if len(k) > .05 * m * z]
    palm = max(rows(M, .0011 if new('hands') else .0022), key=len); U = M.copy(); [cv2.fillPoly(U, [px(v[0])], 255, cv2.LINE_8, 4) for v in F.values()]; U = cv2.morphologyEx(U, cv2.MORPH_CLOSE, disc(max(1, int(.0032 * m * z)))); edge = rows(U, .0005 if new('hands') else .0009); S = polygon(palm); whole = polygon(*edge, evenodd=True)
    L = np.array([.55 if b.mirror else -.55, -.84]); order = sorted(FINGERS, key=lambda f: -far[f]); mid = float(np.mean([b.far(q) for q in k1.values()] + [b.far(W)]))
    ia, ib = int(len(A) * .10), int(len(B) * .10); o = 4 * unit(A[0] - B[0]); past = polygon(np.array([A[0] + o - unit(A[-1] - A[0]) * 9, A[ia] + o, B[ib] - o, B[0] - o - unit(B[-1] - B[0]) * 9]))      # there the arm's own line is still good
    def palm_():
        c.save(); c.clipPath(past, skia.ClipOp.kDifference, True); c.drawPath(whole, paint(lit)); c.drawPath(S, paint(lit)); c.restore()
        with inside(c, S):
            [area(c, q, sh) if not isinstance(q, skia.Path) else c.drawPath(q, paint(sh)) for q in dark]; e = .0085 * m; c.save(); c.clipPath(moved(whole, *(L * e)), skia.ClipOp.kDifference, True); c.clipPath(polygon(np.concatenate([stub[:len(A)][:max(3, int(len(A) * .62))], B[::-1][-max(3, int(len(B) * .62)):]])), skia.ClipOp.kDifference, True); c.drawPath(S, paint(sh)); c.restore()        # cut out by the canvas, not by minus(): where that fails it gives the whole palm back, and one drawing flashes dark
        if see > .25 and not glove: inn(c, [(*at(q), 0) for q in (J['thumb'][1] * .42 + k1['index'] * .58 - g * .004, W + (k1['middle'] - W) * .52 + a * .006, W + (k1['middle'] - W) * .22 - a * .001)], ln, INN * .8, .1, .6)
    def knuckles():
        """On the back: from every gap between two fingers a short stroke towards the wrist, with a narrow shadow."""
        for u, v in (('index', 'middle'), ('middle', 'ring'), ('ring', 'little')):
            e = (k1[u] + k1[v]) / 2 - n * t_(.008); A_, B_ = at(e + g * t_(.004)), at(e - g * t_(.017)); e2 = at(e - g * t_(.011) + a * t_(.0035)); area(c, [(*A_, 1), (*e2, 0), (*B_, 1)], sh); inn(c, [(*A_, 0), (*((A_ + B_) / 2), 0), (*B_, 0)], ln, INN * .9, .02, .7)
    def finger(f, w_=INN * 1.05, on=False):
        D, i, k, w = F[f]; p = polygon(D); c.drawPath(p, paint(lit)); u, v = HA._even(D[:i + 1], 60), HA._even(D[i:][::-1], 60); q, o = (u, v) if np.dot((u - v).mean(0), L) < 0 else (v, u); y = np.interp(np.linspace(0, 1, 60), [0, .14, .40, .56, .80, .94, 1], [0, .10, 1.06, .90, 1.0, .62, 0])[:, None] * .40
        with inside(c, p): c.drawPath(polygon(np.concatenate([q + (q - o) * .2, (q + (o - q) * y)[::-1]])), paint(sh))
        t0, t1 = (.12, .16) if on else (.30, .46) if f == 'thumb' else (.34, .34); con(c, D[int(t0 * i):len(D) - int(t1 * (len(D) - i))], ln, w_, .12 if on else .20, .12 if on else .20, .3)
    if far['thumb'] > mid + .006: finger('thumb')
    if see > 0: palm_(); [finger(f) for f in order]
    else: [finger(f) for f in order]; palm_(); new('hands') and see < -.25 and knuckles()
    if far['thumb'] <= mid + .006: finger('thumb')
    for q in edge:                                                                                                       # one closed outline, open only where the forearm goes on
        near = lambda p: (float(np.hypot(*(q - p).T).min()), int(np.hypot(*(q - p).T).argmin())); (da, i), (db, j) = near(A[ia]), near(B[ib])
        if max(da, db) > .02 * m0: con(c, np.concatenate([q, q[:1]]), ln, CON * .8, .02, .02); continue
        N = len(q); ways = [np.take(q, range(i, i + (j - i) % N + 1), 0, mode='wrap'), np.take(q, range(j, j + (i - j) % N + 1), 0, mode='wrap')]; con(c, max(ways, key=lambda v: np.hypot(*(v - at(W)).T).max()), ln, CON, .01, .01, .7)
    if over is not None: over(polygon(*[F[f][0] for f in front])); [finger(f, CON * .85, True) for f in order if f in front]; 'thumb' in front and finger('thumb', CON * .85, True)
