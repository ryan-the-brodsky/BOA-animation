"""The wardrobe: any grown-up (or child) in any clothes, drawn in any pose, from one small table (the person file FILM/cast/WHO.json).

    o, k = wardrobe.person(look, body)                  look: the table, see WORDS; body: a body.Body, or nothing (then look['body'] says who)
    cloth = wardrobe.Dressed(o, pose, skin)             pose(t) -> (G, P), skin(t) -> corners of the skin, as in drawn.py
    state = cloth.to(t)                                 t one after the other; cloth and hair need the past
    paint = wardrobe.draw(k, state, view, W, H, unit, face); paint(canvas)
    paint.look(face); paint(canvas)                     the same drawing with another mouth, other eyes: nothing else is computed again
    st = wardrobe.still(o, person)                      one held pose of the stage (pose.Person) without a past

A garment is a net: cut out of the skin, moved outwards until it hangs as cloth hangs (from the widest place straight down, never into the hollows), and drawn longer at the hem where there is no skin (coat, skirt, trouser leg). Collar, lapels, buttons and pockets lie on the net and go with it."""
import copy
import json
import cv2
import numpy as np
import types
import skia as sk
import doll, wear, ink, drawn, freehand, necks, steady
import body as B, bodies, pose as PO
from body import unit, PARTS
from drawn import runs, on_net, do_line, round_head

WORDS = dict(
    body=dict(who='man'), skin='efc4a7', eyes='5a4030', hair=dict(style='short', colour='4a3428', length=None, thick=1., parting=.3, low=0.),
    top=dict(kind='shirt', colour='dfe3e6', sleeve='long', neck=None, loose=1., tucked=None), bottom=dict(kind='trousers', colour='4a5566', loose=1., length=None),
    shoes=dict(kind='shoe', colour='3a3130'), belt=None, coat=None, tie=None, beard=None, glasses=None, hat=None, face=dict(), sock='3b3f4a', watch=None, holds=None, apron=None, drawn=None)
"""body: who = a finished body (bodies.TYPES) or sex, age, height, kg, weight, muscle, build.
hair: style short, bob, long, tail, bun, curls, rim (bald with a rim), none; length in metres below the skull.
top: kind shirt (collar, buttons), blouse, pullover, tshirt, dress; sleeve long, short, none; neck round, v, high, collar; tucked yes or no.
bottom: trousers, shorts, skirt; length of a skirt in metres from the waist. coat: kind jacket, coat, uniform; open yes or no; length in metres from the waist.
watch: {"side": "left", "colour": strap, "case": metal}. holds: {"right": {"kind": "cup"|"glass"|"phone"|"folder"|"book", "colour": ..}}: the pose needs the grip that belongs to it: 'right hand': {'to': .., **GRIP['cup']}.
holds: {"both": {"kind": "tray", "load": [{"kind": "cup", "at": [.08, 0]}, ..]}} with **carry() in the pose. apron: {"colour": .., "bib": yes or no, "length": metres from the waist}.
drawn: 0 to 1, how much the pencil shapes the model (freehand.py). 1 is usual, 0 draws the model as it is.
A colour is one value, its shade is made from it (shade)."""
_flat = lambda a, b, c, t: dict(f=[(a, b, c), (a + 1, b + 1, c), (a + 2, b + 2, c), (a + 4, b + 2, c)], fan=(2, 0, -1, -3), t=t)
PO.SHAPES.update({'round a cup': dict(f=[(52, 12, 43), (58, 12, 52), (51, 10, 42), (28, 13, 24)], fan=(2, 0, -1, -3), t=((.10, .05, .80), 0, 40, 0)), 'round a phone': _flat(20, 34, 22, ((.72, .34, .60), 6, 10, 24)), 'under a tray': dict(f=[(5, 7, 4), (4, 7, 4), (4, 7, 4), (6, 8, 5)], fan=(4, 1, -2, -6), t=((.66, .10, .78), 8, 10, 30)), 'on a folder': _flat(22, 12, 8, ((.80, .10, .59), 4, 6, 30)), 'on a book': _flat(30, 16, 10, ((.72, .10, .69), 4, 6, 30))})
def carry(kind='tray', forward=.33, up=1.04, wide=.42):
    """The two hands for a thing that is held with both: put these words into the pose, and holds={'both': {'kind': 'tray'}} into the look. forward and up in metres, from the person."""
    at = wide / 2 + .012; return {('left' if q > 0 else 'right') + ' hand': dict(to=('own', q * at, forward, up), palm=('own', 0, 0, 1), fingers=('own', -q, .30, 0), shape='under a tray') for q in (1, -1)}


GRIP = dict(cup=dict(shape='round a cup'), glass=dict(shape='round a cup'), phone=dict(shape='round a phone'), folder=dict(shape='on a folder'), book=dict(shape='on a book'))
HOUR = 'c5b5bd'      # what shadow does to every paint by day


def shade(h, by=None): by = by or HOUR; return ''.join('%02x' % round(int(h[i:i + 2], 16) * int(by[i:i + 2], 16) / 255) for i in (0, 2, 4))
def two(h): return (h, shade(h))
def mixed(a, b, t): return ''.join('%02x' % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))
def ease(u): u = np.clip(u, 0, 1); return u * u * (3 - 2 * u)


def full(look):
    """The table with everything that was left out."""
    out = {}
    for k, v in WORDS.items():
        g = look.get(k, v); out[k] = {**v, **g} if isinstance(v, dict) and isinstance(g, dict) and k != 'body' else g
    if 'legs' in look: out['legs'] = look['legs']
    if out['top'] and out['top']['kind'] == 'tshirt' and 'sleeve' not in (look.get('top') or {}): out['top']['sleeve'] = 'short'
    if 'sock' not in look and ((out['bottom'] or {}).get('kind') == 'skirt' or (out['top'] or {}).get('kind') == 'dress'): out['sock'] = None
    return out


def body_of(look, cast={}):
    b = dict(look.get('body') or {}); who = b.pop('who', None); e = dict(cast.get(who) or bodies.TYPES.get(who) or {}, **b); e = bodies.person(who or 'person', e); return B.Body(**e, locked=True)


# ---------------------------------------------------------------- how cloth hangs
def ray(p, n=72):
    """The hull round the points p (x to her left, y back) as distances from 0 in n directions, 0 = front, 90 = her left."""
    h = cv2.convexHull(np.asarray(p, 'f4')[:, None])[:, 0].astype(float); a = np.arange(n) * 2 * np.pi / n; u = np.stack([np.sin(a), -np.cos(a)], 1); q = np.roll(h, -1, 0) - h; den = u[:, :1] * q[:, 1] - u[:, 1:] * q[:, 0]; den = np.where(np.abs(den) < 1e-12, 1e-12, den)
    r = (h[:, 0] * q[:, 1] - h[:, 1] * q[:, 0]) / den; t = (h[:, 0] * u[:, 1:] - h[:, 1] * u[:, :1]) / den; r = np.where((t > -1e-6) & (t < 1 + 1e-6) & (r > 0), r, 0); return r.max(1)


class Hang:
    """Cloth round the trunk: at each height a hull round the body, and from the widest place it falls straight. let_in: how fast it may come back to the body below that (0 = not at all, 1 = as tight as skin)."""
    def __init__(s, b, use, top, low, room, let_in=.4, flare=0., n=72):
        P = b.V[use]; g = b.H / 1.8; dz = .02 * g; s.z = np.arange(top, low - dz, -dz); s.n = n; R, C = [], []
        for z in s.z:
            m = np.abs(P[:, 2] - z) < dz * .8
            if m.sum() < 12: R.append(None); C.append(None); continue
            q = P[m]; C.append((q[:, 1].min() + q[:, 1].max()) / 2); R.append(q)
        have = [i for i, c in enumerate(C) if c is not None]; s.c = cv2.GaussianBlur(np.interp(np.arange(len(C)), have, [C[i] for i in have])[:, None], (1, 9), 2.)[:, 0]
        R = [None if q is None else ray(q[:, :2] - [0, c], n) for q, c in zip(R, s.c)]; last = None; out = []
        for i, r in enumerate(R):
            need = None if r is None else r + (room(s.z[i]) if callable(room) else room); fall = None if last is None else last + (-let_in * (1 + .0) + flare) * dz
            last = need if fall is None else fall if need is None else np.maximum(need, fall); out.append(last)
        out = np.array(out); s.R = cv2.GaussianBlur(np.concatenate([out[:, -8:], out, out[:, :8]], 1), (7, 5), 0)[:, 8:-8]
    def centre(s, z): return np.interp(-z, -s.z, s.c)
    def at(s, z, a):
        """Distance at height z, angle a in radians (0 front, + her left)."""
        i = np.clip(np.interp(-np.asarray(z), -s.z, np.arange(len(s.z))), 0, len(s.z) - 1.001); j = np.degrees(a) % 360 / 360 * s.n; i0, j0 = i.astype(int), j.astype(int) % s.n; u, v = i - i0, j - np.floor(j); j1 = (j0 + 1) % s.n; R = s.R; return (R[i0, j0] * (1 - v) + R[i0, j1] * v) * (1 - u) + (R[i0 + 1, j0] * (1 - v) + R[i0 + 1, j1] * v) * u
    def polar(s, V): y = V[:, 1] - s.centre(V[:, 2]); return np.arctan2(V[:, 0], -y), np.hypot(V[:, 0], y)
    def point(s, a, z, off=0.): a = np.radians(a); r = s.at(np.array([z]), np.array([a]))[0] + off; return np.array([np.sin(a) * r, s.centre(z) - np.cos(a) * r, z])


def limb(b, V, x, arm=True):
    """Where a point is on an arm or a leg: t (0 to 1 upper half, to 2 lower half, beyond: hand or foot), distance from the bone, direction away from it."""
    e = '.' + x
    if arm: a = b.arm[x]; S, E, d, f, L1, L2 = b.J['upperarm01' + e], b.J['lowerarm01' + e], a['d'], a['f'], a['L1'], a['L2']
    else: a = b.leg[x]; S, E, d, f, L1, L2 = b.J['upperleg01' + e], b.J['lowerleg01' + e], a['d'], a['f'], a['L1'], a['L2']
    m = unit(np.asarray(d, float) + np.asarray(f, float)); low = (V - E) @ m > 0; t1, t2 = (V - S) @ d / L1, (V - E) @ f / L2; t = np.where(low, 1 + np.maximum(t2, 0), np.minimum(t1, 1)); A = np.where(low[:, None], E + np.maximum(t2, 0)[:, None] * L2 * f, S + np.minimum(t1, 1)[:, None] * L1 * d); o = V - A; p = np.linalg.norm(o, axis=1); return t, p, o / (p[:, None] + 1e-9)


def pipe(t, p, use, room, let_in, L, end):
    """One radius for each place along a limb: at least the limb and the room, narrowing only slowly."""
    ts = np.linspace(-.1, end, 46); r = np.zeros(len(ts)); last = 0
    for i, k in enumerate(ts):
        m = use & (np.abs(t - k) < .06); need = (np.percentile(p[m], 80) if m.sum() > 5 else 0) + (room(k) if callable(room) else room); last = max(need, last - let_in * (ts[1] - ts[0]) * L); r[i] = last
    r = np.convolve(np.r_[r[:1].repeat(3), r, r[-1:].repeat(3)], np.ones(7) / 7, 'valid'); return lambda q: np.interp(q, ts, r)


class Net(wear.Cloth):
    """A garment as a net. V: where its corners were on the skin, X: where the cloth is at rest, W: which bones carry it. splits: {name: field over the cloth at rest}, see wear.Cloth."""
    def __init__(s, b, V, X, W, T, loose, splits={}, smooth=4, even=8, cuts=()):
        e = wear.edges_of(T); n = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1); free = (~wear.rims(T, len(V)))[:, None]
        for _ in range(smooth): X = X + .5 * free * (wear.lap(X, e, n) - X)
        for _ in range(even): W = W + .5 * (wear.lap(W, e, n) - W)
        A = np.concatenate([V, X, W], 1); side = {}
        for g in cuts: A, T, _ = wear.split(A, T, g(A[:, 3:6]), True)
        for k, g in splits.items(): A, T, src = wear.split(A, T, g(A[:, 3:6])); side = {i: v[src] for i, v in side.items()}; h = g(A[:, 3:6])[T]; side[k] = np.take_along_axis(h, np.abs(h).argmax(1)[:, None], 1)[:, 0] > 0
        s.V0, s.V, W = A[:, :3], A[:, 3:6], A[:, 6:]; s.T, s.side, s.pivot, s.b = T, side, b.pivot, b; s.e = e = wear.edges_of(T); s.n = np.maximum(np.bincount(e.ravel(), minlength=len(s.V)), 1); I = np.argsort(-W, 1)[:, :8]; w = np.take_along_axis(W, I, 1); s.wi, s.wt = I, w / w.sum(1, keepdims=True)
        s.loose = np.clip(loose(s.V), 0, 1); s.rest = np.linalg.norm(s.V[e[:, 0]] - s.V[e[:, 1]], axis=1); s.lines = {k: wear.chains(T, v) for k, v in side.items()}; s.lines['rim'] = wear.rim_loops(T, len(s.V)); s.rim = wear.rims(T, len(s.V)); s.pinned = {}; Q = s.V[s.rim]; C = s.V[T].mean(1); s.open = np.array([np.min(((Q - c) ** 2).sum(1)) for c in C]) < (.13 * b.H / 1.8) ** 2 if len(Q) else np.zeros(len(T), bool)
    stride = 1.      # how much a single leg carries this cloth
    def skin(s, G, P): return super().skin(*(together(s.b, G, P, s.stride) if s.stride < 1 else (G, P)))
    def pin(s, pts): return wear.pins(s.V, s.T, pts)
    def face(s, pts, way=-1, limit=None):
        """Points (x, z) looked at from the front (way -1) or from behind (1) -> places on the cloth at rest. limit: not farther back than this y."""
        pts = np.asarray(pts, float); C = s.V[s.T]; a, b, c = (C[:, i][:, [0, 2]] for i in range(3)); d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]); d = np.where(np.abs(d) < 1e-12, 1e-12, d); out = []
        for p in pts:
            u = ((p[0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (p[1] - a[:, 1])) / d; v = ((b[:, 0] - a[:, 0]) * (p[1] - a[:, 1]) - (p[0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / d; w = np.clip(np.stack([1 - u - v, u, v], 1), 0, 1); w /= w.sum(1, keepdims=True); q = (C * w[..., None]).sum(1); off = np.hypot(q[:, 0] - p[0], q[:, 2] - p[1]) + (0 if limit is None else 9. * (q[:, 1] > limit)); j = np.argmin(np.where(off < off.min() + .004, q[:, 1] * -way + 0 * off, 9)); out.append(q[j])
        return np.array(out)


def cut(b, parts, *keep):
    """Skin of these parts, cut where a field is below zero -> corners, bones, triangles."""
    V, W, T = wear.Cloth.cut_out(b, np.isin(b.face_part, [PARTS.index(x) for x in parts])); A = np.concatenate([V, W], 1)
    for f in keep: A, T, _ = wear.split(A, T, f(A[:, :3]), True)
    return A[:, :3], A[:, 3:], T


def longer(V, W, T, X, at, rings, weights):
    """Goes on below the open end at height `at`: rings(j) -> function (points of the end) -> new points; weights(points, own) -> bones."""
    for ring in [r for r in wear.rim_loops(T, len(V)) if np.abs(V[r, 2] - at).max() < 2e-3 and len(r) > 8]:
        last = ring; P0 = X[ring]
        for f in rings:
            Q = f(P0); n = len(V); V = np.concatenate([V, Q]); X = np.concatenate([X, Q]); W = np.concatenate([W, weights(Q, W[ring])]); new = np.arange(n, n + len(Q)); a, c, a2, c2 = last, np.roll(last, -1), new, np.roll(new, -1); T = np.concatenate([T, np.stack([c, a, a2], 1), np.stack([c, a2, c2], 1)]); last = new
    return V, W, T, X


BONES = lambda: B.data()['bones']


def together(b, G, P, own):
    """The legs as a wide skirt feels them. What both thighs do together carries the cloth (one sits, one bends); a stride does not, there a leg only pushes from inside.
    Else the skirt opens and shuts with every step like a bellows. own: how much of a single leg is left, more when a knee is lifted high."""
    G, P = dict(G), dict(P); R = G['root']; thigh, shin = ({x: Q.T @ G[n + '.' + x] for x in 'LR'} for n, Q in (('upperleg02', R), ('lowerleg01', R))); knee = {x: thigh[x].T @ shin[x] for x in 'LR'}
    half = lambda A, B_: A @ B.part_way(A.T @ B_, .5); T_, K = half(thigh['L'], thigh['R']), half(knee['L'], knee['R']); apart = np.degrees(np.arccos(np.clip((np.trace(thigh['L'].T @ thigh['R']) - 1) / 2, -1, 1))); own = own + (1 - own) * float(ease((apart - 55) / 45))
    for x in 'LR':
        e = '.' + x; U = R @ (T_ @ B.part_way(T_.T @ thigh[x], own)); G['upperleg02' + e] = U; P['lowerleg01' + e] = P['upperleg02' + e] + U @ (b.pivot['lowerleg01' + e] - b.pivot['upperleg02' + e]); G['lowerleg01' + e] = U @ (K @ B.part_way(K.T @ knee[x], own))
    return G, P


class Round:
    """A wide skirt goes round both legs as one: at every height the outline that closes round them, a finger's breadth away. A leg cannot slip through it, and between the legs the cloth is stretched.
    It counts while the thighs hang; on somebody who sits the cloth lies on them, there the skin alone holds it."""
    N, STEP = 28, .03
    def __init__(s, o, net, thick=.010):
        b = o.b; F = b.face_part; s.b, s.thick = b, thick * o.g; s.ids = np.unique(b.faces[np.isin(F, [PARTS.index(x) for x in ('thigh.L', 'thigh.R', 'shin.L', 'shin.R')])]); a = np.arange(s.N) * 2 * np.pi / s.N; s.U = np.stack([np.cos(a), np.sin(a)]); s.free = net.V[:, 2] < o.R + .06 * o.g; s.soft = ease((o.R + .06 * o.g - net.V[s.free, 2]) / (.20 * o.g))      # it begins softly below the hips
    def __call__(s, X, G, P, V):
        d = sum(unit(P['lowerleg01.' + x] - P['upperleg02.' + x]) for x in 'LR'); bent = np.degrees(np.arccos(np.clip(unit(d) @ -G['root'][:, 2], -1, 1))); k = 1 - float(ease((bent - 30) / 25))
        if k <= 0 or not s.free.any(): return X
        Y = X[s.free]; lo = Y[:, 2].min(); n = int((Y[:, 2].max() - lo) / s.STEP) + 2; Q = V[s.ids]; level = np.round((Q[:, 2] - lo) / s.STEP).astype(int); ok = (level >= -1) & (level <= n); H = np.full((n + 2, s.N), -9.); np.maximum.at(H, level[ok] + 1, Q[ok, :2] @ s.U)
        H = np.maximum(H[1:-1], np.maximum(H[:-2], H[2:])); q = H[np.clip(np.round((Y[:, 2] - lo) / s.STEP).astype(int), 0, n - 1)] + s.thick - Y[:, :2] @ s.U; j = q.argmin(1); deep = np.clip(q[np.arange(len(q)), j], 0, None) * k * s.soft; X = X.copy(); X[s.free, :2] = Y[:, :2] + s.U.T[j] * deep[:, None]; return X


def hanging(b, z0, coat=False):
    """Bones for cloth below the hips: it goes with the thighs, between them with both, and below the knee a little with the shins."""
    g = b.H / 1.8; names = BONES(); ix = names.index; kz = b.J['lowerleg01.L'][2]
    def of(P, own):
        W = np.zeros((len(P), len(names)), own.dtype); leg = .94 * ease((z0 + .02 * g - P[:, 2]) / (.20 * g)); left = ease((P[:, 0] / (.085 * g) + 1) / 2); low = .42 * ease((kz + .05 * g - P[:, 2]) / (.30 * g)); W[:, ix('root')] = 1 - leg
        if coat: leg = leg * (1 - .92 * ease((P[:, 1] - b.J['root'][1]) / (.07 * g)) * ease((P[:, 2] - b.J['root'][2] + .34 * g) / (.14 * g))); W[:, ix('root')] = 1 - leg      # the back of a jacket stays behind the hips when one sits
        for x, q in (('L', left), ('R', 1 - left)): W[:, ix('upperleg02.' + x)] = leg * q * (1 - low); W[:, ix('lowerleg01.' + x)] = leg * q * low
        return W
    return of


def neckline(b, kind, open_=0.):
    """Field over the skin: positive where the garment is."""
    g = b.H / 1.8; n0 = b.J['neck01']; nn = unit(np.array([0, -.42 if kind != 'collar' else -.56, .91])); up = dict(high=.040, collar=.020, round=.0, v=.004, wide=-.02)[kind] * g; c = n0 + np.array([0, -.012 * g, .004 * g]) + nn * up; f = lambda V: (c - V) @ nn
    if kind == 'v': th = b.V[b.marks['throat']]; deep = th[2] - .115 * g; return lambda V: np.where(V[:, 1] < n0[1] + .02 * g, np.minimum(f(V), np.maximum((np.abs(V[:, 0]) * 1.55 - (V[:, 2] - deep)) / 1.85, f(V) - .20 * g)), f(V))
    if kind == 'collar' and open_: deep = b.V[b.marks['throat']][2] - open_ * g; return lambda V: np.where(V[:, 1] < n0[1], np.minimum(f(V), (np.abs(V[:, 0]) - .72 * (V[:, 2] - deep)) / 1.23), f(V))
    return f


JAW = dict(normal={}, square=dict(jaw=.10, chin=.20, long=.010), narrow=dict(jaw=-.10, chin=-.12), round=dict(jaw=.05, chin=.10, long=-.016, full=.06), long=dict(jaw=-.03, long=.040, fwd=.012), pointed=dict(jaw=-.08, chin=-.28, long=.014), strong=dict(jaw=.07, chin=.12, long=.022, fwd=.026), weak=dict(jaw=-.04, chin=-.08, fwd=-.030))
NOSE = dict(normal={}, small=dict(out=-.022, wing=.86), long=dict(out=.030, down=.018), hooked=dict(out=.022, bump=.030, down=.016), broad=dict(wing=1.24, out=.004), upturned=dict(out=-.004, down=-.018, wing=.92), straight=dict(out=.012), snub=dict(out=-.014, down=-.012, wing=1.08))
BROWS = dict(normal=(1., 0., 0.), thick=(1.45, 0., 0.), heavy=(1.55, -.012, .0), thin=(.62, .004, .008), arched=(.85, .006, .022), straight=(1.1, -.004, -.018), bushy=(1.7, .0, .004))      # thickness, height, arch
EYES = dict(normal=(1., 1.), large=(1.12, 1.16), small=(.88, .88), narrow=(1.02, .74), round=(.96, 1.26), hooded=(1., .84))      # width, height
LIPS = dict(normal=(1., 0.), thin=(.98, -.5), full=(1.02, 1.), wide=(1.16, .1), narrow=(.84, .2))      # width, fullness
CHEEK = ('normal', 'hollow', 'high', 'full')
"""The words of look['face']: jaw, nose, brows, eyes, lips, cheek; lines 0 to 1 (else from the age); brow: colour of the brows. They change the skull, the profile and the drawing of the face."""


def moulded(b, face, heavy, sex, age, covered=False):
    """What makes this head and this belly their own: how far every corner of the skin at rest stands off the usual body."""
    V = b.V; m = {k: V[i] for k, i in b.marks.items()}; c = m['chin'][2]; h = m['crown'][2] - c; g = b.H / 1.8; W = np.zeros((len(V), len(BONES())), 'f4'); np.add.at(W, (np.arange(len(V))[:, None], b.wi), b.wt); share = lambda *n: W[:, [i for i, x in enumerate(BONES()) if x.startswith(n)]].sum(1); on = share('head', 'jaw'); x, y, z = V[:, 0] / h, (V[:, 1] - m['brow'][1]) / h, (V[:, 2] - c) / h; D = np.zeros_like(V); G = lambda u, s: np.exp(-(u / s) ** 2); front = 1 - ease((y - .18) / .42)
    j = JAW[face.get('jaw', 'normal')]; n = NOSE[face.get('nose', 'normal')]; ch = face.get('cheek', 'normal'); man = .012 if sex == 'm' and age > 14 else 0
    D[:, 0] += x * h * on * (j.get('jaw', 0) * G(z - .11, .17) * (1 - ease((y - .50) / .25)) + j.get('chin', 0) * G(z - .03, .09) * G(y, .30) + (j.get('full', 0) + .10 * heavy + (.05 if ch == 'full' else -.05 if ch == 'hollow' else 0)) * G(z - .22, .13) * front + (.035 if ch == 'high' else 0) * G(z - .36, .07) * front)
    D[:, 2] -= h * on * (j.get('long', 0) * G(z - .0, .13) * front + n.get('down', 0) * G(z - .32, .05) * G(x, .07) * G(y, .16)); D[:, 1] -= h * on * (j.get('fwd', 0) * G(z - .06, .09) * G(x, .16) * front + n.get('out', 0) * G(z - .33, .07) * G(x, .055) * G(y, .2) + n.get('bump', 0) * G(z - .425, .045) * G(x, .05) * G(y, .2) + man * G(z - .585, .035) * G(np.abs(x) - .09, .10) * front)
    D[:, 0] += x * h * on * (n.get('wing', 1) - 1) * G(z - .30, .05) * G(x, .09) * G(y, .12)
    if covered: e = m['ear.L']; D[:, 0] -= np.sign(x) * h * on * np.maximum(np.abs(x) - .312, 0) * .92 * (np.abs(V[:, 1] - e[1]) < .22 * h) * (np.abs(V[:, 2] - e[2]) < .30 * h)
    if heavy > 0:      # belly over the belt, a round neck, a second chin, thighs that touch
        J = b.J; torso = 1 - share('upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal', 'head', 'jaw', 'clavicle', 'shoulder'); X, Y_, Z = V[:, 0] / g, V[:, 1] / g, (V[:, 2] - J['root'][2]) / g; f = ease((.06 - Y_) / .14); bel = np.where(Z > .165, G(Z - .165, .150), G(Z - .165, .075)); D[:, 1] -= g * heavy * .095 * bel * f * G(X, .20) * torso; D[:, 2] -= g * heavy * .026 * G(Z - .11, .06) * f * G(X, .20) * torso; D[:, 0] += np.sign(X) * g * heavy * .024 * G(Z - .13, .11) * ease(np.abs(X) / .10) * torso; D[:, 1] -= g * heavy * .018 * G(Z - .36, .07) * G(np.abs(X) - .09, .06) * f * torso
        necks = share('neck'); o = V - np.stack([0 * x, np.interp(V[:, 2], [J['neck01'][2], J['head'][2]], [J['neck01'][1], J['head'][1]]), V[:, 2]], 1); D[:, :2] += (o / (np.linalg.norm(o, axis=1, keepdims=True) + 1e-9))[:, :2] * (g * heavy * .014 * necks)[:, None]; both = np.clip(on + necks, 0, 1); D[:, 2] -= h * heavy * .085 * G(z - .02, .07) * G(y - .22, .15) * G(x, .22) * both * .75; D[:, 1] -= h * heavy * .03 * G(z + .03, .07) * G(y - .22, .15) * G(x, .20) * both
        for q, e in ((1, 'L'), (-1, 'R')): t, p, o = limb(b, V, e, False); D += o * (share('upperleg01.' + e, 'upperleg02.' + e) * g * heavy * .022 * np.interp(t, (0, .15, .6, 1), (.2, 1, .7, 0)) * (1 + .5 * np.clip(-o[:, 0] * q, 0, 1)))[:, None]
    return D


ARMS = [n + x for x in ('.L', '.R') for n in ('upper arm', 'forearm', 'hand')]
LEGS = [n + x for x in ('.L', '.R') for n in ('thigh', 'shin', 'foot')]


def tube(rows):
    """Rings of points -> a net between them (outside where the rings turn round their own way)."""
    m = len(rows[0]); V = np.concatenate(rows); T = []; a = np.arange(m); c = np.roll(a, -1)
    for j in range(len(rows) - 1): T += [np.stack([a + j * m, c + j * m, a + j * m + m], 1), np.stack([c + j * m, c + j * m + m, a + j * m + m], 1)]
    T = np.concatenate(T); mid = V[:2 * m].mean(0); N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); q = ((V[T[:2 * m]].mean(1) - mid) * N[:2 * m]).sum(); return V, T if q > 0 else T[:, ::-1]


def lid(V, T, m, first=False):
    """Closes the first or the last ring."""
    i = np.arange(m) if first else np.arange(len(V) - m, len(V)); c = V[i].mean(0); n = len(V); e = {(p, q) for t in T for p, q in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}; a, b = i, np.roll(i, -1); turn = (int(a[0]), int(b[0])) in e; return np.r_[V, c[None]], np.r_[T, np.stack([b, a, np.full(m, n)] if turn else [a, b, np.full(m, n)], 1)]


def vessel(kind, c, f, n, up, r):
    """A cup or a glass round the axis up through c."""
    t = np.arange(36) * 2 * np.pi / 36; ring = lambda r, z: c + up * z + r * (np.cos(t)[:, None] * f + np.sin(t)[:, None] * n); low, high = (-.040, .078) if kind == 'cup' else (-.046, .092); P, T = tube([ring(r * .80, low), ring(r * .81, low + .002), ring(r, .010), ring(r * 1.10, high), ring(r * 1.03, high), ring(r * .97, .012), ring(r * .78, low + .006)]); P, T = lid(P, T, 36, first=True); return *lid(P, T, 36), ring, high


def block(c, a, b, d):
    """A flat thing with six sides, each with its own corners, so that the edges stay hard."""
    V, T = [], []
    for u, v, w in ((a, b, d), (b, a, -d), (b, d, a), (d, b, -a), (d, a, b), (a, d, -b)): n = len(V); V += [c + w - u - v, c + w + u - v, c + w + u + v, c + w - u + v]; f = [(n, n + 1, n + 2), (n, n + 2, n + 3)]; T += f if np.cross(u, v) @ w > 0 else [t[::-1] for t in f]
    return np.array(V), np.array(T)


class Outfit:
    plain = False      # True for the people of this file themselves, False for a figure of a film that builds on it and has its own cut
    calm = None      # the calm drawing: folds only where an edge pulls, no specks of shadow, one line between arm and body, small eyes by size. None: on for the people of this file, off for the figures of a film, whose artist sets free lines on purpose; a film may write calm = True into its class
    """The clothes, the hair and the face of one person, made once."""
    def __init__(s, look, b=None, cast={}):
        s.plain = type(s) is PLAIN; s.calm = s.plain if type(s).calm is None else type(s).calm; s.look = l = full(look); s.own = b = b or body_of(l, cast); who = {**(cast.get(l['body'].get('who')) or bodies.TYPES.get(l['body'].get('who')) or {}), **{k: v for k, v in l['body'].items() if k != 'who'}}; s.heavy = float(np.clip(who.get('heavy', (who.get('weight') or 0) * 1.05 - .05), 0, 1.3)); s.sex = who.get('sex', 'm')[0]; s.age = who.get('age', 30); s.marks = {k: b.V[i].copy() for k, i in b.marks.items()}; s.drawn = float(np.clip((1. if s.calm else 0.) if l['drawn'] is None else l['drawn'], 0, 1)); D = moulded(b, l['face'], s.heavy, s.sex, s.age, l['hair']['style'] in ('bob', 'long')); s.hands = ()
        if s.drawn: W = np.zeros((len(b.V), len(BONES())), 'f4'); np.add.at(W, (np.arange(len(b.V))[:, None], b.wi), b.wt); D += freehand.limbs(b, b.V, W, BONES(), limb, s.drawn); s.hands = freehand.hands(b, W, BONES())
        ix = np.nonzero(np.abs(D).max(1) > 1e-5)[0]; s.more = ix, D[ix]; b = copy.copy(b); b.V = b.V + D; b.__dict__.pop('soft', None); s.b = b; s.sleeve_end = 0.; s.leg_end = 9.; s.g = g = b.H / 1.8; s.k = b.H / 1.28; J = b.J; s.m = m = s.marks; s.h = m['crown'][2] - m['chin'][2]; s.R = J['root'][2]; s.waist = s.R + .125 * g; s.garments = []; s.rules = []; s.hide = [('cap', 'head', .004), ('head', 'neck', .012), ('head', 'top', .03), ('head', 'collar', .01)]; s.c = Colours(l)
        F = b.face_part; of = lambda *n: np.unique(b.faces[np.isin(F, [PARTS.index(x) for x in n])]); s.solid = of('head', 'neck', 'torso', 'hips', 'upper arm.L', 'upper arm.R', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R'); W = np.zeros((len(b.V), len(BONES())), 'f4'); np.add.at(W, (np.arange(len(b.V))[:, None], b.wi), b.wt); s.armshare = lambda W_: W_[:, [i for i, n in enumerate(BONES()) if n.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal'))]].sum(1)
        trunk = of('torso', 'hips'); s.trunk = trunk[s.armshare(W[trunk]) < .25]; s.hips = np.unique(np.r_[s.trunk, of('thigh.L', 'thigh.R')]); s.low = np.unique(np.r_[s.hips, of('shin.L', 'shin.R')])
        top, low, coat = l['top'], l['bottom'], l['coat']; dress = top and top['kind'] == 'dress'
        tucked = top and (top.get('tucked') if top.get('tucked') is not None else top['kind'] in ('shirt', 'blouse') and not dress)
        if low and not dress: s.trousers(low, tucked) if low['kind'] != 'skirt' else s.skirt(low, tucked)
        if top: s.top(top, tucked, dress, coat)
        if coat: s.coat(coat)
        if l['apron']: s.apron(l['apron'])
        s.shoes(l['shoes'], l); s.hair(l['hair'])
        if l['beard']: s.beard(l['beard'])
        if l['hat']: s.hat(l['hat'])
        if l['watch']: s.watch(l['watch'] if isinstance(l['watch'], dict) else {})
        for side, q in (l['holds'] or {}).items(): s.thing(side[0].upper(), q) if side != 'both' else s.both(q)
        if s.drawn: s.freehand()

    def dip(s, V): return .085 * s.g * s.heavy * ease((.02 * s.g - V[:, 1]) / (.15 * s.g))      # the belt of a heavy person sits lower in front, below the belly

    def fleshed(s, G, V):
        """The skin of the usual body -> the skin of this one."""
        ix, D = s.more
        if len(ix):
            b = s.own; V = V.copy(); out = np.zeros_like(D); names = BONES()
            for c in range(b.wi.shape[1]):
                for i in np.unique(b.wi[ix, c]): m = b.wi[ix, c] == i; out[m] += b.wt[ix[m], c][:, None] * (D[m] @ G[names[i]].T)
            V[ix] += out
        return freehand.grown(V if len(ix) else V.copy(), s.hands, s.drawn) if s.hands else V

    def add(s, name, net, colour, pieces, **more): g = dict(name=name, net=net, tone=two(colour), pieces=pieces, shapes=[], lines={}, folds={}, soft=dict(thick=.006, stiff=(110., 3000.), drag=12.), eps=5., blur=4.5, thin=5.); g.update(more); s.garments.append(g); return g
    def garment(s, name): return next((g for g in s.garments if g['name'] == name), None)

    # ---- cloth round the trunk, with or without sleeves
    def upper(s, hem, sleeve, neck, room=.012, let_in=.5, flare=0., arm_room=.013, arm_let=.12, cuff=0., use=None, cuts=(), splits={}, loose=None, tuck=None, wide=0., coat=False):
        b, g, J = s.b, s.g, s.b.J; z0 = s.R - .005 * g; pit = J['upperarm01.L'][2] - .115 * g; SL = sleeve; armed = SL > 0
        t_of = lambda V: np.where(V[:, 0] > 0, limb(b, V, 'L')[0], limb(b, V, 'R')[0]); stop = lambda V: (SL - t_of(V)) * b.arm['L']['L1']
        parts = ['torso', 'hips', 'neck', 'thigh.L', 'thigh.R'] + ARMS; near_arm = lambda V: np.where(V[:, 0] > 0, limb(b, V, 'L')[1], limb(b, V, 'R')[1]) < .115 * g; far = lambda V: np.where((np.abs(V[:, 0]) > J['upperarm01.L'][0] - .02 * g) & near_arm(V), stop(V), .5) if armed else np.minimum(.5, 0 * V[:, 0] + .5 - (np.abs(V[:, 0]) > J['upperarm01.L'][0] - .004 * g))
        V, W, T = cut(b, parts, lambda V: V[:, 2] - max(hem, z0), neck, far if armed else lambda V: J['upperarm01.L'][0] - .012 * g - np.abs(V[:, 0]) + np.maximum(0, J['upperarm01.L'][2] - V[:, 2]) * .18)
        N = B.normals(V, T); hang = Hang(b, s.low if use is None else use, pit + .06 * g, min(hem, z0) - .02, lambda z: g * (room + .0 * z), let_in if hem > z0 - .3 * g or wide == 0 else .25, flare); wa = s.armshare(W) if armed else np.zeros(len(V)); a, r = hang.polar(V); low = ease((pit + .055 * g - V[:, 2]) / (.10 * g)); u = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); out = np.maximum(hang.at(V[:, 2], a) - r, .004); out = out if tuck is None else out + (np.minimum(out, .008 * g) - out) * ease((tuck(V) + .065 * g - V[:, 2]) / (.065 * g)); D = (u * out[:, None]) * low[:, None] + N * ((room * .8 + .003) * g * (1 - low))[:, None]
        if armed:
            for x, q in (('L', 1), ('R', -1)):
                t, p, o = limb(b, V, x); on = (V[:, 0] * q > 0) & (wa > .5); rad = pipe(t, p, on & (t > .15), lambda k: g * arm_room * (1 - (.75 * cuff) * ease((k - 1.72) / .12)), arm_let if not cuff else arm_let + .0, b.arm[x]['L1'], SL + .02) if not s.drawn or s.covered and not coat else s.sleeve(t, p, on, arm_room, arm_let, cuff, b.arm[x]['L1'], SL); far_ = ease((t - .22) / .25); da = o * (rad(t) - p)[:, None] * far_[:, None] + N * (arm_room * g * (1 - far_))[:, None]; m = V[:, 0] * q > 0; D[m] = D[m] * (1 - wa[m, None]) + da[m] * wa[m, None]
        X = V + D
        if hem < z0:
            n = max(2, int(round((z0 - hem) / (.035 * g)))); a0 = None
            def ring(z):
                def f(P): a, _ = hang.polar(P); return s.flaring(hang, z0, hem, wide)(a, z)
                return f
            V, W, T, X = longer(V, W, T, X, z0, [ring(z) for z in np.linspace(z0, hem, n + 1)[1:]], hanging(b, z0, coat))
        s.armed = armed; net = Net(b, V, X, W, T, loose or (lambda V: 0 * V[:, 0] + .3), splits, 5, 8, cuts); net.hang = hang; net.t_of = t_of; net.pit = pit; net.hem = hem
        if armed: s.shouldered(net, coat)
        return net

    def sleeve(s, t, p, on, room, let, cuff, L, SL):
        """A sleeve as it hangs: it keeps its width down to the hem or gets wider; a long one falls in a bag over the cuff."""
        g, k = s.g, s.drawn; wide = pipe(t, p, on & (t > .15), g * room * (1 + .30 * k), let * (1 - k) - (.10 if SL < 1 else -.015) * k, L, SL + .02)
        if not cuff: return wide
        near = pipe(t, p, on & (t > 1.5), g * room * .30, .9, L, SL + .02); return lambda q: wide(q) + (np.minimum(near(q), wide(q)) - wide(q)) * ease((q - 1.76) / .11) * cuff

    def freehand(s):
        """Everything that hangs gets a finer net for the drawing, with its folds (freehand.py). The coarse one goes on swinging."""
        for g in s.garments:
            if g.get('rigid') or not hasattr(g['net'], 'hang'): continue
            net = g['swings'] = g['net']; f = g['net'] = freehand.Fine(net); g['pieces'] = [(n, f.each(m)) for n, m in g['pieces']]; g.get('stripes') and s.stripes(g, s.look['top'])
            if s.covered and g['name'] == 'top': continue
            if getattr(net, 't_of', None) and s.armed_(net): f.slack = s.air(f, net)
            s.drapes(g, f)

    def drapes(s, g_, f):
        """The few folds of a garment, each from the place where the cloth pulls: arm pit, waist, elbow, crotch, knee, ankle. They get deeper on the side that is pressed together."""
        b, g, h = s.b, s.g, f.hang; on = {n: np.isin(np.arange(len(f.V)), f.T[m]) for n, m in g_['pieces']}; name = g_['name']; heavy = 1.25 if name == 'coat' else 1.; zw = s.waist
        of = lambda *names: lambda n: n in names
        def way(d, f_, n0): n1 = unit(n0 - (n0 @ np.asarray(d)) * np.asarray(d)); return n1, np.cross(d, n1)
        if name in ('top', 'coat') and name in on:
            pit, hem = f.coarse.pit, f.coarse.hem; tucked = hem > zw - .06 * g - .1 * s.heavy; body = on[name]; at = lambda a, z: h.point(a, z); add = lambda pts, wide, deep, base, ends=None, **k: f.drape(body, [at(*p) for p in pts], wide * g * heavy, deep * g * heavy, base, None if ends is None else [at(*p) for p in ends], of=of(name), **k)
            for q, odd in ((1, 0.), (-1, 1.)):
                side = [(90 * q, zw + .14 * g), (90 * q, zw - .02 * g)]; front = [(24 * q, zw + .16 * g), (24 * q, zw - .01 * g)]
                add([(88 * q, pit - .004 * g), (68 * q, pit - (.040 + .012 * odd) * g), (46 * q, pit - (.085 + .02 * odd) * g)], .042, .0165, .75)
                add([(100 * q, pit - .010 * g), (120 * q, pit - .055 * g), (142 * q, pit - .115 * g)], .042, .0165, .75)
                z1, z2 = zw + (.062 - .022 * odd) * g, zw + (.004 + .022 * odd) * g
                add([(104 * q, z1 + .012 * g), (78 * q, z1), (52 * q, z1 - .012 * g), (34 * q, z1 - .020 * g)], .038, .0190, .55 + .15 * odd, side); add([(104 * q, z2 + .008 * g), (80 * q, z2), (58 * q, z2 + .004 * g), (44 * q, z2 + .012 * g)], .034, .0170, .32, side)
                add([(84 * q, z1 - .012 * g), (112 * q, z1 - .004 * g), (136 * q, z1 - .018 * g), (152 * q, z1 - .030 * g)], .038, .0190, .55, side)
                if not tucked: [f.drape(body, [at(a * q, z) for z in np.linspace(hem, hem + up * g, 5)], .024 * g * heavy, .0085 * g * heavy, .75, of=of(name), side=sd * q, line=0) for a, up, sd in (((26, .075, 1), (118, .100, -1)) if q > 0 else ((58, .100, -1), (140, .070, 1)))]      # the hem is never one smooth ring
                if not tucked and name == 'top': z3 = hem + (.050 + .02 * odd) * g; add([(100 * q, z3), (76 * q, z3 + .004 * g), (56 * q, z3 + .016 * g)], .030, .0130, .35, side)
        if g_.get('hangs') and g_.get('flutes'):
            for i, l in enumerate(g_['flutes']): f.drape(on[name], l, (.040, .052)[i % 2] * g, (.0150, .0190, .0130)[i % 3] * g, .85, of=of(name), side=1 if i % 2 else -1, line=0)
        for x, q in (('L', 1), ('R', -1)):
            arm = 'sleeve' + x if 'sleeve' + x in on else 'armc' + x if 'armc' + x in on else None
            if arm:
                a = b.arm[x]; S, E = b.J['upperarm01.' + x], b.J['lowerarm01.' + x]; inn = unit(np.asarray(a['f']) - (np.asarray(a['f']) @ a['d']) * np.asarray(a['d'])); long = float(f.t_of(f.V[on[arm]]).max())
                def pt(t, v, r=.065): d, L, O = (np.asarray(a['d']), a['L1'], S) if t < 1 else (np.asarray(a['f']), a['L2'], E); n1, n2 = way(d, None, inn); return O + d * L * (t if t < 1 else t - 1) + r * g * (np.cos(np.radians(v)) * n1 + np.sin(np.radians(v)) * n2)
                add = lambda pts, wide, deep, base, ends=None, **k: f.drape(on[arm], [pt(*p) for p in pts], wide * g * heavy, deep * g * heavy, base, ends, of=of(arm), **k); press = [pt(.80, 0), pt(1.20, 0)]
                for w in (1, -1): add([(.20, 95 * w), (.32, 50 * w), (.50, 12 * w)], .030, .0120, .7)
                if long > 1.2:
                    for w in (1, -1): add([(.97, 12 * w), (.93, 58 * w), (.82, 108 * w)], .026, .0100, .22, press); add([(1.05, 14 * w), (1.10, 62 * w), (1.21, 108 * w)], .026, .0100, .22, press)
                if long > 1.8: add([(1.70, -40), (1.68, 30), (1.62, 95)], .022, .0075, .62); add([(1.56, 220), (1.55, 160), (1.50, 100)], .024, .0075, .5)
            leg = 'low' + x
            if leg in on:
                l = b.leg[x]; S, E = b.J['upperleg01.' + x], b.J['lowerleg01.' + x]; F, O = np.array([0, -1., 0]), np.array([q, 0, 0.]); long = float((s.R - f.V[on[leg]][:, 2].min()) / (s.R - b.leg[x]['up']))
                def pt(t, v, r=.09): d, L, o = (np.asarray(l['d']), l['L1'], S) if t < 1 else (np.asarray(l['f']), l['L2'], E); v = np.radians(v); return o + d * L * (t if t < 1 else t - 1) + r * g * (np.cos(v) * F + np.sin(v) * O)
                add = lambda pts, wide, deep, base, ends=None, **k: f.drape(on[leg], [pt(*p) for p in pts], wide * g, deep * g, base, ends, of=of(leg), **k); hip, knee = [pt(-.12, 0), pt(.16, 0)], [pt(.84, 180), pt(1.16, 180)]
                add([(.10, -62), (.10, -20), (.03, 30)], .030, .0105, .55, hip); add([(.18, -66), (.21, -25), (.18, 22)], .030, .0095, .30, hip); add([(.16, 215), (.21, 180), (.17, 140)], .032, .0100, .5)
                if long > .8:
                    for w in (1, -1): add([(1.0, 180 - 12 * w), (1.02, 180 - 62 * w), (1.07, 180 - 112 * w)], .028, .0100, .28, knee); add([(1.12, 180 - 12 * w), (1.18, 180 - 58 * w), (1.27, 180 - 98 * w)], .028, .0095, .18, knee)
                    add([(1.86, -60, .06), (1.87, 0, .06), (1.82, 62, .06)], .024, .0085, .62); add([(1.76, 120, .06), (1.75, 170, .06), (1.70, 225, .06)], .026, .0085, .55)

    def armed_(s, net): return bool(net.side.get('sleeve') is not None and net.side['sleeve'].any())

    def air(s, f, net):
        """How much wider than the arm each place of a sleeve is."""
        b, g = s.b, s.g; W = np.zeros((len(net.V), len(BONES())), 'f4'); np.add.at(W, (np.arange(len(net.V))[:, None], net.wi), net.wt); on = freehand.grow(s.armshare(W), f.levels) > .5; out = []; arm = np.unique(b.faces[np.isin(b.face_part, [PARTS.index(x) for x in ARMS])]); A = b.V[arm]
        for x, q in (('L', 1), ('R', -1)):
            t, p, _ = limb(b, A, x); r = pipe(t, p, (A[:, 0] * q > 0) & (t > .15), 0., 9., b.arm[x]['L1'], 2.); t, p, _ = limb(b, f.V, x); i = np.nonzero(on & (f.V[:, 0] * q > 0) & (t > .15))[0]; out.append((x, i, t[i], np.clip(p[i] - r(t[i]) - .004 * g, 0, .05 * g) * ease((t[i] - .2) / .3) * .75))
        return out

    def shouldered(s, net, coat=False):
        """From the neck to the outer point of the shoulder one line that falls by 14 degrees (a little more when the arms hang), there a clear corner, from it the sleeve hangs down. The point lies 1.4 widths of the head from the middle (woman 1.25); heavy people are rounder."""
        b, g = s.b, s.g; fem = s.sex == 'f'; Sy = b.J['upperarm01.L'][1]; V = net.V.copy(); x = np.abs(V[:, 0]) / g; dy = (V[:, 1] - Sy) / g; up = B.normals(V, net.T)[:, 2] > .05; x0, x1 = .082, (.205 if fem else .222) + (.006 if coat else 0); at_ = up & (np.abs(x - x0) < .012) & (np.abs(dy) < .05)
        if not at_.any(): return
        top = V[at_, 2].max() - (.008 * g if coat and s.plain else 0); fall = np.tan(np.radians((15 if s.plain else 12) if coat else 14)); line = lambda x_: top / g - fall * (x_ - x0) - 5. * dy ** 2; zl = line(np.clip(x, x0, x1)) * g; near = np.clip((V[:, 2] - zl) / g / .13 + 1.25, 0, 1)
        k = ease((x - .068) / .02) * ease((x1 + .018 - x) / .018) * ease(near) * ease((.080 - np.abs(dy)) / .030) * (1 - .45 * min(1, s.heavy)); V[:, 2] += np.where(up, k, 0) * (zl - V[:, 2]) * np.where(zl > V[:, 2], 1., .8); net.V = V; s.tip = np.array([x1 * g, Sy, top - fall * (x1 - x0) * g])
        n = BONES(); D = np.zeros((len(V), len(n)), 'f4'); np.add.at(D, (np.arange(len(V))[:, None], net.wi), net.wt); arm = {q: [i for i, m in enumerate(n) if m.startswith(('upperarm', 'lowerarm')) and m.endswith(q)] for q in 'LR'}
        for q, sg in (('L', 1), ('R', -1)): kk = np.where((V[:, 0] * sg > 0) & up, k * (.9 if coat else .6), 0)[:, None]; take = (D[:, arm[q]] * kk).sum(1); D[:, arm[q]] *= 1 - kk; D[:, n.index('clavicle.' + q)] += take
        for _ in range(3): D = D + np.where((x > .05) & (V[:, 2] > top - .17 * g) & up, .5, 0)[:, None] * (wear.lap(D, net.e, net.n) - D)
        I = np.argsort(-D, 1)[:, :8]; w = np.take_along_axis(D, I, 1); net.wi, net.wt = I, w / w.sum(1, keepdims=True); net.rest = np.linalg.norm(V[net.e[:, 0]] - V[net.e[:, 1]], axis=1)

    def seam_of(s, wide=0.):
        """The arm hole: from the shoulder to the arm pit."""
        J, g = s.b.J, s.g; Sx, Sz = J['upperarm01.L'][0] - (.022 - wide) * g, J['upperarm01.L'][2]; hole = lambda V, q: np.minimum(V[:, 0] * q - Sx, (1.15 * (V[:, 0] * q - Sx) + V[:, 2] - Sz + .118 * g) / 1.52); return lambda V: np.maximum(hole(V, 1), hole(V, -1))

    def top(s, l, tucked, dress, coat):
        g, b, R = s.g, s.b, s.R; kind = l['kind']; loose = l['loose']; neck = l['neck'] or dict(shirt='collar', blouse='collar', pullover='round', tshirt='round', dress='round').get(kind, 'round'); slv = {'long': 1.97, 'short': .62, 'none': 0.}[l['sleeve']] if isinstance(l['sleeve'], str) else l['sleeve']; collar = neck == 'collar'; slv = 1.93 if collar and slv > 1.5 else slv; slv = min(slv, 1.86) if s.look['watch'] and slv > 1.5 else slv; s.sleeve_end = max(s.sleeve_end, slv)
        hem = s.waist - (.035 + .085 * s.heavy) * g if tucked else R - .045 * g if kind != 'dress' else s.waist - float(l.get('length') or .62)
        room = dict(shirt=.013, blouse=.010, pullover=.017, tshirt=.012, dress=.007).get(kind, .013) * (.4 + .6 * loose); let = dict(shirt=.30, blouse=.55, pullover=.22, tshirt=.28, dress=.9).get(kind, .3); ar = dict(shirt=.013, blouse=.011, pullover=.017, tshirt=.018, dress=.010).get(kind, .013) * (.4 + .6 * loose)
        s.covered = bool(s.look['coat'] or s.look['apron'])
        if s.drawn and not s.covered: room, let = room * (1 + (.55 if kind != 'dress' else .15) * s.drawn), let * (1 - (.80 if kind != 'dress' else 0.) * s.drawn)      # it falls from the chest and the shoulder blades, not into the hollows
        nf = neckline(b, neck, 0. if s.look['tie'] or l.get('closed') else .050); zw = s.waist
        if s.look['tie'] and collar: low_, y_ = nf, b.J['neck01'][1]; nf = lambda V: low_(V) + .024 * g * np.exp(-(V[:, 0] / (.034 * g)) ** 2) * (V[:, 1] < y_)      # buttoned up: behind the knot there is shirt, no skin
        pit = b.J['upperarm01.L'][2] - .115 * g; drop = lambda V: np.clip((pit - V[:, 2]) / (pit - min(hem, zw)), 0, 1)
        if tucked: grow = lambda z: room
        cuffs = slv > 1.5; seam = s.seam_of(); sp = dict(sleeve=seam); end = (lambda V: (slv - net_t(V)) * b.arm['L']['L1'])
        net_t = lambda V: np.where(V[:, 0] > 0, limb(b, V, 'L')[0], limb(b, V, 'R')[0]); armside = lambda V: (np.abs(V[:, 0]) > b.J['upperarm01.L'][0] - .03 * g) & (np.where(V[:, 0] > 0, limb(b, V, 'L')[1], limb(b, V, 'R')[1]) < .115 * g)
        if slv > 0: sp['cuff'] = lambda V: np.where(armside(V), end(V) - (.055 if collar and cuffs else .022 if kind != 'pullover' else .05) * g, .5)
        if not tucked: sp['hem'] = lambda V: V[:, 2] - hem - (.018 if kind != 'pullover' else .05) * g
        if not collar and neck != 'v': sp['neck'] = lambda V: nf(V) - (.016 if kind != 'pullover' else .024) * g
        soft = lambda V: np.where(armside(V) & (V[:, 2] > 0), .30 * np.clip(net_t(V) - .3, 0, 1), .55 * drop(V) * (0.6 if tucked else 1.)) if kind != 'dress' else np.where(armside(V) & (V[:, 2] > zw), .25, np.clip((s.R + .02 * g - V[:, 2]) / (.45 * g), 0, 1) ** .8)
        net = s.upper(hem, slv, nf, room, let, .0 if kind != 'dress' else .55 + .5 * loose, ar, .10 if kind != 'tshirt' else .02, 1. if cuffs and kind != 'pullover' or kind == 'pullover' else 0., cuts=(), splits=sp, loose=soft, tuck=(lambda V: zw - .012 * g - s.dip(V)) if tucked else None) if kind != 'dress' else s.dress(hem, slv, nf, room, ar, sp, soft, loose)
        x = net.V[net.T].mean(1)[:, 0]; S_ = net.side['sleeve']; pieces = [('top', ~S_)] + ([('sleeveL', S_ & (x > 0)), ('sleeveR', S_ & (x < 0))] if slv > 0 else [])
        if slv <= 0: pieces = [('top', np.ones(len(net.T), bool))]
        elif coat:
            C_ = net.V[net.T].mean(1); t_ = net_t(C_); pieces = [(n, m if n == 'top' else m & (t_ > 1.72)) for n, m in pieces]
            if s.plain: nk = b.J['neck01']; ax_ = np.abs(C_[:, 0]); under = (C_[:, 2] > pit) & ((ax_ > .11 * g) | (ax_ > .066 * g) & (C_[:, 1] > nk[1] - .035 * g) | (C_[:, 1] > nk[1]) & (np.hypot(ax_, C_[:, 1] - nk[1]) > .062 * g)); pieces = [(n, m & ~under if n == 'top' else m) for n, m in pieces]      # shoulders and upper back of the shirt lie under the coat in every pose
        G_ = s.add('top', net, l['colour'], pieces, lines=dict(top=[k for k in ('hem', 'neck') if k in sp], sleeveL=['cuff'], sleeveR=['cuff']), seam=slv > 0 and not coat); l.get('stripes') and s.stripes(G_, l); s.folds_top(G_, tucked, slv); s.collared = False
        if collar: s.collar('collar', l.get('collar', l['colour']), .034, .046 if kind == 'shirt' else .040, open_=0. if s.look['tie'] else 1., **(dict(nape=.007, lean=.10) if s.plain and s.look['coat'] else {})); s.placket(G_, hem, s.look['tie'])
        if tucked: s.rules += [('top', 'low'), ('top', 'belt')]
        else: s.rules += [('low', 'top'), ('legL', 'top'), ('legR', 'top')]
        s.rules += [('neck', 'top')]
        if isinstance(s.look['tie'], (str, dict)) and collar: s.tie(s.look['tie'] if isinstance(s.look['tie'], str) else s.look['tie']['colour'])
        if kind == 'dress': net.stride = float(np.clip(1.15 - .75 * loose, .3, 1)); net.round = Round(s, net); s.lies_under('top'); s.leg_end = hem + .10; z0 = R - .005 * g; s.flowing(G_, 'top', s.flaring(net.hang, z0, hem, .16 * loose), z0, hem)

    def dress(s, hem, slv, nf, room, ar, sp, soft, loose):
        """Close to the body down to the waist, wide below it."""
        g, b = s.g, s.b; return s.upper(hem, slv, nf, room, .8, 0., ar, .10, 0., splits=sp, loose=soft, wide=.16 * loose)

    # ---- trousers, shorts
    def trousers(s, l, tucked):
        b, g, J = s.b, s.g, s.b.J; loose = l['loose']; up = b.leg['L']['up']; short = l['kind'] == 'shorts'; belt = s.look['belt']; top = s.waist - .020 * g; z1 = up + .055 * g; s.leg_end = end = s.R - (.36 if l.get('length') is None else l['length']) * g if short else z1
        V, W, T = cut(b, ['torso', 'hips'] + LEGS, lambda V: V[:, 2] - max(end, z1), lambda V: top + .012 * g * np.sin(np.clip(V[:, 1] / (.12 * g), -1, 1) * np.pi / 2) - s.dip(V) - V[:, 2]); N = B.normals(V, T); hang = Hang(b, s.trunk, top + .04 * g, s.R - .10 * g, .010 * g, .9); a, r = hang.polar(V); D = N * .010 * g; leg_ = s.R - .02 * g
        for x, q in (('L', 1), ('R', -1)):
            t, p, o = limb(b, V, x, False); on = V[:, 0] * q > 0; rad = pipe(t, p, on & (t > .2), lambda k: g * .013 * loose, .13 / (.35 + .65 * loose), b.leg[x]['L1'], 2.); w = (ease((t - .16) / .22) * .80 * on)[:, None]; D = np.where(on[:, None], D * (1 - w) + o * (np.maximum(rad(t) - p, .006 * g))[:, None] * w, D)
        X = V + D
        if not short:
            low = .034 * g
            def ring(f): return lambda P: np.stack([P[:, 0] + .10 * f * (P[:, 0] - np.sign(P[:, 0]) * J['foot.L'][0]), P[:, 1] + f * .10 * (P[:, 1] - J['foot.L'][1]) - .004 * f * g, z1 + (low + .010 * g * np.clip(-(P[:, 1] - J['foot.L'][1]) / (.05 * g), -1, 1) - z1) * f], 1)
            V, W, T, X = longer(V, W, T, X, z1, [ring(f) for f in (.34, .67, 1.)], lambda Q, own: only(own, ('lowerleg01', 'lowerleg02')))
        e_ = end if short else .034 * g; net = Net(b, V, X, W, T, lambda V: .38 * np.clip((s.R - .05 * g - V[:, 2]) / (s.R - e_), 0, 1) ** .8, dict(middle=lambda V: V[:, 0] + 1e-5, **({'cuff': lambda V: V[:, 2] - end - .024 * g} if short else {}), **({} if not belt else {'belt': lambda V: V[:, 2] - top + .035 * g})), 5, 8); net.hang = hang; m = net.side['middle']; body = np.ones(len(net.T), bool); beltm = net.side['belt'] & (net.V[net.T].mean(1)[:, 2] > top - .06 * g) if belt else ~body
        pieces = [('lowL', m & ~beltm), ('lowR', ~m & ~beltm)] + ([('belt', beltm)] if belt else []); G_ = s.add('low', net, l['colour'], pieces, soft=dict(thick=.006, stiff=(420., 3600.), drag=16.), lines=dict(lowL=['cuff'] if short else [], lowR=['cuff'] if short else []), eps=5.5, blur=5., belt=belt, top=top); s.folds_low(G_, short, end); s.rules += [('legL', 'lowL'), ('legR', 'lowR'), ('lowL inside', 'legL'), ('lowR inside', 'legR')] + ([('lowL', 'belt'), ('lowR', 'belt')] if belt else [])

    def shoes(s, l, look):
        b, g, J, L = s.b, s.g, s.b.J, s.b.leg['L']; k = s.k; kind = l['kind']; up = L['up']; toe = lambda V: (J['foot.L'][1] - V[:, 1]) / L['toe']; s.sock = None; of = lambda *n: np.isin(b.face_part, [PARTS.index(x) for x in n]); high = dict(boot=.16, trainer=.012, pump=-.016).get(kind, .004) * g
        if kind != 'pump' and look.get('sock'): s.sock = wear.Cloth(b, of('shin.L', 'shin.R', 'foot.L', 'foot.R'), lambda V: np.minimum(up + .16 * g - V[:, 2], V[:, 2] - .035 * k), lambda V: np.full(len(V), .0045 * g), lambda V: np.zeros(len(V)), smooth=2, finer=1)
        open_ = (lambda V: up + high - V[:, 2]) if kind != 'pump' else (lambda V: np.interp(toe(V), (-.40, -.25, -.05, .40, .58, .66, .74), (.082, .074, .052, .042, .046, .070, .13)) * g - V[:, 2])
        s.shoe = {x: wear.Cloth(b, of('foot.' + x, 'shin.' + x), open_, lambda V: np.where(V[:, 2] > .022 * k, .0055 if kind != 'boot' else .010, .003) * g, lambda V: np.zeros(len(V)), dict(sole=lambda V: V[:, 2] - g * ((.030 if kind == 'trainer' else .017) + .006 * np.clip(toe(V), 0, 1)), cap=lambda V: toe(V) - .74, heel=lambda V: -.06 - toe(V)), smooth=2, finer=1) for x in 'LR'}; s.shoekind = kind

    # ---- skirt, jacket, coat, tie
    def skirt(s, l, tucked):
        """From the waist over the hips and then free: the lower it hangs, the more it swings after the legs."""
        b, g = s.b, s.g; loose = l['loose']; top = s.waist - .020 * g; long = float(l.get('length') or .56); hem = s.waist - long; z0 = s.R - .005 * g; V, W, T = cut(b, ['torso', 'hips'] + LEGS, lambda V: V[:, 2] - max(hem, z0), lambda V: top - s.dip(V) - V[:, 2]); hang = Hang(b, s.low, top + .04 * g, min(hem, z0) - .02, .012 * g, .25); a, rr = hang.polar(V); u = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); X = V + u * np.maximum((hang.at(V[:, 2], a) - rr) * ease((top + .02 * g - V[:, 2]) / (.07 * g)), .006 * g)[:, None]; at = s.flaring(hang, z0, hem, .15 * loose)
        if hem < z0: n = max(3, int(round((z0 - hem) / (.034 * g)))); V, W, T, X = longer(V, W, T, X, z0, [(lambda P, z=z: at(hang.polar(P)[0], z)) for z in np.linspace(z0, hem, n + 1)[1:]], hanging(b, z0))
        net = Net(b, V, X, W, T, lambda V: .93 * np.clip((s.R + .03 * g - V[:, 2]) / (s.R - hem + .03 * g), 0, 1) ** .7, dict(band=lambda V: V[:, 2] - top + .034 * g), 3, 6); net.hang = hang; net.stride = float(np.clip(1.15 - .75 * loose, .3, 1)); net.round = Round(s, net); G_ = s.add('skirt', net, l['colour'], [('skirt', np.ones(len(net.T), bool))], soft=dict(thick=.010, stiff=(26., 3000.), drag=7.), lines=dict(skirt=['band']), eps=5.5, blur=5.); s.flowing(G_, 'skirt', at, z0, hem); s.leg_end = hem + .10; s.lies_under('skirt'); s.rules += [('top', 'skirt')] if tucked else [('skirt', 'top')]

    def flaring(s, hang, z0, hem, wide):
        """Place of the cloth below the hips: wider and wavier towards the hem."""
        def at(a, z): a = np.atleast_1d(np.asarray(a, float)); d = max(0, z0 - z); q = np.maximum(hang.at(np.full(len(a), z), a), hang.at(np.full(len(a), z0), a)) + wide * d + .10 * wide * d * np.cos(a * 9) * (wide > 0); return np.stack([np.sin(a) * q, hang.centre(z0) - np.cos(a) * q, np.full(len(a), z)], 1)
        return at

    def flowing(s, G_, on, at, z0, hem):
        """Long folds that start at the hem."""
        G_['hangs'] = True
        for i, a in enumerate((14, 52, 96, 134, 172, -30, -74, -112, -152)): up = hem + (z0 - hem) * (.42, .75, .5, .8)[i % 4]; l = np.concatenate([at(np.radians(a + 3 * np.sin(j)), z) for j, z in enumerate(np.linspace(hem + .004, up, 7))]); G_['shapes'].append(dict(on=on, kind='line', pts=l, w=.85, thin=.3)); G_.setdefault('flutes', []).append(l)

    def apron(s, l):
        """A cloth before the body: a bib with a strap round the neck, wide from the waist down, tied behind. It hangs free below the hips."""
        l = l if isinstance(l, dict) else {}; b, g = s.b, s.g; tone = two(l.get('colour', 'e9e4d6')); hem = s.waist - float(l.get('length') or .56); zt = s.m['throat'][2] - .135 * g if l.get('bib', True) else s.waist + .028 * g; q_ = b.V[s.trunk]; q_ = q_[np.abs(q_[:, 2] - s.waist) < .03 * g][:, 1]; yc = (q_.min() + q_.max()) / 2; half = lambda z: g * np.interp(z, [s.waist - .03 * g, s.waist + .015 * g, s.waist + .09 * g, s.m['throat'][2] - .135 * g], [.30, .165, .118, .098])
        front = lambda X: np.minimum(np.minimum(half(X[:, 2]) - np.abs(X[:, 0]), zt - X[:, 2]), yc + .030 * g - X[:, 1]); outer = .026 if s.look['top'] and s.look['top']['kind'] == 'pullover' else .021
        net = s.upper(hem, 0, neckline(b, 'round'), outer, .20, 0., cuts=(front,), splits=dict(band=lambda V: V[:, 2] - s.waist + .012 * g), loose=lambda V: .90 * np.clip((s.R + .02 * g - V[:, 2]) / (s.R - hem), 0, 1) ** .8, wide=.05, coat=False)
        G_ = s.add('apron', net, l.get('colour', 'e9e4d6'), [('apron', np.ones(len(net.T), bool))], soft=dict(thick=.022, stiff=(60., 3000.), drag=10.), lines=dict(apron=['band']), eps=5.5, blur=5., hangs=True); z = s.waist - .13 * g; G_['shapes'] += [dict(on='apron', kind='shape', pts=net.face([(-.105 * g, z), (.105 * g, z), (.098 * g, z - .125 * g), (-.098 * g, z - .125 * g)]), fill=tone), dict(on='apron', kind='line', pts=net.face([(0, z), (0, z - .125 * g)]), w=.8)]
        top = s.garment('top')
        if top:
            T_ = top['net']; zn = s.m['throat'][2] + .03 * g; put = lambda p, way=-1, **q: top['shapes'].append(dict(on='top', kind='shape', pts=T_.face([(x * g, y) for x, y in p], way), fill=tone, w=.8, **q)); zw = s.waist + .016 * g
            if l.get('bib', True): [put([(q * .096, zt - .01 * g), (q * .076, zt - .01 * g), (q * .062, zn), (q * .080, zn)], least=.25) for q in (1, -1)]
            put([(x, zw + .010 * g) for x in np.linspace(-.150, .150, 9)] + [(x, zw - .010 * g) for x in np.linspace(.150, -.150, 9)], 1); [put([(0, zw + .004 * g), (q * .030, zw + .030 * g), (q * .066, zw + .022 * g), (q * .062, zw - .012 * g), (q * .028, zw - .010 * g)], 1, soft=True) for q in (1, -1)]
        s.rules += [(x, 'apron') for x in ('top', 'collar', 'low', 'lowL', 'lowR', 'belt', 'skirt', 'neck', 'legL', 'legR', 'coat')] + [('apron inside', x) for x in ('top', 'low', 'lowL', 'lowR', 'belt', 'skirt', 'legL', 'legR', 'sockL', 'sockR', 'shoeL', 'shoeR')]

    def lies_under(s, name): s.rules += [(x + q, name) for x in ('leg', 'sock') for q in 'LR'] + [(name + ' inside', x + q) for x in ('leg', 'sock', 'shoe') for q in 'LR']

    def tie(s, colour):
        """Knot and blade, on the shirt."""
        g, net = s.g, s.garment('top')['net']; z = s.m['throat'][2] - .010 * g; low = s.waist + .015 * g; k = lambda p: net.face([(x * g, y) for x, y in p]); c = s.garment('collar')['net']; n = len(c.V) // 6; fold = (c.V[3 * n] + c.V[4 * n - 1]) / 2; front = net.V[(np.abs(net.V[:, 0]) < .016 * g) & (net.V[:, 1] < s.b.J['neck01'][1])]; begins = min(max(z - .040 * g, fold[2] - .046 * g), front[:, 2].max() - .010 * g); zs = np.linspace(min(begins + .016 * g, front[:, 2].max() - .004 * g), low + .045 * g, 8); wd = np.interp(zs, [zs[-1], zs[0]], [.040, .0125]); s.garment('top')['shapes'] += [dict(on='top', kind='shape', pts=k([(w, y) for w, y in zip(wd, zs)] + [(0, low)] + [(-w, y) for w, y in zip(wd[::-1], zs[::-1])]), fill=two(colour), cast=1)]
        # the knot is a thing of its own: it sits in the collar, between the two points, and does not depend on how high the shirt goes
        b = s.b; T0, names = net.V, BONES(); rows = []
        end = np.array([0, front[np.abs(front[:, 2] - begins) < .016 * g, 1].min() - .005 * g, begins - .006 * g]); up = fold + [0, .004 * g, -.004 * g] - end; up = up * min(1., .058 * g / np.linalg.norm(up))      # as long as a knot is, from the blade upwards; where the collar stands off, it hangs a little open
        hangs = lambda N, who: np.mean([np.bincount(N.wi[j], N.wt[j], len(names)) for j in who], 0); at_blade = hangs(net, np.flatnonzero((np.abs(net.V[:, 0]) < .016 * g) & (net.V[:, 1] < b.J['neck01'][1]) & (np.abs(net.V[:, 2] - begins) < .016 * g))); at_fold = hangs(c, [3 * n, 4 * n - 1]); bones = []
        for u, w in ((0, .0195), (.35, .0190), (.72, .0160), (1., .0135)): m = end + up * (1 - u) - [0, .004 * g * np.sin(np.pi * u), 0]; rows.append([(q * w * g, m[1] + .007 * g * q * q, m[2]) for q in np.linspace(-1, 1, 5)]); bones += [u * at_blade + (1 - u) * at_fold] * 5      # below it goes with the blade, above with the collar: the two never part
        V = np.array(rows).reshape(-1, 3); i = np.array([a * 5 + j for a in range(3) for j in range(4)]); T = np.concatenate([np.stack([i, i + 5, i + 1], 1), np.stack([i + 1, i + 5, i + 6], 1)]); T = T if B.normals(V, T)[7][1] < 0 else T[:, ::-1]; W = np.array(bones, 'f4')
        s.add('knot', Net(b, V, V.copy(), W, T, lambda V: 0 * V[:, 0], {}, 0, 0), colour, [('knot', np.ones(len(T), bool))], rigid=True, eps=2., blur=2., thin=1.5); s.rules += [('top', 'knot'), ('neck', 'knot'), ('knot', 'collar'), ('knot', 'coat'), ('knot', 'coatcollar'), ('knot', 'head')]

    def coat(s, l):
        """Jacket, coat or uniform over the rest: the front is cut open, the lapels lie on it."""
        b, g = s.b, s.g; kind = l.get('kind', 'jacket'); uni = kind == 'uniform'; open_ = bool(l.get('open', not uni)); long = float(l.get('length') or (.80 if kind == 'coat' else .25 * g)); hem = s.waist - long; loose = l.get('loose', 1.); tone = two(l['colour']); R = s.R; zg = s.m['throat'][2] - .012 * g; zb = s.waist + (.030 if kind != 'coat' else .06) * g + (.09 * g if uni else 0); yc = b.J['spine01'][1]; slv = 1.88 if not s.look['watch'] else 1.82
        if open_: gap = lambda z: g * np.interp(z, [hem, s.waist, zb, zg, zg + .06 * g], [.115, .090, .080, .056, .066])
        else: gap = lambda z: g * np.where(z > zb, np.interp(z, [zb, zg, zg + .06 * g], [.001, .054, .066]), np.where(z < zb - .10 * g, .05 * np.clip((zb - .10 * g - z) / max(zb - .10 * g - hem, .01), 0, 1) ** 2 * (kind == 'jacket'), 0) - .001)
        front = lambda X: np.where(X[:, 1] < yc, np.abs(X[:, 0]) - gap(X[:, 2]), .5); seam = s.seam_of(.006); arm_ = lambda V: np.abs(V[:, 0]) > b.J['upperarm01.L'][0] - .03 * g; net_t = lambda V: np.where(V[:, 0] > 0, limb(b, V, 'L')[0], limb(b, V, 'R')[0])
        edge = lambda V: np.clip(1 - (np.abs(V[:, 0]) - gap(V[:, 2])) / (.10 * g), 0, 1) * (V[:, 1] < yc) * np.clip((zg - V[:, 2]) / (.35 * g), 0, 1) if open_ else 0 * V[:, 0]
        soft = lambda V: np.where(arm_(V) & (V[:, 2] > R - .05 * g) & (net_t(V) > .2), .22 * np.clip(net_t(V) - .3, 0, 1), np.clip((s.waist + .04 * g - V[:, 2]) / (long + .04 * g), 0, 1) ** .9 * (.80 if kind == 'coat' else .45) + .30 * edge(V))
        nl = neckline(b, 'collar'); nk = b.J['neck01']; low_neck = (lambda V: nl(V) - .017 * g * ease((V[:, 1] - nk[1] + .05 * g) / (.07 * g))) if s.plain else nl; net = s.upper(hem, slv, low_neck, .026 * (.5 + .5 * loose), .22, 0., .024 * (.5 + .5 * loose), .16, .30, cuts=(front,), splits=dict(sleeve=seam), loose=soft, wide=.10 if kind == 'coat' else .03, coat=True); x = net.V[net.T].mean(1)[:, 0]; S_ = net.side['sleeve']; G_ = s.add('coat', net, l['colour'], [('coat', ~S_), ('armcL', S_ & (x > 0)), ('armcR', S_ & (x < 0))], seam=True, soft=dict(thick=.016, stiff=(60., 3200.), drag=11.), eps=6., blur=5.5); s.folds_top(G_, False, slv, True); f = G_['folds']; G_['folds'] = {k.replace('top', 'coat').replace('sleeve', 'armc'): v for k, v in f.items()}; G_['folds']['coat'] = [x_ for x_ in G_['folds'].get('coat', []) if x_[1] is not None or not s.calm]      # heavy cloth: on the body only what a bend presses together
        s.collar('coatcollar', l['colour'], .024, .043, open_=0., wide=.016, gap=40., lies_on=net, **(dict(nape=.021) if s.plain else {})); at = lambda p: net.face(p, limit=nk[1] - .025 * g if s.plain else None); add = lambda **q: G_['shapes'].append(dict(on='coat', **q)); zz = lambda a, b_, n: np.linspace(a, b_, n); big = 1.15 if kind == 'coat' else 1.
        for q in (1, -1):      # lapels: collar end, then the lapel with its notch
            m = lambda p: at([(q * x, z) for x, z in p]); inn = [(float(gap(z)) + .001, z) for z in zz(zb, zg + .022 * g, 9)]; add(kind='shape', side=.50 if s.plain else None, pts=m([(float(gap(zg + .055 * g)), zg + .055 * g), (.092 * g, zg + .046 * g), (.112 * g * big, zg + .000 * g), (.090 * g, zg - .012 * g), (float(gap(zg + .018 * g)), zg + .018 * g)]), fill=tone, cast=1); add(kind='shape', pts=m(inn + [(.092 * g, zg - .010 * g), (.120 * g * big, zg - .022 * g), (.108 * g * big, zg - .075 * g), (float(gap(zb)) + .040 * g * (1 if open_ else .8), zb + .32 * (zg - zb))]), fill=tone, cast=1)
            zp = s.waist - (.075 if kind != 'coat' else .115) * g; x0, x1 = (.080, .155); shift = float(gap(zp)) if open_ else 0; x0, x1 = max(x0, shift / g + .022), max(x1, shift / g + .085); add(kind='shape', pts=m([(x0 * g, zp), (x1 * g, zp + .010 * g), (x1 * g, zp - .036 * g), (x0 * g, zp - .046 * g)]), fill=tone, cast=.6)
            if uni:      # the breast pocket stands beside the lapel, never across it
                ze = zb + .32 * (zg - zb); edge_ = lambda z: float(np.interp(z, [zb, ze, zg - .075 * g], [gap(zb), float(gap(zb)) + .040 * g * (1 if open_ else .8), .108 * g * big])); zq = zg - (.125 if not (open_ and s.plain) else .165) * g; x0 = .062 * g if not (open_ and s.plain) else max(.062 * g, edge_(zq + .004 * g) + .006 * g); x1 = x0 + .080 * g if not (open_ and s.plain) else min(x0 + .062 * g, max(x0 + .036 * g, b.J['upperarm01.L'][0] - .030 * g)); xm = (x0 + x1) / 2
                add(kind='shape', pts=m([(x0, zq), (x1, zq + .004 * g), (x1, zq - .034 * g), (xm, zq - .044 * g), (x0, zq - .036 * g)]), fill=tone, cast=.6, narrow=.42 if s.plain else None); add(kind='dot', at=m([(xm, zq - .026 * g)])[0], r=.0065 * g, narrow=.42 if s.plain else None, fill=l.get('button', 'c9a24a'))
        if not s.plain and not uni and kind == 'jacket': zq = zg - .120 * g; add(kind='line', pts=at([(x * g, zq + (x - .085) * .12 * g) for x in (.085, .11, .135, .155)] if not open_ else [(x * g, zq + (x - .105) * .12 * g) for x in (.105, .125, .145, .160)]), w=.9)
        if not open_: add(kind='line', pts=at([(-.012 * g - max(0, float(gap(z))) * 0, z) for z in zz(zb - .004 * g, max(hem + .006, zb - .10 * g if kind == 'jacket' else hem + .006), 12)]), w=.9); [add(kind='dot', at=at([(.004 * g, z)])[0], r=.0085 * g, fill=l.get('button', 'c9a24a' if uni else shade(l['colour']))) for z in np.arange(zb - .014 * g, max(hem + .10 * g, s.waist - .30 * g), -(.085 if uni else .11) * g)[:5 if kind != 'jacket' else 1]]
        else: [add(kind='dot', at=at([(-float(gap(z)) - .016 * g, z)])[0], r=.0080 * g, fill=l.get('button', shade(l['colour']))) for z in (zb - .012 * g, zb - .115 * g)]
        add(kind='line', pts=net.face([(0, z) for z in zz(hem + .004, hem + .55 * long, 8)], 1), w=.9)
        c = 'coat'; s.rules += [(x, c) for x in ('top', 'collar', 'low', 'belt', 'skirt', 'neck', 'legL', 'legR')] + [(c + ' inside', x) for x in ('top', 'low', 'belt', 'skirt', 'legL', 'legR', 'neck', 'collar', 'sleeveL', 'sleeveR')] + [(c, 'coatcollar'), ('collar', 'coatcollar'), ('coatcollar inside', 'collar')] + [t for x in 'LR' for t in (('sleeve' + x, 'armc' + x), ('arm' + x, 'armc' + x), ('armc' + x + ' inside', 'sleeve' + x), ('armc' + x + ' inside', 'arm' + x), ('armc' + x, 'coatcollar'))]; s.sleeve_end = max(s.sleeve_end, slv)

    # ---- strokes where cloth is pressed together or hangs over an edge
    def stripes(s, G_, l):
        """Stripes woven into the cloth: across (rings round the body and the sleeves) or down. They go with the cloth into every pose."""
        q = l['stripes'] if isinstance(l['stripes'], dict) else {}; net, b, g = G_['net'], s.b, s.g; a, c = q.get('wide', .022), q.get('gap', .022); P = a + c; V = net.V; f, turns = {}, {}; at = {n: V[np.unique(net.T[m])] for n, m in G_['pieces']}
        for n, _ in G_['pieces']:
            x = n[-1] if n.startswith('sleeve') else None; t, _, o = limb(b, V, x) if x else (None,) * 3
            if q.get('way', 'across') == 'across': f[n] = (V[:, 2] - s.waist) / P if x is None else np.where(t < 1, t * b.arm[x]['L1'], b.arm[x]['L1'] + (t - 1) * b.arm[x]['L2']) / P; turns[n] = 0
            elif x is None: zs = np.linspace(at[n][:, 2].min(), at[n][:, 2].max(), 14); w = np.array([np.abs(at[n][np.abs(at[n][:, 2] - z) < .05 * g][:, 0]).max() for z in zs]); w = np.convolve(np.r_[w[0], np.where(zs > zs[int(w.argmax())], w.max(), w), w.max()], np.ones(3) / 3, 'valid'); w = np.interp(V[:, 2], zs, w); f[n] = w * np.arcsin(np.clip(V[:, 0] / w, -.999, .999)) / P + a / P / 2; turns[n] = 0
            else: h = unit(b.arm[x]['h']); d = np.where((t < 1)[:, None], b.arm[x]['d'], b.arm[x]['f']); k = max(4, round(2 * np.pi * .056 * g / P)); f[n] = np.arctan2((np.cross(d, h) * o).sum(1), o @ h) / (2 * np.pi) * k; turns[n] = k
        G_['stripes'] = dict(f=f, turns=turns, part=a / P, tone=two(q.get('colour', '3a4f6b')))

    def folds_top(s, G_, tucked, slv, over=False):
        b, g, net = s.b, s.g, G_['net']; h = net.hang; f = G_['folds']; add = lambda k, pts, ends=None, base=.4: f.setdefault(k, []).append((np.array(pts), None if ends is None else np.array(ends), base)); pit, zw = net.pit, s.waist; at = h.point
        for q in (1, -1):
            A = lambda *r: [at(a * q, z) for a, z in r]; side = A((90, zw + .13 * g), (90, zw - .02 * g)); fr = A((22, zw + .16 * g), (22, zw - .01 * g)); bk = A((158, zw + .16 * g), (158, zw - .01 * g))
            if s.calm: add('top', A((92, pit + .012 * g), (72, pit - .014 * g), (54, pit - .032 * g)), None, .55); add('top', A((92, pit + .010 * g), (112, pit - .016 * g), (130, pit - .040 * g)), None, .45)
            else: add('top', A((74, pit - .012 * g), (56, pit - .030 * g), (42, pit - .036 * g)), None, .55); add('top', A((108, pit - .008 * g), (126, pit - .032 * g), (140, pit - .046 * g)), None, .45)
            add('top', A((84, zw + .075 * g), (60, zw + .062 * g), (44, zw + .070 * g)), side, -.12 if s.calm else .34); add('top', A((98, zw + .095 * g), (120, zw + .080 * g), (138, zw + .086 * g)), side, -.12 if s.calm else .30); add('top', A((14, zw + .070 * g), (30, zw + .056 * g), (46, zw + .062 * g)), fr, -.1); add('top', A((170, zw + .075 * g), (152, zw + .06 * g), (134, zw + .068 * g)), bk, -.1)
            if tucked: add('top', A((52, zw - .012 * g), (56, zw + .024 * g), (66, zw + .064 * g)), None, .75); add('top', A((128, zw - .012 * g), (122, zw + .026 * g), (112, zw + .066 * g)), None, .7)
        if slv > 0:
            for x in 'LR':
                a = b.arm[x]; q = a['q']; S, E = b.J['upperarm01.' + x], b.J['lowerarm01.' + x]; inn = unit(np.asarray(a['f']) - (np.asarray(a['f']) @ a['d']) * np.asarray(a['d'])); hinge = unit(np.cross(a['d'], a['f']))      # inn: the inside of the elbow
                def on(t, v, r=.06): d, L, O = (a['d'], a['L1'], S) if t < 1 else (a['f'], a['L2'], E); t_ = t if t < 1 else t - 1; n1 = unit(inn - (inn @ d) * np.asarray(d)); n2 = np.cross(d, n1); return O + np.asarray(d) * L * t_ + r * g * (np.cos(np.radians(v)) * n1 + np.sin(np.radians(v)) * n2)
                press = [on(.80, 0), on(1.20, 0)]
                if not s.calm: add('sleeve' + x, [on(.20, 160), on(.30, 190), on(.42, 205)], None, .5)
                if slv > 1.2:
                    for sgn in (1, -1): add('sleeve' + x, [on(.92, 52 * sgn), on(.88, 84 * sgn), on(.82, 116 * sgn)], press, .10); add('sleeve' + x, [on(1.0, 66 * sgn), on(1.0, 94 * sgn), on(1.0, 122 * sgn)], press, -.15); add('sleeve' + x, [on(1.09, 52 * sgn), on(1.13, 84 * sgn), on(1.19, 112 * sgn)], press, .05)
                    if slv > 1.8: add('sleeve' + x, [on(1.74, 70), on(1.62, 92), on(1.52, 100)], None, .6)

    def folds_low(s, G_, short, end):
        b, g, net = s.b, s.g, G_['net']; f = G_['folds']; add = lambda k, pts, ends=None, base=.4: f.setdefault(k, []).append((np.array(pts), None if ends is None else np.array(ends), base)); R = s.R; h = net.hang; zc = R - .085 * g
        for x, q in (('L', 1), ('R', -1)):
            k = 'low' + x; l = b.leg[x]; S, E = b.J['upperleg01.' + x], b.J['lowerleg01.' + x]; F = np.array([0, -1., 0]); O = np.array([q, 0, 0.])
            def on(t, v, r=.09): d, L, o = (np.asarray(l['d']), l['L1'], S) if t < 1 else (np.asarray(l['f']), l['L2'], E); t_ = t if t < 1 else t - 1; v = np.radians(v); return o + d * L * t_ + r * g * (np.cos(v) * F + np.sin(v) * O)      # v: 0 in front, 90 outside, 180 behind
            hip = [on(-.12, 0), on(.16, 0)]; knee = [on(.84, 180), on(1.16, 180)]
            add(k, [on(.02, -38), on(.05, -8), on(.02, 24)], hip, .35); add(k, [on(.09, -44), on(.13, -16), on(.13, 6)], hip, .12); add(k, [on(-.02, 20), on(-.05, 48), on(-.10, 70)], hip, .0); add(k, [on(.16, 205), on(.19, 180), on(.17, 152)], None, .35)
            add(k, [np.array([q * .100 * g, 0, 0]) + [0, h.centre(R) - .14 * g, R + .080 * g], np.array([q * .128 * g, h.centre(R) - .10 * g, R + .040 * g]), np.array([q * .150 * g, h.centre(R) - .05 * g, R + .005 * g])], None, .9)
            if not short:
                for sg in (1, -1): add(k, [on(1.0, 180 - 14 * sg), on(1.0, 180 - 62 * sg), on(1.03, 180 - 100 * sg)], knee, .02); add(k, [on(1.07, 180 - 10 * sg), on(1.11, 180 - 48 * sg), on(1.16, 180 - 78 * sg)], knee, -.05); add(k, [on(.92, 180 - 10 * sg), on(.89, 180 - 48 * sg), on(.85, 180 - 78 * sg)], knee, -.12)
                if not s.calm: add(k, [on(1.82, -30, .06), on(1.85, 2, .06), on(1.83, 34, .06)], None, .5); add(k, [on(1.90, 60, .06), on(1.91, 25, .06), on(1.93, 0, .06)], None, .42); add(k, [on(1.88, 205, .06), on(1.90, 180, .06), on(1.89, 150, .06)], None, .35)

    # ---- collar, placket, buttons, tie
    def collar(s, name, colour, stand, fall, open_=1., wide=0., gap=None, lies_on=None, nape=0., lean=.20):
        """A band round the neck that stands and falls over: rows of points, from the front on her left round behind to the front on her right."""
        b, g = s.b, s.g; n0 = b.J['neck01']; nn = unit(np.array([0, -.42, .91])); c = n0 + np.array([0, -.012 * g, .004 * g]) + nn * .012 * g; e2 = unit(np.array([0, .91, .42])); P = b.V[np.unique(b.faces[np.isin(b.face_part, [PARTS.index(x) for x in ('neck', 'torso') + (('head',) if s.heavy > .3 else ())])])]; q = P - c; d = q @ nn; gap = gap or 7 - 2.5 * open_; A = np.radians(np.linspace(gap, 360 - gap, 45))
        def ring(z, w=.008): m = (np.abs(d - z) < w * g) & (np.hypot(q[:, 0], q @ e2) < .115 * g); r = ray(np.stack([q[m, 0], q[m] @ e2], 1), 72); return np.interp(np.degrees(A), np.arange(73) * 5, np.r_[r, r[:1]])
        r0 = ring(0.); r1 = np.minimum(ring(stand * g), r0 + .004 * g); r0 = np.minimum(r0, r1 + .010 * g); fr = np.degrees(np.minimum(A, 2 * np.pi - A)); u = np.sin(A)[:, None] * np.array([1., 0, 0]) - np.cos(A)[:, None] * e2; front = np.exp(-(fr / 34.) ** 2); slip = open_ * .046 * g * np.clip(1 - fr / 34., 0, 1) ** 1.15; Q = P; zz = np.linspace(c[2] - .09 * g, c[2] + .02 * g, 12); yy = np.array([Q[(np.abs(Q[:, 0]) < .03 * g) & (np.abs(Q[:, 2] - z) < .014 * g) & (Q[:, 1] < c[1]), 1].min(initial=c[1]) for z in zz]); st = stand * g * (1 - .32 * front * open_); bk = ease((fr - 58) / 80); wide = wide * (1 - .65 * bk * (nape > 0)); down = (nn * (nape * g * bk)[:, None]); f_ = fall * g * (1 + (.45 - .20 * open_) * front); tight = ease((fr - 55) / 30) if name == 'collar' and nape else 0 * fr; f_ = f_ * (1 - .42 * tight); lean = lean * (1 - .7 * tight)      # under a coat the leaf of the shirt collar is short behind the ears and lies close
        row = [c + u * (r0 + (.004 + wide) * g)[:, None], c + u * ((r0 + r1) / 2 + (.006 + wide) * g)[:, None] + nn * st[:, None] * .5, c + u * (r1 + (.004 + wide) * g)[:, None] + nn * st[:, None], c + u * (r1 + (.010 + wide) * g)[:, None] + nn * (st - .002 * g)[:, None]]
        out = c + u * (r0 + (.012 + wide) * g + f_ * (lean + (.26 - lean) * front))[:, None] + nn * (st - f_)[:, None]; out = out + np.stack([np.sign(np.sin(A)) * front * .012 * g, -front * .004 * g, -front * .010 * g], 1); out[:, 0] += np.sign(np.sin(A)) * open_ * front * .020 * g; row += [row[-1] * .5 + out * .5 + u * .004 * g, out]; row = [p - down for p in row]
        for i, p in enumerate(row):      # it slips down along the chest
            z = p[:, 2] - slip * (1 if i < 4 else .55); lies = np.interp(z, zz, yy) - (.006 + .003 * i) * g; k = np.clip(slip / (.012 * g), 0, 1); p[:, 1] = np.where(slip > 0, np.minimum(p[:, 1] * (1 - k) + k * lies, p[:, 1] + .02 * g), p[:, 1]); p[:, 2] = z
        if lies_on is not None:      # the leaf: from the fold at the neck over to the cloth of the coat, so far that it is `fall` long; height of the coat over the plane of the collar, for each direction and distance
            Q = lies_on.V - c; Q = Q[(np.hypot(Q[:, 0], Q[:, 1]) < .24 * g) & (Q[:, 2] > -.22 * g)]; an = np.arctan2(Q[:, 0], -Q[:, 1]); rg = np.linspace(.03, .20, 35) * g; H_ = np.zeros((len(A), len(rg))); go = np.stack([np.sin(A), -np.cos(A), 0 * A], 1); un = unit(go - [0, 0, .5]); vn = unit(go * .5 + [0, 0, 1.])      # for each direction a plane that leans outwards, as shoulder, chest and back do
            for i, a_ in enumerate(A):
                da = (an - a_ + np.pi) % (2 * np.pi) - np.pi; ro, h_ = Q @ un[i], Q @ vn[i]; w = np.exp(-(da / .10) ** 2)[:, None] * np.exp(-((ro[:, None] - rg[None]) / (.009 * g)) ** 2) + 1e-9 * np.exp(-(da / .3) ** 2)[:, None] * np.exp(-((ro[:, None] - rg[None]) / (.03 * g)) ** 2) + 1e-30; H_[i] = (w * h_[:, None]).sum(0) / w.sum(0)
            H_ = cv2.GaussianBlur(H_, (3, 5), 0, borderType=cv2.BORDER_REPLICATE) + .007 * g; top_ = row[3]; rt = ((top_ - c) * un).sum(1); ht = ((top_ - c) * vn).sum(1); long = f_; out_r = np.zeros(len(A)); out_h = out_r.copy()
            for i in range(len(A)):
                dist = np.hypot(rg - rt[i], H_[i] - ht[i]); ok = (rg > rt[i] + .006 * g) & (dist >= long[i]); m_ = np.argmax(ok) if ok.any() else len(rg) - 1; out_r[i], out_h[i] = rg[m_], H_[i, m_]
            even_out = lambda q: np.convolve(np.pad(q, 2, mode='edge'), [.1, .25, .3, .25, .1], 'valid'); out_r = even_out(out_r); out_h = np.array([np.interp(q, rg, h1) for q, h1 in zip(out_r, H_)]); mr = (rt + out_r) / 2; mh = np.maximum((ht + out_h) / 2 + .003 * g, [np.interp(q, rg, h1) + .002 * g for q, h1 in zip(mr, H_)]); row[4], row[5] = c + un * mr[:, None] + vn * mh[:, None], c + un * out_r[:, None] + vn * out_h[:, None]
        V = np.concatenate(row); n = len(A); T = []
        for j in range(len(row) - 1): i = np.arange(n - 1) + j * n; T += [np.stack([i, i + n, i + 1], 1), np.stack([i + 1, i + n, i + n + 1], 1)]
        T = np.concatenate(T); N = B.normals(V, T); T = T if (N[4 * n + n // 2] @ np.array([0, 1., 0])) > 0 else T[:, ::-1]; names = BONES(); W = np.zeros((len(V), len(names)), 'f4'); W[:, names.index('spine01')] = .62; W[:, names.index('neck01')] = .38
        if lies_on is not None:      # the part that falls lies on the coat and goes with it
            Q = lies_on.V; D = np.zeros((len(Q), len(names)), 'f4'); np.add.at(D, (np.arange(len(Q))[:, None], lies_on.wi), lies_on.wt); j = np.argmin(((V[:, None] - Q[None]) ** 2).sum(2), 1)
            share = np.repeat([0, 0, 0, .15, .6, 1.], n)[:len(V)][:, None]; W = W * (1 - share) + D[j] * share
        net = Net(b, V, V.copy(), W, T, lambda V: 0 * V[:, 0], {}, 0, 0); s.add(name, net, colour, [(name, np.ones(len(net.T), bool))], rigid=True, eps=3., blur=2.5, thin=1.5)['on'] = 'coat' if lies_on is not None else 'top'; net.leaf = np.repeat([0, 0, 0, .15, .6, 1.], n)[:len(V)]; s.rules += [('top', name), ('neck', name), (name + ' inside', 'neck'), (name + ' inside', 'top'), (name, 'cap')]; s.hide += [(name, 'neck', .014), (name, 'top', .035), (name + ' inside', 'neck', .006), (name + ' inside', 'top', .02), (name, 'head', .03)]; return net

    def placket(s, G_, hem, tie):
        """The front edge with its buttons."""
        g, net = s.g, G_['net']; th = s.m['throat']; z0 = th[2] - .012 * g; zs = np.linspace(z0, max(hem, s.waist - .03 * g) + .004, 14); x = .014 * g; G_['shapes'].append(dict(on='top', kind='line', pts=net.face(np.stack([np.full(14, -x), zs], 1)), w=.8)); s.throat = z0
        for z in np.arange(z0 - .062 * g, max(hem, s.waist) + .02 * g, -.085 * g):
            if not tie: G_['shapes'].append(dict(on='top', kind='dot', at=net.face([(0, z)])[0], r=.0052 * g))

    # ---- what one wears on the wrist and holds in the hand
    def on_wrist(s, name, V, T, colour, x, **more):
        names = BONES(); W = np.zeros((len(V), len(names)), 'f4'); W[:, names.index('wrist.' + x)] = 1; net = Net(s.b, V, V.copy(), W, T, lambda V: 0 * V[:, 0], {}, 0, 0); g = s.add(name, net, colour, [(name, np.ones(len(T), bool))], **{'rigid': True, 'eps': 3., 'blur': 2., 'thin': 1.5, **more})
        s.rules += [('arm' + x, name), ('sleeve' + x, name), ('armc' + x, name)]; s.hide += [(name, 'arm' + x, .0005), (name, 'sleeve' + x, .001), (name, 'armc' + x, .001)]; return g

    def watch(s, l):
        x = l.get('side', 'left')[0].upper(); b, g, a = s.b, s.g, s.b.arm[x]; W = b.J['wrist.' + x]; f = a['f']; out = unit(-a['n'] + (a['n'] @ f) * f); e2 = np.cross(f, out); at = W - f * .020 * g; V = b.V[np.unique(b.faces[np.isin(b.face_part, [PARTS.index('forearm.' + x), PARTS.index('hand.' + x)])])]; q = V - at; near = np.abs(q @ f) < .014 * g; r = ray(np.stack([q[near] @ e2, -(q[near] @ out)], 1), 48); r = np.convolve(np.r_[r[-3:], r, r[:3]], np.ones(7) / 7, 'valid') + .0035 * g; t = np.arange(48) * 2 * np.pi / 48; u = np.cos(t)[:, None] * out + np.sin(t)[:, None] * e2
        P, T = tube([at + f * z + u * (r + d)[:, None] for z, d in ((-.0085 * g, 0), (-.0075 * g, .0012 * g), (.0075 * g, .0012 * g), (.0085 * g, 0))]); s.on_wrist('strap' + x, P, T, l.get('colour', '3a2f2a'), x)
        c = at + out * (r[0] + .001 * g); ring = lambda rad, h: c + out * h + rad * (np.cos(t)[:, None] * f + np.sin(t)[:, None] * e2) * g; P, T = tube([ring(.0175, -.004 * g), ring(.0185, .003 * g), ring(.0180, .0065 * g), ring(.0155, .0070 * g)]); P, T = lid(P, T, 48); k = s.on_wrist('dial' + x, P, T, l.get('case', 'cfd3d6'), x); top = c + out * .0071 * g; s.rules += [('strap' + x, 'dial' + x)]
        k['shapes'] += [dict(on='dial' + x, kind='shape', pts=ring(.0140, .0070 * g)[::3], fill=two(l.get('dial', 'f4f1e8')), w=.6, soft=True)] + [dict(on='dial' + x, kind='line', pts=np.linspace(top, top + (f * a_ + e2 * b_) * g, 4), w=.8) for a_, b_ in ((.0065, -.0035), (.001, .0105))]

    def filled_(s, k, l, ring, r, high):
        if l.get('drink', l['kind'] == 'cup'): k['shapes'].append(dict(on=k['name'], kind='shape', pts=ring(r, high - .010)[::2], fill=two(l.get('drink') if isinstance(l.get('drink'), str) else '5a3a26'), soft=True, w=.6))

    def both(s, l):
        """A tray between the two hands: it goes with both, stays level, and carries what stands on it."""
        b, g = s.b, s.g; w, d, h = l.get('wide', .42), l.get('deep', .30), .020; own = {}; col = l.get('colour', '8a5a3a')
        for x in 'LR': a = b.arm[x]; at = PO.hand(b, x, shape='under a tray')[2]; own[x] = b.J['wrist.' + x] + at['palm'] + a['g'] * .012 * g + unit(a['n']) * .020 * g - b.pivot['wrist.' + x]
        def place(V):
            def skin(G, P):
                L, R = (P['wrist.' + x] + G['wrist.' + x] @ own[x] for x in 'LR'); e1 = unit(L - R); up = np.array([0, 0, 1.]) if l.get('level', True) else unit(sum(G['wrist.' + x] @ b.arm[x]['n'] for x in 'LR')); up = unit(up - (up @ e1) * e1); return (L + R) / 2 + V @ np.stack([e1, np.cross(up, e1), up])
            return skin
        t = np.arange(48) * 2 * np.pi / 48; k = .12; c_ = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .32; s_ = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .32; ring = lambda e, z: np.stack([c_ * (w / 2 - e), s_ * (d / 2 - e), 0 * t + z], 1); P, T = tube([ring(.016, 0), ring(.004, .006), ring(0, h), ring(.007, h), ring(.020, .006)]); P, T = lid(P, T, 48, first=True); P, T = lid(P, T, 48)
        def put(name, P, T, colour, **more):
            q = s.on_wrist(name, P, T, colour, 'R', **more); q['net'].skin = place(P); s.rules += [(p + 'L', name) for p in ('arm', 'sleeve', 'armc')] + [(p, name) for p in ('top', 'coat', 'apron', 'low', 'lowL', 'lowR', 'belt', 'skirt', 'collar', 'coatcollar')]; s.hide += [(name, 'armL', .0005), (name, 'sleeveL', .001), (name, 'armcL', .001)]; return q
        put('thingB', P, T, col, eps=2.5, blur=1.5)
        for i, q in enumerate(l.get('load', ())): x_, y_ = q.get('at', (0, 0)); P, T, rg, high = vessel(q['kind'], np.array([x_, y_, .007 + .046]), *np.eye(3), .035); s.filled_(put('thingB%d' % i, P, T, q.get('colour') or ('f1ede4' if q['kind'] == 'cup' else 'c9dbe2')), q, rg, .035, high); s.rules.append(('thingB', 'thingB%d' % i))

    def thing(s, x, l):
        """Something in the hand; it goes with the wrist, the fingers lie round it."""
        b, g, a = s.b, s.g, s.b.arm[x]; kind = l['kind']; W = b.J['wrist.' + x]; at = PO.hand(b, x, **{'shape': 'fist', **GRIP[kind]})[2]; f, n, up = a['g'], unit(a['n'] - (a['n'] @ a['g']) * a['g']), a['a']; up = unit(up - (up @ f) * f - (up @ n) * n); name = 'thing' + x; col = l.get('colour')
        if kind in ('cup', 'glass'):
            r = .035; c = W + at['palm'] + n * (r + .002) + f * .0285; P, T, ring, high = vessel(kind, c, f, n, up, r); s.filled_(s.on_wrist(name, P, T, col or ('f1ede4' if kind == 'cup' else 'c9dbe2'), x), l, ring, r, high)
        else:
            w, h, d = dict(phone=(.072, .150, .009), folder=(.225, .310, .006), book=(.150, .215, .028))[kind]; palm = W + at['palm']
            if kind == 'phone': long = unit(f * .75 + up * .66); wide = unit(f * .66 - up * .75); c = palm + n * .026 * g + f * .030 * g + up * .010 * g + long * .030
            else: long, wide = up, f; c = palm + n * (.022 * g + d / 2) + f * (.012 * g + w / 2) + up * .02
            P, T = block(c, wide * w / 2, long * h / 2, n * d / 2); k = s.on_wrist(name, P, T, col or dict(phone='2b2e33', folder='c9a66b', book='7a3b36')[kind], x, eps=2., blur=1.)
            if kind == 'phone': q = n * (d / 2 + .0002); k['shapes'].append(dict(on=name, kind='shape', pts=np.array([c + q + wide * w / 2 * a_ + long * h / 2 * b_ for a_, b_ in ((-.90, -.93), (.90, -.93), (.90, .93), (-.90, .93))]), fill=(l.get('screen', '9fc3d6'),) * 2, w=.5))
            if kind == 'folder': k['shapes'] += [dict(on=name, kind='line', pts=np.linspace(c + sg * n * (d / 2 + .0002) + wide * w * .5 * a_ - long * h * .5, c + sg * n * (d / 2 + .0002) + wide * w * .5 * a_ + long * h * .5, 9), w=.7) for sg in (1, -1) for a_ in (-.90,)]

    # ---- hair, hat, beard
    def hair(s, l):
        b, h, m = s.b, s.h, s.m; F = b.face_part; q = b.V[np.unique(b.faces[F == PARTS.index('head')])]; chin = m['chin'][2]; ear = m['ear.L']; y0 = (m['brow'][1] + m['back of head'][1]) / 2; mid = np.array([0, y0, chin + .60 * h]); s.mid = mid; q = q[~((np.abs(q[:, 0]) > .325 * h) & (np.abs(q[:, 1] - ear[1] + .03 * h) < .17 * h) & (np.abs(q[:, 2] - ear[2]) < .26 * h)) & (q[:, 2] > chin + .10 * h)]; s.skull = q; style = l['style']; s.style = style; f = m['hairline'][2] - chin; f = f / h - .16 * l['low']; e = (ear[2] - chin) / h; s.cap = None; s.earline = e
        if style == 'none': return
        L = dict(short=((0, f - .02), (14, f - .02), (30, f - .02), (44, f - .075), (56, e + .215), (64, e + .13), (70, e - .02), (78, e - .04), (80, e + .16), (92, e + .20), (106, e + .15), (118, e + .02), (130, e - .16), (150, e - .30), (180, e - .33)))
        L['curls'] = L['short']; L['rim'] = ((0, 1.4), (62, 1.4), (66, e + .24), (70, e + .0), (78, e - .02), (80, e + .16), (92, e + .19), (106, e + .15), (118, e + .02), (130, e - .16), (150, e - .30), (180, e - .33)); L['bun'] = L['tail'] = ((0, f + .00), (16, f - .01), (34, f - .05), (50, f - .14), (62, e + .14), (72, e + .04), (80, e + .16), (94, e + .20), (108, e + .13), (124, e - .10), (150, e - .22), (180, e - .26)); line = L.get(style, L['bun']); th = l['thick']; P = float(l['parting']); sg = 1 if P >= 0 else -1; swept = .035 if style == 'short' else 0
        az = lambda V: np.degrees(np.arctan2(V[:, 0], -(V[:, 1] - mid[1])))
        if s.look['hat']: th = th * .35
        def edge(V): a = az(V); return (V[:, 2] - chin) - h * (np.interp(np.abs(a), *zip(*line)) - swept * np.interp(a * sg, (-60, -44, -20, 4, 20, 27, 40, 60), (0, .3, 1.5, 1.2, .5, -.2, .3, 0)))
        if style in ('bob', 'long'): return s.falling(l, q, mid, f, e, az, sg)
        def off(V):
            z = (V[:, 2] - chin) / h; a = np.radians(az(V)); top = ease((z - .62) / .30); t = .016 + .068 * top * th + .006 * np.clip(np.cos(a), 0, 1) * top * th; t = t * (1 + .22 * np.cos(a - np.radians(60) * sg) * top)
            return h * (t if style == 'short' else .020 + .030 * top * th)
        if style == 'rim': c = wear.Cloth(b, wear.shell(q, mid) + ('head',), lambda V: np.minimum(edge(V), h * np.interp(np.abs(az(V)), (60, 72, 95, 130, 180), (e + .16, e + .22, e + .27, e + .27, e + .22)) - (V[:, 2] - chin)), lambda V: h * (.012 + .040 * th * np.clip(1 - np.abs((V[:, 2] - chin) / h - e - .06) / .28, 0, 1)), lambda V: np.zeros(len(V)), smooth=2)
        elif style == 'curls':
            rng = np.random.default_rng(7); C = [unit(rng.standard_normal(3))]
            while len(C) < 90: k = unit(rng.standard_normal((60, 3))); C.append(k[np.argmax([-max(c @ x for c in C) for x in k])])      # curls, evenly strewn
            s.curls = C = np.array(C)
            def off(V): d = unit(V - mid); k = np.clip((d @ C.T).max(1), -1, 1); z = (V[:, 2] - chin) / h; return h * th * (.030 + .110 * ease((z - .45) / .40)) * (.72 + .42 * np.sqrt(np.clip(1 - (np.degrees(np.arccos(k)) / 17) ** 2, 0, 1))) * (.35 + .65 * ease(edge(V) / (.13 * h)))
            c = wear.Cloth(b, wear.shell(q, mid, 5) + ('head',), lambda V: edge(V) + h * .016 * np.sin(np.radians(az(V)) * 17), off, lambda V: np.zeros(len(V)), smooth=1)
        else: c = wear.Cloth(b, wear.shell(q, mid) + ('head',), edge, off, lambda V: np.zeros(len(V)), smooth=2)
        c.pinned = {}; s.cap = c
        if style == 'bun': r_ = (l['length'] or .046) * s.g; at = m['back of head'] + np.array([0, r_ * .30, .20 * h]); D, T = wear.ball(3); s.stuck('bun', at + D * r_ * [1.05, .85, 1.], T, l['colour'], loops=[[(-60, 40), (-20, 58), (30, 50), (64, 20)], [(-70, -10), (-30, -40), (20, -44), (60, -20)], [(-20, 14), (8, 26), (30, 6), (8, -16)]], centre=at, r=r_)
        if style == 'tail': s.tail(l, m['back of head'] + np.array([0, .02 * h, .10 * h]))

    def head_bones(s, n): W = np.zeros((n, len(BONES())), 'f4'); W[:, BONES().index('head')] = 1; return W

    def stuck(s, name, V, T, colour, loops=(), centre=None, r=0, loose=None, **more):
        """A thing that sits on the head."""
        net = Net(s.b, V, V.copy(), s.head_bones(len(V)), T, loose or (lambda V: 0 * V[:, 0]), {}, 0, 0); g = s.add(name, net, colour, [(name, np.ones(len(net.T), bool))], **{'rigid': loose is None, 'eps': 4., 'blur': 3., **more})
        for row in loops: p = [centre + r * np.array([np.sin(np.radians(a)) * np.cos(np.radians(e)), np.cos(np.radians(a)) * np.cos(np.radians(e)), np.sin(np.radians(e))]) for a, e in row]; g['shapes'].append(dict(on=name, kind='line', pts=np.array(p), w=.8, thin=.4))
        return g

    def tail(s, l, a):
        """A pony tail: one mass that swings after the head."""
        g = s.g; L = (l['length'] or .26) * g; way = unit(np.array([0, .8, .25])); down = np.array([0, 0, -1.]); pts = [a]; n = 11
        for j in range(n): q = j / (n - 1); pts.append(pts[-1] + unit(way * (1 - q) ** 2 + down * (q * 1.6 + .05)) * L / n)
        rad = np.interp(np.linspace(0, 1, n + 1), (0, .10, .28, .55, .85, 1), (.013, .017, .030, .031, .018, .003)) * g * l['thick']; pts = np.array(pts); d = unit(np.gradient(pts, axis=0)); V, T = [], []; m = 14; t = np.arange(m) * 2 * np.pi / m
        for p, r, w in zip(pts, rad, d): x = np.array([1., 0, 0]); y = np.cross(w, x); V.append(p + r * (np.cos(t)[:, None] * x * 1.15 + np.sin(t)[:, None] * y))
        for j in range(n): i = np.arange(m) + j * m; k = np.roll(np.arange(m), -1) + j * m; T += [np.stack([i, k, i + m], 1), np.stack([k, k + m, i + m], 1)]
        V, T = np.concatenate(V), np.concatenate(T); T = T if ((V[T].mean(1) - np.repeat(pts, m, 0)[T[:, 0]]) * B.normals(V, T)[T[:, 0]]).sum() > 0 else T[:, ::-1]; far = lambda X: np.clip((np.linalg.norm(X - a, axis=1) - .03 * g) / L, 0, 1) ** .7; G_ = s.stuck('tail', V, T, l['colour'], loose=far, soft=dict(thick=.016, stiff=(16., 2500.), drag=4.))
        for w0, i0, i1 in ((0., 2, 9), (2.4, 3, 10), (4.2, 1, 7)): G_['shapes'].append(dict(on='tail', kind='line', pts=np.array([pts[i] + rad[i] * .98 * (np.cos(w0 + .12 * i) * np.array([1.15, 0, 0]) + np.sin(w0 + .12 * i) * np.cross(d[i], [1., 0, 0])) for i in range(i0, i1, 2)]), w=.8, thin=.35))
        s.rules += [('top', 'tail')]; s.hide += [('tail', 'top', .03), ('tail', 'neck', .02), ('tail', 'head', .02)]

    def falling(s, l, q, mid, f, e, az, sg):
        """Hair that falls: over the skull, then straight down from its widest place, open in front of the face."""
        b, h, g, m = s.b, s.h, s.g, s.m; chin = m['chin'][2]; n = 80; th = l['thick']; style = l['style']; D = lambda a, el: np.stack([np.sin(a) * np.cos(el), -np.cos(a) * np.cos(el), np.sin(el)], 1); A = np.arange(n) * 2 * np.pi / n; Q = q - mid; rq = np.linalg.norm(Q, axis=1); Q = Q / rq[:, None]
        def skull(d): w = np.exp((d @ Q.T - 1) / .10 ** 2 * 2); return (w * rq).sum(1) / (w.sum(1) + 1e-12)
        rows = [mid + np.array([[0, 0, 1.]]) * (skull(np.array([[0, 0, 1.]])) + .088 * h * th)[:, None]]; els = np.radians(np.linspace(80, 0, 11))
        for el in els: d = D(A, np.full(n, el)); t = h * th * (.036 + .052 * np.sin(el) ** .7); rows.append(mid + d * (skull(d) + t)[:, None])
        hem = chin - (l['length'] - (m['ear lobe.L'][2] - chin) if l['length'] is not None else (.02 if style == 'bob' else .24) * g); base = rows[-1]; zs = np.linspace(mid[2], hem, max(6, int((mid[2] - hem) / (.018 * g))))[1:]
        for z in zs:
            t = (mid[2] - z) / max(mid[2] - hem, .05); w = 1 + (.11 if style == 'bob' else .05) * np.sin(np.pi * min(1, t * 1.05)) - (.05 if style == 'bob' else .02) * ease((t - .6) / .4); p = base.copy(); p[:, :2] = mid[:2] + (base[:, :2] - mid[:2]) * w; p[:, 2] = z + (.012 * g * np.cos(A * 9) if style == 'long' else 0) * t
            if style == 'long': t2 = ease((chin + .02 * g - z) / (.14 * g)); Q = b.V[s.trunk]; yb = Q[(np.abs(Q[:, 2] - z) < .02 * g) & (np.abs(Q[:, 0]) < .10 * g), 1].max(initial=-9.) + .030 * g; p[:, 0] *= 1 - .16 * t2; p[:, 1] += (np.maximum(p[:, 1], yb) - p[:, 1]) * t2 * np.clip(-np.cos(A) * 1.6 + .3, 0, 1)
            rows.append(p)
        V = np.concatenate(rows); T = [np.stack([np.zeros(n, int), 1 + np.arange(n), 1 + np.roll(np.arange(n), -1)], 1)]
        for j in range(len(rows) - 2): i = 1 + j * n + np.arange(n); k = 1 + j * n + np.roll(np.arange(n), -1); T += [np.stack([i, i + n, k], 1), np.stack([k, i + n, k + n], 1)]
        T = np.concatenate(T); T = T if ((V[T].mean(1) - mid) * B.normals(V, T)[T[:, 0]]).sum() > 0 else T[:, ::-1]
        def edge(X): a = np.abs(az(X)); p = az(X) * sg; z = (X[:, 2] - chin) / h; line = np.interp(a, (0, 12, 26, 40, 52, 60, 66), (f - .01, f - .02, f - .06, f - .15, f - .30, .30, -.6)) - .12 * np.interp(p, (-58, -42, -18, 8, 21, 27, 40, 52), (.2, .95, .85, .35, -.12, .25, .35, .1)); return np.maximum((z - line) * h * .7, (a - 63 - 9 * np.clip(z - .1, 0, 1) - (66 * ease((.02 - z) / .42) if style == 'long' else 0)) / 57. * .33 * h)
        fall = lambda X: np.clip((mid[2] - .06 * h - X[:, 2]) / (mid[2] - hem), 0, 1) ** .9 * .95; net = Net(b, V, V.copy(), s.head_bones(len(V)), T, fall, {}, 1, 0, cuts=(edge,)); s.cap = net; s.hem = hem
        s.rules += [('top', 'cap'), ('collar', 'cap'), ('cap inside', 'top'), ('cap inside', 'collar')]; s.hide += [('cap', 'neck', .01), ('cap', 'top', .03), ('cap', 'collar', .015)]

    def hat(s, l):
        """A cap with a peak, or a knitted hat."""
        b, h, m, g = s.b, s.h, s.m, s.g; mid = s.mid; chin = m['chin'][2]; kind = l.get('kind', 'cap'); V, T = wear.shell(s.skull, mid); thick = .050 if s.style in ('none', 'rim', 'short') else .078; low = .735 if kind == 'cap' else .70; e = s.earline; field = lambda V: (V[:, 2] - chin) / h - np.interp(np.degrees(np.arctan2(np.abs(V[:, 0]), -(V[:, 1] - mid[1]))), (0, 60, 100, 180), (low, low, e + .19, e + .10))
        c = wear.Cloth(b, (V, T, 'head'), lambda V: field(V) * h, lambda V: h * (thick + .035 * ease(((V[:, 2] - chin) / h - .75) / .2)), lambda V: np.zeros(len(V)), dict(band=lambda V: (field(V) - .10) * h, **({'mid': lambda V: V[:, 0] + 1e-5} if kind == 'cap' else {})), smooth=2); c.pinned = {}; c.open = np.zeros(len(c.T), bool)
        s.add('hat', c, l['colour'], [('hat', np.ones(len(c.T), bool))], rigid=True, lines=dict(hat=['band'] if kind != 'cap' else ['mid']), eps=5., blur=4.); s.rules += [('head', 'hat'), ('cap', 'hat'), ('hat inside', 'head'), ('hat inside', 'cap')]
        if kind == 'cap':
            rim = c.V[c.rim]; ra = np.degrees(np.arctan2(rim[:, 0], -(rim[:, 1] - mid[1]))); o_ = np.argsort(ra); A = np.linspace(-66, 66, 25); base = np.stack([np.interp(A, ra[o_], rim[o_, i]) for i in range(3)], 1); rows = []; long = .36 * h * np.cos(np.radians(A) * 1.36).clip(0) ** .50
            for t in np.linspace(0, 1, 7): p = base.copy(); p[:, 1] -= long * t; p[:, 0] *= 1 - .06 * t; p[:, 2] += (-.06 * t - .05 * t * t) * h + .014 * h - .16 * h * (np.abs(A) / 66) ** 2 * t * (long / long.max()); rows.append(p)
            under = [p - np.array([0, 0, .016 * h]) for p in rows[::-1]]; V = np.concatenate(rows + under); n = len(A); T = []
            for j in range(len(rows) * 2 - 1): i = np.arange(n - 1) + j * n; T += [np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)]
            T = np.concatenate(T); T = T if B.normals(V, T)[3 * n + n // 2][2] > 0 else T[:, ::-1]; s.stuck('visor', V, T, l.get('peak', l['colour']), eps=3.); s.rules += [('head', 'visor'), ('cap', 'visor')]; s.hide += [('visor', 'head', .01), ('visor', 'cap', .01), ('visor', 'hat', .01)]; s.garments[-1]['net'].open[:] = False

    def beard(s, l):
        """A full beard as a net on the jaw; moustache and stubble are painted with the face."""
        b, h, m = s.b, s.h, s.m; chin = m['chin'][2]; mid = s.mid; z_ = lambda n: (m[n][2] - chin) / h; e, nz, mz = s.earline, z_('nose base'), z_('mouth'); az = lambda V: np.degrees(np.arctan2(np.abs(V[:, 0]), -(V[:, 1] - mid[1])))
        if l.get('style', 'full') != 'full': return
        V, W, T = cut(b, ['head'], lambda V: np.minimum((np.interp(az(V), (0, 5, 12, 20, 30, 44, 60, 72, 82), (nz - .022, nz - .018, nz - .034, mz + .030, mz + .010, mz + .050, e - .10, e + .16, e + .16)) - (V[:, 2] - chin) / h) * h, (77 - az(V)) * .006 * h)); N = B.normals(V, T); a = az(V); z = (V[:, 2] - chin) / h; L = l.get('length') or .012; rim = wear.rims(T, len(V)); t = .010 * h + L * np.clip((mz + .02 - z) / .16, 0, 1) * np.interp(a, (0, 30, 60, 77), (1, .9, .5, .2)); X = V + N * (t * ~rim + .002)[:, None] + np.stack([0 * z, -L * .2 * np.clip((.1 - z) / .1, 0, 1), -L * .8 * np.clip((.1 - z) / .12, 0, 1) * np.interp(a, (0, 40, 70), (1, .7, 0))], 1)
        keep = np.array([n in ('head', 'jaw') for n in BONES()]); W = W * keep; W = W / np.maximum(W.sum(1, keepdims=True), 1e-6); net = Net(b, V, X, W, T, lambda V: 0 * V[:, 0], {}, 3, 2); net.open[:] = False; s.add('beard', net, l.get('colour') or s.look['hair']['colour'], [('beard', np.ones(len(net.T), bool))], rigid=True, eps=4., blur=4.); s.rules += [('head', 'beard'), ('beard', 'cap'), ('neck', 'beard')]; s.hide += [('beard', 'neck', .02), ('beard', 'head', .012), ('beard', 'cap', .01)]


# ---------------------------------------------------------------- the hand at rest
REST = ((22, 26, 13), (22, 28, 14), (19, 26, 13), (14, 23, 11)), ((.84, .42, .34), 12, 20, 28)      # how far the joints of index, middle, ring and little finger bend; the thumb: its way (to the finger tips, to the thumb side, to the palm), bend, bend, roll
def at_rest(b):
    """The hand of somebody who does nothing with it: fingers together and lightly bent, the thumb along the index. How far the fingers must lean to each other depends on the hand, so it is measured on this body once. From then on 'relaxed' means this hand for this body (b.rest), in every pose and every walk."""
    if 'rest' in b.__dict__: return b.rest
    s, e, J = 'R', '.R', b.J; f, way = [tuple(q) for q in REST[0]], REST[1]; fan = [0.] * 4; thick = {}
    for i, name in ((2, 'index'), (3, 'middle'), (4, 'ring'), (5, 'little')): ix = np.unique(b.faces[b.face_part == PARTS.index(name + e)]); a, z = J['finger%d-2' % i + e], J['finger%d-3' % i + e]; d = z - a; t = (b.V[ix] - a) @ d / (d @ d); m = (t > .2) & (t < .9); thick[i] = .74 * float(np.median(np.linalg.norm(b.V[ix[m]] - a - t[m][:, None] * d, axis=1)))
    def line(i): G, P, _ = _make(b, s, '_rest', None); q = [P['finger%d-%d' % (i, c) + e] for c in (1, 2, 3)] + [G['tip%d' % i]]; return np.concatenate([q[c] + (q[c + 1] - q[c]) * np.linspace(0, 1, 7)[:, None] for c in range(3)])
    def told(): PO.SHAPES['_rest'] = dict(f=list(f), fan=tuple(fan), t=way)
    for i, j in ((2, 3), (4, 3), (5, 4)):
        told(); near, best = line(j), None
        for v in np.arange(1, -15, -3.) if i == 2 else np.arange(-3, 28, 3.):
            fan[i - 2] = float(v); told(); d = np.linalg.norm(line(i)[:, None] - near[None], axis=2).min(1)[5:] - thick[i] - thick[j]; c = float((np.maximum(0, -d) ** 2).sum() * 4 + (np.maximum(0, d) ** 2).sum())
            if best is None or c < best[0]: best = c, float(v)
        fan[i - 2] = best[1]
    fan = [.5 * v for v in fan]      # half of the way: so the tips stand side by side as a blunt, slightly slanted edge and do not run together into one point; the small gaps are closed by the drawing (handed)
    PO.SHAPES.pop('_rest'); b.rest = dict(f=f, fan=tuple(fan), t=way); b.__dict__.pop('hands', None); b.__dict__.pop('own hands', None); return b.rest


_make = getattr(PO.make_hand, 'first', PO.make_hand)
def make_hand(b, s, shape, hold, bend=None, thumb_way=None):
    """As in pose.py; a body with a resting hand of its own (at_rest) gets that one for 'relaxed'."""
    if shape != 'relaxed' or hold or 'rest' not in b.__dict__: return _make(b, s, shape, hold, bend, thumb_way)
    name = 'rest %r' % (b.rest,); PO.SHAPES[name] = b.rest
    try: return _make(b, s, name, None, bend, thumb_way)
    finally: PO.SHAPES.pop(name, None)


def lay(p, x, shape):
    """A resting hand on a thigh, a knee, an arm: pose.py bends every finger for itself until it touches, and then they stand crosswise. Here the four fingers stay together and bend as one, as far as the round thing under them asks for; the thumb lies down for itself."""
    b = p.b
    if 'rest' not in b.__dict__ or shape != 'relaxed': return _lay(p, x, shape)
    a, e, J = b.arm[x], '.' + x, b.J; Gh, W = p.G['wrist' + e], p.P['wrist' + e]; s = p.surface(W + Gh @ (a['g'] * .09))
    if s is None: return
    V, Vn = (s[0] - W) @ Gh, s[1] @ Gh; k = b.H / 1.8; best = None
    def gap(q): j = PO.closest(V, q); return ((q - V[j]) * Vn[j]).sum(1)
    for m1 in np.arange(-22, 36, 6.):
        for m2 in np.arange(-22, 40, 8.):
            f = [(q[0] + m1, max(2., q[1] + m2), max(1., q[2] + m2 * .5)) for q in b.rest['f']]; G, P, _ = make_hand(b, x, 'relaxed', None, f, b.rest['t']); at = np.array([q for i in (2, 3, 4, 5) for q in ((P['finger%d-2' % i + e] + P['finger%d-3' % i + e]) / 2, P['finger%d-3' % i + e], G['tip%d' % i])]); d = gap(at) - np.tile([.009, .0085, .0075], 4) * k - CLOTH; c = float((np.maximum(0, -d) ** 2).sum() * 4e4 + np.minimum(np.maximum(0, d), .03).sum() * 5) + (m1 / 60) ** 2 + (m2 / 60) ** 2
            if best is None or c < best[0]: best = c, f
    f, best = best[1], None; t0 = unit(np.array(b.rest['t'][0]))
    for u in (.55, .7, .84):
        for v in (.2, .32, .44, .56):
            for w in (-.1, .1, .22, .34, .5):
                q = PO.make_hand_thumb(b, x, (u, v, w), 10, 16, 28); d = gap(np.array([q[1], (q[1] + q[2]) / 2, q[2], (q[2] + q[3]) / 2, q[3]])) - np.array([.011, .010, .010, .009, .008]) * k - CLOTH; c = float((np.maximum(0, -d) ** 2).sum() * 4e4 + np.minimum(np.maximum(0, d), .03)[2:].sum() * 5) + (1 - unit(np.array([u, v, w])) @ t0) * 2.5
                if best is None or c < best[0]: best = c, ((u, v, w), 10, 16, 28)
    t = best[1]; p.__dict__.setdefault('laid', {})[x] = dict(f=f, t=t); p.fingers = make_hand(b, x, 'relaxed', None, f, t)
    for n, g in p.fingers[0].items():
        if not n.startswith('tip'): p.G[n], p.P[n] = Gh @ g, W + Gh @ p.fingers[1][n]


def reach_arm(p, x, h):
    """A hand that lies on the own thigh or chest lies on the cloth, not on the skin below it."""
    p.on_cloth = getattr(p.b, 'cloth', None) if 'rest' in p.b.__dict__ and isinstance(h.get('to'), str) else None
    try: return _reach(p, x, h)
    finally: p.on_cloth = None


def surface(p, at, r=.24):
    s = _surface(p, at, r); return s if s is None or not getattr(p, 'on_cloth', None) else (s[0] + s[1] * p.on_cloth, s[1])


CLOTH = .001      # a hair's breadth, so that no finger goes through
_reach = getattr(PO.Person.reach_arm, 'first', PO.Person.reach_arm); reach_arm.first = _reach; PO.Person.reach_arm = reach_arm
_surface = getattr(PO.Person.surface, 'first', PO.Person.surface); surface.first = _surface; PO.Person.surface = surface
_lay = getattr(PO.Person.lay, 'first', PO.Person.lay); lay.first = _lay; PO.Person.lay = lay
make_hand.first = _make; PO.make_hand = make_hand
PLAIN = Outfit      # (a film may put its own class in the place of Outfit while it makes a person; this name stays)


def only(own, names):
    """Bones of the kind `names` alone carry these corners."""
    keep = np.array([n.startswith(names) for n in BONES()]); W = own * keep; k = W.sum(1, keepdims=True); W = np.where(k > 1e-6, W / np.maximum(k, 1e-6), 0); side = own[:, [i for i, n in enumerate(BONES()) if n.endswith('.L')]].sum(1) > .5
    for i in np.nonzero(k[:, 0] <= 1e-6)[0]: W[i, BONES().index('lowerleg01.' + ('L' if side[i] else 'R'))] = 1
    return W.astype('f4')


def browed(hair, skin):
    """The colour of the brows: that of the hair a little darker, always well darker than the skin."""
    light = lambda c: sum(int(c[i:i + 2], 16) * k for i, k in ((0, .3), (2, .59), (4, .11))); c = shade(hair, 'd8d0d0')
    for _ in range(8):
        if light(c) < .62 * light(skin): break
        c = mixed(c, '3a2e2c', .18)
    return c


class Colours:
    def __init__(s, l): s.skin = two(l['skin']); s.hair = two(l['hair']['colour']); s.brow = l['face'].get('brow') or browed(l['hair']['colour'], l['skin']); s.iris = l['eyes']; s.mouth, s.tongue = '4a1c22', 'b0585a'; s.shoe = two(l['shoes']['colour']); s.sole = two(l['shoes'].get('sole') or ('ece7da' if l['shoes']['kind'] == 'trainer' else shade(l['shoes']['colour'], '9a9090'))); s.sock = two(l.get('sock') or '3b3f4a'); s.tick = mixed(l['hair']['colour'], 'ffffff', .22); s.lace = 'f1ead9' if l['shoes']['kind'] == 'trainer' else shade(l['shoes']['colour'], '8a8080')


def k_in(n, i): m = np.zeros(n, bool); m[i] = True; return m


def person(look, body=None, cast={}):
    """The table (dict or name of a json file) and a body -> (outfit, skin), everything that never changes."""
    look = json.loads(open(look).read()) if isinstance(look, str) else look; o = Outfit(look, body, cast); k = drawn.Skin(o); V, _, T, _ = B.fine(o.b, o.b.V, 1); C = V[T].mean(1); k.bare, k.over, k.lower = {}, {}, {}
    for x in 'LR':
        i = np.nonzero(k.T['arm' + x])[0]; t = limb(o.b, C[i], x)[0]; i, t = (i[t > o.sleeve_end - .25], t[t > o.sleeve_end - .25]) if o.sleeve_end > .4 else (i, t); k.T['arm' + x] = i; k.lower['arm' + x] = t > .92; k.bare['arm' + x] = t > o.sleeve_end - .10; k.over['arm' + x] = t > o.sleeve_end - (0. if o.calm else .10)      # bare: skin that may lie open beside a sleeve; over: skin that may stand in front of one, on a hand held towards the lens
        i = np.nonzero(k.T['leg' + x])[0]; z = C[i][:, 2]; i, z = i[z < o.leg_end + .12], z[z < o.leg_end + .12]; k.T['leg' + x] = i; k.bare['leg' + x] = z < o.leg_end + .02
        if o.shoekind == 'pump' or o.sock is None: more = np.nonzero(np.isin(k.part, [PARTS.index('shin.' + x), PARTS.index('foot.' + x)]) & (C[:, 2] > .012) & ~k_in(len(C), i))[0]; k.T['leg' + x] = np.r_[i, more]; k.bare['leg' + x] = np.r_[k.bare['leg' + x], np.ones(len(more), bool)]      # the foot in a low shoe
    o.shaped, o.b = o.b, o.own; o.calm and at_rest(o.b); o.b.cloth = .013 if o.calm else None; o.handlong = float(np.linalg.norm(o.b.J['finger3-3.R'] - o.b.J['wrist.R'])) + float(np.linalg.norm(o.b.T['finger3-3.R'] - o.b.J['finger3-3.R'])) * (1 + freehand.HAND * o.drawn); return o, k


# ---------------------------------------------------------------- from picture to picture
HAND = 460.      # a hand is drawn as if it were so long (in points) and its outline is made smaller, line width as everywhere: so a finger tip stays round, however small the person is
def handed(S, p, dg, hand, px):
    """The outline of an arm with its hand, and the lines in the hand. dg: finger of each triangle (1 index to 4 little, 5 thumb, 0 none), px: length of the hand in points of the sheet. Fingers that touch are one form with at most three short lines; no tip is sharper than a third of a finger's width; the thumb always has its line."""
    x0, y0, x1, y1 = p.box; k = float(np.clip(HAND / px, 1, 9)); k = min(k, (9e6 / max(1, (x1 - x0) * (y1 - y0))) ** .5); W, H = int((x1 - x0) * k), int((y1 - y0) * k); q = S.view.scaled(k, x0, y0)(p.V); far, tid = ink.raster(q, p.T, W, H); fw = .092 * px * k; disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(r)) + 1,) * 2); up = lambda m: cv2.resize(m.astype('f4'), (W, H), interpolation=cv2.INTER_LINEAR) > .5
    m = tid >= 0; gone, more = (p.tid >= 0) & ~p.mask, p.mask & (p.tid < 0)
    if gone.any(): m &= ~up(gone)
    if more.any(): m |= up(more)
    lab = np.where(tid >= 0, dg[tid.clip(0)], 0); own = np.where(tid >= 0, hand[tid.clip(0)], False); c = int(fw); pad = lambda a: np.pad(a.astype('u1'), c); shut = lambda a, r: cv2.morphologyEx(a, cv2.MORPH_CLOSE, disc(r * fw)); wide = lambda a, r: cv2.morphologyEx(a, cv2.MORPH_OPEN, disc(r * fw))
    U = shut(pad(m & (lab != 5)), .17) | pad(m); U = wide(shut(U, .08), .33); form = U[c:-c, c:-c] > 0; fill = form & (tid < 0)
    if fill.any():      # a narrow gap that was closed belongs half to the one finger, half to the other: so it gets its line
        _, z = cv2.distanceTransformWithLabels((tid < 0).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); at = np.zeros(z.max() + 1, 'i4'); at[z[tid >= 0]] = np.nonzero(tid.ravel() >= 0)[0]; at = at[z[fill]]; lab[fill], own[fill] = lab.ravel()[at], own.ravel()[at]
    back = sk.Matrix(); back.setScale(1 / k, 1 / k); back.postTranslate(float(x0), float(y0)); u = S.u
    path = sk.Path(); path.setFillType(sk.PathFillType.kEvenOdd); con, tree = cv2.findContours(form.astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for z, h in zip(con, tree[0] if tree is not None else ()):
        if cv2.contourArea(z) > (.6 if h[3] < 0 else .35) * fw * fw: z = ink.soft(ink.even(z[:, 0].astype(float) + .5, 1., True), .09 * fw, True); ink.path_of(ink.curves(z, True, .34 * u * k, 80, max(5, int(.22 * fw))), True, path)
    path.transform(back); inside = cv2.erode(np.pad(form.astype('u1'), 1), disc(1 + .5 * u * k))[1:-1, 1:-1] > 0; edge = cv2.distanceTransform(np.pad(form.astype('u1'), 1), cv2.DIST_L2, 5)[1:-1, 1:-1]; f = np.where(tid >= 0, far, np.nan)
    met = []      # every place where two parts of the hand meet: point, the two parts, how far one stands in front of the other
    if own.any():
        y_, x_ = np.nonzero(own.any(1))[0], np.nonzero(own.any(0))[0]; cy, cx = max(1, y_[0]), max(1, x_[0]); w_ = np.s_[cy:y_[-1] + 1, cx:x_[-1] + 1]
        for dy, dx in ((1, 0), (0, 1)):
            v_ = np.s_[cy - dy:y_[-1] + 1 - dy, cx - dx:x_[-1] + 1 - dx]; ys, xs = np.nonzero(own[w_] & own[v_] & inside[w_] & (lab[w_] != lab[v_])); ys, xs = ys + cy, xs + cx; met.append((ys, xs, lab[ys, xs], lab[ys - dy, xs - dx], np.abs(f[ys, xs] - f[ys - dy, xs - dx])))
    met = [np.concatenate(q) for q in zip(*met)] if met else None
    def border(a, b, jump=None):
        """Lines of points where the parts a and b meet (jump: only where one stands so far in front of the other)."""
        if met is None: return []
        A, B_ = (np.isin(np.arange(6), q) for q in (a, b)); ys, xs, i, j, d = met; t = A[i] & B_[j] | B_[i] & A[j]
        if jump is not None: t &= np.nan_to_num(d, nan=9) > jump
        E = np.zeros(m.shape, bool); E[ys[t], xs[t]] = True; return [l for l in ink.threads(E) if len(l) > .55 * fw]
    size = lambda l: float(np.linalg.norm(np.diff(l, axis=0), axis=1).sum()); out = []; between = sorted([max(l, key=size) for i in (1, 2, 3) for l in [border([i], [i + 1])] if l], key=size, reverse=True)
    many = int(np.interp(fw / k / u, (2.9, 3., 4.2, 4.3, 5.2, 5.3), (0, 1, 1, 2, 2, 3)) + .01); apart = lambda l: all(np.median(np.linalg.norm(l[:, None] - o[None], axis=2).min(1)) > .55 * fw for o, *_ in out)      # the smaller the hand, the fewer lines
    for l in between:      # from the tips towards the knuckles, thinning out before it gets there
        l = ink.soft(ink.even(l, 2.), 5., False); near = edge[l[:, 1].astype(int).clip(0, H - 1), l[:, 0].astype(int).clip(0, W - 1)]
        if np.median(near) < .42 * fw: continue      # it would run beside the outline
        z = edge[l[:, 1].astype(int).clip(0, H - 1), l[:, 0].astype(int).clip(0, W - 1)]; l = l[::-1] if z[-1] < z[0] else l; n = int(len(l) * .72)
        if n > 6 and len(out) < many and apart(l[:n]): out.append((np.vstack([l[0] - unit(l[4] - l[0]) * .4 * fw, l[:n]]), .95, .3))
    step = np.where(np.isfinite(f), f, 0); step = cv2.dilate(step, np.ones((5, 5), 'u1')) - cv2.erode(np.where(np.isfinite(f), f, 9).astype('f4'), np.ones((5, 5), 'u1')); thumb, many = [], len(out); T5, T0 = (np.unique(p.T[hand & (dg == 5 if q_ else dg != 5)]) for q_ in (1, 0)); root = np.intersect1d(T5, T0); tip = S.view.scaled(k, x0, y0)(p.V[T5[np.argmax(((p.V[T5] - p.V[root if len(root) else T5].mean(0)) ** 2).sum(1))]][None])[0, :2] if len(T5) else None
    for l in border([5], [0, 1, 2, 3, 4]):      # the thumb: one line without gaps, as far as it stands in front of the hand or behind it, down to the notch beside it
        l = ink.soft(ink.even(l, 2.), 9., False); x, y = l[:, 0].astype(int).clip(0, W - 1), l[:, 1].astype(int).clip(0, H - 1); ok = (step[y, x] > .0032) & (edge[y, x] > .26 * fw); part = []
        for i, j in runs(ok, 3):
            if part and (i - part[-1][1]) * 2 < .8 * fw: part[-1] = part[-1][0], j
            else: part.append((i, j))
        for i, j in part:
            if (j - i) * 2 < 1.1 * fw: continue
            q = l[i:j]; q = q[::-1] if np.linalg.norm(q[-1] - tip) < np.linalg.norm(q[0] - tip) else q; near = edge[int(q[0][1]), int(q[0][0])]
            if np.linalg.norm(q[0] - tip) > 1.9 * fw: continue      # this is the ball of the thumb, not the thumb
            if near < .8 * fw and len(q) > 8: q = np.vstack([q[0] - unit(q[5] - q[0]) * near, q])[:int(1.6 * fw) + 2]
            if len(q) > 24: d = q[8:] - q[:-8]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; turned = np.nonzero(d @ unit(q[min(len(q) - 1, 20)] - q[0]) < .25)[0]; q = q[:max(12, turned[0])] if len(turned) else q      # it does not run round the ball of the thumb
            thumb.append(q)
    out += [(q, 1., .35) for q in sorted(thumb, key=size)[-2:] if size(q) > .55 * max(map(size, thumb))]
    for l in border([1, 2, 3, 4], [0], .010): l = ink.soft(ink.even(l, 2.), 6., False); len(l) > 5 and len(l) * 2 > 1.2 * fw and apart(l) and out.append((l, 1., .8))
    m2 = cv2.resize(form.astype('u1') * 255, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA) > 100; share = calm_hand(p, hand, int(45 * S.u) if S.much else 0); d2 = p.dark; new = m2 & ~p.mask
    if d2 is not None and new.any(): d2 = np.where(new, cv2.dilate(d2.astype('u1'), np.ones((2 * int(.3 * fw / k) + 3,) * 2, 'u1')), d2)
    p.hand = dict(mask=m2, dark=d2, share=share, path=path, lines=[(l / k + [x0, y0], a, b) for l, a, b in out], fw=fw / k, eps=.45 * fw / k, form=form, lab=lab, k=k, off=(x0, y0)); return p.hand


def calm_hand(p, hand, near=0):
    """On a hand the shadow is one large shape or none: small patches of light or shadow between the fingers go to what is around them. near: so far (pixels) one looks at the forearm: a dark hand on an arm in the light would be a glove."""
    if p.dark is None: return 0.
    on = (p.tid >= 0) & hand[p.tid.clip(0)] & p.mask; d = p.dark > 0; share = float(d[on].mean()) if on.any() else 0.
    if near and share > .62:
        arm = (cv2.blur(on.astype('f4'), (2 * near + 1,) * 2) > 1e-6) & p.mask & ~on
        if arm.sum() > 50 and d[arm].mean() < .6: share = 0.; p.dark = np.where(arm, 0, p.dark).astype(p.dark.dtype)
    on = on | (cv2.dilate(on.astype('u1'), np.ones((9, 9), 'u1')) > 0) & ~p.mask
    if share < .30: p.dark = np.where(on, 0, p.dark).astype(p.dark.dtype)
    elif share > .62: p.dark = np.where(on, 1, p.dark).astype(p.dark.dtype)
    return share


def leash(o, net):
    """How far each point of a garment may stay behind the body: 3 to 6 centimetres on a sleeve (a loose pullover trails more than a shirt), as far as it likes elsewhere. A boy laid a match on a table, and for three drawings his hand
    floated without a forearm: the sleeve had stayed where the arm had been."""
    if not hasattr(net, 'wi'): return None
    W = np.zeros((len(net.V), len(BONES())), 'f4'); np.add.at(W, (np.arange(len(net.V))[:, None], net.wi), net.wt); on = o.armshare(W) > .5
    return np.where(on, o.g * (.03 + .03 * np.clip(net.loose, 0, 1)), np.inf) if on.any() else None


class Dressed:
    """The clothes and the hair of one person in one movement: goes from picture to picture, never backwards."""
    def __init__(s, o, pose, skin, steps=6, eye=None, clear=None):
        s.o, s.pose, s.skin, s.steps = o, pose, skin, steps; s.soft = {g['name']: wear.Soft(g.get('swings', g['net']), o.solid, leash=leash(o, g.get('swings', g['net'])), **g['soft']) for g in o.garments if not g.get('rigid') and g['net'].loose.max() > 0}; [setattr(c, 'round', c.c.round) for c in s.soft.values() if getattr(c.c, 'round', None)]; s.hair = wear.Soft(o.cap, o.solid, thick=.004, stiff=(90., 6000.), drag=9.) if o.cap is not None and o.cap.loose.max() > 0 else None; s.t = None

    def to(s, t):
        if s.t is None: s.t = t - 6.; s.V = {}
        dt = 1 / 24 / s.steps
        def V(k):
            if k not in s.V: s.V[k] = s.o.fleshed(s.pose(k)[0], s.skin(k))
            return s.V[k]
        while s.t < t - 1e-6:
            s.t += 1 / s.steps; k = int(np.floor(s.t + 1e-6)); u = s.t - k; A = V(k); X = A if u < 1e-6 else A * (1 - u) + V(k + 1) * u; N = B.normals(X, s.o.b.faces); G, P = s.pose(s.t); [c.step(G, P, X, N, dt) for c in s.soft.values()]; s.hair and s.hair.step(G, P, X, N, dt); [s.V.pop(q) for q in [q for q in s.V if q < k]]
        G, P = s.pose(t); return state(s.o, G, P, V(int(round(t))), {**{n: c.X for n, c in s.soft.items()}, **({'cap': s.hair.X} if s.hair else {})})


def lying(X, leaf, Y, T, gap):
    """The leaf of a collar lies on the cloth under it, also when a shoulder comes up or the coat gives: else the coat cuts it into small triangles."""
    ids = np.nonzero(((Y > X.min(0) - .05) & (Y < X.max(0) + .05)).all(1))[0]
    if not len(ids): return X
    Q, N, X0, n = Y[ids], B.normals(Y, T)[ids], X, len(X) // 6
    for i in range(6):
        j = wear.B_closest(Q, X); d = X - Q[j]; deep = np.clip(gap - (d * N[j]).sum(1), np.where(leaf > .9, -.03, 0.), .05) * (np.linalg.norm(d, axis=1) < .08) * leaf      # its edge touches the cloth, it does not stand off
        if np.abs(deep).max() < 3e-4: break
        X = X + N[j] * deep[:, None]
        if i < 3: D = (X - X0).reshape(6, n, 3); D = np.concatenate([D[:, :1], .25 * D[:, :-2] + .5 * D[:, 1:-1] + .25 * D[:, 2:], D[:, -1:]], 1); X = X0 + D.reshape(-1, 3)      # evenly along the collar
    return X


def state(o, G, P, V, moved={}):
    out = dict(G=G, P=P, V=V, shoeL=o.shoe['L'].skin(G, P), shoeR=o.shoe['R'].skin(G, P))
    if o.sock is not None: out['sock'] = o.sock.skin(G, P)
    for g in o.garments:
        n = g['name']; c = g.get('swings', g['net']); S = c.skin(G, P); k = np.clip(c.loose * 8, 0, 1)[:, None]; out[n] = S + (wear.calm(c, S + (moved[n] - S) * k, S) - S) * k if n in moved else S
        if getattr(c, 'round', None): out[n] = c.round(out[n], G, P, V)
        if 'swings' in g: out[n] = g['net'].drawn(out[n], o.drawn, G, P)
    for g in o.garments:
        if g.get('on') in out: out[g['name']] = lying(out[g['name']], g['net'].leaf, out[g['on']], o.garment(g['on'])['net'].T, .005 * o.g)
    if o.cap is not None: S = o.cap.skin(G, P); out['cap'] = wear.calm(o.cap, moved['cap'], S) if 'cap' in moved else S
    return out


def still(o, p, pictures=10):
    """One held pose: the cloth has had time to come to rest."""
    G, P, V = p.G, p.P, p.mesh(); d = Dressed(o, lambda t: (G, P), lambda t: V); return d.to(pictures)


# ---------------------------------------------------------------- the drawing
FACE = dict(lid=0., wide=0., low=0., gaze=(0., 0.), brow=0., brow_up=0., brow_in=0., squeeze=0., bags=0., mouth='shut', open=0., corner=0., mouth_wide=0., lip_up=0., loud=1.)
"""lid 1 = eye closed; wide: torn open; low: lower lid pushed up by a smile or a tight look; gaze (to the own left, up) -1 to 1; brow > 0 drawn down in the middle (anger); brow_in: inner ends up (worry); brow_up: both up; squeeze: pressed shut; bags: tired lines.
mouth shut, open (open 0 to 1: the chin goes down with it), rest, wide, round, small, bite, tongue, teeth (clenched), shout (tall) or yell (wide); corner up or down -1 to 1; mouth_wide; lip_up: the upper lip shows the teeth. In place of the table a name of EXPRESSIONS will do, or a list that begins with the name: ('anger', .5) half as strong (.5 a calm drama, 1 usual, 1.5 comedy), ('anger', 'A') with the mouth of a sound (SOUND, MOUTHS), ('anger', 1.5, 'speaks'), ('anger', {'gaze': (.5, 0)}), all together in any order."""
EXPRESSIONS = dict(calm={}, listening=dict(brow_up=.35, brow_in=.15, gaze=(.35, .0), corner=.08), smile=dict(corner=.75, low=.40, brow_up=.15, lid=.08), laugh=dict(mouth='open', open=.85, corner=1., low=.85, lid=.84, brow_up=.45, mouth_wide=.5), worry=dict(brow_in=1., brow=.12, corner=-.45, lid=.06, gaze=(-.2, -.15)), anger=dict(brow=1., low=.45, lid=.12, corner=-.55, mouth_wide=.1),
                   fear=dict(wide=1., brow_up=.85, brow_in=.9, corner=-.35, mouth_wide=.35, mouth='open', open=.22), tired=dict(lid=.46, brow_in=.30, brow_up=.12, corner=-.25, bags=1., gaze=(0, -.35)))
SPEAKING = dict(calm=dict(mouth='open', open=.35), listening=dict(mouth='open', open=.25), smile=dict(mouth='open', open=.38, corner=.8), laugh=dict(mouth='open', open=1.), worry=dict(mouth='open', open=.38, corner=-.35), anger=dict(mouth='open', open=.62, lip_up=1., corner=-.3), fear=dict(mouth='open', open=1., corner=-.2), tired=dict(mouth='open', open=.24, corner=-.2))


MOUTHS = dict(rest=(.012, .96, .004, .006, 0, 0, 0), wide=(.026, 1.12, .012, .014, .022, .010, 0), open=(None, 1., .012, .008, .010, 0, 1), round=(.050, .46, .018, .014, .010, 0, 1), small=(.006, .34, .003, .004, 0, 0, 0), bite=(.010, .94, .012, .000, .05, 0, 0), tongue=(.036, .94, .010, .008, .014, 0, 2), teeth=(.012, 1.06, .014, .012, .05, 0, 0),
              shout=(.112, .56, .030, .030, .017, .017, 1), yell=(.080, .98, .026, .030, .026, .034, 1))
SOUND = dict(M='shut', B='shut', P='shut', E='wide', I='wide', S='wide', T='wide', A='open', O='round', U='small', W='small', F='bite', V='bite', L='tongue', N='tongue'); SOUND['-'] = 'rest'
"""Mouths for speech: how far the chin goes down (in heights of the head), width, lift of the upper lip, drop of the lower lip, upper teeth, lower teeth, tongue. The corners come from the mood of the face, so each exists happy, neutral and unhappy. loud: 0.6 murmured, 1, 1.4 shouted."""


def jaw(f): m = f['mouth']; return 0. if m == 'shut' else (.128 * f['open'] if m == 'open' else MOUTHS[m][0]) * f['loud']


def looks(face):
    """A table, a name, or (name, table) -> the whole table of a face."""
    if isinstance(face, str): face = (face,)
    if isinstance(face, (tuple, list)):
        out = {**FACE, **EXPRESSIONS[face[0]]}; k = next((x for x in face[1:] if isinstance(x, (int, float))), 1.); top_ = dict(lid=1., wide=1.4, open=1.15, low=1., squeeze=1.)
        for n, v in EXPRESSIONS[face[0]].items(): out[n] = v if isinstance(v, str) else tuple(x * min(k, 1.2) for x in v) if isinstance(v, tuple) else float(np.clip(v * k, -1.6, top_.get(n, 1.6)))
        for x in face[1:]:
            if x == 'speaks': out.update(SPEAKING[face[0]], open=SPEAKING[face[0]]['open'] * k ** .5)
            elif isinstance(x, str): m = SOUND.get(x, x); out['mouth'] = m; out['open'] = {'open': max(.45, out['open'])}.get(m, out['open'])
            elif isinstance(x, dict): out.update(x)
        return out
    return {**FACE, **(face or {})}




def quiet(S, a, b, size):
    """The edge of the piece a along the piece b without teeth (jaw over neck, collar over neck). size: in points of the drawing."""
    at = {p.name: p for p in S.p}
    if a not in at or b not in at: return
    p, q = at[a], at[b]; pad = int(size) + 2; x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3])
    if x1 <= x0 or y1 <= y0: return
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(size) + 1,) * 2); m = np.pad(p.mask.astype('u1'), pad); n = np.zeros_like(m); n[y0 - p.box[1] + pad:y1 - p.box[1] + pad, x0 - p.box[0] + pad:x1 - p.box[0] + pad] = q.mask[y0 - q.box[1]:y1 - q.box[1], x0 - q.box[0]:x1 - q.box[0]]
    calm = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k); calm = np.where((calm > 0) & (m == 0) & (n == 0), 0, calm); zone = cv2.dilate(cv2.morphologyEx(n, cv2.MORPH_OPEN, k), k) > 0; p.mask = np.where(zone, calm, m)[pad:-pad, pad:-pad] > 0


def covered(S, q, but=()):
    """Where something else stands in front of the piece q, or close behind it (a shirt under a jacket)."""
    out = np.zeros(q.mask.shape, bool)
    for t in S.p:
        if t is q or t.name.replace(' inside', '') == q.name.replace(' inside', '') or t.name.startswith(tuple(but)) or t.how.get('mates') and t.how.get('mates') == q.how.get('mates'): continue
        x0, y0, x1, y1 = max(t.box[0], q.box[0]), max(t.box[1], q.box[1]), min(t.box[2], q.box[2]), min(t.box[3], q.box[3])
        if x1 > x0 and y1 > y0: A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (q, t)); out[A] |= t.mask[C] & (t.far[C] < q.far[A] + .004)
    return out


def closed(S, G_of):
    """Cloth that is folded over itself far from an opening is no look inside: it stays part of the piece."""
    at = {p.name: p for p in S.p}
    for n, g in G_of.items():
        q = at.get(n + ' inside')
        if q is None or 'collar' in n: continue
        if n in ('coat', 'skirt') or g.get('hangs'):      # one looks into it; only the border between outside and inside is made calm
            p = at[n]
            if 'arm hole' not in g:      # the cloth beside the hole of the arm: folded over there it is a crease, one does not look in
                net, m = g['net'], dict((a, b) for a, b in g['pieces'])[n]; arm = [b for a, b in g['pieces'] if a.startswith(('arm', 'sleeve'))]; g['arm hole'] = False
                if arm: c = getattr(net, 'coarse', net); k = len(c.T); q_ = c.V[np.unique(c.T[np.any(arm, 0)[:k]])]; c_ = c.V[c.T[m[:k]]].mean(1); g['arm hole'] = np.tile(np.array([np.min(((q_ - x) ** 2).sum(1)) for x in c_]) < (.10 * net.b.H / 1.8) ** 2, len(net.T) // k)      # (a finer net has every triangle of the coarse one in four: the same answer, sixteen times as fast)
            def whole_(cov=None if g['arm hole'] is False else covered(S, q, [n, 'arm', 'sleeve'])):
                if cov is not None: bit = q.mask & g['arm hole'][q.tid.clip(0)] & ~cov; p.mask |= bit; q.mask &= ~bit
            whole_()
            j_, lab, info, _ = cv2.connectedComponentsWithStats(q.mask.astype('u1')); small = np.nonzero((info[:, 4] < 260 * S.u ** 2) | (np.minimum(info[:, 2], info[:, 3]) < 7 * S.u))[0]; bit = np.isin(lab, small[small > 0]); p.mask |= bit; q.mask &= ~bit      # a grazing edge is no look inside
            U = p.mask | q.mask; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(4 * S.u) + 1,) * 2); w = int(4 * S.u) + 2; m = cv2.morphologyEx(cv2.morphologyEx(np.pad(p.mask.astype('u1'), w), cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)[w:-w, w:-w] > 0; near = cv2.dilate(q.mask.astype('u1'), k) > 0; m = np.where(near, m & U, p.mask); q.mask = U & (cv2.dilate((U & ~m).astype('u1'), np.ones((3, 3), 'u1')) > 0); p.mask = m; calm(S) and whole_(); continue      # (the calm border has given narrow strips back to the inside)
        m = dict((a, b) for a, b in g['pieces'])[n]; ok = g['net'].open[m]
        if n.startswith(SLEEVES) and getattr(g['net'], 't_of', None): lower(g['net']); t = g['net'].along[m]; ok = ok & (t > max(.35, float(t.max()) - .45))      # one looks into a sleeve at the hand only: at the shoulder it is sewn on, also when the neckline of a child is close to it
        back = q.mask & ~ok[q.tid.clip(0)]
        if back.any(): at[n].mask |= back; q.mask &= ~back


def scraps(S, least=.012):
    """Of the back of a collar one sees either a proper piece behind the neck or nothing. A crumb of it, dark and with a line round it, looks like a tab that somebody has forgotten there: it goes to the shirt."""
    at = {p.name: (i, p) for i, p in enumerate(S.p)}
    for n in ('top', 'collar'):
        if n not in at or n + ' inside' not in at or n in getattr(S, 'cuff', {}): continue
        (k, p), (i, q) = at[n], at[n + ' inside']
        if p.mask.shape != q.mask.shape: continue
        x0, y0, x1, y1 = q.box; X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(S.W, x1), min(S.H, y1); seen = np.zeros(q.mask.shape, bool); w = np.s_[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; seen[w] = S.top[Y0:Y1, X0:X1] == i
        m, lab, info, _ = cv2.connectedComponentsWithStats(seen.astype('u1')); small = [c for c in range(1, m) if info[c, 4] < least * tall(S) ** 2]
        if small: bit = np.isin(lab, small); p.mask |= bit; q.mask &= ~bit; S.top[Y0:Y1, X0:X1][bit[w]] = k


def behind(S, a, b, slack=.004, size=0):
    """What of the piece a lies behind the piece b is not drawn over it (hair of the neck, seen from the front)."""
    at = {p.name: p for p in S.p}
    if a not in at or b not in at: return
    p, q = at[a], at[b]; x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3])
    if x1 <= x0 or y1 <= y0: return
    A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (p, q)); hid = q.mask[C] & (q.far[C] < p.far[A] - slack); hid = cv2.morphologyEx(hid.astype('u1'), cv2.MORPH_CLOSE, np.ones((5, 5), 'u1'))
    if size >= 1: k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(size) + 1,) * 2); r = int(size) + 2; hid = cv2.morphologyEx(cv2.morphologyEx(np.pad(hid, r), cv2.MORPH_CLOSE, k), cv2.MORPH_OPEN, k)[r:-r, r:-r]
    p.mask[A] &= ~(hid > 0)


def calm(S): return bool(getattr(S, 'calm', False))


def unseen(S, pile):
    """The far sleeve of an open jacket goes on behind the shirt. There it has no edge and joins nothing; a small rest stays below the edge of the shirt."""
    shirt = [i for i, p in enumerate(pile) if p.name.startswith(('top', 'collar', 'neck', 'tie', 'knot', 'apron')) and not p.name.startswith('collarc')]
    for i, p in enumerate(pile):
        if p.name not in ('armcL', 'armcR') or not p.mask.any(): continue
        x, y = p.box[:2]; h, w = p.mask.shape; T = np.full((h, w), -1); a, b = max(0, -y), max(0, -x); t = S.top[max(0, y):max(0, y + h), max(0, x):max(0, x + w)]; T[a:a + t.shape[0], b:b + t.shape[1]] = t; hid = p.mask & np.isin(T, shirt); k = 2 * int(4 * S.u) + 1
        if hid.any(): p.mask = p.mask & ~(hid & (cv2.dilate((p.mask & (T == i)).astype('u1'), np.ones((k, k), 'u1')) == 0))


def slits(S, ps, L, F, D, at, corner, pile):
    """A gap between arm and body that is narrower than ten points closes: there is one line then, not two ends of lines. Wider gaps stay open."""
    free = 1 - cv2.morphologyEx((L > 0).astype('u1'), cv2.MORPH_CLOSE, np.ones((5, 5), 'u1')); hair = (free == 0) & (L == 0); c, lab, info, _ = cv2.connectedComponentsWithStats(free); H, W = L.shape; dt = cv2.distanceTransform(free, cv2.DIST_L2, 5); fill = np.zeros(L.shape, bool)
    for j in range(1, c):
        a, b, w_, h_, n_ = info[j]
        if a == 0 or b == 0 or a + w_ == W or b + h_ == H: continue
        z = np.s_[b:b + h_, a:a + w_]; m = lab[z] == j
        if 2 * dt[z][m].max() < 10 * S.u + 1: fill[z] |= m
    fill |= hair; x0, y0 = corner; a, b = max(0, -y0), max(0, -x0); T = S.top[max(0, y0):max(0, y0 + H), max(0, x0):max(0, x0 + W)]; shirt = [i for i, p in enumerate(pile) if p.name.startswith(('top', 'collar', 'neck', 'tie', 'knot', 'apron'))]
    fill[a:a + T.shape[0], b:b + T.shape[1]] &= ~np.isin(T, shirt)      # the shirt in the opening of a coat is no gap
    if not fill.any(): return
    to = [cv2.distanceTransform((L != n).astype('u1'), cv2.DIST_L2, 5) for n in range(1, len(ps) + 1)]; first = min(i for i, _ in ps)
    for n in np.argsort([-(t[fill].min() if fill.any() else 0) for t in to])[::-1]:
        i, p = ps[n]; v = at(p); f = fill[v] & (to[n][v] <= np.min([t[v] for t in to], 0) + 6 * S.u)
        if not f.any() or not p.mask.any(): continue
        _, lb = cv2.distanceTransformWithLabels((~p.mask).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(p.mask); Y = np.zeros(lb.max() + 1, int); X = Y.copy(); Y[lb[ys, xs]] = ys; X[lb[ys, xs]] = xs; Y, X = Y[lb[f]], X[lb[f]]
        for k in ('far', 'tid', 'dark'):
            a = getattr(p, k, None)
            if a is not None: a = a.copy(); a[f] = a[Y, X]; setattr(p, k, a)
        p.mask = p.mask | f; L[v] = np.where(f, n + 1, L[v]); F[v] = np.where(f, p.far, F[v]); fill[v] &= ~f
        if p.dark is not None: D[v] = np.where(f, p.dark, D[v])
        ys, xs = np.nonzero(f); ys, xs = ys + p.box[1], xs + p.box[0]; k = (ys >= 0) & (xs >= 0) & (ys < S.top.shape[0]) & (xs < S.top.shape[1]); ys, xs = ys[k], xs[k]; k = S.top[ys, xs] < first; S.top[ys[k], xs[k]] = i


def without(gaps, path):
    for g in gaps: path = sk.Op(path, g, sk.PathOp.kDifference_PathOp) or path
    return path


def settled(S, pile, h):
    """Sleeve and body of a garment are one cloth that folds over itself at the arm pit. Who is seen where is settled here once for all lines and colours: the border between them runs smoothly, a visible bit smaller than two hundredths of the head belongs to the piece around it, and the shadow is one shape over the whole garment. h: height of the head in points."""
    sets = {}
    for i, p in enumerate(pile):
        if p.how.get('mates') and 'inside' not in p.name and p.mask.any(): sets.setdefault(p.how['mates'], []).append((i, p))
    for ps in sets.values():
        if len(ps) < 2: continue
        sig = max(1., .012 * h); w = int(3 * sig) + 6; x0, y0 = (min(p.box[j] for _, p in ps) - w for j in (0, 1)); x1, y1 = max(p.box[0] + p.mask.shape[1] for _, p in ps) + w, max(p.box[1] + p.mask.shape[0] for _, p in ps) + w; L = np.zeros((y1 - y0, x1 - x0), 'u1'); F = np.full(L.shape, np.inf, 'f4'); D = np.zeros(L.shape, bool); at = lambda p: np.s_[p.box[1] - y0:p.box[1] - y0 + p.mask.shape[0], p.box[0] - x0:p.box[0] - x0 + p.mask.shape[1]]
        for n, (_, p) in enumerate(ps, 1): v = at(p); L[v] = np.where(p.mask, n, L[v]); F[v] = np.where(p.mask, p.far, F[v]); D[v] = np.where(p.mask, p.dark, D[v]) if p.dark is not None else D[v]
        S.gaps = getattr(S, 'gaps', {}); c = 0
        if calm(S): slits(S, ps, L, F, D, at, (x0, y0), pile); c, lab, info, _ = cv2.connectedComponentsWithStats(1 - cv2.morphologyEx((L > 0).astype('u1'), cv2.MORPH_CLOSE, np.ones((5, 5), 'u1')))
        for j in range(1, c):      # the wider gaps between arm and body are cut out of the cloth
            if info[j, 0] and info[j, 1] and info[j, 0] + info[j, 2] < L.shape[1] and info[j, 1] + info[j, 3] < L.shape[0] and info[j, 4] >= 60 * S.u ** 2: S.gaps.setdefault(ps[0][1].how['mates'], []).append(ink.outline(lab == j, err=.62 * S.u, least=30 * S.u ** 2, off=np.array([x0, y0], float), holes=False))
        U = L > 0; new = np.where(U, np.argmax([cv2.GaussianBlur((L == n).astype('f4'), (0, 0), sig) for n in range(1, len(ps) + 1)], 0) + 1, 0).astype('u1'); small = np.zeros(L.shape, bool)
        for n in range(1, len(ps) + 1):
            c, lab, info, _ = cv2.connectedComponentsWithStats((new == n).astype('u1'))
            for j in range(1, c):
                if info[j, 4] >= .011 * h * h: continue
                a, b, w_, h_ = info[j, :4]; z = np.s_[max(0, b - 2):b + h_ + 2, max(0, a - 2):a + w_ + 2]; m = lab[z] == j; ring = (cv2.dilate(m.astype('u1'), np.ones((3, 3), 'u1')) > 0) & ~m
                if ((new[z] != n) & (new[z] > 0) & ring).any(): small[z] |= m
        hole = np.zeros(L.shape, bool)      # the opening of a sleeve is no crumb of the shirt: nobody closes it
        for _, p in ps:
            if p.name in getattr(S, 'cuff', {}): hole[at(p)] |= S.cuff[p.name].hole
        small &= ~hole; new = np.where(hole, L, new)
        if small.any(): _, lab = cv2.distanceTransformWithLabels((small | ~U).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(~(small | ~U)); whose = np.zeros(lab.max() + 1, 'u1'); whose[lab[ys, xs]] = new[ys, xs]; new = np.where(small, whose[lab], new)
        own = np.zeros(L.shape, bool)
        for n, (_, p) in enumerate(ps, 1): v = at(p); own[v] |= new[v] == n
        new = np.where(own, new, L); S.common = getattr(S, 'common', {}); how = ps[0][1].how; shade_ = shadow(types.SimpleNamespace(off=np.array([x0, y0], float), how=how, parts=[p for _, p in ps]), S.u, how['eps'] * S.u, max(how.get('least', 60) * S.u ** 2, .075 * h * h * calm(S)), U, D); top = S.top;      # (a speck of shadow that comes and goes is worse than none)
        a, b = max(0, -y0), max(0, -x0); T = top[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]; q = np.s_[a:a + T.shape[0], b:b + T.shape[1]]
        for n, (i, p) in enumerate(ps, 1): S.common[p.name] = shade_
        rank = np.array([-1] + [i for i, _ in ps]); was, now = L[q], new[q]; new[q] = np.where((was > 0) & (now != was) & (T > rank[was]) & (T < rank[now]), was, now)      # what lies behind the knot of a tie, a collar or a chin is not handed to a piece in front of it
        old = np.array([-9] + [i for i, _ in ps]); T[...] = np.where((new[q] != L[q]) & (T == old[L[q]]), old[new[q]], T)
        mates_ = np.zeros(L.shape, 'u1'); mates_[q] = np.isin(T, old[1:])      # reach: the shadow goes two points over the seam, or a hair of light stays there
        for n, (_, p) in enumerate(ps, 1): v = at(p); got = (new[v] == n) & (L[v] != n); p.mask = (p.mask & ~((L[v] == n) & (new[v] != n))) | (new[v] == n); p.far = np.where(got, F[v], p.far); p.reach = cv2.dilate(p.mask.astype('u1'), np.ones((5, 5), 'u1')) & mates_[v]; g_ = int(7 * S.u); p.mates = np.pad(mates_, g_)[v[0].start:v[0].stop + 2 * g_, v[1].start:v[1].stop + 2 * g_]


def rounded(S, name, size):
    """The edge of a collar runs in one curve, it does not follow every wave of the cloth below. size: in points of the drawing."""
    for p in S.p:
        if p.name == name and p.mask.any(): w = int(3 * size) + 2; m = cv2.GaussianBlur(np.pad(p.mask, w).astype('f4'), (0, 0), max(1., size))[w:-w, w:-w] > .5; p.far = np.where(m & ~np.isfinite(p.far), np.median(p.far[p.mask]), p.far); p.mask = m


def tucked_in(S, bare):
    """In a quick movement the sleeve comes after the arm: skin that belongs under it is not drawn beside it."""
    for p in S.p:
        b = bare.get(p.name)
        if b is None or not p.name.startswith('arm') or not p.mask.any(): continue
        bad = p.mask & ~b[p.tid.clip(0)]; cover = np.zeros(p.mask.shape, bool)
        for q in S.p:
            if q.name.replace(' inside', '') not in ('sleeve' + p.name[3:], 'armc' + p.name[3:]): continue
            x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3])
            if x1 > x0 and y1 > y0: A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (p, q)); cover[A] |= q.mask[C]
        if cover.any(): p.mask &= ~(bad & ~cover)


def crumbs(S, h):
    """A bit of hair smaller than a hundredth of the head that lies alone on a shoulder is left out."""
    for p in S.p:
        if not p.name.startswith(('cap', 'tail')) or not p.mask.any(): continue
        c, lab, info, _ = cv2.connectedComponentsWithStats(p.mask.astype('u1'))
        if c > 2: a = info[1:, 4]; bad = [j + 1 for j in range(c - 1) if a[j] < .012 * h * h and j != a.argmax()]; p.mask &= ~np.isin(lab, bad) if bad else True


def peeping(S, least=.035):
    """What is worn under a coat does not look out over it: a scrap of the shirt on the shoulder, beside the collar, is left out. The open front, a cuff and the shirt collar are no scraps."""
    at = {p.name: p for p in S.p}; t = at.get('top')
    if t is None or 'coat' not in at or not t.mask.any(): return
    free = t.mask.copy()
    for q in S.p:
        if q.name.startswith(('coat', 'armc', 'collar', 'apron', 'knot')) and not q.name.endswith(' inside') and q.mask.any():
            x0, y0, x1, y1 = max(t.box[0], q.box[0]), max(t.box[1], q.box[1]), min(t.box[2], q.box[2]), min(t.box[3], q.box[3])
            if x1 > x0 and y1 > y0: free[y0 - t.box[1]:y1 - t.box[1], x0 - t.box[0]:x1 - t.box[0]] &= ~q.mask[y0 - q.box[1]:y1 - q.box[1], x0 - q.box[0]:x1 - q.box[0]]
    _, lab, info, _ = cv2.connectedComponentsWithStats(free.astype('u1')); small = [i for i in range(1, len(info)) if info[i, 4] < least * tall(S) ** 2 and i != 1 + info[1:, 4].argmax()]
    if small: t.mask = t.mask & ~(cv2.dilate(np.isin(lab, small).astype('u1'), np.ones((3, 3), 'u1')) > 0)


def tucked(S, slack=.03):
    """The far side of a waistband, seen over the near one, lies behind the shirt."""
    t = next((q for q in S.p if q.name == 'top'), None)
    for p in S.p if t is not None else ():
        if p.name not in ('low', 'lowL', 'lowR', 'belt', 'skirt'): continue
        x0, y0, x1, y1 = max(p.box[0], t.box[0]), max(p.box[1], t.box[1]), min(p.box[2], t.box[2]), min(p.box[3], t.box[3])
        if x1 > x0 and y1 > y0: A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (p, t)); p.mask[A] &= ~(t.mask[C] & (t.far[C] < p.far[A] - slack))


def filled(S):
    """Splinters of a garment that no piece has taken (they were too thin to be a piece): the neighbour takes them, or the shirt would look through."""
    sets = {}; r = max(1, int(4 * S.u)); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    for p in S.p:
        if p.how.get('mates') and 'inside' not in p.name: sets.setdefault(p.how['mates'], []).append(p)
    for ps in sets.values():
        own = {p.name for p in ps}; ps_ = ps + [q for q in S.p if q.name.endswith(' inside') and q.name[:-7] in own]; x0, y0 = min(p.box[0] for p in ps_) - r, min(p.box[1] for p in ps_) - r; x1, y1 = max(p.box[0] + p.mask.shape[1] for p in ps_) + r, max(p.box[1] + p.mask.shape[0] for p in ps_) + r; M = np.zeros((y1 - y0, x1 - x0), 'u1'); R = M.copy(); at = lambda p: np.s_[p.box[1] - y0:p.box[1] - y0 + p.mask.shape[0], p.box[0] - x0:p.box[0] - x0 + p.mask.shape[1]]
        for p in ps_: M[at(p)] |= p.mask; R[at(p)] |= np.isfinite(p.far) & (p.far < 50)
        gap = (R > 0) & (M == 0)
        if not gap.any(): continue
        gap &= cv2.morphologyEx(gap.astype('u1'), cv2.MORPH_OPEN, k) == 0
        for p in ps:
            f = np.isfinite(p.far) & (p.far < 50); a = gap[at(p)] & f & (cv2.dilate(p.mask.astype('u1'), k) > 0); p.mask = p.mask | a; gap[at(p)] &= ~a


def sewn(S, p, by, later=None, gap=0, before=()):
    """A sleeve and its shirt are one cloth: what is painted first reaches a little way under the other, with the same shade there -> mask, shadow."""
    later = S.p if later is None else later; own = np.pad(p.mask, by); dark = np.pad(p.dark, by) & own if p.dark is not None else own & False; near = cv2.dilate(own.astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * by + 1,) * 2)) > 0; m, d = own.copy(), dark.copy(); U = np.zeros_like(own)
    for q in later:
        if q is p or not p.how.get('mates') or q.how.get('mates') != p.how['mates'] or q.dark is None or 'inside' in q.name: continue
        y, x = q.box[1] - p.box[1] + by, q.box[0] - p.box[0] + by; H, W = q.mask.shape; a, b, c, f = max(0, y), min(m.shape[0], y + H), max(0, x), min(m.shape[1], x + W)
        if b > a and f > c: t = near[a:b, c:f] & q.mask[a - y:b - y, c - x:f - x] & ~own[a:b, c:f]; m[a:b, c:f] |= t; d[a:b, c:f] |= t & q.dark[a - y:b - y, c - x:f - x]; U[a:b, c:f] |= q.mask[a - y:b - y, c - x:f - x]
    if gap and len(before):      # what lies between the two (a shirt) must not look through the seam: where both have the same depth, the later one also reaches over the earlier one
        r_ = max(2, int(.45 * by)); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1,) * 2); f0 = cv2.erode(np.pad(np.where(p.mask & np.isfinite(p.far), p.far, 1e6), by, constant_values=1e6).astype('f4'), k)
        for q in before:
            if not p.how.get('mates') or q.how.get('mates') != p.how['mates'] or q.dark is None or 'inside' in q.name: continue
            y, x = q.box[1] - p.box[1] + by, q.box[0] - p.box[0] + by; H, W = q.mask.shape; a, b, c, f = max(0, y), min(m.shape[0], y + H), max(0, x), min(m.shape[1], x + W)
            if b > a and f > c: v = np.s_[a - y:b - y, c - x:f - x]; t = q.mask[v] & ~own[a:b, c:f] & (np.abs(f0[a:b, c:f] - q.far[v]) < .02); m[a:b, c:f] |= t; d[a:b, c:f] |= t & q.dark[v]
    if gap and U.any():      # no slit between them through which the shirt shows
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * gap + 1,) * 2); f_ = lambda a: cv2.dilate(a.astype('u1'), k) > 0; W_ = (own | U).astype('u1'); slit = (cv2.morphologyEx(W_, cv2.MORPH_CLOSE, k) > 0) & (W_ == 0) & f_(own) & f_(U); u_ = np.zeros_like(own)
        for q in S.p:
            if q.how.get('mates') == p.how['mates'] and 'inside' not in q.name: continue
            y, x = q.box[1] - p.box[1] + by, q.box[0] - p.box[0] + by; H, W = q.mask.shape; a, b, c, f = max(0, y), min(m.shape[0], y + H), max(0, x), min(m.shape[1], x + W)
            if b > a and f > c: u_[a:b, c:f] |= q.mask[a - y:b - y, c - x:f - x]
        slit &= u_; m |= slit; d |= slit & (cv2.dilate(d.astype('u1'), k) > 0)
    return cv2.morphologyEx(m.astype('u1'), cv2.MORPH_CLOSE, np.ones((3, 3), 'u1')) > 0, d


FLOW = 1.                                                      # how smooth the border of a settled shade is, in parts of the size of the notches that are left out of a straight one


def shadow(p, u, eps, least, mask=None, dark=None, by=0):
    """The shadow of a piece; it reaches a little over the edge of the piece, so that no sliver of light stays there. Its edge is eased (ink.py) for people who are drawn, else straight. Settled for a whole movement (steady.py): one smooth line, in which small changes stay small."""
    if any(q.held is not None for q in getattr(p, 'parts', [p])): return ink.flowing(p.dark if dark is None else dark, p.mask if mask is None else mask, FLOW * eps, least, p.off - by, u)
    r = int(max(6 * u, 0 if not getattr(p, 'how', {}).get('points') else 1.9 * eps)) | 1; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)); d = np.pad((p.dark if dark is None else dark).astype('u1'), r); m = np.pad(p.mask if mask is None else mask, r); k5 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(5 * u) | 1,) * 2); d = d | (cv2.morphologyEx(d | (~m).astype('u1'), cv2.MORPH_CLOSE, k5) & m.astype('u1') & cv2.dilate(d, k5)); d = np.where(m, d, cv2.dilate(d, k)); return ink.angular(d, eps, least, p.off - r - by, few=5. * bool(getattr(p, 'how', {}).get('points')), on=on_piece(getattr(p, 'parts', [p]), m, p.off - r - by, u) if getattr(p, 'how', {}).get('points') else None)


def on_piece(ps, mask, off, u):
    """What ink.eased asks about the cloth under a shade. ps: the pieces that share it, a shirt and its sleeves. mask: all of them together, its corner lies at off."""
    core = cv2.erode(mask.astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(5 * u) | 1,) * 2)) > 0; h, w = core.shape; whole = lambda q: (q[..., 0].round().astype(int).clip(0, w - 1), q[..., 1].round().astype(int).clip(0, h - 1))
    def at(p, q): x, y = (np.atleast_2d(q) + off - p.off).round().astype(int).T; ok = (x >= 0) & (y >= 0) & (x < p.mask.shape[1]) & (y < p.mask.shape[0]); return x * ok, y * ok, ok
    def where(q): x, y = whole(np.atleast_2d(q)); return core[y, x]
    def which(q, seen):
        out = np.zeros(len(q), int)
        for i, p in enumerate(ps, 1):
            x, y, ok = at(p, q); m = p.mask[y, x] & ok
            if seen and getattr(p, 'open', None) is not None: m &= p.open[(y // 2).clip(0, p.open.shape[0] - 1), (x // 2).clip(0, p.open.shape[1] - 1)]
            out = np.where(m, i, out)
        return out
    def turn(a, b):
        got = []
        for q in (a, b):
            for p in ps:
                x, y, ok = at(p, q)
                if ok[0] and p.mask[y[0], x[0]]: w_ = int(12 * u); s = p.tid[max(0, y[0] - w_):y[0] + w_ + 1:4, max(0, x[0] - w_):x[0] + w_ + 1:4]; n = p.N[p.T[s[s >= 0]]].mean((0, 1)) if (s >= 0).any() else np.zeros(3); got.append(n / (np.linalg.norm(n) + 1e-9)); break      # (over a patch: one triangle of a wrinkled cloth says nothing)
        return float(np.clip(np.degrees(np.arccos(np.clip(got[0] @ got[1], -1, 1))) / 50, 0, 1)) if len(got) == 2 else .5
    return types.SimpleNamespace(core=core, where=where, seen=lambda q: where(q) & (which(q, True) > 0), who=lambda q, seen=True: which(q, seen), most={i: 1 if p.name.startswith(('sleeve', 'arm', 'low', 'leg')) else 2 for i, p in enumerate(ps, 1)}, tiny=300 * u * u, turn=turn)


def spread(p, more):
    """Points that a piece gets: distance, triangle and shade come from the nearest point it had."""
    more = more & ~p.mask
    if not more.any() or not p.mask.any(): return
    _, lab = cv2.distanceTransformWithLabels((~p.mask).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(p.mask); Y = np.zeros(lab.max() + 1, int); X = Y.copy(); Y[lab[ys, xs]] = ys; X[lab[ys, xs]] = xs; Y, X = Y[lab[more]], X[lab[more]]
    for k in ('far', 'tid', 'dark'):
        a = getattr(p, k, None)
        if a is not None: a = a.copy(); a[more] = a[Y, X]; setattr(p, k, a)
    p.mask = p.mask | more


def oval(R, many=96):
    """The rim of a garment without its crumples: its first two waves, an oval that may be pressed and tilted."""
    R = np.vstack([R, R[:1]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]; f = np.fft.rfft(np.stack([np.interp(np.linspace(0, d[-1], many, endpoint=False), d, R[:, i]) for i in range(3)], 1), axis=0); f[3:] = 0; return np.fft.irfft(f, many, axis=0)


def cuffs(S, G_of, st, skin, g):
    """The open end of a sleeve as somebody draws it: ONE calm closed curve round the arm. The cloth of a loose sleeve crumples there by millimetres, and point by point of the sheet now the wool was nearer, now the wrist: it bit ragged
    wedges out of the hand, and the edge of the cuff was a loop that ended nowhere. Now the ring of the opening decides: what lies before it is arm, what lies behind it is sleeve, and into the opening one sees as far as the curve goes.
    Only for an opening that looks towards us: from the side and from behind the sleeve covers the arm anyway. g: how large the person is against a grown-up. -> S.cuff: name of the sleeve -> the curve, its lines, the arm before it"""
    S.cuff = {}; at = {p.name: p for p in S.p}
    for n, garment in G_of.items():
        net, x = garment['net'], n[-1]; p, arm = at.get(n), at.get('arm' + x)
        if n[:-1] not in SLEEVES or not getattr(net, 't_of', None) or p is None or arm is None or not p.mask.any() or not arm.mask.any(): continue
        ends = net.__dict__.setdefault('ends', {}); q_ = 1 if x == 'L' else -1
        if x not in ends: t = np.asarray(net.t_of(net.V)); l = [r for r in wear.rim_loops(net.T, len(net.V)) if len(r) > 8 and (net.V[r, 0] * q_).min() > .02 and t[r].min() > .25]; l = max(l, key=lambda r: t[r].mean()) if l else None; ends[x] = None if l is None else (l, float(t[l].mean()))      # worked out once for each garment
        if ends[x] is None: continue
        r, t = ends[x]; R = oval(st[garment['name']][r])
        c = R.mean(0); a, b = ('lowerarm01.', 'wrist.') if t > 1 else ('upperarm01.', 'lowerarm01.'); way = unit(np.cross(R - c, np.roll(R, -1, 0) - c).sum(0)); way = way * (np.sign(way @ (np.asarray(st['P'][b + x], float) - st['P'][a + x])) or 1.)
        if way @ unit(S.view.at - c) < .12: continue
        Y = arm.V[np.unique(arm.T)] - c; h = Y @ way; Y = Y[np.abs(h - .012 * g) < .016 * g]; thick = float(np.median(np.linalg.norm(Y - (Y @ way)[:, None] * way, axis=1))) if len(Y) > 5 else 0.; wide = float(np.median(np.linalg.norm(R - c, axis=1))); R = c + (R - c) * float(np.clip(1.34 * thick / max(wide, 1e-6), 1., 1.4))      # a cuff stands a little away from the wrist. Tight round it, its edge looks like the rounded end of the hand
        Q = S.view(R); px = S.view.f / max(.2, float(Q[:, 2].mean())); disc = lambda r_: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(max(1, r_))) + 1,) * 2); inside = cv2.fillPoly(np.zeros(p.mask.shape, 'u1'), [np.round((Q[:, :2] - p.off - .5) * 16).astype('i4')], 1, cv2.LINE_8, 4) > 0
        inside &= ~(p.mask & (p.far < Q[:, 2].min() - .05 * g))      # the upper sleeve stands before it
        if inside.sum() < 40 * S.u ** 2: continue
        A, C = None, None; x0, y0, x1, y1 = max(p.box[0], arm.box[0]), max(p.box[1], arm.box[1]), min(p.box[2], arm.box[2]), min(p.box[3], arm.box[3]); cloth = np.full(arm.mask.shape, np.inf, 'f4')
        if x1 > x0 and y1 > y0: A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (arm, p)); cloth[A] = np.where(p.mask[C], p.far[C], np.inf)
        of = lambda v: arm.mask & (arm.tid >= 0) & v[arm.tid.clip(0)]; hand = of(skin.hand[skin.T['arm' + x]].reshape(len(arm.T), -1).all(1)); on = hand & np.isfinite(cloth); d = cloth[on] - arm.far[on]; front = of((arm.V[arm.T].mean(1) - c) @ way > 0) & (arm.far < cloth + .05 * g) & ~hand
        if len(d) < 40 or np.median(d) > -.03: front |= hand      # a hand is one thing: whole before its sleeve, or behind it
        if A is not None:      # the skin under a sleeve is not there (Skin.bare): in the opening the wrist ended as a round stub. It goes on into the sleeve as far as one sees in
            deep = S.view(np.array([c, c - way * .05 * g]))[:, :2]; to_ = deep[1] - deep[0]; many = int(np.ceil(np.linalg.norm(to_) / max(1., 1.5 * S.u))) + 1; seen_ = np.zeros(arm.mask.shape, bool); seen_[A] = inside[C]; root = arm.mask & cv2.dilate(seen_.astype('u1'), disc(.25 * r0)).astype(bool) if (r0 := float(np.sqrt(inside.sum() / np.pi))) else arm.mask; more = np.zeros(arm.mask.shape, bool); H_, W_ = more.shape
            for q in np.linspace(0, 1, many)[1:]: dx, dy = np.round(to_ * q).astype(int); more[max(0, dy):min(H_, H_ + dy), max(0, dx):min(W_, W_ + dx)] |= root[max(0, -dy):min(H_, H_ - dy), max(0, -dx):min(W_, W_ - dx)]
            spread(arm, more & cv2.dilate(seen_.astype('u1'), disc(2.5 * S.u)).astype(bool))
        r_ = .016 * g * px; w = int(3 * r_) + 3; near = cv2.dilate(inside.astype('u1'), disc(2 * r_)) > 0; strip = cv2.fillPoly(np.zeros(p.mask.shape, 'u1'), [np.round((np.vstack([cv2.convexHull(np.vstack([Q[:, :2], S.view(R - way * .026 * g)[:, :2]]).astype('f4'))[:, 0]]) - p.off - .5) * 16).astype('i4')], 1, cv2.LINE_8, 4) > 0; strip &= ~(p.far < Q[:, 2].min() - .05 * g); whole_ = cv2.morphologyEx(np.pad((p.mask | inside | strip).astype('u1'), w), cv2.MORPH_CLOSE, disc(r_)); whole_ = cv2.morphologyEx(whole_, cv2.MORPH_OPEN, disc(.5 * r_))[w:-w, w:-w] > 0      # the sleeve goes on up to the curve, and no crumple of it stands out beyond the curve
        back = at.get(n + ' inside'); old = p.mask
        if back is None: back = ink.Piece(n + ' inside', p.V, p.T, (p.tone[1], p.tone[1]), N=p.N); back.q, back.face, back.box, back.off, back.dark = p.q, p.face, p.box, p.off, None; S.p.append(back); S.rules += [(back.name, n)] + [(back.name, k) for j, k in S.rules if j == n and k != back.name]
        back.far, back.tid, back.mask = p.far, p.tid, old; spread(back, inside); back.mask = inside.copy(); back.dark = None; S.rules.append((back.name, 'arm' + x))
        spread(p, near & whole_ & ~inside); p.mask = np.where(near, whole_ & p.mask, p.mask) & ~inside; p.big = getattr(p, 'big', p.mask) & (p.mask | ~near)
        E = ink.even(Q[:, :2], 1., True); e = np.floor(E - arm.off).astype(int); ok = (e[:, 0] >= 0) & (e[:, 1] >= 0) & (e[:, 0] < front.shape[1]) & (e[:, 1] < front.shape[0]); hid = np.zeros(len(E), bool); hid[ok] = (cv2.erode(front.astype('u1'), disc(1.2 * S.u)) > 0)[e[ok, 1], e[ok, 0]]
        e = np.floor(E - p.off).astype(int); ok = (e[:, 0] >= 0) & (e[:, 1] >= 0) & (e[:, 0] < inside.shape[1]) & (e[:, 1] < inside.shape[0]); by = cv2.dilate(inside.astype('u1'), disc(2 * S.u)) > 0; see = np.zeros(len(E), bool); see[ok] = by[e[ok, 1], e[ok, 0]]; see &= ~hid; lines, last = strokes(S, E, see), []
        if A is not None:      # where the back of the hand lies over the edge of the cuff, skin ends at wool: an edge too, and it gets its line
            skin_ = front | arm.mask & seen_; go_on = cv2.erode(np.pad(arm.mask.astype('u1'), 1), disc(2.2 * S.u))[1:-1, 1:-1] > 0; wool = np.zeros(arm.mask.shape, bool); wool[A] = p.mask[C]; wool = cv2.dilate((wool & ~skin_).astype('u1'), disc(1.6 * S.u)) > 0; known_ = E[see][::2] - arm.off if see.any() else None
            for z in cv2.findContours(skin_.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
                if cv2.contourArea(z) < 60 * S.u ** 2: continue
                z = ink.soft(ink.even(z[:, 0].astype(float) + .5, 1., True), 1.6 * S.u, True); a_ = z.astype(int); ok = go_on[a_[:, 1].clip(0, go_on.shape[0] - 1), a_[:, 0].clip(0, go_on.shape[1] - 1)] & wool[a_[:, 1].clip(0, go_on.shape[0] - 1), a_[:, 0].clip(0, go_on.shape[1] - 1)]
                if known_ is not None and ok.any(): i_ = np.nonzero(ok)[0]; ok[i_] = ((z[i_, None] - known_[None]) ** 2).sum(2).min(1) > (2.4 * S.u) ** 2
                last += strokes(S, z + arm.off, ok, 5.)
        eye = unit(S.view.at - c); ahead = eye - (eye @ way) * way; q_ = 1 if x == 'L' else -1
        for row in net.lines.get('cuff', ()) if 'cuff' in garment['lines'].get(n, ()) else ():
            if len(row) < 8 or net.V[row, 0].mean() * q_ < 0 or np.linalg.norm(net.V[row[0]] - net.V[row[-1]]) > .05 * g: continue
            B_ = oval(st[garment['name']][row]); m_ = B_.mean(0); f = S.view(B_)[:, :2]; near_ = (B_ - m_) @ ahead > 0; k_ = int(np.argmin(near_)) if not near_.all() else 0; f, near_ = np.roll(f, -k_, 0), np.roll(near_, -k_); a_ = np.floor(f - arm.off).astype(int); ok = (a_[:, 0] >= 0) & (a_[:, 1] >= 0) & (a_[:, 0] < front.shape[1]) & (a_[:, 1] < front.shape[0]); near_[ok] &= ~front[a_[ok, 1], a_[ok, 0]]
            lines += [ink.path_of(ink.curves(f[i:k], False, .5 * S.u, sig=.5 * S.u), False) for i, k in runs(near_, 4) if k - i > 5]
        S.cuff[n] = types.SimpleNamespace(curve=E, lines=lines, last=last, front=front, hole=inside, oval=ink.outline(inside, err=.5 * S.u, least=10 * S.u ** 2, off=p.off, holes=False))


def strokes(S, q, see, least=3., shut=0.):
    """The parts of a closed curve that one sees, as lines. shut: gaps up to so many points are closed."""
    if not see.any(): return []
    if see.all(): return [ink.path_of(ink.curves(q, True, .5 * S.u, sig=.5 * S.u), True)]
    j = int(np.argmin(see)); q, see = np.roll(q, -j, 0), np.roll(see, -j); out = []
    for i, k in runs(see, 3):
        if out and i - out[-1][1] <= shut: out[-1] = out[-1][0], k
        else: out.append((i, k))
    return [ink.path_of(ink.curves(q[i:k], False, .5 * S.u, sig=.5 * S.u), False) for i, k in out if k - i > least * S.u]


def neckhole(S, G_of, st, o):
    """The same for the round neck of a pullover, a T-shirt or a dress: one curve round the neck instead of a torn edge with hooks behind the ear, and the seam of its band runs beside it. (A shirt has its collar for that.)"""
    garment, at = G_of.get('top'), {p.name: p for p in S.p}; p = at.get('top')
    if garment is None or p is None or not p.mask.any() or 'neck' not in garment['lines'].get('top', ()): return
    net, g = garment['net'], o.g; ends = net.__dict__.setdefault('ends', {})
    if 'neck' not in ends: l = [r for r in wear.rim_loops(net.T, len(net.V)) if len(r) > 12 and net.V[r, 0].min() < 0 < net.V[r, 0].max()]; ends['neck'] = max(l, key=lambda r: net.V[r, 2].mean()) if l else None
    if ends['neck'] is None: return
    X = st['top']; R = oval(X[ends['neck']]); c = R.mean(0); way = unit(np.cross(R - c, np.roll(R, -1, 0) - c).sum(0)); way = way * (np.sign(way @ (np.asarray(st['P']['head'], float) - c)) or 1.); eye = unit(S.view.at - c); to = float(way @ eye); ahead = eye - to * way
    m_ = necks.measure(o); H = np.asarray(st['G']['head'])[:3, :3]; foot = st['V'][m_['foot']].mean(0); up = unit(st['P']['head'] + H @ (m_['chin'] + np.array([0, .41, .17]) * m_['H']) - foot); mid = foot + up * float((c - foot) @ way) / max(.3, float(up @ way)); side_ = np.asarray(st['G']['neck01'])[:3, :3] @ [1., 0, 0]; side_ = unit(side_ - (side_ @ way) * way); D = R - mid; h = (D @ way)[:, None] * way; D = D - h; rho = np.linalg.norm(D, axis=1); cs = np.abs(D @ side_) / (rho + 1e-9); a = m_['wide'] / 2 * m_['H']; most = .82 * a / np.sqrt((.82 * cs) ** 2 + np.clip(1 - cs * cs, 0, 1)) + .011 * g
    wide_ = np.median(rho - most) > .045 * g; was = S.view(R)[:, :2]      # a wide neckline stays wide. Else a finger fits between neck and wool, no more: a neck that fills half of its collar floats
    if not wide_: R = oval(mid + D * np.minimum(1., most / (rho + 1e-9))[:, None] + h); c = R.mean(0)
    Q = S.view(R); u = S.u; px = S.view.f / max(.2, float(Q[:, 2].mean())); disc = lambda r_: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(max(1, r_))) + 1,) * 2); poly = lambda q: cv2.fillPoly(np.zeros(p.mask.shape, 'u1'), [np.round((np.asarray(q) - p.off - .5) * 16).astype('i4')], 1, cv2.LINE_8, 4) > 0; inside = poly(Q[:, :2]); q_ = necks.plan(o, st, S.view); (_, a_), (_, b_) = necks.sides(q_); down = q_['u'] * .35 * q_['H']; pillar = np.vstack([a_[:1] - down, a_, a_[-1:] + down, b_[-1:] + down, b_[::-1], b_[:1] - down])
    if inside.sum() < 40 * u * u and to > .03 or np.linalg.norm(ahead) < .2: return      # seen from straight above
    r_ = .018 * g * px; w = int(3 * r_) + 3; near = cv2.dilate(cv2.morphologyEx(inside.astype('u1'), cv2.MORPH_DILATE, np.ones((3, 3), 'u1')), disc(2 * r_)) > 0; e1 = unit(np.cross(way, [1., 0, 0] if abs(way[0]) < .8 else [0, 1., 0])); e2 = np.cross(way, e1); polar = lambda Y: (np.arctan2((Y - c) @ e2, (Y - c) @ e1), np.hypot((Y - c) @ e1, (Y - c) @ e2), (Y - c) @ way); az, rad, h = polar(R); k = np.argsort(az); at_ = lambda x, v: np.interp(x, az[k], v[k], period=2 * np.pi); az_, rad_, h_ = polar(p.V[p.T].mean(1)); above = p.mask & (p.tid >= 0) & ((h_ > at_(az_, h) + .001 * g) & (rad_ < 1.04 * at_(az_, rad)))[p.tid.clip(0)] & near & ~inside;      # what stands out over the rim in its own direction: the rim is a saddle, no plane
    ax = np.diff(S.view(np.array([c, c + way * .05]))[:, :2], axis=0)[0]; ax = np.array([-ax[1], ax[0]]) / (np.linalg.norm(ax) + 1e-9)
    def nearer_half(C2, depth):      # the two turning points of the oval in the picture part the front from the back
        t = C2 @ ax; i, k = sorted((int(t.argmax()), int(t.argmin()))); one = np.zeros(len(C2), bool); one[i:k] = True; return one if one.any() and (~one).any() and depth[one].mean() > depth[~one].mean() else ~one
    j = nearer_half(Q[:, :2], (R - c) @ ahead); f = int(np.argmin(j)) if not j.all() else 0; rim, on = np.roll(R, -f, 0), np.roll(j, -f); rim = rim[on]; strip = np.vstack([S.view(rim)[:, :2], S.view(rim - way * .022 * g)[::-1, :2]]) - p.off - .5
    front_ = poly(S.view(np.vstack([rim, rim[::-1] - way * .5 * g]))[:, :2]); m = (p.mask & ~above) | inside | poly(was) & (~poly(pillar) | front_) | cv2.fillPoly(np.zeros(p.mask.shape, 'u1'), [np.round(strip * 16).astype('i4')], 1, cv2.LINE_8, 4) > 0      # under the rim there is always the width of a band: no notch at the nape
    whole_ = cv2.morphologyEx(cv2.morphologyEx(np.pad(m.astype('u1'), w), cv2.MORPH_CLOSE, disc(r_)), cv2.MORPH_OPEN, disc(.5 * r_))[w:-w, w:-w] > 0; hole = inside & ~(p.mask & (p.far < Q[:, 2].min() - .05 * g)) if to > .03 else np.zeros_like(inside); back = at.get('top inside')
    if hole.any():      # a splinter of the collar's inside, beside the nape for example, is left out
        n_, lab, info, _ = cv2.connectedComponentsWithStats((hole & ~poly(pillar)).astype('u1')); hole &= ~np.isin(lab, [j_ for j_ in range(1, n_) if info[j_, 4] < .012 * tall(S) ** 2])
    new = np.where(near, whole_, p.mask) & ~hole; far, tid = p.far, p.tid; t = Q[:, :2] @ ax; ends_ = np.zeros(p.mask.shape, 'u1')
    for e in (int(t.argmax()), int(t.argmin())): cv2.circle(ends_, tuple(int(v) for v in np.round(Q[e, :2] - p.off)), int(2.6 * r_), 1, -1)
    calm_ = cv2.GaussianBlur((new | inside).astype('f4'), (0, 0), max(1., .55 * r_)) > .5; new = np.where((ends_ > 0) & (cv2.dilate(inside.astype('u1'), disc(1.5 * u)) == 0), calm_, new) & ~hole      # the ends of the curve run into the line of the shoulder without a step
    new &= ~(poly(pillar) & near) | cv2.dilate(front_.astype('u1'), np.ones((3, 3), 'u1')) > 0      # over the neck there is wool only below the rim in front
    if hole.any():
        if back is None: back = ink.Piece('top inside', p.V, p.T, (p.tone[1], p.tone[1]), N=p.N); back.q, back.face, back.box, back.off, back.dark = p.q, p.face, p.box, p.off, None; S.p.append(back); S.rules += [('top inside', 'top')] + [('top inside', k) for j, k in S.rules if j == 'top' and k != 'top inside']
        low = back.mask & ~near if back.far is far and hasattr(back, 'mask') and back.mask.shape == inside.shape else np.zeros_like(inside); back.far, back.tid, back.mask = far, tid, p.mask; spread(back, hole); back.mask = hole | low; back.dark = None; S.rules.append(('top inside', 'neck'))
    elif back is not None and back.mask.shape == near.shape: back.mask = back.mask & ~near
    spread(p, new & ~p.mask); p.mask = new; p.big = getattr(p, 'big', new) & (new | ~near)
    E = ink.even(Q[:, :2], 1., True); half = nearer_half(E, cv2.resize(((R - c) @ ahead).astype('f4')[:, None], (1, len(E)), interpolation=cv2.INTER_LINEAR)[:, 0])
    (a, _), (b, _) = necks.sides(necks.plan(o, st, S.view)); column = np.vstack([a, b[::-1]]).astype('f4'); bare = np.array([cv2.pointPolygonTest(column[:, None], (float(x), float(y)), False) >= 0 for x, y in E]); skin_ = at.get('neck')
    if skin_ is not None: e = np.floor(E - skin_.off).astype(int); ok = (e[:, 0] >= 0) & (e[:, 1] >= 0) & (e[:, 0] < skin_.mask.shape[1]) & (e[:, 1] < skin_.mask.shape[0]); bare[ok] |= (cv2.dilate(skin_.mask.astype('u1'), disc(1.5 * u)) > 0)[e[ok, 1], e[ok, 0]]
    far_ = (to > .03) & ~bare & ~half; e = np.floor(E - p.off).astype(int); ok = (e[:, 0] >= 2) & (e[:, 1] >= 2) & (e[:, 0] < hole.shape[1] - 2) & (e[:, 1] < hole.shape[0] - 2); by = cv2.dilate(hole.astype('u1'), disc(2 * u)) > 0; far_ &= ok & by[e[:, 1].clip(0, hole.shape[0] - 1), e[:, 0].clip(0, hole.shape[1] - 1)]; lines = strokes(S, E, half) + strokes(S, E, far_, .10 * tall(S) / u)
    for row in net.lines.get('neck', ()):      # the seam of the band: everywhere as far from the rim as in front, also over the shoulders
        if len(row) < 12 or np.linalg.norm(net.V[row[0]] - net.V[row[-1]]) > .05 * g: continue
        ends.setdefault('band', float(np.percentile(np.linalg.norm(net.V[row][:, None] - net.V[ends['neck']][None], axis=2).min(1), 15))); B_ = oval(X[row]); az2, _, _ = polar(B_); k_ = np.argsort(az2); D = np.stack([np.interp(az, az2[k_], B_[k_, n], period=2 * np.pi) for n in range(3)], 1) - R; B_ = oval(R + D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-9) * ends['band']); q = S.view(B_); f = ink.even(q[:, :2], 1., True); z = cv2.resize(q[:, 2:].astype('f4'), (1, len(f)), interpolation=cv2.INTER_LINEAR)[:, 0]
        e = np.floor(f - p.off).astype(int); ok = (e[:, 0] >= 0) & (e[:, 1] >= 0) & (e[:, 0] < new.shape[1]) & (e[:, 1] < new.shape[0]); on = np.zeros(len(f), bool); ahead_ = nearer_half(f, cv2.resize(((B_ - c) @ ahead).astype('f4')[:, None], (1, len(f)), interpolation=cv2.INTER_LINEAR)[:, 0]); on[ok] = new[e[ok, 1], e[ok, 0]] & (ahead_[ok] | (z[ok] < p.far[e[ok, 1], e[ok, 0]] + .03 * g))      # in front one always sees it, also where the wool bulges
        lines += strokes(S, f, on, .12 * tall(S) / u, .15 * tall(S))
    side, edge_ = None, []
    if hole.any():      # in the opening the neck is a column; beside it one sees the inside of the collar and not the slope of the shoulder, which made a ragged patch there
        a, b = a_, b_; col = sk.Path(); col.addPoly([sk.Point(*map(float, x)) for x in pillar], True); whole = ink.outline(hole, err=.5 * u, least=10 * u * u, off=p.off, holes=False); side = sk.Op(whole, col, sk.PathOp.kDifference_PathOp); edge_ = [(whole, ink.path_of(ink.curves(np.vstack([v, v[-1:] + down]), False, .5 * u, sig=.5 * u), False)) for v in (a, b)]
    S.cuff['top'] = types.SimpleNamespace(side=side, edge=edge_, curve=E, lines=lines, front=None, hole=hole, oval=ink.outline(hole, err=.5 * u, least=10 * u * u, off=p.off, holes=False) if hole.any() else sk.Path())


def by_cuff(S, n, X, r):
    """Which of these points of the sheet lie at the curve of the cuff: there it has its one line already."""
    c, out = getattr(S, 'cuff', {}).get(n), np.zeros(len(X), bool)
    if c is None or not len(X): return out
    on = ((X > c.curve.min(0) - r) & (X < c.curve.max(0) + r)).all(1); Y = X[on]; out[on] = np.concatenate([((Y[i:i + 500, None] - c.curve[None, ::3]) ** 2).sum(2).min(1) for i in range(0, len(Y), 500)]) < r * r if len(Y) else False; return out


OVER = (('arm', 'sleeve', .012), ('top', 'low', .05), ('top', 'belt', .05), ('leg', 'low', .03), ('arm', 'armc', .016), ('low', 'top', .05), ('sleeve', 'coat', .05), ('coat', 'low', .05))
SLEEVES, TRUNK, HEADS = ('sleeve', 'armc'), ('top', 'coat', 'collar', 'low', 'belt', 'skirt', 'apron'), ('neck', 'head', 'beard', 'cap', 'hat')


def in_front(S, p, q, skin):
    """p was painted before q. Does a part of it stand in front of q nevertheless? -> (region of the sheet, is it an arm that comes out of its own sleeve), or nothing.
    The pile has ONE order for whole pieces: an arm lies under its sleeve, the far sleeve under the shirt, the shirt under the head. So the hand of the far arm, held before the chest or the chin, was painted over by both, and a flame
    hung in the air. A drawing knows only before or behind: a hand that is held clearly on our side of the body (S.ours) lies before it, all of it and its forearm too, also where wool and skin run through each other by a finger's breadth."""
    cuff = getattr(S, 'cuff', {}); look_in = p.name.endswith(' inside') and p.name[:-7] in cuff and p.name.startswith(SLEEVES); name = p.name[:-7] if look_in else p.name      # what one sees in the opening of a sleeve goes with the sleeve
    if 'inside' in name + q.name: return None
    kind = lambda n: next((k for k in ('armc', 'arm', 'sleeve', 'leg', *TRUNK, *HEADS) if n.startswith(k)), n); a, b = kind(name), kind(q.name); same = name[-1] == q.name[-1]; bare = getattr(skin, 'over', skin.bare).get(p.name, skin.bare.get(p.name))
    if a == 'arm' and same and b in SLEEVES and calm(S):      # its own sleeve
        x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3]); m = np.zeros(p.mask.shape, bool)
        if x1 <= x0 or y1 <= y0: return None
        A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (p, q)); both = p.mask[A] & q.mask[C] & (p.tid[A] >= 0); d = np.where(both, q.far[C], 0) - np.where(both, p.far[A], 0); of_ = lambda t: t[p.tid[A].clip(0)]; h = both & of_(skin.hand[skin.T[p.name]].reshape(len(p.T), -1).all(1)); d_ = d[h & np.isfinite(d)]
        if q.name in cuff: m[A] = both & cuff[q.name].front[A]      # the curve of the cuff has decided
        else: m[A] = both & (d > (.012 if b == 'sleeve' else .016)) & (of_(bare) if bare is not None else True) | (h if len(d_) and np.median(d_) > .012 else False)
        hand = skin.hand[skin.T[p.name]].reshape(len(p.T), -1).all(1)[p.tid.clip(0)] & (p.tid >= 0)
        if q.name in cuff: m |= painted(p, q) & cuff[q.name].front
        elif len(d_) == 0 or np.median(d_) > .012: m |= painted(p, q) & hand
        m = nearer(S, p, q, 0., bare, m, 6) if m.any() else None; return None if m is None else (m, q.name not in cuff)      # also a small piece: a thumb that lay a finger's breadth over the upper sleeve was cut off straight there
    for i, j, gap in OVER:
        if look_in: break
        if (a, b) == (i, j) and (same or i in ('top', 'low', 'sleeve', 'coat')) and not (a in SLEEVES and name in S.lower): m = nearer(S, p, q, gap, bare); return None if m is None else (m, i == 'arm')
    def places():
        x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3])
        if x1 <= x0 or y1 <= y0: return None
        A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (p, q)); return A, C, p.mask[A] & q.mask[C] & (p.tid[A] >= 0)
    of = lambda t, piece, A: t[piece.tid[A].clip(0)]; m = None
    whole_ = False
    if a in ('arm', *SLEEVES) and name in S.lower and (b in TRUNK or b in HEADS or b in SLEEVES and not same):
        if (g := places()) is None: return None
        A, C, both = g; x = name[-1]; low = both & of(S.lower[name], p, A) & (of(bare, p, A) if a == 'arm' and bare is not None else True); d = np.where(both, q.far[C], np.inf) - np.where(both, p.far[A], 0)
        if b in SLEEVES: d_ = d[low & np.isfinite(d)]; m = low & (d > (-.03 if len(d_) > 40 and np.median(d_) > 0 else .012))      # one arm before the other: the nearer half decides for the whole hand
        else:
            deep = S.deep['head' if b in HEADS else x]; ours = (x + ' head' if b in HEADS else x) in S.ours
            m = low if ours and b in TRUNK and (S.deep['elbow.' + x] - deep < .05 or within(q, S.elbow[x]) < .25 * tall(S)) else low & ((p.far[A] < deep) | (d > .02)) if ours else low & (d > .012)
            if a == 'arm': h = low & of(skin.hand[skin.T[p.name]].reshape(len(p.T), -1).all(1), p, A); d_ = d[h & np.isfinite(d)]; whole_ = len(d_) > 40 and np.median(d_) > (-.04 if ours else -.015); m = m if len(d_) <= 40 else m | h if whole_ else m if ours else m & ~h      # a hand is one thing: whole or not at all, never the fingers alone
            if a == 'arm' and b in TRUNK and ours: m |= both & (of(bare, p, A) if bare is not None else True) & (d > .03)      # a bare upper arm that reaches across
    elif a in TRUNK and b in ('arm', *SLEEVES) and q.name in S.lower and S.deep[q.name[-1]] - S.deep['wrist.' + q.name[-1]] < -.03:      # the other way round: a forearm behind the back
        if (g := places()) is None: return None
        A, C, both = g; m = both & (q.tid[C] >= 0) & of(S.lower[q.name], q, C) & (q.far[C] > S.deep[q.name[-1]]) & (p.far[A] < q.far[C] - .02)
    if m is None or not m.any(): return None
    full = np.zeros(p.mask.shape, bool); full[A] = m
    if a == 'arm' and b in (*TRUNK, *SLEEVES) and whole_: full |= painted(p, q) & (p.tid >= 0) & skin.hand[skin.T[p.name]].reshape(len(p.T), -1).all(1)[p.tid.clip(0)]
    m = nearer(S, p, q, 0., bare, full, 6 if a == 'arm' else 60); return None if m is None else (m, False)


def painted(p, q):
    """Where the paint of q lies, on the window of p: a shirt and its sleeve reach some points over their common seam (sewn), and that strip covered a thumb that lay there."""
    out = np.zeros(p.mask.shape, bool); M, by = getattr(q, 'paint', None) or (q.mask, 0); X, Y = q.box[0] - by, q.box[1] - by; x0, y0, x1, y1 = max(p.box[0], X), max(p.box[1], Y), min(p.box[2], X + M.shape[1]), min(p.box[3], Y + M.shape[0])
    if x1 > x0 and y1 > y0: out[y0 - p.box[1]:y1 - p.box[1], x0 - p.box[0]:x1 - p.box[0]] = M[y0 - Y:y1 - Y, x0 - X:x1 - X]
    return out & p.mask


def lower(net):
    """Which triangles of a garment lie below the elbow. Worked out once for each garment."""
    if not hasattr(net, 'lower'): t = np.asarray(net.t_of(net.V)); net.lower = t[net.T].min(1) > .92; net.along = t[net.T].mean(1)
    return True


def within(q, at):
    """How far a place of the sheet lies inside a piece: points to its edge, 0 outside. (An elbow behind the middle of the back: from there no forearm can come round.)"""
    x, y = int(at[0] - q.box[0]), int(at[1] - q.box[1])
    return float(cv2.distanceTransform(np.pad(q.mask.astype('u1'), 1), cv2.DIST_L2, 5)[y + 1, x + 1]) if 0 <= x < q.mask.shape[1] and 0 <= y < q.mask.shape[0] else 0.


def rim_before(S, p, q):
    """The outline of a forearm that lies before the trunk: every edge of the sleeve there, also a short one. (open_rim leaves short edges inside a garment out: on the trunk they would be scratches.)"""
    u = S.u; k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * u) + 1,) * 2); shown = cv2.dilate(S.again[p.name].astype('u1'), k(1.5)) > 0; under = cv2.erode(np.pad(q.mask.astype('u1'), 1), k(1.2))[1:-1, 1:-1] > 0; out = []
    at = lambda M, X, box: (lambda x, y: np.where((x >= 0) & (y >= 0) & (x < M.shape[1]) & (y < M.shape[0]), M[y.clip(0, M.shape[0] - 1), x.clip(0, M.shape[1] - 1)], False))((X[:, 0] - box[0]).astype(int), (X[:, 1] - box[1]).astype(int))
    for c in cv2.findContours(p.mask.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) < 30 * u * u: continue
        X = ink.soft(ink.even(c[:, 0].astype(float) + .5, 1., True), max(1., .008 * tall(S)), True) + p.off; ok = at(shown, X, p.box) & at(under, X, q.box) & ~by_cuff(S, p.name, X, 3.4 * u)
        if not ok.any(): continue
        if not ok.all(): j = int(np.argmin(ok)); X, ok = np.roll(X, -j, 0), np.roll(ok, -j)
        out += [ink.path_of(ink.curves(X[i:j], False, .62 * u, sig=.5 * u), False) for i, j in runs(ok, 3) if j - i > 5 * u]
    return out


def brim(S, p, q, m):
    """A hand held towards the lens stands in front of its sleeve: where the skin ends at the cloth there is the edge of the sleeve, and an edge has a line. p arm, q sleeve, m the region that nearer() gave."""
    u = S.u; k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * u) + 1,) * 2); a = cv2.erode(np.pad(p.mask.astype('u1'), 1), k(2.4))[1:-1, 1:-1] > 0; b = cv2.dilate(q.mask.astype('u1'), k(1.6)) > 0; out = []; now = []; every = []
    at = lambda M, X, box: (lambda x, y: np.where((x >= 0) & (y >= 0) & (x < M.shape[1]) & (y < M.shape[0]), M[y.clip(0, M.shape[0] - 1), x.clip(0, M.shape[1] - 1)], False))((X[:, 0] - box[0]).astype(int), (X[:, 1] - box[1]).astype(int))
    for verb, pts in m:
        z = np.array([[v.x(), v.y()] for v in pts])
        if verb == sk.Path.kMove_Verb: now = []; every.append(now)
        elif verb == sk.Path.kCubic_Verb: now.append(ink.bez(z, np.linspace(0, 1, 24)[:-1]))
    for l in every:
        if not l: continue
        X = ink.even(np.vstack(l), 1., True); ok = at(a, X, p.box) & at(b, X, q.box)
        if not ok.any(): continue
        if not ok.all(): j = int(np.argmin(ok)); X, ok = np.roll(X, -j, 0), np.roll(ok, -j)
        out += [ink.path_of(ink.curves(X[i:j], False, .5 * u, sig=.5 * u), False) for i, j in runs(ok, 2) if j - i > 6 * u]
    return out


def tall(S):
    """Height of a head in points of this sheet. draw says it; a sheet that somebody else has made works it out from the distance."""
    if 'head' not in S.__dict__: f = [float(np.median(p.far[p.mask])) for p in S.p if p.mask.any()]; S.head = S.view.f / max(.35, np.median(f)) * .23 if f else 100.
    return S.head


def nearer(S, p, q, gap, more=None, known=None, least=60):
    """Where p, usually covered by q, stands in front of it by more than gap metres (a hand held towards the lens) -> a region of the sheet, or nothing. known: the places, if somebody has found them already."""
    x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3])
    if x1 <= x0 or y1 <= y0: return None
    A, C = (np.s_[y0 - k.box[1]:y1 - k.box[1], x0 - k.box[0]:x1 - k.box[0]] for k in (p, q)); open_ = np.zeros(p.mask.shape, bool); open_[A] = more[p.tid[A].clip(0)] if more is not None else False; more = 0 if more is None else np.where(more[p.tid[A].clip(0)], 0, 9.); m = np.zeros(p.mask.shape, 'u1'); m[A] = p.mask[A] & q.mask[C] & (p.far[A] < q.far[C] - gap - more); k = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * S.u) + 1,) * 2); m = m if known is None else known.astype('u1'); m = m if least < 60 else cv2.morphologyEx(m, cv2.MORPH_OPEN, k(1.5))
    if m.sum() < max(least * S.u ** 2, .08 * tall(S) ** 2 * p.name.startswith('low') * calm(S)): return None
    if hasattr(S, 'again'): S.again[p.name] = S.again.get(p.name, np.zeros(m.shape, bool)) | (m > 0)
    c_ = 7 if p.name.startswith(('top', 'coat', 'low', 'sleeve', 'armc')) else 2; w_ = 8 + int(c_ * S.u); m = cv2.morphologyEx(np.pad(m, w_), cv2.MORPH_CLOSE, k(c_)); a = np.pad(p.mask, w_); m = m & a; d = cv2.dilate(m, k(2)) > 0; un = np.zeros(p.mask.shape, bool); un[A] = q.mask[C]; un = np.pad(un, w_)
    if c_ > 2: rest = (un & a & (m == 0)).astype('u1'); thin = rest & ~cv2.morphologyEx(rest, cv2.MORPH_OPEN, k(5)); _, lab = cv2.connectedComponents(thin); t_ = np.unique(lab[cv2.dilate(m, k(5)) > 0]); m = m | (np.isin(lab, t_[t_ > 0])).astype('u1'); d = cv2.dilate(m, k(2)) > 0      # no splinters of q are left standing
    if c_ == 2:      # a bit of the sleeve that is left alone on the bare arm is no sleeve: the arm takes it
        n_, lab, info, _ = cv2.connectedComponentsWithStats((un & (m == 0)).astype('u1')); lone = np.nonzero(info[:, 4] < .016 * tall(S) ** 2)[0]; lone = lone[lone > 0]
        if len(lone): m = m | (np.isin(lab, lone) & a).astype('u1'); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k(2)) & a.astype('u1'); d = cv2.dilate(m, k(2)) > 0
    near = (cv2.dilate(m, k(4.5)) > 0) & a & ~un if c_ > 2 else (cv2.dilate(m, k(5)) > 0) & a & ~un & np.pad(open_, w_)      # (the colour of a sleeve is painted a little wider than the sleeve is) there p lies open anyway: so far that the line of q disappears
    return ink.outline(near | d & (~a | (m > 0) | (cv2.dilate(m, k(1)) > 0)), err=.7 * S.u, least=20 * S.u ** 2, off=p.off - w_)


def jawed(Q, J, smile=0., w=None):
    """Where a point of the head goes when the chin drops by J and the cheeks rise. Q: x to the own left, y back from the brow, z up from the chin, in heights of the head."""
    x, y, z = Q.T; f = np.clip((.46 - y) / .42, 0, 1.12); G = lambda u, s: np.exp(-(u / s) ** 2); side = ease((np.abs(x) - .07) / .15); a = ease((.198 - z) / .055) * (1 - side) + ease((.36 - z) / .27) * side; w = a if w is None else np.where(np.isnan(w), a, w); front = ease((.42 - y) / .25)
    return np.stack([x * front * (-.9 * J * G(z - .20, .12) + .045 * smile * G(z - .31, .07)), .30 * J * w * f, -J * f * w + .012 * smile * G(z - .30, .07) * side * front], 1)


class Bend:
    """The outline of the head (or of the beard) once drawn, bent for another mouth without drawing the person again."""
    def __init__(s, S, p, st, o):
        s.view, s.p, s.o, s.G, s.P = S.view, p, o, st['G']['head'], st['P']['head']; m = p.mask & np.isfinite(p.far); _, s.lab = cv2.distanceTransformWithLabels((~m).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(m); s.at = np.zeros((s.lab.max() + 1, 2), int); s.at[s.lab[ys, xs]] = np.stack([xs, ys], 1); s.memo = {}; q_ = np.where(m, p.far, 1e6).astype('f4'); s.far = cv2.erode(cv2.copyMakeBorder(q_, 9, 9, 9, 9, cv2.BORDER_CONSTANT, value=1e6), np.ones((2 * int(6 * S.u) + 1,) * 2, 'u1'))[9:-9, 9:-9]; ok = (s.far < 1e5).astype('f4'); k = 5. * S.u; s.far = cv2.GaussianBlur(np.where(ok > 0, s.far, 0), (0, 0), k) / np.maximum(cv2.GaussianBlur(ok, (0, 0), k), 1e-4)      # the chin itself, not what lies far under it
    def move(s, q, J, smile):
        i = np.floor(q - s.p.off).astype(int); H, W = s.p.mask.shape; x, y = s.at[s.lab[i[:, 1].clip(0, H - 1), i[:, 0].clip(0, W - 1)]].T; z = s.far[y, x]; v = s.view; X = v.at + z[:, None] * ((x + .5 + s.p.off[0] - v.cx)[:, None] / v.f * v.R[0] + (v.cy - y - .5 - s.p.off[1])[:, None] / v.f * v.R[1] + v.R[2]); Q = head_place(s.o, s.G, s.P, X); return q + (v(X + jawed(Q, J, smile) * s.o.h @ s.G.T) - v(X))[:, :2]
    def __call__(s, path, J, smile):
        if J == 0 and smile == 0: return path
        k = id(path)
        if len(s.memo) > 200: s.memo.clear()
        if k not in s.memo: s.memo[k] = path, [(verb, [(a.x(), a.y()) for a in q]) for verb, q in path]      # the path itself too: the line of the jaw is thrown away after every face, and the next path at its address got its points
        parts = s.memo[k][1]; flat = np.array([a for _, q in parts for a in q]).reshape(-1, 2)
        if not len(flat): return path
        new = s.move(flat, J, smile); out = sk.Path(); out.setFillType(path.getFillType()); n = 0
        for verb, q in parts:
            a = new[n:n + len(q)].tolist(); n += len(q); v = str(verb)
            if 'Move' in v: out.moveTo(*a[0])
            elif 'Line' in v: out.lineTo(*a[1])
            elif 'Quad' in v: out.quadTo(*a[1], *a[2])
            elif 'Cubic' in v: out.cubicTo(*a[1], *a[2], *a[3])
            elif 'Close' in v: out.close()
        return out


def head_place(o, G, P, X): return ((X - P) @ G + o.b.pivot['head'] - [0, o.marks['brow'][1], o.marks['chin'][2]]) / o.h


class Paint:
    """A finished drawing: call it with a canvas. look(face): only the face is drawn again."""
    def __init__(s, ops, face, first): s.ops, s.again, s.face = ops, face, first
    def look(s, face): s.face = s.again(face) if s.again else {}; return s.tidy()
    def tidy(s):
        """The names belong to what is painted now. A shape that is gone gives back its address, and the next one there would get its name too: an eye that was called hair."""
        S, alive = s.sheet, set()
        def seen(rows):
            for q in rows: alive.add(id(q)); q[0] == 'group' and seen(q[2])
        seen(s.shapes()); S.names = {i: n for i, n in S.names.items() if i in alive}; S.kept.clear(); return s
    def shapes(s):
        """Everything that is painted, in its order, with the face of now."""
        return [r for q in s.ops for r in (s.face.get(q[1], ()) if q[0] == 'bent' else (q,))]
    def __call__(s, c): [one(c, q) for q in s.shapes()]


def one(c, q):
    if q[0] == 'group': c.save(); c.clipPath(q[1], sk.ClipOp.kIntersect, True); c.saveLayer(q[1].getBounds().makeOutset(2, 2)); [one(c, r) for r in q[2]]; c.restore(); c.restore()
    elif q[0] == 'fill': c.drawPath(q[1], ink.fill(q[2]))
    elif q[0] == 'line': c.drawPath(q[1], ink.pen(q[2], *(q[3:])))
    elif q[0] == 'clip': c.save(); c.clipPath(q[1], sk.ClipOp.kIntersect, True); c.drawPath(q[2], ink.fill(q[3])); c.restore()
    elif q[0] == 'clipline': c.save(); c.clipPath(q[1], sk.ClipOp.kIntersect, True); c.drawPath(q[2], ink.pen(q[3], *q[4:])); c.restore()


class Sheet(ink.Sheet):
    """What lies outside the picture or at the lens itself gets no window: else a head right beside the lens asks for a window of gigabytes. It still throws its shadow."""
    much = 0.      # how far the drawing goes from the bare model (freehand.py)
    def look(s, edge=.12):
        m = 60 * s.u
        for p in s.p:
            p.whole = T = p.T; q = s.view(p.V)[T]; x, y, z = q[..., 0], q[..., 1], q[..., 2]; out = (z.min(1) < .12) | (x.max(1) < -m) | (x.min(1) > s.W + m) | (y.max(1) < -m) | (y.min(1) > s.H + m)
            if out.any(): keep = np.nonzero(~out)[0]; T = T.copy(); T[out] = T[keep[0], 0] if len(keep) else T[int(z.max(1).argmax()), 0]; p.T = T
        super().look(edge)
    def shade(s, edge):
        for p in s.p: p.T = p.whole
        super().shade(edge)
    def expose(s): getattr(s, 'much', 0) and freehand.expose(s.p, s.much)


def underjaw(S, o, skin):
    """The edge of a face is the lower jaw: from the chin to the angle of the jaw and up to the lobe of the ear. What lies below it, back to the throat, is in shade and belongs to the neck. The skin of the head goes on
    down to the throat, and its outline was drawn there: every face was a tenth too long below the mouth, and a head that looks up had one empty cheek down to the collar, as if it were blown up.
    Where the jaw lies is taken from the form of the head at rest, so it is the same place in every tilt."""
    p = next((q for q in S.p if q.name == 'head'), None); S.jaw = []
    if p is None or not p.mask.any(): return
    if getattr(o, 'under', None) is None:      # how far each corner of the head lies below the lower jaw: a line from the chin to the angle of the jaw, and from there up to the lobe of the ear
        V = B.fine(o.b, o.b.V, 1)[0]; c, a_ = o.m['chin'], (o.m['jaw.L'] + o.m['jaw.R']) / 2; e_ = (o.m['ear lobe.L'] + o.m['ear lobe.R']) / 2; lift = .004 * o.g
        o.under = (np.interp(V[:, 1], [c[1] - .02 * o.g, c[1], a_[1], max(e_[1], a_[1] + .01)], [c[2] + lift, c[2] + lift, a_[2] + lift, max(e_[2], a_[2] + lift)]) - V[:, 2]) / o.h
    t = p.tid; m = p.mask & (t >= 0); ys, xs = np.nonzero(m); A = p.q[p.T[t[ys, xs]]]; x, y = xs + .5, ys + .5; d = (A[:, 1, 1] - A[:, 2, 1]) * (A[:, 0, 0] - A[:, 2, 0]) + (A[:, 2, 0] - A[:, 1, 0]) * (A[:, 0, 1] - A[:, 2, 1]); d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    a = ((A[:, 1, 1] - A[:, 2, 1]) * (x - A[:, 2, 0]) + (A[:, 2, 0] - A[:, 1, 0]) * (y - A[:, 2, 1])) / d; b = ((A[:, 2, 1] - A[:, 0, 1]) * (x - A[:, 2, 0]) + (A[:, 0, 0] - A[:, 2, 0]) * (y - A[:, 2, 1])) / d; w = np.clip(np.stack([a, b, 1 - a - b], 1), 0, 1); F = np.full(m.shape, -1., 'f4'); F[ys, xs] = (o.under[p.T[t[ys, xs]]] * w).sum(1)
    H = tall(S); r = int(max(1, .012 * H)); area = cv2.GaussianBlur(((F > 0) & m).astype('f4'), (0, 0), max(1., .014 * H)) > .5; area &= m; area = cv2.morphologyEx(area.astype('u1'), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)); n_, lab, info, _ = cv2.connectedComponentsWithStats(area)
    if n_ < 2: return
    i = 1 + int(info[1:, 4].argmax())
    if info[i, 4] < .003 * H * H: return
    area = lab == i
    c = max(cv2.findContours(area.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(float) + .5; inner_ = cv2.erode(m.astype('u1'), np.ones((3, 3), 'u1'), iterations=max(2, int(.022 * H))) > 0; at = c.astype(int); ok = inner_[at[:, 1].clip(0, m.shape[0] - 1), at[:, 0].clip(0, m.shape[1] - 1)]
    if not ok.any() or ok.all(): return
    j = int(np.argmin(ok)); c, ok = np.roll(c, -j, 0), np.roll(ok, -j); a, z = max(runs(ok, 3), key=lambda k: k[1] - k[0], default=(0, 0))
    if z - a < .16 * H: return
    n = len(c); k = int(.026 * H) + 1; a, z = (a - k, z + k) if z - a + 2 * k < n else (a, z); c = np.concatenate([c, c, c]); a, z = a + n, z + n; edge = ink.soft(c[a:z], max(1.5, .035 * H), False); c = c[n:2 * n]; a, z = a - n, z - n; rest = np.concatenate([c[i % n][None] for i in range(z, a + n)]) if z - a < n else c[:0]; out = rest + unit(rest - c.mean(0)) * .06 * H      # the other sides of it lie on the outline of the head: a little beyond, so that no light is left there
    S.jaw = [edge + p.off, np.concatenate([edge, out]) + p.off, None]; q = next((q for q in S.p if q.name == 'neck'), None)
    if q is not None and q.mask.any(): r = max(1, int(.004 * H)); S.jaw[2] = ink.outline(cv2.dilate(np.pad(q.mask, r).astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)) > 0, err=.8, least=20, off=q.off - r)      # over the neck there is no edge at the throat; against the background there is


def leaves(S):
    """A collar as one draws it: two calm lines, the fold and the edge of the leaf, and between them the near half, before the neck and on the coat. Decided point by point the stand under the leaf shone through as
    splinters, and the neck cut a white collar in two. What one sees of the far half is its inside (a piece of its own); that lies behind the neck. Under a coat the shirt collar goes on down into the coat collar."""
    S.leaves = {p.name for p in S.p if p.how.get('leaf') and not p.name.endswith(' inside')}; at = {p.name: p for p in S.p}
    def smooth(X):
        for _ in range(3): X = np.concatenate([X[:1], .25 * X[:-2] + .5 * X[1:-1] + .25 * X[2:], X[-1:]])
        t = np.linspace(0, len(X) - 1, 6 * (len(X) - 1) + 1); i = np.minimum(t.astype(int), len(X) - 2); u = (t - i)[:, None]; Y = np.concatenate([2 * X[:1] - X[1:2], X, 2 * X[-1:] - X[-2:-1]]); a, b, c, d = (Y[i + k] for k in range(4)); return .5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3)
    def behind_cloth(Q, what=('coat', 'top', 'armc', 'sleeve')):      # places that lie clearly behind the coat, the shirt or an arm: the tip of a collar on the chest, seen from the back
        out = np.zeros(len(Q), bool)
        for q in S.p:
            if q.name.startswith(what) and 'collar' not in q.name and not q.name.endswith(' inside') and q.mask.any(): x, y = (Q[:, i].astype(int) - q.box[i] for i in (0, 1)); ok = (x >= 0) & (y >= 0) & (x < q.mask.shape[1]) & (y < q.mask.shape[0]); x, y = x * ok, y * ok; out |= ok & q.mask[y, x] & (q.far[y, x] < Q[:, 2] - .035)
        return out
    for n in S.leaves:
        p = at[n]; R = p.V.reshape(6, -1, 3); fold = R[3]; mid = fold.mean(0); flat = [S.view(r) for r in R]; under = n == 'collar' and 'coatcollar' in S.leaves; slant = np.cross(np.gradient(fold, axis=0), R[5] - fold); slant = slant * np.sign((slant * (fold - mid + [0, 0, .03])).sum(1).mean()); more = ((slant * (S.view.at - R[4])).sum(1) > 0) & ~behind_cloth(flat[3], ('neck', 'head', 'cap')) & ~behind_cloth(flat[5], ('neck', 'head', 'cap')); near = np.nonzero((((fold - mid) @ (S.view.at - mid) > 0) | more & (not under)) & ~(behind_cloth(flat[3]) if under else behind_cloth(flat[5]) | behind_cloth(flat[4])))[0]
        if not p.mask.any() or len(near) < 2: continue
        see = [q[:, :2] for q in flat]; edge = np.where((see[0][:, 1] > see[5][:, 1])[:, None], see[0], see[5]) if under else see[5]; new = np.zeros(p.mask.shape, 'u1')
        for run in np.split(near, np.nonzero(np.diff(near) > 1)[0] + 1):
            k = np.arange(max(0, run[0] - 1), min(len(fold), run[-1] + 2)); L = [np.round((smooth(x[k]) - p.off - .5) * 16).astype('i4') for x in (see[3], see[4], edge)]; [cv2.fillConvexPoly(new, np.stack([a[i], a[i + 1], b[i + 1], b[i]]), 1, cv2.LINE_8, 4) for a, b in zip(L, L[1:]) for i in range(len(a) - 1)]      # strip by strip: an area that overlaps itself would have a hole there
        new = new > 0; on = at.get('coat' if n == 'coatcollar' else 'top')
        if on is not None and on.mask.any():      # no slit of background between the edge of the leaf and the cloth it lies on
            under_ = np.zeros(new.shape, bool); x0, y0, x1, y1 = max(p.box[0], on.box[0]), max(p.box[1], on.box[1]), min(p.box[2], on.box[2]), min(p.box[3], on.box[3])
            if x1 > x0 and y1 > y0: under_[y0 - p.box[1]:y1 - p.box[1], x0 - p.box[0]:x1 - p.box[0]] = on.mask[y0 - on.box[1]:y1 - on.box[1], x0 - on.box[0]:x1 - on.box[0]]
            r = int(.032 * tall(S)) + 1; both = np.pad(new | under_, r); slit = (cv2.morphologyEx(both.astype('u1'), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)) > 0)[r:-r, r:-r] & ~new & ~under_; _, lab = cv2.connectedComponents(slit.astype('u1')); grown = [cv2.dilate(m.astype('u1'), np.ones((3, 3), 'u1')) > 0 for m in (new, under_)]; new |= slit & np.isin(lab, np.intersect1d(*(np.unique(lab[g & slit]) for g in grown)))
            _, lab, info, _ = cv2.connectedComponentsWithStats((~(new | under_)).astype('u1'), connectivity=4); more = np.zeros(on.mask.shape, bool)
            for i in range(1, len(info)):      # nor a window: where the neck bends forward, the neckline of the cloth sinks below the leaf
                x, y, w, h, a = info[i]
                if a > .20 * tall(S) ** 2 or x == 0 or y == 0 or x + w == new.shape[1] or y + h == new.shape[0]: continue
                m = lab[y:y + h, x:x + w] == i; top = m.argmax(0)[m.any(0)] + y; xs = np.nonzero(m.any(0))[0] + x
                if new[np.maximum(top - 1, 0), xs].mean() > .6: ys, xs = np.nonzero(m); Y, X = ys + y + p.box[1] - on.box[1], xs + x + p.box[0] - on.box[0]; ok = (Y >= 0) & (X >= 0) & (Y < more.shape[0]) & (X < more.shape[1]); more[Y[ok], X[ok]] = True
            spread(on, more)
        spread(p, new); p.mask &= new; back = at.get(n + ' inside')
        if back is not None:      # one sees it in the opening alone, and no crumbs of it
            hole = np.zeros(back.mask.shape, 'u1'); cv2.fillPoly(hole, [np.round((see[3] - back.off - .5) * 16).astype('i4')], 1, cv2.LINE_8, 4); m = back.mask & (hole > 0) & ~new; m = cv2.morphologyEx(m.astype('u1'), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(.022 * tall(S)) + 1,) * 2)); _, lab, info, _ = cv2.connectedComponentsWithStats(m); back.mask = (m > 0) & ~np.isin(lab, [i for i in range(1, len(info)) if info[i, 4] < .012 * tall(S) ** 2])
        if getattr(p, 'big', None) is not None and p.big.shape == new.shape: p.big = new.copy()


def draw(skin, st, view, W, H, unit_, face={}, pen=1.15, sun=drawn.SUN, held=None, only=None):
    """st: what Dressed.to gave. view, W, H: a sheet around the figure. unit_: points for one point of the place. held: the light on every corner, settled for the whole movement (steady.py); only 'light': gives what steady.py needs and draws nothing."""
    o = skin.o; b = o.b; own = getattr(o, 'necks', True) is not False; st = necks.close(o, st) if own else st; S = Sheet(view, W, H, sun, unit_); S.c = o.c; S.calm = getattr(o, 'calm', False); S.much = much = getattr(o, 'drawn', 0.); S.lamp = S.sun; S.sun = freehand.light(S.sun, view, much); heavy = lambda path: freehand.heavier(path, w * .42 * much, S.sun, view); V2, N2, T2, _ = B.fine(b, st['V'], 1); u = unit_; w = pen * u; P, G = st['P'], st['G']; G_of = {}; big = max(1., view.f / max(.35, float((P['spine01'] - view.at) @ view.R[2])) / (440 * u)) ** .8      # near to the lens shadows get larger pieces, not more of them
    add = S.add; S.add = lambda name, V, T, tone, **q: add(name, V, T, tone, **{**q, 'eps': q.get('eps', 4.) * big * (1 + .35 * much * (name not in ('head', 'beard'))), 'blur': q.get('blur', 2.2) * big, 'thin': q.get('thin', 3.) * big, **({'points': 1 - .66 * much} if much and name not in ('head', 'beard') else {})})
    for x in 'LR':
        S.add('arm' + x, V2, T2[skin.T['arm' + x]], S.c.skin, N=N2, eps=5., blur=4., least=140); S.add('leg' + x, V2, T2[skin.T['leg' + x]], S.c.skin, N=N2, eps=7., blur=6., least=250); S.below('leg' + x, 'sock' + x)
        if o.sock is not None: c = o.sock; q = c.V0[c.T].mean(1)[:, 0] * (1 if x == 'L' else -1) > 0; S.add('sock' + x, st['sock'], c.T[q], S.c.sock, eps=3.); S.below('sock' + x, 'shoe' + x)
        c = o.shoe[x]; S.add('shoe' + x, st['shoe' + x], c.T, S.c.shoe, eps=3.4, blur=3., open=True); S.below('leg' + x, 'shoe' + x); S.below('shoe' + x + ' inside', 'leg' + x, 'sock' + x)
    for g in o.garments:
        for name, m in g['pieces']:
            if not m.any(): continue
            tone = two(g['belt']) if name == 'belt' else g['tone']; S.add(name, st[g['name']], g['net'].T[m], tone, open=True, mates=g['name'] if g.get('seam') and name != 'belt' else None, eps=g['eps'] if name != 'belt' else 2., blur=g['blur'], shadowed=name != 'belt', leaf='on' in g, **({'thin': g['thin']} if 'thin' in g else {})); G_of[name] = g
    S.add('neck', V2, T2[skin.T['neck']], S.c.skin, N=N2, eps=6., blur=4.); S.add('head', V2, T2[skin.T['head']], S.c.skin, N=round_head(o, V2, st), eps=6., blur=6., least=150, shadowed=False, dim=-.66, sun=unit(np.array(sun, float)))
    if o.cap is not None: S.add('cap', st['cap'], o.cap.T, S.c.hair, eps=6., blur=5., open=True)
    names = [p.name for p in S.p]; wide = lambda a: [n for n in names if n == a or a == 'low' and n in ('lowL', 'lowR')]
    for x in 'LR': S.below('arm' + x, 'sleeve' + x); S.below('sock' + x, 'low' + x); S.below('shoe' + x, 'low' + x); S.below('sleeve' + x + ' inside', 'arm' + x); S.below('low' + x + ' inside', 'shoe' + x, 'sock' + x)
    for a, c in o.rules: [S.below(i, j) for i in (wide(a) or [a]) for j in (wide(c) or [c])]
    S.below('neck', 'head', 'cap'); S.below('head', 'cap'); S.below('cap inside', 'head', 'neck'); S.below('top inside', 'neck'); S.below('top', 'head')
    if only == 'light': return steady.lights(S, much)
    for p in S.p: p.held = (held or {}).get(p.name)
    S.look(); calm(S) and underjaw(S, o, skin); leaves(S); closed(S, G_of); tucked_in(S, skin.bare); calm(S) and cuffs(S, G_of, st, skin, o.g); calm(S) and tucked(S); px = view.f / max(.35, float((P['head'] - view.at) @ view.R[2])) * o.h; [behind(S, *q, size=.03 * px * (q[0] == 'collar') + .008 * px * q[0].startswith(('thing', 'strap', 'dial'))) for q in o.hide if not (q[0] in S.leaves and q[1] in ('neck', 'top'))]; quiet(S, 'head', 'neck', .035 * px); quiet(S, 'top', 'neck', .025 * px); quiet(S, 'collar', 'top', .030 * px); S.head = px; calm(S) and own and neckhole(S, G_of, st, o); rounded(S, 'collar', .016 * px); S.head = px; filled(S); calm(S) and crumbs(S, px); calm(S) and peeping(S); pile = S.order(); calm(S) and scraps(S); calm(S) and unseen(S, pile); settled(S, pile, px); S.part = 'body'; S.names, S.tint, S.kept = {}, {}, []; ops = []; contour = []; again = None; first = {}; bent = {}
    def named(l, a): l.append(a); S.names[id(a)] = S.part; S.kept.append(a)      # S.names: id of every painted shape -> the part it belongs to: body, armL, armR, hair, hat, beard, face, eye1 (own left), eye-1, iris1, iris-1, brow1, brow-1, mouth, glasses
    def do(kind, *a): named(ops, (kind,) + a)
    hairy = lambda p: p.name.startswith('cap')
    done = []; deep = lambda v: float((np.asarray(v, float) - view.at) @ view.R[2]); spine = [P[k] for k in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01') if k in P]
    by = {x: np.asarray(min(spine, key=lambda k: abs(float(k[2] - P['wrist.' + x][2]))), float) for x in 'LR'}; S.deep = {'head': deep(P['head']), **{x: deep(by[x]) for x in 'LR'}, **{k + '.' + x: deep(P[n + '.' + x]) for k, n in (('wrist', 'wrist'), ('elbow', 'lowerarm01')) for x in 'LR'}}
    along = unit(np.asarray(spine[-1], float) - spine[0]) if len(spine) > 1 else np.array([0, 0, 1.]); S.ours = set()      # the hands that are held on our side of the body, or of the head
    for x in 'LR':
        for name, m0, up, k in ((x, by[x], along, 'spine03'), (x + ' head', np.asarray(P['head'], float), None, 'head')):
            v = np.asarray(P['wrist.' + x], float) - m0; v = v if up is None else v - (v @ up) * up; near = deep(m0) - S.deep['wrist.' + x]; ahead = st['G'][k if k in st['G'] else 'spine01'] @ np.array([0, -1., 0]); seen = float(ahead @ unit(view.at - m0)); a = float(v @ ahead)
            if near > max(.03, .5 * float(np.linalg.norm(v))) or near > .02 and abs(seen) > .25 and a * np.sign(seen) > .03: S.ours.add(name)      # clearly nearer to us than the middle, or before the side of the body that we see (the chest, or the back). A hand on the back, seen from the side, is neither
    S.forearm = {x: (np.asarray(P['lowerarm01.' + x], float), np.asarray(P['wrist.' + x], float)) for x in 'LR'}; S.elbow = {x: S.view(S.forearm[x][0][None])[0, :2] for x in 'LR'}; S.again, S.rims = {}, set()      # deep: how far away the middle of the head, the wrists, the elbows and the spine at the height of each wrist are. again: name of a piece -> what of it was painted once more
    S.lower = {**{n: t for n, t in skin.lower.items() if len(t)}, **{n: g['net'].lower[m] for g in o.garments if getattr(g['net'], 't_of', None) for n, m in g['pieces'] if n.startswith(SLEEVES) and lower(g['net']) and m.any()}}      # the triangles below the elbow
    def once_more(p):
        for q, a, z in done:
            if got := in_front(S, q, p, skin):
                before = q.name.startswith(SLEEVES) and p.name.startswith(TRUNK) and q.name in S.lower
                do('group', got[0], [r for r in ops[a:z] if not before or id(r) not in S.rims]); calm(S) and got[1] and [do('line', c, w) for c in brim(S, q, p, got[0])]; q.name.startswith('arm') and p.name in getattr(S, 'cuff', {}) and p.name[-1] == q.name[-1] and [do('line', c, w) for c in S.cuff[p.name].last]; before and [do('line', c, w) for c in rim_before(S, q, p)]
    for p in pile:
        if not p.mask.any(): continue
        n = p.name; start = len(ops); S.part = 'face' if n == 'head' else 'hair' if n.startswith(('cap', 'bun', 'tail')) else 'hat' if n.startswith(('hat', 'visor')) else 'beard' if n == 'beard' else 'thing' + n[5] if n.startswith('thing') else 'arm' + n.replace(' inside', '')[-1] if n.startswith(('strap', 'dial')) else 'arm' + n.replace(' inside', '')[-1] if n.startswith(('arm', 'sleeve')) else 'body'; g = G_of.get(n.replace(' inside', '')); seamy = g and g.get('seam') and n in ('top', 'sleeveL', 'sleeveR', 'coat', 'armcL', 'armcR')
        by = int(7 * u) if seamy else 0; M_, D_ = sewn(S, p, by, pile[[q is p for q in pile].index(True) + 1:], int(5 * u), pile[:[q is p for q in pile].index(True)]) if seamy else (None, None)
        if seamy and n in getattr(S, 'cuff', {}): h_ = np.pad(S.cuff[n].hole, by); M_, D_ = M_ & ~h_, D_ & ~h_
        path = ink.outline(M_ if seamy else p.mask, err=.62 * u, least=(30 if n != 'cap inside' else 60) * u * u, off=p.off - by, holes=n != 'head' and not seamy)
        gaps = getattr(S, 'gaps', {}).get(p.how.get('mates'), []) if seamy else []
        if seamy and n in getattr(S, 'cuff', {}): gaps = [*gaps, S.cuff[n].oval]
        if seamy: p.paint = M_, by
        path = without(gaps, path)
        if calm(S) and n in ('armL', 'armR') and skin.hand[skin.T[n]].any(): path = handed(S, p, skin.digit[skin.T[n]], skin.hand[skin.T[n]], o.handlong * view.f / max(.2, float((P['wrist.' + n[-1]] - view.at) @ view.R[2])))['path']; M_, D_ = p.hand['mask'], p.hand['dark']
        if n in ('head', 'beard'): p.shade = shadow(p, u, p.how['eps'] * u, p.how.get('least', 60) * u * u); bent[n] = p, path, Bend(S, p, st, o); contour.append(('bent', n + ' edge')); ops.append(('bent', n)); n == 'beard' and ops.append(('bent', 'mouth')); n == 'head' and o.cap is None and [ear(S, st, o, do, w, u, view, q) for q in (1, -1)]; once_more(p); done.append((p, start, len(ops))); continue
        if n == 'top' and getattr(getattr(S, 'cuff', {}).get(n), 'side', None) is not None: do('fill', S.cuff[n].side, p.tone[1]); [do('clipline', k, l, w) for k, l in S.cuff[n].edge]
        seamy or named(contour, ('line', heavy(path), w * 1.7)); do('fill', path, p.tone[0])
        if n.startswith('shoe') and 'inside' not in n: shoe(S, p, o, st, do, path, w, u)
        elif p.dark is not None: p.shade = getattr(S, 'common', {}).get(n) or shadow(p, u, min(p.how['eps'] * u, p.hand['eps']) if getattr(p, 'hand', None) else p.how['eps'] * u, p.how.get('least', 60) * u * u, M_, D_, by); do('clip', path if not (seamy and hasattr(p, 'reach')) else without(gaps, ink.outline(M_ | (np.pad(p.reach, by) > 0) | ((cv2.dilate(M_.astype('u1'), np.ones((5, 5), 'u1')) & p.mates) > 0), err=.62 * u, least=30 * u * u, off=p.off - by, holes=False)), p.shade, p.tone[1]); S.tint[id(ops[-1])] = n      # (which garment this shade belongs to: freehand.quiet)
        if n == 'cap': cap(S, p, do, path, w, u, st, o)
        if n == 'top' and n in getattr(S, 'cuff', {}): [do('line', c, w) for c in S.cuff[n].lines]      # the straps of an apron lie over the collar
        if g and 'inside' not in n: on_cloth(S, p, g, st, do, path, w, u)
        if seamy:
            net = g['net']; X = st[g['name']]; side = {'L': 1, 'R': -1}.get(n[-1], 0) if n.startswith(('sleeve', 'armc')) else 0; rows = [r for r in net.lines['sleeve'] if side == 0 or net.V[r[len(r) // 2], 0] * side > 0]; Y = np.concatenate([ink.even(S.view(X[r])[:, :2], 2., True) for r in rows]); rim = open_rim(S, p, [q for q in pile if G_of.get(q.name) is g], Y, u, net); [do('line', c, w) for c in rim]; S.rims |= {id(r) for r in ops[len(ops) - len(rim):]}; [named(contour, ('line', heavy(c), w * 1.7)) for c in rim]
        else: do('line', path, w)
        inner(S, p, g, st, o, skin, do, path, w, u, Y if seamy else None)
        if n != 'top' and n in getattr(S, 'cuff', {}): [do('line', c, w) for c in S.cuff[n].lines]
        if n == 'cap' and o.style not in ('bob', 'long'): [ear(S, st, o, do, w, u, view, q) for q in (1, -1)]
        once_more(p)
        done.append((p, start, len(ops)))
    def again(f):
        f = looks(f); J = jaw(f); sm = max(0, f['corner']); out = {'mouth': []}; way = {n: bend(path, J, sm) for n, (p, path, bend) in bent.items()}
        for n, (p, path, bend) in bent.items():
            S.part = 'face' if n == 'head' else 'beard'; a = way[n]; l = out[n] = []; put = lambda *q: named(l, q); put('fill', a, p.tone[0]); p.dark is not None and put('clip', a, bend(p.shade, J, sm), p.tone[1])
            jaw_ = [bend(ink.polygon(S.jaw[1]), J, sm), bend(ink.brush(S.jaw[0], w, w, 1.), J, sm)] if n == 'head' and getattr(S, 'jaw', ()) else None
            if n == 'head': jaw_ and (put('clip', a, jaw_[0], p.tone[1]), put('clip', a, jaw_[1], ink.INK)); features(S, p, skin, st, f, put, a, w, u, view, lambda *q: named(out['mouth'], q), J, way.get('beard')); S.part = 'face'
            if jaw_:      # the outline of the face ends at the jaw; at the throat there is no edge
                rest = sk.Path(); box = path.getBounds(); rest.addRect(box.makeOutset(60 + box.width(), 60 + box.height())); none = sk.Op(jaw_[0], S.jaw[2], sk.PathOp.kIntersect_PathOp) if S.jaw[2] is not None else jaw_[0]; rest = sk.Op(rest, none, sk.PathOp.kDifference_PathOp); put('clipline', none, a, 2.6 * u, p.tone[1]); put('clipline', rest, a, w); out[n + ' edge'] = []; named(out[n + ' edge'], ('clipline', rest, heavy(a), w * 1.7))
            else: put('line', a, w); out[n + ' edge'] = []; named(out[n + ' edge'], ('line', heavy(a), w * 1.7))
        return out
    first = again(face) if bent else {}; paint = Paint(contour + ops, again if bent else None, first); paint.sheet = S; paint.tidy()
    if own: S.neck_before = necks.put(paint.ops, o, st, view, w, done, len(contour), S.c.skin)      # one column from the jaw into the collar
    return paint


def open_rim(S, p, mates, away, u, net=None, *old):
    """The outline of a sewn piece: its share of the outline of the whole garment, and inside the garment only edges far from the seam (an arm in front of the chest)."""
    if isinstance(net, float): u, net = u / 3.4, None      # called as in the first version: distance, error, least
    if not calm(S) or not hasattr(net, 't_of'): net = None      # a net that a film made itself does not know where along the arm a place lies
    whole = S.__dict__.setdefault('whole', {}); key = p.how.get('mates') or p.name
    if key not in whole:
        x0, y0 = min(q.box[0] for q in mates) - 6, min(q.box[1] for q in mates) - 6; x1, y1 = max(q.box[2] for q in mates) + 6, max(q.box[3] for q in mates) + 6; U = np.zeros((y1 - y0, x1 - x0), 'u1'); L = U.copy()
        for i, q in enumerate(mates): v = np.s_[q.box[1] - y0:q.box[1] - y0 + q.mask.shape[0], q.box[0] - x0:q.box[0] - x0 + q.mask.shape[1]]; U[v] |= q.mask.astype('u1'); L[v] = np.where(q.mask, i + 1, L[v])
        U = cv2.morphologyEx(U, cv2.MORPH_CLOSE, np.ones((5, 5), 'u1')); L = np.where(L > 0, L, cv2.dilate(L, np.ones((7, 7), 'u1'))); rows = []; off = mates[0].off - np.array(mates[0].box[:2]) + [x0, y0]
        cc_ = sorted(cv2.findContours(U, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[-1:]
        for c in cv2.findContours(U, cv2.RETR_CCOMP if net is not None else cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:      # (with the gaps between arm and body)
            if cv2.contourArea(c) < 30 * u * u: continue
            if cv2.contourArea(c, True) * cv2.contourArea(cc_[0], True) < 0 and cv2.contourArea(c) < 60 * u * u: continue
            q = ink.even(c[:, 0].astype(float) + .5, 1., True); lab = L[q[:, 1].astype(int).clip(0, L.shape[0] - 1), q[:, 0].astype(int).clip(0, L.shape[1] - 1)]; rows.append((ink.soft(q, 1., True) + off, lab))
        if net is not None:      # how far down the arm the sleeve is there: above the arm pit there is a seam, no edge
            A_ = np.zeros(U.shape, 'f4'); tv = net.t_of(net.V)
            for q in mates:
                if q.name.startswith(('sleeve', 'armc')) and q.mask.any(): v = np.s_[q.box[1] - y0:q.box[1] - y0 + q.mask.shape[0], q.box[0] - x0:q.box[0] - x0 + q.mask.shape[1]]; A_[v] = np.maximum(A_[v], np.where(q.mask, tv[q.T].mean(1)[q.tid.clip(0)], 0))
            r_ = int(max(4 * u, .10 * tall(S))) * 2 + 1; whole[key + ' arm'] = cv2.dilate(A_, np.ones((r_, r_), 'u1'))
        whole[key] = rows, cv2.dilate(1 - U, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))) > 0, (x0, y0), [q.name for q in mates]
    rows, edge, (x0, y0), names = whole[key]; out = []
    if p.name not in names: return [ink.outline(p.mask, err=.62 * u, least=30 * u * u, off=p.off, holes=False)]      # a look inside
    i = names.index(p.name) + 1
    def put(q, ok, long):
        if ok.all(): out.append(ink.path_of(ink.curves(q, True, .62 * u))); return
        if not ok.any(): return
        j = int(np.argmin(ok)); q, ok = np.roll(q, -j, 0), np.roll(ok, -j)
        for a, z in runs(ok, long): g = q[max(0, a - 1):z + 1]; t = [k for k in ink.corners(g, 5, 58) if 8 < k < len(g) - 8]; path = sk.Path(); [ink.path_of(ink.fit(ink.soft(g[x:y + 1], 2.2, False), .62 * u), False, path) for x, y in zip([0] + t, t + [len(g) - 1])]; out.append(path)
    for q, lab in rows: n = len(lab); ok = (lab == i) & ~by_cuff(S, p.name, q, 1.8 * u); ok = cv2.morphologyEx(np.r_[ok, ok, ok].astype('u1')[None], cv2.MORPH_CLOSE, np.ones((1, 9), 'u1'))[0][n:2 * n] > 0; put(q, ok, 6)
    for c in cv2.findContours(p.mask.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) < 30 * u * u: continue
        q = ink.even(c[:, 0].astype(float) + .5, 1., True); at = (q + np.array(p.box[:2]) - [x0, y0]).astype(int); inside = ~edge[at[:, 1].clip(0, edge.shape[0] - 1), at[:, 0].clip(0, edge.shape[1] - 1)]; same = np.zeros(len(q), bool); low = lambda t, n_: cv2.erode(np.where(t.mask, t.far, 99.).astype('f4'), np.ones((n_, n_), 'u1')); at0 = q.astype(int); own = low(p, 5)[at0[:, 1].clip(0, p.mask.shape[0] - 1), at0[:, 0].clip(0, p.mask.shape[1] - 1)]
        for t in mates:      # the same cloth goes on beside it at the same depth: a seam, no edge
            if t is not p: b = at0 + np.array(p.box[:2]) - np.array(t.box[:2]); H, W = t.mask.shape; inn = (b[:, 0] >= 0) & (b[:, 1] >= 0) & (b[:, 0] < W) & (b[:, 1] < H); f = low(t, 7)[b[:, 1].clip(0, H - 1), b[:, 0].clip(0, W - 1)]; same |= inn & (np.abs(f - own) < .024)
        if net is not None: t_ = whole[key + ' arm'][at[:, 1].clip(0, edge.shape[0] - 1), at[:, 0].clip(0, edge.shape[1] - 1)]; same &= t_ <= .42      # below the arm pit sleeve and body are not sewn together: always one line
        q = ink.soft(q, max(1., .008 * tall(S)), True) + p.off; far = ~same & (np.array([((away - x) ** 2).sum(1).min() for x in q]) > max(3.4 * u, .02 * tall(S)) ** 2); n = len(q); cut_ = by_cuff(S, p.name, q, 3.4 * u); ok = inside & far & ~cut_
        if net is not None: ok &= (t_ <= 0) | (t_ > .30)
        ok = cv2.morphologyEx(np.r_[ok, ok, ok].astype('u1')[None], cv2.MORPH_OPEN, np.ones((1, 7), 'u1'))[0][n:2 * n] > 0
        if p.name.startswith(('sleeve', 'armc')) and calm(S) and (a_ := next((t for t in S.p if t.name == 'arm' + p.name[-1] and t.mask.any()), None)) is not None:      # where the own hand comes out of the sleeve there is always an edge, also before the chest: without it the wrist melts into the cloth
            e_ = cv2.erode(np.pad(a_.mask.astype('u1'), 1), np.ones((int(2 * u) | 1,) * 2, 'u1'))[1:-1, 1:-1] > 0; b = at0 + np.array(p.box[:2]) - np.array(a_.box[:2]); inn = (b[:, 0] >= 0) & (b[:, 1] >= 0) & (b[:, 0] < e_.shape[1]) & (b[:, 1] < e_.shape[0]); end = inside & inn & ~cut_ & (p.name not in getattr(S, 'cuff', {})) & e_[b[:, 1].clip(0, e_.shape[0] - 1), b[:, 0].clip(0, e_.shape[1] - 1)]
            end = cv2.morphologyEx(np.r_[end, end, end].astype('u1')[None], cv2.MORPH_CLOSE, np.ones((1, int(5 * u) | 1), 'u1'))[0][n:2 * n] > 0; put(q, end & ~ok, max(4, int(4 * u)))
        put(q, ok, max(10, int((.14 if net is None else .27) * tall(S))))
    return out


def row_line(S, p, X, row, do, w, u, color=ink.INK, least=5):
    """A line of the garment (hem, cuff, seam) as far as one sees it; it never jumps over the hidden side."""
    Y = X[row]; ok, q = S.seen(Y, p, .012); n = len(row); shut = n > 12 and np.linalg.norm(Y[0] - Y[-1]) < 3 * np.median(np.linalg.norm(np.diff(Y, axis=0), axis=1)) + 1e-6
    if shut and not ok.all(): i = int(np.argmin(ok)); ok, q = np.roll(ok, -i), np.roll(q, -i, 0)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; r = runs(ok, 2); out = []
    for a, z in r:
        if out and d[a] - d[out[-1][1] - 1] < 5 * u: out[-1] = (out[-1][0], z)
        else: out.append((a, z))
    for a, z in out:
        if d[z - 1] - d[a] > least * u: do('line', ink.path_of(ink.curves(q[a:z], False, 1.1 * u, sig=3. * u), False), w, color)


def facing(S, c, X, pts):
    """How squarely places on a garment look at the camera: 1 straight at it, 0 from the side."""
    pin = c.pin([tuple(x) for x in pts]); Y = wear.pinned(X, pin); a, b, d = (X[pin[0][:, i]] for i in range(3)); n = np.cross(b - a, d - a); v = S.view.at - Y; return float(((n * v).sum(1) / (np.linalg.norm(n, axis=1) * np.linalg.norm(v, axis=1) + 1e-12)).mean())


def on_cloth(S, p, g, st, do, path, w, u):
    """What lies on the garment: placket, buttons, pockets, lapels."""
    net, X = g['net'], st[g['name']]; k = g.get('stripes')
    if k and p.name in k['f']:
        f = k['f'][p.name][p.T]; n = k['turns'][p.name]; f = f - n * np.round((f - f[:, :1]) / n) if n else f; ys, xs = np.nonzero(p.tid >= 0); T = p.tid[ys, xs]; A, B_, C = (p.q[p.T[T, i], :2] for i in range(3)); b1, c1, d1 = B_ - A, C - A, np.stack([xs + .5, ys + .5], 1) - A; den = b1[:, 0] * c1[:, 1] - b1[:, 1] * c1[:, 0]; den = np.where(np.abs(den) < 1e-9, 1e-9, den); v = np.clip((d1[:, 0] * c1[:, 1] - d1[:, 1] * c1[:, 0]) / den, 0, 1); z = np.clip((b1[:, 0] * d1[:, 1] - b1[:, 1] * d1[:, 0]) / den, 0, 1 - v); h = f[T, 0] * (1 - v - z) + f[T, 1] * v + f[T, 2] * z
        band = np.zeros(p.mask.shape, 'u1'); band[ys, xs] = (h % 1.) < k['part']; band &= p.mask.astype('u1'); r_ = 2 * int(3 * u) + 1; band |= cv2.dilate(band, np.ones((r_, r_), 'u1')) * (~p.mask | (p.tid < 0)).astype('u1'); a = ink.outline(band, err=.6 * u, least=14 * u * u, off=p.off); do('clip', path, a, k['tone'][0]); both = sk.Op(a, path, sk.PathOp.kIntersect_PathOp); both is not None and getattr(p, 'shade', None) is not None and do('clip', both, p.shade, k['tone'][1])
    for s in g['shapes']:
        if s['on'] != p.name: continue
        if s.get('narrow') and facing(S, net, X, s.get('pts', [s.get('at')])) < s['narrow']: continue      # seen so much from the side it would only be a bunch of strokes
        if s['kind'] == 'line': q, ok = on_net(S, p, net, X, s['pts']); [do('clip', path, ink.brush(ink.through(q[i:j], 30), w * s['w'], w * s['w'] * s.get('thin', 1.), 1.5), s.get('colour', ink.INK)) for i, j in runs(ok, 2)]
        elif s['kind'] == 'dot':
            c = s['at']; r = s['r']; q, ok = on_net(S, p, net, X, np.array([c, c + [r, 0, 0], c + [0, 0, r]]))
            if ok.all(): a, e1, e2 = q[0], q[1] - q[0], q[2] - q[0]; t = np.linspace(0, 2 * np.pi, 13)[:-1]; s.get('fill') and do('clip', path, ink.spline(a + np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2, True), s['fill']); do('clipline', path, ink.spline(a + np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2, True), w * .7)
        elif s['kind'] == 'shape':
            q, ok = on_net(S, p, net, X, s['pts'])
            if ok.sum() < (max(3, .55 * len(ok)) if 'least' not in s else max(1, s['least'] * len(ok))) or 'least' in s and not ok[:2].any(): continue
            if s.get('side') and (np.array([0, -1., 0]) @ st['G']['spine01'].T) @ unit(S.view.at - st['P']['spine01']) < s['side']: continue      # seen from the side it would be a bunch of strokes
            a = ink.polygon(q) if not s.get('soft') else ink.spline(q, True)
            if s.get('fill'):
                if s.get('cast'): k = s['cast'] * .010 * S.view.f / max(.1, float(np.median(p.far[p.mask]))); a2 = sk.Path(a); a2.offset(-.35 * k * np.sign(S.sun @ S.view.R[0] or 1), k); do('clip', path, a2, s['fill'][1])
                do('clip', path, a, s['fill'][0]); both = sk.Op(a, path, sk.PathOp.kIntersect_PathOp); both is not None and getattr(p, 'shade', None) is not None and do('clip', both, p.shade, s['fill'][1])
            if s.get('line', 1): do('clipline', path, a, w * s.get('w', .9))


def crook(S, p, net, m, u):
    """A bent arm lies before itself: the edge of the forearm on its own upper arm, from the cuff to the crook of the elbow, where it fades. Wool touches wool there, so no step in depth tells it; the place along
    the arm does: the wrist lies beside the upper arm. Without this line, on a jumper of one colour, a hand came out of a round hole in the chest."""
    lower(net); t = np.where(p.mask, net.along[m][p.tid.clip(0)], np.nan).astype('f4'); k3 = np.ones((3, 3), 'u1'); hi, lo = cv2.dilate(np.where(p.mask, t, -9).astype('f4'), k3), cv2.erode(np.where(p.mask, t, 9).astype('f4'), k3)
    jump = cv2.dilate(((hi - lo > .42) & (hi < 5) & (lo > -5) & p.mask).astype('u1'), k3) > 0; fore = (p.mask & (np.nan_to_num(t) > 1.02)).astype('u1'); out = []
    if not (jump & (fore > 0)).any(): return out
    for c in cv2.findContours(fore, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]:
        if cv2.contourArea(c) < 60 * u * u: continue
        q = ink.even(c[:, 0].astype(float) + .5, 1., True); at = q.astype(int); x, y = at[:, 0].clip(0, fore.shape[1] - 1), at[:, 1].clip(0, fore.shape[0] - 1); ok = jump[y, x] & ~by_cuff(S, p.name, q + p.off, 1.2 * u); ok = cv2.morphologyEx(np.r_[ok, ok, ok].astype('u1')[None], cv2.MORPH_CLOSE, np.ones((1, 2 * int(3 * u) + 1), 'u1'))[0][len(q):2 * len(q)] > 0
        if not ok.any(): continue
        j = int(np.argmin(ok)); q, ok, h = np.roll(q, -j, 0), np.roll(ok, -j), np.roll(cv2.dilate(np.where(p.mask, t, -9).astype('f4'), np.ones((5, 5), 'u1'))[y, x], -j)
        for a, z in runs(ok, int(.09 * tall(S))):
            g = ink.soft(q[a:z], max(1.5, .02 * tall(S)), False); out.append((g if h[a:a + 9].mean() > h[z - 9:z].mean() else g[::-1]) + p.off)      # from the cuff to the elbow
    return out


def inner(S, p, g, st, o, skin, do, path, w, u, away=None):
    n = p.name
    if 'inside' in n: return
    if g:
        net, X = g['net'], st[g['name']]
        for k in g['lines'].get(n, ()):
            if k in ('neck', 'cuff') and n in getattr(S, 'cuff', {}): continue      # it lies beside the curve of the opening already
            for r in net.lines.get(k, ()): row_line(S, p, X, r, do, w * .85, u)
        folds(S, p, net, X, g['folds'].get(n, ()), do, path, w, u) if not getattr(net, 'drapes', None) else creased(S, p, net, X, do, path, w, u)
        if n.startswith(('sleeve', 'low', 'armc')):
            over = crook(S, p, net, dict(g['pieces'])[n], u) if n.startswith(SLEEVES) and calm(S) and getattr(net, 't_of', None) else []; [do('clip', path, ink.brush(q, w * .95, w * .4, 1.6), ink.INK) for q in over]; over = np.concatenate(over) if over else None
            for c in S.creases(p, .035 * o.g, None, 12) if not n.startswith('armc') else ():
                if len(c) and over is not None and np.median([((over - x) ** 2).sum(1).min() for b in c for x in (b[0], b[3])]) < (8 * u) ** 2: continue      # that edge is drawn
                if len(c) and (away is None or np.median([((away - x) ** 2).sum(1).min() for b in c for x in (b[0], b[3])]) > (7 * u) ** 2): do('clipline', path, ink.path_of(c, False), w * .9)      # not the edge of the open end, where the cloth goes on in the next piece
    elif n.startswith('arm'):
        if getattr(p, 'hand', None): [do('clip', path, ink.brush(l, w * a, w * b, 1.4), ink.INK) for l, a, b in p.hand['lines']]; hand = skin.hand[skin.T[n]]; [len(c) and do('clipline', path, ink.path_of(c, False), w * .85) for c in S.creases(p, .022, None, max(9, 1.8 * p.hand['fw'] / u), ~hand)]; return
        dg = skin.digit[skin.T[n]]; hand = skin.hand[skin.T[n]]
        for c in S.creases(p, .005, dg, 5, hand) + S.creases(p, .022, None, 9, ~hand): len(c) and do('clipline', path, ink.path_of(c, False), w * .85)
    elif n.startswith('leg'):
        for c in S.creases(p, .035 * o.g, None, 12): len(c) and do('clipline', path, ink.path_of(c, False), w * .9)


def to_edge(S, p):
    """How far it is from each point of a piece to an edge that one sees (the seam to a sleeve is none)."""
    if getattr(p, 'to_edge', None) is not None: return p.to_edge
    g_ = int(.07 * tall(S)) + 2; U = np.pad(p.mask, g_).astype('u1')
    for t in S.p:
        if t is p or not p.how.get('mates') or t.how.get('mates') != p.how.get('mates') or not t.mask.any(): continue
        x0, y0, x1, y1 = max(t.box[0], p.box[0] - g_), max(t.box[1], p.box[1] - g_), min(t.box[2], p.box[0] - g_ + U.shape[1]), min(t.box[3], p.box[1] - g_ + U.shape[0])
        if x1 > x0 and y1 > y0: U[y0 - p.box[1] + g_:y1 - p.box[1] + g_, x0 - p.box[0] + g_:x1 - p.box[0] + g_] |= t.mask[y0 - t.box[1]:y1 - t.box[1], x0 - t.box[0]:x1 - t.box[0]]
    p.to_edge = cv2.distanceTransform(U, cv2.DIST_L2, 5)[g_:-g_, g_:-g_]; return p.to_edge


def folds(S, p, c, X, table, do, path, w, u):
    """table: (points, ends that press it together or None, strength). A fourth value 'mark' says: this is a drawn line (muscle, seam, print) and no fold, it is always drawn where one sees it."""
    near = None
    for pts, ends, base, *mark in table:
        k = base
        if ends is not None:
            key = 'e%s' % np.round(ends, 4).tobytes(); pin = c.pinned.get(key)
            if pin is None: pin = c.pinned[key] = c.pin(ends)
            now, rest = (np.linalg.norm(np.diff(wear.pinned(Y, pin), axis=0)) for Y in (X, c.V)); k += np.clip((1 - now / rest) * 3.2, -.6, 1.1)
        if k < .2: continue
        y, ok = on_net(S, p, c, X, pts); seen, _ = S.seen(wear.pinned(X, c.pinned[np.round(np.asarray(pts, float), 5).tobytes()]), p, .03); ok = ok & seen
        ok = np.interp(np.linspace(0, len(ok) - 1, 9), np.arange(len(ok)), ok) > .5; y = ink.through(y, 9); ij = runs(ok, 3)
        if not ij: continue
        i, j = max(ij, key=lambda q: q[1] - q[0]); y = y[i:j]
        if calm(S) and not mark and (ends is None or p.name in ('top', 'coat')):      # a fold begins where something pulls: at the arm, the belt, a seam. Else it is a scratch and is left out
            if near is None: near = to_edge(S, p)
            a = (y[0] - p.off).astype(int); d_ = near[a[1].clip(0, near.shape[0] - 1), a[0].clip(0, near.shape[1] - 1)]
            if d_ > .055 * tall(S): continue
            y = np.vstack([y[0] - unit(y[1] - y[0]) * d_ * 1.2, y])
        q = ink.through(y); n = max(4, int(len(q) * min(1., .45 + .55 * k))); do('clip', path, ink.brush(q[:n], w * .95, w * .4, 1.5), ink.INK)


def creased(S, p, net, X, do, path, w, u):
    """The line of a fold: from the place where the cloth pulls, along the crease, running thin before the fold ends."""
    for d, k in zip(net.drapes, net.strengths(X)):
        q, long = d['line']; k = min(1., k)
        if k < .25 or not long or not d['of'](p.name): continue
        key = id(d); pin = net.pinned.get(key) or net.pinned.setdefault(key, net.pin(q[::3])); Y = wear.pinned(X, pin); seen, y = S.seen(Y, p, .03); nn = np.cross(X[pin[0][:, 1]] - X[pin[0][:, 0]], X[pin[0][:, 2]] - X[pin[0][:, 0]]); ok = seen & ((nn * (S.view.at - Y)).sum(1) > 0); n = max(3, int(round(len(y) * long * (.55 + .45 * k)))); ij = runs(ok[:n], 3)
        if not ij or np.linalg.norm(np.diff(y[ij[0][0]:ij[0][1]], axis=0), axis=1).sum() < 11 * u: continue
        i, j = ij[0]; y = y[i:j]; a, c = (y[0] - p.off).astype(int); near = to_edge(S, p); edge = near[c.clip(0, near.shape[0] - 1), a.clip(0, near.shape[1] - 1)]; a, c = y[0].astype(int); r = int(7 * u); round_ = S.top[max(0, c - r):c + r + 1:2, max(0, a - r):a + r + 1:2]; own = [k for k, q in enumerate(S.p) if q is p or p.how.get('mates') and q.how.get('mates') == p.how['mates']]
        if edge < .055 * tall(S): y = np.vstack([y[0] - unit(y[min(2, len(y) - 1)] - y[0]) * edge * 1.2, y])      # it begins at the outline
        elif not (~np.isin(round_, own)).any(): continue      # or behind an arm. A line that starts nowhere is a scratch
        do('clip', path, ink.brush(ink.through(y), w * 1.25, w * .30, 1.3), ink.INK)


def shoe(S, p, o, st, do, path, w, u):
    x = p.name[-1]; c = o.shoe[x]; X = st[p.name]; b, k, g = o.b, o.k, o.g; dark = ink.angular(p.dark, 3.4 * u, 40 * u * u, p.off); do('clip', path, dark, p.tone[1]); L = b.leg['L']; A = b.J['foot.' + x]; way = unit(np.array([.075 * (1 if x == 'L' else -1), -1, 0])); side = np.array([-way[1], way[0], 0]); at = lambda t, s_, z: A * [1, 1, 0] + way * t * L['toe'] + side * s_ * k + np.array([0, 0, z * k])
    if o.shoekind in ('shoe', 'trainer'):
        for t in (.26, .38, .50) if o.shoekind == 'trainer' else (.30, .40, .50):
            z = .068 - .050 * (t - .2); hw = .026 if o.shoekind == 'trainer' else .016; y, ok = on_net(S, p, c, X, [at(t + .02, -hw, z - .012), at(t, -hw / 2, z), at(t, hw / 2, z), at(t + .02, hw, z - .012)])
            for i, j in runs(ok, 2): do('clip', path, ink.brush(ink.through(y[i:j]), w * 1.1, w * .9), S.c.lace)
    for name, m in (('sole', ~c.side['sole']),) + ((('cap', c.side['cap'] & c.side['sole']),) if o.shoekind == 'trainer' else ()):
        q = p.mask & m[p.tid.clip(0)]
        if q.sum() < 10 * u * u: continue
        a = ink.outline(q, err=.7 * u, least=8 * u * u, off=p.off); do('fill', a, S.c.sole[0]); do('clip', a, dark, S.c.sole[1]); do('line', a, w * .8)


def cap(S, p, do, a, w, u, st, o):
    """A few strands and a little light on the hair."""
    c, X, h, z0, mid = o.cap, st['cap'], o.h, o.m['chin'][2], o.mid; P = float(o.look['hair']['parting']); s = 1 if P >= 0 else -1; style = o.style
    def at(az, e, r=.62): az, e = np.radians(az), np.radians(e); return mid + r * h * np.array([np.sin(az) * np.cos(e), -np.cos(az) * np.cos(e), np.sin(e)])
    def row(pts, k=.85, color=ink.INK): y, ok = on_net(S, p, c, X, pts); do_line(do, 'clip', a, y, ok, w * k, u, color)
    if style == 'short':
        for r in (((34, 42), (30, 62), (60, 82), (150, 74)), ((8, 40), (-8, 56), (-32, 68), (-80, 70)), ((-14, 38), (-30, 48), (-52, 54), (-84, 50)), ((60, 20), (72, 34), (92, 44), (116, 42)), ((-62, 16), (-74, 30), (-92, 38), (-114, 36)), ((128, 6), (140, 22), (160, 34), (178, 38)), ((-128, 4), (-142, 18), (-162, 26), (-176, 28))): row([at(q * s, e) for q, e in r])
        for q, e in ((14, 52), (22, 51), (30, 50), (-40, 60), (-48, 58), (-56, 56)): row([at(q * s, e), at((q - 5) * s, e + 5), at((q - 12) * s, e + 10)], .75, S.c.tick)
    elif style in ('bun', 'tail'):
        back = 26 if style == 'bun' else 10
        for q, e0 in ((8, 34), (26, 32), (48, 22), (70, 8), (104, 24), (136, -14)):
            for z in (1, -1): row([at(q * z, e0), at((q * .72 + 48) * z, e0 * .5 + 34), at((q * .35 + 112) * z, e0 * .2 + back + 14), at(168 * z, back)], .75)
        for q in (18, 25, 32): row([at(q * s, 58), at((q + 14) * s, 62), at((q + 34) * s, 62)], .75, S.c.tick)
    elif style in ('bob', 'long'):
        H = o.hem; f = lambda q, t: mid + np.array([np.sin(np.radians(q)) * .62 * h, -np.cos(np.radians(q)) * .62 * h, (H - mid[2]) * t]); row([at(27 * s, 38), at(27 * s, 56), at(50 * s, 84), at(150 * s, 78)], .9)
        for q in (72, 92, 116, 142, 168):
            for z in (1, -1): row([f((q + 3 * z) * z, .30 + .12 * ((q // 7) % 3)), f(q * z, .62), f((q - 2) * z, .97)], .8)
        for q, e in ((52, 30), (78, 42), (108, 36), (150, 40)):
            for z in (1, -1): row([at(q * z, e + 26), at((q + 6) * z, e + 6), at((q + 8) * z, e - 18)], .75)
        for q in (8, 1, -6): row([at((q - 12) * s, 48), at((q - 18) * s, 40), at((q - 24) * s, 30)], .75, S.c.tick)
    elif style == 'curls':
        for i, d in enumerate(o.curls):
            if d[2] > -.2 and i % 2 == 0: e1 = unit(np.cross(d, [0, 0, 1.])); e2 = np.cross(e1, d); t0 = i * 2.4; row([mid + .62 * h * unit(d + .20 * (np.cos(t) * e1 + np.sin(t) * e2)) for t in np.linspace(t0, t0 + 1.9, 5)], .75)
    elif style == 'rim':
        for q in (86, 104, 124, 146, 168):
            for z in (1, -1): row([at(q * z, 6), at((q + 4) * z, -8), at((q + 6) * z, -20)], .75)


def glasses(S, p, o, st, f, do, w, u, view, ez):
    """Two frames in front of the eyes, a bridge and the bows to the ears, seen as far as the head does not hide them."""
    l = o.look['glasses']; l = l if isinstance(l, dict) else {}; h = o.h; m = o.m; G, P = st['G']['head'], st['P']['head']; c0 = m['chin'][2]; y0 = m['brow'][1] / h - .035; round_ = (l.get('shape') or l.get('style') or 'round') == 'round'; rx, rz = (.098, .086) if round_ else (.110, .080 if o.calm else .066); cx = .148; col_ = l.get('colour', '2b2b2b'); t = np.linspace(0, 2 * np.pi, 41); k = 1. if round_ else .38; sup = lambda v: np.sign(v) * np.abs(v) ** k; put = lambda X: view(P + (np.asarray(X) * h + [0, 0, c0] - o.b.pivot['head']) @ G.T); deep = lambda x: y0 + .55 * np.maximum(np.abs(x) - .05, 0) ** 1.6; ws = 1.1 if l.get('thin', round_) else 2.1
    def seen(X, k_, slack=.004):
        q = put(X); x, y = (q[:, 0] - p.box[0]).astype(int), (q[:, 1] - p.box[1]).astype(int); H, W = p.far.shape; inn = (x >= 0) & (y >= 0) & (x < W) & (y < H); ok = ~inn | (q[:, 2] < p.far[y.clip(0, H - 1), x.clip(0, W - 1)] + slack); [do('line', ink.path_of(ink.fit(ink.even(q[i:j, :2], 1.5), .5 * u), False), w * k_, col_) for i, j in runs(ok, 2)]
    for s in (1, -1):
        x = s * cx + rx * sup(np.cos(t)); z = ez - .004 + rz * sup(np.sin(t)); seen(np.stack([x, deep(x), z], 1), ws)
        q = put(np.array([[s * cx + a, float(deep(np.array(s * cx + a))), ez + b_] for a, b_ in ((.020, .052), (.056, .016))]))[:, :2]; do('line', ink.path_of([np.array([q[0], q[0] * .67 + q[1] * .33, q[0] * .33 + q[1] * .67, q[1]])], False), w * .9, 'f8f4e8')
        n_ = np.linspace(0, 1, 16); a, b_ = np.array([s * (cx + rx), float(deep(np.array(cx + rx))), ez + .016]), np.array([s * (m['ear.L'][0] / h - .035), m['ear.L'][1] / h - .10, ez + .030]); X = a + (b_ - a) * n_[:, None]; X[:, 0] += s * .030 * np.sin(np.pi * n_); seen(X, ws * .9, .012)
    x = np.linspace(-cx + rx, cx - rx, 9); seen(np.stack([x, 0 * x + y0, ez + .012 + .016 * np.cos(x / (cx - rx) * np.pi / 2)], 1), ws)


def ear(S, st, o, do, w, u, view, q):
    """The ear on the side q, drawn on a leaf that stands off the head a little."""
    G, P = st['G']['head'], st['P']['head']; h = o.h; z0 = o.m['chin'][2]; e = o.m['ear.L']; y0 = e[1] / h - .035; dz = (e[2] - z0) / h - .465; x0 = e[0] / h - .055; at = lambda y, z: P + G @ (np.array([q * (x0 + .40 * max(y + .13, 0)) * h, (y0 + y) * h, z0 + (z + dz) * h]) - o.b.pivot['head']); put = lambda pts: view(np.array([at(*p) for p in pts]))[:, :2]; n = G @ unit(np.array([q * .93, -.36, 0])); d = unit(view.at - at(0, .45))
    if n @ d < .10: return
    a = ink.spline(put([(-.082, .440), (-.092, .520), (-.066, .592), (.000, .616), (.056, .580), (.066, .505), (.036, .405), (-.006, .325), (-.050, .285), (-.084, .305)]), True); do('fill', a, S.c.skin[0]); do('clip', a, ink.polygon(put([(-.045, .555), (.010, .545), (.026, .470), (-.018, .360), (-.050, .340), (-.054, .43)])), S.c.skin[1]); do('clipline', a, ink.spline(put([(-.056, .470), (-.048, .545), (-.005, .572), (.030, .525)])), .85 * w); do('clipline', a, ink.spline(put([(-.036, .490), (.004, .470), (-.020, .420), (-.026, .375)])), .8 * w); do('line', a, w)


BENT = .085, .75      # the inner end of a brow lies so much further forward than the outer one (heights of the head): seen from above it slides down, and a kind face that is bent over something looks angry. Who draws lifts it again; second number: how much of that is done at the inner end


def features(S, p, skin, st, f, do, path, w, u, view, do_mouth, J=0., bearded=None):
    """The face of a grown-up, designed once from the front in heights of the head: (to the own left, up from the chin). It lies on the skin and turns with it."""
    o = skin.o; X = skin.face(st['V']); G, P = st['G']['head'], st['P']['head']; N = B.normals(X, skin.hT); eye = (view.at - P) @ G; az = float(np.degrees(np.arctan2(eye[0], -eye[1]))); far = -1 if az > 0 else 1; near = -far; a = abs(az); m_ = o.m; h = o.h; c0 = m_['chin'][2]; Z_ = lambda n: (m_[n][2] - c0) / h; fem = o.sex == 'f'; young = o.age < 16; own = o.look['face']; lines = own.get('lines', float(np.clip((o.age - 38) / 30, 0, 1))); lit = 1 if (G.T @ S.lamp)[0] > 0 else -1; dark = S.c.skin[1]
    bt, bh, ba = BROWS[own.get('brows', 'thin' if fem or young else 'normal')]; ew, eh = EYES[own.get('eyes', 'large' if fem or young else 'normal')]; lw, lf = LIPS[own.get('lips', 'normal')]; nn = NOSE[own.get('nose', 'normal')]; cheek = own.get('cheek', 'normal'); lf = lf + (.8 if fem else 0); ez = (Z_('eye inner.L') + Z_('eye outer.L')) / 2 - .002; bz = Z_('brow') + .010 + bh + (.012 if fem else 0); nz = Z_('nose base') - nn.get('down', 0); mz = Z_('mouth') - .006
    smile = max(0, f['corner']); open_px = .054 * eh * h * view.f / max(.35, float((P - view.at) @ view.R[2])) / u if calm(S) else 99.; more = float(np.clip((open_px - 4.5) / 5.5, 0, 1))      # small faces: a lash line, white and a small iris; very small ones only the lash line and a short stroke; never a filled oval
    def put(pts):
        pts = np.array([(*q[:2], q[2] if len(q) > 2 else np.nan) for q in pts], float); i, k = skin.on_face(pts[:, :2]); Y = (X[i] * k[..., None]).sum(1); n = unit((N[i] * k[..., None]).sum(1)); q_ = (Y - P) @ G; q_[:, 1] = (q_[:, 1] - .10 * h) * .8; q_[:, 2] = 0; n = unit(n + .8 * unit(q_) @ G.T); d = unit(view.at - Y); Y = Y + jawed(head_place(o, G, P, Y), J, smile, pts[:, 2]) * h @ G.T; return view(Y)[:, :2], (n * d).sum(1) > .06
    def stroke(pts, w0, w1=None, color=ink.INK, power=1.6, n=24, do=do):
        q, ok = put(pts)
        for i, j in runs(ok, 2): do('clip', path, ink.brush(ink.through(q[i:j], n), w0, w0 * .4 if w1 is None else w1, power), color)
    def swell(pts, w0, end=.35, do=do):
        q, ok = put(pts)
        for i, j in runs(ok, 3): c = ink.through(q[i:j], 24); t = np.linspace(0, 1, 24); d = np.gradient(c, axis=0); m = np.stack([-d[:, 1], d[:, 0]], 1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; k = (w0 * (end + (1 - end) * np.sin(np.pi * t) ** .7) / 2)[:, None]; do('clip', path, ink.polygon(np.vstack([c + m * k, (c - m * k)[::-1]])), ink.INK)
    def shape(pts, color, line=0., soft=True, least=3, do=do):
        q, ok = put(pts)
        if ok.sum() < least: return None
        a_ = ink.spline(q, True) if soft else ink.polygon(q); do('clip', path, a_, color)
        if line: do('clipline', path, a_, line)
        return a_
    big = max(1., np.linalg.norm(np.diff(put([(-.1, ez), (.1, ez)])[0], axis=0)) / (24 * u)) ** .35; thick = w * min(1.5, big)      # in a close shot the lid may be a stronger line
    bent = BENT[0] * float(np.clip(eye[2] / np.linalg.norm(eye), -.5, .8)) * float(np.cos(np.radians(az))) ** 2      # a head that is bent, or seen from above
    br, up, wd, lid, sq, low_ = f['brow'], f['brow_up'], f['wide'], f['lid'], f['squeeze'], f['low']; gx, gz = f['gaze']; k, op = f['corner'], f['open']; smile = max(0, k)
    # planes of shade: under the cheekbone, on the side away from the light
    if cheek != 'full' and not young:
        for q in (1, -1):
            deep = (.5 if fem else .75) if cheek == 'normal' else 1.15
            if q == -lit and not fem or cheek == 'hollow' or lines > .55: shape([(q * x, z) for x, z in ((.345, ez - .085), (.300, ez - .120), (.300 - .115 * deep, ez - .155 + .03 * smile), (.275 - .045 * deep, ez - .205), (.272 - .02 * deep, mz + .040), (.285, mz - .03), (.345, mz + .02))], dark, soft=False)
    for q in (1, -1):
        m = lambda pts: [(x * q, z + bent * (BENT[1] - float(np.clip((x - .056) / .2, 0, 1))) * float(np.clip((z - ez) / max(bz - ez, .01), .6, 1))) for x, z in pts]; inn = max(bz - .004 - .042 * br, ez + .030) if br > 1 else bz - .004 - .042 * br + .046 * up + .044 * f['brow_in'] - .016 * sq; mid = bz + .026 + ba - .012 * br * (br > 0) + .046 * up - .026 * sq; out = bz - .008 + .012 * br + .030 * up - .018 * sq - .020 * f['brow_in']; xi = .056 - .014 * max(br, 0) + (.010 if fem else 0); T = .019 * bt
        x1, x2 = .143 - .070 * ew, .143 + .074 * ew; xm = (x1 + x2) / 2; hu = .034 * eh * (1 + .42 * wd) * (1 - .92 * min(lid, 1)); hl = .020 * eh * (1 + .45 * wd) * (1 - .85 * low_) * (1 - .4 * sq); drop = -.010 * min(lid, 1); S.part = 'eye%d' % q
        more > .3 and shape(m([(x1 - .004, ez + hu * .45), (x1 + .018, ez + hu + .016), (xm - .004, ez + hu + .032), (x2 - .020, ez + hu + .026), (x2 + .014, ez + hu * .5 + .008), (x2 - .02, ez + hu * .5), (xm, ez + hu * .9), (x1 + .02, ez + hu * .5)]) if fem else m([(xi + .002, inn - T * .6), (.135, mid - T), (.232, out + .012), (x2 + .006, ez + hu * .55 + .014), (xm, ez + hu + .012), (x1 + .010, ez + hu * .5 + .006), (.052, ez + .010)]), dark, soft=fem)      # the hollow under the brow
        gx_, gz_ = np.meshgrid(np.linspace(x1 - .01, x2 + .02, 6), np.linspace(ez - .035, ez + .045, 4)); gx_, gz_ = gx_.ravel(), gz_.ravel(); basis = lambda x, z: np.stack([np.ones_like(x), x, z, x * x], 1); fit_ = np.linalg.lstsq(basis(gx_, gz_), put(np.stack([gx_ * q, gz_], 1))[0], rcond=None)[0]; even_ = lambda pts: (lambda a_: basis(a_[:, 0] * q, a_[:, 1]) @ fit_)(np.asarray(pts, float))
        if lid > .8:
            z = ez - .014 + .012 * low_; bow = -.016 + .034 * low_; swell(m([(x1, z + .004), (x1 + .04, z + bow * .8), (xm + .008, z + bow), (x2 - .03, z + bow * .55), (x2 + .010, z + .008)]), (2.9 if fem else 2.5) * thick); stroke(m([(x1 + .014, z + .034), (xm, z + .044), (x2 - .008, z + .032)]), .8 * w)
            if sq > .3: [stroke(m([(x2 + .018, z + .02 * i), (x2 + .052, z + .034 * i + .006)]), .7 * w) for i in (1, -.6)]
        else:
            tp = lambda t: ez + drop + t * hu; lo = lambda t: ez - t * hl; U = [(x1, ez - .010), (x1 + .024, tp(.62)), (xm - .012, tp(1.02)), (xm + .030, tp(.96)), (x2 - .016, tp(.52)), (x2, ez + .004)]; D = [(x2 - .022, lo(.62)), (xm + .012, lo(1.)), (x1 + .034, lo(.84))]; ok = put(m(U + D))[1]; e = even_(m(U + D))
            if ok.sum() >= 4 and open_px < 2.6:
                swell(m(U), 1.5 * w, .40); S.part = 'iris%d' % q; cx = xm * q + .030 * gx; c_ = even_([(cx, tp(.95)), (cx, lo(.35))]); do('clip', path, ink.brush(ink.through(c_, 8), 1.7 * w, 1.1 * w, 1.), mixed(S.c.iris, '1c1413', .6)); S.part = 'eye%d' % q
            elif ok.sum() >= 4:
                white = ink.spline(e, True); do('clip', path, white, 'f4efe6'); both = sk.Op(white, path, sk.PathOp.kIntersect_PathOp) or white; more > .3 and do('clip', both, ink.polygon(even_(m([(x1 - .02, ez + .08), (x2 + .02, ez + .08), (x2 + .02, tp(.50) - .004), (xm, tp(.80) - .006), (x1 - .02, tp(.30))]))), 'c8bdc3')      # shade of the lid on the ball
                S.part = 'iris%d' % q; ri = (.0290 + .0065 * more) * (.5 + .5 * eh) * (1 - .14 * wd); cx, cz = xm * q + .036 * gx, ez + .004 + .016 * gz; ring = lambda r, a=0, b=0: [(cx + a + r * np.cos(t), cz + b + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 15)[:-1]]
                do('clip', both, ink.spline(even_(ring(ri)), True), S.c.iris if more > .3 else mixed(S.c.iris, '1c1413', .6)); more > .3 and (do('clip', both, ink.spline(even_(ring(ri * .50 * (1 - .25 * wd))), True), '1c1413'), do('clipline', both, ink.spline(even_(ring(ri)), True), .8 * more * w), do('clip', both, ink.spline(even_(ring(.0090, .012 * lit, .013)), True), 'fbf8f0')); S.part = 'eye%d' % q
                swell(m(U), (1.35 + ((3.0 if fem else 2.6) - 1.35) * more) * thick, .30)
                if fem and not young and more > .15: q2, ok2 = put(m([(x2 - .030, tp(.74)), (x2 + .026, ez + .016 + .012 * wd), (x2 + .002, ez - .004)])); ok2.sum() > 1 and do('clip', path, ink.polygon(q2), ink.INK)
                if more > .3: stroke(m([(x2 - .010, lo(.30)), (x2 - .030, lo(.80) - .002), (xm + .006, lo(1.) - .002), (x1 + .045, lo(.92))]), .9 * w, .4 * w); stroke(m([(x1 + .008, tp(.70) + .012), (xm - .006, tp(1.02) + .017), (x2 - .010, tp(.62) + .017)]), .8 * w)
        if lines > .25 or f['bags']: stroke(m([(x1 + .016, ez - .050), (xm, ez - .068), (x2 - .03, ez - .058)]), .8 * w)
        if lines > .4 or smile > .6: [stroke(m([(x2 + .020, ez + d0), (x2 + .050, ez + d1)]), .65 * w) for d0, d1 in ((.010, .024), (-.010, -.018))]
        S.part = 'brow%d' % q; shape(m([(xi, inn - T), (.140, mid - T * .85), (.200, (mid + out) / 2 - T * .75), (.262 if not fem else .250, out - .010), (.215, (mid + out) / 2 + T * .8), (.150, mid + T * .75), (xi + .006, inn + T)]), S.c.brow, soft=fem and own.get('brows', 'thin') in ('thin', 'normal', 'arched')); S.part = 'face'
        if lines > .35 or smile > .45 or f['mouth'] == 'teeth' or J > .07: z0 = nz + .030; d = .020 * smile; stroke(m([(.088 + d, z0), (.120 + d, z0 - .042), (.140 + d, mz + .012)]), (.7 + .3 * lines) * w)
    if br > .35 or f['brow_in'] > .5 and lines > .3: [stroke([(.022 * q, bz - .010), (.030 * q, bz + .034)], .9 * w) for q in (1, -1)]
    if up > .5 or f['brow_in'] > .6 or lines > .5: [stroke([(-.125 + .012 * i, z), (-.05, z + .010), (.05, z + .010), (.125 - .012 * i, z)], .7 * w, .5 * w) for i, z in enumerate((bz + .100, bz + .140))]
    # nose: one hard plane, the wing, the nostril
    r_ = (.062 if fem or young else .074) * nn.get('wing', 1); t0 = Z_('nose tip') - nn.get('down', 0); side = near if a > 14 else -lit
    if a > 14:
        if side == -lit: shape([(.030 * side, ez + .030), (.046 * side, ez - .06), (r_ * 1.02 * side, nz + .050), (r_ * 1.08 * side, nz + .016), (.018 * side, nz + .030), (.012 * side, nz + .10)], dark, soft=False)
        shape([(.004 * side, t0 - .018), (r_ * .95 * side, nz + .026), (r_ * .88 * side, nz - .002), (.0, nz - .008), (-.018 * side, nz + .012)], dark, soft=False)
        if a < 64: stroke([(-.020 * side, ez + .026), (-.018 * side, ez - .040), (-.010 * side, nz + .12), (-.012 * side, t0 + .010), (-.020 * side, t0 - .020), (-.012 * side, nz + .010), (.010 * side, nz - .006), (.026 * side, nz - .004)], .7 * w, 1.0 * w, power=.7)
        else: stroke([(-.004 * side, nz + .004), (.016 * side, nz - .006), (.034 * side, nz - .002)], .8 * w, .8 * w)
    else: shape([(.034 * side, ez + .034), (.020 * side, nz + .12), (.022 * side, t0 - .004), (.012 * side, nz + .020), (-r_ * .55 * side, nz + .010), (-r_ * .30 * side, nz - .008), (r_ * .70 * side, nz - .006), (r_ * 1.02 * side, nz + .018), (r_ * .90 * side, nz + .056), (.050 * side, ez - .04)], dark, soft=False); fem or stroke([(.022 * side, ez + .010), (.018 * side, nz + .13), (.021 * side, t0 + .012)], .8 * w, .5 * w); stroke([(-.026, nz - .001), (0, nz - .010), (.026, nz - .001)], .95 * w, .7 * w)
    for q in () if open_px < 4.2 else ((side,) if a > 14 else (1, -1)): stroke([(r_ * .86 * q, nz + .056), (r_ * 1.10 * q, nz + .034), (r_ * 1.08 * q, nz + .008), (r_ * .80 * q, nz - .002)], .95 * w, .8 * w); swell([(.020 * q, nz + .000), (.038 * q, nz + .009), (.054 * q, nz + .002)], (1.2 + 1.0 * more) * w)
    # beard on the skin, glasses, then the mouth (over a full beard)
    beard = o.look['beard']; bs = (beard or {}).get('style', 'full') if beard else None; bc = two(beard.get('colour') or o.look['hair']['colour']) if beard else None
    if bs == 'stubble': S.part = 'beard'; shape([(-.285, ez - .03), (-.25, mz + .07), (-.15, mz + .045), (-.07, nz - .016), (.07, nz - .016), (.15, mz + .045), (.25, mz + .07), (.285, ez - .03), (.27, .06), (.12, -.01), (-.12, -.01), (-.27, .06)], mixed(S.c.skin[0], bc[0], .20), soft=False)
    if o.look['glasses']: S.part = 'glasses'; glasses(S, p, o, st, f, do, w, u, view, ez)
    md = do_mouth if bs == 'full' else do; S.part = 'mouth'
    if bs == 'full' and bearded is not None: path = sk.Op(path, bearded, sk.PathOp.kUnion_PathOp) or path
    kind = f['mouth']; j_, wid, up_, dn_, band, lowb, tong = MOUTHS.get(kind, (0, 1., 0, 0, 0, 0, 0)); mw = (.106 if fem else .122 if not young else .098) * lw * (1 + (.16 * smile + .10 * f['mouth_wide']) * (.4 if wid < .8 else 1)) * wid; cz = mz + .034 * k - (.006 if k <= 0 else 0); red = mixed(S.c.skin[0], 'a2393f', .34 if fem else .16); K = dict(do=md)
    if bs in ('full', 'moustache'): S.part = 'beard'; hw = mw + .022; a_ = shape([(-hw, cz - .020), (-.078, mz + .030), (-.020, nz - .018), (0, nz - .026), (.020, nz - .018), (.078, mz + .030), (hw, cz - .020), (.058, mz + .008 + .010 * op), (0, mz + .016), (-.058, mz + .008 + .010 * op)], bc[0], **K); a_ is not None and md('clipline', path, a_, .85 * w); S.part = 'mouth'
    if f['mouth'] == 'shut':
        if lf > .3 and bs != 'full': shape([(-mw * .90, cz + .001), (-.030, mz + .020 + .006 * lf), (0, mz + .015 + .004 * lf), (.030, mz + .020 + .006 * lf), (mw * .90, cz + .001), (0, mz - .002)], mixed(red, dark, .35), **K); shape([(-mw * .80, cz - .002), (0, mz - .003), (mw * .80, cz - .002), (.040, mz - .024 - .010 * lf), (-.040, mz - .024 - .010 * lf)], red, **K)
        q = [(-mw, cz), (-mw * .55, mz + .003 + .010 * k * (k < 0) - .004 * smile), (-.018, mz + .005 - .012 * smile), (0, mz - .001 - .012 * smile), (.018, mz + .005 - .012 * smile), (mw * .55, mz + .003 + .010 * k * (k < 0) - .004 * smile), (mw, cz)]; tiny = open_px < 4.2; stroke(q, (.85 if tiny else 1.25) * thick, (.75 if tiny else 1.1) * thick, **K); tiny or [stroke([(x * mw * 1.0, cz + .014 * (k > .1) + .004), (x * (mw + .010), cz - .004), (x * (mw + .006), cz - .018 * (k <= .1))], .85 * w, .6 * w, **K) for x in (1, -1) if not fem or abs(k) > .12]
        bs != 'full' and not tiny and shape([(-.056, mz - .034 - .008 * lf), (.056, mz - .034 - .008 * lf), (.030, mz - .056 - .008 * lf), (-.026, mz - .056 - .008 * lf)], dark, soft=False, **K); lines > .3 and bs != 'full' and stroke([(-.042, .062), (0, .070), (.042, .062)], .8 * w, .6 * w)
    else:
        # the upper lip stays, the lower lip goes down with the chin (third number: how much of the way), the corners a part of it
        ring = wid < .8; flat = .012 * smile * (not ring); uz = mz + up_ + .012 * f['lip_up']; lz = mz - .006 - dn_; cz = cz if not ring else mz; hold = .42 if not ring else .5; sad = max(0, -k); tall = uz - lz + J
        U = [(-mw, cz, hold), (-mw * .52, uz - flat, 0), (0, uz - .004 - flat, 0), (mw * .52, uz - flat, 0), (mw, cz, hold)]; D = [(mw * (.80 if ring else .68), lz + .004 + (cz - lz) * .25, .88), (mw * .34, lz, 1), (0, lz - .001, 1), (-mw * .34, lz, 1), (-mw * (.80 if ring else .68), lz + .004 + (cz - lz) * .25, .88)]
        if (lf > .3 or ring) and bs != 'full': shape([(x * (1.03 if not ring else 1.16), z + .013, q) for x, z, q in U] + [(x * (1.05 if not ring else 1.16), z - .016, q) for x, z, q in D], red, line=.7 * w if ring else 0, **K)
        a_ = shape(U + D, S.c.mouth, **K)
        if a_ is not None:
            both = sk.Op(a_, path, sk.PathOp.kIntersect_PathOp) or a_; teeth = 'f3ecdc'
            if kind == 'teeth': md('clip', both, a_, teeth); stroke([(-mw * .92, (cz + mz) / 2 - .002, .5), (0, mz + .002, .5), (mw * .92, (cz + mz) / 2 - .002, .5)], .8 * w, .8 * w, **K); [stroke([(x * mw, uz - .006, 0), (x * mw * 1.02, lz + .008, 1)], .45 * w, .45 * w, 'a79c94', **K) for x in (-.45, -.15, .15, .45)]
            else:
                if tong == 1 and tall > .040:
                    t_ = (.34 if kind == 'open' else .30 if kind != 'round' else .40) * tall + lowb * .6; broad = wid if kind == 'open' else max(wid, .72)
                    md('clip', both, ink.spline(put([(-.066 * broad, lz - .012, 1), (-.046 * broad, lz + .6 * t_, 1), (-.004, lz + t_, 1), (.046 * broad, lz + .6 * t_, 1), (.066 * broad, lz - .012, 1), (0, lz - .03, 1)])[0], True), S.c.tongue)
                    if kind in ('shout', 'yell') and open_px > 9: stroke([(-.002, lz + .82 * t_, 1), (.001, lz + lowb + .012, 1)], .5 * w, .35 * w, mixed(S.c.tongue, S.c.mouth, .45), **K)
                band = band + (.018 * smile + .014 * f['lip_up'] - .010 * sad if kind in ('open', 'tongue') else 0); band = min(band, .62 * tall) if kind != 'bite' else tall
                if band > .003: md('clip', both, ink.polygon(put([(-mw * 1.1, uz + .03, 0), (mw * 1.1, uz + .03, 0), (mw * .97, cz - band * .30, .3), (mw * .50, uz - flat - band, 0), (0, uz - flat - band - .003, 0), (-mw * .50, uz - flat - band, 0), (-mw * .97, cz - band * .30, .3)])[0]) if kind != 'bite' else a_, teeth)
                lowb = lowb + (.012 if kind == 'open' and (sad > .3 or f['lip_up'] > .5) and tall > .05 else 0)
                if lowb: md('clip', both, ink.polygon(put([(-mw * .70, lz - .02, 1), (-mw * .50, lz + lowb * .8, 1), (0, lz + lowb, 1), (mw * .50, lz + lowb * .8, 1), (mw * .70, lz - .02, 1)])[0]), 'dfd6c8')
                if tong == 2: md('clip', both, ink.spline(put([(-.050, lz - .01, 1), (-.036, (uz + lz) / 2 - .004, .5), (-.016, uz - band + .003, 0), (.016, uz - band + .003, 0), (.036, (uz + lz) / 2 - .004, .5), (.050, lz - .01, 1)])[0], True), S.c.tongue)
            md('clipline', path, a_, 1.1 * thick)
            if kind == 'bite': shape([(-mw * .72, lz + .010, .8), (0, lz + .013, 1), (mw * .72, lz + .010, .8), (mw * .50, lz - .018, 1), (-mw * .50, lz - .018, 1)], red if fem else mixed(S.c.skin[0], red, .6), line=.8 * w, **K)
            bs != 'full' and shape([(-.050 * max(wid, .6), lz - .022 - .010 * lf, 1), (.050 * max(wid, .6), lz - .022 - .010 * lf, 1), (.026, lz - .040 - .008 * lf, 1), (-.022, lz - .040 - .008 * lf, 1)], dark, soft=False, **K)
