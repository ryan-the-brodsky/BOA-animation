"""Shade that stays on the cloth. A drawing that is lit for itself has another shade than the one before: a fold, a breath, a chest that turns by three degrees, and the border runs somewhere else. In a film that is the first thing one sees.
Somebody who draws by hand sets the shade in the key drawing and lets it ride on the body; it moves when that part of the body has really turned towards the light or away from it, once, and not back again.

So the light is worked out for every corner of every piece of cloth and skin, for all drawings of a take at once (lights), and settle() decides for the whole movement:
1. the light on a corner follows what happens only when it has gone some way (PLAY): what trembles stands still;
2. a corner changes sides only when the light on it has gone clearly to the other side (HOLD);
3. a patch of light or shade is there or not there as a whole. Small ones are left out, as in every drawing by hand; one that has been there stays until it is clearly too small, and one that has not been there comes only when it is clearly large enough (STAY).
dressed.Wearer.ahead calls this, wardrobe.draw paints with it. HOLD 0 is the old way."""
import numpy as np

HOLD, PLAY = .16, .07                                          # how far the light on a spot has to go beyond the border before the spot changes sides (as a cosine: 9 degrees), and before it moves at all
CALM = 2.5                                                     # frames: a trembling fold is averaged over so many
LAMP = 30.                                                     # frames: the light of the room is the same all the time; only for somebody who turns right round it follows, slowly
THROWN = 7.                                                    # frames: the shadow of an arm or a leg on the rest of the body counts only if it stays. In a walk one leg shades the other for four drawings in every step: nobody draws that
ROUND, EVEN = .22, 5                                           # the field of light is cut at this height and evened out so many times over the neighbours of each corner
LIGHT, OTHER, DARK, STAY = .20, .15, .03, .55                  # a garment has at least so much light or none; a second patch of light, a patch of shade, in parts of what faces us. STAY: a patch that was there may shrink to this part of it


def lights(S, much):
    """For one drawing: {piece: (how much each of its corners faces the light, does something else stand before it?)}; how far the threshold of each piece has to go so that a usual part of the person lies in shade;
    and {cloth: (its pieces, its triangles, how much of the picture each corner has)}. A shirt and its sleeves are one cloth."""
    import freehand
    q, smap, fine = S.sunmap()
    out, seen, cloth = {}, {}, {}
    fwd = S.view.R[2] if hasattr(S.view, 'R') else np.array([0., 1., 0.])
    for p in S.p:
        if p.how.get('flat'):
            continue
        T = getattr(p, 'whole', p.T)
        i = np.unique(T)
        N = p.N[i] / (np.linalg.norm(p.N[i], axis=1, keepdims=True) + 1e-9)
        lam, shade = N @ p.how.get('sun', S.sun), S.falls(p, p.V[i], N, np.ones(len(i)), q, smap, fine) < 0
        f, h = np.zeros(len(p.V), 'f4'), np.zeros(len(p.V), 'f4')
        f[i], h[i] = lam - .12 - p.how.get('dim', 0), shade
        out[p.name], seen[p.name] = (f, h), np.where(shade, np.minimum(lam, -.25), lam)[(N @ fwd) < -.15] - .12 - p.how.get('dim', 0)
        k = p.how.get('mates') or p.name
        if k in cloth and len(cloth[k][2]) != len(p.V):
            k = p.name
        a, b, c = (S.view(p.V)[p.T[:, j], :2] for j in range(3))
        large = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 6 * ((p.N[p.T].sum(1) @ fwd) < 0)
        names, old, area = cloth.get(k, ((), np.zeros((0, 3), int), np.zeros(len(p.V))))
        cloth[k] = (*names, p.name), np.concatenate([old, p.T]), area + sum(np.bincount(p.T[:, j], large, len(p.V)) for j in range(3))
    # as much of the person in shade as in every drawing (freehand.expose), but worked out from the corners that face us
    ps = [p for p in S.p if p.name in out and p.how.get('shadowed', True) and not p.name.startswith(('cap', 'shoe', 'sock', 'neck', 'thing'))]
    whole, sets = freehand.shifted([seen[p.name] for p in ps]), {}
    for p in ps:
        if not (p.name.startswith(('arm', 'leg')) and not p.name.startswith('armc')):
            sets.setdefault(p.how.get('mates') or p.name[:3], []).append(p.name)
    own = {n: freehand.shifted([seen[m] for m in names]) for names in sets.values() for n in names}
    return out, {p.name: much * (.45 * whole + .55 * own.get(p.name, whole)) for p in ps if p.name not in ('head', 'beard')}, cloth


def settle(times, rows, hold=None):
    """rows: what lights() gave, one after the other -> {time: {piece: a field over its corners, above 0 in the light}}. A spot changes sides at most when the light on it has clearly turned."""
    hold = HOLD if hold is None else hold
    t = np.asarray(times, float)
    near = lambda calm: (lambda w: w / w.sum(1, keepdims=True))(np.exp(-.5 * ((t[:, None] - t[None]) / calm) ** 2))
    W, slow, long = near(CALM), near(LAMP), near(THROWN)
    out = {x: {} for x in times}
    clear = lambda name: all(name in r[0] and len(r[0][name][0]) == len(rows[0][0][name][0]) for r in rows)      # a piece that is not there all the time is lit as before
    for name in [n for n in rows[0][0] if clear(n)]:
        f, h = (np.stack([r[0][name][k] for r in rows]).astype('f4') for k in (0, 1))
        A = W @ f + (slow @ np.array([r[1].get(name, 0.) for r in rows]))[:, None]
        thrown, mine = np.clip((long @ h - .5) / .2 + .5, 0, 1), (np.abs(f) + h).max(0) > 0      # shirt and sleeves share their corners: a sleeve has nothing to say about the chest, or its light covers the shade there
        A -= thrown * np.maximum(A + .37, 0)                   # .37: what stands in the shadow of something else is dark, wherever it faces
        side, now = np.where(A[0] > 0, 1., -1.).astype('f4'), A[0]
        for k, x in enumerate(times):
            now = np.clip(now, A[k] - PLAY, A[k] + PLAY) if hold else A[k]
            side = np.where(now > hold, 1., np.where(now < -hold, -1., side)).astype('f4')
            out[x][name] = ((now + hold * side) * mine).astype('f4')
    if hold:
        for k, (names, T, _) in rows[0][2].items():
            if all(n in out[times[0]] for n in names) and all(r[2].get(k, ((),))[0] == names and len(r[2][k][2]) == len(rows[0][2][k][2]) for r in rows):
                whole([[out[x][n] for n in names] for x in times], T, [r[2][k][2] for r in rows])
    return out


def whole(F, T, areas):
    """One cloth through the movement: patches that are too small go over to the other side, in F itself. F: for each drawing the fields of its pieces, all over the same corners; areas: how much of the picture each corner has."""
    from scipy.sparse import coo_matrix, identity
    from scipy.sparse.csgraph import connected_components
    n = len(areas[0])
    E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    used = np.zeros(n, bool)
    used[T] = True
    both = np.concatenate([E, E[:, ::-1]])
    near = coo_matrix((np.ones(len(both)), both.T), (n, n)).tocsr()
    near.data[:] = 1
    near = (near + identity(n)).multiply(1 / np.maximum(near.sum(1).A1 + 1, 1)[:, None]).tocsr()      # each corner the mean of itself and its neighbours
    was = None                                                 # which corners lay in the light in the drawing before

    def patches(on, a):
        m = on[E[:, 0]] & on[E[:, 1]]
        _, lab = connected_components(coo_matrix((np.ones(m.sum()), E[m].T), (n, n)), directed=False)
        return lab, np.bincount(lab, a * on, n), np.bincount(lab, on & (a > 0), n)
    for fs, a in zip(F, areas):
        f = np.zeros(n, 'f4')
        for g in fs:                                           # a corner that several pieces share has the same light in all of them
            f = np.where(np.abs(g) > np.abs(f), g, f)
        total = max(a.sum(), 1e-9)
        lit = (f > 0) & used
        for light, least in ((True, OTHER), (False, DARK)):
            on = lit if light else used & ~lit
            lab, size, many = patches(on & (a > 0), a)         # what looks away from us decides nothing
            before = np.bincount(lab, a * on * (was if light else ~was), n) / np.maximum(size, 1e-9) > .5 if was is not None else None
            need = least * (np.where(before, STAY, 1.2) if before is not None else 1.)
            keep = size > need * total
            if light:                                          # one or two large patches, or the thing is dark altogether
                keep &= size > .4 * max(size.max(), 1e-9) * (np.where(before, .7, 1.) if before is not None else 1.)
                enough = LIGHT * (STAY if was is not None and (a * was)[used].sum() > 0 else 1.2 if was is not None else 1.)
                keep &= size[keep].sum() > enough * total
            go = on & (a > 0) & ~keep[lab]
            lit = lit & ~go if light else lit | go
        f = np.where(lit, np.maximum(f, .03), np.minimum(f, -.03)).clip(-ROUND, ROUND) * used
        for _ in range(EVEN):                                  # a border without kinks: a kink that one drawing has and the next one has not is the last thing that flickers
            f = near @ f
        for g in fs:
            g[used] = f[used]
        was = lit
