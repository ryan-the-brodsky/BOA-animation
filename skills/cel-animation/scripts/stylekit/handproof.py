"""handproof.py: hands drawn for the examination of handforms.py, a right one and spoilt ones. Nobody's hand: a few numbers in units of its back (wrist to knuckles = 100).

  handforms.py proof      calls run(): the right ones pass, each spoilt one is refused for its own fault, a mirrored, turned, small or lines-less one is judged like the first
"""
import cv2
import numpy as np

# what 57 stills of finished films allow, rounded: enough for an examination. The ranges of a real style stand in its hands.json
R = lambda low, mid, high, lo, hi: {"all": {"low": low, "mid": mid, "high": high, "n": 30, "limit": [lo, hi]}}
RANGES = {"fingers": R(.6, 1.15, 1.6, .5, 1.7), "thumb": R(.6, .8, 1.1, None, 1.5), "narrow": R(.25, .55, .88, None, .94), "fan": R(2., 16., 55., 0., None), "even": R(.04, .15, .5, .02, None), "comb": R(1.04, 3., 8.2, 1., None), "twist": R(0., 0., 7., None, 8.),
          "shine": R(0., 0., 0., None, 0.), "strokes": R(0., 0., 3., None, 3.), "arcs": {"all": {"low": 0, "mid": 0, "high": 3, "n": 48, "limit": [None, 3], "most": 0}}, "touch": R(2.5, 6., 17., 2.2, None), "round": R(55., 250., 310., 40., None)}
ROOTS = {"index": (-27., -98.), "middle": (-8., -103.), "ring": (11., -99.), "little": (28., -90.)}


def turned(v, a):
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    return np.array([v[0] * c - v[1] * s, v[0] * s + v[1] * c])


def tube(P, w):
    """A row of points with half widths as one closed shape with a round end"""
    P, w = np.asarray(P, float), np.asarray(w, float)
    d = np.gradient(P, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-9, np.hypot(*d.T))[:, None]
    a = np.arctan2(d[-1, 1], d[-1, 0])
    cap = [P[-1] + w[-1] * np.array([np.cos(a + t), np.sin(a + t)]) for t in np.linspace(-1.3, 1.3, 9)]
    return np.vstack([P + n * w[:, None], np.array(cap)[::-1], (P - n * w[:, None])[::-1]])


def hand(long=1.12, narrow=.55, fan=20., comb=False, alike=False, twist=0., shine=0, sinews=0, extra=0, thing=None, thumb=.8, arcs=0):
    """A hand seen from the back, fingers up, wrist at 0, 0 -> ([(word, points)] from the back to the front, wrist, joints). Words: those of handforms.py"""
    S, J = [], {}
    roots = dict(ROOTS) if not comb else {f: (-30. + 20. * i, -98.) for i, f in enumerate(ROOTS)}
    if extra:
        roots["sixth"] = (43., -80.)
    lean = {"index": -.45, "middle": -.12, "ring": .12, "little": .55, "sixth": .9}
    size = {"index": .93, "middle": 1., "ring": .95, "little": .78, "sixth": .7}
    wide = {"index": 9.6, "middle": 10., "ring": 9.5, "little": 8., "sixth": 7.}
    if thing is not None:
        S.append((30, thing))
    for f, r in roots.items():
        a, L = 0. if comb else lean[f] * fan, long * 100 * (1. if comb else size[f])
        p, P = np.array(r), [np.array(r)]
        for part, bend in ((.46, 0.), (.29, 5. + twist), (.25, 4. - twist)):
            a += bend * (1 if alike or lean[f] > 0 else -1) if not comb else 0.
            p = p + turned((0., -L * part), a)
            P.append(p)
        J[f] = [tuple(np.round(q, 2)) for q in P]
        t = np.linspace(0, 3, 40)
        K = np.stack([np.interp(t, range(4), [q[i] for q in P]) for i in (0, 1)], 1)
        w = wide[f] * np.interp(t, (0, 1, 2, 2.5, 3), (1.05, 1., (1 + narrow) / 2 + .06 if narrow < .95 else 1., narrow, narrow * .8 if narrow < .95 else 1.))
        S += [(120, tube(K, w + 1.3)), (255, tube(K, w))]
    T = [np.array(q) for q in ((-26., -30.), (-52., -60.), (-64., -60. - 32 * thumb / .8 * long), (-68., -60. - 58 * thumb / .8 * long))]
    J["thumb"] = [tuple(np.round(q, 2)) for q in T]
    t = np.linspace(0, 3, 30)
    K = np.stack([np.interp(t, range(4), [q[i] for q in T]) for i in (0, 1)], 1)
    w = np.interp(t, (0, 1, 2, 3), (17., 11.5, 10., 6.))
    S += [(120, tube(K, w + 1.3)), (255, tube(K, w))]
    back = np.array([(-22, 8), (-30, -28), (-39, -70), (-38, -96), (-20, -112), (0, -116), (20, -111), (37, -98), (39, -70), (30, -26), (21, 8)], float)
    S += [(255, back), (200, np.array([(39, -70), (30, -26), (21, 8), (8, 8), (18, -30), (27, -72)], float))]
    for i in range(sinews):
        x = -21 + 42 * i / max(1, sinews - 1)
        S.append((120, np.array([(x * .5 - .9, -40), (x * .5 + .9, -40), (x + .9, -92), (x - .9, -92)], float)))
    for f in list(ROOTS)[:arcs]:
        x, y = roots[f]
        S.append((120, np.array([(x - 6, y + 4), (x, y), (x + 6, y + 3), (x + 6, y + 5), (x, y + 2), (x - 6, y + 6)], float)))
    for i, f in enumerate(list(ROOTS)[:shine]):
        x, y = J[f][1]
        S.append((60, np.array([(x - 4, y - 5), (x + 4, y - 5), (x + 4, y + 4), (x - 4, y + 4)], float)))
    return S, (0., 0.), J


def raster(S, wrist, J, scale=3., angle=0., mirror=False, lines=True):
    """The small map, and wrist and joints in its points"""
    m = lambda P: np.array([turned((-x if mirror else x, y), angle) for x, y in np.asarray(P, float)]) * scale
    Q = [(w, m(P)) for w, P in S if lines or w != 120]
    lo = np.min([P.min(0) for _, P in Q], 0) - 8
    hi = np.max([P.max(0) for _, P in Q], 0) + 8
    M = np.zeros(tuple(int(v) for v in np.ceil(hi - lo)[::-1]), np.uint8)
    for w, P in Q:
        cv2.fillPoly(M, [np.round(P - lo).astype(np.int32)], int(w if lines else 255 if w >= 60 else w))
    at = lambda p: [float(v) for v in m([p])[0] - lo]
    return M, at(wrist), {f: [at(p) for p in P] for f, P in J.items()}


CUP = lambda x, y, w=34., h=60.: np.array([(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)])
RIGHT = {"a hand that lies there": ({}, {}, "lies flat"), "long and slim": ({"long": 1.4, "narrow": .45}, {}, "open and relaxed"), "short and broad": ({"long": .85, "narrow": .7, "fan": 32.}, {}, "lies flat"),
         "mirrored and turned": ({}, {"mirror": True, "angle": 137.}, "lies flat"), "as small as in a wide picture": ({}, {"scale": .7}, "lies flat"), "a map that knows only skin": ({}, {"lines": False}, "lies flat"),
         "a cup in the hand": ({"thing": CUP(2, -165)}, {}, "holds a thin thing"), "three lines on the back": ({"sinews": 3}, {}, "lies flat")}
SPOILT = {"fingers nearly twice as long as the back": ({"long": 1.9}, {}, "holds another hand", "fingers"), "fingers like stumps": ({"long": .42}, {}, "lies flat", "fingers"), "sausages": ({"narrow": 1.}, {}, "lies flat", "narrow"),
          "a comb": ({"comb": True}, {}, "rests on an edge", "even"), "four fingers that bend alike, with unequal gaps": ({"alike": True, "fan": 7.}, {}, "open and relaxed", "comb"), "noodles": ({"twist": 26.}, {}, "open and relaxed", "twist"), "white knuckles": ({"shine": 4}, {}, "rests on an edge", "shine"),
          "sinews": ({"sinews": 5}, {}, "lies flat", "strokes"), "a cup that hangs beside the hand": ({"thing": CUP(115, -120)}, {}, "holds a thin thing", "touch"), "five fingers and a thumb": ({"extra": 1}, {}, "lies flat", "digits")}

WITH = {"fingers": ("thumb",), "touch": ("round",), "even": ("comb",)}            # what goes wrong together with it


def run(F):
    """F: the ruler, handforms.py"""
    bad = 0
    for name, (how, seen, kind) in RIGHT.items():
        M, w, J = raster(*hand(**how), **seen)
        x = F.form({"wrist": w, "joints": J, "kind": kind, "seen": "back"}, M)
        f = [v for v in F.verdict(x, RANGES, kind) if v[0] > 1]
        bad += bool(f)
        print(f"{'WRONG ' if f else 'ok    '}passes: {name}" + "".join(f"\n         {v[2]}. {v[3]}" for v in f))
    for name, (how, seen, kind, why) in SPOILT.items():
        for turn in ({}, {"mirror": True, "angle": 70.}):
            M, w, J = raster(*hand(**how), **{**seen, **turn})
            x = F.form({"wrist": w, "joints": J, "kind": kind, "seen": "back"}, M)
            f = [v for v in F.verdict(x, RANGES, kind) if v[0] > 1]
            good = why in [v[1] for v in f] and {v[1] for v in f} <= {why, *WITH.get(why, ())}
            bad += not good
            if not turn or not good:
                print(f"{'ok    ' if good else 'WRONG '}refused: {name}: " + ("; ".join(v[2] for v in f) or "NOBODY SAYS ANYTHING"))
    M, w, J = raster(*hand(arcs=3))
    f = F.verdict(F.form({"wrist": w, "joints": J, "kind": "lies flat", "seen": "back"}, M), RANGES, "lies flat")
    bad += [v[:2] for v in f] != [(1, "arcs")]
    print(f"{'ok    ' if [v[:2] for v in f] == [(1, 'arcs')] else 'WRONG '}a remark, not refused: an arc on every knuckle: " + "; ".join(v[2] for v in f))
    M, w, J = raster(*hand())
    empty = F.verdict(F.form({"kind": "lies flat"}, (M > 0).astype(np.uint8) * 255), RANGES, "lies flat")
    bad += bool(empty)
    print(f"{'WRONG ' if empty else 'ok    '}a mask without joints and without lines is not judged by what it does not know")
    print("PROOF OK" if not bad else f"PROOF FAILED: {bad}")
    return int(bool(bad))


def examples(file):
    """All of them on one sheet, to look at"""
    L = []
    for name, (how, seen, *_) in {**RIGHT, **SPOILT}.items():
        M = raster(*hand(**how), **seen)[0]
        k = 220 / max(M.shape)
        a = cv2.resize(M, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        c = np.full((250, 230), 255, np.uint8)
        c[5:5 + a.shape[0], 5:5 + a.shape[1]] = np.where(a > 0, a, 255)
        cv2.putText(c, name[:30], (4, 244), 0, .36, 0, 1, cv2.LINE_AA)
        L.append(c)
    L += [L[0] * 0 + 255] * (-len(L) % 6)
    cv2.imwrite(str(file), np.vstack([np.hstack(L[i:i + 6]) for i in range(0, len(L), 6)]))
