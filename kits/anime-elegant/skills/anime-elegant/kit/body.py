"""body.py: people with a body. The posable figure of the main plugin poses and measures (stand.py, in its own process), we draw over it: nothing here is a picture of a 3D figure.

    res = poses(scene)                    a scene in the words of that figure's page (scripts/stage/Stage.md of the cel-animation skill); kept in where.WORK, so nobody waits for the same pose twice
    b = Body(res, 'lady', pic)            one person in one picture: joints b.J, places on the skin b.T, rings, sides, the place of the head; all in points of the frame (1920 x 1080)
    with b.head(c): ladies.head(c, P, ...)      a drawn head on this neck
    with armed(limb, dark): hands.palm(c, P, at=..., turn=...)      a hand of hands.py that grows out of this forearm: one outline
    still([draw, ...], 'out.png', ground)       a finished picture"""
import sys, os, json, math, hashlib, subprocess, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE] if HERE not in sys.path else []
from parts import *
from parts import _even
import cv2, pen, where, hands as HA
from people import PEOPLE
USED = {}                                                                                            # the rulers read here what the figure said about every scene that was asked for
LIMBS = None                                                                                          # rulers/look.py puts a list here: every arm that is painted leaves its shape in it


ADOPTED = {'taper', 'wrist', 'slimmer', 'nohand', 'mtaper', 'hhair', 'jabot', 'short'}      # judged: the four pictures with a hand gained 3 to 8 points


def trial(part):
    """A change that is not judged yet: only with BOA_TRY=part, and BOA_OLD switches it off again (so that the two can be compared)."""
    return new(part) and (part in ADOPTED or part in os.environ.get('BOA_TRY', '').split(','))


def limb_note(b, side, what, shape, **k):
    if LIMBS is not None: LIMBS.append(dict(b=b, who=b.who, pic=b.pic, side=side, what=what, shape=shape, **k))


CON, INN = 2.55, 1.8                                                  # contour and inner line in points of the frame, the same pencil as the heads (pen.onpaper)
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) or 1)


_KEPT = {}


def poses(scene, frames=None):
    scene = dict(scene, people=[dict(p, moves=p['moves']()) if callable(p.get('moves')) else p for p in scene['people']])      # a program that is not here: worked out only when the shot is asked for
    import human; scene = human.scene(scene)                                                              # nobody stands in a pose that a person cannot take
    L = [p['moves'] for p in scene['people'] if getattr(p.get('moves'), 'times', None)]
    if L and frames is None: last = max(max(m) for m in L); frames = sorted(set().union(*(m.times for m in L)) | (set(range(1, last + 1, 2)) if any(p.get('moves') and not getattr(p['moves'], 'times', None) for p in scene['people']) else set()))      # only the pictures on which something new is drawn
    d = json.loads(json.dumps(dict(scene, size=(1920, 1080)))); who = {p['who']: PEOPLE.get(p['who']) for p in d['people']}; k = hashlib.sha1(json.dumps([d, frames, who, open(HERE + '/stand.py').read()], sort_keys=True).encode()).hexdigest()[:14]; POSES = where.kept('poses'); f = f'{POSES}/{k}.json'
    if not os.path.exists(f):
        me = f'{POSES}/{k}-{os.getpid()}'; j = me + '-job.json'; json.dump(dict(cast={n: m for n, m in who.items() if m}, jobs=[dict(scene={a: v for a, v in d.items() if a != 'fingers'}, out=me + '.json', frames=frames, fingers=bool(d.get('fingers')))]), open(j, 'w')); subprocess.run([sys.executable, '-B', HERE + '/stand.py', j], check=True); os.remove(j); os.replace(me + '.json', f)      # two programs may want the same new pose at once: each writes its own file
    if f not in _KEPT:
        for old in list(_KEPT)[:-3]: gone = id(_KEPT.pop(old)); [_OPENING.pop(q) for q in list(_OPENING) if q[0] == gone]      # four shots at most stay in memory
        _KEPT[f] = light_(json.load(open(f)))
    d = _KEPT[f]; USED[f] = dict(people=[p['who'] for p in scene['people']], pictures=sorted(float(t) for t in d['drawings']), warnings=d.get('warnings') or [], beyond=d.get('beyond')); return d


def light_(d):
    """The rings as arrays: as lists of lists a shot of 250 drawings took half a gigabyte in every program that drew it. Outlines and shadows, which nobody reads, are left out (older files still have them)."""
    for q in d['drawings'].values():
        for p in q['people'].values():
            [p.pop(k, None) for k in 'OD']; (p.get('film_head') or {}).pop('outline', None)
            for rows in p['R'].values():
                for r in rows: r['P'] = np.array(r['P'], float)
    return d


# ---- lines out of rings ------------------------------------------------------------------------------------------------
def smooth(K, s=3.0, closed=False):
    K = np.asarray(K, float); r = int(3 * s) + 1; w = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); w /= w.sum()
    Q = np.concatenate([K[-r:], K, K[:r]]) if closed else np.concatenate([2 * K[0] - K[1:r + 1][::-1], K, 2 * K[-1] - K[-r - 1:-1][::-1]]) if len(K) > r + 1 else np.pad(K, ((r, r), (0, 0)), 'edge')
    return np.stack([np.convolve(Q[:, i], w, 'valid') for i in (0, 1)], 1)


def sparse(K, step=34.):
    """Few points, evenly: the pen makes the curve between them."""
    K = np.asarray(K, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(K, axis=0).T))]); n = max(3, int(round(s[-1] / step)) + 1); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, K[:, i]) for i in (0, 1)], 1)


def hull_line(R, pad=60, S=2):
    """The outline of a limb out of its rings (points of the picture)."""
    A = np.concatenate(R); lo = np.floor(A.min(0)) - pad; w, h = (np.ceil(A.max(0)) + pad - lo).astype(int) * S; m = np.zeros((min(h, 9000), min(w, 9000)), np.uint8)
    for a, b in zip(R[:-1], R[1:]): k = cv2.convexHull(np.concatenate([a, b]).astype(np.float32))[:, 0]; cv2.fillConvexPoly(m, np.round((k - lo) * S * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
    C = max(cv2.findContours((m > 127).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[:, 0]; return smooth(C / S + lo, 5, True)


def extremes(q, ax):
    """The two outermost points of a ring across the direction ax: left and right of the way."""
    n = np.array([-ax[1], ax[0]]); k = q @ n; return q[k.argmin()], q[k.argmax()]


def sides(R):
    """Both sides of a limb from its first ring to its last."""
    C = hull_line(R); f = lambda i, j: unit(R[j].mean(0) - R[i].mean(0)); a0, a1 = extremes(R[0], f(0, 1)); z0, z1 = extremes(R[-1], f(-2, -1)); ix = [int(np.hypot(*(C - p).T).argmin()) for p in (a0, a1, z0, z1)]; n = len(C)

    def way(i, j, bad):
        for st in (1, -1):
            k = [(i + st * t) % n for t in range((st * (j - i)) % n + 1)]
            if not set(bad) & set(k): return C[k]
        k = [(i + t) % n for t in range((j - i) % n + 1)]; k2 = [(i - t) % n for t in range((i - j) % n + 1)]; return C[min(k, k2, key=len)]
    return way(ix[0], ix[2], (ix[1], ix[3])), way(ix[1], ix[3], (ix[0], ix[2]))


def angular(E, eps, bow=.035):
    """An edge of few strokes with corners between them, as a brush sets a shadow: only the points that matter stay, and every longer stroke has a slight bow. Points that are corners already always stay."""
    K = np.array([p[:2] for p in E], float); keep = {0, len(K) - 1} | {i for i, p in enumerate(E) if len(p) > 2 and p[2]}

    def cut_(i, j):
        if j - i < 2: return
        d = K[j] - K[i]; l = np.hypot(*d) or 1; h = np.abs((K[i + 1:j] - K[i]) @ np.array([-d[1], d[0]])) / l; m = int(h.argmax())
        if h[m] > eps: keep.add(i + 1 + m); cut_(i, i + 1 + m); cut_(i + 1 + m, j)
    k = sorted(keep); [cut_(a, b) for a, b in zip(k, k[1:])]; k = sorted(keep); out = [(*K[k[0]], 1)]
    for n_, (a, b) in enumerate(zip(k, k[1:])): d = K[b] - K[a]; s_ = 1 if n_ % 2 else -1; out += [(*((K[a] + K[b]) / 2 + np.array([-d[1], d[0]]) * bow * s_), 0), (*K[b], 1)]
    return out


_OPENING = {}


SWING = dict(w=.50, z=.42, gain=.42, hang=26., most=30.)


def stood(t, lag):
    """Limited animation (living.SHEET): a drawing that stands for more than 8 pictures is one in which hair and cloth have come to rest. In ordinary scenes hair goes on after 5 of 17 movements only, for 2 to 4 drawings (movement_measured.md)."""
    from living import SHEET
    if SHEET and len(t): lag = np.where(np.r_[np.diff(t), 1e9] > 8, 0., lag)
    return lag


def trailing(res, who, mirror=False):
    """The tips of the loose hair of one person through a whole shot: {picture: units of the head}.
    Read off real pigtails: when the head stops they stand out .3 of a head; 2 to 3 pictures later they are past the middle, on the other side by .1; after 8 they hang still.
    So a tip is a weight on a spring that follows the head (a swing of 12 to 13 pictures): it trails while the head moves and swings on when it stops. Pinned-up curls are shorter and stiffer than pigtails: `gain`.
    And hair hangs down: a head that tilts leaves its curls upright (`hang`). Never further than `most`."""
    from living import follow
    D = res['drawings']; F = sorted(D, key=float); t = np.array([float(f) for f in F]); P = []
    for f in F:
        h = D[f]['people'][who]['film_head']; a, b = np.array(h['foot'][:2], float), np.array(h['top'][:2], float)
        if mirror: a[0], b[0] = 1920 - a[0], 1920 - b[0]
        P.append((a[0] * .45 + b[0] * .55, h['height'] / HEAD, math.atan2(b[0] - a[0], a[1] - b[1])))
    P = np.array(P); K = SWING; lag = np.zeros(len(t))
    if len(t) > 1: x = P[:, 0] / P[:, 1].mean(); lag = follow(lambda q: np.interp(q, t, x), lambda q: K['w'], lambda q: K['z'], list(t)) - x
    s = K['gain'] * stood(t, lag) + K['hang'] * np.sin(P[:, 2]); return {f: float(K['most'] * math.tanh(v / K['most'])) for f, v in zip(F, s)}


# Cloth that hangs free lives on as well, slower than hair: the fall of linen at a throat (degrees round its knot) and the hem of a skirt (metres)
CLOTH = {'throat': dict(w=.40, z=.42, most=13., at='neck'), 'hem': dict(w=.27, z=.36, most=.13, at='hips middle'), 'left elbow': dict(w=.32, z=.40, most=15., at='left elbow'), 'right elbow': dict(w=.32, z=.40, most=15., at='right elbow')}


def hanging(res, who, mirror, part):
    """{picture: how far a piece of cloth trails}: 'throat' in the units of ruffle.blow (1.5 degrees each, 100 units below the knot), 'hem' in metres to the right of the picture, an elbow (cloth that hangs over it) in centimetres 40 below it. A weight on a spring behind the neck or behind the hips."""
    from living import follow
    D = res['drawings']; F = sorted(D, key=float); t = np.array([float(f) for f in F]); K = CLOTH[part]; cam = {k: np.array(v, float) for k, v in res['camera'].items() if isinstance(v, list)}; joint = K['at']
    x = np.array([(np.array(D[f]['people'][who]['J'][joint], float)) @ cam['right'] for f in F]) * (-1 if mirror else 1)                 # metres
    if len(t) < 2 or np.ptp(x) < .004: return {f: 0. for f in F}
    lag = follow(lambda q: np.interp(q, t, x), lambda q: K['w'], lambda q: K['z'], list(t)) - x; lag = stood(t, lag)
    if part == 'throat': lag = np.degrees(np.arctan2(lag, .10)) / 1.5 * .8                                                               # the fall is about 10 cm long
    else: lag = lag * (.75 if part == 'hem' else 80.)
    return {f: float(K['most'] * math.tanh(v / K['most'])) for f, v in zip(F, lag)}


class Body:
    def __init__(s, res, who, pic=None, mid=(960, 540), mirror=False):
        """mirror: everything as in a looking-glass (x -> 1920 - x). Whoever faces the right of the picture is drawn like that, looking left, inside `with mirrored(c)`."""
        s.mirror = mirror; s.made = (res, who, mid, mirror); D = res['drawings']; p_ = pic if pic is not None else 1; s.pic = min(D, key=lambda f: abs(float(f) - p_) + (1e4 if float(f) > p_ + .5 else 0)); s.all = D[s.pic]; s.d = s.all['people'][who]; s.who = who; s.fronts = s.all['front']; s.m = np.array(mid, float) - (960, 540)
        s.c = {k: np.array(v, float) if isinstance(v, list) else v for k, v in res['camera'].items()}; s.sun = np.array(res['light'].get('sun', (.5, .5, -.7))); s.lamp = res['light'].get('lamp')
        if mirror: r = s.c['right']; s.sun = s.sun - 2 * (s.sun @ r) * r                         # our heads carry their light with them when they are turned over: the body too
        h = s.d['film_head']; s.foot, s.top = (s.flip(np.array(h[k][:2]) + s.m) for k in ('foot', 'top')); s.u = h['height'] / HEAD; v = s.top - s.foot; s.tilt = math.degrees(math.atan2(v[0], -v[1]))
        s.J3 = {k: np.array(v) for k, v in s.d['J'].items()}; s.J = {k: s.at(v) for k, v in s.J3.items()}; s.T3 = {k: (np.array(v[0]), np.array(v[1])) for k, v in s.d['T'].items()}; s.T = {k: s.at(v[0]) for k, v in s.T3.items()}
        s.up = unit(s.J['neck'] - s.J['spine middle']); s.rt = np.array([-s.up[1], s.up[0]]); s.m1 = s.metre(s.J3['spine top'])
        s.R = {k: ([q['t'] for q in v], np.array([q['c'] for q in v]), np.array([q['P'] for q in v])) for k, v in s.d['R'].items()}

    def opening(s):
        """The same person in the first picture of the shot. What is a choice and no measure (a sleeve in the light or wholly in the shadow) is made there, once for the shot: made anew in every picture it flips in the middle of a movement (both sleeves dark from one drawing to the next)."""
        res, who, mid, mirror = s.made; k = (id(res), who, mirror)
        if k not in _OPENING: _OPENING[k] = Body(res, who, min(map(float, res['drawings'])), mid=mid, mirror=mirror)
        return _OPENING[k]

    def flip(s, p): return np.stack([1920 - p[..., 0], p[..., 1]], -1) if s.mirror else p
    def at(s, P): P = np.asarray(P, float) - s.c['at']; z = P @ s.c['fwd']; return s.flip(np.stack([s.c['W'] / 2 + s.c['f'] * (P @ s.c['right']) / z, s.c['H'] / 2 - s.c['f'] * (P @ s.c['up']) / z], -1) + s.m)
    def metre(s, P): return s.c['f'] / float((np.asarray(P, float) - s.c['at']) @ s.c['fwd'])            # points of the picture for one metre there
    def far(s, P): return (np.asarray(P, float) - s.c['at']) @ s.c['fwd']

    # -- rings: kind 'trunk' (t 0 hips to 1 neck), 'neck', 'left arm' (0 shoulder, 1 elbow, 2 wrist), 'left leg'
    def ring(s, kind, t, off=0., f=1.):
        """Remembered for this body: one drawing asks for the same rings twenty times."""
        if np.ndim(off) or np.ndim(f) or np.ndim(t): return s.ring_(kind, t, off, f)
        k = (kind, float(t), float(off), float(f)); D = s.__dict__.setdefault('rings_', {})
        if k not in D: D[k] = s.ring_(kind, t, off, f); [a.setflags(write=False) for a in D[k]]
        return D[k]

    def ring_(s, kind, t, off=0., f=1.):
        T, C, P = s.R[kind]; t = min(max(t, T[0]), T[-1]); i = min(max(int(np.searchsorted(T, t)) - 1, 0), len(T) - 2); u = (t - T[i]) / (T[i + 1] - T[i]); c = C[i] * (1 - u) + C[i + 1] * u; q = P[i] * (1 - u) + s.next_ring(kind, i) * u; v = q - c; l = np.linalg.norm(v, axis=1)[:, None]
        return c + v * f + v / np.maximum(l, 1e-6) * np.broadcast_to(np.asarray(off, float).reshape(-1, 1) if np.ndim(off) else off, l.shape), c

    def next_ring(s, kind, i):
        """The ring after ring i, counted from the point that lies nearest to where ring i begins. The stage begins every ring at its front, and on an arm that bends or points at us this jumps, up to half way round: mixed point by point, two such rings shrink between them to a thread (a sleeve .07 of a head wide between .39 and .36). One point of 24 is left as it is, that is one per cent of the width."""
        D = s.__dict__.setdefault('turns_', {}); T, C, P = s.R[kind]
        if (kind, i) not in D: a, b = P[i] - C[i], P[i + 1] - C[i + 1]; n = len(a); k = int(((a - b[(np.arange(n)[:, None] + np.arange(n)) % n]) ** 2).sum((1, 2)).argmin()); D[kind, i] = k if new('ring') and 1 < k < n - 1 else 0
        return np.roll(P[i + 1], -D[kind, i], 0) if D[kind, i] else P[i + 1]

    def axis(s, kind, t):
        T = s.R[kind][0]; a, b = s.ring(kind, max(T[0], t - .06))[1], s.ring(kind, min(T[-1], t + .06))[1]; return unit(s.at(b) - s.at(a))

    def ends(s, kind, t, off=0., f=1.):
        """Left and right end of a ring as one sees it (trunk: left and right in the picture; limbs: of the way from the root to the tip)."""
        q = s.at(s.ring(kind, t, off, f)[0]); return extremes(q, s.up if kind == 'trunk' else s.axis(kind, t))

    def front(s, kind, t, off=0., f=1., n=40):
        """The half of a ring that faces us, from one end to the other."""
        P, _ = s.ring(kind, t, off, f); q = s.at(P); z = s.far(P); k = q @ np.array([-(s.up if kind == 'trunk' else s.axis(kind, t))[1], (s.up if kind == 'trunk' else s.axis(kind, t))[0]]); i, j, N = int(k.argmin()), int(k.argmax()), len(q)
        a, b = [(i + x) % N for x in range((j - i) % N + 1)], [(i - x) % N for x in range((i - j) % N + 1)]; w = a if z[a].mean() < z[b].mean() else b; return _even(line([(*p, 0) for p in q[w]], step=2.), n)

    def on(s, kind, t, deg, off=0.):
        """A point of the surface: deg 0 in front, positive to the person's left."""
        P, _ = s.ring(kind, t, off); N = len(P); x = (deg % 360) / 360 * N; i = int(x) % N; u = x - int(x); return s.at(P[i] * (1 - u) + P[(i + 1) % N] * u)

    def limb(s, kind, t0, t1, off=0., thin=None, n=20):
        T = np.linspace(t0, t1, n); return sides([s.at(s.ring(kind, t, off(t) if callable(off) else off, thin(t) if thin else 1.)[0]) for t in T])

    def strip(s, kind, t0, t1, wide=.36, thin=None, swell=.10, n=11, tip=0.):
        """The shadow along a limb, on the side away from the light, as one long shape."""
        E = [s.ends(kind, t, 0., thin(t) if thin else 1.) for t in np.linspace(t0, t1, n)]; L = np.array(pen.LIGHT); a, b = np.array([e[0] for e in E]), np.array([e[1] for e in E]); w = float(np.mean(((a - b) @ L)))
        p, q = (a, b) if w > 0 else (b, a); v = np.linspace(0, 1, n); g = ((wide + swell * np.sin(v * np.pi * 2.2 + .4)) * np.clip(v / tip, 0, 1) if tip else wide + swell * np.sin(v * np.pi * 2.2 + .4))[:, None]; return [(*x, 0) for x in q + (q - p) * .5] + [(*x, 0) for x in (q + (p - q) * g)[::-1]]

    def half(s, kind, t, off=0.):
        """The half of a ring that we see, from its left to its right end (of the way; trunk: in the picture), and how squarely the light meets it there."""
        P, C = s.ring(kind, t, off); T = s.R[kind][0]; a = s.ring(kind, min(T[-1], t + .06))[1] - s.ring(kind, max(T[0], t - .06))[1]
        nr = np.cross(np.roll(P, -1, 0) - np.roll(P, 1, 0), a); nr /= np.maximum(np.linalg.norm(nr, axis=1)[:, None], 1e-9); nr *= np.sign(((P - C) * nr).sum(1).mean()) or 1
        q = s.at(P); z = s.far(P); ax = s.up if kind == 'trunk' else s.axis(kind, t); k = q @ np.array([-ax[1], ax[0]]); i, j, N = int(k.argmin()), int(k.argmax()), len(q)
        w = min(([(i + x) % N for x in range((j - i) % N + 1)], [(i - x) % N for x in range((i - j) % N + 1)]), key=lambda w: z[w].mean()); return q[w], -(nr @ s.sun)[w]

    def shadow(s, kind, t0, t1, off=0., least=.16, most=1., level=.10, spikes=(), n=11, over=.5, tip=0., end=1.):
        """The shadow edge of the stage's light along a limb or the trunk, made calm, with a few pointed folds that run out into the light: spikes = ((t, depth), ...). One shape, reaching out over the dark side. tip: over this part of its length it grows out of a point. end: how much of its width is left at the end."""
        T = np.linspace(t0, t1, n); H = [s.half(kind, t, off(t) if callable(off) else off) for t in T]; a, d = np.array([h[0][0] for h in H]), np.array([h[0][-1] for h in H]); right = ((a - d) @ np.array(pen.LIGHT)).mean() > 0; F = []
        for q, l in H:
            q, l = (q, l) if right else (q[::-1], l[::-1]); k = np.nonzero(l > level)[0]; w = q[-1] - q[0]; F.append(min(max(((q[k[-1]] - q[0]) @ w) / (w @ w + 1e-9) if len(k) else 0, 1 - most), 1 - least))
        F = np.convolve(np.pad(F, 2, 'edge'), [.1, .22, .36, .22, .1], 'valid'); F = 1 - (1 - F) * np.clip(np.linspace(0, 1, n) / tip, 0, 1) if tip else F; F = 1 - (1 - F) * np.interp(np.linspace(0, 1, n), [0, .5, 1], [1, 1, end]); p, q = (a, d) if right else (d, a); E = [(*(p[i] + (q[i] - p[i]) * F[i]), 0) for i in range(n)]
        for t, depth in spikes: i = int(np.abs(T - t).argmin()); E[i] = (*(p[i] + (q[i] - p[i]) * max(.04, F[i] - depth)), 1)
        if os.environ.get('BOA_EDGE', '0') == '1': E = angular(E, .085 * float(np.hypot(*(q - p).T).mean()))
        return E + [(*(q[i] + (q[i] - p[i]) * over), 1 if i in (0, n - 1) else 0) for i in range(n)][::-1]

    @contextlib.contextmanager
    def head(s, c, x0=10, tilt=0, dx=0, dy=0):
        import small; was, small.GROWS[0] = small.GROWS[0], s.largest / s.u; c.save(); c.translate(*(s.foot + s.u * (dx * s.rt - (dy + s.low) * s.up))); c.rotate(s.tilt + tilt); c.scale(s.u, s.u); c.translate(-x0, -138)
        try: yield
        finally: c.restore(); small.GROWS[0] = was

    @property
    def largest(s):
        """The size of the head where it is largest in this shot: whether somebody has a small head (small.py) is settled once, also for whoever comes towards us"""
        res, who, *_ = s.made; k = (id(res), who, 'largest')
        if k not in _OPENING: _OPENING[k] = max(d['people'][who]['film_head']['height'] for d in res['drawings'].values()) / HEAD
        return _OPENING[k]

    low = 0                                                      # by how many units the head sits lower on the neck (wear.neck sets it)

    # -- what hangs loose from the head: curls, single strands, a plume
    @property
    def loose(s):
        """By how many units of the head the tips of loose hair stand beside their place in this picture (positive: to the right in the head's own frame). Hand it to the head as `sway`. Worked out once for the whole shot."""
        if not new('alive') or not new('trail'): return 0.
        res, who, mid, mirror = s.made; k = (id(res), who, mirror, 'loose')
        if k not in _OPENING: _OPENING[k] = trailing(res, who, mirror)
        return _OPENING[k][s.pic]
    def cloth(s, part):
        """How far the cloth at the 'throat' or at the 'hem' trails in this picture (see hanging). In a looking-glass the hem goes the other way, as the picture does."""
        if not new('alive') or not new('cloth'): return 0.
        res, who, mid, mirror = s.made; k = (id(res), who, mirror, part)
        if k not in _OPENING: _OPENING[k] = hanging(res, who, mirror, part)
        return _OPENING[k][s.pic]
    def H(s, x, y, x0=10, tilt=0, dx=0, dy=0): a = math.radians(s.tilt + tilt); u, v = (x - x0) * s.u, (y - 138) * s.u; return s.foot + s.u * (dx * s.rt - (dy + s.low) * s.up) + np.array([u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a)])

    def hand_turn(s, side):
        h = s.d['hands'][side + ' hand']; W = np.array(h['wrist']); v = s.at(W + .1 * np.array(h['fingers'])) - s.at(W); return math.degrees(math.atan2(v[0], -v[1]))


@contextlib.contextmanager
def mirrored(c):
    c.save(); c.translate(1920, 0); c.scale(-1, 1)
    try: yield
    finally: c.restore()


# ---- hands that grow out of an arm -------------------------------------------------------------------------------------
class Armed(HA.Hand):
    limb, more = None, ()

    def local(h, K):
        (x, y), s, t, f, a, o = h.set; K = np.asarray([p[:2] for p in K], float) - (x, y); t = math.radians(-t); K = np.stack([K[:, 0] * math.cos(t) - K[:, 1] * math.sin(t), K[:, 0] * math.sin(t) + K[:, 1] * math.cos(t)], 1) / ((-s if f else s), s); t = math.radians(-a); return np.stack([K[:, 0] * math.cos(t) - K[:, 1] * math.sin(t), K[:, 0] * math.sin(t) + K[:, 1] * math.cos(t)], 1) + o

    def body(h, R, arm=None, skip=(), dark=(), edge=0, dim=False):
        if h.limb is None or not arm: return super().body(R, arm, skip, dark, edge, dim)
        R = row(R); A, B = (h.local(K) for K in h.limb)
        if math.dist(A[-1], R[0][:2]) + math.dist(B[-1], R[-1][:2]) > math.dist(A[-1], R[-1][:2]) + math.dist(B[-1], R[0][:2]): A, B = B, A
        w = math.dist(R[0][:2], R[-1][:2]); A, B = (np.array([p for p in K_[:-1] if math.dist(p, e) > .42 * w and (p - e) @ (K_[0] - e) > 0] or K_[:1]) for K_, e in ((A, np.array(R[0][:2])), (B, np.array(R[-1][:2])))); o = len(A); K = [(*p, 0) for p in A] + R + [(*p, 0) for p in B[::-1]]; super().body(K, None, [(i + o, j + o) for i, j in skip], list(dark) + [[(*p, 0) for p in h.local(q)] for q in h.more], edge, dim)
        if edge and not dim and len(A) > 1 and len(B) > 1:                                                              # the end towards the elbow is no edge: no shadow there
            a, b_ = A[0], B[0]; d = unit((A[1] + B[1]) / 2 - (a + b_) / 2); n = unit(b_ - a); w = edge * 1.5 + 2; Q = [(*(a + n * 1.2 - d * 2), 1), (*(b_ - n * 1.2 - d * 2), 1), (*(b_ - n * 1.2 + d * w), 1), (*(a + n * 1.2 + d * w), 1)]; fill(h.c, Q, h.lit)
            with inside(h.c, Q): [fill(h.c, [(*p, 0) for p in h.local(q)], h.sh) for q in h.more]

    def sleeve(h, *a, **k): pass


@contextlib.contextmanager
def armed(limb, dark=()):
    """limb: both sides of the forearm up to the wrist (points of the frame). dark: shadows on it."""
    old = HA.Hand; HA.Hand, Armed.limb, Armed.more = Armed, limb, dark
    try: yield
    finally: HA.Hand, Armed.limb, Armed.more = old, None, ()


# ---- lines and paint in the frame --------------------------------------------------------------------------------------
def R0(K): return K if isinstance(K, skia.Path) else [tuple(map(float, p[:2])) + ((p[2] if len(p) > 2 else 0),) for p in K]
def con(c, K, ln, w=CON, a=.07, b=.07, thin=.4, **k): ink(c, R0(K), w, ln, a, b, thin, **k)
def inn(c, K, ln, w=INN, a=.30, b=.62, thin=.06, **k):
    if pen.SOLID and w > INN * .6: a, b, thin, w = min(a, .5) * .40, min(b, .8) * .45, max(thin, .30), w * 1.10                  # a fold is drawn with one strength and ends quickly: a line that fades over two thirds of its length is a hair
    ink(c, R0(K), w, ln, a, b, thin, **k)
def area(c, K, colour, alpha=None, blend=None): fill(c, R0(K), colour, alpha, blend)


def still(draws, name, ground=None, light='room', rim=(-5, 1, '#bcd4e4', .45), out=(1920, 1080), **k):
    """draws: functions f(c) that paint in points of the frame. name: the file that is written. ground: a picture 1920 x 1080 (0 to 1, or bytes)."""
    s = surface(1920, 1080); c = s.getCanvas(); c.clear(0); pen.PAPER, pen.BASE = True, 1.0
    try: [f(c) for f in draws]
    finally: pen.PAPER = False
    g = ground if ground is not None else np.full((1080, 1920, 3), .62, np.float32); g = g.astype(np.float32) / (255 if g.dtype == np.uint8 else 1); im = photo(g, arr(s), out=out, rim=rim, grain=.009, **k); cv2.imwrite(str(name), im); return str(name)
