"""A posed 3D body becomes ONE soft drawn form: trunk, shoulders, arms and trousers are joined before the first line is drawn, so no part has an end that one could see. How to use it: references/soft-renderer.md

    b = Body(data, 'ann', sizes)         data: what the stage measured (its JSON), sizes: measured(body); soft.posed() gives both
    s = figure(c, b, look, head=draw)    look: the words of cast/ANN.json. Draws in units of a picture 960 wide: put it in layer(c, 0, 0, 2) for 1920
    s.T.at((x, h)), s.joints['left']     any place on the chest (x metres to the person's left, h 0 hips to 1 pit of the neck); shoulder, elbow, wrist in the drawing
left and right are the person's own. The trunk is a form in the room, the arms are chains of balls; all become distances on a grid (soft_fields.py), are joined softly, and lit as one surface."""
import math
from functools import cached_property
import cv2, numpy as np, skia as sk
import soft_fields as F
from soft_fields import blur, capsule, floats, gauss, join
from soft_brush import LINE, alpha, bright, draw, fill, ink, layer, mixed, oval, part, path, shades, skin, tone, wash

U = 985.                                                      # so many units a metre has where a line is 3.3 wide
TALL = 1.70                                                   # everybody is brought to this height with the whole room round them; every length in metres below means such a person
SIDES = ('left', 'right')


class CannotSew(ValueError):
    """A garment this look does not know."""


def unit(v): return v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


# ---------------------------------------------------------------- the body
class Body:
    """Somebody on the stage, in the units of the drawing and in metres of a room in which they are 1.70 m tall."""

    def __init__(s, data, name, sizes):
        s.name, s.p, s.sizes, g = name, data['people'][name], sizes, sizes['tall'] / TALL
        s.Q, W, H = 960 / data['size'][0], *data['size']; s.g, s.f, s.mid = g, data['camera']['f'] * s.Q, (480., H * s.Q / 2)
        s.cam = {k: np.array(data['camera'][k], float) / (g if k == 'at' else 1) for k in ('at', 'right', 'up', 'fwd')}

    def at(s, joint): return np.array(s.p['joints'][joint][:2]) * s.Q
    def room(s, joint): return np.array(s.p['joints in the room'][joint]) / s.g
    def scale(s, z): return s.f / z
    def per_metre(s, joint): return s.f / (s.p['joints'][joint][2] / s.g)

    def see(s, P):
        """Places of the room in the drawing: x, y, and metres from the camera."""
        v = np.asarray(P, float) - s.cam['at']; z = np.maximum(v @ s.cam['fwd'], .05)
        return np.stack([s.mid[0] + s.f * (v @ s.cam['right']) / z, s.mid[1] - s.f * (v @ s.cam['up']) / z, z], -1)

    def outlines(s, part_, what='outline'): return [np.array(o) * s.Q for o in (s.p['parts'].get(part_) or {}).get(what) or [] if len(o) > 6]


# height on the trunk (0 the hips, 1 the pit of the neck), half its width, depth before and behind the middle; metres, cloth included
CHEST = np.array(((-.55, .178, .109, .113), (-.1, .173, .114, .109), (.12, .167, .121, .099), (.32, .160, .122, .094), (.55, .161, .119, .097), (.74, .162, .108, .101), (.88, .140, .084, .091), (1., .072, .053, .063)))


class Torso:
    """The trunk of a posed body as a form in the room. skin(x, h, lift): the place on its front x metres to the person's left of the middle and at height h, lift metres above the cloth.
    Collar, tie, lapels, buttons, folds are points of it, so they turn and bend with the person."""

    def __init__(s, room, see=None, rows=CHEST, more=0.):
        L, R, HL, HR = (room(j) for j in ('left shoulder', 'right shoulder', 'left hip', 'right hip')); base, neck, mid, high = (HL + HR) / 2, room('neck'), room('spine middle'), room('spine top')
        l0, l1 = unit(HL - HR), unit(.5 * unit(L - R) + .5 * unit(room('left collar bone') - room('right collar bone'))); up = unit(neck - base); f = unit(np.cross(unit(l0 + l1), up)); T = neck + f * .012 - up * .030
        h = np.array([0, np.clip((mid - base) @ up / np.linalg.norm(T - base), .2, .4), np.clip((high - base) @ up / np.linalg.norm(T - base), .5, .75), 1.]); w = np.array([4, 1, 1, 4.])[:, None]
        s.co = np.linalg.lstsq(np.stack([1 - h * 0, h, h * h], 1) * w, np.stack([base, mid + f * .058, high + f * .070, T]) * w, rcond=None)[0]
        s.l0, s.l1, s.see, s.more, s.rows, s.long, s.base, s.up = l0, l1, see, more, np.array(rows), np.linalg.norm(T - base), base, up; q = s.rows[-1, 1] * .0508 / .072 + .012; s.rows = np.concatenate([s.rows, [[1.05, q, q, q]]])      # above the pit everything lies close round the neck: a finger of air
        s.nod = unit(room('skull on neck') - neck)

    def frame(s, h):
        """Middle, left, up and forward at the heights h."""
        h = np.asarray(h, float); g = np.clip(h, 0, 1)[..., None]; V = unit(s.co[1] + 2 * s.co[2] * g); n = np.clip((h[..., None] - .90) / .12, 0, 1); V = unit(V * (1 - n) + s.nod * n)      # above the pit everything follows the neck, not the back
        C = s.co[0] + s.co[1] * g + s.co[2] * g * g + V * (h[..., None] - g) * s.long; t = g * g * (3 - 2 * g); l = s.l0 * (1 - t) + s.l1 * t; l = unit(l - V * (l * V).sum(-1, keepdims=True)); return C, l, V, np.cross(l, V)

    def size(s, h): return [np.interp(h, s.rows[:, 0], s.rows[:, i]) + s.more * np.clip((1.02 - np.asarray(h)) / .15, 0, 1) for i in (1, 2, 3)]

    def ring(s, a, h, more=0.):
        """All round: a = 0 the left side, 90 degrees the front, 180 the right side, 270 the back."""
        a, h = np.broadcast_arrays(np.radians(np.asarray(a, float)), np.asarray(h, float)); C, l, V, f = s.frame(h); w, front, back = s.size(h); x, y = np.cos(a), np.sin(a)
        p = lambda v: np.sign(v) * np.abs(v) ** .86           # a little squarer than an ellipse
        return C + l * (p(x) * (w + more))[..., None] + f * (p(y) * (np.where(y > 0, front, back) + more))[..., None]

    def skin(s, x, h, lift=0.):
        x, h = np.broadcast_arrays(np.asarray(x, float), np.asarray(h, float)); C, l, V, f = s.frame(h); w, front, _ = s.size(h); q = np.clip(np.abs(x) / w, 0, 1) ** (1 / .86)
        return C + l * x[..., None] + f * (front * np.sqrt(np.clip(1 - q * q, 0, 1)) ** .86 + lift)[..., None]

    def at(s, *pts):
        """Places (x, h) or (x, h, lift) in the units of the drawing."""
        p = np.array([(*q, 0.)[:3] for q in pts]); return s.see(s.skin(p[:, 0], p[:, 1], p[:, 2]))[:, :2]


def measured(b, joints, parts):
    """How thick this body is, from its skin at rest: rows of the trunk like CHEST, arm, thigh, shin and neck; metres of a person of 1.70 m, cloth included.
    b: body.Body of the stage, joints: stage.JOINTS, parts: body.PARTS. A slim woman, a heavy man and a child of 6 each get their own form."""
    g = b.H / TALL; own = np.full(len(b.V), -1)
    for f, p in zip(b.faces, b.face_part): own[f] = p
    room = lambda j: np.array(b.J[joints[j]]) / g; V = b.V / g; is_ = lambda *n: np.isin(own, [parts.index(x) for x in n])

    def limb(ids, a, e, ts):
        A, d = room(a), room(e) - room(a); L = np.linalg.norm(d); q = V[ids] - A; t, r = q @ d / L / L, np.linalg.norm(q - np.outer(q @ d / L, d / L), axis=1); near = [r[np.abs(t - x) < .06] for x in ts]
        return [float(np.median(v)) if len(v) else np.nan for v in near]
    mid, low = limb(is_('upper arm.L'), 'left shoulder', 'left elbow', (.55, .84)); fore, wrist = limb(is_('forearm.L'), 'left elbow', 'left wrist', (.26, .95)); mid, low = (v if v == v else fore * 1.05 for v in (mid, low))
    m = mid + .003; arm = (m * 1.03, m * 1.16, m, low * .93, fore * .97, wrist + .005)
    thigh, shin = limb(is_('thigh.L'), 'left hip', 'left knee', (.15, .5, .9)), limb(is_('shin.L'), 'left knee', 'left ankle', (.3, .7))
    neck = np.nanmedian(limb(is_('neck'), 'neck', 'skull on neck', (.35, .5, .65)))
    T = Torso(room); Q = V[is_('torso', 'hips', 'thigh.L', 'thigh.R')]; h = (Q - T.base) @ T.up / T.long; C, l, _, f = T.frame(h); x, y = ((Q - C) * l).sum(1), ((Q - C) * f).sum(1); S = abs((room('left shoulder') - room('right shoulder')) @ T.l1) / 2; rows = CHEST.copy()
    for i, (h0, w, a, z) in enumerate(CHEST):
        on = np.abs(h - h0) < .05
        if on.sum() < 6: continue
        wide = np.quantile(np.abs(x[on]), .97) + .006
        if h0 > .7: wide = min(wide, {.74: .67, .88: .575}.get(h0, .30) * S)      # there the arms begin; at rest the body holds them out, so its shoulders are broader than in a pose
        c = on & (np.abs(x) < .75 * wide); rows[i, 1:] = wide, max(.02, np.quantile(y[c], .98) + .006), max(.02, np.quantile(-y[c], .98) + .006)
    rows[0, 1:] = rows[1, 1:] * (1.02, .98, 1.); rows[-1, 1:] = CHEST[-1, 1:] * neck / .0508
    return dict(tall=float(b.H), rows=rows.round(4).tolist(), arm=arm, thigh=thigh, shin=shin, neck=float(neck))


# ---------------------------------------------------------------- a grid of distances over a piece of the picture
class Grid:
    def __init__(s, lo, hi, step): s.o, s.step = np.array(lo, float), float(step); w, h = ((np.array(hi) - lo) / step).astype(int); s.size = max(8, int(h)), max(8, int(w))

    @cached_property
    def P(s): h, w = s.size; return np.stack(np.meshgrid(np.arange(w), np.arange(h)), -1) * s.step + s.o      # the place of every point

    @property
    def c(s): return *map(float, s.o), s.step, *s.size[::-1]                                                # the grid as C wants it

    def box(s, balls):
        """The part of the grid in which these balls lie, as slices."""
        a, (h, w) = np.array(balls), s.size; lo, hi = ((a[:, :2] - a[:, 2:] - s.o) / s.step).min(0) - 4, ((a[:, :2] + a[:, 2:] - s.o) / s.step).max(0) + 5
        return slice(int(np.clip(lo[1], 0, h)), int(np.clip(hi[1], 0, h))), slice(int(np.clip(lo[0], 0, w)), int(np.clip(hi[0], 0, w)))

    def lines(s, d, least=40):
        """The outlines of d < 0, on the line itself, not on the grid."""
        out, w = [], np.exp(-np.arange(-6, 7) ** 2 / 14.)
        for q in cv2.findContours((d < 0).astype('u1'), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
            q = q[:, 0].astype(int)
            if len(q) < least: continue
            z, g = d[q[:, 1], q[:, 0]], np.stack(s.slope(d, q), 1); p = q - g * (z / np.maximum(.05, (g ** 2).sum(1)))[:, None]
            out.append(np.stack([np.convolve(np.r_[p[-6:, i], p[:, i], p[:6, i]], w / w.sum(), 'valid') for i in (0, 1)], 1) * s.step + s.o)
        return out

    def slope(s, d, i):
        x, y, h, w = i[:, 0], i[:, 1], *d.shape; r, l, u, o = np.minimum(x + 1, w - 1), np.maximum(x - 1, 0), np.minimum(y + 1, h - 1), np.maximum(y - 1, 0)
        return ((d[y, r] - d[y, l]) / (r - l)).astype(d.dtype), ((d[u, x] - d[o, x]) / (u - o)).astype(d.dtype)

    def flat(s, *runs):
        """The distances to closed lines of points."""
        m = np.zeros(s.size, 'u1'); [cv2.fillPoly(m, [np.round((np.array(p) - s.o) / s.step * 16).astype('i4')], 1, shift=4) for p in runs]; return s.away(m)

    def away(s, m): f = lambda x: cv2.distanceTransform(x, cv2.DIST_L2, 5).astype('f4'); return (f(1 - m) - f(m)) * s.step
    def near(s, d, p): return np.clip(((p - s.o) / s.step).round().astype(int), 0, np.array(d.shape[::-1]) - 1)
    def read(s, d, p): i = s.near(d, p); return d[i[:, 1], i[:, 0]]


def run(p, closed=False, every=9, n=2):
    """One smooth line through points that lie close together, as points again."""
    q = p[::every] if len(p) > 3 * every else p[::max(1, len(p) // 3)]; t = (np.arange(1, n + 1) / n)[:, None, None]
    if closed: a, m, e = (np.roll(q, 1, 0) + q) / 2, q, (q + np.roll(q, -1, 0)) / 2
    else:
        q = np.concatenate([q, p[-1:]]); h = (q[1:] + q[:-1]) / 2
        if len(q) < 3: return q
        a, m, e = np.concatenate([q[:1], h[1:-1]]), q[1:-1], h[1:]
    o = (a * (1 - t) ** 2 + 2 * m * t * (1 - t) + e * t * t).transpose(1, 0, 2).reshape(-1, 2); return np.concatenate([o[-1:], o] if closed else [a[:1], o, q[-1:]])


def form(lines, every=5):
    p = sk.Path()
    for q in lines: p.addPoly(list(map(tuple, run(q, True, every, 3).tolist())), True)
    return p


def strokes(c, p, keep, w, col=LINE, least=16):
    """The parts of a closed line where keep is true."""
    if np.all(keep): return ink(c, path_ring(p), w, col)
    n = int(np.argmin(keep)); p, keep = np.roll(p, -n, 0), np.roll(keep, -n); e = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0]))
    for a, b in zip(e[::2], e[1::2]):
        if b - a > least: ink(c, run(p[a:b]), w, col)


def path_ring(p): q = sk.Path(); q.addPoly(list(map(tuple, run(p, True).tolist())), True); return q


def curve(p, n=14):
    """A smooth line through places, as close points."""
    p = np.asarray(p, float)
    if len(p) < 3: return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n)[:, None]
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]]); t = np.linspace(0, 1, n, endpoint=False)[:, None]
    return np.concatenate([*(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3) for a, b, c, d in zip(q, q[1:], q[2:], q[3:])), p[-1:]])


def way(*runs): return np.concatenate([curve(r) for r in runs])      # one line from several smooth runs, with a corner wherever two of them meet


# ---------------------------------------------------------------- the parts of the form
class Limb:
    """A chain of balls in the room: its field in the picture, how far away its surface is, which way it looks, how far along we are."""

    def __init__(s, sh, b, P, r, soft):
        q = b.see(np.array(P)); g = b.scale(q[:, 2]); s.balls = balls = [np.r_[p[:2], x * k] for p, x, k in zip(q, r, g)]; L = F.lib()
        if L:                                                 # further than .15 m from the limb one value stands for a whole cell: "far away" is all that anybody asks there
            s.sh, s.packed, s.far, s.d = sh, np.r_[len(balls), soft, np.ravel(balls), g, q[:, 2]], .15 * float(g.max()) + 10, np.empty(sh.size)
            if L.soft_limb(*sh.c, 0, 0, s.packed.ctypes.data, s.far, s.d.ctypes.data, None, None) == 0: return
        s.d = s.z = None
        for i, (a, e) in enumerate(zip(balls, balls[1:])):
            d, t = capsule(sh.P, a, e); R = a[2] + (e[2] - a[2]) * t; k = g[i] + (g[i + 1] - g[i]) * t; off = sh.P - (a[:2] + t[..., None] * (e[:2] - a[:2])); u = np.clip(np.linalg.norm(off, axis=-1) / R, 0, 1)
            z = q[i, 2] + (q[i + 1, 2] - q[i, 2]) * t - np.sqrt(1 - u * u) * R / k; n = np.stack([off[..., 0] / R, off[..., 1] / R, -np.sqrt(1 - u * u)], -1)
            if s.d is None: s.d, s.z, s.n, s.t = d, z, n, t + i
            else: m = np.clip(.5 + .5 * (d - s.d) / soft, 0, 1); s.t = np.where(d < s.d, t + i, s.t); s.z, s.n = s.z * m + z * (1 - m), s.n * m[..., None] + n * (1 - m)[..., None]; s.d = join(s.d, d, soft)

    def __getattr__(s, name):
        """z (how far away) and t (how far along): two large fields that few drawings need, worked out when somebody asks."""
        if name not in ('z', 't') or 'packed' not in s.__dict__: raise AttributeError(name)
        s.z, s.t = s.piece((slice(0, s.d.shape[0]), slice(0, s.d.shape[1]))); return s.__dict__[name]

    def piece(s, i):
        """z and t only in a part of the grid (Grid.box)."""
        if 'z' in s.__dict__: return s.z[i], s.t[i]
        size = i[0].stop - i[0].start, i[1].stop - i[1].start; z, t = np.empty(size), np.empty(size); F.lib().soft_limb(*s.sh.c[:3], *size[::-1], i[1].start, i[0].start, s.packed.ctypes.data, s.far, None, z.ctypes.data, t.ctypes.data); return z, t

    def at(s, i):
        """d, z and t only at the points i of the grid."""
        if 'z' in s.__dict__: return tuple(v[i[:, 1], i[:, 0]] for v in (s.d, s.z, s.t))
        i = np.ascontiguousarray(i, 'i8'); o = np.empty((3, len(i))); F.lib().soft_points(*s.sh.c[:3], s.packed.ctypes.data, i.ctypes.data, len(i), o.ctypes.data); return o


class Barrel:
    """A stack of rings in the room (the trunk, the seat of the trousers), put into the picture: its field, its distance, its directions."""

    def __init__(s, sh, b, T, low, high, n=46):
        a, h = np.arange(0, 360, 7.5)[None], np.linspace(low, high, n)[:, None]; P = T.ring(a, h); rings = b.see(P); px = lambda p: np.round((p - sh.o) / sh.step * 16).astype('i4'); m = np.zeros(sh.size, 'u1')
        for u, e in zip(rings, rings[1:]): cv2.fillConvexPoly(m, cv2.convexHull(px(np.concatenate([u[:, :2], e[:, :2]]))), 1, shift=4)
        N = unit(np.cross(np.roll(P, -1, 1) - np.roll(P, 1, 1), np.gradient(P, axis=0))); N = N * np.sign((N * (P - P.mean(1, keepdims=True))).sum(-1, keepdims=True)); N = np.stack([N @ b.cam['right'], -(N @ b.cam['up']), N @ b.cam['fwd']], -1)
        z = np.zeros((*sh.size, 4), 'f4'); four = lambda a: np.stack([a[:-1], np.roll(a, -1, 1)[:-1], np.roll(a, -1, 1)[1:], a[1:]], 2); mean = lambda a: four(a).mean(2)      # the corners of every small face
        v = np.concatenate([mean(N), mean(rings[..., 2:])], -1).reshape(-1, 4); corners, front = px(four(rings[..., :2])).reshape(-1, 4, 2), v[:, 2] < 0
        for i in np.lexsort((-rings[:-1, :, 2].ravel(), front)):                          # those behind first, and the far ones first
            if front[i] or v[i, 2] < .3: cv2.fillConvexPoly(z, corners[i], v[i].tolist(), shift=4)
        k = b.scale(float(np.median(rings[..., 2]))); has = (z[..., 3] > 0).astype('f4'); r = .016 * k / sh.step; w = blur(has, r, True) + 1e-3; z = [blur(z[..., i] * has, r, True) / w for i in range(4)]
        s.d, s.n, s.z = blur(sh.away(m), .008 * k / sh.step), np.stack(z[:3], -1), z[3]


def lit(sh, k, L, parts, dim=(), within=None):
    """How much light falls on the joined parts: ONE surface, so its shadow has no border where two parts meet. dim: limbs under which a shadow begins (in a point, not in a bulb). within: 7 units outside of this field all is 1."""
    if lib := F.lib():
        T, g, C_ = next(p for p in parts if not hasattr(p, 'packed')) if any(not hasattr(p, 'packed') for p in parts) else None, gauss(max(.3, float(.011 * k / sh.step))), np.ascontiguousarray
        limb = [getattr(p, 'packed', None) for p in parts]; dark = np.array([any(p is u for u in dim) for p in parts], 'i4'); at = np.array([0 if p is None else p.ctypes.data for p in limb], 'u8')
        d, z, n = (C_(v, 'f4') for v in (T.d, T.z, T.n)) if T is not None else (np.zeros(1, 'f4'),) * 3; L_, within = C_(L, float), None if within is None else C_(within, float); where = None if within is None else within.ctypes.data
        f, inside, o = np.empty((4, *sh.size), 'f4'), np.empty(sh.size, 'u1'), np.empty(sh.size)
        if (len(g) > 6 and lib.soft_looks(*sh.c, len(parts), at.ctypes.data, dark.ctypes.data, d.ctypes.data, z.ctypes.data, n.ctypes.data, .030 * k, .01 * k, len(g) // 2, where, 7., f.ctypes.data, inside.ctypes.data) == 0
                and lib.soft_shine(f.ctypes.data, *sh.c[3:], L_.ctypes.data, int(dark.any()), g.ctypes.data, len(g) // 2, where, 7., o.ctypes.data) == 0): return o
    w = n = lum = 0.; near = np.min([np.where(p.d < 0, p.z, 9e9) for p in parts], 0)
    look = lambda p: p.n if 'n' in p.__dict__ else _look(sh, p)
    for p in parts:
        v = np.clip(.5 - p.d / (.030 * k), 0, 1) * np.exp(-np.clip(p.z - near, 0, .5) / .022); v = np.where(near > 1e9, np.exp(-np.clip(p.d, 0, 1e3) / (.01 * k)), v) + 1e-6; w, n = w + v, n + look(p) * v[..., None]
        if any(p is u for u in dim): lum = lum + v * .85 * np.clip(1 - p.t / 3.6, 0, 1)
    n = n / w[..., None]; n = np.stack([blur(n[..., i], .011 * k / sh.step) for i in range(3)], -1); n = (unit(n) * L).sum(-1)
    return np.minimum(n + blur(np.where(near < 1e9, lum / w, 0), .011 * k / sh.step), 1.)


def _look(sh, p):
    """Which way a packed limb looks (only for a drawing so small that the C blur does not take it)."""
    n = out = None; g = p.packed[2 + 3 * len(p.balls):]
    for a, e in zip(p.balls, p.balls[1:]):
        d, t = capsule(sh.P, a, e); R = a[2] + (e[2] - a[2]) * t; off = (sh.P - (a[:2] + t[..., None] * (e[:2] - a[:2]))) / R[..., None]; u = np.clip(np.linalg.norm(off, axis=-1), 0, 1); v = np.dstack([off, -np.sqrt(1 - u * u)])
        if n is None: n, out = d, v
        else: m = np.clip(.5 + .5 * (d - n) / p.packed[1], 0, 1); out = out * m[..., None] + v * (1 - m)[..., None]; n = join(n, d, p.packed[1])
    return out


def toned(c, s, d, q, lum, dark, light, k, short=None):
    """Cloth: one flat colour, one flat shadow whose edge comes out of the form, and a line of light that runs over shoulder and arm in one stroke."""
    shape = form(s.lines(d))
    if shape.isEmpty(): return shape
    draw(c, shape, wash(q['main'], 1.02))
    with layer(c, clipper=shape):
        for p in s.lines(np.maximum(lum - dark, d - 6), 70):
            if cv2.contourArea(p.astype('f4')) >= (.052 * k) ** 2: draw(c, form([p], 7), wash(q['shade'], .69))
        for p in s.lines(d + .019 * k):
            i = s.near(d, p); a, b = s.slope(blur(d, .012 * k / s.step, at=i), i); t = -(a * light[0] + b * light[1]) / np.maximum(.1, np.hypot(a, b)) / math.hypot(*light)
            strokes(c, p, (t > .80) & (s.read(lum, p) > dark + .1) & (True if short is None else short(i) if callable(short) else s.read(short, p) > .5), max(2, .0075 * k), q['light'], int(.10 * k / s.step))
    return shape


# ---------------------------------------------------------------- trunk, shoulders and arms as one
ALONG = (.10, .24, .38, .52, .68, .84)                        # where the upper arm has a ball between shoulder and elbow


class Figure:
    """Everything about one drawn body: fields, joints, edges. figure() makes and draws it."""

    def __init__(s, b, more=0., low=.075, legs=False, room=(-160, -120, 1120, 700), stop=None):
        """more: how far the cloth stands off the body, low: height on the trunk where the garment ends. stop(s, side): does this sleeve end under a cuff?"""
        s.b, s.T, s.low = b, Torso(b.room, b.see, b.sizes['rows'], more), low; s.J = {q: tuple(b.room(f'{q} {j}') for j in ('shoulder', 'elbow', 'wrist')) for q in SIDES}
        s.r = r = [x + more * .6 for x in b.sizes['arm']]; k = s.k = b.scale(b.see(b.room('neck')[None])[0, 2]); neck, side, up, _ = s.T.frame(1.)
        ends = np.concatenate([b.see(s.T.ring(np.arange(0, 360, 15)[None], np.linspace(low, 1., 12)[:, None])).reshape(-1, 3), *[b.see(np.array(v)) for v in s.J.values()]])[:, :2]
        lo, hi = np.maximum(ends.min(0) - .09 * k, room[:2]), np.minimum(ends.max(0) + .09 * k, room[2:]); s.sh = sh = Grid(lo, hi, max(.5, math.sqrt(max(1., (hi - lo).prod()) / 7e5)))
        s.trunk = Barrel(sh, b, s.T, low, 1.); s.up, s.fore, s.trap = {}, {}, {}
        for q, sg in zip(SIDES, (1, -1)):
            S, E, W = s.J[q]; soft = .004 * k                 # the balls lie close together: a softer join would make the arm thicker than it is
            o = S - side * sg * .004 - up * .006              # the round of the shoulder: a small cap, its outside where the joint has it
            a, f = unit(E - S), unit(W - E); bend = float(np.linalg.norm(np.cross(a, f))); crook = unit(f - a * (a @ f)) if bend > .1 else side * 0      # from the bone of the elbow to its bend: there lies the biceps, opposite the triceps
            t = np.array(ALONG); belly = np.exp(-((t - .50) / .20) ** 2)[:, None] * .0050 - np.exp(-((t - .30) / .16) ** 2)[:, None] * .0030; mid = S + (E - S) * t[:, None] + crook * belly
            s.up[q] = Limb(sh, b, [o, *mid, E], [r[0] + .006, *np.interp(ALONG, (0, .24, .52, .84, 1), (r[0] + .005, r[1], r[2], r[3], r[3] - .001)), r[3] - .001], soft)
            s.fore[q] = Limb(sh, b, [E - crook * .006, E + (W - E) * .26 - crook * .002, E + (W - E) * .52, W], [r[3] - .004, r[4], (r[4] + r[5]) / 2 + .002, r[5]], soft)
            if stop and stop(s, q):                           # beside a cuff that is no wider than the sleeve its round end would look out
                e, w = b.see(np.array([E, W]))[:, :2]; u = unit(w - e); n = _unit_of(s, q); x, y = (sh.P - w) @ np.array([-u[1], u[0]]) / n, (w - sh.P) @ u / n; s.fore[q].d = np.maximum(s.fore[q].d, n * (9. + _bow(s, q) * np.sqrt(np.clip(1 - (x / 26.6) ** 2, 0, 1)) - y))
            s.trap[q] = Limb(sh, b, [neck + side * sg * .034 + up * .004, o], [.044, r[0] + .005], soft)
        s.joints = {z: tuple(b.see(np.array(v))[:, :2]) for z, v in s.J.items()}; s.join()

    def join(s):
        k = s.k; d = s.trunk.d
        for q in SIDES: d = join(d, s.trap[q].d, .010 * k)
        s.body = d
        for q in SIDES: d = join(d, s.up[q].d, s.soft(q))     # soft at the armpit only: on top both have the same round
        s.span = {q: s.spans(q) for q in SIDES}
        for q in SIDES:                                       # the cloth of the back, from the shoulder to the belt
            if s.span[q] is not None: d, s.body = join(d, s.span[q], .035 * k), join(s.body, s.span[q], .035 * k)
        s.cross = {q: bool(s.across(q)) for q in SIDES}; s.front = {q: s.cross[q] or bool(s.before(q)) for q in SIDES}
        for q in SIDES:
            if not s.front[q]: u = s.up[q].balls[-1]; d = join(d, s.fore[q].d, k * (.006 + .016 * np.clip(1.6 - np.linalg.norm(s.sh.P - u[:2], axis=-1) / (.07 * k), 0, 1)))      # soft in the bend of the elbow; below it cloth only touches cloth
        s.d = d

    def soft(s, q):
        """How softly the arm runs into the trunk, all over the picture."""
        k, sh, at = s.k, s.sh, s.pit(q)
        if L := F.lib(): o = np.empty(sh.size); L.soft_pit(*sh.c, *map(float, at), .09 * k, k, .042 * s.lifts(q), o.ctypes.data); return o
        return k * (.0005 + .042 * s.lifts(q) * np.clip(1.4 - np.linalg.norm(sh.P - at, axis=-1) / (.09 * k), 0, 1) ** 1.5)

    def spans(s, q):
        """An arm that goes across the chest or up leaves a hollow behind the shoulder. A shirt does not follow it: it spans from the back of the shoulder to the ribs and on to the belt. None if the arm does not leave it free."""
        b, sh, k = s.b, s.sh, s.k; S, E = (b.see(v[None])[0, :2] for v in s.J[q][:2]); h = np.linspace(max(.10, s.low + .02), .92, 24); rings = b.see(s.T.ring(np.arange(0, 360, 7.5)[None], h[:, None]))[..., :2]
        sg = 1 if S[0] > b.see(s.T.frame(.95)[0][None])[0, 0] else -1; go = unit(E - S)
        if go[0] * sg > .10 or go[1] > .97: return None       # it hangs, or goes out on this side: there the armpit is
        edge = rings[np.arange(len(h)), (rings[..., 0] * sg).argmax(1)]; x, y, r = s.up[q].balls[0]; a = np.radians(np.arange(0, 360, 15)); cap = np.stack([x + r * np.cos(a), y + r * np.sin(a)], 1)
        hull = cv2.convexHull(np.concatenate([edge, cap, edge - (sg * .05 * k, 0)]).astype('f4'))[:, 0]; m = np.zeros(sh.size, 'u1'); cv2.fillConvexPoly(m, np.round((hull - sh.o) / sh.step * 16).astype('i4'), 1, shift=4)
        return blur(sh.away(m), .012 * k / sh.step)

    def across(s, q):
        """Does the upper arm itself lie before the chest? Then the whole arm is a layer of its own that only grows out of the shoulder."""
        u = s.up[q]; i = s.sh.box(u.balls); z, t = u.piece(i); m = (u.d[i] < -.004 * s.k) & (t > 3.5)
        return m.any() and (m & (s.trunk.d[i] < -.01 * s.k) & (z < s.trunk.z[i] - .03)).sum() > .5 * m.sum()

    def before(s, q):
        """Does the forearm lie before the trunk or before its own upper arm?"""
        f = s.fore[q]; i = s.sh.box(f.balls); z, t = f.piece(i); m = (f.d[i] < -.008 * s.k) & (t > .35); t = m & (s.trunk.d[i] < 0) & (z < s.trunk.z[i] - .01); u = m & (s.up[q].d[i] < 0) & (z < s.up[q].piece(i)[0] - .02)
        return m.any() and max(t.sum(), u.sum()) > .12 * m.sum()

    def arm(s, q): u, f = s.up[q], s.fore[q]; return join(u.d, f.d, .012 * s.k), np.where(u.d < f.d, u.z, f.z)

    def lifts(s, q):
        """0: the arm hangs, 1: it is held out or forward."""
        S, E, _ = s.J[q]; _, l, V, f = s.T.frame(.85); a = unit(E - S); return float(np.clip(.95 + .95 * (a @ V) + .15 * (a @ f), 0, 1))

    def pit(s, q, room=False):
        """The armpit: where the chest runs into the arm."""
        S, E, _ = s.J[q]; _, l, V, f = s.T.frame(.86); sg = 1 if q == 'left' else -1; P = S - V * .058 - l * sg * .050 + f * .020 + unit(E - S) * .030; return P if room else s.b.see(P[None])[0, :2]


def _cover(sh, arms, trunk):
    """How near the arms are that lie before the trunk."""
    if (L := F.lib()) and all(hasattr(p, 'packed') for p in arms):
        o, trunk, at = np.empty(sh.size, 'f4'), np.ascontiguousarray(trunk, 'f4'), np.array([p.packed.ctypes.data for p in arms], 'u8')
        if L.soft_cover(*sh.c, len(arms), at.ctypes.data, max(p.far for p in arms), trunk.ctypes.data, o.ctypes.data) == 0: return o
    return np.min([np.where(p.z < trunk - .012, p.d, 99.) for p in arms], 0)


def _edges(c, s, z, lw, crease):
    """The lines inside the outline: an arm before the chest, the chest before an arm. They run out before the armpit; nothing crosses the shoulder."""
    sh, k = s.sh, s.k; S, E, _ = s.joints[z]; pit = s.pit(z); u, t, f = s.up[z], s.trunk, s.fore[z]; i = sh.box(u.balls); uz, ut = u.piece(i); over = (u.d[i] < -2) & (t.d[i] < -2) & (ut > 1.)      # which of the two is nearer to us where they cover each other
    front = not over.any() or np.mean((uz - t.z[i])[over]) < .004; go = unit(E - S); whole = u.d if s.front[z] else join(u.d, f.d, .02 * k); corner = None
    for p in sh.lines(s.d):                                   # where the outline turns round in the armpit
        q = p[np.linalg.norm(p - pit, axis=1) < .11 * k]
        if len(q): q = q[(q @ go).argmin()]; corner = q if corner is None or q @ go < corner @ go else corner
    low = []                                                  # the inner edge of a forearm that lies on the trunk, whether its upper arm does or not
    for p in sh.lines(f.d) if not s.front[z] else ():
        fd, fz, ft = f.at(sh.near(s.d, p)); td = sh.read(t.d, p); low += [r if (r[-1] - r[0]) @ go > 0 else r[::-1] for r in pieces(p, (sh.read(s.d, p) < -.05) & (td < .008 * k) & ((td > -.014 * k) | (fz < sh.read(t.z, p) - .008)) & (ft > .12))]      # where they only touch, the sleeve has the line
    for p in sh.lines(whole if front else s.body):
        below = (p - pit) @ go > -.004 * k; (ud, uz, ut), (fd, fz, _) = (v.at(sh.near(s.d, p)) for v in (u, f))
        ok = (sh.read(s.d, p) < -.05) & ((ud < fd + .010 * k) if not s.front[z] else (fd > -.6)) if front else (np.minimum(ud, fd) < -.6) & ((ud < 0) | (np.where(ud < fd, uz, fz) > sh.read(t.z, p)))
        v = unit(np.roll(p, -8, 0) - np.roll(p, 8, 0)); ok &= below & (ut > .2) & (np.abs(v @ go) > .72)      # it runs along the arm, never across it
        if corner is not None and ok.any():                   # it grows out of the corner of the outline, without a gap
            i = np.flatnonzero(ok); m = i[np.linalg.norm(p[i] - corner, axis=1).argmin()]
            if .5 < np.linalg.norm(p[m] - corner) < .05 * k: e = unit(corner - p[m]); ink(c, run(np.array([p[m] - e * .012 * k, p[m], corner + e * .004 * k])), lw * .55, crease)
            soft = ok & (np.linalg.norm(p - corner, axis=1) < .10 * k); strokes(c, p, soft, lw * .55, crease); ok &= ~soft      # where there is air between arm and trunk the cloth only folds: a thin line, no spike
        for r in pieces(p, ok):                               # its lower end runs on: into the edge of a forearm that comes to the front there, or to the corner where arm and trunk part
            r = r if (r[-1] - r[0]) @ go > 0 else r[::-1]; e = r[-1]; far = [np.linalg.norm(v[0] - e) for v in low]
            if far and min(far) < .14 * k:
                v, r = low.pop(int(np.argmin(far))), r[:-max(1, len(r) // 8)]; v = v[(v - r[-1]) @ go > .035 * k]; r = np.concatenate([r, v])      # never back up: that makes a hook
            elif not s.front[z] and sh.read(s.d, e[None])[0] < -.6:
                near = np.concatenate(sh.lines(s.d)); v = near - e; far = np.linalg.norm(v, axis=1); both = np.maximum(sh.read(t.d, near), np.minimum(sh.read(u.d, near), sh.read(f.d, near))); fit = (far < .10 * k) & (v @ go > .5 * far) & (both < .014 * k)
                if fit.any(): q = near[fit][far[fit].argmin()]; r = np.concatenate([r[:-max(1, len(r) // 12)], e + (q - e) * np.linspace(.2, 1, 12)[:, None]])
            ink(c, run(r), lw)
    for r in low:
        if np.linalg.norm(r[-1] - r[0]) > .07 * k: ink(c, run(r), lw)


def pieces(p, keep, least=16):
    """The parts of a closed line where keep is true, as lines of points."""
    if np.all(keep) or not np.any(keep): return [p] if np.all(keep) else []
    n = int(np.argmin(keep)); p, keep = np.roll(p, -n, 0), np.roll(keep, -n); e = np.flatnonzero(np.diff(np.r_[0, keep.astype(int), 0])); return [p[a:b] for a, b in zip(e[::2], e[1::2]) if b - a > least]


def _wedge(c, p, w, col, line=None, lw=1.):
    """A fold: deep at its beginning and running out to nothing, with a thin line along its upper edge."""
    p = curve(p); n = unit(np.gradient(p, axis=0)); n = np.stack([-n[:, 1], n[:, 0]], 1); n = n * (1 if n[:, 1].mean() > 0 else -1); t = np.linspace(0, 1, len(p))[:, None]
    draw(c, np.concatenate([p, (p + n * w * np.sin(np.pi * np.clip(t * .8 + .2, 0, 1)) ** .8)[::-1]]), wash(col, .69))
    if line: ink(c, p[:int(len(p) * .86)], lw, line)


def _folds(c, s, q, crease, lw):
    """Pulls from each armpit: to the breastbone and down the ribs. The higher the arm, the longer."""
    k, T = s.k, s.T
    if any(s.cross.values()): return                          # the arm before the chest covers them
    for z, sg in zip(SIDES, (1, -1)):
        S, E, _ = s.J[z]; lift = s.lifts(z); pit = s.pit(z); there = T.at((sg * .075, .66))[0]
        if abs(pit[0] - T.at((0, .7))[0, 0]) < .085 * k: continue      # seen from the side there is no room for it
        if any(np.linalg.norm(s.b.at(f'{q_} {j}') - there) < .15 * k for q_ in SIDES if s.front[q_] for j in ('wrist', 'middle 2')): continue      # a hand lies on it
        go = unit(s.b.see(E[None])[0, :2] - s.b.see(S[None])[0, :2]); C, _, u, _ = T.frame(.7); h0 = .7 + (s.pit(z, True) - C) @ u / T.long      # how high on the trunk the armpit is now
        w = np.interp(.7, T.rows[:, 0], T.rows[:, 1]) / .162; to = lambda start, *v: np.concatenate([[start], T.at(*[(sg * x * w, h0 + h) for x, h in v])]); inn = unit(s.b.see(C[None])[0, :2] - pit); pull = lift + .35 * np.clip((s.J[z][2] - E)[2] / .12, 0, 1)
        if s.w['outer'] and s.w['outer'] != 'uniform': pull > .1 and _wedge(c, to(pit, (.146, -.030), (.136, -.075), (.130, -.120))[1:], (.004 + .003 * lift) * k, q['shade'], crease, lw * .45)      # the lapels cover the rest
        elif pull > .2:                                       # the arm pulls: a long fold from the armpit across the chest, sagging a little, a shorter one under it
            for start, *v in (((.128, -.012), (.100, -.036), (.070, -.040 + .02 * lift), (.034, -.018 + .04 * lift), .006 + .007 * lift, .5), ((.132, -.075), (.112, -.110), (.090, -.132), (.062, -.142 + .02 * lift), .005 + .005 * lift, .42)):
                _wedge(c, to(pit, start, *v[:3])[1:], v[3] * k, q['shade'], crease, lw * v[4])      # all of it lies on the chest: it cannot hook round the armpit
        else: _wedge(c, to(pit + inn * .008 * k + go * .014 * k, (.116, -.080), (.096, -.150), (.066, -.215)), .007 * k, q['shade'], crease, lw * .45)      # it hangs: the cloth falls slantwise to the belly


def _crook(c, joints, r, crease, lw, k):
    """Cloth that gathers in the bend of an elbow or a knee."""
    S, E, H = joints; u, v = unit(E - S), unit(H - E); x = u[0] * v[1] - u[1] * v[0]
    if np.hypot(*(H - E)) < .08 * k: return
    if abs(x) < .22:                                          # nearly straight: two short creases across the inner side
        n = np.array([u[1], -u[0]]) * (-1 if x > 0 else 1)
        for o, l in ((-.30, 1.05), (.35, .80)): i = E + u * r * o + n * r * .88; e = i - n * r * l + u * r * .42; ink(c, curve([i, (i + e) / 2 + u * r * .12, e]), lw * .55, crease)
        return
    t, o = unit(v - u), unit(u + v)
    for a, l, w in ((-.42, 1.15, -.10), (.30, .85, .30)): i = E + t * r * .86 + o * r * a; e = i - t * r * l + o * r * w; ink(c, curve([i, (i + e) / 2 + o * r * (.09 if a < 0 else .05), e]), lw * .55, crease)


# ---------------------------------------------------------------- hands and feet: the stage's own, inked
HAND = ('hand', 'thumb', 'index', 'middle', 'ring', 'little')


def even(p, r=1.2):
    """A closed outline of the stage without its steps: close points, rounded over r units."""
    p = np.asarray(p, float); e = np.r_[p, p[:1]]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; n = max(24, int(t[-1] / .5)); q = np.stack([np.interp(np.linspace(0, t[-1], n, endpoint=False), t, e[:, i]) for i in (0, 1)], 1)
    m = min(9, n - 1); g = np.exp(-np.arange(-m, m + 1) ** 2 / 2 / (r * 2) ** 2); return np.stack([np.convolve(np.r_[q[-m:, i], q[:, i], q[:m, i]], g / g.sum(), 'valid') for i in (0, 1)], 1)


def hand(c, b, z, colours, lw=None):
    """The hand of the pose, inked: outlines and shadow of palm and fingers from the stage. False if the pose hides it."""
    k, w = b.per_metre(f'{z} wrist'), b.at(f'{z} wrist'); fine = min(1., .45 + k / 1400); P = {n: [even(o - w, fine) for o in b.outlines(f'{z} {n}') if len(o) > 12] for n in HAND}
    if not any(P.values()): return False
    every = np.concatenate([o for v in P.values() for o in v]); lo, g = every.min(0) - 4, 4. * U / k * min(1., k / 300); size = np.ceil((every.max(0) + 4 - lo) * g).astype(int)[::-1]      # g: points of the masks for each unit

    def mask(loops): m = np.zeros(size, 'u1'); [cv2.fillPoly(m, [np.round((o - lo) * g).astype('i4')], 1) for o in loops]; return m
    m = {n: mask(P[n]) for n in HAND}; r = max(3, int(.004 * k * g)) | 1; whole = cv2.morphologyEx(np.max(list(m.values()), 0), cv2.MORPH_CLOSE, np.ones((r, r), 'u1')); dark = mask([o - w for n in HAND for o in b.outlines(f'{z} {n}', 'shadow')])
    dark = cv2.morphologyEx(cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((2 * r + 1, 2 * r + 1), 'u1')), cv2.MORPH_OPEN, np.ones((r, r), 'u1')); rings = lambda a, s_=fine: [even(o[:, 0] / g + lo, s_) for o in cv2.findContours(a, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(o) > 6 * r]
    d = {n: cv2.distanceTransform(1 - m[n], cv2.DIST_L2, 5) / g for n in HAND}; inner = cv2.distanceTransform(whole, cv2.DIST_L2, 5) / g; lw = lw or max(1.5, 3.3 * (k / U) ** .6); outer = rings(whole); shape = form(outer, 2); thin = mixed(colours[1], LINE, .55)
    with layer(c, *w):
        draw(c, shape, wash(colours[0], 1.02))
        with layer(c, clipper=shape):
            for o in rings(dark, 1.6 * fine): draw(c, form([o], 2), wash(colours[1], .69))
            for n in HAND[1:]:                                # a line where a finger lies against another one or over the palm; none where it grows out of the hand
                root = b.at(f'{z} {n} 1') - w
                for o in P[n]:
                    j = np.clip(np.round((o - lo) * g).astype(int), 0, np.array(whole.shape[::-1]) - 1); at = lambda a: a[j[:, 1], j[:, 0]]; mates = np.min([at(d[v]) for v in HAND[1:] if v != n], 0) < .0035 * k
                    palm = (at(d['hand']) < .0035 * k) & (np.linalg.norm(o - root, axis=1) > .024 * k); strokes(c, o, (mates | palm) & (at(inner) > .003 * k), lw * .70, thin, max(6, int(.012 * k / .5)))
            _knuckles(c, b, z, lambda n: b.at(f'{z} {n}') - w, k, lw, colours[1], thin)
        for o in outer: strokes(c, o, np.linalg.norm(o, axis=1) > .012 * k, lw)
    return True


def _knuckles(c, b, z, at, k, lw, dark, thin):
    """A fist seen from its back: three knuckles, short lines between the curled fingers, the nail of a thumb that lies along the edge."""
    h = b.p.get('hands in the room', {}).get(f'{z} hand')
    if not h or np.dot(h['palm'], b.cam['fwd']) < .45: return      # we do not look at the back of this hand
    v = [at(f'{n} 1') for n in HAND[2:]]; f = unit(np.mean(v, 0)); bent = lambda n: unit(np.array(b.p['joints in the room'][f'{z} {n} 2']) - b.p['joints in the room'][f'{z} {n} 1']) @ np.array(h['fingers']) < .55
    for i, n in enumerate(HAND[3:]):
        if not bent(n): continue
        a, e = v[i], v[i + 1]; m, x = (a + e) / 2, unit(e - a); ink(c, curve([m + f * .013 * k, m + f * .001 * k + x * .0010 * k, m - f * (.016 - .003 * i) * k - x * .001 * k]), lw * .62, thin)      # from the notch in the outline back over the hand
        q = e - f * .0075 * k; ink(c, curve([q - x * .0060 * k, q + f * .0048 * k, q + x * .0056 * k]), lw * .55, dark)      # the knuckle: a small arc open to the wrist


def shoe(c, b, z, col, light, lw):
    """The foot of the stage as a shoe, with a sole."""
    k = b.per_metre(f'{z} ankle'); own = [even(o, 1.) for o in b.outlines(f'{z} foot')]
    A, K = b.room(f'{z} ankle'), b.room(f'{z} knee'); (x0, y0, _), (x1, y1, _) = b.see(np.stack([A - (K - A) * .06, A + (K - A) * .30])); v = unit(np.array([y0 - y1, x1 - x0])) * .040 * k; draw(c, np.array([(x0, y0) + v, (x1, y1) + v, (x1, y1) - v, (x0, y0) - v]), wash(tone(col, .62), 1.))      # the sock, for when the hem rides up
    if not own: return
    o = max(own, key=len); shape = form([o], 2); fill(c, shape, col, 0); under = path(o + (0, -.016 * k))
    with layer(c, clipper=shape):
        for q in b.outlines(f'{z} foot', 'shadow'): draw(c, form([even(q, 1.6)], 2), wash(shades(col)['shade'], .69))
        rest = sk.Op(shape, under, sk.PathOp.kDifference_PathOp)
        if rest: draw(c, rest, wash(tone(col, .55 if bright(col) > .25 else 1.7), .69))
    strokes(c, o, np.ones(len(o), bool), lw)


# ---------------------------------------------------------------- what they wear
def sewn(look):
    """The words of a cast file as what this look can sew: shirt, blouse or pullover with long sleeves, tie, jacket, coat or uniform over them, trousers, shoes. Anything else is said, not guessed."""
    top, coat, bottom = look.get('top') or {}, look.get('coat'), look.get('bottom', {}); no = []
    if top.get('kind', 'shirt') not in ('shirt', 'blouse', 'pullover'): no.append(f"top: {top['kind']}")
    if top.get('sleeve', 'long') != 'long': no.append(f"sleeve: {top['sleeve']}")
    if not isinstance(bottom, dict) or bottom.get('kind', 'trousers') != 'trousers': no.append('bottom: ' + (bottom.get('kind') if isinstance(bottom, dict) else 'none (a dress)'))
    if no: raise CannotSew(f"the soft look cannot sew {', '.join(no)}. It has: shirt, blouse, pullover (long sleeves), tie, jacket, coat, uniform, trousers, shoes. The ink look of scripts/stage has the others")
    kind = 'pullover' if top.get('kind') == 'pullover' else 'shirt'; own = shades(top.get('colour', 'dfe3e6')); outer = coat and coat.get('kind', 'jacket'); w = dict(kind=kind, top=own, outer=outer, neck=top.get('neck') or ('round' if kind == 'pullover' else 'collar'), tie=look.get('tie') if kind == 'shirt' else None,
        trousers=shades(bottom.get('colour', '4a5566')), shoes=(look.get('shoes') or {}).get('colour', '3a3130'), belt=look['belt'].get('colour', '3a302c') if isinstance(look.get('belt'), dict) else look.get('belt') or '3a302c', skin=skin(look.get('skin', 'efc4a7')))
    if outer: w.update(cloth=shades(coat.get('colour', '3a4150'), own['main'] if kind == 'shirt' and outer != 'coat' else None), trim='link' if kind == 'shirt' and outer == 'jacket' else 'hem', open=bool(coat.get('open', outer == 'coat')), more=.014 if outer == 'coat' else .010, low=-.13 if outer != 'coat' else -.20)
    else: w.update(cloth=own, trim='rib' if kind == 'pullover' else 'button', open=False, more=.006 if kind == 'pullover' else 0., low=.045 if kind == 'pullover' else .075)
    w['not drawn'] = [k for k in ('apron', 'watch', 'holds') if look.get(k)] + (['stripes'] if top.get('stripes') else []); return w


def _line(c, s, pts, w, col=LINE): ink(c, curve(s.T.at(*pts)), w, col)


def _shirt_front(c, s, q, lw, buttons=True, low=None):
    """The band with the buttons down the front of a shirt."""
    hs = np.linspace(.95, s.low if low is None else low, 9)
    for x in (-.017, .017): _line(c, s, [(x, h, .001) for h in hs], lw * .42, q['shade'])
    if buttons:
        for h in np.arange(.84, hs[-1] + .05, -.135): x, y = s.T.at((0, h, .003))[0]; oval(c, x, y, .0048 * s.k, .0052 * s.k, tone(q['shade'], .82))


def _knitted(c, s, q, lw, crease, light=True):
    """A pullover: soft folds over the belly, a line of light on the chest, a ribbed hem."""
    for h, a, z, w in ((.46, .075, -.050, .55), (.30, -.085, .020, .45)): _line(c, s, [(a, h, .002), ((a + z) / 2, h - .022, .002), (z, h - .012, .002)], lw * w, crease)
    if light: _line(c, s, [(-.060, .600, .002), (0., .578, .002), (.066, .598, .002)], lw * 1.1, q['light'])
    T = s.T; a = np.arange(0, 181, 6); up, low = (s.b.see(T.ring(a, h, .001))[:, :2] for h in (s.low + .075, s.low))
    for u, l in zip(up, low): ink(c, np.array([u, l]), lw * .38, q['shade'])
    ink(c, curve(up[::3]), lw * .5, crease)


def _facing(s, h):
    """The angle of the ring at height h that looks at the camera."""
    C, l, _, f = s.T.frame(h); v = unit(s.b.cam['at'] - C); return math.degrees(math.atan2(v @ f, v @ l))


def _belt(c, s, col, lw):
    """The belt over the end of a shirt that is tucked in."""
    a = _facing(s, .1) + np.linspace(-93, 93, 32); up, low = (s.b.see(s.T.ring(a, h, .004))[:, :2] for h in (s.low + .062, s.low - .004)); fill(c, np.concatenate([up, low[::-1]]), col, lw * .8)
    b = s.T.at((-.024, s.low + .062, .010), (.024, s.low + .062, .010), (.024, s.low - .002, .010), (-.024, s.low - .002, .010)); fill(c, b, 'a08a5e', lw * .6); fill(c, b.mean(0) + (b - b.mean(0)) * .62, col, lw * .35)


def _collar(c, s, lw, light, col, spread=1.):
    """Two leaves of a shirt collar: round the neck, down to the pit, out to the points."""
    b, T, k = s.b, s.T, s.k; shade = shades(col)['shade']
    for sg in ((-1, 1) if b.cam['fwd'] @ T.l1 < 0 else (1, -1))[abs(_facing(s, 1.) - 90) > 52:]:      # the far one first; from the side one does not see it
        top, out = (b.see(T.ring(90 - sg * a, h, m)[None])[0, :2] for a, h, m in ((74, 1.115, .004), (78, 1.045, .030))); pit, tip = T.at((sg * .003, .995, .012), (sg * .052 * spread, .872, .010)); o = np.array(light) * .013 * k + (0, .008 * k)
        draw(c, way([pit + o * .3, tip + o], [tip + o, out + o]), alpha(tone(shade, .55), .34)); p = way([top, (top + pit) / 2 + (pit - top)[::-1] * (.05, -.05), pit], [pit, tip], [tip, out], [out, top]); fill(c, p, col, 0)
        with layer(c, clipper=p):
            i = np.array([-(tip - out)[1], (tip - out)[0]]); i = unit(i) * .010 * k; i = i * (1 if i @ (pit - tip) > 0 else -1); draw(c, way([out, tip], [tip, tip + i * 1.4], [tip + i * 1.4, out + i * .4]), alpha(shade, .60))
            ink(c, np.array([top + (pit - top) * .06 + (0, .010 * k), pit + (0, -.004 * k)]), lw * 1.3, mixed(col, 'fffaf0', .6))
        ink(c, path(p), lw * .92)


def _necktie(c, s, lw, light, col, end=.195):
    """Knot and silk, on the breastbone and on down over the belly."""
    T, k = s.T, s.k; main, dark, lite = col, mixed(tone(col, .66), '4a2c46', .14), mixed(col, 'f0a080', .35); hs = np.linspace(.915, .26, 8); w = .015 + .021 * np.clip((.9 - hs) / .55, 0, 1); near = 1 if light[0] > 0 else -1
    if s.low > .1 or end > .3: hs = np.linspace(.915, end + .06, 8)
    L, R = (T.at(*[(sg * v, h, .010) for v, h in zip(w, hs)]) for sg in (-1, 1)); tip = T.at((0, end, .010))[0]; p = way(L, [L[-1], tip], [tip, R[-1]], R[::-1], [R[0], L[0]]); o = np.array(light) * .010 * k + (0, .006 * k)
    draw(c, p + o, alpha('4a3a3a', .38)); fill(c, p, main, 0)
    with layer(c, clipper=p):
        a = T.at(*[(near * v * .35, h, .010) for v, h in zip(w, hs)]); z = (R if (R[0] - L[0])[0] * near > 0 else L) + (near * .02 * k, 0); draw(c, way(a, [a[-1], z[-1]], z[::-1], [z[0], a[0]]), wash(dark, .69))
        for i in range(-3, 9): h = .90 - i * .085; ink(c, T.at((-.05, h, .010), (.05, h - .07, .010)), lw * .5, lite if i % 2 else dark)
    ink(c, path(p), lw * .92); a, d, e, f = T.at((-.023, .992, .018), (.023, .992, .018), (.017, .905, .018), (-.017, .905, .018)); top = T.at((0, 1.012, .018))[0]; p = way([a, top], [top, d], [d, e], [e, f], [f, a]); fill(c, p, main, 0)
    with layer(c, clipper=p): m = T.at((near * .006, .99, .018), (near * .003, .9, .018), (near * .04, .9, .018), (near * .04, 1., .018)); draw(c, m, wash(dark, .69)); ink(c, np.array([a + (d - a) * .12 + (0, .008 * k), top + (0, .008 * k), d - (d - a) * .12 + (0, .008 * k)]), lw * .8, lite)
    ink(c, path(p), lw * .92)


def _jacket(c, s, w, q, lw, crease, light, again=False):
    """A jacket, closed or open: what is seen under it, two lapels, the edge down the front, the breast pocket. again: only the lapels once more, over the neck."""
    T, k, low, close = s.T, s.k, s.low - .02, not w['open']; opens = .34 if w['outer'] != 'uniform' else .86; gap = 0. if close else .066; under = w['top']; near = 1 if light[0] > 0 else -1; wide = np.interp(.8, T.rows[:, 0], T.rows[:, 1]) / .153
    side = lambda sg, h: sg * (gap + (.066 - gap) * np.clip((h - opens) / (1.02 - opens), 0, 1) ** 1.05); hs, tail = np.linspace(1.03, opens, 10), np.linspace(opens, low, 6); L, R = (T.at(*[(side(sg, h), h, .002) for h in hs]) for sg in (1, -1))      # the free edge of a front
    inside = np.concatenate([L, R[::-1]]) if close else np.concatenate([L, *(T.at(*[(sg * gap, h, .002) for h in (tail if sg > 0 else tail[::-1])]) for sg in (1, -1)), R[::-1]])
    if not again and w['outer'] != 'uniform':
        fill(c, inside, under['main'], 0)
        with layer(c, clipper=inside):
            e = [side(sg, h) for sg in [near if T.l1 @ s.b.cam['right'] > 0 else -near] for h in (*hs, *(tail[1:] if not close else ()))]; e = T.at(*[(x, h, .002) for x, h in zip(e, (*hs, *tail[1:]))]); draw(c, np.concatenate([e - (near * .016 * k, 0), (e + (near * .03 * k, 0))[::-1]]), wash(under['shade'], .69))
            if w['kind'] == 'shirt': _shirt_front(c, s, under, lw, not w['tie'], opens if close else s.low)
            else: _knitted(c, s, under, lw, tone(under['shade'], .8), False)
            if w['kind'] == 'shirt' and not close and s.low < 0: a = [T.at(*[(x, h, .003) for x in np.linspace(-.09, .09, 7)]) for h in (.135, .072)]; fill(c, np.concatenate([a[0], a[1][::-1]]), w['belt'], lw * .7); rest = np.concatenate([a[1], T.at((.09, low, .002), (-.09, low, .002))]); draw(c, rest, wash(w['trousers']['main'], 1.02)); draw(c, rest, alpha(w['trousers']['shade'], .45))
            if w['tie']: _necktie(c, s, lw, light, w['tie'], .20 if not close else opens - .12)
    dark, o = tone(q['main'], .72), np.array(light) * .010 * k + (0, .004 * k)
    for sg in (-1, 1) if w['outer'] != 'uniform' else ():     # the person's left front lies over the right one
        shady = sg * (T.l1 @ s.b.cam['right']) * near > 0; a = T.at(*[(side(sg, h), h, .004) for h in hs]); top = T.at((sg * .094 * wide, 1.035, .004))[0]; tip = (sg * .126 * wide, .868, .006); out = T.at((sg * .118 * wide, .935, .006), (sg * .090 * wide, .905, .006), tip)
        belly = T.at(tip, (sg * .112 * wide, .70, .008), (side(sg, .52) + sg * .036, .52, .008), (side(sg, opens), opens, .004)); p = way([top, out[0]], [out[0], out[1]], [out[1], out[2]], belly, a[::-1], [a[0], top])
        if not again: draw(c, way(belly + o, [belly[-1], belly[0]]), alpha(q['shade'], .8))
        fill(c, p, q['main'], 0)
        with layer(c, clipper=p):
            if shady: m = curve(T.at(tip, (sg * .098 * wide, .70, .008), (side(sg, .52) + sg * .022, .52, .008), (side(sg, opens), opens, .004))); draw(c, np.concatenate([m, curve(belly)[::-1]]), wash(dark, .69))
            else: ink(c, curve(belly - np.array(light) * .006 * k), lw * 1.2, q['light'])
        ink(c, path(p), lw * .85)
        if (not close or sg > 0) and not again: _line(c, s, [(side(sg, opens) + (sg * .008 if not close else .004) * (opens - h) / .3, h, .004) for h in tail], lw * .85)
    if again: return
    if w['outer'] == 'uniform': _line(c, s, [(.012, h, .004) for h in np.linspace(.99, low, 8)], lw * .85)
    for i in range(0 if not close else 6 if w['outer'] == 'uniform' else 2):
        h = .90 - .15 * i if w['outer'] == 'uniform' else opens - .045 - .17 * i; x, y = T.at((-.012, h, .004))[0]; oval(c, x, y, .0085 * k, .0090 * k, 'c8a85a' if w['outer'] == 'uniform' else dark, tone(dark, .6), lw * .35)
    for sg in (1,) if w['outer'] == 'jacket' and close and not any(s.front.values()) else ():
        a, b, d, e = T.at((sg * .080 * wide, .690, .004), (sg * .128 * wide, .705, .004), (sg * .128 * wide, .683, .004), (sg * .080 * wide, .668, .004)); ink(c, path(np.array([a, b, d, e])), lw * .55)
    for sg in (1, -1) if s.low < 0 else ():
        a = T.at(*[(sg * (x + gap * .45) * wide, h, .004) for x, h in ((.064, .115), (.125, .125), (.128, .085), (.066, .075))])      # the flaps of the pockets
        ink(c, path(a), lw * .55)


def _band(c, s, q, lw, crease, kind, col=None):
    """The neckline of a pullover: round, high (a rolled collar), stand (that of a uniform), v, or collar (that of a shirt under it, colour col)."""
    b, T = s.b, s.T; a = _facing(s, 1.) + np.linspace(-92, 92, 28); z = np.clip(np.sin(np.radians(a)), 0, 1); e = lambda h, m, dip: b.see(T.ring(a, h - dip * z ** 2, m))[:, :2]
    if kind in ('high', 'stand'): draw(c, cv2.convexHull(np.concatenate([e(1.04, .006, 0)[8:-8], e(.95, .006, 0)[8:-8]]).astype('f4'))[:, 0], wash(q['main'], 1.02))      # whoever leans back must not show skin or coat below the band
    if kind == 'collar': _collar(c, s, lw, (.45, .62), col or 'ece4d4', .8)
    if kind == 'v': ink(c, s.neckline, lw * 3.4, tone(q['main'], .84)); return ink(c, s.neckline, lw * .8)
    u, l = (e(1.135, .010, .02), e(.985, .020, .055)) if kind == 'high' else (e(1.100, .010, .03), e(1.000, .014, .045)) if kind == 'stand' else (e(1.030, .010, .060), e(1.000, .010, .090)); p = np.concatenate([u, l[::-1]]); fill(c, p, tone(q['main'], .90), 0)
    with layer(c, clipper=p):
        for i in np.linspace(0, len(a) - 1.01, 40) if kind != 'stand' else (): j = int(i); ink(c, np.array([u[j] + (u[j + 1] - u[j]) * (i - j), l[j] + (l[j + 1] - l[j]) * (i - j)]), lw * .45, q['shade'])
        if kind == 'high': ink(c, e(1.075, .016, .03) + (0, .004 * s.k), lw * .5, crease)
    ink(c, path(p), lw * .85)


def _neck(c, s, w, lw, light, inside=None):
    """The neck between the jaw and the collar, with the shadow of the chin on it. inside: the cloth that goes round behind it."""
    b, T, k, r = s.b, s.T, s.k, b_neck(s); N, S = b.room('neck'), b.room('skull on neck'); a = np.arange(0, 361, 12); behind = w['kind'] == 'pullover' and w['neck'] in ('round', 'v')
    if inside:                                                # the back of the collar, behind the neck
        z = cv2.convexHull(np.concatenate([b.see(T.ring(a, h, m))[:, :2] for h, m in (((1.045, .010), (1.0, .012)) if behind else ((1.112, .003), (1.055, .003)))]).astype('f4'))[:, 0]; fill(c, z, tone(inside, .80), lw * .8)
    q = b.see(np.stack([N - (S - N) * .15, S + (S - N) * .25])); ends = np.concatenate([q[:, :2], b.see(T.ring(a, 1.0, 0))[:, :2]]); sh = Grid(ends.min(0) - .10 * k, ends.max(0) + .10 * k, max(.25, .0016 * k)); d = capsule(sh.P, np.r_[q[0, :2], r * 1.06 * b.scale(q[0, 2])], np.r_[q[1, :2], r * b.scale(q[1, 2])])[0]
    close = w['kind'] == 'shirt' or w['neck'] in ('high', 'collar') or w['outer'] == 'uniform'; ring = b.see(T.ring(a, 1.05 if close else 1.02, -.014 if close else -.004))[:, :2]; l, e = ring[ring[:, 0].argmin()], ring[ring[:, 0].argmax()]; pit = T.at((0, .80 if w['neck'] == 'v' and not w['outer'] else 1.05 if (high := w['neck'] == 'high' or w['outer'] == 'uniform') else 1.0 if w['tie'] else .962 if close else .945, 0))[0]; sag = 0. if w['neck'] == 'v' else .010 * k; line = s.neckline = way([l, (l + pit) / 2 + (0, sag), pit], [pit, (e + pit) / 2 + (0, sag), e]) if not sag else curve([l, (l + pit) / 2 + (0, sag), pit, (e + pit) / 2 + (0, sag), e]) if not high else np.array([l, e]); rise = unit(q[1, :2] - q[0, :2]) * .5 * k; d = np.maximum(d, sh.flat(np.concatenate([line, [e + rise + (.2 * k, 0), l + rise - (.2 * k, 0)]])))      # nothing of the skin below the neckline
    d = join(d, sh.flat(line).astype(float), .018 * k); shape = form(sh.lines(d), 7); draw(c, shape, wash(w['skin'][0], 1.02))
    with layer(c, clipper=shape):
        for o in b.outlines('head')[:1]: o = even(o); draw(c, form([o + np.array([light[0] * .050, .052]) * k], 5), wash(w['skin'][1], .69))
        for sg in (1, -1): _line(c, s, [(sg * .018, .985, 0), (sg * .034, 1.0, 0)], lw * .5, w['skin'][1])
    for p in sh.lines(d): strokes(c, p, np.ones(len(p), bool), lw * .9)


def b_neck(s): return s.b.sizes['neck'] + .001


# ---------------------------------------------------------------- the trousers: seat and both legs, joined and lit as one
def _trousers(c, s, w, light, lw):
    b, k, T = s.b, s.k, Torso(s.b.room, s.b.see, s.b.sizes['rows']); q, th, sn = w['trousers'], b.sizes['thigh'], b.sizes['shin']; J = {z: tuple(b.room(f'{z} {j}') for j in ('hip', 'knee', 'ankle')) for z in SIDES}; crease = tone(q['shade'], .70); L = unit(np.array([-light[0], -light[1], -.78]))
    P = np.concatenate([b.see(np.array(v))[:, :2] for v in J.values()] + [b.see(T.ring(np.arange(0, 360, 30), .15))[:, :2]]); lo, hi = np.maximum(P.min(0) - .13 * k, -60), np.minimum(P.max(0) + .13 * k, (1020, 2 * s.b.mid[1] + 60))
    if (hi - lo).min() < 12: return
    sh = Grid(lo, hi, max(.5, math.sqrt((hi - lo).prod() / 7e5))); seat = Barrel(sh, b, T, -.10, max(.03, s.low + .02), 16); legs = {}
    for z in SIDES:
        H, K, A = J[z]; bend = unit(H - K) @ unit(A - K); u = Limb(sh, b, [H - T.up * .012, H + (K - H) * .5, K], [th[0] * .97, th[1] + .010, th[2] + .010], .01 * k); f = Limb(sh, b, [K, K + (A - K) * .35, A + (A - K) * .06], [th[2] + .008, max(sn[0] + .010, .064), max(sn[1] + .010, .058)], .01 * k)
        a, e = (b.see(v[None])[0] for v in (K, A)); g = unit(e[:2] - a[:2]); n = np.array([-g[1], g[0]]); r = f.balls[-1][2]; x = (sh.P - e[:2]) @ n / r; tip = unit(A - K) @ b.cam['fwd']; cut = (sh.P - e[:2]) @ g - .034 * k + r * np.sqrt(np.clip(1 - x * x, 0, 1)) * np.clip(tip * 1.2 + .10, -.5, .5)
        legs[z] = dict(u=u, f=f, d=np.maximum(join(u.d, f.d, .02 * k), cut), far=b.see(K[None])[0, 2], bend=bend, joints=(b.see(H[None])[0, :2], a[:2], e[:2]))
    order = sorted(SIDES, key=lambda z: -legs[z]['far'])
    for z in SIDES: shoe(c, b, z, w['shoes'], light, lw)
    one = None
    for i, z in enumerate(order):                             # the farther leg first; the nearer one brings the seat again, so its thigh grows out of it
        l = legs[z]; d = join(l['d'], seat.d, .03 * k); near = 1 if light[0] > 0 else -1; mine = lit(sh, k, L, [seat, l['u'], l['f']], within=d)
        toned(c, sh, d, q, mine, .12, light, k, lambda i: np.zeros(len(i), bool)); keep = lambda p: np.ones(len(p), bool) if one is None else (sh.read(one, p) > -.4) | (((p - l['joints'][0]) @ unit(l['joints'][1] - l['joints'][0])) > .10 * k)
        for p in sh.lines(d): strokes(c, p, keep(p), lw)
        _crook(c, l['joints'], (th[2] + .010) * k, crease, lw, k); one = d if one is None else np.minimum(one, d)
    if not (max(legs[z]['bend'] for z in SIDES) > -.35): _line_at(c, b, T, [(0, h, .003) for h in np.linspace(.10, -.10, 5)], lw * .6)      # standing: the seam of the fly


def _line_at(c, b, T, pts, w): ink(c, curve(T.at(*pts)), w)


# ---------------------------------------------------------------- one person
def figure(c, b, look, head=None, hands=None, light=(.45, .62), legs=True, late=(), cuffs=True, clothes=None):
    """One posed person. look: the words of the cast file. head: function(c) that draws the head in the units of the drawing (cast_head() or plain_head() of soft_heads.py, or your own; if it has .behind(c), that is drawn before everything: long hair).
    hands: dict(left=function(c)): your own hand with its wrist at (0, 0), fingers up, 985 units for a metre; False: none; left out: the hand of the pose. late=('left',): not drawn yet; draw your table or glass, then call s.hand(c, 'left').
    light: the way it falls in the picture: (.45, .62) from the left, (-.45, .62) from the right. legs=False: only from the waist up. clothes: sewn(look), if you have changed something in it."""
    w = clothes or sewn(look); own = hands or {}; s = Figure(b, w['more'], _hem(b, w), room=(-160, -120, 1120, 2 * b.mid[1] + 120), stop=lambda s, z: cuffs and own.get(z) is not False and (own.get(z) or (b.p['parts'].get(f'{z} hand') or {}).get('outline')) and not _comes(s, z)); sh, k = s.sh, s.k; q, lw = w['cloth'], max(1.6, 3.3 * (k / U) ** .6); L = unit(np.array([-light[0], -light[1], -.78])); crease = tone(q['shade'], .70)
    s.w, s.lw, s.light, s.hands, s.cuffs = w, lw, light, hands or {}, cuffs
    if abs((_facing(s, .7) + 90) % 360 - 180) > 100: raise CannotSew(f'the soft look draws nobody from behind, and {b.name} turns the back to the camera. The ink look of scripts/stage can')
    if hasattr(head, 'behind'): head.behind(c)
    if legs: _trousers(c, s, w, light, lw)
    for z in SIDES:
        if s.behind(z) and z not in late: s.hand(c, z)
    # ---- cloth of the whole form
    lum = lit(sh, k, L, [s.trunk, *s.trap.values(), *s.up.values(), *[s.fore[z] for z in SIDES if not s.front[z]]], s.up.values(), s.d)
    for z in SIDES:                                           # what a forearm before the chest throws on it
        if not s.front[z]: continue
        fd, fz = s.arm(z) if s.cross[z] else (s.fore[z].d, s.fore[z].z); t = np.float32([[1, 0, light[0] * .035 * k / sh.step], [0, 1, light[1] * .035 * k / sh.step]]); move = lambda a: cv2.warpAffine(a.astype('f4'), t, a.shape[::-1], borderMode=cv2.BORDER_REPLICATE)
        on = (s.trunk.d < -2) & (s.trunk.z > move(fz) + .03); lum = np.where(on & (fd > 0), np.minimum(lum, .12 + np.clip(move(np.maximum(fd, -9e3)) / (.012 * k), -1, 1)), lum)

    low = s.T.at((0, .74))[0]; down = unit(s.T.at((0, .4))[0] - low)

    def short(i):
        """Not on the lower part of an arm nor on the flank, at the points i of the grid."""
        d = {z: (s.up[z].at(i), s.fore[z].d[i[:, 1], i[:, 0]]) for z in SIDES}; arm = np.min([((u[0] > 0) | (u[2] < 2.0)) & (f > 0) for u, f in d.values()], 0); return arm & ((sh.o + i * sh.step - low) @ down < 0)
    shape = toned(c, sh, s.d, q, lum, .12, light, k, short)
    with layer(c, clipper=shape): _folds(c, s, q, crease, lw)
    # ---- what lies on the trunk; an arm before it covers it
    s.free = form(sh.lines(np.maximum(s.body, -blur(_cover(sh, [*s.up.values(), *s.fore.values()], s.trunk.z), 1.))))
    with layer(c, clipper=s.free):
        if w['outer']: _jacket(c, s, w, q, lw, crease, light)
        elif w['kind'] == 'pullover': _knitted(c, s, q, lw, crease)
        else: _shirt_front(c, s, q, lw, not w['tie'])
    # ---- one outline round everything, and the edges of what lies in front
    lo, hi = sh.o + 3 * sh.step, sh.o + (np.array(sh.size[::-1]) - 4) * sh.step
    for p in sh.lines(s.d): strokes(c, p, ((p > lo) & (p < hi)).all(1), lw)      # nothing along the edge of the sheet
    for z in SIDES:
        if not s.cross[z]: _edges(c, s, z, lw, crease)
    # ---- neck, collar, tie, head
    _neck(c, s, w, lw, light, q['main'] if w['outer'] == 'uniform' else w['top']['main'])
    if w['kind'] == 'pullover' and w['outer'] != 'uniform': _band(c, s, w['top'], lw, tone(w['top']['shade'], .7), w['neck'])
    with layer(c, clipper=s.free):
        if w['outer'] and w['outer'] != 'uniform': _jacket(c, s, w, q, lw, crease, light, True)
        elif not w['outer'] and w['kind'] == 'shirt': legs and _belt(c, s, w['belt'], lw)
    if w['outer'] == 'uniform': _band(c, s, q, lw, crease, 'stand')
    elif w['kind'] != 'pullover':
        if w['tie']: _necktie(c, s, lw, light, w['tie']) if not w['outer'] else None
        _collar(c, s, lw, light, w['top']['main'], .8 if w['outer'] else 1.); w['tie'] and _knot(c, s, lw, light, w['tie'])
    if head: head(c)
    order = sorted(SIDES, key=lambda z: -b.see(b.room(f'{z} wrist'))[2])      # the arm that is nearer to us comes last
    for z in order:
        if s.cross[z]:                                        # the whole arm once more over tie and collar, in the light of the whole form: no border at the shoulder
            A, _ = s.arm(z); u = s.up[z]; keep = np.maximum(A, np.where(s.fore[z].d < u.d, -99., (1.2 - u.t) * .02 * k)); toned(c, sh, keep, q, lit(sh, k, L, [s.trunk, *s.trap.values(), u, s.fore[z]], s.up.values(), keep), .12, light, k, ((u.d > 0) | (u.t > 3.) | (s.fore[z].d < 0)).astype('f4'))      # it begins under the cap of the shoulder
            for p in sh.lines(A): t = np.where(sh.read(s.fore[z].d, p) < sh.read(u.d, p), 9., sh.read(u.t, p)); d = sh.read(s.d, p); inside = d < -2; strokes(c, p, (~inside & (t > .4)) | (inside & ((d < -.035 * k) | (t > 5)) & (t > 2.6)), lw)      # on the chest its edge begins as a fold, some centimetres inside the body
        elif s.front[z]:
            f = s.fore[z]; (S, E, H), r = s.joints[z], s.r[3] * k; go = unit(H - E); near = r * np.interp(unit(E - S) @ go, (.6, .9), (.46, -.3)); toned(c, sh, f.d, q, lit(sh, k, L, [s.up[z], f], s.up.values(), f.d), .12, light, k)
            for p in sh.lines(f.d): strokes(c, p, (np.linalg.norm(p - E, axis=1) > r * 1.10) | ((p - E) @ go > near) | (sh.read(s.d, p) > -2), lw)      # open in a bent elbow, running on from the upper arm in a straight one
        with layer(c, clipper=shape if not s.front[z] else form(sh.lines(s.arm(z)[0]))): _crook(c, s.joints[z], s.r[3] * k, crease, lw, k)
    for z in order:
        if not s.behind(z) and z not in late: s.hand(c, z)
    return s


def _hem(b, w):
    """Somebody who sits has the jacket end on the lap, not under the seat."""
    sits = min(unit(b.room(f'{z} knee') - b.room(f'{z} hip')) @ unit(b.room('hips middle') - b.room('neck')) for z in SIDES) < .60; return max(w['low'], .02) if sits else w['low']


def _knot(c, s, lw, light, col):
    """The knot of the tie once more, over the leaves of the collar."""
    a, d, e, f = s.T.at((-.021, .990, .020), (.021, .990, .020), (.016, .912, .020), (-.016, .912, .020)); top = s.T.at((0, 1.008, .020))[0]; p = way([a, top], [top, d], [d, e], [e, f], [f, a]); fill(c, p, col, lw * .9); near = 1 if light[0] > 0 else -1
    with layer(c, clipper=p): m = s.T.at((near * .006, .99, .020), (near * .003, .9, .020), (near * .04, .9, .020), (near * .04, 1., .020)); draw(c, m, wash(tone(col, .68), .69))
    ink(c, path(p), lw * .8)


def _away(s, z): return float(unit(s.J[z][2] - s.J[z][1]) @ s.b.cam['fwd'])      # how far a forearm points away from us: 1 straight away, -1 straight at us


def _behind(s, z): m = s.fore[z]; p = s.joints[z][2][None]; return s.sh.read(s.trunk.d, p)[0] < -.02 * s.k and m.at(s.sh.near(m.d, p))[1][0] > s.sh.read(s.trunk.z, p)[0]


def _visible(s, z):
    """What the other forearm leaves free of this cuff, if it passes before the wrist. None: everything. (The hand itself is cut by the stage.)"""
    o = s.fore[SIDES[z == SIDES[0]]]; _, E, W = s.b.see(np.array(s.J[SIDES[z == SIDES[0]]])); p = s.b.see(s.J[z][2]); v = W - E; m = E + v * np.clip((p - E)[:2] @ v[:2] / max(1e-6, v[:2] @ v[:2]), 0, 1)
    if np.hypot(*(m - p)[:2]) > .09 * s.k or m[2] > p[2] - .015: return None
    a = sk.Path(); a.addRect(sk.Rect.MakeLTRB(-3e4, -3e4, 3e4, 3e4)); return sk.Op(a, form(s.sh.lines(o.d)), sk.PathOp.kDifference_PathOp)


def _hand(s, c, z):
    """Hand and cuff of one arm; for a hand that was left for later (late=) call it when your table or glass is drawn."""
    b, w, lw, k = s.b, s.w, s.lw, s.k; E, H = s.joints[z][1:]; a = H - E; kw = b.scale(b.see(s.J[z][2][None])[0, 2]); own = s.hands.get(z); comes = _comes(s, z)
    if np.hypot(*a) < .09 * k: a = b.at(f'{z} middle 1') - b.at(f'{z} wrist')
    ang = math.degrees(math.atan2(a[0], -a[1]))
    if own is False: return
    free = _visible(s, z)
    if comes and s.cuffs and _away(s, z) < 0 and not s.behind(z):
        with layer(c, clipper=free): _ring(c, s, z)
    if own:
        with layer(c, H[0], H[1], kw / U, ang): own(c)
        shown = True
    else: shown = hand(c, b, z, w['skin'], lw * .92)
    if not s.cuffs or not shown: return
    with layer(c, clipper=free):
        if not comes: _cuff(c, s, z, H, ang, lw)
        elif _away(s, z) >= 0: _ring(c, s, z)


Figure.behind, Figure.hand = _behind, _hand


def _comes(s, z):
    """Is this forearm seen shorter than .8, or does the hand lie before its wrist? Then its sleeve ends in a ring."""
    h = s.b.p.get('hands in the room', {}).get(f'{z} hand'); return abs(_away(s, z)) > .60 or bool(h) and np.dot(h['fingers'], s.b.cam['fwd']) < -.5 and _away(s, z) < -.2


def _unit_of(s, z): return s.b.scale(s.b.see(s.J[z][2][None])[0, 2]) * s.r[5] / 26.6 * 1.06      # one unit of a cuff in the picture: the sleeve is 26.6 of them wide, from the middle


def _bow(s, z): return 5. + float(np.clip(-33 * _away(s, z), -14, 18))      # how far the edge of a sleeve bends: to the elbow if the arm comes at us


def _cuff(c, s, z, H, ang, lw):
    """The cuff is the END OF THE SLEEVE: as wide as the sleeve is there, its sides go on in the sleeve's, light and shade fall on it as on the sleeve, and below there is only a fold.
    Until December 2026 it was a closed shape with four corners and a line all round, laid on the wrist: the client saw a sticker."""
    size, bow, w = _unit_of(s, z), _bow(s, z), s.w; q, rib, hem = w['cloth'], w['trim'] == 'rib', w['trim'] == 'hem'; lw = lw / size; top, low = -13.5, 14. if hem else 19.; a = math.radians(ang)
    n, u = np.array([math.cos(a), math.sin(a)]), np.array([math.sin(a), -math.cos(a)]); t = np.linspace(4, 56, 105); e = []
    for g in (-1, 1): i = np.flatnonzero(s.sh.read(s.fore[z].d, np.asarray(H)[:2] - u * (low + 3) * size + g * n * t[:, None] * size) <= 0); e.append(float(np.clip(t[i[-1]], 24, 46)) if len(i) and i[-1] < len(t) - 1 else 31.)
    e = np.array(e); v = np.linspace(math.pi, 0, 19); edge = lambda r, y: np.c_[np.where(np.cos(v) < 0, r[0], r[1]) * np.cos(v), y + bow * np.sin(v)]; A, Z = edge(np.maximum(e, 30.5), top), edge(e, low)
    col = q['main'] if rib or hem else q['cuff']; dark = q['shade'] if rib or hem else shades(col)['shade']; fold = mixed(dark, LINE, .28)
    m, f = math.atan2(-(n @ np.array(s.light)), .78), math.acos(min(1., .12 * math.hypot(*s.light, .78) / math.hypot(n @ np.array(s.light), .78))); lo, hi = (1. if x >= math.pi / 2 else -1. if x <= -math.pi / 2 else math.sin(x) for x in (m - f, m + f))      # between these the light falls
    with layer(c, *H, size, ang):
        fill(c, [*A, *Z[::-1]], col, 0)
        with layer(c, clipper=[*A, *Z[::-1]]):
            for x, y in ((hi, 1.6), (lo, -1.6)):
                if abs(x) < .93: r = lambda x: e[int(x > 0)] * x; draw(c, [(r(x), top - 9), (r(y), top - 9), (r(y), low + 30), (r(x), low + 30)], wash(dark, .69))
            if rib:
                for j in range(-5, 6): x = math.sin(j / 5.4 * math.pi / 2); y = bow * math.sqrt(max(0, 1 - x * x)); ink(c, [(e[int(x > 0)] * x, top + y + 3), (e[int(x > 0)] * x, low + y - 1)], lw * .45, fold)
            elif hem: ink(c, edge(e * .98, top + 8.5)[2:-2], lw * .5, fold)
            else: x = .46 * e[1]; oval(c, x, (top + low) / 2 + bow * .89, 3.9, 3.7, tone(dark, .8), LINE, lw * .45)
        if not hem: ink(c, Z, lw * .5, fold)
        for i in (0, -1): ink(c, [Z[i], (Z[i] + A[i]) / 2, A[i]], lw * .9)
        ink(c, A, lw * .9)


def _ring(c, s, z):
    """The end of a sleeve that points at us or away: the ring it really is."""
    b, k, q, lw = s.b, s.k, s.w['cloth'], s.lw; _, E, H = s.J[z]; v = unit(H - E); up = b.cam['up']; u = unit(np.cross(v, up) if abs(v @ up) < .9 else np.cross(v, b.cam['right'])); w = np.cross(v, u); t = np.radians(np.arange(0, 360, 12)); r = s.r[5] * 1.08 + .002
    o, i = (b.see(H + v * d + (u * np.cos(t)[:, None] + w * np.sin(t)[:, None]) * r)[:, :2] for d in (.004, -.040)); hull = cv2.convexHull(np.concatenate([o, i]).astype('f4'))[:, 0].astype(float); fill(c, hull, q['cuff'] if s.w['trim'] != 'hem' else q['main'], 0); near = 1 if s.light[0] > 0 else -1; m = o.mean(0)
    with layer(c, clipper=hull): draw(c, m + np.array([(near * r * .25, -.2), (near * .3, -.2), (near * .3, .2), (near * r * .25, .2)]) * k, alpha(q['shade'], .55))
    ink(c, path(hull), lw * .9)
    if _away(s, z) < 0: fill(c, o, tone(q['shade'], .74), lw * .6); fill(c, m + (o - m) * .80 + unit(b.see(H)[:2] - b.see(E)[:2]) * r * .12 * k, s.w['skin'][0], lw * .6)      # we look into it, and see the wrist
