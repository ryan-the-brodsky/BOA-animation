"""Cards for the question "whatmoves": two seconds in which somebody's body turns round at least twice, in eight pictures, with the words that are spoken meanwhile. living.py counts how often a body goes one way and then back; whether there is
a reason for it, an arm that goes somewhere, a fright, a laugh, only an eye can say. Page: references/living.md"""
from pathlib import Path

import cv2
import numpy as np

import living
import pictures as Q

LONG, MANY, TALL = 42, 8, 300                                  # pictures that a card lasts, pictures on it, points that one of them is high
TWICE = 2                                                      # so often the body turns round in this time: one movement and its settling need no reason of their own
MOST = 2                                                       # cards for one person in one shot
GOES = 2.                                                      # hundredths of an arm from picture to picture: from here on there is an arrow


def stretches(S):
    """[(first picture, how often the body turns round)] of the liveliest stretches of one person that do not overlap. S: [(first picture, joints, arm)], as living.py has them."""
    out = []
    for a, J, arm in S:
        T = living.measure(J, arm)["turns"] if len(J["ls"]) >= LONG // 2 else []
        while T and len(out) < 20:
            n = max(0, len(J["ls"]) - LONG)
            count = [sum(i < t < i + LONG for t in T) for i in range(n + 1)]
            if max(count) < TWICE:
                break
            best = [i for i, c in enumerate(count) if c == max(count)]
            i = best[len(best) // 2]                           # the turns lie in the middle of the card
            out.append((a + i, max(count)))
            T = [t for t in T if not i <= t <= i + LONG]
    return sorted(sorted(out, key=lambda q: -q[1])[:MOST])


def sheet(P, two, arm, file, way=None):
    """P: the pictures. two: both shoulders in each of them, in points of the picture; arm: its length there. The frame stands still, so one sees how the body goes; over each picture an arrow: where it has gone since the one before.
    way: where the body is in each of them, in hundredths of an arm, if the camera moves too."""
    h, w = P[0].shape[:2]
    two = np.array(two, float)
    n = two.mean(1)
    way = n / arm * 100 if way is None else way
    x, y = n.mean(0)
    s = max(1.35 * arm, 1.3 * float(np.ptp(n, 0).max()) + arm)
    box = [int(v) for v in (max(0, x - s), max(0, y - 1.25 * s), min(w, x + s), min(h, y + 1.35 * s))]
    k, out = TALL / (box[3] - box[1]), []
    at = lambda q: (round((q[0] - box[0]) * k), round((q[1] - box[1]) * k))
    for i, p in enumerate(P):
        c = cv2.resize(p[box[1]:box[3], box[0]:box[2]], (round((box[2] - box[0]) * k), TALL), interpolation=cv2.INTER_AREA)
        a, b = at(n[0])
        for x0, y0, x1, y1 in ((a, 0, a, TALL), (max(0, a - 60), b, a + 60, b)):      # it stays where the base of the neck was in picture 1
            cv2.line(c, (x0, y0), (x1, y1), (255, 255, 255), 3, cv2.LINE_AA)
            cv2.line(c, (x0, y0), (x1, y1), (40, 40, 230), 1, cv2.LINE_AA)
        c = cv2.copyMakeBorder(c, 34, 0, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        d = way[i] - way[i - 1] if i else np.zeros(2)
        if (long := float(np.hypot(*d))) >= GOES:
            u, m = d / long * min(14 + 2.5 * long, 46) / 2, np.array([c.shape[1] / 2, 17])
            u[1] = float(np.clip(u[1], -14, 14))
            cv2.arrowedLine(c, tuple(int(v) for v in m - u), tuple(int(v) for v in m + u), (200, 90, 20), 3, cv2.LINE_AA, tipLength=.45)
        out.append(c)
    return str(Q.card(file, out, across=4, letters=[str(i) for i in range(1, len(out) + 1)]))


def heard(s, a, b):
    """The words of these two seconds."""
    L = [q for q in s["says"] if q["at"] < b and q["at"] + (q["for"] or s["n"]) > a]
    return "; ".join(f"{q['who']}: \"{q['says']}\"" for q in L) or "nobody speaks"


def cards(M, pieces, folder):
    out, by = [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for name, mine in by.items():
        s, R = M.shot(name), living.of_shot(M, name)
        for p in mine:
            who = p.about["who"]
            for a, _ in stretches(R.get(who, ())):
                F = [min(s["n"] - 1, round(a + LONG * i / (MANY - 1))) for i in range(MANY)]
                J = [M.people(name, f).get(who, {}).get("joints", {}).get("neck", {}) for f in F]
                if any(len(q) < 2 for q in J):                 # the camera has left them
                    continue
                P, two = M.pictures([(name, f) for f in F], 1920), [[q["left shoulder"], q["right shoulder"]] for q in J]
                wide = max(float(np.hypot(*np.subtract(*q))) for q in two)
                way = next([(B["ls"][min(f - b, len(B["ls"]) - 1)] + B["rs"][min(f - b, len(B["ls"]) - 1)]) / 2 / arm * 100 for f in F] for b, B, arm in R[who] if b <= a < b + len(B["ls"]))
                key = f"{p.key}-{a:03d}"
                out.append(dict(key=key, piece=p.key, shot=name, seconds=p.seconds, say=f"the words meanwhile: {heard(s, a, a + LONG)}", file=sheet([P[name, f] for f in F], two, 1.55 * wide, Path(folder) / f"whatmoves-{key}.jpg", way)))
    return out


# -------------------------------------------------------------------- the exam
def _plan():
    """{name: (the right answer or nothing, the words meanwhile, who, how the camera sees them, [(picture, pose)])}: people who go to and fro and have a reason for it each time, and people who wobble"""
    import exam_people as X
    own = lambda x, y, z, **k: {"to": ["own", x, y, z], "shape": "relaxed", **k}
    w = {**X.WAITS, "right arm": X.HANGS, "left arm": X.HANGS, "head": {"turn": -8}}
    s = lambda bend=4, lean=0, twist=0, **more: {**w, "spine": {"bend": bend, "lean": lean, "twist": twist}, **more}
    left, right = (lambda z: {"left hand": own(.60, .34, z, shape="point", elbow="out down")}), (lambda z: {"right hand": own(-.60, .34, z, shape="point", elbow="out down")})
    out_ = {"right hand": own(-.42, .30, 1.10, palm="up", elbow="down"), "left hand": own(.42, .30, 1.10, palm="up", elbow="down")}
    up2 = {"right arm": {"front": 20, "out": 150, "bend": 20}, "left arm": {"front": 20, "out": 146, "bend": 26}}
    heart = {"right hand": {"to": "breastbone", "off": [0, .045, 0], "shape": "resting", "palm": "back"}}
    guard = lambda z: {"right hand": own(-.14, .30, z, palm="forward"), "left hand": own(.14, .30, z + .02, palm="forward")}
    hit = lambda up: {"right hand": own(-.24, .10, 1.72, shape="fist", elbow="out down") if up else own(-.16, .48, .98, shape="fist", elbow="down")}
    bare = lambda p: {k: v for k, v in p.items() if not (k.endswith(" arm") and k.replace("arm", "hand") in p)}      # an arm whose hand has a place cannot hang
    to = lambda f: [(t, bare(f(k))) for t, k in ((0, 0), (6, 1), (18, -1), (30, 1), (42, -1))]
    good, bad = {}, {"what": [2]}
    return {
        "this or that": (good, "\"This one, or that one?\"", "man", 5, [(0, s()), (12, s(3, 5, 14, head={"turn": 24}, **left(1.2))), (24, s(3, 5, 14, head={"turn": 24}, **left(1.2))), (36, s(3, -5, -14, head={"turn": -26}, **right(1.2))), (42, s(3, -5, -14, head={"turn": -26}, **right(1.2)))]),
        "looks round": (good, "\"Is anybody there?\"", "woman", 10, [(0, s()), (12, s(4, 3, 28, head={"turn": 50})), (24, s(4, 3, 28, head={"turn": 50})), (36, s(4, -3, -28, head={"turn": -52})), (42, s(4, -3, -28, head={"turn": -52}))]),
        "hammers": (good, "nobody speaks", "man", 35, [(0, s()), (6, s(-4, -3, -8, **hit(1))), (18, s(20, 2, 8, **hit(0))), (30, s(-4, -3, -8, **hit(1))), (42, s(20, 2, 8, **hit(0)))]),
        "laughs": (good, "\"Ha ha ha ha!\"", "man", 20, [(0, s()), (6, s(-9, 0, 0, shrug=9, head={"nod": -14})), (18, s(-2, 0, 0, shrug=1, head={"nod": -6})), (30, s(-9, 0, 0, shrug=9, head={"nod": -14})), (42, s(-2, 0, 0, shrug=1, head={"nod": -6}))]),
        "bows": (good, "\"Good evening, madam.\"", "man", 35, [(0, s()), (18, s(32, 0, 0, head={"nod": 14})), (24, s(32, 0, 0, head={"nod": 14})), (42, s())]),
        "no idea": (good, "\"I don't know!\"", "man", 5, [(0, s()), (12, s(0, 0, 0, shrug=13, **out_)), (30, s(0, 0, 0, shrug=12, **out_)), (42, s(3, 0, 0, shrug=2, **out_))]),
        "fright": (good, "\"Aah!\"", "woman", 20, [(0, s()), (6, s(-12, 0, -6, shrug=10, **guard(1.30))), (42, s(-6, 0, -4, shrug=5, **guard(1.27)))]),
        "gives": (good, "\"Here, take it.\"", "woman", 35, [(0, s()), (12, s(-3, 0, -10, **{"right hand": own(-.24, .16, 1.10, elbow="down back")})), (30, s(20, 0, 8, **{"right hand": own(-.14, .60, 1.12, palm="up", elbow="down")})), (42, s(20, 0, 8, **{"right hand": own(-.14, .60, 1.12, palm="up", elbow="down")}))]),
        "you and you": (good, "\"First you, and then you!\"", "woman", 5, [(0, s()), (12, s(3, -5, -13, head={"turn": -24}, **right(1.35))), (24, s(3, -5, -13, head={"turn": -24}, **right(1.35))), (36, s(3, 5, 14, head={"turn": 24}, **left(1.35))), (42, s(3, 5, 14, head={"turn": 24}, **left(1.35)))]),
        "heart": (good, "\"I swear it!\"", "woman", 15, [(0, s()), (18, s(-1, 3, 5, **heart)), (30, s(-4, 7, 8, **heart)), (42, s(-3, 5, 7, **heart))]),
        "away": (good, "\"Go away!\"", "man", 10, [(0, s()), (12, s(8, -4, 14, **{"right hand": own(.14, .34, 1.24, elbow="out")})), (24, s(0, 5, -16, **{"right hand": own(-.62, .24, 1.30, elbow="out down")})), (42, s(1, 4, -14, **{"right hand": own(-.60, .24, 1.26, elbow="out down")}))]),
        "hooray": (good, "\"Hooray! Hooray!\"", "woman", 10, [(0, s()), (6, s(-9, 0, 0, head={"nod": -10}, **up2)), (18, s(10)), (30, s(-9, 0, 0, head={"nod": -10}, **up2)), (42, s(-8, 0, 0, head={"nod": -9}, **up2))]),
        "sways": (bad, "\"The train leaves at nine.\"", "man", 10, to(lambda k: s(4, 8 * k))),
        "shoulders": (bad, "\"It is in the drawer.\"", "woman", 5, to(lambda k: s(4, 0, 0, shrug=8 + 8 * k))),
        "swivels": (bad, "\"We had soup yesterday.\"", "man", 15, to(lambda k: s(4, 4 * k, 14 * k))),
        "rocks": (bad, "\"My name is Miller.\"", "woman", 40, to(lambda k: s(8 + 9 * k))),
        "hand is up": (bad, "\"I think it was a Tuesday.\"", "man", 15, to(lambda k: s(4, 7 * k, 6 * k, **{"right hand": own(-.34, .22, 1.24, elbow="down")}))),
        "hip": (bad, "\"Yes, please.\"", "woman", 10, to(lambda k: {"pose": "stands, one hand on the hip", "spine": {"bend": 4, "lean": 8 * k}})),
        "waits": (bad, "nobody speaks", "man", 0, to(lambda k: s(4, 6 * k, 0, shrug={"left": 6 + 6 * k, "right": 6 - 6 * k}))),
        "sits": (bad, "\"Two coffees, please.\"", "woman", 25, to(lambda k: {"pose": "sits, hands on the thighs", "spine": {"bend": 6, "lean": 8 * k}})),
        "once and then": (bad, "\"The second street on the left.\"", "woman", 10, [(0, s()), *((t, s(4, 7 * k, 5 * k, **{"right hand": own(-.30, .30, 1.20, elbow="down")})) for t, k in ((6, 1), (18, -1), (30, 1), (42, -1)))]),
        "heart and then": (bad, "\"I have paid already.\"", "man", 10, [(0, s()), (12, s(0, 6, 6, **heart)), (24, s(6, -5, -5, **heart)), (36, s(0, 6, 6, **heart)), (42, s(4, -1, -1, **heart))]),
        "belly": (bad, "nobody speaks", "man", 10, to(lambda k: s(4, 7 * k, 0, **{"right hand": {"to": "belly", "shape": "relaxed"}, "left hand": {"to": "belly", "off": [.04, .03, -.04], "shape": "relaxed"}}))),
    }


def planted(folder):
    """Grey people of the stage, eight drawings each. What was drawn once is kept in the folder for temporary files."""
    import contextlib
    import gzip
    import io
    import json
    import tempfile
    import chart
    import exam_people as X
    import moving
    from material import sha
    home, out = Path(tempfile.gettempdir()) / "cel-exam-moves", []
    for i, (name, (truth, words, who, looks, keys)) in enumerate(_plan().items()):
        at, rows = {t: p for t, p in keys}, []
        for t in range(0, LONG + 1, 6):
            a, b = max(q for q in at if q <= t), min(q for q in at if q >= t)
            rows.append({"at": t, "is": "start" if not t else "rest" if t == LONG else "key", "name": name, "pose": at[t]} if t in at else {"at": t, "is": "breakdown" if t == a + 6 else "between", "name": name, "share": round(.5 - .5 * float(np.cos(np.pi * (t - a) / (b - a))), 2)})
        c = {"who": who, "kind": "hug", "because": "an exam", "leaves": "nothing", "leads": "chest", "follows": {"hips": 1, "arm": 2, "hand": 3}, "seen": {"looks": looks, "high": 1.35},      # a kind of which chart.py does not calm the chest
             "without": {k: "these are drawings for an exam" for k in ("windup", "tail", "length", "neighbours", "drawings", "holds", "trunk", "card", "short", "scoop", "sunk", "joints", "rest", "hang")}, "drawings": [*rows[:-1], {**rows[-1], "hold": 24}]}
        k, said = sha(c, X.CAST[who])[:10], io.StringIO()
        t = home / "takes" / f"{k}.json.gz"
        if not t.exists():
            for d, what, n in ("cast", X.CAST[who], who), ("charts", c, k):
                f = home / d / f"{n}.json"
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(json.dumps(what))
            try:
                with contextlib.redirect_stdout(said):
                    chart.make(home / "charts" / f"{k}.json", quick=True)
            except chart.Wrong as e:
                said.write(str(e))
        if not t.exists():
            print(f"  left out, the stage refuses it: {name}: {said.getvalue().strip()[:300]}")
            continue
        take = json.loads(gzip.open(t).read())
        D, box = take["people"][who]["drawings"][:MANY], chart._box(take)
        z = 900 / (box[3] - box[1])
        P, two = [moving.picture(chart._paint(take, z, box, j)) for j in range(MANY)], [[(np.array(d["joints"][f"{x} shoulder"], float) - box[:2]) * z for x in ("left", "right")] for d in D]
        out.append((dict(key=name, shot="exam", seconds=2, say=f"the words meanwhile: {words}", file=sheet(P, two, living.of_take(take, who)[1] * z, Path(folder) / f"whatmoves-{i}.jpg")), truth))
    return out
