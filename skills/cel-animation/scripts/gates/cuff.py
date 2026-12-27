"""Does the sleeve run on to the hand, or is its end a box of its own? The wrists of one person as the film shows them, cut out large, three on a card. For any film in which one knows who is where (who.py, or the joints of the takes).
The question asks what is drawn there, not whether it is good: asked "do the parts lie on one another like cut paper?", a checker passed 60 of 62 closed cuffs of a finished film. They look like cuffs. What the client saw was the line across the arm."""
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D
import wholearms
from material import card, sha

SIZE, LEAST = 440, 34                                           # pixels of one place; half a side of the cut-out in a picture 1920 wide, below it nobody sees a line
ROOM = .62                                                      # half a side, in heads


def wrists(q):
    """[(side, middle of the cut-out, half a side)] of one person of M.people(): only arms of which one knows the wrist"""
    J = q["joints"]
    if not J.get("chin") or not J.get("hair_top"):
        return []
    head, out = float(np.hypot(*np.subtract(J["chin"], J["hair_top"]))), []
    for side in ("left", "right"):
        a = J.get(side) or {}
        w, e = a.get("wrist"), a.get("elbow")
        if not w or not (0 < w[0] < 1920 and 0 < w[1] < 1080) or ROOM * head < LEAST:
            continue
        back = np.subtract(e, w) / max(1., np.hypot(*np.subtract(e, w))) if e else np.zeros(2)
        out.append((side, np.add(w, back * .12 * head), ROOM * head))
    return out


def place(picture, spot, half):
    """A square out of a picture; at the edge of it the square moves inwards, so that no black corner says anything"""
    h, w = picture.shape[:2]
    k = w / 1920
    r = min(half * k, h / 2)
    x, y = float(np.clip(spot[0] * k, r, w - r)), float(np.clip(spot[1] * k, r, h - r))
    c = picture[int(y - r):int(y + r), int(x - r):int(x + r)]
    return cv2.resize(c, (SIZE, SIZE), interpolation=cv2.INTER_AREA if c.shape[0] > SIZE else cv2.INTER_CUBIC)


def rows(ims, folder, name):
    """[(card, places on it)]: three wrists side by side"""
    out = []
    for n in range(0, len(ims), 3):
        three = ims[n:n + 3]
        out.append((card(Path(folder) / f"cuff-{name}-{n // 3 + 1}.jpg", three + [np.full((SIZE, SIZE, 3), 250, np.uint8)] * (3 - len(three))), len(three)))
    return out


def say(n):
    return "three wrists" if n == 3 else "A and B: a wrist each. C is empty" if n == 2 else "A: a wrist. The rest is empty"


def cards(M, pieces, folder):
    out, by = [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for shot, mine in by.items():
        found = wholearms.in_shot(M, shot, {p.about["who"] for p in mine})
        want = {(p.key, f): wrists(q) for p in mine for f, *_ in found.get(p.about["who"], ()) if (q := M.people(shot, f).get(p.about["who"]))}
        P = M.pictures([(shot, f) for (_, f), L in want.items() if L], 1920)
        for p in mine:
            ims = [place(P[shot, f], spot, half) for (key, f), L in want.items() if key == p.key and (shot, f) in P for _, spot, half in L]
            out += [dict(key=f"{p.key}-{i + 1}", piece=p.key, shot=shot, file=str(file), seconds=p.seconds, say=say(n)) for i, (file, n) in enumerate(rows(ims, folder, p.key))]
    return out


# -------------------------------------------------------------------- the exam
def boxed(im, middle, back, wide, line, flat):
    """The cuff as our own code once drew it: a closed shape across the sleeve, a little wider than it, in one even colour, with the outline all round."""
    b, n = np.array(back, float), np.array([-back[1], back[0]], float)
    a = np.array(middle, float)
    P = np.array([a - n * wide, a + n * wide, a + n * wide + b * .62 * wide, a - n * wide + b * .62 * wide], np.int32)
    out = im.copy()
    x, y = np.clip((a + b * .3 * wide).astype(int), 4, SIZE - 5)
    cloth = np.median(im[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3), 0)
    cv2.fillPoly(out, [P], tuple(float(v) for v in (cloth * .35 + 160 if flat else cloth)), cv2.LINE_AA)
    cv2.polylines(out, [P], True, (28, 23, 28), line, cv2.LINE_AA)
    return out


def across(im, middle, back):
    """Half the width of the sleeve just behind the wrist, in pixels of the cut-out"""
    n, k = np.array([-back[1], back[0]], float), np.array(middle, float) + np.array(back, float) * 46
    paper, best = np.array(D.PAPER, float), []
    for s in (-1, 1):
        r = next((r for r in range(8, SIZE // 2) if not (0 <= (q := k + n * s * r)[0] < SIZE and 0 <= q[1] < SIZE) or np.abs(im[int(q[1]), int(q[0])] - paper).max() < 14), SIZE // 2)
        best.append(r)
    return min(best)


def planted(folder):
    """The people of the exam of `doing`: healthy wrists, and wrists with the old closed cuff, wide and light or in the colour of the sleeve."""
    import exam_people as X
    jobs = {n: (q[1], q[2], ("man", "woman")[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n in ("waits", "hip", "sits", "points", "walks", "thinks", "telephone", "cheers")}
    ims, turn = [], 0
    for n, t in X.draw(jobs).items():
        who = jobs[n][2]
        d = t["people"][who]["drawings"][0]
        J, h = {k: np.array(v, float) for k, v in d["joints"].items()}, float(d["head"])
        for side in ("left", "right"):
            w, e = J[f"{side} wrist"], J[f"{side} elbow"]
            back = (e - w) / max(1e-6, np.linalg.norm(e - w))
            half = ROOM * h
            c, k = w + back * .12 * h, SIZE / (2 * half)
            im = D.on_paper(D.layer(t, who, 0, (c[0] - half, c[1] - half, c[0] + half, c[1] + half), k))[:SIZE, :SIZE].copy()
            m = (w - c) * k + SIZE / 2
            turn += 1
            how = {1: (5, True), 3: (4, False)}.get(turn % 4)
            wide = across(im, m, back)
            if how and 14 < wide < .45 * SIZE:
                im = boxed(im, m, back, wide * 1.06, *how)
            ims.append((im, bool(how and 14 < wide < .45 * SIZE)))
    out = []
    for i in range(0, len(ims), 3):
        file, n = rows([x for x, _ in ims[i:i + 3]], folder, sha("cuff", i))[0]
        out.append((dict(key=f"wrists {i // 3}", shot="exam", file=str(file), seconds=1, say=say(n)), {"abc"[j]: [1, 2, 4] for j, (_, bad) in enumerate(ims[i:i + 3]) if bad}))
    return out


def pairs(both, folder):
    """Real ones, for cards.py exam cuff pairs=FOLDER. both: [(name, picture, was it named?)] -> [(card, truth)]"""
    out = []
    for i in range(0, len(both), 3):
        three = both[i:i + 3]
        file, n = rows([cv2.resize(im, (SIZE, SIZE), interpolation=cv2.INTER_AREA) for _, im, _ in three], folder, sha("real", i, three[0][0]))[0]
        out.append((dict(key=" ".join(f"{q[0]}{'*' if q[2] else ''}" for q in three), shot="exam", file=str(file), seconds=1, say=say(n)), {"abc"[j]: [1, 2, 4, 5] for j, q in enumerate(three) if q[2]}))
    return out
