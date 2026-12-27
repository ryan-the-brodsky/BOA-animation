#!/usr/bin/env python3
"""blind.py: strangers who do not know what is yours. Your drawings lie among real frames of the style, in random order, and a model that has never seen them ranks, compares or points.

  blind.py place KIT ROUND FOLDER             two of yours among six real frames: which place, how many marks, and the one fault that costs most
  blind.py cue   KIT ROUND FOLDER             one of yours among five real frames, and the critic knows that one is an imitation: what gives it away FIRST?
  blind.py pair  KIT ROUND OLD.png NEW.png    two versions of one drawing beside five real frames: which would pass more easily?
  blind.py ab    KIT ROUND OLD_FOLDER NEW_FOLDER      the same pictures before and after a change, all judged in ONE round: better, worse, or not decided?
     --looks N        how often every picture is judged (place, cue 3; pair, ab 12)
     --critic NAME    who judges, a name in critics.json; without it the first critic there that is on
     --settings FILE  which critics.json      --most N   never ask more than this (100)      --dry   write the pages and pictures, ask nobody

The real frames are the stills that the client kept (votes.py), five or six others in every look, so that nobody judges from memory. Yours lie in FOLDER/KIND/NAME.png with the same kinds of shot as the stills, or in FOLDER itself.
The critics are those of the plugin: references/critics.md and critics.json. ON means that these pictures go to that company, the real frames too. Ask the client first. The number of questions is said before the first one is asked.

How to read it, learned in some 4,300 questions:
  Compare only inside one round. One look swings by ten marks, and in another round the same picture lies among other real frames. That is what `ab` is for.
  Places bottom out: whoever is last stays last, however much better the drawing got. Marks do not. gap = your marks minus the middle of the real frames in the same look. The weakest tenth of the real frames lies 7 below that middle, so -7 is the bottom of the professionals.
  Fewer than 12 looks at each version decide nothing.
  A critic sees where it hurts, not what cures it. Advice that was followed word for word made our drawings worse. Change ONE thing, then `ab`.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import argparse
import collections
import json
import random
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


class Round:
    def __init__(s, a, kind):
        s.a, s.kind, s.kit = a, kind, Path(a.kit)
        s.dir = s.kit / "bench" / "rounds" / a.round
        if s.dir.exists():
            stop(f"the round '{a.round}' is there already. A round is never mixed with an older one: take another name.")
        P = json.loads((s.kit / "profile.json").read_text(encoding="utf-8"))
        s.called = P.get("called") or stop(f"{s.kit / 'profile.json'} does not say under 'called' what the critics shall think they see, for example \"frames of hand-painted feature films of the forties\".")
        s.real = {k: votes.kept(s.kit, k) for k in {votes.kind(f) for f in votes.stills(s.kit)}}
        s.real[None] = votes.kept(s.kit)
        if a.dry:
            s.critic = dict(name="nobody", maker="the pages are for a reader whom you ask yourself")
        else:
            S, s.settings = cr.settings(a.settings)
            L = [c for c in S["critics"] if c["how"] == "command" and (c["name"] == a.critic if a.critic else c["on"]) and not cr.refused(c)]
            s.critic = L[0] if L else stop("no critic can be asked: none is on, or none has quota left (reading.py critics check). With --dry the pages are written for a reader whom you ask yourself.")
        s.empty, s.lock = threading.Event(), threading.Lock()

    def some(s, kind, n, r):
        """n real frames of the same kind of shot."""
        L = s.real.get(kind) or s.real[None]
        return [s.kit / "bench" / f for f in r.sample(L, n)] if len(L) >= n else stop(f"only {len(L)} real frames of the kind '{kind or 'any'}' are there, {n} are needed for one look.")

    def ask(s, job):
        """One look. job: (number, [(what, name, file)], page). -> (key, answer or None, what went wrong)"""
        i, X, text = job
        d = s.dir / str(i)
        d.mkdir(parents=True)
        F = []
        for n, (_, _, f) in enumerate(X, 1):
            im = cv2.imread(str(f))
            if im is None:
                return X, None, f"'{f}' cannot be opened"
            F.append(d / f"{n}.jpg")
            cv2.imwrite(str(F[-1]), small(im), [cv2.IMWRITE_JPEG_QUALITY, 88])
        names = "The pictures in order: " + ", ".join(f.name for f in F) + ". " + s.critic.get("say", "")
        (d / "page.txt").write_text(names + "\n" + text + "\n", encoding="utf-8")
        if s.a.dry:
            return X, None, "nobody asked"
        if s.empty.is_set():
            return X, None, "not asked"
        said, why = cr.call(s.critic, d / "page.txt", F, d, d / "answer.txt", 60 * s.critic.get("minutes", 8))
        try:
            j = json.loads(said[said.index("{"):said.rindex("}") + 1])
        except ValueError:
            j = None
        if j is None and cr.REFUSED.search(why + said[-3000:]):            # an empty quota looks like a bad answer if nobody says it. We once went on asking for an hour
            with s.lock:
                if not s.empty.is_set():
                    s.empty.set()
                    t, sure = cr.reset_time(why + said[-3000:])
                    cr.note(s.settings, {s.critic["name"]: dict(no_quota_until=f"{t:%Y-%m-%d %H:%M}")})
                    s.until = f"{t:%Y-%m-%d %H:%M}" + ("" if sure else " (it did not say when; an hour is my guess)")
            return X, None, "no quota"
        if j is None:
            return X, None, why or "no JSON in the answer"
        (d / "key.json").write_text(json.dumps(dict(set=[(k, n) for k, n, _ in X], answer=j), indent=1, ensure_ascii=False), encoding="utf-8")
        return X, j, ""

    def run(s, jobs):
        """All looks, a few at a time. -> [(set, answer)] of those that were answered."""
        if len(jobs) > s.a.most:
            stop(f"that would be {len(jobs)} questions. The limit is {s.a.most} (--most).")
        s.dir.mkdir(parents=True)
        print(f"{len(jobs)} questions to {s.critic['name']} ({s.critic['maker']}), {len(jobs[0][1])} pictures each" + (". Dry: nobody is asked" if s.a.dry else ""), flush=True)
        with ThreadPoolExecutor(max(1, s.critic.get("at_once", 2))) as pool:
            R = list(pool.map(s.ask, jobs))
        good = [(X, j) for X, j, _ in R if j]
        why = collections.Counter(w for _, j, w in R if not j)
        if s.a.dry:
            print(f"OK: the pages lie in {s.dir}")
            raise SystemExit(0)
        if why:
            print(f"LOOK: {sum(why.values())} of {len(jobs)} questions have no answer: " + ", ".join(f"{w} {n}" for w, n in why.most_common()))
        if s.empty.is_set():
            print(f"The quota of {s.critic['name']} is empty until {s.until}. What was answered before counts; the round is not complete.")
        return good or stop("nobody answered, so this round says nothing. That is not a verdict on the pictures.")


def looks_at(R, names, looks, together):
    """Jobs of `place`: `together` of ours and six real frames in each, everybody of ours as often as the others."""
    r, J, by = random.Random(R.a.round), [], collections.defaultdict(list)
    for n, (f, k) in names.items():
        by[k].append((n, f))
    for k, L in by.items():
        for _ in range(looks):
            r.shuffle(L)
            for i in range(0, len(L), together):
                X = [("ours", n, f) for n, f in L[i:i + together]] + [("real", f.stem, f) for f in R.some(k, 6, r)]
                r.shuffle(X)
                J.append((len(J) + 1, X, ASK["place"].format(called=R.called, n=len(X), leave=LEAVE)))
    return J


def placed(R, jobs):
    """{name of ours: [(place quality, place style, gap quality, gap style, fault, how many pictures)]}"""
    out = collections.defaultdict(list)
    for X, j in R.run(jobs):
        n = len(X)
        P = {p.get("n"): p for p in j.get("pictures", [])}
        if sorted(j.get("quality_order", [])) != list(range(1, n + 1)) or sorted(j.get("style_order", [])) != list(range(1, n + 1)) or sorted(P) != list(range(1, n + 1)):
            print("  one answer was no ranking and does not count")
            continue
        mid = [float(np.median([P[i][q] for i, (k, _, _) in enumerate(X, 1) if k == "real"])) for q in ("quality", "style")]
        for i, (k, name, _) in enumerate(X, 1):
            if k == "ours":
                out[name].append((j["quality_order"].index(i) + 1, j["style_order"].index(i) + 1, P[i]["quality"] - mid[0], P[i]["style"] - mid[1], P[i]["fault"], n))
    return out


def place(a):
    R = Round(a, "place")
    out = placed(R, looks_at(R, ours(a.first), a.looks or 3, 2))
    for name, L in sorted(out.items(), key=lambda t: -np.mean([x[2] + x[3] for x in t[1]])):
        m = np.mean([x[:4] for x in L], 0)
        print(f"{name:24s} place {m[0]:.1f} in quality, {m[1]:.1f} in style, of {L[0][5]}   gap {m[2]:+.0f} / {m[3]:+.0f}   {len(L)} looks")
        for x in L[:3]:
            print("      " + x[4])
    A = np.array([x[:4] for L in out.values() for x in L], float)
    n = next(iter(out.values()))[0][5]
    print(f"All of yours: place {A[:, 0].mean():.1f} in quality, {A[:, 1].mean():.1f} in style. The middle of a set of {n} is {(n + 1) / 2:.1f}. Gap to the real frames {A[:, 2].mean():+.1f} / {A[:, 3].mean():+.1f}")
    return 0


def cue(a):
    R, r, J = Round(a, "cue"), random.Random(a.round), []
    for _ in range(a.looks or 3):
        for n, (f, k) in ours(a.first).items():
            X = [("ours", n, f)] + [("real", q.stem, q) for q in R.some(k, 5, r)]
            r.shuffle(X)
            J.append((len(J) + 1, X, ASK["cue"].format(called=R.called, n=len(X), kinds=CUES)))
    found, all_ = [], 0
    for X, j in R.run(J):
        all_ += 1
        name = next(n for k, n, _ in X if k == "ours")
        hit = 1 <= j.get("imitation", 0) <= len(X) and X[j["imitation"] - 1][0] == "ours"
        found += [j] * hit
        print(f"{name:24s} " + (f"FOUND, {j.get('certainty')} %: [{j.get('kind')}] {j.get('first')}\n      would pass: {j.get('smallest_change')}" if hit else "not found, the critic pointed at a real frame"))
    print(f"Found in {len(found)} of {all_} looks; one in six would be pure chance. First cue: " + ", ".join(f"{k} {v}" for k, v in collections.Counter(j.get("kind") for j in found).most_common()))
    return 0


def pair(a):
    R, r, J = Round(a, "pair"), random.Random(a.round), []
    for _ in range(a.looks or 12):
        two = [("old", "old", Path(a.first)), ("new", "new", Path(a.second))]
        r.shuffle(two)
        J.append((len(J) + 1, [("real", f.stem, f) for f in R.some(a.shot, 5, r)] + two, ASK["pair"].format(called=R.called, leave=LEAVE)))
    n = w = 0
    for X, j in R.run(J):
        if j.get("better") in (6, 7):
            new = X[j["better"] - 1][0] == "new"
            n, w = n + 1, w + new
            print(f"  {'new' if new else 'old'} {j.get('sure')} %: {j.get('why')}   worse in: {j.get('worse_in')}")
    print(f"The new version is better in {w} of {n}. " + ("Decided." if n >= 10 and abs(w - n / 2) >= .3 * n else "Not decided: a coin would do that too."))
    return 0


def ab(a):
    old, new = ours(a.first), ours(a.second)
    both = [n for n in old if n in new] or stop("the two folders have no picture of the same name.")
    R = Round(a, "ab")
    names = {f"{n} {v}": S[n] for n in both for v, S in (("before", old), ("after", new))}
    r, J = random.Random(a.round), []
    for _ in range(a.looks or 12):                             # one of ours in each look, so that the two versions never lie side by side
        for n, (f, k) in names.items():
            X = [("ours", n, f)] + [("real", q.stem, q) for q in R.some(k, 6, r)]
            r.shuffle(X)
            J.append((len(J) + 1, X, ASK["place"].format(called=R.called, n=len(X), leave=LEAVE)))
    out, D = placed(R, J), []
    for n in both:
        o, w = (np.array([x[2:4] for x in out.get(f"{n} {v}", [])], float).reshape(-1, 2) for v in ("before", "after"))
        if len(o) < 2 or len(w) < 2:
            print(f"{n:24s} too few answers")
            continue
        d, e = w.mean(0) - o.mean(0), np.sqrt(o.var(0, ddof=1) / len(o) + w.var(0, ddof=1) / len(w))
        D.append((d, e))
        said = "BETTER" if d.sum() > 1.6 * np.hypot(*e) else "worse" if d.sum() < -1.6 * np.hypot(*e) else "not decided"
        print(f"{n:24s} gap before {o.mean(0)[0]:+.0f} / {o.mean(0)[1]:+.0f}, after {w.mean(0)[0]:+.0f} / {w.mean(0)[1]:+.0f}   quality {d[0]:+.1f} ±{e[0]:.1f}, style {d[1]:+.1f} ±{e[1]:.1f}   {said}   {len(o)} and {len(w)} looks")
    if len(D) > 1:
        d, e = np.mean([x[0] for x in D], 0), np.sqrt(np.sum([x[1] ** 2 for x in D], 0)) / len(D)
        print(f"{'all together':24s} quality {d[0]:+.1f} ±{e[0]:.1f}, style {d[1]:+.1f} ±{e[1]:.1f}")
    print("Write the result into decisions.md, also when the change lost.")
    return 0


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["place", "cue", "pair", "ab"])
    p.add_argument("kit")
    p.add_argument("round")
    p.add_argument("first")
    p.add_argument("second", nargs="?")
    p.add_argument("--looks", type=int)
    p.add_argument("--critic")
    p.add_argument("--settings")
    p.add_argument("--shot", help="pair: the kind of shot, so that the real frames are of the same kind")
    p.add_argument("--most", type=int, default=100)
    p.add_argument("--dry", action="store_true")
    a = p.parse_args(argv)
    if a.what in ("pair", "ab") and not a.second:
        stop(f"{a.what} needs two: the old and the new.")
    return dict(place=place, cue=cue, pair=pair, ab=ab)[a.what](a)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
