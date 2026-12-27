"""Cards for the question "moves": the largest movement of a shot in six pictures, cut out so large that one sees the whole of whoever moves. For films of which there is only the file; for films made here the
programs movement, path and swing measure the body itself. Page: systems/4-movement.md"""
from pathlib import Path

import cv2
import numpy as np

import exam_scenes
from material import card

LEAST, MOST = 10, 34                                           # pictures that a strip lasts
WIDE = 440                                                     # of one of its six pictures


def stretch(d):
    """(first, last) picture of the liveliest stretch: from where it begins to where it has come to rest. d: how much changes from each picture to the next."""
    n = len(d)
    if n < 4:
        return 0, n
    e = np.convolve(np.minimum(d, np.percentile(d, 97)), np.ones(5) / 5, "same")      # drawings stand for two or three pictures: that is no rest
    i = int(e.argmax())
    a = b = i
    low = .18 * e[i]
    while b - a < MOST and (a > 0 and e[a - 1] > low or b < n - 1 and e[b + 1] > low):
        left, right = e[a - 1] if a > 0 else -1, e[b + 1] if b < n - 1 else -1
        if left >= right:
            a -= 1
        else:
            b += 1
    while b - a < LEAST and (a > 0 or b < n - 1):
        a, b = max(0, a - 1), min(n - 1, b + 1)
    return a, b + 1


def strip(M, s, file):
    """Six pictures of the liveliest stretch, or None if nothing moves."""
    small = M.small()[s["first"]:s["first"] + s["n"]].astype(np.int16)
    if len(small) < 6:
        return None
    d = np.abs(np.diff(small, axis=0))
    d = np.minimum((d > 9).mean(1), .5) + .02 * d.mean(1)      # a camera that glides does not hide a person who gets up
    if d.max() < .02:
        return None
    a, b = stretch(d)
    F = [int(round(x)) for x in np.linspace(a, b, 6)]
    P = M.pictures([(s["shot"], f) for f in F], wide=1280)
    P = [P[s["shot"], min(f, s["n"] - 1)] for f in F if (s["shot"], min(f, s["n"] - 1)) in P]
    return sheet(P, file) if len(P) == 6 else None


def sheet(P, file):
    """Six pictures, cut out round what moves."""
    h, w = P[0].shape[:2]
    m = np.max([np.abs(q.astype(np.int16) - P[0]).max(2) for q in P[1:]], axis=0) > 28
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5)))
    ys, xs = np.where(m)
    if len(xs) < 150:
        return None
    x0, x1, y0, y1 = np.percentile(xs, 2), np.percentile(xs, 98), np.percentile(ys, 2), np.percentile(ys, 98)
    k = min(w, max(1.5 * (x1 - x0), 1.5 * (y1 - y0) * w / h, .5 * w))      # room round it: whether the shoulder takes part one sees only with the shoulder
    x, y = np.clip((x0 + x1 - k) / 2, 0, w - k), np.clip((y0 + y1 - k * h / w) / 2, 0, h - k * h / w)
    cut = [cv2.resize(q[int(y):int(y + k * h / w), int(x):int(x + k)], (WIDE, round(WIDE * h / w)), interpolation=cv2.INTER_AREA) for q in P]
    return card(file, cut, across=2, letters=[str(i) for i in range(1, 7)])


def cards(M, pieces, folder):
    out, J = [], {}
    for k, v in ({} if M.made else M.joints()).items():        # who.py may have read several pictures of a shot: nobody is there only if nobody is on any of them
        J.setdefault(k.rpartition("_")[0], {}).update(v)
    for p in pieces if not M.made else ():
        if J.get(p.key) == {}:                                 # somebody has looked who is there: nobody. Fire, rain and clouds need no shoulder
            continue
        if f := strip(M, M.shot(p.key), Path(folder) / f"moves-{p.key}.jpg"):
            out.append(dict(key=p.key, piece=p.key, shot=p.key, seconds=p.seconds, file=str(f)))
    return out


def planted(folder):
    """The people of the kit, and the example film. What is faulty: one drawing that is shifted, raised or tilted, an arm without its body, legs under a body on rails, a thing that nobody carries."""
    out = []
    for name, truth, P, _ in exam_scenes.scene("moves"):
        out.append(({"key": name, "file": str(sheet(P, Path(folder) / f"moves-{len(out)}.jpg"))}, truth))
    for name, (bad, P) in exam_scenes.film().items():
        out.append(({"key": name, "file": str(sheet(P, Path(folder) / f"moves-{len(out)}.jpg"))}, {"how": [2]} if bad else {}))
    return out
