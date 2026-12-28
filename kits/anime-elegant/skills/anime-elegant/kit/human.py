"""human.py : no pose that a person cannot take. A pose goes through the 3D model (the posable figure of the main plugin, scripts/stage; the bodies of people.py) and comes back as the nearest one whose joints stay in the range of a person (limits.py).

  human.row(who, {accent: pose}) -> {accent: pose}        the key poses of one person, before the movement is worked out. Every hand with a goal comes back with elbow, palm and fingers as ('own', left, forward, up)
  human.drawn(who, {picture: pose}) -> {picture: pose}    finished poses, as they go to the stage (palm and fingers in numbers of the room): for the drawings in between
  human.finish([who, ...], together(...))                 the same for the movements of a whole shot, written into them
  human.one(who, pose) -> pose                            the same for a single picture
  human.shot({who: {...}}, finished=False)                all people of a shot in one process
  human.scene(scene) -> scene                             everybody of a scene whose people do not move by living.py (one pose, or key poses for the stage)
  human.LEFT                                              what no help could cure: [(who, picture, side, motion, degrees too far)]

How: the place of a hand stays. With the wrist in its place an arm has only two freedoms: its elbow swings on a circle, and the hand turns. All swings are tried, in each of them the hand is turned just as far as forearm and wrist allow,
and the one that changes least of what one sees wins (centimetres at the elbow, at the finger tips, at the edge of the palm; an elbow that would go into the body costs more). If no swing is enough the trunk helps (a few degrees of twist, bend, lean; the head
keeps its direction), then, for a hand that holds on to nothing, its place moves by a few centimetres. Head and spine stay in their ranges by themselves.
And no pose that nobody takes (an elbow may point the wrong way for what the hand does, although every joint allows it). would.py knows where recorded people have the elbow when the hand is there. An arm that lies outside swings to the nearest place where 80 of 100 have it (natural); its hand stays where it was asked for.
Everything is remembered in where.WORK under person and pose. The model runs in a process of its own (about 110 MB, 1 s and 60 ms for a pose): the stage has a body.py and a turn.py, too."""
import hashlib, json, os, subprocess, sys
import where
HERE = os.path.dirname(os.path.abspath(__file__))
VERSION, FLOW, ONWARD = 20, 20, 5                                                   # a new number makes all poses anew: VERSION every one, FLOW the rows of finished drawings
ROUTED = 1                                                                          # the way of an arm (route), for these alone: version 18 led their hand 100 to 650 pixels off the way it was asked for (joints evenly from pose to pose), and that movement was approved. Everybody else keeps version 18, results and keys
ROUTE = {}                                                                          # {(name of a scene, name of a shot): {who: 'left' or 'right'}}: this hand keeps the way it was asked for (route), for a shot in which its joints led it far off that way
TIMING = ('way', 'wind', 'past', 'lead', 'push', 'carry', 'rest', 'every', 'stop', 'overlap', 'first', 'late', 'hold')
LEFT = []


# ---- for whoever asks ----------------------------------------------------------------------------------------------------------
def complete(p, who=None):
    """A pose as somebody wrote it -> the numbers with which living.py draws it: trunk and head in full, directions as numbers of the room."""
    import living as V
    r = V.read(p, who); f = r['face']; q = {k: v for k, v in p.items() if k not in TIMING}; p.get('pose') == 'contrapposto' and q.update(answer=0); n4 = lambda v: round(float(v), 4)
    q.update(face=n4(f), at=tuple(n4(v) for v in r['at']), spine=dict(bend=n4(r['bend']), lean=n4(r['lean']), twist=n4(r['twist'])), head=dict({k: v for k, v in p.get('head', {}).items() if k in ('look', 'eyes', 'mouth')}, turn=n4(r['turn']), nod=n4(r['nod']), tilt=n4(r['tilt'])),
             hips=dict(shift=(n4(r['shift'][0]), n4(r['shift'][1])), drop=n4(r['drop']), lean=n4(r['hlean']), tilt=n4(r['htilt']), turn=n4(r['hturn'])), shrug=dict(left=n4(r['shrug'][0]), right=n4(r['shrug'][1])))
    for s in ('left', 'right'):
        h = q.get(s + ' hand')
        if not isinstance(h, dict): continue
        h = dict(h)
        for w in ('palm', 'fingers', 'along'):
            if isinstance(h.get(w), (tuple, list)) and isinstance(h[w][0], str): h[w] = tuple(n4(x) for x in V.to_room(V.vec(h[w], s, f), f))
        q[s + ' hand'] = h
    return q


def shot(people, finished=False, flow=True, stage=None, route={}):
    """{who: {picture: pose}} -> the same, every pose one that a person can take. Key poses are cured one by one; finished drawings as a row, so that nothing jumps from one drawing to the next."""
    import living as V, numpy as np; from people import PEOPLE; KEEP = where.kept('human')
    ask, keys, out = [], {}, {}; clean = lambda p: {k: v for k, v in p.items() if k not in TIMING}; name = lambda *x: hashlib.sha1(json.dumps([VERSION, *x], sort_keys=True, default=float).encode()).hexdigest()[:16]
    for who, M in people.items():
        Q = [(float(t) if not flow else int(t), clean(M[t] if finished else complete(M[t], who))) for t in sorted(M, key=float)]
        for L in [Q] if finished and flow or stage else [[(0, q)] for _, q in Q]:
            k = name(*(['stage', ONWARD, stage[who]] if stage else ['row', FLOW] if finished and flow else []), who, PEOPLE.get(who), L); k = name('route', ROUTED, route[who], k) if who in route else k; keys.setdefault(who, []).append(k)
            if not os.path.exists(f'{KEEP}/{k}.json') and all(a['key'] != k for a in ask): ask.append(dict(key=k, who=who, row=L, stage=stage and stage[who], route=route.get(who)))
    if ask:
        j = f'{KEEP}/job-{os.getpid()}.json'; json.dump(dict(cast={w: PEOPLE[w] for w in people if w in PEOPLE}, ask=ask), open(j, 'w'), default=float)
        try: subprocess.run([sys.executable, '-B', os.path.abspath(__file__), j], check=True)
        finally: os.path.exists(j) and os.remove(j)
    for who, M in people.items():
        D = dict(zip(sorted(M, key=float), (d for k in keys[who] for d in json.load(open(f'{KEEP}/{k}.json'))))); out[who] = {}
        turned = {s for s in ('left', 'right') if any(s in d['hands'] and not d['hands'][s]['fine'] for d in D.values())}                       # a side of which no pose had to be changed stays as it is written; else all its poses say everything in numbers, because living.track needs the same words in all of them
        for t, p in M.items():
            d = D[t]; q = dict(p); face = float(p.get('face', 0)); own = lambda v: ('own', *(round(float(x), 4) for x in V.to_own(np.array(v, float), face)))
            for s, h in d['hands'].items():
                if s not in turned or (finished and h['fine']): continue
                new = dict(p.get(s + ' hand') or {}, elbow=('own', *h['elbow']), palm=tuple(h['palm']) if finished else own(h['palm']), fingers=tuple(h['fingers']) if finished else own(h['fingers'])); new.update(exact=None) if new.pop('along', None) is not None else None      # the axis of a held thing leaves the hand 36 ways to lie; palm and fingers say which one
                if h.get('to'): new['to'] = ('own', *h['to']); new.update(at='wrist') if h.get('at') else None
                q[s + ' hand'] = new
            for part, n in d['trunk'].items(): q[part] = dict(q[part] if isinstance(q.get(part), dict) else {}, **{k: tuple(v) if isinstance(v, list) else v for k, v in n.items()})
            LEFT.extend((who, t, *w) for w in d['left'] if (who, t, *w) not in LEFT); out[who][t] = q
    return out


def scene(sc, living=False):
    """A whole scene as body.poses gets it -> the same with every pose of it cured: who stands still, and the key poses of whoever moves by the stage's own movement (their joints turn from key to key there). living=True: also the finished drawings of the living movement (they have .times)."""
    ask, people = {}, []
    for i, p in enumerate(sc['people']):
        M, base, last = p.get('moves'), {k: v for k, v in p.items() if k not in ('moves', 'who')}, {}
        if getattr(M, 'times', None): continue
        touch = [(t, s) for t, m in [('all', p), *(M or {}).items()] for s in ('left', 'right') for h in [m.get(s + ' hand')] if isinstance(h, dict) and isinstance(h.get('to'), (tuple, list)) and len(h['to']) == 2 and isinstance(h['to'][0], str)]
        if touch: LEFT.append((p['who'], touch[0][0], touch[0][1], 'holds on to somebody else, not looked at', 0)); continue
        for t in sorted(M, key=float) if M else [1]: q = {**base, **(M[t] if M else {})}; q.update({k: last[k] for k in ('at', 'face') if k not in q and k in last}); ask.setdefault((i, p['who']), {})[t] = last = q
    N = {}
    for kind in (True, False):                                              # who is moved by the stage, who stands still
        K = [k for k in ask if bool(sc['people'][k[0]].get('moves')) == kind]; raw = {k: {a: v for a, v in sc['people'][k[0]].items() if a != 'who'} for k in K}; one_ = len({w for _, w in K}) == len(K)
        for part in [K] if one_ and K else [[k] for k in K]: R = shot({w: ask[i, w] for i, w in part}, True, False, {w: raw[i, w] for i, w in part} if kind else None); N.update({k: R[k[1]] for k in part})
    for i, p in enumerate(sc['people']):
        M = p.get('moves'); times = getattr(M, 'times', None)
        if not times and (i, p['who']) not in ask: people.append(p); continue
        if times:
            if living:
                F = shot({p['who']: {t: M[t] for t in times}}, True)[p['who']]; new = type(M)(M); new.times, new.full, new.accents = times, getattr(M, 'full', None), getattr(M, 'accents', ()); T = list(times); [new.update({a: F[a], z - 1: F[a]}) for a, z in zip(T, T[1:] + [max(M) + 1])]; p = dict(p, moves=new)
            people.append(p); continue
        new = {t: {k: v for k, v in N[i, p['who']][t].items() if v != q.get(k)} for t, q in ask[i, p['who']].items()}; people.append(dict(p, moves={t: dict(M[t], **new[t]) for t in M}) if M else dict(p, **new[1]))
    return dict(sc, people=people)


def finish(whos, R, of=None):
    """What living.together() gives for the people of a shot, cured in place: every drawing, and the full row from which fan, cup and sleeve read their numbers. of: (table, shot); a film's own program calls with the keys of the shot in K."""
    of = of or tuple((sys._getframe(1).f_locals.get('K') or [(None, None)])[0][:2]); N = shot({w: {t: o[t] for t in o.times} for w, o in zip(whos, R)}, True, route={w: s for w, s in ROUTE.get(of, {}).items() if w in whos})
    for w, o in zip(whos, R):
        T = list(o.times)
        for a, z in zip(T, T[1:] + [max(o) + 1]): o[a] = o[z - 1] = N[w][a]; o.full.update({i: N[w][a] for i in range(a, z)})
    return R


def row(who, M): return shot({who: M})[who]
def drawn(who, M): return shot({who: M}, True)[who]
def one(who, pose): return shot({who: {1: pose}}, True)[who][1]


# ---- the model, in a process of its own ------------------------------------------------------------------------------------------
if __name__ == '__main__':
    STAGE = where.stage()
    sys.path[:] = [STAGE] + [p for p in sys.path if os.path.abspath(p or '.') != HERE]; sys.dont_write_bytecode = True
    import copy
    import numpy as np, fast
    fast.lib()                                                           # the figure's compiled helper; without a compiler numpy does the same, slowly
    import stage, limits, body as B
    from pose import Person, measure_arm, closest, key
    from move import Move
    rot, unit, cross = B.rot, B.unit, B.cross; dot = lambda a, b: (a * b).sum(-1); SIDES = (('L', 'left'), ('R', 'right'))
    import importlib.util as iu
    k_ = iu.spec_from_file_location('would', os.path.join(os.path.dirname(HERE), 'rulers', 'would.py')); would = iu.module_from_spec(k_); k_.loader.exec_module(would)
    MARGIN = 1.2                                                         # degrees inside the range: numbers are rounded, and the drawings in between may go a little farther
    HELP = 90.                                                           # a change of more than 9 to 10 cm: look whether trunk or place do it with less
    TIPS, EDGE, STICK, TRUNK, PLACE = 17., 10., 24., dict(twist=.5, bend=.8, lean=.8), 1.6      # what a change is worth in centimetres that one sees: finger tips, edge of the palm and the far end of a thing in the fist (a closed fan) for a full radian, a degree of the trunk, a centimetre of the wrist

    def film(b, spec):
        """The body as it is drawn. That is not quite pose.Person: a movement lets the hips down until both feet reach the ground (up to 4 cm; the shoulder comes along as it was), and it lifts the heel of a hand that is bent back more than 66 degrees."""
        s = {k: v for k, v in spec.items() if k not in ('moves', 'overlap', 'stop', 'stays', 'frame', 'hold', 'late', 'first')}; return Move(b, dict(moves={1: s, 2: dict(s, phase=s.get('phase', 0) + .001) if s.get('pose') == 'walk' else dict(s)})).at(1)

    def girdles(p, x, d):
        """pose.Person.girdle for many directions of the upper arm at once: where the shoulder joint is."""
        C, q = p.G['spine01'], 1 if x == 'L' else -1; v = d @ C; el = np.degrees(np.arccos(np.clip(-v[:, 2], -1, 1))); s = p.s.get('shrug', 0); s = s.get('left' if x == 'L' else 'right', 0) if isinstance(s, dict) else s
        G = C @ rot([0, 0, 1.], -q * np.clip(-v[:, 1] * 18, -14, 18) * np.sin(np.radians(np.maximum(el, 25)))) @ rot([0, 1., 0], -q * (np.clip((el - 35) * .26, 0, 32) + s)); return p.P['clavicle.' + x] + G @ (p.b.pivot['upperarm02.' + x] - p.b.pivot['clavicle.' + x])

    def goal(p, x):
        """What this hand was asked for, read off the posed model: its place (that stays), the hand, the elbow."""
        h = p.s['hand.' + x]; Gh, W = p.G['wrist.' + x], p.P['wrist.' + x]; ref = p.fingers_of[x][2].get(h.get('at') or ('grip' if h.get('hold') else 'pinch' if h.get('shape') == 'pinch' else 'tip' if str(h.get('shape')).startswith('point') else 'palm'), np.zeros(3))
        skin_ = isinstance(h.get('to'), str) or len(h['to']) == 2 and isinstance(h['to'][0], str)
        if skin_: ref = np.zeros(3)
        stick = STICK if h.get('along') or h.get('shape') == 'fist' else 0.
        flat = h.get('shape') in ('flat', 'spread') and h.get('palm') is not None and not skin_ and Gh @ p.b.arm[x]['n'] @ [0, 0, 1] < -.8
        return dict(Gh=Gh, ref=ref, to=W + Gh @ ref, E=p.P['lowerarm01.' + x], skin=skin_, flat=flat, stick=stick)

    def ribs(p, b=None):
        """The frame of the chest in the measure of would.py. Its four points are one rigid piece of the model, so the way there from spine01 is the same in every pose."""
        k = p.b.__dict__; k['ribs_'] = k.get('ribs_') if k.get('ribs_') is not None else p.G['spine01'].T @ would.chest([p.P[j] for j in ('spine01', 'neck01', 'clavicle.L', 'clavicle.R')]); return p.G['spine01'] @ k['ribs_']
    def swing(C, q, d, f):
        """Many arms (directions of upper arm and forearm in the room) in the measure of would.py: turn of the elbow, how far it lies off the line, where the hand is."""
        e = would.own(d @ C, q) * would.UPPER; w = e + would.own(f @ C, q) * would.FORE; return (*would.turn(e, w), w)

    def natural(S):
        """The drawings of one person, before they are solved. An arm that anywhere among them lies farther out than would.LIMIT goes, in all of them, only where most people have it; so it does not jump in and out."""
        for x, _ in SIDES:
            row = []
            for st in S:
                if x not in st['G']: continue
                m, C = st['m'], ribs(st['m']); E = m.P['lowerarm01.' + x]; t, off, w = swing(C, st['b'].arm[x]['q'], unit(E - m.P['upperarm02.' + x])[None], unit(m.P['wrist.' + x] - E)[None])
                P = would.people(*(round(float(v)) for v in w[0])) if off[0] >= would.STRAIGHT else None; row.append((st, P, 0. if P is None else float(would.beyond(t, off, P['low'], P['high'])[0]), 0. if P is None else float(would.beyond(t, off, P['least'], P['most'])[0])))
            if max([r[2] for r in row] or [0]) <= would.LIMIT: continue
            for st, P, _, far in row:
                if P is not None: st['G'][x]['habit'] = P['least'], P['most']
                if far > EASY: st['sore'].add(x)
        return S
    EASY = .4                                                            # cm an elbow may lie outside the place where most people have it, once it is cured

    def awkward(d, C, q):
        """How unnatural an upper arm lies, whatever its angles say (pose.strain): behind the back an elbow does not cross the middle, and no arm goes far back."""
        fr, lat = -(d @ C[:, 1]), q * (d @ C[:, 0]); return 60 * np.maximum(0, -(.08 + .62 * np.clip(fr, 0, 1)) - lat) ** 2 + 4 * np.maximum(0, -.10 - lat) ** 2 + (np.maximum(0, -fr - .42) / .22) ** 2

    def off_(m, k): return m.get(k, MARGIN) if isinstance(m, dict) else m      # how far inside its range a joint has to stay: one number for all, or one for each
    OVAL = 1.15                                                          # a wrist goes round in an oval: full bend and full sideways at once is no hand that anybody holds, although each alone is allowed (1.41 is the corner)
    def cone(bend, side): return np.hypot(bend / np.where(bend > 0, 80., 72.), side / np.where(side > 0, 24., 38.))
    def ranges(raised, flat, m): t, f, b_, s = (off_(m, k) for k in ('turn', 'forearm', 'bend', 'side')); return dict(turn=(-102 + t, np.interp(raised, [0, 90, 180], [88, 66, 50]) - t), forearm=(-92 + f, 92 - f), bend=(-(92 if flat else 66) + (b_ if flat else max(.3, b_ - MARGIN)), 80 - b_), side=(-38 + s, 24 - s))

    ROLLS = np.arange(-75., 76., 15.)
    def thumb(a): return a['a']                                          # to the side of the thumb: along this line lies whatever is in the fist
    def arm(p, x, g, move=(0, 0, 0), m=MARGIN, phi=None, body=True, fine=True, angles=None, roll=None, every=False):
        """The best arm for a goal: all swings of the elbow, in each the hand turned as little as possible. angles: the hand is not the one that was asked for, it has these (turn of the forearm, bend, to the side).
        A fist with a fan in it may also roll round the fan: that is hardly seen, a fan that points elsewhere is. -> dict(cost, over, E, Gh, W)."""
        b, a = p.b, p.b.arm[x]; q, L1, L2 = a['q'], a['L1'], a['L2']; C = p.G['spine01']; phi = np.arange(-180., 180., 5.) if phi is None else np.asarray(phi, float); line = g['Gh'] @ thumb(a); roll = np.zeros(1) if angles is not None or not g['stick'] else ROLLS if roll is None else np.asarray(roll, float); phi, roll = (v.ravel() for v in np.meshgrid(phi, roll)); N = len(phi); to = g['to'] + np.asarray(move, float)
        S = girdles(p, x, unit(g['E'] - p.P['clavicle.' + x])[None]).repeat(N, 0); G0 = np.broadcast_to(g['Gh'], (N, 3, 3)) if not roll.any() else rot(line, roll) @ g['Gh']; Gh = G0.copy(); co, si = np.cos(np.radians(phi))[:, None], np.sin(np.radians(phi))[:, None]
        for again in range(9 if g['ref'].any() else 1):                   # a hand that holds something turns round the thing, not round its wrist
            T = to - Gh @ g['ref']; v0 = T - S
            for turn in range(5):                                         # the shoulder follows the arm, the arm hangs on the shoulder
                v = T - S; D = np.linalg.norm(v, axis=1); w = v / D[:, None]; Dc = np.clip(D, abs(L1 - L2) + .03, (L1 + L2) * .9995); c = (L1 ** 2 + Dc ** 2 - L2 ** 2) / (2 * L1 * Dc); r = np.sqrt(np.maximum(0, 1 - c * c)); e = g['E'] - S; n = unit(e - dot(e, w)[:, None] * w); nn = co * n + si * cross(w, n)
                E = S + L1 * (c[:, None] * w + r[:, None] * nn); d = unit(E - S)
                if turn < 4: S = girdles(p, x, d)
                v0 = v
            if p.down.any():
                S1 = S + p.down; v = T - S1; D = np.linalg.norm(v, axis=1); w = v / D[:, None]; Dc = np.clip(D, abs(L1 - L2) + .03, (L1 + L2) * .9995); c = (L1 ** 2 + Dc ** 2 - L2 ** 2) / (2 * L1 * Dc); r = np.sqrt(np.maximum(0, 1 - c * c)); e = E - S1; E1 = S1 + L1 * (c[:, None] * w + r[:, None] * unit(e - dot(e, w)[:, None] * w)); d = unit(E1 - S1); f = unit(S1 + w * Dc[:, None] - E1)
            else: f, E1 = unit(S + w * Dc[:, None] - E), E
            M, U, F = measure_arm(b, x, C, d, f, G0); R = ranges(0., g['flat'], m); want = [np.clip(M[k] if angles is None else np.full(N, angles[i]), *R[k]) for i, k in enumerate(('forearm', 'bend', 'side'))]
            if angles is None: e_ = cone(want[1], want[2]); e_ = np.minimum(1, max(OVAL, g.get('cone', 1.)) / np.maximum(e_, 1e-6)); want[1], want[2] = want[1] * e_, want[2] * e_
            ok = np.all([np.abs(want[i] - M[k]) < 1e-6 for i, k in enumerate(('forearm', 'bend', 'side'))], 0); Gh = G0.copy()
            if not ok.all(): o = ~ok; Gh[o] = held(b, x, F[o], [v_[o] for v_ in want])
            if again and np.linalg.norm(to - Gh @ g['ref'] - T, axis=1).max() < .0008: break
        up = np.degrees(np.arccos(np.clip(-d @ C[:, 2], -1, 1))); R = ranges(up, g['flat'], m); behind = np.degrees(np.arcsin(np.clip(d @ C[:, 1], -1, 1))); bent = B.angle(d, f)
        over = np.maximum(0, M['turn'] - R['turn'][1]) + np.maximum(0, R['turn'][0] - M['turn']) + np.maximum(0, behind - 57 + off_(m, 'behind')) + np.maximum(0, bent - 150 + off_(m, 'elbow')) + 100 * np.maximum(0, D - (L1 + L2) - .004) / .01
        if g.get('habit'): t_, off, _ = swing(ribs(p), q, d, f); over = over + 4 * np.maximum(0, would.beyond(t_, off, *g['habit']) - .9 * EASY)
        tips, edge = np.radians(B.angle(Gh @ a['g'], g['Gh'] @ a['g'])), np.radians(B.angle(Gh @ a['n'], g['Gh'] @ a['n'])); far = np.linalg.norm(E1 - g.get('film', g['E']), axis=1) * (50 if g.get('habit') else 100); end = np.radians(B.angle(Gh @ thumb(a), line)) if g['stick'] else 0 * far
        if every:                                                         # for route(): every swing that is in range, with what it changes of what one sees
            k = np.flatnonzero(over < .05); V, Vn = p.obstacles(); at_ = lambda *v: inside(V, Vn, *v, p.k); h0 = g.setdefault('hit', float(at_(p.P['upperarm02.' + x][None], g['E'][None], unit(p.P['wrist.' + x] - g['E'])[None], L2, p.P['wrist.' + x][None], (g['Gh'] @ a['g'])[None])[0])); odd = 40 * np.maximum(0, awkward(d, C, q) - g.setdefault('awkward', float(awkward(unit(g['E'] - p.P['upperarm02.' + x])[None], C, q)[0])))
            return {**{n: v[k] for n, v in dict(F=E1, E=E, hint=S + .5 * v0 + .30 * nn, Gh=Gh, W=T, over=over, far=far, tips=tips, edge=edge, end=end, odd=odd, phi=phi, roll=roll).items()}, 'hit': 5 * np.maximum(0, at_(S[k], E[k], f[k], L2, T[k], (Gh @ a['g'])[k]) - h0) ** 2 if len(k) else np.zeros(0)}
        tips, edge, end = (tips, edge, end) if angles is None else (0 * tips, 0 * edge, 0 * end)
        cost = far ** 2 + (TIPS * tips) ** 2 + (EDGE * edge) ** 2 + (g['stick'] * end) ** 2 + 60 * over + 40 * over ** 2 + (g.get('place', PLACE) * 100 * np.linalg.norm(move)) ** 2 + 40 * np.maximum(0, awkward(d, C, q) - g.setdefault('awkward', float(awkward(unit(g['E'] - p.P['upperarm02.' + x])[None], C, q)[0])))
        if body:                                                          # an elbow, a forearm, a hand in the trunk: only what is worse than in the pose as it was asked for
            V, Vn = p.obstacles(); k = np.argsort(cost)[:24]; hits = lambda S, E, f, W, Gh: inside(V, Vn, S, E, f, L2, W, Gh @ a['g'], p.k); h0 = g.setdefault('hit', float(inside(V, Vn, p.P['upperarm02.' + x][None], g['E'][None], unit(p.P['wrist.' + x] - g['E'])[None], L2, p.P['wrist.' + x][None], (g['Gh'] @ a['g'])[None], p.k)[0]))
            add = np.full(N, 1e6); add[k] = 5 * np.maximum(0, hits(S[k], E[k], f[k], T[k], Gh[k]) - h0) ** 2; cost = cost + add
        i = int(cost.argmin()); best = dict(cost=float(cost[i]), over=float(over[i]), E=E[i], hint=S[i] + .5 * v0[i] + .30 * nn[i], Gh=Gh[i], W=T[i], far=float(far[i]), tips=float(np.degrees(tips[i])), edge=float(np.degrees(edge[i])), phi=float(phi[i]), roll=float(roll[i]), end=float(np.degrees(end[i])))
        return best if not fine else min((best, arm(p, x, g, move, m, best['phi'] + np.arange(-4., 4.5, 1.), body, False, angles, best['roll'] + np.array([-9., -6., -3., 0., 3., 6., 9.]))), key=lambda t: t['cost'])

    def held(b, x, F, want):
        """The hand with these three angles (turn of the forearm, bend, to the side) at many forearms F: the exact way back from pose.measure_arm. v is where the fingers point, seen from the forearm; of all turns that bring the fingers there one has no part round the forearm."""
        a = b.arm[x]; q, f, g = a['q'], a['f'], a['g']; tw = (want[0] - a['pron']) * q; bend, side = np.radians(want[1]), np.radians(want[2]); n = unit(a['n'] - (a['n'] @ f) * f); r = unit(cross(n, f)) * q
        v = np.cos(side)[:, None] * (np.cos(bend)[:, None] * f + np.sin(bend)[:, None] * n) + np.sin(side)[:, None] * r; k = cross(np.broadcast_to(g, v.shape), v); w = 1 + v @ g; u = unit(np.concatenate([w[:, None], k], 1)); w0, u0 = u[:, 0], u[:, 1:]
        h = np.arctan2(-(u0 @ f), w0 * (v @ f) + cross(v, u0) @ f); c, s = np.cos(h)[:, None], np.sin(h)[:, None]; W = c[:, 0] * w0 - s[:, 0] * dot(v, u0); K = c * u0 + w0[:, None] * s * v + s * cross(v, u0)
        return F @ rot(f, tw) @ B.matrix(np.concatenate([W[:, None], K], 1))

    def inside(V, Vn, S, E, f, L2, W, g, k):
        """How many centimetres an arm lies in the trunk, the head or the legs (the deepest of nine places)."""
        P_ = np.concatenate([S + (E - S) * t for t in (.6, .8, 1)] + [E + f * L2 * t for t in (.25, .5, .75)] + [W + g * t * k for t in (.0, .08, .14)]).reshape(9, -1, 3); rad = np.array([.040, .040, .034, .040, .036, .030, .020, .012, .008])[:, None] * k
        j = closest(V, P_); y = P_ - V[j]; gap = (y * Vn[j]).sum(-1); near = np.sqrt((y * y).sum(-1)); return np.where(near < .16, np.maximum(0, rad - gap), 0).max(0) * 100

    ROUGH = np.arange(-180., 180., 12.)
    def arms(p, G, moves): return {x: arm(p, x, G[x], moves.get(x, (0, 0, 0))) for x in G}
    def roughly(p, x, g, move): return arm(p, x, g, move, phi=ROUGH, body=False, fine=False, roll=ROLLS[::2])

    def lean(p, s0, t, solid=True):
        """The trunk with a few degrees more; the head keeps its direction."""
        p.s['spine'] = dict(s0['spine'], **{k: s0['spine'].get(k, 0) + v for k, v in t.items()}); p.s['head'] = dict(s0['head'], turn=s0['head'].get('turn', 0) - t.get('twist', 0), nod=s0['head'].get('nod', 0) - .9 * t.get('bend', 0), tilt=s0['head'].get('tilt', 0) - .9 * t.get('lean', 0)); p.trunk(p.root)
        if solid: p.solid = None

    LEGS = ('hip', 'hip out', 'hip turn', 'knee', 'foot')
    def stands(b, spec, m):
        """Legs that bend farther than legs can: the heel leaves the floor, or the hips come up and in just as far as they must. -> what has to be written into the pose."""
        sore = lambda m, slack=.3: [o for o in limits.broken(m, slack) if o[0] and o[1] in LEGS]; L = sore(m)
        if L and all(o[1] == 'foot' and o[2] > 0 and o[4] < 9 for o in L):
            out = {}
            for _ in range(3):
                for o in sore(m, -.2): s = 'foot.' + ('L' if o[0] == 'left' else 'R'); out[o[0] + ' foot'] = dict(heel=round(float(m.s[s].get('heel', 0)) + (float(o[4]) + .6) * 1.25, 2)) if o[2] > 0 else {}
                m = film(b, dict(spec, **{k: dict(spec.get(k) or {}, **v) for k, v in out.items()}))
                if not sore(m): return out
        h = dict(m.s['hips']); sx, sy = h.get('shift', (0, 0)); d0 = h.get('drop', 0); T = sorted(((abs(d0) * (1 - d) * 100 + np.hypot(sx, sy) * (1 - k) * 100, d, k) for d in np.arange(1, -.01, -.05) for k in (1, .85, .7, .5, .25, 0)))[1:]; best = (sum(float(o[4]) for o in L), None)
        for _, d, k in T:
            n = dict(shift=(round(float(sx * k), 4), round(float(sy * k), 4)), drop=round(float(d0 * d), 4)); left = sum(float(o[4]) for o in sore(film(b, dict(spec, hips=dict(spec.get('hips') or {}, **n)))))
            if left < best[0] - .5: best = (left, n)
            if left == 0: break
        return dict(hips=best[1]) if best[1] else {}

    ARM = ('turn', 'behind', 'elbow', 'forearm', 'bend', 'side'); bad = lambda m, slack=.3: [o for o in limits.broken(m, slack) if o[0]]

    def look(b, pose):
        """A pose on the model, head, spine and legs already in their ranges: what every hand was asked for, and which arms break."""
        spec = dict(pose); fixed, hold = {}, {}; st = dict(b=b, pose=pose, t={}, moves={}, hold=hold)
        for x, side in SIDES:
            h = spec.get(side + ' hand')
            if isinstance(h, dict): hold[x] = bool(h.get('pinned') or h.get('hold')); spec[side + ' hand'] = {k: v for k, v in h.items() if k != 'pinned'}
        def both(spec): p, m = Person(b, spec), film(b, spec); p.down = m.root - p.root; p.down = p.down * (np.abs(p.down).max() > .0005); return p, m
        def with_(spec, n): return dict(spec, **{part: dict(spec.get(part) or {}, **v) for part, v in n.items()})
        p, m = both(spec); st['before'] = [[o[0], o[1], round(float(o[4]), 1)] for o in bad(m)]; trunk = {}
        for k, v, hi, lo in [(k, v, hi, lo) for side, k, v, hi, lo in limits.measured(m) if not side]:      # head and spine say their degrees themselves
            if v > hi - .2 or -v > lo - .2: part, n = k.split(); trunk.setdefault(part, {})[n] = round(float(np.clip(v, -lo + MARGIN, hi - MARGIN)), 2)
        if trunk: spec = with_(spec, trunk); p, m = both(spec)
        if any(o[1] in LEGS for o in bad(m, .6)):
            n = stands(b, spec, m)
            if n: trunk = dict(trunk, **n); spec = with_(spec, n); p, m = both(spec)
        G = {x: dict(goal(p, x), film=m.P['lowerarm01.' + x], cone=1. if any(o[0] == side and o[1] in ARM[3:] for o in bad(m)) else max(1., float(cone(*(np.float64(m.angles['arm.' + x][k]) for k in ('bend', 'side')))))) for x, side in SIDES if 'to' in p.s['hand.' + x]}; sore = {'L' if o[0] == 'left' else 'R' for o in bad(m, -MARGIN + .1) if o[1] in ARM}
        def as_is(x, g): S, W, E = p.P['upperarm02.' + x], p.P['wrist.' + x], g['E']; w = unit(W - S); n = E - S - ((E - S) @ w) * w; return dict(cost=0., over=0., E=E, hint=(S + W) / 2 + .30 * unit(n) if np.linalg.norm(n) > 1e-3 else E, Gh=g['Gh'], W=W, far=0., tips=0., edge=0.)
        st.update(spec=spec, p=p, m=m, trunk=trunk, G=G, sore=sore & set(G), A={x: as_is(x, g) for x, g in G.items()}, s0=dict(spine=dict(p.s['spine']), head=dict(p.s['head']))); return st

    def solve(st, dear=1.):
        """The nearest arms; where no swing of the elbow is enough, or only a very large one, the trunk helps, or the hand goes a little out of its place. dear: how much the trunk costs."""
        p, G, hold, s0 = st['p'], st['G'], st['hold'], st['s0']
        if not st['sore']: return st
        t, moves = {}, {}; A = arms(p, G, moves); worth = lambda A, t: sum(a['cost'] for a in A.values()) + sum((TRUNK[k] * dear * v) ** 2 for k, v in t.items())
        if any(a['over'] > .05 or a['cost'] > HELP for a in A.values()):
            now = {x: roughly(p, x, G[x], (0, 0, 0)) for x in G}; best = worth(now, t); at = lambda x: moves.get(x, (0, 0, 0))
            for step in (6., 3., 1.5):
                for _ in range(5):
                    won = None
                    for k in TRUNK:
                        for s in (step, -step):
                            t2 = dict(t, **{k: t.get(k, 0) + s})
                            if abs(t2[k]) > 18: continue
                            lean(p, s0, t2, False); A2 = {x: roughly(p, x, G[x], at(x)) for x in G}; c = worth(A2, t2)
                            if c < best - .5: best, won = c, (t2, moves, A2)
                    lean(p, s0, t, False)
                    for x in G:
                        if hold.get(x) or not (now[x]['over'] > .05 or now[x]['cost'] > HELP * .3): continue
                        for v in WAYS:
                            v = np.asarray(at(x)) + .01 * step * np.array(v)
                            if np.linalg.norm(v) > .12: continue
                            A2 = dict(now, **{x: roughly(p, x, G[x], v)}); c = worth(A2, t)
                            if c < best - .5: best, won = c, (t, dict(moves, **{x: tuple(v)}), A2)
                    if not won: break
                    t, moves, now = won
            lean(p, s0, t); A = arms(p, G, moves)
        st.update(t={k: v for k, v in t.items() if abs(v) > .01}, moves={x: v for x, v in moves.items() if np.linalg.norm(v) > 1e-6}, A=A); return st

    def written(st):
        """-> (what has to be written differently: hands, trunk; what is left over), the pose with it."""
        b, p, G, A, t, moves, spec = (st[k] for k in ('b', 'p', 'G', 'A', 't', 'moves', 'spec')); n4 = lambda v: [round(float(c), 4) for c in v]; own = lambda P: (lambda v: n4((v[0], -v[1], v[2])))(p.R.T @ (np.asarray(P) - p.at - [0, 0, p.floor])); hands, new, trunk = {}, dict(spec), dict(st['trunk'])
        if t: n = dict(spine={k: round(float(p.s['spine'].get(k, 0)), 3) for k in ('bend', 'lean', 'twist')}, head={k: round(float(p.s['head'].get(k, 0)), 3) for k in ('turn', 'nod', 'tilt')}); trunk.update(n); new.update({k: dict(spec.get(k) or {}, **v) for k, v in n.items()})
        for x, side in SIDES:
            if x not in A: continue
            a, g, m = A[x], G[x], b.arm[x]; h = hands[side] = dict(elbow=own(a['hint']), palm=n4(a['Gh'] @ m['n']), fingers=n4(a['Gh'] @ m['g']), fine=not t and x not in moves and a['cost'] < 1 and not any(o[0] == side and o[1] in ARM for o in st['before'])); word = dict(at='wrist') if g['skin'] else {}
            if g['skin'] or x in moves: h.update(to=own(g['to'] + np.asarray(moves.get(x, (0, 0, 0)))), **word)
            if h['fine']: continue
            q = dict(spec[side + ' hand'] if isinstance(spec.get(side + ' hand'), dict) else {}, elbow=('own', *h['elbow']), palm=tuple(h['palm']), fingers=tuple(h['fingers'])); q.update(exact=None) if q.pop('along', None) is not None else None
            if 'to' in h: q.update(to=('own', *h['to']), **word)
            new[side + ' hand'] = q
        name = dict(SIDES); r = film(b, new); st['r'] = r; left = [[o[0], o[1], round(float(o[4]), 1)] for o in limits.broken(r, .3)]
        return dict(hands=hands, trunk=trunk, left=left, said=dict(before=st['before'], trunk={k: round(float(v), 1) for k, v in t.items()}, moved={name[x]: round(100 * float(np.linalg.norm(v)), 1) for x, v in moves.items()}, elbow={name[x]: round(a['far'], 1) for x, a in A.items()}, hand={name[x]: [round(a['tips'], 1), round(a['edge'], 1)] for x, a in A.items()})), new

    def again(st, d, new):
        """The model has the last word: what it still finds goes through once more."""
        for _ in range(2):
            if not d['left']: break
            s2 = look(st['b'], new); [s2['G'][x].update(habit=g['habit']) for x, g in st['G'].items() if g.get('habit') and x in s2['G']]; d2, new2 = written(solve(s2))
            if sum(w[2] for w in d2['left']) >= sum(w[2] for w in d['left']) - .05: break
            d2['said']['before'] = d['said']['before']; d2['trunk'] = {**d['trunk'], **d2['trunk']}
            for side, h in d['hands'].items():
                q = d2['hands'].setdefault(side, h); q['fine'] = q['fine'] and h['fine']; [q.setdefault(k, h[k]) for k in ('to', 'at') if k in h]
            d, new = d2, new2
        return d

    def cured(b, pose): st = solve(*natural([look(b, pose)])); d, new = written(st); return again(st, d, new), new

    def halfway(st, x, a, z, u, whole):
        """The arm of a drawing between two good ones (a, z: drawn bodies; u: how far the hand has come). Joints turn, so the hand travels in an arc and nothing goes out of its range on the way. whole=False: only the hand, the elbow stays near the place it was asked for."""
        p, g, m = st['p'], st['G'][x], st['b'].arm[x]; e = '.' + x; lean(p, st['s0'], {}); hand = np.array([[k.angles['arm' + e][w] for w in ('forearm', 'bend', 'side')] for k in (a, z)], float); hand = hand[0] + (hand[1] - hand[0]) * u
        if not whole:
            A = arm(p, x, g, angles=hand); return (A, {}) if A['over'] < .05 else None
        da, dz = (unit(k.G['spine01'].T @ (k.P['lowerarm01' + e] - k.P['upperarm02' + e])) for k in (a, z)); o = float(np.degrees(np.arccos(np.clip(da @ dz, -1, 1)))); axis = cross(da, dz)
        if o > 150: axis = axis + .5 * cross(da, unit(np.array([0, -1., .2])))                                                        # there and back the same way: round the front
        C = p.G['spine01']; d = C @ (rot(unit(axis), o * u) @ da if o > .5 else dz); turn, bent = (float(k[0] + (k[1] - k[0]) * u) for k in ([q.angles['arm' + e][w] for q in (a, z)] for w in ('turn', 'elbow')))
        some = unit(cross(d, [.31, .2, .93])); f0 = rot(some, max(bent, 3.)) @ d; M, U, _ = measure_arm(st['b'], x, C, d[None], f0[None], np.eye(3)[None]); q = m['q']                    # an arm in this direction with some elbow; then turned round itself until the model reads the wanted turn
        f = U[0] @ rot(m['d'], -q * (turn - float(M['turn'][0]))) @ U[0].T @ f0; F = measure_arm(st['b'], x, C, d[None], f[None], np.eye(3)[None])[2][0]; E = girdles(p, x, d[None])[0] + p.down + m['L1'] * d; W = E + m['L2'] * f; Gh = held(st['b'], x, F[None], [np.array([v]) for v in hand])[0]
        A = arm(p, x, dict(g, E=E, film=E, Gh=Gh, to=W + Gh @ g['ref']), angles=hand); return (A, {x: tuple(W + Gh @ g['ref'] - g['to'])}) if A['over'] < .05 else None

    def flowing(b, L, routed=None):
        """The finished drawings of one person, [(picture, pose), ...]. Between two good drawings an arm that breaks badly does not take the nearest pose it can, one drawing here, the next one there: its joints go evenly from the good drawing before to the good one after.
        And while a hand travels its place is cheap, the trunk is dear: a trunk that helps in one drawing alone would twitch."""
        T = [t for t, _ in L]; S = natural([look(b, q) for _, q in L]); near = lambda i, j: 0 <= j < len(T); wrist = lambda i, x: S[i]['m'].P['wrist.' + x]; far = lambda i, j, x: float(np.linalg.norm(wrist(i, x) - wrist(j, x)))
        for i, st in enumerate(S):
            st['how'] = {}; st['off'] = {x: {o[1]: float(o[4]) for o in bad(st['m']) if o[0] == side and o[1] in ARM} for x, side in SIDES}
            for x, g in st['G'].items(): g['place'] = float(np.interp(max([0.] + [far(i, j, x) for j in (i - 1, i + 1) if near(i, j)]), [.02, .10], [PLACE, .6]))
            solve(st, 1. if len(T) < 2 else 3.)
        plan = []; seen = lambda st, x: st['m'].G['spine01'].T @ st['m'].G['wrist.' + x]
        heavy = lambda k, x: x in S[k]['G'] and max(S[k]['off'][x].values(), default=0) > 5                       # a few degrees are put right on the spot
        def body(k, x):
            if S[k]['off'][x] and 'r' not in S[k]: written(S[k])
            return S[k].get('r', S[k]['m'])
        def turns(k, x): return float(np.degrees(np.arccos(np.clip((np.trace(seen(S[k], x).T @ seen(S[k + 1], x)) - 1) / 2, -1, 1))))
        def place_(k, x): m = S[k]['m']; return m.G['spine01'].T @ (m.P['wrist.' + x] - m.P['spine01'])
        still = {}
        for x, _ in SIDES:
            calm = [all(x in S[j]['G'] for j in (k, k + 1)) and (T[k + 1] - T[k] > 4 or np.linalg.norm(place_(k, x) - place_(k + 1, x)) < .025 and turns(k, x) < 12) for k in range(len(S) - 1)]; rests = [i in (0, len(S) - 1) or calm[i - 1] or calm[i] for i in range(len(S))]      # this arm has come to a pose, or has not left it: such a drawing keeps its place
            still[x] = rests
            if dict(SIDES)[x] == routed: continue
            for k in range(len(S) - 1):                                   # a hand that turns over from one drawing to the next (no wrist does 100 degrees in two pictures) has changed its way in the middle: all drawings on that way swing
                if not all(x in S[j]['G'] for j in (k, k + 1)) or turns(k, x) < 100: continue
                a, z = max(i for i in range(k + 1) if rests[i]), min(i for i in range(k + 1, len(S)) if rests[i])
                if all(x in S[j]['G'] for j in range(a, z + 1)):
                    for j in range(a + 1, z): S[j]['off'][x]['turn'] = max(30, S[j]['off'][x].get('turn', 0))
            i = 0
            while i < len(S):
                if not heavy(i, x) or rests[i]: i += 1; continue
                j = i
                while j + 1 < len(S) and heavy(j + 1, x) and not rests[j + 1]: j += 1
                R = range(i, j + 1); i = j + 1
                if not (near(R[0], R[0] - 1) and near(j, j + 1) and x in S[R[0] - 1]['G'] and x in S[j + 1]['G']): continue
                way = [far(k, k + 1, x) for k in range(R[0] - 1, j + 1)]; A = [S[k]['A'][x] for k in R]; worst = lambda W: max(S[k]['off'][x].get(w, 0) for k in R for w in W)
                whole = worst(ARM[:3]) > 25 or any(q['far'] > 8 for q in A) or any(np.linalg.norm(S[k]['moves'].get(x, 0)) > .06 for k in R)
                if sum(way) > .15 and (whole or worst(ARM) > 25 or any(q['tips'] > 25 or q['edge'] > 35 for q in A)): u = np.cumsum([.02 + v for v in way]); plan += [(k, x, R[0] - 1, j + 1, float(u[k - R[0]] / u[-1]), whole) for k in R]
        for k, x, a, z, u, whole in plan:
            st = S[k]; new = None
            for w in ([True, False] if whole else [False]): new = new or halfway(st, x, body(a, x), body(z, x), u, w)
            if new is None: lean(st['p'], st['s0'], st['t']); continue
            y = 'R' if x == 'L' else 'L'; had, st['t'] = st['t'], {}; st['A'][x], st['how'][x] = new[0], 'whole' if whole else 'hand'; st['moves'] = {**{a: v for a, v in st['moves'].items() if a != x}, **new[1]}
            if had and y in st['A'] and y not in st['how']: st['A'][y] = arm(st['p'], y, st['G'][y], st['moves'].get(y, (0, 0, 0)))
        for x in [x for x, side in SIDES if side == routed]:
            stand = [i for i in range(len(S)) if still[x][i]]
            for a, z in zip(stand, stand[1:]):
                if z - a > 1 and all(x in S[j]['G'] for j in range(a, z + 1)) and any(S[j]['off'][x] or S[j]['t'] or x in S[j]['moves'] or S[j]['A'][x]['cost'] > 1 for j in range(a, z + 1)): route(S, x, a, z, far, body)
        return [again(st, *written(st)) for st in S]

    ROUND = [np.array(v, float) / np.linalg.norm(v) for v in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (1, 1, 1), (1, 1, -1), (1, -1, 1), (1, -1, -1), (-1, 1, 1), (-1, 1, -1), (-1, -1, 1), (-1, -1, -1))]
    def route(S, x, a, z, far, body):
        """The way of the arm x between two drawings in which it stands (a, z): the hand keeps the place it was asked for in every drawing. Each drawing has all arms that reach it and are in range (the hand as it was asked for, as far as the wrist goes, or with joints that go evenly from a to z; if there is none the place moves as little as it can),
        and one of them is taken in each, so that together they change least of what one sees and no elbow and no hand goes farther in a step than it was asked to."""
        e = '.' + x; way = np.cumsum([0.] + [.02 + far(k, k + 1, x) for k in range(a, z)]); ends = {k: body(k, x) for k in (a, z)}; H = np.array([[ends[k].angles['arm' + e][w] for w in ('forearm', 'bend', 'side')] for k in (a, z)], float); y = 'R' if x == 'L' else 'L'
        for st in S[a + 1:z]:
            if st['t'] and x in st['sore'] and y not in st['how']: st['t'] = {}; lean(st['p'], st['s0'], {}); y in st['A'] and st['A'].update({y: arm(st['p'], y, st['G'][y], st['moves'].get(y, (0, 0, 0)))})      # a trunk that helps in one drawing alone would twitch
        def those(k, only=None):
            st, g, p = S[k], S[k]['G'][x], S[k]['p']; L = []; o = st['off'][x]; oa, oh = (max([o.get(w, 0) for w in W]) for W in (ARM[:3], ARM[3:])); hand = H[0] + (H[1] - H[0]) * way[k - a] / way[-1]
            def price(c, move, even): m = len(c['far']); c.update(cost=c['far'] ** 2 / (1 + oa / 15) + ((TIPS * c['tips']) ** 2 + (EDGE * c['edge']) ** 2 + (g['stick'] * c['end']) ** 2) / (1 + oh / 15) + (PLACE * 100 * np.linalg.norm(move)) ** 2 + c['odd'] + c['hit'], move=np.tile(move, (m, 1)), even=np.full(m, even)); return c
            if only is not None: phi, roll, move, even = only; return price(arm(p, x, g, tuple(move), phi=phi, roll=roll, angles=hand if even else None, every=True), move, even)
            if x not in st['sore'] and not st['t']: A = st['A'][x]; L.append({**{q: np.asarray(A[q])[None] for q in ('E', 'hint', 'Gh', 'W')}, 'F': g['film'][None], **{q: np.zeros(1) for q in ('over', 'far', 'tips', 'edge', 'end', 'odd', 'hit', 'cost', 'roll')}, 'phi': np.full(1, np.nan), 'move': np.zeros((1, 3)), 'even': np.zeros(1, bool)})
            more = 2
            for r in (0., .03, .06, .1, .15, .2, .25):                    # the hand in its place, and near it: two rings farther than the first one that has an arm
                if r and (st['hold'].get(x) and L or not more or x not in st['sore']): break
                R = []
                for v in ROUND if r else [np.zeros(3)]: R += [price(arm(p, x, g, tuple(r * v), angles=w, every=True), r * v, w is not None) for w in (None, hand)]
                c = {q: np.concatenate([c[q] for c in R]) for q in R[0]}; i = np.argsort(c['cost'])[:150]
                if len(i): L.append({q: v[i] for q, v in c.items()})
                if L and r: more -= 1
            return {q: np.concatenate([c[q] for c in L]) for q in L[0]} if L else dict(cost=np.zeros(0))
        def step(k, c, d):                                                # from drawing k to the next: farther than it was asked to is dear, and of two ways the quieter one is taken
            g, h = S[k]['G'][x], S[k + 1]['G'][x]; e0 = 100 * np.linalg.norm(h['film'] - g['film']); turn = lambda M: np.arccos(np.clip((M - 1) / 2, -1, 1)); h0 = turn(np.trace(g['Gh'].T @ h['Gh']))
            far_, w = 100 * np.linalg.norm(d['F'][None] - c['F'][:, None], axis=-1), turn(c['Gh'].reshape(-1, 9) @ d['Gh'].reshape(-1, 9).T); return np.maximum(0, far_ - e0 - 1) ** 2 + .5 * (TIPS * np.maximum(0, w - h0 - .1)) ** 2 + .08 * (far_ ** 2 + (TIPS * w) ** 2)
        end = lambda k: dict(F=ends[k].P['lowerarm01' + e][None], Gh=ends[k].G['wrist' + e][None], cost=np.zeros(1)); C = [end(a)] + [those(k) for k in range(a + 1, z)] + [end(z)]
        if any(not len(c['cost']) for c in C): return
        best, back = C[0]['cost'], []
        for k in range(1, len(C)): m = best[:, None] + step(a + k - 1, C[k - 1], C[k]); i = m.argmin(0); back.append(i); best = m[i, np.arange(m.shape[1])] + C[k]['cost']
        at = [0]
        for i in back[::-1]: at.append(int(i[at[-1]]))
        pick = [{q: v[i:i + 1] for q, v in c.items()} for c, i in zip(C, at[::-1])]
        in_all = lambda k, d: step(a + k - 1, pick[k - 1], d)[0] + step(a + k, d, pick[k + 1])[:, 0] + d['cost']
        for k in [k for _ in range(2) for k in range(1, len(C) - 1)]:     # a finer look at the swing of the elbow and at the place, between the neighbours that were taken
            if np.isnan(pick[k]['phi'][0]): continue
            for r in (0., .03, .015, .008) if pick[k]['move'].any() else (0.,):
                c = pick[k]; now = float(in_all(k, c)[0])
                for v in ROUND if r else [np.zeros(3)]:
                    d = those(a + k, (c['phi'][0] + (np.arange(-9., 10., 3.) if r else np.arange(-4., 4.5)), c['roll'][:1], c['move'][0] + r * v, bool(c['even'][0])))
                    if len(d['cost']): m = in_all(k, d); i = int(m.argmin()); pick[k], now = ({q: v_[i:i + 1] for q, v_ in d.items()}, float(m[i])) if m[i] < now - .01 else (pick[k], now)
        for st, c in zip(S[a + 1:z], pick[1:-1]):
            st['A'][x] = dict({q: c[q][0] for q in ('E', 'hint', 'Gh', 'W')}, cost=float(c['cost'][0]), over=float(c['over'][0]), far=float(c['far'][0]), tips=float(np.degrees(c['tips'][0])), edge=float(np.degrees(c['edge'][0]))); st['how'][x] = 'route'; v = c['move'][0]; st['moves'] = {**{q: w for q, w in st['moves'].items() if q != x}, **({x: tuple(float(n) for n in v)} if np.linalg.norm(v) > 1e-6 else {})}

    def onward(b, spec, L):
        """The key poses of somebody whom the stage moves by itself: from key to key it turns every hand the shortest way in the room, and that way may lead through a hand that nobody has. So the finished movement is looked at in every picture;
        where an arm breaks between two keys, the hands of both come nearer to each other, just as far as it takes. Two keys that ask for the same hand get the same hand."""
        T, Q = [t for t, _ in L], [q for _, q in L]; S = [solve(st) for st in natural([look(b, q) for q in Q])]; W = [written(st) for st in S]; D = [again(st, *w) for st, w in zip(S, W)]; walk = lambda i: Q[i].get('pose') == 'walk'
        def with_(q, d):
            n = {part: dict(q[part] if isinstance(q.get(part), dict) else {}, **v) for part, v in d['trunk'].items()}
            for side, h in d['hands'].items():
                if not h['fine']: k = n[side + ' hand'] = dict(q.get(side + ' hand') or {}, elbow=('own', *h['elbow']), palm=tuple(h['palm']), fingers=tuple(h['fingers']), **(dict(to=('own', *h['to'])) if h.get('to') else {}), **(dict(at='wrist') if h.get('at') else {})); k.update(exact=None) if k.pop('along', None) is not None else None
            return n
        def moves(D): return Move(b, dict({k: v for k, v in spec.items() if k != 'moves'}, moves={t: dict(spec['moves'][t], **with_(q, d)) for t, q, d in zip(T, Q, D)}))
        def sore(D, only=None):
            """{(side, between which keys): (degrees too far, picture)}, the worst of all pictures."""
            m, out = moves(D), {}
            for t in range(int(np.ceil(T[0])), int(T[-1]) + 1) if only is None else only:
                i = min(max(0, int(np.searchsorted(T, t)) - 1), len(T) - 2)
                for o in limits.broken(m.at(t), .5):
                    if o[0] and o[1] in ARM: k = ('L' if o[0] == 'left' else 'R', i); out[k] = max(out.get(k, (0, 0)), (float(o[4]), t, o[1], float(np.sign(o[2])), abs(float(o[3]))))
            return out
        angle = lambda m, side, joint: next(float(o[2]) for o in limits.measured(m) if o[:2] == (side, joint))      # 'behind' (an upper arm drawn back) is not among the angles of the arm: it is measured against the chest
        same = lambda x, i, j: json.dumps(Q[i].get(dict(SIDES)[x] + ' hand')) == json.dumps(Q[j].get(dict(SIDES)[x] + ' hand')); done = set()
        for _ in range(3 * len(T)):
            bad_ = {k: v for k, v in sore(D).items() if v[0] > 2 and k not in done and all(k[0] in S[j]['G'] for j in (k[1], k[1] + 1))}
            if not bad_: break
            (x, i), (worst, t, joint, way, limit) = max(bad_.items(), key=lambda v: v[1][0]); done.add((x, i)); side = dict(SIDES)[x]
            if walk(i) and walk(i + 1):                                    # the trunk turns with every step: the arm is cured where it is worst, and stays like that
                v = (t - T[i]) / (T[i + 1] - T[i]); q = dict(Q[i + 1], phase=Q[i].get('phase', 0) * (1 - v) + Q[i + 1].get('phase', 0) * v); d = again(*(lambda st: (st, *written(st)))(solve(look(b, q))))
                if side in d['hands'] and not d['hands'][side]['fine']: [D[j]['hands'].update({side: d['hands'][side]}) for j in range(len(T)) if walk(j) and same(x, i, j)]
                continue
            A, Z = ([j for j in run if S[j]['G'].get(x)] for run in ([j for j in range(i, -1, -1) if all(same(x, k, i) for k in range(j, i + 1))], [j for j in range(i + 1, len(T)) if all(same(x, k, i + 1) for k in range(i + 1, j + 1))]))
            if same(x, i, i + 1): A = Z = sorted(set(A + Z))
            R = {j: S[j].get('r', S[j]['m']) for j in (i, i + 1)}; H = {j: np.array([R[j].angles['arm.' + x][w] for w in ('forearm', 'bend', 'side')], float) for j in R}; tries = []
            def offer(how):                                                # how: for both keys what arm() is asked for
                cost = 0
                for k in (i, i + 1):                                          # what one sees of it; a pose that was far off anyway has less to lose
                    g, m = S[k]['G'][x], b.arm[x]; a = arm(S[k]['p'], x, g, **{'move': S[k]['moves'].get(x, (0, 0, 0)), **how[k]}, fine=False); off = max([o[2] for o in S[k]['before'] if o[0] == side and o[1] in ARM] or [0]); cost += a['cost']
                    if 'angles' in how[k]: cost += sum((c * np.radians(float(B.angle(a['Gh'] @ n, g['Gh'] @ n)))) ** 2 for c, n in ((TIPS, m['g']), (EDGE, m['n']), (g['stick'], thumb(m)))) / (1 + off / 20)
                tries.append((cost, len(tries), {j: how[k] for k, G_ in ((i, A), (i + 1, Z)) for j in G_}))
            for u in (0, .25, .5, .75, 1):
                for w in (1,) if A is Z else (.4, .6, .8, 1): offer({k: dict(angles=H[k] + (H[i] + (H[i + 1] - H[i]) * u - H[k]) * w) for k in R})
            for c in (1., 1.6, 2.4): offer({k: dict(m={joint: max(MARGIN, limit - way * angle(R[k], side, joint) + c * (worst + .5))}) for k in R})      # both keys keep this joint a little farther from its limit
            if min(R[k].angles['arm.' + x]['elbow'] for k in R) < 22 and not any(S[k]['hold'].get(x) for k in R):      # an arm that hangs almost straight has no elbow to speak of: any small move of the trunk throws it round. A little bend settles it
                for c in (.010, .018, .027, .038): offer({k: dict(move=tuple(c * unit(R[k].P['upperarm02.' + x] - R[k].P['wrist.' + x]))) for k in R})
            for cost, _, new in sorted(tries, key=lambda v: v[:2]):
                E = list(D)
                for j, h in new.items():
                    how = {'move': S[j]['moves'].get(x, (0, 0, 0)), **h}; st = dict(S[j], A=dict(S[j]['A'], **{x: arm(S[j]['p'], x, S[j]['G'][x], **how)}), moves=dict(S[j]['moves'], **({x: how['move']} if np.linalg.norm(how['move']) > 1e-6 else {}))); d = written(st)[0]
                    d['hands'] = dict(D[j]['hands'], **{side: dict(d['hands'][side], fine=False)}); E[j] = d
                left = max([v[0] for k, v in sore(E, range(int(T[min(new)]), int(T[max(new)]) + 1)).items() if k[0] == x] or [0])
                if left < worst - .5: D, worst = E, left
                if left <= 1.5: break
        left = sore(D); [d.update(left=[w for w in d['left'] if w[1] not in ARM]) for d in D]
        for (x, i), (v, t, *_) in left.items(): D[i]['left'].append([dict(SIDES)[x], 'arm on the way, picture %g' % t, round(v, 1)])
        return D

    def plain(pose): return {k: ({a: c for a, c in v.items() if a != 'pinned'} if isinstance(v, dict) else v) for k, v in pose.items()}
    WAYS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]

    def tuples(v): return tuple(tuples(x) for x in v) if isinstance(v, list) else {k: tuples(x) for k, x in v.items()} if isinstance(v, dict) else v

    def main(path):
        job = json.load(open(path)); sc = stage.Scene(dict(people=[]), job['cast'])
        for a in job['ask']:
            b = sc.body(dict(who=a['who'])); L = [(t, tuples(q)) for t, q in a['row']]; D = onward(b, dict(tuples(a['stage']), moves={float(t): tuples(m) for t, m in a['stage']['moves'].items()}), L) if a.get('stage') else flowing(b, L, a.get('route')) if len(L) > 1 else [cured(b, L[0][1])[0]]
            f = f"{os.path.dirname(os.path.abspath(path))}/{a['key']}"; json.dump(D, open(f'{f}-{os.getpid()}', 'w'), default=float); os.replace(f'{f}-{os.getpid()}', f + '.json')
        B.keep(stage.BODIES.values())

    main(sys.argv[1])
