"""Clothes and hair on a posed body, with their own weight: they stay behind, swing on and hang down.

    w = Wear(body, spec)                 spec: what she wears, measures as shares of the own body (see WORDS in wardrobe.py)
    state = w.start(G, P); state = w.step(state, G, P, V, dt)     one small step of time; the body gives the bones and the skin
    w.meshes(state) -> {name: (V, T)}    ready to be drawn

A garment is the skin itself, cut at hem, sleeve and collar and held away from the body; it follows the bones, and a second, softer movement lies over it: every point hangs on a spring that is stiff at the collar and weak at the hem.
Hair is a bundle of chains that hang on the scalp."""
import numpy as np
import body as B
from body import unit

GRAV = np.array([0, 0, -9.81])


def triangles(F): return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]) if F.shape[1] == 4 else F


class Cloth:
    """Part of the skin, cut cleanly where the field `keep` is zero (kept where it is positive), lifted by off(V) metres.
    splits: {name: field}: the net is cut along these lines too (hem, seam, band); side[name] says for each triangle on which side it lies, lines(name) gives the line itself."""
    def __init__(s, b, faces, keep, off, loose, splits={}, smooth=12, finer=0):
        if isinstance(faces, tuple): V, T, bone = faces; W = np.zeros((len(V), len(B.data()['bones'])), 'f4'); W[:, B.data()['bones'].index(bone)] = 1      # an own net that sits on one bone
        else: V, W, T = s.cut_out(b, faces)
        for _ in range(finer): V, W, T = halved(V, W, T)
        A, T, _ = split(np.concatenate([V, W], 1), T, keep(V), True); V, W = A[:, :3], A[:, 3:]; N = tri_normals(V, T); e = edges_of(T); n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1); X = V + N * off(V)[:, None]; free = (~rims(T, len(V)))[:, None]; f = np.isin(np.arange(len(V)), e[free[e[:, 0], 0] != free[e[:, 1], 0]])
        for _ in range(smooth): X = X + .5 * free * (lap(X, e, n) - X); W = W + .5 * (lap(W, e, n) - W)
        A = np.concatenate([V, X, W], 1); side = {}
        for k, g in splits.items(): A, T, src = split(A, T, g(A[:, :3])); side = {i: v[src] for i, v in side.items()}; h = g(A[:, :3])[T]; side[k] = np.take_along_axis(h, np.abs(h).argmax(1)[:, None], 1)[:, 0] > 0
        V, X, W = A[:, :3], A[:, 3:6], A[:, 6:]; s.V0, s.V, s.T, s.side, s.pivot, s.b = V, X, T, side, b.pivot, b; s.e = e = edges_of(T); s.n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1)
        I = np.argsort(-W, 1)[:, :8]; w = np.take_along_axis(W, I, 1); s.wi, s.wt = I, w / w.sum(1, keepdims=True); s.loose = np.clip(loose(V), 0, 1); s.rest = np.linalg.norm(X[e[:, 0]] - X[e[:, 1]], axis=1); s.lines = {k: chains(T, v) for k, v in side.items()}; s.lines['rim'] = rim_loops(T, len(V)); s.rim = rims(T, len(V))

    @staticmethod
    def cut_out(b, faces):
        T = triangles(b.faces[faces]); W = np.zeros((len(b.V), len(B.data()['bones'])), 'f4'); ix = np.unique(T)
        for c in range(b.wi.shape[1]): np.add.at(W, (ix, b.wi[ix, c]), b.wt[ix, c])
        u, inv = np.unique(T, return_inverse=True); return b.V[u], W[u], inv.reshape(-1, 3)

    def skin(s, G, P): return B.skin(s, G, P)

    def pin(s, pts): return pins(s.V0, s.T, pts)


def pins(V, T, pts):
    """Points on a net: (corners, shares), so that they go with it."""
    pts = np.asarray(pts, float); C = V[T]; a, u, v = C[:, 0], C[:, 1] - C[:, 0], C[:, 2] - C[:, 0]; uu, uv, vv = (u * u).sum(1), (u * v).sum(1), (v * v).sum(1); D = uu * vv - uv * uv + 1e-18; ii, ww = [], []
    for p in pts:
        w = p - a; wu, wv = (w * u).sum(1), (w * v).sum(1); s, t = np.clip((vv * wu - uv * wv) / D, 0, 1), np.clip((uu * wv - uv * wu) / D, 0, 1); k = np.maximum(s + t, 1); s, t = s / k, t / k; j = int(((a + s[:, None] * u + t[:, None] * v - p) ** 2).sum(1).argmin()); ii.append(T[j]); ww.append([1 - s[j] - t[j], s[j], t[j]])
    return np.array(ii), np.array(ww)


def pinned(X, pin): return (X[pin[0]] * pin[1][..., None]).sum(1)


def halved(V, W, T):
    """Every triangle becomes four, the corners move a little towards a round surface."""
    e = edges_of(T); n = len(V); key = e[:, 0] * n + e[:, 1]; at = lambda a, b: n + np.searchsorted(key, np.minimum(a, b) * n + np.maximum(a, b)); a, b, c = T.T; x, y, z = at(a, b), at(b, c), at(c, a); m = np.maximum(np.bincount(e.ravel(), minlength=n), 1); keep = rims(T, n)[:, None]; S = np.where(keep, V, V * .75 + .25 * lap(V, e, m)); return np.concatenate([S, (V[e[:, 0]] + V[e[:, 1]]) / 2]), np.concatenate([W, (W[e[:, 0]] + W[e[:, 1]]) / 2]), np.concatenate([np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])


def split(A, T, f, drop=False):
    """Cuts all triangles along f = 0; A holds everything a corner knows. drop: only the side above stays. Also gives for each new triangle the old one it comes from."""
    f = np.where(np.abs(f) < 1e-6, 1e-6, f); up = f[T] > 0; k = up.sum(1); same = (k == 3) | ((k == 0) & (not drop)); src = [np.nonzero(same)[0]]; out = [T[same]]; new, pts, n0 = {}, [], len(A)
    def mid(i, j):
        a = (min(i, j), max(i, j))
        if a not in new: new[a] = n0 + len(pts); t = f[a[0]] / (f[a[0]] - f[a[1]]); pts.append((a[0], a[1], t))
        return new[a]
    extra, es = [], []
    for i in np.nonzero((k == 1) | (k == 2))[0]:
        one = k[i] == 1; r = int(np.argmax(up[i] if one else ~up[i])); a, b, d = T[i][r], T[i][(r + 1) % 3], T[i][(r + 2) % 3]; p, q = mid(a, b), mid(a, d); tip, rest = [(a, p, q)], [(p, b, d), (p, d, q)]; use = (tip if one else rest) if drop else tip + rest; extra += use; es += [i] * len(use)
    if pts: i, j, t = (np.array(x) for x in zip(*pts)); t = t[:, None]; A = np.concatenate([A, A[i] * (1 - t) + A[j] * t])
    T = np.concatenate(out + ([np.array(extra)] if extra else [])).astype(int); src = np.concatenate(src + [np.array(es, int)]).astype(int); u, inv = np.unique(T, return_inverse=True); return A[u], inv.reshape(-1, 3), src


def chains(T, side):
    """The border between two groups of triangles as rows of corners."""
    def of(q): return np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]), 1)
    if side.all() or not side.any(): return []
    n = T.max() + 1; a, b = of(T[side]), of(T[~side]); k = np.intersect1d(a[:, 0] * n + a[:, 1], b[:, 0] * n + b[:, 1]); link = {}
    for x, y in zip(k // n, k % n): link.setdefault(int(x), []).append(int(y)); link.setdefault(int(y), []).append(int(x))
    out = []
    while link:
        i = next((c for c, v in link.items() if len(v) == 1), next(iter(link))); row = [i]
        while link.get(row[-1]):
            c = row[-1]; j = link[c].pop(0); link[j].remove(c); [link.pop(x) for x in (c, j) if x in link and not link[x]]; row.append(j)
        out.append(np.array(row))
    return sorted([r for r in out if len(r) > 3], key=len, reverse=True)


def tri_normals(V, T): return B.normals(V, T)


def edges_of(T): return np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)


def rims(T, n):
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); k, c = np.unique(e[:, 0] * n + e[:, 1], return_counts=True); k = k[c == 1]; out = np.zeros(n, bool); out[k // n] = out[k % n] = True; return out


def rim_loops(T, n):
    """The open ends of a garment as rings of corners, in order."""
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); k = e[:, 0] * n + e[:, 1]; back = e[:, 1] * n + e[:, 0]; e = e[~np.isin(k, back)]; nxt = dict(e.tolist()); loops = []
    while nxt:
        a, c = nxt.popitem(); r = [a]
        while c in nxt: r.append(c); c = nxt.pop(c)
        loops.append(np.array(r))
    return sorted(loops, key=len, reverse=True)


def lap(V, e, n):
    out = np.empty_like(V, dtype=float)
    for c in range(V.shape[1]) if V.shape[1] < 9 else [None]:
        if c is None:
            out = np.zeros(V.shape); np.add.at(out, e[:, 0], V[e[:, 1]]); np.add.at(out, e[:, 1], V[e[:, 0]]); break
        out[:, c] = np.bincount(e[:, 0], V[e[:, 1], c], len(V)) + np.bincount(e[:, 1], V[e[:, 0], c], len(V))
    return out / n[:, None]


class Soft:
    """The second movement of a cloth: how far each point is from where the bones alone would have it."""
    def __init__(s, cloth, solid, thick=.006, stiff=(60., 2600.), drag=9., air=1.6, hang=1., leash=None):
        """leash: how far each point may stay behind the bones, in metres (inf: as far as it likes). A sleeve goes round an arm and cannot leave it, however fast the arm is."""
        s.leash = leash; s.c, s.solid, s.thick, s.stiff, s.drag, s.air, s.hang = cloth, solid, thick, stiff, drag, air, hang; l = cloth.loose; s.k = np.exp(np.log(stiff[1]) * (1 - l) + np.log(stiff[0]) * l); s.X = None

    round = None      # what else holds it off: (corners, bones, places, skin) -> corners
    def step(s, G, P, V, N, dt):
        """V, N: the skin now."""
        c = s.c; S = c.skin(G, P)
        if s.X is None: s.X = S.copy(); s.U = np.zeros_like(S); s.S = S
        Vs = (S - s.S) / dt; s.S = S; l = c.loose[:, None]; k = s.k[:, None]
        a = -k * (s.X - S) + GRAV * l * s.hang - s.drag * (1 + 3 * (1 - l)) * (s.U - Vs) - s.air * l * s.U
        s.U = (s.U + dt * a) / (1 + 0 * k); X = s.X + dt * s.U
        for _ in range(4):                                            # as long as it was: cloth hardly stretches, it may fold
            d = X[c.e[:, 1]] - X[c.e[:, 0]]; L = np.linalg.norm(d, axis=1); q = (L - c.rest) / np.maximum(L, 1e-9); q = np.where(q > 0, q * .5, q * .16)[:, None] * d; m = np.stack([np.bincount(c.e[:, 0], q[:, j], len(X)) - np.bincount(c.e[:, 1], q[:, j], len(X)) for j in range(3)], 1) / c.n[:, None] * 1.5; X = X + m * np.clip(l * 4, 0, 1)
        Q, M = V[s.solid], N[s.solid]; j = B_closest(Q, X); off = ((X - Q[j]) * M[j]).sum(1); deep = np.clip(s.thick - off, 0, .05); near = np.linalg.norm(X - Q[j], axis=1) < .07; X = X + M[j] * (deep * near)[:, None]
        if s.round is not None: X = s.round(X, G, P, V)
        if s.leash is not None: D = X - S; n = np.linalg.norm(D, axis=1); m = np.where(np.isfinite(s.leash), s.leash, 1.); X = np.where((np.isfinite(s.leash) & (n > 1e-6))[:, None], S + D * (m * np.tanh(n / m) / np.maximum(n, 1e-6))[:, None], X)
        X[:, 2] = np.maximum(X[:, 2], .004); s.U = (X - s.X) / dt; hit = (deep * near > 0)[:, None]; vb = Vs; s.U = np.where(hit, s.U * .8 + vb * .2, s.U); s.X = X; return X


def calm(cloth, X, S, rounds=8, last=3):
    """The cloth as one draws it: large swings stay, small knots go. S: where the bones alone have it."""
    c = cloth; D = X - S
    for _ in range(rounds): D = D + .5 * (lap(D, c.e, c.n) - D)
    Y = S + D; free = (~c.rim)[:, None] if hasattr(c, 'rim') else 1
    for _ in range(last): Y = Y + .5 * free * (lap(Y, c.e, c.n) - Y)
    for l in c.lines['rim']:
        for _ in range(last * 3): Y[l] = Y[l] + .5 * ((np.roll(Y[l], 1, 0) + np.roll(Y[l], -1, 0)) / 2 - Y[l])
    return Y


def ball(n=4):
    """Corners and triangles of a round ball, evenly spread."""
    g = (1 + 5 ** .5) / 2; V = unit(np.array([(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)], float)); T = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    for _ in range(n):
        e = edges_of(T); m = len(V); key = e[:, 0] * m + e[:, 1]; at = lambda a, b: m + np.searchsorted(key, np.minimum(a, b) * m + np.maximum(a, b)); a, b, c = T.T; x, y, z = at(a, b), at(b, c), at(c, a); V = np.concatenate([V, unit(V[e[:, 0]] + V[e[:, 1]])]); T = np.concatenate([np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])
    return V, T


def shell(P, mid, n=4, wide=.10):
    """A smooth skin around points P, seen from the middle: for a skull without its ears."""
    D, T = ball(n); q = P - mid; r = np.linalg.norm(q, axis=1); q = q / r[:, None]; out = np.empty(len(D))
    for i in range(0, len(D), 400): w = np.exp((D[i:i + 400] @ q.T - 1) / wide ** 2 * 2); out[i:i + 400] = (w * r).sum(1) / (w.sum(1) + 1e-12)
    return mid + D * out[:, None], T


def B_closest(V, q):
    import pose; return pose.closest(V, q)


class Hair:
    """Chains on the scalp. roots: list of (points on the head at rest [n, 3], length of the free part, width, name); the first points lie on the head and go with it."""
    def __init__(s, b, locks, seg=.026, stiff=.10, air=2.4, seed=3, most=1.7, high=.2226):
        s.b, s.locks, s.air = b, [], air; rng = np.random.default_rng(seed)
        for q in locks:
            p = np.array(q['path'], float); n = max(3, int(round(q['free'] / seg))); d = unit(p[-1] - p[-2]) if len(p) > 1 else np.array([0, 0, -1.]); d = unit(d * .5 + np.array([0, 0, -.8])); free = p[-1] + d * (np.arange(1, n + 1) * q['free'] / n)[:, None]; s.locks.append(dict(q, rest=np.concatenate([p, free]), pin=len(p), seg=q['free'] / n, stiff=q.get('stiff', stiff) * (1 + .25 * rng.standard_normal()), air=air * (1 + .18 * rng.standard_normal())))
        s.X = None; s.most = most; s.high = high

    def put(s, G, P, p): h = 'head'; return P[h] + (p - s.b.pivot[h]) @ G[h].T

    def step(s, G, P, V, N, solid, dt, wind=np.zeros(3), guard=None, nape=0., cloth=None, back=0., over=0):
        """guard: (lens, height of the head, chin, strength): no hair between the lens and the face. nape: strength with which the hair stays behind the neck and never goes round the throat. cloth: (points, normals) of the shirt: hair lies on it, not in it. back: strength with which the hair stays on the back or falls over a shoulder, not under the chest of somebody who lies; over: 1 or -1: the locks of the left or right side may fall over that shoulder."""
        put = [s.put(G, P, l['rest']) for l in s.locks]
        if not s.locks: s.X = []; return s.X      # short hair
        if s.X is None: s.X = [p.copy() for p in put]; s.U = [np.zeros_like(p) for p in put]
        Q, M = V[solid], N[solid]; new = []
        for l, p, x, u in zip(s.locks, put, s.X, s.U):
            k = l['pin']; n = len(x); y = x.copy(); y[:k] = p[:k]; t = np.arange(n - k); w = np.exp(-t / 1.6)[:, None]      # near the root it stands off the head as it grew
            a = GRAV - l['air'] * (u[k:] - wind) * (1 + .6 * np.linalg.norm(u[k:], axis=1, keepdims=True)) + 900 * l['stiff'] * w * (p[k:] - x[k:]); v = u[k:] + dt * a; y[k:] = x[k:] + dt * v; new.append(y)
        Y = np.concatenate([y[l['pin']:] for l, y in zip(s.locks, new)]); at = np.cumsum([0] + [len(y) - l['pin'] for l, y in zip(s.locks, new)])
        bunch = [i for i, l in enumerate(s.locks) if l.get('bunch')]
        if bunch:                                                     # locks of one mass keep together, their tips are free
            root = np.array([new[i][s.locks[i]['pin'] - 1] for i in bunch]); mid = root.mean(0); m = min(len(new[i]) - s.locks[i]['pin'] for i in bunch); row = np.array([new[i][s.locks[i]['pin']:s.locks[i]['pin'] + m] for i in bunch]); t = np.linspace(0, 1, m); mean = row.mean(0); k = (.20 * (1 - t) ** 1.5 + .030)[:, None]; wide = (1 - .30 * np.clip(t * 2, 0, 1) + .35 * np.clip(t - .5, 0, 1))[:, None]
            for a, i in enumerate(bunch): q = s.locks[i]['pin']; new[i][q:q + m] += k * (mean + (root[a] - mid) * wide - row[a])
        aside = [np.zeros_like(y) for y in new]
        if guard is not None and guard[3] > 0:                       # hair that would hang between the lens and the face goes round behind the head
            eye, h, chin, much = guard
            F = s.put(G, P, chin + np.array([0, .10 * h, .36 * h])); u = unit(F - eye)
            for l, y, m in zip(s.locks, new, aside): q = y[l['pin']:] - F; d = q @ u; e = np.linalg.norm(q - d[:, None] * u, axis=1); w_ = (np.clip(.16 * h - d, 0, .05) * np.clip((.62 * h - e) / (.2 * h), 0, 1) * .3 * much)[:, None] * u; m[l['pin']:] += w_; y[l['pin']:] += w_
        if nape > 0:
            R, o, h = G['head'], P['head'], s.high
            for l, y, m in zip(s.locks, new, aside): q = (y[l['pin']:] - o) @ R; side = np.abs(q[:, 0]) / h; least = (.34 - .45 * side ** 1.5) * h; w_ = np.zeros_like(q); w_[:, 1] = np.clip(least - q[:, 1], 0, .06) * np.clip((.72 - side) / .2, 0, 1) * np.clip(.25 - q[:, 2] / (.25 * h), 0, 1) * np.clip((q[:, 2] + 1.7 * h) / (.6 * h), 0, 1) * .5 * nape; w_ = w_ @ R.T; m[l['pin']:] += w_; y[l['pin']:] += w_
        if back > 0:
            R, o, h = G['spine01'], P['spine01'], s.high; z0, y0 = s.b.pivot['neck01'][2] - s.b.pivot['spine01'][2], s.b.pivot['upperarm01.L'][1] - s.b.pivot['spine01'][1]
            for l, y, m in zip(s.locks, new, aside): q = (y[l['pin']:] - o) @ R; w_ = np.zeros_like(q); w_[:, 1] = np.clip(y0 - (.55 * h * abs(over) * np.clip((np.abs(q[:, 0]) / h - .45) / .35, 0, 1) if np.sign(over) * l['rest'][l['pin'] - 1, 0] > .2 * h else 0.) - q[:, 1], 0, .05) * np.clip((z0 + .10 * h - q[:, 2]) / (.3 * h), 0, 1) * np.clip((1.5 * h - np.abs(q[:, 0])) / (.3 * h), 0, 1) * .4 * back; w_[:, 0] = (over * np.clip(.80 * h - np.sign(over) * q[:, 0], 0, .05) * np.linspace(0, 1, len(q)) * .07 * back if np.sign(over) * l['rest'][l['pin'] - 1, 0] > .2 * h else 0.); top = (y[l['pin'] - 1] - o) @ R[:, 1]; f = np.linspace(0, 1, len(q)); w_[:, 1] -= np.clip(q[:, 1] - (top * (1 - f) + (y0 + .22 * h) * f + .30 * h), 0, .05) * .25 * back; w_ = w_ @ R.T; m[l['pin']:] += w_; y[l['pin']:] += w_
        for it in range(3):
            for l, y in zip(s.locks, new):
                for i in range(l['pin'], len(y)): d = y[i] - y[i - 1]; L = np.sqrt(d @ d) + 1e-9; y[i] = y[i - 1] + d * (l['seg'] / L)
                m = (y[l['pin'] - 1:-2] + y[l['pin'] + 1:]) / 2; y[l['pin']:-1] += .16 * (m - y[l['pin']:-1])      # it does not kink
            Y = np.concatenate([y[l['pin']:] for l, y in zip(s.locks, new)]); j = B_closest(Q, Y); off = ((Y - Q[j]) * M[j]).sum(1); near = np.linalg.norm(Y - Q[j], axis=1) < .08; Y1 = Y + M[j] * (np.clip(.012 - off, 0, .05) * near)[:, None]; Y1[:, 2] = np.maximum(Y1[:, 2], .006)
            if cloth is not None: j = B_closest(cloth[0], Y1); off = ((Y1 - cloth[0][j]) * cloth[1][j]).sum(1); near = np.linalg.norm(Y1 - cloth[0][j], axis=1) < .07; Y1 = Y1 + cloth[1][j] * (np.clip(.014 - off, 0, .03) * near)[:, None]
            for (l, y), m, a_, z_ in zip(zip(s.locks, new), aside, at, at[1:]): y[l['pin']:] = Y1[a_:z_]; m[l['pin']:] += .8 * (Y1 - Y)[a_:z_]
        now = s.put(G, P, s.b.pivot['head'] + np.array([0, 0, .08])); go = (now - (now if getattr(s, 'last', None) is None else s.last)) / dt; s.last = now; U = []
        for y, x, m in zip(new, s.X, aside): u = (y - x - m) / dt - go; q = np.linalg.norm(u, axis=1, keepdims=True); U.append(go + u / (1 + (q / s.most) ** 2) ** .5)      # what only keeps it off the face or the back gives no speed; against the head it never flies faster than this
        s.U = U
        s.X = new; return new
