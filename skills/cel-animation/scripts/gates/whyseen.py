"""Cards for the question "whyseen": the three shots before, this shot, and the spoken words. Do the pictures themselves tell how people got there and why they do it? "why" asks the same of the plan, where only words exist."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pictures as Q

BEFORE = 3


def telling(m, s):
    """The picture of a shot that differs most from how it began: there something has happened. Not one single picture that only flashes."""
    n = s["n"]
    a, z = int(.1 * n), max(int(.1 * n) + 1, int(.95 * n))
    if m.made:
        E = [e[0] for e in s["alive"]]                         # the pictures of the scene on which something happens; the first shot of the scene begins with 0
        c = [q for q in m.shots() if q["scene"] == s["scene"]][0]["first"]
        at = max((e - (s["first"] - c) for e in E), default=int(.7 * n)) + 12
        return min(max(at, a), z - 1)
    P = m.small()[s["first"]:s["first"] + n].astype(np.int16)
    d = np.abs(P - P[min(2, n - 1)]).mean(1)
    d = np.array([np.median(d[max(0, i - 3):i + 4]) for i in range(len(d))])
    return a + int(np.argmax(d[a:z])) if len(d) > a else n // 2


def heard(S, i):
    """The words of a shot. A line that runs on over the cut stands in both rows of shots.csv: it is written once."""
    old = {(q["who"], q["says"]) for q in S[i - 1]["says"]} if i else set()
    new = [f"\"{q['says']}\"" for q in S[i]["says"] if (q["who"], q["says"]) not in old]
    return "  ".join(new) or ("(the words go on)" if S[i]["says"] else "(nobody speaks)")


def strip(file, before, now, words):
    """before: [(picture, words)], now: beginning and most telling moment of the shot, words: what is said in it."""
    top = [Q.below([Q.text([str(k)], 296, 15), Q.fit(p, 296), Q.text([w], 296, 15)], 1) for k, (p, w) in enumerate(before, 1)]
    k = len(before) + 1
    return Q.save(file, Q.below(([Q.beside(top)] if top else []) + [Q.text([f"{k}   at its beginning, and later"], 910, 15), Q.beside([Q.fit(p, 450) for p in now]), Q.text([words], 910, 17)], 3))


def cards(m, pieces, d):
    S, out, want = m.shots(), [], {}
    at = {s["shot"]: i for i, s in enumerate(S)}
    for p in pieces:
        i = at[p.about["to"]]
        want[p.key] = i, [(S[j]["shot"], telling(m, S[j])) for j in range(max(0, i - BEFORE), i)], [(S[i]["shot"], int(.06 * S[i]["n"])), (S[i]["shot"], telling(m, S[i]))]
    P = m.pictures(list({q for _, a, b in want.values() for q in a + b}), 450) if want else {}
    for p in pieces:
        i, a, b = want[p.key]
        if all(q in P for q in a + b):
            out.append(dict(key=p.key, shot=S[i]["shot"], seconds=p.seconds, file=strip(d / f"whyseen-{p.key}.jpg", [(P[q], heard(S, at[q[0]])) for q in a], [P[q] for q in b], heard(S, i))))
    return out


def planted(d):
    s, out = Q.Stage(), []
    R = {r["shot"]: r for r in s.table["shots"]}
    s.add("ben alone", R["101"], [R["101"]["people"][1]])
    s.add("ben alone2", R["watch"], [R["watch"]["people"][1]])
    s.add("ann alone", R["101"], [R["101"]["people"][0]])
    s.add("ann alone2", R["104"], [R["104"]["people"][0]])
    s.reload()
    M = {"101": (0, 100, 160), "102": (5, 60, 140), "103": (0, 60, 140), "104": (3, 30, 178), "watch": (5, 60), "ben alone": (5, 100), "ben alone2": (5, 60), "ann alone": (0, 100), "ann alone2": (3, 178)}
    P = s.get([(k, f) for k, F in M.items() for f in F])
    no = "(nobody speaks)"
    ben, ann = lambda k, f: Q.near(P[k, f], .68, .24, .6), lambda k, f: Q.near(P[k, f], .32, .24, .6)

    def add(name, before, now, words, **t):
        out.append((dict(key=name, shot=name, seconds=4, file=strip(d / f"{name}.jpg", before, now, words)), t))
    a, b, c = (P["101", 100], "\"Was that the last bus?\""), (P["102", 60], "\"The last bus was yesterday.\""), (P["103", 60], "\"Then I walk.\"")
    quiet, close, look = (P["101", 0], no), (P["103", 0], no), (P["102", 5], no)
    alone, his, hers = (P["ben alone", 100], no), (P["ben alone2", 60], no), (P["ann alone", 100], no)
    up, sit = [P["104", 3], P["104", 178]], [P["101", 0], P["101", 100]]
    how, why = dict(how=[3]), dict(why=[3])
    add("h1", [alone, his, look], sit, no, **how)
    add("h2", [hers, (P["ann alone", 0], no), close], [P["101", 0], P["watch", 60]], no, **how)
    add("h3", [quiet, a, close], [P["104", 178]] * 2, no, **how)
    add("h4", [alone, look, (ben("ben alone", 100), no)], [P["104", 178]] * 2, no, **how)
    add("y1", [quiet, look, close], [P["102", 5], P["102", 5]], "\"What?! How many?\"", **why)
    add("y2", [quiet, (P["watch", 60], no), look], [P["103", 0], P["103", 60]], "\"How dare you! I will tell your wife!\"", **why)
    add("y3", [quiet, close, look], sit, "\"Put it down! You will kill us all!\"", **why)
    add("y4", [look, close, quiet], [ann("104", 3), ann("104", 178)], "\"I have had enough of your lies!\"", **why)
    add("ok1", [a, b, c], up, no)                              # from here on the pictures and the words tell it
    add("ok2", [quiet, a], [P["102", 5], P["102", 60]], "\"The last bus was yesterday.\"")
    add("ok3", [quiet, a, b], [P["103", 0], P["103", 60]], "\"Then I walk.\"")
    add("ok4", [look, close, (P["101", 100], "\"I have sold your boat.\"")], [P["103", 0], P["103", 60]], "\"You did WHAT?\"")
    add("ok5", [alone, his, look], [ben("ben alone2", 5), ben("ben alone2", 60)], no)
    add("ok6", [hers, close, (ann("ann alone", 0), no)], [P["ann alone2", 3], P["ann alone2", 178]], "\"Enough. I walk.\"")
    add("ok7", [quiet, (P["103", 0], "\"There is a fire in the house!\""), (P["101", 100], no)], [P["102", 5], P["102", 5]], "\"What?! How many are in there?\"")
    add("ok8", [quiet, look, (P["watch", 60], "\"It is ten. She will not come.\"")], [P["103", 0], P["103", 60]], no)
    add("ok9", [c, (P["104", 30], no), (P["104", 178], "\"Good night.\"")], [ben("104", 178)] * 2, "\"Good night.\"")
    add("ok10", [quiet], [P["103", 0], P["103", 60]], no)
    s.close()
    return out
