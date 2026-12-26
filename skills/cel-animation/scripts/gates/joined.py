"""Cards for the question "joined": one person on one picture. On the left the whole person, on the right the places where one part meets the next, out of the same picture, LARGE: both shoulders, both hands.
With the small picture alone every checker passed the largest torn shoulder of a finished film; with the large places beside it every one of them named it. Which pictures of a shot: those of wholearms.py, the pose that
stands longest and the far end of a large gesture. For any film in which one knows who is where (who.py, or the joints of this skill)."""
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D
import wholearms as W

SIZE, TALL, STRIP = 300, 632, 28                               # a large place and the whole person, in pixels of the card; the strip with the words
HALF, LEAST = .55, 40                                          # half a side of a large place, in heads; in points of a picture 1920 wide, below it there is nothing to enlarge


def places(J, tall=1080):
    """[(word, middle, half a side)] in points of a picture 1920 wide and so many tall. middle None: nobody knows where it is"""
    if not J.get("chin") or not J.get("hair_top"):
        return []
    chin, head, out = np.array(J["chin"], float), float(np.hypot(*np.subtract(J["chin"], J["hair_top"]))), []
    for word, joint in (("shoulder", "shoulder"), ("hand", "wrist")):
        for side, s in (("right", -1), ("left", 1)):           # the right one of a person stands on the left of the picture
            a = J.get(side) or {}
            p = np.array(a[joint], float) if a.get(joint) else None
            if word == "shoulder":                             # only the head is known: the shoulders lie beside the chin
                p = p + (.15 * np.sign(chin[0] - p[0]) * head, 0) if p is not None else chin + (s * .8 * head, .45 * head)
            elif p is not None and a.get("elbow"):
                p = p + .25 * head * (p - a["elbow"]) / max(1., float(np.hypot(*(p - a["elbow"]))))
            out.append((word, p if p is not None and 0 < p[0] < 1920 and 0 < p[1] < tall else None, max(LEAST, HALF * head)))
    return out


def card(picture, q, box, x, file):
    """The whole person and up to four large places. q: one person of M.people(); box and x as wholearms.in_shot() gives them."""
    L = places(q["joints"], 1920 * picture.shape[0] / picture.shape[1])
    if not L or not W.picture(picture, box, x, file):
        return None
    a = D.fit(cv2.imread(str(file)), TALL)
    z = np.full((max(a.shape[0], 2 * (SIZE + STRIP)), a.shape[1] + 12 + 2 * (SIZE + 8), 3), 255, np.uint8)
    z[:a.shape[0], :a.shape[1]] = a
    h, w = picture.shape[:2]
    k = w / 1920
    for i, (word, p, half) in enumerate(L):
        x0, y0, r = a.shape[1] + 12 + (i % 2) * (SIZE + 8), (i // 2) * (SIZE + STRIP), int(min(half * k, h / 2))
        cv2.putText(z, word + (", large" if p is not None else ": not to be seen"), (x0 + 2, y0 + 20), 0, .55, (20, 20, 20), 1, cv2.LINE_AA)
        if p is None:
            continue
        u, v = int(np.clip(p[0] * k, r, w - r)), int(np.clip(p[1] * k, r, h - r))      # at the edge of the picture the square moves inwards
        c = picture[v - r:v + r, u - r:u + r]
        z[y0 + STRIP:y0 + STRIP + SIZE, x0:x0 + SIZE] = cv2.resize(c, (SIZE, SIZE), interpolation=cv2.INTER_AREA if c.shape[0] > SIZE else cv2.INTER_CUBIC)
    cv2.imwrite(str(file), z, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return str(file)


def cards(M, pieces, folder):
    out, by = [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for name, Q in by.items():
        R = W.in_shot(M, name, {p.about["who"] for p in Q})
        P = M.pictures([(name, f) for q in R.values() for f, *_ in q], 1920) if R else {}
        for p in Q:
            for f, box, x, wears in R.get(p.about["who"], ()):
                q, key = M.people(name, f).get(p.about["who"]), f"{p.key}-{f:03d}"
                if q and (file := card(P[name, f], q, box, x, Path(folder) / f"joined-{key}.jpg")):
                    out.append(dict(key=key, piece=p.key, shot=name, file=file, say=f"the person under the arrow: {wears}", seconds=p.seconds))
    return out


# -------------------------------------------------------------------- the exam
def spoiled(im, J, how, w, h):
    """im: the person without paper, J: joints in its pixels, w: the side, h: the head in pixels"""
    from twolegs import _put, _tube
    s, e, r = (J[f"{w} {k}"] for k in ("shoulder", "elbow", "wrist"))
    unit = lambda v: v / max(1., float(np.linalg.norm(v)))
    go = lambda part, by: cv2.warpAffine(part, np.float32([[1, 0, by[0]], [0, 1, by[1]]]), (im.shape[1], im.shape[0]))
    cut = lambda mask: np.where(mask[:, :, None] > 0, im, 0).astype(np.uint8)
    less = lambda mask: np.where(mask[:, :, None] > 0, 0, im).astype(np.uint8)
    if how == "torn":                                          # the sleeve has stayed behind: a strip of the room between body and arm
        a, n = unit(e - s), unit(np.array([-(e - s)[1], (e - s)[0]]))
        return less(_tube(im.shape, [s + .16 * h * a - .6 * h * n, s + .16 * h * a + .6 * h * n], .06 * h))
    if how == "hand":
        tip = r + unit(r - e) * h
        hand = _tube(im.shape, [r + unit(r - e) * .1 * h, tip], .4 * h)
        return _put(less(hand), go(cut(hand), .34 * h * unit(np.array([-(r - e)[1], (r - e)[0]]))))
    m = np.zeros(im.shape[:2], np.uint8)                       # "neck": the head stands beside its collar
    y = int(J["neck"][1] - .12 * h)
    m[:y, int(J["neck"][0] - 1.1 * h):int(J["neck"][0] + 1.1 * h)] = 255
    return _put(less(m), go(cut(m), (.30 * h, -.06 * h)))


PLANTED = [("waits", "torn", "left"), ("hip", "torn", "right"), ("points", "torn", "left"), ("telephone", "torn", "right"), ("walks", "torn", "left"), ("waits", "hand", "right"), ("points", "hand", "left"), ("walks", "hand", "right"),
           ("waits", "neck", "left"), ("walks", "neck", "left")]


def planted(folder):
    import exam_people as X
    who = ("woman", "man")
    jobs = {n: (q[1], q[2], who[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n != "lies"}
    T, out = X.draw(jobs), []
    for i, (n, how, w) in enumerate([(n, None, None) for n in jobs] + PLANTED):
        if n not in T:
            continue
        t, p = T[n], jobs[n][2]
        d = t["people"][p]["drawings"][0]
        x0, y0, x1, y1 = d["box"]
        k = 900 / (y1 - y0)
        b, h = (x0 - 260 / k, y0 - 160 / k, x1 + 260 / k, y1 + 20 / k), d["head"] * k
        J = {a: (np.array(v, float) - b[:2]) * k for a, v in d["joints"].items()}
        im = D.layer(t, p, 0, b, k)
        im = spoiled(im, J, how, w, h) if how else im
        yy, xx = np.nonzero(im[:, :, 3] > 40)
        z = im.shape[1] / 1920
        top = (J["neck"][0], J["neck"][1] - 1.2 * h)
        q = {"joints": {"hair_top": [v / z for v in top], "chin": [top[0] / z, (top[1] + h) / z], **{s: {j: [v / z for v in J[f"{s} {j}"]] for j in ("shoulder", "elbow", "wrist")} for s in ("right", "left")}}}
        f = card(D.on_paper(im), q, (xx.min() / z, yy.min() / z, xx.max() / z, (J["hips middle"][1] + 1.2 * h) / z), J["neck"][0] / z, Path(folder) / f"joined-{i}.jpg")
        truth = {"torn": "shoulder", "hand": "hand", "neck": "neck"}.get(how)
        out.append((dict(key=f"{how or 'ok'} {n}", shot="exam", file=f, say="the person under the arrow", seconds=1), {**{a: "either" for a in ("shoulder", "neck", "hand")}, truth: [1, 2]} if how else {}))
    return out
