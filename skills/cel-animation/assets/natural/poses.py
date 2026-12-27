"""Natural poses for the 3D stage, one function per gesture. Each gives back the description of ONE person; put it into `people` of a scene and change what you like.
    from poses import point_at
    scene = dict(people=[point_at((1.4, -.3, 1.5), side='right', at=(0, 0), who='man')], ...)
target: a place in the room (metres; x right, y away from the camera, z up). side: the hand that does it. face: where the hips point, in degrees (0 = to the camera, 90 = to the right of the picture); leave it out and the person turns as people turn.
The numbers in them come from recordings of real people (gestures.json). Whoever is much taller or smaller than 1.75: tall=."""
import numpy as np
unit = lambda v: np.array(v, float) / max(float(np.linalg.norm(v)), 1e-9)
q_ = lambda side: 1 if side == 'left' else -1                         # left hand: +1
other_ = lambda side: 'right' if side == 'left' else 'left'
r_ = lambda v: tuple(round(float(x), 3) for x in v)
heading = lambda a, b: float(np.degrees(np.arctan2(b[0] - a[0], -(b[1] - a[1]))))       # the face= that looks from a to b


def basis(face):
    """Directions of a person who faces like this: left, forward, up."""
    a = np.radians(face); return np.array([np.cos(a), np.sin(a), 0]), np.array([np.sin(a), -np.cos(a), 0]), np.array([0, 0, 1.])


def shoulder(at, face, side, tall=1.75, bend=0., lean=0., twist=0., low=0., reach=.034):
    """Where the shoulder is, before the arm moves. low: how much lower the hips are than in standing; reach: how far it comes forward with the arm."""
    l, f, u = basis(face); k = tall / 1.75; L, F, _ = basis(face + twist); b, s = np.radians(bend * .8), np.radians(lean * .8); up = .46 * k; hip = .965 * k - low; axis = u * np.cos(b) * np.cos(s) + f * np.sin(b) + l * np.sin(s); return np.array([at[0], at[1], hip]) + axis * up + L * q_(side) * .213 * k + F * reach * k - u * .012 * k


def _r(axis, d):
    c, s = np.cos(np.radians(d)), np.sin(np.radians(d)); i = 'xyz'.index(axis); R = np.eye(3); j, k = (i + 1) % 3, (i + 2) % 3; R[j, j] = R[k, k] = c; R[j, k] = -s; R[k, j] = s; return R


def level(p, tall=1.75, share=.85):
    """Keeps the eyes level: a person whose trunk is bent or leaned and who looks to the side rights the head, nearly all the way. Adds the tilt of the head that does it (the stage only turns and nods by itself)."""
    t = p.get('look')
    if t is None or isinstance(t, str) or isinstance(t[0], str): return p
    sp = p.get('spine', {}); C = _r('z', p['face'] + sp.get('twist', 0)) @ _r('y', sp.get('lean', 0)) @ _r('x', sp.get('bend', 0)); eye = (shoulder(p['at'], p['face'], 'left', tall, sp.get('bend', 0), sp.get('lean', 0), sp.get('twist', 0)) + shoulder(p['at'], p['face'], 'right', tall, sp.get('bend', 0), sp.get('lean', 0), sp.get('twist', 0))) / 2 + C[:, 2] * .25 * tall / 1.75
    v = C.T @ unit(np.array(t, float) - eye); turn = np.clip(np.degrees(np.arctan2(v[0], -v[1])) * .78, -72, 72); T = np.arange(-40, 40.5, .5); off = [abs((C @ _r('z', turn) @ _r('y', a))[2, 0]) for a in T]; p['head'] = dict(p.get('head', {}), tilt=round(float(T[int(np.argmin(off))]) * share, 1)); return p


def relax(p, side, how='hang', tall=1.75):
    """The arm that has nothing to do: puts it into p. Hanging it is bent a little, 12 degrees from the ribs, as in the recordings (13; 5 to 30)."""
    if how == 'hang': p[side + ' arm'] = dict(front=2, out=11, bend=24, turn=4, palm=24)
    else: p[side + ' hand'] = rest(side, how, tall=tall)
    return p


def rest(side, how='hang', face=0., at=(0, 0), tall=1.75):
    """The arm that has nothing to do."""
    k = tall / 1.75
    if how == 'hang': return dict(to=('own', q_(side) * .28 * k, .06 * k, .885 * k), elbow='back out', shape='relaxed', palm='in')
    if how == 'hip': return dict(to='%s hip' % side, elbow='out back')
    if how == 'thigh': return dict(to='%s thigh' % side, elbow='out back')
    return how


UPPER, FORE = .288, .274                                              # the arm of a man of 1.75


def arm_to(S, target, side, face, elbow=48, wrist=14, outside=.5, shape='point', tall=1.75, **more):
    """A hand that shows from the shoulder S to the target. elbow, wrist: how far they are bent (0 = straight). The elbow hangs below the line and a little outside, as in the recordings; the wrist makes up for it, so that the finger lies on the line to the target."""
    k = tall / 1.75; T = np.array(target, float); v = unit(T - S); l, f, u = basis(face); e = -u + l * q_(side) * outside; e = unit(e - (e @ v) * v); A, B = UPPER * k, FORE * k; c = np.radians(elbow); d = np.sqrt(A * A + B * B + 2 * A * B * np.cos(c)); t = np.arcsin(A * np.sin(c) / d) - np.radians(wrist)
    W = S + d * (v * np.cos(t) + e * np.sin(t)); return dict(to=r_(W), at='wrist', shape=shape, elbow=r_(e), fingers=r_(unit(T - W)), **more)


def elbow_at(S, W, way, tall=1.75):
    """Where the elbow is between shoulder S and wrist W when it goes this way."""
    a, b = UPPER * tall / 1.75, FORE * tall / 1.75; v = np.array(W) - S; d = min(float(np.linalg.norm(v)), .999 * (a + b)); v = unit(v); x = (a * a - b * b + d * d) / 2 / d; n = np.array(way, float); n = unit(n - (n @ v) * v); return S + v * x + n * np.sqrt(max(a * a - x * x, 0))


def point_at(target, side='right', at=(0, 0), who='man', face=None, out=30, tall=1.75, elbow=48, bend=5, lean=-4, twist=0, other='hang', pose='contrapposto', **more):
    """Shows a person or a place in the room. The whole person turns until the target lies about 30 degrees to the side of the arm (0 to 70); the chest hardly twists against the hips and leans a little AWAY from the arm. The eyes are on the target. Elbow bent about 50, hanging, 5 cm outside; the other arm hangs."""
    q = q_(side); face = heading(at, target) - q * out if face is None else face; S = shoulder(at, face, side, tall, bend, q * lean, twist)
    p = dict(who=who, pose=pose, at=at, face=round(face, 1), spine=dict(bend=bend, lean=q * lean, twist=twist), look=r_(target)); p[side + ' hand'] = arm_to(S, target, side, face + twist, elbow, tall=tall); relax(p, other_(side), other, tall); p.update({'side': other_(side)} if pose == 'contrapposto' else {}); p.update(more); return level(p, tall)


def lean_on(top=.75, hands='both', at=(0, 0), who='man', face=0, tall=1.75, bend=None, wide=.27, look=None, other='hip', step=True, low=.02, **more):
    """Leans on a table (top: its height) with both hands or with the 'left' or 'right' one. The shoulder is over the hand; the elbow stays soft and points out and back. bend: slope of the trunk; without it, what the height needs. The hands land about 30 to 40 cm in front of the hips: put the edge of the table 15 to 20 cm in front of `at`.
    step: one foot forward under the table, the other behind, as both recorded people stood."""
    k = tall / 1.75; both = hands == 'both'; bend = bend if bend is not None else 32 if both else 24; lean = 0 if both else 7 * q_(hands); l, f, u = basis(face); p = dict(who=who, pose='stand', at=at, face=face, spine=dict(bend=bend, lean=lean, twist=0), hips=dict(drop=low)); side_ = ['left', 'right'] if both else [hands]
    for s in side_:
        S = shoulder(at, face, s, tall, bend, lean, 0, low, .0); W = np.array([0, 0, top + .035]) + (S - [0, 0, S[2]]) + f * -.01 + l * q_(s) * (wide - .213) * k; far = float(np.linalg.norm(W - S)); full = (UPPER + FORE) * k
        if far > full * .975 and bend < 75: return lean_on(top, hands, at, who, face, tall, bend + 2, wide, look, other, step, low, **more)      # the arm does not reach the table yet: lean deeper
        g = unit(f + l * q_(s) * .45); p[s + ' hand'] = dict(to=r_(np.array([W[0], W[1], top + .004]) + g * .075 * k), at='palm', palm='down', shape='spread', fingers=r_(g), elbow=r_(unit(l * q_(s) - f * .8)))
    if not both: relax(p, other_(hands), other, tall)
    if step: a, b = ('left', 'right') if hands != 'left' else ('right', 'left'); p[a + ' foot'] = dict(to=r_(np.array([at[0], at[1], 0]) + l * q_(a) * .12 * k + f * .14 * k), toe=10); p[b + ' foot'] = dict(to=r_(np.array([at[0], at[1], 0]) + l * q_(b) * .13 * k - f * .26 * k), toe=18)
    if look is not None: p['look'] = look
    p.update(more); return level(p, tall)


# ---- at a table -------------------------------------------------------------------------------------------------------------------------------------

def sit(at=(0, 0), who='man', face=0, seat=.45, slope=8, twist=0, look=None, feet=True, tall=1.75):
    """The body of somebody who sits. slope: how far the whole trunk is inclined (0 upright). It comes half from the hips and half from the back: whoever only bends the back looks like a sack. One foot stands further back than the other."""
    k = tall / 1.75; l, f, _ = basis(face); p = dict(who=who, pose='sit', on=seat, at=at, face=face, hips=dict(tilt=round(.6 * slope, 1)), spine=dict(bend=round(.6 * slope, 1), lean=0, twist=twist))
    if feet:
        for s, a, b, t in (('left', .15, .46, 10), ('right', .14, .30, 14)): p[s + ' foot'] = dict(to=r_(np.array([at[0], at[1], 0]) + l * q_(s) * a * k + f * b * k), toe=t)
    if look is not None: p['look'] = look
    return p


def seated_shoulder(p, side, tall=1.75, reach=.0):
    """The shoulder of a person made by sit()."""
    slope = p['hips']['tilt'] + .67 * p['spine']['bend']; return shoulder(p['at'], p['face'], side, tall, slope / .8, 0, p['spine']['twist'], .965 * tall / 1.75 - p['on'] - .09, reach)


def on_table(p, side, top=.75, hand=(.13, .52), tall=1.75, shape='relaxed'):
    """Forearm and hand lie on the table: the elbow at the edge and outside, the hand further in. hand: how far from the middle and in front of the hips it lies."""
    k = tall / 1.75; l, f, _ = basis(p['face']); o = np.array([p['at'][0], p['at'][1], 0]); H = o + l * q_(side) * hand[0] * k + f * hand[1] * k; E = o + l * q_(side) * .275 * k + f * (hand[1] - .29) * k
    return dict(to=r_(H + [0, 0, top + .028]), palm='down', shape=shape, fingers=r_(unit(H - E)), elbow=r_(unit(l * q_(side) * .8 + f * .25 - np.array([0, 0, .6]))))


def sit_at(top=.75, at=(0, 0), who='man', face=0, seat=.45, slope=15, look=None, left=(.10, .56), right=(.14, .49), tall=1.75, **more):
    """Sits at a table, both forearms on it. left, right: where the hands lie (from the middle, in front of the hips), never both alike. The edge of the table belongs 18 to 25 cm in front of the hips."""
    p = sit(at, who, face, seat, slope, 0, look, tall=tall); near = max(0, 14 - slope) * .007; left, right = ((a, b - near) for a, b in (left, right)); p['left hand'] = on_table(p, 'left', top, left, tall); p['right hand'] = on_table(p, 'right', top, right, tall); p.update(more); return p


def glance(p, target, tall=1.75, share=.6):
    """Where the FACE goes when somebody looks down at a thing: only part of the way (share), the eyes do the rest. Recorded faces sink 16 degrees to a thing on the table, not 40."""
    mid = (seated_shoulder(p, 'left', tall) + seated_shoulder(p, 'right', tall)) / 2 if p.get('pose') == 'sit' else (shoulder(p['at'], p['face'], 'left', tall, p['spine']['bend'] * 1.6) + shoulder(p['at'], p['face'], 'right', tall, p['spine']['bend'] * 1.6)) / 2
    eye = mid + basis(p['face'])[1] * .09 + np.array([0, 0, .25 * tall / 1.75]); v = np.array(target, float) - eye; h = max(float(np.hypot(v[0], v[1])), .05); return r_([target[0], target[1], eye[2] - h * np.tan(share * np.arctan2(-v[2], h))])


def body_for(target, side, at, who, face, seat, slope, twist, tall, far):
    """Sitting or standing person who inclines until the target is no further away than `far` straight arms."""
    while True:
        if seat: p = sit(at, who, face, seat, slope, twist, r_(target), tall=tall); S = seated_shoulder(p, side, tall, .03)
        else: p = dict(who=who, pose='stand', at=at, face=round(face, 1), hips=dict(tilt=round(.5 * slope, 1)), spine=dict(bend=round(.6 * slope, 1), lean=0, twist=twist), look=r_(target)); S = shoulder(at, face, side, tall, slope * 1.2, 0, twist)
        if float(np.linalg.norm(np.array(target) - S)) <= far * (UPPER + FORE) * tall / 1.75 or slope >= 44: p['look'] = glance(p, target, tall); return p, S
        slope += 2


def point_down(target, side='right', at=(0, 0), who='man', face=None, seat=.45, top=.75, elbow=50, slope=12, twist=None, gap=.08, other=None, tall=1.75, **more):
    """Points at a thing on the table. Trunk and head incline to the thing, the elbow stays bent about 50 and hangs lower than the line, the finger stops a hand's breadth before the thing. seat=None: he stands. The other forearm lies on the table."""
    q = q_(side); face = (0 if seat else heading(at, target) + q * 3) if face is None else face; off = (heading(at, target) - face + 180) % 360 - 180; twist = float(np.clip(off * .3, -14, 14)) if twist is None else twist
    p, S = body_for(target, side, at, who, face, seat, slope, round(twist, 1), tall, 1.16); T = np.array(target, float); k = tall / 1.75; e = elbow; l, f, u = basis(face)
    while not seat:                                                    # standing: like point_at, too near: the elbow bends more, the hand never runs into the thing
        a = arm_to(S, target, side, face + twist, e, wrist=12, outside=.8, shape='point', tall=tall)
        if np.linalg.norm(T - np.array(a['to'])) > .185 * k + gap or e >= 125: break
        e += 4
    if seat:                                                           # at the table: the wrist just above the top, the elbow as low as the edge allows and otherwise outside
        d = go = unit((T - S) * [1, 1, 0])
        for _ in range(4):                                             # hand and forearm agree: the finger comes to the thing a little from the side of the elbow
            W = T - go * (.185 * k + gap); W[2] = max(top + .062, min(T[2] + .02, top + .12)); v = unit(W - S); low = unit(-u + (u @ v) * v); out = unit(l * q - (l @ v) * q * v)
            for t in range(0, 100, 5):
                way = low * np.cos(np.radians(t)) + out * np.sin(np.radians(t)); E = elbow_at(S, W, way, tall)
                if t >= 25 and E[2] > top + .055: break
            go = unit(.35 * d + .65 * unit((W - E) * [1, 1, 0]))
        a = dict(to=r_(W), at='wrist', shape='point', elbow=r_(way), fingers=r_(unit(T - W)))
    p[side + ' hand'] = a; o = other_(side); p.update({o + ' hand': other if isinstance(other, dict) else on_table(p, o, top, (.09, .48), tall)} if seat or isinstance(other, dict) else {}); relax(p, o, other or 'hang', tall) if not seat and not isinstance(other, dict) else None; p.update(more); return p


def reach_for(target, side='right', at=(0, 0), who='man', face=None, seat=.45, top=.75, thick=.065, slope=8, twist=None, other=None, tall=1.75, **more):
    """Takes a glass or a cup. target: the middle of the glass, where the hand holds it. The trunk goes along a little, the elbow stays bent about 70, low and slightly outside; the hand comes from the side with the thumb up. The other forearm lies on the table. seat=None: he stands."""
    q = q_(side); face = (0 if seat else heading(at, target) + q * 8) if face is None else face; off = (heading(at, target) - face + 180) % 360 - 180; twist = float(np.clip(off * .3, -12, 12)) if twist is None else twist
    p, S = body_for(target, side, at, who, face, seat, slope, round(twist, 1), tall, .98); l, f, u = basis(face); v = unit((np.array(target) - S) * [1, 1, 0]); H = np.array(target, float) - v * .10; E = elbow_at(S, H, -u + l * q * .75, tall); z = unit(H - E)[2]; fall = .8 * z if z < 0 or H[2] > S[2] - .1 else 0     # the hand goes down with the forearm
    p[side + ' hand'] = dict(to=r_(np.array(target) + l * q * (thick / 2 - .012)), at='grip', shape='cup', palm=r_(unit(-l * q + v * .12)), elbow=r_(unit(-u + l * q * .75)), fingers=r_(unit(v - l * q * .15 + u * fall)))
    o = other_(side); p.update({o + ' hand': other if isinstance(other, dict) else on_table(p, o, top, (.09, .48), tall)} if seat or isinstance(other, dict) else {}); relax(p, o, other or 'hang', tall) if not seat and not isinstance(other, dict) else None; p.update(more); return p


def drink(side='right', at=(0, 0), who='man', face=0, seat=.45, top=.75, thick=.065, back=16, slope=0, raised=None, around=.1, rise=.3, tilt=None, other=None, tall=1.75, **more):
    """The glass is at the mouth. The hand comes up to the head, not the head down to the glass; the elbow rises to the side, 50 to 75 degrees from hanging; the head goes back with the glass (back: 5 for the first sip, 24 in the middle, 50 for the last drop). raised: height of the elbow, 0 low, 1 as high as the shoulder. tilt: of the glass, else 22 more than the head: the glass tips first. seat=None: he stands."""
    q = q_(side); raised = .45 + back / 60 if raised is None else raised; l, f, u = basis(face); p = sit(at, who, face, seat, slope, tall=tall) if seat else dict(who=who, pose='contrapposto', side=other_(side), at=at, face=face, spine=dict(bend=slope, lean=0, twist=0)); p['head'] = dict(nod=-back, turn=0)
    a = np.radians(tilt if tilt is not None else 22 + back); axis = u * np.cos(a) - f * np.sin(a); F = -l * q * .8 + f * around + u * rise; F = unit(F - (F @ axis) * axis); palm = -q * np.cross(axis, F)      # the thumb is on the side of the rim, the fingers reach round the far side
    p[side + ' hand'] = dict(to='mouth', off=(q * .046, .030, -.05), at='grip', shape='cup', fingers=r_(F), palm=r_(palm), elbow=r_(unit(l * q * (.55 + .5 * raised) + f * .12 + u * (raised - .95))))
    o = other_(side); p.update({o + ' hand': other if isinstance(other, dict) else on_table(p, o, top, (.09, .48), tall)} if seat or isinstance(other, dict) else {}); relax(p, o, other or 'hang', tall) if not seat and not isinstance(other, dict) else None; p.update(more); return p


def eat(side='right', at=(0, 0), who='man', face=0, seat=.45, top=.75, slope=16, down=12, away=.10, other=None, tall=1.75, **more):
    """The fork is at the mouth. The trunk and the head come over the plate to meet it; the elbow hangs low and outside, never as high as the shoulder. away: how far the fingers are from the lips (length of the fork before them). The other forearm lies on the table."""
    q = q_(side); l, f, u = basis(face); p = sit(at, who, face, seat, slope, tall=tall); p['head'] = dict(nod=down, turn=0); p[side + ' hand'] = dict(to='mouth', off=(q * away * .55, away * .75, -away * .45), at='pinch', shape='pinch', elbow=r_(unit(-u + l * q * .7 + f * .1)))
    o = other_(side); p[o + ' hand'] = other if isinstance(other, dict) else on_table(p, o, top, (.21, .44), tall); p.update(more); return p


def telephone(side='right', at=(0, 0), who='man', face=0, thick=.034, tall=1.75, other='hang', pose='contrapposto', **more):
    """A telephone receiver at the ear. The handle goes from the ear forward and down to the chin; four fingers lie round its outer side, so that one sees knuckles from outside, the thumb along its inner side; the elbow hangs under it, to the outside; let it come forward and the wrist breaks. receiver_of() gives the places of the two shells."""
    q = q_(side); l, f, u = basis(face); d = receiver_of(side, face)[0]; k = tall / 1.75
    p = dict(who=who, pose=pose, at=at, face=face, spine=dict(bend=2, lean=0, twist=0), head=dict(nod=0, turn=0, tilt=0)); p.update({'side': other_(side)} if pose == 'contrapposto' else {})
    pal = -l * q - f * .5; pal = unit(pal - (pal @ d) * d); fi = np.cross(pal, d) * q; fi = fi if fi @ u > 0 else -fi; m = d * .092 + l * q * .05      # palm to the cheek and a little back, fingers across the handle, up and forward
    p[side + ' hand'] = dict(to=side + ' ear', off=(float(m @ l) * k, float(m @ f) * k, float(m @ u) * k), at='grip', hold=thick, palm=r_(pal), fingers=r_(fi), elbow=r_(unit(-u - f * .6 + l * q * .5)))
    relax(p, other_(side), other, tall); p.update(more); return p


def receiver_of(side='right', face=0.):
    """(direction from the earpiece to the mouthpiece, direction away from the head) of a receiver at the ear."""
    q = q_(side); l, f, u = basis(face); d = unit(f * .90 - u * .42 - l * q * .13); out = l * q; return d, unit(out - (out @ d) * d)


def hang_up(cradle, side='right', at=(0, 0), who='man', face=None, thick=.034, tall=1.75, along=None, bend=14, **more):
    """Lays the receiver down. cradle: the middle of the handle where it lies. The wrist has turned: palm down, knuckles above, the handle across the fingers. The fingers stay closed until it lies; only the next pose opens them (shape='relaxed', a hand's breadth higher)."""
    q = q_(side); face = heading(at, cradle) + q * 14 if face is None else face; l, f, u = basis(face); g = np.array(cradle, float); go = unit((g - [at[0], at[1], g[2]]) * [1, 1, 0]); a = unit(np.cross(u, go)) if along is None else unit(along)
    p = dict(who=who, pose='stand', at=at, face=round(face, 1), spine=dict(bend=bend, lean=q * 3, twist=0), look=r_(g)); p[side + ' hand'] = dict(to=r_(g), at='grip', hold=thick, along=r_(a), palm=r_(unit(-u * .8 - go * .1)), elbow=r_(unit(l * q * .8 - u * .5 - f * .2)))
    relax(p, other_(side), 'hang', tall); p.update(more); return p


# ---- with somebody ----------------------------------------------------------------------------------------------------------------------------------

def shake_hands(partner, side='right', at=(0, 0), who='man', face=None, height=1.10, eyes=1.62, bend=4, lean=3, twist=7, step=True, tall=1.75, **more):
    """Gives somebody the hand. partner: the place on the floor under the other person's hips, 80 cm away (75 to 90). Call it once for each of the two. Nobody stands exactly before the other: each is turned so that the partner lies about 27 degrees to the side of the shaking arm, that shoulder in front. height: where the hands meet, a little above the navel. eyes: height of the partner's eyes."""
    q = q_(side); face = heading(at, partner) - q * 27 if face is None else face; l, f, u = basis(face); A, B = np.array([*at, 0.]), np.array([partner[0], partner[1], 0.]); d = unit(B - A); M = (A + B) / 2 + u * height; S = shoulder(at, face, side, tall, bend, q * lean, -q * twist); way = -u + l * q * .35; E = elbow_at(S, M - d * .10, way, tall); d = unit(.4 * d + .6 * unit((M - d * .10 - E) * [1, 1, 0])); inward = np.cross(u, d); inward = -inward if inward @ l * q > 0 else inward      # the hand agrees with the forearm, so the two hands meet at an angle
    p = dict(who=who, pose='stand', at=at, face=round(face, 1), spine=dict(bend=bend, lean=q * lean, twist=-q * twist), look=r_(B + u * eyes))
    p[side + ' hand'] = dict(to=r_(M - inward * .017 - d * .022), at='palm', palm=r_(inward), fingers=r_(unit(d + u * .10)), shape='relaxed', elbow=r_(unit(-u + l * q * .35))); relax(p, other_(side), 'hang', tall)
    if step: a, b = side, other_(side); k = tall / 1.75; p[a + ' foot'] = dict(to=r_(A + l * q_(a) * .11 * k + f * .17 * k), toe=8); p[b + ' foot'] = dict(to=r_(A + l * q_(b) * .12 * k - f * .17 * k), toe=16)
    p.update(more); return p


def talk(listener=None, side='right', at=(0, 0), who='man', face=None, hand=(.42, .40, .40), palm='up', bend=3, lean=-1, twist=0, other='hang', pose='contrapposto', tall=1.75, **more):
    """Explains something with one hand. listener: a place to look at. hand: outside, in front, above the hips, in metres: OUT from the shoulder, so that air shows between arm and body; excited up to (.45, .5, .6). The middle of the recordings is (.21, .32, .24), but drawn that reads as a hand that scoops before the belly (scripts/scoop.py names it). palm: 'up' offers, 'in' measures. The elbow leaves the ribs and carries the forearm; the hand is never flat like a board. The other arm hangs, bent a little."""
    q = q_(side); face = heading(at, listener) + q * 8 if face is None and listener is not None else face or 0; l, f, u = basis(face + twist); k = tall / 1.75; W = np.array([at[0], at[1], .965 * k]) + l * q * hand[0] * k + f * hand[1] * k + u * hand[2] * k; pal = unit(u - l * q * .55 - f * .15) if palm == 'up' else unit(-l * q + u * .15)
    p = dict(who=who, pose=pose, at=at, face=round(face, 1), spine=dict(bend=bend, lean=q * lean, twist=twist)); p.update({'side': other_(side)} if pose == 'contrapposto' else {}); p[side + ' hand'] = dict(to=r_(W), at='palm', shape='relaxed', palm=r_(pal), fingers=r_(unit(f + l * q * .35 + u * .25)), elbow=r_(unit(-u - f * .35 + l * q * .8)))
    relax(p, other_(side), other, tall)
    if listener is not None: p['look'] = r_(listener)
    p.update(more); return p
