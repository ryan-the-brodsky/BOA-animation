"""Cards for the question "filmed": ten neighbouring drawings of one large movement and for how long each of them stands, cut so that as many standing poses as possible lie in it. The gate rotoscope.py counts pictures and steps; whether somebody has decided on
the poses, only an eye can say. Page: systems/8-dance-stunt-fight-fall.md"""
from pathlib import Path

import cv2
import numpy as np

import moving
import rotoscope as R
from material import card

MANY, TALL = 10, 300                                           # drawings on a card, points that one of them is high
PARTS = {"left arm": ("left elbow", "left wrist"), "right arm": ("right elbow", "right wrist"), "left leg": ("left knee", "left ankle"), "right leg": ("right knee", "right ankle"), "trunk": ("neck", "left shoulder", "right shoulder")}
REMARK = [0, 1, 1, 1, 0, 0]                                    # what the answers of the form weigh in a film: on real films this question cried wolf at 5 of 12 drawn movements, so it may only point; refusing is the business of rotoscope.py, which measures
FAR, WHOLE = .6, 3                                             # trunk lengths that a part goes; so many of these five parts, and it is a movement of the whole body


def whole(names, X):
    """Do at least three of arms, legs and trunk go far? A gesture is no dance."""
    way = np.sqrt((np.diff(X, axis=0) ** 2).sum(-1)).sum(0)
    return sum(any(n in names and way[names.index(n)] >= FAR for n in p) for p in PARTS.values()) >= WHOLE


def stretch(X, hold):
    """Ten neighbouring drawings in which as many poses as possible stand, and most happens between them. A pose at the very edge counts half: with nothing after it, it was read as the end of a filmed movement (2 of 5 false alarms)."""
    s, n = np.r_[[R.rms(b - a) for a, b in zip(X, X[1:])], 0.], min(MANY, len(X))
    good = lambda a: sum((h >= R.STAND) * (.5 if i in (0, n - 1) else 1.) for i, h in enumerate(hold[a:a + n]))
    a = max(range(len(X) - n + 1), key=lambda a: (min(3., good(a)), float(s[a:a + n - 1].sum())))
    return list(range(a, a + n))


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        take, chart = moving.read(p.about["file"]), moving.chart_of(p)
        if moving.kinds(chart) & R.EVEN_BY_NATURE or take.get("rough"):
            continue
        for who, T in moving.tracks(take).items():
            if not {"neck", "hips middle"} <= set(T.world):
                continue
            rows, X, n, _ = R.of_take(take, T)
            if len(rows) < R.DRAWINGS or not whole([j for j in R.JOINTS if j in T.world], X):
                continue
            hold = np.diff(np.r_[rows, n]).astype(int)
            which = stretch(X, hold)
            key = f"{p.key}-{who}" if len(take["people"]) > 1 else p.key
            f = moving.strip({**take, "people": {who: take["people"][who]}}, Path(folder) / f"filmed-{key}.jpg", [int(np.searchsorted(T.rows, rows[i])) for i in which], tall=TALL, across=5, letters=[f"{k}   stands {hold[i]}" for k, i in enumerate(which, 1)])
            out.append({"key": key, "piece": p.key, "shot": p.shots[0], "file": str(f), "seconds": p.seconds, "weights": {"how": REMARK}})
    return out


# -------------------------------------------------------------------- the exam
def doll(X, box):
    """Joints (R.JOINTS, seen from a slant, y down) as a plain grey person."""
    k = TALL / (box[3] - box[1])
    im = np.full((TALL, max(round((box[2] - box[0]) * k), 120), 3), 246, np.uint8)
    J = {n: (np.array(p) - box[:2]) * k for n, p in zip(R.JOINTS, X)}
    dot = lambda p: (int(round(p[0])), int(round(p[1])))
    axis = J["neck"] - (J["left hip"] + J["right hip"]) / 2
    J["head"] = J["neck"] + axis / max(np.linalg.norm(axis), 1e-6) * .42 * k
    for s, dark in ("right", (150, 138, 128)), ("left", (112, 100, 92)):
        for a, b, wide in ("hip", "knee", .24), ("knee", "ankle", .17), ("shoulder", "elbow", .17), ("elbow", "wrist", .13):
            cv2.line(im, dot(J[f"{s} {a}"]), dot(J[f"{s} {b}"]), dark, max(2, int(wide * k)), cv2.LINE_AA)
        if s == "right":
            cv2.fillConvexPoly(im, cv2.convexHull(np.array([dot(J[n]) for n in ("left shoulder", "neck", "right shoulder", "right hip", "left hip")], np.int32)), (132, 120, 110), cv2.LINE_AA)
            cv2.line(im, dot(J["neck"]), dot(J["head"]), (170, 160, 150), max(2, int(.16 * k)), cv2.LINE_AA)
            cv2.circle(im, dot(J["head"]), int(.25 * k), (170, 160, 150), -1, cv2.LINE_AA)
    return im


def planted(folder):
    """Twenty-four lively recordings as plain grey people: every second one played evenly on twos, the others from pose to pose, with the poses pushed."""
    out, seen = [], set()
    for way, what, t, X in sorted([(np.abs(np.diff(R.at(t, X, np.arange(0, 60, 3) / 24.), axis=0)).sum(), what, t, X) for what, t, X in R.recorded()], key=lambda q: -q[0]):
        if what in seen or "walk" in what.lower() or len(out) == 24:
            continue
        seen.add(what)
        traced, X = len(out) % 2 == 0, R.seen(X, (37 * len(out)) % 60)
        T, Y, n = R.played(t, X, 2) if traced else R.posed(t, X, 10, push=1.45)
        a = 6 if traced else 3
        Y, hold = Y[a:a + MANY], np.diff(np.r_[T, n]).astype(int)[a:a + MANY]
        lo, hi = Y.reshape(-1, 2).min(0) - .75, Y.reshape(-1, 2).max(0) + .25
        f = card(Path(folder) / f"filmed-{len(out):02d}.jpg", [doll(y, (*lo, *hi)) for y in Y], across=5, letters=[f"{k}   stands {h}" for k, h in enumerate(hold, 1)])
        out.append((dict(key=f"{len(out):02d}", file=str(f)), {"how": [1]} if traced else {}))
    return out
