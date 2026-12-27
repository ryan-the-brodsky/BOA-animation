"""stand.py JOBS.json: the posable figure of the main plugin poses, this program measures, picture by picture: posed, measured, written down and forgotten before the next one comes (a whole shot at once took 1.5 GB). It runs in a process of its own, because that figure has a turn.py and a body.py, too. Nobody calls it by hand: body.py does.
JOBS.json: {"cast": {name: measures}, "jobs": [{"scene": in the words of Stage.md, "out": FILE.json, "frames": None or [pictures], "fingers": every joint of the fingers, too}]}. People with `moves` give one entry for every drawing.
OUT: camera, light, drawings: {picture: {"people": {name: person}}}, warnings, beyond (joints that go further than a person can, half a degree and more).
A person: J joints, T places on the skin (point, normal), R rings round trunk, neck and limbs (metres, in order), hands, head, film_head."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); import where
sys.path[:] = [where.stage()] + [p for p in sys.path if os.path.abspath(p or '.') != HERE]; sys.dont_write_bytecode = True
import numpy as np
import fast; fast.lib()                                                                                          # the figure's compiled helper; without a compiler numpy does the same, slowly
import stage, body as B
from move import Move
PARTS = list(B.PARTS); SIDE = (('L', 'left'), ('R', 'right')); stage.lines = lambda *a, **k: []                  # outlines are not read
PLACES = ['crown', 'chin', 'nape', 'throat', 'breastbone', 'belly', 'small of back'] + [f'{s} {n}' for s in ('left', 'right') for n in ('chest', 'shoulder', 'deltoid', 'shoulder blade', 'ribs', 'waist', 'hip', 'elbow', 'thigh', 'outer thigh', 'buttock', 'knee', 'ankle', 'heel', 'toe', 'ear', 'ear lobe')]
unit = lambda v: v / (np.linalg.norm(v) or 1)


def loop(V, F, c, n, x, N=32, far=9.):
    """The skin cut by a plane through c (normal n), as N points round c, beginning in the direction x and going on to n cross x. The largest radius wins."""
    y = unit(np.cross(n, x)); x = np.cross(y, n); d = (V[F] - c) @ n; A, Bq = V[F], np.roll(V[F], -1, 1); e = np.roll(d, -1, 1); m = (d > 0) != (e > 0); t = d[m] / (d[m] - e[m]); P = A[m] + (Bq[m] - A[m]) * t[:, None]
    if len(P) < 3: return None
    q = P - c; a, r = np.arctan2(q @ y, q @ x) % (2 * np.pi), np.hypot(q @ x, q @ y); ok = r < far; a, r = a[ok], r[ok]; g = np.arange(N) * 2 * np.pi / N; w = np.pi / N
    if len(r) < 6: return None
    off = np.abs((a[None] - g[:, None] + np.pi) % (2 * np.pi) - np.pi) < w; R_ = np.where(off.any(1), np.where(off, r[None], -1).max(1), np.nan)
    bad = np.isnan(R_)
    if bad.any(): R_[bad] = np.interp(g[bad], g[~bad], R_[~bad], period=2 * np.pi)
    return c + (np.cos(g)[:, None] * x + np.sin(g)[:, None] * y) * R_[:, None]


def person(sc, n, cam, i, fingers=False):
    p = sc.people[n]; V = sc.skins[n]; F, part = p.b.faces, p.b.face_part; P, G = p.P, p.G; of = lambda *k: F[np.isin(part, [PARTS.index(a) for a in k])]; r = lambda a: np.round(np.asarray(a, float), 4).tolist(); out = dict(J={}, T={}, R={})
    out['J'] = {j: r(P[b]) for j, b in stage.JOINTS.items() if fingers or j[-1] not in '23'}
    for k in PLACES:
        try: q, m = p.touch(k); out['T'][k] = [r(q), r(m)]
        except SystemExit: pass
    # trunk: from the seat to the root of the neck; the planes turn with the spine. Front first, then to the person's left
    up0, up1 = G['root'][:, 2], G['spine01'][:, 2]; f0, f1 = -G['root'][:, 1], -G['spine01'][:, 1]; a, m, z = P['root'], P['spine03'], P['neck01']; T = of('torso', 'hips', 'neck', 'thigh.L', 'thigh.R'); rows = []
    for t in np.linspace(-.18, 1.0, 25):
        u = max(0, min(1, t)); c = (1 - u) ** 2 * a + 2 * u * (1 - u) * (2 * m - (a + z) / 2) + u * u * z + min(0, t) * np.linalg.norm(z - a) * up0; n_ = unit(up0 * (1 - u) + up1 * u); q = loop(V, T, c, n_, unit(f0 * (1 - u) + f1 * u), 36); rows.append(dict(t=round(float(t), 3), c=r(c), n=r(n_), P=r(q)) if q is not None else None)
    out['R']['trunk'] = [q for q in rows if q]
    # neck
    a, z = P['neck01'], P['head']; d = unit(z - a); rows = []
    for t in np.linspace(-.1, 1, 7): c = a + (z - a) * t; q = loop(V, of('neck', 'torso', 'head'), c, d, f1, 24); rows.append(dict(t=round(float(t), 3), c=r(c), n=r(d), P=r(q)) if q is not None else None)
    out['R']['neck'] = [q for q in rows if q]
    for s, side in SIDE:
        for name, js, parts, N in (('arm', ('upperarm02', 'lowerarm01', 'wrist'), ('upper arm', 'forearm', 'hand'), 9), ('leg', ('upperleg02', 'lowerleg01', 'foot'), ('thigh', 'shin', 'foot'), 9)):
            A, K, Z = (P[f'{j}.{s}'] for j in js); d1, d2 = unit(K - A), unit(Z - K); mid = unit(d1 + d2); fr = f1 if name == 'arm' else f0; rows = []
            for leg_, (p0, p1, d) in enumerate(((A, K, d1), (K, Z, d2))):
                for t in np.linspace(0, 1, N)[leg_:]:
                    near = max(0, (t - .72) / .28) if leg_ == 0 else max(0, (.28 - t) / .28); n_ = unit(d * (1 - near) + mid * near); c = p0 + (p1 - p0) * t; x = fr - (fr @ n_) * n_
                    if np.linalg.norm(x) < .2: x = np.cross(n_, G['root'][:, 0])
                    far = (.115 if name == 'leg' else .072) * p.b.H / 1.7 * (1.25 if sc.cast.get(sc.who(sc.specs[i]), {}).get('kg', 0) > 100 else 1); use = parts[:1] if leg_ + t < .8 else parts[1:2] if 1.2 < leg_ + t < 1.9 else parts[1:] if leg_ + t >= 1.9 else parts[:2]; q = loop(V, of(*[a_ + '.' + s for a_ in use]), c, n_, unit(x), 24, far); rows.append(dict(t=round(float(leg_ + t), 3), c=r(c), n=r(n_), P=r(q)) if q is not None else None)
            out['R'][f'{side} {name}'] = [q for q in rows if q]
    out['hands'] = {f'{side} hand': stage.hand_frame(p, s) for s, side in SIDE}; f = G['head'] @ [0, -1, 0]; f = np.array([f @ cam['right'], f @ cam['up'], -f @ cam['fwd']]); u = G['head'] @ [0, 0, 1.]
    out['head'] = dict(right=round(float(np.degrees(np.arctan2(f[0], f[2]))), 1), up=round(float(np.degrees(np.arcsin(f[1]))), 1), tilt=round(float(np.degrees(np.arctan2(u @ cam['right'], u @ cam['up']))), 1)); h = stage.film_head(sc, n, cam); out['film_head'] = {k: v for k, v in h.items() if k != 'outline'} if h else h
    f = -G['spine01'][:, 1]; out['chest'] = dict(right=round(float(np.degrees(np.arctan2(f @ cam['right'], -(f @ cam['fwd'])))), 1)); return out


_add = Move.add


def add(self, *a, **k): _add(self, *a, **k); p = self.keys[-1]['p']; p._mesh = p.solid = None                             # a key pose is needed for its joints only; its skin is forgotten
Move.add = add


def told(p): x = stage.limits.broken(p, 1.5); p._mesh = None; return x


def past(sc, f):
    """Every joint of this drawn picture that goes further than a person can, half a degree and more: [who, picture, side, motion in words, degrees, limit, too far]."""
    T = stage.limits.TABLE; return [[n, f, side, T[k][0 if top > 0 else 1][0], round(abs(float(v)), 1), round(abs(float(top)), 1), round(float(over), 1)] for n in sc.names for side, k, v, top, over, _ in stage.limits.broken(sc.people[n], .5)]


def one(sc, cam, fingers): sc.skins = {n: p.mesh() for n, p in sc.people.items()}; out = {n: person(sc, n, cam, i, fingers) for i, n in enumerate(sc.names)}; sc.skins = {}; sc.heads = {}; return out


def square(p):
    """What a hand holds lies square in the fist, along the knuckles: the drawn hands of this kit go round it like that. The figure of the main skill lays it slantwise by itself, as real hands do; an older one does not know the word and passes it by."""
    said = lambda v: {'exact': 'yes'} if 'palm' in v and 'fingers' in v and 'along' not in v else {}      # who tells palm and fingers means it: the hand does not go round the thing because the arm has it easier there. If only the way of the thing was told (`along`), human.py has found the other two, and the hand may go round (exact=None)
    return {k: {'slant': 'square', **said(v), **v} if isinstance(v, dict) and v.get('hold') and str(k).endswith(' hand') else {n: square(q) for n, q in v.items()} if k == 'moves' and isinstance(v, dict) else v for k, v in p.items()}


def row(job, cast):
    d = dict(job['scene']); d.setdefault('size', (1920, 1080)); d['people'] = [square(p) for p in d['people']]; specs = d['people']
    if not any('moves' in p for p in specs):
        sc = stage.Scene(d, cast); sc.build(); no = stage.beyond(sc); warn = list(no or [])
        if no: sc.build([stage.limits.nearest(lambda s, i=i: sc.build([s if j == i else q for j, q in enumerate(sc.specs)])[n], sc.specs[i])[2].told for i, n in enumerate(sc.names)])
        S = iter([(1, sc)])
    else:
        base = stage.Scene(dict(d, people=[{k: v for k, v in s.items() if k != 'moves'} for s in specs], things=[]), cast); eye = d.get('camera', {}).get('at'); drop = ('frame', 'hold', 'stop', 'first', 'overlap', 'stays', 'late')
        base.build([dict({k: v for k, v in s.items() if k != 'moves'}, **{k: v for k, v in sorted(s['moves'].items(), key=lambda q: int(q[0]))[0][1].items() if k not in drop}) if 'moves' in s else s for s in specs])
        for s in specs: 'moves' in s and s.update(moves={int(k): v for k, v in s['moves'].items()})
        mv = {n: Move(base.body(s), s, camera=eye, others={k: v for k, v in base.people.items() if k != n}) for n, s in zip(base.names, specs) if 'moves' in s}; warn = [f"{n}, pose {k['frame']}: {x[5]}" for n, m in mv.items() for k in m.keys if not k['dense'] for x in told(k['p'])]

        def pictures():
            for f in job.get('frames') or range(int(min(m.keys[0]['frame'] for m in mv.values())), int(max(m.keys[-1]['frame'] for m in mv.values())) + 1, d.get('on', 2)):
                sc = stage.Scene(dict(d, people=specs, things=[]), cast); sc.people = {n: mv[n].at(f) if n in mv else base.people[n] for n in sc.names}; sc.things = [stage.thing(t) for t in d.get('things', [])]; sc.words = []; sc.frame = f; yield f, sc
        S = pictures()
    cam = None; far = []
    with open(job['out'], 'w') as F:
        for f, sc in S:
            if cam is None: cam = sc.look(); C = {k: ([round(float(x), 6) for x in v] if isinstance(v, np.ndarray) else v) for k, v in cam.items()}; L = {k: [float(x) for x in v] for k, v in sc.light.items() if k in ('sun', 'lamp')}; F.write('{"drawings":{')
            else: F.write(',')
            F.write(json.dumps(str(f)) + ':' + json.dumps(dict(people=one(sc, cam, bool(job.get('fingers'))), front=[]), separators=(',', ':'))); far += past(sc, f); del sc
        F.write('},"camera":' + json.dumps(C) + ',"light":' + json.dumps(L) + ',"warnings":' + json.dumps(warn) + ',"beyond":' + json.dumps(far) + '}')
    B.keep(stage.BODIES.values()); [print('  !', w) for w in dict.fromkeys(warn)]


if __name__ == '__main__':
    J = json.load(open(sys.argv[1]))
    for j in J['jobs']: row(j, J['cast'])
