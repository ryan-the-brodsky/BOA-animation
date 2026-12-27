"""Six drawings of one movement in their order: does one of them not belong? Finds what joints do not tell: a drawing the wrong way round, of another size, without an arm, out of its turn. Page: systems/4-movement.md"""
from pathlib import Path

import numpy as np

import moving

MANY = 6


def stretch(T):
    """[(first, ...)]: up to two stretches of a take where most changes, six neighbouring drawings each."""
    s = sum(moving.steps(q) for q in T.J.values())
    s[np.diff(T.rows) > moving.STEP] = 0
    out = []
    while len(out) < 2 and len(s) >= MANY - 1:
        w = np.convolve(s, np.ones(MANY - 1), "valid")
        for a, b in out:
            w[max(0, a - MANY + 1):b] = 0
        i = int(w.argmax())
        if w[i] < .3:
            break
        out.append((i, i + MANY))
    return [list(range(a, b)) for a, b in out]


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        take = moving.read(p.about["file"])
        for who, T in moving.tracks(take).items():
            for n, which in enumerate(stretch(T), 1):
                key = f"{p.key}-{who}-{n}" if len(take["people"]) > 1 else f"{p.key}-{n}"
                f = moving.strip({**take, "people": {who: take["people"][who]}}, Path(folder) / f"row-{key}.jpg", which, tall=430, across=3)
                out.append({"key": key, "piece": p.key, "shot": p.shots[0], "file": str(f), "seconds": p.seconds})
    return out


def planted(folder):
    home = Path(__file__).resolve().parents[2] / "assets" / "example-film" / "takes"
    get = lambda n: moving.read(home / f"{n}.json.gz")
    up, turn, watch, waits = get("ann-stands-up"), get("ann-turns"), get("ben-reads-watch"), get("ben-looks-up")
    row = lambda a, step=1: [a + step * k for k in range(MANY)]
    plan = [("1", up, row(10), None), ("2", up, row(7), None), ("3", up, row(12), None), ("4", up, row(18), None), ("5", turn, row(0), None), ("6", turn, row(4), None), ("7", watch, row(0), None), ("8", watch, row(4), None),
            ("9", watch, row(9), None), ("10", waits, row(3), None), ("11", up, row(8, 2), None), ("12", watch, row(0, 2), None),
            ("13", up, row(12), (3, "other", 0)), ("14", watch, row(3), (4, "other", 15)), ("15", watch, row(6), (2, "mirror", 0)), ("16", turn, row(2), (4, "mirror", 0)), ("17", up, row(18), (2, "size", 1.25)),
            ("18", watch, row(8), (3, "size", 1.12)), ("19", up, row(14), (4, "arm", "armR")), ("20", watch, row(5), (2, "arm", "armL")), ("21", up, row(10), (3, "other", 22)), ("22", watch, row(2), (3, "other", 9))]
    return [({"key": n, "file": str(strip(t, which, how, Path(folder) / f"row-{n}.jpg"))}, {"odd": [how[0]]} if how else {}) for n, t, which, how in plan]


def strip(take, which, how, file):
    """A strip with one drawing that is wrong: (its place, 1 to 6, what is done to it, how much)."""
    if not how:
        return moving.strip(take, file, which, tall=430, across=3)
    at, what, much = how
    take, near = {**take, "people": {w: {**q, "drawings": list(q["drawings"])} for w, q in take["people"].items()}}, moving.around(take, which)
    (who, p), i = next(iter(take["people"].items())), which[at - 1]
    if what == "other":                                        # out of its turn
        p["drawings"][i] = p["drawings"][much]
    elif what == "arm":
        d = p["drawings"][i]
        p["drawings"][i] = {**{k: v for k, v in d.items() if not k.startswith("_")}, "ops": [o for o in d["ops"] if o[0] != much]}
    import cv2
    import chart
    from material import card
    P, k = [], 430 / (near[3] - near[1])
    for j in which:
        a = np.ascontiguousarray(moving.picture(chart._paint(take, k, near, j)))
        if j == i and what == "mirror":
            a = a[:, ::-1]
        if j == i and what == "size":
            h, w = a.shape[:2]
            a = cv2.warpAffine(a, np.float32([[much, 0, w * (1 - much) / 2], [0, much, h * (1 - much)]]), (w, h), borderMode=cv2.BORDER_REPLICATE)
        P.append(a)
    return card(file, P, across=3, letters=[str(n) for n in range(1, len(P) + 1)])
