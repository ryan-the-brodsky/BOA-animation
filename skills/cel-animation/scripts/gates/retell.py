"""Cards for the question "retell": the pictures of a scene in small, with the spoken words under them, one shot marked, and five sentences of which one is true. Whoever knows nothing else has to find it."""
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import pictures as Q
from material import read, sha

WHEN = (.02, .5, .95)                                          # beginning, middle and end of the marked shot
BEFORE = 4                                                     # so many shots before the marked one are shown, in small
STOCK = ["two people say goodbye to each other", "somebody looks for a thing that is lost", "somebody is afraid of what stands behind the door", "somebody hands a thing over to another person", "two people make peace after a quarrel",
         "somebody arrives at a place for the first time", "somebody hides, so that nobody finds them", "somebody has an idea and begins to work", "somebody tells a lie, and the other one notices it", "somebody falls and hurts themselves"]
SWAP = {"she": "he", "he": "she", "her": "his", "his": "her", "him": "her", "herself": "himself", "himself": "herself", "woman": "man", "man": "woman"}


def swapped(text, names, mixed):
    """The same sentence about the other person: a near miss. None if nobody can be exchanged."""
    here = [n for n in names if re.search(rf"\b{re.escape(n)}\b", text, re.I)]
    if here and len(names) > 1:
        other = {n.lower(): m for n, m in zip(names, names[1:] + names[:1])}
        return re.sub("|".join(rf"\b{re.escape(n)}\b" for n in names), lambda q: other[q[0].lower()].capitalize(), text, flags=re.I)
    new = re.sub(r"\b(" + "|".join(SWAP) + r")\b", lambda q: SWAP[q[0].lower()], text, flags=re.I) if mixed else text
    return new if new != text else None


def five(right, others, key, names=(), mixed=False):
    """The true sentence, up to one about the wrong person, up to two of other shots, the rest from the stock."""
    r, low = random.Random(sha(key)), lambda t: t.lower().strip(" .")
    out = [right]
    for t in ([x for x in [swapped(right, list(names), mixed)] if x] + r.sample(others, min(2, len(others))) + r.sample(STOCK, 5)):
        if low(t) not in map(low, out) and len(out) < 5:
            out.append(t)
    return out


def strip(file, before, now, words):
    """before: [(picture, words)], now: the marked shot at three moments."""
    top = [Q.below([Q.fit(p, 250), Q.text([f"{k}  {w}"], 250, 15)], 2) for k, (p, w) in enumerate(before, 1)]
    big = Q.beside([Q.fit(p, 380) for p in now])
    frame = np.full((big.shape[0] + 12, big.shape[1] + 12, 3), (30, 30, 235), np.uint8)
    frame[6:-6, 6:-6] = big
    return Q.save(file, Q.below(([Q.text(["What came before:"], 700, 16), Q.beside(top)] if top else []) + [Q.text(["This is the shot (its beginning, its middle, its end):"], 700, 16), frame, Q.text([words], frame.shape[1], 18)]))


def spoken(s):
    return " / ".join(f"\"{q['says']}\"" for q in s["says"]) or "(nobody speaks)"


def cards(m, pieces, d):
    import swarm
    C = {w: read(m.home / "cast" / f"{w}.json") or {} for s in m.shots() for w in s["people"]}
    kinds = " ".join(str(c.get("body", {}).get("who", "")) for c in C.values())
    mixed = bool(re.search(r"woman|girl", kinds) and re.search(r"\b(man|boy)\b", kinds))
    out = []
    for p in pieces:
        S = [m.shot(k) for k in p.shots]
        true = lambda s: (s["because"] or s["what"] or s["sentence"]).strip()
        want = {s["shot"]: [round((s["n"] - 1) * k) for k in WHEN] for s in S}
        P = m.pictures([(k, f) for k, F in want.items() for f in F], 380)
        for i, s in enumerate(S):
            t = true(s)
            if not t:
                continue                                       # shots.csv of a foreign film says nothing about it
            others = [x for x in dict.fromkeys(map(true, S)) if x and x != t]
            names = [w for w in dict.fromkeys(w for q in S for w in q["people"])]
            who = [f"{w.capitalize()} is the {k}" for w in names if (k := swarm._wears(m.home, w)) and re.search(rf"\b{re.escape(w)}\b", " ".join([t, *others]), re.I)]
            K = [k for k in want[s["shot"]] if (s["shot"], k) in P]
            out.append(dict(key=f"{p.key}-{s['shot']}", piece=p.key, shot=s["shot"], seconds=s["n"] / m.fps, say="; ".join(who), choices={"what": five(t, others, s["shot"] + t, names, mixed)}, right={"what": 0},
                            file=strip(d / f"retell-{s['shot']}.jpg", [(P[q["shot"], want[q["shot"]][1]], spoken(q)) for q in S[max(0, i - BEFORE):i] if (q["shot"], want[q["shot"]][1]) in P], [P[s["shot"], k] for k in K], spoken(s))))
    return out


def planted(d):
    s, out = Q.Stage(), []
    P = s.get([(k, f) for k, F in {"101": (20, 100, 160), "102": (5, 60, 140), "103": (0, 60, 140), "104": (3, 30, 178), "away": (60,), "watch": (5, 60), "lonely": (5, 60)}.items() for f in F])
    a, b, c = (P["101", 100], "\"Was that the last bus?\""), (P["102", 60], "\"The last bus was yesterday.\""), (P["103", 60], "\"Then I walk.\"")
    T = {"ask": "a woman on a bench asks a man about the bus", "watch": "he looks at his watch, he knows that it is too late", "sad": "she takes in the bad news", "up": "she stands up from the bench, she has made up her mind",
         "sees": "he looks at her, now that she is standing", "wait": "two people wait at a bus stop in the evening"}
    absent = {"coat": "he gives her his coat, because it is cold", "bus": "the bus arrives, and they run to it", "sign": "she breaks the sign in her anger", "map": "he shows her on a map how to walk", "cry": "she weeps, and he puts an arm round her", "door": "the lamp in the window goes out",
              "sits": "he sits down beside her", "phone": "she telephones for a taxi"}

    def add(name, before, now, words, right, others, **t):
        out.append((dict(key=name, shot=name, seconds=5, file=strip(d / f"{name}.jpg", before, [P[x] for x in now], words), choices={"what": five(right, others, name, (), True)}, right={"what": 0}), t))
    no, bad = "(nobody speaks)", dict(what=[1])
    up, wait = [("104", 3), ("104", 30), ("104", 178)], [("101", 20)] * 3
    add("r01", [a, b, c], up, no, absent["coat"], [T["up"], T["watch"]], **bad)
    add("r02", [a], [("102", 5), ("102", 60), ("102", 140)], b[1], absent["map"], [T["ask"], T["watch"]], **bad)
    add("r03", [a, b], [("103", 0), ("103", 60), ("103", 140)], c[1], absent["phone"], [T["ask"], T["sad"]], **bad)
    add("r04", [a, b, c], [("104", 178)] * 3, no, absent["bus"], [T["ask"], T["up"]], **bad)
    add("r05", [], wait, no, absent["sign"], [T["wait"], T["up"]], **bad)
    add("r06", [a, b], [("103", 60)] * 3, no, absent["cry"], [T["sad"], T["watch"]], **bad)
    add("r07", [a, b, c], [("watch", 5), ("watch", 60), ("watch", 60)], no, absent["sits"], [T["watch"], T["up"]], **bad)
    add("r08", [a, b, c], [("104", 178)] * 3, no, absent["door"], [T["sees"], T["ask"]], **bad)
    add("r11", [], [("101", 20), ("101", 100), ("101", 160)], a[1], T["ask"], [T["watch"], T["up"]])      # from here on the true sentence can be seen
    add("r12", [], wait, no, T["wait"], [T["watch"], T["up"]])
    add("r13", [a], [("102", 5), ("102", 60), ("102", 60)], b[1], T["watch"], [T["ask"], T["up"]])
    add("r14", [a, b], [("103", 0), ("103", 60), ("103", 60)], no, T["sad"], [T["watch"], absent["phone"]])
    add("r15", [a, b, c], up, no, T["up"], [T["watch"], T["ask"]])
    add("r16", [a], [("watch", 5), ("watch", 60), ("watch", 60)], no, T["watch"], [absent["bus"], T["up"]])
    add("r17", [], up, no, T["up"], [absent["coat"], T["wait"]])
    add("r18", [b], [("101", 20), ("101", 100), ("101", 100)], a[1], T["ask"], [absent["map"], T["up"]])
    add("r19", [b], [("104", 3), ("104", 30), ("104", 30)], no, T["up"], [absent["sits"], T["watch"]])
    add("r20", [], [("102", 5), ("102", 60), ("102", 60)], no, T["watch"], [absent["door"], T["ask"]])
    s.close()
    return out
