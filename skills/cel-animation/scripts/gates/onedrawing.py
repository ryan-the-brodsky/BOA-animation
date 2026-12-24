"""One drawing of one person, for every question about it: which drawings of a take one has to look at, and how to paint them large."""
import gzip
import json
from pathlib import Path

import cv2
import numpy as np

import chart
from material import card

PAPER = (214, 225, 230)                                         # BGR of the paper chart.py draws on
REST = 6                                                        # pictures: a quarter of a second. What stands shorter is not read as a pose
SPOTS = ("head", "left hand", "right hand", "left foot", "right foot")
NEW = .16                                                       # metres in the mean over head, hands and feet: from here on it is another pose. Half of the way of a hand that reaches for a glass


def opened(file):
    return json.loads(gzip.open(file).read())


def apart(a, b):
    """How far two postures are from each other: the largest way of a hand, the head or a foot, in metres, halved for the feet."""
    return max(float(np.linalg.norm(np.subtract(a[k], b[k]))) * (.5 if "foot" in k else 1) for k in SPOTS)


def stands(rows, first=0, stop=10 ** 6):
    """[(pictures it stands, drawing, picture in the middle)] of a take between two pictures of it, longest first."""
    out = []
    for i, r in enumerate(rows):
        a, z = max(r if i else -10 ** 6, first), min(rows[i + 1] if i + 1 < len(rows) else 10 ** 6, stop)
        if z > a:
            out.append((z - a, i, (a + z) // 2))
    return sorted(out, key=lambda q: -q[0])


def chosen(take, who, most, first=0, stop=10 ** 6):
    """The drawings that stand longest and are different poses: [(drawing, picture in the take)]"""
    q, P = take["people"][who], (take.get("posture") or {}).get(who, {})
    out = []
    S = stands(q["rows"], first, stop)
    for n, i, f in S:
        if n < REST and out:                                   # the rest are drawings of a movement: other questions
            break
        p = P.get(str(q["rows"][i]))
        if len(out) < most and all(p and o[2] and apart(p, o[2]) > NEW for o in out):
            out.append((i, f, p))
    return [(i, f) for i, f, _ in out]


def in_shot(M, piece, most):
    """[dict] for a person in a shot: the drawings that stand longest there. Grey stand-ins and people without a take are left out: nobody has drawn them yet."""
    if not M.made:
        return []
    from night import film
    s, out = M.machine.shot(piece.shots[0]), []
    s.arrange(1.)
    for p in s.persons:
        if p.who != piece.about["who"] or not isinstance(p, film.Taken) or "wanted" in p.row or p.whole.get("rough"):
            continue
        a, z = max(0, p.row.get("enters", 0)), min(s.n, p.row.get("leaves", s.n))
        for i, f in chosen(p.whole, p.actor, most, a - p.start, z - p.start):
            out.append(dict(shot=piece.shots[0], take=p.whole, name=p.row["take"], who=p.actor, i=i, f=min(z - 1, f + p.start), at=p.told["rows"][i], place=_place(M, p, s, min(z - 1, f + p.start))))
    out.sort(key=lambda q: q["f"])
    return out[:most]


def _place(M, p, s, f):
    """How a point of the take lies in the picture: a function (x, y) -> (x, y) in parts of the picture."""
    m, cam, side = p.matrix(None), s.camera.matrix(p.away, s.camera.u(f)), -1 if p.row.get("mirror") else 1
    w, h = M.machine.w, M.machine.h

    def at(q):
        a = m.mapXY(side * float(q[0]), float(q[1]))
        b = cam.mapXY(a.x(), a.y())
        return b.x() / w, b.y() / h
    return at


def around(q, picture, more=.12):
    """The person cut out of the picture of the shot, with a little room round it."""
    h, w = picture.shape[:2]
    x0, y0, x1, y1 = q["take"]["people"][q["who"]]["drawings"][q["i"]]["box"]
    P = [q["place"](v) for v in ((x0, y0), (x1, y1), (x0, y1), (x1, y0))]
    x, y = [v[0] * w for v in P], [v[1] * h for v in P]
    m = more * max(min(max(x), w) - max(min(x), 0), min(max(y), h) - max(min(y), 0)) + 8
    a, b, c, d = max(0, int(min(x) - m)), max(0, int(min(y) - m)), min(w, int(max(x) + m)), min(h, int(max(y) + m))
    return picture[b:d, a:c]


def fit(im, longest):
    k = longest / max(im.shape[:2])
    return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)


def layer(take, who, i, box, k):
    """One person of a take without paper: BGRA, k times as large, box in points of the take."""
    import skia as sk
    from night import takes
    s = sk.Surface(max(2, round((box[2] - box[0]) * k)), max(2, round((box[3] - box[1]) * k)))
    c = s.getCanvas()
    c.clear(0)
    c.scale(k, k)
    c.translate(-box[0], -box[1])
    takes.play_one(c, take["people"][who], i, k)
    return s.toarray(colorType=sk.ColorType.kBGRA_8888_ColorType)


def on_paper(im, paper=PAPER):
    a = im[:, :, 3:].astype(np.float32) / 255
    return (im[:, :, :3] * a + np.array(paper) * (1 - a)).astype(np.uint8)


def whole(take, who, i, longest=900):
    """The whole person on paper, with the line of the floor and the things of the take."""
    import skia as sk
    box = take["people"][who]["drawings"][i].get("box") or chart._box(take, 0)      # a grey figure has no box of its own
    m = .06 * max(box[2] - box[0], box[3] - box[1])
    b = [box[0] - m, box[1] - m, box[2] + m, max(box[3], take["origin"][1]) + m]
    return np.array(chart._paint(take, longest / max(b[2] - b[0], b[3] - b[1]), b, i).toarray(colorType=sk.ColorType.kBGRA_8888_ColorType))[:, :, :3]
