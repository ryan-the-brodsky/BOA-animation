"""A body for a drawn take: every joint has its own curve, like the dope sheet of an animator.

The person faces forward = -y; up = z; her own left = +x. All angles of limbs are directions in the ROOM, seen from the side:
0 hangs straight down, 90 points forward, 180 up, -90 back; `out` leans the limb away from the middle of the body. So a key can be read from a photograph or a recording.
A foot or a hand can be nailed to a place (`pin`), with a weight from 0 to 1: the limb then bends as it must, bones never change their length.

    c = Curves({'z': [(1, .70), (9, .68, 'flat')], ...});  c.at(3.5) -> {'z': .69, ...}
    d = Doll(body); G, P = d.pose(values)          turns and places of all bones, for body.skin"""
import sys
from pathlib import Path
import numpy as np
STAGE = Path(__file__).resolve().parent
for p in (str(STAGE), str(STAGE.parent)):
    if p not in sys.path: sys.path.insert(0, p)
import body as B, pose as PO
from body import X, Y, Z, SIDES, unit, frame, rot, part_way, angle


class Curve:
    """Through all keys (frame, value[, slope]). Between keys the way is a cubic; slopes are chosen so that nothing swings past a key by itself (Fritsch and Carlson), an extreme is always an extreme. slope 'flat' = 0, a number = units for one picture, 'line' = straight on from the key before."""
    def __init__(s, keys):
        k = sorted(keys, key=lambda q: q[0]); s.t = np.array([q[0] for q in k], float); s.v = np.array([q[1] for q in k], float); n = len(k); s.m = np.zeros(n)
        if n > 1:
            h = np.diff(s.t); d = np.diff(s.v) / h
            for i in range(1, n - 1):
                if d[i - 1] * d[i] > 0: a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; s.m[i] = (a + b) / (a / d[i - 1] + b / d[i])
            for i, q in enumerate(k):
                if len(q) > 2: s.m[i] = 0 if q[2] == 'flat' else (d[max(i - 1, 0)] if q[2] == 'line' else float(q[2]))
    def __call__(s, t):
        if t <= s.t[0]: return s.v[0]
        if t >= s.t[-1]: return s.v[-1]
        i = int(np.searchsorted(s.t, t, 'right') - 1); h = s.t[i + 1] - s.t[i]; u = (t - s.t[i]) / h
        return (2 * u ** 3 - 3 * u * u + 1) * s.v[i] + (u ** 3 - 2 * u * u + u) * h * s.m[i] + (3 * u * u - 2 * u ** 3) * s.v[i + 1] + (u ** 3 - u * u) * h * s.m[i + 1]


class Curves:
    def __init__(s, table): s.c = {k: Curve(v if isinstance(v, (list, tuple)) else [(0, v)]) for k, v in table.items()}
    def at(s, t): return {k: float(c(t)) for k, c in s.c.items()}


def way(ang, out, q):
    """Direction of a limb: angle in the side view, leaning out by `out` degrees; q = 1 left, -1 right."""
    a, o = np.radians(ang), np.radians(out); return np.array([q * np.sin(o), -np.sin(a) * np.cos(o), -np.cos(a) * np.cos(o)])


SHARE = dict(spine05=(.24, .24, .06), spine04=(.24, .24, .12), spine03=(.20, .22, .22), spine02=(.18, .18, .32), spine01=(.14, .12, .28))
REST = dict(s=0, c=0, z=.7, tilt=0, lean=0, turn=0, bend=0, side=0, twist=0, hyaw=0, hnod=0, hroll=0, jaw=0,
            shrugL=0, shrugR=0, uaL=0, uoL=8, faL=20, foL=0, palmL=20, wristL=-6, devL=0, uaR=0, uoR=8, faR=20, foR=0, palmR=20, wristR=-6, devR=0,
            thL=0, toL=2, bnL=5, ftL=0, fyL=6, thR=0, toR=2, bnR=5, ftR=0, fyR=6, tsL=0, tsR=0,
            pinhL=0, hsL=0, hcL=0, hzL=0, hyL=0, hpL=0, ehsL=-.3, ehcL=.6, ehzL=.5, pinhR=0, hsR=0, hcR=0, hzR=0, hyR=0, hpR=0, ehsR=-.3, ehcR=.6, ehzR=.5,
            pinfL=0, fsL=0, fcL=0, fzL=0, pinfR=0, fsR=0, fcR=0, fzR=0, fistL=0, fistR=0, flatL=0, flatR=0, spreadL=0, spreadR=0, holdL=0, holdR=0, slantL=0, slantR=0)
"""s forward, c to her left, z height of the middle between the hip joints. tilt, lean, turn: hips. bend, side, twist: spine. hyaw (to her left), hnod (down), hroll: where the head points in the room.
ua, fa: upper arm, forearm; uo, fo: outward. palm: turn of the forearm (0 thumb forward, 90 palm back). th, bn, ft: thigh, bend of the knee, foot (0 flat on the floor, 90 toes straight down); fy toes outward; ts toes bent back.
pinh: the palm lies at (hs, hc, hz), fingers point hy degrees inward from forward, hp lifts the heel of the hand; eh*: where the elbow goes (forward, out, up). pinf: the foot stands with its ankle over (fs, fc), sole at height fz; with the heel up it turns on its ball."""


class Doll:
    def __init__(s, b):
        s.b = b; s.hands = {(x, n): PO.hand(b, x, n) for x in SIDES for n in ('relaxed', 'fist', 'flat', 'spread')}

    def pose(s, v): return B.complete(s.b, *s.bones(v))

    def bones(s, v):
        b = s.b; v = {**REST, **v}; G = {'root': Z(v['turn']) @ Y(v['lean']) @ X(v['tilt'])}; P = {'root': np.array([v['c'], -v['s'], v['z']], float)}
        for n, (e, l, t) in SHARE.items(): p = B.PARENT[n]; P[n] = P[p] + G[p] @ (b.pivot[n] - b.pivot[p]); G[n] = G[p] @ Z(v['twist'] * t) @ Y(v['side'] * l) @ X(v['bend'] * e)
        C = G['spine01']; full = C.T @ Z(v['hyaw']) @ X(v['hnod']) @ Y(v['hroll'])      # the head keeps its direction in the room, the neck follows
        q = B.quat_(full); a = 2 * np.degrees(np.arccos(min(1., abs(q[0])))); s.neck = a; full = part_way(full, 88 / a) if a > 88 else full
        for n, h in zip(('neck01', 'neck02', 'neck03', 'head'), (.22, .44, .66, 1)): p = B.PARENT[n]; P[n] = P[p] + G[p] @ (b.pivot[n] - b.pivot[p]); G[n] = C @ part_way(full, h)
        G['jaw'] = G['head'] @ X(v['jaw']); P['jaw'] = P['head'] + G['head'] @ (b.pivot['jaw'] - b.pivot['head'])
        for x in SIDES: G['eye.' + x] = G['head']; P['eye.' + x] = P['head'] + G['head'] @ (b.pivot['eye.' + x] - b.pivot['head'])
        s.short = {}
        for x in SIDES: s.leg(x, v, G, P); s.arm(x, v, G, P)
        return G, P

    def leg(s, x, v, G, P):
        b, e, l, q = s.b, '.' + x, s.b.leg[x], 1 if x == 'L' else -1; H = P['root'] + G['root'] @ (b.pivot['upperleg02' + e] - b.J['root']); g = lambda k: v[k + x]
        d = way(g('th'), g('to'), q); fwd = unit(way(g('th') + 90, 0, q)); fwd = unit(fwd - (fwd @ d) * d); h = np.cross(d, fwd); sh = rot(h, -g('bn')) @ d; K = H + d * l['L1']; A = K + sh * l['L2']
        w = g('pinf')
        if w > 0:
            piv = l['ball'] * [0, 1, 1] if g('ft') > 0 else np.array([0, l['heel'], -l['up']]); flat = Z(q * g('fy')); nail = np.array([g('fc'), -g('fs'), g('fz') + l['up']]) + flat @ piv - flat @ X(g('ft')) @ piv; A = A + (nail - A) * w; u = A - H; D = np.linalg.norm(u); s.short['foot' + e] = max(0., D - l['L1'] - l['L2']) * w; D = np.clip(D, abs(l['L1'] - l['L2']) + .01, (l['L1'] + l['L2']) * .9995); u = unit(u); f = unit(way(g('th') + 90, g('to') * .5, q) + .001 * fwd)
            f = unit(K - (H + A) / 2) if w < .5 and g('bn') > 12 else f; n = unit(f - (f @ u) * u); c = (l['L1'] ** 2 + D ** 2 - l['L2'] ** 2) / (2 * l['L1'] * D); K = H + l['L1'] * (c * u + max(0, 1 - c * c) ** .5 * n); d, sh = unit(K - H), unit(H + u * D - K); fwd = n
        hinge = np.cross(d, -unit(fwd - (fwd @ d) * d)); T = frame(d, hinge) @ frame(l['d'], l['h']).T; S = frame(sh, hinge) @ frame(l['f'], l['h']).T; M = Z(q * g('fy')) @ X(g('ft')); top = P['root']
        G.update({'upperleg02' + e: T, 'lowerleg01' + e: S, 'foot' + e: M, 'toes' + e: M @ X(-g('ts'))}); P['upperleg02' + e] = H
        for n, m in (('lowerleg01', 'upperleg02'), ('foot', 'lowerleg01'), ('toes', 'foot')): P[n + e] = P[m + e] + G[m + e] @ (b.pivot[n + e] - b.pivot[m + e])
        s.ankle = getattr(s, 'ankle', {}); s.ankle[x] = float(90 - angle(-(S @ l['f']), M @ [0, -1, 0]))

    def arm(s, x, v, G, P):
        b, e, a = s.b, '.' + x, s.b.arm[x]; q = a['q']; g = lambda k: v[k + x]; C0 = G['spine01']; P['clavicle' + e] = P['spine01'] + C0 @ (b.pivot['clavicle' + e] - b.pivot['spine01'])
        def girdle(d):
            u = C0.T @ d; el = float(angle(u, np.array([0, 0, -1.]))); up = np.clip((el - 35) * .26, 0, 32) + g('shrug'); fw = np.clip(-u[1] * 18, -14, 18) * np.sin(np.radians(max(el, 25))); C = C0 @ Z(-q * fw) @ Y(-q * up); return C, P['clavicle' + e] + C @ (b.pivot['upperarm02' + e] - b.pivot['clavicle' + e])
        d, f = way(g('ua'), g('uo'), q), way(g('fa'), g('fo'), q); C, S = girdle(d); w = g('pinh'); shape = s.fingers(x, v)
        E = S + d * a['L1']; W = E + f * a['L2']; Gh = None
        if w > 0:
            F0 = np.stack([way(90, -g('hy'), q), np.array([0, 0, -1.])], 1); R = frame(F0[:, 0], F0[:, 1]) @ frame(a['g'], a['n']).T; ax = np.cross(F0[:, 0], [0, 0, 1.]); R = rot(ax, -g('hp')) @ R; palm = b.V[b.marks['palm' + e]] - b.pivot['wrist' + e]; to = np.array([g('hc'), -g('hs'), g('hz')]) - R @ palm; W = W + (to - W) * w
            for _ in range(3):
                u = W - S; D = np.linalg.norm(u); s.short['hand' + e] = max(0., D - a['L1'] - a['L2']) * w; D = np.clip(D, abs(a['L1'] - a['L2']) + .02, (a['L1'] + a['L2']) * .9995); u = unit(u); hint = unit(np.array([q * g('ehc'), -g('ehs'), g('ehz')])); hint = unit(hint * w + unit(E - (S + W) / 2 + 1e-5) * (1 - w)); n = unit(hint - (hint @ u) * u); c = (a['L1'] ** 2 + D ** 2 - a['L2'] ** 2) / (2 * a['L1'] * D)
                Q = S + a['L1'] * (c * u + max(0, 1 - c * c) ** .5 * n); d, f = unit(Q - S), unit(S + u * D - Q); C, S = girdle(d)
        h = np.cross(d, f); h = unit(h + .06 * np.array([-1., 0, 0]) * (np.linalg.norm(h) < .2)); h = unit(h - (h @ d) * d); F = frame(f, h) @ frame(a['f'], a['h']).T; tw = (g('palm') - a['pron']) * q; rest = np.degrees(np.arctan2(a['g'] @ unit(a['n'] - (a['n'] @ a['f']) * a['f']), a['g'] @ a['f']))
        Gh = F @ rot(a['f'], tw) @ rot(np.cross(a['f'], a['n']), g('wrist') - rest) @ rot(a['n'], q * g('dev'))
        if w > 0: Gh = Gh @ part_way(Gh.T @ R, min(1., w * 1.0))
        m, U, F = PO.measure_arm(b, x, C0, d, f, Gh); s.m = getattr(s, 'm', {}); s.m[x] = {k: float(r) for k, r in m.items()}
        G.update({'clavicle' + e: C, 'upperarm02' + e: U, 'lowerarm01' + e: F, 'wrist' + e: Gh}); P['upperarm02' + e] = S
        for n, m_ in (('lowerarm01', 'upperarm02'), ('wrist', 'lowerarm01')): P[n + e] = P[m_ + e] + G[m_ + e] @ (b.pivot[n + e] - b.pivot[m_ + e])
        for n, (g_, p_) in shape.items(): G[n], P[n] = Gh @ g_, P['wrist' + e] + Gh @ p_

    def fingers(s, x, v):
        """Between loose, fist, flat and spread, bone for bone (turns seen from the wrist). hold: how thick the thing is that this hand holds, in metres: then it is closed round it, as in pose.py."""
        now = s.__dict__.setdefault('holding', {}); now.pop(x, None)
        if v['hold' + x] > 0: now[x] = PO.hand(s.b, x, hold=round(float(v['hold' + x]), 3), slant=float(v['slant' + x])); return {n: (g, now[x][1][n]) for n, g in now[x][0].items() if not n.startswith('tip')}
        A, PA, _ = s.hands[x, 'relaxed']; names = [n for n in A if not n.startswith('tip')]; L = {n: A[n] for n in names}; out = {}; b = s.b; W = b.pivot['wrist.' + x]
        for k in ('fist', 'flat', 'spread'):
            t = v[k + x]
            if t > 0: Q = s.hands[x, k][0]; L = {n: L[n] @ part_way(L[n].T @ Q[n], min(1., t)) for n in names}
        def place(n):
            if n not in out: p = B.PARENT[n]; out[n] = (L[n], b.pivot[n] - W if p not in L else place(p) + L[p] @ (b.pivot[n] - b.pivot[p]))
            return out[n][1]
        for n in names: place(n)
        return out

