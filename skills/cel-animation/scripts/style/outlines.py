#!/usr/bin/env python3
"""outlines.py: necks and arms in numbers. The outline is read as points, from a still that was kept or from your own drawing, and the same measurement goes over both.

  outlines.py ranges KIT              reads KIT/bench/outlines.json, writes KIT/outlines.json: what the stills allow
  outlines.py check KIT [NAME ...]    your own outlines against the ranges; ends with 1 if one lies outside
  outlines.py check KIT --from MINE.json         the same for a file that your drawing program writes: it knows the points of every arm it paints, so every arm of every picture can be asked

E = from the middle of the eyes to the tip of the chin, however large the head is. All widths and distances are given in E.

necks   near    how far the near side of the neck stands from the tip of the chin, at the height of the chin (front view: the wider side)
        far     the same for the far side
        width   across the neck, .12 E below the chin
        corner  how far below the chin the outline turns into the shoulder
        bulge   the most by which the outline swells outwards between the head and that corner, against a straight line. A real neck: none
        slope   degrees by which the shoulder line falls in the first .30 E after the corner
arms    upper, elbow, fore, wrist    how wide the arm is, across its bones
        step    the biggest change of width within a tenth of the arm, away from the elbow
        swell   by how much the arm gets wider again on its way down
        point   a bent elbow has a corner: how much of its whole turn the outer edge makes within .30 E. A ribbon makes it slowly
        wave    the sharpest turn of an edge away from elbow and wrist, in degrees: humps, steps, notches

The file, points in pixels, y downwards. "own": true for your own drawings:
{"necks": {"still 12": {"view": "34", "chin": [230, 385], "eyes": [[185, 232], [292, 232]], "near": [[333, 365], [337, 410], ...], "far": [[232, 392], ...]}},
 "arms": {"still 40": {"kind": "bare", "E": 42, "shoulder": [300, 165], "elbow": [340, 229], "wrist": [390, 277], "outer": [[325, 178], ...], "inner": [[302, 190], ...], "seen": [0.45, 1.9]}}}
near and far run from the head down, outer and inner from the shoulder to the wrist. view is 34 or front. kind: bare, sleeve, or a word of your own. seen: the stretch one sees, 0 shoulder, 1 elbow, 2 wrist. wrist may be null.
Two people read the same outline .02 to .03 E apart (tried on 14 necks and 8 arms). The ranges are widened by that.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import json
import sys
from pathlib import Path

import numpy as np

AT = dict(upper=.55, elbow=1.0, fore=1.4, wrist=1.85)
NECK, ARM = ("near", "far", "width", "corner", "bulge", "slope"), (*AT, "step", "swell", "point", "wave")
LOOSE = dict(near=.04, far=.04, width=.04, corner=.04, bulge=.015, slope=5., upper=.05, elbow=.05, fore=.05, wrist=.05, step=.05, swell=.04, point=.12, wave=6.)
SHAPE = ("step", "swell", "point", "wave")
NONE_IS_BEST = ("bulge", "step", "swell", "wave")              # these can only be too large


def stop(text):
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


# ---------------------------------------------------------------- necks
def soft(P, step):
    """A smooth line through the points, dense."""
    P = np.asarray(P, float)
    Q, o = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]), []
    for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]):
        t = np.linspace(0, 1, max(2, int(np.hypot(*(c - b)) / step)), endpoint=False)[:, None]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(o + [P[-1:]])


def neck(q):
    """{name: value or None} of one neck."""
    chin = np.asarray(q["chin"], float)
    E = float(np.hypot(*(chin - np.mean(np.asarray(q["eyes"], float), 0))))
    n, f = (soft(q[k], .01 * E) for k in ("near", "far"))
    side = 1. if np.mean(n[:, 0]) > np.mean(f[:, 0]) else -1.
    N, F = (np.stack([(p[:, 0] - chin[0]) * side, p[:, 1] - chin[1]], 1) / E for p in (n, f))

    def at(p, y):
        o = np.argsort(p[:, 1], kind="stable")
        return float(np.interp(y, p[o, 1], p[o, 0])) if p[:, 1].min() - .08 <= y <= p[:, 1].max() + .08 else None
    out = dict(near=at(N, 0.), far=at(F, max(0., float(F[:, 1].min()))))
    a, b = at(N, .12), at(F, .12)
    out["width"] = None if a is None or b is None else a - b
    if q["view"] == "front" and None not in (out["near"], out["far"]):
        out["near"], out["far"] = max(out["near"], -out["far"]), -min(out["near"], -out["far"])
    d = np.diff(N, axis=0)
    d = d[np.hypot(*d.T) > 1e-9]
    P = np.vstack([N[:1], N[:1] + np.cumsum(d, 0)])
    way = np.concatenate([[0], np.cumsum(np.hypot(*d.T))])
    spot = lambda w: np.array([np.interp(w, way, P[:, 0]), np.interp(w, way, P[:, 1])])
    u = np.array([spot(min(way[-1], w + .04)) - spot(max(0., w - .04)) for w in way[1:]])
    out_of = np.nonzero(np.degrees(np.arctan2(u[:, 0], u[:, 1])) > 45)[0]                                 # 0 = straight down, 90 = straight out
    back = lambda k: float((np.maximum.accumulate(P[k:, 0]) - P[k:, 0])[way[k:] <= way[k] + .8].max())    # how far the outline comes in again after that point
    i = next((int(k) for k in out_of if back(int(k)) < .03), None)                                       # the shoulder never comes in again. A hump does, and is not taken for one
    out["corner"] = float(P[i, 1]) if i is not None else None
    j = max(2, i if i is not None else len(P) - 1)
    chord = (P[j] - P[0]) / max(1e-9, float(np.hypot(*(P[j] - P[0]))))
    v = P[:j + 1] - P[0]
    out["bulge"], out["slope"] = float(max(0., (v[:, 0] * chord[1] - v[:, 1] * chord[0]).max())), None
    if i is not None:
        z = np.nonzero(P[i:, 0] >= P[i, 0] + .30)[0]
        u = P[i + int(z[0]) if len(z) else -1] - P[i]
        out["slope"] = float(np.degrees(np.arctan2(u[1], u[0]))) if u[0] > .08 else None
    return out


# ---------------------------------------------------------------- arms
def unit(v):
    return np.asarray(v, float) / max(1e-9, float(np.hypot(*v)))


def spot(J, t):
    """Point on the bones, and the direction across them. t: 0 shoulder, 1 elbow, 2 wrist."""
    S, L, W = (None if p is None else np.asarray(p, float) for p in J)
    a = unit(L - S)
    b = a if W is None else unit(W - L)
    c = S + (L - S) * t if t <= 1 or W is None else L + (W - L) * (t - 1)
    k = np.clip((t - .85) / .30, 0, 1)
    d = unit(a * (1 - k) + b * k)
    return c, np.array([-d[1], d[0]])


def across(P, c, n):
    """From c to the edge of the closed shape P on both sides along n; None if c lies outside of it."""
    d = np.roll(P, -1, 0) - P
    den, w = d[:, 0] * n[1] - d[:, 1] * n[0], c - P
    ok = np.abs(den) > 1e-9
    u = np.where(ok, (w[:, 0] * n[1] - w[:, 1] * n[0]) / np.where(ok, den, 1), -1)
    hit = ok & (u >= 0) & (u < 1)
    s = ((P + d * u[:, None])[hit] - c) @ n
    return None if (s > 0).sum() % 2 == 0 or (s < 0).sum() % 2 == 0 else (float(s[s > 0].min()), float(-s[s < 0].max()))


def apart(p, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    return float(np.hypot(*(p - a - d * np.clip((p - a) @ d / max(1e-9, d @ d), 0, 1))))


def sharpest(line, E, win=.30):
    """The biggest turn of a line within win E, and its whole turn, in degrees."""
    line = np.asarray(line, float)
    L = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    q = np.arange(0, L[-1], .06 * E)
    if len(q) < 6:
        return 0., 0.
    d = np.diff(np.stack([np.interp(q, L, line[:, i]) for i in (0, 1)], 1), axis=0)
    w = (np.diff(np.degrees(np.arctan2(d[:, 1], d[:, 0]))) + 180) % 360 - 180
    s = np.cumsum(np.hypot(*d.T))[:-1]
    return float(max(abs(w[(s >= x) & (s <= x + win * E)].sum()) for x in s)), float(abs(w.sum()))


def arm(q):
    """{name: value or None} of one arm."""
    S, L, W, E, outer, inner = q["shoulder"], q["elbow"], q.get("wrist"), float(q["E"]), q["outer"], q["inner"]
    bend = 0. if W is None else float(np.degrees(np.arccos(np.clip(unit(np.subtract(L, S)) @ unit(np.subtract(W, L)), -1, 1))))
    gap = .12 + .26 * min(1., bend / 90)                       # round a bent elbow a cut across the bones says nothing
    P, w, one, two = np.asarray(list(outer) + list(inner)[::-1], float), {}, [], []
    lo, hi = q.get("seen") or (.3, 1.9)
    for t in np.arange(lo, hi + 1e-6, .05):
        if bend > 45 and abs(t - 1) < gap:
            continue
        c, n = spot((S, L, W), t)
        x = across(P, c, n)
        if x is None or bend > 45 and any(apart(c + n * k, *((L, W) if t < 1 else (S, L))) < .8 * abs(k) for k in (x[0], -x[1])):
            continue
        w[round(float(t), 2)] = (x[0] + x[1]) / E
        one.append((t, c + n * x[0])), two.append((t, c - n * x[1]))
    near = lambda t: next((w[k] for k in sorted(w, key=lambda k: abs(k - t)) if abs(k - t) <= .051), None)
    out, T = {k: near(t) for k, t in AT.items()}, sorted(w)
    out["step"] = max((abs(w[b] - w[a]) for a in T for b in T if .19 < b - a < .21 and not (a < 1 + gap and b > 1 - gap)), default=None)
    halves = [[(t, w[t]) for t in T if a <= t <= b] for a, b in ((.5, 1 - gap), (1 + gap, 1.9))]
    out["swell"] = max((b - min(v for s, v in h if s <= t) for h in halves for t, b in h), default=None)
    out["point"] = None
    if 28 < bend < 140 and len(one) > 8:
        a, b = sharpest(outer, E)
        out["point"] = min(1.5, a / max(20., b))
    turns = [sharpest([p for t, p in side if a <= t <= b], E)[0] for side in (one, two) for a, b in ((.35, min(.85, 1 - gap)), (max(1.2, 1 + gap), 1.8)) if sum(a <= t <= b for t, _ in side) > 4]
    out["wave"] = max(turns, default=None)
    return out


# ---------------------------------------------------------------- ranges and verdict
def groups(book, own):
    """[(necks or arms, name, view or kind, {measure: value})]"""
    out = []
    for what, f, key in (("necks", neck, "view"), ("arms", arm, "kind")):
        for name, q in book.get(what, {}).items():
            if bool(q.get("own")) == own:
                out.append((what, name, q[key], f(q)))
    return out


def ranges(kit):
    f = Path(kit) / "bench" / "outlines.json"
    if not f.is_file():
        stop(f"there is no {f}. What it looks like: outlines.py without a word.")
    R = {}
    G = groups(json.loads(f.read_text(encoding="utf-8")), own=False)
    for what, _, k, M in G:
        for m, x in M.items():
            for kind in {q[2] for q in G if q[0] == what} if m in SHAPE else [k]:                         # how smooth an edge runs does not depend on the cloth: all arms together
                if x is not None:
                    R.setdefault(what, {}).setdefault(kind, {}).setdefault(m, []).append(x)
    if not R:
        stop(f"{f} holds no outline of a still.")
    out = {what: {k: {m: dict(low=round(0. if m in NONE_IS_BEST else min(v) - LOOSE[m], 3), mid=round(float(np.median(v)), 3), high=None if m == "point" else round(max(v) + LOOSE[m], 3), n=len(v)) for m, v in Y.items()} for k, Y in X.items()} for what, X in R.items()}
    (Path(kit) / "outlines.json").write_text(json.dumps(dict(out, _=dict(unit="E = middle of the eyes to the tip of the chin; widened by the reading error")), indent=1) + "\n", encoding="utf-8")
    print(f"written: {Path(kit) / 'outlines.json'}")
    for what, X in out.items():
        for k, Y in X.items():
            n = max(r["n"] for m, r in Y.items() if m not in SHAPE)
            print(f"  {what} {k}: from {n}" + ("" if n >= 4 else ". That is a reading, not a range: read at least four"))
    return 0


def check(kit, names, other=None):
    f, g = Path(kit) / "outlines.json", Path(other) if other else Path(kit) / "bench" / "outlines.json"
    if not f.is_file():
        stop(f"there is no {f}. Make it with: outlines.py ranges {kit}")
    if not g.is_file():
        stop(f"there is no {g}.")
    R, book, bad, asked = json.loads(f.read_text(encoding="utf-8")), json.loads(g.read_text(encoding="utf-8")), 0, 0
    for what, name, k, M in groups(book, own=False) * bool(other) + groups(book, own=True):
        if names and name not in names:
            continue
        r = R.get(what, {}).get(k)
        if not r:
            print(f"NOT CHECKED: {name}: the stills say nothing about {what} of the kind '{k}'")
            bad += 1
            continue
        asked += 1
        out = [f"{m} {x:.2f}, the stills {r[m]['low']:.2f}" + (f" to {r[m]['high']:.2f}" if r[m]["high"] is not None else " and more") for m, x in M.items() if x is not None and m in r and (x < r[m]["low"] or r[m]["high"] is not None and x > r[m]["high"])]
        blind = [m for m, x in M.items() if x is None and m in r]
        bad += bool(out)
        print(f"{'OUTSIDE' if out else 'inside '} {what[:-1]} {name}" + (": " + "; ".join(out) if out else "") + (f"   (not readable: {', '.join(blind)})" if blind else ""))
    if not asked and not bad:
        stop("none of your own outlines was found.")
    print(("LOOK: " if bad else "OK: ") + f"{asked} asked, {bad} not in order")
    return 1 if bad else 0


def main(argv):
    names = list(argv)
    other = None
    if "--from" in names:
        i = names.index("--from")
        other = names[i + 1]
        del names[i:i + 2]
    if len(names) < 2 or names[0] not in ("ranges", "check"):
        print(__doc__)
        return 2
    return ranges(names[1]) if names[0] == "ranges" else check(names[1], names[2:], other)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
