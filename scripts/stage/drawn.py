"""A person as a solid that can be drawn in any pose: body and pose go in, a finished line drawing comes out (even outline, flat colours, one hard shadow, folds, hair and cloth that lag behind, face).

HOW TO MAKE ANOTHER PERSON (see WORDS in wardrobe.py, it has 20 lines)
    1. The body: BODY = dict(sex='m', age=32, height=1.80, heads=7.3, kg=78, locked=True, ...), the measures of stage/body.py. d = doll.Doll(body.Body(**BODY)).
    2. The table: LOOK = dict(top=dict(colour=(light, shade), sleeve=1.95), legs=dict(length=1.95, colour=...), hair=dict(...), iris=...). Only what differs from the table below. o = drawn.Outfit(d.b, LOOK); k = drawn.Skin(o).
    3. The movement: a function pose(t) -> (G, P), the bones at picture t (doll.Doll.pose with a table of curves, or any other source of G and P), and skin(t) -> body.corrected(b, G, P).
    4. cloth = drawn.Dressed(o, pose, skin); state = cloth.to(t), t one after the other (cloth and hair need the past). For one still drawing let t come from 8 pictures before.
    5. paint = drawn.draw(k, state, view, W, H, unit, face); paint(canvas). view: ink.View, metres -> points of a sheet W x H that just holds the figure; unit: points of the sheet for one point of the film (2 is good); face: see FACE.
    Look at it large. What a pose needs beyond that is put right in the pose first, then in the table, last by hand on the canvas after paint().
Files: ink.py (outlines, shadows, order of the pieces), wear.py (cloth and hair), doll.py (joints by curves), this file (clothes, hair, face, the pile of pieces)."""
import numpy as np
import cv2
import skia as sk
import doll, wear, ink
import body as B
from body import unit, PARTS

LOOK = dict(
    skin=('efc4a7', 'b98b7c'), brow='492725', iris='6b3a26', mouth='43191f', tongue='b0585a',
    top=dict(colour=('eb843c', 'b65e2c'), sleeve=.66, hem=.028, loose=1.), legs=dict(colour=('855844', '673e32'), length=.56, loose=1.),
    sock=dict(colour=('f1ead9', 'baa6a1'), high=.075, stripe='e08a4c'), shoe=dict(colour=('38415a', '2b2e43'), sole=('f1ead9', 'baa6a1'), lace='f1ead9'),
    hair=dict(colour=('58312b', '442320'), tick='91584a', thick=1., line=((0, .860), (14, .835), (30, .775), (46, .700), (60, .600), (70, .500), (77, .400), (81, .470), (86, .600), (100, .625), (114, .500), (126, .200), (180, .060)),
              locks=((0, .90, .36, .105), (-42, .78, .34, .095), (42, .78, .31, .095), (0, .55, .37, .110), (-66, .50, .27, .085), (66, .50, .26, .085), (-30, .24, .30, .090), (30, .24, .28, .090))))
"""One person as a table. Every group may be given in part, the rest stays as here (a girl of nine).
colour: (light, shade). top: sleeve 0 to 1 = share of the upper arm, 1 to 2 goes on down the forearm (1.95 = to the wrist); hem: metres above the hip joints, less than 0 = lower; loose: how far the cloth stands off, 0.4 tight, 1.6 wide.
legs: length 0 to 1 = share of the thigh, 1 to 2 goes on down the shin (1.95 = long trousers). sock: high in metres over the ankle.
hair: thick 1 = as much as in the first person; line: where the hair begins, (angle from the front: 0 middle of the forehead, 82 ear, 180 neck; height in heads above the chin); locks: (angle from behind: 0 middle, 90 left ear, -90 right ear; height of the root in heads above the chin; free length; width), length and width for a head of .2 m, () = short hair.
Measures in metres are for a body of 1.28 m and grow with the person."""


def merged(a, b): return {k: ({**v, **(b.get(k) or {})} if isinstance(v, dict) else b.get(k, v)) for k, v in a.items()}


class Colours:
    def __init__(s, l): s.skin, s.brow, s.iris, s.mouth, s.tongue = (l[k] for k in ('skin', 'brow', 'iris', 'mouth', 'tongue')); s.top, s.legs, s.sock, s.stripe, s.shoe, s.sole, s.lace, s.hair, s.tick = l['top']['colour'], l['legs']['colour'], l['sock']['colour'], l['sock']['stripe'], l['shoe']['colour'], l['shoe']['sole'], l['shoe']['lace'], l['hair']['colour'], l['hair']['tick']


class Outfit:
    """The clothes and the hair of one person, made once from the own body and the table."""
    def __init__(s, b, look={}):
        s.look = look = merged(LOOK, look); s.c = Colours(look); s.b = b; F = b.face_part; of = lambda *n: np.isin(F, [PARTS.index(x) for x in n]); J, L = b.J, b.leg['L']; root = J['root']; H = b.H; g = s.k = H / 1.28; T_, LG = look['top'], look['legs']
        def along(V, x):      # (how far down the arm: 1 = elbow, 2 = wrist; distance from its axis)
            a = b.arm[x]; S_, E_ = J['upperarm01.' + x], J['lowerarm01.' + x]; t1, t2 = (V - S_) @ a['d'] / a['L1'], (V - E_) @ a['f'] / a['L2']; p1 = np.linalg.norm(V - S_ - (t1 * a['L1'])[:, None] * a['d'], axis=1); p2 = np.linalg.norm(V - E_ - (t2 * a['L2'])[:, None] * a['f'], axis=1); low = (t2 > 0) & (t1 > .85); return np.where(low, 1 + t2, np.minimum(t1, 1)), np.where(low, p2, p1)
        def both(V):
            out = np.full(len(V), -9.)
            for x, q in (('L', 1), ('R', -1)): t, p = along(V, x); m = (V[:, 0] * q > 0) & (p < .062 * g); out[m] = t[m]
            return out
        SL, SH, wl, wt = T_['sleeve'], LG['length'], LG['loose'], T_['loose']; leg_end = root[2] - min(SH, 1) * L['L1'] - max(SH - 1, 0) * L['L2']; leg_t = lambda V: (root[2] - V[:, 2]) / (root[2] - leg_end)
        neck = J['neck01'] + np.array([0, -.012, .006]) * g; nn = unit([0, -.50, .87]); hem_z = root[2] + T_['hem'] * g
        hem = lambda V: V[:, 2] - (hem_z + .006 * g * np.sin(V[:, 1] * 30 / g))
        r_neck = lambda V: ((neck - V) @ nn)
        sleeve = lambda V: np.minimum(SL - both(V), .5) * b.arm['L']['L1']; Sx, Sz = J['upperarm01.L'][0], J['upperarm01.L'][2]
        hole = lambda V, q: np.minimum(V[:, 0] * q - (Sx - .030 * g), (1.2 * (V[:, 0] * q - Sx + .030 * g) + V[:, 2] - Sz + .086 * g) / 1.56)      # the arm hole: a straight cut from the shoulder to the armpit
        seam = lambda V: np.maximum(hole(V, 1), hole(V, -1))
        drop = lambda V: np.clip((J['spine01'][2] - V[:, 2]) / (J['spine01'][2] - hem_z), 0, 1)
        on_arm = lambda V: np.clip(both(V) / SL, 0, 1)
        arms = [n + x for x in ('.L', '.R') for n in (('upper arm', 'forearm', 'hand') if SL > .9 else ('upper arm',))]; low = [n + x for x in ('.L', '.R') for n in (('thigh', 'shin', 'foot') if SH > .9 else ('thigh',))]
        s.shirt = wear.Cloth(b, of('torso', 'hips', 'neck', 'thigh.L', 'thigh.R', *arms), lambda V: np.minimum(np.minimum(hem(V), r_neck(V)), sleeve(V)), lambda V: g * (.009 + wt * (.026 * np.sin(np.pi * drop(V) ** .8) + .016 * drop(V)) * (both(V) < 0) + wt * .020 * np.minimum(on_arm(V) * max(1, SL / .8), 1)), lambda V: np.maximum(.95 * drop(V) ** 1.2 * (both(V) < .05), (.8 if SL < 1 else .45) * on_arm(V) ** 1.2),
                             dict(sleeve=seam, hem=lambda V: hem(V) - .017 * g, collar=lambda V: r_neck(V) - .015 * g, cuff=lambda V: sleeve(V) - .014 * g), smooth=10)
        cut = lambda V: V[:, 2] - leg_end
        s.shorts = wear.Cloth(b, of('hips', 'torso', *low), lambda V: np.minimum(cut(V), root[2] + .075 * g - V[:, 2]), lambda V: g * (.010 + wl * .018 * np.clip(leg_t(V) * max(1, SH), 0, 1)), lambda V: .55 * np.clip(leg_t(V), 0, 1) ** 1.3, dict(middle=lambda V: V[:, 0] + 1e-5, band=lambda V: cut(V) - .015 * g), smooth=8)
        up = L['up']; s.sock = wear.Cloth(b, of('shin.L', 'shin.R', 'foot.L', 'foot.R'), lambda V: np.minimum(up + look['sock']['high'] * g - V[:, 2], V[:, 2] - .035 * g), lambda V: np.full(len(V), .0045 * g), lambda V: np.zeros(len(V)), dict(stripe=lambda V: V[:, 2] - (up + (look['sock']['high'] - .017) * g)), smooth=2, finer=1)
        toe = lambda V: (J['foot.L'][1] - V[:, 1]) / L['toe']
        s.shoe = {x: wear.Cloth(b, of('foot.' + x), lambda V: np.ones(len(V)), lambda V: np.where(V[:, 2] > .022 * g, .004, .002) * g, lambda V: np.zeros(len(V)), dict(sole=lambda V: V[:, 2] - g * (.021 + .006 * np.clip(toe(V), 0, 1)), cap=lambda V: toe(V) - .72, heel=lambda V: -.08 - toe(V)), smooth=1, finer=1) for x in 'LR'}
        # hair: a cap that stands off the skull, and locks that hang from it
        m = {k: b.V[i] for k, i in b.marks.items()}; ear, line, brow, nape, crown = m['ear.L'], m['hairline'], m['brow'], m['nape'], m['crown']; s.m = m; h = m['crown'][2] - m['chin'][2]; s.h = h
        chin = m['chin'][2]; mid = np.array([0, -.08 * h, chin + .58 * h]); q = b.V[np.unique(b.faces[of('head')])]; q = q[~((np.abs(q[:, 0]) > .335 * h) & (np.abs(q[:, 1] - ear[1]) < .15 * h) & (np.abs(q[:, 2] - ear[2]) < .24 * h)) & (q[:, 2] > chin + .05 * h)]; s.mid = mid
        def front(V):      # the hair begins above this height; by the angle from the front (0) past the ear (82) to the nape (180)
            a = np.degrees(np.arctan2(np.abs(V[:, 0]), -(V[:, 1] - mid[1]))); return (V[:, 2] - chin) - h * np.interp(a, *zip(*look['hair']['line']))
        s.cap = wear.Cloth(b, wear.shell(q, mid) + ('head',), front, lambda V: h * look['hair']['thick'] * (.050 + .035 * np.clip((V[:, 2] - chin) / h - .6, 0, .4) + .040 * np.clip((V[:, 1] - mid[1]) / h, 0, .5)), lambda V: np.zeros(len(V)), smooth=2)
        # folds: strokes on the cloth, (points at rest, two points whose distance says how much the cloth is pressed together there, how strong without any pressure)
        a = b.arm['L']; s.folds = {k: [] for k in ('shirt', 'sleeveL', 'sleeveR', 'shortsL', 'shortsR')}; Sx_, Sz_, R_ = Sx, Sz, root[2]; Sx, Sz, R = Sx / g, Sz / g, root[2] / g; W0 = R + .105
        for q, x in ((1, 'L'), (-1, 'R')):
            add = lambda k, pts, ends=None, base=.4: s.folds[k].append((np.array([(p[0] * q, p[1], p[2]) for p in pts]) * g, ends if ends is None or isinstance(ends, str) else np.array([(p[0] * q, p[1], p[2]) for p in ends]) * g, base)); side = ((Sx - .035, -.01, W0 + .10), (Sx - .035, -.01, W0 - .06)); back = ((.04, .08, W0 + .12), (.04, .08, W0 - .05)); front = ((.04, -.08, W0 + .12), (.04, -.08, W0 - .05))
            # rule: no line round the shoulder, no loose dashes on the chest. A lifted arm pulls folds out of the armpit, towards the neck and towards the hip; a bent waist has one crease
            add('shirt', [(Sx - .036, -.040, Sz - .078), (Sx - .058, -.066, Sz - .056), (Sx - .088, -.076, Sz - .040)], 'lift.' + x, .85); add('shirt', [(Sx - .036, .042, Sz - .092), (Sx - .048, .062, Sz - .130), (Sx - .058, .070, Sz - .180)], 'lift.' + x, 1.)
            add('shirt', [(Sx - .030, .020, W0 + .008), (Sx - .035, -.030, W0 + .022), (Sx - .058, -.068, W0 + .044)], side, .15); add('shirt', [(.028, .085, W0 + .020), (.055, .076, W0 + .008), (.078, .050, W0 - .014)], back, -.25)
            e1 = unit(np.cross(a['d'], [0, 1., 0])); on = lambda t, v: (J['upperarm01.L'] + a['d'] * a['L1'] * t) / g + .045 * (np.cos(np.radians(v)) * e1 + np.sin(np.radians(v)) * np.array([0, 1., 0]))      # v: 0 above, 90 behind, 180 below
            up = 1 if e1[2] > 0 else -1; on_ = lambda t, v: on(t, v if up > 0 else 180 - v)
            add('sleeve' + x, [on_(.16, 196), on_(.24, 232), on_(.36, 262)], None, .8); add('sleeve' + x, [on_(.20, 160), on_(.30, 125), on_(.42, 100)], None, .7)
            add('shorts' + x, [(.030, -.085, R - .015), (.062, -.075, R + .002), (.090, -.045, R + .022)], ((.06, -.08, R + .06), (.07, -.08, R - .10)), .25); add('shorts' + x, [(.022, -.080, R - .040), (.050, -.082, R - .040), (.075, -.070, R - .030)], ((.06, -.08, R + .06), (.07, -.08, R - .10)), -.05)
            add('shorts' + x, [(.028, .085, R - .075), (.060, .088, R - .062), (.090, .065, R - .056)], None, .6); add('shorts' + x, [(.060, -.070, R + .045), (.084, -.045, R + .018), (.104, -.004, R + .012)], None, 1.)      # the last one is the pocket
        s.solid = np.unique(b.faces[of('head', 'neck', 'torso', 'hips', 'upper arm.L', 'upper arm.R', 'thigh.L', 'thigh.R')])
        locks = []; capV = s.cap.V
        def scalp(a, z):      # point of the cap at angle a (0 = behind, 90 = her left ear) and z heads above the chin
            d = np.array([np.sin(np.radians(a)), np.cos(np.radians(a)), 0]); z = max(z, .12); q = capV[np.abs(capV[:, 2] - chin - z * h) < .10 * h]; r = (q - mid) @ d - 1.6 * np.abs((q - mid) @ np.array([d[1], -d[0], 0])) - 2 * np.abs(q[:, 2] - chin - z * h); return mid + (q[r.argmax()] - mid) * .90      # a little under the surface, so that it leaves the head without a step
        for i, (a, z, free, w) in enumerate(look['hair']['locks']): locks.append(dict(path=[scalp(a, z + .14), scalp(a, z), scalp(a, z - .16)], free=free * h / .2, width=w * h / .2, name='b%d' % i, bunch=True))
        s.locks = locks


class Dressed:
    """The clothes and the hair of one person in one movement: goes from picture to picture, never backwards."""
    def __init__(s, outfit, pose, skin, steps=6, eye=None, clear=lambda t: 0., nape=lambda t: 0., back=lambda t: 0., over=lambda t: 0.):
        """eye: place of the lens; clear(t) 0 to 1: how much the hair keeps out of the way between the lens and the face at picture t; nape(t): how much long hair stays behind the neck and does not go round the throat; back(t): how much it stays on the back of somebody who lies on the belly, over: 1 left, -1 right: over which shoulder the side locks may fall then."""
        s.eye, s.clear, s.nape, s.back, s.over = eye, clear, nape, back, over; s.o, s.pose, s.skin, s.steps = outfit, pose, skin, steps; o = outfit; s.shirt = wear.Soft(o.shirt, o.solid, thick=.007); s.shorts = wear.Soft(o.shorts, o.solid, thick=.007, stiff=(500., 3500.), drag=16.); s.hair = wear.Hair(o.b, o.locks, high=o.h); s.t = None

    def to(s, t):
        """The state at picture t; the movement before it has to have been gone through."""
        if s.t is None: s.t = t - 6.; s.V = {}
        dt = 1 / 24 / s.steps
        def V(k):
            if k not in s.V: s.V[k] = s.skin(k)
            return s.V[k]
        while s.t < t - 1e-6:
            o = s.o; s.t += 1 / s.steps; k = int(np.floor(s.t + 1e-6)); u = s.t - k; A = V(k); X = A if u < 1e-6 else A * (1 - u) + V(k + 1) * u; N = wear.tri_normals(X, s.o.T) if hasattr(s.o, 'T') else B.normals(X, s.o.b.faces); G, P = s.pose(s.t); s.shirt.step(G, P, X, N, dt); s.shorts.step(G, P, X, N, dt); s.hair.step(G, P, X, N, s.o.solid, dt, guard=None if s.eye is None else (s.eye, s.o.h, s.o.m['chin'], s.clear(s.t)), nape=s.nape(s.t), back=s.back(s.t), over=s.over(s.t), cloth=(s.shirt.X, wear.tri_normals(s.shirt.X, o.shirt.T))); [s.V.pop(q) for q in [q for q in s.V if q < k]]
        G, P = s.pose(t); o = s.o; rigid = lambda c: c.skin(G, P); return dict(G=G, P=P, V=V(int(round(t))), shirt=wear.calm(o.shirt, s.shirt.X, o.shirt.skin(G, P)), shorts=wear.calm(o.shorts, s.shorts.X, o.shorts.skin(G, P)), sock=rigid(o.sock), shoeL=rigid(o.shoe['L']), shoeR=rigid(o.shoe['R']), cap=rigid(o.cap), locks=[x.copy() for x in s.hair.X])


# ---------------------------------------------------------------- the drawing
SUN = (.62, -.30, .95)      # the way to the sun: high, from the side of the lens, a little from the front
FACE = dict(lid=0., wide=0., gaze=(0., 0.), brow=0., brow_up=0., brow_in=0., mouth='shut', open=0., corner=0., round=0., teeth=1., squeeze=0.)
"""lid 1 = eye closed, squeeze: pressed shut; wide: eyes torn open; gaze (to her left, up) -1 to 1; brow > 0 angry, < 0 worried; brow_up; mouth shut, teeth or open (open 0 to 1; round 1 = drawn together for o, u and w), corner up or down."""


class Skin:
    """What never changes: the finer net of the skin and which piece of the drawing each triangle belongs to."""
    def __init__(s, o):
        b = o.b; s.o = o; V, N, T, part = B.fine(b, b.V, 1); s.part, C = part, V[T].mean(1); name = lambda *n: np.isin(part, [PARTS.index(x) for x in n]); root = b.J['root'][2]; s.T = {}
        for x in 'LR':
            t = (C - b.J['upperarm01.' + x]) @ b.arm[x]['d'] / b.arm[x]['L1']; e = '.' + x; s.T['arm' + x] = (name('upper arm' + e) & (t > .12)) | name(*[n + e for n in ('forearm', 'hand', 'thumb', 'index', 'middle', 'ring', 'little')]); s.T['leg' + x] = (name('thigh' + e) & (C[:, 2] < root - .22 * b.leg[x]['L1'])) | (name('shin' + e) & (C[:, 2] > b.leg[x]['up'] + .02 * o.k))
        s.T['neck'] = name('neck') | (name('torso') & (C[:, 2] > b.J['spine01'][2] - .02 * o.k) & (np.abs(C[:, 0]) < .085 * o.k)); ear = o.m['ear.L']; s.T['head'] = name('head'); own = np.unique(T[s.T['head']]); q = V[own]; h = o.h; z0, z1 = ear[2] - .25 * h, ear[2] + .25 * h; edge = [np.abs(q[np.abs(q[:, 2] - z) < .025 * h, 0]).max() for z in (z0, z1)]
        on = (np.abs(q[:, 1] - ear[1]) < .22 * h) & (q[:, 2] > z0) & (q[:, 2] < z1); lim = np.interp(q[:, 2], [z0, z1], edge); s.press = own[on], (np.sign(q[on, 0]) * np.minimum(np.abs(q[on, 0]), lim[on]) - q[on, 0])      # the ears of the solid are pressed flat: they are drawn, not cut out
        digits = {n: i + 1 for i, n in enumerate(('index', 'middle', 'ring', 'little', 'thumb'))}; s.digit = np.array([digits.get(PARTS[p].split('.')[0], 0) for p in part]); s.digit = np.where(s.digit > 0, s.digit, 0)
        s.hand = np.array([PARTS[p].split('.')[0] in ('hand', 'index', 'middle', 'ring', 'little', 'thumb') for p in part])
        hv = np.unique(b.faces[b.face_part == PARTS.index('head')]); s.hv = hv; Fh = b.faces[b.face_part == PARTS.index('head')]; m = np.full(len(b.V), -1); m[hv] = np.arange(len(hv)); s.hT = wear.triangles(m[Fh]); s.he = wear.edges_of(s.hT); s.hn = np.maximum(np.bincount(s.he.ravel(), minlength=len(hv)), 1); s.face0 = s.face(b.V); s.memo = {}

    def face(s, V):
        X = V[s.hv]
        for _ in range(8): X = X + .5 * (wear.lap(X, s.he, s.hn) - X)
        return X

    def on_face(s, pts):
        """Points of the face seen from the front, (to her left, up) in heights of the head from the chin -> fixed to the skin."""
        k = np.round(np.asarray(pts, float), 5).tobytes()
        if k not in s.memo:
            o = s.o; X = s.face0; front = X[s.hT].mean(1); n = B.normals(X, s.hT)[s.hT].mean(1); out = []; ii, ww = [], []
            P = np.array([[p[0] * o.h, 0, o.m['chin'][2] + p[1] * o.h] for p in np.asarray(pts, float)]); use = np.nonzero(n[:, 1] < -.05)[0]; A, B_, C_ = (X[s.hT[use, i]][:, [0, 2]] for i in range(3)); d = (B_[:, 0] - A[:, 0]) * (C_[:, 1] - A[:, 1]) - (C_[:, 0] - A[:, 0]) * (B_[:, 1] - A[:, 1]); d = np.where(np.abs(d) < 1e-12, 1e-12, d)
            for p in P[:, [0, 2]]:
                u = ((p[0] - A[:, 0]) * (C_[:, 1] - A[:, 1]) - (C_[:, 0] - A[:, 0]) * (p[1] - A[:, 1])) / d; v = ((B_[:, 0] - A[:, 0]) * (p[1] - A[:, 1]) - (p[0] - A[:, 0]) * (B_[:, 1] - A[:, 1])) / d; w = np.stack([1 - u - v, u, v], 1); w = np.clip(w, 0, 1); w /= w.sum(1, keepdims=True); off = np.hypot(*(A * w[:, :1] + B_ * w[:, 1:2] + C_ * w[:, 2:] - p).T); y = (X[s.hT[use]][..., 1] * w).sum(1); j = int(np.argmin(np.where(off < off.min() + .04 * o.h, y + 5 * off, 9))); ii.append(s.hT[use[j]]); ww.append(w[j])      # the nearest place on the front, never inside the mouth
            s.memo[k] = np.array(ii), np.array(ww)
        return s.memo[k]


def draw(skin, st, view, W, H, unit, face={}, pen=1.7, sun=SUN):
    """st: what Dressed.to gave. view, W, H: a sheet around the figure. unit: points for one point of the place. -> function that paints on a canvas."""
    o = skin.o; b = o.b; f = {**FACE, **face}; S = ink.Sheet(view, W, H, sun, unit); S.c = o.c; V2, N2, T2, _ = B.fine(b, st['V'], 1); u = unit; w = pen * u; P, G = st['P'], st['G']
    VH = V2.copy(); i, dx = skin.press; VH[i] += dx[:, None] * G['head'][:, 0]
    for x in 'LR':
        S.add('arm' + x, V2, T2[skin.T['arm' + x]], S.c.skin, N=N2, eps=6., blur=5., least=200); S.add('leg' + x, V2, T2[skin.T['leg' + x]], S.c.skin, N=N2, eps=7., blur=6., least=250); c = o.sock; q = c.V0[c.T].mean(1)[:, 0] * (1 if x == 'L' else -1) > 0; S.add('sock' + x, st['sock'], c.T[q], S.c.sock, eps=3.); c = o.shoe[x]; S.add('shoe' + x, st['shoe' + x], c.T, S.c.shoe, eps=3.4, blur=3.)
        c = o.shorts; m = c.side['middle'] if x == 'L' else ~c.side['middle']; S.add('shorts' + x, st['shorts'], c.T[m], S.c.legs, open=True, eps=4., blur=3., least=130)
        c = o.shirt; q = c.V0[c.T].mean(1)[:, 0] * (1 if x == 'L' else -1) > 0; S.add('sleeve' + x, st['shirt'], c.T[c.side['sleeve'] & q], S.c.top, open=True, eps=4., blur=3.5, clean=3.2, least=120, mates='top')
        S.below('arm' + x, 'sleeve' + x); S.below('leg' + x, 'shorts' + x, 'sock' + x); S.below('sock' + x, 'shoe' + x); S.below('shorts' + x, 'shirt'); S.below('leg' + x, 'shirt'); S.below('shorts' + x + ' inside', 'leg' + x); S.below('sleeve' + x + ' inside', 'arm' + x)
    c = o.shirt; flat = st['shirt'].copy(); flat[:, 2] = np.maximum(flat[:, 2], .022 * o.k); S.add('shirt', flat, c.T[~c.side['sleeve']], S.c.top, open=True, eps=4.5, blur=3.5, clean=5.5, least=190, mates='top'); S.add('neck', V2, T2[skin.T['neck']], S.c.skin, N=N2, eps=6., blur=4.); S.add('head', VH, T2[skin.T['head']], S.c.skin, N=round_head(o, V2, st), eps=6., blur=6., least=150, shadowed=False, dim=-.48); S.add('cap', st['cap'], o.cap.T, S.c.hair, eps=6., blur=5., open=True, clean=3.4)
    S.below('neck', 'shirt', 'head', 'cap'); S.below('head', 'cap'); S.below('cap inside', 'head', 'neck'); S.below('shirt inside', 'neck'); S.below('shirt', 'head')
    # the locks: ribbons that turn their broad side to the lens
    at = view.at
    e0 = (view.at - P['head']) @ G['head']; az = np.degrees(np.arctan2(e0[0], -e0[1]))
    for l, x in zip(o.locks, st['locks']):
        if l['name'].startswith('side') and 20 < abs(az) < 160 and (int(l['name'][4:]) > 0) != (az > 0): continue
        x = x[max(0, len(l['path']) - 2):]; n = 28; s0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]; t = np.linspace(0, 1, n); q = np.stack([np.interp(t * s0[-1], s0, x[:, i]) for i in range(3)], 1); q = ink.soft(q, 1.6, False); d = np.gradient(q, axis=0); a = np.cross(d, q - at); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; wd = l['width'] * .5 * np.where(t > .42, np.clip(1 - (t - .42) / .58, 0, 1) ** .85, .25 + .75 * np.sin(np.pi / 2 * np.clip(t / .36, 0, 1))); V = np.concatenate([q + a * wd[:, None], q - a * wd[:, None]]); i = np.arange(n - 1); T = np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)]); S.add('lock ' + l['name'], V, T, S.c.hair, flat=True, casts=False, lock=(q, a, wd, l)); S.below('lock ' + l['name'], 'cap')
    S.look(); islands(S); pile = S.order(); pile = S.order() if thorns(S) else pile; ops = []; ops.append(('line', ink.outline(S.top >= 0, err=.62 * u, least=60 * u * u), w * 1.9))      # the outer contour is a little stronger
    def do(kind, *a): ops.append((kind,) + a)
    # neighbours of the same hair are one shape
    hairy = lambda p: p.name.startswith('cap') or p.name.startswith('lock'); k = 0
    while k < len(pile):
        p = pile[k]
        if hairy(p):
            j = k
            while j < len(pile) and hairy(pile[j]): j += 1
            cut = getattr(S, 'cut', None); ops.append(('without', ink.outline(cut, err=.6 * u, least=4))) if cut is not None else None; hair(S, pile[k:j], do, w, u, st, o, skin, view); ops.append(('all',)) if cut is not None else None
            if any(x.name == 'cap' for x in pile[k:j]): ear(S, st, o, do, w, u, view, 1 if ((view.at - P['head']) @ G['head'])[0] > 0 else -1)
            k = j; continue
        k += 1
        if not p.mask.any(): continue
        path = ink.outline(getattr(p, 'big', p.mask), err=.62 * u, least=30 * u * u, off=p.off, holes=p.name not in ('head', 'shirt', 'sleeveL', 'sleeveR')); do('fill', path, p.tone[0])
        if p.name.startswith('shoe'): shoe(S, p, o.shoe[p.name[-1]], st, do, path, w, u)
        if p.dark is not None and not p.name.startswith('shoe'): do('clip', path, ink.angular(p.dark, p.how['eps'] * u, p.how.get('least', 60) * u * u, p.off), p.tone[1])
        if p.name == 'head': face_on(S, p, skin, st, f, do, path, w, u, view)
        if p.name in ('sleeveL', 'sleeveR', 'shirt'):
            side = {'L': 1, 'R': -1}.get(p.name[-1], 0); rows = [r for r in o.shirt.lines['sleeve'] if side == 0 or o.shirt.V0[r[len(r) // 2], 0] * side > 0]; Y = np.concatenate([ink.even(S.view(st['shirt'][r])[:, :2], 2., True) for r in rows]); [do('line', c, w) for c in ink.open_outline(p.mask, p.off, lambda z: joined(S, p, z, Y, u), .62 * u, 30 * u * u)]
            if side: seam(S, p, o, st, rows[0], do, w, u)
        else: do('line', path, w)
        inner(S, p, st, o, skin, do, path, w, u)
    def paint(c):
        for q in ops:
            if q[0] == 'fill': c.drawPath(q[1], ink.fill(q[2]))
            elif q[0] == 'without': c.save(); c.clipPath(q[1], sk.ClipOp.kDifference, True)
            elif q[0] == 'all': c.restore()
            elif q[0] == 'line': c.drawPath(q[1], ink.pen(q[2], *(q[3:])))
            elif q[0] == 'clip': c.save(); c.clipPath(q[1], sk.ClipOp.kIntersect, True); c.drawPath(q[2], ink.fill(q[3])); c.restore()
            elif q[0] == 'clipline': c.save(); c.clipPath(q[1], sk.ClipOp.kIntersect, True); c.drawPath(q[2], ink.pen(q[3], *q[4:])); c.restore()
    paint.sheet = S; return paint


def islands(S):
    """A crumpled hem can show a bit of its far side in the middle of the arm or the leg that comes out of it, cut off from the sleeve: on paper a patch on the skin. It belongs behind the limb."""
    P = {p.name: p for p in S.p}
    for cloth, limb in [(c + x, l + x) for x in 'LR' for c, l in (('sleeve', 'arm'), ('shorts', 'leg'))]:
        p, q = P.get(cloth), P.get(limb)
        if p is None or q is None or not p.mask.any(): continue
        n, lab, stat, _ = cv2.connectedComponentsWithStats(p.mask.astype('u1'), connectivity=4)
        if n < 3: continue
        most = 1 + int(np.argmax(stat[1:, cv2.CC_STAT_AREA])); full = np.zeros((S.H + 2 * 900, S.W + 2 * 900), bool); a, b = q.box[1] + 900, q.box[0] + 900
        if min(a, b, p.box[0] + 900, p.box[1] + 900) < 0 or max(a + q.mask.shape[0], p.box[1] + 900 + p.mask.shape[0]) > full.shape[0] or max(b + q.mask.shape[1], p.box[0] + 900 + p.mask.shape[1]) > full.shape[1]: continue
        full[a:a + q.mask.shape[0], b:b + q.mask.shape[1]] = q.mask; under = full[p.box[1] + 900:p.box[1] + 900 + p.mask.shape[0], p.box[0] + 900:p.box[0] + 900 + p.mask.shape[1]]
        for k in range(1, n):
            here = lab == k
            if k == most or stat[k, cv2.CC_STAT_AREA] > .3 * stat[most, cv2.CC_STAT_AREA] or under[here].mean() < .6: continue
            wide = cv2.dilate(here.astype('u1'), np.ones((5, 5), 'u1')) > 0; p.mask = p.mask & ~wide
            if getattr(p, 'big', None) is not None: p.big = p.big & ~wide


def thorns(S):
    """The end of a lock that comes out again behind the body, cut off from the other hair, and points UP: true in space, but on paper a thorn. An artist leaves it out, and so do we. Hair that hangs down behind an arm stays. -> how many were taken out (the masks are changed, order the pieces again)."""
    hair = [i for i, p in enumerate(S.p) if p.name.startswith(('cap', 'lock'))]; locks = [i for i in hair if S.p[i].how.get('lock')]
    if not locks: return 0
    m = np.isin(S.top, hair).astype('u1'); n, lab, stat, _ = cv2.connectedComponentsWithStats(m, connectivity=8); mine = set(np.unique(lab[np.isin(S.top, [i for i in hair if S.p[i].name == 'cap'])])); most = stat[1:, cv2.CC_STAT_AREA].max() if n > 1 else 0; out = 0
    for k in range(1, n):
        if k in mine or stat[k, cv2.CC_STAT_AREA] > .2 * most: continue
        here = lab == k; i = max(locks, key=lambda j: int((S.top[here] == j).sum())); q = S.view(S.p[i].how['lock'][0])[:, :2]; x, y = q.round().astype(int).T; ok = (x >= 0) & (y >= 0) & (x < S.W) & (y < S.H); ok[ok] = here[y[ok], x[ok]]; j = np.flatnonzero(ok)
        if not len(j) or q[-1, 1] > q[j[0], 1] - .15 * np.linalg.norm(q[-1] - q[j[0]]): continue
        wide = cv2.dilate(here.astype('u1'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(5 * S.u) + 1,) * 2)) > 0; out += 1; S.cut = wide if getattr(S, 'cut', None) is None else S.cut | wide      # the brush of the hair keeps out of it too
        for i in locks:
            p = S.p[i]; x0, y0, x1, y1 = p.box; a, b = max(0, -x0), max(0, -y0); w = wide[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]; p.mask[b:b + w.shape[0], a:a + w.shape[1]] &= ~w
    return out


def lift(o, st, x):
    """How far the arm is lifted from the side of the trunk: 0 hangs, 1 stands out or higher."""
    G = st['G']; d = G['upperarm02' + x] @ o.b.arm[x[1]]['d']; t = G['spine01'] @ np.array([0, 0, -1.]); return float(np.clip((np.degrees(np.arccos(np.clip(d @ t, -1, 1))) - 35) / 50, 0, 1))


def folds(S, p, c, X, o, do, path, w, u, st):
    for pts, ends, base in o.folds.get(p.name, ()):
        k = base
        if isinstance(ends, str): k = base * lift(o, st, ends[4:])
        elif ends is not None:
            key = 'e%s' % np.round(ends, 4).tobytes(); pin = c.__dict__.setdefault('pinned', {}).get(key)
            if pin is None: pin = c.pinned[key] = c.pin(ends) + (0,)
            now, rest = (np.linalg.norm(np.diff(wear.pinned(Y, pin[:2]), axis=0)) for Y in (X, c.V)); k += np.clip((1 - now / rest) * 4, -.6, 1.2)
        if k < .45: continue
        y, ok = on_net(S, p, c, X, pts); seen, _ = S.seen(wear.pinned(X, c.pinned[np.round(np.asarray(pts, float), 5).tobytes()]), p, .03); ok = ok & seen
        part = runs(ok, 2)
        if not part: continue
        i, j = part[0]
        if j - i < .6 * len(y) or np.linalg.norm(np.diff(y[i:j], axis=0), axis=1).sum() < 13 * u: continue      # a piece of a fold is only a scratch
        q = ink.through(y[i:j]); n = max(4, int(len(q) * min(1., .45 + .55 * k))); do('clip', path, ink.brush(q[:n], w * .95, w * .4, 1.5), ink.INK)


def runs(ok, least=3):
    out, a = [], None
    for i, x in enumerate(list(ok) + [False]):
        if x and a is None: a = i
        if not x and a is not None:
            if i - a >= least: out.append((a, i))
            a = None
    return out


def joined(S, p, z, Y, u):
    """Where the outline of a sleeve (or of the shirt) is no edge at all: beside the seam, with the same cloth on the other side."""
    near = np.array([((Y - q) ** 2).sum(1).min() for q in z]) < (5 * u) ** 2; t = np.gradient(ink.soft(z, 2., True), axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; cloth = [i for i, q in enumerate(S.p) if q.name in ('shirt', 'sleeveL', 'sleeveR')]; own = S.p.index(p); same = np.zeros(len(z), bool)
    for g in (3.2 * u, -3.2 * u):
        x, y = (z + n * g).astype(int).T; ok = (x >= 0) & (y >= 0) & (x < S.W) & (y < S.H); i = np.where(ok, S.top[y.clip(0, S.H - 1), x.clip(0, S.W - 1)], -1); same |= np.isin(i, cloth) & (i != own)
    return near & same


def seam(S, p, o, st, row, do, w, u):
    """Where the sleeve is sewn on: only one short fold in the armpit, open to both ends. A line round the shoulder looks like a ball that was stuck on."""
    X = st['shirt']; Y = ink.soft(X[row], len(row) / 14, True) if len(row) > 20 else X[row]; low = int(np.argmin(o.shirt.V0[row, 2])); n = len(Y); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.roll(o.shirt.V0[row], -low, 0), axis=0), axis=1))]; e1, e2 = int(np.searchsorted(L, .022 * o.k)), n - int(np.searchsorted(L, L[-1] - .026 * o.k)); k = (low + np.arange(-e2, e1 + 1)) % n; q = S.view(Y)[:, :2]; ok = ((p.N[row] * (S.view.at - Y)).sum(1) > 0)[k]
    for i, j in runs(ok, 4): do('fill', ink.brush(ink.through(q[k[i:j]][::2]), w * .35, w * .9, .6), ink.INK) if j - i < 8 else [do('fill', ink.brush(z, w * .9, w * .3, 1.4), ink.INK) for z in (ink.through(q[k[(i + j) // 2:j]][::2]), ink.through(q[k[i:(i + j) // 2 + 1]][::-2]))]


def net_line(S, p, X, row, do, w, u, color=ink.INK, ends=False, least=5):
    """A line of the garment (hem, cuff, collar), as far as one sees it."""
    ok, q = S.seen(X[row], p, .025); ok = ok & ((p.N[row] * (S.view.at - X[row])).sum(1) > 0); way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; out = []
    x_, y_ = q.astype(int).T; front = S.top[y_.clip(0, S.H - 1), x_.clip(0, S.W - 1)] > S.p.index(p)      # something else lies over the line there
    for a, z in runs(ok, 1):      # a gap is closed, but never over an arm in front of it
        if out and way[a] - way[out[-1][1] - 1] < (4 if front[out[-1][1]:a].any() else 16) * u: out[-1] = (out[-1][0], z)
        else: out.append((a, z))
    for a, z in out:
        if z - a > 2 and way[z - 1] - way[a] > least * u: do('line', ink.path_of(ink.curves(q[a:z], False, 1.2 * u, sig=4. * u), False), w, color)


def inner(S, p, st, o, skin, do, path, w, u):
    n = p.name
    if n == 'shirt':
        for r in o.shirt.lines['hem'] + o.shirt.lines['collar']: net_line(S, p, st['shirt'], r, do, w * .85, u)
        folds(S, p, o.shirt, st['shirt'], o, do, path, w, u, st)
    elif n.startswith('sleeve') and 'inside' not in n:
        for r in o.shirt.lines['cuff']: net_line(S, p, st['shirt'], r, do, w * .85, u)
        folds(S, p, o.shirt, st['shirt'], o, do, path, w, u, st)
    elif n.startswith('shorts') and 'inside' not in n:
        for r in o.shorts.lines['band']: net_line(S, p, st['shorts'], r, do, w * .85, u)
        folds(S, p, o.shorts, st['shorts'], o, do, path, w, u, st)
    elif n.startswith('sock'):
        for r in o.sock.lines['stripe']: net_line(S, p, st['sock'], r, do, w * 1.1, u, S.c.stripe)
    elif n.startswith('arm'):
        g = skin.digit[skin.T[n]]; hand = skin.hand[skin.T[n]]
        for c in S.creases(p, .005, g, 5, hand) + S.creases(p, .022, None, 9, ~hand): do('clipline', path, ink.path_of(c, False), w * .85)


def shoe(S, p, c, st, do, path, w, u):
    """Navy upper, cream sole and toe cap, three laces, a piece at the heel."""
    dark = ink.angular(p.dark, 3.4 * u, 40 * u * u, p.off); do('clip', path, dark, p.tone[1]); X = st[p.name]; b = c.b; L = b.leg['L']; A = b.J['foot.' + p.name[-1]]; way = unit(np.array([.075 * (1 if p.name[-1] == 'L' else -1), -1, 0])); side = np.array([way[1], -way[0], 0]) * -1; at = lambda t, s_, z: A * [1, 1, 0] + way * t * L['toe'] + side * s_ + np.array([0, 0, z])
    for r in c.lines['heel']: net_line(S, p, X, r, do, w * .8, u)
    for t in (.26, .38, .50):
        z = .068 - .050 * (t - .2); y, ok = on_net(S, p, c, X, [at(t + .02, -.026, z - .012), at(t, -.012, z), at(t, .012, z), at(t + .02, .026, z - .012)])
        for i, j in runs(ok, 2): do('clip', path, ink.brush(ink.through(y[i:j]), w * 1.1, w * .9), S.c.lace)
    for name, m in (('sole', ~c.side['sole']), ('cap', c.side['cap'] & c.side['sole'])):
        q = p.mask & m[p.tid.clip(0)]
        if q.sum() < 14 * u * u: continue
        a = ink.outline(q, err=.7 * u, least=8 * u * u, off=p.off); do('fill', a, S.c.sole[0]); do('clip', a, dark, S.c.sole[1]); do('line', a, w * .8)


def hair(S, group, do, w, u, st, o, skin, view):
    """Neighbouring locks are one shape: first all outlines, then all colour over them, then a few lines from the tips inwards."""
    paths, sides = [], []
    for p in group:
        if p.name.startswith('cap'): paths.append(ink.outline(p.mask, err=.7 * u, least=40 * u * u, off=p.off, holes=False)); sides.append(None); continue
        n = len(p.V) // 2; a, b = p.q[:n, :2] + p.off, p.q[n:, :2] + p.off; fa, fb = (ink.fit(ink.even(q, 1.5), .7 * u) for q in (a, b[::-1])); paths.append(ink.path_of(fa + fb)); sides.append((a, b))
    for a in paths: do('line', a, w * 2)
    for p, a in zip(group, paths): do('fill', a, S.c.hair[1 if p.name == 'cap inside' else 0])
    for p, a, e in zip(group, paths, sides):
        if e is None and p.name == 'cap inside': continue
        if e is None: cap(S, p, do, a, w, u, st, o, view); continue
        do('fill', a, S.c.hair[0]); q, _, wd, l = p.how['lock']; n = len(q); A, C = e; M = (A + C) / 2; down = (A - C) @ np.array([0, 1.]) ; low, high = (A, C) if down.mean() > 0 else (C, A); z = int(n * .84); k = int(n * .46); mix = lambda i, t: low[i] * (1 - t) + high[i] * t
        do('clip', a, ink.polygon(np.vstack([low[:z] + (low[:z] - high[:z]) * .2, [mix(z - 4, .30), mix(k + 4, .42), mix(k + 5, .26), mix(4, .62), mix(0, .62)]])), S.c.hair[1])
        for x in (A, C): do('line', ink.path_of(ink.fit(ink.even(x[int(n * (.50 if l.get('bunch') else .35)):], 1.5), .7 * u), False), w * .9)


def cap(S, p, do, a, w, u, st, o, view):
    c, X = o.cap, st['cap']; h = o.h; z0 = o.m['chin'][2]
    if p.dark is not None: do('clip', a, ink.angular(p.dark, 7 * u, 200 * u * u, p.off), S.c.hair[1])
    for q in (1, -1):      # strands from the parting to the back, and a little light on them
        for row, thin in ((((.03, -.42, .97), (.20, -.26, .95), (.31, -.02, .82), (.33, .12, .66)), 1), (((.02, -.20, 1.02), (.16, -.06, 1.0), (.27, .12, .86)), .8)):
            y, ok = on_net(S, p, c, X, [(x * q * h, d * h, z0 + z * h) for x, d, z in row]); do_line(do, 'clip', a, y, ok, w * .8 * thin, u)
        for x, d, z, l in ((.15, -.22, .99, .05), (.18, -.15, .97, .07), (.19, -.08, .96, .05)):
            y, ok = on_net(S, p, c, X, [(x * q * h, d * h, z0 + z * h), ((x + .03) * q * h, (d + l * .5) * h, z0 + (z - .02) * h), ((x + .055) * q * h, (d + l) * h, z0 + (z - .05) * h)]); do_line(do, 'clip', a, y, ok, w * .75, u, S.c.tick)


def on_net(S, p, c, X, pts):
    k = np.round(np.asarray(pts, float), 5).tobytes(); memo = c.__dict__.setdefault('pinned', {}); pin = memo.get(k) or memo.setdefault(k, c.pin(pts)); Y = wear.pinned(X, pin); n = np.cross(X[pin[0][:, 1]] - X[pin[0][:, 0]], X[pin[0][:, 2]] - X[pin[0][:, 0]]); q = S.view(Y)[:, :2]; ok = (n * (S.view.at - Y)).sum(1) > .10 * np.linalg.norm(n, axis=1) * np.linalg.norm(S.view.at - Y, axis=1); return q, ok


def do_line(do, how, a, q, ok, w, u, color=ink.INK, least=3, thin=.35):
    """A free stroke, as far as its points can be seen; it ends thin."""
    for i, j in runs(ok, 2):
        if np.linalg.norm(np.diff(q[i:j], axis=0), axis=1).sum() > least * u: do('clip', a, ink.brush(ink.through(q[i:j]), w, w * thin, 1.6), color)


def round_head(o, V, st):
    """The head shaded as one round shape, not every bump of the face."""
    G, P = st['G']['head'], st['P']['head']; h = o.h; c = np.array([0, -.10 * h, o.m['chin'][2] + .52 * h]) - o.b.pivot['head']; q = (V - P) @ G - c; n = q / (np.array([.40, .52, .56]) * h) ** 2; return (n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)) @ G.T


def poly(p): q = sk.Path(); q.addPoly([sk.Point(*map(float, x)) for x in p], True); return q


def face_on(S, p, skin, st, f, do, path, w, u, view):
    """The face is designed once from the front, in heights of the head: (to her left, up from the chin). It lies on the skin and turns with it."""
    o = skin.o; X = skin.face(st['V']); G, P = st['G']['head'], st['P']['head']; N = B.normals(X, skin.hT); eye = (view.at - P) @ G; az = float(np.degrees(np.arctan2(eye[0], -eye[1]))); far = -1 if az > 0 else 1
    def put(pts):
        i, k = skin.on_face(pts); Y = (X[i] * k[..., None]).sum(1); n = (N[i] * k[..., None]).sum(1); d = view.at - Y; return view(Y)[:, :2], (n * d).sum(1) > .08 * np.linalg.norm(d, axis=1) * np.linalg.norm(n, axis=1)
    def stroke(pts, w0, w1=None, color=ink.INK, power=1.6, n=24, lips=False):
        q, ok = put(pts)
        if lips: ok = ok | put([(x, z + .024) for x, z in pts])[1] | put([(x, z - .024) for x, z in pts])[1]      # the line lies in the groove between the lips: it is seen when one of the lips is
        for i, j in runs(ok, 2): do('clip', path, ink.brush(ink.through(q[i:j], n), w0, w0 * .4 if w1 is None else w1, power), color)
    def swell(pts, w0):      # thin, thick, thin
        q, ok = put(pts)
        for i, j in runs(ok, 3): c = ink.through(q[i:j], 24); t = np.linspace(0, 1, 24); d = np.gradient(c, axis=0); m = np.stack([-d[:, 1], d[:, 0]], 1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9; k = (w0 * (.35 + .65 * np.sin(np.pi * t) ** .7) / 2)[:, None]; do('clip', path, ink.polygon(np.vstack([c + m * k, (c - m * k)[::-1]])), ink.INK)
    def shape(pts, color, line=0., soft=True):
        q, ok = put(pts)
        if ok.sum() < 3: return None
        a = ink.spline(q, True) if soft else ink.polygon(q); do('clip', path, a, color)
        if line: do('clipline', path, a, line)
        return a
    dark = S.c.skin[1]; gx, gz = f['gaze']; wd, lid, sq = f['wide'], f['lid'], f['squeeze']
    for q in (1, -1):
        m = lambda pts: [(x * q, z) for x, z in pts]; br, up = f['brow'], f['brow_up']; zi, zo, za = .550 - .040 * br + .060 * up - .03 * sq, .560 + .012 * br + .040 * up - .022 * sq, .592 - .004 * br + .065 * up - .04 * sq; xi = .078 - .012 * max(br, 0)
        shape(m([(xi + .01, zi - .010), (.20, za - .030), (.17, .505 + .02 * up - .02 * lid), (.075, .500)]), dark, soft=False)      # shade of the brow
        if lid > .75:
            z = .438 - .008 * sq; swell(m([(.052, z + .004), (.10, z - .016), (.15, z - .022), (.20, z - .012), (.255, z + .012)]), 2.3 * w); stroke(m([(.215, z - .004), (.245, z + .010), (.278, z + .012)]), 1.4 * w, .5 * w); stroke(m([(.09, z + .036 - .012 * sq), (.15, z + .040 - .014 * sq), (.21, z + .034 - .010 * sq)]), .8 * w); stroke(m([(.11, z - .050), (.155, z - .054), (.20, z - .044)]), .7 * w)
            if sq > .3: stroke(m([(.265, z + .045), (.290, z + .053)]), .55 * w); stroke(m([(.268, z - .020), (.293, z - .028)]), .55 * w); stroke([(.030 * q, .515), (.024 * q, .485)], .6 * w)
        else:
            top = lambda t: .458 + (t - .458) * (1 + .55 * wd) * (1 - .95 * lid) - .010 * lid; low = lambda t: .458 + (t - .458) * (1 + .45 * wd); U = [(.062, .438), (.095, top(.480)), (.148, top(.498)), (.205, top(.488)), (.248, .458)]; D = [(.205, low(.424)), (.150, low(.411)), (.100, low(.419))]
            e, ok = put(m(U + D))
            if ok.sum() < 4: continue
            white = ink.spline(e, True); do('clip', path, white, 'f1ead9'); cx, cz = .152 + .038 * gx * q, .455 + .022 * gz; ring = lambda r, a=0, b=0: [(cx * q + a + r * np.cos(t), cz + b + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)[:-1]]; both = sk.Op(white, path, sk.PathOp.kIntersect_PathOp) or white
            for r, color in ((.049 - .011 * wd, S.c.iris), (.026 - .008 * wd, '1c1413')): do('clip', both, ink.spline(put(ring(r))[0], True), color)
            do('clipline', both, ink.spline(put(ring(.049 - .011 * wd))[0], True), .7 * w); do('clip', both, ink.spline(put(ring(.0125, .018, .018))[0], True), 'f8f4e8')
            swell(m(U), 2.0 * w); q2, ok2 = put(m([(.225, .478), (.285, .474 + .01 * wd), (.248, .452)])); do('clip', path, ink.polygon(q2), ink.INK) if ok2.sum() > 1 else None; stroke(m(D[::-1][:0] + [(.225, low(.436)), (.19, low(.418)), (.145, low(.411)), (.105, low(.418))]), .85 * w); stroke(m([(.085, top(.505)), (.14, top(.527) + .004), (.20, top(.520))]), .75 * w)
        shape(m([(xi, zi - .012), (.19, za - .016), (.300, zo), (.20, za + .014), (xi - .006, zi + .026)]), S.c.brow, soft=False)
    # nose: the ridge on the far side, the wing on the near side
    a = abs(az); side = -far
    if a > 14: shape([(.0, .335), (.045 * side, .300), (.038 * side, .268), (.0, .268)], dark, soft=False); stroke([(0, .425), (0, .375), (0, .338), (0, .305), (.004 * side, .280), (.022 * side, .272)], .5 * w, 1.0 * w, power=.7) if a < 62 else None
    else: shape([(.0, .335), (.040, .296), (.030, .268), (-.030, .268), (-.02, .30)], dark, soft=False); stroke([(-.02, .272), (0, .264), (.02, .272)], .9 * w)
    for q in ((side,) if a > 14 else (1, -1)): stroke([(.050 * q, .312), (.064 * q, .296), (.060 * q, .278), (.046 * q, .272)], .85 * w, .8 * w); swell([(.020 * q, .270), (.032 * q, .275), (.045 * q, .270)], 1.5 * w)
    # mouth
    k, op = f['corner'], f['open']
    if f['mouth'] == 'shut':
        stroke([(-.098, .176 + .016 * k), (-.05, .186 + .004 * k), (0, .182 - .004 * k), (.05, .186 + .004 * k), (.098, .176 + .016 * k)], 1.0 * w, .8 * w, lips=True); shape([(-.045, .150), (.045, .150), (.012, .134)], dark, soft=False)
    elif f['mouth'] == 'teeth':      # teeth together, lips drawn back
        xs = np.linspace(-.112, .112, 29); ok = put([(x, .172) for x in xs])[1]; lo, hi = (xs[ok].min(), xs[ok].max()) if ok.any() else (-.112, .112)      # it ends at the outline of the face
        M = [(float(np.clip(x, lo, hi)), z) for x, z in [(-.112, .172 + .03 * k), (-.06, .214), (0, .210), (.06, .214), (.112, .172 + .03 * k), (.066, .138), (0, .130), (-.066, .138)]]; a_ = shape(M, 'f1ead9'); stroke([(-.095, .176), (0, .172), (.095, .176)], .8 * w, .8 * w); shape(M, 'f1ead9') if a_ is None else do('clipline', path, a_, 1.0 * w); shape([(-.04, .122), (.04, .122), (.01, .106)], dark, soft=False)
    else:
        l = .188 - .150 * op; c = .178 - .050 * op + .02 * k; ro = f['round']; n = 1 - .46 * ro; x = (.088 - .006 * op) * n; c += .014 * ro; M = [(-x, c), (-.050 * n, .206), (0, .212), (.050 * n, .206), (x, c), (.062 * n, l + .022), (0, l), (-.062 * n, l + .022)]; a_ = shape(M, S.c.mouth)
        if a_ is not None:
            both = sk.Op(a_, path, sk.PathOp.kIntersect_PathOp) or a_; do('clip', both, ink.spline(put([(-.05, l - .01), (-.035, l + .035 * op + .012), (.005, l + .045 * op + .012), (.04, l + .030 * op + .010), (.055, l - .01), (0, l - .03)])[0], True), S.c.tongue); do('clip', both, ink.polygon(put([(-.09, .225), (.09, .225), (.052, .190), (0, .194), (-.052, .190)])[0]), 'f1ead9') if ro < .5 else None; do('clipline', path, a_, 1.0 * w); shape([(-.035, l - .022), (.040, l - .022), (.010, l - .036)], dark, soft=False)


def ear(S, st, o, do, w, u, view, q):
    """Her ear on the side q, drawn on a leaf that stands off the head a little."""
    G, P = st['G']['head'], st['P']['head']; h = o.h; z0 = o.m['chin'][2]; y0 = o.m['ear.L'][1] / h; at = lambda y, z: P + G @ (np.array([q * (.352 + .42 * max(y + .13, 0)) * h, (y0 + y) * h, z0 + z * h]) - o.b.pivot['head']); put = lambda pts: view(np.array([at(*p) for p in pts]))[:, :2]; n = G @ B.unit(np.array([q * .93, -.36, 0])); d = B.unit(view.at - at(0, .45))
    if n @ d < .12: return
    a = ink.spline(put([(-.095, .455), (-.105, .520), (-.070, .590), (.000, .612), (.060, .575), (.070, .500), (.035, .400), (-.010, .315), (-.060, .272), (-.100, .300)]), True); do('fill', a, S.c.skin[0]); do('clip', a, ink.polygon(put([(-.050, .555), (.012, .545), (.030, .470), (-.020, .350), (-.055, .330), (-.060, .43)])), S.c.skin[1]); do('clipline', a, ink.spline(put([(-.060, .470), (-.052, .545), (-.005, .570), (.030, .525)])), .85 * w); do('clipline', a, ink.spline(put([(-.040, .490), (.004, .470), (-.022, .420), (-.028, .375)])), .8 * w); do('line', a, w)
