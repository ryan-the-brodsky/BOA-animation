#!/usr/bin/env python3
"""blind.py: strangers who do not know what is yours. Your drawings lie among real frames of the style, in random order, and a model that has never seen them ranks, compares or points.

  blind.py ab    KIT ROUND OLD NEW [MORE ...] what is a change worth? Folders with the same pictures in two or more versions. All versions of a picture are judged among the SAME real frames: better, worse, or not decided?
  blind.py place KIT ROUND FOLDER             two of yours among six real frames: which place, how many marks, and the one fault that costs most
  blind.py cue   KIT ROUND FOLDER             one of yours among five real frames, and the judge knows that one is an imitation: what gives it away FIRST?
  blind.py pair  KIT ROUND OLD.png NEW.png    two versions of one drawing beside five real frames: which would pass more easily?
  blind.py exam  KIT                          a judge who is new to this kit, on pairs whose answer is known. ab and place let him sit it by themselves before his marks count
     --looks N        how often every picture is judged (place, cue 3; pair 12; ab: as often as the exam of this judge says, 4 at least)
     --critic NAME    who judges, a name in critics.json; without it those that are on, in the order of "judge" there. When the allowance of one is used up, the next one takes over
     --settings FILE  which critics.json      --most N   never ask more than this (100)      --dry   write the pages and pictures, ask nobody

The real frames are the stills that the client kept (votes.py), others in every look, so that nobody judges from memory. Yours lie in FOLDER/KIND/NAME.png with the same kinds of shot as the stills, or in FOLDER itself.
The judges are the critics of the plugin: references/critics.md and critics.json. ON means that these pictures go to that company, the real frames too. Ask the client first. The number of questions is said before the first one is asked.

How to read it, learned in some 6,000 questions:
  The lot of the real frames moves a mark by ten. So all versions of a picture stand among the same ones, and only their difference counts, with its error. Compare inside one round, and inside one judge: they have different scales.
  gap = your marks minus the middle of the real frames in the same look. The weakest tenth of the real frames lies 7 below that middle, so -7 is the bottom of the professionals. Places bottom out: whoever is last stays last, however much better the drawing got.
  What a judge names is an idea and no finding: 14 of 14 asked for the same change, and with it the picture lost 3 marks. Build it as a switch, change ONE thing, then `ab`, and believe the marks in pairs. How a picture is studied: styles/study-a-picture.md.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import argparse
import collections
import json
import math
import random
import shutil
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [p for p in (str(HERE), str(HERE.parent)) if p not in sys.path]
import critics as cr
import votes

N = 8                                                          # pictures in one question of ab
KNOWN, SURE, RIGHT = 8, 5., .75                                # an exam has so many pairs; a difference is known if it is larger than this; and so much of the signs has to be right. Of 18 one judge had 18 right, another 14
STEADY, LEAST = 2.3, 4                                         # so many marks may the middle of a round be off; fewer looks than this decide nothing
SPOILT = "crooked", "thick", "flat", "sour"                    # what is done to a real frame where no pair is known yet
ONLY = "\nAnswer with this JSON and nothing else: "
LEAVE = "Leave out: resolution, compression, letters, subtitles, black bars, how dark the scene is, whether you know the work, whether you like it."
ASK = dict(
    place="""You judge single frames for a studio that makes {called}. You are hard to fool, and you say what you see.
{n} pictures, 1 to {n}, in random order. All were offered as {called}, of different years, studios and subjects. Some may not be what they claim: a beginner's work, an imitation, a picture drawn by a program. You are not told how many. It may be none.
Rank all {n} twice, without ties.
quality_order: picture numbers from the best drawn to the worst drawn. Judge what a chief animation director judges: anatomy and weight of the people, heads, faces, hands, cloth, sureness of line, shadow shapes, hair, the ground and its perspective, composition, figure and ground sitting in one picture under one light. A simple picture that is drawn surely stands above a rich one with mistakes.
style_order: picture numbers from the most to the least convincing as one of the {called}.
{leave}
pictures: for each one its number n, quality 0 to 100, style 0 to 100, and fault = the one thing that costs it most: where, what is wrong, and what a professional would draw there instead, under 35 words.""" + ONLY + """{{"quality_order": [..], "style_order": [..], "pictures": [{{"n": 1, "quality": 0, "style": 0, "fault": ".."}}, ..]}}""",
    cue="""{n} pictures, 1 to {n}, in random order. All but one are {called}, of different years and studios. Exactly one is an imitation, made for this test by people who want to learn what gives them away.
Look at all of them first, then point at the imitation.
imitation: its number. certainty: 0 to 100. first: the very first thing that told you, where it is and what it looks like, compared with what the real ones do there, under 25 words. kind: one of {kinds}.
smallest_change: the smallest change to the drawing after which you would have pointed at another picture, concrete enough to be drawn: which shape, how large, which colour, under 45 words.
Do not name resolution, compression, letters or black bars. Say what your eye saw, not what a textbook says.""" + ONLY + """{{"imitation": 0, "certainty": 0, "first": "..", "kind": "..", "smallest_change": ".."}}""",
    pair="""You are the chief animation director of a studio that makes {called}.
Seven pictures. 1 to 5 are finished professional work and show the standard. 6 and 7 are two versions of one drawing for the same kind of film.
Judge only the drawing: construction, where things sit, line, shadow shapes, colour. {leave}
better = 6 or 7: the version that would pass more easily beside 1 to 5. sure = 50 (a coin) to 100 (no doubt). why = what makes it better, under 25 words. worse_in = the one thing in which the better version is still the worse of the two, or "nothing".""" + ONLY + """{{"better": 6, "sure": 50, "why": "..", "worse_in": ".."}}""")
CUES = "eyes, hair, shape of the head, nose or mouth, line, shadow shapes, colour, light or print, painted ground, costume, hands or body, pose or framing, other"


def stop(text):
    print("CANNOT RUN: " + text)
    raise SystemExit(2)


def small(im, size=768):
    k = size / max(im.shape[:2])
    return cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)


def ours(folder):
    """{name: (file, kind of shot)}"""
    D = Path(folder)
    L = [p for p in sorted(D.rglob("*")) if p.suffix.lower() in votes.KINDS] if D.is_dir() else stop(f"'{folder}' is no folder.")
    return {str(p.relative_to(D).with_suffix("")): (p, p.parent.name if p.parent != D else None) for p in L} or stop(f"no pictures in '{folder}'.")


def spoilt(im, how):
    """A real frame that somebody has harmed: whoever judges has to see it. crooked: the drawing swims; thick: every line three times as wide; flat: four tones; sour: the colours turn"""
    h, w = im.shape[:2]
    if how == "crooked":
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        return cv2.remap(im, x + .011 * w * np.sin(y / h * 19.5 + 1), y + .009 * w * np.sin(x / w * 17), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    if how == "thick":
        return cv2.erode(im, np.ones((max(3, round(.006 * w)),) * 2, np.uint8))
    if how == "flat":
        return (cv2.medianBlur(im, max(3, round(.006 * w)) | 1) // 64 * 64 + 24).astype(np.uint8)
    q = cv2.cvtColor(im, cv2.COLOR_BGR2HSV).astype(int)
    return cv2.cvtColor(np.stack([(q[..., 0] + 26) % 180, (q[..., 1] * 1.6 + 24).clip(0, 255), q[..., 2]], 2).astype(np.uint8), cv2.COLOR_HSV2BGR)


class Round:
    def __init__(s, a, name=None):
        s.a, s.kit = a, Path(a.kit)
        s.dir = s.kit / "bench" / "rounds" / (name or a.round)
        if s.dir.exists():
            stop(f"the round '{s.dir.name}' is there already. A round is never mixed with an older one: take another name.")
        P = json.loads((s.kit / "profile.json").read_text(encoding="utf-8"))
        s.called = P.get("called") or stop(f"{s.kit / 'profile.json'} does not say under 'called' what the critics shall think they see, for example \"frames of hand-painted feature films of the forties\".")
        s.real = {k: votes.kept(s.kit, k) for k in {votes.kind(f) for f in votes.stills(s.kit)}}
        s.real[None] = votes.kept(s.kit)
        s.judges = None if a.dry else cr.Judges(a.settings, a.critic)
        if s.judges and not s.judges.now():
            stop("no critic can be asked: none is on, or none has quota left (reading.py critics check). With --dry the pages are written for a reader whom you ask yourself.")
        s.counts, s.gate, s.faces, s.number = {}, threading.RLock(), {}, 0      # who counts here, and why; the pictures as one glance sees them
        s.said = {}                                            # {version of ours, or "real": [the fault that a judge has named, ...]}

    def put(s):
        """How often did they say that a picture is put together out of parts? One line, by itself, under every round"""
        if q := cr.put_together({k: L for k, L in s.said.items() if k != "real"}, s.said.get("real", ())):
            print(q)

    # -- the pictures
    def glance(s, f):
        f = str(f)
        if f not in s.faces:
            im = cv2.imread(f, 0)
            s.faces[f] = None if im is None else cv2.resize(im, (32, 18), interpolation=cv2.INTER_AREA).astype(float)
        return s.faces[f]

    def twins(s, f, g):
        a, b = s.glance(f), s.glance(g)
        return a is not None and b is not None and float(np.abs(a - b).mean()) < 1.5

    def some(s, kind, n, r, beside=()):
        """n real frames of the same kind of shot. Never the same picture twice in one set, nor one that shows the same as one of yours: the judge notices, and it gives you away"""
        out, L = [], list(s.real.get(kind) or s.real[None])
        r.shuffle(L)
        for f in L:
            if len(out) < n and not any(s.twins(s.kit / "bench" / f, g) for g in [*beside, *out]):
                out.append(s.kit / "bench" / f)
        return out if len(out) == n else stop(f"only {len(L)} real frames of the kind '{kind or 'any'}' are there, {n} different ones are needed for one look.")

    # -- the judges
    def judge(s):
        """Whose turn it is. Somebody who has never judged for this kit first shows on pairs whose answer is known that he can"""
        with s.gate:
            while c := s.judges.now():
                if not s.a.marks or c["name"] in s.counts:
                    return c
                book = read(s.kit / "bench" / "judges.json")
                q = book.get(c["name"]) or sit(s, c)
                if q and q["passed"]:
                    s.counts[c["name"]] = q
                    return c
                s.judges.leave(c, f"{c['name']} does not count for this kit: {q['right']} of {q['of']} known differences right in his exam" if q else f"{c['name']} could not finish his exam")
            return None

    def ask(s, c, job):
        """One question. job: ([(what, name, file)], page). -> (set, answer or None, what went wrong)"""
        X, text = job
        with s.gate:
            s.number += 1
            d = s.dir / str(s.number)
        d.mkdir(parents=True)
        F = []
        for n, (_, _, f) in enumerate(X, 1):
            im = cv2.imread(str(f))
            if im is None:
                return X, None, f"'{f}' cannot be opened"
            F.append(d / f"{n}.jpg")
            cv2.imwrite(str(F[-1]), small(im), [cv2.IMWRITE_JPEG_QUALITY, 88])
        if c is None:
            (d / "page.txt").write_text("The pictures in order: " + ", ".join(f.name for f in F) + ". \n" + text + "\n", encoding="utf-8")
            return X, None, "nobody asked"
        j, why = s.judges.ask(c, d, text, F)
        if j is not None:
            (d / "key.json").write_text(json.dumps(dict(judge=c["name"], set=[(k, n) for k, n, _ in X], answer=j), indent=1, ensure_ascii=False), encoding="utf-8")
        return X, j, why

    def look(s, jobs, who=None):
        """All versions of one look come from one judge. If his allowance ends in the middle of them, the next one is asked for all of them"""
        while c := who or (s.judge() if s.judges else None):
            R = []
            for job in jobs:
                R.append(s.ask(c, job))
                if R[-1][2] == "no quota":
                    break
            else:
                return c["name"], R
            if who:
                break
        return "", [s.ask(None, job) if not s.judges else (job[0], None, "nobody is left to ask") for job in jobs]

    def run(s, looks, who=None):
        """All looks, a few at a time. -> [(number of the look, judge, [(set, answer), ...])] of those that were answered in full."""
        n = sum(map(len, looks))
        if n > s.a.most and not who:
            stop(f"that would be {n} questions. The limit is {s.a.most} (--most).")
        s.dir.mkdir(parents=True, exist_ok=True)
        c = who or (s.judge() if s.judges else None)
        print(f"{n} questions to {c['name']} ({c['maker']}), {len(looks[0][0][0])} pictures each" if c else f"{n} questions, {len(looks[0][0][0])} pictures each. Dry: nobody is asked" if not s.judges else "", flush=True)
        with ThreadPoolExecutor(max(1, (c or {}).get("at_once", 2))) as pool:
            R = list(pool.map(lambda L: s.look(L, who), looks))
        if not s.judges:
            print(f"OK: the pages lie in {s.dir}")
            raise SystemExit(0)
        why = collections.Counter(w for _, L in R for _, j, w in L if not j)
        if why:
            print(f"LOOK: {sum(why.values())} of {n} questions have no answer: " + ", ".join(f"{w} {k}" for w, k in why.most_common()))
        for w in s.judges.out.values():
            print(f"{w}." + (" The next one took over." if s.judges.now() else " What was answered before counts; the round is not complete."))
        good = [(i, name, [(X, j) for X, j, _ in L]) for i, (name, L) in enumerate(R) if name and all(j for _, j, _ in L)]
        by = collections.Counter(name for _, name, _ in good)
        if len(by) > 1:
            print("Judged by " + ", ".join(f"{k} ({v} looks)" for k, v in by.items()) + ". Each has his own scale: the differences may be put together, the gaps may not")
        return good or stop("nobody answered, so this round says nothing. That is not a verdict on the pictures.")


def read(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def marks(X, j):
    """{name of ours: (place in quality, place in style, gap in quality, gap in style, fault, how many pictures)}, or None if the answer is no ranking"""
    n, P = len(X), {p.get("n"): p for p in j.get("pictures", [])}
    every = list(range(1, n + 1))
    if sorted(j.get("quality_order", [])) != every or sorted(j.get("style_order", [])) != every or sorted(P) != every:
        print("  one answer was no ranking and does not count")
        return None
    mid = [float(np.median([P[i][q] for i, (k, _, _) in enumerate(X, 1) if k == "real"])) for q in ("quality", "style")]
    return {name: (j["quality_order"].index(i) + 1, j["style_order"].index(i) + 1, P[i]["quality"] - mid[0], P[i]["style"] - mid[1], P[i]["fault"], n) for i, (k, name, _) in enumerate(X, 1) if k == "ours"}


def hear(R, X, j, version=""):
    for p in j.get("pictures", []):
        if 1 <= p.get("n", 0) <= len(X):
            R.said.setdefault("real" if X[p["n"] - 1][0] == "real" else version, []).append(p.get("fault", ""))


# ---------------------------------------------------------------- two and more versions of the same pictures
def compared(R, pictures, versions, looks, who=None):
    """pictures: {name: (kind, {version: file})}. -> {(name, look): (judge, {version: (gap in quality, gap in style)})}. In one question lie two different pictures in the same version and six real frames, or one and seven; the next version of these two lies among the same six, in another order"""
    r, J, by = random.Random(f"{R.a.round}{looks}"), [], collections.defaultdict(list)
    for n, (k, _) in pictures.items():
        by[k].append(n)
    for k, L in by.items():
        for _ in range(looks):
            r.shuffle(L)
            for i in range(0, len(L), 2):
                two = L[i:i + 2]
                if len(two) > 1 and any(R.twins(pictures[two[0]][1][v], pictures[two[1]][1][v]) for v in versions):
                    two = two[:1]
                real, look = [("real", f.stem, f) for f in R.some(k, N - len(two), r, [f for n in two for f in pictures[n][1].values()])], []
                for v in versions:
                    X = [("ours", n, pictures[n][1][v]) for n in two] + real
                    r.shuffle(X)
                    look.append((X, ASK["place"].format(called=R.called, n=len(X), leave=LEAVE)))
                J.append(look)
    out = {}
    for i, judge, L in R.run(J, who):
        A = [marks(X, j) for X, j in L]
        for v, (X, j) in zip(versions, L):
            hear(R, X, j, v)
        if None not in A:
            for n in A[0]:
                out[n, i] = judge, {v: a[n][2:4] for v, a in zip(versions, A)}
    return out


def worth(G, keys, v, base):
    """(difference in quality and style, its error, how many looks)"""
    d = np.array([np.subtract(G[k][1][v], G[k][1][base]) for k in keys], float)
    return d.mean(0), d.std(0, ddof=1) / math.sqrt(len(d)) if len(d) > 1 else np.array([99., 99.]), len(d)


def ab(a):
    F = {v: ours(f) for v, f in zip("before after".split() if not a.more else [Path(f).name or f for f in (a.first, a.second, *a.more)], (a.first, a.second, *a.more))}
    if len(F) < 2 + len(a.more):
        stop("two of these folders have the same name. They are the names of the versions.")
    V, base = list(F), next(iter(F))
    both = [n for n in F[base] if all(n in f for f in F.values())] or stop("the folders have no picture of the same name.")
    R = Round(a)
    c = R.judge() if R.judges else None
    if R.judges and not c:
        stop("nobody is left who may judge. " + " ".join(R.judges.out.values()))
    least = max(LEAST, (R.counts.get(c["name"]) or {}).get("looks", LEAST)) if c else LEAST
    G = compared(R, {n: (F[base][n][1], {v: F[v][n][0] for v in V}) for n in both}, V, a.looks or least)
    say = lambda g: f"{g[0]:+.1f} / {g[1]:+.1f}"
    for n in [*both, *(["all together"] if len(both) > 1 else [])]:
        K = [k for k in G if n in (k[0], "all together")]
        if not K:
            print(f"{n:24s} no answer")
            continue
        print(f"{n:24s} gap {base} {say(np.mean([G[k][1][base] for k in K], 0))}   {len(K)} looks")
        for v in V[1:]:
            d, e, m = worth(G, K, v, base)
            word = "not decided" if m < LEAST or abs(d.sum()) <= 1.6 * np.hypot(*e) else "BETTER" if d.sum() > 0 else "worse"
            print(f"      {v:18s} gap {say(np.mean([G[k][1][v] for k in K], 0))}   difference: quality {d[0]:+.1f} ±{e[0]:.1f}, style {d[1]:+.1f} ±{e[1]:.1f}   {word}")
            if n != "all together" and m >= least and abs(d.sum()) > 3 * np.hypot(*e) and max(abs(d)) > SURE:
                learn(R, n, F[base][n], F[v][n][0], d, m, G[K[0]][0], v)
    if max(collections.Counter(k[0] for k in G).values(), default=0) < least:
        print(f"This judge needs {least} looks and more before a difference of 5 marks is safe.")
    R.put()
    print("Write the result into decisions.md, also when the change lost.")
    return 0


# ---------------------------------------------------------------- may he judge?
def learn(R, name, old, new, d, looks, judge, v):
    """A pair whose answer is known now: the next judge will be asked about it. The clearest two dozen are kept"""
    at = R.kit / "bench" / "known"
    book, id_ = read(at / "known.json"), f"{R.a.round}-{name}-{v}".replace("/", "-")
    at.mkdir(exist_ok=True)
    book[id_] = dict(kind=old[1], old=f"{id_}-old{old[0].suffix}", new=f"{id_}-new{new.suffix}", quality=round(float(d[0]), 1), style=round(float(d[1]), 1), looks=looks, by=judge)
    for f, to in ((old[0], book[id_]["old"]), (new, book[id_]["new"])):
        shutil.copy(f, at / to)
    book = dict(sorted(book.items(), key=lambda q: -abs(q[1]["quality"] + q[1]["style"]))[:24])
    (at / "known.json").write_text(json.dumps(book, indent=1), encoding="utf-8")


def sit(R, c):
    """The exam. Pairs that others have decided in earlier rounds; where there are too few, real frames beside themselves, spoilt. Result: how many signs are right, and how far the difference of one look swings. From that follows how many looks he needs"""
    r, at = random.Random(f"exam {c['name']}"), R.kit / "bench" / "known"
    known = [(n, q) for n, q in read(at / "known.json").items() if q["by"] != c["name"]]
    r.shuffle(known)
    P = {n: (q["kind"], {"old": at / q["old"], "new": at / q["new"]}) for n, q in known[:KNOWN]}
    T = {n: (q["quality"], q["style"]) for n, q in known[:KNOWN]}
    E = Round(argparse.Namespace(**{**vars(R.a), "marks": False, "dry": False}), f"exam-{c['name']}-{time.strftime('%m%d-%H%M%S')}")
    E.judges, d = R.judges, E.dir / "spoilt"
    d.mkdir(parents=True)
    for i, f in enumerate(R.some(None, KNOWN - len(P), r) if len(P) < KNOWN else ()):
        to = d / f"{i}.jpg"
        cv2.imwrite(str(to), spoilt(cv2.imread(str(f)), SPOILT[i % len(SPOILT)]), [cv2.IMWRITE_JPEG_QUALITY, 92])
        n = f"{SPOILT[i % len(SPOILT)]} {i}"
        P[n], T[n] = (votes.kind(str(f.relative_to(R.kit / "bench"))), {"old": f, "new": to}), (-10., -10.)
    print(f"{c['name']} has never judged for this kit. First his exam: {len(P)} pairs whose answer is known.", flush=True)
    try:
        G = compared(E, P, ["old", "new"], 3, c)
    except SystemExit:
        return None
    D = {n: np.array([np.subtract(g["new"], g["old"]) for (m, _), (_, g) in G.items() if m == n], float) for n in P}
    D = {n: q for n, q in D.items() if len(q)}
    S = [(t, x) for n, q in D.items() for t, x in zip(T[n], q.mean(0)) if abs(t) > SURE]
    swing = float(np.mean([q.std(0, ddof=1) for q in D.values() if len(q) > 1] or [[12., 12.]]))
    right = int(sum(t * x > 0 for t, x in S))
    q = dict(right=right, of=len(S), passed=bool(len(D) >= .7 * len(P) and right >= RIGHT * len(S)), swing=round(swing, 1), looks=int(min(24, max(LEAST, math.ceil((swing / STEADY) ** 2)))), pairs=len(P), when=time.strftime("%Y-%m-%d"))
    f = R.kit / "bench" / "judges.json"
    f.write_text(json.dumps({**read(f), c["name"]: q}, indent=1), encoding="utf-8")
    print(f"{'OK' if q['passed'] else 'LOOK'} {c['name']}: {right} of {len(S)} known differences right. One look swings by {swing:.1f} marks, so he needs {q['looks']} looks" + ("" if q["passed"] else ". He does not count for this kit"), flush=True)
    return q


def exam(a):
    R = Round(a, "exam")
    bad = 0
    for c in R.judges.all:
        if cr.refused(c):
            print(f"{c['name']} has no quota until {cr.refused(c)}")
        elif not (sit(R, c) or {}).get("passed"):
            bad += 1
    return int(bool(bad))


# ---------------------------------------------------------------- the others
def place(a):
    R, r, J, names, by = Round(a), random.Random(a.round), [], ours(a.first), collections.defaultdict(list)
    for n, (f, k) in names.items():
        by[k].append((n, f))
    for k, L in by.items():                                    # two of ours and six real frames in each, everybody of ours as often as the others
        for _ in range(a.looks or 3):
            r.shuffle(L)
            for i in range(0, len(L), 2):
                X = [("ours", n, f) for n, f in L[i:i + 2]]
                X += [("real", f.stem, f) for f in R.some(k, 6, r, [q[2] for q in X])]
                r.shuffle(X)
                J.append([(X, ASK["place"].format(called=R.called, n=len(X), leave=LEAVE))])
    out = collections.defaultdict(list)
    for _, _, L in R.run(J):
        hear(R, *L[0])
        for n, q in (marks(*L[0]) or {}).items():
            out[n].append(q)
    if not out:
        stop("no answer was a ranking.")
    for name, L in sorted(out.items(), key=lambda t: -np.mean([x[2] + x[3] for x in t[1]])):
        m = np.mean([x[:4] for x in L], 0)
        print(f"{name:24s} place {m[0]:.1f} in quality, {m[1]:.1f} in style, of {L[0][5]}   gap {m[2]:+.0f} / {m[3]:+.0f}   {len(L)} looks")
        for x in L[:3]:
            print("      " + x[4])
    A = np.array([x[:4] for L in out.values() for x in L], float)
    n = next(iter(out.values()))[0][5]
    print(f"All of yours: place {A[:, 0].mean():.1f} in quality, {A[:, 1].mean():.1f} in style. The middle of a set of {n} is {(n + 1) / 2:.1f}. Gap to the real frames {A[:, 2].mean():+.1f} / {A[:, 3].mean():+.1f}")
    R.put()
    return 0


def cue(a):
    R, r, J = Round(a), random.Random(a.round), []
    for _ in range(a.looks or 3):
        for n, (f, k) in ours(a.first).items():
            X = [("ours", n, f)] + [("real", q.stem, q) for q in R.some(k, 5, r, [f])]
            r.shuffle(X)
            J.append([(X, ASK["cue"].format(called=R.called, n=len(X), kinds=CUES))])
    found, all_ = [], 0
    for _, _, ((X, j),) in R.run(J):
        all_ += 1
        name = next(n for k, n, _ in X if k == "ours")
        hit = 1 <= j.get("imitation", 0) <= len(X) and X[j["imitation"] - 1][0] == "ours"
        found += [j] * hit
        print(f"{name:24s} " + (f"FOUND, {j.get('certainty')} %: [{j.get('kind')}] {j.get('first')}\n      would pass: {j.get('smallest_change')}" if hit else "not found, the critic pointed at a real frame"))
    print(f"Found in {len(found)} of {all_} looks; one in six would be pure chance. First cue: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(j.get("kind") for j in found).most_common()))
    R.said = {"": [str(j.get("first", "")) for j in found]}
    R.put()
    return 0


def pair(a):
    R, r, J = Round(a), random.Random(a.round), []
    for _ in range(a.looks or 12):
        two = [("old", "old", Path(a.first)), ("new", "new", Path(a.second))]
        r.shuffle(two)
        J.append([([("real", f.stem, f) for f in R.some(a.shot, 5, r, [q[2] for q in two])] + two, ASK["pair"].format(called=R.called, leave=LEAVE))])
    n = w = 0
    for _, _, ((X, j),) in R.run(J):
        if j.get("better") in (6, 7):
            new = X[j["better"] - 1][0] == "new"
            n, w = n + 1, w + new
            print(f"  {'new' if new else 'old'} {j.get('sure')} %: {j.get('why')}   worse in: {j.get('worse_in')}")
            R.said.setdefault("", []).append(str(j.get("worse_in", "")))
    print(f"The new version is better in {w} of {n}. " + ("Decided." if n >= 10 and abs(w - n / 2) >= .3 * n else "Not decided: a coin would do that too."))
    R.put()
    return 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["place", "cue", "pair", "ab", "exam"])
    p.add_argument("kit")
    p.add_argument("round", nargs="?")
    p.add_argument("first", nargs="?")
    p.add_argument("second", nargs="?")
    p.add_argument("more", nargs="*")
    p.add_argument("--looks", type=int)
    p.add_argument("--critic")
    p.add_argument("--settings")
    p.add_argument("--shot", help="pair: the kind of shot, so that the real frames are of the same kind")
    p.add_argument("--most", type=int, default=100)
    p.add_argument("--dry", action="store_true")
    a = p.parse_args(argv)
    a.marks = a.what in ("ab", "place")                        # who gives marks has sat the exam
    if a.what != "exam" and not a.first:
        stop(f"{a.what} needs the name of a round and what is to be judged.")
    if a.what in ("pair", "ab") and not a.second:
        stop(f"{a.what} needs two: the old and the new.")
    return dict(place=place, cue=cue, pair=pair, ab=ab, exam=exam)[a.what](a)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
