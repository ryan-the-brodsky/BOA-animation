#!/usr/bin/env python3
"""Does the whole body live, or only an arm? Does it come to rest, or does it shimmy? A ruler that lays every person beside recordings of real people. Page: references/living.md

  living.py FILM [SHOT or TAKE ...]     a film of this skill: everybody in these shots, all their takes and holds on the clock of the shot, or one take alone. Without a name every shot
  living.py TABLE.csv [arm=PIXELS]      joints, or marks by eye: one row for each person and picture with frame, person, and x and y of each joint: ls_x, ls_y, rs_x, rs_y (the shoulders, needed), le re (elbows),
                                        lw rw (wrists), root (hips). Empty cells are allowed, and so is a row for every third picture only. Pictures are 24 a second, else fps=. Of whom one never sees an arm: "cannot be measured"
  living.py FILM.mp4 [FIRST-LAST] [shots=SHOTS.csv]      any film, on a Mac: its joint finder reads every picture (joints.swift, compiled once)

One line for each person: "too little" (the arm works alone, everything stops in one picture), "like people" or "too much" (the body turns round again and again), the numbers, and what to change in the chart.
Meant otherwise: rage, slapstick, somebody who begs, a statue? "without": {"living": "why"} in the chart, "meant": {"living": "why"} in the shot of the storyboard.
For your own drawing code: spring(), calm(), budget(). Ends with 0 = OK, 1 = LOOK, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FPS = 24
# Every limit comes from 36 recordings of people who talk, point, quarrel, drink, direct the traffic (CMU, 611 s), seen from the front. Lengths are hundredths of an arm, shoulder to wrist.
SIDE, TIPS = 2.5, 4.          # a change of direction counts if the middle of the shoulders goes so far before and after it, to the side or up and down, or the line of the shoulders tips by so many degrees
SPARE, BUSY = 1, 5            # changes: one a second and so many more (5 of 100 pieces of 3 s have more), and in no three seconds more than BUSY
STOPS, LEFT = 1.9, .2         # what shoulders and hand still travel in the half second after the hand has stopped; how fast the body still is then, against the time before. 5 of 100 gestures have less of the one, 5 of the other, 10 one of both
LIFT, ARM_UP = 4., 45         # cm of somebody with an arm of 60 cm: so far a shoulder goes up while its arm is raised by less than so many degrees. 95 of 100 moments: 2.4; the highest one of a recording, 9 of 10: 4
GESTURE, HALF = .33, 12       # a hand that goes a third of an arm makes a gesture; pictures in half a second
WALKS = .3                    # arms that the hips go to the side in half a second: somebody walks, and steps rock a body. What happens then, and half a second before and after, is not counted
SMALL = 60                    # points of the film: a joint finder trembles by one or two, so nobody measures a shorter arm
TURNS, AFTER, KEEPS = 2., 8., .75      # the middle one of these people: changes in three seconds (10 of 100: 0.6, 90: 3.6), way after the stop (2.4 and 22), speed after the stop (.3 and 1.6)
# Part of the body: share of the way of the hand, pictures until it is there for the first time, damping (1 = never too far). Middles of 452 strokes in the same recordings; they scatter widely, the chest from .08 to .25
PARTS = {"chest": (.13, 9., .63), "hips": (.09, 7.5, .54), "head": (.12, 7.4, .43), "shoulder": (.04, 7., .48)}
WORDS = {-1: "too little", 0: "like people", 1: "too much"}


class Wrong(Exception):
    """CANNOT RUN, with the reason."""


# ---------------------------------------------------------------- for your own drawing code
def spring(goal, part="chest", share=None, reach=None, damping=None):
    """How a part of the body answers a hand, as if it hung on a spring. goal: the way of the hand, one number or place for each picture -> the way of the part, from where it was. It is furthest about ten pictures after the hand has stopped
    and comes back a little, once."""
    a, b, c = PARTS[part]
    share, reach, z = a if share is None else share, b if reach is None else reach, c if damping is None else damping
    g = np.asarray(goal, float)
    g = (g - g[0]) * share
    w, x, v, out = math.pi / 2 * (1 + z) / reach, g[0] * 0., g[0] * 0., []
    for q in g:
        for _ in range(4):
            v = v + (w * w * (q - x) - 2 * z * w * v) / 4
            x = x + v / 4
        out.append(x)
    return np.array(out)


def calm(values, frames=None, least=3., apart=20, more=.42):
    """The same way without the changes of direction that are not worth it: one has to go at least `least`, and `more` further for every picture that it comes earlier than `apart` after the one before. The smallest goes first. What was quick
    stays quick and on its picture. In degrees: the chest 3, 20, .42; the head 2, 8, .4. Tried on a film of 22 minutes, where the client had said "herky jerky"."""
    y = [float(v) for v in values]
    f, n = list(range(len(y))) if frames is None else list(frames), len(y)
    keep = list(range(n))
    while n > 2:
        i = 1
        while i < len(keep) - 1:                               # only where the way really turns round: a rest on the way is none
            u, v, w = (y[q] for q in keep[i - 1:i + 2])
            if (v - u) * (w - v) < 0:
                i += 1
            else:
                del keep[i]
                i = max(1, i - 1)
        short = [(abs(y[a] - y[b]), a, b) for a, b in zip(keep, keep[1:]) if (a, b) != (0, n - 1) and abs(y[a] - y[b]) < least + more * max(0, apart - (f[b] - f[a]))]
        if not short:
            break
        _, a, b = min(short)
        keep = [i for i in keep if i not in (a, b) or i in (0, n - 1)]
    out = list(y)
    for a, b in zip(keep, keep[1:]):                           # between two that are left it goes one way only, as near to the old way as that allows
        sign, runs = 1 if y[b] >= y[a] else -1, []
        for i in range(a, b + 1):
            runs.append([sign * y[i], 1])
            while len(runs) > 1 and runs[-2][0] > runs[-1][0]:
                v, k = runs.pop()
                runs[-1] = [(runs[-1][0] * runs[-1][1] + v * k) / (runs[-1][1] + k), runs[-1][1] + k]
        flat = [sign * v for v, k in runs for _ in range(k)]
        out[a + 1:b] = flat[1:-1]
    return out


def budget(gestures, seconds=3.):
    """Which gestures get the whole spring? [(picture of the word, how far the hand goes)] -> [True or False]: the largest one in every three seconds winds up, goes too far and settles. The others come without, or the body turns round all the time."""
    out = [False] * len(gestures)
    for i in sorted(range(len(gestures)), key=lambda i: -gestures[i][1]):
        out[i] = all(abs(gestures[i][0] - gestures[k][0]) >= seconds * FPS for k in range(len(gestures)) if out[k])
    return out


# ---------------------------------------------------------------- the ruler
def without_reason(values, reasons, least=.002, before=6, after=20):
    """For your own drawing code: [(first, last)] where a body moves though nothing has happened. values: where the base of the neck is, picture by picture, in heads (one number or two). reasons: [(first, stop)], a word, a hand,
    a reaction, a breath; the body may begin `before` pictures earlier and settle for `after` more. least: smaller steps than this in 6 pictures nobody sees."""
    v = np.asarray(values, float).reshape(len(values), -1); n = len(v); far = np.zeros(n); far[6:] = np.linalg.norm(v[6:] - v[:-6], axis=1)
    free = np.zeros(n, bool)
    for a, z in reasons: free[max(0, int(a) - before):int(z) + after] = True
    out, bad = [], (far > least) & ~free
    for k in np.flatnonzero(bad):
        if out and k - out[-1][1] <= 6: out[-1][1] = int(k)
        else: out.append([int(k), int(k)])
    return [(a, z) for a, z in out if z - a >= 6]


def smooth(x):
    """The middle one of five, then a soft mean: a joint finder trembles by a point or two."""
    p = np.pad(np.asarray(x, float), ((2, 2), (0, 0)), "edge")
    p = np.pad(np.median(np.stack([p[i:i + len(x)] for i in range(5)]), 0), ((1, 1), (0, 0)), "edge")
    return (p[:-2] + 2 * p[1:-1] + p[2:]) / 4


def turns(x, least):
    """The pictures on which a way turns round, if it goes at least so far before and after."""
    out, lo, hi, d = [], 0, 0, 0
    for i, v in enumerate(x):
        hi, lo = i if d >= 0 and v > x[hi] else hi, i if d <= 0 and v < x[lo] else lo
        if d >= 0 and x[hi] - v >= least:
            out += [hi] * (d > 0)
            d, lo = -1, i
        elif d <= 0 and v - x[lo] >= least:
            out += [lo] * (d < 0)
            d, hi = 1, i
    return out


way = lambda x: np.hypot(*np.diff(x, axis=0).T)
far = lambda x: float(np.hypot(*(x - x[0]).T).max())


def measure(J, arm):
    """J: {"ls", "rs" and, if one sees them, "le", "re", "lw", "rw", "root": one place for each picture}, arm: its length in the same measure -> the numbers. Pictures count from the first one."""
    S = {k: smooth(v) / arm * 100 for k, v in J.items() if v is not None}
    mid, line, n = (S["ls"] + S["rs"]) / 2, S["rs"] - S["ls"], len(S["ls"])
    wide = max(float(np.percentile(np.hypot(*line.T), 90)), 40.)      # as wide as the shoulders are from the front: from the side their line is short and points anywhere
    tip = np.degrees(np.arcsin(np.clip(line[:, 1] / wide, -1, 1)))
    x = np.pad(S["root"][:, 0] if "root" in S else np.zeros(n), HALF // 2, "edge")
    steps = np.abs(x[HALF:] - x[:-HALF]) > 100 * WALKS
    stays = lambda T: [t for t in T if not steps[max(0, t - HALF):t + HALF + 1].any()]
    T = max((stays(turns(mid[:, 0], SIDE)), stays(turns(mid[:, 1], SIDE)), turns(tip, TIPS)), key=len)
    out = {"seconds": n / FPS, "turns": T, "busy": max((sum(a <= t < a + 3 * FPS for t in T) for a in T), default=0), "walks": bool(steps.any()), "gestures": []}
    for a, b in ("lr", "rl"):
        if a + "w" not in S:
            continue
        w = S[a + "w"]
        v, i = np.convolve(way(w), np.ones(3) / 3, "same"), 0
        while i < len(v):
            if v[i] < 2:
                i += 1
                continue
            z, g = i, i
            while z < len(v) and v[z] >= 1.2:
                z += 1
            while g > 0 and v[g - 1] >= .8:
                g -= 1
            i, long, e, s = z + 1, far(w[g:z + 1]), min(n - 1, z + HALF), max(0, g - HALF // 2)
            if long < 100 * GESTURE or z - g > 1.6 * FPS or g < 4 or e - z < HALF - 1:      # small, a long glide, or cut off: nobody can say what comes after it
                continue
            if max(far(mid[s:e + 1]), far(S[b + "s"][s:e + 1])) > .6 * long:      # the whole body goes somewhere, or the camera does
                continue
            body = lambda p, q: sum(way(S[k][p:q + 1]).sum() for k in ("ls", "rs")) / 2 * .5 + way(mid[p:q + 1]).sum() * .5
            before, after = body(s, z), body(z, e)
            out["gestures"].append({"at": g, "stop": z, "hand": "left" if a == "l" else "right", "way": long, "after": (3 * after + way(w[z:e + 1]).sum()) / 4, "left": (after / (e - z)) / max(before / (z - s), .02)})
    return out


# ---------------------------------------------------------------- where the joints come from
SHORT = {"ls": "left shoulder", "rs": "right shoulder", "le": "left elbow", "re": "right elbow", "lw": "left wrist", "rw": "right wrist", "root": "hips middle"}
NOT = ("walk", "run", "fall", "trip", "blow", "hit", "throw", "jump", "startled")      # moved by the ground, a blow or a fright, not by what somebody means: other gates look at these


def between(J):
    """A drawing lies for two or three pictures, and the eye sees a body on its way: the pictures in between get the places in between. What lies longer than four is held."""
    n = len(J["ls"])
    all_ = np.concatenate(list(J.values()), 1)
    new = [0] + [i for i in range(1, n) if (all_[i] != all_[i - 1]).any()]
    at = sorted({*new, *(b - 1 for a, b in zip(new, new[1:]) if b - a > 4), n - 1})
    return {k: np.stack([np.interp(np.arange(n), at, v[at, x]) for x in (0, 1)], 1) for k, v in J.items()}


def of_take(take, who):
    """Somebody in a take, picture by picture, also while the last drawing is held -> (joints, arm)."""
    p = take["people"][who]
    D, n = [d["joints"] for d in p["drawings"]], int(max(take.get("length") or 0, p["rows"][-1] + HALF + 2))
    lies = np.maximum(np.searchsorted(p["rows"], np.arange(n), side="right") - 1, 0)
    J = {k: np.array([D[i][j][:2] for i in lies], float) for k, j in SHORT.items() if all(j in d for d in D)}
    return between(J), .332 * float(p.get("tall") or 1.7) / .23 * float(p["head"])      # an arm is .332 of the height of a body (tables of body measures); a "head" of a take is 23 cm


def lifts(take, who):
    """[(picture, side, cm)]: how far a shoulder goes up while its arm hangs, on the key drawings, whose body the stage has written down; against the lowest one of the take. In cm of somebody with an arm of 60."""
    P, up = ((take.get("notes") or {}).get("poses") or {}).get(who) or {}, {}
    for t, q in sorted(P.items(), key=lambda q: int(q[0])):
        j = {k: np.array(v, float) for k, v in q["joints in the room"].items()}
        if not {"neck", *SHORT.values()} <= set(j):
            return []
        u = j["neck"] - j["hips middle"]
        u /= np.linalg.norm(u)
        for s in "left", "right":
            a, b = j[f"{s} elbow"] - j[f"{s} shoulder"], j[f"{s} wrist"] - j[f"{s} elbow"]
            up.setdefault(s, []).append((int(t), (j[f"{s} shoulder"] - j["neck"]) @ u / (np.linalg.norm(a) + np.linalg.norm(b)) * 60, math.degrees(math.acos(np.clip(-a @ u / np.linalg.norm(a), -1, 1)))))
    return [(t, s, h - min(q[1] for q in Q)) for s, Q in up.items() for t, h, raised in Q if raised < ARM_UP and h - min(q[1] for q in Q) > LIFT]


def kinds(chart):
    return {w for q in [chart, *(chart.get("and") or ())] for w in [*str(q.get("kind", "")).split("+"), *(k for k in ("walk", "run", "curves") if k in q)]}


def of_shot(M, name):
    """{who: [(first picture, joints, arm)]} of a shot of this skill: all takes and holds of a person one after another, also what "lives" does with them. The camera does not count. A walk, a fall, a blow cuts the row in two."""
    from night import film
    s, out = M.machine.shot(name), {}
    s.arrange(1.)
    P = [p for p in s.persons if isinstance(p, film.Taken) and not p.row.get("only_things")]
    mild = {p.row["take"]: not kinds(read(M.home / "charts" / f"{p.row['take']}.json")) & {*NOT, "curves"} for p in P}
    for who in dict.fromkeys(p.who for p in P):
        run = []
        for f in range(s.n + 1):
            p = next((p for p in P if p.who == who and p.there(f) and (mild[p.row["take"]] or not p.start < f < p.start + p.told["rows"][-1])), None) if f < s.n else None
            q = {k: v[0] for k, j in SHORT.items() if (v := p.at_frame(j, f))} if p else None
            if q and {"ls", "rs"} <= set(q):
                run.append((q, .332 * float(p.told.get("tall") or 1.7) / .23 * p.size))
            elif run:
                out.setdefault(who, []).append((f - len(run), between({k: np.array([q[k] for q, _ in run], float) for k in SHORT if all(k in q for q, _ in run)}), float(np.median([a for _, a in run]))))
                run = []
    s.forget()
    return out


def read(f):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def follow(file, cuts=()):
    """[(name, its pictures, {joint: places, NaN where nobody has seen it})] of a table of joints. A joint finder counts the people of each picture anew, so numbers are followed from picture to picture, and a name is a name. Somebody who is lost
    for a moment is found again at the nearest place: never the neighbour, or a calm man at a table for two shakes."""
    rows = {}
    with open(file, encoding="utf-8", newline="") as h:
        for r in csv.DictReader(h):
            if not {"frame", "ls_x", "rs_x"} <= set(r):
                raise Wrong(f"{file} needs the columns frame, ls_x, ls_y, rs_x, rs_y (both shoulders of a person), and le, re, lw, rw (an arm says how large somebody is), better also root")
            q = {k: np.array([float(r[k + "_x"]), float(r[k + "_y"])] if r.get(k + "_x") and r.get(k + "_y") and float(r.get(k + "_c") or 1) > .25 else [np.nan] * 2) for k in SHORT}
            if not np.isnan(q["ls"] + q["rs"]).any():
                rows.setdefault(int(float(r["frame"])), []).append((r.get("person") or "0", q))
    F, live, done = sorted(rows), [], []
    lost = max(HALF, 3 * int(np.median(np.diff(F)))) if len(F) > 1 else HALF      # pictures: then it is somebody else, or another shot
    mid, wide = (lambda q: (q["ls"] + q["rs"]) / 2), (lambda t: float(np.median([np.hypot(*(q["ls"] - q["rs"])) for _, _, q in t[-9:]])))
    for f in F:
        over = [t for t in live if f - t[-1][0] > lost or any(t[-1][0] < c <= f for c in cuts)]
        done, live, new = done + over, [t for t in live if not any(t is x for x in over)], list(rows[f])
        for d, _, t, one in sorted(((float(np.hypot(*(mid(t[-1][2]) - mid(q)))), i, t, (w, q)) for i, t in enumerate(live) for w, q in new if t[-1][1] == w or w.isdigit()), key=lambda x: x[:2]):      # the nearest two first
            if t[-1][0] < f and any(one[1] is q for _, q in new) and (not one[0].isdigit() or d < max(20., wide(t) * min(.3 + .04 * (f - t[-1][0]), .8))):
                t.append((f, *one))
                new = [x for x in new if x[1] is not one[1]]
        live += [[(f, *x)] for x in new]
    return [(t[0][1], np.array([f for f, _, _ in t], float), {k: np.array([q[k] for *_, q in t]) for k in SHORT}) for t in sorted(done + live, key=lambda t: t[0][0])]


def steady(name, f, X, fps, arm=0.):
    """One of them at 24 pictures a second, without the gaps -> (name, first picture, joints, arm). The arm is as long as one ever sees it; 0: nobody ever sees one, and then nobody knows how large this person is."""
    at, J = np.arange(f[0], f[-1] + 1e-6, fps / FPS), {}
    for k, x in X.items():
        if (ok := ~np.isnan(x[:, 0])).mean() > .85:
            J[k] = np.stack([np.interp(at, f[ok], x[ok, i]) for i in (0, 1)], 1)
    A = [v[~np.isnan(v)] for a in "lr" for v in [np.hypot(*(X[a + "s"] - X[a + "e"]).T) + np.hypot(*(X[a + "e"] - X[a + "w"]).T)]]
    name = name if not name.isdigit() else "somebody at " + ",".join(f"{v:.0f}" for v in (J["ls"][0] + J["rs"][0]) / 2)
    return name, int(f[0]), J, arm or max((float(np.percentile(v, 90)) for v in A if len(v) > 4), default=0.)


def of_table(file, fps=FPS, arm=0.):
    """Everybody in a table of joints, or of marks by eye: [(name, first picture, joints, arm)]"""
    return [steady(n, f, X, fps, arm) for n, f, X in follow(file) if f[-1] - f[0] >= .8 * fps]


def finder():
    """The joint finder of the Mac, compiled once and kept in the folder for temporary files, or None on another computer."""
    if sys.platform != "darwin" or not shutil.which("swiftc"):
        return None
    src = HERE / "joints.swift"
    f = Path(tempfile.gettempdir()) / f"cel-joints-{hashlib.sha1(src.read_bytes()).hexdigest()[:10]}"
    if not f.exists():
        part = f.with_name(f"{f.name}.{os.getpid()}")
        if subprocess.run(["swiftc", "-O", "-o", str(part), str(src)], capture_output=True).returncode:
            return None
        os.replace(part, f)
    return f


def of_movie(film, first=0, last=None, cuts=None):
    """The same for any film: its joints, without what the camera does."""
    import cv2
    import filmcheck
    import movement
    tool = finder()
    if tool is None:
        raise Wrong("a film can only be read on a Mac with its command line tools (xcode-select --install). Anywhere else: write the joints into a table by eye, every third picture is enough (living.py TABLE.csv)")
    S = filmcheck.Source(film)
    fps, first, last = float(S.fps), max(0, first), min(S.count - 1 if last is None else last, S.count - 1)
    W, H = S.size(480)
    P = [p for _, p in S.read(W, H, first, last + 1)]
    if cuts is None:
        cuts = [first + i for i, _ in filmcheck.find_cuts([cv2.resize(p, (64, 36), interpolation=cv2.INTER_AREA) for p in P])]
    out = []
    with tempfile.TemporaryDirectory(prefix="living-") as d:
        raw = Path(d) / "joints.csv"
        r = subprocess.run([str(tool), str(film), str(raw), str(first), str(last + 1)], capture_output=True, text=True)
        if r.returncode or not raw.exists():
            raise Wrong(f"the joint finder cannot read {film}: {r.stderr.strip()[-200:]}")
        k = np.array([S.w / W, S.h / H])
        for who, f, X in follow(raw, cuts):
            i = f.astype(int) - first
            if f[-1] - f[0] < .8 * fps or i[-1] >= len(P):
                continue
            all_ = np.concatenate(list(X.values())) / k
            wide = .8 * float(np.percentile(np.hypot(*((X["ls"] - X["rs"]) / k).T), 90))
            box = np.clip([*(np.nanmin(all_, 0) - [wide, 1.6 * wide]), np.nanmax(all_, 0)[0] + wide, H], 0, [W - 1, H - 1, W - 1, H - 1])
            C = movement.follow_camera(P[i[0]:i[-1] + 1], [int(v) for v in box], True)
            back = np.array([np.linalg.inv(m) for m in C])[i - i[0]]
            one = steady(who, f, {q: (np.einsum("nij,nj->ni", back[:, :2, :2], v / k) + back[:, :2, 2]) * k for q, v in X.items()}, fps)
            if not 0 < one[3] < SMALL:
                out.append(one)
    return out


# ---------------------------------------------------------------- what comes out
REST = "Only the largest gesture in three seconds keeps \"windup\" and \"over\". Take them out of the others (\"without\": {\"windup\": \"why\"}), and give a stressed word to the head alone (kind \"bend\", \"nod\")"
GO_ON = "Let the hand arrive on a drawing of its own (\"is\": \"extreme\", with a pose) in which \"spine\" has done half of its way; \"rest\", with the whole of it, comes 12 pictures later. \"lean\" and \"bend\" are seen, \"twist\" hardly"
DOWN = "Take \"shrug\" out. A shoulder goes up for a fright, a real shrug, somebody who shrinks away, or an arm above it, once in a shot"


def judge(stretches, say=str, lift=(), alone=False):
    """One person beside real people. stretches: [(first picture, joints, arm)]. say: how a picture is called. lift: what lifts() has found. alone: a take without its shot; nobody knows what comes before and after it, so it is judged as if
    it stood in three quiet seconds. -> {"is": -1 too little, 0 like people, 1 too much, "why": sentences, "do": what to change, "numbers"}"""
    much, little, do, numbers, G = [], [], [], {"turns": 0, "seconds": 0.}, []
    for a, J, arm in stretches:
        if alone:
            a, J = a - HALF, {k: np.concatenate([np.repeat(v[:1], HALF, 0), v]) for k, v in J.items()}
        if len(J["ls"]) < HALF or not arm:
            numbers["no arm"] = numbers.get("no arm", False) or not arm
            continue
        m = measure(J, arm)
        m["seconds"] -= alone * HALF / FPS
        s, T = max(m["seconds"], 3. if alone else 0.), m["turns"]
        numbers.update(turns=numbers["turns"] + len(T), seconds=round(numbers["seconds"] + m["seconds"], 1))
        G += [{**g, "at": a + g["at"], "stop": a + g["stop"]} for g in m["gestures"]]
        if len(T) > s + SPARE or m["busy"] > BUSY:
            much.append(f"the body turns round {len(T)} times in {m['seconds']:.1f} s" + (f", {m['busy']} times within three of them" if len(T) <= s + SPARE else "") + f" (people {s * TURNS / 3:.0f}, hardly ever more than {int(s + SPARE) if len(T) > s + SPARE else BUSY}"
                        + f"): on pictures {', '.join(say(a + t) for t in T[:12])}")
            do.append(REST)
    dead = sorted((g for g in G if g["after"] < STOPS or g["left"] < LEFT), key=lambda g: -g["way"])
    if G:
        numbers.update(gestures=len(G), after=round(float(np.median([g["after"] for g in G])), 1), left=round(float(np.median([g["left"] for g in G])), 2), dead=len(dead))
    if 2 * len(dead) > len(G):                                 # one of two that stops dead is no habit
        g = dead[0]
        little.append(f"the {g['hand']} hand stops on picture {say(g['stop'])}, and everything with it: in the half second after it shoulders and hand travel on by {g['after']:.1f} hundredths of an arm (people {AFTER:.0f}), and the body keeps "
                      f"{g['left'] * 100:.0f} percent of its speed (people {KEEPS * 100:.0f})" + (f". So do {len(dead) - 1} more of {len(G)} gestures" if len(dead) > 1 else ""))
        do.append(GO_ON)
    if lift:
        t, side, cm = max(lift, key=lambda q: q[2])
        much.append(f"the {side} shoulder goes up by {cm:.0f} cm on picture {say(t)} while its arm hangs (people 0, hardly ever more than {LIFT:.0f})")
        do.append(DOWN)
    return {"is": 1 if much else -1 if little else 0, "why": "; ".join(much + little), "do": ". ".join(dict.fromkeys(do)), "numbers": numbers}


def line(name, r):
    n = r["numbers"]
    if not n["seconds"]:
        return f"{'-':12}{name}: cannot be measured: " + ("one never sees an elbow and a wrist, so nobody knows how large this person is. Do you know it? arm=PIXELS in a table" if n.get("no arm") else "too short, or a walk, a fall, a blow")
    out = f"{WORDS[r['is']]:12}{name}: turns round {n['turns']} times in {n['seconds']:.1f} s (people {n['seconds'] * TURNS / 3:.0f})"
    out += f"; after {n['gestures']} gesture{'s' if n['gestures'] > 1 else ''} it goes on by {n['after']:.1f} (people {AFTER:.0f}) with {n['left'] * 100:.0f} percent of the speed ({KEEPS * 100:.0f})" if "gestures" in n else "; no gesture of a hand"
    return out + (f"\n{'':12}{r['why'][0].upper()}{r['why'][1:]}\n{'':12}{r['do']}" if r["is"] else "")


def meant(M, name, who):
    """The reason that somebody has written into the shot, or into a chart of this person: at least four words. name: a shot or a take."""
    s = next((s for s in M.shots() if s["shot"] == name), None)
    charts = [read(M.home / "charts" / f"{t}.json") for t in ([t for w, t in s["every"] if w == who] if s else [name])]
    return next((str(w["living"]) for w in [(s or {}).get("row", {}).get("meant") or {}, *(q.get("without") or {} for c in charts for q in [c, *(c.get("and") or ())])] if len(str(w.get("living", "")).split()) > 3), "")


def called(M, takes_):
    """How the pictures of a shot or a take are called: with the drawing of the chart that lies there. takes_: [(take, the picture on which it begins)]"""
    K = {b + r["at"]: f"{r['is']} of {t}" for t, b in takes_ for q in [read(M.home / "charts" / f"{t}.json")] for r in q.get("drawings", ()) if r.get("is") not in (None, "between", "breakdown", "start")}
    return lambda t: f"{t}" + (f" ({K[k]})" if K and abs((k := min(K, key=lambda k: abs(k - t))) - t) < 3 else "")


def take(M, name):
    """{who: what judge() says} for one take of a film of this skill, or a sentence why it is not measured."""
    import gzip
    c = read(M.home / "charts" / f"{name}.json")
    if hits := kinds(c) & {*NOT, "curves"}:
        return f"not measured: {', '.join(sorted(hits))}. Weight, ground and blows decide there, not a gesture"
    t = json.loads(gzip.decompress(M.take_file(name).read_bytes()))
    if any(len(p["rows"]) < 2 for p in t["people"].values()):
        return "one held drawing: only its shot can be measured"
    return {w: judge([(0, *of_take(t, w))], called(M, [(name, 0)]), lifts(t, w), True) for w in t["people"]}


def shot(M, name):
    """{who: what judge() says} for everybody in a shot of a film of this skill."""
    import gzip
    out, rows = {}, M.shot(name)["row"].get("people", ())
    for who, S in of_shot(M, name).items():
        mine = [(r["take"], int(r.get("from", 0)), r) for r in rows if r.get("who") == who and r.get("take")]
        L = [(b + t, side, cm) for k, b, r in mine if not kinds(read(M.home / "charts" / f"{k}.json")) & {*NOT, "curves"} for t, side, cm in lifts(json.loads(gzip.decompress(M.take_file(k).read_bytes())), who) if r.get("enters", 0) <= b + t < min(r.get("leaves", 10 ** 9), M.shot(name)["n"])]
        out[who] = judge(S, called(M, [q[:2] for q in mine]), L)
    return out


def main(W):
    o = dict(w.split("=", 1) for w in W if "=" in w and not Path(w).exists())
    W = [w for w in W if w.partition("=")[0] not in o]
    if not W or set(o) - {"fps", "arm", "shots"}:
        print(__doc__)
        return 2
    file, rest, R = Path(W[0]), W[1:], []
    if not file.exists():
        raise Wrong(f"there is no {file}")
    if file.is_dir():
        from material import Material
        M = Material(file)
        names = rest or [s["shot"] for s in M.shots()]
        if not M.made:
            for n in names:
                s = M.shot(n)
                R += [(f"{n} {w}, from picture {a}", judge([(a, J, arm)])) for w, a, J, arm in ((w, a - s["first"], J, arm) for w, a, J, arm in of_movie(M.movie, s["first"], s["first"] + s["n"] - 1, ()))]
        for n in names if M.made else ():
            own = n in {s["shot"] for s in M.shots()}
            if not own and not M.take_file(n).exists():
                raise Wrong(f"{file} has neither a shot nor a take {n}")
            q = shot(M, n) if own else take(M, n)
            if isinstance(q, str):
                print(f"{'-':12}{n}: {q}")
                continue
            for w, r in q.items():
                why = r["is"] and meant(M, n, w)
                R.append((f"{n} {w}" + (f", meant so: {why}" if why else ""), {**r, "is": 0} if why else r))
    elif file.suffix.lower() == ".csv":
        R = [(f"{w}, from picture {a}", judge([(a, J, arm)])) for w, a, J, arm in of_table(file, float(o.get("fps", FPS)), float(o.get("arm", 0)))]
    else:
        a, _, b = (rest or ["0"])[0].partition("-")
        cuts = [int(r["first"]) for r in csv.DictReader(open(o["shots"], encoding="utf-8"))] if "shots" in o else None
        R = [(f"{w}, from picture {a}", judge([(a, J, arm)])) for w, a, J, arm in of_movie(file, int(a), int(b) if b else None, cuts)]
    for name, r in R:
        print(line(name, r))
    n, blind = [sum(r["is"] == k and r["numbers"]["seconds"] > 0 for _, r in R) for k in (-1, 0, 1)], sum(not r["numbers"]["seconds"] for _, r in R)
    nobody = not sum(n) and not file.is_dir()                  # in a film of this skill whoever walks or stands in one drawing is no riddle
    print(f"{'LOOK' if n[0] + n[2] or nobody else 'OK'} {n[0]} too little, {n[2]} too much, {n[1]} like people{f', {blind} cannot be measured' if blind else ''}\nThis cannot tell: why somebody moves, and whether it is drawn well. Six of 100 pieces of a recording get an alarm too, and half of all stiff gestures pass: look at the clip.")
    return int(bool(n[0] + n[2]) or nobody)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        if type(e).__name__ != "Wrong":                        # the film machine and the material have a Wrong of their own
            raise
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
