#!/usr/bin/env python3
"""upright.py: every head of a picture, set upright, whoever drew it and however: a portrait, a posed body, two people at a table in one drawing. A question that knows heads only by their names never asks the head inside a whole drawing. (In one film
the ruler for necks and collars asked portraits, and the collar like a pillow stood on a man in a drawing of his own.)

coverage.py draws the moments of a shot in names instead of colours (kit/labels.py). There the two eyes of a face are two spots of one name, and from them follows everything else: where the head is, how large, how far it is tilted, which way it looks.
Each head is cut out, turned upright, the nearer half of the face on the right, and brought to one size: E, from the middle of the eyes to the tip of the chin, is PX points. Two questions of the gate read these small maps: collars.py and facelight.py.

  heads(names, layer)      the heads of one map of names -> [Head]
  see(cam, t, notes)       coverage.py calls it for every picture that it has drawn in names
  of(id)                   what was noted for a shot: ([one dict for each head, its map under 'names'], [heads that nobody can read, and why])
  upright.py ID ...        prints it                       upright.py sheet OUT.jpg ID ...     every head of these shots, upright, in the colours of its names

What it cannot read it says: a face with one eye (from the side) unless its drawing says where eye and chin are (M, as in kit/faceside.py), eyes behind a fan. Smaller than LEAST nobody sees a collar: those are only counted."""
import base64, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import cv2, numpy as np
import labels as L
RULER = 1                                                         # goes up whenever this file finds a head that it did not find before (gate.py)
LEAST = 60.                                                       # points of a picture 1920 wide from the eyes to the chin
BETWEEN = {'34': .57, 'front': .71}                               # so many E lie between the two spots, lashes and all: measured on the heads of this kit, men .55 and .68, women .59 and .74. Between the two irises it is less: whoever takes that number makes every head a quarter too large, and one from the front by half
PX, WIDE, HIGH = 120, 624, 552                                    # E in points of the small map, and the size of the map
MIDDLE = 288, 186                                                 # there the middle of the eyes lies in it. The chin: chin()


class Head:
    """x, y: the middle of the eyes in the map; E: from there to the chin; tilt in degrees; looks: 'left', 'right' or 'front'; layer: the number of its layer; view: '34', 'front' or 'side'"""
    def __init__(s, x, y, E, tilt, looks, layer, view=None): s.x, s.y, s.E, s.tilt, s.looks, s.layer, s.view = x, y, E, tilt, looks, layer, view or ('front' if looks == 'front' else '34')

    def way(s, scale=1.):
        """The matrix from a picture (scale times as large as the map) to the upright small map"""
        k = PX / (s.E * scale); a = math.radians(s.tilt); c, d = math.cos(a) * k, math.sin(a) * k; x, y = s.x * scale, s.y * scale; m = np.float64([[c, d, MIDDLE[0] - c * x - d * y], [-d, c, MIDDLE[1] + d * x - c * y]])
        if s.looks == 'right': m[0] = -m[0]; m[0, 2] += 2 * MIDDLE[0]                              # turned over: all heads look to the left, as they are drawn
        return m

    def shows(s, down, side=0., w=1920, h=1080):
        """Is this place of the upright head on the picture? In E from the middle of the eyes: (1.2) lies just under the chin"""
        x, y = cv2.invertAffineTransform(s.way()) @ (MIDDLE[0] + side * PX, MIDDLE[1] + down * PX, 1.); return 0 <= x < w and 0 <= y < h

    def cut(s, picture, scale=1., how=cv2.INTER_NEAREST): return cv2.warpAffine(picture, s.way(scale), (WIDE, HIGH), flags=how, borderValue=0)


def chin(view): return MIDDLE[0] - (.02 * PX if view == '34' else 0 if view == 'front' else .10 * PX), MIDDLE[1] + PX


# ---- where is a head? ---------------------------------------------------------------------------------------------------------
def eyes(names, layer):
    """Every spot of the name 'eye' (white, iris, lashes) -> [(x, y, width, layer)], the widest first"""
    n, lab, box, mid = cv2.connectedComponentsWithStats(cv2.morphologyEx((names == L.N['eye']).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))); out = []
    for i in range(1, n):
        w, area = int(box[i][2]), int(box[i][4]); x, y = map(float, mid[i])
        if area >= 14 and 5 <= w <= 260: out.append((x, y, float(w), int(layer[min(layer.shape[0] - 1, int(y)), min(layer.shape[1] - 1, int(x))])))
    return sorted(out, key=lambda e: -e[2])


def pair(a, others):
    """The other eye of the same face: beside this one, not much narrower, between one and three eyes away. None: there is only one"""
    best = None
    for b in others:
        d, wide = math.dist(a[:2], b[:2]), max(a[2], b[2]); tilt = abs(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))); tilt = min(tilt, 180 - tilt)
        if b[3] == a[3] and 1.15 * wide < d < 3.4 * wide and min(a[2], b[2]) > .42 * wide and tilt < 34 and (best is None or d < best[0]): best = d, b
    return best and best[1]


def beside(names, layer, a, b, side):
    """How far does the face go on beside the eyes, a finger's breadth below them? From their middle, measured in their distance; hair, a curl or the edge of the face ends it. side: -1 left, 1 right"""
    d = math.dist(a[:2], b[:2]); u = (b[0] - a[0]) / d, (b[1] - a[1]) / d; x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; far = .68
    for s in np.arange(.68, 2.3, .045):
        for low in (.27, .50):
            i, j = int(y + (side * s * u[1] + low * u[0]) * d), int(x + (side * s * u[0] - low * u[1]) * d)
            if 0 <= i < names.shape[0] and 0 <= j < names.shape[1] and names[i, j] == L.N['skin'] and layer[i, j] == a[3] and s - far < .30: far = s
    return far


def heads(names, layer=None):
    """-> [Head]. names: a map of labels.KIND; layer: which layer lies on top there"""
    layer = np.zeros(names.shape, np.int16) if layer is None else layer; rest, out = eyes(names, layer), []
    while rest:
        a = rest.pop(0); b = pair(a, rest)
        if b is None: continue
        rest.remove(b); a, b = sorted((a, b)); d = math.dist(a[:2], b[:2])
        turn = math.log(b[2] / a[2]) + 1.2 * math.log(beside(names, layer, a, b, 1) / beside(names, layer, a, b, -1))      # two witnesses: the nearer eye is wider, and beside it there is more face. Glasses and curls deceive one of them alone
        looks = 'front' if abs(turn) < .16 else 'left' if turn > 0 else 'right'; out.append(Head((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, d / BETWEEN['front' if looks == 'front' else '34'], math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), looks, a[3]))
    return out


def from_the_side(cam, Q, src, A, t, names, layer, i):
    """A portrait from the side has one eye. Where it is and how large the head is says its drawing (M); the spot in the map says it more exactly. None: no portrait from the side, or its eye is not on the picture"""
    import coverage as V, neckfit as NF
    if not isinstance(Q.get('who'), str) or Q['view'] != 'side' or (h := NF.head(Q['who'], 'side')) is None: return None
    _, eye, E, _ = h; to = V.onto(cam, Q, src, A, t); e = to(*eye); size = V.far(e, to(eye[0], eye[1] + E)); near = [q for q in eyes(names, layer) if q[3] == i and V.far(q, e) < .6 * size]
    return Head(near[0][0], near[0][1], size, 0., 'right' if Q['flip'] else 'left', i, 'side') if near else None


# ---- what is noted for the questions ------------------------------------------------------------------------------------------
def known(cam, t, Q, src, A, got, i):
    """[(who, middle, height of the face)] of everybody whose head this layer has to show: posed bodies, a portrait with its M, people whose faces have a place in cast/who_is_in.json"""
    import coverage as V, cut as M
    P = [(who, (np.add(*ends)) / 2, V.far(*ends)) for who, part, ends, _ in V.bodies_on(cam, Q, src, A, t, got) if part == 'face']
    if P: return P
    if (p := V.portrait(cam, Q, src, A, t)): c, e, E, _ = p[2]; to = V.onto(cam, Q, src, A, t); return [(Q['who'], np.array(to(*e)), 2.2 * V.far(to(*e), to(e[0], e[1] + E)))]
    name, st, of = V.source(Q); w = V.placed(V.row(name, {a: M._v(v, t) for a, v in (Q.get('state') or {}).items()}, None, of)); to = V.onto(cam, Q, src, A, t) if w else None
    return [(who, np.array(to(*parts['face'][:2])), None) for who, parts in w.items() if 'face' in parts]


def villain(Q, who, t):
    """`stark` in the table: the hard light of a villain, with its reason (kit/parts.py). For a posed person it stands in the shot (posed.SHOTS) or as WHO_stark"""
    import cut as M, posed; st = Q.get('state') or {}; S = posed.SHOTS.get(M._v(st.get('shot'), t), {}).get(who, {}) if Q.get('who') is posed.draw else {}; return next((str(w) for w in (M._v(st.get('stark'), t), M._v(st.get(f'{who}_stark'), t), S.get('stark')) if w), None)


def see(cam, t, notes):
    """notes: {'heads': [...], 'unread': {who: [picture, why]}, 'small': how many were too small}. The map of a head goes along as a small picture in letters, so that everything stands in one file (ID-coverage.json)"""
    import coverage as V, cut as M; names, layer, drawn = cam.names(t); scale = cam.w / 1920; H = heads(names, layer)
    for i, Q, src, A, got, _, own in drawn:
        if Q['kind'] != 'figure' or own is None: continue
        mine = [h for h in H if h.layer == i]; one = None if mine else from_the_side(cam, Q, src, A, t, names, layer, i); mine += [one] if one else []; people = known(cam, t, Q, src, A, got, i); name = V.source(Q)[0]; seen = set()
        for h in mine:
            near = min(people, key=lambda p: V.far(p[1], (h.x, h.y)), default=None); who = near[0] if near is not None and V.far(near[1], (h.x, h.y)) < 1.6 * h.E else Q['who'] if isinstance(Q['who'], str) else name; seen.add(who)
            if h.E < LEAST * scale: notes['small'] += 1; continue
            m = h.cut(np.where(layer == i, names, 0).astype(np.uint8))
            notes['heads'].append(dict(who=who, drawing=name, picture=t, x=round(h.x / scale, 1), y=round(h.y / scale, 1), E=round(h.E / scale, 1), tilt=round(h.tilt, 2), looks=h.looks, view=h.view, stark=villain(Q, who, t), names=base64.b64encode(cv2.imencode('.png', m)[1]).decode()))
        for who, (x, y), size in people:                        # somebody who has to be there, large enough, with a face that one sees, and no two eyes were found
            box = (slice(max(0, int(y - .3 * (size or 0))), int(y + .3 * (size or 0)) + 1), slice(max(0, int(x - .3 * (size or 0))), int(x + .3 * (size or 0)) + 1))
            if who not in seen and size and size > 2.2 * LEAST * scale and 0 < x < cam.w and 0 < y < cam.h and ((names[box] == L.N['skin']) & (layer[box] == i)).mean() > .25: notes['unread'].setdefault(who, [t, 'its two eyes are not to be found: from the side, or something lies before them'])


def begin(): return dict(heads=[], unread={}, small=0)


def of(id):
    """What was noted for this shot. None: nobody could look"""
    import coverage; q = coverage.noted(id, 'heads', RULER)
    if q is None: return None
    for h in q['heads']: h['names'] = cv2.imdecode(np.frombuffer(base64.b64decode(h['names']), np.uint8), 0)
    return q


def back(h):
    """A noted head as a Head again, in points of a picture 1920 wide"""
    return Head(h['x'], h['y'], h['E'], h['tilt'], h['looks'], 0, h['view'])


def nobody(what): return dict(who='this shot', what=what, real='', picture=1, pictures=1)


def sheet(out, I):
    C = []
    for id in I:
        for h in of(id)['heads']: im = cv2.resize(L.look(h['names']), (312, 276), interpolation=cv2.INTER_AREA).copy(); cv2.putText(im, f"{id}:{h['picture']} {h['who']} {h['looks']}", (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); C.append(im)
    C += [np.zeros((276, 312, 3), np.uint8)] * (-len(C) % 6); cv2.imwrite(out, np.vstack([np.hstack(C[i:i + 6]) for i in range(0, len(C), 6)]), [1, 88]); print(out)


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    import cut as M; M.load()
    if A[0] == 'sheet': sys.exit(sheet(A[1], A[2:]))
    for i in A: q = of(i); print(i, f"{len(q['heads'])} heads, {q['small']} too small", *[f"\n     {h['who']} in picture {h['picture'] + 1} at {h['x']:.0f}, {h['y']:.0f}: {h['E']:.0f} points from the eyes to the chin, looks {h['looks']}" for h in q['heads']], *[f'\n     {w} in picture {p + 1}: {y}' for w, (p, y) in q['unread'].items()])
