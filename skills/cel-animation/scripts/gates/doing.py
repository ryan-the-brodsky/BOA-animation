"""What is this person doing? One drawing, six short descriptions: one comes from the storyboard or the chart, the others lie far away from it. Whoever looks does not know which one is meant.
If the body was measured and does something else than the words say, what it really does stands among the six: a wrong pose is then read as what it is."""
import json
import re
from pathlib import Path

import cv2
import numpy as np

import onedrawing as D
from material import read, sha

MOST = 3                                                        # drawings of one person in one shot
MANY = 6


# -------------------------------------------------------------------- where the hands are
def zones(P, tall):
    """({stands, sits, low, lies}, [where the left hand is, where the right hand is]) out of the places chart.py writes down: metres from the hips, to the side, forward (minus) and up."""
    k = 1.75 / max(.8, tall)
    p = {n: np.array(v) * k for n, v in P.items()}
    feet, head = min(p["left foot"][2], p["right foot"][2]), p["head"]
    body = "lies" if head[2] < .38 else "stands" if feet < -.72 else "low" if feet > -.42 else "sits"
    out = []
    for w in ("left hand", "right hand"):
        h = p[w]
        d = h - head
        if h[2] > head[2] + .10:
            z = "up"
        elif np.linalg.norm(d) < .33 and h[2] > .4:
            z = "ear" if abs(d[0]) > .13 and h[1] > head[1] - .1 else "face"
        elif np.hypot(h[0], h[1]) > .52 and h[2] > .2:
            z = "out"
        elif h[2] < .02 or h[2] < .2 and body != "stands":
            z = "down"
        elif abs(h[0]) < .15 and h[2] < .32:
            z = "belly"
        elif h[2] < .26 and abs(h[0]) < .32 and h[1] > -.16:
            z = "hip"
        else:
            z = "air"
        out.append(z)
    return body, out


# (name, what one reads, words that mean it, what the body must be: positions, and where the hands are; None: cannot be said from the joints)
HANDS = lambda *want: lambda Z: all(sum(z in w for z in Z) >= n for n, w in want)
SHELF = [
    ("telephone", "talks on a telephone at the ear", r"telephones|on the (tele)?phone|(phone|receiver|handset)\b.{0,24}\bear\b", None, HANDS((1, ("ear",)))),
    ("points", "points at somebody or at something", r"\bpoint", None, HANDS((1, ("out", "air", "up")))),
    ("drinks", "drinks out of a glass or a cup", r"\bdrink|\bsips?\b", None, HANDS((1, ("face", "ear")))),
    ("hip", "stands with a hand on the hip and waits", r"on (the|his|her) hip|akimbo", ("stands",), HANDS((1, ("hip",)))),
    ("leans", "leans on a table with the hands", r"leans? on|both hands on the (table|counter|desk)", ("stands",), None),
    ("cheers", "throws the arms up and cheers", r"cheer|arms up|hooray|triumph", None, HANDS((2, ("up",)))),
    ("hides", "hides the face in the hands", r"(hides|covers|buries).*(face|eyes)|\bweeps|\bcries\b|\bsobs", None, HANDS((1, ("face", "ear")))),
    ("belly", "holds the belly in pain", r"belly|stomach|\bpain", None, HANDS((1, ("belly",)))),
    ("lies", "lies on the ground or on a bed", r"\blies (on|there|in)|\blying|asleep|sleeps", ("lies",), None),
    ("low", "crouches or kneels close to the ground", r"crouch|kneel|squat|on (his|her|one) knees?", ("low", "sits"), None),
    ("walks", "walks", r"\bwalk(s|ing)?\b|\bstrides|\bpaces\b|comes in|goes (away|(out|off) (of|to|into|through|the door))", ("stands",), None),
    ("thinks", "thinks, a hand at the chin", r"\bthink|chin (in|on)|hand (at|to|on) (the|his|her) chin|\bponder", None, HANDS((1, ("face",)))),
    ("head", "scratches the head or holds it", r"scratch|holds (his|her|the) head", None, HANDS((1, ("up", "ear", "face")))),
    ("watch", "looks at a watch on the wrist", r"\bwatch\b(?! (him|her|them|the|how))|what time", None, HANDS((1, ("air", "belly", "face", "hip")))),
    ("eats", "eats with a fork or a spoon", r"\beats?\b|\bchew|\bfork|\bspoon", None, HANDS((1, ("face", "air")))),
    ("carries", "carries something heavy in both arms", r"\bcarr(y|ies)|\bheavy|\blifts?\b.*(box|crate|bag|case)", None, HANDS((2, ("air", "belly", "out")))),
    ("runs", "runs as fast as possible", r"\bruns?\b|\brush|\bflees|\bsprint", ("stands",), None),
    ("waves", "waves to somebody with a raised hand", r"\bwaves?\b|greets", None, HANDS((1, ("up", "out", "ear", "air")))),
    ("sits", "sits and rests, the hands low", r"\bsits?\b|\bseated", ("sits",), HANDS((2, ("down", "belly", "hip")))),
    ("waits", "stands quietly, both arms hanging", r"\bwaits?\b|\bstands?\b|\blistens?\b", ("stands",), HANDS((2, ("down",)))),
    ("offers", "holds out a flat hand, as if something lay on it", r"offers?|holds? out|explains", None, HANDS((1, ("air", "belly", "out")))),
    ("pushes", "pushes something away with both hands", r"\bpush|\bshoves?", None, HANDS((2, ("air", "out")))),
]
BY = {q[0]: q for q in SHELF}
SAME = [{"waits", "hip"}, {"sits", "low"}, {"thinks", "head", "hides", "drinks", "eats", "telephone"}, {"offers", "points", "carries", "pushes", "waves"}, {"walks", "runs", "waits"}, {"sits", "waits"},
        {"leans", "waits"}, {"leans", "low"}, {"watch", "offers", "belly", "eats"}, {"cheers", "waves"}]      # too near to each other: never both on one card, unless the body itself was measured to do the other one


def shelf(words):
    """The entry of the shelf that these words mean, or None. What comes first in the list is the more special one."""
    t = words.lower()
    return next((n for n, _, w, *_ in SHELF if re.search(w, t)), None)


def fits(n, Z):
    _, _, _, body, hands = BY[n]
    return Z is None or (not body or Z[0] in body) and (not hands or hands(Z[1]))


def six(text, name, Z, seed):
    """(answers, number of the right one). text: what is meant. name: its place on the shelf, or None. Z: what the body does, or None if nobody measured it."""
    import random
    r = random.Random(sha(seed))
    near = {n for s in SAME if name in s for n in s} | {name}
    real = []
    if Z and name and not fits(name, Z):                       # the drawing is not what the words say: what it is comes on the card
        real = [n for n in BY if n != name and BY[n][4] and fits(n, Z)][:3]
    far = [n for n in BY if n not in near and n not in real and not (Z and fits(n, Z) and (BY[n][3] or BY[n][4]))]
    r.shuffle(far)
    out = []
    for n in real + far:
        if len(out) < MANY - 1 and (n in real or not any({n, o} <= s for s in SAME[:2] for o in out)):
            out.append(n)
    if not text:                                               # nobody wrote down what is meant: what is read is only kept, not judged
        return [BY[n][1] for n in out], None
    return [text] + [BY[n][1] for n in out], 0


def plain(text, people):
    """Somebody who reads it knows no names."""
    for w in sorted(people, key=len, reverse=True):
        text = re.sub(rf"\b{re.escape(w)}\b('s)?", lambda m: "somebody's" if m[1] else "somebody", text, flags=re.I)
    text = re.sub(r"^(he|she|they|somebody)\s+", "", text.strip().rstrip("."), flags=re.I)
    return text[:90]


def meant(M, q, Z=None):
    """What this drawing should show: (text for the card, name on the shelf or None, the words themselves). The storyboard first, if it speaks of this person at this moment; then the chart; then the posture of the storyboard."""
    s, who = M.shot(q["shot"]), q["who"]
    c = read(M.home / "charts" / f"{q['name']}.json", {}) or {}
    c = next((x for x in [c, *c.get("and", ())] if x.get("who") == who), c)
    rows = [r for r in c.get("drawings", ()) if r["at"] <= q["at"]]
    label = next((r["name"] for r in reversed(rows) if r.get("name")), "")
    others = [w for w in s["people"] if w != who]
    told = [a for a in s["alive"] if isinstance(a, (list, tuple)) and len(a) > 1 and a[0] <= q["f"]]
    alive = told[-1][1] if told and (re.search(rf"\b{re.escape(who)}\b", told[-1][1], re.I) or not others) and not any(re.search(rf"^{re.escape(o)}\b", told[-1][1], re.I) for o in others) else ""
    state = (s["ends"] if q["f"] > s["n"] / 2 else s["begins"]).get(who) or ""
    last = c.get("leaves", "") if rows and rows[-1] is c["drawings"][-1] else ""
    order = [q[0] for q in SHELF]
    found = [(order.index(n), n, t) for t in (alive, label) if t and (n := shelf(t))]
    found = [min(found)] if found else [(0, n, t) for t in (last, state) if t and (n := shelf(t))]      # the more special of the two; the posture only if nobody says more
    for _, n, t in found:
        if not (n == "waits" and "sit" in state or n == "sits" and "stand" in state):
            if n not in ("waits", "sits") or Z is None or fits(n, Z):      # who waits may do so with a hand on the hip: then the words say nothing about the arms
                return BY[n][1], n, t
    t = label or alive
    return (plain(t, names(M)), None, t) if len(t.split()) > 2 else ("", None, t)


def names(M):
    return {w for s in M.shots() for w in s["people"]}


def make(key, shot, file, im, say, text, name, Z, seconds):
    C, right = six(text, name, Z, key)
    file.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(file), D.fit(im, 900), [cv2.IMWRITE_JPEG_QUALITY, 90])
    return dict(key=key, shot=shot, file=str(file), say=say, seconds=seconds, choices={"doing": C}, right={} if right is None else {"doing": right})


def measured(q):
    P = (q["take"].get("posture") or {}).get(q["who"], {}).get(str(q["at"]))
    return zones(P, q["take"]["people"][q["who"]]["tall"]) if P else None


def cards(M, pieces, folder):
    if not M.made:
        return foreign(M, pieces, folder)
    import swarm
    out = []
    for p in pieces:
        Q = D.in_shot(M, p, MOST)
        P = M.pictures([(q["shot"], q["f"]) for q in Q], 1920) if Q else {}
        for q in Q:
            Z = measured(q)
            text, name, _ = meant(M, q, Z)
            im = D.around(q, P[q["shot"], q["f"]])
            if min(im.shape[:2]) > 60:
                wears = swarm._wears(M.home, q["who"])
                out.append({**make(f"{p.key}-{q['f']:03d}", q["shot"], folder / f"doing-{p.key}-{q['f']:03d}.jpg", im, f"the {wears}" if wears else "", text, name, Z, p.seconds), "piece": p.key})
    return out


def alone(M, shot, f, here):
    """The picture of a foreign film, cut round the only person in it, if somebody has read where that person is."""
    im = M.pictures([(shot, f)], 1920 if here else 960)[shot, f]
    for q in here.values():
        (x0, y0, x1, y1), e = q["box"], .15 * (q["box"][3] - q["box"][1])
        im = im[int(max(0, y0 - e)):int(min(im.shape[0], y1 + e)), int(max(0, x0 - 2 * e)):int(min(im.shape[1], x1 + 2 * e))]
        im = D.fit(im, min(960, max(im.shape[:2])))
    return im


def foreign(M, pieces, folder):
    """Any film: its shots.csv says in the column "what" what is seen, and joints.json where the people are. Without the words there is nothing to choose from."""
    out = []
    for p in pieces:
        s = M.shot(p.shots[0])
        f = s["n"] // 2
        here = {w: q for w, q in M.people(s["shot"], f).items() if q.get("box")}      # who.py has read it: then this one person is cut out
        if not s["what"] or len(here or s["people"]) != 1:
            continue
        name = shelf(s["what"])
        out.append({**make(p.key, s["shot"], folder / f"doing-{p.key}.jpg", alone(M, s["shot"], f, here), next((f"the {q['wears']}" for q in here.values()), "the main person"), BY[name][1] if name else plain(s["what"], names(M)), name, None, p.seconds), "piece": p.key})
    return out


# -------------------------------------------------------------------- the exam
def planted(folder, grey=False):
    """People drawn anew. Healthy: words and body agree, and nobody holds a hand into the air for nothing. Faults: the words of another pose (gross), a body that nearly does it (small), an arm without any reason."""
    import exam_people as X
    M, N, who = X.meaning(), X.nothing(), ("man", "woman")
    jobs = {n: (q[1], q[2], who[i % 2]) for i, (n, q) in enumerate(M.items())} | {n: (q[0], q[1], who[i % 2]) for i, (n, q) in enumerate(N.items())}
    T = X.draw(jobs, grey)
    out = []

    def one(key, pose, name, truth):
        t = T.get(pose)
        if t is None:
            return
        w = jobs[pose][2]
        Z = zones(t["posture"][w]["0"], t["people"][w]["tall"])
        c = make(key, "exam", Path(folder) / f"{sha(key)}.jpg", D.whole(t, w, 0), f"the {w}", BY[name][1], name, Z, 1)
        n = len(c["choices"]["doing"])
        out.append((c, {q: ([i for i in range(n) if i] if q == "doing" else [1]) for q in truth}))
    healthy = {"telephone": "telephone", "points": "points", "hip": "hip", "leans": "leans", "head low": "sits", "cheers": "cheers", "belly": "belly", "lies": "lies", "crouches": "low",
               "walks": "walks", "sits": "sits", "waits": "waits", "scratches": "head"}
    for pose, name in healthy.items():
        one(f"ok {pose}", pose, name, ())
    for pose, name in (("waits", "telephone"), ("sits", "walks"), ("hip", "cheers"), ("scratches", "watch"), ("belly", "waves"), ("walks", "leans")):
        one(f"wrong {pose}", pose, name, ("doing",))
    for pose, name in {"scoop": "waits", "limp hand": "telephone", "side arm": "waits", "two paws": "waits", "across": "waits", "wing": "points", "sits and scoops": "sits", "small lift": "waits"}.items():
        one(f"nothing {pose}", pose, name, ("doing", "hand"))
    return out
