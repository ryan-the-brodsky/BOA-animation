"""Is it one figure, or pieces laid on one another? The places where parts meet, each cut out large: shoulders, cuffs and thumbs, waist, collar, hair. Three places on a card, one letter for each.
The places come from the joints of the take. Arms as a whole, fingers and necks have their own checkers (swarm.py)."""
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D
from material import card, sha

MOST = 2                                                        # drawings of one person in one shot
SIZE = 440                                                      # pixels of one place
NAMES = {"shoulder": "shoulder", "cuff": "cuff and hand", "waist": "waist", "collar": "neck and neckline", "hair": "hair and forehead"}


def places(d):
    """[(kind, middle, direction away from the body, half a side of the cut-out)] in points of the take."""
    J, P, h = {k: np.array(v, float) for k, v in d["joints"].items()}, {k: np.array(v, float) for k, v in d["face"]["points"].items()}, float(d["head"])
    out = []
    for w in ("left", "right"):
        s, e, r, g = J[f"{w} shoulder"], J[f"{w} elbow"], J[f"{w} wrist"], np.array(d["grip"][w], float)
        out += [(f"{w} shoulder", s + .28 * (e - s), e - s, .62 * h), (f"{w} cuff", r + .2 * (g - r), g - r, .55 * h)]
    hips, spine = J["hips middle"], J["spine bottom"]
    neck, chin = J["neck"], P["chin"]
    return out + [("waist", hips * .5 + spine * .5, hips - J["spine top"], .85 * h), ("collar", neck * .6 + (chin + P["nape"]) * .2, neck - J["skull on neck"], .55 * h), ("hair", (P["hairline"] + P["left temple"] + P["right temple"]) / 3, P["crown"] - P["chin"], .6 * h)]


def seen(q, spot, size):
    """Is this place inside the picture of the shot, and large enough there that anybody could see a fault?"""
    x, y = q["place"](spot)
    k = abs(q["place"]((spot[0] + size, spot[1]))[0] - x) * 1920
    return .02 < x < .98 and .02 < y < .98 and k > 26           # 26 pixels: half a head of a person whose head is a twentieth of the height


def drawn_there(take, who, i, w):
    """Is this arm seen? How much of its paint is not covered by what is painted later."""
    d = take["people"][who]["drawings"][i]
    part, last = f"arm{w[0].upper()}", max((n for n, o in enumerate(d["ops"]) if o[0] == "body" and o[1] == "fill"), default=0)
    mine = [n for n, o in enumerate(d["ops"]) if o[0] == part and o[1] == "fill"]
    return bool(mine) and max(mine) > last * .5


def piece_of(take, who, i, spot, half, spoil=None, way=None):
    more, k = 1.3 if spoil else 1., SIZE / (2 * half)          # a spoiled one is cut out of a larger picture, so that what was shifted leaves no empty edge
    h = half * more
    im = D.layer(take, who, i, (spot[0] - h, spot[1] - h, spot[0] + h, spot[1] + h), k)
    im = spoil(im, way) if spoil else im
    m = (im.shape[0] - SIZE) // 2
    return cv2.resize(D.on_paper(im[m:m + SIZE, m:m + SIZE]), (SIZE, SIZE))


def sets(L):
    """Three on a card, and never two of the same kind that could be compared with each other as left and right."""
    L = sorted(L, key=lambda q: ("shoulder", "cuff", "waist", "collar", "hair").index(q[0].split()[-1]))
    n = -(-len(L) // 3)
    return [L[k::n] for k in range(n)]


def cards(M, pieces, folder):
    out, known = [], set()                                     # the same drawing in two shots: every place of it is asked once
    for p in pieces:
        for q in D.in_shot(M, p, MOST):
            d = q["take"]["people"][q["who"]]["drawings"][q["i"]]
            if "ops" not in d:
                continue
            L = [s for s in places(d) if seen(q, s[1], s[3]) and (s[0].split()[0] not in ("left", "right") or drawn_there(q["take"], q["who"], q["i"], s[0].split()[0]))]
            L = [s for s in L if (q["name"], q["i"], s[0]) not in known]
            known |= {(q["name"], q["i"], s[0]) for s in L}
            for n, three in enumerate(sets(L) if L else ()):
                key = f"{p.key}-{q['f']:03d}-{n + 1}"
                f = card(folder / f"seam-{key}.jpg", [piece_of(q["take"], q["who"], q["i"], s[1], s[3]) for s in three] + [np.full((SIZE, SIZE, 3), 250, np.uint8)] * (3 - len(three)))
                out.append(dict(key=key, piece=p.key, shot=q["shot"], file=str(f), seconds=p.seconds, say=say(three)))
    return out


def say(three):
    return ", ".join(f"{'ABC'[k]}: {NAMES[s[0].split()[-1]]}" for k, s in enumerate(three)) + ("" if len(three) == 3 else ". The rest is empty")


# -------------------------------------------------------------------- the exam
def _cut(im, way, at=.0, bow=.10):
    """The part of the picture that lies beyond a slightly bowed line through the middle, and the line."""
    n = im.shape[0]
    y, x = np.mgrid[:n, :n].astype(np.float32) / n - .5
    a = np.array(way, float) / max(1e-6, np.linalg.norm(way))
    along, across = x * a[0] + y * a[1], -x * a[1] + y * a[0]
    return along - at + bow * (across / .3) ** 2 * .3, a


def _moved(im, beyond, shift):
    n = im.shape[0]
    M = np.float32([[1, 0, shift[0] * n], [0, 1, shift[1] * n]])
    top = np.where((beyond > 0)[:, :, None], im, 0).astype(np.uint8)
    base = np.where((beyond > 0)[:, :, None], 0, im).astype(np.uint8)
    t = cv2.warpAffine(top, M, (n, n), flags=cv2.INTER_LINEAR)
    a = t[:, :, 3:] / 255.
    return (t * a + base * (1 - a)).astype(np.uint8), cv2.warpAffine(np.where(beyond > 0, 255, 0).astype(np.uint8), M, (n, n)), t[:, :, 3]


def step(size):
    def do(im, way):
        far, a = _cut(im, way)
        return _moved(im, far, (-a[1] * size, a[0] * size))[0]
    return do


def gap(size):
    def do(im, way):
        far, a = _cut(im, way)
        return _moved(im, far, a * size)[0]
    return do


def closed(size, shift=.0):
    """The part has an outline of its own all round and lies on the other one like cut paper."""
    def do(im, way):
        far, a = _cut(im, way, bow=.45)
        out, mask, there = _moved(im, far, (-a[1] * shift, a[0] * shift))
        edge = cv2.dilate(mask, np.ones((3, 3), np.uint8)) - cv2.erode(mask, np.ones((3, 3), np.uint8))
        edge = cv2.dilate(edge, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size)))
        on = (edge > 0) & (out[:, :, 3] > 0)
        out[on] = (28, 23, 28, 255)
        return out
    return do


FAULTS = {"closed": (closed(7, .02), closed(4)), "gap": (gap(.07), gap(.03)), "step": (step(.10), step(.05))}
LETTER = {"closed": [1], "gap": [2], "step": [3]}


def planted(folder):
    """The people of the exam of `doing`, cut out at the same places. One place of a spoiled card has the fault, gross or small; the two others are healthy."""
    import exam_people as X
    jobs = {n: (q[1], q[2], ("man", "woman")[i % 2]) for i, (n, q) in enumerate(X.meaning().items()) if n in ("waits", "hip", "sits", "points", "walks", "thinks", "telephone", "cheers")}
    T, out, turn = X.draw(jobs), [], 0
    how = [(k, h) for h in (0, 1) for k in FAULTS]
    for n, t in T.items():
        who = jobs[n][2]
        d = t["people"][who]["drawings"][0]
        L = [s for s in places(d) if s[0].split()[0] not in ("left", "right") or drawn_there(t, who, 0, s[0].split()[0])]
        for k, three in enumerate(sets(L)):
            turn += 1
            bad = turn * 2 % len(three) if turn % 4 else None
            ims, truth, name = [], {}, "ok"
            for j, s in enumerate(three):
                spoil = None
                if j == bad:
                    kind, hard = how[(turn + turn // 4) % 6]
                    spoil, name = FAULTS[kind][hard], f"{kind} {'small' if hard else 'gross'} {s[0]}"
                    truth = {"abc"[j]: LETTER[kind]}
                ims.append(piece_of(t, who, 0, s[1], s[3], spoil, s[2]))
            f = card(Path(folder) / f"{sha('seam', n, k)}.jpg", ims + [np.full((SIZE, SIZE, 3), 250, np.uint8)] * (3 - len(ims)))
            out.append((dict(key=f"{n} {k}: {name}", shot="exam", file=str(f), seconds=1, say=say(three)), truth))
    return out
