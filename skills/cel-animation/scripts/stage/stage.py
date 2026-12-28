"""The stage: real bodies in a room, seen by the camera of a shot and lit by its light. How to use it: Stage.md
    python stage.py SCENE.py [--out FOLDER] [--plain] [--quick]      python stage.py SCENE.py --try [NAME,NAME]      python stage.py names"""
import argparse, json, os, runpy, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.dont_write_bytecode = True
if __name__ == '__main__': sys.path.append(str(HERE.parent)); import right_python; right_python.go()     # little memory, and the Python that has the packages
import turn
if __name__ == '__main__' and not {'-h', '--help', 'names'} & set(sys.argv): turn.take()     # one at a time on this computer, before anything large is loaded. A list of words does not wait
try: import cv2, numpy as np
except ImportError: raise SystemExit('The stage needs numpy and opencv: python -m pip install numpy opencv-python')
import blend, bodies, body as B, fast, limits, plain as R, vocabulary
from pose import Person, SHAPES, plain, key, closest

SIZE = (1600, 900)
OWN_PROPORTIONS = 'warned'                                            # 'refused': a scene that changes a body is not drawn
BEYOND = 'refused'                                                    # a pose that no joint can take: 'refused' (not drawn, the nearest one is told) or 'warned'. A scene with its own body= is only warned
SAID = set(); NEAREST = '--nearest' in sys.argv
FLOOR = 0                                                             # owners: 0 floor, 1.. things, FOLK + 32 * person + part
FOLK = 400                                                            # also in fast.c, stage_blender.py. With 100 things and more a thing had the number of a person, and the stage fell over
# a mannequin in a plain suit: head and hands, shirt, trousers; each in the light and in the shadow (blue, beige, green, violet)
TONES = [(((214, 210, 196), (118, 114, 104)), ((180, 176, 164), (94, 90, 82)), ((146, 142, 132), (70, 66, 60))), (((192, 208, 220), (98, 112, 124)), ((154, 174, 190), (72, 86, 100)), ((122, 140, 156), (52, 62, 74))),
         (((200, 214, 200), (108, 120, 108)), ((168, 182, 168), (84, 96, 84)), ((136, 150, 136), (62, 72, 62))), (((214, 202, 212), (120, 108, 118)), ((184, 170, 182), (94, 82, 92)), ((152, 138, 150), (70, 60, 68)))]
CLOTH = np.array([0 if p.split('.')[0] in ('head', 'neck', 'hand', 'thumb', 'index', 'middle', 'ring', 'little', 'foot') else 1 if p.split('.')[0] in ('torso', 'upper arm', 'forearm') else 2 for p in B.PARTS] + [0] * 32)
JOINTS = {'neck': 'neck01', 'skull on neck': 'head', 'jaw joint': 'jaw', 'spine top': 'spine01', 'spine middle': 'spine03', 'spine bottom': 'spine05', 'hips middle': 'root'}
for _s, _n in (('.L', 'left '), ('.R', 'right ')):
    JOINTS.update({_n + 'collar bone': 'clavicle' + _s, _n + 'shoulder': 'upperarm02' + _s, _n + 'elbow': 'lowerarm01' + _s, _n + 'wrist': 'wrist' + _s, _n + 'hip': 'upperleg02' + _s, _n + 'knee': 'lowerleg01' + _s, _n + 'ankle': 'foot' + _s, _n + 'ball of foot': 'toes' + _s})
    for _i, _f in enumerate(('thumb', 'index', 'middle', 'ring', 'little')):
        for _k in (1, 2, 3): JOINTS[_n + _f + ' %d' % _k] = 'finger%d-%d' % (_i + 1, _k) + _s
BONES = [('hips middle', 'spine bottom'), ('spine bottom', 'spine middle'), ('spine middle', 'spine top'), ('spine top', 'neck'), ('neck', 'skull on neck')]
for _n in ('left ', 'right '):
    BONES += [(a if a in JOINTS else _n + a, _n + c) for a, c in (('spine top', 'collar bone'), ('collar bone', 'shoulder'), ('shoulder', 'elbow'), ('elbow', 'wrist'), ('hips middle', 'hip'), ('hip', 'knee'), ('knee', 'ankle'), ('ankle', 'ball of foot'))]
    for _f in ('thumb', 'index', 'middle', 'ring', 'little'): BONES += [(_n + 'wrist', _n + _f + ' 1'), (_n + _f + ' 1', _n + _f + ' 2'), (_n + _f + ' 2', _n + _f + ' 3')]
HEAD = ['crown', 'hairline', 'brow', 'nose bridge', 'nose tip', 'nose base', 'upper lip', 'mouth', 'lower lip', 'chin front', 'chin', 'nape', 'back of head'] + [a + n + s for a in ('left ', 'right ') for n in ('eye outer', 'eye inner', 'nose wing', 'mouth corner', 'ear', 'ear top', 'ear lobe', 'cheek', 'jaw', 'temple') for s in ('',)]


# ---------------------------------------------------------------- the room
def direction(light):
    """'left front', height 40: the sun stands to the left of the picture, on the camera's side, 40 degrees high."""
    light = dict(light or dict(sun='left front')); s = light.get('sun')
    if isinstance(s, str):
        v = np.array([('right' in s) - 1. * ('left' in s), 1. * ('back' in s) - ('front' in s), 0]); a = np.radians(light.get('height', 45))
        v = v / (np.linalg.norm(v) or 1) * np.cos(a) - np.array([0, 0, -np.sin(a)]); light['sun'] = tuple(-v if np.any(v[:2]) else (0, .001, -1))
    return light


def thing(t):
    """Corners and faces of a box, a cylinder or a plane; also what is needed to know whether a point is inside."""
    at = np.array(list(t.get('at', (0, 0))) + [0.] * (3 - len(t.get('at', (0, 0)))), float); Rz = B.Z(t.get('turn', 0)) @ B.Y(t.get('tip', 0))
    if 'box' in t:
        w, d, h = np.array(t['box'], float); P = np.array([[x * w / 2, y * d / 2, z * h] for z in (0, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        F = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]; kind = ('box', (w, d, h))
    elif 'cylinder' in t:
        dia, L = t['cylinder']; al = t.get('along', (0, 0, 1)); al = B.unit({'up': (0, 0, 1), 'right': (1, 0, 0), 'left': (1, 0, 0), 'forward': (0, 1, 0), 'back': (0, 1, 0)}[al] if isinstance(al, str) else al); a = np.arange(48) * 2 * np.pi / 48; c = np.stack([np.cos(a), np.sin(a)], 1) * dia / 2
        P = np.concatenate([np.c_[c, np.zeros(48)], np.c_[c, np.full(48, L)]]); F = [[i, (i + 1) % 48, (i + 1) % 48 + 48, i + 48] for i in range(48)] + [list(range(47, -1, -1)), list(range(48, 96))]
        s = B.unit(np.cross(al, [0, 1, 0] if abs(al[1]) < .9 else [1, 0, 0])); Rz = np.stack([s, np.cross(al, s), al], 1); kind = ('cylinder', (dia, L))
    else:
        w, h = t['plane']; up = t.get('flat'); P = np.array([[-w / 2, 0, 0], [w / 2, 0, 0], [w / 2, 0, h], [-w / 2, 0, h]]) if not up else np.array([[-w / 2, -h / 2, 0], [w / 2, -h / 2, 0], [w / 2, h / 2, 0], [-w / 2, h / 2, 0]])
        F = [[0, 1, 2, 3]]; kind = ('plane', (w, h))
    return dict(P=P @ Rz.T + at, F=F, kind=kind, R=Rz, at=at, name=t.get('name', kind[0]))


def inside(th, Q):
    """How deep points are inside a thing (metres, 0 outside)."""
    q = (Q - th['at']) @ th['R']; k, s = th['kind']
    if k == 'box': return np.minimum.reduce([s[0] / 2 - np.abs(q[:, 0]), s[1] / 2 - np.abs(q[:, 1]), q[:, 2], s[2] - q[:, 2]]).clip(0)
    if k == 'cylinder': return np.minimum.reduce([s[0] / 2 - np.hypot(q[:, 0], q[:, 1]), q[:, 2], s[1] - q[:, 2]]).clip(0)
    return np.zeros(len(Q))


def holds_lamp(t, light):
    """Is this small thing the lamp itself, its shade or its foot? The light comes out of it, so it throws no shadow: else the whole room is dark."""
    if 'lamp' not in light or t['kind'][0] == 'plane' or max(t['kind'][1]) > .8: return False
    q = (np.array(light['lamp'], float) - t['at']) @ t['R']; k, s = t['kind']
    far = np.array([*(np.abs(q[:2]) - np.array(s[:2]) / 2), -q[2], q[2] - s[2]]) if k == 'box' else np.array([np.hypot(*q[:2]) - s[0] / 2, -q[2], q[2] - s[1]]); return bool(far.max() < .10)


class Scene:
    def __init__(self, d, cast, folder='.'):
        self.d, self.cast = d, cast; self.things = [thing(t) for t in d.get('things', [])]; self.light = direction(d.get('light')); self.size = tuple(d.get('size', SIZE)); self.folder = folder; self.words = vocabulary.check(d)
        if len(self.things) >= FOLK: raise SystemExit('%d things: the stage knows at most %d. Put what stands together into one box.' % (len(self.things), FOLK - 1))
        names = []; self.specs = []
        for p in d.get('people', []):
            n = p.get('name', p.get('who', 'person'));
            while n in names: n += ' too'
            names.append(n); self.specs.append(p)
        self.names, self.people = names, {}

    def who(self, sp):
        """The name in the cast file. An older scene that carries the measures of a person (`was` in the cast file) means that person."""
        own = {k: v for k, v in sp.get('body', {}).items() if k not in ('feet', 'locked')}
        return next((n for n, e in self.cast.items() if own and own in (e, e.get('was'))), None) or sp.get('who', 'man')

    def body(self, sp):
        """A finished body. Only who stands there can be chosen; a scene with its own proportions still gets its old body today, with a warning."""
        own = sp.get('body', {}); feet = {k: v for k, v in own.items() if k == 'feet'}; who = self.who(sp)
        if own and own.keys() - {'feet'} and who != sp.get('who', 'man') or own and own in (self.cast.get(who), (self.cast.get(who) or {}).get('was')): own = feet; who in SAID or print('%s has the true body of the cast file now; write who=%r and leave body= out' % (who, who)); SAID.add(who)
        if who not in self.cast and who not in bodies.TYPES: raise SystemExit('Nobody is called "%s". Known: %s.' % (who, ', '.join(list(self.cast) + list(bodies.TYPES))))
        old = bool(set(own) - {'feet', 'locked'}) and not own.get('locked'); shape = dict(self.cast.get(who) or bodies.TYPES.get(who)); why = 'the scene gives %s its own %s' % (who, ', '.join(sorted(set(own) - {'feet'})))
        if not old:
            try: shape = dict(bodies.person(who, shape) if not own.get('locked') else own, locked=True, **feet)
            except ValueError as e: old, why = True, str(e)
        if old:
            if OWN_PROPORTIONS == 'refused': raise SystemExit('NOT DRAWN: %s. %s' % (why.rstrip('.'), bodies.WHERE))
            if why not in SAID: SAID.add(why); print('OLD BODY, only today: %s. %s' % (why.rstrip('.'), bodies.WHERE))
            shape = dict((None if who in B.TYPES else self.cast.get(who)) or dict(like=who if who in B.TYPES else 'man', head=1.05 if who in ('boy', 'girl') else 1.)); shape.update(own); shape.pop('film_head', None) if not SOLID else None
        if SOLID and shape.get('film_head', 1) != 1: shape['head'] = shape.get('head', 1.) * shape.pop('film_head')      # the drawing is made from this body: then the larger head is part of it, not a line over it
        k = json.dumps(shape, sort_keys=True); return BODIES.setdefault(k, None) or BODIES.__setitem__(k, B.ready(**shape)) or BODIES[k]

    def build(self, specs=None):
        specs = specs or self.specs; bodies = [self.body(s) for s in specs]; cam = self.d.get('camera', {}); at = cam.get('at', (0, -5, 1.5)); at = at if not isinstance(at[0], str) else None
        needs = lambda s: any(isinstance(v, dict) and any(isinstance(x, (tuple, list)) and len(x) == 2 and isinstance(x[0], str) for x in v.values()) for v in s.values()) or isinstance(s.get('look', 0), (tuple, list)) and isinstance(s['look'][0], str)

        def loose(s): return {k: ({a: c for a, c in v.items() if not (isinstance(c, (tuple, list)) and len(c) == 2 and isinstance(c[0], str))} if isinstance(v, dict) else v) for k, v in s.items() if not (k == 'look' and needs({'look': v}))}
        people = {n: Person(b, loose(s) if needs(s) else s, camera=at) for n, b, s in zip(self.names, bodies, specs)}
        for _ in (0, 1):                                              # twice, for two people who touch each other
            for n, b, s in zip(self.names, bodies, specs):
                if needs(s): people[n] = Person(b, s, others=people, camera=at)
        self.people = people; return people

    def alone(self, i, spec):
        """Only this person in another pose, everybody else as they stand: a search asks this up to ten times."""
        n = self.names[i]; return Person(self.body(spec), spec, others={k: p for k, p in self.people.items() if k != n}, camera=self.eye())

    def eye(self): at = self.d.get('camera', {}).get('at', (0, -5, 1.5)); return at if not isinstance(at[0], str) else None

    def look(self):
        c = dict(self.d.get('camera', {})); at, to = c.pop('at', (0, -5, 1.5)), c.pop('to', None)

        def place(p):
            if isinstance(p, (tuple, list)) and isinstance(p[0], str): return self.people[p[0]].touch(p[1])[0]
            return p
        if to is None: P = np.concatenate([p.mesh()[p.b.skin] for p in self.people.values()]); to = (P.min(0) + P.max(0)) / 2
        return R.camera(place(at), place(to), c.pop('size', self.size), **{k: v for k, v in c.items() if k in vocabulary.LEVELS['camera']})

    def geometry(self, levels=None, cam=None, tall=500):
        """All triangles: corners, normals, owner of each."""
        V, N, T, O, n = [], [], [], [], 0; self.skins = {}; caster = []

        def add(v, nn, t, o, cast=True):
            nonlocal n
            V.append(v); N.append(nn); T.append(t + n); O.append(np.broadcast_to(o, len(t))); caster.append(np.arange(n, n + len(v)) if cast else np.zeros(0, int)); n += len(v)
        for i, (name, p) in enumerate(self.people.items()):
            v = p.mesh(); self.skins[name] = v; lv = levels
            if lv is None: q = R.project(cam, v[p.b.skin]); q = q[q[:, 2] > .1]; lv = 2 if len(q) and np.ptp(q[:, 1]) > tall else 1
            v, nn, f, part = B.fine(p.b, v, lv); add(v, nn, f, FOLK + 32 * i + part)
        for i, t in enumerate(self.things):
            for f in t['F']:
                q = t['P'][f]; nn = B.unit(np.cross(q[1] - q[0], q[2] - q[0])); k = len(f); add(q, np.tile(nn, (k, 1)), np.array([[0, a, a + 1] for a in range(1, k - 1)]), 1 + i, (t['kind'][0] != 'plane' or not self.d.get('open walls')) and not holds_lamp(t, self.light))
        f = 4000.; add(np.array([[-f, -f, 0], [f, -f, 0], [f, f, 0], [-f, f, 0]]), np.tile(B.UP, (4, 1)), np.array([[0, 1, 2], [0, 2, 3]]), FLOOR, False)
        return np.concatenate(V), np.concatenate(N), np.concatenate(T), np.concatenate(O), np.concatenate(caster)


BODIES = {}


def shoot(cams, light, geo, blender=None, shadows=True):
    """light None: only who and how far."""
    V, N, T, O, caster = geo
    if light is None or not os.environ.get('STAGE_BLENDER'):                           # the fast pictures, with and without --plain
        out = fast.shoot(cams, light, geo, shadows)
        if out: return out
    if light is None: light, shadows, blender = dict(sun=(0, 1, -1)), False, None
    if blender:
        with turn.held(): out = blend.shoot(blender, cams, light, geo, shadows)
        if out: return out
    out = []
    for c in cams:
        o = R.shoot(c, light, V, N, T, caster, shadows); t = o.pop('tri'); o['owner'] = np.where(t >= 0, O[t.clip(0)], -1).astype('i2'); out.append(o)
    return out


# ---------------------------------------------------------------- lines out of pictures
def lines(mask, scale, at=(0, 0), least=8):
    """The edge of a shape as smooth closed lines of points in the picture. at: where the corner of the mask lies in it."""
    m = cv2.copyMakeBorder(mask.astype('u1'), 1, 1, 1, 1, cv2.BORDER_CONSTANT); cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); out = []
    for c in cs:
        if abs(cv2.contourArea(c)) < least * scale * scale: continue
        out.append(tidy(c[:, 0].astype(float) + (at[0] - .5, at[1] - .5), scale))
    return sorted(out, key=len, reverse=True)


def tidy(p, scale, closed=True):
    k = np.array([1, 4, 6, 4, 1.]) / 16; n = len(p)
    if n > 8:
        q = np.concatenate([p[-2:], p, p[:2]]) if closed else np.concatenate([p[:1], p[:1], p, p[-1:], p[-1:]]); p = np.stack([np.convolve(q[:, i], k, 'valid') for i in (0, 1)], 1)
    a = cv2.approxPolyDP((p / scale).astype('f4')[:, None], .3, closed)[:, 0]; return [[round(float(x), 1), round(float(y), 1)] for x, y in a]


def shadow_edges(shade, whole, scale, at=(0, 0)):
    """Only the line between light and shadow, without the outline of the part."""
    edge = cv2.erode(cv2.copyMakeBorder(whole.astype('u1'), 1, 1, 1, 1, cv2.BORDER_CONSTANT), np.ones((3, 3)))[1:-1, 1:-1]; m = cv2.copyMakeBorder((shade & whole).astype('u1'), 1, 1, 1, 1, cv2.BORDER_CONSTANT); out = []
    for c in cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        p, q = c[:, 0] - 1, np.array(at) + .5; free = edge[p[:, 1].clip(0, edge.shape[0] - 1), p[:, 0].clip(0, edge.shape[1] - 1)] > 0
        if free.all(): out.append(tidy(p + q, scale)); continue
        if not free.any(): continue
        s = int(np.argmin(free)); p, free = np.roll(p, -s, 0), np.roll(free, -s); i = 0
        while i < len(p):
            if free[i]:
                j = i
                while j < len(p) and free[j]: j += 1
                if j - i > 5 * scale: out.append(tidy(p[i:j] + q, scale, False))
                i = j
            else: i += 1
    return sorted(out, key=len, reverse=True)


def dark(buf, edge=.12):
    """In shadow: turned away from the light, or something stands in between. On the floor only what is cast."""
    if ('dark', edge) not in buf: buf['dark', edge] = buf['lit'] < np.where(buf['owner'] == FLOOR, np.float32(.003), np.float32(edge))
    return buf['dark', edge]


def regions(buf, K):
    """For every owner (row owner + 1) its box in the picture and how many points it has: x0, y0, x1, y1, points. So that nobody searches the whole picture for one finger."""
    if ('box', K) not in buf:
        o = buf['owner']; q = fast.boxes(o, K)
        if q is None:
            q = np.tile(np.array([o.shape[1], o.shape[0], -1, -1, 0], 'i4'), (K, 1))
            for v in np.unique(o): m = o == v; x, y = np.nonzero(m.any(0))[0], np.nonzero(m.any(1))[0]; q[v + 1] = x[0], y[0], x[-1], y[-1], m.sum()
        buf['box', K] = q
    return buf['box', K]


def numbers(sc, cam, buf, scale, edge=.12, light=True):
    """Everything that can be measured in the picture. light=False: without shadows."""
    box = regions(buf, FOLK + 1 + 32 * max(1, len(sc.names)))

    def cut(a, z):
        """The part of the picture in which owners a to z lie: owners, shadow, its corner."""
        q = box[a + 1:z + 2]; x0, y0, x1, y1 = q[:, 0].min(), q[:, 1].min(), q[:, 2].max() + 1, q[:, 3].max() + 1; return (owner[y0:y1, x0:x1], shade[y0:y1, x0:x1], (int(x0), int(y0))) if q[:, 4].any() else (owner[:1, :1], shade[:1, :1], (0, 0))
    owner, far, lit = buf['owner'], buf['far'], buf['lit']; H, W = owner.shape; shade = dark(buf, edge); out = {}; r1 = lambda a: [round(float(x), 1) for x in a[:2]] + [round(float(a[2]), 3)]

    def seen(q, slack, ids):
        x, y = int(q[0] * scale), int(q[1] * scale)
        if not (0 <= x < W and 0 <= y < H) or q[2] < .05: return 'outside the picture'
        if far[y, x] > q[2] - slack: return True
        o = owner[y, x]; return 'behind ' + name(sc, o)
    for i, (n, p) in enumerate(sc.people.items()):
        V = sc.skins[n]; base = FOLK + 32 * i; e = {'who': sc.specs[i].get('who'), 'joints': {}, 'head': {}, 'parts': {}}
        for j, bone in JOINTS.items(): q = R.project(cam, p.P[bone]) ; e['joints'][j] = r1(q)
        for s, sn in (('.L', 'left '), ('.R', 'right ')):
            for f in ('thumb', 'index', 'middle', 'ring', 'little'): e['joints'][sn + f + ' tip'] = r1(R.project(cam, V[p.b.marks[f + ' tip' + s]]))
            e['joints'][sn + 'toe'] = r1(R.project(cam, V[p.b.marks['toe' + s]]))
            e['joints'][sn + 'eye'] = r1(R.project(cam, p.P['eye' + s]))
        e['joints hidden'] = {j: v for j, bone in JOINTS.items() for v in [seen(R.project(cam, p.P[bone]), .13, base)] if v is not True}
        q = {m: R.project(cam, V[p.b.marks[key(m)]]) for m in HEAD}; e['head'] = {m: r1(v) for m, v in q.items()}; e['head hidden'] = [m for m, v in q.items() if seen(v, .012, base) is not True]
        G = p.G['head']; f = np.array([G @ [0, -1, 0]] * 1)[0]; f = np.array([f @ cam['right'], f @ cam['up'], -f @ cam['fwd']]); u = G @ [0, 0, 1.]
        e['head turned from the camera'] = dict(to_picture_right=round(float(np.degrees(np.arctan2(f[0], f[2]))), 1), up=round(float(np.degrees(np.arcsin(f[1]))), 1), tilted_to_picture_right=round(float(np.degrees(np.arctan2(u @ cam['right'], u @ cam['up']))), 1))
        px = lambda a, b: round(float(np.hypot(*(a - b)[:2])), 1); size = lambda z: cam['f'] / (1 if cam['ortho'] else max(z, .05)); w = {}
        e['sizes'] = {'head height': px(q['crown'], q['chin']), 'head height, unforeshortened': round(float(np.linalg.norm(V[p.b.marks['crown']] - V[p.b.marks['chin']])) * size(q['nose tip'][2]), 1)}
        for s, sn in (('.L', 'left '), ('.R', 'right ')):
            a, t = R.project(cam, p.P['wrist' + s]), R.project(cam, V[p.b.marks['middle tip' + s]]); L = np.linalg.norm(p.b.V[p.b.marks['middle tip' + s]] - p.b.J['wrist' + s])
            e['sizes'][sn + 'hand length'] = px(a, t); e['sizes'][sn + 'hand length, flat to the camera'] = round(float(L * size(a[2])), 1)
        e['hands in the room'] = {sn + 'hand': hand_frame(p, s[1:]) for s, sn in (('.L', 'left '), ('.R', 'right '))}; e['joints in the room'] = {j: [round(float(x), 4) for x in p.P[b]] for j, b in JOINTS.items()}
        h = film_head(sc, n, cam)
        if h: e['film_head'] = h
        O, sh, at = cut(base, base + 31); mine = (O >= base) & (O < base + 32); e['outline'] = lines(mine, scale, at); e.update(shadow=lines(mine & sh, scale, at)) if light else None
        for k, part in enumerate(B.PARTS):
            if box[base + k + 1, 4] < 12 * scale * scale: continue
            O, sh, at = cut(base + k, base + k); m = O == base + k; e['parts'][plain(part)] = dict(outline=lines(m, scale, at), **(dict(shadow=lines(m & sh, scale, at), shadow_edge=shadow_edges(sh & m, m, scale, at)) if light else dict(shadow=[])))
        e['angles'] = {('left ' if a[-1] == 'L' else 'right ') + a[:-2] if a[-2] == '.' else a: {k: round(float(v)) for k, v in d.items()} for a, d in p.angles.items()}
        if not light: [e.pop(k) for k in ('outline', 'angles', 'head hidden')]     # the small file has only what a drawing is made from
        out[n] = e
    th = {}
    for i, t in enumerate(sc.things):
        O, sh, at = cut(i + 1, i + 1); m = O == i + 1
        if box[i + 2, 4] > 30: th[t['name']] = dict(outline=lines(m, scale, at), **(dict(shadow=lines(m & sh, scale, at)) if light else {}), corners=[r1(x) for x in R.project(cam, t['P'])] if len(t['P']) <= 8 else [])
    O, sh, at = cut(FLOOR, FLOOR); return dict(people=out, things=th, **(dict(floor=dict(cast_shadow=lines((O == FLOOR) & sh, scale, at))) if light else {}), in_front=fronts(sc, owner, far, scale))


SOLID = False                                                         # chart.py sets it: the people are drawn in ink from the body itself, so film_head makes the head of the body larger. False: the true body, and film_head is an outline over it for somebody who draws by hand


def film_head(sc, n, cam):
    """The larger head of a film as a line over the true one. It grows round the joint of skull and neck (a finger's breadth under the hole of the ear), so the chin comes down and the neck stays in proportion. None when the person has none."""
    memo = sc.__dict__.setdefault('heads', {}); w = n, cam['W'], cam['f']
    if w not in memo: memo[w] = film_head_(sc, n, cam)
    return memo[w]


def film_head_(sc, n, cam):
    sp = sc.specs[sc.names.index(n)]; k = sp.get('film_head') or (sc.cast.get(sc.who(sp)) or {}).get('film_head')
    if not k or k == 1 or SOLID: return None
    p = sc.people[n]; b = p.b; G = p.G['head']; mid = p.P['head'] + G @ [0, 0, .027 * b.H / 1.7]; far = lambda v: mid + k * (v - mid); V = far(sc.skins[n]); F = b.faces[b.face_part == B.PARTS.index('head')]; q = R.project(cam, V)
    if (q[F][..., 2] < .05).any(): return None
    m = np.zeros((cam['H'], cam['W']), 'u1'); cv2.fillPoly(m, list(np.round(q[F][..., :2]).astype('i4')), 1)
    # the axis on which a drawn head turns: through the middle of the skull, from the height of the chin (foot) to that of the crown (top)
    H = b.V[np.unique(F)]; axis = [np.array([0, (H[:, 1].min() + H[:, 1].max()) / 2, b.V[b.marks[m]][2]]) for m in ('crown', 'chin')]; axis.append((axis[0] + axis[1]) / 2)
    c = R.project(cam, np.stack([V[b.marks['crown']], V[b.marks['chin']]] + [far(p.P['head'] + G @ (v - b.J['head'])) for v in axis])); xy = lambda p: [round(float(x), 3) for x in p]
    return dict(size=k, crown=xy(c[0]), chin=xy(c[1]), top=xy(c[2]), foot=xy(c[3]), height=round(k * (axis[0] - axis[1])[2] * cam['f'] / (1 if cam['ortho'] else max(float(c[4, 2]), .05)), 1), outline=lines(m > 0, 1))


def draw_film_heads(sc, cam, im, scale):
    for n in sc.people:
        h = film_head(sc, n, cam)
        for l in (h or {}).get('outline', [])[:1]: cv2.polylines(im, [np.round(np.array(l) * scale).astype('i4')], True, (0, 120, 255), 1, cv2.LINE_AA)


def hand_frame(p, s):
    """Where the hand goes, in the room: for somebody who puts a better hand there. Metres; directions have the length 1."""
    a, W, G = p.b.arm[s], p.P['wrist.' + s], p.G['wrist.' + s]; r = lambda v: [round(float(x), 5) for x in v]; m = p.b.marks['middle tip.' + s]; h = p.s['hand.' + s]
    return dict(wrist=r(W), forearm=r(B.unit(W - p.P['lowerarm01.' + s])), palm=r(G @ a['n']), fingers=r(G @ a['g']), thumb_side=r(G @ a['a']), length=round(float(np.linalg.norm(p.b.V[m] - p.b.J['wrist.' + s])), 4),
                shape=h.get('shape', 'relaxed') if not h.get('hold') else 'hold', **(dict(hold=h['hold'], middle_of_the_thing=r(W + G @ p.fingers_of[s][2]['grip'])) if h.get('hold') else {}))


def name(sc, o):
    if o < 0: return 'nothing'
    if o == FLOOR: return 'the floor'
    if o < FOLK: return sc.things[o - 1]['name']
    return sc.names[(o - FOLK) // 32] + "'s " + plain(B.PARTS[(o - FOLK) % 32])


def fronts(sc, owner, far, scale):
    """Who covers whom: [front, behind, length of their common edge in the picture]."""
    count = {}; K = max(1, int(owner.max()) + 1); q = fast.fronts(owner, far, K)
    if q is not None:
        for tab in q:
            for x, y in zip(*np.nonzero(tab)): k = int(x) * 4096 + int(y); count[k] = count.get(k, 0) + int(tab[x, y])
    for a, b, fa, fb in () if q is not None else ((owner[:, 1:], owner[:, :-1], far[:, 1:], far[:, :-1]), (owner[1:], owner[:-1], far[1:], far[:-1])):
        fa, fb = np.minimum(fa, 1e3), np.minimum(fb, 1e3); m = (a != b) & (a >= 0) & (b >= 0) & (np.abs(fa - fb) > .012) & ((a > 0) & (b > 0)); fr, ba = np.where(fa < fb, a, b)[m], np.where(fa < fb, b, a)[m]
        k, c = np.unique(fr.astype(int) * 4096 + ba, return_counts=True)
        for x, y in zip(k, c): count[x] = count.get(x, 0) + int(y)
    return [[name(sc, k // 4096), name(sc, k % 4096), round(c / scale)] for k, c in sorted(count.items(), key=lambda t: -t[1]) if c > 6 * scale]


# ---------------------------------------------------------------- what cannot be
MASS = {'head': .081, 'trunk': .497, 'upper arm': .028, 'forearm': .016, 'hand': .006, 'thigh': .10, 'shin': .0465, 'foot': .0145}


def balance(p):
    P = p.P; c = .4 * P['spine01'] + .25 * P['spine03'] + .35 * P['root']; tot = MASS['trunk'] * c + MASS['head'] * (P['head'] + p.G['head'] @ [0, -.01, .06])
    for s in ('.L', '.R'):
        S, E, W, H, K, A = (P[k + s] for k in ('upperarm02', 'lowerarm01', 'wrist', 'upperleg02', 'lowerleg01', 'foot'))
        tot = tot + MASS['upper arm'] * (.56 * S + .44 * E) + MASS['forearm'] * (.57 * E + .43 * W) + MASS['hand'] * W + MASS['thigh'] * (.57 * H + .43 * K) + MASS['shin'] * (.57 * K + .43 * A) + MASS['foot'] * (A + P['toes' + s]) / 2
    return tot


def through(sc):
    """Bodies that go through things, through each other and through themselves."""
    out = []; N = {n: B.normals(v, p.b.faces) for (n, v), p in zip(sc.skins.items(), sc.people.values())}; part = {}

    def say(a, b, deep, soft): 
        if deep > soft: out.append('%s goes %.0f cm into %s' % (a, deep * 100, b))
    for n, p in sc.people.items():
        w = np.full(len(p.b.V), -1); w[p.b.faces.ravel()] = np.repeat(p.b.face_part, 4); part[n] = w
    for n, V in sc.skins.items():
        w = part[n]; use = np.nonzero(w >= 0)[0]
        for t in sc.things:
            d = inside(t, V[use])
            for k in np.unique(w[use][d > 0]): say("%s's %s" % (n, plain(B.PARTS[k])), t['name'], d[w[use] == k].max(), .035 if B.PARTS[k] in ('hips', 'torso', 'thigh.L', 'thigh.R') else .018)
        low = -V[use, 2]
        for k in np.unique(w[use][low > .02]): say("%s's %s" % (n, plain(B.PARTS[k])), 'the floor', low[w[use] == k].max(), .025)

    def pair(a, ka, b, kb, soft, label):
        A, Bv = sc.skins[a], sc.skins[b]; ia = np.nonzero(np.isin(part[a], ka))[0]; ib = np.nonzero(np.isin(part[b], kb))[0]
        if not len(ia) or not len(ib): return
        lo, hi = Bv[ib].min(0) - .01, Bv[ib].max(0) + .01; ia = ia[((A[ia] > lo) & (A[ia] < hi)).all(1)]
        if not len(ia): return
        P = A[ia]; j = nearest(Bv[ib], P); q = ib[j]; g = ((Bv[q] - P) * N[b][q]).sum(1); near = np.linalg.norm(Bv[q] - P, axis=1) < np.maximum(.012, g * 1.6); d = np.where(near, g, 0)
        for k in np.unique(part[a][ia][d > soft]):
            m = (part[a][ia] == k) & (d > soft)
            if m.sum() > 3: o = part[b][q[m]]; o = np.bincount(o).argmax(); out.append("%s's %s goes %.0f cm into %s %s" % (a, plain(B.PARTS[k]), d[m].max() * 100, label, plain(B.PARTS[o])))
    names = list(sc.people); every = list(range(len(B.PARTS)))
    for i, a in enumerate(names):
        for b in names[i + 1:]: pair(a, every, b, every, .012, b + "'s")
        for s in ('.L', '.R'):
            arm = [B.PARTS.index(x + s) for x in ('forearm', 'hand', 'thumb', 'index', 'middle', 'ring', 'little')]; other = [k for k, x in enumerate(B.PARTS) if not (x.endswith(s) and k in arm + [B.PARTS.index('upper arm' + s)])]; pair(a, arm, a, other, .012, 'the own')
    return out


def nearest(A, P):
    return closest(A, P)


def warnings(sc, moving=False):
    out = list(sc.words)
    for n, p in sc.people.items():
        out += ['%s: %s' % (n, w) for w in p.warnings()]; V = sc.skins[n]; s = p.s
        if s.get('moving') or moving or s.get('lying'): continue
        touch = [V[V[:, 2] < p.floor + .03]]
        for t in sc.things:
            if t['kind'][0] != 'plane': q = (V - t['at']) @ t['R']; k = t['kind'][1]; r = np.array(k) if t['kind'][0] == 'box' else np.array([k[0], k[0], k[1]]); touch.append(V[(np.abs(q[:, 0]) < r[0] / 2 + .025) & (np.abs(q[:, 1]) < r[1] / 2 + .025) & (q[:, 2] > -.025) & (q[:, 2] < r[2] + .025)])
        if s.get('leaning') or s.get('seat'): touch.append(V[p.low()][:: 7] if s.get('seat') else np.zeros((0, 3)))
        P = np.concatenate(touch)[:, :2].astype('f4'); c = balance(p)
        if len(P) < 3: out.append('%s: touches nothing, hangs in the air' % n); continue
        d = cv2.pointPolygonTest(cv2.convexHull(P), (float(c[0]), float(c[1])), True)
        if d < -.025: v = c[:2] - P.mean(0); v = p.R.T @ np.array([v[0], v[1], 0]); out.append('%s: the weight is %.0f cm outside the feet, falls %s' % (n, -d * 100, ('to the left' if v[0] > 0 else 'to the right') if abs(v[0]) > abs(v[1]) else 'forward' if v[1] < 0 else 'backward'))
    return out + through(sc)


LIMBS = (('upper arm', 'upperarm02', 'lowerarm01', 'turn the elbow or the trunk'), ('forearm', 'lowerarm01', 'wrist', 'turn the elbow or the trunk'), ('thigh', 'upperleg02', 'lowerleg01', 'turn the hips or move the knee'), ('shin', 'lowerleg01', 'foot', 'move the foot or the knee'))


def looks_wrong(sc, cam, buf, scale):
    """What is right in the room and looks wrong in this picture: limbs that point at the camera, elbows that bend inward, forearms behind their hand. short='yes' (or the name of the limb) in the pose: the first is meant so."""
    out = []; owner = buf['owner']; H, W = owner.shape; size = lambda z: cam['f'] / (1 if cam['ortho'] else max(float(z), .05))
    for i, (n, p) in enumerate(sc.people.items()):
        base = FOLK + 32 * i; sp = sc.specs[i]; mv = sp.get('moves'); sp = min(((m['frame'], m) for m in mv) if isinstance(mv, list) else mv.items(), key=lambda q: abs(q[0] - sc.frame))[1] if mv else sp; short = sp.get('short', sc.specs[i].get('short', '')); short = ' '.join(short) if isinstance(short, (list, tuple)) else str(short); at = {k: R.project(cam, p.P[k]) for k in ('neck01', 'root', *(b + s for s in ('.L', '.R') for _, a, c, _ in LIMBS for b in (a, c)))}
        count = regions(buf, FOLK + 1 + 32 * max(1, len(sc.names)))[base + 1:base + 33, 4]; stump = set()
        for s, side in (('.L', 'left '), ('.R', 'right ')):
            for limb, a, c, do in LIMBS:
                A, C = at[a + s], at[c + s]
                if min(A[2], C[2]) < .1 or count[B.PARTS.index(limb + s)] < 25 * scale * scale: continue
                seen = float(np.hypot(*(A - C)[:2])) / (float(np.linalg.norm(p.P[a + s] - p.P[c + s])) * size((A[2] + C[2]) / 2))
                if seen < .75: stump.add(limb + s)
                if seen < .75 and short not in ('yes', 'True') and side + limb not in short: out.append("%s: %s%s is seen at %.0f percent of its length: it will look like a stump; %s (short='yes' if it is meant so)" % (n, side, limb, 100 * seen, do))
            S, E, Q, N, P = (at[k][:2] for k in ('upperarm02' + s, 'lowerarm01' + s, 'wrist' + s, 'neck01', 'root')); axis = (P - N) / max(1e-6, np.hypot(*(P - N))); out_ = lambda v: float((v - N) @ [-axis[1], axis[0]]); own = np.sign(out_(S)); arm = p.b.arm[s[1]]['L1'] * size(at['upperarm02' + s][2]); d = Q - S; L = max(1e-6, float(np.hypot(*d)))
            if count[B.PARTS.index('forearm' + s)] >= 25 * scale * scale and own * out_(S) > .4 * p.b.J['upperarm01.L'][0] * size(at['neck01'][2]) and own * out_(Q) > .6 * own * out_(S) and float(d @ axis) > .80 * L and L > .8 * arm:        # an arm on its own side whose hand is lower than the shoulder
                side_ = lambda v: float(d[0] * (v - S)[1] - d[1] * (v - S)[0]) / L; mid = N + axis * float((S - N) @ axis + L * .5); inward = side_(E) * np.sign(side_(mid))
                a3, b3, c3 = (p.P[k + s] for k in ('upperarm02', 'lowerarm01', 'wrist')); u3 = B.unit(c3 - a3); off = (b3 - a3) - ((b3 - a3) @ u3) * u3; true = -float(off @ p.G['spine01'][:, 0]) * (1 if s == '.L' else -1) / p.b.arm[s[1]]['L1']        # towards the middle of the body in the room as well, not only backward on a turned body
                if inward > .07 * arm and true > .05: out.append("%s: %selbow bends inward: in the picture it lies on the trunk's side of the line from shoulder to wrist; elbow='out'" % (n, side))
            k = B.PARTS.index('forearm' + s); own_hand = [B.PARTS.index(x + s) for x in ('hand', 'thumb', 'index', 'middle', 'ring', 'little')]; hand = count[own_hand].sum()
            if hand < 40 * scale * scale or at['wrist' + s][2] < .1: continue
            q = R.project(cam, sc.skins[n][p.b.faces[p.b.face_part == k]])
            if q[..., 2].min() < .05: continue
            q = np.round(q[..., :2] * scale).astype('i4'); lo, hi = q.reshape(-1, 2).min(0).clip(0), q.reshape(-1, 2).max(0) + 1; O = owner[lo[1]:max(lo[1], hi[1]), lo[0]:max(lo[0], hi[0])]; m = np.zeros(O.shape, 'u1'); O.size and cv2.fillPoly(m, list(q - lo), 1); under = np.bincount(np.clip(O[m > 0], 0, None), minlength=base + 32); whole = under.sum(); mine = under[[base + x for x in own_hand]].sum()
            full = p.b.arm[s[1]]['L2'] * .075 * p.b.H / 1.8 * (size((at['lowerarm01' + s][2] + at['wrist' + s][2]) / 2) * scale) ** 2        # the area of a forearm that lies flat in the picture
            if whole and under[base + k] < full / 3 and mine > max(.25 * whole, (whole - under[base + k]) / 2): out.append('%s: %sforearm hidden behind the hand: the hand will seem to grow out of nothing; lower the elbow or turn the forearm' % (n, side))
    return out


# ---------------------------------------------------------------- pictures
def two_tone(sc, buf, edge=.12, line=True):
    o, shade = buf['owner'], dark(buf, edge); col = np.full((FOLK + 1 + 32 * max(1, len(sc.names)), 2, 3), 236, 'u1'); col[1] = (222, 222, 222), (168, 166, 164); col[2:2 + len(sc.things)] = (204, 204, 200), (134, 132, 128)
    for i in range(len(sc.names)):
        for k in range(32): col[FOLK + 1 + 32 * i + k] = TONES[i % len(TONES)][CLOTH[k]]
    im = fast.tones(o, shade, col); im = col[o + 1, shade.astype('i1')] if im is None else im
    if line: im[contour(buf)] = (40, 38, 36)
    return im


def contour(buf, parts=False):
    """Pixels on an edge: another person or thing, or a jump in depth."""
    o, z = buf['owner'], buf['far']; n = np.arange(-1, max(FOLK, int(o.max()) + 1)); who = (np.where(n >= FOLK, FOLK + (n - FOLK) // 32 * 4 + CLOTH[(n - FOLK) % 32], n) if not parts else n).astype('i2'); e = fast.contour(o, who, z)
    if e is not None: return e
    who = who[o + 1]; e = np.zeros(o.shape, bool); z = np.where(np.isfinite(z), z, np.float32(1e3)).astype('f4')
    for ax in (0, 1):
        a = [slice(None)] * 2; b = [slice(None)] * 2; a[ax], b[ax] = slice(1, None), slice(None, -1); a, b = tuple(a), tuple(b); jump = np.abs(z[a] - z[b]); body = (o[a] >= FOLK) | (o[b] >= FOLK)
        m = (who[a] != who[b]) | (body & (jump > .014)); near = z[a] < z[b]; e[a] |= m & near; e[b] |= m & ~near
    return e


def skeleton(sc, cam, im, scale=1., names=True):
    for i, (n, p) in enumerate(sc.people.items()):
        q = {j: R.project(cam, p.P[b]) for j, b in JOINTS.items()}; V = sc.skins[n]; col = [(40, 60, 210), (190, 90, 20), (30, 140, 40), (170, 40, 160)][i % 4]; pt = lambda v: (int(np.clip(v[0], -9999, 9999) * scale), int(np.clip(v[1], -9999, 9999) * scale))
        for a, b in BONES:
            if min(q[a][2], q[b][2]) > .05: cv2.line(im, pt(q[a]), pt(q[b]), col, 1 if ' 1' in b or ' 2' in b or ' 3' in b else 2, cv2.LINE_AA)
        for s in ('.L', '.R'):
            for k, f in enumerate(('thumb', 'index', 'middle', 'ring', 'little')): cv2.line(im, pt(q[('left ' if s == '.L' else 'right ') + f + ' 3']), pt(R.project(cam, V[p.b.marks[f + ' tip' + s]])), col, 1, cv2.LINE_AA)
        for j, v in q.items():
            if v[2] > .05 and j[-1] not in '123': cv2.circle(im, pt(v), 3, col, -1, cv2.LINE_AA)
        for m in ('crown', 'hairline', 'brow', 'nose tip', 'nose base', 'mouth', 'chin', 'left eye outer', 'right eye outer', 'left eye inner', 'right eye inner', 'left ear', 'right ear'):
            v = R.project(cam, V[p.b.marks[key(m)]]); cv2.circle(im, pt(v), 2, (0, 0, 0), -1, cv2.LINE_AA)
        if names: v = pt(R.project(cam, V[p.b.marks['crown']])); cv2.putText(im, n, (v[0] - 20, max(12, v[1] - 8)), 0, .45, col, 1, cv2.LINE_AA)


def side_views(sc, w=460, h=330):
    P = np.concatenate([v[p.b.skin] for v, p in zip(sc.skins.values(), sc.people.values())]); lo, hi = P.min(0), P.max(0)
    for t in sc.things:
        q = t['P']
        if np.ptp(q, 0).max() < 3.5: lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
    lo[2] = min(lo[2], 0); m, s = (lo + hi) / 2, (hi - lo) + .25; out = []
    for title, d, a, b in (('front', (0, -1, 0), 0, 2), ('from the left of the front', (1, 0, 0), 1, 2), ('above', (0, 0, 1), 0, 1)): out.append((title, R.camera(m + np.array(d) * 12., m, (w, h), wide=max(s[a], s[b] * w / h))))
    return out


def sheet(sc, cam, big, tone, views, notes, out, title):
    W = 1400; w = W // 2 - 3; h = round(w * big['owner'].shape[0] / big['owner'].shape[1]); tone = cv2.resize(tone, (w, h), interpolation=cv2.INTER_AREA)
    e = contour(big, True); ink = np.where(dark(big) & (big['owner'] >= 0), np.uint8(232), np.uint8(255)); ink[e] = 0
    line = np.repeat(cv2.resize(ink, (w, h), interpolation=cv2.INTER_AREA)[..., None], 3, 2); line = (255 - np.minimum(255, (255 - line.astype(int)) * 1.7)).astype('u1'); skeleton(sc, cam, line, w / cam['W']); draw_film_heads(sc, cam, line, w / cam['W']); draw_film_heads(sc, cam, tone, w / cam['W']); row = np.hstack([tone, np.full((h, 6, 3), 255, 'u1'), line]); small = []
    for (t, c), b in views:
        im = two_tone(sc, b); at = R.project(c, cam['at']); v = R.project(c, np.array(cam['at']) + cam['fwd'] * .5); cv2.circle(im, (int(at[0]), int(at[1])), 5, (0, 0, 220), -1); cv2.line(im, (int(at[0]), int(at[1])), (int(v[0]), int(v[1])), (0, 0, 220), 2, cv2.LINE_AA)
        cv2.putText(im, t, (6, 16), 0, .45, (0, 0, 0), 1, cv2.LINE_AA); small.append(im); small.append(np.full((im.shape[0], 10, 3), 255, 'u1'))
    low = np.hstack(small)[:, :W]; low = cv2.copyMakeBorder(low, 6, 0, 0, W - low.shape[1], cv2.BORDER_CONSTANT, value=(255,) * 3); row = cv2.copyMakeBorder(row, 0, 0, 0, W - row.shape[1], cv2.BORDER_CONSTANT, value=(255,) * 3)
    text = np.full((26 + 19 * max(1, len(notes)), W, 3), 255, 'u1'); cv2.putText(text, title + ('   no warnings' if not notes else '   warnings:'), (8, 18), 0, .5, (0, 0, 0), 1, cv2.LINE_AA)
    for i, n in enumerate(notes): cv2.putText(text, n, (20, 38 + 19 * i), 0, .45, (0, 0, 190), 1, cv2.LINE_AA)
    cv2.imwrite(str(out), np.vstack([row, low, text]), [1, 82])


# ---------------------------------------------------------------- run
def load(path):
    path = Path(path).resolve(); d = json.loads(path.read_text()) if path.suffix == '.json' else runpy.run_path(str(path)); return ({path.stem + '-' + str(k): v for k, v in d['scenes'].items()} if 'scenes' in d else {path.stem: d.get('scene', d)}), path


def known(path=None, scene=None):
    """The people of a film: a dictionary PEOPLE in a file people.py. Named with --people, or in the folder of the scene or one above it, or in a folder of scripts there, or beside the stage folder."""
    up = [f for f in (Path(scene).resolve().parents if scene else ()) if f != Path.home() and Path.home() in f.parents]; near = [q for f in up for q in [f / 'people.py', *sorted(f.glob('scripts/people.py')), *sorted(f.glob('scripts/*/people.py'))]]

    def first(files): return next((runpy.run_path(str(p))['PEOPLE'] for p in files if p.exists() and '\nPEOPLE' in '\n' + p.read_text(errors='ignore')), {})
    if path: return first([Path(path)])
    return {**bible(up), **first(near)} or first([HERE.parent / 'people.py'])


def bible(folders):
    """The people of a project folder: bible/characters/NAME/body.json with the words of a cast file. {"same as": "NAME"}: the same body as somebody else."""
    for f in folders:
        files = [q for a in ('', 'production/', 'production/*/') for q in sorted(f.glob(a + 'bible/characters/*/body.json'))]
        if not files: continue
        raw = {q.parent.name: json.loads(q.read_text()) for q in files}; full = {n: {**raw.get(e.get('same as'), {}), **e} for n, e in raw.items()}
        return {n: {k: v for k, v in e.items() if k in bodies.PERSON} for n, e in full.items() if 'sex' in e or 'like' in e}
    return {}


def crop_of(sc, cam):
    """The part of the picture that is meant (`crop`), in its points; without one the whole"""
    c = sc.d.get('crop') or (0, 0, cam['W'], cam['H']); x0, y0, x1, y1 = (int(round(v)) for v in c)
    if not (0 <= x0 < x1 <= cam['W'] and 0 <= y0 < y1 <= cam['H']): raise SystemExit('crop=(left, top, right, bottom) in points of the picture of %d x %d, not %s' % (cam['W'], cam['H'], tuple(c)))
    return x0, y0, x1, y1


def glance(d, out, stem, cast, names=()):
    """--try: the bodies only, in seconds. Which joint breaks and by how much, without a search for a better pose; where every head lies; a small grey picture. Most tries of a scene go into hands, five to ten for a picture."""
    t = time.time(); lost = vocabulary.check(d); [print('  !', n) for n in lost]; sc = Scene(d, cast); sc.build(); cam = sc.look(); x0, y0, x1, y1 = crop_of(sc, cam); bad = 0
    if odd := [n for n in names if n not in sc.names]: raise SystemExit('Nobody is called %s here. There are: %s' % (', '.join(odd), ', '.join(sc.names)))
    for n, p in sc.people.items():
        if names and n not in names: continue
        V = p.mesh(); c, h = (R.project(cam, V[p.b.marks[k]]) - [x0, y0, 0] for k in ('crown', 'chin')); long = float(np.hypot(*(c - h)[:2])); L = limits.broken(p, 1.5) if hasattr(p.b, 'goal') else []; bad += len(L)
        print('%s: head %.0f points high, %.0f %% of the picture; crown %.0f %.0f, chin %.0f %.0f%s' % (n, long, 100 * long / (y1 - y0), *c[:2], *h[:2], '' if c[2] > 0 else ', BEHIND THE CAMERA')); [print('  ! joint:', b[5]) for b in L]; [print('  ! ', x) for x in p.notes]
    k = 960 / (x1 - x0); small = dict(cam); small.update(W=max(1, int(cam['W'] * k)), H=max(1, int(cam['H'] * k)), f=cam['f'] * k); buf = shoot([small], sc.light, sc.geometry(cam=small, tall=2000))[0]; f = out / (stem + '-try.jpg'); out.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(f), two_tone(sc, buf)[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)], [1, 85]); B.keep(BODIES.values()); print('%s: %s, %s, %.1f seconds' % (stem, f, '%d joints too far' % bad if bad else 'every joint can do it', time.time() - t)); return sc, bad


def picture(d, out, stem, cast, blender=None, quick=False, only=False):
    """One scene. only: the numbers, no picture and no light."""
    lost = vocabulary.check(d); lost and print('%s: words that do nothing' % stem); [print('  !', n) for n in lost]
    if any('moves' in p for p in d.get('people', [])): import drawings; return drawings.run(sys.modules[__name__], d, out, stem, cast, blender, quick, only)
    quick = quick or only
    t = time.time(); sc = Scene(d, cast); sc.build(); no = beyond(sc)
    if no and BEYOND == 'refused' and not NEAREST and strict(sc, {n.split(': ')[0] for n in no}): print('%s: NOT DRAWN, a joint cannot do this.' % stem); [print('  !', n) for n in no]; print('  (--nearest draws the nearest pose instead)'); return sc, None
    if no and NEAREST: [print('  !', n) for n in no]; sc.build([limits.nearest(lambda s, i=i: sc.alone(i, s), sc.specs[i], who=n)[2].told for i, n in enumerate(sc.names)])
    cam = sc.look(); geo = sc.geometry(cam=cam, tall=1000 if quick else 500); scale = 1 if quick else 2; big = dict(cam); big.update(W=cam['W'] * scale, H=cam['H'] * scale, f=cam['f'] * scale); views = [] if only else side_views(sc)
    bufs = shoot([big] + [c for _, c in views], None if only else sc.light, geo, blender); del geo; notes = warnings(sc) + looks_wrong(sc, cam, bufs[0], scale); res = dict(size=[cam['W'], cam['H']], **({'crop': list(crop_of(sc, cam))} if d.get('crop') else {}), warnings=notes, camera={k: ([round(float(x), 6) for x in v] if isinstance(v, np.ndarray) else v) for k, v in cam.items()}, light={k: v for k, v in sc.light.items() if k in ('sun', 'lamp')}); res.update(numbers(sc, cam, bufs[0], scale, light=not only))
    out.mkdir(parents=True, exist_ok=True);
    if only: (out / (stem + '.json')).write_text(json.dumps(res, separators=(',', ':'))); print('%s: %s, %.1f seconds' % (stem, out / (stem + '.json'), time.time() - t)); [print('  !', n) for n in notes if n not in lost]; B.keep(BODIES.values()); return sc, res
    tone = two_tone(sc, bufs[0]); x0, y0, x1, y1 = crop_of(sc, cam); cv2.imwrite(str(out / (stem + '-view.png')), cv2.resize(tone, (cam['W'], cam['H']), interpolation=cv2.INTER_AREA)[y0:y1, x0:x1]); (out / (stem + '.json')).write_text(json.dumps(res, separators=(',', ':')))
    sheet(sc, cam, bufs[0], tone, list(zip(views, bufs[1:])), notes, out / (stem + '-sheet.jpg'), stem); print('%s: %s, %.1f seconds' % (stem, out / (stem + '-sheet.jpg'), time.time() - t))
    for n in notes:
        if n not in lost: print('  !', n)
    B.keep(BODIES.values()); return sc, res


def strict(sc, names):
    """Is one of these a person who was only named (who=)? Then a pose that no joint can take is refused. An older scene with its own body= keeps its pictures."""
    return any(n in names and not set(s.get('body', {})) - {'feet'} for n, s in zip(sc.names, sc.specs))


def beyond(sc, slack=1.5):
    """Sentences about joints that are asked for more than they can do, and the nearest pose that works."""
    out = []; bad = {n: limits.broken(p, slack) for n, p in sc.people.items() if hasattr(p.b, 'goal')}
    for n, b in bad.items():
        if not b: continue
        out += ['%s: %s' % (n, x[5]) for x in b]
        if getattr(sc.people[n], 'told', None) is None: continue
        i = sc.names.index(n)
        said, ok, _ = limits.nearest(lambda s: sc.alone(i, s), sc.specs[i], who=n); out.append('   the nearest pose that works for %s: %s' % (n, said) if ok else '   nothing near it works for %s; the best try: %s' % (n, said))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('scene', nargs='+'); a.add_argument('--out'); a.add_argument('--people'); a.add_argument('--only', help='of a file with several scenes only those with this in the name'); a.add_argument('--try', dest='glance', nargs='?', const='all', metavar='NAME,NAME', help='seconds: which joints break, where every head lies, a small grey picture; no search'); a.add_argument('--plain', action='store_true', help='without Blender'); a.add_argument('--nearest', action='store_true', help='draw the nearest possible pose when a joint cannot do what is asked'); a.add_argument('--quick', action='store_true', help='half as fine, faster'); a.add_argument('--numbers', action='store_true', help='only NAME.json, no picture and no shadows: for programs, every drawing of a movement in a tenth of a second'); q = a.parse_args(); cast = known(q.people, q.scene[0])
    if q.scene == ['names']:
        print('people: ' + ', '.join(list(cast) + list(bodies.TYPES))); print('poses: stand, contrapposto, walk, sit, kneel, crouch, all fours, lie on the back, lie on the side, lean back, lean side'); print('resting poses for a chart, "pose": "NAME": ' + '; '.join(json.loads((HERE / 'rests.json').read_text(encoding='utf-8')))); print('hands: ' + '; '.join(SHAPES) + '; hold=DIAMETER'); print('places on the body (most with left or right): ' + ', '.join(sorted({plain(k).replace('left ', '').replace('right ', '') for k in B.Body().marks}))); return
    exe = None if q.plain else blend.find()
    if not exe and not q.plain: print(blend.HINT)
    for s in q.scene:
        ds, path = load(s); cast = known(q.people, s)
        for i, (stem, d) in enumerate((k, v) for k, v in ds.items() if not q.only or q.only in k): i and turn.next_please(); glance(d, Path(q.out) if q.out else path.parent, stem, cast, () if q.glance == 'all' else q.glance.split(',')) if q.glance else picture(d, Path(q.out) if q.out else path.parent, stem, cast, exe, q.quick, q.numbers)


if __name__ == '__main__': main()
