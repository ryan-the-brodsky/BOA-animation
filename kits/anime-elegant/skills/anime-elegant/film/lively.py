"""lively.py: how the posed people of a shot MOVE: whole bodies (living.py), under one time sheet for everybody (timesheet.py). posed.py calls it; a shot file of your own may, too.

    ACTS['posed', 'talk', 'lady'] = (moves, extra)      moves() -> living.alive({picture: pose, ...}, last picture); extra() -> what else of SHOTS[shot][who] changes with it
    enliven('posed', SHOTS)                             puts the acts of this file into its shots
    beat(SHOTS, 'talk')                                 picture (from 0) -> the picture whose drawing stands there; None for a shot that does not live"""
import bisect
import living as V, timesheet as TS
from living import joint, read, together

ACTS, _KEPT = {}, {}
LAID = []                                                                                                               # the living shots that a shot has asked for: cut.table() hands them over with the table, and gate.py reads their time sheets


def stance(base, hips=None, spine=None, head=None, shrug=None, side=None, along=True, **k):
    """A pose with another trunk: hips (left, forward, drop, lean, tilt, turn), spine (bend, lean, twist), head (turn, nod, tilt). Left out: as it is. Metres and degrees; plus is the person's own left, forward, up. along: the hands of the base pose go with the shoulders (the arm keeps its shape); hands given here stand where they are said to stand."""
    p = dict(base)
    if hips is not None: h = list(hips) + [0] * (6 - len(hips)); p['hips'] = dict(shift=(h[0], h[1]), drop=h[2], lean=h[3], tilt=h[4], turn=h[5])
    if spine is not None: s = list(spine) + [0] * (3 - len(spine)); p['spine'] = dict(bend=s[0], lean=s[1], twist=s[2])
    if head is not None: q = list(head) + [0] * (3 - len(head)); p['head'] = dict(p.get('head', {}), turn=q[0], nod=q[1], tilt=q[2])
    if shrug is not None: p['shrug'] = shrug if isinstance(shrug, dict) else dict(left=shrug[0], right=shrug[1]) if isinstance(shrug, (tuple, list)) else shrug
    if side is not None: p['side'] = side
    if along:
        a, b = read(base), read(p)
        for w in ('left', 'right'):
            h = p.get(w + ' hand')
            if not isinstance(h, dict) or w + ' hand' in k or not (isinstance(h.get('to'), tuple) and h['to'][0] == 'own'): continue
            d = joint(w, b) - joint(w, a); go = lambda v: ('own', *(round(float(x + y), 4) for x, y in zip(v[1:4], d))); h = dict(h, to=go(h['to']))
            if isinstance(h.get('elbow'), tuple) and h['elbow'][0] == 'own': h['elbow'] = go(h['elbow'])
            p[w + ' hand'] = h
    return {**p, **k}


def planned(K):
    """The moves of all people of a shot under one time sheet (timesheet.py): first everybody is asked what was written, then the chosen movements are worked out."""
    asked = {}; L = []
    for k in K: V.ASKED.clear(); V.PLAN = None; ACTS[k][0](); asked[k[2]] = V.ASKED[-1]
    P = TS.chosen(K[0][:2], asked)
    for k in K:
        V.PLAN, V.WHO = P[k[2]], k[2]
        try: L.append(ACTS[k][0]())
        finally: V.PLAN = V.WHO = None
    return L


def once(key, f=None):
    """The moves of one person, worked out when somebody asks for them: always for the whole shot, because all its people share one row of drawings."""
    def g():
        if key not in _KEPT:
            K = [k for k in ACTS if k[:2] == key[:2]]; L = [ACTS[k][0]() for k in K] if not V.SHEET else planned(K); import human; _KEPT.update(zip(K, human.finish([k[2] for k in K], together([(m.full, m.accents) for m in L]))))
        return _KEPT[key]
    return g


FACE = {'look', 'open', 'brow', 'mouth', 'blush', 'wet', 'joy', 'glint', 'shut', 'nod'}                                                         # what belongs to a face goes on in its own time while the body stands


def _coarse(v): return tuple(round(x, 1) if isinstance(x, float) else x for x in v) if isinstance(v, tuple) else round(v, 1) if isinstance(v, float) else v


def timed(key, a, v):
    """Something of a person that changes with the picture, on the clock of the time sheet: a fan opens with the hand that opens it, or not at all."""
    if not callable(v) or not V.SHEET: return v
    def f(t): R = once(key)().full; return v(R.face(t) if a in FACE else R.body(t))
    return f


def beat(SHOTS, shot):
    """t -> the picture whose drawing stands at t; None for a shot that does not live."""
    T, plain, end = set(), False, 1; (SHOTS, shot) not in LAID and LAID.append((SHOTS, shot))
    for p in SHOTS[shot]['people']:
        m = p.get('moves'); m = m() if callable(m) else m
        if getattr(m, 'times', None): T.update(m.times); end = max(end, max(m))
        elif m and len(m) > 1: plain = True; end = max(end, max(m))
    if not T: return None
    if V.SHEET:                                                                                                         # eyes, lids and brows go on while the body stands: a drawing of the face where one of them changes
        for w, d in SHOTS[shot].items():
            if isinstance(d, dict):
                for a, v in d.items():
                    if a in FACE and callable(v):
                        was = None
                        for t in range(1, end + 1):
                            x = _coarse(v(t)); T.update((t,) if t > 1 and x != was and not any(q in T for q in (t - 1, t + 1)) else ()); was = x if t in T or was is None else was
    T = sorted(T | (set(range(1, end + 1, 2)) if plain else set())); return lambda t: T[max(0, bisect.bisect_right(T, int(t) + 1) - 1)]


def enliven(name, SHOTS):
    """What moves is worked out when somebody asks for it, for everybody in the shot at once; what a face does goes on in its own time."""
    for (mod, shot, who), (moves, extra) in list(ACTS.items()):
        if mod != name or shot not in SHOTS: continue
        d = SHOTS[shot]; d['people'] = [{**{k: v for k, v in p.items() if k not in ('pose', 'spine', 'hips', 'head', 'shrug', 'left hand', 'right hand')}, 'moves': once((mod, shot, who), moves)} if p['who'] == who else p for p in d['people']]
        if extra: d[who] = dict(d.get(who, {}), **extra())
        if isinstance(d.get(who), dict): d[who] = {a: timed((mod, shot, who), a, v) for a, v in d[who].items()}
