"""One pose as numbers that can be compared between people of any size: how pelvis, chest, head, arms and legs are turned, seen from the person."""
import numpy as np
SIDES = ('left ', 'right ')
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
FLIP = np.array([-1, 1, 1.])                                          # left becomes right


def yaw(R):
    """The turn about the upright, of matrices (..., 3, 3): the way the across axis points."""
    a = np.arctan2(R[..., 1, 0], R[..., 0, 0]); c, s = np.cos(a), np.sin(a); o = np.zeros_like(a); i = np.ones_like(a)
    return np.stack([np.stack([c, -s, o], -1), np.stack([s, c, o], -1), np.stack([o, o, i], -1)], -2), a


def features(pelvis, chest, face, crown, arms, legs):
    """All in the room. pelvis, chest: (n, 3, 3), turned from upright. face, crown: directions of the head. arms: {'left ': (upper arm, forearm, hand)} as directions; legs: {'left ': (thigh, shin)}.
    Back: a dictionary of (n, k) blocks. In the picture of the person: x to their left, y backward, z up."""
    Y, _ = yaw(pelvis); C, _ = yaw(chest); inv = lambda R, v: np.einsum('...ji,...j->...i', R, v); f = {}
    f['pelvis'] = inv(Y, pelvis[..., :, 2]); f['chest'] = inv(Y, chest[..., :, 2]); t = np.einsum('...ji,...jk->...ik', Y, C); f['twist'] = np.stack([t[..., 1, 0], t[..., 0, 0]], -1)
    f['face'] = inv(chest, unit(face)); f['crown'] = inv(chest, unit(crown)); f['look'] = inv(Y, unit(face))
    for s in SIDES:
        for n, v in zip(('upper', 'fore', 'hand'), arms[s]): f[s + n] = inv(chest, unit(v))
        for n, v in zip(('thigh', 'shin'), legs[s]): f[s + n] = inv(Y, unit(v))
        f[s + 'plumb'] = np.stack([inv(C, unit(arms[s][0]))[..., 2], inv(C, unit(arms[s][1]))[..., 2]], -1)   # upper arm and forearm against the upright: arms hang by their weight
    return f


def mirrored(f):
    g = {}
    for k, v in f.items():
        n = k.replace('left ', '#').replace('right ', 'left ').replace('#', 'right ')
        g[n] = v * np.array([-1, 1.]) if k == 'twist' else v if k.endswith('plumb') else v * FLIP
    return g


def fit(A, B):
    """The turn that brings points A (upright) to points B, whatever the size; and how badly they fit."""
    a, b = A - A.mean(0), B - B.mean(0); na, nb = np.sqrt((a ** 2).sum()), np.sqrt((b ** 2).sum()); U, S, V = np.linalg.svd((a / na).T @ (b / nb)); d = np.sign(np.linalg.det(V.T @ U.T))
    R = V.T @ np.diag([1, 1, d]) @ U.T; return R, float(np.sqrt((((a / na) @ R.T - b / nb) ** 2).sum()))
