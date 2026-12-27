"""limbruler.py : what real arms allow. Nine arms of television and film frames were traced by hand under a grid (reading error about .03 E), and two more sleeves measured in heights of the head; the ranges stand in ../outlines.json.
What upper, elbow, fore, wrist, step, swell, point and wave are, says the page of scripts/stylekit/outlines.py in the main plugin, and its measuring tools are used here. E = from the middle of the eyes to the tip of the chin; t runs along the arm: 0 shoulder, 1 elbow, 2 wrist.
measure() stays in this kit because a painted arm is more than a traced one: it is a closed shape whose two edges are not told apart, and the lens shows a hand that comes towards us larger than the head.

  limbruler.py            the ranges the checker uses"""
import json, os, sys
sys.path[:0] = [p for p in (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit'),) if p not in sys.path]; sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import numpy as np
O = where.general('stylekit/outlines'); AT, unit, spot, across, apart, sharpest = O.AT, O.unit, O.spot, O.across, O.apart, O.sharpest
REAL = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'outlines.json'), encoding='utf-8'))['arms']      # {kind: {number: low, mid, high, n}}, widened by the reading error


def even(K, step):
    if len(K) < 2: return np.zeros((0, 2))                                        # an arm of which no cut is left
    K = np.asarray(K, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; q = np.arange(0, L[-1], step); return np.stack([np.interp(q, L, K[:, i]) for i in (0, 1)], 1)


def round_elbow(P, O):
    """The edge of the closed shape P from the outside of the upper arm round the elbow to the outside of the forearm. O: {t: outer point}. Near a bent elbow the cuts across the bones are left out, so the corner has to be asked of the edge itself; asked of the cuts that were left, every arm bent more than 45 degrees was "0 % at the corner". None: one of the two halves is not seen."""
    a, b = (next((O[t] for t in T if t in O), None) for T in ((.6, .55, .65, .5, .7), (1.4, 1.45, 1.35, 1.5, 1.3)))
    if a is None or b is None: return None
    Q = even(np.vstack([P, P[:1]]), max(1e-6, float(np.hypot(*np.ptp(P, axis=0))) / 400)); i, j = (int(np.hypot(*(Q - p).T).argmin()) for p in (a, b)); n = len(Q); go, back = (j - i) % n, (i - j) % n
    return np.array([Q[(i + k) % n] for k in range(go + 1)] if go < back else [Q[(i - k) % n] for k in range(back + 1)])      # the other way runs over the shoulder and the wrist and is always longer


def measure(kind, E, S, L, W, outer, inner, seen=(.3, 1.9), P=None, near=lambda t: 1.):
    """All numbers of one arm. P: the closed shape, if the two edges are not known (then point and wave are taken from the edges that `across` finds). near(t): how much larger than the head the lens shows that spot."""
    bend = 0. if W is None else float(np.degrees(np.arccos(np.clip(unit(np.subtract(L, S)) @ unit(np.subtract(W, L)), -1, 1)))); gap = .12 + .26 * min(1., bend / 90); near_elbow = lambda t: abs(t - 1) < gap      # round a bent elbow a cut across the bones says nothing
    J = (S, L, W); P = np.asarray(P if P is not None else list(outer) + list(inner)[::-1], float); T = np.arange(seen[0], seen[1] + 1e-6, .05); w = {}; o_, i_ = [], []
    for t in T:
        if bend > 45 and near_elbow(t): continue
        c, n = spot(J, t); x = across(P, c, n)
        if x is None or bend > 45 and W is not None and any(apart(e, *((L, W) if t < 1 else (S, L))) < .8 * abs(k) for e, k in ((c + n * x[0], x[0]), (c - n * x[1], x[1]))): continue
        w[round(float(t), 2)] = (x[0] + x[1]) / E / near(t); o_.append((t, c + n * x[0])); i_.append((t, c - n * x[1]))
    g = lambda t: next((w[k] for k in sorted(w, key=lambda k: abs(k - t)) if abs(k - t) <= .051), None); out = {k: g(t) for k, t in AT.items()}; q = sorted(w)
    st = [abs(w[b] - w[a]) for a in q for b in q if .19 < b - a < .21 and not (a < 1 + gap and b > 1 - gap)]; out['step'] = max(st) if st else None
    halves = [[(t, w[t]) for t in q if a <= t <= b] for a, b in ((.5, 1 - gap), (1 + gap, 1.9))]; out['swell'] = max([w2 - min(w1 for t1, w1 in low if t1 <= t2) for low in halves for t2, w2 in low], default=None)
    if W is not None:
        S_, L_, W_ = (np.asarray(p, float) for p in J); out['bend'] = bend; m = unit(L_ - S_) - unit(W_ - L_)                 # m points to the outside of the bend
        if 28 < bend < 140 and len(o_) > 8:
            side = o_ if spot(J, .6)[1] @ m > 0 else i_; K = np.asarray(outer, float) if outer is not None else round_elbow(P, {round(float(t), 2): p for t, p in side})
            if K is not None: a, b = sharpest(K, E); out['point'] = min(1.5, a / max(20., b)) if outer is None else min(1.5, a / max(20., bend))
    e = []
    for K in (o_, i_):
        for lo, hi in ((.35, min(.85, 1 - gap)), (max(1.2, 1 + gap), 1.8)):
            k = np.array([p for t, p in K if lo <= t <= hi])
            if len(k) > 4: e.append(sharpest(k, E)[0])
    out['wave'] = max(e) if e else None; return out


def ranges():
    """(kind, number) -> low, high."""
    return {(kind, k): (q['low'], 9. if q['high'] is None else q['high']) for kind, X in REAL.items() for k, q in X.items()}


if __name__ == '__main__':
    for k, v in ranges().items(): print(f'{k[0]:7} {k[1]:6} {v[0]:.2f} to {v[1]:.2f}')
