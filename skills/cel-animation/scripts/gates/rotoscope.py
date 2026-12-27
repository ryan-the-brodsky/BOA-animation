"""Does this movement look drawn, or traced from a body that somebody has filmed? Page: systems/8-dance-stunt-fight-fall.md

A camera takes a picture of a body at equal distances of time: the body never stands, and every step is about as long as the one before. Whoever draws goes from pose to pose: a pose stands, and the way to the next one is one or two wide gaps.
run    pictures of the longest stretch in which no pose stands. A drawing stands when it lies for STAND pictures, or when the body goes slower than SLOW of its own quick speed
even   in this stretch: the shorter of two neighbouring steps through the longer one, the middle of all pairs. 1 = a figure on a turntable
turn   drawings for the quickest full turn of the trunk, and how even its steps are
All of it from the joints of a take, in lengths of the trunk. A walk, a run, a wheel, a machine, a loop are even by nature: not asked. Meant so? "without": {"rotoscope": "why"} in the chart.

Where the limits come from: 248 stretches of 4 seconds of recorded people (assets/natural/real.npz), played evenly: 93 of 100 are named on ones, 82 on twos, 65 on threes, the others stop by themselves. 22 recordings of dances and stunts from the same archive: 94, 93, 87. The same people from pose
to pose: none. even, middle of the recorded dances: .82 on twos, .78 on threes; gestures of finished anime, marked by eye: .54, one of ten is named. A salsa or a whirl on twos has 13 to 30 drawings a turn, a drawn turn 8 or 9.
What it cannot say: it reads joints and time, no line and no shadow. A slow ballet that somebody has drawn on twos without a stop has the numbers of a recording. In finished films of others, read with a joint finder, it does not tell rotoscoped dances from drawn ones. Whether the body has arrived somewhere in the drawings that stand, the question "filmed" asks an eye."""
from pathlib import Path

import numpy as np

import moving

RUN, EVEN, TURN = 36, .68, 12                                  # pictures without a pose that stands (a second and a half); neighbouring steps, the shorter through the longer; drawings for a full turn
NEAR = 24, .60                                                 # from here on it is a remark
STAND, SLOW = 5, .15                                           # pictures; share of the quick speed (the 90th of 100 steps)
WAY, DRAWINGS = .35, 8                                         # trunk lengths a second, new drawings: less is a gesture, and other gates ask for those
JOINTS = ["neck", *(f"{s} {j}" for j in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle") for s in ("left", "right"))]
EVEN_BY_NATURE = {"walk", "run", "wheel", "machine", "loop"}


def rms(d):
    d = d[np.isfinite(d).all(-1)]
    return float(np.sqrt((d ** 2).sum(-1).mean())) if len(d) else 0.


def middle(s):
    """How even a row of steps is."""
    return float(np.median(np.minimum(s[1:], s[:-1]) / np.maximum(np.maximum(s[1:], s[:-1]), 1e-9))) if len(s) > 3 else 0.


def measure(T, X, n):
    """T: the pictures on which a new drawing comes, X: its joints (drawings, joints, 2), in trunk lengths, n: pictures until the movement is over."""
    T = np.asarray(T, float)
    step = np.array([rms(b - a) for a, b in zip(X, X[1:])])
    hold = np.diff(np.r_[T, n])
    v = step / hold[:-1]
    stands = hold >= STAND
    if len(v):
        stands[:-1] |= v < SLOW * np.percentile(v, 90)
    best, i = (0, 0, 0.), 0
    while i < len(T):
        if stands[i]:
            i += 1
            continue
        j = i
        while j + 1 < len(T) and not stands[j + 1]:
            j += 1
        if T[j] + hold[j] - T[i] > best[2]:
            best = i, j, float(T[j] + hold[j] - T[i])
        i = j + 1
    a, z, run = best
    return dict(run=run, even=round(middle(step[a:z]), 2), way=24 * float(step[a:z].sum()) / max(run, 1), first=a, last=z, drawings=z - a + 1, long=float(hold.max()), loop=loop(X[a:z + 1]))


def loop(X):
    """After how many drawings the row comes back, one like the other: what goes round is drawn. A recording never repeats itself. 0: it does not."""
    X = X - np.nanmean(X, 1, keepdims=True)
    return next((p for p in range(2, len(X) // 2 + 1) if max(rms(a - b) for a, b in zip(X[p:], X)) < .03), 0)


def turntable(angle):
    """(drawings for 360 degrees, how even its steps are, the first drawing) of the quickest full turn of a trunk, or None. angle: degrees, one for each drawing."""
    best = None
    a = np.degrees(np.unwrap(np.radians(angle))) if angle is not None else ()
    for i in range(len(a)):
        if (j := next((j for j in range(i + 1, len(a)) if abs(a[j] - a[i]) >= 330), None)) is not None:
            q = 360 * (j - i) / abs(a[j] - a[i]), middle(np.abs(np.diff(a[i:j + 1]))), i
            best = q if best is None or q[0] < best[0] else best
    return best


def judge(T, X, n, angle=None):
    """-> (2 traced, 1 nearly, 0 drawn, None: no such movement), numbers"""
    o = {**measure(T, X, n), "turn": turntable(angle)}
    if len(T) < DRAWINGS:
        return None, o
    if o["loop"]:
        return 0, o
    if o["turn"] and o["turn"][0] >= TURN and o["turn"][1] >= EVEN:
        return 2, o
    if o["run"] < NEAR[0] or o["drawings"] < DRAWINGS or o["way"] < WAY:
        return 0, o
    return 2 if o["run"] >= RUN and o["even"] >= EVEN else 1 if o["run"] >= RUN and o["even"] >= NEAR[1] or o["even"] >= EVEN else 0, o


def of_take(take, T):
    """One person of a take as judge() wants them. The last drawing stands."""
    have = [j for j in JOINTS if j in T.world]
    long = np.linalg.norm(T.world["neck"] - T.world["hips middle"], axis=1)      # from the front; for somebody who bends the longest that one sees counts
    X = np.stack([T.world[j] for j in have], 1) / max(float(np.percentile(long, 90)), 1e-6)
    keep = [0]
    for i in range(1, len(X)):                                 # a new drawing on which no joint has gone anywhere is the same drawing
        if np.abs(X[i] - X[keep[-1]]).max() > .004:
            keep.append(i)
    return T.rows[keep], X[keep], max(float(take.get("length") or 0), T.rows[-1] + STAND), None if T.shoulders is None else T.shoulders[keep]


def found(take, T, chart):
    if moving.kinds(chart) & EVEN_BY_NATURE or str((chart.get("without") or {}).get("rotoscope", "")).strip() or not {"neck", "hips middle"} <= set(T.world):
        return []
    rows, X, n, angle = of_take(take, T)
    w, o = judge(rows, X, n, angle)
    if not w:
        return []
    k = lambda i: int(np.searchsorted(T.rows, rows[i]))
    if o["turn"] and o["turn"][0] >= TURN and o["turn"][1] >= EVEN:
        d, even, i = o["turn"]
        return [(2, d / TURN, f"{T.who} turns like a figure on a turntable: {d:.0f} drawings for one turn, all steps alike ({even:.2f}). Let two views stand, the face and the back or the partner, and give the way between them one to three drawings", {"drawings a turn": round(d, 1), "even": round(even, 2)}, k(i), None)]
    a, z = rows[o["first"]], rows[o["last"]]
    return [(w, o["run"] / RUN, f"{T.who} moves like a body that somebody has filmed: from picture {a:.0f} to {z:.0f} of the take no pose stands, and every step is as long as the one before ({o['even']:.2f}). Go from pose to pose: hold the drawings where the movement turns "
             f"round for {STAND} pictures or more, push them, and take out those half way between them", {"pictures without a stop": o["run"], "even": o["even"]}, k((o["first"] + o["last"]) // 2), None)]


def look(M, pieces):
    return moving.take_gate(M, pieces, found, "rotoscope")


# -------------------------------------------------------------------- recorded people, for the tests and for the exam of the question "filmed"
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def recorded(long=4.):
    """Every stretch of so many seconds in the table of recorded people: [(what they do, seconds, joints in metres (moments, JOINTS, 3), hips at 0, z up)]"""
    T = np.load(Path(__file__).resolve().parents[2] / "assets" / "natural" / "real.npz")
    e, A = np.r_[0, np.cumsum(T["widths"])], T["moments"].astype("f4") / 127
    X, rec, sec, out = bones({str(k): A[:, e[i]:e[i + 1]] for i, k in enumerate(T["blocks"])}), T["recording"], T["second"].astype(float), []
    for r in range(len(T["names"])):
        ix = np.nonzero(rec == r)[0]
        ix = ix[np.argsort(sec[ix])]
        t = sec[ix]
        cut = np.nonzero(np.diff(t) > .17)[0]
        for a, z in zip(np.r_[0, cut + 1], np.r_[cut + 1, len(ix)]):
            while t[z - 1] - t[a] >= long:
                k = a + int(np.searchsorted(t[a:z], t[a] + long, "right"))
                out.append((str(T["said"][r]), sec[ix[a:k]] - t[a], X[ix[a:k]]))
                a = k - 1
    return out


def bones(F):
    """Directions of the bones, seen from the person, become joints of a man of 1.75 (the proportions of assets/natural/figure.py)."""
    n = len(F["pelvis"])

    def frame(up, turn):
        z = unit(up)
        x = np.stack([np.cos(turn), np.sin(turn), 0 * turn], -1)
        x = unit(x - (x * z).sum(-1, keepdims=True) * z)
        return np.stack([x, np.cross(z, x), z], -1)
    by = lambda R, v: np.einsum("nij,nj->ni", R, np.broadcast_to(v, (n, 3)))
    P, C = frame(F["pelvis"], np.zeros(n)), frame(F["chest"], np.arctan2(F["twist"][:, 0], F["twist"][:, 1]))
    J = {"neck": P[..., 2] * .10 + unit(P[..., 2] + 1.5 * C[..., 2]) * .17 + C[..., 2] * .33 - C[..., 1] * .01}
    for s, q in ("left ", 1), ("right ", -1):
        up = np.clip((F[s + "upper"][:, 2] + .5) / 1.5, 0, 1)
        J[s + "shoulder"] = J["neck"] + by(C, np.stack([0 * up + q * .185, 0 * up, -.055 + .07 * up], -1))
        J[s + "elbow"] = J[s + "shoulder"] + unit(by(C, F[s + "upper"])) * .30
        J[s + "wrist"] = J[s + "elbow"] + unit(by(C, F[s + "fore"])) * .255
        J[s + "hip"] = by(P, np.array([q * .095, 0, -.02]))
        J[s + "knee"] = J[s + "hip"] + unit(F[s + "thigh"]) * .43
        J[s + "ankle"] = J[s + "knee"] + unit(F[s + "shin"]) * .43
    return np.stack([J[j] for j in JOINTS], 1)


def seen(X, slant):
    """As one sees it from so many degrees beside the front, in trunk lengths, y down."""
    a = np.radians(slant)
    return np.stack([X[..., 0] * np.cos(a) + X[..., 1] * np.sin(a), -X[..., 2]], -1) / .5


def at(t, X, s):
    """The recording at the seconds s."""
    return np.stack([np.stack([np.interp(s, t, X[:, j, d]) for d in range(X.shape[2])], -1) for j in range(X.shape[1])], -2)


def played(t, X, on, n=92):
    """A new drawing on every on-th picture, as a camera would do it."""
    T = np.arange(0, n, on)
    return T, at(t, X, T / 24.), n


def posed(t, X, beat=12, n=92, push=1.):
    """The same person drawn: the pose of every beat stands, and the way to the next has two drawings, the first near the old pose, the second near the new one. push: how much farther the poses go than in life."""
    mean = at(t, X, np.arange(0, n, 6) / 24.).mean(0)
    pose = lambda k: mean + push * (at(t, X, k / 24.) - mean)
    T, Y = [0], [pose(0)]
    for k in range(beat, n, beat):
        a, b = pose(k - beat), pose(k)
        T += [k - 4, k - 2, k]
        Y += [a + (b - a) * .12, a + (b - a) * .80, b]
    return T, np.array(Y), n
