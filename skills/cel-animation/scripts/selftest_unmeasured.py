#!/usr/bin/env python3
"""What nobody has measured does not pass: a person drawn flat, a neck from behind, a hand without a name, somebody the table does not know, a body that moves without a reason, a cut to the same people. Some minutes, no checkers, no tokens."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import copy
import gzip
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
work = Path(tempfile.mkdtemp(prefix="unmeasured-"))
os.environ.update(STAGE_LINE=str(work / "queue"), STAGE_LOAD="0")
import numpy as np

import board, books, cards, gradedhands, line, swarm, undeclared, unmeasured, unnamed, unruled
from material import Material

bad = 0
EXAMPLE = HERE.parent / "assets" / "example-film"
ALL = list(swarm.PARTS)
ASKED = ("unmeasured", "undeclared", "gradedhands")


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""), flush=True)


def put(f, v):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(v), encoding="utf-8")


def film(name, **about):
    d = work / name
    shutil.copytree(EXAMPLE, d, ignore=shutil.ignore_patterns("out"))
    a = json.loads((d / "about.json").read_text(encoding="utf-8"))
    put(d / "about.json", {**a, "mode": "normal", "begun": "2026-12-28", **about})
    return d


# somebody drawn flat by a file of the film, from behind: a neck much too long, and four equal fingers that no c.hand names
FLAT = '''import skia as sk
def draw(c, state):
    def P(x0, y0, x1, y1, col):
        p = sk.Path(); p.addRect(sk.Rect.MakeLTRB(x0, y0, x1, y1)); c.drawPath(p, sk.Paint(Color=col, AntiAlias=True))
    c.head((0, 0), (0, 200))
    P(-150, 420, 150, 1500, 0xff4f6d68); P(-45, 150, 45, 430, 0xffe6b48f); P(-80, 0, 80, 200, 0xff5a3524)
    for name, s in (("left", 1), ("right", -1)):
        with c.arm(name, (s * 190, 440), (s * 190, 680), (s * 190, 900)): P(s * 190 - 40, 440, s * 190 + 40, 900, 0xff4f6d68)
        for i in range(4): P(s * 190 - 60 + 31 * i, 900, s * 190 - 31 + 31 * i, 1080, 0xffe6b48f)
'''

print("Who was asked about nothing")
d = film("flat")
(d / "people").mkdir(exist_ok=True)
(d / "people" / "cem.py").write_text(FLAT, encoding="utf-8")
shutil.rmtree(d / "boards")
put(d / "film.json", {"title": "flat", "shots": [dict(shot="101", place="stop_ben", frames=48, camera=[1790, 818, 2900], people=[dict(who="cem", at=[1790, 330], size=170)]), dict(shot="102", place="stop_ben", frames=24, camera=[1790, 818, 2900], people=[])]})
M = Material(d)
P = {p.key: p for p in M.pieces("person")}
F = {k: f for k, f in cards.forms().items() if k in ASKED}
ok("somebody drawn flat: neck, arms and hands, all of it", sorted(unmeasured.parts(M, P["101-cem"])) == sorted(ALL), unmeasured.parts(M, P["101-cem"]))
ok("before the checkers of arms have been there nobody asks", unmeasured.waits(M, P["101-cem"]))


blind = False                                                  # takes the bad one of the two known hands for the good one
letters = {}                                                   # question -> what the checkers answer, the same letters for every card. Whoever is not in it gets no answer


def answered(home, *_, **__):
    """Stands for the checkers: fills every open page. Whoever is asked again says that it is so"""
    home = Path(home)
    book = {c["id"]: n for n, q in (line.read(home / "book.json") or {}).items() for c in q.values()}
    for f in sorted((home / "tasks").glob("*.md")) if letters else ():
        if not (home / "answers" / f"{f.stem}.json").exists():
            t = f.read_text(encoding="utf-8")
            two = (line.read(home / "known.json") or {}).get(f.stem, {})      # the two hands of this page about which it is known how they are
            put(home / "answers" / f"{f.stem}.json", {**{i: ["four", 9 if good != blind else 1] for i, good in two.items()}, **{i: ["it is so", "A"] if f.stem.startswith("claims-") else ["something", *letters[n]] for i, n in book.items() if f"- {i}" in t and n in letters}})
    return 0


swarm.run = answered


def round_():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        line.main(["round", str(d), "tokens=900000", "only=swarm,unruled," + ",".join(ASKED), "by=drawing"])
    return out.getvalue()


said = round_()
S = line.read(M.out / "gates" / "swarm.json") or {}
ok("a film in which everybody is drawn flat does not stop the round", (S.get("101-cem") or {}).get("open") is False, (S, said[-800:]))
ok("then the question may be asked", not unmeasured.waits(Material(d), P["101-cem"]))
C = unmeasured.cards(M, [P["101-cem"]], work)
ok("one card of a pose that is held, and it is about neck, collar and arms", len(C) == 1 and "weights" not in C[0] and Path(C[0]["file"]).exists(), C)
T, G = line.table()


def standing():
    M = Material(d)
    line.refresh(M, G)
    _, faults, open_ = line.standing(M, T, {n: G[n] for n in (*ASKED, "unruled")})
    return {(n, k) for w, n, k, r in faults }, {(n, k) for n, k, _ in open_}


O = standing()[1]
H = gradedhands.cards(M, [P["101-cem"]], work)
ok("each hand is a card of its own, because c.arm says where it is", sorted(c["key"].split("-")[2] for c in H) == ["left", "right"] and all(Path(c["file"]).exists() for c in H), [c["key"] for c in H])
ok("without an answer the hands are open too", ("gradedhands", "101-cem") in standing()[1])
ok("without an answer the person is open, so the shot does not pass", ("unmeasured", "101-cem") in O, O)
ok("a shot that names nobody is open until somebody has looked", ("undeclared", "102") in O and ("undeclared", "101") not in O, O)


letters.update(unmeasured="CAD", undeclared="A", gradedhands=[9])      # neck too long, collar fine, an arm too long
blind = True
round_()
ok("whoever misjudges the two known hands is not believed about the others", ("gradedhands", "101-cem") in standing()[1], standing())
blind = False
round_()
round_()
bad_, O = standing()
ok("a neck that is too long is named, and wants an answer before the shot passes (a question nobody has measured yet gives a remark, no order)", ("unmeasured", "101-cem") in bad_ and not O, (bad_, O))
ok("two hands with 9 of 10 pass", ("gradedhands", "101-cem") not in bad_, bad_)


def graded(n, key="101-cem"):
    """The same two hands with another grade, without another round"""
    f = M.out / "ask" / "book.json"
    B = line.read(f)
    for c in B["gradedhands"].values():
        c["seen"] = [{"by": "x", "sees": "four, tubes", "said": [cards.marked(cards.forms()["gradedhands"]["ask"][0], n)]}]
    put(f, B)
    N = Material(d)
    line.enter(N, G, ["gradedhands"], ["101"])
    return (line.read(M.out / "gates" / "gradedhands.json") or {})[key]


def waiting():
    N = Material(d)
    line.refresh(N, G)
    return {(n, k) for _, n, k, _ in line.unanswered(line.standing(N, T, {n: G[n] for n in (*ASKED, "unruled")})[1])}


B = line.read(M.out / "ask" / "book.json")
kept_ = copy.deepcopy(B)
for c in B["unmeasured"].values():
    c.update(seen=[{"by": "x", "sees": "fine", "said": ["A", "A", "A"]}], doubt=False)
put(M.out / "ask" / "book.json", B)
line.enter(Material(d), G, ["unmeasured"], ["101"])
neck_fine = ("unruled", "101-cem") in waiting() and ("unmeasured", "101-cem") not in waiting()
put(M.out / "ask" / "book.json", kept_)
line.enter(Material(d), G, ["unmeasured"], ["101"])
R = {n: graded(n) for n in ("0", "4", "4.5", "5", "6", "7", "8", "10", "none", "eleven")}
ok("4 and less is refused at once, without a second look or a judge", [R[n]["weight"] for n in ("0", "4", "4.5")] == [2, 2, 2], R["4"])
ok("5, 6 and 7 are open until somebody has answered in words", [R[n]["weight"] for n in ("5", "6", "7")] == [1, 1, 1], R["7"])
ok("8 and more pass", [R[n]["weight"] for n in ("8", "10")] == [0, 0], R["8"])
ok("\"none\", where the drawing says that there is a hand, does not pass by itself", R["none"]["weight"] == 1, R["none"])
ok("a grade that is none passes nothing", R["eleven"].get("open") or R["eleven"]["weight"] > 0, R["eleven"])


def verdict(*W):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            line.verdict(d, list(W))
        return ""
    except line.Wrong as e:
        return str(e)


hand = sorted(graded("3")["parts"])
ok("nobody lets a 3 pass with words", "drawn anew" in verdict("gradedhands", hand[0], "small", "it is only a small hand"))
graded("7")
for n in "gradedhands", "unmeasured", "unruled":
    ok(f"{n}: no answer for all at once", "no answer for all" in verdict(n, "*", "small", "we have looked at them all"))
    ok(f"{n}: \"ok\" is no reason", "words of its own" in verdict(n, "101-cem", "small", "ok"))
ok("two hands with 7: one sentence for both is refused", "one sentence for each hand" in verdict("gradedhands", "101-cem", "small", "the thumbs are short but sound"))


def hints():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        line.hints(d)
    return out.getvalue(), (M.out / "hints.csv").read_text(encoding="utf-8")


said, rows = hints()
ok("the list has a row for each hand and one for the neck, and both kinds stand on a sheet", all(f"gradedhands,{h}," in rows for h in hand) and "unruled,101-cem," in rows and all((M.out / "sheets" / f"{n}-1.jpg").exists() for n in ("gradedhands", "unruled")), (said, rows))
ok("the sentence for the first hand is taken", verdict("gradedhands", hand[0], "small", "the thumb is short but it holds the cup") == "")
ok("one hand answered, the other not: the person is still open", ("gradedhands", "101-cem") in waiting(), waiting())
ok("only the other hand is still in the list", f"gradedhands,{hand[0]}," not in (r := hints()[1]) and f"gradedhands,{hand[1]}," in r, r)
ok("the words of the first hand do not count for the second", "the same words" in verdict("gradedhands", hand[1], "small", "The thumb is short  but it holds the cup"))
ok("both answered: the hands pass", verdict("gradedhands", hand[1], "small", "little finger straight, and he only stands there") == "" and ("gradedhands", "101-cem") not in waiting(), waiting())

ok("a checker who calls the neck fine does not let it pass", neck_fine, neck_fine)
ok("a sentence of the one who leads lets it pass", verdict("unruled", "101-cem", "small", "long, but she stretches to see the clock") == "" and ("unruled", "101-cem") not in waiting(), waiting())
f = d / "people" / "cem.py"
f.write_text(FLAT.replace("-45, 150, 45, 430", "-52, 150, 52, 430"), encoding="utf-8")
N = Material(d)
line.one(d, "unruled", [])
now = (line.heard(N, "unruled", G["unruled"]).get("101-cem") or {})
ok("a film without files of its own in people/ keeps every fingerprint", Material(film("plain"))._own_drawings(Material(work / "plain").shot("102")) == [])
ok("the neck is drawn anew: the old sentence is gone, and it waits again", "answered" not in now and (now.get("open") or now.get("weight") == 1) and N.pieces("person")[0].print != P["101-cem"].print, now)
f.write_text(FLAT, encoding="utf-8")
two = work / "two.csv"
two.write_text("gate,key,verdict,why\nunmeasured,a,small,she looks fine to me\nunmeasured,b,small,She looks  fine to me\n", encoding="utf-8")
kept, Q = (line.pieces, line.results, line.mark), []
for k in "ab":
    Q.append(copy.copy(P["101-cem"]))
    Q[-1].key = k
line.pieces, line.results, line.mark = lambda *_: Q, lambda *_: {k: {"print": "p", "weight": 1, "say": "s"} for k in "ab"}, lambda *_: "p"
ok("a table with the same words for two people is no answer", "the same words" in verdict(str(two)))
line.pieces, line.results, line.mark = kept
near = copy.deepcopy(M.__dict__["_spots"]["101"])
for at in M.__dict__["_spots"]["101"]["cem"]:
    for f, (b, (p, _), h) in at.items():
        at[f] = b, (p, 60), h                                  # a head of 60 points: the hand has 45
C = gradedhands.cards(M, [P["101-cem"]], work)
M.__dict__["_spots"]["101"] = near
ok("a small hand with a low grade is not refused and does not pass: somebody looks at the picture itself", C and all(c["weights"]["hand"][:8] == [1] * 8 and "small in the film" in c["says"]["hand"][3] for c in C), [c.get("weights") for c in C])
ok("neither question ever rests", all(f.get("never rests") for f in F.values()))
ok("\"cannot tell\" is never fine", all(a[1] == 1 for f in F.values() for q in f["ask"] for a in q["answers"] if a[0] == "cannot tell"))

print("What the checkers of arms leave out")
s = work / "swarm"
one = {"hair_top": [100, 10], "chin": [100, 60], "left": {"shoulder": [130, 90], "elbow": [150, 140], "wrist": [150, 190], "tips": [150, 210]}, "right": None}
real, swarm.rows = swarm.rows, lambda d: [{"picture": "101_010", "person": "ann"}]
left = lambda shot="101": swarm.unmeasured(s, shot, "ann")
put(s / "joints.json", {"101_010": {"ann": one}})
ok("all of it is known: nothing is left", left() == [], left())
ok("a shot of which no picture was chosen: all of it", left("102") == ALL, left("102"))
put(s / "joints.json", {"101_010": {"ann": {**one, "chin": None, "left": {**one["left"], "wrist": None, "tips": None}}}})
ok("from behind, without a chin, and an arm without a wrist: neck and hand", left() == ["neck", "left hand"], left())
put(s / "joints.json", {"101_010": {"ann": {**one, "chin": None, "neck": None}}})
ok("\"neck\": null says that it is not in the picture", left() == [], left())
put(s / "joints.json", {"101_010": {"ann": one}})
A = swarm.FORM["hand"]["ask"]
put(s / "asked.json", [{"kind": "hand", "side": "left", "person": "ann", "picture": "101_010", "also": [], "key": "x", "pages": ["p1"]}])
put(s / "answers" / "p1.json", {"x-hand": ["dark", *(next((chr(65 + i) for i, a in enumerate(q["answers"]) if a[0] == "cannot tell"), "A") for q in A)]})
ok("a checker who can tell nothing about a hand has not seen it", left() == ["left hand"], left())
put(s / "answers" / "p1.json", {"x-hand": ["fine", *("A" for _ in A)]})
ok("one who could has", left() == [], left())
swarm.rows = real

a = {"hair_top": [100, 10], "chin": [100, 60], "cloth": [100, 70], "neckline": "round", "neck_l": [88, 66], "neck_r": [112, 66]}
ok("a neck with its length and its width is measured", swarm.neck_ruled(a))
ok("from behind, under a scarf, with half a width or a head bent far aside it is not", not any(swarm.neck_ruled({**a, **q}) for q in ({"cloth": None}, {"neckline": None}, {"neck_r": None}, {"chin": None}, {"chin": [160, 40]})) and not swarm.neck_ruled(None))
m = Material(d)
q = m.home / "out" / "swarm"
shutil.rmtree(q, ignore_errors=True)
real, swarm.rows = swarm.rows, lambda _: [{"picture": "101_010", "person": "cem"}, {"picture": "101_020", "person": "cem"}]
put(q / "joints.json", {"101_010": {"cem": a}, "101_020": {"cem": a}})
ok("measured on every picture: nobody has to say anything", unruled.ruled(m, P["101-cem"]))
put(q / "joints.json", {"101_010": {"cem": a}, "101_020": {"cem": {**a, "cloth": None}}})
ok("one picture on which the ruler saw nothing: somebody has to", not unruled.ruled(m, P["101-cem"]))
swarm.rows = real

print("What can be counted")
F1 = cards.forms(["handfacts"])["handfacts"]
HF, UR = cards.program("handfacts"), cards.program("unringed")
letter = lambda q, word: next(chr(65 + i) for i, x in enumerate(next(z for z in F1["ask"] if z["id"] == q)["answers"]) if x[0].startswith(word))
say_ = lambda fingers="4", thumb="to the right", holds="the hand holds nothing", whose="it goes to a shoulder": [letter("fingers", fingers), letter("faces", "back"), letter("points", "down"), letter("thumb", thumb), letter("holds", holds), letter("whose", whose)]
said_ = lambda side, *a, **k: {q: x[1] for q, x in cards.votes_of(F1, {"key": "k", "side": side}, {"said": say_(*a, **k), "sees": "x"}) if x[0] >= 2}
ok("a right hand on the right arm: nothing", said_("right") == {}, said_("right"))
ok("the same hand on the left arm: the thumb is on the wrong side, and no checker had to know left from right", "right hand" in said_("left").get("thumb", ""), said_("left"))
ok("the thumb is not to be seen: nothing is claimed", said_("left", thumb="not to be seen") == {})
ok("a finger too many, a thing that nobody holds, a hand of somebody else: each is named", set(said_("right", fingers="5", holds="the thing lies before", whose="it goes to the shoulder of")) == {"fingers", "holds", "whose"})
ok("no hand to be seen, and a thing between its fingers: that cannot both be true", "cannot both" in cards.unfit(F1, {"key": "k"}, say_(fingers="no hand", holds="the thing lies between")) and not cards.unfit(F1, {"key": "k"}, say_()))
ok("a letter that is not in the list is no answer", "not in the list" in cards.unfit(F1, {"key": "k"}, ["Z", *say_()[1:]]))
ok("and neither is one to the checkers of arms", swarm._unfit(swarm.FORM["hand"]["ask"], ["x", "A", "K"]) != "" and not swarm._unfit(swarm.FORM["hand"]["ask"], ["x", "A", "A"]))

odd = work / "odd"
put(odd / "answers" / "p.json", {"x-hand": ["x", "K"]})
swarm._once_more(odd, ["p: x-hand"])
again = not (odd / "answers" / "p.json").exists()
put(odd / "answers" / "p.json", {"x-hand": ["x", "K"]})
swarm._once_more(odd, ["p: x-hand"])
ok("their page is asked once more, and not for ever", again and (odd / "answers" / "p.json").exists())


def ask_book(name, form, *said, **card):
    """What judge() makes of these answers to one card"""
    home = work / name
    d_ = cards.folder(home)
    put(d_ / "book.json", {form: {"k": {"key": "k", "id": "k1", "piece": "k", "shot": "1", "file": "", "print": "p", "hash": "h", "seen": [], "pages": [f"p{i}" for i in range(len(said))], **card}}})
    for i, a in enumerate(said):
        put(d_ / "answers" / f"p{i}.json", {"k1": ["seen", *a]})
    r = cards.judge(home, quiet=True)[form].get("k")
    return r, line.read(d_ / "book.json")[form]["k"]


r, c = ask_book("unfit", "handfacts", ["Z", *say_()[1:]])
ok("such a card has not been looked at, and is asked again", r is None and not c["seen"] and not c["asked"], (r, c))
odd_ = say_(whose="cannot tell")
r, c = ask_book("one no", "handfacts", say_(), odd_, say_())
ok("two who see nothing do not outvote the one who has a doubt", r["weight"] == 1, r)
r, c = ask_book("one fault", "handfacts", say_(), say_(fingers="5"), say_())
ok("nor the one who has counted five fingers", r["weight"] == 1 and "finger too many" in r["say"], r)

m = Material(film("rings"))
K = UR.known(m, "101")
ok("the program knows two hands of each of the two people, and puts a ring round them", K and max(map(len, K.values())) == 4, K)
C = UR.cards(m, m.pieces("shot"), work)
ok("one or two whole pictures for a shot with people", {c["piece"] for c in C} >= {"101"} and all(Path(c["file"]).exists() for c in C) and max(sum(q["piece"] == c["piece"] for q in C) for c in C) <= 2, [c["key"] for c in C])
q = m.machine.shot("102")
q.arrange(1.)
p = next(p for p in q.persons if p.who == "ben")
W_ = [f for f in range(q.n) if p.there(f)]
X_ = {f: np.concatenate([np.subtract(p.told["drawings"][p.number(f)]["joints"][f"{w} wrist"], p.told["drawings"][p.number(f)]["joints"]["neck"]) for w in ("left", "right")]) / p.told["drawings"][p.number(f)]["head"] for f in W_}
G_ = unmeasured._ways(p, W_)
far = lambda F: max(min(max(np.hypot(*(X_[f] - X_[g])[:2]), np.hypot(*(X_[f] - X_[g])[2:])) for g in F) for f in W_)
even = {W_[int(round(x))] for x in np.linspace(0, len(W_) - 1, unmeasured.LOOKS)}
ok("a hand that moves: no drawing of the shot is farther than a third of a head from one that is looked at. Five looks evenly spread leave one out that is farther than a whole head", far(G_ | even) <= unmeasured.WAY + .01 and far(even) > 1, (far(G_ | even), far(even), sorted(G_)))
flat_ = M.__dict__["_spots"]["101"]["cem"]
ok("a drawing that is laid the other way round says so", not any(v[2].get("flip") for q in flat_ for v in q.values()))
f = {**F1}
ok("other words of a question make its list old, the same words do not", cards.asked_with("handfacts", f) == cards.asked_with("handfacts", F1) != cards.asked_with("handfacts", {**f, "about": "x"}))
ok("  and so does a program with which its cards are made", cards.asked_with("handfacts", F1) != cards.asked_with("handfacts", {**F1, "tools": F1["tools"][:1]}))
print("Movements without a reason")
B = json.loads((EXAMPLE / "boards" / "1-stop.json").read_text(encoding="utf-8"))
M = Material(film("calm"))
ok("the example film: every movement has its reason", all(r["weight"] == 0 for f, p in ((unnamed.look, "shot"), (unnamed.plan, "scene")) for r in f(M, M.pieces(p)).values()))


def five(name, reasons, begun="2026-12-28"):
    """The gesture of shot 102 five times, there and back, in ten seconds"""
    d = film(name, begun=begun)
    f = d / "takes" / "ben-reads-watch.json.gz"
    t = json.loads(gzip.open(f).read())
    p, n = t["people"]["ben"], len(t["people"]["ben"]["rows"])
    order = [j if k % 2 == 0 else n - 1 - j for k in range(5) for j in range(n)]
    p["rows"] = [48 * k + v - p["rows"][0] for k in range(5) for v in p["rows"]]
    p["drawings"] = [copy.deepcopy(p["drawings"][j]) for j in order]
    with gzip.open(f, "wb") as h:
        h.write(json.dumps(t).encode())
    b, q = copy.deepcopy(B), json.loads((d / "film.json").read_text(encoding="utf-8"))
    b["shots"][1].update(stop=408, alive=[[176 + 48 * k, w] for k, w in enumerate(("the watch", "he listens", "the bell", "he shakes his head", "he looks up"))][:5 if reasons else 1])
    for z in b["shots"][2:]:
        z.update(first=z["first"] + 96, stop=z["stop"] + 96, alive=[[e[0] + 96, e[1]] for e in z["alive"]])
    b["states"]["changes"] = []
    next(z for z in q["shots"] if z["shot"] == "102")["frames"] = 240
    put(d / "boards" / "1-stop.json", b)
    put(d / "film.json", q)
    M = Material(d)
    return unnamed.look(M, M.pieces("shot"))["102"]


r = five("five", False)
ok("five movements in ten seconds, and nobody has said why: refused", r["weight"] == 2, r)
r = five("named", True)
ok("the same five with an event for each: fine", r["weight"] == 0, r)
r = five("older", False, "2026-12-01")
ok("a film that was begun before is only told", r["weight"] == 1, r)
e = film("plan")
b = copy.deepcopy(B)
q = b["shots"][1]
q["poses"] = {"ben": [{**q["poses"]["ben"][0], "pose": w} for w in ("steps to the left", "bends down", "turns round", "steps to the right", "lifts both arms and lets them fall")]}
put(e / "boards" / "1-stop.json", b)
M = Material(e)
ok("five key poses and three reasons: the plan is refused before anybody draws", [r["weight"] for r in unnamed.plan(M, M.pieces("scene")).values()] == [2])

print("The same people again")
film("cut")


def cut(heads):
    b = copy.deepcopy(B)
    s, t = b["shots"][0], copy.deepcopy(b["shots"][0])
    b["setups"]["A2"] = {**copy.deepcopy(b["setups"]["A"]), "painting": "stop_ben", "heads": heads}
    b["setups"]["A2"].pop("master", None)
    s["stop"], s["alive"] = 90, s["alive"][:2]
    t.update(first=90, setup="A2", reason="REACT", on="ben", because="how he takes her question", alive=[[96, "she asks"], [130, "he turns his head"]])
    b["shots"].insert(1, t)
    f, out = work / "cut" / "boards" / "1-stop.json", io.StringIO()
    put(f, b)
    with contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
        board.check(f)
    return "2 A2" in out.getvalue(), [z.strip() for z in out.getvalue().splitlines() if "nearly the same picture" in z and "2 A2" in z]


H = B["setups"]["A"]["heads"]
w = sorted(H, key=H.get)
r = cut({k: v * 1.15 for k, v in H.items()})
ok("two people a little closer, before another painting: refused", len(r[1]) > 0, r)
r = cut({w[0]: H[w[0]] * 1.2, w[1]: H[w[1]] * 1.15})
ok("  also if the other one is the larger one now", len(r[1]) > 0, r)
r = cut({k: v * 2 for k, v in H.items()})
ok("twice as close is a cut", r[0] and not r[1], r)

print("The exams of the new questions")
for g, n in ((unmeasured, 8), (undeclared, 4), (gradedhands, 8), (HF, 8), (UR, 6)):
    C = g.planted(work / "exam" / g.__name__)
    ok(f"{g.__name__}: {n} faults or more, and five sound pictures", sum(bool(t) for _, t in C) >= n and sum(not t for _, t in C) >= 5 and all(Path(c["file"]).exists() for c, _ in C), [c["key"] for c, _ in C])

K = gradedhands.known(work / "known", random.Random(1))
ok("two known hands for a page, a bad one and a good one", sorted(g for _, g in K) == [False, True] and all(Path(c["file"]).exists() for c, _ in K))

print("Two programs with one book")
f = work / "book.json"
put(f, {"q": {"a": {"print": "1", "seen": []}, "b": {"print": "1", "seen": []}, "c": {"print": "1", "seen": []}, "d": {}}})
old = line.read(f)
mine, theirs = copy.deepcopy(old), copy.deepcopy(old)
mine["q"]["a"]["seen"].append({"by": "me"})                    # this program has read, and works for a while
mine["q"]["c"]["seen"].append({"by": "me"})
del mine["q"]["d"]
theirs["q"]["a"]["seen"].append({"by": "they"})                # meanwhile somebody else answers a and b, c is drawn anew, e is new
theirs["q"]["b"]["seen"].append({"by": "they"})
theirs["q"]["c"] = {"print": "2", "seen": [{"by": "they"}]}
theirs["q"]["e"] = {"print": "1", "seen": []}
books.write_mine(f, old, theirs)
q = books.write_mine(f, old, mine)["q"]
ok("an old copy that is written back wipes out no answer of others", [x["by"] for x in q["b"]["seen"]] == ["they"] and "e" in q, q)
ok("two answers to the same card: both stay", sorted(x["by"] for x in q["a"]["seen"]) == ["me", "they"], q["a"])
ok("what was drawn anew meanwhile keeps the new print and the new answers", q["c"] == {"print": "2", "seen": [{"by": "they"}]}, q["c"])
ok("what I have taken away is gone", "d" not in q, q)
put(f, {})
code = "import sys, time, json; sys.path.insert(0, sys.argv[1]); import books\nfor i in range(25):\n    was = json.loads(open(sys.argv[2]).read()); time.sleep(.004); books.write_mine(sys.argv[2], was, {**was, sys.argv[3] + str(i): i})"
for x in [subprocess.Popen([sys.executable, "-B", "-c", code, str(HERE), str(f), w]) for w in "xyz"]:
    x.wait()
ok("three programs writing at once: all 75 are there", len(line.read(f)) == 75, len(line.read(f)))

shutil.rmtree(work, ignore_errors=True)
print("all good" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
