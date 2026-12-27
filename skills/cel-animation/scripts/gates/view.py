"""Cards for the question "view": the two pictures of a cut. Is the place still the same, and does the second picture show anything new?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2
import numpy as np
import pictures as Q


def cards(m, pieces, d):
    return Q.cuts(m, pieces, "view", d)


def noon(p, much=1.):
    """The same picture at noon: blue sky, cold bright light."""
    h = cv2.cvtColor(p, cv2.COLOR_BGR2HSV)
    n, L, box, _ = cv2.connectedComponentsWithStats(cv2.inRange(h, (3, 70, 190), (18, 190, 255)))
    sky = np.isin(L, [i for i in range(1, n) if box[i][cv2.CC_STAT_AREA] > .02 * L.size])      # not the faces, they have nearly its colour
    a = np.clip(p.astype(np.float32) * (1.38, 1.3, 1.15), 0, 255)
    a[sky] = (235, 190, 120)
    return (p * (1 - much) + a * much).astype(np.uint8)


def night(p):
    return np.clip(p.astype(np.float32) * (.55, .36, .28), 0, 255).astype(np.uint8)


def gone(p, x0, y0, x1, y1):
    """A piece of the picture painted over with what is beside it."""
    small = cv2.resize(p, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    M = np.zeros(small.shape[:2], np.uint8)
    H, W = M.shape
    M[int(y0 * W):int(y1 * W), int(x0 * W):int(x1 * W)] = 255
    full = cv2.resize(cv2.inpaint(small, M, 5, cv2.INPAINT_TELEA), (p.shape[1], p.shape[0]), interpolation=cv2.INTER_CUBIC)
    B = cv2.GaussianBlur(cv2.resize(M, (p.shape[1], p.shape[0])), (0, 0), 4)[..., None] / 255.
    return (p * (1 - B) + full * B).astype(np.uint8)


def smashed(p, x, y, w, h):
    """A window that is broken: black holes with corners and cracks."""
    p, r, W = p.copy(), np.random.default_rng(3), p.shape[1]
    X, Y, A, B = x * W, y * W, w * W, h * W
    a = np.sort(r.uniform(0, 2 * np.pi, 13))
    q = np.stack([X + np.cos(a) * A * r.uniform(.45, 1., 13), Y + np.sin(a) * B * r.uniform(.45, 1., 13)], 1).astype(np.int32)
    cv2.fillPoly(p, [q], (25, 20, 22), cv2.LINE_AA)
    for v in q:
        cv2.line(p, tuple(int(k) for k in v), (int(X + 1.5 * (v[0] - X)), int(Y + 1.5 * (v[1] - Y))), (235, 235, 235), 2, cv2.LINE_AA)
    return p


def planted(d):
    s = Q.Stage()
    P = s.get([("101", 0), ("101", 100), ("101", 150), ("102", 5), ("102", 60), ("102", 140), ("103", 0), ("103", 100), ("103", 143), ("104", 0), ("104", 178)])
    sits, stands, turned = P["101", 100], P["104", 178], P["101", 150]
    ann, both, right = lambda p: Q.near(p, .32, .24, .6), lambda p: Q.near(p, .5, .25, .7), lambda p: Q.near(p, .78, .2, .44)
    sign = (.485, .1, .575, .53)
    out = []

    def add(name, a, b, **t):
        out.append((dict(key=name, shot=name, seconds=2, file=Q.pair(d / f"{name}.jpg", a, b)), t))
    add("v01", sits, both(noon(turned)), place=[2])
    add("v02", P["103", 143], night(P["104", 0]), place=[2])
    add("v03", noon(stands), both(stands), place=[2])
    add("v04", stands, both(gone(stands, *sign)), place=[3])
    add("v05", smashed(stands, .895, .07, .03, .07), right(stands), place=[3])
    add("v06", right(gone(sits, .84, .16, .96, .215)), sits, place=[3])
    add("v07", sits, Q.near(turned, .5, .28, .95), new=[3])
    add("v08", P["103", 100], Q.near(P["103", 143], .5, .28, .93), new=[3])
    add("v09", P["102", 5], Q.near(P["102", 60], .52, .3, .92), new=[3])
    add("v10", stands, stands, new=[3])
    add("v11", sits, P["102", 5])                              # from here on everything is right
    add("v12", P["102", 140], P["103", 0])
    add("v13", P["103", 143], P["104", 0])
    add("v14", sits, ann(turned))
    add("v15", ann(stands), stands)
    add("v16", noon(sits), right(noon(sits)))
    add("v17", smashed(stands, .895, .07, .03, .07), right(smashed(stands, .895, .07, .03, .07)))
    add("v18", night(P["103", 143]), night(P["104", 0]))
    add("v19", Q.near(sits, .68, .25, .4), P["103", 0])
    add("v20", P["103", 100], P["102", 60])
    add("v21", stands, right(stands))
    s.close()
    return out
