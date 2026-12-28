"""Movement: a few poses with their picture numbers become a pose for every drawing.
The hips go first, then chest, shoulder, elbow, wrist; head and hands arrive last. Joints turn, so hands and head travel in arcs. Feet stay where they stand
until the next pose puts them somewhere else, then they take a step. A hand that holds or touches the same place in two poses stays on it."""
import copy
import numpy as np
import carried as elbows
import handways
from body import *
from pose import Person, hand, key, measure_arm
from vocabulary import lift

LEAD = {'hips': dict(hips=1., chest=.72, shoulder=.48, elbow=.24, wrist=0., head=.06), 'chest': dict(hips=.55, chest=1., shoulder=.6, elbow=.3, wrist=0., head=.1), 'head': dict(hips=.55, chest=.8, shoulder=.45, elbow=.22, wrist=0., head=1.2)}
WALK = 2 * .96 / .6 * .5                                              # one round of steps in lengths of `step`


def group(n):
    n = n.split('.')[0]
    if n in ('root', 'spine05', 'upperleg02', 'lowerleg01', 'foot', 'toes'): return 'hips'
    if n.startswith('spine'): return 'chest'
    if n in ('clavicle', 'upperarm02'): return 'shoulder'
    if n == 'lowerarm01': return 'elbow'
    if n.startswith(('neck', 'head', 'jaw', 'eye')): return 'head'
    return 'wrist'


def log(R):
    q = quat(R); a = 2 * np.arccos(np.clip(q[..., 0], -1, 1)); s = np.sin(a / 2); return q[..., 1:] * (a / s if s > 1e-7 else 2.)


def exp(v):
    a = np.linalg.norm(v); return rot(v / a, np.degrees(a)) if a > 1e-9 else np.eye(3)


def soft(u): u = np.clip(u, 0, 1); return u * u * u * (u * (6 * u - 15) + 10)


def mix(A, B_, t): return A @ part_way(A.T @ B_, t)


def slope(back, fore, Db, Df):
    """The speed in which a thing goes through a pose: none where it turns back."""
    vb, vf = back / Db, fore / Df; m = (Df * vb + Db * vf) / (Db + Df); lb, lf = np.linalg.norm(vb), np.linalg.norm(vf)
    if vb @ vf <= 0 or min(lb, lf) < 1e-9: return 0 * m
    top = 2.4 * min(lb, lf); l = np.linalg.norm(m); return m * min(1, top / l)


MAIN = {'pelvis': 'root', 'upperleg01': 'upperleg02', 'lowerleg02': 'lowerleg01', 'shoulder01': 'clavicle', 'upperarm01': 'upperarm02', 'lowerarm02': 'lowerarm01'}


def bone_of(b, mark):
    v = b.marks[mark]; n = data()['bones'][b.wi[v][np.argmax(b.wt[v])]]; h, _, s = n.partition('.'); h = MAIN.get(h, h); n = h + ('.' + s if s and h != 'root' else ''); return n if n in PARENT or n == 'root' else 'spine01'


CHANGE, AGAIN = .5, 3.                                                # what it costs to change the grip on a thing between two poses, by 18 degrees; to take it anew, thumb above instead of below. 1 is an arm at the end of a joint


class Move:
    def __init__(self, body, spec, camera=None, others=None):
        self.b, self.camera, self.others = body, camera, others; moves = spec['moves']; moves = [dict(m, frame=f) for f, m in moves.items()] if isinstance(moves, dict) else moves; common = lift({k: v for k, v in spec.items() if k != 'moves'}); self.keys = []; self.lift = {}; self.things, self.knows = [], False      # things: (lowest, highest corner) of what stands in the scene; knows: these are all of them
        for m in sorted(moves, key=lambda m: m['frame']):
            m = lift(m); s = {**common, **m}; f, hold, stays = s.pop('frame'), s.pop('hold', 0), s.pop('stays', ()); stop, first, over, late = s.pop('stop', False), s.pop('first', 'hips'), s.pop('overlap', None), s.pop('late', {}); late = {('L' if k.startswith('left') else 'R'): float(v) for k, v in late.items()}; stays = [key(x) for x in ([stays] if isinstance(stays, str) else stays)]; last = self.keys[-1] if self.keys else None
            if last and 'face' not in s: s['face'] = last['p'].face
            if last and last['s'].get('pose') == 'walk' and s.get('pose') == 'walk':
                a, z = last['s'].get('phase', 0), s.get('phase', 0)
                if z <= a: raise SystemExit('Walking on needs a larger phase than the pose before (%.2f after %.2f).' % (z, a))
                if 'at' not in m: d = self.b.H / 1.8 * WALK * s.get('step', .74) * (z - a); s['at'] = tuple(last['p'].at[:2] + (last['p'].R @ [0, -d, 0])[:2])
                n = max(1, int(round((f - last['frame']) / 2.))); old = np.array(last['p'].at[:2])
                for i in range(1, n + 1): v = i / n; self.add(dict(s, phase=a + (z - a) * v, at=tuple(old * (1 - v) + np.array(s['at'][:2]) * v)), last['frame'] + (f - last['frame']) * v, dense=True, first=first, stop=stop and i == n)
                continue
            if last and 'at' not in s: s['at'] = tuple(last['p'].at[:2])
            for x in stays:                                           # the foot stands where it stood in the pose before
                if not last or not last['feet'][x[-1]]: continue
                st = last['feet'][x[-1]]; p = Person(body, s, camera=camera, others=others)
                if s.get('pose') == 'walk' or (last['s'].get('pose') == 'walk' and 'at' not in m and self.foot_state(p, x[-1])): now = self.foot_state(p, x[-1]); s['at'] = tuple(np.array(p.at[:2]) + (st['to'] - now['to'])[:2]); more = p.s[x]
                else: more = {key(k): v for k, v in s.items()}.get(x, {})
                s = {k: v for k, v in s.items() if key(k) != x}; s[x] = dict({k: v for k, v in more.items() if k in ('heel', 'roll', 'knee')}, to=tuple(st['to']), way=tuple(Z(st['yaw']) @ [0, -1, 0]))
            if s.get('pose') == 'contrapposto': s['poise'] = 0.        # see pose.py
            self.add(s, f, stop=stop or bool(hold), first=first, overlap=over); self.keys[-1]['late'] = late
            if hold: self.keys.append(dict(self.keys[-1], frame=float(f + hold)))
        if len(self.keys) < 2: raise SystemExit('A movement needs at least two poses.')
        for x in SIDES: self.one_grip(x)
        self.keys[0]['stop'] = self.keys[-1]['stop'] = True

    def add(self, s, frame, dense=False, stop=False, first='hips', overlap=None): self.keys.append(dict(self.pose_of(s), frame=float(frame), dense=dense, stop=stop, first=first, overlap=overlap))

    def pose_of(self, s):
        p = Person(self.b, s, camera=self.camera, others=self.others)
        return dict(s=s, p=p, L=locals_of(p.bones[0]), root=np.array(p.bones[1]['root'], float), feet={x: self.foot_state(p, x) for x in SIDES}, hands={x: self.hand_state(p, x) for x in SIDES})

    def one_grip(self, x):
        """From the pose where a hand takes a thing to the one where it lets go, it holds it in one way, the one that is easiest for the arm in all of them. Only where that would twist the arm does the hand change its grip on the way:
        who draws an umbrella from its stand takes it from above, thumb below, and holds it before the chest thumb above."""
        run = []
        for k in self.keys + [None]:
            h = k['p'].s['hand.' + x].get('hold') if k else None
            if run and h != run[-1]['p'].s['hand.' + x].get('hold'):
                ways = sorted({s for q in run for s in getattr(q['p'], 'slants', {}).get(x, {})}); cost, back = np.zeros(max(1, len(ways))), []
                step = np.array([[(0. if a[0] == z[0] else CHANGE * abs(a[0] - z[0]) / 18) + AGAIN * (a[1] != z[1]) for z in ways] for a in ways])
                for q in run if len(ways) > 1 else ():
                    c = getattr(q['p'], 'slants', {}).get(x); c = np.array([min(c.get(s, 99.), 99.) if c else 0. for s in ways]); go = cost[:, None] + step; back.append(go.argmin(0)); cost = go.min(0) + c
                j, made = int(cost.argmin()), {}
                for q, b in zip(run[::-1], back[::-1]):
                    now, want = q['p'].fingers_of[x][2]['held'], ways[j]; j = int(b[j])
                    if (now['slant'], now['end']) == want: continue
                    n = next((n for n in q['s'] if key(n) == 'hand.' + x), 'hand.' + x); was = id(q['p'])      # a pose that is held stands here twice
                    if was not in made: made[was] = self.pose_of({**q['s'], n: {**q['s'].get(n, {}), 'slant': want[0], 'end': want[1]}})
                    q.update(made[was])
                run = []
            if h: run.append(k)

    def carries(self, i, x):
        """Does this hand hold the same thing in pose i and in the next one? -> what it holds in both (holds.py), or nothing."""
        a, z = self.keys[i], self.keys[i + 1]; h = a['p'].s['hand.' + x].get('hold')
        return (a['p'].fingers_of[x][2], z['p'].fingers_of[x][2]) if h and h == z['p'].s['hand.' + x].get('hold') else None

    def round_it(self, i, x, Ra, Rz, R, W, way):
        """A hand that carries something goes round the thing, and the thing goes the short way from how it was to how it will be: an umbrella that is upright in both poses is upright all the way, however far the hand turns.
        Ra, Rz: how the hand is turned in both poses; R, W: hand and wrist as the arm alone would swing; way: how far along it is, 0 to 1. Who changes from thumb below to thumb above lets go for a moment: there the hand swings, and the thing goes its own way."""
        A, Z_ = self.carries(i, x); a, z = A['held']['axis'], Z_['held']['axis']; u, v = Ra @ a, Rz @ z; turn_ = np.cross(u, v); far = np.degrees(np.arctan2(np.linalg.norm(turn_), u @ v)); now = rot(turn_, far * way) @ u if far > 1e-3 else u; self.lines[x] = now
        if A['held']['end'] != Z_['held']['end']: return R, W
        ax = unit(a * (1 - way) + z * way); g = A['grip'] * (1 - way) + Z_['grip'] * way
        def onto(M): p = M @ ax; c = np.cross(p, now); k = np.linalg.norm(c); return rot(c, np.degrees(np.arctan2(k, p @ now))) @ M if k > 1e-9 else M
        P_, Q = onto(Ra), onto(Rz); w = log(Q @ P_.T); return (new := rot(now, np.degrees(w @ now) * way) @ P_), W + (R - new) @ g

    def in_hand(self, p, i, x, G):
        """What the hand holds on its way from one pose to the next, and which way it points."""
        held_ = self.carries(i, x)
        if not held_ or x not in self.lines: return
        A, Z_ = held_; u = self.come.get(x, 0.); mix_ = lambda q, r: q * (1 - u) + r * u; near = self.keys[i + (u > .5)]['p'].fingers_of[x]
        p.fingers_of = {**p.fingers_of, x: (*near[:2], {**near[2], 'grip': mix_(A['grip'], Z_['grip']), 'held': {**near[2]['held'], 'axis': G['wrist.' + x].T @ self.lines[x]}})}

    # ---- what is fixed in a pose
    def foot_state(self, p, x):
        f = p.s.get('foot.' + x, {})
        if 'to' not in f: return None
        yaw = p.face + f.get('toe', 8) * (1 if x == 'L' else -1)
        if 'way' in f: d = p.way(f['way'], x); yaw = np.degrees(np.arctan2(d[0], -d[1]))
        return dict(to=np.array(p.point(f['to'], f.get('off')), float), yaw=float(yaw), heel=float(f.get('heel', 0)), roll=float(f.get('roll', 0)), knee=f.get('knee'))

    def hand_state(self, p, x):
        h, a = p.s['hand.' + x], p.s['arm.' + x]; to = h.get('to') if 'to' in h else a.get('on') if a.get('exact') else None
        if to is None: return None
        G, P = p.bones; bone = bone_of(self.b, key(to)) if isinstance(to, str) else None; W, R, E = P['wrist.' + x], G['wrist.' + x], P['lowerarm01.' + x]
        if bone is None: return dict(bone=None, W=W, G=R, E=E)
        g, o = G[bone], P[bone]; return dict(bone=bone, W=g.T @ (W - o), G=g.T @ R, E=g.T @ (E - o))

    # ---- time
    def lag(self, i):
        """How much later than the first joint the last one comes, between pose i and the next."""
        a, z = self.keys[i], self.keys[i + 1]; D = z['frame'] - a['frame']
        if a['dense'] and z['dense']: return 0.
        return min(.30 * D, 4.) if z['overlap'] is None else min(float(z['overlap']), .6 * D)

    def times(self, i, g, side=None):
        """When a group of joints leaves pose i and when it arrives at the next."""
        a, z = self.keys[i], self.keys[i + 1]; lead = LEAD[z['first']]; w = lead[g]; top = max(lead.values()); L = self.lag(i)
        go = a['frame'] + (top - w) / top * L if a['stop'] else a['frame'] - LEAD[a['first']][g] * min(self.lag(i - 1), L)
        end = z['frame'] - w * (L if z['stop'] else min(L, self.lag(i + 1))); at = lambda k: k.get('late', {}).get(side, 0.)     # an arm may have its own time
        return go + at(a), end + at(z)

    def place(self, t, g, side=None):
        """Between which poses a group is at the time t: pose, share of the way, length."""
        n = len(self.keys)
        for i in range(n - 1):
            go, end = self.times(i, g, side); D = max(1e-6, end - go)
            if t <= end or i == n - 2: return i, float(np.clip((t - go) / D, 0, 1)), D
            if self.keys[i + 1]['stop'] and t < self.times(i + 1, g, side)[0]: return i, 1., D

    def flow(self, t, g, value, diff, plus, side=None):
        """A smooth way through all poses: value(i), diff(a, b) = b seen from a, plus(a, step)."""
        i, u, D = self.place(t, g, side); a, z = value(i), value(i + 1); step = diff(a, z); m0 = m1 = 0 * step
        if not self.keys[i]['stop']: go, end = self.times(i - 1, g, side); m0 = slope(diff(value(i - 1), a), step, max(1e-6, end - go), D)
        if not self.keys[i + 1]['stop']: go, end = self.times(i + 1, g, side); m1 = slope(step, diff(z, value(i + 2)), D, max(1e-6, end - go))
        return plus(a, (u ** 3 - 2 * u * u + u) * D * m0 + (3 * u * u - 2 * u ** 3) * step + (u ** 3 - u * u) * D * m1)

    def turn(self, t, g, value, side=None): return self.flow(t, g, value, lambda a, z: log(a.T @ z), lambda a, v: a @ exp(v), side)

    def moved(self, t, g, value): return self.flow(t, g, value, lambda a, z: z - a, lambda a, v: a + v)

    def between(self, t):
        for i in range(len(self.keys) - 1):
            if t <= self.keys[i + 1]['frame']: break
        a, z = self.keys[i], self.keys[i + 1]; return i, float(np.clip((t - a['frame']) / (z['frame'] - a['frame']), 0, 1))

    # ---- feet
    free_feet = False                                                 # True for a jump, a run, a fall: then both feet may be off the ground
    def steps(self, i):
        """Both feet stand somewhere else in the next pose: one goes after the other, first the one that carries less. Else the person hangs in the air for some drawings."""
        a, z = self.keys[i], self.keys[i + 1]
        carried = lambda k: k['p'].s.get('on') is not None or k['p'].s.get('lying') or k['p'].s.get('settle')      # who sits or lies may lift both
        if self.free_feet or carried(a) or carried(z) or (a['dense'] and z['dense']) or not all(a['feet'][x] and z['feet'][x] for x in SIDES): return {}
        far = {x: (np.linalg.norm(z['feet'][x]['to'] - a['feet'][x]['to']), abs((z['feet'][x]['yaw'] - a['feet'][x]['yaw'] + 180) % 360 - 180)) for x in SIDES}
        if any(d < .015 and y < 5 for d, y in far.values()): return {}
        first = max(SIDES, key=lambda x: np.linalg.norm((a['feet'][x]['to'] - a['root'])[:2])); return {x: (.03, .47) if x == first else (.50, .47) for x in SIDES}

    def foot(self, t, x):
        """State of a foot, how much it is bound to its place (0 to 1) and how high it is lifted."""
        i, u = self.between(t); a, z = self.keys[i]['feet'][x], self.keys[i + 1]['feet'][x]
        if a is None and z is None: return None, 0., 0.
        if a is None: return z, float(soft((u - .1) / .9)), 0.
        if z is None: return a, 1 - float(soft(u / .9)), 0.
        far = z['to'] - a['to']; d = np.linalg.norm(far); yaw = (z['yaw'] - a['yaw'] + 180) % 360 - 180; part = lambda k, v: a[k] + (z[k] - a[k]) * v
        if (self.keys[i]['dense'] and self.keys[i + 1]['dense']) or (d < .015 and abs(yaw) < 5):
            v = u if self.keys[i]['dense'] and self.keys[i + 1]['dense'] else float(soft(u)); return dict(a, to=a['to'] + far * v, yaw=a['yaw'] + yaw * v, heel=part('heel', v), roll=part('roll', v)), 1., 0.
        go, long_ = self.steps(i).get(x, (.14, .86)); v = float(np.clip((u - go) / long_, 0, 1)); e = v * v * (3 - 2 * v); fwd = Z(a['yaw'] + yaw * e) @ [0, -1, 0]; ahead = float(far @ fwd / max(d, 1e-6)); size = min(1, d / .30); up = min(.11, .03 + .16 * d + .0003 * abs(yaw)) * np.sin(np.pi * v) ** .9
        off, on = np.sin(np.pi * min(v / .62, 1)) ** 2, np.sin(np.pi * np.clip((v - .5) / .5, 0, 1)) ** 2; heel = part('heel', e) + size * (max(ahead, .25) * 32 * off - max(ahead, 0) * 14 * on + max(-ahead, 0) * 20 * on)
        return dict(a, to=a['to'] + far * e, yaw=a['yaw'] + yaw * e, heel=heel, roll=part('roll', e)), 1., up

    def ankle(self, st, x, up):
        l = self.b.leg[x]; flat = Z(st['yaw']); heel = st['heel']; M = flat @ X(heel) @ Y(st['roll']); rest = np.array([0, 0, l['up']]); piv = l['ball'] * [0, 1, 1] if heel > 0 else np.array([0, l['heel'], -l['up']])
        return st['to'] + [0, 0, up] + rest + flat @ piv - M @ piv, M, flat @ X(heel * np.clip(up / .05, 0, 1)) if heel > 0 else M

    # ---- one drawing
    def at(self, t):
        b, K = self.b, self.keys; i, u = self.between(t); p = copy.copy(K[i if u < .5 else i + 1]['p']); p._mesh = None; p.notes = []; p.angles = {k: dict(v) for k, v in p.angles.items()}; p.s = copy.deepcopy(p.s); p.s['moving'] = True
        L = {n: self.turn(t, group(n), lambda j, n=n: K[j]['L'][n], n[-1] if group(n) in ('shoulder', 'elbow', 'wrist') else None) for n in ORDER}; root = self.moved(t, 'hips', lambda j: K[j]['root']); feet = {}
        for x in SIDES: st, bound, up = self.foot(t, x); feet[x] = (st, bound, up) + (self.ankle(st, x, up) if st else ())
        air = [x for x in SIDES if feet[x][2] > 0]
        if len(air) == 1:                                             # one foot in the air: the weight goes over the other
            stand = feet['L' if air[0] == 'R' else 'R']
            if stand[0]: v = stand[3] - root; side = unit((L['root'] @ [1, 0, 0]) * [1, 1, 0]); root = root + side * np.clip((v @ side) * .45, -.06, .06) * min(1, feet[air[0]][2] / .05)
        for x in SIDES + SIDES:                                       # not higher than the legs reach
            if feet[x][1] < .999: continue
            l = b.leg[x]; H = root + L['root'] @ (b.pivot['upperleg02.' + x] - b.J['root']); A = feet[x][3]; over = H[2] - A[2] - max(.02, ((l['L1'] + l['L2']) * np.cos(np.radians(2.5))) ** 2 - np.sum((H - A)[:2] ** 2)) ** .5
            if over > -.005: root = root - [0, 0, over if over > .005 else (over + .005) ** 2 / .02]
        G, P = forward(b, L, root); C = G['spine01']                  # the head keeps its direction in the room, the neck follows
        full = C.T @ self.turn(t, 'head', lambda j: K[j]['p'].bones[0]['head']); a = np.degrees(np.linalg.norm(log(full))); full = part_way(full, 80 / a) if a > 80 else full
        for n, h in zip(('neck01', 'neck02', 'neck03', 'head'), (.22, .44, .66, 1)): L[n] = G[PARENT[n]].T @ (C @ part_way(full, h)); G[n] = G[PARENT[n]] @ L[n]
        G, P = forward(b, L, root); f = full @ [0, -1, 0]; p.angles['head'] = dict(turn=float(np.degrees(np.arctan2(f[0], -f[1]))), nod=float(-np.degrees(np.arcsin(np.clip(f[2], -1, 1)))), tilt=0.)
        for x in SIDES: self.leg(p, x, G, P, feet[x])
        self.come, self.lines = {}, {}
        on_arm = lambda x: any(k['hands'][x] and (k['hands'][x]['bone'] or '').startswith(('upperarm', 'lowerarm', 'wrist')) for k in K)
        for x in sorted(SIDES, key=on_arm): self.arm(p, x, t, G, P, L)
        for x in SIDES: self.in_hand(p, self.when(t, x)[0], x, G)
        f = G['root'] @ [0, -1, 0]; p.root, p.hips, p.at, p.face = root, G['root'], root * [1, 1, 0], float(np.degrees(np.arctan2(f[0], -f[1]))); p.R = Z(p.face); p.set_bones(G, P)
        for k in ('bend', 'lean', 'twist'): p.s['spine'][k] = float(self.moved(t, 'chest', lambda j: np.array([K[j]['p'].s['spine'].get(k, 0.)], float))[0])
        return p

    def leg(self, p, x, G, P, foot):
        b, e, l = self.b, '.' + x, self.b.leg[x]; st, bound = foot[:2]; H = P['upperleg02' + e]; R0 = G['root']
        if bound > 0:
            A, M, toes = foot[3:6]; flat = Z(st['yaw']); hint = unit(flat @ [0, -1, 0] + .35 * R0 @ [0, -1, 0]) if st.get('knee') is None else p.way(st['knee'], x) if isinstance(st['knee'], str) else unit(p.point(st['knee']) - H)
            if bound < 1: k = P['lowerleg01' + e] - (H + P['foot' + e]) / 2 + 1e-4 * R0 @ [0, -1, 0]; hint = unit(hint * bound + unit(k) * (1 - bound)); A = P['foot' + e] + (A - P['foot' + e]) * bound; bent = M.T @ toes; M = mix(G['foot' + e], M, bound); toes = M @ part_way(bent, bound)
            L1, L2 = l['L1'], l['L2']; v = A - H; D = np.linalg.norm(v); w = unit(v)
            if D > L1 + L2 + .006: p.notes.append('%s foot does not reach: %.0f cm are missing' % ('left' if x == 'L' else 'right', (D - L1 - L2) * 100))
            D = np.clip(D, abs(L1 - L2) + .01, (L1 + L2) * .9995); n = unit(hint - (hint @ w) * w); c = (L1 ** 2 + D ** 2 - L2 ** 2) / (2 * L1 * D); Q = H + L1 * (c * w + max(0, 1 - c * c) ** .5 * n); d, sh = unit(Q - H), unit(H + w * D - Q)
            hinge = np.cross(d, -unit(n - (n @ d) * d)); G['upperleg02' + e] = frame(d, hinge) @ frame(l['d'], l['h']).T; G['lowerleg01' + e] = frame(sh, hinge) @ frame(l['f'], l['h']).T; G['foot' + e] = M; G['toes' + e] = toes
            for n_, m in (('lowerleg01', 'upperleg02'), ('foot', 'lowerleg01'), ('toes', 'foot')): P[n_ + e] = P[m + e] + G[m + e] @ (b.pivot[n_ + e] - b.pivot[m + e])
        d, sh = G['upperleg02' + e] @ l['d'], G['lowerleg01' + e] @ l['f']; p.angles['leg' + e] = dict(knee=float(angle(d, sh)) * (1 if np.cross(d, sh) @ (G['upperleg02' + e] @ l['h']) >= 0 else -1), foot=90 - float(angle(-sh, G['foot' + e] @ [0, -1, 0])), hip=float(angle(d, -R0[:, 2])))

    # ---- hands
    def held(self, i, x, G, P):
        """Wrist, hand and elbow of a hand that is on something in pose i."""
        h = self.keys[i]['hands'][x]
        if h is None: return None
        if h['bone'] is None: return h['W'], h['G'], h['E']
        g, o = G[h['bone']], P[h['bone']]; return o + g @ h['W'], g @ h['G'], o + g @ h['E']

    def when(self, t, x):
        """The time of a hand. On its way to a thing it starts with the shoulder and ends last: the whole arm carries it, so it has more drawings than a wrist alone."""
        i, u, _ = self.place(t, 'wrist', x); K = self.keys; way = lambda j: (K[j]['hands'][x] is None) != (K[j + 1]['hands'][x] is None) and (K[j]['hands'][x] or K[j + 1]['hands'][x])['bone'] is None
        j = i if way(i) and 0 < u < 1 else self.place(t, 'shoulder', x)[0]
        if not way(j) or (j < i and u > 0): return i, u
        go, end = self.times(j, 'shoulder', x)[0], self.times(j, 'wrist', x)[1]; return j, float(np.clip((t - go) / max(1e-6, end - go), 0, 1))

    def reach(self, i, x, u, G, P, W, R, E, goal, out, L):
        """Out to a thing, or back from it. Where nothing stands before the body, the hand goes as recorded people take it: low and out in front (handways.py). At a table that bow would go through the top: there the elbow bends
        first, the hand comes up close to the body, then the forearm opens and the hand goes to the thing, from above if it lies higher, straight and then down if it lies lower. The fingers open on the way, widest at about two thirds of it, and close on the thing."""
        e = '.' + x; g, o = self.keys[i if out else i + 1]['p'].bones; a = P['spine01'] + G['spine01'] @ (g['spine01'].T @ (o['wrist' + e] - o['spine01'])); z = goal[0]; far = np.linalg.norm(z - a); w = u if out else 1 - u
        v = w * w * (3 - 2 * w); wide_ = float(np.clip((np.linalg.norm(z - P['upperarm02' + e]) / (self.b.arm[x]['L1'] + self.b.arm[x]['L2']) - .66) / .2, 0, 1))      # 1: the arm is long at the thing. 0: the hand stays near the body (a watch, a button), and goes there the short way
        c = a + (z - a) * [1, 1, 0] * ((.30 if z[2] > a[2] else .70) * wide_ + .62 * (1 - wide_)); c[2] = (max(a[2], z[2]) + .05 * min(1, far / .3)) * wide_ + (a[2] + (z[2] - a[2]) * .42) * (1 - wide_)
        if not out: c = a + (z - a) * [.30, .30, .55]                 # what lets go falls back to the body by the short way, it does not swing round
        way = (1 - v) ** 2 * a + 2 * v * (1 - v) * c + v * v * z
        if self.open_(i, x, a, z, P): way, wide_ = handways.way(a, z, v, *self.arm_of(P, x)), 0.
        if not out: F = G['lowerarm01' + e]; R = F @ mix(F.T @ R, g['lowerarm01' + e].T @ g['wrist' + e], float(soft((1 - w) / .4)))      # a hand that lets go hangs from its wrist at once; it does not stay bent as it lay
        k = float(soft(w / .25)); side = G['spine01'] @ np.array([.5 if x == 'L' else -.5, 1., 0]); E = E + side * (.14 if out else .05) * (.3 + .7 * wide_) * np.sin(np.pi * min(1, w / .8)); late = float(soft((w - .35) / .65 if out else (w - .62) / .38)); shape = self.keys[i + 1 if out else i]['s'].get('hand.' + x, {})
        wide = float(soft(w / .6) * (1 - .75 * soft((w - .7) / .3))) * (.8 if shape.get('hold') else .55 if shape.get('shape') in ('pinch', 'claw', 'cup') else 0)
        if wide > .01:
            H = hand(self.b, x, 'cup')[0]; H2 = hand(self.b, x, 'spread')[0]
            for n in ORDER:
                if n.endswith(e) and n.startswith(('finger', 'metacarpal')):
                    M = mix(H[PARENT[n]].T @ H[n] if PARENT[n] in H else H[n], H2[PARENT[n]].T @ H2[n] if PARENT[n] in H2 else H2[n], .5); L[n] = mix(L[n], M, wide); q = PARENT[n]; G[n] = G[q] @ L[n]; P[n] = P[q] + G[q] @ (self.b.pivot[n] - self.b.pivot[q])
        return W + (way - W) * k, mix(R, goal[1], late), E + (goal[2] - E) * float(soft(w)), max(k, 1e-3)

    def arm_of(self, P, x): return P['upperarm02.' + x], self.b.arm[x]['L1'] + self.b.arm[x]['L2'], elbows.chest(self.trunk_of(P)), 'left' if x == 'L' else 'right'

    def open_(self, i, x, a, z, P):
        """Is there room before the body for a hand that swings out? Not for somebody who sits (there is a table more often than not, and few were recorded like that), and not where a thing of the scene stands in this way.
        Nobody knows what stands there (no storyboard with a floor plan uses this take yet): then something far out at the height of a table lies on one."""
        c = self.keys[i].setdefault('open', {})
        if x not in c:
            S, long = self.arm_of(P, x)[:2]; far, high = np.linalg.norm((z - S)[:2]) / long, z[2] - self.keys[i]['p'].floor
            way = np.array([handways.way(a, z, v, *self.arm_of(P, x)) for v in handways.SHARES[1:-1]])
            c[x] = not any(k['s'].get('seat') for k in self.keys[i:i + 2]) and not any(((way > lo - [.08, .08, .5]) & (way < hi + [.08, .08, .04])).all(1).any() for lo, hi in self.things) and (self.knows or far < .5 or not .55 < high < 1.12)
        return c[x]

    @staticmethod
    def trunk_of(P): return {'spine top': P['spine01'], 'neck': P['neck01'], 'left collar bone': P['clavicle.L'], 'right collar bone': P['clavicle.R']}

    def ordered(self, i, x):
        """So many degrees the elbow of pose i points farther away than people let it. Somebody wants it like that, then the way there may go as far."""
        k = self.keys[i]; c = k.setdefault('ordered', {})
        if x not in c:
            P, e, n = k['p'].P, '.' + x, 'left' if x == 'L' else 'right'
            q = elbows.ask({n + ' shoulder': P['upperarm02' + e], n + ' elbow': P['lowerarm01' + e], n + ' wrist': P['wrist' + e]}, n, elbows.chest(self.trunk_of(P))); c[x] = max(0., q['off'] - max(q['most'], elbows.FREE)) if q else 0.
        return c[x]

    def arm(self, p, x, t, G, P, L):
        b, e, a = self.b, '.' + x, self.b.arm[x]; i, u = self.when(t, x); ka, kz = self.keys[i]['hands'][x], self.keys[i + 1]['hands'][x]; ha, hz = self.held(i, x, G, P), self.held(i + 1, x, G, P); W, R, E, S = P['wrist' + e], G['wrist' + e], P['lowerarm01' + e], P['upperarm02' + e]; s = 0.
        same = self.carries(i, x)
        if ha and hz and ka['bone'] == kz['bone'] and np.linalg.norm(ha[0] - hz[0]) < .02: v = float(soft(u)); W, R, E, s = ha[0] + (hz[0] - ha[0]) * v, mix(ha[1], hz[1], v), ha[2] + (hz[2] - ha[2]) * v, 1.
        elif not same and (ha is None) != (hz is None) and ((kz if hz else ka)['bone'] is None or hz is None and 'leg' in str(ka['bone'])): W, R, E, s = self.reach(i, x, u, G, P, W, R, E, hz or ha, bool(hz), L)
        else:
            size = 1. if ha and hz else .55                           # it lifts off first and comes down from above, it does not slide
            for h, w in ((ha, 1 - float(soft(u / .5))), (hz, float(soft((u - .35) / .65)))):
                if h and w > 0: W = W + (h[0] - W) * w; R = mix(R, h[1], w); E = E + (h[2] - E) * w; s = max(s, w)
            if s > 0 and not same: far = min(1, 2.5 * np.linalg.norm(hz[0] - ha[0])) if ha and hz else 1; W = W - R @ a['n'] * .075 * size * far * (np.sin(np.pi * u) if ha and hz else np.sin(np.pi * s))
        if same:                                                      # it holds something: the hand goes round the thing, not the thing with the hand
            A, Z_ = ((h[0], h[1]) if h else (k['p'].P['wrist' + e], k['p'].G['wrist' + e]) for h, k in ((ha, self.keys[i]), (hz, self.keys[i + 1]))); near, far = np.linalg.norm(W - A[0]), np.linalg.norm(W - Z_[0]); v = float(soft(u)) if near + far < .04 else float(near / (near + far)); self.come[x] = v
            if 0 < u < 1: R, W = self.round_it(i, x, A[1], Z_[1], R, W, v); s = max(s, 1e-3)
        on_way = (ha is None) != (hz is None) and 0 < u < 1 and not same
        lift = self.lift.get((x, round(t, 3)))
        if lift is not None: W = W + lift; s = max(s, 1e-3)
        if s > 0:
            if 0 < u < 1: chest = elbows.chest(self.trunk_of(P)); more_ = (1 - u) * self.ordered(i, x) + u * self.ordered(i + 1, x)
            L1, L2 = a['L1'], a['L2']; W0, R0, E0, off = W, R, E, 0.; row = b.pivot['finger3-1' + e] - b.pivot['wrist' + e]
            for again in range(5):
                v = W - S; D = np.linalg.norm(v); w = unit(v); far = D - L1 - L2; D = np.clip(D, abs(L1 - L2) + .03, (L1 + L2) * .9995); c = (L1 ** 2 + D ** 2 - L2 ** 2) / (2 * L1 * D); n = E0 - S; n = unit(n - (n @ w) * w); si = max(0, 1 - c * c) ** .5; high = (S + L1 * (c * w + si * n))[2] - (S[2] - .38 * L1) - max(0, W[2] - S[2] + .22)
                if on_way and high > 0: nd = -np.array([0, 0, 1.]); nd = nd - (nd @ w) * w; n = unit(n + nd / max(1e-6, np.linalg.norm(nd)) * min(2.5, high / .06))      # an elbow does not fly up to the shoulder while the hand is low
                if 0 < u < 1: U = c * w + si * n; n = elbows.keep(n, w, U, unit(w * D - L1 * U), chest, 'left' if x == 'L' else 'right', more_)      # nor does it stand out like a wing where people let it hang
                E = S + L1 * (c * w + si * n); d, f = unit(E - S), unit(S + w * D - E)
                m, U, F = measure_arm(b, x, G['spine01'], d, f, R); more = -m['bend'] - 66
                if s < .5 or (more < 1 and off == 0): break         # bent back too far: the heel of the hand comes off, the fingers stay
                off = float(np.clip(off + more * .8, 0, 55)); R = rot(np.cross(R0 @ a['g'], R0 @ a['n']), off) @ R0; W = W0 + R0 @ row - R @ row
            if far > .006 and s > .9: p.notes.append('%s hand does not reach: %.0f cm are missing' % ('left' if x == 'L' else 'right', far * 100))
            G['upperarm02' + e], G['lowerarm01' + e], G['wrist' + e] = U, F, R; P['lowerarm01' + e] = S + U @ (b.pivot['lowerarm01' + e] - b.pivot['upperarm02' + e]); P['wrist' + e] = P['lowerarm01' + e] + F @ (b.pivot['wrist' + e] - b.pivot['lowerarm01' + e]); back = R0 @ R.T
            for n in ORDER:
                if n.endswith(e) and n.startswith(('finger', 'metacarpal')): q = PARENT[n]; G[n] = G[q] @ L[n] if not (off and n[6:9] in ('2-1', '3-1', '4-1', '5-1')) else back @ G[q] @ L[n]; P[n] = P[q] + G[q] @ (b.pivot[n] - b.pivot[q])
        else: d, f = G['upperarm02' + e] @ a['d'], G['lowerarm01' + e] @ a['f']; h = G['upperarm02' + e] @ a['h']; f = f if angle(d, f) > .5 else rot(h, .5) @ d; m, _, _ = measure_arm(b, x, G['spine01'], d, f, G['wrist' + e])
        p.angles['arm' + e] = {k: float(v) for k, v in m.items() if v is not None}
