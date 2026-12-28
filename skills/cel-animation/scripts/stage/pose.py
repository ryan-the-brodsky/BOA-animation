"""From plain words to a posed skeleton. A person's description is a dictionary; every name is explained in Stage.md."""
import copy
import numpy as np
import fast
import holds
from body import *
from vocabulary import lift

FINGERS = ('thumb', 'index', 'middle', 'ring', 'little')
#          for each finger the bend of its three joints; how far they fan out; thumb: way it points (fingers, thumb side, palm), bend, bend, roll
# No two neighbours bend alike: the first finger nearly straight and a little apart, middle and ring together and bent most, the little one lifted. When three of them had the same bend, a flat hand was a comb from every side and a resting one from eight of ten
# (stylekit/handforms.py, comb); of 43 hands traced from finished films none is. Now it is one side of four for these two, and one of ten for the others
SHAPES = {
    'relaxed': dict(f=[(12, 20, 10), (28, 36, 18), (36, 44, 22), (26, 30, 16)], fan=(7, 1, -2, -9), t=((.74, .52, .42), 14, 16, 12)),
    'resting': dict(f=[(2, 10, 5), (14, 22, 11), (22, 30, 15), (10, 16, 8)], fan=(9, 0, -2, -13), t=((.78, .62, .10), 6, 4, 0)),
    'flat': dict(f=[(-2, 5, 2), (4, 12, 6), (8, 18, 9), (0, 6, 3)], fan=(9, 1, -1, -14), t=((.78, .62, .10), 6, 4, 0)),
    'spread': dict(f=[(-8, 6, 3), (-2, 12, 6), (4, 18, 9), (-6, 7, 4)], fan=(15, 2, -8, -26), t=((.42, .88, .14), 2, -4, 0)),
    'spread, first finger bent': dict(f=[(29, 22, 12), (-2, 12, 6), (4, 18, 9), (-6, 7, 4)], fan=(13, 2, -8, -26), t=((.42, .88, .14), 2, -4, 0)),     # one finger of an open hand dips when it is touched
    'spread, middle finger bent': dict(f=[(-8, 6, 3), (31, 22, 12), (8, 18, 9), (-6, 7, 4)], fan=(15, 2, -8, -26), t=((.42, .88, .14), 2, -4, 0)),
    'spread, ring finger bent': dict(f=[(-8, 6, 3), (4, 14, 7), (33, 24, 12), (4, 12, 6)], fan=(15, 2, -8, -26), t=((.42, .88, .14), 2, -4, 0)),
    'spread, little finger bent': dict(f=[(-8, 6, 3), (-2, 12, 6), (6, 16, 8), (33, 24, 12)], fan=(15, 2, -8, -24), t=((.42, .88, .14), 2, -4, 0)),
    'spread, thumb bent': dict(f=[(-8, 6, 3), (-2, 12, 6), (4, 18, 9), (-6, 7, 4)], fan=(15, 2, -8, -26), t=((.6, .62, .5), 12, 18, 10)),
    'fist': dict(f=[(76, 100, 58), (82, 102, 62), (86, 102, 62), (90, 98, 60)], fan=(-3, -1, 2, 6), t=((.80, .22, .56), 40, 46, 38)),
    'thumb up': dict(f=[(78, 100, 58), (82, 102, 62), (86, 102, 62), (90, 98, 60)], fan=(-3, -1, 2, 6), t=((.18, .98, .02), 2, -4, 0)),     # a fist, the thumb stands away from it
    'point': dict(f=[(4, 6, 3), (80, 100, 60), (86, 100, 60), (88, 96, 60)], fan=(0, -1, 2, 5), t=((.80, .22, .56), 38, 44, 38)),
    'point thumb along': dict(f=[(4, 6, 3), (80, 100, 60), (86, 100, 60), (88, 96, 60)], fan=(0, -1, 2, 5), t=((.97, .16, .22), -4, 20, 30)),     # the thumb on the upper edge, up to the root of the index finger
    'pinch': dict(f=[(48, 48, 22), (38, 42, 22), (28, 36, 18), (14, 24, 12)], fan=(0, -1, -5, -12), t=((.66, .30, .69), 14, 18, 40)),
    'cup': dict(f=[(14, 26, 14), (28, 38, 20), (34, 42, 21), (24, 28, 14)], fan=(8, 1, -2, -12), t=((.62, .55, .56), 12, 14, 22)),
    'on the chin': dict(f=[(26, 40, 20), (46, 60, 32), (52, 62, 32), (54, 58, 30)], fan=(7, 0, -1, -2), t=((.44, .86, .24), 6, 4, 6)),     # a loose fist: the first finger lies along the chin, the thumb stands off under the jaw
    'claw': dict(f=[(0, 50, 34), (6, 62, 44), (10, 68, 48), (4, 52, 36)], fan=(9, 2, -7, -16), t=((.52, .72, .46), 14, 30, 18)),
}
LIMITS = {'elbow': (0, 150), 'knee': (-3, 158), 'hand bent to the palm': 80, 'hand bent back': 72, 'hand bent to the thumb': 24, 'hand bent to the little finger': 38,
          'forearm turned': 92, 'upper arm turned in': 102, 'upper arm turned out': 88, 'head turned': 78, 'head nodded': 62, 'head laid back': 62, 'head tilted': 45,
          'spine bent': 95, 'spine arched': 40, 'spine leaned': 42, 'spine twisted': 52}


def key(name):
    """'left hand' and 'hand.L' are the same."""
    for w, s in (('left ', '.L'), ('right ', '.R')):
        if isinstance(name, str) and name.startswith(w): return name[len(w):] + s
    return name


def plain(name): return {'.L': 'left ', '.R': 'right '}.get(name[-2:], '') + (name[:-2] if name[-2:] in ('.L', '.R') else name)


def merge(a, b):
    a = copy.deepcopy(a)
    for k, v in b.items():
        k = key(k); a[k] = merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) and not (k.startswith(('hand', 'foot', 'leg')) and 'to' in v) else copy.deepcopy(v)
    return a


# ---------------------------------------------------------------- hands
def hand(b, s, shape='relaxed', hold=None, slant=0.):
    """Remembered under its name and its numbers, so that a shape that has been changed is made anew. A hand that holds something also says how the thing lies in it: at['held']."""
    if hold: k, make = (s, 'hold', hold, slant), lambda: square(b, s, hold) if slant == 'square' else holds.close(b, s, hold, slant)
    else: k, make = (s, shape, hold, repr(SHAPES.get(shape))), lambda: make_hand(b, s, shape, None)
    c = b.__dict__.setdefault('hands', {})
    if k not in c: c[k] = make()
    return c[k]


REVERSED = 3.                                                         # what it costs to hold a thing upside down, its upper end at the little finger; 1 is an arm at the end of a joint


def turned(f, end):
    """A hand that holds something, and which end of the thing is at the thumb: 1 its upper one, -1 its lower one. From here on "axis" points to the upper end of the thing."""
    return (*f[:2], {**f[2], 'held': {**f[2]['held'], 'axis': f[2]['held']['axis'] * end, 'end': end}}) if 'held' in f[2] else f


def make_hand(b, s, shape, hold=None, bend=None, thumb_way=None):
    """Turns of the finger bones in the frame of the resting hand; places in that frame, measured from the wrist."""
    a, e = b.arm[s], '.' + s; q, g, n, r = a['q'], a['g'], a['n'], a['a']; J, T = b.J, b.T; W = J['wrist' + e]; G, P = {}, {}
    if hold: return holds.close(b, s, hold)
    if shape not in SHAPES: raise SystemExit('No hand shape is called "%s". There are: %s.' % (shape, ', '.join(SHAPES)))
    sh = copy.deepcopy(SHAPES[shape])
    if bend is not None: sh['f'] = bend; sh['t'] = thumb_way; shape = 'laid'
    for i in range(2, 6):
        names = ['finger%d-%d' % (i, k) + e for k in (1, 2, 3)]; pts = [J[x] - W for x in names] + [T[names[2]] - W]; seg = [pts[k + 1] - pts[k] for k in range(3)]
        gf = unit(seg[0] - (seg[0] @ n) * n); ax = unit(cross(gf, n)); ang = [np.degrees(np.arctan2(x @ n, x @ gf)) for x in seg]; restfan = np.degrees(np.arctan2(gf @ r, gf @ g))
        rest = [ang[0], ang[1] - ang[0], ang[2] - ang[1]]; fan = sh['fan'][i - 2] - restfan
        F = rot(cross(g, r), fan) if fan else np.eye(3)            # turning the fingers towards the thumb side
        want = sh['f'][i - 2]; R = F; p = pts[0]
        for k in range(3):
            axk = F @ ax; R = rot(axk, sum(want[:k + 1]) - ang[k]) @ F
            G[names[k]], P[names[k]] = R, p; p = p + R @ seg[k]
        G['tip%d' % i] = p
        G['metacarpal%d' % (i - 1) + e], P['metacarpal%d' % (i - 1) + e] = np.eye(3), J['metacarpal%d' % (i - 1) + e] - W
    names = ['finger1-%d' % k + e for k in (1, 2, 3)]; pts = [J[x] - W for x in names] + [T[names[2]] - W]; seg = [pts[k + 1] - pts[k] for k in range(3)]
    hinge = unit(cross(seg[0], seg[2])); b1 = angle(seg[0], seg[1]); b2 = angle(seg[1], seg[2])

    def thumb(way, m1, m2, roll):
        d = unit(np.array(way) @ np.array([g, r, n])); c = cross(unit(seg[0]), d); sw = rot(c, angle(seg[0], d)) if np.linalg.norm(c) > 1e-6 else np.eye(3)
        R1 = rot(d, -q * roll) @ sw; ax = R1 @ hinge; R2 = rot(ax, m1 - b1) @ R1; R3 = rot(ax, m1 + m2 - b1 - b2) @ R1; p = pts[0]; out = []
        for R, x in zip((R1, R2, R3), seg): out.append((R, p)); p = p + R @ x
        return out, p, R3
    way, m1, m2, roll = sh['t']
    if shape in ('fist', 'point', 'pinch'):              # the thumb looks for its place: on the bent fingers, or tip to tip
        size = b.H / 1.8; mid = lambda i: (P['finger%d-2' % i + e] + P['finger%d-3' % i + e]) / 2; best = None
        for u in np.linspace(-.35, .6, 9):
            for v in np.linspace(.35, 1.15, 9):
                for m in (0, 12, 24, 36, 48, 60):
                    for k in (.3, .8, 1.3):
                        w = (.66, u, v); o, tip, R3 = thumb(w, m, m * k, 45); pad = (o[2][1] * .35 + tip * .65)
                        if shape == 'pinch': c = np.linalg.norm(pad * .3 + tip * .7 - G['tip2'] - n * .002) - .011 * size; c = abs(c) + .3 * max(0, (tip - G['tip2']) @ g)
                        else: c = np.linalg.norm(pad - mid(3) - n * .0185 * size) + .6 * np.linalg.norm(o[2][1] - mid(2) - n * .021 * size - r * .008)
                        c += .004 * (m / 60) ** 2 + .002 * abs(k - .8)
                        if best is None or c < best[0]: best = c, w, m, m * k, 45
        way, m1, m2, roll = best[1:]
    o, tip, _ = thumb(way, m1, m2, roll)
    for x, (R, p) in zip(names, o): G[x], P[x] = R, p
    G['tip1'] = tip
    palm = b.V[b.marks['palm' + e]] - W
    at = dict(wrist=np.zeros(3), palm=palm, grip=palm + n * .02, tip=G['tip2'], pinch=(G['tip1'] + G['tip2']) / 2,
              knuckles=J['finger3-1' + e] - W - n * .012, back=b.V[b.marks['back of hand' + e]] - W)
    return G, P, at


def square(b, s, hold):
    """The closed hand of figures that the film draws by itself (toon/hands.py): the thing lies square in the fist, along the knuckles, because their drawn fingers go round it like that."""
    a, e = b.arm[s], '.' + s; q, g, n, r = a['q'], a['g'], a['n'], a['a']; J, T = b.J, b.T; W = J['wrist' + e]; G, P = {}, {}
    rad = hold / 2; palm = b.V[b.marks['palm' + e]] - W; grip = palm + n * (rad + .002) + g * min(.012, rad * .3); th = .0085 * b.H / 1.8
    for i in range(2, 6):
        names = ['finger%d-%d' % (i, k) + e for k in (1, 2, 3)]; pts = [J[x] - W for x in names] + [T[names[2]] - W]; seg = [pts[k + 1] - pts[k] for k in range(3)]
        gf = unit(seg[0] - (seg[0] @ n) * n); ax = unit(cross(gf, n)); ang = [np.degrees(np.arctan2(x @ n, x @ gf)) for x in seg]; restfan = np.degrees(np.arctan2(gf @ r, gf @ g))
        rest = [ang[0], ang[1] - ang[0], ang[2] - ang[1]]; fan = SHAPES['fist']['fan'][i - 2] - restfan
        F = rot(cross(g, r), fan) if fan else np.eye(3)            # turning the fingers towards the thumb side
        R = F; p = pts[0]
        for k in range(3):
            axk = F @ ax
            gk, L = F @ gf, np.linalg.norm(seg[k]); c = np.array([(grip - p) @ gk, (grip - p) @ n]); D = np.linalg.norm(c); rr = rad + th * (1 - .12 * k)
            to = np.degrees(np.arctan2(c[1], c[0])); lay = np.degrees(np.arcsin(min(1, rr / max(D, 1e-6)))); goal = to - lay
            cur = ang[k] if k == 0 else np.degrees(np.arctan2((R @ seg[k]) @ n, (R @ seg[k]) @ gk))
            have = 0 if k == 0 else was
            flex = np.clip(((goal - have + 180) % 360) - 180, (-10, 0, 0)[k], (92, 105, 75)[k]); was = have + flex
            R = rot(axk, was - (ang[k])) @ F
            G[names[k]], P[names[k]] = R, p; p = p + R @ seg[k]
        G['tip%d' % i] = p
        G['metacarpal%d' % (i - 1) + e], P['metacarpal%d' % (i - 1) + e] = np.eye(3), J['metacarpal%d' % (i - 1) + e] - W
    names = ['finger1-%d' % k + e for k in (1, 2, 3)]; pts = [J[x] - W for x in names] + [T[names[2]] - W]; seg = [pts[k + 1] - pts[k] for k in range(3)]
    hinge = unit(cross(seg[0], seg[2])); b1 = angle(seg[0], seg[1]); b2 = angle(seg[1], seg[2])

    def thumb(way, m1, m2, roll):
        d = unit(np.array(way) @ np.array([g, r, n])); c = cross(unit(seg[0]), d); sw = rot(c, angle(seg[0], d)) if np.linalg.norm(c) > 1e-6 else np.eye(3)
        R1 = rot(d, -q * roll) @ sw; ax = R1 @ hinge; R2 = rot(ax, m1 - b1) @ R1; R3 = rot(ax, m1 + m2 - b1 - b2) @ R1; p = pts[0]; out = []
        for R, x in zip((R1, R2, R3), seg): out.append((R, p)); p = p + R @ x
        return out, p, R3
    roll = 40                                                         # the thumb closes from the other side
    best = None; far = rad + th * 1.1
    for u in np.linspace(.15, .75, 7):
        for v in np.linspace(.25, .95, 8):
            for m in (0, 15, 30, 45, 60):
                o, tip, _ = thumb((.62, u, v), m, m * .8, 40); mid = (o[2][1] + tip) / 2; ax = r
                dist = [np.linalg.norm((x - grip) - ((x - grip) @ ax) * ax) for x in (o[1][1], o[2][1], mid, tip)]
                c = sum(max(0, far - x) * 60 for x in dist) + abs(dist[2] - far) * 20 + abs(dist[3] - far) * 20 + .1 * u + .002 * m
                if best is None or c < best[0]: best = c, (.62, u, v), m, m * .8
    way, m1, m2 = best[1:]
    o, tip, _ = thumb(way, m1, m2, roll)
    for x, (R, p) in zip(names, o): G[x], P[x] = R, p
    G['tip1'] = tip
    at = dict(wrist=np.zeros(3), palm=palm, grip=grip, tip=G['tip2'], pinch=(G['tip1'] + G['tip2']) / 2,
              knuckles=J['finger3-1' + e] - W - n * .012, back=b.V[b.marks['back of hand' + e]] - W)
    at['held'] = dict(axis=r, face=n, wide=hold, deep=hold, touch={i: 0. for i in range(1, 6)}, slant='square', end=1); return G, P, at


def make_hand_thumb(b, s, way, m1, m2, roll):
    """Only the places of the thumb: its three joints and its tip."""
    e = '.' + s; a = b.arm[s]; J = b.J; W = J['wrist' + e]; nm = ['finger1-%d' % k + e for k in (1, 2, 3)]; pts = [J[x] - W for x in nm] + [b.T[nm[2]] - W]; seg = [pts[k + 1] - pts[k] for k in range(3)]
    hinge = unit(cross(seg[0], seg[2])); b1, b2 = angle(seg[0], seg[1]), angle(seg[1], seg[2]); d = unit(np.array(way) @ np.array([a['g'], a['a'], a['n']])); c = cross(unit(seg[0]), d)
    R1 = rot(d, -a['q'] * roll) @ (rot(c, angle(seg[0], d)) if np.linalg.norm(c) > 1e-6 else np.eye(3)); ax = R1 @ hinge; out = [pts[0]]
    for R, x in zip((R1, rot(ax, m1 - b1) @ R1, rot(ax, m1 + m2 - b1 - b2) @ R1), seg): out.append(out[-1] + R @ x)
    return out


# ---------------------------------------------------------------- how much a joint is asked to do
def measure_arm(b, s, chest, d, f, Gh):
    """Angles of one arm (or of many tried at once): elbow, turn of upper arm and forearm, bend of the wrist. h is the hinge of the elbow."""
    a = b.arm[s]; q = a['q']; h = cross(d, f); U = frame(d, h) @ frame(a['d'], a['h']).T; F = frame(f, h) @ frame(a['f'], a['h']).T
    rel = F.swapaxes(-1, -2) @ Gh; tw = twist_of(rel, a['f']); pron = tw * q + a['pron']
    v = F.swapaxes(-1, -2) @ Gh @ a['g']                              # the hand's direction seen from the forearm, its turn taken back
    v = np.einsum('...ij,...j->...i', rot(a['f'], -tw), v); n, r = a['n'], a['a']
    n = unit(n - (n @ a['f']) * a['f']); r = unit(cross(n, a['f'])) * q
    flex = np.degrees(np.arctan2(v @ n, v @ a['f'])); dev = np.degrees(np.arcsin(np.clip(v @ r, -1, 1)))
    turn = twist_of(np.swapaxes(chest, -1, -2) @ U, a['d']) * -q - natural(d, chest, q if hasattr(b, 'goal') else 0); turn = (turn + 180) % 360 - 180      # positive: outwards, 0 is what comes by itself
    raised = angle(d, -chest[..., 2]) if chest.ndim == 2 else None
    return dict(elbow=angle(d, f), forearm=pron, bend=flex, side=dev, turn=turn, raised=raised), U, F


def strain(m, d, chest, q, new=False):
    """How uncomfortable an arm is: 0 hangs, 1 is at the end of a joint."""
    fr, lat = -(d @ chest[:, 1]), q * (d @ chest[:, 0])
    c = (m['turn'] / 80) ** 4 + ((m['forearm'] - 10) / 78) ** 6 + ((m['bend'] + 12) / (np.where(m['bend'] > -12, 84, 58) if new else 58)) ** 4 + (m['side'] / 24) ** 4 + (np.maximum(0, m['elbow'] - 138) / 8) ** 2
    across = np.maximum(0, -(.08 + .62 * np.clip(fr, 0, 1)) - lat)     # behind the back an arm does not cross the middle, in front it does
    return c + .1 * (m['turn'] / 60) ** 2 + 60 * across ** 2 + 4 * np.maximum(0, -.10 - lat) ** 2 + (np.maximum(0, -fr - .42) / .22) ** 2


# ---------------------------------------------------------------- base poses
def own(l, f, u=0): return ('own size', l, f, u)      # the feet of the ready poses: they grow with the body. 'own' in a scene or a chart is metres for everybody


ARM = dict(front=3, out=9, turn=-14, bend=16, palm=24)
STILL = {'spine': dict(bend=0, lean=0, twist=0), 'head': dict(turn=0, nod=0, tilt=0), 'hips': dict(tilt=0, lean=0, turn=0),
         'arm.L': ARM, 'arm.R': ARM, 'hand.L': dict(shape='relaxed'), 'hand.R': dict(shape='relaxed')}


def base(name, sp):
    o = 'R'; s = sp.get('side', 'L'); s = {'left': 'L', 'right': 'R'}.get(s, s); o = 'R' if s == 'L' else 'L'; x = 1 if s == 'L' else -1; p = {}
    if name == 'stand': p = {'foot.L': dict(to=own(.105, .0), toe=9), 'foot.R': dict(to=own(-.105, .0), toe=9), 'hips': dict(tilt=3), 'spine': dict(bend=0)}
    elif name == 'contrapposto':                                      # side = the leg that carries. The pelvis sinks on the other side, and the trunk answers it: back over the leg, the chest against the pelvis. answer: how much, 1 by itself, .6 for somebody old or stiff, 0 at attention
        a = x * float(sp.get('answer', 1)); p = {'foot.' + s: dict(to=own(.055 * x, 0), toe=10), 'foot.' + o: dict(to=own(-.20 * x, .12), toe=28), 'hips': dict(lean=-7 * a, turn=-6 * a, tilt=3, shift=(.045 * x, 0)),
             'spine': dict(lean=11 * a, twist=9 * a, bend=2), 'head': dict(tilt=-4 * a), 'carry': s, 'arm.' + s: dict(out=6, bend=14), 'arm.' + o: dict(out=14, bend=24)}
    elif name == 'walk':
        t = sp.get('phase', 0) % 1; step = sp.get('step', .74) * .5; p = {'moving': True, 'hips': dict(turn=-7 * np.cos(2 * np.pi * t), lean=4 * np.sin(2 * np.pi * t) * -1, tilt=5)}
        for k, off in (('L', 0.), ('R', .5)):
            u = (t + off) % 1; c = 1 if k == 'L' else -1; swing = u > .6; v = (u - .6) / .4
            if not swing: fwd = step * (1 - 2 * u / .6 * .96); up = 0; heel = -22 * max(0, 1 - u / .09) + 58 * max(0, (u - .30) / .30) ** 1.6
            else: e = v * v * (3 - 2 * v); fwd = step * (-.92 + 1.92 * e); up = .10 * np.sin(np.pi * v) * (1 - .35 * v); heel = 58 * (1 - v) ** 1.5 - 22 * v ** 2
            p['foot.' + k] = dict(to=own(.055 * c, fwd, up), toe=6, heel=heel)
            a = np.cos(2 * np.pi * u); p['arm.' + k] = dict(front=4 - 24 * a, bend=22 - 10 * a, out=7, turn=-12, palm=18)
        p['spine'] = dict(twist=11 * np.cos(2 * np.pi * t), bend=2, lean=-3 * np.sin(2 * np.pi * t) * -1); p['head'] = dict(turn=-4 * np.cos(2 * np.pi * t))
    elif name == 'sit':
        p = {'on': .45, 'hips': dict(tilt=-10), 'spine': dict(bend=14), 'head': dict(nod=-2), 'hand.L': dict(to='thigh.L', off=(0, .06, 0), shape='relaxed'), 'hand.R': dict(to='thigh.R', off=(0, .06, 0), shape='relaxed'), 'seat': True}
        for k, c in (('L', 1), ('R', -1)): p['foot.' + k] = dict(to=own(.13 * c, .44), toe=10); p['leg.' + k] = dict(front=86, out=6, bend=86)
    elif name == 'kneel':                                             # side = the knee on the floor
        p = {'leg.' + s: dict(front=-4, out=5, bend=84, foot='tucked'), 'foot.' + o: dict(to=own(-.13 * x, .43), toe=8), 'hips': dict(tilt=4), 'spine': dict(bend=6), 'settle': True}
    elif name == 'crouch':
        p = {'hips': dict(tilt=12, up=.34), 'spine': dict(bend=46), 'head': dict(nod=-26), 'foot.L': dict(to=own(.16, .16), toe=22, heel=10), 'foot.R': dict(to=own(-.16, .16), toe=22, heel=10),
             'arm.L': dict(on='knee.L', bend=58, toward='forward forward down in'), 'arm.R': dict(on='knee.R', bend=74, toward='forward forward down in')}
    elif name == 'all fours':
        p = {'hips': dict(tilt=85), 'spine': dict(bend=-2), 'head': dict(nod=-38), 'settle': True, 'leg.L': dict(front=4, out=5, bend=92, foot='pointed'), 'leg.R': dict(front=4, out=5, bend=92, foot='pointed'),
             'hand.L': dict(to=own(.17, .54), shape='flat', palm='down', fingers='forward', elbow='back out'), 'hand.R': dict(to=own(-.17, .54), shape='flat', palm='down', fingers='forward', elbow='back out')}
    elif name == 'lie on the back':
        p = {'hips': dict(tilt=-90), 'spine': dict(bend=3), 'head': dict(nod=6), 'settle': True, 'lying': True, 'leg.L': dict(front=92, out=8, bend=6, foot=28, turn=18), 'leg.R': dict(front=92, out=8, bend=6, foot=28, turn=18),
             'arm.L': dict(front=2, out=20, bend=18, palm=50), 'arm.R': dict(front=2, out=20, bend=18, palm=50)}
    elif name == 'lie on the side':                                   # side = the side on the floor
        p = {'hips': dict(lean=90 * x), 'spine': dict(bend=10), 'head': dict(tilt=16 * x, nod=6), 'settle': True, 'lying': True,
             'leg.' + s: dict(own=True, front=18, out=2, bend=30, foot=25), 'leg.' + o: dict(own=True, front=42, out=-6, bend=62, foot=25),
             'arm.' + s: dict(front=88, out=0, bend=60, turn=10, palm=30), 'arm.' + o: dict(front=36, out=-4, bend=50, turn=-20, palm=40)}
    elif name == 'lean back':                                         # shoulders against a wall behind
        p = {'hips': dict(tilt=-9, shift=(0, 0)), 'spine': dict(bend=6, lean=0), 'head': dict(nod=3), 'foot.L': dict(to=own(.11, .30), toe=12), 'foot.R': dict(to=own(-.10, .36), toe=12), 'leaning': True}
    elif name == 'lean side':                                         # side = the hip against the edge
        p = {'hips': dict(lean=9 * x, tilt=2), 'spine': dict(lean=-13 * x, bend=2), 'head': dict(tilt=4 * x), 'foot.' + s: dict(to=own(-.10 * x, .02), toe=8), 'foot.' + o: dict(to=own(-.30 * x, .12), toe=22), 'leaning': True}
    else: raise SystemExit('There is no pose called "%s". There are: stand, contrapposto, walk, sit, kneel, crouch, all fours, lie on the back, lie on the side, lean back, lean side.' % name)
    return merge(STILL, p)


# ---------------------------------------------------------------- the solver
def closest(V, y):
    """For every point of y the number of the nearest corner of V. One matrix product: forty times faster than all differences."""
    q = np.asarray(y).reshape(-1, 3); r = fast.closest(V, q)
    if r is not None: return r.reshape(np.shape(y)[:-1])
    c = V.mean(0); A = V - c; a = (A * A).sum(1); out = np.empty(len(q), int)
    for i in range(0, len(q), 512): out[i:i + 512] = (a - 2 * ((q[i:i + 512] - c) @ A.T)).argmin(1)
    return out.reshape(np.shape(y)[:-1])


class Person:
    """A body in its pose. places: name -> (place, direction out of the skin) of the others, for a hand on somebody's shoulder."""

    def __init__(self, body, spec, others=None, camera=None):
        self.b, self.others, self.camera, self.notes, self.angles = body, {k: v for k, v in (others or {}).items() if v.b is not body or v.s.get('at') != spec.get('at')}, camera, [], {}
        raw = {key(k): v for k, v in lift(spec).items()}; self.told = spec
        self.s = sp = merge(base(raw.get('pose', 'stand'), raw), raw); b = body
        if hasattr(b, 'goal') and raw.get('pose', 'stand') == 'stand' and 'hips' not in raw: sp['hips'] = dict(tilt=1, shift=(0, .032 * b.H / 1.8))     # ear, shoulder and hip above each other, a little before the ankle
        self.k = b.H / 1.8
        if hasattr(b, 'goal') and raw.get('pose') == 'sit' and 'on' not in raw and b.H < 1.5: sp['on'] = round(.25 * b.H, 2)      # a child sits on a child's chair unless told otherwise
        for x in SIDES:                                               # an arm that is told where the hand goes needs no angles, and the other way round
            if 'arm.' + x in raw and 'to' not in raw.get('hand.' + x, {}): sp['hand.' + x].pop('to', None)
            if 'toward' in raw.get('arm.' + x, {}) and 'bend' not in raw['arm.' + x]:
                sp['arm.' + x]['exact'] = True
                if 'shape' not in raw.get('hand.' + x, {}): sp['hand.' + x]['shape'] = 'resting'
            if 'leg.' + x in raw and 'foot.' + x not in raw: sp.pop('foot.' + x, None)
        self.at = np.array(list(sp.get('at', (0, 0)))[:2] + [0.], float); fc = sp.get('face', 0)
        if not np.isscalar(fc): v = np.array(fc[:2], float) - self.at[:2]; fc = np.degrees(np.arctan2(v[0], -v[1]))
        self.face = float(fc); self.R = Z(self.face); self.floor = float(sp.get('floor', 0))
        self.G, self.P = {}, {}
        h = sp['hips']; self.hips = self.R @ Z(h.get('turn', 0)) @ Y(h.get('lean', 0)) @ X(h.get('tilt', 0)); shift = h.get('shift', (0, 0))
        root = self.at + self.R @ np.array([shift[0], -shift[1], 0]) * 1.; up = h.get('up'); auto = up is None
        planted = [x for x in SIDES if 'to' in sp.get('foot.' + x, {}) and not sp.get('seat')]
        root[2] = self.floor + (up * self.k if not auto else b.J['root'][2])
        if raw.get('pose') == 'contrapposto' and 'shift' not in raw.get('hips', {}) and 'to' in sp.get('foot.' + sp['carry'], {}):      # the pit of the neck stands over the inner ankle of the leg that carries, whatever this trunk does
            self.trunk(root); q = 1 if sp['carry'] == 'L' else -1; want = self.ankle(sp['carry'])[0] - self.R @ [.022 * q * self.k, 0, 0]; side = self.R @ [1., 0, 0]; self.poise = float(np.clip((want - self.P['neck01']) @ side, -.10, .10)) if raw.get('poise') is None else raw['poise']; root = root + side * self.poise      # poise: move.py says 0. Made new for every pose of a movement the pelvis slid under each gesture: the chest arrived before the hand. Kept from the first pose it lay 2 cm off, and an elbow stood out
        if 'bend' in raw.get('spine', {}): sp['own bend'] = True
        if sp.get('settle') or sp.get('seat'):
            root[2] = 1.
            for _ in range(2):
                self.trunk(root); self.legs(root, only='leg'); ix = self.low(); z = skin(b, *complete(b, *self.whole()), ix)[:, 2].min()
                root[2] += (sp.get('on', 0) if sp.get('seat') or 'on' in sp else self.floor) - z - (.012 if sp.get('seat') else .004)
        elif auto and planted:                                        # as high as the leg that carries allows, the knee just not locked
            zs = {}
            for x in planted:
                A = self.ankle(x)[0]; l = b.leg[x]; H = root + self.hips @ (b.pivot['upperleg02.' + x] - b.J['root']); reach = (l['L1'] + l['L2']) * np.cos(np.radians(sp.get('soft', 4)))
                zs[x] = A[2] + max(.02, reach ** 2 - np.sum((H - A)[:2] ** 2)) ** .5 - (H[2] - root[2])
            c = sp.get('carry'); root[2] = zs[c] if c in zs else min(zs.values())
        root[2] -= h.get('drop', 0)
        self.root = root; self.trunk(root); self.legs(root)
        if hasattr(b, 'goal'):                                        # an ankle bends up so far and no farther: then the heel leaves the floor by itself
            for _ in range(4):
                late = {x: self.angles['leg.' + x]['foot'] - 34 for x in SIDES if 'to' in sp.get('foot.' + x, {}) and 'heel' not in raw.get('foot.' + x, {})}
                if not any(v > .5 for v in late.values()): break
                for x, v in late.items():
                    if v > .5: sp['foot.' + x]['heel'] = sp['foot.' + x].get('heel', 0) + v * 1.25
                self.legs(root)
        self.bend_to_rest(root); self.arms()
        self.set_bones(*self.whole())

    def set_bones(self, G, P):
        """These are the bones now. What only helps them (the shoulder, the turned forearm, the thigh, the shin) is worked out from them here, every time. Whoever turned an arm by hand forgot those: the flesh of the wrist lay 5 cm beside its bone and looked broken."""
        self.bones, self._mesh = (G, P), None; self.G, self.P = complete(self.b, G, P)

    # ---- places and directions in plain words
    def point(self, p, off=None, normal=False):
        n = None
        if isinstance(p, str): q, n = self.touch(p)
        elif len(p) == 2 and isinstance(p[0], str):
            if p[0] not in self.others: raise SystemExit('Nobody called "%s" is in this scene.' % p[0])
            q, n = self.others[p[0]].touch(p[1])
        elif isinstance(p[0], str):
            if p[0] not in ('own', 'own size'): raise SystemExit('"%s" is no place. Use (x, y, z), ("own", left, forward, up), a place on the body, or (NAME, place).' % p[0])
            q = self.at + self.R @ (np.array([p[1], -p[2], p[3] if len(p) > 3 else 0]) * (self.k if p[0] == 'own size' else 1)) + [0, 0, self.floor]
        else: q = np.array(list(p) + [self.floor] * (3 - len(p)), float)
        if off is not None:                                           # to the person's left, forward, up; "own size" first: metres of a person of 1.80 m, they grow with the body
            if isinstance(off[0], str): off = self.k * np.array(off[1:], float)
            q = q + self.R @ np.array([off[0], -off[1], off[2]], float)
        return (q, n) if normal else q

    def touch(self, name):
        name = key(name)
        if name not in self.b.marks: raise SystemExit('No place on the body is called "%s". There are: %s.' % (plain(name), ', '.join(sorted({plain(m).replace('left ', '').replace('right ', '') for m in self.b.marks}))))
        v = self.b.marks[name]; F = self.b.faces; f = F[(F == v).any(1)]; ix = np.unique(f); G, P = complete(self.b, *self.whole()); Q = skin(self.b, G, P, ix); at = np.searchsorted(ix, f)
        n = unit(cross(Q[at[:, 2]] - Q[at[:, 0]], Q[at[:, 3]] - Q[at[:, 1]]).sum(0)); return Q[np.searchsorted(ix, v)], n

    def way(self, w, s='L', frame_=None):
        if isinstance(w, str):
            q = 1 if s == 'L' else -1; M = self.R if frame_ is None else frame_
            d = dict(up=UP, down=-UP, forward=M @ [0, -1, 0], back=M @ [0, 1, 0], left=M @ [1., 0, 0], right=M @ [-1., 0, 0], out=M @ [q, 0, 0], **{'in': M @ [-q, 0, 0]})
            if w == 'camera' and self.camera is not None: return ('to', np.array(self.camera, float))
            v = [d[x] for x in w.replace('-', ' ').replace(' and ', ' ').split() if x in d]
            if not v: raise SystemExit('"%s" is no direction. Use up, down, forward, back, left, right, in, out, camera or three numbers.' % w)
            return unit(np.sum(v, 0))
        return unit(w)

    # ---- trunk
    def trunk(self, root):
        b, s = self.b, self.s; G = {'root': self.hips}; P = {'root': root}; sp = s['spine']; share = dict(spine05=(.24, .24, .06), spine04=(.24, .24, .12), spine03=(.20, .22, .22), spine02=(.18, .18, .32), spine01=(.14, .12, .28))
        for n, (bend, lean, twist) in share.items():
            p = PARENT[n]; P[n] = P[p] + G[p] @ (b.pivot[n] - b.pivot[p]); G[n] = G[p] @ Z(sp.get('twist', 0) * twist) @ Y(sp.get('lean', 0) * lean) @ X(sp.get('bend', 0) * bend)
        C = G['spine01']; P['neck01'] = P['spine01'] + C @ (b.pivot['neck01'] - b.pivot['spine01']); h = s['head']; turn, nod, tilt = h.get('turn', 0), h.get('nod', 0), h.get('tilt', 0); eye = None
        self.look = None

        def neck(turn, nod, tilt):
            full = Z(turn) @ Y(tilt) @ X(nod); G_, P_ = {}, {}
            for i, n in enumerate(('neck01', 'neck02', 'neck03', 'head')):
                p = PARENT[n]; G_[n] = C @ part_way(full, (.22, .44, .66, 1)[i])
                P_[n] = P['neck01'] if i == 0 else P_[p] + G_[p] @ (b.pivot[n] - b.pivot[p])
            return G_, P_
        if 'look' in s:
            t = s['look']; t = self.camera if isinstance(t, str) and t == 'camera' and self.camera is not None else self.point(t)
            for _ in range(4):
                g, p = neck(turn, nod, tilt); e = p['head'] + g['head'] @ ((b.J['eye.L'] + b.J['eye.R']) / 2 - b.J['head']); v = C.T @ unit(np.array(t, float) - e)
                yaw, pitch = np.degrees(np.arctan2(v[0], -v[1])), -np.degrees(np.arcsin(np.clip(v[2], -1, 1))); share = s.get('eyes', .22)
                turn, nod = np.clip(yaw * (1 - share), -72, 72) + h.get('turn', 0), np.clip(pitch * (1 - share), -55, 55) + h.get('nod', 0)
            eye = np.array(t, float)
        g, p = neck(turn, nod, tilt); G.update(g); P.update(p); self.angles['head'] = dict(turn=turn, nod=nod, tilt=tilt)
        P['jaw'] = P['head'] + G['head'] @ (b.pivot['jaw'] - b.pivot['head']); G['jaw'] = G['head'] @ X(s.get('mouth', 0))
        for x in SIDES:
            n = 'eye.' + x; P[n] = P['head'] + G['head'] @ (b.pivot[n] - b.pivot['head']); G[n] = G['head']
            if eye is not None:
                a, d = G['head'] @ [0, -1, 0], unit(eye - P[n]); c = cross(a, d); off = angle(a, d); G[n] = rot(c, min(off, 32)) @ G['head'] if off > .01 else G['head']
            G['clavicle.' + x] = C; P['clavicle.' + x] = P['spine01'] + C @ (b.pivot['clavicle.' + x] - b.pivot['spine01'])
        self.G.update(G); self.P.update(P)

    # ---- legs
    def ankle(self, x):
        """Where the ankle is when the foot stands as told, and how the foot is turned."""
        f, l = self.s['foot.' + x], self.b.leg[x]; q = 1 if x == 'L' else -1; to = self.point(f['to'], f.get('off')); yaw = f.get('toe', 8) * q; flat = self.R @ Z(yaw); heel = f.get('heel', 0)
        if 'way' in f: d = self.way(f['way'], x); flat = Z(np.degrees(np.arctan2(d[0], -d[1])))
        rest = np.array([0, 0, l['up']]); piv = l['ball'] * [0, 1, 1] if heel > 0 else np.array([0, l['heel'], -l['up']]); M = flat @ X(heel); roll = f.get('roll', 0)
        if roll: M = M @ Y(roll)
        return to + rest + flat @ piv - M @ piv, M, flat

    def legs(self, root, only=None):
        b, s = self.b, self.s; R0 = self.hips
        for x in SIDES:
            l, e = b.leg[x], '.' + x; q = 1 if x == 'L' else -1; H = root + R0 @ (b.pivot['upperleg02' + e] - b.J['root']); f, k = s.get('foot' + e, {}), s.get('leg' + e, {}); toes = None
            if 'to' in f and not only:
                A, M, flat = self.ankle(x); v = A - H; D = np.linalg.norm(v); L1, L2 = l['L1'], l['L2']; self.reach('%s foot' % ('left' if x == 'L' else 'right'), D, L1 + L2)
                D_ = np.clip(D, abs(L1 - L2) + .01, (L1 + L2) * .9995); w = unit(v); hint = f.get('knee')
                if hint is None: hint = unit(flat @ [0, -1, 0] + .35 * R0 @ [0, -1, 0]) + 0. * w
                else: hint = self.way(hint, x) if isinstance(hint, str) else self.point(hint) - H
                n = unit(hint - (hint @ w) * w); c = (L1 ** 2 + D_ ** 2 - L2 ** 2) / (2 * L1 * D_); K = H + L1 * (c * w + max(0, 1 - c * c) ** .5 * n); d, sh = unit(K - H), unit(H + w * D_ - K); fwd = n
                toes = flat if f.get('heel', 0) > 0 and not f.get('pointed') else M
            else:
                M0 = R0 if k.get('own') else self.R @ Z(s['hips'].get('turn', 0)); fr, out, turn = k.get('front', 0), k.get('out', 4) * q, k.get('turn', 6) * q
                B = M0 @ X(-fr) @ Y(-out) @ Z(turn); d = B @ [0, 0, -1.]; fwd = B @ [0, -1., 0]; sh = B @ X(k.get('bend', 5)) @ [0, 0, -1.]; ft = k.get('foot', 0)
                A = H + d * l['L1'] + sh * l['L2']; front = B @ X(k.get('bend', 5)) @ [0, -1., 0]      # the front of the shin itself. Taken from the front of the thigh it turned round at 90 degrees, and the foot with it
                S = np.stack([unit(cross(sh, front)) * 1., -front, -sh], 1); S[:, 0] = cross(S[:, 1], S[:, 2])
                if ft == 'tucked':
                    back = unit((sh * [1, 1, 0])); Rf = np.stack([cross(back, UP) * 1., back, UP], 1); M = Rf @ X(68); toes = Rf
                else: M = S @ X({'pointed': 62}.get(ft, ft)); toes = M @ X(8 if ft == 'pointed' else -4)
            hinge = cross(d, -unit(fwd - (fwd @ d) * d)); T = frame(d, hinge) @ frame(l['d'], l['h']).T; Sh = frame(sh, hinge) @ frame(l['f'], l['h']).T
            K = H + T @ (b.pivot['lowerleg01' + e] - b.pivot['upperleg02' + e]); A = K + Sh @ (b.pivot['foot' + e] - b.pivot['lowerleg01' + e])
            self.G.update({'upperleg02' + e: T, 'lowerleg01' + e: Sh, 'foot' + e: M, 'toes' + e: toes})
            self.P.update({'upperleg02' + e: H, 'lowerleg01' + e: K, 'foot' + e: A, 'toes' + e: A + M @ (b.pivot['toes' + e] - b.pivot['foot' + e])})
            u, v = Sh @ l['f'], M @ [0, -1, 0]; self.angles['leg' + e] = dict(knee=float(angle(d, sh)) * (1 if cross(d, sh) @ hinge >= 0 else -1), foot=90 - float(angle(-u, v)) if True else 0, hip=float(angle(d, -R0[:, 2])))

    def low(self):
        """The skin that can carry the body when it sits, kneels or lies (no arms, no leg that stands on its foot)."""
        d = data(); s = self.s; off = ['shoulder', 'upperarm', 'lowerarm', 'wrist', 'finger', 'meta', 'clav']
        for x in SIDES:
            if s.get('seat') or 'to' in s.get('foot.' + x, {}): off += [n + '.' + x for n in ('lowerleg01', 'lowerleg02', 'foot', 'toes')] + ([] if s.get('seat') else ['upperleg02.' + x])
        k = tuple(off)
        if k not in self.b.__dict__.setdefault('lowsets', {}):
            i = [j for j, n in enumerate(d['bones']) if n.startswith(k)]; w = np.where(np.isin(self.b.wi, i), self.b.wt, 0).sum(1); ix = np.unique(self.b.faces); self.b.lowsets[k] = ix[w[ix] < .3][::2]
        return self.b.lowsets[k]

    def reach(self, what, D, L):
        self.notes = [n for n in self.notes if not n.startswith(what + ' does not reach')]
        if D > L + .005: self.notes.append('%s does not reach: %.0f cm are missing' % (what, (D - L) * 100))

    def whole(self):
        """All bones, what is not set yet hangs on its parent."""
        G, P = dict(self.G), dict(self.P)
        for n in ORDER[1:]:
            p = PARENT[n]
            if n not in G: G[n] = G[p]
            if n not in P: P[n] = P[p] + G[p] @ (self.b.pivot[n] - self.b.pivot[p])
        return G, P

    # ---- arms
    def arms(self):
        self.solid = None; todo = list(SIDES)
        first = [x for x in SIDES if 'to' not in self.s['hand.' + x]]     # hanging arms first, so that a hand can lie on the other arm
        for x in first + [x for x in SIDES if x not in first]:
            h = self.s['hand.' + x]; shape = h.get('shape', 'relaxed'); hold = h.get('hold'); self.fingers = turned(hand(self.b, x, shape, hold, h.get('slant', 0.)), h.get('end', 1))
            self.reach_arm(x, h) if 'to' in h else self.hang(x)
            self.__dict__.setdefault('fingers_of', {})[x] = self.fingers

    def girdle(self, x, d):
        """The shoulder blade follows the arm."""
        C = self.G['spine01']; q = 1 if x == 'L' else -1; v = C.T @ d; el = float(angle(v, np.array([0, 0, -1.]))); shrug = self.s.get('shrug', 0)
        if isinstance(shrug, dict): shrug = shrug.get('left' if x == 'L' else 'right', 0)
        up = np.clip((el - 35) * .26, 0, 32) + shrug; fwd = np.clip(-v[1] * 18, -14, 18) * np.sin(np.radians(max(el, 25)))
        G = C @ Z(-q * fwd) @ Y(-q * up); return G, self.P['clavicle.' + x] + G @ (self.b.pivot['upperarm02.' + x] - self.b.pivot['clavicle.' + x])

    def set_arm(self, x, C, S, d, f, Gh, note=True):
        b, e = self.b, '.' + x; m, U, F = measure_arm(b, x, self.G['spine01'], d, f, Gh); P = b.pivot
        E = S + U @ (P['lowerarm01' + e] - P['upperarm02' + e]); W = E + F @ (P['wrist' + e] - P['lowerarm01' + e])
        self.G.update({'clavicle' + e: C, 'upperarm02' + e: U, 'lowerarm01' + e: F, 'wrist' + e: Gh}); self.P.update({'upperarm02' + e: S, 'lowerarm01' + e: E, 'wrist' + e: W})
        G, Q, _ = self.fingers
        for n, g in G.items():
            if not n.startswith('tip'): self.G[n], self.P[n] = Gh @ g, W + Gh @ Q[n]
        self.angles['arm' + e] = {k: float(v) for k, v in m.items() if v is not None}

    def hang(self, x):
        """An arm without a goal. It does not hang through a hip or a belly."""
        self.hang_(x); s = self.s['arm.' + x]
        if 'on' in s:
            if s.get('exact') and self.point(s['on'], normal=True)[1] is None and abs((self.way(s['toward'], x) if isinstance(s['toward'], str) else unit(s['toward']))[2]) < .3: self.rest(x, s)
            return
        near = self.surface(self.P['wrist.' + x] * .7 + self.P['lowerarm01.' + x] * .3, .22); told = self.s['arm.' + x].get('out', ARM['out'])
        for more in (4, 8, 12, 16):
            if near is None: return
            y = skin(self.b, *complete(self.b, *self.whole()), self.forearm_skin(x)); j = closest(near[0], y); off = near[0][j] - y; deep = (off * near[1][j]).sum(1); deep[np.linalg.norm(off, axis=1) > .07] = 0
            if deep.max() < .006: return
            self.s['arm.' + x]['out'] = told + more; self.hang_(x)

    def rest(self, x, s):
        """Elbow, forearm and hand lie on a table: none of them in it, none above it."""
        z = self.point(s['on'])[2]; hand_ = [i for i in range(len(PARTS)) if PARTS[i].endswith('.' + x) and PARTS[i].split('.')[0] in ('hand', 'thumb', 'index', 'middle', 'ring', 'little')]; ih = np.unique(self.b.faces[np.isin(self.b.face_part, hand_)]); ia = self.forearm_skin(x); w = s['toward']; w = np.array(self.way(w, x) if isinstance(w, str) else unit(w)); s.setdefault('wrist', 0); s['lift'] = 0.
        for _ in range(7):
            y = skin(self.b, *complete(self.b, *self.whole()), ia); E, W = self.P['lowerarm01.' + x], self.P['wrist.' + x]; t = (y - E) @ (W - E) / ((W - E) @ (W - E)); near, far = y[t < .5][:, 2].min(), y[t > .6][:, 2].min(); low = skin(self.b, *complete(self.b, *self.whole()), ih)[:, 2].min()
            s['lift'] += (z - near) * .9; w[2] += ((z - far) - (z - near)) * .9 / (self.b.arm[x]['L2'] * .8); s['toward'] = unit(w); s['wrist'] = float(np.clip(s['wrist'] - np.degrees((z - low) - (z - far)) / .12 * .7, -35, 30)); self.hang_(x)

    def hang_(self, x):
        b, a = self.b, self.b.arm[x]; q = a['q']; s = dict(ARM); s.update(self.s['arm.' + x]); C0 = self.G['spine01']
        # out: away from the body, front: forwards; the upper arm swings in the plane that lies between the two
        B = X(-s['front']) @ Y(-q * s['out']); d = C0 @ B @ [0, 0, -1.]; ref = C0 @ B @ [0, -1., 0]
        if 'on' in s: d, ref = self.lean_on(x, s); C, S = self.girdle(x, d); d, ref = self.lean_on(x, s, S)
        ref = rot(d, q * s['turn'] * 1.) @ ref if s['turn'] else ref
        h = unit(cross(d, ref)); f = rot(h, s['bend']) @ d if s['bend'] > .5 else rot(h, .5) @ d
        if s.get('exact'): w = s['toward']; f = self.way(w, x) if isinstance(w, str) else unit(w); h = unit(cross(d, f))      # told where the forearm lies, not how far the elbow bends
        F = frame(f, h) @ frame(a['f'], a['h']).T; tw = (s['palm'] - a['pron']) * q; r = cross(a['n'], a['g']) * q
        rest = np.degrees(np.arctan2(a['g'] @ unit(a['n'] - (a['n'] @ a['f']) * a['f']), a['g'] @ a['f']))
        Gh = F @ rot(a['f'], tw) @ rot(cross(a['f'], a['n']), s.get('wrist', -6) - rest) @ rot(a['n'], q * s.get('side', 0))
        C, S = self.girdle(x, d); self.set_arm(x, C, S, d, f, Gh)

    def lean_on(self, x, s, S=None):
        """The upper arm so that the elbow rests on a place; the forearm then goes to `toward`."""
        p, n = self.point(s['on'], normal=True); p = p + (n if n is not None else UP) * (.038 * self.k + s.get('lift', 0)); S = self.P['clavicle.' + x] + self.G['spine01'] @ (self.b.pivot['upperarm02.' + x] - self.b.pivot['clavicle.' + x]) if S is None else S
        self.elbow_gap = np.linalg.norm(p - S) - self.b.arm[x]['L1']; d = unit(p - S); w = s.get('toward', 'forward in down'); w = self.way(w, x) if isinstance(w, str) else unit(w); return d, unit(w - (w @ d) * d)

    def bend_to_rest(self, root):
        """An elbow is to rest on something: bend the trunk until it gets there."""
        on = [x for x in SIDES if 'on' in self.s['arm.' + x]]
        if not on or self.s.get('own bend'): return
        best = None
        for bend in np.arange(-5, 86, 3.):
            self.s['spine']['bend'] = bend; self.trunk(root); gap = 0
            for x in on: self.lean_on(x, self.s['arm.' + x]); gap = max(gap, abs(self.elbow_gap))
            if best is None or gap + .0004 * abs(bend) < best[0]: best = gap + .0004 * abs(bend), bend, gap
        self.s['spine']['bend'] = best[1]; self.trunk(root)
        if best[2] > .03: self.notes.append('the elbow does not get to where it should rest: %.0f cm are missing' % (best[2] * 100))

    def obstacles(self):
        if self.solid is None:
            b = self.b; lab = {PARTS.index(p) for p in ('torso', 'hips', 'head', 'neck', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R')}; fs = b.faces[np.isin(b.face_part, list(lab))][::5]; G, P = complete(b, *self.whole())
            ix = np.unique(fs); Q = skin(b, G, P, ix); V = Q[np.searchsorted(ix, fs)]; n = unit(cross(V[:, 2] - V[:, 0], V[:, 3] - V[:, 1])); self.solid = V.mean(1), n
            for o in self.others.values():
                fs = o.b.faces[::7]; ix = np.unique(fs); V = skin(o.b, o.G, o.P, ix)[np.searchsorted(ix, fs)]; n = unit(cross(V[:, 2] - V[:, 0], V[:, 3] - V[:, 1])); self.solid = np.concatenate([self.solid[0], V.mean(1)]), np.concatenate([self.solid[1], n])
        return self.solid

    def reach_arm(self, x, h):
        b, a, e = self.b, self.b.arm[x], '.' + x; q = a['q']; C0 = self.G['spine01']; to, n = self.point(h['to'], h.get('off'), normal=True); side = 'left' if x == 'L' else 'right'
        shape = h.get('shape', 'relaxed'); at = h.get('at', 'grip' if h.get('hold') else 'pinch' if shape == 'pinch' else 'tip' if shape.startswith('point') else 'palm' if n is not None else 'palm')
        if at not in self.fingers[2]: raise SystemExit('No part of the hand is called "%s". There are: %s.' % (at, ', '.join(self.fingers[2])))
        ref = self.fingers[2][at]; palm, fing, along = h.get('palm'), h.get('fingers'), h.get('along')
        if h.get('hold') and (along == 'other hand' or along is None and palm is None and fing is None):      # one thing in both hands goes from one hand to the other. Nobody has to say so if one hand is clearly higher than the other
            o = self.s['hand.R' if x == 'L' else 'hand.L']; far = np.asarray(self.point(o['to'], o.get('off')), float) - to if o.get('hold') and 'to' in o else None
            if far is not None and np.linalg.norm(far) > .05 and (along or o['hold'] == h['hold'] and abs(unit(far)[2]) > .35): along = tuple(unit(far) * (1 if far[2] > -.35 * np.linalg.norm(far) else -1))
            elif along: raise SystemExit('"along": "other hand": the other hand holds nothing here. It needs "hold" and "to" too.')
        if palm is None and n is not None and at == 'palm': palm = -n
        def way(w):
            if w is None: return None
            w = self.way(w, x) if isinstance(w, str) else unit(w); return unit(w[1] - to) if isinstance(w, tuple) else w
        exact = h.get('exact')                                        # palm and fingers are meant exactly so. Without the word a hand that holds something may go round it to where the arm has it easier: one lay on a sleeve from outside, and suddenly it reached past the arm
        if exact and (palm is None or fing is None): raise SystemExit('%s hand: "exact" needs "palm" and "fingers". Together they say how the hand lies.' % side)
        tilt = 0; palm, fing, along = way(palm), way(fing), None if exact else way(along); rest = np.stack([a['g'], a['n'], a['a']], 1); N = 36; turn = np.arange(N) * 360 / N; ways = wish = None
        if shape == 'pinch' and along is not None and palm is None: palm, along = along, None      # the brim of a hat, a letter: between two fingers a thing goes on where the palm looks. The index finger lies on it, the thumb under it
        if h.get('hold') and along is None and not exact:             # what stands somewhere stands upright, unless the chart says another way. Palm and fingers together say it too: the thing points to the thumb
            if palm is not None and fing is not None: along, wish = cross(palm, unit(fing - (fing @ palm) * palm)) * q, palm
            elif palm is None and fing is None or palm is not None and abs(palm[2]) < .6: along, wish = UP, palm
        if along is not None and h.get('hold'):                       # what is held goes through the hand slantwise, and its upper end comes out beside the thumb. If an arm cannot do that, the thing lies more square in the hand, or upside down
            some = unit(cross(along, [.3, .5, .81])); ways = []
            for slant in ((h['slant'],) if 'slant' in h else holds.slants(h['hold'])):
                f_ = hand(b, x, shape, h['hold'], slant); u = f_[2]['held']['axis']; v = unit(cross(u, [.3, .5, .81])); R0 = np.stack([u, v, cross(u, v)], 1)
                for end in ((h['end'],) if 'end' in h else (1, -1)): al = np.broadcast_to(along * end, (N, 3)); g0 = rot(al, turn) @ some; ways.append((np.stack([al, g0, cross(al, g0)], -1) @ R0.T, np.tile(f_[2][at], (N, 1)), np.full(N, (0. if slant == 'square' else abs(slant) * .006) + REVERSED * (end < 0)), turned(f_, end)))
            Gh, ref, tilt = (np.concatenate([w[i] for w in ways]) for i in range(3)); gs = Gh
            if wish is not None: tilt = tilt + .8 * (1 - Gh @ a['n'] @ wish)
        elif along is not None:
            some = unit(cross(along, [.3, .5, .81])); g0 = rot(np.broadcast_to(along, (N, 3)), turn) @ some
            gs = np.concatenate([g0, g0]); al = np.concatenate([np.tile(along, (N, 1)), np.tile(-along, (N, 1))]); ns = cross(gs, al) * q
        elif palm is not None and fing is not None: gs = unit(fing - (fing @ palm) * palm)[None]; ns = palm[None]
        elif palm is not None:
            ns = [palm]
            if h.get('palm') is None:                                 # on skin, and with something between two fingers, the palm may lie a little askew
                s1 = unit(cross(palm, [.3, .5, .81])); s2 = cross(palm, s1); ns += [unit(palm + np.tan(np.radians(t)) * (np.cos(p) * s1 + np.sin(p) * s2)) for t in ((18, 34, 50) if shape == 'pinch' else (18, 34)) for p in np.arange(8) * np.pi / 4]
            tilt = np.repeat(([0.] + [.05] * 8 + [.25] * 8 + [.6] * 8)[:len(ns)], 24); ns = np.repeat(np.array(ns), 24, 0)
            s1 = unit(cross(ns, [.3, .5, .81])); an = np.radians(np.tile(np.arange(24) * 15., len(ns) // 24))[:, None]; gs = np.cos(an) * s1 + np.sin(an) * cross(ns, s1)
        elif fing is not None: some = unit(cross(fing, [.3, .5, .81])); ns = rot(np.broadcast_to(fing, (N, 3)), turn) @ some; gs = np.tile(fing, (N, 1))
        else: gs = None
        hint = h.get('elbow'); L1, L2 = a['L1'], a['L2']; C, S = self.girdle(x, unit(to - self.P['clavicle' + e])); V, Vn = self.obstacles(); best = None
        for _ in range(4):
            if gs is None:                                            # the hand goes on in the line of the forearm
                if best is None: f0 = unit(unit(to - S) + [0, 0, .1]); d0 = -UP
                else: d0, f0 = best[1], best[2]
                F = frame(f0, cross(d0, f0)) @ frame(a['f'], a['h']).T; tws = np.arange(-60, 61, 20)
                Gh = np.array([F @ rot(a['f'], t * q) @ rot(cross(a['f'], a['n']), -8 * (at == 'palm')) for t in tws])
            elif ways is None: M = np.stack([gs, ns, cross(ns, gs) * q], -1); Gh = M @ np.linalg.inv(rest)
            T = to - (Gh @ ref if ref.ndim == 1 else np.einsum('nij,nj->ni', Gh, ref)); v = T - S; D = np.linalg.norm(v, axis=1); w = v / D[:, None]; Dc = np.clip(D, abs(L1 - L2) + .03, (L1 + L2) * .9995); c = (L1 ** 2 + Dc ** 2 - L2 ** 2) / (2 * L1 * Dc); r = np.sqrt(np.maximum(0, 1 - c * c))
            if hint is None: k = 24; some = unit(cross(w, np.array([.21, .5, .84]))); K = np.repeat(np.arange(len(w)), k); nn = np.einsum('nij,nj->ni', rot(w[K], np.tile(np.arange(k) * 15., len(w))), some[K])
            else:
                p = self.way(hint, x, C0) if isinstance(hint, str) else self.point(hint) - S; p = np.broadcast_to(p, w.shape); nn = unit(p - (p * w).sum(1, keepdims=True) * w); K = np.arange(len(w))
            E = S + L1 * (c[K, None] * w[K] + r[K, None] * nn); d = unit(E - S); f = unit(S + w[K] * Dc[K, None] - E); m, U, Fr = measure_arm(b, x, C0, d, f, Gh[K]); cost = strain(m, d, C0, q, hasattr(b, 'goal'))
            cost = cost + (.8 if hasattr(b, 'goal') else .35) * (E[:, 2] - S[2]) / L1 + 40 * np.maximum(0, D[K] - (L1 + L2)) + 3 * np.maximum(0, D[K] / (L1 + L2) - .97)
            if np.ndim(tilt): cost = cost + tilt[K]
            some_ = np.argsort(cost)[:500]; K, E, d, f, cost = K[some_], E[some_], d[some_], f[some_], cost[some_]
            pts = np.concatenate([S + (E - S) * t for t in (.6, .8, 1)] + [E + f * L2 * t for t in (.25, .5, .75)]).reshape(6, -1, 3); rad = np.array([.045, .042, .036, .048, .042, .034])[:, None] * self.k
            if at in ('palm', 'back', 'knuckles'): W_ = T[K]; gg = Gh[K] @ a['g']; pts = np.concatenate([pts, np.stack([W_ + gg * .10 * self.k, W_ + gg * .135 * self.k, W_ + gg * .17 * self.k])]); rad = np.concatenate([rad, np.array([[.0], [-.004], [-.008]])])
            j = closest(V, pts); y = pts - V[j]; gap = (y * Vn[j]).sum(-1); near = np.sqrt((y * y).sum(-1)); hit = np.where(near < .16, np.maximum(0, rad - gap), 0); cost += (hit * 100 / 2.2).clip(0, 6).__pow__(2).sum(0)
            if ways: self.__dict__.setdefault('slants', {})[x] = {(w[3][2]['held']['slant'], w[3][2]['held']['end']): float(cost[K // N == j].min()) if (K // N == j).any() else 99. for j, w in enumerate(ways)}
            if hint is None and (h.get('hold') or shape == 'pinch'): cost = cost + self.unusual(x, S, E, S + w[K] * Dc[K, None], cost)
            i = cost.argmin(); best = cost[i], d[i], f[i], Gh[K[i]], D[K[i]], K[i]; C, S2 = self.girdle(x, d[i]); moved = np.linalg.norm(S2 - S); S = S2
        if ways: self.fingers = ways[best[5] // N][3]; ref = self.fingers[2][at]
        if n is not None and at == 'palm':                            # the palm lies on the skin, not in it
            near = self.surface(to, .16); pv = b.V[self.palm_skin(x)] - b.J['wrist' + e]
            if near is not None:
                y = to - best[3] @ ref + pv @ best[3].T; j = closest(near[0], y); deep = -((y - near[0][j]) * near[1][j]).sum(1); to = to + n * np.clip(np.percentile(deep, 92) - .003, -.02, .04)
        for again in range(4):
            T = to - best[3] @ ref; v = T - S; D = np.linalg.norm(v); w = unit(v); Dc = np.clip(D, abs(L1 - L2) + .03, (L1 + L2) * .9995); c = (L1 ** 2 + Dc ** 2 - L2 ** 2) / (2 * L1 * Dc); nn = best[1] - (best[1] @ w) * w
            E = S + L1 * (c * w + max(0, 1 - c * c) ** .5 * unit(nn)); d, f = unit(E - S), unit(S + w * Dc - E); Gh = best[3]
            self.reach(side + ' hand', D, L1 + L2); self.set_arm(x, C, S, d, f, Gh)
            if n is None or again == 3: break
            ix = self.forearm_skin(x); y = skin(b, *complete(b, *self.whole()), ix); near = self.surface((E + T) / 2, .30)      # the forearm lies on the body, not in it
            if near is None: break
            j = closest(near[0], y); off = near[0][j] - y; deep = (off * near[1][j]).sum(1); deep[np.linalg.norm(off, axis=1) > .09] = 0; i = deep.argmax()
            if deep[i] < .008: break
            to = to + near[1][j[i]] * min(.03, deep[i] - .003)
        if n is not None and at == 'palm' and shape in ('relaxed', 'flat', 'spread', 'cup') and D < (L1 + L2) * 1.02: self.lay(x, shape)

    def unusual(self, x, S, E, W, cost, look=60):
        """Of the ways that are easy for the joints, the one is taken that people take: what it costs if an elbow points where nobody carries it with the hand there (carried.py). Asked for the best ones only."""
        import carried
        P, side, out, order = self.P, 'left' if x == 'L' else 'right', np.zeros(len(cost)), np.argsort(cost); out[order[look:]] = 99.
        R = carried.chest({'spine top': P['spine01'], 'neck': P['neck01'], 'left collar bone': P['clavicle.L'], 'right collar bone': P['clavicle.R']})
        for i in order[:look]:
            q = carried.ask({side + ' shoulder': S, side + ' elbow': E[i], side + ' wrist': W[i]}, side, R)
            if q: out[i] = 2.5 * max(0., (q['off'] - .8 * max(q['most'], carried.FREE)) / 45) ** 2
        return out

    def palm_skin(self, x):
        k = '_palm' + x
        if k not in self.b.__dict__: f = self.b.faces[self.b.face_part == PARTS.index('hand.' + x)]; ix = np.unique(f); ix = ix[self.b.rest_normals[ix] @ self.b.arm[x]['n'] > .5]; self.b.__dict__[k] = ix[::2]
        return self.b.__dict__[k]

    def forearm_skin(self, x):
        k = '_forearm' + x
        if k not in self.b.__dict__: self.b.__dict__[k] = np.unique(self.b.faces[self.b.face_part == PARTS.index('forearm.' + x)])[::3]
        return self.b.__dict__[k]

    def surface(self, at, r=.24):
        """All skin near a point (own body without this arm, and the others): places and directions."""
        out = []
        for p in [self] + list(self.others.values()):
            b = p.b; lab = [i for i, n in enumerate(PARTS) if p is not self or n in ('torso', 'hips', 'head', 'neck', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R')]
            fs = b.faces[np.isin(b.face_part, lab)]; ix = np.unique(fs); Q = skin(b, *complete(b, *p.whole()), ix); V = Q[np.searchsorted(ix, fs)]; m = V.mean(1); near = np.linalg.norm(m - at, axis=1) < r; V, m = V[near], m[near]
            if len(m): out.append((m, unit(cross(V[:, 2] - V[:, 0], V[:, 3] - V[:, 1]))))
        return (np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])) if out else None

    def lay(self, x, shape):
        """Fingers and thumb bend until they lie on what the palm touches."""
        b, a, e = self.b, self.b.arm[x], '.' + x; Gh, W = self.G['wrist' + e], self.P['wrist' + e]; s = self.surface(W + Gh @ (a['g'] * .09))
        if s is None: return
        V, Vn = (s[0] - W) @ Gh, s[1] @ Gh; J = b.J; g, n, r = a['g'], a['n'], a['a']; k = b.H / 1.8; base_ = SHAPES[shape]

        def gap(p):
            sh = p.shape[:-1]; p = p.reshape(-1, 3); out = np.empty(len(p))
            j = closest(V, p); out = ((p - V[j]) * Vn[j]).sum(1)
            return out.reshape(sh)
        A1, A2 = (q.ravel() for q in np.meshgrid(np.arange(-24, 81, 7.), np.arange(2, 96, 8.))); bend = []
        for i in range(2, 6):
            nm = ['finger%d-%d' % (i, c) + e for c in (1, 2, 3)]; pts = [J[c] - J['wrist' + e] for c in nm] + [b.T[nm[2]] - J['wrist' + e]]; seg = [pts[c + 1] - pts[c] for c in range(3)]
            gf = unit(seg[0] - (seg[0] @ n) * n); ax = unit(cross(gf, n)); an = [np.degrees(np.arctan2(c @ n, c @ gf)) for c in seg]; p = np.broadcast_to(pts[0], (len(A1), 3)); tot = 0; look = []
            for c, add in enumerate((A1, A2, A2 * .55)): tot = tot + add; v = rot(np.broadcast_to(ax, (len(A1), 3)), tot - an[c]) @ seg[c]; look += [p + v * .5, p + v]; p = p + v
            G = gap(np.stack(look, 1)); rad = np.array([.010, .0095, .0085, .008, .0075, .007]) * k; d = G - rad; want = base_['f'][i - 2]
            c = (np.maximum(0, -d) ** 2).sum(1) * 4e4 + np.minimum(np.maximum(0, d), .03)[:, 1:].sum(1) * 9 + ((A1 - want[0]) / 60) ** 2 * .5 + ((A2 - want[1]) / 60) ** 2 * .5; j = c.argmin(); bend.append((A1[j], A2[j], A2[j] * .55))
        best = None; ways = [(u, v, w, m) for u in (.35, .55, .75, .9) for v in (.1, .3, .5, .7, .9) for w in (-.15, .1, .3, .5, .7) for m in (0, 18, 36)]; look = []
        for u, v, w, m in ways: P = make_hand_thumb(b, x, (u, v, w), m, m * .8, 12); look.append([(P[0] + P[1]) / 2, P[1], (P[1] + P[2]) / 2, P[2], (P[2] + P[3]) / 2, P[3]])
        d = gap(np.array(look)) - np.array([.014, .011, .010, .010, .009, .008]) * k; ww = np.array(ways); t0 = np.array(base_['t'][0]); dirs = unit(ww[:, :3])
        c = (np.maximum(0, -d) ** 2).sum(1) * 4e4 + np.minimum(np.maximum(0, d), .03)[:, 3:].sum(1) * 9 + (1 - dirs @ unit(t0)) * 1.6 + (ww[:, 3] / 60) ** 2 * .3; j = c.argmin()
        self.fingers = make_hand(b, x, shape, None, bend, (tuple(ww[j, :3]), ww[j, 3], ww[j, 3] * .8, 12)); G, Q, _ = self.fingers
        for nme, gg in G.items():
            if not nme.startswith('tip'): self.G[nme], self.P[nme] = Gh @ gg, W + Gh @ Q[nme]

    # ---- what comes out
    def mesh(self):
        if getattr(self, '_mesh', None) is None: self._mesh = corrected(self.b, self.G, self.P)
        return self._mesh

    def warnings(self):
        out = list(self.notes); lim = LIMITS
        if hasattr(self.b, 'goal'): import limits; return [n + (': the person must lean, step or sit nearer' if 'does not reach' in n else '') for n in out] + [x[5] for x in limits.broken(self)]

        def say(who, what, v, top): out.append('%s %.0f degrees, a person can about %.0f' % ((who + ' ' + what).strip(), abs(v), top))
        for x, side in (('L', 'left'), ('R', 'right')):
            a, l = self.angles['arm.' + x], self.angles['leg.' + x]
            if a['elbow'] > lim['elbow'][1]: say(side, 'elbow bent', a['elbow'], lim['elbow'][1])
            for v, p, m in ((a['bend'], 'hand bent to the palm', 'hand bent back'), (a['side'], 'hand bent to the thumb', 'hand bent to the little finger'), (a['turn'], 'upper arm turned out', 'upper arm turned in')):
                if v > lim[p]: say(side, p, v, lim[p])
                if -v > lim[m]: say(side, m, v, lim[m])
            if abs(a['forearm']) > lim['forearm turned']: say(side, 'forearm turned', a['forearm'], lim['forearm turned'])
            if l['knee'] > lim['knee'][1]: say(side, 'knee bent', l['knee'], lim['knee'][1])
            if l['knee'] < lim['knee'][0]: say(side, 'knee bent backwards', l['knee'], 0)
            back = float((self.P['lowerarm01.' + x] - self.P['upperarm02.' + x]) / self.b.arm[x]['L1'] @ self.G['spine01'][:, 1])
            if back > .84: say(side, 'upper arm drawn back', np.degrees(np.arcsin(min(1, back))), 57)
        h, s = self.angles['head'], self.s['spine']
        for v, p, m in ((h['turn'], 'head turned', 'head turned'), (h['nod'], 'head nodded', 'head laid back'), (h['tilt'], 'head tilted', 'head tilted'), (s.get('bend', 0), 'spine bent', 'spine arched'), (s.get('lean', 0), 'spine leaned', 'spine leaned'), (s.get('twist', 0), 'spine twisted', 'spine twisted')):
            if v > lim[p]: say('', p, v, lim[p])
            if -v > lim[m]: say('', m, v, lim[m])
        return out

