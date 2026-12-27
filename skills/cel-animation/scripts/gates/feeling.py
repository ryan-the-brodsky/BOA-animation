"""What does this person feel, and what is in the open mouth? One face, large, at the moment at which its mouth is widest open. Six feelings to choose from: one is what the storyboard says, the others lie far away from it."""
import json
import random
import re
import shutil
import tempfile
from pathlib import Path

import cv2
import numpy as np

from material import Material, card, sha

LEAST = 150                                                     # pixels from hair to chin in a picture 1920 wide: a head as high as a seventh of the picture. In a smaller one nobody sees teeth
OPENS = .006                                                    # so much of the lower face is dark at one moment only: the mouth opens
EVEN = 34                                                       # grey levels: so even is skin round a mouth, the line of a lip included
LOOKS = 15                                                      # moments of a shot at which the mouth is measured
FEELS = [("afraid", "afraid", r"\bafraid|\bfear|\bscared|terrif|\bpanic|\bflee"), ("hurt", "in pain", r"\bpain|\bhurts?\b|agony|electr(ic|o)|\bshocked by|\bis hit\b"),
         ("surprised", "surprised", r"surpris|startl|astonish|disbelie|cannot believe|\bwhat\?!|\bunderstands? (at last|suddenly)"), ("worried", "worried", r"worr|anxious|nervous|\bdoubts?\b|hesitat|uneasy"),
         ("sad", "sad", r"\bsad|\bcries\b|\bcrying|\bweep|\btears?\b|\bgrief|disappoint|remorse|mourn|lonely|despair|head sinks"), ("angry", "angry", r"\bangry|\banger|\bglare|\bfurious|\brage|\bshouts? at|threat|accus"),
         ("disgusted", "disgusted", r"disgust|\bugh\b|\beww"), ("mocking", "mocking, looking down on somebody", r"mock|smirk|sneer|taunt|contempt|teas(es|ing)|jeer"), ("happy", "happy, friendly", r"\bsmil|\bgrin|\blaugh|\bhappy|\bcheers\b|\bcheering|\bjoy|pleased|friendly|proud"),
         ("tired", "tired, nearly asleep", r"\btired|exhaust|sleep|\byawn"), ("determined", "determined", r"determin|decides|resol(ve|ute)|\bfirm|an order|\borders\b"), ("calm", "calm, nothing special", r"\bcalm|\bquiet|\bwaits?\b|\blistens?\b|at rest")]
NEAR = [{"afraid", "surprised", "worried", "hurt"}, {"worried", "sad", "tired", "hurt"}, {"angry", "determined", "disgusted", "mocking"}, {"mocking", "happy"}, {"calm", "tired", "determined"}, {"hurt", "angry", "disgusted"}, {"worried", "calm"}, {"happy", "calm"}]


def feeling(words):
    """What these words say that somebody feels. Two different things in one sentence: nobody can tell which of them is meant."""
    N = [n for n, _, w in FEELS if re.search(w, words.lower())]
    return N[0] if len(N) == 1 else None


def six(name, seed):
    r, text = random.Random(sha(seed)), {n: t for n, t, _ in FEELS}
    far = [n for n in text if n != name and not any({n, name} <= s for s in NEAR)]
    r.shuffle(far)
    near = [n for n in text if n != name and n not in far]
    if name is None:
        return [text[n] for n in far[:6]], None
    r.shuffle(near)
    return [text[name], *(text[n] for n in (far + near)[:5])], 0


def head_of(q):
    """(x, top, chin) of the head of one person of Material.people, or None"""
    j = q["joints"]
    a, b = j.get("hair_top"), j.get("chin")
    if not a or not b or q["joints"].get("seen") == "back" or b[1] - a[1] < LEAST:
        return None
    return (a[0] + b[0]) / 2, a[1], b[1], q.get("box")


def face(im, h):
    """The head cut out, with a quarter of room. In a foreign film only the box of the whole person is known: then the cut-out is as wide as the person, up to twice the head."""
    x, a, b, _ = h
    t, k = b - a, im.shape[1] / 1920
    w = .8 * t
    c = im[max(0, int((a - .15 * t) * k)):int((b + .22 * t) * k), max(0, int((x - w) * k)):int((x + w) * k)]
    return c


def openings(P, H):
    """Where a mouth opens, and how far: {f: (part of the lower face, x, y of its middle in parts of that cut-out)}. A mouth is a compact dark spot that is not there on most of the other pictures. Flames, shade and dark skin
    are the same on all of them, and what the edge of a moving head leaves behind is long and thin."""
    C, W, T = {}, 90, 54
    for f, h in H.items():
        c, _ = lower(P[f], h)
        if min(c.shape[:2]) > 5:
            C[f] = cv2.resize(cv2.GaussianBlur(c, (3, 3), 0).max(2), (W, T), interpolation=cv2.INTER_AREA).astype(np.int16)
    out = {f: (0., .5, .5) for f in H}
    if len(C) < 3:
        return out
    usual = np.percentile(np.stack(list(C.values())), 60, axis=0)
    for f, c in C.items():
        n, L, S, m = cv2.connectedComponentsWithStats(((usual - c > 28) & (c < 110)).astype(np.uint8), connectivity=4)
        for i in range(1, n):
            x, y, w, h, a = S[i]
            if x > 3 and y > 3 and x + w < W - 3 and y + h < T - 3 and h > 2 and .5 < w / h < 4.5 and a > .45 * w * h and a / (W * T) < .09:
                spot = (L[y - 4:y + h + 4, x - 4:x + w + 4] == i).astype(np.uint8)
                ring = c[y - 4:y + h + 4, x - 4:x + w + 4][(cv2.dilate(spot, np.ones((7, 7), np.uint8)) > cv2.dilate(spot, np.ones((3, 3), np.uint8)))]
                if ring.size < 8 or np.percentile(ring, 12) < np.median(ring) - EVEN:      # round a mouth lies skin, light and even
                    continue
                out[f] = max(out[f], (float(a / (W * T)), float(m[i][0] / W), float(m[i][1] / T)))
    return out


def lower(im, h):
    """The lower face, and where it lies in the picture (x, y, width, height in pixels)."""
    x, a, b, _ = h
    t, k = b - a, im.shape[1] / 1920
    x0, y0, x1, y1 = max(0, int((x - .5 * t) * k)), max(0, int((a + .5 * t) * k)), int((x + .5 * t) * k), int((b + .06 * t) * k)
    c = im[y0:y1, x0:x1]
    return c, (x0, y0, c.shape[1], c.shape[0])


def told(M, s, who, f):
    """What this person should feel at this moment: the words of the storyboard, then the face that it asks for."""
    alone = len(s["people"]) <= 1
    A = [a for a in s["alive"] if isinstance(a, (list, tuple)) and len(a) > 1 and a[0] <= f]
    for t in [a[1] for a in reversed(A)][:1] + ([s["what"]] if not M.made else [s["because"]]):
        if t and (alone or re.search(rf"\b{re.escape(who)}\b", t, re.I)) and (n := feeling(t)):
            return n
    now = {}
    for p in s["row"].get("people", ()):
        if p.get("who") == who and p.get("enters", 0) <= f < p.get("leaves", 10 ** 9):
            now = dict(p.get("face") or {})
            for at, q in p.get("changes") or ():
                now.update(q if at <= f else {})
    b = now.get("brow", "rest")
    b, much = (b[0], b[1]) if isinstance(b, (list, tuple)) else (b, 1.)
    if now.get("smile", 0) >= .4:
        return "happy"
    return {"angry": "angry", "worried": "worried", "surprised": "surprised"}.get(b) if much >= .5 else None


def cards(M, pieces, folder):
    out, by = [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for shot, mine in by.items():
        s = M.shot(shot)
        if M.made and any(not M.take_file(t).exists() for t in s["takes"].values()):
            continue
        n = s["n"]
        F = sorted({min(n - 1, round((n - 1) * (k + .5) / LOOKS)) for k in range(LOOKS)} | {n // 2})
        if s["says"] and s["says"][0].get("for"):
            F = sorted(set(F) | {min(n - 1, q["at"] + round(q["for"] * k)) for q in s["says"] for k in (.15, .35, .55, .75)})
        if not any(head_of(q) for q in M.people(shot, n // 2).values()) and not M.made:
            continue
        P = M.pictures([(shot, f) for f in F], 960)
        W = {f: M.people(shot, f) for f in F}
        for p in mine:
            who = p.about["who"]
            H = {f: h for f in F if who in W[f] and (h := head_of(W[f][who]))}
            if not H:
                continue
            O = openings({f: P[shot, f] for f in H}, H)
            name = told(M, s, who, max(O, key=O.get))
            speaks = any(q["who"] == who for q in s["says"]) if M.made else max(o[0] for o in O.values()) > OPENS
            if not speaks and name is None:                    # nobody said what is felt, and the mouth stays shut
                continue
            f = max(H, key=lambda f: (round(O[f][0], 3), -abs(f - n // 2)))
            big = M.pictures([(shot, f)], 1920)[shot, f]
            im = face(big, H[f])
            if min(im.shape[:2]) < 60:
                continue
            out.append({**make(f"{p.key}-{f:03d}", shot, folder / f"feeling-{p.key}-{f:03d}.jpg", im, mouth(big, H[f], O[f] if O[f][0] > OPENS else None), name, p.seconds), "piece": p.key})
    return out


def mouth(im, h, at):
    """The mouth once more, larger; without a measured place the whole lower face."""
    c, (x0, y0, w, t) = lower(im, h)
    if at is None or not c.size:
        return c
    x, y, r = x0 + at[1] * w, y0 + at[2] * t, .24 * (h[2] - h[1]) * im.shape[1] / 1920
    return im[max(0, int(y - .75 * r)):int(y + .75 * r), max(0, int(x - r)):int(x + r)]


def make(key, shot, file, im, low, name, seconds):
    C, right = six(name, key)
    P = [cv2.resize(p, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC) for p, k in ((im, 420 / im.shape[0]), (low, 420 / low.shape[1]))]
    card(file, P, letters=[])
    return dict(key=key, shot=shot, file=str(file), say="", seconds=seconds, choices={"feels": C}, right={} if right is None else {"feels": right})


# -------------------------------------------------------------------- the exam
FACES = {"angry": dict(brow="angry", squint=.4), "worried": dict(brow="worried"), "surprised": dict(brow="surprised"), "happy": dict(smile=1., squint=.2), "tired": dict(lids=.7), "sad": dict(brow="worried", smile=-.7, lids=.35)}


def planted(folder):
    """Two people of the other exams with faces of the film machine. Wrong feeling: the words of another one. Wrong mouth: teeth and tongue taken out of it."""
    import exam_people as X
    from night import face as N
    home = Path(tempfile.mkdtemp(prefix="faces-")) / "film"
    shutil.copytree(Path(__file__).resolve().parents[2] / "assets" / "example-film", home)
    M, poses = X.meaning(), {}
    for who, pose in (("man", "hip"), ("woman", "waits"), ("man", "waits"), ("woman", "hip")):
        t = X.draw({pose: (M[pose][1], M[pose][2], who)}).get(pose)
        if t:
            import gzip
            name = f"{who}-{pose}"
            with gzip.open(home / "takes" / f"{name}.json.gz", "wb") as h:
                h.write(json.dumps(t).encode())
            (home / "cast" / f"{who}.json").write_text(json.dumps(X.CAST[who]))
            poses.setdefault(who, []).append(name)
    plan = [("angry", "yell", "angry", 0), ("angry", "rest", "angry", 0), ("happy", "wide", "happy", 0), ("happy", "rest", "happy", 0), ("surprised", "shout", "surprised", 0), ("worried", "rest", "worried", 0), ("worried", "open", "worried", 0),
            ("sad", "rest", "sad", 0), ("tired", "rest", "tired", 0), ("angry", "small", "angry", 0),
            ("happy", "rest", "angry", 0), ("angry", "rest", "sad", 0), ("sad", "open", "happy", 0), ("surprised", "rest", "tired", 0), ("angry", "yell", "happy", 0), ("happy", "wide", "worried", 0),
            ("angry", "yell", "angry", 1), ("surprised", "shout", "surprised", 1), ("happy", "wide", "happy", 1), ("worried", "wide", "worried", 1), ("sad", "shout", "sad", 1), ("worried", "open", "worried", 1), ("surprised", "yell", "surprised", 1), ("angry", "wide", "angry", 1)]
    rows = []
    for i, (feels, mouth, _, _) in enumerate(plan):
        who = ("man", "woman")[i % 2]
        rows.append({"shot": f"{i + 1:03d}", "place": "stop_ben", "frames": 12, "camera": [1790, 818, 2900], "people": [{"who": who, "take": poses[who][i // 2 % len(poses[who])], "stands": [2425, 3802], "face": {**FACES[feels], "mouth": mouth}}]})
    old = json.loads((home / "film.json").read_text())
    (home / "film.json").write_text(json.dumps({**old, "shots": rows}))
    for f in (home / "boards").glob("*.json"):
        f.unlink()
    full, out, m = {k: dict(v) for k, v in N.MOUTHS.items()}, [], Material(home)
    try:
        for i, (feels, mouth, words, dark) in enumerate(plan):
            for k, v in N.MOUTHS.items():
                v.update(full[k], **(dict(teeth=0., tongue=0., below=0.) if dark else {}))
            s = rows[i]["shot"]
            im, q = m.pictures([(s, 5)], 1920)[s, 5], next(iter(m.people(s, 5).values()))
            c = make(f"{i:02d} {feels}, {mouth}, words {words}{', dark' if dark else ''}", "exam", Path(folder) / f"{sha('feels', i)}.jpg", face(im, head_of(q)), lower(im, head_of(q))[0], words, 1)
            out.append((c, {**({"feels": [1]} if words != feels else {}), **({"mouth": [2], "feels": "either"} if dark else {})}))
    finally:
        for k, v in N.MOUTHS.items():
            v.update(full[k])
    return out
