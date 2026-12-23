"""What lives in a painted place: trees, bushes, grass, cloth and water, painted in phases. Used by places.py.

Every phase is a drawing of its own: the triangles are bent and painted again, so outlines, gaps and folds are new. Nothing is warped, nothing slides.
A phase has a strength (0 calm, 1 the full gust) and a turn (0, 1, 2: how far a wave has run through the crown, the grass or the cloth). The film machine chooses among them by its wind.
A new kind: mark it with `with m.lives('kind', ...)` where it is built, and write how it bends here."""
import numpy as np
from places_mesh import SMOOTH, UPGRAIN, KINDS, Chance

TURNS, TAU = 3, 2 * np.pi
STRONG = dict(tree=(0., .33, .67, 1.), bush=(0., .5, 1.), grass=(0., .5, 1.), edge=(0., .5, 1.), sheet=(0., .33, .67, 1.), curtain=(0., .33, .67, 1.))
COMPASS = dict(north=(0, -1), south=(0, 1), east=(-1, 0), west=(1, 0), northeast=(-.7, -.7), northwest=(.7, -.7), southeast=(-.7, .7), southwest=(.7, .7))


def wind(plan):
    """{"force", "way"}: how strong, and where to, on the plan. In the plan: "wind": .5, or {"from": "west", "force": .5}"""
    w = plan.get('wind', {}); w = {'force': .3 if plan.get('kind', 'room') == 'room' else .5, **(w if isinstance(w, dict) else {'force': w})}; a = w.get('from'); d = np.array(COMPASS[a] if a in COMPASS else (.8, .6), float)
    if a is not None and a not in COMPASS: raise SystemExit(f'PLAN: the wind comes from {", ".join(COMPASS)}, not from "{a}"')
    return float(w['force']), d / np.linalg.norm(d)


def phases(q): kind = q.kind; return q.ways if kind == 'pass' else [(0., i) for i in range(6)] if kind == 'water' else [(q, i) for q in STRONG[kind] for i in range(TURNS)]


# ---------------------------------------------------------------- how each kind bends. V: its corners at rest, in metres. Back: where they are in this phase, and how far each frame has gone
def bend(a, G, V, vf, q, turn, way):
    """a: the row that `lives` has written; vf: the frame of each corner; q: strength; way: where the wind blows, three numbers"""
    k = a['kind']
    if k in ('tree', 'bush'): return crown(a, G, V, vf, q, turn, way)
    if k == 'grass': return grass(a, V, q, turn, way), {}
    if k == 'pass': d = np.array([0, q, a['up']]); return V + d, {int(f): d for f in np.unique(vf)}      # q: how many metres along its street
    return cloth(a, V, q, turn, way), {}


def crown(a, G, V, vf, q, turn, way):
    """The branches bend, more towards the top. Every bunch goes further by itself, a wave runs through them from the side of the wind, and leaves turn with it."""
    up = np.clip((V[:, 2] - a['at'][2] - a['fork']) / max(a['top'] - a['fork'], .05), 0, 1); big = (.040 if a['kind'] == 'tree' else .075) * (a['top'] if a['kind'] == 'tree' else a['r'] * 2); out = V + way * (big * q * up ** 1.25)[:, None]; F = {}; fr = np.unique(vf); R = np.random.default_rng(len(V) + 11)
    if len(fr) < 3: return out + way * (big * (.10 + .35 * q) * up * np.cos(5 * up - TAU * turn / TURNS))[:, None], F
    mid = np.array([V[vf == f].mean(0) for f in fr]); c0 = mid.mean(0); own = R.uniform(-1, 1, (len(fr), 3)); first = R.integers(0, TURNS, len(fr)); D = np.zeros((len(fr), 3)); stir = np.zeros(len(fr))
    for j, c in enumerate(mid):
        s = (c - c0) @ way / a['r']; wave = np.cos(2.6 * s + .9 * own[j, 0] - TAU * turn / TURNS); h = np.clip((c[2] - a['at'][2] - a['fork']) / max(a['top'] - a['fork'], .05), 0, 1); calm = float(first[j] == turn) * (1 - q)      # calm: one bunch in three stirs, the others keep still to the last point
        D[j] = way * big * (q * (.10 + .42 * wave) * (.45 + .75 * h) + .16 * calm) + (0, 0, big * (-.16 * q * (1 + wave) - .06 * calm)) + own[j] * big * .13 * q * wave; stir[j] = q * (.55 + .45 * wave) + .22 * calm
    J = np.searchsorted(fr, vf); out = out + D[J]
    for j, f in enumerate(fr): F[int(f)] = D[j] + way * big * q * np.clip((mid[j, 2] - a['at'][2] - a['fork']) / max(a['top'] - a['fork'], .05), 0, 1) ** 1.25
    t0, t1 = a['t']; T, fl = G['T'][t0:t1], G['flag'][t0:t1]; lf = T[(fl & (UPGRAIN | SMOOTH)) == (UPGRAIN | SMOOTH)]
    if len(lf) and a['fork'] >= 0 and a.get('leaves', True):          # leaves: four corners each, tip and foot, left and right
        b = lf[::2, 0] - a['v'][0]; ok = (b >= 0) & (b + 3 < len(V)); b = b[ok]; st = stir[J[b]][:, None]; A, B, C, E = (V[b + i] for i in range(4)); o = (A + C) / 2; u = (C - A) / 2; L = np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; w = (B - E) / 2; W = np.linalg.norm(w, axis=1, keepdims=True) + 1e-9
        r = np.random.default_rng(len(V) * 7 + turn + int(q * 100) * 3).normal(0, 1, (len(b), 3)); some = R.uniform(0, 1, (len(b), 1)) < .6; n = u / L + way * 1.1 * st * some + r * .34 * st * some + (0, 0, .25) * st * some; n /= np.linalg.norm(n, axis=1, keepdims=True); w = w / W; w = w - n * (w * n).sum(1, keepdims=True); w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-9; g = out[b + 0] - A; o = o + g
        for i, p in enumerate((o - n * L, o + w * W - n * L * .1, o + n * L, o - w * W - n * L * .1)): out[b + i] = p
    return out, F


def grass(a, V, q, turn, way):
    """Three corners for each blade: two at the foot, the tip. Waves of three metres run through it."""
    P = V.reshape(-1, 3, 3).copy(); foot = P[:, :2].mean(1); L = np.linalg.norm(P[:, 2] - foot, axis=1, keepdims=True); s = foot @ way; side = foot[:, 0] * way[1] - foot[:, 1] * way[0]; own = np.random.default_rng(len(V)).uniform(0, 1, len(P)); wave = np.cos(TAU * s / 3.1 + 1.1 * np.sin(side * .9) + own * .9 - TAU * turn / TURNS); calm = (np.floor(own * TURNS) == turn) & (own * 7 % 1 < .35)
    lean = (q * (.42 + .40 * wave) + .16 * calm * (1 - q))[:, None]; d = P[:, 2] - foot + way * L * lean * 1.25; P[:, 2] = foot + d / np.linalg.norm(d, axis=1, keepdims=True) * L; return P.reshape(-1, 3)


def cloth(a, V, q, turn, way):
    """edge: the hanging rim of an awning. sheet: washing on its line. curtain: it swells before the window, and hardly into the room, where a kettle stands."""
    R = a['R']; p = (V - a['at']) @ R; x, y, z = p.T; v = np.clip((a['top'] - z) / a['long'], 0, 1.3); w = way @ R; t = TAU * turn / TURNS; k = a['kind']
    if k == 'edge': n = np.sin(TAU * x / 1.15 - t * np.sign(w[0] or 1)) + .45 * np.sin(TAU * x / .52 - t + 1); g = (.014 + .062 * q) * v; y = y + g * n - .05 * q * v; z = z + a['long'] * v * q * (.10 + .10 * n); x = x + .05 * q * v * w[0]
    if k == 'sheet':
        s = np.sign(w[1] or 1) * max(abs(w[1]), .45); th = s * (q * (.62 + .20 * np.cos(1.3 * x - t)) * (.75 + .25 * v) + (.10 + .20 * q) * np.sin(TAU * .55 * v - t + 1.2 * x)); r = v * a['long']; y = y + r * np.sin(th); z = a['top'] - r * np.cos(th)
    if k == 'curtain':
        s = np.sign(x) + (x == 0); f = v ** 1.15; b = np.sin(np.pi * np.clip(v, 0, 1) * .62) ** 1.4; y = y - q * (.16 + .04 * np.cos(4 * v - t + s)) * b * np.clip(1 - v, 0, 1) - (.004 + .008 * q) * f * (1 + np.sin(3.1 * v * 2 - t + 5 * x)); x = x - s * (.15 * q * b + (.006 + .012 * q) * f * np.sin(4.4 * v - t))
    return a['at'] + np.stack([x, y, z], 1) @ R.T


# ---------------------------------------------------------------- which pieces live in this picture, and their phases
class Piece:
    """Some living things of one layer that move together: one tree, a few far ones, a strip of the meadow."""
    def __init__(s, kind, layer, rows, mask, box, far, along): s.kind, s.layer, s.rows, s.mask, s.box, s.far, s.along = kind, layer, rows, mask, box, far, along


def pieces(p, c, lay, way, far):
    """All that lives and is seen by this camera. Small far things become one piece for each part of the picture; the meadow is cut into five strips, so a gust can cross it."""
    G, e = p.G, c['eye']; W, H = c['W'], c['H']; k = c['one'] / 3840; out, small = [], {}; nt = len(G['T']); see = lambda V: (lambda q, z: np.stack([e.cx + q @ c['r3'] * e.k / z, e.cy - q[:, 2] * e.k / z, z], 1))(V - np.array(e.at), np.maximum((V - np.array(e.at)) @ c['f3'], .05))
    for a in G['alive']:
        nm = 'back' if a['kind'] == 'pass' else lay[a['thing']]
        if nm is None or nm == 'people' or a['kind'] not in STRONG and a['kind'] not in ('water', 'pass'): continue
        V = G['V'][a['v'][0]:a['v'][1]]; S = see(V)
        if a['kind'] == 'grass':
            T = G['T'][a['t'][0]:a['t'][1]] - a['v'][0]; q = S[T[:, 2]]; near = (q[:, 2] > .3) & (q[:, 2] < 26) & (q[:, 0] > -60) & (q[:, 0] < W + 60) & (q[:, 1] < H + 90) & (q[:, 1] > -60)
            n = max(5, round(5 * W / H / 1.78))
            for i in range(n):
                m = near & (np.floor(q[:, 0] / W * n).clip(0, n - 1) == i)
                if m.sum() > 12: mask = np.zeros(nt, bool); mask[a['t'][0]:a['t'][1]] = m; b = S[np.unique(T[m])]; out.append(Piece('grass', nm, [a], mask, [b[:, 0].min(), b[:, 1].min(), b[:, 0].max(), b[:, 1].max()], float(np.median(b[:, 2])), float((V[np.unique(T[m])] @ way).mean())))
            continue
        if a['kind'] == 'pass':                                      # where can it be seen, on its way across the end of the street? A new place for every drawing, seven metres a second
            on = []
            for y in np.arange(-26, 26, 7 / 12) * a['way']:
                S = see(V[::7] + (0, y, a['up']))
                if S[:, 2].min() < 20: continue
                x_, y_ = np.clip(S[:, 0] / W * far.shape[1], 0, far.shape[1] - 1).astype(int), np.clip(S[:, 1] / H * far.shape[0], 0, far.shape[0] - 1).astype(int)
                if ((S[:, 0] > 0) & (S[:, 0] < W) & (far[y_, x_] > S[:, 2] - 2)).mean() > .02: on.append((float(y), 0)); b = [S[:, 0].min(), S[:, 1].min(), S[:, 0].max(), S[:, 1].max()]
            if len(on) > 5 and b[3] - b[1] > 24 * k: mask = np.zeros(nt, bool); mask[a['t'][0]:a['t'][1]] = True; q = Piece('pass', nm, [a], mask, None, float(S[:, 2].mean()), 0.); q.ways = [(y, 0) for y in np.arange(on[0][0], on[-1][0] + .3 * a['way'], 7 / 12 * a['way'])]; out.append(q)
            continue
        S = S[S[:, 2] > .3]; l_, r_ = (lambda q: (q[0], q[0] + q[1]))(c['beyond'].get(nm, (0, W)))
        if len(S) < 3: continue
        b = [S[:, 0].min(), S[:, 1].min(), S[:, 0].max(), S[:, 1].max()]
        if b[2] < l_ or b[0] > r_ or b[3] < 0 or b[1] > H or b[3] - b[1] < 26 * k or b[2] - b[0] < 26 * k: continue
        mask = np.zeros(nt, bool); mask[a['t'][0]:a['t'][1]] = True; q = Piece(a['kind'], nm, [a], mask, b, float(np.median(S[:, 2])), float((V @ way).mean()))
        if a['kind'] in ('tree', 'bush') and b[2] - b[0] < 520 * k: small.setdefault((nm, a['kind'], int((b[0] + b[2]) / 2 // (760 * k)), int(q.far // 30)), []).append(q)
        else: out.append(q)
    for (nm, kind, *_), Q in small.items(): B = np.array([q.box for q in Q]); out.append(Piece(kind, nm, [q.rows[0] for q in Q], np.any([q.mask for q in Q], 0), [*B[:, :2].min(0), *B[:, 2:].max(0)], float(np.mean([q.far for q in Q])), float(np.mean([q.along for q in Q]))))
    return sorted(out, key=lambda q: -q.far)                         # far ones first: near ones are laid over them


def paint(p, c, sc, lay, out, order, ss, ground, put=None):
    """{layer: the layer without what lives}, and the rows for the film machine, each with a strip of its phases. ground(back): the copy of the ground that lies over the back. put: a Saver."""
    import places_paint as P
    G, e = p.G, c['eye']; force, w2 = wind(p.plan); c['f3'], c['r3'] = np.array([*c['f'], 0.]), np.array([*c['r'], 0.]); W, H = c['W'], c['H']; k = c['one'] / 3840; span = lambda nm: (lambda q: (q[0], q[0] + q[1]))(c['beyond'].get(nm, (0, W)))
    a_, b_ = w2 @ c['r'], w2 @ c['f']; way = (c['r3'] * np.sign(a_ or 1) * max(abs(a_), .62) + c['f3'] * b_ * .8); way /= np.linalg.norm(way)      # it always blows a little across the picture, or nobody would see it
    f_ = max(1, H // 270); far = sc.who(P.eye(e.at, e.r, e.u, e.f, e.k / f_, e.cx / f_, e.cy / f_, W // f_, H // f_), np.array([x in ('back', 'ground', 'far') for x in lay])[G['thing']])[0]; Q = pieces(p, c, lay, np.array([*w2, 0.]), far); living = np.any([q.mask for q in Q], 0) if Q else np.zeros(len(G['T']), bool); in_ = lambda *n: np.array([x in n for x in lay])[G['thing']]; group = lambda nm: ('back', 'ground') if nm in ('back', 'ground') else (nm,)
    bare, rows = {}, []; base_V, base_F = G['V'], G['F']; V, F = base_V.copy(), base_F.copy(); names = {}
    for q in Q:                                                      # first the layer as it is without them
        if q.kind == 'pass': continue
        g = group(q.layer); pad = 12 * k; l_, r_ = span(q.layer); x0, y0, x1, y1 = [int(v) for v in (max(l_, q.box[0] - pad), max(0, q.box[1] - pad), min(r_, q.box[2] + pad), min(H, q.box[3] + pad))]
        if x1 - x0 < 4 or y1 - y0 < 4: continue
        nm = g[0]; bare[nm] = bare[nm] if nm in bare else put.read(nm) if put else out[nm].copy(); bare[nm][y0:y1, x0 - l_:x1 - l_] = sc.paint(P.window(e, x0, y0, x1 - x0, y1 - y0), in_(*g) & ~living, ss, calm=s_calm(p, c, nm))
    if put:
        for nm in list(bare): im = bare.pop(nm); put.bare(nm, im); put.bare('ground', ground(im)) if nm == 'back' else None
    elif 'back' in bare: bare['ground'] = ground(bare['back'].copy())
    lights(p, c, sc, lay, order, in_, living, ss, put, rows)
    try:
        for q in Q:
            g = group(q.layer); hides = in_(*g, *(['far'] if q.kind == 'pass' else [])) & ~living; frames, boxes = phases(q), None; bent = []
            for lv, turn in frames:                                  # where it is in each phase, and so how large its box has to be
                b = q.box; now = []
                if q.kind != 'water':
                    for a in q.rows:
                        v0, v1 = a['v']; T = G['T'][a['t'][0]:a['t'][1]] - v0; vf = np.zeros(v1 - v0, int); vf[T.ravel()] = np.repeat(G['frame'][a['t'][0]:a['t'][1]], 3); now.append((v0, v1, *bend(a, G, base_V[v0:v1], vf, lv, turn, way)))
                    pts = np.concatenate([new[np.unique(G['T'][a['t'][0]:a['t'][1]][q.mask[a['t'][0]:a['t'][1]]] - a['v'][0])] for a, (_, _, new, _) in zip(q.rows, now)]); z = np.maximum((pts - np.array(e.at)) @ c['f3'], .3); x = e.cx + (pts - np.array(e.at)) @ c['r3'] * e.k / z; y = e.cy - (pts[:, 2] - e.at[2]) * e.k / z; b = [x.min(), y.min(), x.max(), y.max()]
                boxes = b if boxes is None else [min(boxes[0], b[0]), min(boxes[1], b[1]), max(boxes[2], b[2]), max(boxes[3], b[3])]; bent.append(now)
            pad = 8 * k; l_, r_ = span(q.layer); x0, y0, x1, y1 = [int(v) for v in (max(l_, boxes[0] - pad), max(0, boxes[1] - pad), min(r_, boxes[2] + pad), min(H, boxes[3] + pad))]
            if x1 - x0 < 4 or y1 - y0 < 4: continue
            ew = P.window(e, x0, y0, x1 - x0, y1 - y0); strip = []
            for (lv, turn), now in zip(frames, bent):
                for v0, v1, new, moved in now:
                    V[v0:v1] = new
                    for f, d in moved.items(): F[f, :3] = base_F[f, :3] + d
                sc.bent(V, F, q.kind in ('edge', 'sheet', 'curtain')); sc.L.phase = turn if q.kind == 'water' else 0.; strip.append(sc.paint(ew, hides | q.mask, ss, calm=s_calm(p, c, g[0]), mine=q.mask))
            for v0, v1, _, _ in now: V[v0:v1] = base_V[v0:v1]
            F[:] = base_F; on = np.max([s[:, :, 3] for s in strip], 0) > 0; ys, xs = np.nonzero(on.any(1))[0], np.nonzero(on.any(0))[0]
            if not len(ys) or ys[-1] - ys[0] < 12 * k or xs[-1] - xs[0] < 12 * k: continue
            ya, yb, xa, xb = ys[0], ys[-1] + 1, xs[0], xs[-1] + 1; names[q.kind] = names.get(q.kind, 0) + 1; strip = [s[ya:yb, xa:xb] for s in strip]
            rows.append((dict(name=f'{q.kind} {names[q.kind]}', kind=q.kind, layer=q.layer, box=[x0 + int(xa), y0 + int(ya), x0 + int(xb), y0 + int(yb)], phases=[[round(float(lv), 2), t] for lv, t in frames], along=round(q.along, 2), far=round(q.far, 1), **(put(len(rows), strip) if put else {})), None if put else strip))
    finally: sc.bent(base_V, base_F, False); sc.L.phase = 0.
    return bare, rows


PLAY = ((.940, -.02, 0.), (.972, .012, .01), (1., 0., 0.), (1.028, .015, -.01))      # how far the light of a fire reaches in each phase, and where the flame stands, in metres


def lights(p, c, sc, lay, order, in_, living, ss, put, rows):
    """The light of a fire is never quite still. The edges of its pool on wall, floor and furniture are drawn anew, a little nearer or further. Its strength stays, or the picture would pump."""
    import cv2, places_paint as P
    G, e, W, H = p.G, c['eye'], c['W'], c['H']; on, L = sc.lamps; fires = [i for i, q in enumerate(on) if G['things'][q['thing']]['kind'] == 'fireplace']; f = max(1, H // 270)
    if not fires: return
    rest = {i: (L[i].reach, tuple(L[i].at)) for i in fires}; e8 = P.eye(e.at, e.r, e.u, e.f, e.k / f, e.cx / f, e.cy / f, W // f, H // f)
    def phase(q):
        for i, (r, at) in rest.items(): L[i].reach = r * q[0]; L[i].at = type(L[i].at)(at[0] + q[1], at[1], at[2] + q[2])
    try:
        for nm in [n for n, _ in order if n not in ('sky', 'far', 'ground') and n not in c['beyond']]:
            use = in_(*(('back', 'ground') if nm == 'back' else (nm,))) & ~living; small = []; [(phase(q), small.append(sc.paint(e8, use, 1).astype('i2'))) for q in (PLAY[0], PLAY[2], PLAY[3])]
            ch = cv2.dilate((np.max([np.abs(a - small[1]).max(2) for a in small], 0) > 5).astype('u1'), np.ones((3, 3), 'u1')); ys, xs = np.nonzero(ch.any(1))[0], np.nonzero(ch.any(0))[0]
            if ch.mean() < .002: continue
            x0, y0, x1, y1 = [int(v) for v in (xs[0] * f, ys[0] * f, min(W, (xs[-1] + 1) * f), min(H, (ys[-1] + 1) * f))]; strip = []
            for q in PLAY: phase(q); strip.append(sc.paint(P.window(e, x0, y0, x1 - x0, y1 - y0), use, ss, calm=s_calm(p, c, nm)))
            for g in range(0, y1 - y0, 256):                         # only what changes is kept: the rest is the painting below
                rows_ = [s[g:g + 264] for s in strip]; m = cv2.dilate((np.max([np.abs(s.astype('i2') - rows_[2]).max(2) for s in rows_], 0) > 3).astype('u1'), np.ones((5, 5), 'u1'))[:256]
                for s in strip: s[g:g + 256, :, 3][m == 0] = 0
            rows.append((dict(name=f'light {len(rows) + 1}', kind='light', layer=nm, box=[x0, y0, x1, y1], phases=[[i, 0] for i in range(len(PLAY))], along=0., far=round(order_far(order, nm) * c['D'], 1), **(put(len(rows), strip) if put else {})), None if put else strip))
    finally: phase((1., 0., 0.))


def order_far(order, nm): return dict(order)[nm]


def s_calm(p, c, nm): return p.heads(c, .42) if nm in ('far', 'back') else ()


def sheet(strip):
    """All phases in one picture, side by side in rows. Back: the picture and how many stand in a row. Where nothing is seen it gets the colour of the edge beside it, or the compression draws a dark seam."""
    import cv2
    def edge(s):
        a = s[:, :, 3:].astype('f4') / 255; b = cv2.blur(a, (15, 15))[:, :, None]; c = cv2.blur(s[:, :, :3] * a, (15, 15)) / np.maximum(b, 1e-4); return np.dstack([np.where((a == 0) & (b > 0), c, s[:, :, :3] * (a > 0)).astype('u1'), s[:, :, 3]])
    h, w = strip[0].shape[:2]; n = len(strip); cols = max(1, min(n, 16000 // max(w, 1), int(np.ceil(np.sqrt(n * h / w))) or 1)); r = -(-n // cols); im = np.zeros((r * h, cols * w, 4), 'u1')
    for i, s in enumerate(strip): im[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w] = edge(s)
    return im, cols


ON = ('table', 'desk', 'counter', 'workbench', 'stove', 'kitchen', 'sideboard')      # a cup on a shelf is empty


def stirs(p, c, sc, lay, out, order):
    """Rows for the effects of the film machine: what smokes, steams, burns and ticks in this picture, birds in an open sky, leaves on the ground when the plan has "leaves". Few of each, in the colours of the hour."""
    import places_paint as P
    G, e, W, H, hr = p.G, c['eye'], c['W'], c['H'], sc.hour; k, f, m_, inside = c['one'] / 3840, max(1, H // 270), c['px'] * c['D'], p.kind == 'room'; dark, falls = hr.get('lamps', 0) > .6, sc.L.wet > .3 or sc.L.snow > .3 or c['hour'] in ('rain', 'snow')
    away = dict(order); head = .23 * c['px']; w2 = wind(p.plan)[1]; side = 1 if w2 @ c['r'] >= 0 else -1; e8 = P.eye(e.at, e.r, e.u, e.f, e.k / f, e.cx / f, e.cy / f, W // f, H // f); seen, rows, found = {}, [], {}
    def far(nm):                                                     # how far away is what this layer shows, small
        g = ('back', 'ground') if nm in ('back', 'ground') else (nm,)
        if g not in seen: seen[g] = sc.who(e8, np.array([x in g for x in lay])[G['thing']])[0]
        return seen[g]
    def paint_(x0, y0, x1, y1):                                      # the mean colour of the painting there
        z = out['sky'].shape[1] / W; x0, y0, x1, y1 = [int(v * z) for v in (max(0, min(W - 9, x0)), max(0, min(H - 9, y0)), max(9, min(W, x1)), max(9, min(H, y1)))]; b = out['sky'][y0:y1:3, x0:x1:3, :3]
        for n, _ in order[1:]: o = int(-c['beyond'].get(n, [0])[0] * z); b = P.over(b, out[n][y0:y1:3, x0 + o:x1 + o:3])
        return b.reshape(-1, 3).mean(0)
    hexa = lambda v: '%02x%02x%02x' % tuple(int(np.clip(q, 0, 255)) for q in v); size = lambda metres, m, nm: round(metres * m * away[nm] / head, 3)
    for s in G['spots']:
        nm = lay[s['thing']]; x, y, d = p.put(c, np.array(s['at']))
        if nm not in away or d < .3 or not (0 < x < W and 0 < y < H): continue
        m = m_ / d; z = far(nm)[int(np.clip((y - .04 * m) / f, 0, e8.H - 1)), int(np.clip(x / f, 0, e8.W - 1))]
        if z > d - .3: found.setdefault(s['kind'], []).append((d, s, nm, float(x), float(y), m))
    row = lambda what, nm, x, y, **q: rows.append(dict(effect=what, layer=nm, at=[round(x, 1), round(y, 1)], **q)); near = lambda what: sorted(found.get(what, ()), key=lambda q: q[0])
    for d, s, nm, x, y, m in [q for q in near('smoke') if 40 * k < 2.2 * q[5] < .34 * H][:1 + dark]: b = paint_(x - 1 * m, y - 2 * m, x + 1.6 * m, y); g = .20 if dark else .42; row('smoke', nm, x, y, size=size(3.4, m, nm), slant=.5 * side, colour=hexa(b + (238 - b) * g), dark=hexa(b + (238 - b) * g * .5))
    for d, s, nm, x, y, m in [q for q in near('steam') if G['things'][q[1]['thing']]['kind'] in ON and .17 * q[5] > 26 * k][:2]: hot = s.get('hot'); row('steam', nm, x, y, size=size(.34 if hot else .19, m, nm), slant=.5 if hot else .1)
    if dark or c['hour'] in ('grey', 'snow', 'rain'):
        for d, s, nm, x, y, m in near('fire')[:1]: row('fire', nm, x, y, size=size(.40, m, nm))
    if dark: [row('flame', nm, x, y, size=size(.036, m, nm)) for d, s, nm, x, y, m in near('flame')[:5]]
    for d, s, nm, x, y, m in near('tick')[:2]:
        a, b = (p.put(c, np.array(q)) - (x, y, d) for q in (s['twelve'], s['three'])); row('tick', nm, x, y, hand=[[round(float(v), 2) for v in q[:2]] for q in (a, b)]) if np.hypot(*a[:2]) > 11 * k else None
    if not inside and not dark and not falls:                        # birds need a piece of open sky
        z = max(1, round(f * out['sky'].shape[1] / W)); open_ = np.max([out[n][::z, ::z, 3] for n, _ in order[1:] if n not in c['beyond']], 0)[:max(8, int(e.cy / f) - 8)] < 40; line = np.nonzero(open_.mean(1) > .14)[0]
        if len(line) > .07 * H / f: y0, y1 = line[0] * f + .02 * H, min(line[-1] * f, line[0] * f + .24 * H); b = paint_(0, y0, W, y1); rows.append(dict(effect='birds', layer='sky', area=[0, round(y0), W, round(y1)], size=round(max(.42 * m_ / 60, 24 * k) * away['sky'] / head, 3), slant=side, amount=4, colour=hexa(b + (np.array([57, 66, 79]) - b) * .5)))
    if not inside and p.plan.get('leaves') and not falls:            # and leaves lie where the ground is seen, up to sixteen metres away
        y0 = max(e.cy + c['high'] * m_ / 16, e.cy + 12 * k); b = paint_(0, y0, W, H); lit = np.clip(b / 160, .22, 1.1)
        if H - y0 > .06 * H: rows.append(dict(effect='gust', layer='ground', area=[0, round(y0), W, H], slant=side, amount=int(np.clip(14 * np.sqrt(float(p.plan['leaves'])) * W / c['px'] / 5, 10, 60)), colour=hexa(np.array([200, 121, 47]) * lit), dark=hexa(np.array([143, 74, 34]) * lit)))
    p.deep = (np.clip(np.log(np.clip(far('back'), .5, 120) / .5) / np.log(240), 0, 1) * 255).round().astype('u1'); return rows


class Saver:
    """Puts every picture into the folder as soon as it is painted, and keeps a small one: all of them together are too much for the memory. The phases of a piece go into one picture, NAME.life0.webp and so on."""
    def __init__(s, folder, name, write): s.folder, s.name, s.write = folder, name, write
    def layer(s, n, im): import cv2; s.write(s.folder / f'{s.name}.{n}.png', im); return cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)
    def bare(s, n, im): s.write(s.folder / f'{s.name}.{n}.alive.png', im)
    def read(s, n): import cv2; return cv2.cvtColor(cv2.imread(str(s.folder / f'{s.name}.{n}.png'), -1), cv2.COLOR_BGRA2RGBA)
    def __call__(s, i, strip): im, across = sheet(strip); f = s.folder / f'{s.name}.life{i}.webp'; strip.clear(); s.write(f, im); return dict(file=f.name, across=across)


def save(folder, name, p, facts, write):
    """The rows for the film machine, and NAME.deep.png: how far away everything on the ground is, so that a leaf goes behind a tree."""
    facts['alive'] = [row for row, _ in p.life[1]]; force, w2 = wind(p.plan); c = p.last[0]
    facts['wind'] = dict(force=force, way=1 if w2 @ c['r'] >= 0 else -1)
    if p.plan.get('still'): facts['wind']['still'] = True; return
    write(folder / f'{name}.deep.png', np.repeat(p.deep[:, :, None], 3, 2)); facts['deep'] = f'{name}.deep.png'
