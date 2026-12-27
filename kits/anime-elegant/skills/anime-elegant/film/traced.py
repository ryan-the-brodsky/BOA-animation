#!/usr/bin/env python3
"""traced.py: does this movement look drawn, or traced from a body that somebody has filmed? And is there a body at all under a whole figure that acts?

  traced.py ID ... | all      every body that moves in these shots, with its numbers, and every whole figure without a body; ends with 1 if one is refused
  traced.py rows ID [WHO]     the drawings one after another: picture, how long it stands, how far the next one lies, and what to do: HOLD this pose, take out that drawing
  check(id, T, used, ...)     the gate's question `traced`

DRAWN OR TRACED. The measure and its limits are those of the main plugin (scripts/gates/rotoscope.py, page systems/8-dance-stunt-fight-fall.md): a camera takes a picture of a body at equal distances of time, so the body never stands, and every step is as long as the one before.
Whoever draws goes from pose to pose: a pose stands, and the way to the next one is one or two wide gaps. Refused is a stretch of a second and a half without a pose that stands whose steps are all alike, and a turn like that of a figure on a turntable. A little less is a hint.
It reads the joints of the posable figure as one sees them on the picture, not lines or shadows. Whoever walks or runs through the room is never refused: steps are even by nature. On ones that is a hint, on twos it looks drawn. A body smaller than SMALL is background.

IS THERE A BODY? A whole figure that acts (down to the waist in the picture, TALL of its height or more, and it moves, or one of its hands does something) is posed on the posable figure and drawn over it: sleeve, shoulder and fold come from its rings. A flat drawing of such a figure is refused; joints that somebody has read off the figure and typed into it are no body.
Only the chest with an arm, or a drawing of which nobody has said who is in it, is a hint. Who is in a drawing says cast/who_is_in.json; whether a body was posed for it, coverage.py sees while it is painted.

Meant so? FILM/meant.json: {"traced 104 lady": "she walks in her sleep"}, also for a figure that is flat on purpose: a puppet, a shadow, a print."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import numpy as np
SMALL = 60                                                        # points of 1920 from the shoulders to the hips
GOES, STRAIGHT, FAST, ONES = .3, .9, 2.5, 18                     # somebody who walks or runs: metres a second through the room; the straight way through the way really gone (a dancer turns round and comes back); so fast it is a run on any way; so many drawings a second are "on ones"
TALL, BELOW, WAIST, DOWN = .25, 1.5, 3.3, 3.6                    # share of the height of the picture; heights of a face (hairline to chin) below its middle: from there on one sees a chest, a waist; a hand that is lower hangs, higher up it does something
HAND, BODY, BARE = .17, .75, .10                                 # where no face is in the picture: metres of a hand; so many metres of a body one has to see; share of skin in it: less body and more skin is a hand with its sleeve, taken near
R = where.general('gates/rotoscope')


# ---- the drawings of a posed body ------------------------------------------------------------------------------------------------------
def joints_of(b):
    """One posed body -> its joints in points of the frame, in lengths of its trunk; how many points that is; to where its shoulders are turned, in degrees round the upright; where in the room its hips are, in metres"""
    m = lambda *k: np.mean([b.J3[q] for q in k], 0); trunk = float(np.linalg.norm(m('left shoulder', 'right shoulder') - m('left hip', 'right hip'))) * b.m1; v = b.J3['left shoulder'] - b.J3['right shoulder']
    return np.array([b.J[k][:2] if k in b.J else (np.nan, np.nan) for k in R.JOINTS], float) / trunk, trunk, float(np.degrees(np.arctan2(v[1], v[0]))), tuple(map(float, m('left hip', 'right hip')[:2]))


class Notes(dict):
    """{who: {picture from 0: joints_of}}, written while a shot is filmed: whichever way a body is drawn, it has to be posed first. A drawing that is laid down a second time is the same drawing"""
    def on(s):
        import body; s.was, s.fresh = body.Body.__init__, []
        def init(b, *a, **k): s.was(b, *a, **k); s.fresh.append(b)
        body.Body.__init__ = init; return s
    def off(s): import body; body.Body.__init__ = s.was
    def see(s, p):
        """Everybody who was posed since the last look belongs to picture p. Of two bodies of the same person the one of this picture counts: another one was only measured"""
        import cut as M; same = M.STYLE.get('same', {}); near = {}
        for b in s.fresh:
            if hasattr(b, 'J'): w = same.get(b.who, b.who); near[w] = min((near.get(w, b), b), key=lambda b: abs(float(b.pic) - p - 1))
        for w, b in near.items(): s.setdefault(w, {})[p] = joints_of(b)
        s.fresh.clear()


def of_table(T):
    """The same without filming, for the posed shots on this table (posed.py): nothing is painted"""
    import posed, cut as M; N = Notes()
    for L in T.layers:
        if L['kind'] != 'figure' or L['who'] is not posed.draw: continue
        was = None
        for t in range(L['start'], min(L['end'], T.n)):
            pic = M._v(L['state']['pic'], t)
            if pic != was: [N.setdefault(w, {}).__setitem__(t, joints_of(b)) for w, b in posed.bodies(L['state']['shot'], pic).items()]; was = pic
    return N


def new(D):
    """Only the drawings on which a joint has really gone somewhere -> their pictures, joints, turns, places, and how large the body is"""
    K = sorted(D); keep = K[:1]
    for t in K[1:]:
        if np.nanmax(np.hypot(*(D[t][0] - D[keep[-1]][0]).T)) > .004: keep.append(t)
    return keep, np.array([D[t][0] for t in keep]), [D[t][2] for t in keep], [D[t][3] for t in keep], float(np.median([D[t][1] for t in K]))


def judge(T, X, n, yaw, place):
    """-> (2 traced, 1 near, 0 drawn, None: there is no such movement), numbers. As the main plugin does it, and nobody who walks or runs is refused"""
    w, o = R.judge(T, X, n, yaw); W = np.array(place, float)[o['first']:o['last'] + 1]; s = max(T[o['last']] - T[o['first']], 1) / 24; far, way = float(np.hypot(*(W[-1] - W[0]))), float(np.hypot(*np.diff(W, axis=0).T).sum())
    o['goes'] = way / s if way > 0 and (far >= STRAIGHT * way or way / s >= FAST) else 0.; o['rate'] = 24 * o['drawings'] / max(o['run'], 1); o['round'] = bool(o['turn'] and o['turn'][0] >= R.TURN and o['turn'][1] >= R.EVEN and not o['loop'])
    return (int(w == 2 and o['rate'] >= ONES) if w and o['goes'] >= GOES and not o['round'] else w), o


def words(o):
    if o['round']: return f"turns like a figure on a turntable: {o['turn'][0]:.0f} drawings for one turn, all steps alike ({o['turn'][1]:.2f}). Let two views stand, the face and the back or the partner, and give the way between them one to three drawings"
    if o['goes'] >= GOES: return f"walks or runs like somebody who was filmed: {o['rate']:.0f} drawings a second, every step as long as the one before ({o['even']:.2f}). On twos it has half the drawings and looks drawn"
    return f"moves like a body that somebody has filmed: for {o['run']:.0f} pictures no pose stands, and every step is as long as the one before ({o['even']:.2f}). Go from pose to pose: hold the turning points, take out the drawings half way (cel traced rows)"


def cure(T, X, o):
    """The cheapest repair: {drawing: 'hold' or 'out'} inside the longest stretch. Held is what the movement turns round at, one pose for about 14 pictures; out goes what lies nearest to the middle between two such poses"""
    a, z = o['first'], o['last']; far = lambda i, j: R.rms(X[j] - X[i]); turn = {k: -float(np.nansum((X[k] - X[k - 1]) * (X[k + 1] - X[k]))) / max(1e-9, far(k - 1, k) * far(k, k + 1)) for k in range(a + 1, z)}; keys = []
    for k in sorted(turn, key=lambda k: -turn[k]):
        if len(keys) < max(1, round(o['run'] / 14)) and all(abs(T[k] - T[q]) >= 10 for q in keys): keys.append(k)
    out, K = dict.fromkeys(keys, 'hold'), sorted({a, *keys, z})
    for p, q in zip(K, K[1:]):
        way = np.cumsum([0.] + [far(i, i + 1) for i in range(p, q)]); [out.setdefault(i, 'out') for i in sorted(range(p + 1, q), key=lambda i: abs(way[i - p] / max(way[-1], 1e-9) - .5))[:max(1, q - p - 3)]]
    return out


# ---- is there a body at all? -----------------------------------------------------------------------------------------------------------
def anew(T):
    """{number of the layer: on how many pictures it is drawn anew, faces left out}"""
    from moments import face; out = {}
    for i, L in enumerate(T.layers):
        if L['kind'] != 'figure': continue
        S = [str([(k, v) for k, v in sorted(T.state(L, t)[0].items()) if not face(k)]) for t in range(L['start'], min(L['end'], T.n))]; out[i] = sum(a != b for a, b in zip(S, S[1:]))
    return out


def figures(cam, t, T_, best, news):
    """Every person with an arm on picture t, for coverage.py, which paints it in names anyway. best: {(who, drawing): what is known about them so far}"""
    import coverage as C, cut as M; K, own, D = cam.names(t); N = C.L.N; rows = lambda m: np.nonzero(m)[0]
    for i, Q, src, A, got, hands, whole in D:
        if Q['kind'] != 'figure' or whole is None: continue
        name, st, of = C.source(Q); P = C.row(name, {a: M._v(v, t) for a, v in Q['state'].items()}, T_, of); bones = {getattr(b, 'who', '?') for b, _ in got}; head = C.portrait(cam, Q, src, A, t) if not bones else None
        P = P or ({'?': ['hand']} if P is None and not bones and head is None else {}); to, places = C.onto(cam, Q, src, A, t), C.placed(P); parts = C.shared(whole > 0, whole == N['skin'], places, to) if places else {}; armed = {a for a, p in P.items() if any(x.endswith(('hand', 'arm')) for x in p)}      # nobody has said who that is: a hint, never silence
        for who in sorted(armed | bones if len(bones) < len(armed) else bones):      # else: the same people under other names
            m, F = parts.get(who, (whole > 0, {})); seen = m & (own == i); ys = rows(seen)
            if not len(ys): continue
            face = rows(F['face']) if F.get('face') is not None and F['face'].any() else None; hand = [v for k, v in F.items() if k.endswith('hand') and v.any()] or ([m & (whole == N['skin'])] if not F and P.get(who) and not {'face', 'neck'} & set(P[who]) else []); low = float(ys.max()); chest = waist = whole_ = True; busy = None
            if head and len(P) == 1: chin, top = to(*head[2][0])[1], to(0, -98)[1]; chest, waist = low - chin >= 1.2 * (chin - top), low - chin >= 2 * (chin - top)      # a portrait: so many heads below the chin
            elif face is not None:
                high, mid = float(np.ptp(face) + 1), float(face.max() + face.min()) / 2; chest, waist = low - mid >= BELOW * high, low - mid >= WAIST * high; at = [float(rows(v).mean()) for v in hand]; busy = any(y - mid < DOWN * high for y in at) if at else None
            elif (size := max((max(np.ptp(np.nonzero(v)[0]), np.ptp(np.nonzero(v)[1])) + 1 for v in hand if v.any()), default=0)): whole_ = (max(np.ptp(ys), np.ptp(np.nonzero(seen)[1])) + 1) * HAND / size >= BODY; chest = whole_ or ((whole == N['skin']) & seen).sum() / seen.sum() < BARE
            d = dict(who=who, drawing=name, posed=who in bones, tall=round(float(np.ptp(ys) + 1) / cam.h, 2), chest=bool(chest), waist=bool(waist), busy=busy, sure=bool(who != '?' and whole_ and (who in parts or len(P) <= 1)), drawings=int(news.get(i, 0)), picture=t + 1, seconds=round((min(Q['end'], cam.T.n) - Q['start']) / M.FPS, 1)); was = best.get((who, name))
            best[who, name] = d if was is None else {**(d if d['tall'] > was['tall'] else was), 'posed': d['posed'] and was['posed'], **{k: d[k] or was[k] for k in ('busy', 'chest', 'waist')}}


def flat(F):
    """Of these the whole figures that act without a posed body -> [(figure, refused?)]"""
    return [(d, d['sure'] and d['waist'] and (d['drawings'] >= 3 or bool(d['busy']))) for d in F if not d['posed'] and d['chest'] and d['tall'] >= TALL]


# ---- the question ----------------------------------------------------------------------------------------------------------------------
def check(id, T=None, used=None, path=None, eyes=None):
    """asked: bodies that move for longer than a gesture, and every whole figure with an arm. eyes: gate.Eyes, whose `bodies` were noted while the shot was filmed"""
    import cut as M, coverage; T = T or M.table(id); F, H, asked, of = [], [], 0, set(); f = f'{FILM}/out/gate/parts/{id}-coverage.json'; seen = lambda: (json.load(open(f)) if os.path.exists(f) else {}).get('figures')
    for who, D in (eyes.bodies if eyes is not None else of_table(T)).items():
        t, X, yaw, place, size = new(D); of.add(who); asked += 1
        if size < SMALL or len(t) < R.DRAWINGS: continue
        w, o = judge(t, X, T.n, yaw, place); w and (F if w == 2 else H).append(dict(who=who, what=words(o), real=f'at most {R.RUN} pictures without a pose that stands, or steps of .24 to .63', picture=int(t[o['first']]) + 1, pictures=int(o['run'])))
    if seen() is None: coverage.check(id)                       # an answer from before this question
    G = seen()
    if G is None: F.append(dict(who='?', what='nobody could look whether a posed body lies under the figures', real='', picture=1, pictures=T.n)); G = []
    for d, no in flat(G): (F if no else H).append(dict(who=d['who'], what=f"{'acts' if d['drawings'] >= 3 or d['busy'] else 'stands there'} as a whole figure ({100 * d['tall']:.0f} % of the height of the picture), and no posed body lies under the drawing {d['drawing']}. Pose the key poses (posed.py) and let the kit dress them", real='', picture=d['picture'], pictures=int(24 * d['seconds'])))
    return {'pass': (not F) if asked or G or F else None, 'limit': [R.RUN, R.EVEN, TALL], 'asked': asked + len(G), 'of': sorted(of), 'found': F, 'near': H}


def rows(id, only=None):
    import cut as M; T = M.table(id)
    for who, D in of_table(T).items():
        t, X, yaw, place, _ = new(D)
        if only and who != only or len(t) < 4: continue
        w, o = judge(t, X, T.n, yaw, place); C = cure(t, X, o) if w else {}; hold = np.diff(np.r_[t, T.n]); print(f"{id} {who}: {len(t)} drawings; the longest stretch without a pose that stands: {o['run']:.0f} pictures, even {o['even']:.2f}: {('drawn', 'near', 'LOOKS TRACED')[w or 0]}")
        for i, p in enumerate(t): print(f"   picture {p + 1:4d}  {hold[i]:3d} long  then {R.rms(X[i + 1] - X[i]) if i < len(t) - 1 else 0:5.2f}  {dict(hold='HOLD this one, 5 pictures or more', out='take out').get(C.get(i), '')}")


if __name__ == '__main__':
    import cut as M; M.load(); A = sys.argv[1:]; bad = 0
    if not A: sys.exit(print(__doc__) or 2)
    if A[0] == 'rows': sys.exit(rows(*A[1:3]))
    for i in M.ORDER if A == ['all'] else A:
        q = check(i); bad += q['pass'] is False; print(i, {None: 'nothing to ask', True: 'passes', False: 'REFUSED'}[q['pass']], *q['of'], *[f"\n     {'' if w in q['found'] else 'a hint: '}{w['who']} {w['what']} (picture {w['picture']})" for w in q['found'] + q['near']])
    sys.exit(bool(bad))
