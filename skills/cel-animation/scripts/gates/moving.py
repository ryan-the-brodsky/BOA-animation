"""What the drawings of a take do, in numbers, for the gates jump, path and swing. All ways are in heads of this person, so a small figure and a large one count alike.

T = tracks(take)      -> {who: Track}: rows (the picture on which each drawing appears), J (joint -> places, seen from the hips), world (joint -> places on the paper), posture (part -> metres from the hips)"""
import gzip
import json
import math

import numpy as np

HANDS = {"left hand": "left wrist", "right hand": "right wrist"}
PARTS = {"head": "skull on neck", **HANDS, "left elbow": "left elbow", "right elbow": "right elbow", "left knee": "left knee", "right knee": "right knee", "left foot": "left ankle", "right foot": "right ankle",
         "chest": "spine top"}
HARD = ("blow", "punch", "kick", "throw", "fall", "trip", "jump", "run", "startled", "shove", "slap", "hit")          # fast by nature: other limits, and the chart asks for smears there
STEP = 4                                                      # drawings further apart than this many pictures are no longer one movement


class Track:
    def __init__(self, take, who):
        p = take["people"][who]
        D = [d for d in p["drawings"] if "joints" in d]
        self.who, self.rows, head = who, np.array(p["rows"][:len(D)], float), float(p.get("head") or 100)
        self.ok = len(D) == len(p["drawings"]) and len(D) > 4
        names = set.intersection(*(set(d["joints"]) for d in D)) if D else set()
        self.world = {k: np.array([d["joints"][k] for d in D], float) / head for k in names}
        self.ok = self.ok and "hips middle" in names
        self.J = {n: self.world[j] - self.world["hips middle"] for n, j in PARTS.items() if j in names} if self.ok else {}
        if self.ok:
            self.J["whole body"] = self.world["hips middle"]
        P = take.get("posture", {}).get(who, {})
        self.posture = {k: np.array([P[str(int(r))][k] for r in self.rows]) for k in ("head", "left hand", "right hand", "left foot", "right foot")} if D and all(str(int(r)) in P for r in self.rows) else {}
        S = take.get("touch", {}).get(who, {})
        self.shoulders = None
        if D and all(str(int(r)) in S and "left shoulder" in S[str(int(r))] for r in self.rows):
            v = np.array([np.subtract(S[str(int(r))]["left shoulder"], S[str(int(r))]["right shoulder"]) for r in self.rows])
            self.shoulders = np.degrees(np.unwrap(np.arctan2(v[:, 2], v[:, 0] * .23)))      # seen from above


def read(file):
    with gzip.open(file, "rt", encoding="utf-8") as f:
        return json.load(f)


def tracks(take):
    return {w: t for w in take.get("people", {}) if (t := Track(take, w)).ok}


def chart_of(p):
    try:
        return json.loads(open(p.about["chart"], encoding="utf-8").read())
    except (OSError, ValueError):
        return {}


def kinds(chart):
    k = [str(chart.get("kind", ""))] + [w for w in ("walk", "run") if w in chart]
    return {x for q in k for x in q.split("+") if x and not x.isdigit()}


def steps(q):
    return np.linalg.norm(np.diff(q, axis=0), axis=1)


def off_path(q, rows):
    """How far each drawing lies beside the curve through the two before and the two after it."""
    out = np.zeros(len(rows))
    for i in range(2, len(rows) - 2):
        near = [i - 2, i - 1, i + 1, i + 2]
        t = rows[near]
        if np.diff(rows[i - 2:i + 3]).max() > STEP:
            continue
        w = [math.prod((rows[i] - t[b]) / (t[a] - t[b]) for b in range(4) if b != a) for a in range(4)]
        out[i] = np.linalg.norm(q[i] - sum(x * q[j] for x, j in zip(w, near)))
    return out


def strokes(q, rows, still=.03, short=3):
    """[(a, b)]: the drawings from which a part leaves and on which it has arrived, for every movement of at least so many steps."""
    s, out, a = steps(q), [], None
    for i, x in enumerate([*s, 0.]):
        go = x > still and (i >= len(s) or rows[i + 1] - rows[i] <= STEP)
        if go and a is None:
            a = i
        if not go and a is not None:
            if i - a >= short:
                out.append((a, i))
            a = None
    return out


def turning(d, rows, window=7):
    """The most turns back within so many small steps, and where: a hand that trembles goes to and fro, one that travels does not."""
    best = 0, 0, 0.
    v = np.diff(d, axis=0)
    size = np.linalg.norm(v, axis=1)
    for i in range(len(v) - window + 1):
        if np.diff(rows[i:i + window + 1]).max() > STEP:
            continue
        s, w = size[i:i + window], v[i:i + window]
        n = sum(1 for k in range(window - 1) if s[k] > .01 and s[k + 1] > .01 and w[k] @ w[k + 1] < -.3 * s[k] * s[k + 1])
        best = max(best, (n, i, float(s.max())))
    return best


def strip(take, file, which, tall=460, across=4, ring=None, letters=None, box=None):
    """Drawings of a take in their order, all cut the same way so that one sees the way they go. which: numbers of the drawings. ring: {number: joint} gets a red circle."""
    import cv2
    import chart
    from material import card
    who, p = next(iter(take["people"].items()))
    near = box or around(take, which)
    k = tall / (near[3] - near[1])
    out = []
    for i in which:
        a = np.ascontiguousarray(picture(chart._paint(take, k, near, i)))
        if ring and i in ring:
            x, y = p["drawings"][i]["joints"][ring[i]]
            cv2.circle(a, (round((x - near[0]) * k), round((y - near[1]) * k)), round(.42 * p["head"] * k), (40, 40, 230), 3, cv2.LINE_AA)
        out.append(a)
    return card(file, out, across=min(across, len(out)), letters=[str(n) for n in range(1, len(out) + 1)] if letters is None else letters)


def picture(im):
    """A picture of Skia as BGR."""
    import skia as sk
    return np.array(im.toarray(colorType=sk.ColorType.kBGRA_8888_ColorType))[:, :, :3]


def around(take, which, room=.35):
    """One frame for all these drawings: the whole person, wherever he is on them."""
    B = np.array([np.reshape(q["drawings"][i]["box"], (2, 2)) for q in take["people"].values() for i in which if i < len(q["drawings"])])
    r = room * next(iter(take["people"].values()))["head"]
    (x0, y0), (x1, y1) = B[:, 0].min(0) - r, B[:, 1].max(0) + r
    if (w := .45 * (y1 - y0)) > x1 - x0:                       # a narrow person still gets a readable panel
        x0, x1 = (x0 + x1 - w) / 2, (x0 + x1 + w) / 2
    return float(x0), float(y0), float(x1), float(y1)


def take_gate(M, pieces, found, name):
    """The frame every gate over takes shares. found(take, track, chart) -> [(weight, how far over the limit, sentence, numbers, drawing, joint)]"""
    out = {}
    for p in pieces:
        take, c = read(p.about["file"]), chart_of(p)
        F = [(*f, w) for w, t in tracks(take).items() for f in found(take, t, c)]
        if not F:
            continue
        F.sort(key=lambda f: (-f[0], -f[1]))
        first = F[0]
        q = out[p.key] = {"weight": first[0], "say": ". ".join(dict.fromkeys(f[2][0].upper() + f[2][1:] for f in F[:3])), "numbers": {k: v for f in F[:3] for k, v in f[3].items()}}
        if first[4] is not None and first[0] > 1:
            n, i = len(take["people"][first[6]]["rows"]), first[4]
            near = list(range(max(0, i - 3), min(n, i + 3)))
            try:
                q["picture"] = strip({**take, "people": {first[6]: take["people"][first[6]]}}, M.out / "cards" / name / f"{p.key}.jpg", near, across=3, ring={i: first[5]} if first[5] else None, letters=[f"picture {take['people'][first[6]]['rows'][k]}" for k in near])
            except Exception as e:                             # the finding counts, with or without its picture
                q["numbers"]["no picture"] = str(e)[:80]
    return out
