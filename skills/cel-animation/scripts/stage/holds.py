"""How a hand closes round a thing. Not from our own head: the way of every finger bone, and how the thing lies in the hand, are the averages of real grips (assets/natural/holds.json: 28 people, their hands measured
round real things; ContactPose, Brahmbhatt and others 2020, MIT licence). A stick lies slantwise through the hand, 55 to 60 degrees off from square, and the thumb closes on it from the other side, not up along it.
Then our own hand closes until its skin touches: the thing is laid on the palm, each finger bends on until it lies against it, last the thumb. In life the tips of the thumb and of at least two fingers are 1 to 10 mm from the thing."""
import json
from functools import lru_cache
from pathlib import Path
import numpy as np
from body import cross, rot, unit

FILE = Path(__file__).resolve().parents[2] / 'assets' / 'natural' / 'holds.json'
ROUND = (('toothbrush', .012), ('flashlight', .021), ('hammer', .029), ('bottle', .060), ('glass', .077))      # what people did with round things, by how thick they are: metres
CRUMB = .005                                                   # metres: what lies before a held thing by less than this, and hangs on nothing that lies before it by more, is a crumb of the palm
SINK, STILL, MOST = .0015, .012, (92, 112, 82)                 # metres the skin gives way; metres from the skin that still count as touching; degrees each joint of a finger bends at most
TILTS, SQUARE = (0., 18., 36.), 18.                                     # degrees: a stick may also lie more square in the hand than people like it best


@lru_cache(1)
def real(): return json.loads(FILE.read_text())


def names(): return sorted(real())


@lru_cache(64)
def way(hold):
    """"hold": how thick a round thing is, in metres, or the name of a thing people were measured with -> bones (finger, bone, [along the hand, out of the palm, to the thumb]), axis, line, face, width and depth in metres"""
    T = real()
    if isinstance(hold, str):
        if hold not in T: raise SystemExit('No hold is called "%s". There are: %s, or a number: how thick a round thing is where the hand is, in metres.' % (hold, ', '.join(names())))
        q = T[hold]; return np.array(q['bones']), np.array(q['axis']), np.array(q['line']), np.array(q['face']), q['across'][0] / 1000, q['across'][1] / 1000
    if not .002 <= hold <= .16: raise SystemExit('"hold": %s. That is how thick the thing is where the hand is, in metres: .012 a spoon, .03 a broom, .08 a glass.' % hold)
    n, d = zip(*ROUND); i = int(np.clip(np.searchsorted(d, hold), 1, len(d) - 1)); u = float(np.clip((hold - d[i - 1]) / (d[i] - d[i - 1]), 0, 1)); a, b = T[n[i - 1]], T[n[i]]
    mix = lambda k: np.array(a[k]) * (1 - u) + np.array(b[k]) * u; w = mix('bones'); line = mix('line'); line[1] += max(0, hold - d[-1]) / 2 / .094
    return w / np.linalg.norm(w, axis=-1, keepdims=True), unit(mix('axis')), line, unit(mix('face')), hold, hold


def slants(hold):
    """How many degrees more square than people like it best the thing may lie in the hand, so that the arm has it easy. Quite square nobody holds it: the knuckles stand slantwise."""
    a = way(hold)[1]; own_ = np.degrees(np.arctan2(a[0], a[2])); return [t for t in TILTS if not t or own_ - t > SQUARE]


class Thing:
    """A long thing with the same cross-section everywhere: round, or a rounded box."""

    def __init__(self, axis, at, face, wide, deep):
        self.u = unit(axis); f = face - (face @ self.u) * self.u; self.f = unit(f if np.linalg.norm(f) > 1e-3 else cross(self.u, [.3, .5, .81])); self.t = cross(self.u, self.f); self.at, self.half, self.soft = np.array(at, float), np.array([wide, deep]) / 2, min(wide, deep) / 2 * (1 if abs(wide - deep) < 1e-6 else .85)

    def far(self, X):
        """How far these places are from its surface; less than nothing: inside."""
        X = np.asarray(X) - self.at; q = np.abs(np.stack([X @ self.f, X @ self.t], -1)) - (self.half - self.soft)
        return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - self.soft

    def near(self, x): return self.at + self.u * ((x - self.at) @ self.u)


def _turn(a, b, h0, h1):
    """The turn that lays the bone a on b and its hinge h0 on h1."""
    a, b = unit(a), unit(b); h0, h1 = unit(h0 - (h0 @ a) * a), unit(h1 - (h1 @ b) * b); return np.stack([b, h1, cross(b, h1)], 1) @ np.stack([a, h0, cross(a, h0)], 1).T


def close(b, s, hold, tilt=0.):
    """Turns of the finger bones and places of their joints from the wrist, in the frame of the resting hand, and "at": where the thing goes through the hand, which way ("axis", towards the thumb), and how near each finger is ("touch").
    Hand and thing look for their place together: the skin touches, nothing goes in, and every joint stays as near as it can to what real hands did."""
    a, e = b.arm[s], '.' + s; g, n, r = a['g'], a['n'], a['a']; J, T = b.J, b.T; W = J['wrist' + e]; E = np.array([g, n, r]); own = _skin(b, s)
    bones, axis, line, face, wide, deep = way(hold); bones, axis, face = bones @ E, axis @ E, face @ E
    if tilt: M = rot(cross(g, r), tilt); axis, face = M @ axis, M @ face
    N = {i: ['finger%d-%d' % (i, k) + e for k in (1, 2, 3)] for i in range(1, 6)}; pts = {i: np.array([J[x] - W for x in N[i]] + [T[N[i][2]] - W]) for i in N}; seg = {i: np.diff(pts[i], axis=0) for i in N}
    skin = {i: [own[x] - pts[i][k] for k, x in enumerate(N[i])] for i in N}; size = np.linalg.norm(seg[3], axis=1).sum(); thing = Thing(axis, pts[3][0] + size * (line @ E), face, wide, deep); first = thing.at
    hinge, base, bend = {}, {}, {}
    for i in range(2, 6):                                      # a finger bends in one plane, the one of the real finger
        v = bones[i - 1]; rest = unit(cross(unit(seg[i][0] - (seg[i][0] @ n) * n), n)); h = np.linalg.svd(v)[2][2]; h = unit((h if h @ rest > 0 else -h) + .4 * rest); flat = unit(cross(h, cross(g, h))); up = cross(h, flat)
        bend[i] = (np.diff([0., *(np.degrees(np.arctan2(x @ up, x @ flat)) for x in v)]) + 90) % 360 - 90; hinge[i] = h; base[i] = [_turn(seg[i][k], v[k], rest, h) for k in range(3)]
    v = bones[0]; tip = pts[1][0] + sum(np.linalg.norm(seg[1][k]) * v[k] for k in range(3)); mid = tip - v[2] * np.linalg.norm(seg[1][2]) / 2; q = thing.near(mid) - mid; h = unit(cross(v[2], unit(q - (q @ v[2]) * v[2]))); rest = unit(cross(seg[1][0], seg[1][2]))
    base[1] = [_turn(seg[1][k], v[k], rest, h) for k in range(3)]; to = unit(tip - pts[1][0]); swing = unit(cross(to, thing.near(tip) - tip)); aside = cross(swing, to); thick = .0075 * b.H / 1.8

    def lay(x):
        out = {}
        for i in range(2, 6):
            t = x[2 + 3 * (i - 2):5 + 3 * (i - 2)]; b0 = np.clip(bend[i] * t, -20, MOST); p, o = pts[i][0], []
            for k in range(3): R = rot(hinge[i], float(b0[:k + 1].sum() - bend[i][:k + 1].sum())) @ base[i][k]; o.append((R, p)); p = p + R @ seg[i][k]
            out[i] = o, p
        w, u, m = x[14:17]; turn = rot(swing, 30 * w) @ rot(aside, 30 * u); p, o = pts[1][0], []
        for k in range(3):
            R = turn @ base[1][k]
            if k: sk = unit(seg[1][k]); R = rot(R @ unit(rest - (rest @ sk) * sk), 30 * m * (0, .45, 1.)[k]) @ R
            o.append((R, p)); p = p + R @ seg[1][k]
        out[1] = o, p; return out

    def cost(x, tell=False):
        thing.at = first + thing.f * x[0] * .01 + thing.t * x[1] * .01; H = lay(x); res, touch = [], {}
        for i in range(1, 6):
            d = np.array([thing.far(skin[i][k] @ H[i][0][k][0].T + H[i][0][k][1]).min() for k in range(3)]) * 1000 + 1000 * SINK; touch[i] = float(min(d[1:]) / 1000 - SINK)
            for k in range(3): res += [2. * min(d[k], 0), ((0, .12, .5) if i > 1 else (0, .05, .9))[k] * float(np.clip(d[k], 0, 40))]
        d = thing.far(own['palm']).min() * 1000 + 1000 * SINK; res += [2. * min(d, 0), .35 * max(d, 0) * (deep < .05)]
        S = np.concatenate([skin[1][k] @ H[1][0][k][0].T + H[1][0][k][1] for k in (1, 2)])[::2]; B = np.concatenate([np.linspace(H[i][0][k][1], H[i][0][k + 1][1] if k < 2 else H[i][1], 5) for i in (2, 3, 4) for k in range(3)])
        res += [2. * min(0, (np.sqrt(((S[:, None] - B) ** 2).sum(-1)).min() - thick) * 1000)]; res += list(3. * (x[2:14] - 1)) + [1.6 * x[0], 1.6 * x[1], 2. * x[14], 4. * x[15], 2. * x[16]] + list(3. * np.diff(x[2:14].reshape(4, 3), axis=0).ravel())      # the last: neighbours bend alike
        return (np.array(res), H, touch) if tell else np.array(res)
    best = None
    for open_ in (.5, .8, 1.05):                               # a hand comes from outside: begun closed, a finger can get stuck on the wrong side of a thin stick
        x = np.r_[0, 0, np.full(12, open_), -.6 * (open_ < 1), 0, 0].astype(float); y = cost(x); damp = 1.
        for _ in range(30):
            D = np.stack([(cost(x + d) - y) / .01 for d in np.eye(len(x)) * .01], 1); A = D.T @ D; better = False
            for _ in range(6):
                z = x - np.linalg.solve(A + damp * np.diag(np.diag(A) + .1), D.T @ y); z[2:14] = np.clip(z[2:14], .2, 1.6); w = cost(z)
                if w @ w < y @ y: better = (y @ y - w @ w) > 3e-3 * (y @ y); x, y, damp = z, w, damp * .4; break
                damp *= 3
            if not better: break
        if best is None or y @ y < best[0]: best = y @ y, x, y
        if best[0] < 40: break
    _, x, y = best
    _, H, touch = cost(x, True); G, P = {}, {}
    for i in N:
        for m, (R, p) in zip(N[i], H[i][0]): G[m], P[m] = R, p
        G['tip%d' % i] = H[i][1]
        if i > 1: m = 'metacarpal%d' % (i - 1) + e; G[m], P[m] = np.eye(3), J[m] - W
    pads = np.mean([(P[N[i][2]] + G['tip%d' % i]) / 2 for i in (1, 2, 3, 4)], 0); grip = thing.near(pads * .5 + (P[N[3][0]] + n * .02) * .5)
    at = dict(wrist=np.zeros(3), palm=b.V[b.marks['palm' + e]] - W, grip=grip, tip=G['tip2'], pinch=(G['tip1'] + G['tip2']) / 2, knuckles=J['finger3-1' + e] - W - n * .012, back=b.V[b.marks['back of hand' + e]] - W)
    at['held'] = dict(axis=thing.u, face=thing.f, wide=wide, deep=deep, touch=touch, slant=tilt, bend=x[2:14].reshape(4, 3), cost=float(y @ y)); return G, P, at


# ---------------------------------------------------------------- what lies before the thing, and what behind it
def held(p):
    """What a posed person has in their hands: {side: at, axis (the end beside the thumb), face, wide, deep, touch}, in the room, metres."""
    out = {}
    for x, side in (('L', 'left'), ('R', 'right')):
        f = getattr(p, 'fingers_of', {}).get(x)
        if f and 'held' in f[2]: q, W, G = f[2]['held'], p.P['wrist.' + x], p.G['wrist.' + x]; out[side] = dict(at=W + G @ f[2]['grip'], axis=G @ q['axis'], face=G @ q['face'], wide=q['wide'], deep=q['deep'], touch=q['touch'], slant=q['slant'], end=q.get('end', 1))
    return out


def doing(p):
    """What each hand of a posed person does: "hold", or the name of its shape. Somebody who walks closes the hand with numbers (doll.py): there it is "hold", or nothing is said."""
    own = getattr(p, 'grasp', None); s = getattr(p, 's', None) or {}
    return own if own is not None else {side: 'hold' if s.get('hand.' + x, {}).get('hold') else s.get('hand.' + x, {}).get('shape', 'relaxed') for x, side in (('L', 'left'), ('R', 'right'))}


def pinched(p):
    """What two fingers hold: {side: at, the place between the tips of thumb and index finger; way, where the palm looks: there the thing goes on}."""
    return {side: dict(at=p.P['wrist.' + x] + p.G['wrist.' + x] @ p.fingers_of[x][2]['pinch'], way=p.G['wrist.' + x] @ p.b.arm[x]['n'], sheet=.13) for x, side in (('L', 'left'), ('R', 'right')) if x in getattr(p, 'fingers_of', {}) and 'pinch' in p.fingers_of[x][2] and doing(p).get(side) == 'pinch'}


def front(S, q, wide=1., long=.34, beside=.045):
    """Which part of this person lies nearer to us than the thing in their hand: fingers that go round it, a sleeve or a knee before it. There the thing is painted behind the person, everywhere else before. The palm is behind it.
    S: the sheet of the drawing (ink.py), it knows how far away everything is. wide: the line of the pen, it belongs to what it goes round. -> a region of the sheet, or nothing. A picture of a thing is a little wider than the
    thing the hand closes round (its line, an ear): beside it the middle of the thing counts."""
    import cv2
    import ink
    if 'sheet' in q:                                           # a letter, a key, the brim of a hat between two fingers: what is nearer than that place lies before it, all round as far as a hand reaches
        at = q['at']; away = unit(at - S.view.at); a = np.arange(24) * np.pi / 12; s, t = S.view.R[0], S.view.R[1]; V = np.concatenate([at[None], at + q['sheet'] * (np.outer(np.cos(a), s) + np.outer(np.sin(a), t))]); return _region(S, [], (V, np.array([(0, 1 + i, 1 + (i + 1) % 24) for i in range(24)])), wide, .002)
    u, at = q['axis'], q['at']; f = q['face'] - (q['face'] @ u) * u; f = unit(f); t = cross(u, f); eye = unit(at - S.view.at); side = unit(cross(u, eye)); a = np.arange(24) * np.pi / 12
    ring = np.outer(np.cos(a) * q['wide'] / 2, f) + np.outer(np.sin(a) * q['deep'] / 2, t); ends = [at + u * l for l in (-long, long)]; V = np.concatenate([e + ring for e in ends]); T = np.array([(i, (i + 1) % 24, 24 + i) for i in range(24)] + [((i + 1) % 24, 24 + (i + 1) % 24, 24 + i) for i in range(24)] + [(0, i, i + 1) for i in range(1, 23)] + [(24, 24 + i, 25 + i) for i in range(1, 23)])
    b = max(q['wide'], q['deep']) / 2 + beside; return _region(S, [(V, T)], (np.array([e + side * w for e in ends for w in (-b, b)]), np.array([(0, 1, 2), (1, 3, 2)])), wide, .001)


def _region(S, bodies, plane, wide, least):
    """Where this person is nearer than these bodies, and beside them nearer than the plane -> a path of the sheet, or nothing."""
    import cv2
    import ink
    R = plane[0]; e = np.concatenate([S.view(X) for X, _ in [plane, *bodies]])[:, :2]; x0, y0 = np.maximum(np.floor(e.min(0)).astype(int) - 2, 0); x1, y1 = np.minimum(np.ceil(e.max(0)).astype(int) + 3, (S.W, S.H))
    if x1 - x0 < 4 or y1 - y0 < 4: return None
    w, h = x1 - x0, y1 - y0; put = lambda X, T: ink.raster(S.view(X) - [x0, y0, 0], T, w, h)[0]; there = put(*plane)
    for X, T in bodies: v = put(X, T); there = np.where(np.isfinite(v), v, there)
    near = np.full((h, w), np.inf, 'f4')
    for p in S.p:                                              # the nearest of everything this person consists of
        if p.how.get('flat') or p.name.startswith('thing'): continue
        a0, b0, a1, b1 = max(p.box[0], x0), max(p.box[1], y0), min(p.box[2], x1), min(p.box[3], y1)
        if a1 > a0 and b1 > b0: v = p.far[b0 - p.box[1]:b1 - p.box[1], a0 - p.box[0]:a1 - p.box[0]]; m = p.mask[b0 - p.box[1]:b1 - p.box[1], a0 - p.box[0]:a1 - p.box[0]]; k = near[b0 - y0:b1 - y0, a0 - x0:a1 - x0]; np.minimum(k, np.where(m, v, np.inf), out=k)
    m = (np.isfinite(there) & (near < there - least)).astype('u1'); r = max(1, int(round(1.2 * S.u))); disc = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1)); m = cv2.morphologyEx(cv2.morphologyEx(m, cv2.MORPH_CLOSE, disc(r)), cv2.MORPH_OPEN, disc(r))
    n, which, _, _ = cv2.connectedComponentsWithStats(m)       # a crumb of the palm that lies a hair before the thing is no finger: that one lies before it by its own thickness
    for k in range(1, n):
        on = which == k; ok = on & np.isfinite(there) & np.isfinite(near)
        if not ok.any() or (there[ok] - near[ok]).max() < CRUMB: m[on] = 0
    if m.sum() < 40 * S.u ** 2: return None
    o = ink.outline(cv2.dilate(m, disc(max(1, int(round(.6 * wide))))), err=.5 * S.u, least=40 * S.u ** 2, off=np.array([x0, y0], float)); return None if o.isEmpty() else o


def _skin(b, s):
    """The skin of each finger bone and of the palm, measured from the wrist."""
    k = '_hold_skin' + s
    if k not in b.__dict__:
        from body import data
        e = '.' + s; names_ = data()['bones']; W = b.J['wrist' + e]; first = b.wi[np.arange(len(b.wi)), b.wt.argmax(1)]; sk = np.unique(b.faces[np.isin(b.face_part, _parts(s))]); out = {}
        for i in range(1, 6):
            for j in (1, 2, 3): x = 'finger%d-%d' % (i, j) + e; out[x] = b.V[sk[first[sk] == names_.index(x)]] - W
        flat = [names_.index(x) for x in names_ if x.endswith(e) and (x.startswith('metacarpal') or x.startswith('wrist'))]; q = sk[np.isin(first[sk], flat)]; out['palm'] = b.V[q[b.rest_normals[q] @ b.arm[s]['n'] > .3]] - W
        b.__dict__[k] = out
    return b.__dict__[k]


def _parts(s):
    from body import PARTS
    return [PARTS.index(x + '.' + s) for x in ('hand', 'thumb', 'index', 'middle', 'ring', 'little')]
