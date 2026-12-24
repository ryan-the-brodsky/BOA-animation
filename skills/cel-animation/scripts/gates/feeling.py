"""What does this person feel, and what is in the open mouth? One face, large, at the moment at which its mouth is widest open. Six feelings to choose from: one is what the storyboard says, the others lie far away from it."""
import json
import random
import re
import shutil
import tempfile
from pathlib import Path

import cv2
import numpy as np

from material import Material, sha

LEAST = 150                                                     # pixels from hair to chin in a picture 1920 wide: a head as high as a seventh of the picture. In a smaller one nobody sees teeth
OPENS = .02                                                     # so much more dark round the mouth at one moment than at another: it opens
LOOKS = 9                                                       # moments of a shot at which the mouth is measured
FEELS = [("afraid", "afraid", r"\bafraid|\bfear|\bscared|terrif|\bpanic|\bflee"), ("hurt", "in pain", r"\bpain|\bhurts?\b|agony|electr(ic|o)|\bshocked by|\bis hit\b"),
         ("surprised", "surprised", r"surpris|startl|astonish|disbelie|cannot believe|\bwhat\?!|\bunderstands? (at last|suddenly)"), ("worried", "worried", r"worr|anxious|nervous|\bdoubts?\b|hesitat|uneasy"),
         ("sad", "sad", r"\bsad|\bcries\b|\bcrying|\bweep|\btears?\b|\bgrief|disappoint|remorse|mourn|lonely|despair|head sinks"), ("angry", "angry", r"\bangry|\banger|\bglare|\bfurious|\brage|\bshouts? at|threat|accus"),
         ("disgusted", "disgusted", r"disgust|\bugh\b|\beww"), ("mocking", "mocking, looking down on somebody", r"mock|smirk|sneer|taunt|contempt|teas(es|ing)|jeer"), ("happy", "happy, friendly", r"\bsmil|\bgrin|\blaugh|\bhappy|\bcheers?\b|\bjoy|pleased|friendly|proud"),
         ("tired", "tired, nearly asleep", r"\btired|exhaust|sleep|\byawn"), ("determined", "determined", r"determin|decides|resol(ve|ute)|\bfirm|an order|\borders\b"), ("calm", "calm, nothing special", r"\bcalm|\bquiet|\bwaits?\b|\blistens?\b|at rest")]
NEAR = [{"afraid", "surprised", "worried", "hurt"}, {"worried", "sad", "tired", "hurt"}, {"angry", "determined", "disgusted", "mocking"}, {"mocking", "happy"}, {"calm", "tired", "determined"}, {"hurt", "angry", "disgusted"}, {"worried", "calm"}, {"happy", "calm"}]


def feeling(words):
    return next((n for n, _, w in FEELS if re.search(w, words.lower())), None)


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


def opening(im, h):
    """How much dark lies where the mouth is: only to find the picture at which it is widest open."""
    x, a, b, _ = h
    t, k = b - a, im.shape[1] / 1920
    c = im[max(0, int((a + .62 * t) * k)):int((b - .04 * t) * k), max(0, int((x - .42 * t) * k)):int((x + .42 * t) * k)]
    return float((c.max(2) < 70).mean()) if c.size else 0.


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
            O = {f: opening(P[shot, f], H[f]) for f in H}
            name = told(M, s, who, max(O, key=O.get))
            speaks = any(q["who"] == who for q in s["says"]) if M.made else max(O.values()) - min(O.values()) > OPENS
            if not speaks and name is None:                    # nobody said what is felt, and the mouth stays shut
                continue
            f = max(H, key=lambda f: (round(O[f], 3), -abs(f - n // 2)))
            im = face(M.pictures([(shot, f)], 1920)[shot, f], H[f])
            if min(im.shape[:2]) < 60:
                continue
            out.append({**make(f"{p.key}-{f:03d}", shot, folder / f"feeling-{p.key}-{f:03d}.jpg", im, name, p.seconds), "piece": p.key})
    return out


def make(key, shot, file, im, name, seconds):
    C, right = six(name, key)
    k = 520 / max(im.shape[:2])
    cv2.imwrite(str(file), cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC), [cv2.IMWRITE_JPEG_QUALITY, 92])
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
            c = make(f"{i:02d} {feels}, {mouth}, words {words}{', dark' if dark else ''}", "exam", Path(folder) / f"{sha('feels', i)}.jpg", face(im, head_of(q)), words, 1)
            out.append((c, {**({"feels": [1]} if words != feels else {}), **({"mouth": [3]} if dark else {})}))
    finally:
        for k, v in N.MOUTHS.items():
            v.update(full[k])
    return out
