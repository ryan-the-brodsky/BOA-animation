"""Where do people carry their elbow when the hand is THERE? Every joint may allow it, and still nobody does it: the hand is held out in front, and the elbow stands out like a wing. In life it points back and down,
and the forearm goes forward. limits.py asks what a joint can do; this asks what 55,000 recorded moments (assets/natural) did with a hand in the same place, seen from the chest. Real people held against all the others: 1.8 of
100 are named. In an older film of ours every third arm was, because its charts had ordered "elbow": "out"."""
import sys
from functools import lru_cache
from pathlib import Path
import numpy as np

HOME = Path(__file__).resolve().parents[2] / "assets" / "natural"
UPPER = .535                                                   # share of the upper arm in the length of an arm
FREE = 40.                                                     # degrees: so far any elbow may go, whatever the hand does (the check begins at 45, chart-limits.csv elbow_least)
STRAIGHT, FEW, SOME = .07, 120, 8                              # arm lengths: an elbow that lies nearer to the line from shoulder to hand points nowhere; so many moments of so many people are needed for an answer
FLIP = np.array([-1, 1, 1.])
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _arm(U, F):
    """Upper arm and forearm as directions -> where the hand is (in arm lengths from the shoulder), which way the elbow points (away from the line between them), and how far it stands off."""
    U, F = unit(U), unit(F)
    H = UPPER * U + (1 - UPPER) * F
    w = unit(H)
    p = UPPER * U - (UPPER * U * w).sum(-1, keepdims=True) * w
    return H, unit(p), np.linalg.norm(p, axis=-1)


@lru_cache(1)
def real():
    """All recorded arms, the right ones mirrored: where the hand is, where the elbow points, whose it is; and the upright chests that natural.py measures with"""
    T = np.load(HOME / "real.npz")
    blocks, e = [str(b) for b in T["blocks"]], np.r_[0, np.cumsum(T["widths"])]
    f = {n: T["moments"][:, e[i]:e[i + 1]].astype("f4") / 127 for i, n in enumerate(blocks)}
    H, P, off = _arm(np.concatenate([f["left upper"], f["right upper"] * FLIP]), np.concatenate([f["left fore"], f["right fore"] * FLIP]))
    who = np.array([str(n).split("_")[0] for n in T["names"]])[T["recording"]]
    ok = off > STRAIGHT
    return H[ok], P[ok], np.concatenate([who, who])[ok], T["chests"]


def usual(h):
    """Where the elbow points in people whose hand is at h: (direction, within how many degrees of it 98 of 100 of them stay), or None if nobody was recorded with the hand there."""
    H, P, who, _ = real()
    far = np.linalg.norm(H - h, axis=1)
    for r in (.08, .11, .15, .2):
        m = far < r
        if m.sum() >= FEW and len(set(who[m])) >= SOME:
            break
    else:
        return None
    p, s = P[m], who[m]
    names, back, many = np.unique(s, return_inverse=True, return_counts=True)
    w = 1 / np.sqrt(many)[back]                                # nobody counts for more because they were recorded for longer
    c = unit((p * w[:, None]).sum(0))
    for _ in range(3):                                         # the middle of the crowd, not of its strangers
        c = unit((p * (w * (np.degrees(np.arccos(np.clip(p @ c, -1, 1))) < 70))[:, None]).sum(0))
    a = np.degrees(np.arccos(np.clip(p @ c, -1, 1)))
    o = np.argsort(a)
    return c, float(a[o][min(len(o) - 1, np.searchsorted(np.cumsum(w[o]) / w.sum(), .98))])


def words(v):
    """The two or three words for a direction, seen from the person: x to their own side, y back, z up."""
    return " and ".join(w for w, x in sorted((("out", v[0]), ("in", -v[0]), ("back", v[1]), ("forward", -v[1]), ("up", v[2]), ("down", -v[2])), key=lambda q: -q[1]) if x > .38)


def chest(j):
    """How the chest is turned, from the joints of a body {"neck": [x, y, z], ...}"""
    if str(HOME) not in sys.path:
        sys.path.append(str(HOME))
    import pose_file
    return pose_file.turned(j, pose_file.CHEST, real()[3])


def ask(j, side, turned=None):
    """One arm of a body: {"off": degrees, "most": ..., "here": "out", "people": "back and down"}; None if the arm is straight or nobody was recorded with the hand there."""
    R = chest(j) if turned is None else turned
    a, b = (R.T @ (np.asarray(j[f"{side} {y}"], float) - np.asarray(j[f"{side} {x}"], float)) for x, y in (("shoulder", "elbow"), ("elbow", "wrist")))
    s = FLIP if side == "right" else 1.
    h, p, off = _arm(a * s, b * s)
    if off < STRAIGHT or (u := usual(h)) is None:
        return None
    return {"off": float(np.degrees(np.arccos(np.clip(p @ u[0], -1, 1)))), "most": u[1], "here": words(p), "people": words(u[0])}


def keep(n, w, U, F, R, side, more=0.):
    """On the way from pose to pose the elbow stays where people have it when the hand is there: n, the way it points, comes back about the line w (shoulder to hand) as far as it must and no farther.
    more: degrees by which the poses themselves go beyond it, because somebody ordered that elbow."""
    s = FLIP if side == "right" else 1.
    if (q := usual((R.T @ (UPPER * U + (1 - UPPER) * F)) * s)) is None:
        return n
    c = R @ (q[0] * s)
    c = unit(c - (c @ w) * w)
    a, most = float(np.degrees(np.arctan2(np.cross(c, n) @ w, c @ n))), .95 * max(q[1], FREE) + more
    if abs(a) <= most:
        return n
    a = np.radians(np.sign(a) * most)
    return np.cos(a) * c + np.sin(a) * np.cross(w, c)
