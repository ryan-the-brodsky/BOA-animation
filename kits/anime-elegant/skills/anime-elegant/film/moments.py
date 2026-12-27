#!/usr/bin/env python3
"""moments.py: which pictures of a shot tell something new? Not a tenth, the middle and nine tenths of it: what comes and goes between them is seen by nobody.

Twice in one evening: a hand took off a pair of glasses in pictures 4 to 30, and the checkers were shown 3, 32 and 61. And somebody came into the picture at 164; a comparison of 18, 90 and 162 signed the old drawing as the same.

  of(T, most=8)       pictures (from 0) of a table (cut.table(ID)), in order: the middle of the shot; one of every stretch in which nobody comes, goes or is drawn anew; the far ends of whatever moves; one a second of the drawings on the way from one pose to the next;
                      near the beginning and the end, if the camera has moved. A picture that shows what another one has shown is left out: where nothing changes, one is enough. Whoever is there at any time has a picture, however many there are already
    way=False         only drawings that stand: a ruler that knows real drawings which stand would find a hand strange that turns towards us for two pictures
    every=True        also each mouth, the lids shut and open, the brows high and low, and several pictures of a world that moves: to compare an old piece of film with a new drawing (cut.same)
  moments.py ID ...   prints them        moments.py proof

It asks the table, draws nothing, and costs some hundredths of a second."""
import bisect, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np
FACES = {'mouth', 'open', 'look', 'brow', 'blush', 'wet', 'joy', 'glint', 'shut', 'wide', 'small', 'key', 'flash', 'near', 'focus', 'size'}      # states of a drawing that are no body: what a face does, a light, and how near the camera is
SWAY = {'tilt', 'dx', 'dy', 'lean'}                               # degrees and points: a head that moves by less than one is where it was
STANDS = 6                                                        # pictures: a drawing that stays so long can be looked at


def face(k): return k in FACES or k.endswith('_mouth')


def sheets(laid):
    """laid: T.laid, the posed shots of this shot -> (pictures with a new drawing of a body, counted from 0; is everybody who moves on a sheet)"""
    at, seen, whole = set(), False, True
    for SHOTS, shot in laid:
        seen = True
        for p in SHOTS[shot]['people']: m = p.get('moves'); m = m() if callable(m) else m; whole &= not m or hasattr(m, 'times'); at |= {int(t) - 1 for t in getattr(m, 'times', ()) if t > 1}
    return (sorted(at) if seen else None), whole


def layers(T):
    """The pictures (from 0) on which the film machine lays down a new drawing of a body in a layer that is not on a time sheet: exact, because it asks the layers themselves."""
    import cut as M; at = set()
    for L in T.layers:
        if L['kind'] != 'figure' or 'pic' in L['state']: continue
        was = None
        for t in range(L['start'], min(L['end'], T.n)):
            q = L['start'] + (t - L['start']) // L['hold'] * L['hold']
            now = (tuple((a, str(M._v(v, q))) for a, v in sorted(L['state'].items()) if not face(a)), tuple(round(float(x)) for x in M._v(L.get('move', (0, 0)), t)))
            if was is not None and now != was: at.add(t)
            was = now
    return at


def number(v):
    """How far a state is out, as one number; None for a word"""
    if isinstance(v, (bool, int, float, np.number)): return float(v)
    return float(sum(map(float, v))) if isinstance(v, (tuple, list)) and v and all(isinstance(x, (int, float, np.number)) for x in v) else None


def ends(T, faces):
    """For each state that changes the picture in which it is largest and the one in which it is smallest, and the first of every word it says (a mouth, a pose). faces: what a face does, or else what a body does"""
    out = []
    for L in T.layers:
        if L['kind'] != 'figure': continue
        P = range(L['start'], min(L['end'], T.n)); S = [T.state(L, t)[0] for t in P]
        for k in sorted({k for s in S for k in s if face(k) == faces} - {'pic'}):
            V = [s.get(k) for s in S]; X = [number(v) for v in V]
            if None not in X: out += [P[X.index(max(X))], P[X.index(min(X))]] if max(X) - min(X) > (1.5 if k in SWAY else .02) else []
            else: out += sorted({P[V.index(v)] for v in V if isinstance(v, str)})
    return out


def shown(T, C, sheet, t, every):
    """What picture t shows, rounded: two pictures with the same answer show the same drawings, from the same place"""
    z, x, y, r = C.cam(t); R = [round(z / .06), round(x * z / 60), round(y * z / 60), round(r / 2), bisect.bisect_right(sheet, t)]; near = lambda k, v: v if number(v) is None else round(number(v)) if k in SWAY else round(number(v), 1)
    for i, L in enumerate(T.layers):
        if not L['start'] <= t < L['end']: continue
        if L['kind'] == 'figure': R.append((i, *((k, near(k, v)) for k, v in sorted(T.state(L, t)[0].items()) if k != 'pic' and (every or not face(k))), *(round(float(q) / 60) for q in (L['move'](t) if callable(L['move']) else L['move']))))
        else: R.append((i, (t - L['start']) // 12 if every and callable(L.get('src')) else 0))
    return str(R)


def of(T, most=8, way=True, every=False):
    import cut as M
    n = T.n; sheet = sorted({T.later(t) for t in sheets(T.laid)[0] or ()}); at = set(sheet) | layers(T) | {q for L in T.layers for q in (L['start'], L['end'])}; at = sorted({0, *(t for t in at if 0 < t < n)}); S, W = [], []
    for a, b in zip(at, at[1:] + [n]):
        if b - a >= STANDS: S.append((a, b))
        elif W and W[-1][1] == a and b - W[-1][0] <= 24: W[-1] = (W[-1][0], b)
        else: W.append((a, b))
    S = sorted(S or W, key=lambda s: s[0] - s[1]); W = W if way else []; mid = lambda s: (s[0] + s[1]) // 2; must = [mid(s) for L in T.layers if (s := next((s for s in S + W if s[0] < L['end'] and s[1] > L['start']), None))]
    P = [n // 2, *must, *map(mid, S), *(ends(T, False) if way else ()), *map(mid, W), n // 16, n - 1 - n // 16, *([*ends(T, True), *(L['start'] + (min(L['end'], n) - L['start']) * k // 4 for L in T.layers if L['kind'] != 'figure' and callable(L.get('src')) for k in (1, 3))] if every else ())]
    C = M.Camera(T, 1 / 16); out, have = [], set()
    for t in P:
        t = min(n - 1, max(0, int(t)))
        if len(out) >= most and t not in must or not any(a <= t < b for a, b in S + W): continue
        k = shown(T, C, sheet, t, every)
        if k not in have: have.add(k); out.append(t)
    return sorted(out)


def proof():
    """Somebody who is there for a moment, somebody who comes late, a gesture and its turning point: each has to be in one of the pictures"""
    import cut as M; bad = 0; bump = lambda a, m, b: lambda t: 0. if t <= a or t >= b else (t - a) / (m - a) if t < m else (b - t) / (b - m); words = lambda t: 'shut' if t < 30 else 'wide' if t < 40 else 'half'
    def table(n, *F, cam=None):
        T = M.Table(dict(id='999', n=n, lines=[])); cam and T.camera(*cam)
        for a, b, st in F: T.over(np.zeros((8, 8, 4), np.uint8), start=a, end=b) if st is None else T.figure('ladies', '34', start=a, end=b, blink=None, **st)
        return T
    for what, T, k, ok in (('a hand from picture 4 to 30 of 65', table(65, (0, 65, dict(hand=bump(4, 14, 30)))), {}, lambda P: any(8 <= p <= 22 for p in P)), ('somebody who comes at 164 of 200', table(200, (0, 164, {}), (164, 200, {})), {}, lambda P: any(p >= 164 for p in P) and any(p < 164 for p in P)),
                           ('somebody for ten pictures, and ten more drawings that stand longer', table(300, *((30 * i, 30 * i + 30, {}) for i in range(9)), (270, 280, {}), (280, 300, {})), dict(most=4), lambda P: any(270 <= p < 280 for p in P)), ('a card for six pictures', table(120, (0, 120, {}), (50, 56, None)), {}, lambda P: any(50 <= p < 56 for p in P)),
                           ('a camera that draws back', table(90, (0, 90, {}), cam=((0, 1.8), (80, 1.0))), {}, lambda P: min(P) < 12 and max(P) > 78), ('three words of a mouth, for a comparison', table(90, (0, 90, dict(mouth=words))), dict(every=True), lambda P: {words(p) for p in P} == {'shut', 'wide', 'half'}),
                           ('the same mouth, for whoever looks at arms: one picture is enough', table(90, (0, 90, dict(mouth=words))), {}, lambda P: P == [45]), ('the way of a gesture is no drawing that stands', table(60, (0, 60, dict(hand=lambda t: 0. if t < 24 else (t - 24) / 12 if t < 36 else 1.))), dict(way=False), lambda P: P and not any(24 <= p < 34 for p in P) and len(P) == 2)):
        P = of(T, **k); good = ok(P); bad += not good; print('  ok   ' if good else '  WRONG', what, *P)
    print('PROOF OK' if not bad else f'PROOF FAILED: {bad}'); return bad


if __name__ == '__main__':
    import cut as M; M.load()
    if sys.argv[1:] == ['proof']: sys.exit(proof())
    if len(sys.argv) < 2: sys.exit(print(__doc__) or 2)
    for i in sys.argv[1:]: T = M.table(i); print(i, T.n, 'pictures:', *of(T), '| to compare:', *of(T, 16, every=True))
