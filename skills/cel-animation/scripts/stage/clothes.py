"""Dresses the posed bodies of the stage and takes every drawing apart into what a hand would draw: flat shapes, one edge of shadow, ink lines, the points of the face.

Cloth lies round the true body in 3D, so overlaps, foreshortening and the outline change in every drawing by themselves. Hair is a shell on the skull, a skirt hangs from the hips.
Nothing here is a picture. Shapes and lines go to the pen (assets/kit/figure.py), which draws them with the line and the colours of the film.

A look (cast/ann.json):   {"body": {"who": "woman"}, "skin": "e3b08a",
  "hair":   {"style": "short | bob | long | tail | bun | none", "colour": "5b3a29", "length": .20},
  "top":    {"colour": "c8553d", "sleeve": "long | short | none", "neck": "round | v | high", "loose": 1},
  "bottom": {"kind": "trousers | shorts | skirt", "colour": "3c4a63", "length": .5, "loose": 1},
  "shoes":  {"colour": "2f2a2c"}, "coat": {"colour": "...", "length": .5}}"""
import cv2, numpy as np
import body as B, holds, plain as R, stage as G

HAIR, SKIRT = 26, 27                                                  # two more parts for the renderer, behind the 26 of the body
CLASSES = ('head', 'neck', 'hand.L', 'hand.R', 'top', 'sleeve.L', 'sleeve.R', 'bottom', 'skirt', 'shoe.L', 'shoe.R', 'hair', 'legs')
NR = {n: i for i, n in enumerate(CLASSES)}
FINGERS = ('hand', 'thumb', 'index', 'middle', 'ring', 'little')
# where two parts of one garment lie over each other, a line is drawn if one is so many metres nearer
JUMP = dict(head=.011, neck=.02, hand=.0045, top=.022, sleeve=.022, bottom=.03, skirt=.03, shoe=.03, hair=.025, legs=.03)
GARMENT = np.array([0, 0, 1, 2, 3, 3, 3, 4, 5, 6, 7, 8, 4])              # between classes of one garment there is no border


def body_of(look):
    b = dict(look.get('body', {})); return b


def _along(c, a, z):
    d = z - a; return ((c - a) @ d) / max(float(d @ d), 1e-9)


_near = {}


def _smooth(v, T, free, times):
    """Cloth does not show every muscle: the skin under it is evened out."""
    k = id(T)
    if k not in _near:
        e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); _near.clear(); _near[k] = e, np.bincount(e[:, 0], minlength=len(v)).clip(1)[:, None]
    e, n = _near[k]
    for _ in range(times):
        s = np.stack([np.bincount(e[:, 0], v[e[:, 1], i], len(v)) for i in range(3)], 1) / n; v = np.where(free[:, None], s, v)
    return v


def _tube(rings, owner, cap=False):
    """Skin over rings of points."""
    n = len(rings[0]); V = np.concatenate(rings); T = []
    for r in range(len(rings) - 1):
        a = np.arange(n) + r * n; b = np.roll(a, -1); T += [np.stack([a, b, a + n], 1), np.stack([b, b + n, a + n], 1)]
    if cap: a = (len(rings) - 1) * n; T.append(np.stack([np.full(n - 2, a), a + np.arange(1, n - 1), a + np.arange(2, n)], 1))
    T = np.concatenate(T); return V, B.normals(V, T), T, np.full(len(T), owner)


def _turned(T): return T[:, ::-1]


def _out(V, T, O, middle):
    """The side that looks away from the middle is the outside."""
    N = B.normals(V, T); return (V, N, T, O) if ((V - middle) * N).sum() > 0 else (V, B.normals(V, _turned(T)), _turned(T), O)


_skulls = {}


def _skull(b, mid, ear):
    """How far the skin of the skull is from the middle of the head, in every direction; without the ears. So hair fits every head."""
    if id(b) not in _skulls:
        v = b.V - b.J['head']; v = v[np.linalg.norm(v - mid, axis=1) < .16]
        for x in (1, -1): v = v[~((np.linalg.norm(v - ear * [x, 1, 1], axis=1) < .042) & (np.abs(v[:, 0]) > abs(ear[0]) - .012))]
        q = v - mid; r = np.linalg.norm(q, axis=1); q = q / r[:, None]; a, e = np.meshgrid(np.arange(0, 360, 10.), np.arange(-50, 91, 10.)); ra, re = np.radians(a), np.radians(e); d = np.stack([np.sin(ra) * np.cos(re), -np.cos(ra) * np.cos(re), np.sin(re)], -1)
        c = d @ q.T; R = np.where(c > np.cos(np.radians(11)), r, 0).max(-1); R[R == 0] = np.median(r); _skulls[id(b)] = cv2.GaussianBlur(np.concatenate([R[:, -3:], R, R[:, :3]], 1), (3, 3), .7)[:, 3:-3]
    R = _skulls[id(b)]

    def far(a, e):
        x, y = np.degrees(a) % 360 / 10, np.clip((np.degrees(e) + 50) / 10, 0, R.shape[0] - 1.001); i, j = x.astype(int), y.astype(int); u, w = x - i, y - j; i2 = (i + 1) % 36; i = i % 36
        return (R[j, i] * (1 - u) + R[j, i2] * u) * (1 - w) + (R[j + 1, i] * (1 - u) + R[j + 1, i2] * u) * w
    return far


def _hair(p, look, v, part_v, drag):
    """A shell on the scalp, and what hangs from it. All in the frame of the head; what hangs is dragged by the movement."""
    h = look.get('hair', {}); style = h.get('style', 'short')
    if style == 'none': return []
    b = p.b; g, o = p.G['head'], p.P['head']; m = lambda n: b.V[b.marks[G.key(n)]] - b.J['head']
    loc = (v - o) @ g; top, line, back, nape, ear = m('crown'), m('hairline'), m('back of head'), m('nape'), m('left ear top'); thick = float(h.get('thick', 1.)) * .022
    low_ear, mid_ear = m('left ear lobe'), m('left ear'); mid = np.array([0, (line[1] + back[1]) / 2, ear[2] - .01]); wide = abs(ear[0]) * .985; out = []; brow = m('brow')[2]; f = line[2] - (line[2] - brow) * float(h.get('low', .16))
    # the edge of the hair, as heights at these angles from the front: forehead, temple, before the ear, over it, behind it, neck
    E = dict(short=[f, f + .002, f - .016, mid_ear[2] + .004, ear[2] + .002, ear[2] - .002, mid_ear[2], nape[2] + .024, nape[2] + .016],
             up=[f + .004, f, f - .022, ear[2] - .012, ear[2] + .004, ear[2], mid_ear[2] - .01, nape[2] + .03, nape[2] + .03],
             down=[f, f - .006, f - .03, mid_ear[2], low_ear[2], low_ear[2], low_ear[2], nape[2], nape[2]])[{'short': 'short', 'bun': 'up', 'tail': 'up'}.get(style, 'down')]
    n1, n2 = 72, 14; rings = []; A = np.arange(n1) * 2 * np.pi / n1; deg = np.degrees(np.minimum(A, 2 * np.pi - A)); edge = np.interp(deg, [0, 26, 48, 70, 84, 104, 122, 150, 180], E); skull = _skull(b, mid, mid_ear)
    lock = (np.arange(n1) * 5 % 9) / 9.; edge = edge + (np.where(deg < 60, .011, .006) * (lock - .5) if style == 'short' else .003 * (lock - .5)); part = np.radians(float(h.get('parting', 24)))      # locks: no edge like a cap
    e0 = np.full(n1, .1)
    for _ in range(4): R0 = skull(A, e0); e0 = np.arcsin(np.clip((edge - mid[2]) / R0, -.9, .95))
    for j in range(n2 + 1):
        e = e0 + (np.pi / 2 - e0) * (j / n2); full = thick * (.10 + .90 * min(1., j / 3.5)) * (1 + .25 * np.cos(A - part) * np.cos(e) * (style == 'short') * min(1., j / 4.)); R_ = skull(A, e) + full; rings.append(mid + np.stack([np.sin(A) * np.cos(e) * R_, -np.cos(A) * np.cos(e) * R_, np.sin(e) * R_], 1))
    V, N, T, O = _tube([o + q @ g.T for q in rings], HAIR); out.append(_out(V, T, O, o + g @ mid)); shell = np.array(rings); p.strands = []
    # strands lie on the shell, so they turn with the head: angle, from height, to height, how far they sweep
    for a0, j0, j1, bend in ((8, 0, 9, 7), (20, 0, 8, 6), (33, 1, 10, 5), (52, 0, 6, 4), (-14, 0, 8, -6), (-30, 0, 9, -5), (-50, 1, 7, -4), (96, 1, 7, 3), (128, 0, 6, 2), (-96, 1, 7, -3), (-128, 0, 6, -2), (160, 0, 7, 2), (-165, 1, 6, -2)):
        js = np.linspace(j0, j1, 9); ks = (a0 / 360. * n1 + bend * (js / n2) ** 1.3) % n1; lo, f1 = np.floor(js).astype(int), js % 1; k0, f2 = np.floor(ks).astype(int), ks % 1
        at = lambda i, k: shell[np.minimum(i, n2), k % n1]; pts = (at(lo, k0).T * (1 - f1) * (1 - f2) + at(lo + 1, k0).T * f1 * (1 - f2) + at(lo, k0 + 1).T * (1 - f1) * f2 + at(lo + 1, k0 + 1).T * f1 * f2).T; p.strands.append(o + pts * 1.004 @ g.T)
    down = np.array([0, 0, -1.]); sway = drag.get('hair', np.zeros(3))
    if style in ('bob', 'long'):
        L = float(h.get('length', .16 if style == 'bob' else .30)); side = np.arange(-1, 1.01, 1 / 12.) * np.radians(112); start = [np.array([np.sin(a + np.pi) * (wide + thick * .9), mid[1] - np.cos(a + np.pi) * (abs(back[1] - mid[1]) + thick * .9), ear[2] + .03]) for a in side]
        outer = []; inner = []
        for j in range(7):
            q = j / 6.; hang = np.array([o + g @ (s * (1 + .10 * np.sin(q * np.pi), 1 + .06 * np.sin(q * np.pi), 1)) + (down * (1 - .25) + g @ down * .25) * L * q + sway * q ** 1.6 for s in start]); outer.append(hang)
            c = hang.mean(0); inner.append(hang + (c - hang) * .16)
        rings = [np.concatenate([a, z[::-1]]) for a, z in zip(outer, inner)]; V, N, T, O = _tube(rings, HAIR, True); out.append((V, N, T, O)); out.append((V, -N, _turned(T), O))
    if style == 'bun': r = float(h.get('length', .045)); out.append(_ball(o + g @ np.array([0, back[1] + r * .35, back[2] + .055]), r, g))
    if style == 'tail':
        L = float(h.get('length', .28)); a = o + g @ np.array([0, back[1] + .012, back[2] + .04]); way = g @ B.unit(np.array([0, .55, -.35])); pts = [a]
        for j in range(8): w = B.unit(way * (1 - j / 7.) + down * (j / 7. + .25) + sway * 3 * (j / 7.)); pts.append(pts[-1] + w * L / 8)
        rings = []; rad = [.013, .026, .031, .031, .029, .025, .019, .012, .003]
        for q, r, d in zip(pts, rad, np.gradient(np.array(pts), axis=0)): d = B.unit(d); s = B.unit(np.cross(d, g @ [1, 0, 0.])); t = np.cross(d, s); a_ = np.arange(12) * np.pi / 6; rings.append(q + r * (np.cos(a_)[:, None] * s + np.sin(a_)[:, None] * t))
        V, N, T, O = _tube(rings, HAIR, True); out += [(V, N, T, O), (V, -N, _turned(T), O)]
    return out


def _ball(at, r, g, owner=HAIR):
    rings = [at + r * np.stack([np.sin(t) * np.cos(a), np.full(16, np.cos(t)), np.sin(t) * np.sin(a)], 1) @ g.T for t in np.linspace(.05, np.pi - .05, 9) for a in [np.arange(16) * np.pi / 8]]; V, N, T, O = _tube(rings, owner, True); s = 1 if ((V - at) * N).sum() > 0 else -1
    return V, N * s, T if s > 0 else _turned(T), O


def _skirt(p, look, drag):
    """Hangs from the waist round both legs: it follows the thighs, spreads with the knees and is dragged by the movement."""
    s = look.get('coat') or look.get('bottom', {}); L = float(s.get('length', .5)); loose = float(s.get('loose', 1.)); g = p.G['root']; hip = [p.P['upperleg02' + e] for e in ('.L', '.R')]; knee = [p.P['lowerleg01' + e] for e in ('.L', '.R')]
    foot = [p.P['foot' + e] for e in ('.L', '.R')]; down = np.array([0, 0, -1.]); mid = (hip[0] + hip[1]) / 2; side = B.unit(hip[0] - hip[1]); up = g @ np.array([0, 0, 1.]); front = B.unit(np.cross(side, up)); front = front if front @ (g @ [0, -1, 0]) > 0 else -front
    sway = drag.get('skirt', np.zeros(3)); rings = []; a = np.arange(40) * 2 * np.pi / 40; long = [np.linalg.norm(k - h) for h, k in zip(hip, knee)]
    def line(i, s):                                                    # down the thigh, then from the knee mostly straight down
        d = B.unit(knee[i] - hip[i]); return (hip[i] + d * s, d) if s <= long[i] else (knee[i] + (e := B.unit(down * .75 + B.unit(foot[i] - knee[i]) * .25)) * (s - long[i]), e)
    for j in range(11):
        q = j / 10.; t = max(0., q * 1.2 - .2); top = up * .125 * (1 - min(1, q / .2)); (A, da), (Z, dz) = line(0, L * t), line(1, L * t); d = B.unit(da + dz); n = np.cross(side, -d); n = B.unit(n if n @ front > 0 or n @ up > 0 else -n); n = B.unit(front * max(0, 1 - 3 * t) + n * min(1, 3 * t) + 1e-6); lying = np.sqrt(max(0., 1 - (d @ down) ** 2)); ring = []
        for w in a:
            x, y = np.cos(w), np.sin(w); m = (A * (x + 1) + Z * (1 - x)) / 2; w0 = (.105 + .05 * loose * t) if t > 0 else .105; o_ = side * x * (w0 if abs(x) > .01 else 0) * (.8 + .2 * min(1, q / .2)) * (1 + .5 * loose * t * (1 - lying)); fold = 1 + .05 * t * np.sin(7 * w) * (1 - .6 * lying)
            ring.append(m + top + o_ * fold + n * y * (.118 + .07 * loose * t * (1 - lying)) * fold + (down * lying * .30 * L * t * max(0., -y) if y < 0 else 0) + sway * t ** 1.5)
        rings.append(np.array(ring))
    V, N, T, O = _tube(rings, SKIRT); return [(V, N, T, O), (V, -N, _turned(T), O)]


def geometry(sc, looks, drags):
    """All triangles of the dressed people."""
    V, N, T, O, n = [], [], [], [], 0; sc.skins = {}
    for i, (name, p) in enumerate(sc.people.items()):
        look, drag = looks[name], drags.get(name, {}); m = p.mesh(); sc.skins[name] = m; v, nn, f, part = B.fine(p.b, m, 1); part = np.array(part).copy(); names = [q.split('.')[0] for q in B.PARTS]; end = [q[-2:] if '.' in q else '' for q in B.PARTS]
        c = v[f].mean(1); cls = np.zeros(len(f), int); off = np.zeros(len(f)); top, low = look.get('top', {}), look.get('bottom', {}); lo, ll = .010 * float(top.get('loose', 1)), .012 * float(low.get('loose', 1)); sleeve = top.get('sleeve', 'long'); kind = low.get('kind', 'trousers')
        for k, (q, e) in enumerate(zip(names, end)):
            x = part == k
            if not x.any(): continue
            if q == 'head': cls[x] = NR['head']
            elif q == 'neck': cls[x] = NR['neck']
            elif q == 'torso': cls[x], off[x] = NR['top'], lo
            elif q == 'hips': cls[x], off[x] = (NR['top'], lo) if top.get('over') else (NR['bottom'], ll * .6)
            elif q in ('upper arm', 'forearm'):
                a, z = ('upperarm02', 'lowerarm01') if q == 'upper arm' else ('lowerarm01', 'wrist'); t = _along(c[x], p.P[a + e], p.P[z + e]); cloth = np.ones(x.sum(), bool) if sleeve == 'long' else (t < .52 if q == 'upper arm' else np.zeros(x.sum(), bool)) if sleeve == 'short' else np.zeros(x.sum(), bool)
                cls[x] = np.where(cloth, NR['sleeve' + e], NR['hand' + e]); off[x] = np.where(cloth, lo * (1.25 if q == 'forearm' else 1.1), 0)
            elif q in FINGERS: cls[x] = NR['hand' + e]
            elif q in ('thigh', 'shin'):
                a, z = ('upperleg02', 'lowerleg01') if q == 'thigh' else ('lowerleg01', 'foot'); t = _along(c[x], p.P[a + e], p.P[z + e]); cloth = np.ones(x.sum(), bool) if kind == 'trousers' else (t < .75) & (q == 'thigh')
                cls[x] = np.where(cloth, NR['legs'], NR['hand' + e]); off[x] = np.where(cloth, ll * (1. if q == 'thigh' else 1. + 1.1 * np.clip(t, 0, 1)), 0)
            elif q == 'foot': cls[x], off[x] = NR['shoe' + e], .006
        vo = np.zeros(len(v)); [np.maximum.at(vo, f[:, k], off) for k in range(3)]; cloth = vo > .0065; v = _smooth(v, f, cloth, 7); nn = B.normals(v, f); v = v + nn * vo[:, None]
        packs = [(v, nn, f, cls)] + [(a, b, t, np.full(len(t), NR['hair'])) for a, b, t, _ in _hair(p, look, v, None, drag)]
        if kind == 'skirt' or 'coat' in look: packs += [(a, b, t, np.full(len(t), NR['skirt'])) for a, b, t, _ in _skirt(p, look, drag)]
        for a, b, t, k in packs: V.append(a); N.append(b); T.append(t + n); O.append(stage.FOLK + 32 * i + k); n += len(a)
    f = 4000.; V.append(np.array([[-f, -f, 0], [f, -f, 0], [f, f, 0], [-f, f, 0]])); N.append(np.tile(B.UP, (4, 1))); T.append(np.array([[0, 1, 2], [0, 2, 3]]) + n); O.append(np.zeros(2, int))
    return np.concatenate(V), np.concatenate(N), np.concatenate(T), np.concatenate(O).astype('i4'), np.arange(n)


# ---------------------------------------------------------------- from the picture to shapes and strokes
def _thin(m):
    """Lines one point wide (Zhang and Suen)."""
    m = m.astype('u1')
    while True:
        gone = 0
        for step in (0, 1):
            q = np.pad(m, 1); P = [q[:-2, 1:-1], q[:-2, 2:], q[1:-1, 2:], q[2:, 2:], q[2:, 1:-1], q[2:, :-2], q[1:-1, :-2], q[:-2, :-2]]; s = sum(x.astype('i2') for x in P); t = sum(((P[i] == 0) & (P[(i + 1) % 8] == 1)).astype('i2') for i in range(8))
            a, b = (P[0] * P[2] * P[4], P[2] * P[4] * P[6]) if step == 0 else (P[0] * P[2] * P[6], P[0] * P[4] * P[6]); kill = (m == 1) & (s >= 2) & (s <= 6) & (t == 1) & (a == 0) & (b == 0); gone += int(kill.sum()); m[kill] = 0
        if not gone: return m > 0


STEPS = [(-1, 0), (0, 1), (1, 0), (0, -1), (-1, 1), (1, 1), (1, -1), (-1, -1)]


def trace(m, scale, least):
    """Pen strokes along thin lines. At a crossing the pen goes on in the straightest direction."""
    free = {(int(y), int(x)) for y, x in zip(*np.nonzero(_thin(m)))}; near = lambda p: [(p[0] + a, p[1] + b) for a, b in STEPS if (p[0] + a, p[1] + b) in free]; out = []

    def walk(p):
        way = [p]; free.discard(p)
        while True:
            n = near(way[-1])
            if not n: return way
            if len(n) > 1 and len(way) > 3: d = np.subtract(way[-1], way[max(0, len(way) - 7)]); n.sort(key=lambda q: -(np.subtract(q, way[-1]) @ d) / np.hypot(*np.subtract(q, way[-1])))
            way.append(n[0]); free.discard(n[0])
    ends = [p for p in free if len(near(p)) == 1]
    for p in ends + sorted(free):
        if p not in free: continue
        w = walk(p); n = near(w[0]); back = walk(n[0]) if n else []; w = back[::-1] + w
        if len(w) >= least * scale: out.append((np.array(w)[:, ::-1].astype(float) + .5))
    return out


def _even(p, closed, times=3):
    k = np.array([1, 4, 6, 4, 1.]) / 16
    for _ in range(times if len(p) > 8 else 0): q = np.concatenate([p[-2:], p, p[:2]]) if closed else np.concatenate([2 * p[:1] - p[2:0:-1], p, 2 * p[-1:] - p[-2:-4:-1]]); p = np.stack([np.convolve(q[:, i], k, 'valid') for i in (0, 1)], 1)
    return p


def _pack(p, scale, closed, eps=.35):
    a = cv2.approxPolyDP((_even(p, closed) / scale).astype('f4')[:, None], eps, closed)[:, 0]; return [round(float(x), 1) for q in a for x in q]


def shapes(m, scale, soft=1.2, least=12):
    if not m.any(): return []
    ys, xs = np.nonzero(m); pad = int(6 * scale); y0, x0 = max(0, ys.min() - pad), max(0, xs.min() - pad); q = m[y0:ys.max() + pad, x0:xs.max() + pad].astype('u1') * 255; q = cv2.copyMakeBorder(q, 2, 2, 2, 2, cv2.BORDER_CONSTANT); q = cv2.GaussianBlur(q, (0, 0), soft * scale) > 127
    cs, _ = cv2.findContours(q.astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); return [_pack(c[:, 0] + np.array([x0 - 1.5, y0 - 1.5]), scale, True) for c in sorted(cs, key=lambda c: -len(c)) if abs(cv2.contourArea(c)) > least * scale * scale]


def _edges(p, look):
    """Where one garment ends and the next begins: planes on the body, not triangles. (upper class, lower classes, point, normal that looks into the first, width of the sewn band)"""
    g, o = p.G, p.P; out = []; top, low = look.get('top', {}), look.get('bottom', {}); t = B.unit(o['head'] - o['neck01']); front = g['head'] @ np.array([0, -1., 0]); front = B.unit(front - t * (front @ t))
    out.append(('neck', ('top',), o['neck01'] + t * (.026 + float(top.get('high', 0))), B.unit(t + front * dict(round=.24, v=.55, high=.10).get(top.get('neck', 'round'), .24)), .020, .030))
    if not top.get('over'): h = g['root'] @ np.array([0, 0, 1.]); h = h if h @ (o['neck01'] - o['root']) > 0 else -h; h = B.unit(h + B.unit(o['neck01'] - o['root']) * .6); out.append(('top', ('bottom', 'skirt'), o['root'] + h * .085, h, .030, .05))
    for e in ('.L', '.R'):
        if top.get('sleeve', 'long') == 'long': d = B.unit(o['wrist' + e] - o['lowerarm01' + e]); out.append(('hand' + e, ('sleeve' + e,), o['wrist' + e] - d * .022, d, .026, .014))
        elif top['sleeve'] == 'short': a, z = o['upperarm02' + e], o['lowerarm01' + e]; out.append(('hand' + e, ('sleeve' + e,), a + (z - a) * .52, B.unit(z - a), .018, .0075))
        kind = low.get('kind', 'trousers')
        if kind == 'trousers': d = B.unit(o['foot' + e] - o['lowerleg01' + e]); out.append(('shoe' + e, ('legs',), o['foot' + e] + d * .012, d, 0, .014))
        if kind == 'shorts': a, z = o['upperleg02' + e], o['lowerleg01' + e]; out.append(('hand' + e, ('legs',), a + (z - a) * .75, B.unit(z - a), .02, .03))
    return out


def _sewn(p, look, k, z, cam, scale, at):
    """Points near a garment edge are sorted by the plane. Gives also the lines of collar, belt and cuffs."""
    ys, xs = np.nonzero(k >= 0); d = z[ys, xs]; X, Y = (xs + at[0] + .5) / scale, (ys + at[1] + .5) / scale; a = lambda n: np.array(cam[n], float); P = a('at') + d[:, None] * (a('fwd') + ((X - cam['W'] / 2) / cam['f'])[:, None] * a('right') - ((Y - cam['H'] / 2) / cam['f'])[:, None] * a('up')); c = k[ys, xs].copy(); trim = []
    for hi, lo, q, n, band, r in _edges(p, look):
        s = (P - q) @ n; far = ((P - q) ** 2).sum(1); L = [NR[i] for i in lo]; near = (np.abs(s) < .09) & (far < r); one, two = near & (s > 0) & np.isin(c, L), near & (s <= 0) & (c == NR[hi]); c[one], c[two] = NR[hi], L[0]
        if band: own, below = np.zeros(k.shape, bool), np.zeros(k.shape, bool); m = (c == L[0]) & (far < r * 1.6); own[ys[m], xs[m]] = True; m &= s < -band; below[ys[m], xs[m]] = True; line = np.zeros(k.shape, bool); line[1:] |= (below[1:] != below[:-1]) & own[1:] & own[:-1]; line[:, 1:] |= (below[:, 1:] != below[:, :-1]) & own[:, 1:] & own[:, :-1]; trim.append((lo[0].replace('legs', 'bottom'), line))
    c[c == NR['legs']] = NR['bottom']; k = k.copy(); k[ys, xs] = c; return k, trim


def extract(sc, cam, buf, scale, head_px, looks=None):
    """Everything the pen needs for one drawing, for each person."""
    o, z = buf['owner'], np.where(np.isfinite(buf['far']), buf['far'], 1e3).astype('f4'); shade = G.dark(buf); out = {}
    for i, (name, p) in enumerate(sc.people.items()):
        base = stage.FOLK + 32 * i; mine = (o >= base) & (o < base + 32); q = {'shapes': {}, 'shadow': {}, 'lines': []}
        if not mine.any(): out[name] = q; continue
        ys, xs = np.nonzero(mine); y0, y1, x0, x1 = max(0, ys.min() - 4), ys.max() + 5, max(0, xs.min() - 4), xs.max() + 5; cut = np.s_[y0:y1, x0:x1]; k = np.where(mine[cut], o[cut] - base, -1); d = np.where(mine[cut], z[cut], 1e3); at = np.array([x0, y0]); s1 = head_px / 110.; look = (looks or {}).get(name, {}); k, trim = _sewn(p, look, k, d, cam, scale, at); sh = shade[cut] & (k >= 0)
        q['whole'] = None; shift = lambda ps: [[round(v + at[j % 2] / scale, 1) for j, v in enumerate(p_)] for p_ in ps]
        q['whole'] = shift(shapes(cv2.morphologyEx((k >= 0).astype('u1'), cv2.MORPH_CLOSE, np.ones((3, 3), 'u1')) > 0, scale, .7))
        for c, n in enumerate(CLASSES):
            m = k == c
            if m.sum() < 14 * scale * scale: continue
            m = cv2.morphologyEx(m.astype('u1'), cv2.MORPH_CLOSE, np.ones((3, 3), 'u1')) > 0; q['shapes'][n] = shift(shapes(m, scale, .7))
            soft, least = (2.6, 160) if n in ('head', 'neck', 'hair') else (.9, 14) if n.startswith('hand') else (4.0, 950 if n == 'top' else 420); w = cv2.GaussianBlur((sh & m).astype('f4'), (0, 0), soft * s1 * scale); a = cv2.GaussianBlur(m.astype('f4'), (0, 0), soft * s1 * scale); big = m & (w > .5 * a); s_ = shapes(big, scale, .8, least * s1 * s1)
            if s_: q['shadow'][n] = shift(s_)
        same = GARMENT.copy(); same[NR['skirt']] = 3 if 'coat' in look else 4; gid = np.where(k >= 0, same[k.clip(0)], -1); jump = np.array([JUMP[n.split('.')[0]] for n in CLASSES], 'f4'); jump[NR['bottom']] = .09 if NR['skirt'] in k else jump[NR['bottom']]; e = np.zeros(k.shape, bool)
        for ax in (0, 1):
            a = [slice(None)] * 2; b = [slice(None)] * 2; a[ax], b[ax] = slice(1, None), slice(None, -1); a, b = tuple(a), tuple(b); nearer = d[a] < d[b]; J = np.where(nearer, jump[k[a].clip(0)], jump[k[b].clip(0)]); m = ((gid[a] != gid[b]) & ((k[a] >= 0) | (k[b] >= 0))) | ((k[a] >= 0) & (k[b] >= 0) & (np.abs(d[a] - d[b]) > J)); e[a] |= m & nearer; e[b] |= m & ~nearer
        e = cv2.morphologyEx(e.astype('u1'), cv2.MORPH_CLOSE, np.ones((3, 3), 'u1')) > 0
        for w in trace(e, scale, 7 * s1):
            y, x = w[:, 1].astype(int).clip(2, k.shape[0] - 3), w[:, 0].astype(int).clip(2, k.shape[1] - 3); rim = np.mean([(k[y + a, x] < 0) | (k[y, x + a] < 0) for a in (-2, -1, 1, 2)], 0) > .2; n = max(3, int(5 * s1 * scale)); rim = np.convolve(np.pad(rim.astype(float), n, 'edge'), np.ones(2 * n + 1) / (2 * n + 1), 'valid') > .5; closed = bool(np.hypot(*(w[0] - w[-1])) < 3 * scale and len(w) > 30)
            for i in np.split(np.arange(len(w)), np.flatnonzero(np.diff(rim.astype(int))) + 1):      # split where an outline becomes an inner line
                if len(i) < 4 * s1 * scale: continue
                i = np.arange(max(0, i[0] - 2), min(len(w), i[-1] + 3)); own = k[y[i], x[i]]; own = own[own >= 0]; c = CLASSES[int(np.bincount(own).argmax())] if len(own) else 'top'; q['lines'].append([c, int(rim[i[len(i) // 2]]), shift([_pack(w[i], scale, closed and len(i) == len(w), .3)])[0]])
        for pts in getattr(p, 'strands', []):
            a = R.project(cam, pts); xy = a[:, :2] * scale - at; x, y = xy[:, 0].astype(int).clip(0, k.shape[1] - 1), xy[:, 1].astype(int).clip(0, k.shape[0] - 1); run = np.flatnonzero((k[y, x] == NR['hair']) & (d[y, x] > a[:, 2] - .012))
            if len(run) > 3 and run[-1] - run[0] == len(run) - 1: q['lines'].append(['hair', 2, [round(float(v), 1) for r in a[run, :2] for v in r]])
        for own, m in trim:
            for w in trace(m, scale, 7 * s1): q['lines'].append([own, 2, shift([_pack(w, scale, False, .3)])[0]])
        seen_ = lambda x, y, far: 0 <= x < o.shape[1] / scale and 0 <= y < o.shape[0] / scale and z[int(y * scale), int(x * scale)] > far - .02 and o[int(y * scale), int(x * scale)] - base in (NR['head'], NR['neck'])
        q.update(places(p, sc.skins[name], cam, seen_)); out[name] = q
    return out


def places(p, V, cam, seen=None):
    """Points of the face, joints, grip and angles of one posed person, in points of the take: what the film machine needs besides the drawing."""
    q, b, pts, hid = {}, p.b, {}, []; pr = lambda P: R.project(cam, P); r1 = lambda a: [round(float(x), 1) for x in a[:2]]
    for m in G.HEAD:
        a = pr(V[b.marks[G.key(m)]]); pts[m] = r1(a); seen is None or seen(*a[:3]) or hid.append(m)
    g = p.G['head']; f = g @ [0, -1, 0]; f = np.array([f @ cam['right'], f @ cam['up'], -f @ cam['fwd']]); q['face'] = dict(points=pts, hidden=hid, turn=round(float(np.degrees(np.arctan2(f[0], f[2]))), 1), up=round(float(np.degrees(np.arcsin(np.clip(f[1], -1, 1)))), 1))
    q['joints'] = {j: r1(pr(p.P[bone])) for j, bone in G.JOINTS.items() if not any(w in j for w in ('thumb', 'index', 'middle ', 'ring', 'little')) or j == 'spine middle'}; q['grip'] = {s: r1(pr(p.P['wrist' + e] + p.G['wrist' + e] @ p.fingers_of[e[1:]][2]['pinch' if p.s['hand' + e].get('shape') == 'pinch' and not p.s['hand' + e].get('hold') else 'grip'])) if e[1:] in getattr(p, 'fingers_of', {}) and 'grip' in p.fingers_of[e[1:]][2] else r1(pr(V[b.marks['middle tip' + e]] * .45 + p.P['wrist' + e] * .55)) for s, e in (('left', '.L'), ('right', '.R'))}
    q['angles'] = {a: {w: round(float(x)) for w, x in t.items()} for a, t in p.angles.items()}
    q['grasp'] = holds.doing(p)                                           # what each hand does: "hold", or the name of its shape
    for side, h in holds.held(p).items():                                # the thing in that hand: two points of its middle line, 10 cm below the grip and 10 cm above it (the end at the thumb), and how thick it is there, in points
        at = h['at']; q.setdefault('held', {})[side] = dict(line=[r1(pr(at - h['axis'] * .1)), r1(pr(at + h['axis'] * .1))], mm=round(1000 * h['wide']), end=h['end'], up=round(float(h['axis'][2]), 2), thick=round(float(np.linalg.norm(np.subtract(pr(at + cam['right'] * .05)[:2], pr(at - cam['right'] * .05)[:2])) * 10 * h['wide']), 1), touch=[round(1000 * float(v), 1) for _, v in sorted(h['touch'].items())])
    for side, h in holds.pinched(p).items():                             # between two fingers: where their tips are, and where from there the thing goes on (1 long if it goes neither towards us nor away)
        at = h['at']; q.setdefault('held', {})[side] = dict(tips=r1(pr(at)), way=[round(float(v), 2) for v in (np.subtract(pr(at + h['way'] * .05)[:2], pr(at - h['way'] * .05)[:2])) / np.linalg.norm(np.subtract(pr(at + cam['right'] * .05)[:2], pr(at - cam['right'] * .05)[:2]))])
    return q
