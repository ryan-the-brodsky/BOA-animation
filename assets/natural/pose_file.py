"""Reads one drawn pose and turns it into the numbers of shape.py. Takes the JSON of the 3D stage, or a plain JSON {"joints": {"left shoulder": [x, y, z], ...}} in metres, z up."""
import json
import numpy as np
from shape import SIDES, features, fit, unit
CHEST = ['spine top', 'neck', 'left collar bone', 'right collar bone']; PELVIS = ['hips middle', 'spine bottom', 'left hip', 'right hip']


def axes(across, up):
    x = unit(np.array(across, float)); z = np.array(up, float); z = unit(z - (z @ x) * x); return np.stack([x, np.cross(z, x), z], 1)


def head(e, cam):
    """The direction of the face and of the crown, out of the angles against the camera."""
    h = e.get('head turned from the camera'); j = {k: np.array(v, float) for k, v in e['joints in the room'].items()}
    if not h or not cam:
        if 'look' in e: f = unit(np.array(e['look'], float)); return f, unit(np.array([0, 0, 1.]) - f[2] * f)
        if 'nose' in j and 'skull on neck' in j: f = unit(j['nose'] - j['skull on neck']); return f, unit(np.array([0, 0, 1.]) - f[2] * f)
        return None, None
    r, u, w = (np.array(cam[k], float) for k in ('right', 'up', 'fwd')); a, b, t = (np.radians(h[k]) for k in ('to_picture_right', 'up', 'tilted_to_picture_right')); fx, fy, fz = np.cos(b) * np.sin(a), np.sin(b), np.cos(b) * np.cos(a)
    face = fx * r + fy * u - fz * w
    if abs(fz) > .12: k = -(np.sin(t) * fx + np.cos(t) * fy) / fz; crown = unit(np.sin(t) * r + np.cos(t) * u - k * w)
    else: n = unit(j['skull on neck'] - j['neck']); crown = unit(n - (n @ face) * face)
    return unit(face), crown


def turned(j, names, rest):
    """How a rigid part of the body is turned from upright: the best fitting of the upright bodies."""
    B = np.array([j[n] for n in names], float); return min((fit(A, B) for A in rest), key=lambda r: r[1])[0]


def people(d, T):
    """{name: features}, each block (1, k). T: the table, for the upright bodies."""
    out = {}
    if 'people' not in d: d = dict(people={'person': {'joints in the room': d.get('joints', d), **({} if 'joints' not in d else {k: v for k, v in d.items() if k != 'joints'})}})
    for n, e in d['people'].items():
        j = {k: np.array(v, float) for k, v in e['joints in the room'].items()}; mid = lambda a: (j['left ' + a] + j['right ' + a]) / 2
        che = turned(j, CHEST, T['chests']) if all(c in j for c in CHEST) else axes(j['left shoulder'] - j['right shoulder'], mid('shoulder') - mid('hip'))
        pel = turned(j, PELVIS, T['pelvises']) if all(c in j for c in PELVIS) else axes(j['left hip'] - j['right hip'], .6 * unit(mid('shoulder') - mid('hip')) + [0, 0, 1.])
        face, crown = head(e, d.get('camera')); known = face is not None
        if not known: face, crown = -che[:, 1], che[:, 2]
        arms, palms = {}, {}
        for s in SIDES:
            h = (e.get('hands in the room') or {}).get(s + 'hand') or {}; fo = j[s + 'wrist'] - j[s + 'elbow']; k = h.get('fingers') or (j[s + 'middle 1'] - j[s + 'wrist'] if s + 'middle 1' in j else fo)
            arms[s] = tuple(np.array(v, float)[None] for v in (j[s + 'elbow'] - j[s + 'shoulder'], fo, k)); palms[s] = h.get('palm')
        legs = {s: tuple(np.array(v, float)[None] for v in ((j[s + 'knee'] - j[s + 'hip'], j[s + 'ankle'] - j[s + 'knee']) if s + 'knee' in j and s + 'ankle' in j else ((0, 0, -1), (0, 0, -1)))) for s in SIDES}
        f = features(pel[None], che[None], face[None], crown[None], arms, legs)
        for s in SIDES: f[s + 'palm'] = (che.T @ unit(np.array(palms[s], float)))[None] if palms[s] is not None else np.full((1, 3), np.nan)
        for s in SIDES:                                                # a hand that lies on something has its angle from the thing, not from the arm
            h = (e.get('hands in the room') or {}).get(s + 'hand') or {}
            if h.get('shape') in ('flat', 'spread') and h.get('palm') and h['palm'][2] < -.8: f[s + 'hand'] = f[s + 'palm'] = np.full((1, 3), np.nan)
        f['known'] = dict(head=known, legs='left knee' in j, palm=palms['left '] is not None); out[n] = f
    return out


def read(path, T): return people(json.load(open(path)), T)
