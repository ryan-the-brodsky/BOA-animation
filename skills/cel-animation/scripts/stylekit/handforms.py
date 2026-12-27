#!/usr/bin/env python3
"""handforms.py: hands in numbers. A hand is read from a small map of its skin, from a kept still or from your own drawing, and the same measurement goes over both.

  handforms.py ranges KIT             reads KIT/bench/hands.json, writes KIT/hands.json: what the stills allow
  handforms.py check KIT [NAME ...]   your own hands of that file ("own": true) against the ranges; ends with 1 if one is refused
  handforms.py check KIT --from MINE.json        the same for a file that your drawing program writes
  handforms.py leave KIT              every still against the ranges of the others: so often a professional would be refused
  handforms.py proof                  hands drawn here for the purpose: right ones pass, spoilt ones are refused

The map is a grey PNG, the hand cut out of the picture with a little room round it, as large as you have it. Each value is a word:
  0 nothing   255 skin   200 skin in shade   120 a drawn line on or round the skin   90 a nail   60 paint lighter than the lit skin   30 what the hand holds or touches: a thing, somebody else's skin
What is not known stays away: a map of 0 and 255 is a map.

The file: {"NAME": {"map": "NAME.png", "kind": "rests on an edge", "seen": "back", "wrist": [x, y], "joints": {"index": [[x, y], [x, y], [x, y], [x, y]], ..., "thumb": [...]}, "own": true}}
Points are points of the map, y downwards. wrist: the middle of the wrist. joints: knuckle, middle joint, last joint, tip of each finger that is seen, as far as they are known (three of the four are enough, null for a missing one); a finger may have any name, only the thumb is called thumb.
kind: rests on an edge, lies flat, lies on somebody, holds another hand, holds a thin thing, holds a thick thing, glasses, open and relaxed, points, fist, or a word of your own. seen: back or palm.

fingers    the longest finger, from the knuckle to the tip, against the back of the hand (wrist to the middle of the knuckles). Asked by kind: over an edge the back is foreshortened
thumb      the thumb against that finger
narrow     how wide the narrowest finger still is half way between its last joint and its tip, against its middle joint
fan        by how many degrees the first and the last finger part
even       how unequal the gaps are, at the middle joints. 0: a comb
comb       do the fingers bend alike AND lie side by side at equal distances? 1 is where that begins. In 43 real hands neighbouring fingers differ by 7 to 38 degrees in their bend, and those that bend alike are fanned by 12 degrees and more, with
           unequal gaps between their tips: none of them lies under 1. Every blind judge says it of a drawn hand first: "four nearly parallel, evenly curled fingers"
twist      a finger that bends one way and then the other, in degrees: no finger does, except a little at the last joint
shine      patches of light on the back, the knuckles and the middle joints (a light edge along the outline and a nail do not count)
strokes    long lines on the back that run towards the fingers
arcs       knuckles that are drawn as a line across the finger. One still in twelve has any, so more than nine tenths of them have gets a remark
touch      how much of its edge lies on what it holds, in finger widths. Asked only if its kind says that it holds something
round      how far it reaches round what it holds, in degrees: a thing is held from two sides
digits     how many fingers, without the thumb

The same joint read twice lies 2 hundredths of the hand apart (ten hands, 178 joints; nine of ten under 4). fingers comes out .09 apart, because a knuckle is hard to place. The limits are widened by that.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import json
import sys
from pathlib import Path

import cv2
import numpy as np

LOOSE = dict(fingers=.10, thumb=.05, narrow=.04, fan=2.5, even=.025, comb=0., twist=1., shine=0., strokes=0., arcs=0., touch=.3, round=15.)      # the middle difference between two readings of the same ten hands
BY_KIND = ("fingers",)                                         # how long a finger looks depends on what the hand does; how it is drawn and that a thing is touched do not
ONLY_LESS = ("narrow", "twist", "shine", "strokes", "arcs", "thumb")   # these can only be too large
ONLY_MORE = ("even", "fan", "comb", "touch", "round")          # these can only be too small
ALIKE = dict(bend=3.4, step=7., fan=11.5, tips=.19)            # a comb: the bends of its fingers spread less than this and no two neighbours differ by more, in degrees, and the hand is fanned by less, or the gaps between its tips are as equal
COUNTS = ("shine", "strokes", "arcs")
OVER_AN_EDGE = ("rests on an edge",)                           # there the back goes away from us and is as short as it likes
ENOUGH = 5                                                     # so many hands make a kind of their own
CLOSED = ("fist", "holds a thick thing")                       # one sees two bones of a finger at most
SKIN, SHADE, LINE, NAIL, SHINE, HELD = 255, 200, 120, 90, 60, 30


def stop(text):
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


def unit(v):
    v = np.asarray(v, float)
    return v / max(1e-9, float(np.hypot(*v)))


def long(a, b):
    return float(np.hypot(*np.subtract(a, b)))


# ---------------------------------------------------------------- the map
def walls(M, w):
    """Where a finger ends: outside of the skin, and at a drawn line that is no wrinkle. w: about as wide as a finger. A tick on a joint and the line of a nail do not end a finger."""
    skin, line = M >= 60, M == LINE
    n, lab, st, _ = cv2.connectedComponentsWithStats(line.astype(np.uint8), connectivity=8)
    out = cv2.dilate((~skin).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    small = np.zeros(n, bool)
    for i in range(1, n):
        x, y, a, b, _ = st[i]
        small[i] = np.hypot(a, b) < .8 * w and not (out[y:y + b, x:x + a] & (lab[y:y + b, x:x + a] == i)).any()
    return ~skin | line & ~small[lab]


def across(wall, p, d, far, most=None):
    """How wide the skin is at p, square to d: from wall to wall, the narrowest of five tilts. most: a nail line nearer than that is no wall."""
    H, W = wall.shape

    def edge(u):
        last, end = 0., None
        for s in np.arange(0, far, .5):
            x, y = int(round(p[0] + u[0] * s)), int(round(p[1] + u[1] * s))
            inside = 0 <= x < W and 0 <= y < H
            if inside and not wall[y, x]:
                if end is not None and s - last > (far * .12 if most else 0):
                    break
                last, end = s, None
            elif end is None:
                end = last
                if most is None or not inside:
                    return end
        return last if end is None else end if most is None else max(end, last if last <= .62 * most else end)
    best = None
    for t in np.radians((-14, -7, 0, 7, 14)):
        n = np.array([-d[1], d[0]])
        n = np.array([n[0] * np.cos(t) - n[1] * np.sin(t), n[0] * np.sin(t) + n[1] * np.cos(t)])
        v = edge(n) + edge(-n)
        best = v if best is None else min(best, v)
    return best


def widths(M, J):
    """{finger: (at the middle joint, at the last joint, half way to the tip)} in points of the map, None where it cannot be read. The middle of seven cuts round a joint."""
    bone = [long(P[i], P[i + 1]) for f, P in J.items() if f != "thumb" for i in (1, 2) if P[i] is not None and P[i + 1] is not None]
    if not bone:
        return {}
    one = float(np.median(bone))
    wall, out = walls(M, one), {}
    for f, P in J.items():
        got = []
        for i in (1, 2):
            a, m, b, S = P[i - 1], P[i], P[i + 1], []
            if m is None or a is None and b is None:
                got.append(None)
                continue
            for t in np.linspace(-.22, .22, 7):
                e = (b if t > 0 else a)
                if e is None:
                    continue
                p = np.asarray(m, float) + np.subtract(e, m) * abs(t)
                d = unit(unit(np.subtract(m, a)) + unit(np.subtract(b, m))) if a is not None and b is not None else unit(np.subtract(b, m) if b is not None else np.subtract(m, a))
                v = across(wall, p, d, 1.7 * one)
                if v > .12 * one:
                    S.append(v)
            got.append(sorted(S)[int(len(S) * .6)] if len(S) > 2 else None)
        end = None
        if P[2] is not None and P[3] is not None and got[1]:
            p, d = np.add(P[2], P[3]) / 2, unit(np.subtract(P[3], P[2]))
            end = next((v for v in (across(wall, p, d, 1.7 * one, got[1]), across(wall, p, d, 1.7 * one)) if .3 * got[1] < v < 1.2 * got[1]), None)
        out[f] = (got[0], got[1], end)
    return out


def holds(M, w):
    """(edge on what it holds, in finger widths; degrees round it), or (None, None) if the map does not say what it holds"""
    thing, skin = M == HELD, (M >= 60).astype(np.uint8)
    if thing.sum() < .005 * skin.sum():                        # a crumb of colour is no thing
        return None, None
    r = max(2, int(round(.12 * w)))
    near = cv2.dilate(thing.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2))
    cs = cv2.findContours(skin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[-2]
    P = np.concatenate([c[:, 0] for c in cs])
    on = P[near[P[:, 1], P[:, 0]] > 0]
    if len(on) < 3:
        return 0., 0.
    ys, xs = np.nonzero(cv2.dilate(skin, np.ones((2 * int(1.2 * w) + 1,) * 2, np.uint8)) & thing)      # the part of the thing that lies at the hand
    c = np.array([xs.mean(), ys.mean()]) if len(xs) else on.mean(0)
    a = np.sort(np.degrees(np.arctan2(on[:, 1] - c[1], on[:, 0] - c[0])))
    gap = float(np.max(np.diff(np.r_[a, a[0] + 360])))
    return len(on) / w, 360 - gap


def marks(M, back, joints, w, along):
    """(patches of shine on the back and on the knuckles, long lines on the back)"""
    zone, at = np.zeros(M.shape, np.uint8), np.zeros(M.shape, np.uint8)
    if back is not None:
        cv2.fillConvexPoly(zone, cv2.convexHull(np.asarray(back, np.float32)).astype(np.int32), 1)
    at |= zone
    for p in joints:                                           # knuckles and middle joints. A nail is light, too, but it lies at the other end
        cv2.circle(at, tuple(int(round(v)) for v in p), int(round(.6 * w)), 1, -1)
    n, lab, st, _ = cv2.connectedComponentsWithStats((M == SHINE).astype(np.uint8), connectivity=8)
    deep = cv2.distanceTransform((M >= 60).astype(np.uint8), cv2.DIST_L2, 5)
    shine = sum(st[i][4] > .015 * w * w and deep[lab == i].min() > .06 * w and at[lab == i].mean() > .5 for i in range(1, n))      # a light edge along the outline is light. A patch in the middle of the skin is shine
    if back is None:
        return shine, None
    n, lab, st, _ = cv2.connectedComponentsWithStats(((M == LINE) & (zone > 0)).astype(np.uint8), connectivity=8)
    rows = 0
    for i in range(1, n):
        x, y, a, b, ar = st[i]
        if np.hypot(a, b) < .8 * w:
            continue
        yy, xx = np.nonzero(lab[y:y + b, x:x + a] == i)
        v = np.linalg.svd(np.stack([xx - xx.mean(), yy - yy.mean()], 1).astype(float), full_matrices=False)[2][0]
        rows += abs(float(v @ along)) > .8                     # it runs towards the fingers
    return shine, rows


def arcs(M, J, w):
    """At how many knuckles does a line of its own run across the finger? The outline and the gaps between the fingers do not count."""
    deep, n = cv2.distanceTransform((M >= 60).astype(np.uint8), cv2.DIST_L2, 5), 0
    for f, P in J.items():
        if f.startswith("thumb") or P[0] is None or P[1] is None:
            continue
        zone = np.zeros(M.shape, np.uint8)
        cv2.circle(zone, tuple(int(round(v)) for v in P[0]), int(round(.75 * w)), 1, -1)
        k, lab, st, _ = cv2.connectedComponentsWithStats(((M == LINE) & (zone > 0) & (deep > .16 * w)).astype(np.uint8), connectivity=8)
        for i in range(1, k):
            q = np.argwhere(lab == i)[:, ::-1].astype(float)
            if len(q) < 6:
                continue
            a = np.linalg.svd(q - q.mean(0), full_matrices=False)[2]
            if np.ptp(q @ a[0]) > max(.33 * w, 1.6 * np.ptp(q @ a[1])) and abs(float(a[0] @ unit(P[1] - P[0]))) < .57:      # more than 55 degrees off the finger
                n += 1
                break
    return n


# ---------------------------------------------------------------- the numbers
def comb(rows):
    """How far a hand is from being a comb; under 1 it is one. rows: [knuckle, middle joint, last joint, tip] of three or four fingers without the thumb, side by side"""
    way = lambda a, b: float(np.degrees(np.arctan2(*np.subtract(b, a)[::-1])))
    off = lambda x: (x + 180) % 360 - 180
    B = [off(way(P[2], P[3]) - way(P[0], P[1])) for P in rows]                            # the bend of a finger: its last bone against its first, as one sees them
    D = [off(way(P[0], P[3]) - way(rows[0][0], rows[0][3])) for P in rows]
    G = [long(a[3], b[3]) for a, b in zip(rows, rows[1:])]
    step = max(abs(off(a - b)) for a, b in zip(B, B[1:]))
    return max(float(np.std(B)) / ALIKE["bend"], step / ALIKE["step"], min((max(D) - min(D)) / ALIKE["fan"], float(np.std(G) / max(1e-6, np.mean(G))) / ALIKE["tips"]))


def rows_of(q):
    """{finger: [knuckle, middle joint, last joint, tip]} with None for what is not known, thumb last"""
    J = {f: [None if p is None else np.asarray(p, float) for p in P] for f, P in (q.get("joints") or {}).items() if P}
    return {f: P for f, P in J.items() if len(P) == 4 and sum(p is not None for p in P) > 1}


def form(q, M=None):
    """{name: value or None} of one hand. q: its entry; M: its map, if it is open already."""
    if M is None:
        M = cv2.imread(str(q["map"]), 0)
        if M is None:
            stop(f"the map {q['map']} cannot be opened.")
    J, out = rows_of(q), dict.fromkeys([*LOOSE, "digits"])
    F = {f: P for f, P in J.items() if not f.startswith("thumb")}
    whole = {f: P for f, P in F.items() if all(p is not None for p in P)}
    length = {f: sum(long(a, b) for a, b in zip(P, P[1:])) for f, P in whole.items()}
    W = widths(M, J) if J else {}
    w = np.median([v[0] for f, v in W.items() if f in F and v[0]] or [np.sqrt((M >= 60).sum()) * .16])
    roots, wrist, closed = [P[0] for P in F.values() if P[0] is not None], q.get("wrist"), q.get("kind") in CLOSED
    along = unit(np.mean([unit(P[-1] - P[0]) for P in F.values() if P[0] is not None and P[-1] is not None] or [[0., -1.]], 0))
    if wrist is not None and len(roots) > 1 and length and not closed:
        out["fingers"] = max(length.values()) / max(1e-6, long(wrist, np.mean(roots, 0)))
    T = next((P for f, P in J.items() if f.startswith("thumb") and all(p is not None for p in P)), None)
    if T is not None and len(length) > 1 and not closed:
        out["thumb"] = sum(long(a, b) for a, b in zip(T, T[1:])) / max(length.values())
    v = [W[f][2] / W[f][0] for f in F if f in W and W[f][0] and W[f][2]]
    out["narrow"] = float(min(v)) if len(v) > 1 and not closed else None
    if len(whole) > 2 and not closed:
        a = [np.degrees(np.arctan2(*(P[3] - P[0])[::-1])) for P in whole.values()]
        m = np.degrees(np.arctan2(*along[::-1]))
        out["fan"] = float(np.ptp([(v - m + 180) % 360 - 180 for v in a]))
        out["comb"] = comb(sorted(whole.values(), key=lambda P: float(P[0] @ np.array([-along[1], along[0]]))))
    mids = [P[1] for P in F.values() if P[1] is not None]
    if len(mids) > 3 and not closed:
        n = np.array([-along[1], along[0]])
        mids.sort(key=lambda p: float(p @ n))
        g = [long(a, b) for a, b in zip(mids, mids[1:])]
        out["even"] = float(np.std(g) / np.mean(g))
    turns = []
    for P in whole.values():
        a = [np.degrees(np.arctan2(*(b - c)[::-1])) for c, b in zip(P, P[1:])]
        t, u = ((a[i + 1] - a[i] + 180) % 360 - 180 for i in (0, 1))
        turns.append(min(abs(t), abs(u)) if t * u < 0 else 0.)
    out["twist"] = float(np.median(turns)) if turns and not closed else None
    out["digits"] = len(F) or None
    back = None
    if q.get("seen", "back") == "back" and wrist is not None and len(roots) > 1:
        n = np.array([-along[1], along[0]])
        back = [np.asarray(wrist, float) + n * s * 1.4 * w for s in (1, -1)] + [r + n * s * .5 * w - along * .1 * w for r in roots for s in (1, -1)]
    if (M == LINE).any() or (M == SHINE).any():                # a map that knows only skin says nothing about lines
        out["shine"], out["strokes"] = marks(M, back, [p for P in F.values() for p in P[:2] if p is not None], w, along)
        out["arcs"] = arcs(M, J, w) if back is not None else None
    if str(q.get("kind")).startswith("holds"):                 # what merely lies beside another hand is not held
        out["touch"], out["round"] = holds(M, w)
    return out


# ---------------------------------------------------------------- ranges and verdict
def hands_of(book, folder, own):
    return {n: dict(q, map=str(Path(folder) / q["map"])) for n, q in book.items() if not n.startswith("_") and bool(q.get("own")) == own}


def ranges_of(numbers, kinds):
    """{measure: {kind or "all": {low, mid, high, n, limit}}} from {name: form} and {name: kind}. low to high is what the stills do. limit is where the gate closes: one and a half times the middle half of them beyond its ends, or the
    farthest of them if that lies farther out, and the error of the reading on top. A single odd still does not open the gate for everybody, and none of them is refused."""
    R = {}
    for m in LOOSE:
        for k in (sorted({*kinds.values()}) if m in BY_KIND else []) + ["all"]:
            v = [float(x[m]) for n, x in numbers.items() if x[m] is not None and (kinds[n] == k or k == "all" and not (m in BY_KIND and kinds[n] in OVER_AN_EDGE))]
            if len(v) < (ENOUGH if k != "all" else 1):
                continue
            a, z = np.quantile(v, (.25, .75))
            lo, hi = min(min(v), a - 1.5 * (z - a)) - LOOSE[m], max(max(v), z + 1.5 * (z - a)) + LOOSE[m]
            if m in COUNTS:
                hi = max(v)
            if m in ONLY_MORE:                                 # these begin at nothing: a fence below the least would forbid nothing
                lo = min(v) - LOOSE[m] if m != "comb" else min(1., *v)
            up = m in ONLY_MORE or m == "fingers" and k in OVER_AN_EDGE
            R.setdefault(m, {})[k] = dict(low=round(min(v), 3), mid=round(float(np.median(v)), 3), high=round(max(v), 3), n=len(v), limit=[None if m in ONLY_LESS else round(float(max(0., lo)), 3), None if up else round(float(hi), 3)])
            if m in COUNTS:                                    # what nine of ten do not go beyond
                R[m][k]["most"] = round(float(np.quantile(v, .9)), 1)
    return R


SAY = dict(fingers=("the fingers are {:.1f} of the back too long: {x:.2f} times as long as the back of the hand", "the fingers are {:.1f} of the back too short, or the back has to be foreshortened: they are {x:.2f} times as long as the back"),
           thumb=("the thumb is as long as {x:.2f} of the longest finger", ""), narrow=("sausages: no finger gets narrower, near its end even the narrowest has {x:.2f} of its width", ""),
           fan=("", "the fingers run side by side like a comb, {x:.0f} degrees apart"), even=("", "all gaps are alike ({x:.2f}): let two fingers stay together and one stand off"),
           comb=("", "a comb: the fingers bend alike and lie side by side at equal distances ({x:.2f}, a hand begins at 1). The first nearly straight and a little apart, middle and ring together and bent most, the little one lifted"), twist=("the fingers bend to and fro like noodles, {x:.0f} degrees against themselves: a finger bends one way", ""),
           shine=("{x:.0f} patches of light on the knuckles: skin does not shine. A short line, a corner or nothing", ""), strokes=("{x:.0f} long lines on the back of the hand: leave out the sinews", ""),
           arcs=("{x:.0f} knuckles have a line across the finger, one like the other: let them be nothing, or a short line that comes from the wrist", ""),
           touch=("", "it hardly touches what it holds: {x:.1f} finger widths of its edge"), round=("", "it does not reach round what it holds: {x:.0f} degrees. Fingers on one side, the thumb on the other"))


def verdict(x, R, kind):
    """[(weight, measure, sentence, what is allowed)] : 2 is refused, 1 is only outside of what the stills do. x: form(); R: the ranges of a style."""
    out = []
    for m, v in x.items():
        r = (R.get(m) or {}).get(kind) or (R.get(m) or {}).get("all")
        if v is None or not r:
            continue
        (lo, hi), side = r["limit"], 1 if v < r["mid"] else 0
        end = (hi, lo)[side]
        if end is None or not SAY[m][side]:
            continue
        beyond, outside = (v < lo if side else v > hi), (v < r["low"] - LOOSE[m] if side else v > r.get("most", r["high"]) + LOOSE[m])
        if beyond or outside:
            out.append((2 if beyond else 1, m, SAY[m][side].format(abs(v - r["mid"]), x=v), "{:{f}} to {:{f}}, usually {:{f}}; refused {} {:{f}}".format(r["low"], r["high"], r["mid"], "under" if side else "over", end, f=".0f" if m in COUNTS else ".2f")))
    n = x.get("digits")
    if n and n > 4:
        out.append((2, "digits", f"{n:.0f} fingers and a thumb", "4"))
    elif n and n < 4 and kind not in CLOSED + ("points",):
        out.append((1, "digits", f"only {n:.0f} fingers are drawn. Does one see what hides the fourth?", "4"))
    return sorted(out, key=lambda f: -f[0])


def ranges(kit):
    f = Path(kit) / "bench" / "hands.json"
    if not f.is_file():
        stop(f"there is no {f}. What it looks like: handforms.py without a word.")
    H = hands_of(json.loads(f.read_text(encoding="utf-8")), f.parent, False)
    if not H:
        stop(f"{f} holds no hand of a still.")
    R = ranges_of({n: form(q) for n, q in H.items()}, {n: q["kind"] for n, q in H.items()})
    R["_"] = dict(unit="lengths against the back of the hand (wrist to the middle of the knuckles), widths against the middle joint, angles in degrees, touch in finger widths; widened by the reading error", hands=len(H))
    (Path(kit) / "hands.json").write_text(json.dumps(R, indent=1) + "\n", encoding="utf-8")
    print(f"written: {Path(kit) / 'hands.json'}, from {len(H)} hands")
    show(R)
    return 0


def show(R):
    s = lambda v: "     -" if v is None else f"{v:6.2f}"
    for m in LOOSE:
        for k, r in R.get(m, {}).items():
            print(f"  {m:8} {k:22} {s(r['low'])} to {s(r['high'])}   usually {s(r['mid'])}   refused under {s(r['limit'][0])}, over {s(r['limit'][1])}   of {r['n']}")


def judge(name, x, R, kind, loud=False):
    F = verdict(x, R, kind)
    bad = any(f[0] > 1 for f in F)
    print(f"{'REFUSED' if bad else 'near   ' if F else 'inside '} {name} ({kind})" + "".join(f"\n          {'' if f[0] > 1 else 'only outside: '}{f[2]}. The stills: {f[3]}" for f in F))
    if loud:
        print("          " + "  ".join(f"{k} {v:.2f}" for k, v in x.items() if v is not None))
    return bad


def check(kit, names, other=None):
    f, g = Path(kit) / "hands.json", Path(other) if other else Path(kit) / "bench" / "hands.json"
    if not f.is_file():
        stop(f"there is no {f}. Make it with: handforms.py ranges {kit}")
    if not g.is_file():
        stop(f"there is no {g}.")
    R, book = json.loads(f.read_text(encoding="utf-8")), json.loads(g.read_text(encoding="utf-8"))
    H = {n: q for n, q in {**(hands_of(book, g.parent, False) if other else {}), **hands_of(book, g.parent, True)}.items() if not names or n in names}
    if not H:
        stop("none of your own hands was found.")
    bad = sum(judge(n, form(q), R, q.get("kind"), True) for n, q in H.items())
    print(("LOOK: " if bad else "OK: ") + f"{len(H)} hands asked, {bad} refused")
    return 1 if bad else 0


def leave(kit):
    f = Path(kit) / "bench" / "hands.json"
    if not f.is_file():
        stop(f"there is no {f}.")
    H = hands_of(json.loads(f.read_text(encoding="utf-8")), f.parent, False)
    X, K, bad, near = {n: form(q) for n, q in H.items()}, {n: q["kind"] for n, q in H.items()}, [], 0
    for n in H:
        F = verdict(X[n], ranges_of({m: x for m, x in X.items() if m != n}, {m: k for m, k in K.items() if m != n}), K[n])
        near += bool(F)
        if any(v[0] > 1 for v in F):
            bad.append((n, [v[1] for v in F if v[0] > 1]))
    print(f"{len(H)} stills, each against the ranges of the others: {len(bad)} would be refused {bad}, {near} would get a remark")
    return 0


def main(argv):
    names, other = list(argv), None
    if "--from" in names:
        i = names.index("--from")
        other = names[i + 1]
        del names[i:i + 2]
    if names[:1] == ["proof"]:
        import handproof
        return handproof.run(sys.modules[__name__])
    if len(names) < 2 or names[0] not in ("ranges", "check", "leave"):
        print(__doc__)
        return 2
    return ranges(names[1]) if names[0] == "ranges" else leave(names[1]) if names[0] == "leave" else check(names[1], names[2:], other)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
