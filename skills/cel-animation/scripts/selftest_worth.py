#!/usr/bin/env python3
"""Does the line keep its accounts? A film of a hundred shots without a picture, a question of our own and checkers that are played by this program: is the sample the longest pieces, does the question go on when it was right and rest when it was not,
does a verdict take a claim away and bring it back when the piece changes, are the sums right? A few seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import csv
import io
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cards, line, material, swarm, worth

bad, MANY, work = 0, 100, Path(tempfile.mkdtemp(prefix="worth-"))


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


# ---- a table, a question and a film of our own
(work / "stations").mkdir(); (work / "forms").mkdir(); (work / "gates").mkdir()
S0 = json.loads((HERE.parent / "assets" / "stations" / "00-line.json").read_text(encoding="utf-8"))
(work / "stations" / "00.json").write_text(json.dumps({"stations": S0["stations"], "gates": [{"id": "zlong", "station": "drawing", "per": "shot", "class": "a", "finds": "a shot that is too long"}]}))
ASK = {"per": "shot", "station": "motion", "back": "drawing", "class": "c", "about": "Squares.", "many": 12, "measured": {"found": "9 of 10", "wolf": "0 of 10"}, "ask": [{"id": "c", "ask": "Which colour?", "answers": [["green", 0], ["red", 2, "the square is red"], ["cannot tell", 1]]}]}
for n in "zcolour", "zshape":
    (work / "forms" / f"{n}.json").write_text(json.dumps({"id": n, "finds": "a square that is not green", **ASK}))
    (work / "gates" / f"{n}.py").write_text("import cv2, numpy as np\ndef cards(m, P, d):\n    out = []\n    for p in P:\n        f = d / f'%s-{p.key}.png'; a = np.zeros((24, 24, 3), np.uint8); a[:] = [int(p.print[i:i + 2], 16) for i in (0, 2, 4)]; cv2.imwrite(str(f), a)\n"
                                             "        out.append(dict(key=p.key, shot=p.key, file=str(f), seconds=p.seconds))\n    return out\n" % n)
(work / "gates" / "zlong.py").write_text("def look(m, P):\n    return {p.key: {'weight': 2 if p.seconds > 12 else 0, 'say': f'{p.seconds:.1f} seconds'} for p in P}\n")
line.TABLES, cards.FORMS = work / "stations", work / "forms"
sys.path.insert(0, str(work / "gates"))
cards.cut = lambda M, name, P, d: cards.program(name).cards(M, P, d)      # other processes would not know our gates
line.programs = lambda M, G, shots, at_once=0: [line.one(M.home, n, shots) for n, g in G.items() if g["kind"] == "program"] and []
LONG = {f"{i:03d}": 24 + 2 * ((i * 37) % MANY) for i in range(1, MANY + 1)}      # pictures of each shot, all different and in no order


def shots(self):
    more = json.loads((self.home / "more.json").read_text()) if (self.home / "more.json").exists() else {}
    out, at = [], 0
    for k, n in {**{k: n for k, n in LONG.items() if self.about["title"] != "small" or k < "013"}}.items():
        out.append(dict(shot=k, n=n, first=at, scene="one", people=[], every=[], says=[], alive=[], begins={}, ends={}, place="", room="", what=f"shot {k}", because="", sentence="", row={"new": more.get(k, 0)}))
        at += n
    return out


material.Material._own = shots
material.Material._shot_print = lambda self, s: material.sha(s["shot"], s["n"], s["row"])
asked, red, judge = [], set(), {}                              # asked: (question, shot, page). red: shots that every checker names. judge: {shot: letter}
PRICE = {"claims": 800, "zcolour": 1000, "zshape": 500, "zmany": 500}


def checker(d, s):
    for f in sorted((d / "tasks").glob("*.md")):
        a, out = d / "answers" / f"{f.stem}.json", {}
        if cards.read(a) is not None:                          # as swarm.run does
            continue
        for q in re.finditer(r"^- (\S+): \S+/(z\w+)-(\d+)\.png$", f.read_text(encoding="utf-8"), re.M):
            asked.append((q[2], q[3], f.stem))
            out[q[1]] = ["I looked", judge.get(q[3], "D")] if f.stem.startswith("claims-") else ["a square", "B" if (q[2], q[3]) in red else "A"]
        a.write_text(json.dumps(out))
        swarm.paid(d, f.stem, {"input_tokens": PRICE[f.stem.split("-")[0]], "output_tokens": 0, "cache_read_input_tokens": 10 ** 6}, "small")
    return 0


swarm.run = checker


def film(name, title="many"):
    h = work / name
    h.mkdir()
    (h / "about.json").write_text(json.dumps({"title": title, "mode": "normal", "checkers": {"level": "light", "tokens": 10 ** 7}}))
    asked.clear(), red.clear(), judge.clear()
    return h


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as t:
        code = f(*a)
    return code, t.getvalue()


def where(h):
    M = material.Material(h)
    S, G = line.table()
    return line.standing(M, S, line.wanted(M, G, line.words([])[0]))


def change(h, *names):
    f = h / "more.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    f.write_text(json.dumps({**old, **{n: old.get(n, 0) + 1 for n in names}}))


by_length = sorted(LONG, key=lambda k: -LONG[k])
first, rest = by_length[:60], by_length[60:]
once = lambda q: {s for n, s, page in asked if n == q and "-a" in page}      # the first checker; the second one gets healthy cards among the doubtful ones

print("The sample")
h = film("rests")
red.update(("zcolour", s) for s in first[:3])
judge[first[0]] = "A"
_, said = quiet(line.round_, h, [])
ok("a hundred new cards: the sixty that stand longest are asked about, and nobody else", once("zcolour") == set(first) and once("zshape") == set(first), sorted(once("zcolour") ^ set(first)))
pages = {}
for n, s, page in asked:
    if n == "zcolour" and "-a" in page:
        pages.setdefault(page, []).append(LONG[s])
P = [pages[k] for k in sorted(pages, key=lambda k: int(k.rpartition("-a")[2]))]
ok("the first page has the longest pieces, the last one the shortest", len(P) == 5 and all(min(a) > max(b) for a, b in zip(P, P[1:])), P)
ok("on a page they lie in any order", any(p != sorted(p, reverse=True) for p in P), P)
ok("the judge kept one: the question rests and says so in one line", "zcolour rests: 60 of 100 cards, the judge kept 1. All the same: cards.py make FILM only=zcolour all" in said, said[-900:])
_, faults, open_ = where(h)
ok("what rests is not open", not open_, open_[:3])
asked.clear()
quiet(line.round_, h, [])
ok("the next round asks nobody", not asked, asked[:3])
change(h, first[0], first[5], rest[0])
quiet(line.round_, h, [])
ok("a piece of the sample is looked at again when it was repaired, another one is not", once("zcolour") == {first[0], first[5]}, once("zcolour"))
asked.clear()
quiet(cards.make, h, ["only=zcolour", "all"]), quiet(cards.run, h)
ok("the word all asks everything", once("zcolour") == set(rest) and not once("zshape"), sorted(once("zcolour") ^ set(rest)))

h = film("goes-on")
red.update(("zcolour", s) for s in first[:3])
judge.update({first[0]: "A", first[1]: "B"})
quiet(line.round_, h, []), quiet(line.round_, h, [])
ok("the judge kept two: the question goes on with the rest", once("zcolour") == set(LONG), len(once("zcolour")))
ok("and another question, of which he kept none, rests", once("zshape") == set(first), len(once("zshape")))

h = film("yes")
red.add(("zcolour", first[0])), judge.update({first[0]: "A"})
quiet(line.round_, h, [])
quiet(line.verdict, h, ["zcolour", first[0], "yes"])
ok("somebody says yes to the only one: the others are open again", len(where(h)[2]) == 40, len(where(h)[2]))
quiet(line.round_, h, [])
ok("and are asked about", once("zcolour") == set(LONG), len(once("zcolour")))

h = film("night")
(h / "about.json").write_text(json.dumps({"title": "many", "mode": "high-res", "checkers": {"level": "light", "tokens": 10 ** 7}}))
quiet(line.round_, h, [])
ok("in high-res everything is asked", once("zcolour") == set(LONG), len(once("zcolour")))

h = film("budget")
quiet(cards.make, h, ["only=zcolour", "tokens=20000"])
B = json.loads((h / "out/line/ask/book.json").read_text(encoding="utf-8"))["zcolour"]
got = [k for k, c in B.items() if c.get("asked")]
ok("what does not fit into the tokens is the shortest", 0 < len(got) < 60 and set(got) == set(first[:len(got)]), sorted(got))

print("The verdict")
h = film("small", "small")
few = [k for k in LONG if k < "013"]
a, b, c = few[:3]
red.update({("zcolour", a), ("zcolour", b), ("zcolour", c), ("zshape", a)})
judge.update({a: "A", b: "A", c: "D"})
quiet(line.round_, h, ["by=kind"])
names = lambda: {(n, k): w for w, n, k, _ in where(h)[1]}
ok("four claims, three stand", names() == {("zcolour", a): 2, ("zcolour", b): 2, ("zshape", a): 2}, names())
O = lambda: {f.stem: f.read_text(encoding="utf-8") for f in (h / "out/line/orders").glob("*.md")}
ok("and the orders name them", any(f"zcolour {a}]" in t for t in O().values()) and any(f"zshape {a}]" in t for t in O().values()), O().keys())
given = h / "out/line/orders/given.json"
given.write_text(json.dumps({n: {**o, "since": o["since"] - 3 * 3600} for n, o in json.loads(given.read_text()).items()}))      # looking at the claims took the whole afternoon
quiet(line.verdict, h, ["motion/zcolour", a, "no", "it is a lamp"])
ok("no: the claim is off the list", names() == {("zcolour", b): 2, ("zshape", a): 2}, names())
ok("and off the order that was written before anybody looked", not any(f"zcolour {a}]" in t for t in O().values()) and any(f"zcolour {b}]" in t for t in O().values()), O())
quiet(line.round_, h, [])
ok("it stays off as long as the piece does not change", names() == {("zcolour", b): 2, ("zshape", a): 2}, names())
(work / "v.csv").write_text(f"gate,key,verdict,why\nzcolour,{b},small,hardly to be seen\nzshape,{a},yes,\n")
quiet(line.verdict, h, [str(work / "v.csv")])
ok("several at once: small is only a remark, yes stays", names() == {("zcolour", b): 1, ("zshape", a): 2}, names())
ok("an order without a fault is thrown away", not any(f"zcolour {b}]" in t for t in O().values()) and any(f"zshape {a}]" in t for t in O().values()), O().keys())
n = len(cards.verdicts(h))
for q in (["zcolour", few[5], "no"], ["zcolour", b, "perhaps"], ["znothing", b, "no"], [str(work / "nowhere.csv")]):
    try:
        quiet(line.verdict, h, q); said = "nothing"
    except line.Wrong as e:
        said = ""
    ok(f"refused: {' '.join(q)}", not said and len(cards.verdicts(h)) == n)
quiet(line.done, h)
ok("the report says what was turned down, and why", "it is a lamp" in (h / "out/line/report.md").read_text(encoding="utf-8"))

h1, form = film("kinds", "small"), work / "forms" / "zshape.json"
form.write_text(json.dumps({**json.loads(form.read_text()), "back": "sound"}))      # a station whose pages are for whole scenes
red.update((n, s) for n in ("zcolour", "zshape") for s in few[:3]), judge.update({s: "A" for s in few[:3]})
quiet(line.round_, h1, [])
P = lambda: {f.stem: f.read_text(encoding="utf-8") for f in (h1 / "out/line/orders").glob("*.md")}
quiet(line.main, ["orders", str(h1), "by=kind"])
ok("pages by kind take the place of those for single shots: no fault stands on two", sorted(P()) == ["drawing-zcolour"] and all(f"zcolour {s}]" in P()["drawing-zcolour"] for s in few[:3]), sorted(P()))
quiet(line.verdict, h1, [str(work / "v1.csv")]) if (work / "v1.csv").write_text("gate,key,verdict,why\n" + "".join(f"zcolour,{s},no,\n" for s in few[:3])) else 0
quiet(line.main, ["orders", str(h1), "by=kind"])
first_ = sorted(P())
quiet(line.round_, h1, [])
ok("and the next round does not hand them out a second time", first_ == sorted(P()) == ["sound-zshape"], (first_, sorted(P())))
form.write_text(json.dumps({**json.loads(form.read_text()), "back": "drawing"}))

h1 = film("remark", "small")
red.add(("zcolour", few[0])), judge.update({few[0]: "E"})      # nobody can tell: a remark
quiet(line.round_, h1, [])
told = lambda: (h1 / "out/line/report.md").read_text(encoding="utf-8")
code, _ = quiet(line.done, h1)
ok("a hint without an answer holds up the end, and the report says so too", code == 1 and "NOT finished" in told(), code)
code, said = quiet(line.hints, h1)
table = list(csv.DictReader(open(h1 / "out/line/hints.csv", encoding="utf-8")))
ok("it stands in the table of hints", code == 1 and [(r["gate"], r["key"], r["verdict"]) for r in table] == [("zcolour", few[0], "")], table)
try:
    ok("a table that nobody has filled in changes nothing", False, line.verdict(h1, [str(h1 / "out/line/hints.csv")]))
except line.Wrong as e:
    ok("a table that nobody has filled in changes nothing", "nobody has filled in" in str(e), e)
quiet(line.verdict, h1, ["zcolour", "*", "small", "it is meant so"])
code, _ = quiet(line.done, h1)
ok("seen and answered: the report says finished, with the answer in it", code == 0 and "NOT finished" not in told() and "(seen: it is meant so)" in told(), code)

print("A picture that was cleaned away")
h2, keep = film("lost", "small"), dict(judge)
red.add(("zcolour", few[0])), judge.update({few[0]: "A"})
for _ in range(2):
    quiet(cards.make, h2, ["only=zcolour"]), quiet(cards.run, h2), quiet(cards.judge, h2)
card = lambda k: json.loads((h2 / "out/line/ask/book.json").read_text(encoding="utf-8"))["zcolour"][k]
ok("two checkers have named it, the judge has not looked yet", len(card(few[0])["seen"]) == 2 and card(few[0])["court"]["said"] == "", card(few[0]))
shutil.rmtree(h2 / "out/line/ask/cuts")
asked.clear()
quiet(cards.make, h2, ["only=zcolour"]), quiet(cards.run, h2), quiet(cards.judge, h2)
ok("its picture is cut again and goes to the judge, and no checker is asked twice", card(few[0])["court"]["said"] == "A" and len(card(few[0])["seen"]) == 2 and {p.split("-")[0] for _, _, p in asked} == {"claims"}, (card(few[0]), asked))
ok("nobody cuts the pictures that nobody needs any more", not Path(card(few[3])["file"]).exists())

print("Pages that nobody needs")
h4 = film("broken", "small")
quiet(cards.make, h4, ["only=zcolour"])
T = lambda: sorted((h4 / "out/line/ask/tasks").glob("*.md"))
(h4 / "out/line/ask/answers" / f"{T()[0].stem}.json").write_text('{"half an ans')
quiet(cards.judge, h4), quiet(cards.make, h4, ["only=zcolour"]), quiet(cards.run, h4)
ok("an answer that cannot be read: its page is asked again, and not a second page with the same cards beside it", len(asked) == 12 and len(T()) == 1, (len(asked), T()))
h4 = film("stale", "small")
quiet(cards.make, h4, ["only=zcolour"]), change(h4, *few)      # nobody has answered, and everything is drawn anew
quiet(cards.make, h4, ["only=zcolour"]), quiet(cards.run, h4)
ok("a page whose pieces have all changed since is not paid for", len(asked) == 12 and len(T()) == 1, (len(asked), T()))

print("A piece with several cards")
(work / "forms" / "zmany.json").write_text(json.dumps({"id": "zmany", "finds": "a square that is not green", **ASK}))
(work / "gates" / "zmany.py").write_text((work / "gates" / "zshape.py").read_text().replace("zshape-{p.key}", "zmany-{p.key}{i}").replace("    for p in P:\n", "    for p, i in [(p, i) for p in P for i in range(7)]:\n").replace("a[:] = [", "a[0, 0] = i + 1; a[1:] = [")
                                             .replace("dict(key=p.key,", "dict(key=f'{p.key}{i}', piece=p.key,"))
h3 = film("several", "small")
quiet(line.round_, h3, ["only=zmany", "tokens=1000"])          # so few tokens that a page at a time is asked, and four pages are not all
B = json.loads((h3 / "out/line/ask/book.json").read_text(encoding="utf-8"))["zmany"].values()
left, half = {c["piece"] for c in B if not c["seen"]}, {c["piece"] for c in B if c["seen"]}
ok("a piece of which one card is still to be asked has not passed", left & half and {k for n, k, _ in where(h3)[2] if n == "zmany"} == left, (left, half, where(h3)[2]))
quiet(line.round_, h3, ["only=zmany"])
ok("and when all are answered it has", not [q for q in where(h3)[2] if q[0] == "zmany"], where(h3)[2])
(work / "forms" / "zmany.json").unlink(); judge.update({few[0]: "A"})

print("What it is worth")
A = json.loads((h / "accounts.json").read_text(encoding="utf-8"))["gates"]
Q = A["zcolour"]
ok("looked at, named by the first, the second, the judge", [Q[k] for k in ("looked", "named", "second", "kept")] == [12, 3, 3, 2], Q)
ok("the verdicts", [Q[k] for k in ("yes", "small", "no", "turned")] == [0, 1, 1, 1] and A["zshape"]["yes"] == 1, (Q, A["zshape"]))
# zcolour: one page of the first checker, one of the second, and three of the four claims on the page of the judge
ok("the tokens: a page of claims is shared by the questions whose claims stood on it", Q["tokens"] == 2 * 1000 + 600 and A["zshape"]["tokens"] == 2 * 500 + 200, (Q["tokens"], A["zshape"]["tokens"]))
ok("one of its two faults was right, and it cost everything", worth.right(Q) == 1 and worth.price(Q) == 2600 and worth.sentence(Q) == "earns its price", worth.sentence(Q))
change(h, a, b)
red.clear(), red.add(("zcolour", a))
quiet(line.round_, h, [])
ok("the piece has changed: the same claim comes back", names() == {("zcolour", a): 2}, names())
code, said = quiet(line.worth_, [h])
Q = json.loads((h / "accounts.json").read_text(encoding="utf-8"))["gates"]["zcolour"]
ok("a fault that was repaired is still a fault that was found", [Q[k] for k in ("looked", "named", "kept")] == [14, 4, 3], Q)
ok("nobody has looked at the new one, and the table says so", "nobody has looked at 1 of 3" in said, said)
ok("the best one stands first, and a program is free", said.splitlines()[1].startswith("zshape") and re.search(r"^zlong .*a program: free", said, re.M), said)
shutil.rmtree(h / "out")                                       # put away: only accounts.json is left
two = work / "rests"
one = json.loads((h / "accounts.json").read_text(encoding="utf-8"))["gates"]
code, said = quiet(line.worth_, [h, two])
other = json.loads((two / "accounts.json").read_text(encoding="utf-8"))["gates"]
row = next(x for x in said.splitlines() if x.startswith("zcolour")).split()
ok("two films are added up, also one that was put away", [int(row[1]), int(row[4])] == [one["zcolour"]["looked"] + other["zcolour"]["looked"], one["zcolour"]["kept"] + other["zcolour"]["kept"]] and f"{one['zcolour']['tokens'] + other['zcolour']['tokens']:,}" in row, row)
(two / "out").rename(work / "away")
quiet(line.round_, two, ["free"]), quiet(line.worth_, [two]), quiet(line.worth_, [two])
again = json.loads((two / "accounts.json").read_text(encoding="utf-8"))["gates"]
ok("a film that was put away and is opened again keeps its sums, and counts them once", again["zcolour"] == other["zcolour"] and again["zlong"]["looked"] == other["zlong"]["looked"] + MANY, (again["zcolour"], other["zcolour"], again["zlong"]["looked"]))
base = {**dict.fromkeys(worth.SUMS, 0), "kind": "narrow", "judge": True}
ok("dear is called dear", worth.sentence({**base, "looked": 120, "kept": 2, "seen": 2, "tokens": 180000}) == "dear: 90,000 tokens for each true one")
ok("and never right is called that", worth.sentence({**base, "looked": 344, "tokens": 90000}) == "nothing right in 344 pieces")
ok("a program that is mostly wrong costs whoever looks", "wrong 5 of 6" in worth.sentence({**base, "kind": "program", "looked": 9, "named": 6, "yes": 1, "no": 5}))
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
