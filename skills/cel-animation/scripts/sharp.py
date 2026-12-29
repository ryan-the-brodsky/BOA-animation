"""How sharp are the eyes that judge this film? Every judging round holds, unnamed, two identical pictures and a few planted faults that somebody has put in on purpose. Nobody has to order that: swarm.py (arms, hands, necks), cards.py (the
narrow questions) and rank.py (blind pairs) put them in by themselves, and the report of the line names three numbers together (sentence): confirmed faults per 100 pieces, planted faults found, people nobody was asked about.
One of them alone says nothing: "no fault" from eyes that find one planted fault of four is no praise, and whoever nobody was asked about is not in the first number at all.

Planted for arms, into the film's own drawings:
    sleeve   the whole arm between shoulder and wrist is painted out, hand and cuff float. A check that measures where the drawing says its sleeve is passes it
    cuff     the hand is pushed off the end of its sleeve
For the narrow questions: planted() of each question, the pictures of its own exam. Kept in controls.json beside the pages; no real result ever sees one of them."""
import json
from pathlib import Path

LEAST = 8                                                      # with fewer new pictures than this a round is a repair, and a control would cost more than the question
PLANTS = "sleeve", "cuff", "sleeve"                            # a few: 3 planted and one twin are about 3,500 tokens a round
FAULT = 2                                                      # an answer with this weight and more names a fault
DULL = .6                                                      # whoever finds less of the planted ones is not to be believed when he finds nothing


def _read(f, other):
    try:
        return json.loads(Path(f).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return other


def _write(f, what):
    Path(f).write_text(json.dumps(what, ensure_ascii=False, indent=0), encoding="utf-8")


# -------------------------------------------------------------------- planted faults
def can(a, side, w, h):
    """Is this arm whole in the picture and long enough to plant something in it?"""
    import numpy as np
    q = (a or {}).get(side) or {}
    P = [q.get(j) for j in ("shoulder", "elbow", "wrist", "tips")]
    if any(p is None or not (0 < p[0] < w and 0 < p[1] < h) for p in P) or not (a.get("chin") and a.get("hair_top")):
        return False
    head = float(np.hypot(*np.subtract(a["chin"], a["hair_top"])))
    return head > .05 * h and np.hypot(*np.subtract(P[2], P[0])) > .8 * head


def plant(im, a, side, kind):
    """The same picture with one known fault in this arm. a: the joints of this person in points of the picture"""
    import cv2
    import numpy as np
    s, e, w, t = (np.array(a[side][j], float) for j in ("shoulder", "elbow", "wrist", "tips"))
    head = float(np.hypot(*np.subtract(a["chin"], a["hair_top"])))
    p = lambda q: tuple(int(round(v)) for v in q)
    gone, size = np.zeros(im.shape[:2], np.uint8), im.shape[1::-1]
    chest, long = np.array(a["chin"], float) + [0, .8 * head], (w - s) / max(1e-6, float(np.hypot(*(w - s))))
    out = np.array([-long[1], long[0]])                        # square to the arm, away from the trunk
    out = out if out @ ((s + e + w) / 3 - chest) >= 0 else -out
    if kind == "sleeve":
        for x, y in (s, e), (e, w + .12 * (e - w)):
            cv2.line(gone, p(x), p(y), 255, max(3, int(.62 * head)), cv2.LINE_8)
        return _paint_out(im, gone, out)
    c, r = (w + t) / 2, max(.75 * float(np.hypot(*(t - w))), .3 * head)
    cv2.circle(gone, p(c), int(r), 255, -1)
    y, x = (int(np.clip(v, 2, n - 3)) for v, n in zip(c[::-1], im.shape))
    skin = np.median(im[y - 2:y + 3, x - 2:x + 3].reshape(-1, im.shape[2]), 0)
    hand = (gone > 0) & (np.abs(im.astype(int) - skin).max(-1) < 48)                    # the hand and its line, not the wall round it
    if hand.sum() > .12 * (gone > 0).sum():
        parts = cv2.connectedComponents(hand.astype(np.uint8))[1]
        hand = parts == parts[y, x] if parts[y, x] else hand    # not the tip of the other hand beside it
        k = max(3, int(.03 * head) | 1)
        hand = cv2.morphologyEx(hand.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((2 * k + 1, 2 * k + 1), np.uint8))
        gone = np.where(cv2.dilate(hand, np.ones((k, k), np.uint8)) > 0, gone, 0).astype(np.uint8)
    along = (w - e) / max(1e-6, float(np.hypot(*(w - e))))
    aside = np.array([-along[1], along[0]])
    to = max((c + .3 * r * along + k * .9 * r * aside for k in (1, -1)), key=lambda q: float(np.hypot(*(q - chest))) - 9 * max(0., r - min(q[0], size[0] - q[0], q[1], size[1] - q[1])))      # away from the trunk, but in the picture
    M = np.float32([[1, 0, to[0] - c[0]], [0, 1, to[1] - c[1]]])
    there = cv2.warpAffine(gone, M, size)[..., None] > 127
    return np.where(there, cv2.warpAffine(im, M, size), _paint_out(im, gone, out)).astype(im.dtype)


def _paint_out(im, gone, way):
    """What lies there gets the colours of what lies beyond it, in the direction "way": the wall and not the coat, else the trunk would only look wider"""
    import cv2
    import numpy as np
    y, x = np.nonzero(gone)
    if not len(x):
        return im.copy()
    h, w = gone.shape
    d = np.tile(way, (len(x), 1))
    at, todo = np.stack([x, y], 1).astype(float), np.ones(len(x), bool)
    for _ in range(h + w):                                     # outwards until the arm is behind us, or the picture ends
        q = at[todo] + 2 * d[todo]
        inside = (q[:, 0] >= 0) & (q[:, 0] < w) & (q[:, 1] >= 0) & (q[:, 1] < h)
        i = np.nonzero(todo)[0]
        at[i[inside]] = q[inside]
        still = inside.copy()
        still[inside] = gone[q[inside, 1].astype(int), q[inside, 0].astype(int)] > 0
        todo[i[~still]] = False
        if not todo.any():
            break
    out = im.copy()
    far = np.clip(at + 4 * d, 0, [w - 1, h - 1]).astype(int)      # a little further: past the line at the edge
    out[y, x] = im[far[:, 1], far[:, 0]]
    soft = cv2.medianBlur(out, 5)
    return np.where(gone[..., None] > 0, soft, im).astype(im.dtype)


# -------------------------------------------------------------------- the book of the controls
def keep(d, C):
    _write(Path(d) / "controls.json", C)


def controls(d):
    return _read(Path(d) / "controls.json", [])


def more(d, C):
    """New controls are added to what lies there, one program after the other"""
    from desk import change
    change(Path(d) / "controls.json", lambda old: old + C, list)


def among(mine, more, dice):
    """The controls lie anywhere between the others, never the two identical ones side by side if there is room."""
    out = list(mine)
    for c in more:
        out.insert(dice.randint(0, len(out)), c)
    for c in more:
        i = out.index(c)
        if c.get("truth") == "same" and len(out) > 3 and any(0 <= j < len(out) and out[j].get("key") == c.get("of") for j in (i - 1, i + 1)):
            out.insert(0 if i > len(out) / 2 else len(out), out.pop(i))
    return out


def count(d, named):
    """named(control, page) -> (has a fault been named on it, the same for its twin), None where there is no answer. -> {"planted", "found", "twins", "same"}, kept in sharp.json beside the pages"""
    q = dict(planted=0, found=0, twins=0, same=0)
    for c in controls(d):
        for g in c["pages"]:
            a, b = named(c, g)
            if a is None or c["truth"] == "same" and b is None:
                continue
            if c["truth"] == "same":
                q["twins"] += 1
                q["same"] += a == b
            else:
                q["planted"] += 1
                q["found"] += bool(a)
    _write(Path(d) / "sharp.json", q)
    return q


def told(q):
    """In one sentence for whoever reads the judge's output"""
    if not q["planted"] and not q["twins"]:
        return ""
    dull = q["planted"] >= 3 and q["found"] < DULL * q["planted"]
    return (f"{'LOOK ' if dull else ''}How sharp these eyes are: {q['found']} of {q['planted']} planted faults found" + (f", {q['same']} of {q['twins']} identical pictures judged alike" if q["twins"] else "")
            + (". So \"nothing found\" says little here: ask again with a stronger model, or look yourself" if dull else ""))


# -------------------------------------------------------------------- the three numbers of the report
def sums(folders):
    q = dict(planted=0, found=0, twins=0, same=0)
    for d in folders:
        for k, v in _read(Path(d) / "sharp.json", {}).items():
            q[k] = q.get(k, 0) + v
    return q


def sentence(looked, confirmed, q, unasked, people, silent=()):
    """Always all three, also when one of them is not known"""
    T = [f"Confirmed faults: {100 * confirmed / looked:.1f} per 100 pieces ({confirmed} of {looked} that checkers looked at)" if looked else "Confirmed faults: not known, no checker has looked at anything",
         f"planted faults found: {q['found']} of {q['planted']}" if q["planted"] else "planted faults found: not known, no round has held any yet",
         f"people nobody was asked about: {unasked} of {people}"]
    return "; ".join(T) + "." + (f" Identical pictures judged alike: {q['same']} of {q['twins']}." if q["twins"] else "") + (f" People in the picture and not one question: shot {', '.join(silent)}." if silent else "")
