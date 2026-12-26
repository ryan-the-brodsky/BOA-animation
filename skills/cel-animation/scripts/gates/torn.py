"""Cards for the question "torn": somebody whose finished drawing is moved by a program ("lives": true, night/alive.py), twice side by side: once as drawn, once as moved, on the picture on which the neck has gone furthest.
On top the overview, below it both shoulders LARGE. Which of the two is which only the program knows. Only the moved one can be torn by the moving: all 22 real tears of a finished film were named in that picture, never in both.
A film with a machine of its own makes such pairs itself: pair(drawn, moved, joints, ...)."""
import copy
import random
from pathlib import Path

import cv2
import numpy as np

import joined
import onedrawing as D
import wholearms as W

BIG, STRIP, LEAST = 440, 28, .02                               # width of one picture on the card; the strip with the words; so many heads the neck has to go, or nothing can come apart


def pair(drawn, moved, q, box, x, file, side):
    """side 1: the moved one is picture 2. q: one person of M.people(), box and x as wholearms.in_shot() gives them; the same piece is cut out of both pictures."""
    P, rows = (drawn, moved) if side else (moved, drawn), []
    whole = [W.picture(p, box, x, file) and cv2.imread(str(file)) for p in P]
    if any(w is None for w in whole):
        return None
    rows.append(("whole", whole))
    k, (h, w) = drawn.shape[1] / 1920, drawn.shape[:2]
    for word, p, half in joined.places(q["joints"], 1920 * h / w)[:2]:
        if p is not None:
            r = int(min(half * k, h / 2))
            u, v = int(np.clip(p[0] * k, r, w - r)), int(np.clip(p[1] * k, r, h - r))
            rows.append((word + ", large", [c[v - r:v + r, u - r:u + r] for c in P]))
    out = []
    for word, two in rows:
        two = [cv2.resize(c, (BIG, round(c.shape[0] * BIG / c.shape[1])), interpolation=cv2.INTER_AREA if c.shape[1] > BIG else cv2.INTER_CUBIC) for c in two]
        z = np.full((two[0].shape[0] + STRIP, 2 * BIG + 12, 3), 255, np.uint8)
        for n, c in enumerate(two):
            z[STRIP:, n * (BIG + 12):n * (BIG + 12) + BIG] = c
            cv2.putText(z, f"{n + 1}  {word}", (n * (BIG + 12) + 4, 20), 0, .6, (20, 20, 20), 1, cv2.LINE_AA)
        out.append(z)
    cv2.imwrite(str(file), np.vstack(out), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return str(file)


def weights(side):
    """No, in 1, in 2, in both, cannot tell. A gap in both is a matter of the drawing: "joined" asks for it."""
    w = [0, 0, 2, 1, 0] if side else [0, 2, 0, 1, 0]
    return {q: w for q in ("body", "piece", "held")}


SAY = {"body": "the body comes apart when it moves: the clothes have to go along with it", "piece": "a piece of the clothes stays behind when the body moves", "held": "the thing in the hand stays behind when the body moves"}
SAYS = {q: ["", s, s, s, ""] for q, s in SAY.items()}


def cards(M, pieces, folder):
    if not M.made:                                             # nobody but our own machine moves finished drawings
        return []
    from night import film
    table = copy.deepcopy(M.machine.table)
    for s in table["shots"]:
        for p in s.get("people", ()):
            p["lives"] = False
    calm, out, by = film.Film(M.home, table), [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for name, Q in by.items():
        a, b = M.machine.shot(name), calm.shot(name)
        if not any(p.get("lives") for p in a.row.get("people", ())):
            continue
        a.arrange(1.), b.arrange(1.)
        for piece in Q:
            two = [[p for p in s.persons if p.who == piece.about["who"] and isinstance(p, film.Taken)] for s in (a, b)]
            far = (0, 0)
            for p, q in zip(*two):
                for f in range(0, a.n, 2):
                    if p.there(f) and q.there(f) and p.life:
                        far = max(far, (float(np.hypot(*np.subtract(p.at_frame("neck", f)[0], q.at_frame("neck", f)[0]))) / p.size, f))
            q = M.people(name, far[1]).get(piece.about["who"]) if far[0] > LEAST else None
            if not q or not W.arms_seen(q):
                continue
            f, key = far[1], f"{piece.key}-{far[1]:03d}"
            P = [np.array(s.picture(f, 1.).toarray())[:, :, 2::-1] for s in (b, a)]
            side = random.Random(key).randrange(2)
            if file := pair(*P, q, q["box"], W.top(q), Path(folder) / f"torn-{key}.jpg", side):
                out.append(dict(key=key, piece=piece.key, shot=name, file=file, say="the person under the arrow", seconds=piece.seconds, weights=weights(side), says=SAYS))
        a.forget(), b.forget()
    return out


# -------------------------------------------------------------------- the exam
PLANTED = [("waits", "left"), ("hip", "right"), ("points", "left"), ("telephone", "right"), ("walks", "left"), ("thinks", "left"), ("sits", "right")]


def planted(folder):
    """The whole person leans in one piece: healthy. One sleeve does not go along: torn."""
    import exam_people as X
    from twolegs import _put, _tube
    who = ("woman", "man")
    jobs = {n: (q[1], q[2], who[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n != "lies"}
    T, out = X.draw(jobs), []
    for i, (n, w) in enumerate([(n, None) for n in jobs] + PLANTED):
        if n not in T:
            continue
        t, p = T[n], jobs[n][2]
        d = t["people"][p]["drawings"][0]
        x0, y0, x1, y1 = d["box"]
        k = 900 / (y1 - y0)
        b, h = (x0 - 260 / k, y0 - 160 / k, x1 + 260 / k, y1 + 20 / k), d["head"] * k
        J = {a: (np.array(v, float) - b[:2]) * k for a, v in d["joints"].items()}
        im = D.layer(t, p, 0, b, k)
        lean, hip = .16 * (1 if i % 2 else -1), J["hips middle"][1]      # sideways, more the higher above the hips
        bent = lambda q: cv2.warpAffine(q, np.float32([[1, -lean, lean * hip], [0, 1, 0]]), (q.shape[1], q.shape[0]))
        go = im.copy()
        if w:
            s, e = J[f"{w} shoulder"], J[f"{w} elbow"]
            arm = _tube(im.shape, [s + .1 * (e - s), e], .36 * h)
            go = _put(bent(np.where(arm[:, :, None] > 0, 0, im).astype(np.uint8)), np.where(arm[:, :, None] > 0, im, 0).astype(np.uint8))
        else:
            go = bent(go)
        yy, xx = np.nonzero(np.maximum(im[:, :, 3], go[:, :, 3]) > 40)
        z = im.shape[1] / 1920
        top = (J["neck"][0] + lean * (hip - J["neck"][1]), J["neck"][1] - 1.2 * h)
        q = {"joints": {"hair_top": [v / z for v in top], "chin": [top[0] / z, (top[1] + h) / z], **{a: {"shoulder": [v / z for v in J[f"{a} shoulder"]]} for a in ("right", "left")}}}
        side = i // 2 % 2
        f = pair(D.on_paper(im), D.on_paper(go), q, (xx.min() / z, yy.min() / z, xx.max() / z, (hip + 1.2 * h) / z), J["neck"][0] / z, Path(folder) / f"torn-{i}.jpg", side)
        out.append((dict(key=f"{'torn' if w else 'ok'} {n}", shot="exam", file=f, say="the person under the arrow", seconds=1, weights=weights(side), says=SAYS), {"body": [2 if side else 1, 3], "piece": "either", "held": "either"} if w else {}))
    return out
