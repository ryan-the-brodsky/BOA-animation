"""handmap.py: every hand of a drawing as a small map, whoever drew it. The palette is the label (as in kit/labels.py): a map says for every point 0 nothing, 255 skin, 200 skin in shade, 120 a drawn line, 90 a nail, 60 paint that is lighter than the lit skin, 30 what lies beside it.
Whose skin it is, is known too: every person has a palette of their own, so two hands that touch come apart. handform.py measures these maps.

    maps(T, t, scale)     -> [dict(person, side, how, pose, seen, left, map, wrist, joints, box, long, blur, layer, flip, unit, t)] of picture t of a shot. box: in the finished picture (1920 wide); long: the longer side of the hand there, in points of a picture 1080 high; seen: back or palm, if the drawing says it; left: of a hand of the sheets, does one see its thumb on the left when the fingers point up?
                             unit: a point (x, y) of the drawing lies on this map at x * unit[0] + unit[2], y * unit[1] + unit[3]
    of(draw, scale, box, **state) -> the same for one drawing alone

How a hand is found: the functions that draw hands (hands.Hand, handwork.draw, grasp.draw, inked.inked, grown.grown) say where they draw; nothing is searched for. A drawing that is made line by line says itself what its hands are: a list HANDS in its file, filled anew by every draw():
dict(name='left hand', kind='holds a thin thing', seen='back', poly=[(x, y) ...], wrist=(x, y), joints={'index': [knuckle, middle joint, last joint, tip], ...}, m=canvas.getTotalMatrix())"""
import contextlib, math, os, re, sys
import cv2, numpy as np, skia
import where, labels as LB, handside as HS
SEEN, OWN, DEEP, ROWS, WR = [], [], [0], [], []
TONE = dict(skin=(150, 30), skin2=(30, 150), skin3=(30, 150), skin_=(0, 0), nail=(150, 150), other=(90, 0), thing=(0, 90))                      # red and green say what, blue says whose
STEP = 18
EDGEWISE = *HS.FREE, 'fist_side', 'rod_heel', 'back_heel'         # hands of the sheets that show neither back nor palm


def code(tone, who): r, g = TONE[tone]; return '#%02x%02x%02x' % (r, g, min(12, who) * STEP + 8)


class Coded(dict):
    """Stands in for parts.Pal"""
    def __init__(s, base, light='day', keep_eyes=.3):
        s.light, s.hard = light, 0; key = tuple(sorted((k, str(v)) for k, v in base.items() if k in ('skin', 'hair', 'coat', 'gown', 'eye')));
        if 'skin' in base and key not in OWN: OWN.append(key)
        s.who = OWN.index(key) if key in OWN else 12
        for k in base:
            for e in ('', '2', '3', '_'): s[k + e] = s.of(k + e)
    def of(s, k):
        bare = re.sub(r'[0-9_+]+$', '', k); e = k[len(bare):]
        if LB.kind(k) == 'skin' and bare not in ('ear',): return code({'': 'skin', '+': 'skin', '2': 'skin2', '3': 'skin3', '_': 'skin_'}.get(e, 'skin'), s.who)
        return code('nail', s.who) if bare == 'nail' else code('other' if LB.kind(k) in ('cloth', 'neckwear', 'collar', 'hair', 'face', 'eye') else 'thing', s.who)
    def __missing__(s, k): s[k] = s.of(k); return s[k]


@contextlib.contextmanager
def coded():
    import parts; P, B = parts.Pal, parts.blend; mods = list(sys.modules.values()); hit = []
    isc = lambda v: isinstance(v, str) and len(v) == 7
    def blend(a, b, t): return b if t >= .5 and isc(b) else a
    for m in mods:
        for n, o, w in (('Pal', P, Coded), ('blend', B, blend)):
            if getattr(m, n, None) is o: setattr(m, n, w); hit.append((m, n, o))
    try: yield
    finally:
        for m, n, o in hit: setattr(m, n, o)
        for m in list(sys.modules.values()):                                                             # loaded meanwhile
            if getattr(m, 'Pal', None) is Coded: m.Pal = P
            if getattr(m, 'blend', None) is blend: m.blend = B


def read(a):
    """colours -> (what, whose). a: BGRA, premultiplied"""
    A = a[..., 3].astype(np.int32); rgb = a[..., 2::-1].astype(np.int32); on = A > 127; q = rgb[on] * 255 // np.maximum(1, A[on])[:, None]; what, whose = np.zeros(A.shape, np.uint8), np.full(A.shape, 255, np.uint8)
    names = list(TONE); C = np.array([TONE[n] for n in names]); d = np.abs(q[:, None, :2] - C[None]).sum(2); i = d.argmin(1); far = d.min(1); val = np.array([dict(skin=255, skin2=200, skin3=200, skin_=120, nail=90, other=1, thing=30)[n] for n in names], np.uint8)[i]
    val[far > 70] = 1; val[(q.min(1) > 150)] = 60; w = np.round((q[:, 2] - 8) / STEP).clip(0, 12).astype(np.uint8); what[on] = val; whose[on] = w; return what, whose


def _told(f):
    """A drawing that is made line by line says itself what its hands are: a list HANDS in its file, filled anew by every draw(): dict(name, kind, seen, poly, wrist, joints, m), points in the units of the drawing, m the matrix of the canvas"""
    mod = sys.modules.get(getattr(f, '__module__', None) or '')
    for d in getattr(mod, 'HANDS', None) or ():
        at = lambda p: (lambda q: (q.x(), q.y()))(d['m'].mapXY(float(p[0]), float(p[1]))); SEEN.append(dict(how='told', pose=d['kind'], side=d['name'], poly=[at(p) for p in d['poly']], wrist=at(d['wrist']) if d.get('wrist') else None, told=dict(kind=d['kind'], seen=d['seen'], name=d['name']), rows=[(n, [at(p) if p is not None else None for p in P]) for n, P in d['joints'].items()]))


def _note(c, how, pose, pts, wrist, side='?'):
    b, s_ = HS._who(); m = c.getTotalMatrix(); at = lambda p: (lambda q: (q.x(), q.y()))(m.mapXY(float(p[0]), float(p[1]))); SEEN.append(dict(how=how, pose=pose, side=s_ or side if side == '?' else side, person=getattr(b, 'who', None), poly=[at(p) for p in pts], wrist=at(wrist) if wrist is not None else None))


def _hull(Q, W):
    """The outline round these joints and the wrist, a finger's breadth away from all of them"""
    Q = np.vstack([np.asarray(Q, float)[:, :2], np.asarray(W, float)[None, :2]]); s = max(np.ptp(Q[:, 0]), np.ptp(Q[:, 1])) * .12; a = np.linspace(0, 2 * math.pi, 12, endpoint=False); return list(cv2.convexHull((Q[:, None] + s * np.stack([np.cos(a), np.sin(a)], 1)[None]).reshape(-1, 2).astype(np.float32))[:, 0].astype(float))


def spies():
    """[(module, name, wrapped)]"""
    import hands as HA, handwork as HW, grasp as GR, inked as IN, grown as GN; out = []
    enter, leave, finger, thumb = HA.Hand.__enter__, HA.Hand.__exit__, HA.Hand.finger, HA.Hand.thumb
    def row(h, J, name):
        m = h.c.getTotalMatrix(); P = HA.pts(J); ROWS.append((name, [(lambda q: [q.x(), q.y()])(m.mapXY(float(x), float(y))) for x, y in P])); 
    def finger_(h, J, *a, **k):
        if SEEN is not None and not DEEP[0] and h.set and len(HA.pts(J)) == 4: row(h, J, 'finger')
        DEEP[0] += 1
        try: return finger(h, J, *a, **k)
        finally: DEEP[0] -= 1
    def thumb_(h, J, *a, **k):
        if SEEN is not None and not DEEP[0]: row(h, J, 'thumb')
        DEEP[0] += 1
        try: return thumb(h, J, *a, **k)
        finally: DEEP[0] -= 1
    body_ = HA.Hand.body
    def side_(h, R, *a, **k):
        if SEEN is not None and not DEEP[0]: m = h.c.getTotalMatrix(); P = HA.row(R); WR[:] = [np.mean([(lambda q: (q.x(), q.y()))(m.mapXY(float(p[0]), float(p[1]))) for p in (P[0], P[-1])], 0)]      # palm or back is a row from one side of the wrist to the other
        return body_(h, R, *a, **k)
    shape = HA.Hand.shape
    def shape_(h, draw):                                                                                 # it only asks what would be drawn: that is not drawn yet
        DEEP[0] += 1
        try: return shape(h, draw)
        finally: DEEP[0] -= 1
    HA.Hand.finger, HA.Hand.thumb, HA.Hand.body, HA.Hand.shape = finger_, thumb_, side_, shape_
    def __exit__(h, *a):
        if SEEN is not None and not DEEP[0]:
            b = h.all.computeTightBounds(); 
            if b.width() > 2: _note(h.c, 'hands.Hand', str(h.kind), [(b.left() - 4, b.top() - 4), (b.right() + 4, b.top() - 4), (b.right() + 4, b.bottom() + 4), (b.left() - 4, b.bottom() + 4)], None); SEEN[-1]['rows'] = list(ROWS); q = skia.Path(h.all); q.transform(h.c.getTotalMatrix()); SEEN[-1]['path'] = q; SEEN[-1]['wrist'] = tuple(WR[0]) if WR else None
        ROWS.clear(); WR.clear(); return leave(h, *a)
    def frame(f, how):
        def g(c, P, pose='offer' if how == 'handwork' else 'rod', at=(0, 0), size=1., turn=0., flip=False, limb=None, *a, **k):
            if not DEEP[0] and k.get('only') is None or not DEEP[0]:
                kind = k.get('kind', 'woman'); F = HW._frame(at, size * HW.KIND.get(kind, HW.KIND['woman'])[0], turn, flip); _note(c, how, pose, F([(-104, 14), (-104, -176), (0, -196), (84, -176), (84, 14)]), F([(0, 0)])[0]); D = (HW.POSES.get(HW.simple(pose, size)) or {}) if how == 'handwork' else {}; m = c.getTotalMatrix(); SEEN[-1].update(seen=None if re.sub('^s_', '', pose) in EDGEWISE else 'back' if (k if how == 'grasp' else D).get('back') else 'palm', left=bool(flip) == (m.getScaleX() * m.getScaleY() < m.getSkewX() * m.getSkewY())); SEEN[-1]['rows'] = [(n, [(lambda q: [q.x(), q.y()])(m.mapXY(*map(float, p))) for p in F(HW.J_(D[n]))]) for n in ('thumb', *HW.F4) if isinstance(D.get(n), str)]
            DEEP[0] += 1
            try: return f(c, P, pose, at, size, turn, flip, limb, *a, **k)
            finally: DEEP[0] -= 1
        return g
    def body(f, how, order):
        def g(*a, **k):
            c, b, side = (a[0], a[1], a[3])
            if not DEEP[0]:
                try:
                    J = [n for n in b.J3 if n.startswith(side + ' ') and any(x in n for x in ('index', 'middle', 'ring', 'little', 'thumb'))]; Q = np.array([b.at(b.J3[n]) for n in J], float); W = b.at(b.J3[side + ' wrist']) if side + ' wrist' in b.J3 else Q.mean(0); _note(c, how, 'posed', _hull(Q, W), W, side); m = c.getTotalMatrix(); mine = SEEN[-1]; IN.JOINTS.clear()
                except Exception as e: _note(c, how, f'? {type(e).__name__}', [(0, 0)], None, side); m, mine = c.getTotalMatrix(), SEEN[-1]
            DEEP[0] += 1
            try: return f(*a, **k)
            finally:
                DEEP[0] -= 1      # the hand has found its own fingertips while it was drawn (inked.JOINTS)
                if not DEEP[0] and IN.JOINTS: at_ = lambda p: (lambda q: [q.x(), q.y()])(m.mapXY(*map(float, p[:2]))); mine['rows'] = [(n, [at_(p) for p in J]) for n, J in IN.JOINTS.items()]; mine['poly'] = _hull([p for _, J in mine['rows'] for p in J], mine['wrist'])
        return g
    HA.Hand.__exit__ = __exit__
    return [(HW.draw, frame(HW.draw, 'handwork')), (GR.draw, frame(GR.draw, 'grasp')), (IN.inked, body(IN.inked, 'inked', 0)), (GN.grown, body(GN.grown, 'grown', 0))]


_SPY = []
def watch():
    global _SPY
    if not _SPY: _SPY = spies()
    for m in list(sys.modules.values()):
        if os.path.dirname(getattr(m, '__file__', None) or '') in where.FOLDERS and m.__name__ != 'handmap':
            for n, f in list(vars(m).items()):
                for old, new in _SPY:
                    if f is old: setattr(m, n, new)


def _shut(m):
    """A ring, or whatever else small lies in the middle of the skin, does not cut the finger off"""
    n, lb, st, _ = cv2.connectedComponentsWithStats((m == 0).astype(np.uint8), connectivity=4); a = (m > 0).sum()
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        if ar < .012 * a and x > 0 and y > 0 and x + w < m.shape[1] and y + h < m.shape[0]: m[lb == i] = 255
    return m


def only_there(a, notes):
    """-> (the part of the picture in which hands were drawn, the notes counted from its corner, that corner). The whole layer of a near portrait has some ten million points, and to read each of them cost a shot without any hand two minutes."""
    P = [np.array(d['poly'], float) for d in notes if len(d['poly']) >= 3]
    if not P: return None
    H, W = a.shape[:2]; Q = np.concatenate(P); e = 40 + .1 * max(np.ptp(Q[:, 0]), np.ptp(Q[:, 1])); x0, y0 = max(0, int(Q[:, 0].min() - e)), max(0, int(Q[:, 1].min() - e)); x1, y1 = min(W, int(Q[:, 0].max() + e) + 1), min(H, int(Q[:, 1].max() + e) + 1)
    if x1 - x0 < 2 or y1 - y0 < 2: return None
    m = lambda p: None if p is None else (p[0] - x0, p[1] - y0); N = []
    for d in notes:
        d = dict(d, poly=[m(p) for p in d['poly']], wrist=m(d.get('wrist')))
        if d.get('rows') is not None: d['rows'] = [(n, [m(p) for p in R]) for n, R in d['rows']]
        if d.get('path') is not None: q = skia.Path(d['path']); q.offset(-x0, -y0); d['path'] = q
        N.append(d)
    return a[y0:y1, x0:x1], N, (x0, y0)


def cut_out(what, whose, notes):
    """The hands of one picture of codes. Pieces that are drawn by several calls (behind and before a thing) and lie on one another are one hand. What lies beside it and is neither cloth nor its own skin gets the number 30: it may be what the hand holds."""
    out = []; H, W = what.shape; G = []
    for d in notes:
        P = np.array(d['poly'], np.float32)
        if len(P) < 3: continue
        x0, y0 = P.min(0); x1, y1 = P.max(0)
        if x1 < 0 or y1 < 0 or x0 > W or y0 > H: continue
        z = np.zeros((H, W), np.uint8); cv2.fillPoly(z, [np.round(P).astype(np.int32)], 1)
        if d.get('path') is not None:                                                                    # the outline of the hand itself, with room for its line: its neighbour stays out
            e = skia.Surface(W, H); e.getCanvas().clear(0); e.getCanvas().drawPath(d['path'], skia.Paint(Color=skia.ColorWHITE)); r_ = max(3, int(.012 * max(x1 - x0, y1 - y0))); z = cv2.dilate((e.makeImageSnapshot().toarray()[..., 3] > 0).astype(np.uint8), np.ones((2 * r_ + 1,) * 2, np.uint8))
        full = sum(n == 'finger' for n, _ in d.get('rows', ()))
        own = whose[(z > 0) & (what >= 60)]
        if len(own) < 30: continue
        w = int(np.bincount(own).argmax())
        for g in G:
            if g['who'] == w and g['full'] + full < 5 and (g['z'] & z).sum() > .12 * min(g['z'].sum(), z.sum()): g['z'] |= z; g['d'].append(d); g['full'] += full; break      # two parts of one hand; two whole hands stay two
        else: G.append(dict(who=w, z=z, d=[d], full=full))
    for g in G:
        m = np.where((g['z'] > 0) & ((whose == g['who']) & (what >= 60) | (what == 60) | (what == 90)), what, 0).astype(np.uint8); m = _shut(m); n, lb, st, _ = cv2.connectedComponentsWithStats((m > 0).astype(np.uint8), connectivity=8)
        if n < 2: continue
        big = st[1:, 4].max(); m[~np.isin(lb, [i for i in range(1, n) if st[i][4] > .02 * big])] = 0; ys, xs = np.nonzero(m); e = int(.06 * max(np.ptp(ys), np.ptp(xs))) + 2; y0, y1, x0, x1 = max(0, ys.min() - e), min(H, ys.max() + 1 + e), max(0, xs.min() - e), min(W, xs.max() + 1 + e)
        c, q, r = m[y0:y1, x0:x1].copy(), what[y0:y1, x0:x1], whose[y0:y1, x0:x1]; c[(c == 0) & ((q == 30) | (q >= 90) & (r != g['who']))] = 30; at = lambda p: [round(float(p[0]) - x0, 1), round(float(p[1]) - y0, 1)]
        w = next((d['wrist'] for d in g['d'] if d.get('wrist') is not None), None); J = {}; k = 0
        for d in g['d']:
            for name, P in d.get('rows', ()):
                if name == 'finger' and any(n.startswith('finger') and all(p is not None and o is not None and math.dist(at(p), o) < .05 * max(c.shape) for p, o in zip(P[:2], O[:2])) for n, O in J.items()): continue      # drawn a second time, in another colour
                if name in ('finger', 'thumb') and name in J or name == 'finger': k += 1; name = f'finger {k}' if name == 'finger' else f'{name} {k}'
                J.setdefault(name, [at(p) if p is not None else None for p in P])
        d = next((d for d in g['d'] if d.get('told')), g['d'][0]); out.append(dict(who=g['who'], told=d.get('told'), how=d['how'], pose=d['pose'], side=d['side'], person=d.get('person'), seen=(d.get('told') or d).get('seen'), left=d.get('left'), map=c, at=(int(x0), int(y0)), wrist=None if w is None else at(w), joints=J))
    return out


def of(draw, scale=1., box=(-960, -540, 960, 540), light='room', **state):
    import cut as M; f = draw if callable(draw) else M._drawer(draw, '34'); watch(); SEEN.clear(); w, h = int((box[2] - box[0]) * scale), int((box[3] - box[1]) * scale); s = M.surface(w, h); c = s.getCanvas(); c.clear(0); c.scale(scale, scale); c.translate(-box[0], -box[1])
    with coded(): M.paint_figure(c, f, light, state)
    _told(f); q = only_there(s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType), SEEN)
    return [dict(d, at=(d['at'][0] + q[2][0], d['at'][1] + q[2][1])) for d in cut_out(*read(q[0]), q[1])] if q else []


def maps(T, t, scale=1.):
    """All hands of picture t of a table (cut.table(id)). Every figure is drawn for itself, without blur and rim."""
    import cut as M; watch(); cam = M.Camera(T, scale); z, x, y, r = cam.cam(t); out = []
    for L in T.layers:
        if L['kind'] != 'figure' or not (L['start'] <= t < L['end']): continue
        Q = dict(L, blur=0, rim=None); Q.pop('region', None); keep = T.light.get('rim'), getattr(T, 'air', {}); T.light['rim'] = None; T.air = {}; SEEN.clear()
        try:
            with coded(): key, (im, src) = cam.figure(Q, t)
            _told(L['who'] if callable(L['who']) else M._drawer(L['who'], L.get('view', '34')))
        finally: T.light['rim'], T.air = keep
        if not SEEN: continue
        there = only_there(im.toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType), SEEN)
        if there is None: continue
        a, notes, (ox, oy) = there; R = cam.region(Q); size = L.get('size', 1.0); at = tuple(p + q for p, q in zip(M._v(L.get('move', (0, 0)), t), R))
        if callable(L['scale']): size = cam.grown(Q, t)[1]; at = tuple(m + a_ + (o - a_) * size for m, a_, o in zip(M._v(L.get('move', (0, 0)), t), L['at'], R))
        m = cam.matrix(z, x, y, r, L['depth'], src, at, size); k = math.hypot(m.getScaleX(), m.getSkewY()) / scale
        for d in cut_out(*read(a), notes):
            d['at'] = (d['at'][0] + ox, d['at'][1] + oy); big = cam.grown(Q, t)[0]; d.update(layer=L, t=t, flip=bool(Q['flip']), unit=((-big if Q['flip'] else big) * src, big * src, (Q['at'][0] - R[0]) * src - d['at'][0], (Q['at'][1] - R[1]) * src - d['at'][1]))
            h, w = d['map'].shape; q = [m.mapXY(d['at'][0] + u, d['at'][1] + v) for u in (0, w) for v in (0, h)]; X, Y = [p.x() / scale for p in q], [p.y() / scale for p in q]; ys, xs = np.nonzero(d['map'])
            d.update(figure=str(L['who']) if not callable(L['who']) else getattr(L['who'], '__name__', '?'), box=[round(min(X)), round(min(Y)), round(max(X)), round(max(Y))], long=max(h, w) * k, blur=float(M._v(L['blur'], t) or 0)); out.append(d)
    return out

