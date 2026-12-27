"""Pictures without Blender: a depth buffer in numpy. Gives the same buffers as stage_blender.py."""
import numpy as np

NEAR = .03


def camera(at, to, size=(1600, 900), view=None, lens=None, wide=None, roll=0):
    """at, to: points in metres. One of: view (degrees across the picture), lens (mm on 36 mm film), wide (metres, no perspective)."""
    at, to = np.array(at, float), np.array(to, float)
    f = to - at; f /= np.linalg.norm(f)
    up = np.array([0, 0, 1.]) if abs(f[2]) < .999 else np.array([0, 1., 0])
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    if roll:
        a = np.radians(roll); r, u = r * np.cos(a) + u * np.sin(a), u * np.cos(a) - r * np.sin(a)
    W, H = size
    if lens: view = np.degrees(2 * np.arctan(18 / lens))
    c = dict(at=at, right=r, up=u, fwd=f, W=W, H=H, ortho=bool(wide), view=None if wide else (view or 40), wide=wide)
    c['f'] = W / wide if wide else W / 2 / np.tan(np.radians(c['view']) / 2)
    return c


def project(c, P):
    """World points -> picture x, y and the distance along the camera's axis."""
    Q = np.asarray(P, float) - c['at']
    x, y, z = Q @ c['right'], Q @ c['up'], Q @ c['fwd']
    k = c['f'] / (1 if c['ortho'] else np.where(np.abs(z) < 1e-6, 1e-6, z))
    return np.stack([c['W'] / 2 + x * k, c['H'] / 2 - y * k, z], -1)


def raster(c, V, T, inner=True):
    """Which triangle each pixel sees: index (-1 for none), the place in the triangle (two numbers), the distance, and what corners() needs."""
    W, H = c['W'], c['H']
    Q = V - c['at']; Z = Q @ c['fwd']
    src = np.arange(len(T))
    zt = Z[T]; ok = (zt > NEAR).all(1); part = ~ok & (zt > NEAR).any(1)
    X = np.stack([Q @ c['right'], Q @ c['up'], Z], -1)
    tri = X[T[ok]]; src = [src[ok]]
    extra, es, eb = [], [], []
    for i in np.nonzero(part)[0]:                                     # cut what passes behind the lens
        p = X[T[i]]; poly = []
        for a in range(3):
            b = (a + 1) % 3; ea, ebb = np.eye(3)[a], np.eye(3)[b]
            if p[a, 2] > NEAR: poly.append(ea)
            if (p[a, 2] > NEAR) != (p[b, 2] > NEAR):
                t = (NEAR * 1.0001 - p[a, 2]) / (p[b, 2] - p[a, 2]); poly.append(ea + t * (ebb - ea))
        for k in range(1, len(poly) - 1):
            m = np.array([poly[0], poly[k], poly[k + 1]]); extra.append(m @ p); es.append(i); eb.append(m)
    n0 = len(tri)
    if extra: tri = np.concatenate([tri, extra])
    src = np.concatenate([src[0], np.array(es, int)])
    iz = 1 / tri[..., 2] if not c['ortho'] else -tri[..., 2]          # both are straight lines across the picture
    k = c['f'] * (1 / tri[..., 2] if not c['ortho'] else 1)
    px, py = W / 2 + tri[..., 0] * k, H / 2 - tri[..., 1] * k
    x0, x1 = np.floor(px.min(1) - .5).clip(-1, W), np.ceil(px.max(1) - .5).clip(-1, W)
    y0, y1 = np.floor(py.min(1) - .5).clip(-1, H), np.ceil(py.max(1) - .5).clip(-1, H)
    x0, y0 = x0.clip(0), y0.clip(0); w, h = x1 - x0 + 1, y1 - y0 + 1
    A = (px[:, 1] - px[:, 0]) * (py[:, 2] - py[:, 0]) - (px[:, 2] - px[:, 0]) * (py[:, 1] - py[:, 0])
    live = (w > 0) & (h > 0) & (np.abs(A) > 1e-9) & (x0 < W) & (y0 < H); s = np.maximum(w, h)
    tid = np.full(W * H, -1, 'i4'); near = np.full(W * H, -np.inf, 'f4'); bar = np.zeros((W * H, 2), 'f4') if inner else None

    def fill(ix, gx, gy):
        X_, Y_ = x0[ix][:, None] + gx, y0[ix][:, None] + gy
        q = (X_ < W) & (Y_ < H); cx, cy = X_ + .5, Y_ + .5
        a = [px[ix, j][:, None] for j in range(3)]; b = [py[ix, j][:, None] for j in range(3)]; ar = A[ix][:, None]
        w0 = ((a[1] - cx) * (b[2] - cy) - (a[2] - cx) * (b[1] - cy)) / ar
        w1 = ((a[2] - cx) * (b[0] - cy) - (a[0] - cx) * (b[2] - cy)) / ar; w2 = 1 - w0 - w1
        q &= (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6); i, j = np.nonzero(q); t = ix[i]
        w0, w1, w2 = w0[i, j], w1[i, j], w2[i, j]
        p = (Y_[i, j] * W + X_[i, j]).astype(np.int64); d = w0 * iz[t, 0] + w1 * iz[t, 1] + w2 * iz[t, 2]; o = np.nonzero(d > near[p])[0]; o = o[np.argsort(d[o], kind='stable')]
        p, d, t, w0, w1 = p[o], d[o], t[o], w0[o], w1[o]; near[p] = d; tid[p] = t     # the nearest comes last and stays
        if inner: bar[p, 0] = w0; bar[p, 1] = w1
    lo = 0
    for size in (2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64):
        ix = np.nonzero(live & (s > lo) & (s <= size))[0]; lo = size
        gx, gy = (g.ravel()[None] for g in np.meshgrid(np.arange(size), np.arange(size)))
        n = max(1, 300000 // size ** 2)
        for a in range(0, len(ix), n): fill(ix[a:a + n], gx, gy)
    for i in np.nonzero(live & (s > 64))[0]:                          # large ones in strips
        n = max(1, int(300000 // w[i]))
        for y in range(0, int(h[i]), n): gx, gy = (g.ravel()[None] for g in np.meshgrid(np.arange(int(w[i])), np.arange(y, min(y + n, int(h[i]))))); fill(np.array([i]), gx, gy)
    far = 1 / near.clip(1e-12, out=near) if not c['ortho'] else -near; far[tid < 0] = np.inf; return tid, bar, far, (iz, n0, np.array(eb) if len(eb) else None, src)


def corners(c, tid, bar, more):
    """For some pixels: the triangle and the share of its three corners."""
    iz, n0, eb, src = more; b = np.stack([bar[:, 0], bar[:, 1], 1 - bar[:, 0].astype(float) - bar[:, 1]], -1)
    if not c['ortho']: b *= iz[tid]; b /= b.sum(1, keepdims=True)
    cut = tid >= n0
    if cut.any(): b[cut] = np.einsum('ni,nij->nj', b[cut], eb[tid[cut] - n0])
    return src[tid], b


def light_camera(light, V, casters, fine=2600):
    P = V[casters]; mid = (P.max(0) + P.min(0)) / 2; q = P - mid; r = np.sqrt(np.einsum('ni,ni->n', q, q).max()) + .05
    if 'sun' in light:
        d = np.array(light['sun'], float); d /= np.linalg.norm(d)
        return camera(mid - d * (r + 1), mid, (fine, fine), wide=2 * r)
    p = np.array(light['lamp'], float); dist = np.linalg.norm(mid - p)
    return camera(p, mid, (fine, fine), view=min(150, 2 * np.degrees(np.arctan2(r, max(dist ** 2 - r ** 2, .01) ** .5))))


def shoot(c, light, V, N, T, casters, shadows=True):
    """The buffers of one picture: triangle (H, W), distance, light 0..1 (0 is shadow)."""
    W, H = c['W'], c['H']; L = np.zeros(W * H, 'f4')
    if shadows: lc = light_camera(light, V, casters, int(np.clip(1.1 * W, 1200, 2600))); use = np.isin(T, casters).all(1); m = raster(lc, V, T[use], False)[2].reshape(lc['H'], lc['W'])
    tid, bar, far, more = raster(c, V, T); hits = np.nonzero(tid >= 0)[0]
    for a in range(0, len(hits), 200000):                             # piece by piece, to stay small
        hit = hits[a:a + 200000]; t, b = corners(c, tid[hit], bar[hit], more); tid[hit] = t; t = T[t]; b = b[..., None]
        P = (V[t] * b).sum(1); n = (N[t] * b).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        if 'sun' in light: to = -np.array(light['sun'], float); to = np.broadcast_to(to / np.linalg.norm(to), P.shape)
        else: to = np.array(light['lamp'], float) - P; to = to / np.linalg.norm(to, axis=1, keepdims=True)
        lit = (n * to).sum(1)
        if shadows:
            q = project(lc, P + n * .006); x, y = (np.floor(np.clip(q[:, i], -9, 9e6)).astype(int) for i in (0, 1)); inside = (x > 0) & (y > 0) & (x < lc['W'] - 1) & (y < lc['H'] - 1) & (q[:, 2] > 0); shade = np.zeros(len(P))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1): shade[inside] += m[y[inside] + dy, x[inside] + dx] < q[inside, 2] - .006
            lit = np.where(shade > 4.5, np.minimum(lit, 0), lit)
        L[hit] = lit
    return dict(tri=tid.reshape(H, W), far=far.reshape(H, W), lit=L.reshape(H, W))
