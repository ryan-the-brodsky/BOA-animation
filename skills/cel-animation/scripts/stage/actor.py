"""Doll (doll.py) for large movements of the whole body: throwing, hitting, laughing. Three things more, each only if its curves are there:

    hips and chest in the ROOM      ht, hf, hl and ct, cf, cl: turned to his left, leaning forward (towards -y), leaning to +x. The spine between them follows by itself. So one can let the hips turn first and the chest later.
    arms by their joints            abR (0 hangs, 90 level with the shoulder), hzR (0 straight out to the side, 90 forward, less than 0 behind the chest), roR (upper arm turned: 0 forearm points forward, 90 up, less than 0 down or inwards), elR (elbow, 0 = straight).
                                    They belong to the chest: when the chest turns, the arm comes along. Hand: palmR, wristR, devR as in doll.py.
    hands on a thing                actor.grip = {'R': (weight, f)} with f(G, P) -> (place of the palm, way out of the palm, way of the fingers): the arm bends as it must. nwR: the palm looks to naR (0 down, 90 forward, 180 up) and noR (out), wrist and forearm find the way.
order: which arm is posed first ('RL': the right one carries the thing, the left one may follow it)."""
import numpy as np
import doll
import body as B
import pose as PO
from body import X, Y, Z, unit, frame, rot, part_way, angle


def euler(R):
    """R = Z(turn) Y(lean) X(tilt)"""
    lean = np.arcsin(np.clip(-R[2, 0], -1, 1)); return np.degrees([np.arctan2(R[1, 0], R[0, 0]), lean, np.arctan2(R[2, 1], R[2, 2])])


def rotvec(R): w, x, y, z = B.quat_(R); a = 2 * np.arctan2((x * x + y * y + z * z) ** .5, w); a = a - 2 * np.pi if a > np.pi else a; n = (x * x + y * y + z * z) ** .5 + 1e-12; return np.array([x, y, z]) / n * a


def spine(t, s, b):
    R = np.eye(3)
    for n, (e, l, k) in doll.SHARE.items(): R = R @ Z(t * k) @ Y(s * l) @ X(b * e)
    return R


def spine_for(R):
    """twist, side, bend of the five vertebrae so that the chest is turned by R against the hips."""
    p = euler(R)
    for _ in range(4):
        A = spine(*p); r = rotvec(A.T @ R); J = np.stack([rotvec(A.T @ spine(*(p + d))) for d in np.eye(3)], 1); p = p + np.linalg.lstsq(J, r, rcond=None)[0]
        if np.linalg.norm(r) < 1e-4: break
    return p


class Actor(doll.Doll):
    order = 'LR'
    def __init__(s, b): super().__init__(b); s.grip = {}

    def bones(s, v):
        v = {**doll.REST, **v}
        if 'ht' in v:
            hip = X(v['hf']) @ Y(v['hl']) @ Z(v['ht']); v['turn'], v['lean'], v['tilt'] = euler(hip); chest = X(v['cf']) @ Y(v['cl']) @ Z(v['ct']); v['twist'], v['side'], v['bend'] = spine_for(hip.T @ chest)
        s.v = v; sides = doll.SIDES; doll.SIDES = tuple(s.order)
        try: return super().bones(v)
        finally: doll.SIDES = sides

    def fingers(s, x, v):
        """As Doll.fingers, and `point`: the forefinger straight, whatever the others do."""
        out = super().fingers(x, v); k = v.get('point' + x, 0.)
        if k > 0:
            flat = super().fingers(x, {**v, 'fist' + x: 0., 'spread' + x: 0., 'flat' + x: 1.}); b = s.b
            for i in (1, 2, 3):
                n = 'finger2-%d.%s' % (i, x); L = out[n][0]; L = L @ part_way(L.T @ flat[n][0], min(1., k)); p = B.PARENT[n]; out[n] = (L, out[n][1] if i == 1 else out[p][1] + out[p][0] @ (b.pivot[n] - b.pivot[p]))
        return out

    def arm(s, x, v, G, P):
        if 'ab' + x not in v and x not in s.grip: return super().arm(x, v, G, P)
        b, e, a = s.b, '.' + x, s.b.arm[x]; q = a['q']; g = lambda k, z=0.: v.get(k + x, z); C0 = G['spine01']; P['clavicle' + e] = P['spine01'] + C0 @ (b.pivot['clavicle' + e] - b.pivot['spine01']); r = np.radians
        def girdle(d):
            u = C0.T @ d; el = float(angle(u, np.array([0, 0, -1.]))); up = np.clip((el - 35) * .26, 0, 32) + g('shrug'); fw = np.clip(-u[1] * 18, -14, 18) * np.sin(r(max(el, 25))); C = C0 @ Z(-q * fw) @ Y(-q * up); return C, P['clavicle' + e] + C @ (b.pivot['upperarm02' + e] - b.pivot['clavicle' + e])
        ab, hz, ro, el = r(g('ab', 10)), r(g('hz')), r(g('ro')), r(g('el', 15)); side, fwd, up = np.array([q, 0, 0.]), np.array([0, -1., 0]), np.array([0, 0, 1.]); flat = np.cos(hz) * side + np.sin(hz) * fwd; t = np.cos(hz) * fwd - np.sin(hz) * side; d = -np.cos(ab) * up + np.sin(ab) * flat; n = np.sin(ab) * up + np.cos(ab) * flat; f = np.cos(el) * d + np.sin(el) * (np.cos(ro) * t + np.sin(ro) * n); d, f = C0 @ d, C0 @ f
        C, S = girdle(d); shape = s.fingers(x, v); w = 0.; R = None
        if x in s.grip and s.grip[x][0] > 0:
            w, fn = s.grip[x]; to, out, way = fn(G, P); R = frame(way, out - (out @ unit(way)) * unit(way)) @ frame(a['g'], a['n']).T; palm = b.V[b.marks['palm' + e]] - b.pivot['wrist' + e]; W0 = S + d * a['L1'] + f * a['L2']; W = W0 + (to - R @ palm - W0) * w; E0 = S + d * a['L1']
            for _ in range(3):
                u = W - S; D = np.linalg.norm(u); s.short['hand' + e] = max(0., D - a['L1'] - a['L2']); D = np.clip(D, abs(a['L1'] - a['L2']) + .02, (a['L1'] + a['L2']) * .9995); u = unit(u); n = E0 - S; n = unit(n - (n @ u) * u); c = (a['L1'] ** 2 + D ** 2 - a['L2'] ** 2) / (2 * a['L1'] * D); Q = S + a['L1'] * (c * u + max(0, 1 - c * c) ** .5 * n); d, f = unit(Q - S), unit(S + u * D - Q); C, S = girdle(d)
        h = np.cross(d, f); h = unit(h if np.linalg.norm(h) > .05 else np.cross(d, C0 @ (np.cos(ro) * t + np.sin(ro) * n))); F = frame(f, h) @ frame(a['f'], a['h']).T; rest = np.degrees(np.arctan2(a['g'] @ unit(a['n'] - (a['n'] @ a['f']) * a['f']), a['g'] @ a['f']))
        hand = lambda pa, wr, dv: F @ rot(a['f'], (pa - a['pron']) * q) @ rot(np.cross(a['f'], a['n']), wr - rest) @ rot(a['n'], q * dv); pa, wr, dv = g('palm', 20), g('wrist', -6), g('dev')
        if g('nw') > 0:      # the palm looks where it should; a comfortable way there
            N = doll.way(g('na', 90), g('no'), q); best = None
            for p0 in range(-60, 91, 10):
                for w0 in range(-70, 61, 10):
                    k = 2 * (1 - (hand(p0, w0, dv) @ a['n']) @ N) + .10 * ((p0 - 10) / 80) ** 2 + .10 * ((w0 + 10) / 60) ** 2
                    if best is None or k < best[0]: best = k, p0, w0
            p_, w_ = best[1:]; cost = lambda p0, w0: 2 * (1 - (hand(p0, w0, dv) @ a['n']) @ N) + .10 * ((p0 - 10) / 80) ** 2 + .10 * ((w0 + 10) / 60) ** 2
            step = 5.
            while step > .2:
                c = [(cost(i, j), i, j) for i, j in ((float(np.clip(p_ + k * step, -75, 90)), float(np.clip(w_ + l * step, -72, 70))) for k, l in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))]; m = min(c, key=lambda z: z[0])
                if m[0] >= c[0][0] - 1e-9: step /= 2
                else: p_, w_ = m[1:]
            pa, wr = pa + (p_ - pa) * g('nw'), wr + (w_ - wr) * g('nw')
        s.hand = getattr(s, 'hand', {}); s.hand[x] = pa, wr; Gh = hand(pa, wr, dv)
        if w > 0: Gh = Gh @ part_way(Gh.T @ R, min(1., w))
        m, U, F = PO.measure_arm(b, x, C0, d, f, Gh); s.m = getattr(s, 'm', {}); s.m[x] = {k: float(z) for k, z in m.items()}; s.m[x]['behind'] = float(np.degrees(np.arcsin(np.clip(d @ C0[:, 1], -1, 1))))
        G.update({'clavicle' + e: C, 'upperarm02' + e: U, 'lowerarm01' + e: F, 'wrist' + e: Gh}); P['upperarm02' + e] = S
        for n_, m_ in (('lowerarm01', 'upperarm02'), ('wrist', 'lowerarm01')): P[n_ + e] = P[m_ + e] + G[m_ + e] @ (b.pivot[n_ + e] - b.pivot[m_ + e])
        for n_, (g_, p_) in shape.items(): G[n_], P[n_] = Gh @ g_, P['wrist' + e] + Gh @ p_

    def in_hand(s, G, P, x, radius, along=.02):
        """Middle of a ball that lies in the hand x."""
        a = s.b.arm[x]; e = '.' + x; return P['wrist' + e] + G['wrist' + e] @ (s.b.V[s.b.marks['palm' + e]] - s.b.pivot['wrist' + e] + a['n'] * (radius + .002) + a['g'] * along)


LIMIT = dict(raised=(178, 999), behind=(57, 999), elbow=(150, 3), forearm=(92, 92), bend=(80, 75), side=(24, 38))


def too_far(actor, slack=2.):
    """Joints of the arms outside what a person can do, in words."""
    out = []
    for x, m in getattr(actor, 'm', {}).items():
        T = dict(LIMIT, turn=(float(np.interp(m['raised'] or 0, [0, 90, 180], [88, 80, 60])), 102))      # in a throw the arm is turned out further than at rest
        for k, (hi, lo) in T.items():
            if k in m and m[k] is not None and (m[k] > hi + slack or m[k] < -lo - slack): out.append('%s %s %.0f' % (x, k, m[k]))
    return out + ['%s short %.0f mm' % (k, 1000 * v) for k, v in getattr(actor, 'short', {}).items() if v > .004]
