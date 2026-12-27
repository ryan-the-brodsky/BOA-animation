"""Which way does a hand take from here to there? Not the straight one, and not along the body: from hanging to the chest it swings out in front, half way up it is half an arm length ahead of the shoulder.
1,573 ways of 36 recorded people (assets/natural/ways.npz, made from real.npz by "python handways.py make"): a hand goes from one place to another and is slow at both ends. Who asks gets what people did between a similar start
and a similar end. Tested on people who were left out: from hanging to the chest the straight line is .18 arm lengths beside their way, both bones turned evenly .16, the asked way .13.
Far out it matters most: the straight line .19, a rule of our own (the hand comes up along the body first, then goes out) .30, the asked way .12. That rule was made for tables and stood everywhere: elbows shot back like wings.
There were no tables in that room: a way over a table is still led by it (move.py, reach)."""
import sys
from functools import lru_cache
import numpy as np
import carried

FILE = carried.HOME / "ways.npz"
SHARES = np.linspace(0, 1, 11)                                 # of the way
NEAR, SHY = .25, 1.                                            # arm lengths: how similar start and end have to be; and so much doubt, that a few ways of one person do not count for all
SLOW, SHORT, LONG, LEAST = .35, .25, 1.6, .4                   # arm lengths a second: a hand that rests; seconds a way lasts; arm lengths it goes at least


@lru_cache(1)
def real():
    """Every way as it was gone, and backward: start, end, how far it is beside the straight line at each share, whose"""
    T = np.load(FILE)
    a, b, off, who = T["start"].astype(float), T["end"].astype(float), T["beside"].astype(float), T["who"]
    q, who = np.concatenate([np.c_[a, b], np.c_[b, a]]), np.r_[who, who]
    _, k, n = np.unique(who, return_inverse=True, return_counts=True)
    return q, np.concatenate([off, off[:, ::-1]]), 5 / np.sqrt(n)[k], who


def beside(a, b, without=None):
    """How far people's hands are beside the straight line from a to b, at SHARES of the way: (11, 3). Places in arm lengths from the shoulder, seen from the chest (x to the own side, y back, z up). without: one of the people, for a test"""
    q, off, w, who = real()
    w = w * np.exp(-((q - np.r_[a, b]) ** 2).sum(1) / 2 / NEAR ** 2) * (who != without)
    return (w[:, None, None] * off).sum(0) / (w.sum() + SHY)


def way(a, z, share, S, long, R, side):
    """Where the hand is on its way from a to z (metres in the room). S: the shoulder, long: the length of the arm, R: how the chest is turned."""
    s = carried.FLIP if side == "right" else 1.
    there = lambda p: (R.T @ (p - S)) * s / long
    d = beside(there(a), there(z))
    return a + (z - a) * share + R @ (np.array([np.interp(share, SHARES, d[:, i]) for i in range(3)]) * s) * long


def make():
    T = np.load(carried.HOME / "real.npz")
    blocks, e = [str(b) for b in T["blocks"]], np.r_[0, np.cumsum(T["widths"])]
    f = {n: T["moments"][:, e[i]:e[i + 1]].astype("f4") / 127 for i, n in enumerate(blocks)}
    people, out = [str(n).split("_")[0] for n in T["names"]], []
    for side, flip in (("left", 1.), ("right", carried.FLIP)):
        for r, who in enumerate(people):
            ix = np.nonzero(T["recording"] == r)[0]
            ix = ix[np.argsort(T["second"][ix].astype(float))]
            s = T["second"][ix].astype(float)
            ends = np.r_[0, np.nonzero(np.diff(s) > .3)[0] + 1, len(s)]      # a gap in the recording ends a stretch
            for a, b in zip(ends, ends[1:]):
                if b - a < 8 or s[b - 1] - s[a] < .6:
                    continue
                q = np.arange(s[a], s[b - 1], 1 / 24)
                even = lambda n: np.stack([np.interp(q, s[a:b], (f[f"{side} {n}"][ix[a:b]] * flip)[:, i]) for i in range(3)], 1)
                h = carried._arm(even("upper"), even("fore"))[0]
                still = np.linalg.norm(np.gradient(h, axis=0), axis=1) * 24 < SLOW
                i = 0
                while i < len(q) - 6:
                    if not still[i] or still[i + 1]:
                        i += 1
                        continue
                    j = i + 2
                    while j < len(q) and not still[j]:
                        j += 1
                    if j < len(q) and SHORT <= (j - i) / 24 <= LONG and np.linalg.norm(h[j] - h[i]) > LEAST:
                        go = np.r_[0, np.cumsum(np.linalg.norm(np.diff(h[i:j + 1], axis=0), axis=1))]
                        p = np.stack([np.interp(SHARES, go / go[-1], h[i:j + 1][:, k]) for k in range(3)], 1)
                        out.append((p[0], p[-1], p - p[0] - (p[-1] - p[0]) * SHARES[:, None], int(who)))
                    i = j
    a, b, d, w = (np.array([o[k] for o in out]) for k in range(4))
    np.savez_compressed(FILE, start=a.astype("f2"), end=b.astype("f2"), beside=d.astype("f2"), who=w.astype("u1"))
    print(f"{len(out)} ways of {len(set(w))} people, {FILE.stat().st_size // 1000} kB: {FILE}")


if __name__ == "__main__" and sys.argv[1:] == ["make"]:
    make()
