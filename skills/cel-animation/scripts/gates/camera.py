"""Cards for the question "camera": four shots of one place side by side. Does the place lean in one of them?"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2
import numpy as np
import pictures as Q
from material import card, sha

OTHERS = 3                                                     # healthy pictures beside a planted one


def one(file, pictures):
    return str(card(file, [Q.fit(p, 450) for p in pictures], across=2, letters=[str(k + 1) for k in range(len(pictures))]))


def choices(names):
    """The answers of a card, what each of them weighs and what it says to the one who repairs it."""
    say = "shot {}: the place leans, and not in the other shots of the scene: door frames, corners and floor are at a slant. Hold the camera straight, or say in the storyboard why it tilts"
    T = ["in none of them: floors and walls lie as they should", *[f"in picture {k + 1}" for k in range(len(names))], "I cannot see it: too little of the place is in the pictures"]
    return dict(choices={"leans": T}, weights={"leans": [0, *[2] * len(names), 0]}, says={"leans": ["", *[say.format(n) for n in names], ""]})


def groups(S):
    """Four and four shots of one place, each shot once; the last group is filled up with shots that were there already."""
    out, by = [], {}
    for s in S:
        by.setdefault((s["place"] or "").split("_")[0], []).append(s)
    for L in by.values():
        for i in range(0, len(L), 4):
            g = L[i:i + 4]
            g += [s for s in L if s not in g][:4 - len(g)]
            if len(g) > 2:                                     # with nothing beside it nobody can say what is level here
                out.append(random.Random(sha([s["shot"] for s in g])).sample(g, len(g)))
    return out


def cards(m, pieces, d, only=()):
    out = []
    for p in pieces:
        G = groups([m.shot(k) for k in p.shots if m.shot(k)["n"] > 12 and (not only or k in only)])
        P = m.pictures([(s["shot"], s["n"] // 2) for g in G for s in g], 450) if G else {}
        for i, g in enumerate(G, 1):
            if all((s["shot"], s["n"] // 2) in P for s in g):
                out.append(dict(key=f"{p.key}-{i}", piece=p.key, shot=g[0]["shot"], seconds=p.seconds, file=one(d / f"camera-{sha(p.key)[:6]}-{i}.jpg", [P[s["shot"], s["n"] // 2] for s in g]), **choices([s["shot"] for s in g])))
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
        at, four = n % 4, [crop[k] for k in rest]
        four.insert(at, turned(crop[i], deg) if deg else crop[i])
        out.append((dict(key=key, shot=key, seconds=3, file=one(d / f"{key}.jpg", four), **choices("1234")), {"leans": [at + 1]} if abs(deg) > 5 else {}))
    s.close()
    return out
