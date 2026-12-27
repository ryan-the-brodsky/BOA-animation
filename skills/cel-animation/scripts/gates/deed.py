"""What does the person do on this strip of drawings? Five answers; the chart knows which one is right, the checker does not. Page: systems/4-movement.md"""
import random
from pathlib import Path

import numpy as np

import moving
from material import sha

SAYS = {"head_turn": "turns the head to the side", "nod": "nods, or bows the head", "point": "points at something", "reach_take": "reaches for something and takes it", "set_down": "puts something down",
        "walk": "walks", "run": "runs", "stop": "comes to a stop", "sit_down": "sits down", "stand_up": "stands up from a seat", "turn_round": "turns the whole body round", "lean": "leans the upper body over",
        "throw": "throws something", "blow": "strikes a blow", "hit": "is hit and thrown back", "trip": "stumbles", "fall": "falls down", "get_up": "gets up from the ground", "lift_heavy": "lifts something heavy",
        "hug": "takes somebody in the arms", "take": "starts back in surprise", "startled": "starts back in surprise", "jump": "jumps", "hand up": "lifts a hand", "hand down": "lets a hand sink"}
LIKE = [("point", "reach_take", "hand up", "blow", "throw"), ("set_down", "hand down", "lift_heavy"), ("walk", "run", "stop", "trip"), ("stand_up", "get_up", "jump"), ("take", "startled", "lean", "hit"), ("nod", "lean", "set_down"),
        ("sit_down", "fall")]                                  # nobody has to choose between these: the strip alone would not tell
AGAINST = {"stand_up": "sit_down", "sit_down": "stand_up", "hand up": "hand down", "hand down": "hand up", "head_turn": "nod", "nod": "head_turn", "walk": "sit_down"}
THINGS = ("set_down", "reach_take", "throw", "lift_heavy", "point", "hug", "blow", "hit")      # nobody can tell these without the thing or the other person: the card shows the picture of the film, not the drawing alone
SEEN = {"head_turn": .15, "nod": .15}      # heads the nose has to travel before anybody can be asked. All others: .3 for the head, the hips or a hand; a lean is not a movement of the hand
MANY = 7


def what(kind, T, a, b):
    """The word for this part of the chart. A gesture has none: the way of the hand gives it."""
    if kind not in ("gesture", "talk_accent"):
        return kind if kind in SAYS else None
    way = {n: float(q[b][2] - q[a][2]) for n in ("left hand", "right hand") if (q := T.posture.get(n)) is not None}
    n = max(way, key=lambda k: abs(way[k]), default=None)
    return None if n is None or abs(way[n]) < .15 else "hand up" if way[n] > 0 else "hand down"


def answers(k, key):
    """Five of them. The first one is right; cards.py shuffles."""
    out = [k] + ([AGAINST[k]] if k in AGAINST else [])
    rest = [x for x in SAYS if x not in out]
    random.Random(sha(key)).shuffle(rest)
    for x in rest:
        if x.startswith("hand ") and k in (*THINGS, "lean"):      # that may be true as well
            continue
        if len(out) < 5 and SAYS[x] not in [SAYS[o] for o in out] and not any(x in g and k in g for g in LIKE):
            out.append(x)
    return [SAYS[x] for x in out]


def spread(a, b, most=MANY):
    """Some of the drawings from a to b, the first and the last among them. From a later one to an earlier one: backwards."""
    return list(dict.fromkeys(round(x) for x in np.linspace(a, b, min(most, abs(b - a) + 1))))


def nose(person, i, j):
    return np.array([d["face"]["points"]["nose tip"] for d in person["drawings"][i:j + 1]], float)


def far(person, T, i, j, k):
    """How far the part goes that this movement is about, in heads."""
    if k in SEEN:
        return float(np.linalg.norm((q := nose(person, i, j)) - q[0], axis=1).max() / person["head"])
    return max(float(np.linalg.norm(T.J[x][i:j + 1] - T.J[x][i], axis=1).max()) for x in ("head", "whole body", *(() if k == "lean" else ("left hand", "right hand"))) if x in T.J)


def bust(take, i, j):
    """Head and shoulders, for what the head does."""
    p = next(iter(take["people"].values()))
    q, h = nose(p, i, j), p["head"]
    return float(q[:, 0].min() - 1.5 * h), float(q[:, 1].min() - 1.1 * h), float(q[:, 0].max() + 1.5 * h), float(q[:, 1].max() + 1.9 * h)


def one(take, key, which, k, folder, box=None, **more):
    f = moving.strip(take, Path(folder) / f"deed-{key}.jpg", which, tall=330 if box else 430, box=box)
    return {"key": key, "file": str(f), "choices": {"what": answers(k, key)}, "right": {"what": 0}, **more}


def in_the_film(M, p, who, T, which, file):
    """The same drawings as the audience sees them, with the things they have to do with. None if no shot shows them all."""
    for name in p.shots:
        s = M.shot(name)
        for r in s["row"].get("people", ()):
            if r.get("who") != who or r.get("take") != p.key:
                continue
            F = [int(T.rows[i] + r.get("from", 0)) for i in which]
            if F[0] >= -8 and max(F[0], 0) >= r.get("enters", 0) and F[-1] < min(s["n"], r.get("leaves", s["n"])):
                F = [max(f, 0) for f in F]
                P = M.pictures([(name, f) for f in F], wide=1920)
                B = [q[who]["box"] for f in F if who in (q := M.people(name, f))]
                if not B:
                    return None
                h, w = P[name, F[0]].shape[:2]
                room = .25 * max(b[3] - b[1] for b in B)
                x0, y0 = (int(max(0, min(b[k] for b in B) - room)) for k in (0, 1))
                x1, y1 = int(min(w, max(b[2] for b in B) + room)), int(min(h, max(b[3] for b in B) + room))
                return moving.card(file, [P[name, f][y0:y1, x0:x1] for f in F], across=2, tall=330, letters=[str(n) for n in range(1, len(F) + 1)])
    return None


def cards(M, pieces, folder):
    import chart
    out = []
    for p in pieces:
        c = moving.chart_of(p)
        if not c.get("drawings") or not moving.kinds(c) & (set(SAYS) | {"gesture", "talk_accent"}):
            continue
        take = moving.read(p.about["file"])
        try:
            parts = chart.strokes(c) if "+" in str(c["kind"]) else [c]
        except chart.Wrong:
            continue
        T = moving.tracks(take).get(c.get("who"))
        for n, q in enumerate(parts if T else ()):
            i, j = (int(np.searchsorted(T.rows, q["drawings"][x]["at"], side="right")) - 1 for x in (0, -1))
            i, key = max(i, 0), f"{p.key}-{n + 1}" if len(parts) > 1 else p.key
            if j - i < 3 or not (k := what(q["kind"], T, i, j)):
                continue
            if far(take["people"][c["who"]], T, i, j, k) < SEEN.get(k, .3):
                continue
            about = {"piece": p.key, "shot": p.shots[0], "seconds": p.seconds}
            if k in THINGS:
                if f := in_the_film(M, p, c["who"], T, spread(i, j, 6), Path(folder) / f"deed-{key}.jpg"):
                    out.append({"key": key, "file": str(f), "choices": {"what": answers(k, key)}, "right": {"what": 0}, **about})
            else:
                mine = {**take, "people": {c["who"]: take["people"][c["who"]]}}
                out.append(one(mine, key, spread(i, j), k, folder, box=bust(mine, i, j) if k in SEEN else None, **about))
    return out


def planted(folder):
    """The people of the example film. A fault: the chart says one thing and the drawings show another one, or only its beginning."""
    home = Path(__file__).resolve().parents[2] / "assets" / "example-film" / "takes"
    get = lambda n: moving.read(home / f"{n}.json.gz")
    up, turn, watch, bend = get("ann-stands-up"), get("ann-turns"), get("ben-reads-watch"), get("ben-looks-up")
    S = [("1", up, spread(0, 25), "stand_up", 0), ("2", up, spread(8, 24), "stand_up", 0), ("3", up, spread(25, 0), "sit_down", 0), ("4", up, spread(2, 22), "stand_up", 0), ("5", turn, spread(0, 9), "head_turn", 0),
         ("6", turn, spread(0, 9), "head_turn", 0), ("7", watch, spread(0, 15), "hand up", 0), ("8", watch, spread(2, 13), "hand up", 0), ("9", watch, spread(15, 0), "hand down", 0), ("10", watch, spread(12, 0), "hand down", 0),
         ("11", up, spread(24, 3), "sit_down", 0),
         ("12", up, spread(25, 0), "stand_up", 1), ("13", up, spread(0, 7), "stand_up", 1), ("14", watch, spread(15, 0), "hand up", 1), ("15", watch, spread(0, 4), "hand up", 1), ("16", bend, spread(0, 13), "nod", 1),
         ("17", up, spread(0, 25), "turn_round", 1), ("18", turn, spread(0, 9), "stand_up", 1), ("19", watch, spread(0, 15), "sit_down", 1), ("20", up, spread(0, 4), "stand_up", 1)]
    out = []
    for n, take, which, k, bad in S:
        c = one(take, n, which, k, folder)
        if n in ("4", "6", "8", "13", "18"):
            flip(c["file"])
        out.append((c, {"what": [1]} if bad else {}))
    return out


def flip(file):
    """The same strip in a mirror, panel by panel, so that the drawings keep their order."""
    import cv2
    a = cv2.imread(file)
    blank = (a.min(2) > 235).all(0)                             # the white columns between the panels
    x, runs, start = 0, [], None
    for x, w in enumerate([*blank, True]):
        if not w and start is None:
            start = x
        if w and start is not None:
            runs.append((start, x))
            start = None
    rows = (a.min(2) > 235).all(1)
    ys, start = [], None
    for y, w in enumerate([*rows, True]):
        if not w and start is None:
            start = y
        if w and start is not None:
            if y - start > 100:
                ys.append((start, y))
            start = None
    for y0, y1 in ys:
        for x0, x1 in runs:
            a[y0:y1, x0:x1] = a[y0:y1, x0:x1][:, ::-1]
    cv2.imwrite(file, a, [cv2.IMWRITE_JPEG_QUALITY, 90])
