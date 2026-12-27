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
import busy, deed, jump, moving, path, pops, pushed, row, swing, whatisthis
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
for n in ("ann-takes-it-in", "ann-turns", "ann-stands-up", "ben-looks-up", "ben-reads-watch"):
    ok(f"{n} passes", not said(*take(n), jump, path, swing), said(*take(n), jump, path, swing))

print("jump")
watch, cw = take("ben-reads-watch")
turns, ct = take("ann-turns")
ok("a drawing that is shifted by half a head", "whole body leaves" in said(shifted(watch, 7, .5), cw, jump))
ok("by a fifth of a head", "whole body leaves" in said(shifted(watch, 7, .2), cw, jump))
ok("a hand that is off by 0.4 heads on one drawing", "left hand leaves" in said(shifted(watch, 5, .4, ("left wrist",)), cw, jump))
ok("a head that is off by a quarter", "head leaves" in said(shifted(turns, 6, .25, ("skull on neck",)), ct, jump))
ok("four drawings left out of the way of a hand", "left hand jumps" in said(without(watch, range(5, 9)), cw, jump))
W = [np.array(q["joints"]["left wrist"], float) for q in watch["people"]["ben"]["drawings"]]
fast = max(range(1, len(W) - 3), key=lambda i: np.linalg.norm(W[i + 2] - W[i - 1]))      # where the hand goes farthest: an example that is drawn again goes otherwise
ok("two left out", "are missing" in said(without(watch, range(fast, fast + 2)), cw, jump), (fast, said(without(watch, range(fast, fast + 2)), cw, jump)))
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

print("a hand between two places")
sys.path.insert(0, str(Path(__file__).resolve().parent / "stage"))
import move, wardrobe
body = wardrobe.body_of(dict(body=dict(who="man")))


def bow(way):
    """How far the wrist goes aside of the straight way, and beyond its two ends, through the length of the way."""
    at = np.array([-.12, -.34, 1.24])
    hand = lambda q: {"to": [float(x) for x in q], "shape": "pinch", "elbow": "down"}
    m = move.Move(body, {"moves": {0: {"pose": "stand", "right hand": hand(at)}, 8: {"pose": "stand", "right hand": hand(at + way)}}})
    W = np.array([m.at(t).P["wrist.R"] for t in range(9)]) - m.at(0).P["wrist.R"]
    n = np.linalg.norm(W[-1])
    along = W @ (W[-1] / n)
    return np.linalg.norm(W - along[:, None] * W[-1] / n, axis=1).max() / n, max(-along.min(), along.max() - n) / n


for way in [-.05, 0, 0], [0, 0, .05], [-.12, 0, .05], [-.35, .05, .1]:
    aside, beyond = bow(np.array(way))
    ok(f"a way of {np.linalg.norm(way) * 100:.0f} cm bows by less than a third and does not swing back", .08 < aside < .33 and beyond < .13, (round(aside, 2), round(beyond, 2)))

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
import cv2, subprocess
was = {s["shot"]: s["print"] for s in O.shots()}
subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(other / "film.mp4"), "-c:v", "libx264", "-crf", "30", "-pix_fmt", "yuv420p", "-an", str(work / "again.mp4")], check=True)
shutil.copy(work / "again.mp4", other / "film.mp4")
ok("a film that was only coded anew: every shot is the same", {s["shot"]: s["print"] for s in Material(other).shots()} == was)
v = cv2.VideoCapture(str(work / "again.mp4"))
size = int(v.get(3)), int(v.get(4))
w_ = cv2.VideoWriter(str(work / "mended.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, size)
at = O.shots()[1]["first"] + 17
for k in range(int(v.get(7))):
    a = v.read()[1]
    if at <= k < at + 2:                                       # two pictures of the second shot are repaired, in one corner
        q = a[size[1] // 3:size[1] // 2, size[0] // 3:size[0] // 2]
        q[:] = 255 - q
    w_.write(a)
w_.release()
shutil.copy(work / "mended.mp4", other / "film.mp4")
now = {s["shot"]: s["print"] for s in Material(other).shots()}
ok("two repaired pictures of one shot: that shot is new, and no other", [k for k in was if now[k] != was[k]] == [O.shots()[1]["shot"]], [k for k in was if now[k] != was[k]])
shutil.copy(next((FILM / "out").glob("*.mp4")), other / "film.mp4")
O = Material(other)
F = pops.cards(O, O.pieces("shot"), d)
ok("pops: cards for a film of which there is only the file", len({c["shot"] for c in F}) == len(O.shots()) and all(Path(c["file"]).exists() for c in F), F)
T = json.loads((FILM / "film.json").read_text())
next(q for q in T["shots"] if q["shot"] == "104")["effects"] = [{"effect": "fire", "at": [1900, 1800], "size": 2.5}, {"effect": "smoke", "at": [90000, 1700]}]
(film / "film.json").write_text(json.dumps(T))
M = Material(film)
E = whatisthis.cards(M, M.pieces("shot"), d)
ok("whatisthis: the fire has a card and the program knows that it is one, the smoke outside of the picture has none", [(c["key"], c["choices"]["what"][c["right"]["what"]]) for c in E] == [("104-fire1", "fire, smoke, dust or steam")], [c["key"] for c in E])
F = whatisthis.cards(O, O.pieces("shot"), d)
ok("whatisthis: any film, every shot, and nobody claims to know the answer", len(F) == len(O.shots()) and not any(c["right"] for c in F))
print("pushed")
import cv2


def film_of(name, n, place):
    """A film of one shot in which one still drawing goes where place(f) says: shift, turn, size."""
    v = cv2.VideoCapture(str(other / "film.mp4"))
    v.set(cv2.CAP_PROP_POS_FRAMES, 60)
    a = v.read()[1]
    h, w = a.shape[:2]
    m, ground = np.zeros((h, w), np.uint8), a[:, ::-1]
    m[int(.12 * h):int(.9 * h), int(.62 * w):int(.76 * w)] = 255          # the man at the stop, laid over the same street in a mirror
    home = work / name
    home.mkdir()
    out = cv2.VideoWriter(str(home / "film.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (w, h))
    for f in range(n):
        x, turn, size = place(f // 2 * 2)
        T = cv2.getRotationMatrix2D((.7 * w, .5 * h), turn, size)
        T[0, 2] += x * w
        k = cv2.warpAffine(m, T, (w, h))[..., None] / 255.
        out.write((cv2.warpAffine(a, T, (w, h)) * k + ground * (1 - k)).astype(np.uint8))
    out.release()
    (home / "about.json").write_text(json.dumps({"title": name, "movie": "film.mp4"}))
    (home / "shots.csv").write_text(f"shot,first,stop,scene,who,says,what\n001,0,{n},,,,\n")
    return Material(home)


ok("the example film passes", not any(r["weight"] for r in pushed.look(O, O.pieces("shot")).values()))
for name, way in ("shaken to and fro", lambda f: (.09 * (-1) ** (f // 4) * .93 ** (f // 4), 0, 1)), ("pushed across", lambda f: (.014 * f - .55, 0, 1)), ("turned and enlarged", lambda f: (.013 * f - .5, 3 * f - 40, .8 + f / 120)):
    N = film_of(name.split()[0], 44, way)
    r = pushed.look(N, N.pieces("shot"))
    ok(f"one drawing that is {name}", r and r["001"]["weight"] == 1, r)
print("the questions for films of which there is only the file")
import contextlib, io
import cards, cutout, line, meal, moves, printed, shelf, silentlips, stillthere
s = O.shots()[1]["shot"]
for name, J in ("the first", {f"{s}_005": {"p1": {}}, f"{s}_100": {}}), ("the last", {f"{s}_005": {}, f"{s}_100": {"p1": {}}}), ("none", {f"{s}_005": {}, f"{s}_100": {}}):
    O._joints = J
    ok(f"moves: somebody is there on {name} of the pictures that were read", bool(moves.cards(O, O.pieces("shot", [s]), d)) == (name != "none"))
del O._joints
true, printed.unbent = printed.unbent, lambda M, want: [(s, 2, 10, 22, "something (30 % of the picture) goes 30 points to the right without bending", [400, 200, 900, 900])]
ok("cutout: the way counts, also when the size of the piece is the same number", len(cutout.cards(O, O.pieces("shot", [s]), d)) == 1)
printed.unbent = true
names = [q["shot"] for q in O.shots()]
two = stillthere.pairs(O, set(names))
ok("stillthere: a shot is laid beside an earlier one of the same street, never beside a later one, at most two times", two and all(names.index(a) < names.index(b) for a, b in two) and max(sum(b == n for _, b in two) for n in names) <= 2, two)
with contextlib.redirect_stdout(io.StringIO()):
    cards.make(other, ["only=stillthere"], M=O)
book, true, was = other / "out/line/ask/book.json", O._shot_print, {p.key: p.print for p in O.pieces("corner")}
B = json.loads(book.read_text())
for c in B["stillthere"].values():
    c["seen"] = [{"by": "test", "said": ["A", "A"]}]
book.write_text(json.dumps(B))
a = two[-1][0]
O._shot_print = lambda s: true(s) + "anew" * (s["shot"] == a)
ok("stillthere: when an earlier shot is drawn anew, those that lie beside it are asked again, and no others", {p.key for p in O.pieces("corner") if p.print != was[p.key]} == {a, *(b for x, b in two if x == a)}, two)
with contextlib.redirect_stdout(io.StringIO()):
    cards.make(other, ["only=stillthere"], M=O)
ok("stillthere: a card that looks the same as before keeps its answer", all(c["seen"] for c in json.loads(book.read_text())["stillthere"].values()))
O._shot_print = true
table, said = (other / "shots.csv").read_text(), io.StringIO()
with contextlib.redirect_stdout(said):
    none = silentlips.cards(O, O.pieces("said"), d)
ok("silentlips: a shot list without words, no cards and one sentence why", not none and said.getvalue().count("asks nothing") == 1, said.getvalue())
head, *rows = table.splitlines()
(other / "shots.csv").write_text("\n".join([head, *(",".join([*r.split(",")[:5], "ann: Then I walk.", *r.split(",")[6:]]) for r in rows[:-1]), rows[-1]]) + "\n")
N = Material(other)
ok("silentlips: with words it asks about the shot without any, and all its pieces are open again", {c["piece"] for c in silentlips.cards(N, N.pieces("said"), d)} == {rows[-1].split(",")[0]} and not {p.print for p in O.pieces("said")} & {p.print for p in N.pieces("said")})
(other / "shots.csv").write_text(table)
with contextlib.redirect_stdout(io.StringIO()):
    cards.make(other)
    asked = set(json.loads((other / "out/line/ask/book.json").read_text()))
    cards.make(other, ["only=whyseen"])
ok("cards.py make asks a film from elsewhere no question for films of this skill, unless somebody names it", "moves" in asked and not asked & {"whyseen", "why", "doing"} and "whyseen" in json.loads((other / "out/line/ask/book.json").read_text()), asked)
print("the exams of the questions about tables, cups, lips and what is still there")
for g in shelf, meal, silentlips, stillthere:
    (work / g.__name__).mkdir()
    C = g.planted(work / g.__name__)
    names = [Path(c["file"]).name for c, _ in C]
    ok(f"{g.__name__}: 8 faults or more, 10 healthy cards or more, and no name of a file gives the answer away", sum(bool(t) for _, t in C) >= 8 and sum(not t for _, t in C) >= 10 and len(set(names)) == len(C) and all(n.rsplit("-", 1)[1][:-4].isdigit() for n in names), names)
for name, fn in ("cards.py list", cards.show), ("line.py list", line.names):
    with contextlib.redirect_stdout(io.StringIO()) as said:
        fn()
    said = {x.split()[0]: x for x in said.getvalue().splitlines() if x.strip()}
    ok(f"{name} says which questions need a film of this skill and which are only for others", all(k in said[n] for n, k in (("seam", "own films only"), ("deed", "own films only"), ("moves", "foreign films only"))) and "films only" not in said["pops"], [said[n] for n in ("seam", "deed", "moves", "pops")])
shutil.rmtree(work)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
