"""The person: shape, skeleton, joints that move like joints, skin.
A person's own axes: x to their left, y to their back, z up; they face -y. Metres and degrees.
Angles are positive forward, to the person's own left, and outward from the middle of the body."""
import hashlib, io, os, pickle, zlib
from math import acos, atan2, cos, degrees, pi, sin, sqrt
from pathlib import Path
import numpy as np

import fast

HERE = Path(__file__).parent
SIDES = ('L', 'R')
UP = np.array([0, 0, 1.])
PARTS = ['head', 'neck', 'torso', 'hips'] + [n + s for s in ('.L', '.R') for n in
         ('upper arm', 'forearm', 'hand', 'thumb', 'index', 'middle', 'ring', 'little', 'thigh', 'shin', 'foot')]


# ---------------------------------------------------------------- small mathematics (one vector or one matrix with plain numbers: ten times faster than numpy; many at once with numpy)
def unit(v):
    v = np.asarray(v, float)
    if v.ndim == 1: return v / (sqrt(v.dot(v)) + 1e-12)
    return v / (np.sqrt(np.einsum('...i,...i->...', v, v))[..., None] + 1e-12)


def cross(a, b):
    a, b = np.asarray(a), np.asarray(b)
    if a.ndim == b.ndim == 1: (x, y, z), (u, v, w) = a.tolist(), b.tolist(); return np.array([y * w - z * v, z * u - x * w, x * v - y * u], float)
    x, y, z, u, v, w = a[..., 0], a[..., 1], a[..., 2], b[..., 0], b[..., 1], b[..., 2]; r = np.empty(np.broadcast_shapes(a.shape, b.shape)); r[..., 0], r[..., 1], r[..., 2] = y * w - z * v, z * u - x * w, x * v - y * u; return r


def rot(axis, deg):
    a = np.asarray(axis, float)
    if a.ndim == 1 and np.ndim(deg) == 0:
        x, y, z = a.tolist(); k = 1 / (sqrt(x * x + y * y + z * z) + 1e-12); x, y, z, t = x * k, y * k, z * k, float(deg) * pi / 180; s, c = sin(t), 1 - cos(t); p, q, r = c * x * y, c * x * z, c * y * z
        return np.array([[1 - c * (y * y + z * z), p - s * z, q + s * y], [p + s * z, 1 - c * (x * x + z * z), r - s * x], [q - s * y, r + s * x, 1 - c * (x * x + y * y)]])
    a = unit(a); t = np.radians(np.asarray(deg, float))[..., None, None]
    K = np.zeros(a.shape[:-1] + (3, 3)); x, y, z = a[..., 0], a[..., 1], a[..., 2]
    K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -z, y, z, -x, -y, x
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * (K @ K)


def X(d): return rot([1, 0, 0], d)
def Y(d): return rot([0, 1, 0], d)
def Z(d): return rot([0, 0, 1], d)


def quat(R):
    """Matrices -> quaternions (w, x, y, z), w never negative. From the largest of the four, so that nothing is divided by a small number."""
    R = np.asarray(R, float)
    if R.ndim == 2: return np.array(quat_(R))
    m = R.reshape(-1, 3, 3); K = np.empty((len(m), 4, 4)); a, b, c = m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]
    K[:, 0, 0], K[:, 1, 1], K[:, 2, 2], K[:, 3, 3] = 1 + a + b + c, 1 + a - b - c, 1 + b - a - c, 1 + c - a - b
    K[:, 0, 1] = K[:, 1, 0] = m[:, 2, 1] - m[:, 1, 2]; K[:, 0, 2] = K[:, 2, 0] = m[:, 0, 2] - m[:, 2, 0]
    K[:, 0, 3] = K[:, 3, 0] = m[:, 1, 0] - m[:, 0, 1]; K[:, 1, 2] = K[:, 2, 1] = m[:, 0, 1] + m[:, 1, 0]
    K[:, 1, 3] = K[:, 3, 1] = m[:, 0, 2] + m[:, 2, 0]; K[:, 2, 3] = K[:, 3, 2] = m[:, 1, 2] + m[:, 2, 1]
    q = K[np.arange(len(m)), np.einsum('nii->ni', K).argmax(1)]; q = unit(q); q *= np.where(q[:, :1] < 0, -1, 1)
    return q.reshape(R.shape[:-2] + (4,))


def quat_(R):
    (a, b, c), (d, e, f), (g, h, i) = R.tolist(); k = (1 + a + e + i, 1 + a - e - i, 1 + e - a - i, 1 + i - a - e); n = k.index(max(k))
    w, x, y, z = ((k[0], h - f, c - g, d - b), (h - f, k[1], b + d, c + g), (c - g, b + d, k[2], f + h), (d - b, c + g, f + h, k[3]))[n]; r = (-1 if w < 0 else 1) / sqrt(w * w + x * x + y * y + z * z); return w * r, x * r, y * r, z * r


def matrix(q):
    q = unit(q); w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def part_way(R, t):
    """The rotation R, a share t of it."""
    if R.ndim == 2 and np.ndim(t) == 0: w, x, y, z = quat_(R); a = 2 * acos(max(-1., min(1., w))); return rot((x, y, z) if sin(a / 2) > 1e-9 else (1., 0, 0), degrees(a) * float(t))
    q = quat(R); a = 2 * np.arccos(np.clip(q[..., 0], -1, 1)); s = np.sin(a / 2)
    ax = np.where(s[..., None] > 1e-9, q[..., 1:] / np.maximum(s, 1e-9)[..., None], [1., 0, 0])
    return rot(ax, np.degrees(a) * t)


def twist_of(R, axis):
    """How far R turns round the axis (degrees), the rest being a swing."""
    if R.ndim == 2:
        (a, b, c), (d, e, f), (g, h, i) = R.tolist(); x, y, z = unit(axis).tolist(); v = degrees(2 * atan2((h - f) * x + (c - g) * y + (d - b) * z, 1 + a + e + i)); return np.float64((v + 180) % 360 - 180)
    v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1)
    a = np.degrees(2 * np.arctan2(v @ unit(axis), 1 + np.trace(R, axis1=-2, axis2=-1))); return (a + 180) % 360 - 180


def frame(a, b):
    """Columns: a, b made square to a, and the third."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if a.ndim == b.ndim == 1: a = unit(a); b = unit(b - a.dot(b) * a); (x, y, z), (u, v, w) = a.tolist(), b.tolist(); return np.array([[x, u, y * w - z * v], [y, v, z * u - x * w], [z, w, x * v - y * u]])
    a = unit(a); b = unit(b - (a * b).sum(-1, keepdims=True) * a); return np.stack([a, b, cross(a, b)], -1)


def angle(a, b):
    a, b = unit(a), unit(b)
    if a.ndim == b.ndim == 1: return np.float64(degrees(acos(max(-1., min(1., a.dot(b))))))
    return np.degrees(np.arccos(np.clip((a * b).sum(-1), -1, 1)))


# ---------------------------------------------------------------- the person at rest
TYPES = {                                                            # body types: which shapes, how much of each
    'man': {'caucasian-male-young': 1}, 'woman': {'caucasian-female-young': 1},
    'strong man': {'caucasian-male-young': 1, 'male-young-maxmuscle': .8},
    'slim man': {'caucasian-male-young': 1, 'male-young-minmuscle': .6},
    'black man': {'african-male-young': 1}, 'old man': {'caucasian-male-old': .7, 'caucasian-male-young': .3},
    'heavy man': {'caucasian-male-old': .5, 'caucasian-male-young': .5, 'male-old-maxweight': .6},
    'old woman': {'caucasian-female-old': .7, 'caucasian-female-young': .3},
    'boy': {'caucasian-male-child': 1}, 'girl': {'caucasian-female-child': 1}}
SIZE = {'man': 1.80, 'strong man': 1.83, 'slim man': 1.80, 'black man': 1.82, 'old man': 1.75, 'heavy man': 1.78,
        'woman': 1.68, 'old woman': 1.62, 'boy': 1.38, 'girl': 1.38}


def build(sex, age, muscle=0, weight=0, origin='caucasian'):
    """Real measures -> body types."""
    g = 'male' if sex[0] == 'm' else 'female'; out = {}; origin = origin if g == 'male' else 'caucasian'
    if age < 25: c = np.clip((25 - age) / 13, 0, 1); out['caucasian-%s-child' % g] = c; out['%s-%s-young' % (origin, g)] = 1 - c
    else: c = np.clip((age - 25) / 60, 0, 1); out['%s-%s-old' % (origin, g)] = c; out['%s-%s-young' % (origin, g)] = 1 - c
    if g == 'male': out.update({'male-young-maxmuscle': muscle} if muscle > 0 else {'male-young-minmuscle': -muscle})
    if weight > 0 and g == 'male': out['male-old-maxweight'] = weight
    if weight < 0: out.update({'female-young-minweight': -weight} if g == 'female' else {'male-young-minmuscle': max(-muscle, 0) - weight * .5})
    return {k: float(v) for k, v in out.items() if v > 0}


class Data(dict):
    """body.npz, each part of it read when it is first asked for."""

    def __missing__(self, k):
        if k in ('wi', 'wt'):                                         # up to eight bones for each corner of the skin
            n, m = len(self['verts']), 8; I = np.zeros((n, m), int); Wt = np.zeros((n, m)); at = np.zeros(n, int); o = np.argsort(-self['ww'].astype(int), kind='stable')
            for v, b, w in zip(self['wv'][o], self['wb'][o], self['ww'][o]):
                if at[v] < m: I[v, at[v]], Wt[v, at[v]] = b, w; at[v] += 1
            self['wi'], self['wt'] = I, Wt / Wt.sum(1, keepdims=True); return self[k]
        with np.load(HERE / 'body.npz') as d:
            if k not in d.files: raise KeyError(k)
            v = d[k]
        self[k] = [str(x) for x in v] if k in ('bones', 'types') else v; return self[k]


DATA = Data()


def data(): return DATA


# ---------------------------------------------------------------- finished bodies are kept, so that the next start has them at once
KEPT = {}                                                             # what has been read or written: number -> how much is in it
SAME = {}                                                             # large tables that all bodies share: name -> table


def store():
    """Where finished bodies are kept: a private folder among the temporary files of this user. It may be deleted at any time. STAGE_KEEP=no: nothing is kept."""
    if os.environ.get('STAGE_KEEP') == 'no': return None
    import tempfile; p = Path(tempfile.gettempdir()) / ('stage-bodies-%s' % (os.getuid() if hasattr(os, 'getuid') else ''))
    try: p.mkdir(mode=0o700, exist_ok=True); s = p.stat(); return p if not hasattr(os, 'getuid') or (s.st_uid == os.getuid() and not s.st_mode & 0o022) else None
    except OSError: return None


def number(shape):
    if 'sources' not in SAME: SAME['sources'] = hashlib.sha1(b''.join((HERE / f).read_bytes() for f in ('body.py', 'bodies.py', 'pose.py', 'body.npz'))).hexdigest()
    return hashlib.sha1((SAME['sources'] + repr(sorted(shape.items(), key=str))).encode()).hexdigest()[:20]


def ready(**shape):
    """A body as Body(**shape) makes it, from the store if it has been made before."""
    p = store(); n = number(shape); b = None
    if p and (p / n).exists():
        class Read(pickle.Unpickler):
            def persistent_load(self, k): return shared(p, k)
        try: b = Body.__new__(Body); b.__dict__.update(Read(io.BytesIO(zlib.decompress((p / n).read_bytes()))).load()); os.utime(p / n)
        except Exception: b = None                                    # half a file, another numpy: make it anew
    if b is None: b = Body(**shape)
    b.number = n; KEPT[n] = amount(b) if p and (p / n).exists() else 0; return b


def amount(b): return sum(len(b.__dict__.get(k, ())) for k in ('fine', 'hands', 'lowsets', 'soft', 'kept', '_patches')) + 1


def shared(p, k):
    if k not in SAME: SAME[k] = pickle.loads(zlib.decompress((p / k).read_bytes())); os.utime(p / k)
    return SAME[k]


def keep(bodies, most=40):
    """Writes down the bodies that have learnt something new (a finer skin, a hand)."""
    p = store()
    if not p: return

    def write(name, x):
        t = p / ('%s.%d' % (name, os.getpid())); t.write_bytes(zlib.compress(x, 1)); os.replace(t, p / name)
    for b in bodies:
        n = getattr(b, 'number', None)
        if not n or KEPT.get(n, 0) >= amount(b): continue
        big = {}                                                      # tables that are the same for everybody are written once
        def table(x):
            if isinstance(x, (np.ndarray, Net)) and (isinstance(x, Net) or x.nbytes > 2e4 and x.dtype.kind in 'iu'):
                if id(x) not in big:
                    h = 'table-' + hashlib.sha1(pickle.dumps(x if not isinstance(x, Net) else (SAME['sources'], x.n, x.F), 5)).hexdigest()[:20]; big[id(x)] = h
                    if h not in SAME or not (p / h).exists(): SAME[h] = x; write(h, pickle.dumps(x, 5))
                return big[id(x)]
        class Write(pickle.Pickler):
            def persistent_id(self, x): return table(x)
        f = io.BytesIO(); Write(f, 5).dump({k: v for k, v in b.__dict__.items() if k != 'number'}); write(n, f.getvalue()); KEPT[n] = amount(b)
    for f in sorted(p.iterdir(), key=lambda f: -f.stat().st_mtime)[most * 2:]: f.unlink(missing_ok=True)


PARENT = {'spine05': 'root', 'spine04': 'spine05', 'spine03': 'spine04', 'spine02': 'spine03', 'spine01': 'spine02', 'neck01': 'spine01',
          'neck02': 'neck01', 'neck03': 'neck02', 'head': 'neck03', 'jaw': 'head'}
for _s in ('.L', '.R'):
    PARENT.update({'eye' + _s: 'head', 'clavicle' + _s: 'spine01', 'upperarm02' + _s: 'clavicle' + _s, 'lowerarm01' + _s: 'upperarm02' + _s,
                   'wrist' + _s: 'lowerarm01' + _s, 'upperleg02' + _s: 'root', 'lowerleg01' + _s: 'upperleg02' + _s, 'foot' + _s: 'lowerleg01' + _s,
                   'toes' + _s: 'foot' + _s, 'finger1-1' + _s: 'wrist' + _s})
    for _k in range(1, 5): PARENT.update({'metacarpal%d' % _k + _s: 'wrist' + _s, 'finger%d-1' % (_k + 1) + _s: 'metacarpal%d' % _k + _s})
    for _f in range(1, 6):
        for _k in (2, 3): PARENT['finger%d-%d' % (_f, _k) + _s] = 'finger%d-%d' % (_f, _k - 1) + _s
ORDER = ['root'] + list(PARENT)
ORDER.sort(key=lambda b: (lambda f: f(f, b))(lambda f, b: 0 if b == 'root' else 1 + f(f, PARENT[b])))


def reference():
    """What is the same for everybody, taken from one bare man and never from whoever comes first: the places on the body, the faces under the shoe."""
    DATA['marks'] = {}; r = Body(like='man', feet='bare'); DATA['marks'] = r.marks
    DATA['below'] = np.isin(r.face_part, [PARTS.index('foot.L'), PARTS.index('foot.R')]) & (r.V[r.faces][..., 2].max(1) < r.J['foot.L'][2] - .00475 * r.H / 1.8)


class Body:
    """One person at rest, standing on the floor at 0, 0, facing -y."""

    def __init__(self, height=None, types=None, like='man', head=1., name='person', sex=None, age=None, muscle=0, weight=0, origin='caucasian', heads=None, shoulders=None, hand=None, feet='shoes', locked=None, kg=None, film_head=None, build=0., film_hand=1., drawn_from=None, **_):
        """Either like=... or types=..., or real measures: sex 'm' or 'f', age, height (m), muscle -1 to 1, weight -1 to 1, heads (how many heads tall), shoulders (m across, arms hanging), hand (m, wrist to fingertip).
        head: 1.3 is a head 1.3 times as large on the same body. feet: 'shoes' or 'bare'."""
        if sex: types = globals()['build'](sex, age or 30, muscle, weight, origin)
        if locked: return self.locked(name, sex, age, height, muscle, weight, origin, feet, locked, kg, heads, build, film_hand, head, drawn_from)
        d = data(); self.name = name
        types = types or TYPES[like]; height = height or SIZE.get(like, 1.75)
        V, J = d['verts'].astype(float), d['joints'].astype(float)
        for t, k in types.items():
            i = d['types'].index(t); V = V + d['dverts'][i] * (k / 2e4); J = J + d['djoints'][i] * k
        self.skin = skin = np.unique(d['faces'][d['kind'] == 0])
        for _ in range(3 if heads else 1):                            # so many heads tall: the head changes from the top of the neck
            lo, hi = V[skin, 2].min(), V[skin, 2].max(); k = height / (hi - lo)
            if heads: now = (hi - lo) / (V[skin, 2].max() - V[5296, 2]); V, J = self.sized_head(V, J, now / heads)
        lo, hi = V[skin, 2].min(), V[skin, 2].max(); k = height / (hi - lo); V = (V - [0, 0, lo]) * k; J = (J - [0, 0, lo]) * k; self.H = height
        if head != 1: V, J = self.sized_head(V, J, head)
        if shoulders: V, J = self.widened(V, J, shoulders)
        V, J = self.sized_hands(V, J, hand)
        self.V = V
        self.J = {b: J[2 * i] for i, b in enumerate(d['bones'])}; self.T = {b: J[2 * i + 1] for i, b in enumerate(d['bones'])}
        self.J['root'] = (self.J['upperleg01.L'] + self.J['upperleg01.R']) / 2
        j = self.J
        self.pivot = dict(j)
        for s in SIDES:
            self.pivot['upperarm02.' + s] = j['upperarm01.' + s]; self.pivot['upperleg02.' + s] = j['upperleg01.' + s]
        self.wi, self.wt = d['wi'], d['wt']; self.faces = d['faces'].astype(int); self.V = plain_suit(heavier(self.V, self.faces, types.get('male-old-maxweight', 0) if not sex else max(weight, 0), self.H), self.faces)
        self.rest_normals = normals(self.V, self.faces)
        self.arm = {s: self._arm(s) for s in SIDES}
        if 'marks' not in DATA: reference()
        self.marks = dict(DATA['marks'] or marks(self)); self.face_part = parts(self)
        if feet == 'shoes': self.shoes()
        self.leg = {s: self._leg(s) for s in SIDES}

    def locked(self, name, sex, age, height, muscle, weight, origin, feet, special, kg, heads=None, build=0., film_hand=1., head=1., drawn_from=None):
        """A finished body from bodies.py: the right measures for sex, age and height, and nothing else to choose. head: the larger head of a film, on the same body. drawn_from: the whole body has the proportions of somebody of that height."""
        import bodies; d = data(); self.name = name; V, J = d['verts'].astype(float), d['joints'].astype(float)
        for t, k in bodies.shape(sex, age, muscle, weight, origin).items(): i = d['types'].index(t); V = V + d['dverts'][i] * (k / 2e4) * (np.clip(np.abs(d['verts'][:, :1]) / .05, 0, 1) if sex[0] == 'f' and 'maxmuscle' in t else 1); J = J + d['djoints'][i] * k
        self.skin = np.unique(d['faces'][d['kind'] == 0]); self.goal = goal = dict(bodies.normal(sex, age, height, build, film_hand, drawn_from), **bodies.thickness(sex, age, muscle, weight, build)); goal.update(special if isinstance(special, dict) else {})
        if heads: goal['head'] = height / heads
        self.wi, self.wt, self.faces, self.H = d['wi'], d['wt'], d['faces'].astype(int), height
        z = np.array([0, 0, V[self.skin, 2].min()]); k = height / np.ptp(V[self.skin, 2]); V, J = (V - z) * k, (J - z) * k; V = plain_suit(heavier(V, self.faces, max(weight, 0), height, sex, True), self.faces)
        if 'marks' not in DATA: reference()
        V, J, self.fit = bodies.finished(V, J, d['bones'], self.faces, self.faces[d['kind'] == 0], d['wi'], d['wt'], self.skin, goal, bodies.usual_weight(sex, age, height, muscle, weight, kg, drawn_from), DATA['marks'].get('ear.L'))
        if head != 1: V, J = self.sized_head(V, J, head)
        self.V = V
        self.J = {b: J[2 * i] for i, b in enumerate(d['bones'])}; self.T = {b: J[2 * i + 1] for i, b in enumerate(d['bones'])}; self.J['root'] = (self.J['upperleg01.L'] + self.J['upperleg01.R']) / 2
        k = height / 1.8; off = [i for i, n in enumerate(d['bones']) if n.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'meta'))]; trunk = 1 - np.where(np.isin(d['wi'], off), d['wt'], 0).sum(1).clip(0, 1); front = np.clip(-normals(V, self.faces)[:, 1], 0, 1) ** .5 * trunk; hill = lambda x, z, wx, wz: np.exp(-((V[:, 0] - x * k) / (wx * k)) ** 2 / 2 - ((V[:, 2] / height - z) / wz) ** 2 / 2)
        if sex[0] == 'f' and age > 12:                                # the breast that the suit has smoothed away
            much = float(np.interp(age, [12, 18], [.25, 1])) * (1 + .35 * max(weight, 0)); V = V + np.array([0, -1., -.12]) * (front * (hill(.078, .722 - .008 * max(age - 45, 0) / 30, .047, .031) + hill(-.078, .722 - .008 * max(age - 45, 0) / 30, .047, .031)) * .021 * k * much)[:, None]
        if age < 13: V = V + np.array([0, -1., 0]) * (front * hill(0, .60, .075, .050) * .022 * k * float(np.interp(age, [6, 13], [1, .1])))[:, None]     # a child's belly
        m = 1. if sex[0] == 'm' else .7; m *= float(np.interp(age, [8, 18], [.6, 1])) * (1 + .5 * max(muscle, 0)) * (1 - .55 * max(weight, 0)); c = J[2 * d['bones'].index('neck01')]; w = 1 - np.where(np.isin(d['wi'], [i for i, n in enumerate(d['bones']) if n in ('head', 'jaw') or n.startswith('eye')]), d['wt'], 0).sum(1)      # the slope from the neck to the shoulder
        for x in (1, -1): r = (V - (c + np.array([x * .078, .012, -.012]) * k)) / (np.array([.042, .045, .055]) * k); V += (w * np.exp(-(r ** 2).sum(1) / 2) * .021 * k * m)[:, None] * np.array([0, .10, 1.])
        self.V = V
        self.finish(feet)

    def finish(self, feet):
        j = self.J; self.pivot = dict(j)
        for s in SIDES: self.pivot['upperarm02.' + s] = j['upperarm01.' + s]; self.pivot['upperleg02.' + s] = j['upperleg01.' + s]
        self.rest_normals = normals(self.V, self.faces); self.arm = {s: self._arm(s) for s in SIDES}
        if 'marks' not in DATA: reference()
        self.marks = dict(DATA['marks'] or marks(self)); self.face_part = parts(self)
        if feet == 'shoes': self.shoes()
        self.leg = {s: self._leg(s) for s in SIDES}

    def shoes(self):
        """A plain shoe over each foot, the trouser leg falls onto it. The person stands two centimetres higher."""
        names, k = data()['bones'], self.H / 1.8; sole = .020 * k; up = np.array([0, 0, sole]); self.V = self.V + up; J = self.J
        for q in (self.J, self.T, self.pivot):
            for n in q: q[n] = q[n] + up
        F = self.faces
        if 'below' not in DATA: reference()
        low = DATA['below']; Fs, Vs, I, W, n0 = [F[~low]], [self.V], [self.wi], [self.wt], len(self.V); old = np.zeros(n0, bool); old[F[~low]] = True
        #        along the shoe, half width, height, to the inside, sole off the floor
        form = [(.0, .012, .040, 0, .004), (.012, .026, .064, 0, 0), (.05, .034, .084, 0, 0), (.13, .0375, .094, 0, 0), (.21, .038, .098, 0, 0), (.275, .038, .100, 0, 0), (.285, .036, .100, 0, .010), (.36, .035, .098, -.001, .011), (.45, .038, .087, -.001, .009), (.55, .044, .074, 0, .004), (.66, .0495, .062, .001, 0), (.76, .0505, .054, .003, 0), (.85, .047, .049, .006, .001), (.92, .039, .045, .008, .003), (.965, .029, .040, .010, .005), (.99, .017, .034, .011, .008), (1., .007, .027, .012, .011)]
        for s, x in (('.L', 1), ('.R', -1)):
            A = J['foot' + s]; own = np.unique(F[self.face_part == PARTS.index('foot' + s)]); b = self.V[own]; b = b[b[:, 2] < A[2]]; back, tip = b[:, 1].max() + .006 * k, b[:, 1].min() - .016 * k; L = back - tip
            leg = np.array([i for i in own if old[i]]); z = A[2] + .03 * k; q = self.V[leg]; e = self.V[:n0]; ring = e[(np.abs(e[:, 2] - z - .012 * k) < .022 * k) & (np.linalg.norm(e[:, :2] - A[:2], axis=1) < .09 * k)][:, :2]; lo, hi = ring.min(0), ring.max(0); c, h = (lo + hi) / 2, (hi - lo) / 2; o = (q[:, :2] - c) / h; g = np.linalg.norm(o, axis=1, keepdims=True); f = np.clip((z - q[:, 2:]) / (.05 * k), 0, 1); q[:, :2] = np.where(f > 0, c + h * o * ((1 - f) + f * 1.1 / np.maximum(g, .85)), q[:, :2]); self.V[leg] = q
            ball = (back - J['toes' + s][1]) / L; way = unit([.075 * x, -1, 0]); side = np.array([1, .075 * x, 0]); m = np.array([A[0] - way[0] * (back - A[1]), back, 0]); rings, w = [], []
            for at, half, high, shift, lift in form:
                top = high * k - sole; a = np.array([(-.55, 0), (.55, 0), (1.0, 0), (1.05, sole * .5), (1.05, sole), (.99, sole * 1.12), (.96, sole + top * .45), (.72, sole + top * .82), (.25, sole + top), (-.25, sole + top), (-.72, sole + top * .82), (-.96, sole + top * .45), (-.99, sole * 1.12), (-1.05, sole), (-1.05, sole * .5), (-1.0, 0)]) * [half * k, 1]
                a[:, 1] = np.maximum(a[:, 1], lift * k) if lift else a[:, 1]; rings.append(m + way * at * L + side * (a[:, :1] - x * shift * k) + UP * a[:, 1:]); w.append(np.clip((at - ball + .06) / .12, 0, 1))
            n, r = 16, len(rings); ix = lambda i, j: n0 + i * n + j % n; q = [[ix(i, j), ix(i, j + 1), ix(i + 1, j + 1), ix(i + 1, j)] for i in range(r - 1) for j in range(n)]
            for i, turn in ((0, -1), (r - 1, 1)): q += [[ix(i, 1 - c), ix(i, c), ix(i, c + 1), ix(i, -c)][::turn] for c in range(1, 8)]
            P, w = np.concatenate(rings), np.repeat(np.array(w), n); ii = np.zeros((len(P), self.wi.shape[1]), int); ww = np.zeros(ii.shape); ii[:, 0], ii[:, 1] = names.index('foot' + s), names.index('toes' + s); ww[:, 0], ww[:, 1] = 1 - w, w
            Vs.append(P); I.append(ii); W.append(ww); Fs.append(np.array(q)); self.marks['toe' + s] = n0 + (r - 2) * n + 8; self.marks['heel' + s] = n0 + n + 9; n0 += len(P)
        part = self.face_part[~low].copy()
        for s in SIDES: part[part == PARTS.index('foot.' + s)] = PARTS.index('shin.' + s)
        self.face_part = np.concatenate([part] + [np.full(len(f), PARTS.index('foot.' + s)) for f, s in zip(Fs[1:], SIDES)]); self.V, self.faces, self.wi, self.wt = np.concatenate(Vs), np.concatenate(Fs), np.concatenate(I), np.concatenate(W)
        self.skin = np.unique(self.faces); self.rest_normals = normals(self.V, self.faces); self.shod = True

    def sized_head(self, V, J, head):
        """A head a little larger or smaller, from the top of the neck."""
        d = data(); w = np.where(np.isin(d['wi'], [d['bones'].index(b) for b in ('head', 'jaw', 'eye.L', 'eye.R')]), d['wt'], 0).sum(1); J = J.copy()
        c = J[2 * d['bones'].index('head')].copy(); V = V + (V - c) * ((head - 1) * w)[:, None]
        for b in ('head', 'jaw', 'eye.L', 'eye.R'):
            for e in (0, 1): i = 2 * d['bones'].index(b) + e; J[i] = c + (J[i] - c) * head
        return V, J

    def sized_hands(self, V, J, length=None):
        """A hand is as long as the face from the chin to the hairline, at most a little longer."""
        d = data(); names = d['bones']; V, J = V.copy(), J.copy(); face = V[983, 2] - V[5296, 2]
        for s in ('.L', '.R'):
            bs = [i for i, n in enumerate(names) if n.endswith(s) and n.startswith(('wrist', 'meta', 'finger'))]; c = J[2 * names.index('wrist' + s)].copy(); now = np.linalg.norm(J[2 * names.index('finger3-3' + s) + 1] - c); k = (length or min(now, 1.04 * face)) / now
            w = np.where(np.isin(d['wi'], bs), d['wt'], 0).sum(1); V += (V - c) * ((k - 1) * w)[:, None]
            for i in bs: J[2 * i:2 * i + 2] = c + (J[2 * i:2 * i + 2] - c) * k
        return V, J

    def widened(self, V, J, width):
        """Shoulders as wide as told: the arms move out or in, the chest follows as far as the waist."""
        d = data(); k = self.H / 1.8; S = J[2 * d['bones'].index('upperarm01.L')]; W = J[2 * d['bones'].index('spine03')][2]; dx = width / 2 - .055 * k - S[0]; ease = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1))
        arm = [i for i, n in enumerate(d['bones']) if n.startswith(('shoulder01', 'upperarm', 'lowerarm', 'wrist', 'meta', 'finger'))]; w = np.where(np.isin(d['wi'], arm), d['wt'], 0).sum(1); q = ease(np.abs(V[:, 0]) / S[0]) * ease((V[:, 2] - W) / (S[2] - W)) * (V[:, 2] < J[2 * d['bones'].index('head')][2])
        V = V.copy(); J = J.copy(); V[:, 0] += np.sign(V[:, 0]) * dx * np.maximum(w, q * (1 - w) + w)
        for i, n in enumerate(d['bones']):
            if i in arm: J[2 * i:2 * i + 2, 0] += np.sign(J[2 * i, 0]) * dx
            elif n.startswith('clavicle'): J[2 * i + 1, 0] += np.sign(J[2 * i + 1, 0]) * dx
        return V, J

    def patches(self):
        c = self.__dict__
        if '_patches' not in c: c['_patches'] = {k: {s: Patch(self, j + '.' + s, far) for s in SIDES} for k, (j, far) in FLESH.items()}
        return c['_patches']

    def _arm(self, s):
        j = self.J; q = 1 if s == 'L' else -1
        S, E, W = j['upperarm01.' + s], j['lowerarm01.' + s], j['wrist.' + s]; d, f = E - S, W - E
        mid = j['finger3-1.' + s]; g = unit(mid - W); a = j['finger2-1.' + s] - j['finger5-1.' + s]; n = unit(cross(g, a)) * q
        a = unit(cross(n, g)) * q                                  # g fingers, n out of the palm, a towards the thumb
        h = unit(cross(d, f)); neutral = q * h
        n_ = unit(n - (n @ unit(f)) * unit(f)); m_ = unit(neutral - (neutral @ unit(f)) * unit(f))
        pron = np.degrees(np.arctan2(cross(m_, n_) @ unit(f), m_ @ n_)) * q
        return dict(q=q, d=unit(d), f=unit(f), h=h, L1=np.linalg.norm(d), L2=np.linalg.norm(f), g=g, n=n, a=a, pron=pron)

    def _leg(self, s):
        j = self.J; H, K, A = j['upperleg01.' + s], j['lowerleg01.' + s], j['foot.' + s]; d, f = unit(K - H), unit(A - K)
        out = 1 if s == 'L' else -1; front = unit([.09 * out, -1, 0]); h = unit(cross(d, -front))
        F = self.V[self.skin]; F = F[(F[:, 0] * out > 0) & (F[:, 2] < A[2])]; ball = j['toes.' + s]
        return dict(d=d, f=f, h=h, L1=np.linalg.norm(K - H), L2=np.linalg.norm(A - K), up=A[2], front=front, ball=ball - A,
                    heel=F[:, 1].max() - A[1], toe=A[1] - F[:, 1].min())


def normals(V, F):
    q = fast.normals(V, F)
    if q is not None: return q
    n = cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]) if F.shape[1] == 4 else cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3): N[:, k] = sum(np.bincount(F[:, c], n[:, k], len(V)) for c in range(F.shape[1]))
    return unit(N)


def parts(b):
    """Each face belongs to one part of the body (index into PARTS)."""
    d = data(); own = np.zeros((len(d['bones']), len(PARTS)))
    for i, bone in enumerate(d['bones']):
        s = bone[-2:] if bone[-2] == '.' else ''; n = bone[:-2] if s else bone
        p = ('head' if n in ('head', 'jaw', 'eye', 'neck03') else 'neck' if n in ('neck01', 'neck02') else 'torso' if n in ('spine01', 'spine02', 'spine03', 'clavicle')
             else 'hips' if n in ('root', 'pelvis', 'spine05', 'spine04') else
             {'shoulder01': 'upper arm', 'upperarm01': 'upper arm', 'upperarm02': 'upper arm', 'lowerarm01': 'forearm', 'lowerarm02': 'forearm', 'wrist': 'hand',
              'upperleg01': 'thigh', 'upperleg02': 'thigh', 'lowerleg01': 'shin', 'lowerleg02': 'shin', 'foot': 'foot', 'toes': 'foot'}.get(n))
        if p is None: p = 'hand' if n.startswith('meta') else ('thumb', 'index', 'middle', 'ring', 'little')[int(n[6]) - 1]
        own[i, PARTS.index(p + s if p + s in PARTS else p)] = 1
    w = np.einsum('nk,nkp->np', b.wt, own[b.wi]); return w[b.faces].sum(1).argmax(1)


def marks(b):
    """Places on the skin that can be touched or are needed for a face: name -> vertex."""
    V, N, J = b.V, b.rest_normals, b.J; sk = b.skin; P = V[sk]; Nk = N[sk]; out = {}
    size = b.H / 1.8

    def near(name, p, n=None, w=.05):
        c = np.linalg.norm(P - p, axis=1)
        if n is not None: c = c + w * (1 - Nk @ unit(n))
        out[name] = int(sk[c.argmin()])
    ey = (J['eye.L'] + J['eye.R']) / 2; er = np.linalg.norm(J['eye.L'] - J['eye.R'])
    for n, i in dict(crown=int(sk[P[:, 2].argmax()]), hairline=983, forehead=5192, brow=227, chin=5296, **{'nose tip': 294, 'nose bridge': 132, 'nose base': 343, 'mouth': 523, 'upper lip': 455, 'lower lip': 492, 'chin front': 733}).items(): out[n] = i
    chin, m = V[5296], V[523]
    for s in SIDES:
        x = 1 if s == 'L' else -1; e = J['eye.' + s]
        for n, w, up, y in (('mouth corner', .0245, -.0745, None), ('eye inner', .0178, -.0025, None), ('eye outer', .0462, -.0015, None), ('nose wing', .0165, -.047, None)):
            q = np.nonzero((np.hypot(P[:, 0] - x * w, P[:, 2] - ey[2] - up) < .0035) & (P[:, 1] < ey[1] + .02))[0]; out[n + '.' + s] = int(sk[q[P[q, 1].argmin()]])
        q = np.nonzero((np.abs(P[:, 2] - (ey[2] - .3 * er)) < 1.0 * er) & (np.abs(P[:, 1] - J['head'][1]) < .07 * size) & (P[:, 0] * x > 0))[0]
        o = q[(P[q, 0] * x).argmax()]; out['ear.' + s] = int(sk[o]); r = q[np.linalg.norm(P[q] - P[o], axis=1) < .05 * size]; r = r[np.abs(P[r, 0]) > np.abs(P[o, 0]) - .022 * size]
        out['ear top.' + s] = int(sk[r[P[r, 2].argmax()]]); out['ear lobe.' + s] = int(sk[r[P[r, 2].argmin()]])
        near('cheek.' + s, e + [x * .15 * er, -.02, -.75 * er], [x, -1, 0]); near('jaw.' + s, [x * .055 * size, J['head'][1] - .02 * size, (chin[2] + m[2]) / 2], [x, 0, 0])
        near('temple.' + s, e + [x * .5 * er, .02 * size, .5 * er], [x, 0, 0])
        S, E, W = J['upperarm01.' + s], J['lowerarm01.' + s], J['wrist.' + s]; a = b.arm[s]
        near('shoulder.' + s, S + [x * .02 * size, 0, .07 * size], [x * .5, 0, 1]); near('deltoid.' + s, S + [x * .07 * size, 0, -.03 * size], [x, 0, .4])
        near('elbow.' + s, E - unit(a['f'] - a['d']) * .05 * size, -unit(a['f'] - a['d'])); near('upper arm.' + s, (S + E) / 2 + [x * .04, 0, .04], [x, 0, 1])
        near('forearm.' + s, (E + W) / 2 + unit(a['a']) * .04, a['a']); near('back of hand.' + s, (W + J['finger3-1.' + s]) / 2 - a['n'] * .02, -a['n'])
        near('wrist.' + s, W + a['a'] * .03, a['a']); near('palm.' + s, W * .42 + J['finger3-1.' + s] * .58 + a['n'] * .02, a['n'])
        H, K, A = J['upperleg01.' + s], J['lowerleg01.' + s], J['foot.' + s]; w = J['spine04']
        near('hip.' + s, [x * .17 * size, 0, H[2] + .065 * size], [x, 0, .3]); near('waist.' + s, [x * .15 * size, w[1], J['spine03'][2]], [x, 0, 0])
        near('ribs.' + s, [x * .125 * size, w[1] - .10 * size, J['spine02'][2] + .03 * size], [x * .75, -.65, 0]); near('chest.' + s, [x * .09 * size, -.15 * size, (J['spine01'][2] + J['spine02'][2]) / 2 + .06 * size], [0, -1, 0])
        near('shoulder blade.' + s, [x * .08 * size, .15 * size, J['spine01'][2] + .02 * size], [0, 1, 0]); near('buttock.' + s, [x * .08 * size, .15 * size, H[2] - .03 * size], [0, 1, 0])
        near('thigh.' + s, (H + K) / 2 + [0, -.09, 0], [0, -1, 0]); near('outer thigh.' + s, (H + K) / 2 + [x * .09, 0, 0], [x, 0, 0]); near('knee.' + s, K + [0, -.06, 0], [0, -1, 0])
        near('shin.' + s, (K + A) / 2 + [0, -.05, 0], [0, -1, 0]); near('ankle.' + s, A + [x * .04, 0, 0], [x, 0, 0]); near('heel.' + s, [A[0], A[1] + .1, .02], [0, 1, -1]); near('toe.' + s, [A[0] - x * .02, A[1] - .2, .01], [0, -1, 0])
        for i, n in enumerate(('thumb', 'index', 'middle', 'ring', 'little')):
            t = b.T['finger%d-3.' % (i + 1) + s]; k = J['finger%d-3.' % (i + 1) + s]; near(n + ' tip.' + s, t + unit(t - k) * .01); near(n + ' pad.' + s, t * .7 + k * .3 + a['n'] * .008 * (i > 0), None)
    near('nape', J['neck02'] + [0, .07, 0], [0, 1, 0]); near('back of head', J['head'] + [0, .1, ey[2] - J['head'][2]], [0, 1, 0])
    near('belly', [0, -.14 * size, J['spine04'][2]], [0, -1, 0]); near('breastbone', [0, -.12 * size, J['spine01'][2] - .02], [0, -1, 0])
    near('throat', J['neck02'] + [0, -.07, 0], [0, -1, 0]); near('small of back', [0, .12 * size, J['spine04'][2]], [0, 1, 0]); near('back', [0, .14 * size, J['spine01'][2] - .05 * size], [0, 1, 0])
    return out


# ---------------------------------------------------------------- skin
def skin(b, G, P, ix=None):
    """Bones (global turn G, posed pivot P) -> skin. Dual quaternions, so that a bent or turned joint keeps its volume."""
    d = data(); names = d['bones']; I, W = (b.wi, b.wt) if ix is None else (b.wi[ix], b.wt[ix]); V = b.V if ix is None else b.V[ix]
    R = np.array([G[n] for n in names]); piv = np.array([b.pivot[n] for n in names]); t = np.array([P[n] for n in names]) - np.einsum('nij,nj->ni', R, piv)
    q = quat(R); w, v = q[:, :1], q[:, 1:]
    dual = np.concatenate([-.5 * (t * v).sum(1, keepdims=True), .5 * (w * t + cross(t, v))], 1)
    o = fast.skin(V, I, W, q, dual)
    if o is not None: return o
    Q, D = q[I], dual[I]; sgn = np.where((Q * Q[:, :1]).sum(-1, keepdims=True) < 0, -1, 1) * W[..., None]
    Q, D = (Q * sgn).sum(1), (D * sgn).sum(1); k = np.linalg.norm(Q, axis=1, keepdims=True); Q, D = Q / k, D / k
    w, v, dw, dv = Q[:, :1], Q[:, 1:], D[:, :1], D[:, 1:]
    return V + 2 * cross(v, cross(v, V) + w * V) + 2 * (w * dv - dw * v + cross(v, dv))


def natural(d, chest, q=0):
    """How far the upper arm is turned out (degrees) when nobody forces it: a little in when it hangs, out when it is raised to the side, in when it goes in front of the chest. q: 1 left, -1 right."""
    up = np.interp(np.degrees(np.arccos(np.clip(-(d * chest[:, 2]).sum(-1), -1, 1))), [0, 90, 180], [-22, 30, 125])
    if not q: return up
    fr, lat = -(d * chest[:, 1]).sum(-1), q * (d * chest[:, 0]).sum(-1); return up + np.interp(np.degrees(np.arctan2(fr, lat)), [-90, 0, 90, 135, 180], [0, 0, -40, -85, -110]) * np.clip(np.hypot(fr, lat) / .7, 0, 1) ** 2


def complete(b, G, P):
    """The helping bones: they take a share of the turn of their neighbour, as muscles do."""
    G, P = dict(G), dict(P)
    for s in SIDES:
        e = '.' + s; a, l = b.arm[s], b.leg[s]
        C, U, F, Hd = G['clavicle' + e], G['upperarm02' + e], G['lowerarm01' + e], G['wrist' + e]
        rel = C.T @ U; tw = float(twist_of(rel, a['d'])); swing = rel @ rot(a['d'], -tw); usual = -a['q'] * float(natural(U @ a['d'], G['spine01'], a['q'] if hasattr(b, 'goal') else 0)); swing = swing @ rot(a['d'], usual); tw = (tw - usual + 180) % 360 - 180
        G['shoulder01' + e] = C @ part_way(swing, .45); P['shoulder01' + e] = P['clavicle' + e] + C @ (b.J['shoulder01' + e] - b.J['clavicle' + e])
        G['upperarm01' + e] = C @ swing @ rot(a['d'], tw * .5); P['upperarm01' + e] = P['upperarm02' + e]
        tw = float(twist_of(F.T @ Hd, a['f']))
        G['lowerarm02' + e] = F @ rot(a['f'], tw * .75); P['lowerarm02' + e] = P['lowerarm01' + e] + F @ (b.J['lowerarm02' + e] - b.J['lowerarm01' + e])
        G['lowerarm01' + e] = F @ rot(a['f'], tw * .25)
        G['pelvis' + e] = G['root']; P['pelvis' + e] = P['root'] + G['root'] @ (b.J['pelvis' + e] - b.J['root'])
        T = G['upperleg02' + e]; rel = G['root'].T @ T; tw = float(twist_of(rel, l['d'])); swing = rel @ rot(l['d'], -tw)
        G['upperleg01' + e] = G['root'] @ part_way(swing, .8) @ rot(l['d'], tw * .5); P['upperleg01' + e] = P['upperleg02' + e]
        K = G['lowerleg01' + e]; tw = float(twist_of(K.T @ G['foot' + e], l['f']))
        G['lowerleg02' + e] = K @ rot(l['f'], tw * .4); P['lowerleg02' + e] = P['lowerleg01' + e] + K @ (b.J['lowerleg02' + e] - b.J['lowerleg01' + e])
    return G, P


def corrected(b, G, P):
    """Skin with the forms that bones alone do not give: soft folds instead of dents, the point of the elbow, the kneecap, a tensed upper arm."""
    V = skin(b, G, P); c = b.__dict__
    if 'soft' not in c:
        F = b.faces; no = [i for i, x in enumerate(data()['bones']) if x.startswith(('finger', 'meta', 'wrist', 'head', 'jaw', 'eye', 'neck', 'toes', 'foot'))]
        off = np.where(np.isin(b.wi, no), b.wt, 0).sum(1); w = np.clip((1 - (b.wt ** 2).sum(1)) * 3.2, 0, 1) * (off < .02); w = smooth(np.repeat(w[:, None], 3, 1), F, 6)[:, :1] * (off < .02)[:, None]
        R0 = smooth(b.V, F, 12); c['soft'] = w, np.einsum('nji,nj->ni', frames(R0, F), b.V - R0)
    w, delta = c['soft']; X = smooth(V, b.faces, 12); V = V + w * (X + np.einsum('nij,nj->ni', frames(X, b.faces), delta) - V); k = b.H / 1.8

    def push(at, way, how_far, wide):
        r2 = ((b.V - at) ** 2).sum(1); m = r2 < (3 * wide) ** 2; V[m] += np.exp(-r2[m] / (2 * wide ** 2))[:, None] * how_far * way
    for s in SIDES:
        e = '.' + s; a, l = b.arm[s], b.leg[s]; d, f = G['upperarm02' + e] @ a['d'], G['lowerarm01' + e] @ a['f']; bend = float(angle(d, f)); out = unit(d - f)
        if hasattr(b, 'goal'):                                        # a raised arm: the muscle over the shoulder draws together
            up = float(angle(d, -G['spine01'][:, 2])); C = G['clavicle' + e]; o = 1 if s == 'L' else -1
            if up > 40: q = min(1, (up - 40) / 60) * float(np.interp(o * (d @ G['spine01'][:, 0]), [-.35, .35], [0, 1])); push(b.V[b.marks['deltoid' + e]], unit(G['shoulder01' + e] @ np.array([o * .8, 0, .6])), .013 * k * q, .036 * k)
        if bend > 25: q = min(1, (bend - 25) / 100); push(b.V[b.marks['elbow' + e]], out, .013 * k * q, .022 * k); push((b.J['upperarm01' + e] * .45 + b.J['lowerarm01' + e] * .55) + unit(a['f'] - (a['f'] @ a['d']) * a['d']) * .04 * k, unit(f - (f @ d) * d), .008 * k * q, .04 * k)
        d, f = G['upperleg02' + e] @ l['d'], G['lowerleg01' + e] @ l['f']; bend = float(angle(d, f))
        if bend > 30: q = min(1, (bend - 30) / 90); push(b.V[b.marks['knee' + e]], unit(d - f), .009 * k * q, .032 * k)
    if hasattr(b, 'goal'):                                            # a finished body keeps its flesh
        if 'kept' not in c: c['kept'] = [t.soft(b, n) for n, q in b.patches().items() if n in BONY for t in q.values()]
        for t in c['kept']: t.keep(V, .02 * k)
    return V


# ---------------------------------------------------------------- flesh around a joint: as much of it bent as straight
#         joint, how far around it (metres on a body of 1.80)
FLESH = {'knee': ('lowerleg01', .135), 'elbow': ('lowerarm01', .105), 'hip': ('upperleg01', .200), 'shoulder': ('upperarm01', .150), 'wrist': ('wrist', .062), 'ankle': ('foot', .095)}
BONY = {'knee': ('knee', 'shin'), 'elbow': ('elbow',), 'hip': (), 'shoulder': ('deltoid', 'shoulder'), 'wrist': (), 'ankle': ()}


class Patch:
    """The flesh around a joint: its faces and the lids over its open ends."""

    def __init__(self, b, joint, far):
        F = b.faces; c = b.V[F].mean(1); near = np.linalg.norm(c - b.J[joint], axis=1) < far * b.H / 1.8; side = joint[-1]; arm = np.isin(b.face_part, [i for i, n in enumerate(PARTS) if n.endswith('.' + ('R' if side == 'L' else 'L')) or (joint.startswith(('wrist', 'lowerarm')) and n in ('hips', 'torso')) or (joint.startswith(('upperleg', 'lowerleg', 'foot')) and n.split('.')[0] in ('upper arm', 'forearm', 'hand', 'thumb', 'index', 'middle', 'ring', 'little')) or (joint.startswith('upperarm') and n.startswith(('thigh', 'hips')))]); f = F[near & ~arm]; self.F = f
        e = np.concatenate([f[:, [i, (i + 1) % 4]] for i in range(4)]); n = len(b.V); k = e[:, 0] * n + e[:, 1]; back = e[:, 1] * n + e[:, 0]; self.edge = edge = e[~np.isin(k, back)]; up = {}
        def top(x):
            while up.setdefault(x, x) != x: up[x] = up[up[x]]; x = up[x]
            return x
        for i, j in edge: up[top(i)] = top(j)
        r = np.array([top(i) for i in edge[:, 0]]); self.rings = [edge[r == q] for q in np.unique(r)]; self.at = b.J[joint]; self.name = joint; self.rest = self.volume(b.V)

    def volume(self, V):
        T = np.concatenate([self.F[:, [0, 1, 2]], self.F[:, [0, 2, 3]]]); o = V[self.F[:, 0]].mean(0); A, C, D = (V[T[:, i]] - o for i in range(3)); v = np.einsum('ni,ni->', A, cross(C, D))
        for e in self.rings: m = V[e[:, 0]].mean(0) - o; v += np.einsum('ni,ni->', np.broadcast_to(m, (len(e), 3)), cross(V[e[:, 1]] - o, V[e[:, 0]] - o))
        return v / 6

    def soft(self, b, name):
        """How freely each corner gives way: not at the rim, not where bone lies under the skin."""
        self.ix = ix = np.unique(self.F); far = dict(FLESH.values())[self.name[:-2]] * b.H / 1.8; w = (1 - np.clip(np.linalg.norm(b.V[ix] - self.at, axis=1) / far, 0, 1) ** 2) ** 2
        self.free = w
        for m in BONY[name]: w = w * (1 - .85 * np.exp(-((b.V[ix] - b.V[b.marks[m + self.name[-2:]]]) ** 2).sum(1) / (2 * ((.055 if name == 'shoulder' else .03) * b.H / 1.8) ** 2)))
        self.w = w; self.free = self.free if name == 'shoulder' else w; self.f = np.searchsorted(ix, self.F); return self

    def keep(self, V, limit):
        """Pushes the skin out or in until the volume is that of the straight joint."""
        for _ in range(6):
            miss = self.rest - self.volume(V)
            if abs(miss) < .015 * self.rest: return
            Q = V[self.ix]; f = self.f; free = self.free if miss > 0 else self.w; c = cross(Q[f[:, 2]] - Q[f[:, 0]], Q[f[:, 3]] - Q[f[:, 1]]) / 2; N = np.stack([np.bincount(f.ravel(), np.repeat(c[:, k], 4), len(Q)) for k in range(3)], 1) / 4; area = np.linalg.norm(N, axis=1); h = miss / max(1e-9, (area * free).sum())
            V[self.ix] += (np.clip(h, -limit, limit) * free)[:, None] * N / np.maximum(area, 1e-12)[:, None]


def forward(b, local, root):
    """Local turns (bone -> matrix against its parent) -> global turns and places."""
    G, P = {'root': local['root']}, {'root': np.asarray(root, float)}
    for n in ORDER[1:]:
        p = PARENT[n]; G[n] = G[p] @ local.get(n, np.eye(3)); P[n] = P[p] + G[p] @ (b.pivot[n] - b.pivot[p])
    return G, P


def locals_of(G): return {n: (G[PARENT[n]].T @ G[n] if n != 'root' else G[n]) for n in ORDER}


def heavier(V, F, much, H, sex='m', round_=False):
    """What a heavy person carries: most of it in front on the belly, some on flanks, chest, neck, upper arms and thighs."""
    if much <= 0: return V
    d = data(); N = normals(V, F); z = V[:, 2] / H; hill = lambda c, w: np.exp(-(z - c) ** 2 / (2 * w * w)); on = lambda *k: np.where(np.isin(d['wi'], [i for i, n in enumerate(d['bones']) if n.startswith(k)]), d['wt'], 0).sum(1)
    if sex[0] == 'f': return heavier_woman(V, F, much, H, N, hill, on)
    trunk, front, side = on('spine', 'root', 'pelvis', 'breast'), np.clip(-N[:, 1], 0, 1), np.abs(N[:, 0])
    if round_: push = trunk * (hill(.612, .072) * (.078 * front ** .35 * np.clip(1 - (np.abs(V[:, 0]) / (.125 * H)) ** 2, 0, 1) ** .5 + .034 * side + .012) + hill(.72, .05) * (.026 * front + .014 * side)) + on('neck') * .012 + on('upperarm') * .008 + on('upperleg') * .010 + on('head', 'jaw') * .008 * (hill(.885, .012) * (V[:, 1] < .06) * (1 - front * .6))
    else: push = trunk * (hill(.60, .062) * (.085 * front ** .7 + .034 * side + .012) + hill(.72, .05) * (.030 * front + .014 * side)) + on('neck') * .014 + on('upperarm') * .011 + on('upperleg') * .013 + on('head', 'jaw') * .010 * (hill(.885, .012) * (V[:, 1] < .06) * (1 - front * .6))
    return V + N * (push * much * H / 1.8)[:, None]


def heavier_woman(V, F, much, H, N, hill, on):
    """A heavy woman carries more of it on hips, seat, thighs, breast and upper arms, less high on the belly."""
    trunk, front, back, side = on('spine', 'root', 'pelvis'), np.clip(-N[:, 1], 0, 1), np.clip(N[:, 1], 0, 1), np.abs(N[:, 0])
    push = trunk * (hill(.565, .05) * (.066 * front ** .7 + .022 * side + .010) + hill(.72, .035) * (.030 * front + .012 * side) + hill(.67, .045) * .024 * back) + (trunk + on('upperleg')).clip(0, 1) * hill(.50, .055) * (.004 * side + .030 * back) + on('upperleg') * .012 + on('upperarm') * .012 + on('lowerleg01') * .005 + on('neck') * .008 + on('head', 'jaw') * .007 * hill(.885, .012) * (V[:, 1] < .06)
    return V + N * (push * much * H / 1.8)[:, None]


def plain_suit(V, F):
    """The figure is a mannequin in a close suit: trunk and hips are cloth, without the small forms of the skin."""
    d = data(); own = [i for i, n in enumerate(d['bones']) if n.startswith(('spine', 'root', 'pelvis', 'clavicle', 'upperleg01', 'shoulder01'))]; k = np.where(np.isin(d['wi'], own), d['wt'], 0).sum(1).clip(0, 1)
    k = np.clip((k - .25) / .5, 0, 1)[:, None]; e, n = edges(F, len(V)); n = n[:, None]; V = V.copy()
    for step in range(60):                                            # smooth out and swell again, so that it does not shrink
        L = np.stack([np.bincount(e[:, 0], V[e[:, 1], c], len(V)) + np.bincount(e[:, 1], V[e[:, 0], c], len(V)) for c in range(3)], 1) / n - V; V += k * L * (.55 if step % 2 == 0 else -.575)
    H = np.ptp(V[np.unique(F), 2]); k = np.exp(-(V[:, 0] ** 2 + (V[:, 2] - V[np.unique(F), 2].min() - .568 * H) ** 2) / (2 * (.022 * H) ** 2))[:, None] * (V[:, 1] < 0)[:, None] * k
    for step in range(70): L = np.stack([np.bincount(e[:, 0], V[e[:, 1], c], len(V)) + np.bincount(e[:, 1], V[e[:, 0], c], len(V)) for c in range(3)], 1) / n - V; V += k * L * .7
    return V


# ---------------------------------------------------------------- finer skin (Catmull and Clark), always the same net
NETS = {}


def mark(F): return len(F), zlib.crc32(np.ascontiguousarray(F))         # two nets of the same size are not the same net


def edges(F, n):
    """Pairs of corners, and how many neighbours each corner has."""
    k = ('pairs', mark(F), n)
    if k not in NETS: e = np.unique(np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1), axis=0); NETS[k] = e.astype('i4'), np.maximum(np.bincount(e.ravel(), minlength=n), 1).astype('i4')
    return NETS[k]


def smooth(V, F, rounds, share=.6):
    """Every corner goes a share of the way to the middle of its neighbours."""
    e, n = edges(F, len(V)); q = fast.smooth(V, e, n, rounds, share)
    if q is not None: return q
    for _ in range(rounds): V = V + share * (np.stack([np.bincount(e[:, 0], V[e[:, 1], j], len(V)) + np.bincount(e[:, 1], V[e[:, 0], j], len(V)) for j in range(3)], 1) / n[:, None] - V)
    return V


def frames(X, F):
    """At every corner: out of the skin, along the first side of its faces, and across."""
    N = normals(X, F); t = unit(X[F[:, 1]] - X[F[:, 0]]); T = np.stack([np.bincount(F.ravel(), np.repeat(t[:, j], 4), len(X)) for j in range(3)], 1); T = unit(T - (T * N).sum(1, keepdims=True) * N); return np.stack([N, T, cross(N, T)], -1)


class Net:
    def __init__(self, F, n):
        e = np.sort(np.concatenate([F[:, [i, (i + 1) % 4]] for i in range(4)]), 1); key = e[:, 0] * n + e[:, 1]
        u, inv = np.unique(key, return_inverse=True); m, k = len(F), len(u); self.F, self.n, self.inv = F, n, inv
        self.e = np.stack([u // n, u % n], 1); self.ec = np.bincount(inv, minlength=k); self.val = np.maximum(np.bincount(self.e.ravel(), minlength=n), 1)
        self.fc = np.maximum(np.bincount(F.ravel(), minlength=n), 1); self.border = np.zeros(n, bool); self.border[self.e[self.ec < 2]] = True
        ei = inv.reshape(4, m).T + n; f = np.arange(m) + n + k
        self.faces = np.stack([np.stack([F[:, i], ei[:, i], f, ei[:, (i + 3) % 4]], 1) for i in range(4)], 1).reshape(-1, 4)

    def __call__(self, V):
        q = fast.finer(self, V)
        if q is not None: return q
        F, n = self.F, self.n; fp = V[F].mean(1); k = len(self.e); add = lambda i, w, m: np.stack([np.bincount(i, w[:, c], m) for c in range(3)], 1)
        mid = (V[self.e[:, 0]] + V[self.e[:, 1]]) / 2; fs = add(self.inv, np.tile(fp, (4, 1)), k)
        ep = np.where((self.ec == 2)[:, None], (mid * 2 + fs) / 4, mid)
        Q = add(F.ravel(), np.repeat(fp, 4, 0), n) / self.fc[:, None]; R = (add(self.e[:, 0], mid, n) + add(self.e[:, 1], mid, n)) / self.val[:, None]
        v = self.val[:, None]; new = (Q + 2 * R + (v - 3) * V) / v; new[self.border] = V[self.border]
        return np.concatenate([new, ep, fp])


def nets(F, n, levels):
    out = []
    for _ in range(levels): k = (mark(F), n); net = NETS.get(k) or NETS.setdefault(k, Net(F, n)); out.append(net); F = net.faces; n = net.n + len(net.e) + len(net.F)
    return out, F


def surface(b, levels):
    """Fine triangles of a person, cut cleanly at collar, sleeve, elbow, cuff, waist, groin, knee and hem: triangles, part of each, small shifts that put corners on the cuts."""
    c = b.__dict__.setdefault('fine', {})
    if levels in c: return c[levels]
    ns, F = nets(b.faces, len(b.V), levels); V = b.V
    for n in ns: V = n(V)
    part = np.repeat(b.face_part, 4 ** levels); T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); part = np.concatenate([part, part]); P = {n: i for i, n in enumerate(PARTS)}; J, m, k = b.J, b.marks, b.H / 1.8; shifts = []
    k_ = ('edges', levels, mark(b.faces))
    if k_ not in NETS: q = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); q = np.unique(q[:, 0] * len(V) + q[:, 1]); NETS[k_] = np.stack([q // len(V), q % len(V)], 1)
    e = NETS[k_]; V = V.copy(); done = np.zeros(len(V), bool)

    def cut(A, B_, f):
        """f above 0 belongs to B_."""
        nonlocal part
        use = (part == P[A]) | (part == P[B_]); on = np.zeros(len(V), bool); on[T[use]] = True; f = np.round(f(V), 9); x = e[on[e[:, 0]] & on[e[:, 1]]]; x = x[f[x[:, 0]] * f[x[:, 1]] < 0]; s = np.abs(f[x[:, 0]]) / (np.abs(f[x[:, 0]]) + np.abs(f[x[:, 1]]))
        for q in np.argsort(np.round(np.minimum(s, 1 - s), 6), kind='stable'):     # rounded, so that both sides of a body and every computer decide alike
            i, j = x[q]
            if f[i] * f[j] >= 0: continue
            if (abs(f[i]) > abs(f[j]) and not done[j]) or done[i]: i, j = j, i
            if done[i]: continue
            w = abs(f[i]) / (abs(f[i]) + abs(f[j])); shifts.append((i, j, w)); V[i] += w * (V[j] - V[i]); f[i] = 0; done[i] = True
        g = f[T].sum(1); part = np.where(use, np.where(g > 0, P[B_], P[A]), part)
    plane = lambda c, n: (lambda V: (V - c) @ unit(n))
    ey = (J['eye.L'] + J['eye.R']) / 2; nape = V[m['nape']]; pit = J['clavicle.L'] * [0, 0, 1]; front = V[(np.abs(V[:, 0]) < .01) & (np.abs(V[:, 2] - pit[2] + .004 * k) < .012 * k)]; ch = V[m['chin']]
    n_ = np.array([0, nape[1] - .02 * k, ey[2] - .075 * k]) - (ch + [0, .045 * k, -.012 * k]); cut('neck', 'head', plane(ch + [0, .045 * k, -.012 * k], [0, -n_[2], n_[1]]))
    a_ = np.array([0, front[:, 1].min(), pit[2] + .012 * k]); z_ = np.array([0, nape[1] + .01 * k, J['neck01'][2] + .03 * k]); n_ = z_ - a_; f_ = plane(a_, [0, -n_[2], n_[1]]); cut('torso', 'neck', lambda V: f_(V) - .9 * np.maximum(0, np.abs(V[:, 0]) - .045 * k) ** 2 / (.03 * k))
    hip = J['upperleg01.L'][2]; cut('hips', 'torso', plane([0, 0, hip + .115 * k], UP))
    for s, x in (('.L', 1), ('.R', -1)):
        S_, E, W, H, K, A = (J[n + s] for n in ('upperarm01', 'lowerarm01', 'wrist', 'upperleg01', 'lowerleg01', 'foot')); a, l = b.arm[s[1]], b.leg[s[1]]
        cut('torso', 'upper arm' + s, plane(S_ - [x * .006 * k, 0, 0], [x, .0, .30])); cut('upper arm' + s, 'forearm' + s, plane(E, a['d'] + a['f'])); cut('forearm' + s, 'hand' + s, plane(W - a['f'] * .012 * k, a['f']))

        def groin(V, H=H, x=x):
            w = np.clip((J['root'][1] + .035 * k - V[:, 1]) / (.07 * k), 0, 1); w = w * w * (3 - 2 * w); return np.minimum(H[2] - .085 * k + np.abs(V[:, 0]) * 1.25 * w + .012 * k * (1 - w), H[2] + .06 * k) - V[:, 2]
        cut('hips', 'thigh' + s, groin); cut('thigh' + s, 'shin' + s, plane(K, l['d'] + l['f']))
        if not getattr(b, 'shod', 0): cut('shin' + s, 'foot' + s, plane(A + [0, 0, .035 * k], l['f']))
    i, j, w = (np.array(q) for q in zip(*shifts)); c[levels] = dict(nets=ns, T=T, part=part, i=i, j=j, w=w[:, None]); return c[levels]


def fine(b, V, levels):
    """Posed skin -> fine skin: corners, normals, triangles, part of each triangle."""
    s = surface(b, levels)
    for n in s['nets']: V = n(V)
    V = V.copy(); V[s['i']] += s['w'] * (V[s['j']] - V[s['i']]); return V, normals(V, s['T']), s['T'], s['part']
