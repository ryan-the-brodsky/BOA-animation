"""Legs and feet of everybody whose legs are in the picture: how many, and whether each is one leg from the hip to the shoe. Which way a knee bends is not asked: the stage refuses a wrong one,
and checkers saw only 2 of 6."""
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D
from material import sha

MOST = 1                                                        # drawings of one person in one shot: a second one if the feet are elsewhere
SIDES = ("left", "right")


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        Q = [q for q in D.in_shot(M, p, 3) if legs_seen(q)]
        Q = Q[:MOST] + [q for q in Q[MOST:] if moved(Q[0], q)][:1]
        P = M.pictures([(q["shot"], q["f"]) for q in Q], 1920) if Q else {}
        for q in Q:
            im = lower(q, P[q["shot"], q["f"]])
            if min(im.shape[:2]) < 50:                         # too far away for anybody to see a knee
                continue
            key = f"{p.key}-{q['f']:03d}"
            f = folder / f"legs-{key}.jpg"
            cv2.imwrite(str(f), D.fit(im, 700), [cv2.IMWRITE_JPEG_QUALITY, 90])
            out.append(dict(key=key, piece=p.key, shot=q["shot"], file=str(f), say="", seconds=p.seconds))
    return out


def joint(q, k):
    return q["place"](q["take"]["people"][q["who"]]["drawings"][q["i"]]["joints"][k])


def legs_seen(q):
    inside = lambda v: 0 < v[0] < 1 and 0 < v[1] < 1
    return any(inside(joint(q, f"{w} knee")) and inside(joint(q, f"{w} ankle")) for w in SIDES)


def moved(a, b):
    P = [(q["take"].get("posture") or {}).get(q["who"], {}).get(str(q["at"])) for q in (a, b)]
    return bool(P[0] and P[1]) and max(np.linalg.norm(np.subtract(P[0][f"{w} foot"], P[1][f"{w} foot"])) for w in SIDES) > .15


def lower(q, picture):
    h, w = picture.shape[:2]
    P = np.array([joint(q, k) for k in ("hips middle", "spine bottom", *(f"{s} {j}" for s in SIDES for j in ("hip", "knee", "ankle", "ball of foot")))]) * (w, h)
    m = .16 * max(np.ptp(P[:, 0]), np.ptp(P[:, 1])) + 10
    x0, y0, x1, y1 = [int(v) for v in (*np.maximum(P.min(0) - (m, m * .3), 0), *np.minimum(P.max(0) + m, (w, h)))]
    return picture[y0:y1, x0:x1]


# -------------------------------------------------------------------- the exam
def _tube(shape, P, r):
    a = np.zeros(shape[:2], np.uint8)
    cv2.polylines(a, [np.int32(P)], False, 255, int(2 * r), cv2.LINE_AA)
    return a


def _put(base, part):
    a = part[:, :, 3:] / 255.
    return (part * a + base * (1 - a)).astype(np.uint8)


def spoiled(im, J, how, h):
    """im: the person without paper, J: joints in its pixels, h: the head in pixels"""
    L = {w: [J[f"{w} {k}"] for k in ("hip", "knee", "ankle", "ball of foot")] for w in SIDES}
    w = max(SIDES, key=lambda s: L[s][3][1])                   # the nearer one
    other = SIDES[w == "left"]
    toe = L[w][3] + .5 * (L[w][3] - L[w][2])
    low = _tube(im.shape, [L[w][1], L[w][2], toe], .42 * h)
    cut = lambda mask: np.where(mask[:, :, None] > 0, im, 0).astype(np.uint8)
    rest = np.where(low[:, :, None] > 0, 0, im).astype(np.uint8)
    n, m = im.shape[1], im.shape[0]
    if how == "one leg":
        far = _tube(im.shape, [L[other][0] * .55 + L[other][1] * .45, L[other][1], L[other][2], L[other][3] + .6 * (L[other][3] - L[other][2])], .42 * h)
        far[_tube(im.shape, [L[w][0], L[w][1], L[w][2], toe], .30 * h) > 0] = 0
        return np.where(far[:, :, None] > 0, 0, im).astype(np.uint8)
    if how == "third leg":
        return _put(cv2.warpAffine(cut(_tube(im.shape, [L[w][0] * .4 + L[w][1] * .6, L[w][1], L[w][2], toe], .36 * h)), np.float32([[1, 0, (1 if L[w][3][0] > L[other][3][0] else -1) * .75 * h], [0, 1, -.1 * h]]), (n, m)), im)
    size = {"pieces": .42, "small step": .2}[how]
    return _put(rest, cv2.warpAffine(cut(low), np.float32([[1, 0, size * h], [0, 1, 0]]), (n, m)))


ASKED = {"one leg": ("count", [1]), "third leg": ("count", [2]), "pieces": ("joined", [1]), "small step": ("joined", [1])}


def planted(folder):
    import exam_people as X
    use = ("waits", "hip", "sits", "points", "walks", "crouches", "head low", "leans", "telephone", "cheers", "belly")
    who = ("man", "woman")
    jobs = {n: (q[1], q[2], who[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n in use}
    T, out = X.draw(jobs), []
    plan = [(n, None) for n in use] + [("waits", "one leg"), ("points", "one leg"), ("walks", "one leg"), ("hip", "one leg"), ("sits", "one leg"), ("telephone", "one leg"),
                                       ("cheers", "third leg"), ("waits", "third leg"), ("leans", "third leg"),
                                       ("hip", "pieces"), ("points", "pieces"), ("sits", "pieces"), ("telephone", "small step"), ("cheers", "small step"), ("belly", "small step")]
    for n, how in plan:
        if n not in T:
            continue
        t, w = T[n], jobs[n][2]
        d = t["people"][w]["drawings"][0]
        x0, y0, x1, y1 = d["box"]
        k, b = 900 / (y1 - y0), (x0 - 60, y0 - 20, x1 + 60, y1 + 40)
        im = D.layer(t, w, 0, b, k)
        J = {a: (np.array(v, float) - b[:2]) * k for a, v in d["joints"].items()}
        im = D.on_paper(spoiled(im, J, how, d["head"] * k) if how else im)
        im = im[max(0, int(J["spine bottom"][1] - 20)):]
        P = np.array([J[f"{s} {j}"] for s in SIDES for j in ("hip", "knee", "ankle", "ball of foot")])
        m = d["head"] * k * 1.1
        im = im[:, max(0, int(P[:, 0].min() - m)):int(P[:, 0].max() + m)]
        f = Path(folder) / f"{sha('legs', n, how)}.jpg"
        cv2.imwrite(str(f), D.fit(im, 700), [cv2.IMWRITE_JPEG_QUALITY, 90])
        out.append((dict(key=f"{how or 'ok'} {n}", shot="exam", file=str(f), seconds=1), {**({q: "either" for q in ("count", "joined")} if how != "small step" else {}), ASKED[how][0]: ASKED[how][1]} if how else {}))
    return out
