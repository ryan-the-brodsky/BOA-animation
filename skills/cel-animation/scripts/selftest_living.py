#!/usr/bin/env python3
"""The ruler for living movement (living.py), its gate, the cards of its question and the maker's own chest: faults planted by program into the takes of the example film. Does it find each of them, and does it let the healthy ones pass?
Under a minute, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import gzip
import io
import contextlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import cards
import chart
import living as L
from material import Material

FILM, bad = HERE.parent / "assets" / "example-film", 0
TRUNK = ("neck", "skull on neck", "spine top", "spine middle", "spine bottom", "left shoulder", "right shoulder", "left collar bone", "right collar bone", "hips middle", "left hip", "right hip")


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


def take(name):
    return json.loads(gzip.open(FILM / "takes" / f"{name}.json.gz").read())


def moved(t, how, only=TRUNK):
    """The take with every one of these joints moved: how(picture, drawing number, joint, place in arms) -> place in arms"""
    t = copy.deepcopy(t)
    for w, p in t["people"].items():
        arm = L.of_take(t, w)[1]
        for i, (r, d) in enumerate(zip(p["rows"], p["drawings"])):
            for k in d["joints"] if only is None else only:
                d["joints"][k] = [v * arm for v in how(r, i, k, np.array(d["joints"][k], float) / arm)]
    return t


def says(t, lift=()):
    return {w: L.judge([(0, *L.of_take(t, w))], lift=lift, alone=True) for w in t["people"]}


def there(n, much=.06, last=38):
    """A way with so many changes of direction, to the side, evenly spread over the take."""
    return lambda r: much * (1 - 2 * abs((r / last * (n + 1)) % 2 - 1)) / 2


print("the parts for your own code")
step = np.r_[np.zeros(1), np.ones(60)]
x = L.spring(step, share=1.)
first = int(np.argmax(x >= 1))
ok("a chest whose hand jumps is there after about nine pictures, a little too far, and comes to rest", 8 <= first <= 11 and 1.02 < x.max() < 1.15 and abs(x[-1] - 1) < .01, (first, x.max(), x[-1]))
hand = np.r_[np.zeros(4), .5 - .5 * np.cos(np.pi * np.arange(15) / 14), np.ones(30)]
x = L.spring(np.stack([hand * 60, hand * -20], 1))
ok("the chest goes 13 percent of the way of the hand, also when that is a place", abs(x[-1][0] - 7.8) < .1 and abs(x[-1][1] + 2.6) < .1, x[-1])
ok("and is furthest some pictures after the hand has stopped", 3 <= int(x[:, 0].argmax()) - 18 <= 14, int(x[:, 0].argmax()) - 18)
zig = [0, 1, -1, 1, 0, 10, 9, 10, 20, 19.5, 20, 4]
y = L.calm(zig, [0, 4, 8, 12, 16, 24, 28, 32, 48, 52, 56, 80])
ok("calm: small changes of direction go, the large way there and back stays, and so do both ends", len(L.turns(y, .3)) == 1 and max(y) > 19 and y[0] == 0 and y[-1] == 4, y)
ok("calm: a way without any keeps every number", L.calm([0, 1, 5, 9, 10]) == [0, 1, 5, 9, 10], L.calm([0, 1, 5, 9, 10]))
ok("budget: the largest gesture of three seconds, and one far away", L.budget([(0, 30), (24, 80), (60, 40), (200, 20)]) == [False, True, False, True], L.budget([(0, 30), (24, 80), (60, 40), (200, 20)]))
ok("turns: the pictures on which a way turns round", L.turns([0, 3, 6, 3, 0, 3, 6, 5.5, 6], 2) == [2, 4], L.turns([0, 3, 6, 3, 0, 3, 6, 5.5, 6], 2))

print("the takes of the example film")
for n in ("ann-takes-it-in", "ann-turns", "ann-stands-up", "ben-looks-up", "ben-reads-watch"):
    r = says(take(n))
    ok(f"{n} passes", not any(q["is"] for q in r.values()), r)
watch = take("ben-reads-watch")
g = L.measure(*L.of_take(watch, "ben"))["gestures"]
f = np.arange(240)
ok("without_reason: a slow drift through ten seconds is found", L.without_reason(.02 * np.sin(f / 30), []) != [] and sum(z - a for a, z in L.without_reason(.02 * np.sin(f / 30), [])) > 120, L.without_reason(.02 * np.sin(f / 30), []))
soft = lambda a, z: (lambda u: u * u * (3 - 2 * u))(np.clip((f - a) / (z - a), 0, 1))
lean = .03 * soft(60, 84) * (1 - soft(130, 160))
ok("without_reason: he leans in with a sentence and back after it: that has a reason", L.without_reason(lean, [(60, 90), (130, 150)]) == [], L.without_reason(lean, [(60, 90), (130, 150)]))
ok("without_reason: the same lean, and nothing is said the second time", len(L.without_reason(lean, [(60, 90)])) == 1 and 125 <= L.without_reason(lean, [(60, 90)])[0][0] <= 140, L.without_reason(lean, [(60, 90)]))
ok("the hand that goes to the watch is a gesture", len(g) == 1 and g[0]["hand"] == "left", g)
stop = g[0]["stop"]
rows = np.array(watch["people"]["ben"]["rows"])
still = {k: np.array(v, float) for k, v in watch["people"]["ben"]["drawings"][0]["joints"].items()}
last = watch["people"]["ben"]["drawings"][int(np.searchsorted(rows, stop, "right")) - 1]["joints"]
arm = L.of_take(watch, "ben")[1]

print("planted")
r = says(moved(watch, lambda r, i, k, v: still[k] / arm))["ben"]
ok("a frozen trunk under an arm that works: too little", r["is"] == -1 and "everything with it" in r["why"], r)
r = says(moved(watch, lambda r, i, k, v: v if r <= stop else np.array(last[k], float) / arm, None))["ben"]
ok("everything stops in one picture: too little", r["is"] == -1, r)
r = says(moved(watch, lambda r, i, k, v: v + [0, there(6)(r)], ("left shoulder", "right shoulder")))["ben"]
ok("shoulders up and down: too much", r["is"] == 1 and "turns round 6 times" in r["why"], r)
for n, is_ in (3, 0), (4, 0), (5, 1):
    r = says(moved(watch, lambda r, i, k, v: v + [there(n)(r), 0], None))["ben"]
    ok(f"{n} changes of direction within three seconds: {L.WORDS[is_]}", r["is"] == is_ and r["numbers"]["turns"] == n, r)
r = says(moved(watch, lambda r, i, k, v: v + [there(12, .015)(r), 0], None))["ben"]
r = says(moved(watch, lambda r, i, k, v: v + [.05 * r, there(8, .1)(r)], None))["ben"]
ok("somebody who goes along rocks with every step: not counted", not r["is"] and r["numbers"]["turns"] == 0, r)
r = says(moved(watch, lambda r, i, k, v: v + [.8 * min(1, r / 14), there(7, .1)(r) * (r > 14)], None))["ben"]
ok("one step aside is no licence for the rest", r["numbers"]["turns"] >= 2, r)
ok("a line that trembles by less than a hundredth of an arm is no change of direction", not r["is"], r)
P = {str(t): {"joints in the room": {"neck": [0, 0, 1.45], "hips middle": [0, 0, .95], **{f"{s} {k}": [x, 0, z] for s, x in (("left", .18), ("right", -.18)) for k, z in (("shoulder", 1.40 + up), ("elbow", 1.12 + up), ("wrist", .87 + up))}}} for t, up in ((0, 0), (12, .07), (24, .01))}
lift = L.lifts({"notes": {"poses": {"ben": P}}}, "ben")
r = says(watch, lift)["ben"]
ok("a shoulder that goes up by 7 cm while its arm hangs: too much, with its picture", r["is"] == 1 and "on picture 12" in r["why"] and "shrug" in r["do"], r)

print("a table of joints")
work = Path(tempfile.mkdtemp(prefix="living-"))
J, arm = L.of_take(moved(watch, lambda r, i, k, v: v + [there(5, .1)(r), 0], None), "ben")
table = lambda f, every, who: (work / f).write_text("frame,person," + ",".join(f"{k}_x,{k}_y" for k in J) + "\n" + "".join(f"{t},{who}," + ",".join("," if k == "root" and t % 2 else f"{v[t][0]:.1f},{v[t][1]:.1f}" for k, v in J.items()) + "\n" for t in range(0, len(J["ls"]), every)))
table("a.csv", 1, "0"), table("b.csv", 3, "ben")
A, B = L.of_table(work / "a.csv"), L.of_table(work / "b.csv")
ok("somebody without a name is found as one person, and called by the place", len(A) == 1 and A[0][0].startswith("somebody at"), [a[:2] for a in A])
ok("marks on every third picture, with a name and some empty cells, say the same", len(B) == 1 and B[0][0] == "ben" and len(L.measure(B[0][2], B[0][3])["turns"]) == len(L.measure(A[0][2], A[0][3])["turns"]) == 5, [len(L.measure(q[2], q[3])["turns"]) for q in A + B])
with contextlib.redirect_stdout(io.StringIO()) as out:
    code = L.main([str(work / "a.csv")])
ok("the command says LOOK, too much, and what to change", code == 1 and "too much" in out.getvalue() and '"windup"' in out.getvalue(), out.getvalue())
calm = L.of_take(moved(watch, lambda r, i, k, v: v + [there(2, .1)(r), 0], None), "ben")[0]


def two(f, gone=lambda t: False, only=tuple(calm)):
    """A calm one on the left, beside him one who shimmies, numbered anew in every picture as a joint finder does it. gone: the pictures on which it does not see the left one."""
    row = lambda v, t, x: ",".join(f"{v[k][t][0] + x:.1f},{v[k][t][1]:.1f}" if k in only else "," for k in calm)
    L_ = ["frame,person," + ",".join(f"{k}_x,{k}_y" for k in calm)]
    for t in range(len(calm["ls"])):
        L_ += [f"{t},{n},{q}" for n, q in enumerate(([] if gone(t) else [row(calm, t, 0)]) + [row(J, t, 1.1 * arm)])]
    (work / f).write_text("\n".join(L_) + "\n")
    return sorted(L.of_table(work / f), key=lambda q: q[2]["ls"][0][0])


reads = lambda q: {k: v for k, v in L.judge([q[1:]])["numbers"].items() if k in ("turns", "gestures", "seconds")}
whole, gaps, half = two("two.csv"), two("gaps.csv", lambda t: t % 10 == 9), two("half.csv", lambda t: 14 <= t < 24)
ok("two people beside each other: each has the own numbers", len(whole) == 2 and [reads(q)["turns"] for q in whole] == [2, 5], [reads(q) for q in whole])
ok("the left one is not found on every tenth picture: the same numbers, never those of the neighbour", len(gaps) == 2 and [reads(q) for q in gaps] == [reads(q) for q in whole], [reads(q) for q in gaps])
ok("nor on ten pictures in a row", len(half) == 2 and reads(half[0])["turns"] <= 2 and reads(half[1]) == reads(whole[1]), [reads(q) for q in half])
blind = two("blind.csv", only=("ls", "rs", "root"))
said = [L.line(q[0], L.judge([q[1:]])) for q in blind]
ok("nobody has seen an elbow or a wrist: cannot be measured, and no number", len(said) == 2 and all("cannot be measured" in x and "turns" not in x for x in said), said)
with contextlib.redirect_stdout(io.StringIO()) as out:
    code = L.main([str(work / "blind.csv")])
ok("and the command does not call that OK", code == 1 and out.getvalue().splitlines()[-2].startswith("LOOK 0 too little, 0 too much, 0 like people, 2 cannot be measured"), out.getvalue())
(work / "c.csv").write_text("frame,x\n1,2\n")
try:
    L.of_table(work / "c.csv")
    ok("a table without shoulders is refused", False)
except L.Wrong as e:
    ok("a table without shoulders is refused", "ls_x" in str(e))

if L.finder() is None:
    print("  (no joint finder on this computer: films without joints cannot be read, and are not tested)")
else:
    R, M = L.of_movie(next((FILM / "out").glob("*.mp4")), 168, 311, ()), Material(FILM)
    n = M.people("102", 60)["ben"]["joints"]["neck"]
    ok("a printed film: the joint finder sees the one man of shot 102, and where he is", len(R) == 1 and np.hypot(*((R[0][2]["ls"][60] + R[0][2]["rs"][60] - n["left shoulder"] - np.array(n["right shoulder"])) / 2)) < 150, [(w, J["ls"][60], J["rs"][60]) for w, _, J, _ in R])
    ok("he is like people, or one never sees his arm", not L.judge([q[1:] for q in R])["is"])

print("the gate and the cards of its question")
film = work / "film"
shutil.copytree(FILM, film, ignore=shutil.ignore_patterns("*.mp4", "out"))
gate, ask = cards.program("beside_people"), cards.program("whatmoves")
M = Material(film)
r = gate.look(M, M.pieces("shot"))
ok("the example film passes", len(r) == 4 and not any(q["weight"] for q in r.values()), r)
ok("nobody in it goes to and fro, so nobody is asked why", not ask.cards(M, M.pieces("person"), work), "")
shake = moved(watch, lambda r, i, k, v: v + [there(6, .1)(r), 0], None)
with gzip.open(film / "takes" / "ben-reads-watch.json.gz", "wt") as f:
    json.dump(shake, f)
M = Material(film)
r = gate.look(M, M.pieces("shot"))
ok("somebody who shimmies in one shot: a fault there, with the picture of the shot, and nowhere else", [k for k, q in r.items() if q["weight"]] == ["102"] and "turns round" in r["102"]["say"], r)
C = ask.cards(M, M.pieces("person"), work)
ok("and a card with the words that are spoken meanwhile", {c["piece"] for c in C} == {"102-ben"} and C[0]["say"].startswith("the words meanwhile") and Path(C[0]["file"]).stat().st_size > 10000, C)
T = json.loads((film / "film.json").read_text())
next(s for s in T["shots"] if s["shot"] == "102")["meant"] = {"living": "he shakes with cold and says so"}
(film / "film.json").write_text(json.dumps(T))
M = Material(film)
r = gate.look(M, M.pieces("shot", ["102"]))["102"]
ok("a reason in the storyboard lets it through and stays in the numbers", not r["weight"] and "cold" in r["numbers"]["ben"].get("meant", ""), r)
(film / "film.json").write_text((FILM / "film.json").read_text())
c = json.loads((film / "charts" / "ben-reads-watch.json").read_text())
(film / "charts" / "ben-reads-watch.json").write_text(json.dumps({**c, "without": {"living": "he shakes with cold and says so"}}))
M = Material(film)
ok("so does one in the chart", not gate.look(M, M.pieces("shot", ["102"]))["102"]["weight"])
E = ask._plan()
ok("the exam of the question: eight faults or more, ten healthy ones or more", sum(bool(q[0]) for q in E.values()) >= 8 and sum(not q[0] for q in E.values()) >= 10)

print("the maker")
ups = lambda c: ([r["at"] for r in c["drawings"] if r["is"] == "windup"], [r["at"] for r in c["drawings"] if r["is"] == "over" and r["share"] > 1.05])
c = chart.new("gesture+12+gesture", "ben")
ok("two gestures close together: the second one comes without a wind-up and hardly goes too far", list(map(len, ups(c))) == [1, 1] and "windup" in c["without"], ups(c))
c = chart.new("gesture+48+gesture", "ben")
ok("three seconds apart both have the whole spring", list(map(len, ups(c))) == [2, 2] and "windup" not in c.get("without", {}), ups(c))
shutil.copy(FILM / "charts" / "ben-reads-watch.json", film / "charts" / "ben-reads-watch.json")


def bodies(d):
    """The way of the chest and of the left hand, seen from where they were, in metres, picture by picture."""
    P = d["got"][d["names"][0]]
    at = sorted(P)
    way = lambda f: np.interp(np.arange(at[-1] + 1), at, [float(np.linalg.norm(f(P[t]) - f(P[at[0]]))) for t in at])
    return way(lambda p: p.P["upperarm02.L"] + p.P["upperarm02.R"]), way(lambda p: p.P["wrist.L"])


with contextlib.redirect_stdout(io.StringIO()):
    chest, hand = chart.make(film / "charts" / "ben-reads-watch.json", quick=True, whole_way=bodies)
there_ = lambda x: int(np.argmax(x >= .97 * x.max()))
ok("the chest goes on when the hand is there: it arrives 3 to 14 pictures after it", 3 <= there_(chest) - there_(hand) <= 14, (there_(chest), there_(hand)))
c, w = chart.new("gesture+24+gesture", "ben"), json.loads((FILM / "charts" / "ben-reads-watch.json").read_text())["drawings"]
c["drawings"][0]["pose"], ends = w[0]["pose"], [r for r in c["drawings"] if r["is"] == "rest"]
ends[0]["pose"], ends[1]["pose"] = w[-1]["pose"], w[0]["pose"]
(film / "charts" / "twice.json").write_text(json.dumps(c))
with contextlib.redirect_stdout(io.StringIO()):
    drawn = chart.make(film / "charts" / "twice.json", quick=True, whole_way=lambda d: d["union"])
ok("in a rest between two gestures there are drawings too, until the chest is there", sum(ends[0]["at"] < t <= ends[0]["at"] + 10 for t in drawn) >= 3, (ends[0]["at"], drawn))
shutil.rmtree(work)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
