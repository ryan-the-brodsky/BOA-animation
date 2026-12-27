"""Draws a row of the table (or a pose that was read) as a plain solid figure, so that a person can judge it. Left arm blue, right arm orange."""
import numpy as np
try: import cv2
except ImportError: cv2 = None                                       # only the pictures need it
from shape import SIDES, unit
L = dict(waist=.17, chest=.33, neck=.10, head=.13, shoulder=.185, hip=.095, upper=.30, fore=.255, hand=.17, thigh=.43, shin=.43, foot=.17)   # metres, a man of 1.75


def frame(up, turn=0.):
    z = unit(np.array(up, float)); x = np.array([np.cos(turn), np.sin(turn), 0]); x = unit(x - (x @ z) * z); return np.stack([x, np.cross(z, x), z], 1)


def points(f):
    """Joints in metres, seen from the person: x to their left, y backward, z up; the hips at 0."""
    g = {k: np.asarray(v, float).reshape(-1) for k, v in f.items() if k != 'known'}; P = {}; pel = frame(g['pelvis']); C = frame(g['chest'], np.arctan2(*g['twist'])); o = np.zeros(3)
    P['hips'] = o; P['waist'] = o + pel[:, 2] * .10; P['breast'] = P['waist'] + unit(pel[:, 2] + C[:, 2] * 1.5) * L['waist']; P['neck'] = P['breast'] + C[:, 2] * L['chest'] - C[:, 1] * .01
    face, crown = unit(C @ g['face']), unit(C @ g['crown']); P['skull'] = P['neck'] + unit(C[:, 2] * 1.2 + crown - C[:, 1] * .25) * L['neck']; P['head'] = P['skull'] + crown * L['head'] * .62 + face * .035; P['crown'] = P['head'] + crown * .12; P['nose'] = P['head'] + face * .115 - crown * .02; P['chin'] = P['head'] + face * .06 - crown * .125
    for s, q in zip(SIDES, (1, -1)):
        u = C @ g[s + 'upper']; up = np.clip((g[s + 'upper'][2] + .5) / 1.5, 0, 1); P[s + 'shoulder'] = P['neck'] + C @ np.array([q * L['shoulder'], .0, -.055 + .07 * up]); P[s + 'elbow'] = P[s + 'shoulder'] + unit(u) * L['upper']; P[s + 'wrist'] = P[s + 'elbow'] + unit(C @ g[s + 'fore']) * L['fore']
        h = g[s + 'hand']; h = g[s + 'fore'] if not np.isfinite(h).all() else h; P[s + 'tip'] = P[s + 'wrist'] + unit(C @ h) * L['hand']
        P[s + 'hip'] = pel @ np.array([q * L['hip'], 0, -.02]); P[s + 'knee'] = P[s + 'hip'] + unit(g[s + 'thigh']) * L['thigh']; P[s + 'ankle'] = P[s + 'knee'] + unit(g[s + 'shin']) * L['shin']; w = unit(np.array([g[s + 'thigh'][0] * .3 + q * .12, -1, 0])); P[s + 'toe'] = P[s + 'ankle'] + w * L['foot'] - [0, 0, .05]
    return P


GREY, HEAD, LEFT, RIGHT, LEG = (176, 168, 160), (205, 214, 226), (206, 160, 96), (92, 150, 232), (140, 132, 124)
BONES = [('hips', 'waist', .125, .115, LEG), ('waist', 'breast', .115, .13, GREY), ('breast', 'neck', .135, .085, GREY), ('neck', 'skull', .055, .05, HEAD)]
for _s, _c in (('left ', LEFT), ('right ', RIGHT)):
    BONES += [('breast', _s + 'shoulder', .11, .062, GREY), (_s + 'shoulder', _s + 'elbow', .056, .043, _c), (_s + 'elbow', _s + 'wrist', .043, .03, _c), (_s + 'wrist', _s + 'tip', .036, .02, HEAD), (_s + 'hip', _s + 'knee', .085, .06, LEG), (_s + 'knee', _s + 'ankle', .058, .04, LEG), (_s + 'ankle', _s + 'toe', .045, .035, LEG)]


def draw(f, w=300, h=400, turn=30., high=8., scale=None, whole=True, ground=None):
    """turn: degrees; 0 = seen from the front, positive = the camera stands more to the person's left."""
    P = points(f); a, b = np.radians(turn), np.radians(high); fwd = np.array([-np.sin(a) * np.cos(b), np.cos(a) * np.cos(b), -np.sin(b)]); r = np.array([np.cos(a), np.sin(a), 0]); u = np.cross(r, fwd); k = scale or (h / 1.95 if whole else h / 1.15); mid = np.array([w / 2, h * (.50 if whole else .74)])
    im = np.full((h * 2, w * 2, 3), 246, 'u1'); px = lambda p: (np.array([p @ r, -(p @ u)]) * k + mid) * 2; parts = []
    for n, m, ra, rb, c in BONES: A, B = P[n], P[m]; parts.append((((A + B) / 2) @ fwd, px(A), px(B), ra * k * 2, rb * k * 2, c))
    parts.append((P['head'] @ fwd - .02, px(P['crown'] - (P['crown'] - P['head']) * .55), px(P['chin'] + (P['head'] - P['chin']) * .35), .098 * k * 2, .062 * k * 2, HEAD)); parts.append((P['nose'] @ fwd - .03, px(P['nose']), px(P['nose']), .02 * k * 2, .02 * k * 2, (150, 160, 200)))
    if ground is not None: y = int(px(np.array([0, 0, ground]))[1]); cv2.line(im, (0, y), (w * 2, y), (190, 190, 190), 2)
    for _, A, B, ra, rb, c in sorted(parts, key=lambda q: -q[0]):
        d = B - A; n = np.linalg.norm(d); e = np.array([-d[1], d[0]]) / n if n > 1e-6 else np.array([0, 0.]); q = np.round(np.array([A + e * ra, B + e * rb, B - e * rb, A - e * ra])).astype(int)
        for grow, col in ((3, (70, 70, 70)), (0, c)):
            cv2.circle(im, tuple(np.round(A).astype(int)), int(ra + grow), col, -1, cv2.LINE_AA); cv2.circle(im, tuple(np.round(B).astype(int)), int(rb + grow), col, -1, cv2.LINE_AA); g = np.array([A + e * (ra + grow), B + e * (rb + grow), B - e * (rb + grow), A - e * (ra + grow)]); cv2.fillConvexPoly(im, np.round(g).astype(int), col, cv2.LINE_AA)
    return cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)


def label(im, *lines):
    for i, t in enumerate(lines): cv2.putText(im, t, (6, 16 + 15 * i), cv2.FONT_HERSHEY_SIMPLEX, .42, (40, 40, 40), 1, cv2.LINE_AA)
    return im
