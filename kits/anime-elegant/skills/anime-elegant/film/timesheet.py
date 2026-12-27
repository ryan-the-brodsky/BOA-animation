"""timesheet.py: which of the written movements of a shot happen. Limited animation: one shot, one gesture, and it stands.

Whoever writes acting holds a pose for every important word: 300 movements in 57 shots once, four times as many as people make in an ordinary episode (17 to 28 a minute). Here a shot gets a budget, its largest gestures are chosen, and
everything else stands: the pose before the first chosen gesture is the one that stands at the cut (one begins IN the preparation), what is not chosen does not happen.
    budget      one movement for about 50 pictures of talk; twice as many in the few shots that are theatre
    rest        14 pictures at least between the end of one and the beginning of the next (8 in theatre); two people who move at the same time are one movement
    cut         a pose stands for the first 12 and the last 5 pictures of a shot
HAND says it by hand, where the choice of the program is not the choice of a director: {(file, shot): {who: K_(start, accent, (accent, new picture), a20=dict(way=4))}}: the pose of `start` stands at the cut, these movements happen, the second one on another
picture, the one of 20 takes 4 pictures. In posed.py that is the word `sheet` of a shot, and `theatre` its other word."""
TALK, SHOW = 50., 26.
THEATRE, HAND = set(), {}
K_ = lambda start, *keep, **how: dict(start=start, keep=keep, how={int(k[1:]): v for k, v in how.items()})


def chosen(key, asked):
    """asked: {who: {'accents', 'until', 'nods', 'size': {accent: metres}, 'charts': {accent: pictures}}}, the first one is the person of the shot -> {who: PLAN of living.py}"""
    T = max(a['until'] for a in asked.values()); show = key in THEATRE; left = max(1, round(T / (SHOW if show else TALK))); rest = 8 if show else 14; W, keep = [], {w: {} for w in asked}
    if key in HAND:
        H = HAND[key]; out = {}
        for w, a in asked.items():
            h = H.get(w, {}); k = {(x if isinstance(x, int) else x[0]): (x if isinstance(x, int) else x[1]) for x in h.get('keep', ())}; k = {_near(a['accents'], x): y for x, y in k.items()}
            out[w] = {**k, 'from': _near(a['accents'], h['start']) if 'start' in h else first(a, k), 'nods': tuple(h.get('nods', ())), 'how': {_near(a['accents'], x): y for x, y in h.get('how', {}).items()}}
        return out
    L = sorted(((a['size'][t] * (1. if i == 0 else .6), w, t) for i, (w, a) in enumerate(asked.items()) for t in a['accents'][1:]), reverse=True)
    for size, w, t in L:
        c = asked[w]['charts'][t]; s, e = c[0], c[-1]
        if t < 12 or e > T - 5 or size < .22: continue
        if any(x in keep[w] and abs(x - t) < 12 for x in keep[w]): continue
        near = [q for q in W if q[0] - 3 <= s and e <= q[1] + 4]                                                         # it happens while somebody else moves anyway
        if near: keep[w][t] = t + _grid(t, near[0][2]); continue
        if left and all(s >= q[1] + rest or e <= q[0] - rest for q in W): W.append((s, e, t)); keep[w][t] = t; left -= 1
    return {w: {**k, 'from': first(asked[w], k), 'nods': (), 'how': {}} for w, k in keep.items()}


def _near(A, x): return min(A, key=lambda a: abs(a - x))
def _grid(t, a): return -((t - a) % 2)                                                                                  # the same row of drawings: an even number of pictures apart


def first(a, keep):
    """The pose that stands at the cut: the one before the first chosen movement; without one, the pose of the middle of the shot."""
    A = a['accents']; k = sorted(keep); return max([x for x in A if x < k[0]] or [A[0]]) if k else max([x for x in A if x <= a['until'] * .5] or [A[0]])
