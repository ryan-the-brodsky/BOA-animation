#!/usr/bin/env python3
"""The gates that read movement out of joints (gates/jump, path, swing, busy), with faults planted by program into the takes of the example film: does each one find its own, gross and small, and does it let the
healthy ones pass? Then the cards of the questions (deed, row). About twenty seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import busy, deed, jump, moving, path, pops, row, swing
from material import Material

FILM, bad = HERE.parent / "assets" / "example-film", 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


class Fake:
    """Joints without drawings: a figure whose parts go where a formula sends them. All lengths in heads."""
    def __init__(self, rows, places, kind="gesture", posture=None, touch=None, turn=None):
        base = {"hips middle": (0, 0), "neck": (0, -2.4), "spine top": (0, -2), "skull on neck": (0, -2.9), "left shoulder": (.7, -2.2), "right shoulder": (-.7, -2.2), "left elbow": (.8, -1.1), "right elbow": (-.8, -1.1), "left wrist": (.8, 0),
                "right wrist": (-.8, 0), "left knee": (.3, 1.7), "right knee": (-.3, 1.7), "left ankle": (.3, 3.4), "right ankle": (-.3, 3.4), "left ball of foot": (.4, 3.6), "right ball of foot": (-.4, 3.6), "nose": (.3, -3)}
        D = []
        for i, r in enumerate(rows):
            j = {k: [100 * (v[0] + places.get(k, lambda i: (0, 0))(i)[0]), 100 * (v[1] + places.get(k, lambda i: (0, 0))(i)[1])] for k, v in base.items()}
            D.append({"joints": j, "face": {"points": {"nose tip": j["nose"]}, "turn": turn[i] if turn is not None else 0}})
        self.take = {"people": {"ann": {"rows": list(rows), "head": 100, "drawings": D}}, "posture": {"ann": posture} if posture else {}, "touch": {"ann": touch} if touch else {}}
        self.chart = {"who": "ann", "kind": kind}

    def said(self, gate):
        return " ".join(f[2] for t in moving.tracks(self.take).values() for f in gate.found(self.take, t, self.chart) if f[0] > 1)


def take(name):
    return moving.read(FILM / "takes" / f"{name}.json.gz"), json.loads((FILM / "charts" / f"{name}.json").read_text())


def said(t, c, *gates):
    return " ".join(f[2] for T in moving.tracks(t).values() for g in gates for f in g.found(t, T, c) if f[0] > 1)


def without(t, gone):
    """The take without some of its drawings: the ones before stay lying."""
    t = copy.deepcopy(t)
    for q in t["people"].values():
        keep = [i for i in range(len(q["rows"])) if i not in gone]
        q["rows"], q["drawings"] = [q["rows"][i] for i in keep], [q["drawings"][i] for i in keep]
    return t


def shifted(t, i, much, only=()):
    t = copy.deepcopy(t)
    q = next(iter(t["people"].values()))
    for k, v in q["drawings"][i]["joints"].items():
        if not only or k in only:
            q["drawings"][i]["joints"][k] = [v[0] + much * q["head"], v[1]]
    return t


print("Healthy takes of the example film")
for n in ("ann-takes-it-in", "ann-turns", "ben-looks-up", "ben-reads-watch"):
    ok(f"{n} passes", not said(*take(n), jump, path, swing), said(*take(n), jump, path, swing))
up, cu = take("ann-stands-up")
ok("ann-stands-up passes path and swing", not said(up, cu, path, swing), said(up, cu, path, swing))
ok("its left arm changes the side between picture 6 and 8, and jump says so", "left elbow jumps" in said(up, cu, jump) and "between picture 6 and 8" in said(up, cu, jump))

print("jump")
watch, cw = take("ben-reads-watch")
turns, ct = take("ann-turns")
ok("a drawing that is shifted by half a head", "whole body leaves" in said(shifted(watch, 7, .5), cw, jump))
ok("by a fifth of a head", "whole body leaves" in said(shifted(watch, 7, .2), cw, jump))
ok("a hand that is off by 0.4 heads on one drawing", "left hand leaves" in said(shifted(watch, 5, .4, ("left wrist",)), cw, jump))
ok("a head that is off by a quarter", "head leaves" in said(shifted(turns, 6, .25, ("skull on neck",)), ct, jump))
ok("four drawings left out of the way of a hand", "left hand jumps" in said(without(watch, range(5, 9)), cw, jump))
ok("two left out", "in between are missing" in said(without(watch, range(6, 8)), cw, jump))
ok("a smear that is meant is let through", "jumps" not in said(without(watch, range(5, 9)), {**cw, "drawings": [{"at": r, "smear": True} for r in range(60)]}, jump))

print("path")
E = lambda n: (lambda i: .5 - .5 * np.cos(np.pi * np.clip(i / n, 0, 1)))
soft, even, rows = E(10), lambda i: min(i / 10, 1), list(range(0, 40, 2))
arc = lambda f: lambda i: (1.6 * np.sin(1.2 * f(i)), -2 * f(i))
ok("a hand that starts and stops softly on a bow passes", not Fake(rows, {"left wrist": arc(soft)}).said(path), Fake(rows, {"left wrist": arc(soft)}).said(path))
ok("the same way at one speed", "slides at one speed" in Fake(rows, {"left wrist": arc(even)}).said(path))
ok("nearly at one speed", "slides at one speed" in Fake(rows, {"left wrist": arc(lambda i: .85 * even(i) + .15 * soft(i))}).said(path))
ok("along a ruler at one speed", "along a straight line" in Fake(rows, {"left wrist": lambda i: (0, -2 * even(i))}).said(path))
ok("the whole body pushed at one speed", "whole body slides" in Fake(rows, {k: lambda i: (1.5 * even(i), 0) for k in moving.Track(watch, "ben").world} | {"nose": lambda i: (1.5 * even(i), 0)}).said(path))
one = {"neck": lambda i: (.4 * soft(i), 0), "nose": lambda i: (.9 * soft(i), 0), "left wrist": arc(soft)}
late = {**one, "left wrist": arc(lambda i: soft(i - 3))}
ok("trunk, head and hand on one clock", "like one stiff piece" in Fake(rows, one).said(path))
ok("a hand that comes three drawings later passes", not Fake(rows, late).said(path), Fake(rows, late).said(path))
ok("a hand that trembles, by 0.12 heads", "trembles" in Fake(rows, {"left wrist": lambda i: (.06 * (-1) ** i, 0)}).said(path))
ok("by 0.03 heads", "trembles" in Fake(rows, {"left wrist": lambda i: (.015 * (-1) ** i, 0)}).said(path))
ok("breath passes", not Fake(rows, {"left wrist": lambda i: (0, .02 * np.sin(i / 3))}).said(path))

print("swing")


def walker(shoulders=16, arms=-1, slide=0.):
    """Two rounds of a walk to the right, one step in 12 pictures. shoulders: degrees to and fro. arms -1: against the legs."""
    rows = list(range(0, 60, 2))
    P, S, go = {}, {}, lambda i: 2.6 * i / 6
    for r in rows:
        w = 2 * np.pi * r / 24
        P[str(r)] = {"head": [0, 0, .7], "left hand": [.25, arms * .25 * np.sin(w), -.1], "right hand": [-.25, -arms * .25 * np.sin(w), -.1], "left foot": [.1, .35 * np.sin(w), -.85], "right foot": [-.1, -.35 * np.sin(w), -.85]}
        a = np.radians(shoulders / 2 * -np.sin(w))
        S[str(r)] = {"left shoulder": [.9 * np.cos(a), -4, .207 * np.sin(a)], "right shoulder": [-.9 * np.cos(a), -4, -.207 * np.sin(a)]}

    def foot(phase):
        def f(i):                                              # six drawings on the ground, six in the air
            n, k = divmod(i + phase, 12)
            x = 5.2 * n + (0 if k < 6 else 5.2 * (k - 6) / 6) - 2.6 * phase / 6
            return (1 - slide) * x + slide * go(i), 0
        return f
    body = {k: (lambda i: (go(i), 0)) for k in moving.Track(watch, "ben").world} | {"nose": lambda i: (go(i), 0), "left ball of foot": foot(0), "right ball of foot": foot(6)}
    return Fake(rows, body, "walk", P, S).said(swing)


ok("a healthy walk passes", not walker(), walker())
ok("an angry one, with broad shoulders", not walker(30), walker(30))
ok("shoulders that swivel by 90 degrees", "swivels" in walker(90))
ok("by 50", "swivels" in walker(50))
ok("arms that go with the legs", "do not swing against the legs" in walker(arms=1))
ok("feet that slide the whole way", "slide over the ground" in walker(slide=1.))
ok("feet that slide a fifth of it", "slide over the ground" in walker(slide=.2))
stands, cs = take("ben-reads-watch")
for much, word in (.5, "far"), (.2, "a hand's breadth too much"):
    t = copy.deepcopy(stands)
    for q in t["posture"]["ben"].values():
        for k in "left foot", "right foot":
            q[k] = [q[k][0], q[k][1] - much, q[k][2]]
    ok(f"a body whose weight is not over the feet, {word}", "beside the feet" in said(t, cs, swing))

print("busy")
work = Path(tempfile.mkdtemp(prefix="motion-"))
film = work / "film"
shutil.copytree(FILM, film, ignore=shutil.ignore_patterns("*.mp4", "out"))
M = Material(film)
ok("the example film passes", not any(r["weight"] for r in busy.look(M, M.pieces("shot")).values()))
T = json.loads((film / "film.json").read_text())
s = next(s for s in T["shots"] if s["shot"] == "102")
s["people"][0]["from"] = 48
s["people"].append({"who": "ann", "take": "ann-stands-up", "stands": [1200, 3802], "from": 40})
(film / "film.json").write_text(json.dumps(T))
M = Material(film)
r = busy.look(M, M.pieces("shot", ["102"]))["102"]
ok("two people move while one speaks", r["weight"] == 2, r)

print("the cards of the questions")
d = work / "cards"
d.mkdir()
D = deed.cards(M, M.pieces("take"), d)
ok("deed: every movement with a name has a card, a pose has none", {c["key"] for c in D} == {"ann-stands-up", "ann-turns", "ben-reads-watch"}, [c["key"] for c in D])
ok("the way of the hand gives a gesture its word", next(c for c in D if c["key"] == "ben-reads-watch")["choices"]["what"][0] == "lifts a hand")
ok("five different answers each", all(len(set(c["choices"]["what"])) == 5 for c in D))
R = row.cards(M, M.pieces("take"), d)
ok("row: cards for the takes that move", {c["piece"] for c in R} == {"ann-stands-up", "ann-turns", "ben-reads-watch"}, [c["key"] for c in R])
ok("every card is a file", all(Path(c["file"]).stat().st_size > 10000 for c in D + R))
ok("a person with two takes in one shot: both are pieces", {"ann-stands-up", "ann-takes-it-in"} <= {p.key for p in M.pieces("take", ["103"])})
ok("pops: looks where one take hands over to the next", 20 in pops.places(M, M.shot("103")) or 132 in pops.places(M, M.shot("103")), pops.places(M, M.shot("103")))
other = work / "other"
other.mkdir()
shutil.copy(next((FILM / "out").glob("*.mp4")), other / "film.mp4")
(other / "about.json").write_text(json.dumps({"title": "any film", "movie": "film.mp4"}))
O = Material(other)
F = pops.cards(O, O.pieces("shot"), d)
ok("pops: cards for a film of which there is only the file", len({c["shot"] for c in F}) == len(O.shots()) and all(Path(c["file"]).exists() for c in F), F)
shutil.rmtree(work)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
