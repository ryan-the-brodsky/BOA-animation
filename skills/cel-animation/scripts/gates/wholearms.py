"""Cards for the question "wholearms": one whole person on one picture. A cut-out of one arm (swarm.py) cannot show that the other one is missing, that an arm is too long for its body or that it grows out of the chest.
Which picture of a shot: the pose that stands longest and, if somebody makes a large gesture, its far end: that is where viewers named arms. For any film in which one knows who is where (who.py, or the joints of this skill)."""
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D

MOST, SMALL = 6, .3                                            # people in a shot, more are a crowd; height of a person in the picture, below it nobody can judge an arm
LOOKS, STEP = 16, 4                                            # pictures of a shot that are compared, and how far apart they are at least
SAME, LARGE, GREY = .02, .12, 28                               # share of the body that differs: below the first it is the same pose, above the second a large gesture. A point differs from so many grey levels on
BUST = .5                                                      # of a head must be seen of the body below the chin
HEAD = .6                                                      # how much alike a head must be to count as found again
TALL, ROOM, STRIP = 620, .08, 24                               # the longer side of a card; room round the person; the strip with the arrow


def field(box):
    """Where the arms of somebody move: the box and a third of it to both sides."""
    x0, y0, x1, y1 = box
    return x0 - .35 * (x1 - x0), y0, x1 + .35 * (x1 - x0), y1


def cut(p, box, size=None):
    """A part of a picture; what lies outside of it is black, so that two parts of the same size lie on each other."""
    x0, y0, x1, y1 = box
    k = p.shape[1] / 1920
    w, h = size or (max(8, round((x1 - x0) * k)), max(8, round((y1 - y0) * k)))
    T = np.float32([[w / (x1 - x0) / k, 0, -x0 * w / (x1 - x0)], [0, h / (y1 - y0) / k, -y0 * h / (y1 - y0)]])
    return cv2.warpAffine(p, T, (w, h), flags=cv2.INTER_AREA)


def poses(P, Q):
    """P: {picture: BGR}, Q: {picture: joints and box of one person} -> [the picture whose pose stands longest, and the far end of a large gesture]"""
    F = sorted(Q)
    first = Q[F[0]]["box"]
    A = field(first)
    size = (160, max(24, round(160 * (A[3] - A[1]) / max(1, A[2] - A[0]))))
    chin = (Q[F[0]]["joints"].get("chin") or [0, first[1] + .4 * (first[3] - first[1])])[1]
    body = np.ones(size[::-1], bool)                           # the head speaks and turns: it does not count
    y, x = round((chin - A[1]) / (A[3] - A[1]) * size[1]), [round((v - A[0]) / (A[2] - A[0]) * size[0]) for v in (first[0] + .2 * (first[2] - first[0]), first[2] - .2 * (first[2] - first[0]))]
    body[:max(0, y), x[0]:x[1]] = False
    C = []
    for f in F:
        b = Q[f]["box"]                                        # the camera or the person has moved: the same part of the body
        k = (b[2] - b[0]) / max(1, first[2] - first[0])
        go = lambda x, y: (b[0] + (x - first[0]) * k, b[1] + (y - first[1]) * k)
        c = cv2.GaussianBlur(cv2.cvtColor(cut(P[f], (*go(*A[:2]), *go(*A[2:])), size), cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32)
        C.append((c - c.mean()) / max(4., c.std()) * 45)       # a picture that fades in shows the same pose
    away = np.array([[(np.abs(a - b) > GREY)[body].mean() for b in C] for a in C])
    long = int(np.argmax((away < SAME).sum(1) - away.mean(1)))
    far = int(np.argmax(away[long]))
    return [F[long]] + ([F[far]] if away[long, far] >= LARGE else [])


def reach(p, q, box):
    """The box of who.py is that of the picture that was read. An arm that is stretched out on another one leaves it: what differs between the two and touches the person belongs to the card, up to the width of the person."""
    k, w = 480 / 1920, box[2] - box[0]
    a, b = (cv2.GaussianBlur(cv2.cvtColor(cv2.resize(x, (480, round(480 * x.shape[0] / x.shape[1])), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.int16) for x in (p, q))
    m = cv2.morphologyEx((np.abs(a - b) > GREY).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, L, T, _ = cv2.connectedComponentsWithStats(m)
    x0, y0, x1, y1 = box
    for i in range(1, n):
        l, t, r, u = T[i][0] / k, T[i][1] / k, (T[i][0] + T[i][2]) / k, (T[i][1] + T[i][3]) / k
        if T[i][4] < 60 or r < box[0] or l > box[2] or u < box[1] or t > box[3]:
            continue
        x0, y0, x1, y1 = min(x0, max(l, box[0] - w)), min(y0, max(t, box[1] - .3 * w)), max(x1, min(r, box[2] + w)), max(y1, min(u, box[3]))
    return x0, y0, x1, y1


def arms_seen(q):
    """A face alone, somebody without a head at the edge and a sliver of a body have no arms to judge."""
    (x0, y0, x1, y1), chin = q["box"], q["joints"].get("chin")
    head = chin[1] - y0 if chin else 0
    return head > 0 and min(y1, 1080) - chin[1] > BUST * head and min(x1, 1920) - max(x0, 0) > head


def by_head(P, name, N, F):
    """who.py loses somebody whose arms go far: that is the gesture we look for. The head alone is found again."""
    known = [f for f in F if f in N and (name, f) in P]
    for f in F:
        for g in sorted(known if (name, f) in P else (), key=lambda g: abs(g - f)):
            for w, q in N[g].items():
                b, chin = q["box"], (q["joints"].get("chin") or [0, 0])[1]
                if w in N[f] or q["joints"].get("by head") or chin - b[1] < 60:
                    continue
                x, k = top(q), P[name, g].shape[1] / 1920
                r = .45 * (chin - b[1])
                x0, y0, x1, y1 = (int(max(0, v * k)) for v in (x - r, b[1], x + r, chin))
                t = P[name, g][y0:y1, x0:x1]
                if min(t.shape[:2]) < 16:
                    continue
                m = int(1.2 * (y1 - y0))                       # it has not gone farther than its own height
                X, Y = max(0, x0 - m), max(0, y0 - m)
                R = cv2.matchTemplate(P[name, f][Y:y1 + m, X:x1 + m], t, cv2.TM_CCOEFF_NORMED)
                _, s, _, (u, v) = cv2.minMaxLoc(R)
                if s >= HEAD:
                    go = lambda p: [p[0] + (X + u - x0) / k, p[1] + (Y + v - y0) / k]
                    N[f][w] = {**q, "box": [*go(b[:2]), *go(b[2:])], "joints": {**q["joints"], "hair_top": go([x, b[1]]), "chin": go([x, chin]), "by head": True}}


def in_shot(M, name, want):
    """{who: [(picture, box)]} of the people of one shot who are large enough"""
    n = M.shot(name)["n"]
    F = sorted({round(x) for x in np.linspace(min(3, n - 1), max(0, n - 4), max(2, min(LOOKS, 1 + n // STEP)))} | {int(k.rpartition("_")[2]) for k in ({} if M.made else M.joints()) if k.rpartition("_")[0] == name})
    N = {f: dict(M.people(name, f)) for f in F}
    every = {w for q in N.values() for w in q}
    if not every or len(every) > MOST:
        return {}
    P = M.pictures([(name, f) for f in F], 960)
    if not M.made:
        by_head(P, name, N, F)
    out = {}
    for w in sorted(every & want):
        Q = {f: N[f][w] for f in F if w in N[f] and N[f][w].get("box") and (name, f) in P and arms_seen(N[f][w])}
        if not Q or max(min(q["box"][3], 1080) - max(q["box"][1], 0) for q in Q.values()) < SMALL * 1080:
            continue
        two = poses({f: P[name, f] for f in Q}, Q)
        out[w] = [(f, Q[f]["box"] if M.made or len(two) < 2 else reach(P[name, f], P[name, two[1 - i]], Q[f]["box"]), top(Q[f]), Q[f].get("wears") or w) for i, f in enumerate(two)]
    return out


def top(q):
    """How far to the right the head is"""
    return (q["joints"].get("hair_top") or [(q["box"][0] + q["box"][2]) / 2])[0]


def picture(p, box, x, file):
    """One person, and in the white strip above an arrow that points at the head: often somebody else stands in the picture too."""
    x0, y0, x1, y1 = box
    k, h, w = p.shape[1] / 1920, *p.shape[:2]
    m = ROOM * max(x1 - x0, y1 - y0)
    x0, y0, x1, y1 = (int(v) for v in (max(0, (x0 - m) * k), max(0, (y0 - m) * k), min(w, (x1 + m) * k), min(h, (y1 + m) * k)))
    if x1 - x0 < 40 or y1 - y0 < 40:
        return None
    c = D.fit(p[y0:y1, x0:x1], TALL)
    c = cv2.copyMakeBorder(c, STRIP, 0, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    x = int(min(max((x * k - x0) * c.shape[1] / (x1 - x0), 14), c.shape[1] - 14))
    cv2.fillPoly(c, [np.int32([(x - 13, 3), (x + 13, 3), (x, STRIP - 2)])], (40, 40, 220), cv2.LINE_AA)
    cv2.imwrite(str(file), c, [cv2.IMWRITE_JPEG_QUALITY, 90])
    return str(file)


def cards(M, pieces, folder):
    out, by = [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for name, Q in by.items():
        R = in_shot(M, name, {p.about["who"] for p in Q})
        P = M.pictures([(name, f) for q in R.values() for f, *_ in q], 1920) if R else {}
        for p in Q:
            for f, box, x, wears in R.get(p.about["who"], ()):
                key = f"{p.key}-{f:03d}"
                if file := picture(P[name, f], box, x, Path(folder) / f"wholearms-{key}.jpg"):
                    out.append(dict(key=key, piece=p.key, shot=name, file=file, say=f"the person under the arrow: {wears}", seconds=p.seconds))
    return out


# -------------------------------------------------------------------- the exam
def _ink(im, gone, h):
    """Whoever takes a piece away leaves an open edge: a line along it, as a drawer would close the shape."""
    k = np.ones((3, 3), np.uint8)
    edge = cv2.dilate((gone > 0).astype(np.uint8), k, iterations=2) & (im[:, :, 3] > 128).astype(np.uint8) & (gone == 0).astype(np.uint8)
    im = im.copy()
    im[edge > 0] = (34, 30, 30, 255)
    return im


def spoiled(im, J, how, w, h):
    """im: the person without paper, J: joints in its pixels, w: the arm, h: the head in pixels"""
    from twolegs import _put, _tube
    s, e, r = (J[f"{w} {k}"] for k in ("shoulder", "elbow", "wrist"))
    way = (r - e) / max(1., np.linalg.norm(r - e))
    tip, n, m = r + way * h, im.shape[1], im.shape[0]
    cut = lambda mask: np.where(mask[:, :, None] > 0, im, 0).astype(np.uint8)
    less = lambda mask: np.where(mask[:, :, None] > 0, 0, im).astype(np.uint8)
    go = lambda part, by: cv2.warpAffine(part, np.float32([[1, 0, by[0]], [0, 1, by[1]]]), (n, m))
    arm, hand = _tube(im.shape, [s + .3 * (e - s), e, r, tip], .5 * h), _tube(im.shape, [r + way * .06 * h, tip], .4 * h)
    low = _tube(im.shape, [e + .15 * (r - e), r, tip], .36 * h)
    if how == "missing":
        return _ink(less(arm), arm, h)
    if how == "no hand":
        return _ink(less(hand), hand, h)
    if how == "long":                                          # a new sleeve, one and a half times as long, and the old hand at its end
        by, skin = .75 * (r - s), [int(v) for v in im[int(e[1]), int(e[0])][:3]]
        out = less(_tube(im.shape, [e, r, tip], .5 * h))
        for wide, c in ((.27 * h, (34, 30, 30)), (.27 * h - 3, skin)):
            cv2.polylines(out, [np.int32([s + .3 * (e - s), s + 1.75 * (e - s), r + by])], False, (*c, 255), int(2 * wide), cv2.LINE_AA)
        return _put(out, go(cut(hand), by))
    if how == "stub":
        return _put(_ink(less(low), low, h), go(cut(_tube(im.shape, [r - way * .12 * h, tip], .4 * h)), .85 * (e - r)))
    if how == "ball":
        out, c = im.copy(), [int(v) for v in im[int(e[1]), int(e[0])][:3]]
        at = tuple(int(v) for v in s + .12 * (e - s) - (0, .12 * h))
        cv2.circle(out, at, int(.62 * h), (*c, 255), -1, cv2.LINE_AA)
        cv2.circle(out, at, int(.62 * h), (34, 30, 30, 255), max(2, int(.02 * h)), cv2.LINE_AA)
        return out
    to = J["spine middle"] * .75 + J["neck"] * .25
    if how == "chest":
        return _put(_ink(less(arm), arm, h), go(cut(arm), to - s))
    side = np.array([1 if s[0] < J["neck"][0] else -1, 0]) * h      # "third": the lower arm once more, on the other side of the body
    return _put(im, go(cut(low), to + (0, .5 * h) + .2 * side - e))


PLANTED = [("cheers", "missing", "left"), ("points", "missing", "left"), ("hip", "missing", "left"), ("points", "long", "left"), ("cheers", "long", "right"), ("waits", "long", "left"), ("cheers", "stub", "left"),
           ("points", "stub", "left"), ("telephone", "stub", "left"), ("hip", "ball", "right"), ("waits", "ball", "left"), ("points", "chest", "left"), ("cheers", "chest", "right"), ("waits", "third", "right"), ("hip", "third", "left"),
           ("points", "no hand", "left"), ("scratches", "no hand", "left")]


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
        f = picture(D.on_paper(im), (xx.min() / z, yy.min() / z, xx.max() / z, (J["hips middle"][1] + 1.2 * h) / z), J["neck"][0] / z, Path(folder) / f"wholearms-{i}.jpg")
        out.append((dict(key=f"{how or 'ok'} {n}", shot="exam", file=f, say="the person under the arrow", seconds=1), {**{q: "either" for q in ("side", "reach", "bent", "start", "hands")}, "viewer": [2]} if how else {}))
    return out
