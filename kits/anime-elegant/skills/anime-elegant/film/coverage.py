#!/usr/bin/env python3
"""coverage.py: nothing to ask is not passed. A camera that draws in names instead of colours (labels.py) shows where skin is on the finished picture. Whatever is no face, neck, arm or hand that some question can look at is an unasked
piece, and a shot with one does not pass. (In one film a hand on the back of a chair passed every ruler, because nobody had said that it is a hand.)

  coverage.py ID ... | all [at=40,80] [-v]       asks these shots, writes FILM/out/gate/parts/ID-coverage.json for each, ends with 1 if one has an unasked piece
  coverage.py sheet OUT.jpg ID:PIC ...           the picture in names, a frame round every piece: green asked, orange named by its author and asked by nobody yet, red known to nobody
  coverage.py numbers OUT.jpg ID:PIC ...         every piece of skin of the whole drawings gets a number, and its place in the units of the drawing: for whoever fills the table
  coverage.py missing                            which drawings of this film nobody has said anything about yet, with one shot and picture each (out of the gate's answers)
  coverage.py proof                              a hand on a chair must be refused, posed bodies and a portrait with a measured neck must pass

How a piece is known:
  asked     a posed body knows every joint (joints, limbs, hands, gestures), and gate.py holds this against what these questions have really measured; a portrait says in its M where chin and eyes are, and its neck counts only if neckfit.py can measure it; the checkers of the line have looked at it (looked.json, written by hand_over.py)
  named     its author says who it is, in FILM/cast/who_is_in.json. A name is not yet a question: it stays unasked until somebody has looked. Only a face is known by its name alone, as in a portrait; it is a hint (`near`), because no question of this gate looks at faces
  unknown   nobody has said whose skin that is. A drawing that is not in the table is refused, not skipped

FILM/cast/who_is_in.json, one row for a drawing that is neither a portrait nor a posed body:
  {"tea_table": {"lady": ["right hand"]},                        the file cast/tea_table.py, or the function that C.figure got; hand('fist') and V('river') by these words
   "tea_table cup=0": {},                                        the same drawing in one state: nobody is in it
   "crowd": {"tim": {"face": [-210, 40], "right hand": [-180, 96]}, "guest": {"face": [220, 44]}}}      several people: a place for each part, in units of the drawing (coverage.py numbers says them)
Every hand reports itself: all of them are made with hands.Hand, handwork.draw or grasp.draw, and these are listened to while they draw. Without that a finger on the lips was a piece of the face."""
import json, math, os, re, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np, skia
import labels as L
SMALL = 50 * 50                                                 # points of a picture 1920 wide: a smaller piece of skin is a thumbnail in the film as well
SIZE = .5                                                       # the pictures are drawn in half size: such a piece still has 25 x 25 points
GROW = 1.35                                                     # so much thicker than the bones say a limb may be painted, with its glove and its line
SUFFIX = {'34': '', 'front': '_front', 'side': '_side', 'back': '_back'}
LIGHTS = {'candle', 'fade', 'flat', 'lettering', 'G'}             # what lies on top and is light, sparks, letters: nobody's skin


def table():
    """The rows of all folders from which this film takes drawings, each table beside the drawings of which it speaks (several films may share one cast: style.json, "folders"); the film's own row wins"""
    T = {}; [T.update(json.load(open(f, encoding='utf-8'))) for d in reversed(where.FOLDERS) if os.path.exists(f := d + '/who_is_in.json')]; return T


def row(name, state=None, T=None, of=None):
    """What its author says about a drawing: {who: [parts]}; None: it does not stand in the table. "a_crowd one=guest" holds for this state only, "a_carriage roll" as soon as the scene names this state at all. 'of': the person whom the scene names."""
    T = table() if T is None else T; st = [(k, v) for k, v in (state or {}).items() if v is not None]
    r = next((T[k] for k in (*[f'{name} {k}={v}' for k, v in st if isinstance(v, (str, int))], *[f'{name} {k}' for k, _ in st], name) if k in T), None)      # {} is an answer: nobody is in it
    return r if r is None or of is None else {(of if k == 'of' else k): v for k, v in r.items()}


# ---- the camera that draws in names -------------------------------------------------------------------------------------------
class Watch:
    """Which posed bodies and which hands are drawn, and where on the canvas: the programs are asked while they draw, nothing is guessed. A body may be drawn smaller, turned over or moved: the canvas says it at the moment when its head or one of its limbs is laid down."""
    def __enter__(s):
        import body, cut as M, hands as HA, handwork as HW, grasp as GR; s.M, s.B, s.H, s.got, s.hands, s.canvas, s.deep, me = M, body.Body, HA.Hand, {}, [], None, 0, s; s.old = s.B.head, s.B.ring, M.paint_figure, HA.Hand.__enter__, cv2.imwrite, np.save, np.savez_compressed; s.swapped = []
        six = lambda m: tuple(round(x, 3) for x in (m.getScaleX(), m.getSkewX(), m.getTranslateX(), m.getSkewY(), m.getScaleY(), m.getTranslateY()))
        def say(b, c, k):
            q = me.got.setdefault(id(b), (b, {}))[1]
            if c is not None: v = six(c.getTotalMatrix()); q[v] = q.get(v, 0) + k
        def head(b, c, *a, **k): say(b, c, 1000); return me.old[0](b, c, *a, **k)
        def ring(b, *a, **k): say(b, me.canvas, 1); return me.old[1](b, *a, **k)
        def paint(c, *a, **k): me.canvas = c; return me.old[2](c, *a, **k)
        def enter(h): me.old[3](h); me.deep or me.hands.append(six(h.c.getTotalMatrix())); return h
        def kit(draw):
            def f(c, P, pose='', at=(0, 0), size=1., turn=0., flip=False, limb=None, *a, **k):
                if not me.deep: c.save(); c.translate(float(at[0]), float(at[1])); c.rotate(float(turn)); c.scale(-size if flip else size, size); me.hands.append(six(c.getTotalMatrix())); c.restore()
                me.deep += 1
                try: return draw(c, P, pose, at, size, turn, flip, limb, *a, **k)
                finally: me.deep -= 1
            return f
        for old in (HW.draw, GR.draw):
            new = kit(old)
            for m in list(sys.modules.values()):
                if (getattr(m, '__file__', None) or '').startswith(tuple(where.FOLDERS)): [(setattr(m, n, new), s.swapped.append((m, n, old))) for n, f in list(vars(m).items()) if f is old]
        s.B.head, s.B.ring, M.paint_figure, HA.Hand.__enter__ = head, ring, paint, enter; no = lambda *a, **k: False; cv2.imwrite = np.save = np.savez_compressed = no      # nothing that was drawn in names may be kept on the disk: a painted room would stay red for the whole film
        return s
    def __exit__(s, *a): s.B.head, s.B.ring, s.M.paint_figure, s.H.__enter__, cv2.imwrite, np.save, np.savez_compressed = s.old; [setattr(m, n, f) for m, n, f in s.swapped]; s.canvas = None
    def take(s):
        """What was drawn since the last time. A body that was only built to measure something (where was she in the first picture?) is the same person in the same place: the one that was painted counts."""
        G, h = sorted(((b, q) for b, q in s.got.values()), key=lambda g: -sum(g[1].values())), s.hands; s.got, s.hands, out = {}, [], []
        for b, q in G:
            if not hasattr(b, 'who') or not hasattr(b, 'J') or not any(getattr(o, 'who', None) == b.who and far(o.J['neck'], b.J['neck']) < .5 * far(b.foot, b.top) for o, _ in out): out.append((b, max(q, key=q.get) if q else None))
        return out, h


def closure(f, deep=1):
    """What a function of the scene has been told: {'name': 'rules', 'k': {'n': 3}, ...}, also when it has handed that on to a function of its own (a miniature is painted by its `make`)"""
    c = getattr(f, '__closure__', None) or (); out = {}
    for n, x in zip(getattr(getattr(f, '__code__', None), 'co_freevars', ()), c):
        try: out[n] = x.cell_contents
        except ValueError: continue
        if deep and callable(out[n]) and getattr(out[n], '__closure__', None): out = {**closure(out[n], deep - 1), **out}
    return out


def source(Q):
    """-> (name, state, of): which drawing is this layer? 'lady_front', "hand('fist')", "V('letter')", 'cup_on_a_table'"""
    import cut as M; w = Q.get('who')
    if isinstance(w, str): return w + SUFFIX.get(Q['view'], '_' + Q['view']), {}, None
    f = w if w is not None else Q.get('src'); q = getattr(f, '__qualname__', '') or type(f).__name__; top = q.split('.<locals>')[0]; c = closure(f)
    if top == 'V': return f"V('{c.get('name')}')", {k: M._v(v, 0) for k, v in (c.get('k') or {}).items()}, None
    if top == 'hand': return f"hand('{getattr(f, '__name__', '?')}')", {}, c.get('of')
    return top, {}, c.get('who') if isinstance(c.get('who'), str) else None


def camera(T, watch):
    import cut as M
    C3 = np.array([[int(L.CODE[k][j:j + 2], 16) for j in (5, 3, 1)] for k in L.KIND], np.int16)

    def exact(a, tol=3):
        """A sheet that somebody else has painted: only what has exactly the colour of a name is that. 255: something else lies there."""
        out = np.where(a[..., 3] > 127, 255, 0).astype(np.uint8); q = a[..., :3].astype(np.int16)
        for i in range(1, len(L.KIND)): out[(np.abs(q - C3[i]).max(2) <= tol) & (a[..., 3] > 250)] = i
        return out

    class Names(M.Camera):
        def __init__(s): super().__init__(T, SIZE); s.mine, s.maps, s.last_ = {}, {}, None

        def map(s, Q, t):
            """(map of the names, how many times larger it was drawn, the posed bodies and the hands in it) of one layer"""
            fig = Q['kind'] == 'figure'; Q = s.mine.setdefault(id(Q), dict(Q, rim=False, blur=0) if fig else Q); watch.take(); k, (im, src) = (super().figure if fig else super().picture)(Q, t)
            if k not in s.maps: a = im.toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType); s.maps[k] = L.read(a) if fig else exact(a), src, watch.take()
            return s.maps[k], Q

        def names(s, t):
            """-> (what is where, which layer lies on top there, [(its number, layer, how much larger it was drawn, its way into the picture, bodies, hands, its own map before anything lies over it)])"""
            if s.last_ and s.last_[0] == t: return s.last_[1]
            z, x, y, r = s.cam(t); K, own, out = np.zeros((s.h, s.w), np.uint8), np.full((s.h, s.w), -1, np.int16), []
            for i, Q in enumerate(T.layers):
                fig, kind = Q['kind'] == 'figure', source(Q)[0]
                if not Q['start'] <= t < Q['end'] or float(M._v(Q.get('alpha', 1.), t)) < .5 or not fig and (Q.get('mode', 'over') in ('mul', 'screen', 'add') or Q['kind'] == 'over' and kind in LIGHTS): continue
                if Q['kind'] == 'ground' and (kind in ('ndarray', 'G', 'earlier') or kind.startswith('V(')): K[:], own[:] = 255, i; out.append((i, Q, 1., None, [], [], None)); continue      # a painted room, a pattern, a world, a piece of an older film: it covers everything, and its people cannot be read out of the palette
                (m, src, (bodies, hands)), Q = s.map(Q, t); at = tuple(p + q for p, q in zip(M._v(Q.get('move', (0, 0)), t), s.region(Q))) if fig else M._v(Q['at'], t); size = Q.get('size', 1.)
                if fig and callable(Q['scale']): size = s.grown(Q, t)[1]; at = tuple(m_ + a + (o - a) * size for m_, a, o in zip(M._v(Q.get('move', (0, 0)), t), Q['at'], s.region(Q)))
                q = s.matrix(z, x, y, r, Q['depth'], src, at, size); A = np.float64([[q.getScaleX(), q.getSkewX(), q.getTranslateX()], [q.getSkewY(), q.getScaleY(), q.getTranslateY()]])
                w = cv2.warpAffine(m, A.astype(np.float32), (s.w, s.h), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE if Q['kind'] == 'ground' else cv2.BORDER_CONSTANT); on = w > 0; K[on] = w[on]; own[on] = i; out.append((i, Q, src, A, bodies, hands, w))
            s.last_ = t, (K, own, out); return K, own, out
    return Names()


# ---- what is known about a place ----------------------------------------------------------------------------------------------
def far(a, b): return float(np.hypot(a[0] - b[0], a[1] - b[1]))
def through(A, m): return lambda p: A @ np.array([m[0] * p[0] + m[1] * p[1] + m[2], m[3] * p[0] + m[4] * p[1] + m[5], 1.])


def onto(cam, Q, src, A, t):
    """A point in the units of a figure -> the picture"""
    x0, y0 = cam.region(Q)[:2]; big = cam.grown(Q, t)[0]; f = -big if Q['flip'] else big; return lambda x, y: A @ np.array([(x * f + Q['at'][0] - x0) * src, (y * big + Q['at'][1] - y0) * src, 1.])


def bodies_on(cam, Q, src, A, t, got):
    """[(who, part, two ends, half width)] of the posed bodies of a layer, in points of the small picture"""
    out = []; to = onto(cam, Q, src, A, t)
    for b, m in got:
        at = through(A, m) if m is not None else lambda p, b=b: to((1920 - p[0] if b.mirror else p[0]) - 960, p[1] - 540)
        try: J, who = b.J, b.who
        except AttributeError: continue
        k = far(at((0, 0)), at((100, 0))) / 100; metre = lambda n: k * float(b.metre(b.J3[n]))
        a, z = at(b.foot), at(b.top); out.append((who, 'face', (a, z), .56 * far(a, z)))
        s, n = [at(J[f'{x} shoulder']) for x in ('left', 'right')], at(J['neck']); r = metre('neck'); out += [(who, 'neck', (at(J['spine top']), a), .13 * r), (who, 'neck', (n, at(J['spine middle'])), .19 * r), (who, 'neck', (s[0], s[1]), .11 * r)]
        for x in ('left', 'right'):
            P = [at(J[f'{x} {j}']) for j in ('shoulder', 'elbow', 'wrist')]; r = metre(f'{x} wrist'); tip = at(J.get(f'{x} middle 3', J[f'{x} wrist'])); out += [(who, f'{x} arm', (P[0], P[1]), .075 * metre(f'{x} elbow') * GROW), (who, f'{x} arm', (P[1], P[2]), .062 * r * GROW), (who, f'{x} hand', (P[2], tip), .085 * r * GROW)]
    return sorted(out, key=lambda p: ('hand' not in p[1], 'arm' not in p[1], p[1] != 'face'))      # an arm that hangs beside the neck is an arm


def portrait(cam, Q, src, A, t):
    """Where face and neck of a portrait lie, from its own M: (mask of the head, mask of the neck, its measures), or None: this drawing does not say it"""
    import neckfit as NF
    if not isinstance(Q.get('who'), str): return None
    try: h = NF.head(Q['who'], Q['view'])
    except (ImportError, AttributeError): return None
    if h is None: return None
    c, e, E, man = h; to = onto(cam, Q, src, A, t); poly = lambda P: cv2.fillPoly(np.zeros((cam.h, cam.w), np.uint8), [np.round([to(*p) for p in P]).astype(np.int32)], 1) > 0; v = Q['view']
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False); disc = [(c[0] * .35 + 8 + 140 * np.cos(q), 14 + 146 * np.sin(q)) for q in a]; g = .16 * E                  # the whole head with its ears, tilted by a few degrees too
    jaw = [(c[0] - 1.1 * E, c[1] + g), (c[0] + .1 * E, c[1] + g), (c[0] + 1.25 * E, c[1] - .45 * E + g)] if v == '34' else [(c[0] - 1.3 * E, c[1] - .5 * E + g), (c[0] - .35 * E, c[1] + g), (c[0] + .35 * E, c[1] + g), (c[0] + 1.3 * E, c[1] - .5 * E + g)] if v == 'front' else [(c[0] - .8 * E, c[1] + g), (c[0] + .2 * E, c[1] + g), (c[0] + 1.6 * E, c[1] - .5 * E + g)]
    below = poly(jaw + [(jaw[-1][0] + .5 * E, c[1] + 1.7 * E), (jaw[0][0] - .4 * E, c[1] + 1.7 * E)]); return poly(disc) & ~below, below, h


NECKS = {}
def neck_is_asked(who, view, state):
    """Can neckfit.py measure this neck in this dress? (True or False, the reason)"""
    import neckfit as NF
    st = tuple(sorted((k, round(v, 2) if isinstance(v, float) else v) for k, v in state.items() if k not in NF.ACT and isinstance(v, (int, float, str, bool)))); k = who, view, st
    if k not in NECKS:
        try: q, why = NF.measure(who, view, **dict(st))
        except Exception as x: q, why = None, f'{type(x).__name__}: {str(x)[:80]}'
        NECKS[k] = (not why, why or '')
    return NECKS[k]


def shared(on, skin, places, to):
    """A drawing with several people: which of its points belong to whom? Every named face, neck and hand has a place in the table; the pieces of skin go to the places so that all ways together are shortest (they walk, but they do not change places),
    a piece that several share is divided between them, and everything else (hair, cloth) goes to the nearest of them. -> {who: (his points, {part: its points})}"""
    from scipy.optimize import linear_sum_assignment
    keys = [(a, p) for a, P in places.items() for p in P]; at = np.array([to(*places[a][p][:2]) for a, p in keys]); n, lab = cv2.connectedComponents(cv2.dilate(skin.astype(np.uint8), np.ones((3, 3), np.uint8))); B = [(q, np.argwhere(q)[:, ::-1]) for q in ((lab == i) & skin for i in range(1, n)) if q.sum() > 25]; out = {}
    if not B: return {}
    most = max(len(xy) for _, xy in B); B = [b for b in B if len(b[1]) > .02 * most]      # a button in the colour of skin is no hand
    near = np.array([[float(np.hypot(*(xy - a).T).min()) for _, xy in B] for a in at]); mid = np.array([[float(np.hypot(*(np.median(xy, 0) - a))) for _, xy in B] for a in at]); home = {}
    inside = near < 3                                           # the place lies in a piece of skin: that is it, also when two share it
    for k in range(len(keys)):
        if inside[k].any(): home[k] = int(np.argmin(near[k]))
    free, left = [k for k in range(len(keys)) if k not in home], [j for j in range(len(B)) if j not in home.values()]
    if free and left: a, b = linear_sum_assignment(mid[np.ix_(free, left)]); home.update({free[x]: left[y] for x, y in zip(a, b)})
    for k in free:                                              # does it lie much nearer to a piece that somebody else has already? Then two hands touch there
        j = int(np.argmin(near[k]))
        if k not in home or near[k][j] < .5 * near[k][home[k]]: home[k] = j
    size = [1.7 if p == 'face' else 1. for _, p in keys]; own_ = np.full(on.shape, -1, np.int16)
    for j, (q, xy) in enumerate(B):
        K = [k for k, v in home.items() if v == j]
        if not K: continue
        c = {k: at[k] if inside[k].any() else np.median(xy, 0) for k in K}; d = np.stack([np.hypot(*(xy - c[k]).T) / size[k] for k in K]); own_[xy[:, 1], xy[:, 0]] = np.array(K)[d.argmin(0)]
    got = sorted({int(k) for k in np.unique(own_) if k >= 0})
    if not got: return {}
    D = np.stack([cv2.distanceTransform((own_ != k).astype(np.uint8), cv2.DIST_L2, 5) for k in got]); whose = np.array(got)[D.argmin(0)]
    for k in got:
        a, p = keys[k]; r = out.setdefault(a, (np.zeros(on.shape, bool), {})); r[0][on & (whose == k)] = True; r[1][p] = own_ == k
    return out


def placed(w): return {a: p for a, p in (w or {}).items() if isinstance(p, dict)}
def said(w, only=None): return ', '.join(w), ' or '.join(dict.fromkeys(p for P in w.values() for p in P if only is None or only in p))


# ---- one picture, one shot ----------------------------------------------------------------------------------------------------
def pieces(cam, t, neckfit=True, T_=None):
    """Every piece of skin of picture t: [{'who', 'part', 'box' in points of a picture 1920 wide, 'area', 'state': 'asked' | 'named' | 'unknown' | 'small', 'by', 'drawing'}], and the picture in names"""
    import cut as M; T_ = table() if T_ is None else T_; K, own, D = cam.names(t); skin = K == L.N['skin']; out = []; k = 1 / SIZE; nobody = 'nobody has said whose it is (FILM/cast/who_is_in.json)'
    def add(m, who, part, state, by, name):
        m = m.astype(np.uint8); n, lab = cv2.connectedComponents(cv2.dilate(m, np.ones((9, 9), np.uint8))); got = 0                                                  # fingers with a line between them are one hand
        for i in range(1, n):
            q = (lab == i) & (m > 0); a = int(q.sum() * k * k)
            if a >= SMALL: ys, xs = np.nonzero(q); got += 1; out.append(dict(who=who, part=part, box=[int(v * k) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)], area=a, state=state, by=by, drawing=name))
        return got
    for i, Q, src, A, got, hands, whole in D:
        name, st, of = source(Q); mine = skin & (own == i)
        if Q['kind'] != 'figure':
            if name.startswith('V('):                           # a painted world has colours of its own: nobody can read its people out of the palette, so its author has to say who is in it
                w = row(name, st, T_)
                if w is None: out.append(dict(who='?', part='the whole picture', box=[0, 0, 1920, 1080], area=1920 * 1080, state='unknown', by='nobody has said who is in it (FILM/cast/who_is_in.json)', drawing=name))
                else: out += [dict(who=a, part=p, box=None, area=None, state='named', by='who_is_in.json', drawing=name) for a, P in w.items() for p in P]
            elif mine.any() and hasattr(Q['src'], 'portrait'):  # a miniature: the neck of this portrait has a ruler, its face has none
                ok, why = neck_is_asked(*Q['src'].portrait); add(mine, Q['src'].portrait[0], 'face and neck', 'asked' if ok else 'unknown', 'neckfit' if ok else f'no question about this neck: {why}', name)
            elif mine.any(): w = row(name, {}, T_, of); add(mine, *(('?', 'a piece of skin', 'unknown', nobody) if w is None else (*said(w), 'named', 'who_is_in.json')), name)
            continue
        st = {a: M._v(v, t) for a, v in Q['state'].items()}; left = mine.copy(); w = row(name, st, T_, of); posed = bodies_on(cam, Q, src, A, t, got) if got and mine.any() else []; big = 0
        if (P := placed(w)) and mine.any():                    # its author has said where everybody's face and hands are
            for who, (_, F) in shared(whole > 0, whole == L.N['skin'], P, onto(cam, Q, src, A, t)).items():
                for part, m in F.items():
                    q = left & m; n = add(q, who, part, 'named', 'who_is_in.json', name) if q.any() else 0; big += max(n, 0); left &= ~m
                    if not n and q.sum() * k * k > 400: ys, xs = np.nonzero(q); big += 1; out.append(dict(who=who, part=part, box=[int(v * k) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)], area=int(q.sum() * k * k), state='small', by='too small for this question', drawing=name))
        def under(P): m = np.zeros(left.shape, np.uint8); a, z, r = P; p = lambda v: tuple(int(np.clip(x, -4000, 4000)) for x in v); cv2.line(m, p(a), p(z), 1, max(1, int(2 * r))); return m > 0
        for h in hands if mine.any() and not P else ():         # the kit says: here I draw a hand
            to = through(A, h); a, z = to((0, 10)), to((0, -130)); r = .42 * far(a, z)
            if any(p.endswith(('hand', 'arm')) and min(far(a, e[0]), far(a, e[1]), far(z, e[1])) < 1.6 * r + d for _, p, e, d in posed): continue                      # it hangs on a posed arm
            q = left & under((a, z, r))
            if q.any(): big += add(q, *(('?', 'a hand', 'unknown', nobody) if w is None or not said(w, 'hand')[1] else (*said({x: P for x, P in w.items() if any('hand' in p for p in P)}, 'hand'), 'named', 'who_is_in.json')), name); left &= ~q
        h = portrait(cam, Q, src, A, t) if mine.any() and not any('face' in p for p in P.values()) else None      # a head that lies somewhere in a whole drawing is not where its M would have it
        if h:
            face, neck, _ = h; big += add(left & face, Q['who'], 'face', 'asked', 'its M', name); left &= ~face; q = left & neck
            if q.any():
                ok, why = neck_is_asked(Q['who'], Q['view'], st) if neckfit else (False, 'the neck ruler for portraits was not there')
                n, lab = cv2.connectedComponents(cv2.dilate(q.astype(np.uint8), np.ones((5, 5), np.uint8))); top = np.argwhere(q)[:, 0].min(); near = {int(v) for v in np.unique(lab[max(0, top - 2):top + 12][q[max(0, top - 2):top + 12]]) if v}      # what hangs together with the skin right under the jaw. A hand before the breast does not
                m = q & np.isin(lab, list(near)); big += add(m, Q['who'], 'neck', 'asked' if ok else 'unknown', 'neckfit' if ok else f'no question about this neck: {why}', name); left &= ~m
        for who, part, e, r in posed:
            q = left & under((*e, r))
            if q.any(): big += add(q, who, part, 'asked', 'the posed body', name); left &= ~q
        if left.any(): big += add(left, *(('?', 'a piece of skin', 'unknown', nobody) if w is None or not said(w)[1] else (*said(w), 'named', 'who_is_in.json')), name)
        if not big and not h and not posed:                     # a whole drawing, and nobody in it is large enough: that is an answer only if its author has said who they are
            if w is None: out.append(dict(who='?', part='somebody or nobody', box=None, area=None, state='unknown', by=nobody, drawing=name))
            elif said(w)[1]: out.append(dict(who=said(w)[0], part=said(w)[1], box=None, area=None, state='small', by='too small for this question', drawing=name))
    return out, K


def looked(id):
    """The names of what somebody has looked at in this shot as it is drawn now: {"lady right hand"}. FILM/looked.json is written by hand_over.py as soon as the checkers of the line have answered, and by gate.py eye; a drawing that has changed since is open again."""
    import hand_over; hand_over.took_new(); f = f'{FILM}/looked.json'; L = json.load(open(f, encoding='utf-8')).get(str(id), {}) if os.path.exists(f) else {}
    return {k for k, v in L.items() if (v[0] if isinstance(v, list) else v) == stamp(id)} if L else set()


def stamp(id):
    """The number of the drawing that this shot shows now (cut.drawing)"""
    import cut as M; return M.drawing(id)


DRAWN = []                                                      # has this program drawn a shot already? Then twice.py cannot be asked any more
def shot(id, pics=None, neckfit=True, T=None):
    """-> the answer of this question for one shot. Only in a process that never films."""
    import cut as M, holes, moments, traced, twice, upright; doubled = {} if DRAWN else dict(twice=twice.look(T or M.table(id))); DRAWN.append(id); worst, asked, small, sure, T_, seen, F_, holed, heads = {}, 0, {}, {}, table(), looked(id) if T is None else set(), {}, dict(asked=0, at={}), upright.begin()
    with Watch() as w, L.named():
        T = T or M.table(id); pics = pics or moments.of(T); cam = camera(T, w); news = traced.anew(T)
        for t in pics:
            traced.figures(cam, t, T_, F_, news); holes.see(cam, t, holed); upright.see(cam, t, heads)      # is there a posed body under whoever acts, does the room show through somebody, and where are the heads? The questions `traced`, `holes`, `collars` and `facelight` read it
            for p in pieces(cam, t, neckfit, T_)[0]:
                k = p['drawing'], p['who'], p['part']
                if p['state'] == 'named' and p['part'] == 'face': p = dict(p, state='face')
                if p['state'] == 'asked' or p['state'] == 'named' and all(f'{a} {b}' in seen for a in p['who'].split(', ') for b in p['part'].split(' or ') if b in (row(p['drawing'], T=T_) or {a: [b]}).get(a, [b])): asked += 1; sure.setdefault((p['who'], p['part'], p['by']), t + 1); continue
                q = (small if p['state'] in ('small', 'face') else worst).setdefault(k, dict(p, picture=t + 1, pictures=0)); q['pictures'] += 1
                if (p['area'] or 0) > (q['area'] or 0): q.update(p, picture=t + 1)
    words = lambda q: f"{q['part']} in the drawing {q['drawing']}" + (f", {q['box'][2] - q['box'][0]} x {q['box'][3] - q['box'][1]} points at {q['box'][0]}, {q['box'][1]}" if q['box'] else '') + (': its author has named it, and nobody has looked at it yet' if q['state'] == 'named' else ': too small here for this question' if q['state'] == 'small' else ': known by name like the face of a portrait; no question of this gate looks at faces' if q['state'] == 'face' else f": {q['by']}")
    F = [dict(who=q['who'], what=words(q), real='', **{k: q[k] for k in ('picture', 'box', 'drawing', 'part', 'state')}) for q in worst.values()]; N = [dict(who=q['who'], what=words(q), real='', **{k: q[k] for k in ('picture', 'box', 'drawing', 'part', 'state')}) for q in small.values()]
    return {'pass': not F if asked or F else None, 'limit': SMALL, 'asked': asked, 'found': sorted(F, key=lambda f: (f['state'] != 'unknown', f['drawing'])), 'near': N, 'pictures': [t + 1 for t in pics], 'pieces': [[*k, t] for k, t in sure.items()], 'figures': list(F_.values()), 'holes': holed, 'heads': heads, **doubled, 'rulers': dict(figures=traced.RULER, holes=holes.RULER, twice=twice.RULER, heads=upright.RULER)}


def failed(words): return {'pass': False, 'limit': SMALL, 'asked': 0, 'found': [dict(who='?', what='nobody could look for skin here: ' + words, real='', picture=1, box=None, drawing='?', part='?', state='unknown')], 'near': []}


def check(id, neckfit=True):
    """For gate.py: asks in a process of its own and returns the answer."""
    r = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), str(id), *([] if neckfit else ['noneck'])], capture_output=True, text=True); f = f'{FILM}/out/gate/parts/{id}-coverage.json'
    return failed((r.stderr.strip().splitlines() or ['?'])[-1][:200]) if r.returncode > 1 or not os.path.exists(f) else {k: v for k, v in json.load(open(f)).items() if k != 'heads'}      # the maps of the heads stay in the file (upright.of)


def noted(id, what, ruler):
    """What was noted here for another question while these pictures were painted: `figures` for traced.py, `holes` for holes.py, `twice` for twice.py, `heads` for upright.py. If nobody has asked it yet, or with a duller ruler than this one, it is asked now. None: nobody could"""
    f = f'{FILM}/out/gate/parts/{id}-coverage.json'; read = lambda: json.load(open(f)) if os.path.exists(f) else {}; d = read()
    if what not in d or d.get('rulers', {}).get(what, 1) < ruler: check(id); d = read()
    return d.get(what)


# ---- to look at ---------------------------------------------------------------------------------------------------------------
def sheet(out, A):
    import cut as M; I = []; P = np.vstack([L.PAINT, np.zeros((245, 3), np.uint8)]); P[255] = (30, 30, 30); col = dict(asked=(80, 220, 80), named=(40, 170, 255), unknown=(60, 60, 255))
    for a in A:
        id, _, t = a.partition(':')
        with Watch() as w, L.named(): T = M.table(id); t = min(int(t or T.n // 2), T.n - 1); got, K = pieces(camera(T, w), t)
        im = P[K][..., ::-1].copy()
        for p in got:
            if p['box']: b = [int(v * SIZE) for v in p['box']]; cv2.rectangle(im, tuple(b[:2]), tuple(b[2:]), col[p['state']], 2); cv2.putText(im, f"{p['who']} {p['part']}"[:44], (max(2, b[0] + 3), max(14, b[1] + 15)), 0, .45, col[p['state']], 1, cv2.LINE_AA)
        cv2.putText(im, f'{id}:{t}', (8, 26), 0, .8, (255, 255, 255), 2, cv2.LINE_AA); I.append(im); print(id, t, [(p['state'], p['who'], p['part'], p['box'], p['drawing']) for p in got], flush=True)
    k = min(2, len(I)); I += [I[0] * 0] * (-len(I) % k); cv2.imwrite(out, np.vstack([np.hstack(I[i:i + k]) for i in range(0, len(I), k)]), [1, 88]); print(out)


def blobs(cam, Q, src, A, t, w, least=60):
    """The pieces of skin of a whole drawing before anything lies over it: [(place in the units of the drawing, area, mask)], the largest first. Fingers with a line between them are one hand."""
    m = (w == L.N['skin']).astype(np.uint8); n, lab = cv2.connectedComponents(cv2.dilate(m, np.ones((3, 3), np.uint8))); to = onto(cam, Q, src, A, t); o, x, y = to(0, 0), to(1, 0), to(0, 1); R = np.linalg.inv(np.array([[x[0] - o[0], y[0] - o[0]], [x[1] - o[1], y[1] - o[1]]])); out = []
    for i in range(1, n):
        q = (lab == i) & (m > 0); a = int(q.sum())
        if a >= least: ys, xs = np.nonzero(q); c = np.array([xs.mean(), ys.mean()]); j = int(np.hypot(xs - c[0], ys - c[1]).argmin()); u = R @ (np.array([xs[j], ys[j]]) - o); out.append(([round(float(u[0]), 1), round(float(u[1]), 1)], a, q))
    return sorted(out, key=lambda b: -b[1])


def numbers(out, A):
    import cut as M; I = []; P = np.vstack([L.PAINT, np.zeros((245, 3), np.uint8)]); P[255] = (30, 30, 30)
    for a in A:
        id, _, t = a.partition(':')
        with Watch() as w_, L.named(): T = M.table(id); t = min(int(t or T.n // 2), T.n - 1); cam = camera(T, w_); K, own, D = cam.names(t)
        im = P[K][..., ::-1].copy(); print(f'== {id}:{t}')
        for i, Q, src, A_, got, hands, w in D:
            if Q['kind'] != 'figure' or w is None or portrait(cam, Q, src, A_, t): continue
            for n, (u, area, m) in enumerate(blobs(cam, Q, src, A_, t, w), 1): c = np.argwhere(m).mean(0); print(f'   {source(Q)[0]} {n}: {u}, {area * 4} points'); p = (int(c[1]) - 8, int(c[0]) + 8); cv2.putText(im, str(n), p, 0, .7, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(im, str(n), p, 0, .7, (0, 230, 255), 2, cv2.LINE_AA)
        cv2.putText(im, f'{id}:{t}', (8, 26), 0, .8, (255, 255, 255), 2, cv2.LINE_AA); I.append(im)
    k = min(2, len(I)); I += [I[0] * 0] * (-len(I) % k); cv2.imwrite(out, np.vstack([np.hstack(I[i:i + k]) for i in range(0, len(I), k)]), [1, 88]); print(out)


def missing():
    """Drawings nobody has said anything about, out of the answers of the gate"""
    import glob; S = {}
    for f in sorted(glob.glob(f'{FILM}/out/gate/*.json')):
        for q in (json.load(open(f)).get('checks', {}).get('coverage') or {}).get('found', []) if not f.endswith('film.json') else ():
            if q.get('state') == 'unknown': S.setdefault(q['drawing'], []).append((os.path.basename(f)[:-5], q['picture']))
    for n, P in sorted(S.items()): print(f"{n:32} {len({i for i, _ in P}):3} shots, for example {P[0][0]}:{P[0][1]}   also {' '.join(sorted({i for i, _ in P})[1:8])}")
    print(len(S), 'drawings'); return int(bool(S))


def on_a_chair(c, light='room', **k):
    """Planted: a chair, and on its back a hand that belongs to nobody."""
    import hands, gentlemen; from parts import Pal, fill; fill(c, "-200,60! 200,60! 200,110! -200,110!", '#6b4630'); hands.fist(c, Pal(gentlemen.GENTLEMAN, light), at=(0, 40), size=1.2)


def proof():
    import cut as M; ok = True; J = []
    def T(*F, n=48):
        t = M.Table(dict(id='999', n=n, lines=[]))
        for who, at, scale, st in F: t.figure(who, '34', at=at, scale=scale, blink=None, **st)
        return t
    ask = lambda T_, **k: shot('999', [min(40, T_.n - 1)], T=T_, **k); chair, him = T((on_a_chair, (960, 540), 2.4, {})), T(('gentlemen', (1100, 420), 2.6, {}))
    r = ask(chair); J += [('a hand on the back of a chair that nobody has named', r['pass'], False), ('and it is said to be a hand', [f['part'] for f in r['found']], ['a hand']), ('a drawing that is not in the table is unknown, not skipped', [f['state'] for f in r['found']], ['unknown'])]
    keep = globals()['table']; globals()['table'] = lambda: {'on_a_chair': {'gentleman': ['right hand']}}
    try: r = ask(chair); J.append(('named by its author: still nobody has looked', [(f['who'], f['state']) for f in r['found']], [('gentleman', 'named')]))
    finally: globals()['table'] = keep
    r = ask(T(('ladies', (960, 400), 2.6, {})), neckfit=False); J += [('a bare neck as long as nobody measures it', [f['who'] + ' ' + f['part'] for f in r['found']], ['ladies neck'])]
    J += [('the same portrait with the neck ruler', ask(T(('ladies', (960, 400), 2.6, {})))['pass'], True), ('the gentleman', ask(him)['pass'], True), ('an empty picture', ask(T())['pass'], None)]
    import demo_people as D
    t = T((lambda c, light='room', **k: (c.translate(-960, -540), D.draw('lady, three-quarter view', c, light)), (960, 540), 1., {})); r = ask(t); J += [('a posed body', r['pass'], True), ('and it was really asked', r['asked'] > 3, True)]
    for name, got, want in J: good = got == want; ok &= good; print(('  ' if good else '  WRONG ') + name + ':', {True: 'passes', False: 'refused', None: 'nothing to ask'}.get(got, got) if not isinstance(got, list) else got)
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    import cut as M; M.load()
    if A[0] in ('proof', 'missing'): sys.exit(globals()[A[0]]())
    if A[0] in ('sheet', 'numbers'): sys.exit(globals()[A[0]](A[1], A[2:]))
    at = next(([int(x) for x in a[3:].split(',')] for a in A if a.startswith('at=')), None); I = [a for a in A if a in M.ORDER] or (M.ORDER if 'all' in A else []); bad = 0; d = f'{FILM}/out/gate/parts'; os.makedirs(d, exist_ok=True)
    if not I: sys.exit(print('there is no such shot') or 2)
    for i in I:
        t0 = time.time()
        try: r = shot(i, at, 'noneck' not in A)
        except Exception as x: r = failed(f'{type(x).__name__}: {str(x)[:160]}'); '-v' in A and __import__('traceback').print_exc()
        f = f'{d}/{i}-coverage.json'; json.dump(dict(r, cut=i, seconds=round(time.time() - t0, 1)), open(f + '.part', 'w'), indent=1); os.replace(f + '.part', f); bad += r['pass'] is False
        print(f"{i} {({True: 'every piece asked', False: 'UNASKED', None: 'nothing here to ask'})[r['pass']]} ({r['asked']} asked, {time.time() - t0:.1f} s)", *[f"\n     {f['who']}: {f['what']} (picture {f['picture']})" for f in r['found']], *[f"\n     (small) {f['who']}: {f['part']}, {f['drawing']}" for f in r['near']], flush=True)
    sys.exit(bool(bad))
