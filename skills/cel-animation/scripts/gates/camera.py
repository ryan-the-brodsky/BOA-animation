"""Cards for the question "camera": this shot among other pictures of the same room. Where do we look from, and does the room lean?"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2
import numpy as np
import pictures as Q
from material import card, sha

OTHERS = 3


def one(file, key, mine, others):
    """Four pictures in an order that says nothing. -> (file, number of the one that is asked about)"""
    r = random.Random(sha(key, "place"))
    i, P = r.randrange(len(others) + 1), [Q.fit(p, 450) for p in others]
    P.insert(i, Q.fit(mine, 450))
    return str(card(file, P, across=2, letters=[str(k + 1) for k in range(len(P))])), i


def choices(n, i):
    """The answers of this card, and what each of them weighs: only the shot that is asked about can be at fault here, the others have cards of their own."""
    T = ["in none of them: floors and walls lie as they should", *[f"in picture {k + 1}" for k in range(n)], "I cannot see it: too little of the room is in the pictures"]
    return T, [0, *[2 if k == i else 0 for k in range(n)], 0]


def cards(m, pieces, d):
    S, out = m.shots(), []
    where = lambda s: (s["scene"], s["place"].split("_")[0] if s["place"] else None)
    by = {}
    for s in S:
        by.setdefault(where(s), []).append(s)
    want = {}
    for p in pieces:
        s = m.shot(p.shots[0])
        mates = [q for q in by[where(s)] if q["shot"] != s["shot"] and q["n"] > 12]
        if len(mates) >= 2:
            k = S.index(s)
            want[p.key] = s, sorted(sorted(mates, key=lambda q: abs(S.index(q) - k))[:6], key=lambda q: sha(p.key, q["shot"]))[:OTHERS]
    at = lambda s: (s["shot"], s["n"] // 2)
    G = m.pictures(list({at(q) for s, M in want.values() for q in [s, *M]}), 560) if want else {}
    for p in pieces:
        if p.key in want and all(at(q) in G for q in [want[p.key][0], *want[p.key][1]]):
            s, M = want[p.key]
            f, i = one(d / f"camera-{p.key}.jpg", p.key, G[at(s)], [G[at(q)] for q in M])
            T, W = choices(len(M) + 1, i)
            out.append(dict(key=p.key, shot=s["shot"], seconds=p.seconds, file=f, choices={"leans": T}, weights={"leans": W}))
    return out


def turned(p, degrees):
    """The camera held at a slant, without empty corners."""
    h, w = p.shape[:2]
    a = abs(np.radians(degrees))
    k = np.cos(a) + w / h * np.sin(a)
    return cv2.warpAffine(p, cv2.getRotationMatrix2D((w / 2, h / 2), degrees, k), (w, h), flags=cv2.INTER_CUBIC)


def planted(d):
    s, out = Q.Stage(), []
    P = s.get([("101", 100), ("102", 60), ("103", 60), ("104", 178), ("101", 0), ("104", 3), ("102", 5), ("watch", 60)])
    A = list(P.values())
    crop = [A[0], A[1], A[2], Q.near(A[3], .5, .27, .75), Q.near(A[4], .7, .25, .55), Q.near(A[5], .32, .28, .62), A[6], Q.near(A[7], .6, .3, .7)]
    for n, (i, deg) in enumerate([(0, 14), (3, -14), (1, 11), (4, 9), (5, -8), (7, 7), (0, -7), (3, 10)] + [(i, 0) for i in range(8)] + [(0, 1.5), (3, -1.5)], 1):
        key = f"c{n:02d}"
        rest = random.Random(n).sample([k for k in range(len(crop)) if k != i], OTHERS)
        f, at = one(d / f"{key}.jpg", key, turned(crop[i], deg) if deg else crop[i], [crop[k] for k in rest])
        T, W = choices(OTHERS + 1, at)
        out.append((dict(key=key, shot=key, seconds=3, file=f, choices={"leans": T}, weights={"leans": W}), {"leans": [at + 1]} if abs(deg) > 5 else {}))
    s.close()
    return out
