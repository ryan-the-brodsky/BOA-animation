"""Drawn, not traced: what the pencil does to the model.

The body of the stage has true lengths and true joints. Drawn just as it is, it looks like a model with a line round it: arms like tubes, clothes like a skin, slivers of shade along the edge. Here stands what somebody who draws adds to it, for every person in every pose:

    limbs, hands     cross-sections with a shape: the muscle below the elbow, a thin wrist, a corner at elbow and knee; hands and feet a tenth larger
    Fine, Drape      cloth as a finer net with a few folds in it. A fold is a form, not a line: it breaks the outline, throws a wedge of shade and carries a short line. It is tied to the cloth, so it goes with it and never blinks
    sag              a sleeve lies on the arm above and hangs down below it
    HANG, light      how loosely a garment falls; where the light stands so that about a third of a person lies in shade

One number says how much of it: "drawn" in the person file, 0 (the model as it is) to 1 (the usual). Bones, joints, poses and what a hand holds do not change."""
import copy
import numpy as np
import body as B
import wear
from body import unit

ease = lambda u: (lambda c: c * c * (3 - 2 * c))(np.clip(u, 0, 1))
G = lambda u, s: np.exp(-(u / s) ** 2)

# ---------------------------------------------------------------- the body
# How far along the limb (0 shoulder, 1 elbow, 2 wrist; 0 hip, 1 knee, 2 ankle): how thick it is drawn against the model
ARM = ((-.2, 1.), (.28, 1.), (.48, 1.04), (.74, .95), (.91, .89), (1., .94), (1.10, 1.06), (1.23, 1.15), (1.42, 1.07), (1.62, .95), (1.80, .87), (1.95, .83), (2.03, .86), (2.14, 1.))
LEG = ((-.2, 1.), (.35, 1.), (.60, 1.02), (.80, .95), (.93, .91), (1., .96), (1.10, 1.02), (1.28, 1.12), (1.50, 1.02), (1.70, .90), (1.90, .84), (1.98, .88), (2.08, 1.))
HAND, FOOT = .10, .07


def limbs(b, V, W, names, limb, much):
    """-> how far each corner of the skin at rest goes. W: bones of each corner, limb: wardrobe.limb."""
    D = np.zeros_like(V); g = b.H / 1.8; share = lambda *n: W[:, [i for i, k in enumerate(names) if k.startswith(tuple(q[:-1] for q in n if q.endswith('*'))) or k in n]].sum(1)
    for x, q in (('L', 1), ('R', -1)):
        a, e = b.arm[x], '.' + x; t, p, o = limb(b, V, x); on = share(*[n + e for n in ('upperarm01', 'upperarm02', 'lowerarm01', 'lowerarm02', 'wrist')]) * (t < 2.2); k = np.interp(t, *zip(*ARM)) - 1
        inn = unit(np.asarray(a['f']) - (np.asarray(a['f']) @ a['d']) * np.asarray(a['d'])); thumb = unit(a['a'] - (a['a'] @ a['f']) * a['f']); round_ = .5 + .5 * o @ unit(inn * .8 + thumb)      # the muscle lies on the inside and on the side of the thumb, the side of the elbow bone runs straight
        D += o * (p * on * np.where(k > 0, k * (.30 + 1.35 * round_), k))[:, None]; back = np.clip(-(o @ inn), 0, 1) ** 2; D -= inn * (.0105 * g * G(t - 1., .050) * back * on)[:, None]      # the corner of the elbow
        l = b.leg[x]; t, p, o = limb(b, V, x, False); on = share(*[n + e for n in ('upperleg01', 'upperleg02', 'lowerleg01', 'lowerleg02')]) * (t < 2.15); k = np.interp(t, *zip(*LEG)) - 1; behind = .5 + .5 * o[:, 1]
        D += o * (p * on * np.where(k > 0, k * (.25 + 1.5 * behind), k))[:, None]; D[:, 1] -= .0065 * g * G(t - .985, .055) * np.clip(-o[:, 1], 0, 1) ** 2 * on      # the knee cap
        f = share('foot' + e, 'toes' + e); c = b.J['toes' + e] * [1, 1, 0]; D += (V - c) * (FOOT * f)[:, None]      # larger from the ball of the foot, so it stands where it stood
    return D * much


def hands(b, W, names):
    """-> for each side: the corner in the palm, the corners of the hand, how much of the growth each takes."""
    out = []
    for x in 'LR':
        w = W[:, [i for i, k in enumerate(names) if k.endswith('.' + x) and k.startswith(('wrist', 'metacarpal', 'finger'))]].sum(1); a = b.arm[x]; t = (b.V - b.J['wrist.' + x]) @ a['f'] / (.085 * b.H / 1.8); w = w * ease(t + .35); i = np.nonzero(w > 1e-3)[0]; out.append((b.marks['palm.' + x], i, w[i]))
    return out


def grown(V, hands, much):
    """The posed skin with larger hands: they grow from the palm, so what they hold stays in them."""
    for c, i, w in hands: V[i] += (V[i] - V[c]) * (HAND * much * w)[:, None]
    return V


# ---------------------------------------------------------------- the cloth
def grow(X, levels):
    for e in levels: X = np.concatenate([X, .5 * (X[e[:, 0]] + X[e[:, 1]])])
    return X


class Fine:
    """A net for drawing: every triangle of the garment in four. The coarse one swings, this one carries the folds."""
    def __init__(s, net, rounds=1):
        s.__dict__.update(net.__dict__); s.coarse = net; s.levels = []; T, n = net.T, len(net.V)
        for _ in range(rounds):
            e = wear.edges_of(T); key = e[:, 0] * n + e[:, 1]; at = lambda a, b: n + np.searchsorted(key, np.minimum(a, b) * n + np.maximum(a, b)); a, b, c = T.T; x, y, z = at(a, b), at(b, c), at(c, a); T = np.concatenate([np.stack(q, 1) for q in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))]); n += len(e); s.levels.append(e)
        s.many = 4 ** rounds; s.T = T; s.V0, s.V, s.loose = (grow(q, s.levels) for q in (net.V0, net.V, net.loose)); s.side = {k: s.each(v) for k, v in net.side.items()}; s.open = s.each(net.open); s.e = wear.edges_of(T); s.n = np.maximum(np.bincount(s.e.ravel(), minlength=n), 1); s.rest = np.linalg.norm(s.V[s.e[:, 0]] - s.V[s.e[:, 1]], axis=1)
        s.lines = {k: wear.chains(T, v) for k, v in s.side.items()}; s.lines['rim'] = wear.rim_loops(T, n); s.rim = wear.rims(T, n); s.pinned = {}; s.N = B.normals(s.V, T); s.drapes = []; s.slack = None
    def each(s, mask): return np.tile(mask, s.many)
    def skin(s, G_, P): return grow(s.coarse.skin(G_, P), s.levels)
    def pin(s, pts):
        """Points on the net. Looked up in the coarse one, then in which of the four parts of that triangle (one round only)."""
        if len(s.levels) != 1: return wear.pins(s.V, s.T, pts)
        i, w = wear.pins(s.coarse.V, s.coarse.T, pts); n, e = len(s.coarse.V), s.levels[0]; key = e[:, 0] * n + e[:, 1]; at = lambda a, b: n + np.searchsorted(key, np.minimum(a, b) * n + np.maximum(a, b)); m = np.stack([at(i[:, 0], i[:, 1]), at(i[:, 1], i[:, 2]), at(i[:, 2], i[:, 0])], 1); ii, ww = m.copy(), np.stack([w[:, 0] + w[:, 1] - w[:, 2], w[:, 1] + w[:, 2] - w[:, 0], w[:, 2] + w[:, 0] - w[:, 1]], 1)
        for k in range(3): q = w[:, k] >= .5; ii[q] = np.stack([i[:, k], m[:, k], m[:, (k + 2) % 3]], 1)[q]; ww[q] = np.stack([2 * w[:, k] - 1, 2 * w[:, (k + 1) % 3], 2 * w[:, (k + 2) % 3]], 1)[q]
        return ii, ww
    def face(s, *a, **k): return s.coarse.face(*a, **k)

    def drape(s, on, pts, wide, deep, base, ends=None, gain=3.2, line=.6, most=1., of=lambda name: True, side=0):
        """One fold. pts: from the place where the cloth pulls to where the fold runs out. on: corners of the net it may move. ends: two places; the nearer they come to each other, the deeper it gets (gain); base: how much of it is there anyway. side: for a fold that runs upright, on which side of its line the cloth stands (1 or -1)."""
        P = np.asarray(pts, float); u = np.linspace(0, 1, len(P)); m = 25; q = np.stack([np.interp(np.linspace(0, 1, m), u, P[:, i]) for i in range(3)], 1)
        for _ in range(3): q[1:-1] = q[1:-1] * .5 + .25 * (q[:-2] + q[2:])
        way = unit(np.gradient(q, axis=0)); ix = np.nonzero(on & (((s.V[:, None] - q[None, ::4]) ** 2).sum(2).min(1) < (2.6 * wide) ** 2))[0]
        if not len(ix): return
        X = s.V[ix]; d2 = ((X[:, None] - q[None]) ** 2).sum(2); j = d2.argmin(1); near = ((q[:, None] - s.V[None, ix]) ** 2).sum(2).argmin(1); N = s.N[ix][near]; up = unit(np.cross(N, way)); up = up * (side or np.sign(up[:, 2].mean() + 1e-9)); D = X - q[j]; x = (D * up[j]).sum(1); along = np.abs((D * way[j]).sum(1)); h = np.abs((D * N[j]).sum(1)); t = j / (m - 1); w = wide * (1 - .50 * t); x = x / w
        f = np.where(x >= 0, (.30 + .70 * (x / .55) * np.exp(1 - x / .55)) * np.exp(-(x / 1.7) ** 4), -.18 * np.exp(-(x / .40) ** 2)); f = f * (1 - t) ** .65 * np.exp(-(along / (.45 * wide)) ** 2) * (h < 1.6 * wide); k = np.abs(f) > .004; s.drapes.append(dict(ix=ix[k], f=deep * f[k], base=base, ends=None if ends is None else wear.pins(s.V, s.T, np.asarray(ends, float)) + (float(np.linalg.norm(np.subtract(*np.asarray(ends, float)))),), gain=gain, most=most, line=(q, line), of=of))

    def strengths(s, X):
        out = []
        for d in s.drapes:
            k = d['base']
            if d['ends'] is not None: i, w, rest = d['ends']; a, c = wear.pinned(X, (i, w)); k += d['gain'] * np.clip(1 - np.linalg.norm(a - c) / rest, -.3, .6)
            out.append(float(np.clip(k, 0, d['most'])))
        return out

    def drawn(s, X, much, G_=None, P=None):
        """The swinging net -> the net one draws: finer, sleeves hang, folds stand."""
        Y = grow(X, s.levels); free = (~s.rim)[:, None]; Y = Y + .5 * free * (wear.lap(Y, s.e, s.n) - Y)
        if s.slack is not None and G_ is not None: Y = Y + sag(s, G_) * much
        if s.drapes:
            h = np.zeros(len(Y))
            for d, k in zip(s.drapes, s.strengths(Y)):
                if k > .01: h[d['ix']] += k * d['f']
            Y = Y + B.normals(Y, s.T) * (h * much)[:, None]
        return Y


def sag(net, G_):
    """Cloth wider than the arm lies on it above and hangs below. slack: [(side, corners, how far along the arm, metres of air)]."""
    out = np.zeros_like(net.V); b = net.b
    for x, i, t, air in net.slack:
        a = b.arm[x]; d, f = G_['upperarm02.' + x] @ a['d'], G_['lowerarm01.' + x] @ a['f']; low = ease((t - .92) / .16)[:, None]; w = unit(d * (1 - low) + f * low); down = np.array([0, 0, -1.]); out[i] = (down - (w @ down)[:, None] * w) * air[:, None]
    return out


# ---------------------------------------------------------------- the light
def light(sun, view, much):
    """The same light, farther to the side: from beside the lens nearly everything is lit and the shade is a sliver along the edge."""
    c = view.R @ sun; return unit(np.array([c[0] * (1 + .25 * much), c[1], c[2] * (1 - .45 * much)]) @ view.R)


SHADE = (.27, .55)      # so much of a person lies in shade: the drawn figures that were measured had 29 to 35 percent, one who turns away from the light has more
def shifted(v):
    """How far the threshold has to go so that a usual part of these places lies in shade. v: how much light falls on them, piece by piece."""
    v = np.concatenate([np.asarray(x) for x in v]) if len(v) else np.zeros(0)
    if len(v) < 50: return 0.
    a, z = np.quantile(v, SHADE); return float(np.clip(-a if a > 0 else -z if z < 0 else 0., -.42, .30))


def expose(pieces, much):
    """How dark it must be before a place is painted dark: so that about a third lies in shade, wherever the person looks. The threshold slides with the pose, it never jumps. A garment also has its own share, or a shirt towards the light would have none."""
    shift = lambda ps: shifted([p.lit[p.mask][::11] for p in ps if p.mask.any()])
    ps = [p for p in pieces if p.held is None and not p.how.get('flat') and p.how.get('shadowed', True) and not p.name.startswith(('cap', 'shoe', 'sock', 'neck', 'thing'))]; whole = shift(ps); sets = {}
    for p in ps: p.name.startswith(('arm', 'leg')) and not p.name.startswith('armc') or sets.setdefault(p.how.get('mates') or p.name[:3], []).append(p)
    own = {id(p): shift(q) for q in sets.values() for p in q}
    for p in ps:
        if p.name not in ('head', 'beard'): p.lit = (p.lit + much * (.45 * whole + .55 * own.get(id(p), whole))) * p.mask      # (a face keeps its quiet light: on a cheek more shade is a hole)


# ---------------------------------------------------------------- the line
def heavier(path, k, sun, view):
    """The outer line, moved a little away from the light: thin where the light comes from, heavier below and on the shadow side."""
    if not k: return path
    import skia as sk
    a = sk.Path(path); c = view.R @ sun; a.offset(float(-np.sign(c[0]) * k), float(k)); return a


# ---------------------------------------------------------------- drawing after drawing
def quiet(drawings, longest=3, least=5.):
    """No piece of shade blinks. Every drawing is lit for itself, so a patch of light or shade can come for one, two or three drawings and go again. Where the drawings before and after such a moment agree, it is painted as they are. drawings: those of ONE person in a take, one after the other, changed in place; least: half the width of a patch that counts, a head has 110. Returns how many patches went."""
    import cv2
    import skia as sk
    import dressed
    import ink

    def raster(path, box):
        w, h = box[2] - box[0], box[3] - box[1]; s = sk.Surface(w, h); c = s.getCanvas(); c.clear(0xff000000); c.translate(-box[0], -box[1]); c.drawPath(path, sk.Paint(Color=0xffffffff, AntiAlias=True)); return s.toarray()[:, :, 0] > 127
    rows = []                                                  # for each drawing: name of a garment -> where it is, what of it is dark, seen from its own middle
    for d in drawings:
        row = {}
        for name, i in d.get('shade', ()):
            clip, shape = (dressed.path(d['paths'][k]) for k in d['ops'][i][2:4]); b = clip.getBounds()
            if name in row or b.width() < 4 or b.height() < 4: continue
            box = [int(b.left()) - 2, int(b.top()) - 2, int(b.right()) + 3, int(b.bottom()) + 3]; on = raster(clip, box); y, x = np.nonzero(on)
            if len(y): row[name] = dict(op=i, clip=clip, box=box, mid=np.round([box[0] + x.mean(), box[1] + y.mean()]).astype(int), on=on, dark=raster(shape, box) & on, was=d['ops'][i][3])
        rows.append(row)

    def like(a, b, what):
        """Picture `what` of the garment a, laid over the garment b."""
        dx, dy = (np.array(a['box'][:2]) - a['mid']) - (np.array(b['box'][:2]) - b['mid']); h, w = b['on'].shape; return cv2.warpAffine(a[what].astype('u1'), np.float32([[1, 0, dx], [0, 1, dy]]), (w, h), flags=cv2.INTER_NEAREST) > 0
    disc, n, patches = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(least) + 1,) * 2), len(rows), {}
    for long in range(1, longest + 1):
        for i in range(1, n - long):
            for name in rows[i]:
                q = [rows[j].get(name) for j in range(i - 1, i + long + 1)]
                if any(x is None for x in q): continue
                b = q[1]; on = b['on'].copy(); dark = [like(x, b, 'dark') for x in q]
                for x in q: on &= like(x, b, 'on')
                blink = on & (dark[0] == dark[-1])
                for x in dark[1:-1]: blink &= x != dark[0]
                blink = cv2.morphologyEx(blink.astype('u1'), cv2.MORPH_OPEN, disc)
                if not blink.any(): continue
                for j in range(i, i + long):                   # the whole patch goes, not only what overlaps
                    a = rows[j][name]; m = like(dict(b, blink=blink), a, 'blink'); to = like(q[0], a, 'dark')
                    for here, tone in ((a['dark'].copy(), False), (a['dark'].copy(), True), (to, False), (to, True)):      # a patch that is too much goes, one that is missing comes from the drawing before
                        k, lab = cv2.connectedComponents((a['on'] & (here == tone)).astype('u1')); all_, hit = np.bincount(lab.ravel(), minlength=k), np.bincount(lab[m], minlength=k); most = hit > .5 * all_; most[0] = False; patch = most[lab]; new = tone if here is to else not tone
                        if (patch & (a['dark'] != new)).any(): a['dark'][patch] = new; patches.setdefault((j, name), []).append((patch, new))
    for (j, name), ps in patches.items():
        d, a = drawings[j], rows[j][name]; shape = dressed.path(d['paths'][a['was']])
        for patch, dark in ps:
            p = ink.angular(cv2.dilate(patch.astype('u1'), np.ones((5, 5), 'u1')) > 0, 1.5, 4, a['box'][:2]); p = sk.Op(p, a['clip'], sk.PathOp.kIntersect_PathOp) or p; shape = sk.Op(shape, p, sk.PathOp.kUnion_PathOp if dark else sk.PathOp.kDifference_PathOp) or shape
        new = dressed._svg(shape); d['paths'] = [*d['paths'], new]; d['ops'] = [[*o[:3], len(d['paths']) - 1, *o[4:]] if o[1] == 'fill' and o[3] == a['was'] and o[2] is not None and o[2] != o[3] else o for o in d['ops']]
        for x in rows[j].values():
            if x['was'] == a['was'] and x is not a: x['was'] = len(d['paths']) - 1      # a shirt and its sleeves share one shape
        a['was'] = len(d['paths']) - 1
    return len(patches)
