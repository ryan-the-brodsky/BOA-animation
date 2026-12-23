"""Solid shapes in metres, each with a material, for places.py. x to the right on the plan, y away, z up. The front of everything looks to -y."""
import contextlib, zlib
import numpy as np

SMOOTH, NOLINE, UPGRAIN, THIN, GLAZED, SHELL, ACROSS, NOSUN, SMALL, DRY = 1, 2, 4, 8, 16, 32, 64, 128, 256, 512
KINDS = 'plain plaster brick stone wood boards tiles slabs asphalt cloth leaf metal glass paper glow grass roof siding stripes rug cobbles tower picture dirt water snowy skypane'.split()
BOX = np.array([[x, y, z] for z in (0, 1) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))], float)
SIDES = np.array([[0, 2, 1], [0, 3, 2], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])


def rgb(h):
    if not isinstance(h, str): return tuple(float(x) for x in h)
    h = h.lstrip('#'); h = ''.join(c * 2 for c in h) if len(h) == 3 else h; return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def turn(deg): a = np.radians(deg); return np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1.]])


class Chance:
    """Random numbers that belong to a name: the same in every shot, on every computer."""
    def __init__(s, name): s.name, s.r = name, np.random.default_rng(zlib.crc32(str(name).encode()))
    def __call__(s, a=0., b=1.): return float(s.r.uniform(a, b))
    def pick(s, what): return what[int(s.r.integers(len(what)))]
    def whole(s, a, b): return int(s.r.integers(a, b + 1))
    def yes(s, share): return s.r.uniform() < share
    def near(s, x, by): return x + float(s.r.uniform(-by, by))


class Mesh:
    def __init__(s, style):
        s.style, s.mats, s.known = style, [], {}; s.V, s.T, s.rows, s.n = [], [], [], 0; s.frames, s.at_, s.R = [np.r_[0, 0, 0, np.eye(3).ravel()]], np.zeros(3), np.eye(3); s.frame = 0; s.stack = []; s.things = []; s.thing = -1; s.count = 0; s.parts = 0; s.lamps = []; s.keep = None; s.alive = []; s.spots = []

    # ------------------------------------------------------------ materials: words of the style file, changed where a thing wants it
    def mat(s, name, **new):
        if isinstance(name, int): return name
        k = name, tuple(sorted((a, tuple(b) if isinstance(b, list) else b) for a, b in new.items()))
        if k not in s.known:
            row = dict(s.style['paint'].get(name) or dict(kind='plain', col=name)); row.update(new); row.setdefault('col2', row['col']); s.known[k] = len(s.mats); s.mats.append(row)
        return s.known[k]

    # ------------------------------------------------------------ where: everything inside `with m.here(...)` is said from that spot
    def here(s, x=0, y=0, z=0, deg=0, tip=0, R=None): s.next = (x, y, z), (turn(deg) @ (np.array([[1, 0, 0], [0, np.cos(np.radians(tip)), -np.sin(np.radians(tip))], [0, np.sin(np.radians(tip)), np.cos(np.radians(tip))]]) if tip else np.eye(3))) if R is None else np.array(R, float); return s
    def __enter__(s): s.stack.append((s.at_, s.R, s.frame)); (p, R) = s.next; s.at_ = s.at_ + s.R @ np.array(p, float); s.R = s.R @ R; s.frame = len(s.frames); s.frames.append(np.r_[s.at_, s.R.T.ravel()]); return s
    def __exit__(s, *a): s.at_, s.R, s.frame = s.stack.pop()
    def world(s, p): return s.at_ + np.asarray(p, float) @ s.R.T

    @contextlib.contextmanager
    def lives(s, kind, **facts):
        """What is built inside is painted in several phases later. places_life.py knows how each kind moves."""
        a, b = len(s.rows), s.n; yield
        if len(s.rows) > a: s.alive.append(dict(kind=kind, rows=(a, len(s.rows)), v=(b, s.n), thing=s.thing, at=s.world((0, 0, 0)), R=s.R.copy(), **facts))

    def spot(s, kind, x, y, z, **facts): """here something rises or burns: smoke, steam, fire, flame. The film machine draws it"""; s.spots.append(dict(kind=kind, at=s.world((x, y, z)), thing=s.thing, **facts))
    def begin(s, name, kind, **facts): s.things.append(dict(name=name, kind=kind, **facts)); s.thing = len(s.things) - 1; s.count = 0; return Chance(name)

    def add(s, mat, V, T, flag=0, tone=0., part=None, seed=None, key=None):
        """Corners in metres from here, triangles. part: pieces with the same number have no line between them."""
        V = np.asarray(V, float); T = np.asarray(T, int); s.count += 1
        if part is None: s.parts += 1; part = s.parts
        nm = s.things[s.thing]['name'] if s.things else ''; seed = zlib.crc32(f'{nm}/{key if key is not None else s.count}'.encode()) if seed is None else seed
        big = np.ptp(V, 0).max(); flag |= SMALL if big < .55 else 0; s.V.append(V @ s.R.T + s.at_); s.T.append(T + s.n); s.rows.append((len(T), s.mat(mat), part, s.frame, flag, tone, seed, s.thing)); s.n += len(V); return part

    def new(s): s.parts += 1; return s.parts

    # ------------------------------------------------------------ shapes
    def box(s, mat, x, y, z, w, d, h, **k): return s.add(mat, BOX * (w, d, h) + (x, y, z), SIDES, **k)
    def slab(s, mat, x, y, z, w, d, h, **k): """in the middle of x, y"""; return s.box(mat, x - w / 2, y - d / 2, z, w, d, h, **k)

    def quad(s, mat, p, **k): return s.add(mat, p, [[0, 1, 2], [0, 2, 3]], **k)
    def plate(s, mat, x0, z0, x1, z1, y=0, **k): """upright, looks to -y"""; return s.quad(mat, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], **k)
    def flat(s, mat, x0, y0, x1, y1, z=0, **k): return s.quad(mat, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], **k)

    def poly(s, mat, p, **k):
        """a flat shape without dents, any corners"""
        return s.add(mat, p, [[0, i, i + 1] for i in range(1, len(p) - 1)], **k)

    def shape(s, mat, p, d, y=0, **k):
        """a flat outline (x, z), d thick: from y to y + d"""
        p = np.array(p, float); n = len(p); V = np.concatenate([np.c_[p[:, 0], np.full(n, y), p[:, 1]], np.c_[p[:, 0], np.full(n, y + d), p[:, 1]]]); return s.add(mat, V, [[0, i, i + 1] for i in range(1, n - 1)] + [[n, n + i + 1, n + i] for i in range(1, n - 1)] + sum([[[i, i + n, (i + 1) % n], [(i + 1) % n, i + n, (i + 1) % n + n]] for i in range(n)], []), **k)

    def run(s, mat, p, x0, x1, **k):
        """a profile (y, z) drawn along x: cornice, rail, roof"""
        p = np.array(p, float); n = len(p); V = np.concatenate([np.c_[np.full(n, x), p] for x in (x0, x1)]); return s.add(mat, V, sum([[[i, i + n, i + 1], [i + 1, i + n, i + 1 + n]] for i in range(n - 1)], []) + [[0, i, i + 1] for i in range(1, n - 1)] + [[n, n + i + 1, n + i] for i in range(1, n - 1)], **k)

    def lathe(s, mat, prof, x=0, y=0, z=0, n=14, squash=1., phase=None, **k):
        """turned round an upright axis; prof: (radius, height)"""
        n = int(n * 1.7) if 7 <= n < 18 else n; a = (np.arange(n) + (.5 if phase is None else phase)) * 2 * np.pi / n; p = np.array(prof, float); m = len(p); V = np.concatenate([np.c_[x + r * np.cos(a), y + r * squash * np.sin(a), np.full(n, z + h)] for r, h in p]); i = np.arange(n); j = (i + 1) % n
        T = [np.stack([np.r_[i, j], np.r_[j, j + n], np.r_[i + n, i + n]], 1) + q * n for q in range(m - 1)]; T = [t for t in T]
        for q, up in ((0, 0), (m - 1, 1)):
            if p[q, 0] > 1e-6: T.append(np.array([[0, i, i + 1] for i in range(1, n - 1)]) + q * n)
        k['flag'] = k.get('flag', 0) | SMOOTH; return s.add(mat, V, np.concatenate(T), **k)

    def drum(s, mat, x, y, z, r, h, n=14, **k): return s.lathe(mat, [(r, 0), (r, h)], x, y, z, n, **k)

    def tube(s, mat, pts, r, n=6, **k):
        """a pipe, a branch, a cable through points; r: one width or one for each point"""
        p = np.array(pts, float); r = np.broadcast_to(np.asarray(r, float), len(p)); t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; V = []; ref = np.array([0, 0, 1.]) if abs(t[0][2]) < .9 else np.array([1., 0, 0]); a = np.arange(n) * 2 * np.pi / n
        for q, d, w in zip(p, t, r): u = np.cross(ref, d); u /= np.linalg.norm(u) + 1e-9; ref = np.cross(d, u); V.append(q + w * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * ref))
        i = np.arange(n); j = (i + 1) % n; T = [np.stack([np.r_[i, j], np.r_[j, j + n], np.r_[i + n, i + n]], 1) + q * n for q in range(len(p) - 1)] + [np.array([[0, i, i + 1] for i in range(1, n - 1)]) + q * n for q in (0, len(p) - 1)]; k['flag'] = k.get('flag', 0) | SMOOTH; return s.add(mat, np.concatenate(V), np.concatenate(T), **k)

    def rod(s, mat, a, b, r, n=6, **k): return s.tube(mat, [a, b], r, n, **k)

    def ball(s, mat, x, y, z, r, rough=0., n=10, squash=1., rnd=None, **k):
        """a lump; rough: how far it is from round"""
        n = max(10 if np.max(r) < .035 else 18, int(n * 1.4)); m = n // 2; th = np.linspace(0, np.pi, m + 1); a = np.arange(n) * 2 * np.pi / n; rr = np.broadcast_to(np.asarray(r, float), 3); V = [(0, 0, 1.)] + [(np.sin(t) * np.cos(b), np.sin(t) * np.sin(b), np.cos(t)) for q_, t in enumerate(th[1:-1]) for b in a + (q_ % 2) * np.pi / n] + [(0, 0, -1.)]; V = np.array(V)
        if rough:                                                    # lumps and dents, not corners
            g = (rnd or Chance(f'{x:.2f}{y:.2f}{z:.2f}')).r; w = g.normal(0, 1, (5, 3)); w = w / np.linalg.norm(w, axis=1, keepdims=True) * g.uniform(1.6, 4.2, (5, 1)); V = V * (1 + rough * np.sin(V @ w.T + g.uniform(0, 6.28, 5)).sum(1, keepdims=True) * .7)
        T = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
        for q in range(m - 2): T += sum([[[1 + q * n + i, 1 + (q + 1) * n + i, 1 + (q + 1) * n + (i + 1) % n], [1 + q * n + i, 1 + (q + 1) * n + (i + 1) % n, 1 + q * n + (i + 1) % n]] for i in range(n)], [])
        e = len(V) - 1; T += [[e, 1 + (m - 2) * n + (i + 1) % n, 1 + (m - 2) * n + i] for i in range(n)]; k['flag'] = k.get('flag', 0) | SMOOTH; return s.add(mat, V * rr * (1, 1, squash) + (x, y, z), T, **k)

    def cloth(s, mat, fn, nu, nv, **k):
        """a sheet: fn(u, v) with u, v from 0 to 1 gives points"""
        u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); P = np.stack(np.broadcast_arrays(*fn(u.ravel(), v.ravel())), 1); i = (np.arange(nv)[:, None] * (nu + 1) + np.arange(nu)).ravel(); k['flag'] = k.get('flag', 0) | SMOOTH; return s.add(mat, P, np.concatenate([np.stack([i, i + 1, i + nu + 2], 1), np.stack([i, i + nu + 2, i + nu + 1], 1)]), **k)

    def wall(s, mat, x0, x1, h, thick, holes=(), z0=0., low=None, flag=0, outer=None, back=True, tone=0.):
        """An upright wall along x with holes (x0, x1, z0, z1) and true thickness: front at y = 0, back at y = thick. low: (height, material) of the lower part of its front."""
        hs = [tuple(map(float, q)) for q in holes]; X = sorted({x0, x1, *[x for q in hs for x in q[:2] if x0 < x < x1]}); Z = sorted({z0, h, *[z for q in hs for z in q[2:] if z0 < z < h], *([low[0]] if low else [])}); solid = lambda x, z: not any(a < x < b and c < z < d for a, b, c, d in hs); a, b, c = s.new(), s.new(), s.new()
        for x, X_ in zip(X, X[1:]):
            for z, Z_ in zip(Z, Z[1:]):
                if not solid((x + X_) / 2, (z + Z_) / 2): continue
                dn = low and Z_ <= low[0] + 1e-6; s.plate(low[1] if dn else mat, x, z, X_, Z_, 0, part=b if dn else a, flag=flag, tone=tone, key='low' if dn else 'front')
                if back: s.quad(outer or mat, [(X_, thick, z), (x, thick, z), (x, thick, Z_), (X_, thick, Z_)], part=c, flag=flag, key='back')
        for a_, b_, c_, d_ in hs:                                      # the inside of each hole
            e = s.new()
            for q in ([(a_, 0, c_), (a_, thick, c_), (a_, thick, d_), (a_, 0, d_)], [(b_, thick, c_), (b_, 0, c_), (b_, 0, d_), (b_, thick, d_)], [(a_, 0, d_), (b_, 0, d_), (b_, thick, d_), (a_, thick, d_)], [(a_, 0, c_), (b_, 0, c_), (b_, thick, c_), (a_, thick, c_)]): s.quad(outer or mat, q, part=e, flag=flag, key='hole')
        for q in ([(x0, 0, h), (x1, 0, h), (x1, thick, h), (x0, thick, h)], [(x0, thick, z0), (x0, 0, z0), (x0, 0, h), (x0, thick, h)], [(x1, 0, z0), (x1, thick, z0), (x1, thick, h), (x1, 0, h)]): s.quad(outer or mat, q, part=c, flag=flag, key='end')

    def lamp(s, x, y, z, col='ffd49a', reach=2., down=0., power=1., shadow=True, always=False): s.lamps.append(dict(at=s.world((x, y, z)), col=rgb(col), reach=reach, down=down, power=power, shadow=shadow, always=always, thing=s.thing))

    def done(s):
        r = s.rows; many = np.array([q[0] for q in r]); first = np.r_[0, np.cumsum(many)]; [q.update(t=(int(first[q['rows'][0]]), int(first[q['rows'][1]]))) for q in s.alive]; col = lambda i, t: np.repeat(np.array([q[i] for q in r], t), many)
        return dict(V=np.concatenate(s.V), T=np.concatenate(s.T).astype('i4'), mat=col(1, 'u2'), part=col(2, 'i4'), frame=col(3, 'i4'), flag=col(4, 'u2'), tone=col(5, 'f4'), seed=col(6, 'u4'), thing=col(7, 'i4'), F=np.array(s.frames, float), mats=s.mats, things=s.things, lamps=s.lamps, alive=s.alive, spots=s.spots)
