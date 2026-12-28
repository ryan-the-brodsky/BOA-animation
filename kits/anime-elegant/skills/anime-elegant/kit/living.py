"""living.py: people gesture with the whole body, and they live past the gesture. (an arm that moves on a still trunk makes a puppet)

Measured with one ruler, marks by eye. For one head of the way of the hand the rest travels, in heads:
                                                     chest               head                hips
    anime, theatre (7 gestures, Ouran, Gankutsuou, Kaguya)   .69 (.21 to 1.75)   .80 (.30 to 1.90)   .06 to 1.37 (4 with hips in the picture)
    anime, calm people (3: Rakugo, Emma, Apothecary)         .21 (.11 to .23)    .14 (.05 to .27)
    Superman, public domain (2)                              .50 (.39 and .61)   .56
    ours before this file (5 shots of a lady)                  .00 to .08          .17 to .28          0
How often the body changes its direction in three seconds: these ten anime clips 0 to 1.5, Superman 3.6 and 8.7, real people 1.8 (90 of 100 under 3.4), a puppet .5.
So anime differs from Superman in the TIME, not in the size: one large way of the whole body, 4 to 7 drawings on 2s; it settles in steps that get smaller (10 to 30 pictures) and drifts on the same way on 3s, or stands 12 to 40 pictures while the mouth talks. It does not rock.
Hence: far is style, back and forth is the mistake. Only the largest gesture within three seconds gets wind-up and overshoot; the others arrive and go on a little. A stressed word moves the head only.

    from living import alive
    'moves': alive({1: pose, 14: pose, 30: pose}, 46, nods=(22, 31))        picture = the ACCENT, on which the hand first touches its goal; 46 = the last picture of the shot

A pose is a pose of the stage as ever ('spine', 'hips', 'head', 'left hand' ...), and it may say how it is reached:
    'way': 7       pictures from the start of the hand to the accent (5 a blow, 7 a gesture in talk, 12 something slow)
    'wind': .22    how far everything first goes the other way, as a share of the way (0: nothing). Left out: .22 for the largest gesture within 72 pictures, 0 for the others
    'past': 1.0    how much it swings past the goal (0 not at all, 1 as measured, 1.5 more). Left out: 1 for the largest, .25 for the others
    'lead': 1.0    how far the hips are ahead of the hand (0: all together)
    'rest': 1.     how much of what REST says is still to go when the hand is there (0: the trunk arrives with the hand; for lips that have to meet a hand on the picture)
    'push': .06    goes on the same way after the accent, slower and slower, as a share of the way: it lives past the gesture (.12 a voice that insists, -.10 gives way)
    'carry': 1.    how much of `carry` counts in this pose (0: a gesture of the arm alone)
What it does: every number of the pose follows its goal like a weight on a spring, each part with its own: hips first, then chest, shoulders, head, hand, fingers.
The hand hangs on the shoulder: if the trunk sways, the arm goes along. `carry` adds what the trunk does by itself when a hand goes up, out or forward. The chest breathes, the head answers `nods`. After 48 pictures without a gesture the weight goes over to the other foot once, slowly.
What comes back is a dict of poses with .times, the pictures on which a new drawing is made: every 2nd while it is fast, every 3rd while it is slow, none while nothing worth a drawing happens.
A hand that rests on a thing of the room says 'pinned': True, then it stays there and the arm bends."""
import math, os, random
import numpy as np

PARTS = dict(                                                                                                         # late: pictures behind the hips; damp: how soon it comes to rest (small: swings longer)
    hips=dict(late=0., damp=.74, slow=1.25), chest=dict(late=1.4, damp=.60, slow=1.12), shoulder=dict(late=2.4, damp=.56, slow=1.05), head=dict(late=3.0, damp=.52, slow=1.10), hand=dict(late=3.6, damp=.55, slow=1.0), wrist=dict(late=5.2, damp=.44, slow=.95))
NUMBERS = dict(face=('hips', 1), at=('hips', 2), shift=('hips', 2), drop=('hips', 1), hlean=('hips', 1), htilt=('hips', 1), hturn=('hips', 1), bend=('chest', 1), lean=('chest', 1), twist=('chest', 1), shrug=('shoulder', 2), turn=('head', 1), nod=('head', 1), tilt=('head', 1))
# What a part still has to go when the hand is there; it gets there about 16 pictures later, in smaller and smaller steps (anime: 10 to 30). Measured: in eight gestures of anime shoulders go on by 4 hundredths of an arm and the head by 10, a quarter of their way; people 8 (plugin, references/living.md); ours went on by 1.7 and 2.4: they stopped with the hand
REST = dict(hips=.20, chest=.32, shoulder=.32, head=.40) if 'rest' not in os.environ.get('BOA_OLD', '').split(',') else {}
GLIDE = 40.                                                                                                            # how slow that second stretch is: with so much damping three quarters of it are done after 12 pictures, nearly all after 18
CARRY = 1.0                                                                                                            # 1 theatre (a lady, a slim man, a thin man), .35 a calm person (a man with steep brows, a tall lady)
FAST, SLOW, STEP = .0036, .0008, .0032                                                                                  # metres a picture: above FAST a drawing every 2nd picture, above SLOW every 3rd; below, only when it has moved by STEP metres since the last one
# ---- The time sheet: limited animation (too much movement is as wrong here as too little) ----
# Measured on ordinary scenes, not on showpieces (44 shots of official clips, 161 s): a body moves in 31 % of the time, nothing at all moves in 35 %; one move = 4 drawings in 12 pictures, then 13 and more of rest; moves of more than two seconds 15 % of the time.
# Ours before this: 67 %, 10 %, 10 drawings in 23 pictures, 42 %. The springs were right for one gesture; there were four times too many gestures, and none ever stopped.
# So: the whole body is in every drawing, hips first and hand last, but a move has 4 to 6 drawings. Their spacing comes from a chart, as an animator writes it beside the key drawing: close together at first, one wide gap (measured: a third to a half of the way), close together at the end. The last drawing IS the pose, and the pose stands.
# No weight that wanders, no breath, no slow second stretch. BOA_OLD=sheet shows the old way.
SHEET = 'sheet' not in os.environ.get('BOA_OLD', '').split(',')
AHEAD = dict(hips=.09, chest=.05, shoulder=.02, head=.0, hand=-.05, wrist=-.10)                                          # how far a part is ahead of the middle of the body, as a share of the move
OVER = dict(hips=.02, chest=.07, shoulder=.08, head=.10, hand=.10, wrist=.14)                                            # how far a large gesture goes past its pose (measured: a head 17 to 50 % in 6 of 19, a hand 9 to 12 % in 3 of 5)
PLAN = None                                                                                                              # a film's own program sets it while it asks one role for its moves: {'from': accent of the pose that stands at the cut, accent: picture on which it happens now, ...}. An accent that is not in it does not happen. None: all of them happen
WORDS = dict(up=(0, 0, 1), down=(0, 0, -1), forward=(0, 1, 0), back=(0, -1, 0), left=(1, 0, 0), right=(-1, 0, 0))      # left, forward, up of the person
# the shoulder joint of a woman of 1.64 m, in metres: left, forward, up (measured on the stage)
JOINT = dict(left=(.155, .012, 1.285), right=(-.155, .012, 1.285))


def omega(way, z): return (math.pi - math.acos(z)) / (max(way, 1.) * math.sqrt(1 - z * z))                              # a spring that touches its goal for the first time after `way` pictures


def follow(goal, w, z, T, dt=.125):
    """A weight on a spring: goal(t) -> values at the times T (rising). Starts at rest at goal(T[0])."""
    x = np.array(goal(T[0]), float); v = np.zeros_like(x); t = T[0]; out = []
    for q in T:
        while t < q - 1e-9: h = min(dt, q - t); W = w(t); a = W * W * (np.asarray(goal(t), float) - x) - 2 * z(t) * W * v; v = v + a * h; x = x + v * h; t += h
        out.append(x.copy())
    return np.array(out)


def chart(a, o):
    """The drawings of one move: the pictures on which they stand. On 2s when it is quick or large, on 3s in talk; the last one is the pose itself, and it stands. A large one goes past its goal and comes back, a small one only slows down."""
    w = o.get('way', 7.); n = o.get('every') or (2 if w <= 5 or o.get('past', .25) >= .6 else 3); k = max(1, int(w * .85 / n + .5)); T = [a - n * i for i in range(k, -1, -1)]
    if o.get('wind', 0.): T = [T[0] - 3] + T
    return T + ([a + 3, a + 6] if o.get('past', .25) >= .6 else [a + 3])


def nodding(n): return [n - 3, n, n + 4]                                                                                     # a stressed word without a gesture: the head goes down on it and comes back, three drawings


def exposures(K, nods=()):
    """All pictures on which this person needs a new drawing."""
    C = [chart(a, o) for a, o in K[1:]]; out = set()
    for i, c in enumerate(C): out.update(t for t in c if i + 1 >= len(C) or t < C[i + 1][0] - 1)
    for n in nods: out.update(nodding(n if not isinstance(n, (tuple, list)) else n[0]))
    return sorted(out)


ASKED = []                                                                                                               # what `alive` was asked for, one entry a call: a film's own program reads the accents here before it plans


def spaced(x, p):
    """The way done at x (0 to 1) of a move: close together, wide, close together."""
    x = min(max(x, 0.), 1.); return x ** p / (x ** p + (1 - x) ** p)


def charted(K, part, T, V):
    """One number of the poses as it is drawn: it changes on the drawings of the charts and stands in between. A move that begins before the last one has ended starts from where the body is."""
    T = np.asarray(T, float); X = np.repeat(V[0][None], len(T), 0); C = [chart(a, o) for a, o in K[1:]]
    for i, c in enumerate(C, 1):
        a, o = K[i]; wind = o.get('wind', 0.); large = o.get('past', .25) >= .6; b = np.searchsorted(T, c[0] - 1e-6) - 1; was = X[max(b, 0)].copy() if len(X) else V[i - 1]; m = [t for t in c if t <= a]; m = m[1:] if wind else m; p = 1.7 if len(m) > 4 else 2.1; d = V[i] - was
        for t in c:
            if t == c[-1]: v = V[i]
            elif wind and t == c[0]: v = was - wind * d * (1. if part != 'wrist' else .6)
            elif t > a: v = V[i] + OVER[part] * min(1.6, o.get('past', 1.)) * d
            else: x = (m.index(t) + 1) / len(m) * (1. if large else .93) + AHEAD[part] * o.get('lead', 1.) * (1 if t < a else .4); v = was + spaced(x, p) * d
            X[T >= t - 1e-6] = v
    return X


def track(K, part, T, value, settle=.06, after=True):
    """One number of the poses. K: [(accent, opts)], value: the same number in each pose."""
    V = [np.atleast_1d(np.asarray(v, float)) for v in value]
    if SHEET: return charted(K, part, T, V)
    q = PARTS[part]; hand = PARTS['hand']['late']; S = []                                          # (from, goal, way, damp)
    for i in range(1, len(K)):
        acc, o = K[i]; way = o.get('way', 7.); lead = o.get('lead', 1.); go = acc - way - (hand - q['late']) * lead; d = V[i] - V[i - 1]; wind = o.get('wind', .0); past = o.get('past', .25); z = min(.97, 1 - (1 - q['damp']) * past) if past <= 1 else max(.30, q['damp'] - .12 * (past - 1)); L = way * q['slow']
        if wind: S.append((go - .75 * way, V[i - 1] - wind * d, L, .8))
        nxt = K[i + 1] if i + 1 < len(K) else None; g2 = nxt[0] - nxt[1].get('way', 7.) * (1.75 if nxt[1].get('wind') else 1.) - (hand - q['late']) * nxt[1].get('lead', 1.) if nxt else 1e9                 # when the next movement begins, with its wind-up if it has one
        push = o.get('push', settle); left = REST.get(part, 0.) * o.get('rest', 1.) * min(1., max(0., (g2 - acc + 1) / 12.)) if after else 0.           # little time before the next movement: little is left to do; none: the body gets there with the hand, and goes on at once
        S.append((go, V[i] - left * d + .06 * d * past, L, z)); S.append((acc - 1, V[i] + push * .5 * d, GLIDE, .95) if left else (acc + 6, V[i] + push * .7 * d, max(12., 1.8 * L), .9)); S.append((acc + 20, V[i] + push * 1.4 * d, 30., .95))
        if nxt: S = [s for s in S if s[0] < g2 or s[0] <= go]                 # what the next movement overtakes never begins
    S.sort(key=lambda s: s[0]); at = [s[0] for s in S]; first = (V[0], 7., .8)
    def now(t): i = int(np.searchsorted(at, t, 'right')) - 1; return S[i][1:] if i >= 0 else first
    return follow(lambda t: now(t)[0], lambda t: omega(now(t)[1], min(.95, now(t)[2])), lambda t: now(t)[2], T)


def vec(w, side, face):
    """A direction of a pose, words or numbers of the room, seen from the person: left, forward, up."""
    if isinstance(w, str):
        q = 1 if side == 'left' else -1; W = dict(WORDS, out=(q, 0, 0), **{'in': (-q, 0, 0)}); v = np.sum([W[x] for x in w.replace('-', ' ').replace(' and ', ' ').split() if x in W], 0, float)
    elif isinstance(w[0], str): v = np.array(w[1:4], float)
    else: v = to_own(np.array(w, float), face)
    return v / (np.linalg.norm(v) or 1)


def to_own(v, face): a = math.radians(face); x, y = v[0] * math.cos(a) + v[1] * math.sin(a), -v[0] * math.sin(a) + v[1] * math.cos(a); return np.array([x, -y, v[2]])
def to_room(o, face): a = math.radians(face); x, y = o[0], -o[1]; return np.array([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), o[2]])


def joint(side, p, size=1.):
    """Where the shoulder is (left, forward, up of the person), for these numbers of the trunk."""
    q = 1 if side == 'left' else -1; s = np.array(JOINT[side]) * size; bend, lean, twist, hl, ht, hu = (float(p[k]) for k in ('bend', 'lean', 'twist', 'hlean', 'htilt', 'hturn')); sh = p['shift']; r = p['shrug'][0 if side == 'left' else 1]
    s = s + size * np.array([.0043 * lean + .0109 * hl, .0042 * bend + .0030 * ht - q * .0021 * twist - q * .0029 * hu, -.0006 * bend - q * .0022 * lean - q * .0038 * hl + .0022 * r]); return s + (sh[0], sh[1], -.75 * p['drop'])


def elbow_of(rel, hint, size=1., L=(.261, .248)):
    """Where the elbow is, seen from the shoulder: rel the wrist, hint a point on the side to which it bends."""
    a, b = L[0] * size, L[1] * size; d = min(max(float(np.linalg.norm(rel)), 1e-6), a + b - 1e-4); u = np.asarray(rel) / (np.linalg.norm(rel) or 1); x = (a * a - b * b + d * d) / (2 * d); v = np.asarray(hint) - (np.asarray(hint) @ u) * u; n = np.linalg.norm(v); v = v / n if n > 1e-6 else np.array([0, 0, -1.])
    return x * u + math.sqrt(max(0., a * a - x * x)) * v


def turned(v, a, b):
    """v, turned as one turns the direction a into the direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); k = np.cross(a, b); s_, c = np.linalg.norm(k), float(a @ b)
    if s_ < 1e-8: return v
    k = k / s_; return v * c + np.cross(k, v) * s_ + k * (k @ v) * (1 - c)


ANSWER = dict(lean=11., twist=9., bend=2., hlean=-7., hturn=-6., htilt=3., tilt=-4.)        # what the figure's own pose on one leg has built in, for the left leg: the pelvis sinks on the other side, the trunk goes back over the leg that carries, the chest turns against the pelvis


def answered(pose, who=None):
    """Whoever stands on one leg: the same pose, its trunk answers its hips. Nobody has to write it. For a long time this file wrote a 0 for every word that a scene had left out, over the pose, and 80 of 100 people of a film stood like boards on two legs.
    What a scene says stands, but for one thing: a trunk that goes the way of its pelvis, or a 0. The pit of the neck stands over the inner ankle of the leg that carries. pose['answer'] says how much: 1 by itself, .6 for somebody of 60 and older, 0 for whoever stands to attention or holds somebody else"""
    from people import PEOPLE
    d = PEOPLE.get(who, {}); much = pose.get('answer', 1. if d.get('age', 30) < 60 else .6)
    if pose.get('pose') != 'contrapposto' or not much: return pose
    x = 1 if pose.get('side', 'left') == 'left' else -1; s, h, k = (dict(pose.get(n) or {}) for n in ('spine', 'hips', 'head')); size = d.get('height', 1.8) / 1.8; A = {n: v * much * (x if n not in ('bend', 'htilt') else 1 / much) for n, v in ANSWER.items()}
    for n in ('lean', 'turn', 'tilt'): h.setdefault(n, A['h' + n])
    if (s.get('lean', 0.) + h['lean']) * x < 2 * much: s['lean'] = A['lean']; s['twist'] = s.get('twist') or A['twist']
    s.setdefault('twist', A['twist']); s.setdefault('bend', A['bend']); k.setdefault('tilt', A['tilt']); foot = (pose.get(('left' if x > 0 else 'right') + ' foot') or {}).get('to'); foot = foot[1] * (size if foot[0] == 'own size' else 1.) if isinstance(foot, (tuple, list)) and isinstance(foot[0], str) else .055 * x * size
    if 'shift' not in h: h['shift'] = (round(max(-.10, min(.10, foot - size * (.022 * x + .0074 * s['lean'] + .0098 * h['lean']))), 4), 0.)      # so many metres a degree moves the root of the neck of somebody of 1.80, measured on the figure
    return dict(pose, spine=s, hips=h, head=k)


def read(pose, who=None):
    """The numbers of the trunk and the head of a pose."""
    pose = answered(pose, who or WHO); s, h, k = pose.get('spine', {}), pose.get('hips', {}), pose.get('head', {}); g = pose.get('shrug', 0); base = (0., 0.)
    return dict(face=float(pose.get('face', 0)), at=tuple(map(float, pose.get('at', (0, 0))[:2])), shift=tuple(map(float, h.get('shift', base))), drop=float(h.get('drop', 0)), hlean=float(h.get('lean', 0)), htilt=float(h.get('tilt', 0)), hturn=float(h.get('turn', 0)),
                bend=float(s.get('bend', 0)), lean=float(s.get('lean', 0)), twist=float(s.get('twist', 0)), shrug=(float(g.get('left', 0)), float(g.get('right', 0))) if isinstance(g, dict) else (float(g), float(g)), turn=float(k.get('turn', 0)), nod=float(k.get('nod', 0)), tilt=float(k.get('tilt', 0)))


def carried(p, H, much):
    """What a trunk does by itself for its hands: H = {side: (left, forward, up) of the hand}. A hand that goes forward takes its shoulder and the weight along; one that reaches out draws the body after it; one that goes up opens the chest, and the hips go out the other way under it."""
    p = dict(p); k = much
    for side, h in H.items():
        q = 1 if side == 'left' else -1; out, fwd, up = q * h[0] - .21, h[1] - .08, max(0., h[2] - .92)
        p['twist'] += -q * 34 * fwd * k; p['bend'] += (16 * fwd - 9 * up) * k; p['hlean'] += (q * 11. * max(out, -.12) - q * 6.5 * up) * k; p['lean'] += -q * 5. * up * k; p['shift'] = (p['shift'][0] + (q * .12 * out + q * .045 * up) * k, p['shift'][1] + .16 * fwd * k)
        p['shrug'] = tuple(v + (14 * max(0., up - .20) * k if (i == 0) == (side == 'left') else -5 * max(0., up - .20) * k) for i, v in enumerate(p['shrug'])); p['tilt'] += q * 5. * up * k; p['turn'] += q * 8 * fwd * k
    return p


def place(h, pose):
    """The goal of a hand from the person (left, forward, up), or None if it is a place on a body."""
    to = h.get('to')
    if to is None or isinstance(to, str) or len(to) == 2: return None
    if isinstance(to[0], str): return np.array(to[1:4], float) if to[0] == 'own' else None
    return to_own(np.array(to, float) - (*pose.get('at', (0, 0))[:2], 0), pose.get('face', 0))


def wander(seed, T, until, size, busy=()):
    """After a long time without a gesture the weight goes over to the other foot, once, slowly, and stays there. busy: the accents."""
    r = random.Random(f'{seed} weight'); S, s, B = [], r.choice((-1, 1)), sorted(busy) or [1]
    for a, z in zip(B, B[1:] + [until + 60]):
        t = a + r.uniform(48, 60)
        while t < z - 24 and t < until: k = r.uniform(.7, 1.) * s * size; S.append((t, dict(shift=(.026 * k, .010 * r.uniform(-1, 1) * size), hlean=2.0 * k, lean=-1.8 * k, tilt=1.6 * r.uniform(-1, 1) * size, turn=3. * r.uniform(-1, 1) * size, twist=2. * r.uniform(-1, 1) * size))); t += r.uniform(60, 95); s = -s
    out = {}; at = [q[0] for q in S]
    for k, n in dict(shift=2, hlean=1, lean=1, tilt=1, turn=1, twist=1).items():
        def goal(t, k=k, n=n): i = int(np.searchsorted(at, t, 'right')) - 1; return np.atleast_1d(np.array(S[i][1][k] if i >= 0 else (0.,) * n, float))
        out[k] = follow(goal, lambda t: omega(20., .85), lambda t: .85, T)
    return out


def nodded(T, nods, late, damp, way=4.):
    """A word that counts: a pulse that comes, goes past and swings out."""
    if not nods: return np.zeros(len(T))
    N = [(n, 1.) if not isinstance(n, (tuple, list)) else n for n in nods]; return follow(lambda t: np.array([sum(a for n, a in N if n - 4 + late <= t < n + 3 + late)]), lambda t: omega(way, damp), lambda t: damp, T)[:, 0]


WHO = None                                                                                    # whose movement is being worked out
def alive(moves, until=None, carry=None, nods=(), life=1.0, seed='', size=1.0, settle=.06):
    """{accent: pose, ...} -> a complete pose for every drawing. until: last picture. nods: pictures (or (picture, strength)) of the words that count. life: how much the body wanders and breathes while nothing happens. size: height of the person / 1.64."""
    if SHEET:
        until = int(until or max(map(int, moves))); life = 0.
        ASKED.append(dict(accents=sorted(map(int, moves)), until=until, nods=list(nods))); clock = [(1, 1)]; A = sorted(moves, key=int); start = lambda a: chart(int(a), moves[a])[0]
        after = lambda a: min([int(a) + 9] + [start(b) - 1 for b in A if int(b) > int(a)])                             # the picture of the old acting in which a pose has been reached and the next move has not begun
        keep = {a: PLAN[a] for a in A if a in PLAN} if PLAN is not None else {a: a for a in A[1:]}; first = PLAN.get('from', A[0]) if PLAN is not None else A[0]; clock = {1: max(int(first), after(first)) if first != A[0] else 1}
        for a, b in keep.items(): c = chart(b, moves[a]); clock.update({t: int(a) + t - b for t in c[:-1]}); clock[c[-1]] = max(int(a) + 1, after(a))
        if PLAN is not None: moves = {1: {k: v for k, v in moves[PLAN.get('from', A[0])].items() if k not in ('way', 'wind', 'past', 'lead', 'push', 'rest')}, **{PLAN[a]: {**moves[a], **PLAN.get('how', {}).get(a, {})} for a in A if a in PLAN}}; nods = PLAN.get('nods', ())
        if PLAN is not None and WHO: import human; moves = human.row(WHO, moves)                              # every key pose the nearest one that a person can take
    own = ('way', 'wind', 'past', 'lead', 'push', 'carry', 'rest', 'every'); K = [(int(t), dict(moves[t])) for t in sorted(moves, key=int)]; until = int(until or K[-1][0]); T = np.arange(1, until + 1, dtype=float); much = CARRY if carry is None else carry; opts = [(t, {k: p[k] for k in own if k in p}) for t, p in K]; P = [{k: v for k, v in p.items() if k not in own + ('stop', 'overlap', 'first', 'late', 'hold')} for _, p in K]
    H = {s: [place(p.get(s + ' hand', {}), p) for p in P] for s in ('left', 'right')}; R = [read(p) for p in P]; opts = ranked(opts, R, H); SHEET and ASKED[-1].update(size={K[i][0]: moved(R[i - 1], R[i], [(h[i - 1], h[i]) for h in H.values()]) for i in range(1, len(K))}, charts={a: chart(a, o) for a, o in opts[1:]}); R = [carried(r, {s: H[s][i] for s in H if H[s][i] is not None and not P[i][s + ' hand'].get('pinned')}, much * K[i][1].get('carry', 1.)) for i, r in enumerate(R)]
    W = wander(seed or str(sorted(moves)), T, until, life, [t for t, _ in opts]) if life else {}; X = {k: track(opts, part, T, [r[k] for r in R], settle) for k, (part, n) in NUMBERS.items()}
    for k, v in W.items(): X[k] = X[k] + v
    if life: breath = np.sin(2 * np.pi * (T - random.Random(f'{seed} breath').uniform(0, 60)) / 74.) * life; X['shrug'] = X['shrug'] + 1.2 * breath[:, None]; X['bend'][:, 0] -= .6 * breath
    if nods and SHEET: beat = np.zeros(len(T)); X['nod'][:, 0] += sum(5.5 * (1. if not isinstance(n, (tuple, list)) else n[1]) * np.select([(T >= c[0]) & (T < c[1]), (T >= c[1]) & (T < c[2])], [.45, 1.], 0.) for n in nods for c in [nodding(n if not isinstance(n, (tuple, list)) else n[0])])
    elif nods: X['nod'][:, 0] += 5.5 * nodded(T, nods, 1., .55); beat = .5 * nodded(T, nods, 2., .55)                                  # a stressed word moves the head, never the trunk
    else: beat = np.zeros(len(T))
    arms = {}
    for s in ('left', 'right'):
        if any(h is None for h in H[s]): continue
        J = [joint(s, r, size) for r in R]; rel = [h - (joint(s, read(P[i]), size)) for i, h in enumerate(H[s])]                                              # as posed, seen from the shoulder the pose had without `carry`: the arm keeps its shape, the body takes it along
        d = track(opts, 'hand', T, [v / np.linalg.norm(v) for v in rel], settle); l = track(opts, 'hand', T, [np.linalg.norm(v) for v in rel], settle)[:, 0]; A = dict(rel=d / np.linalg.norm(d, axis=1)[:, None] * np.clip(l, .12, .52 * size)[:, None])
        for w in ('palm', 'fingers'):
            if all(w in p[s + ' hand'] for p in P): v = track(opts, 'wrist', T, [vec(p[s + ' hand'][w], s, p.get('face', 0)) for p in P], settle); A[w] = v / np.maximum(np.linalg.norm(v, axis=1), 1e-6)[:, None]
        E = []
        for i, p in enumerate(P):
            e = p[s + ' hand'].get('elbow'); j = joint(s, read(p), size)
            E.append(None if e is None else np.array(e[1:4], float) - j if not isinstance(e, str) and isinstance(e[0], str) else rel[i] / 2 + .30 * vec(e, s, p.get('face', 0)))
        if all(e is not None for e in E): A['elbow'] = track(opts, 'shoulder', T, E, settle); F = [rel[i] - elbow_of(rel[i], E[i], size) for i in range(len(P))]; A['fore'] = track(opts, 'wrist', T, [v / np.linalg.norm(v) for v in F], settle)       # the forearm as posed, on the clock of the wrist: the hand keeps its angle to the forearm, wherever the body carries it
        arms[s] = A
    feet = {}                                                                                                          # a foot that stands somewhere else in the next pose steps there, it does not jump
    for s in ('left', 'right'):
        G = [p.get(s + ' foot', {}) for p in P]
        if all(isinstance(g.get('to'), tuple) and g['to'][0] == 'own' for g in G) and any(g != G[0] for g in G): way = track(opts, 'hips', T, [g['to'][1:4] for g in G], 0., False); v = np.linalg.norm(np.gradient(way, axis=0), axis=1); way[:, 2] += np.minimum(.035, 2.2 * v); feet[s] = (way, track(opts, 'hips', T, [g.get('heel', 0.) for g in G], 0., False)[:, 0])
    out = Row(); out.sheet = exposures(opts, nods) if SHEET else ()
    if SHEET: out.clock = dict(sorted(clock.items())); out.shift = sorted((b, int(a)) for a, b in keep.items())
    for i, t in enumerate(T):
        n = max(0, min(len(K) - 1, sum(1 for a, o in opts[1:] if t >= a - o.get('way', 7.) * .5))); p = dict(P[n]); x = {k: (tuple(float(q) for q in v[i]) if NUMBERS[k][1] == 2 else float(v[i][0])) for k, v in X.items()}; r4 = lambda v: round(float(v), 4)
        p['face'] = r4(x['face']); p['spine'] = dict(bend=r4(x['bend']), lean=r4(x['lean']), twist=r4(x['twist'])); p['head'] = dict(p.get('head', {}), turn=r4(x['turn']), nod=r4(x['nod']), tilt=r4(x['tilt'])); p['hips'] = dict(shift=(r4(x['shift'][0]), r4(x['shift'][1])), drop=r4(x['drop']), lean=r4(x['hlean']), tilt=r4(x['htilt']), turn=r4(x['hturn'])); p['shrug'] = dict(left=r4(x['shrug'][0]), right=r4(x['shrug'][1])); p['overlap'] = 0
        if any('at' in q for q in P): p['at'] = tuple(r4(v) for v in x['at'])
        for s, A in arms.items():
            h = dict(p[s + ' hand']); fixed = h.pop('pinned', False)
            if not fixed:
                j = joint(s, x, size); hand = j + A['rel'][i] + (0, 0, -.022 * beat[i] * (1 if A['rel'][i][2] > -.25 else 0)); h['to'] = ('own', *(r4(v) for v in hand))
                if 'elbow' in A: h['elbow'] = ('own', *(r4(v) for v in j + A['elbow'][i]))
                for w in ('palm', 'fingers'):
                    if w in A:
                        v = A[w][i]
                        if 'fore' in A: v = turned(v, A['fore'][i], A['rel'][i] - elbow_of(A['rel'][i], A['elbow'][i], size))
                        h[w] = tuple(r4(q) for q in to_room(v, x['face']))
            for w in ('palm', 'fingers'):
                if isinstance(h.get(w), tuple) and isinstance(h[w][0], str): h[w] = tuple(r4(q) for q in to_room(vec(h[w], s, x['face']), x['face']))                   # the stage knows directions of the room only
            p[s + ' hand'] = h
        for s, (way, heel) in feet.items(): p[s + ' foot'] = dict(p.get(s + ' foot', {}), to=('own', *(r4(v) for v in way[i][:2]), r4(max(0., way[i][2]))), heel=r4(max(0., heel[i])))
        for s in ('left', 'right'):
            if s not in arms and isinstance(p.get(s + ' hand'), dict): p[s + ' hand'] = {k: v for k, v in p[s + ' hand'].items() if k != 'pinned'}
        out[int(t)] = p
    return drawn(out, [t for t, _ in K])


class Row(dict):
    """A complete pose for every picture. .sheet: the pictures on which something new is drawn (limited animation). .clock: {such a picture: the picture of the acting as it was first written}, for what belongs to the body (a fan that opens, a hand that closes); .shift: the same for the accents alone, for what belongs to the face."""
    sheet = (); clock = {1: 1}; shift = ()
    def body(s, t): return s.clock[max([k for k in s.clock if k <= max(1, t)] or [min(s.clock)])]
    def face(s, t):
        if not s.shift: return t
        S = [(1, 1)] * (s.shift[0][0] > 1) + list(s.shift); b = S[-1]; return max(1, t - b[0] + b[1]) if t > b[0] else float(np.interp(t, [x for x, _ in S], [max(1, y) for _, y in S]))


class Moves(dict):
    """Poses at the pictures on which something is drawn, and at the last picture for which each drawing stands; .times: the pictures with a new drawing."""
    times = ()


def ranked(opts, R, H, span=72):
    """Only the largest gesture within three seconds gets wind-up and overshoot, unless the pose says something else."""
    def way(i): a, b = R[i - 1], R[i]; t = 2.2 * math.dist(a['shift'], b['shift']) + .03 * abs(a['hlean'] - b['hlean']) + .012 * abs(a['bend'] - b['bend']) + .006 * abs(a['twist'] - b['twist']); return t + max([0.] + [math.dist(h[i - 1], h[i]) for h in H.values() if h[i] is not None and h[i - 1] is not None])
    n = [0.] + [way(i) for i in range(1, len(R))]; out = [opts[0]]
    for i in range(1, len(R)): big = all(n[i] >= n[j] for j in range(1, len(R)) if abs(opts[j][0] - opts[i][0]) < span); out.append((opts[i][0], {**dict(wind=.22 if big and not SHEET else 0., past=1. if big else .25), **opts[i][1]}))
    return out


def moved(a, b, hands):
    """How large a movement is, in metres: the farthest hand, the chest and the head together."""
    t = math.dist(a['shift'], b['shift']) + math.dist(a['at'], b['at']) + .0215 * abs(a['hlean'] - b['hlean']) + .0099 * abs(a['bend'] - b['bend']) + .0076 * abs(a['lean'] - b['lean']) + .003 * abs(a['twist'] - b['twist']) + .75 * abs(a['drop'] - b['drop']) + .003 * abs(a['face'] - b['face'])
    h = .0034 * abs(a['nod'] - b['nod']) + .0035 * abs(a['tilt'] - b['tilt']) + .0020 * abs(a['turn'] - b['turn']); return max([0.] + [math.dist(x, y) for x, y in hands if x is not None and y is not None]) + .8 * t + 2. * h


def drawn(M, accents=()): return together([(M, accents)])[0]


def together(L):
    """[(poses of every picture, accents), ...] of the people of one shot -> their Moves with ONE row of drawings for all, as on one time sheet: on 2s while anybody is fast, on 3s while the fastest is slow, none until something has moved far enough. A drawing always stands on an accent, and no drawing stands for a single picture."""
    if SHEET and all(isinstance(M, Row) for M, _ in L): return exposed(L)
    end = max(max(M) for M, _ in L); at = lambda M, t: M[min(max(M), max(1, t))]; d = lambda x, y: max(differs(at(M, x), at(M, y)) for M, _ in L); t, times, acc = 1, [1], sorted({int(a) for _, A in L for a in A})
    while t < end:
        v = d(t, min(end, t + 2)) / 2; n = 2 if v >= FAST else 3 if v >= SLOW else None
        if n is None: n = next((k for k in range(3, end - t + 1) if d(t, t + k) >= STEP or d(min(end, t + k), min(end, t + k + 2)) / 2 >= SLOW), end - t + 1)
        for a in acc:
            g = a - t
            if 0 < g <= n: n = g; break
            if g == n + 1: n = g if n == 2 else n - 1; break                                                             # one picture short of the accent: wait for it, or go a little earlier
        t += n
        if t <= end: times.append(t)
    R = []
    for M, A in L:
        o = Moves(); o.full, o.accents = M, tuple(A)
        for a, z in zip(times, times[1:] + [end + 1]): o[a] = at(M, a); o[z - 1] = at(M, a)
        o.times = tuple(times); R.append(o)
    return R


def exposed(L):
    """together() for limited animation: the drawings of all people of a shot, one time sheet. Two drawings never follow each other in one picture: the later one gives way, unless it is the last of a move; then the earlier one does."""
    end = max(max(M) for M, _ in L); last = set()
    for M, _ in L: Z = [t for t in M.sheet if 1 < t <= end]; last.update(a for a, b in zip(Z, Z[1:] + [10 ** 9]) if b - a > 5)
    T = [1]
    for t in sorted({t for M, _ in L for t in M.sheet if 1 < t <= end}):
        if t - T[-1] >= 2: T.append(t)
        elif t in last and T[-1] > 1: T[-1] = t
    R = []
    for M, A in L:
        o = Moves(); o.full, o.accents = M, tuple(A); at = lambda t: M[min(max(M), max(1, t))]
        for a, z in zip(T, T[1:] + [end + 1]): o[a] = at(a); o[z - 1] = at(a)
        o.times = tuple(T); R.append(o)
    return R


TRUNK = dict(x='hips', y='hips', lean='chest', dx='shoulder', dy='shoulder', tilt='head')


def bust(keys, until, scale=2.5, hair=0., **opt):
    """A portrait (one drawn head with its shoulders, no body on the stage) moves like a person all the same: the trunk goes first and carries the head along, the head answers and goes on.
    figure('lady', 'front', ..., **bust({0: dict(y=30, lean=-4, tilt=-5), 8: dict(y=-20, lean=2, tilt=6, way=6)}, C.n, scale=2.5)). Pictures count from 0 as in the cut. x, y: the whole figure in points of the layout; lean: the trunk in degrees; dx, dy, tilt: the head on it. way, wind, past, push, lead as in the poses above.
    Everything stands on one row of drawings: every 2nd picture while it is fast, every 3rd while it is slow. hair: 1 = loose hair trails behind the head and swings on (the state `sway`, as body.trailing does for posed people)."""
    A = sorted(keys); W = [n for n in TRUNK if any(n in keys[a] for a in A)]; T = np.arange(-24., until + 1); V = {}                   # it begins before the cut: a move that is due early is already under way in the first picture
    for n in W:
        v = [keys[A[0]].get(n, 0.)]
        for a in A[1:]: v.append(keys[a].get(n, v[-1]))
        V[n] = track([(a, {**dict(way=7., wind=0., past=.5), **opt, **{k: q for k, q in keys[a].items() if k not in TRUNK}}) for a in A], TRUNK[n], T, v)[24:, 0]
    g = lambda n, t: V[n][t] if n in V else 0.; far = lambda a, b: math.hypot(g('x', a) - g('x', b), g('y', a) - g('y', b)) + scale * (4. * abs(g('lean', a) - g('lean', b)) + math.hypot(g('dx', a) - g('dx', b), g('dy', a) - g('dy', b)) + 2. * abs(g('tilt', a) - g('tilt', b)))
    t, R = 0, [0]
    if SHEET:                                                                                                       # limited animation: the drawings of the charts and no others
        K = [(a, {**dict(way=7., past=.5), **opt, **{k: q for k, q in keys[a].items() if k not in TRUNK}}) for a in A]; last = -9
        for q in exposures(K):
            if 0 < q <= until and q - last > 1: R.append(int(q)); last = q
        t = until
    while t < until:
        v = far(t, min(until, t + 2)) / 2; n = 2 if v > 1.6 else 3 if v > .4 else next((k for k in range(3, until - t + 1) if far(t, t + k) > 2.2 or far(min(until, t + k), min(until, t + k + 2)) / 2 > .4), until - t + 1); t += n; t <= until and R.append(t)
    R = np.array(R); on = lambda t: int(R[np.searchsorted(R, min(max(int(t), 0), until), 'right') - 1]); out = {n: (lambda n: lambda t: round(float(V[n][on(t)]), 3))(n) for n in W if n not in 'xy'}
    if hair:
        x = np.array([g('x', i) / scale + g('dx', i) + 1.9 * g('tilt', i) + 4.5 * g('lean', i) for i in range(until + 1)]); lag = hair * .42 * (follow(lambda q: np.interp(q, np.arange(until + 1), x), lambda q: .50, lambda q: .42, list(range(until + 1))) - x); D_ = np.r_[np.diff(R), 99]; lag = np.array([0. if SHEET and D_[np.searchsorted(R, i, 'right') - 1] > 8 else v for i, v in enumerate(lag)])
        out['sway'] = lambda t: round(float(30 * math.tanh(lag[on(t)] / 30)), 2)
    if 'x' in W or 'y' in W: out['move'] = lambda t: (float(g('x', on(t))), float(g('y', on(t))))
    return dict(out, hold=1)


def differs(a, b):
    """About how far (metres) the farthest part of the body is moved between two poses."""
    h, s, k = 'hips', 'spine', 'head'; d = lambda g, w: abs(a[g][w] - b[g][w]); base = math.dist(a[h]['shift'], b[h]['shift']) + .75 * d(h, 'drop') + (math.dist(a['at'], b['at']) if 'at' in a else 0)
    trunk = .0076 * d(s, 'lean') + .0215 * d(h, 'lean') + .0099 * d(s, 'bend') + .0060 * d(h, 'tilt') + .0022 * d(s, 'twist') + .0030 * abs(a['face'] - b['face']); head = .0034 * d(k, 'nod') + .0035 * d(k, 'tilt') + .0020 * d(k, 'turn'); hands = [0.]
    for w in ('left hand', 'right hand'):
        x, y = a.get(w, {}).get('to'), b.get(w, {}).get('to')
        if isinstance(x, tuple) and isinstance(y, tuple) and x[0] == y[0] == 'own': hands.append(math.dist(x[1:], y[1:]))
    return max(base + trunk + head, max(hands))


