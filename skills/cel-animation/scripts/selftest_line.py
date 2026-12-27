#!/usr/bin/env python3
"""The studio line on a small film, with checkers that are played by this program: does it ask what is new and nothing twice, does it send a doubt to a second one, does a changed drawing open its gates
again, does an order name the fault, can nobody talk himself past a gate? About ten seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import fcntl
import gzip
import json
import os
import re
import shlex
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cards, line, material, swarm

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


work = Path(tempfile.mkdtemp(prefix="line-"))
(work / "queue").mkdir()
os.environ.update(STAGE_LINE=str(work / "queue"), STAGE_LOAD="0")      # a drawing queue of its own on a computer with nothing else to do
film = work / "film"
shutil.copytree(HERE.parent / "assets" / "example-film", film)
about = json.loads((film / "about.json").read_text())
(film / "about.json").write_text(json.dumps({**about, "mode": "normal", "checkers": {"level": "light", "tokens": 300000}}))

# a table and a question of our own, so that this test does not change with the real ones
(work / "stations").mkdir(); (work / "forms").mkdir(); (work / "gates").mkdir()
S0 = json.loads((HERE.parent / "assets" / "stations" / "00-line.json").read_text())
(work / "stations" / "00.json").write_text(json.dumps({"stations": S0["stations"], "gates": [
    {"id": "ztakes", "station": "drawing", "per": "take", "class": "a", "finds": "a take that is too short", "needs": ["takes"]},
    {"id": "zbroken", "station": "shot", "per": "shot", "class": "h", "finds": "nothing, it breaks"}]}))
(work / "forms" / "zcolour.json").write_text(json.dumps({"id": "zcolour", "station": "motion", "per": "person", "class": "c", "finds": "a square that is not green", "about": "Squares.", "many": 24, "back": "drawing", "measured": {"found": "9 of 10", "wolf": "0 of 10"},
    "ask": [{"id": "c", "ask": "Which colour?", "answers": [["green", 0], ["red", 2, "the square is red"], ["cannot tell", 1]]}, {"id": "n", "ask": "What does it show?", "choices": True, "wrong": 2}]}))
(work / "gates" / "ztakes.py").write_text("def look(m, P):\n    return {p.key: {'weight': 3 if p.key == 'ann-turns' and (m.home / 'short').exists() else 0, 'say': 'too short'} for p in P}\n")
(work / "gates" / "zbroken.py").write_text("def look(m, P):\n    raise ValueError('this gate is broken')\n")
(work / "gates" / "zcolour.py").write_text("import cv2, numpy as np\ndef cards(m, P, d):\n    out = []\n    for i, p in enumerate(P):\n        f = d / f'z-{p.key}.png'; a = np.zeros((40, 40, 3), np.uint8); a[:] = (0, 200, 0); a[:3, :3] = [int(p.print[k:k + 2], 16) for k in (0, 2, 4)]; cv2.imwrite(str(f), a)\n"
    "        out.append(dict(key=p.key, shot=p.shots[0], file=str(f), seconds=p.seconds, choices={'n': ['a square', 'a circle', 'a star']}, right={'n': 0}))\n    return out\n")
line.TABLES, cards.FORMS = work / "stations", work / "forms"
sys.path.insert(0, str(work / "gates"))
line.programs = lambda M, G, shots, at_once=0: [n for n, g in G.items() if g["kind"] == "program" and not _one(M, n, shots)]


def _one(M, n, shots):
    try:
        line.one(M.home, n, shots)
        return True
    except ValueError:
        return False


asked, red, seen_pages, claims, judge = [], set(), [], [], ["A"]


def checker(d, s):
    """Plays every checker: says red for the cards in `red`, green for all others."""
    for f in sorted((d / "tasks").glob("*.md")):
        a = d / "answers" / f"{f.stem}.json"
        if a.exists():
            continue
        text, out = f.read_text(), {}
        if f.stem.startswith("claims-"):                       # the judge: says what `judge` says
            claims.append((f.stem, text))
            a.write_text(json.dumps({q[1]: ["I looked at it", judge[0]] for q in re.finditer(r"^- (\S+): (\S+\.png)$", text, re.M)}))
            continue
        seen_pages.append((f.stem, text))
        for q in re.finditer(r"^- (\S+): (\S+z-(\S+)\.png)\n   2: (.*)$", text, re.M):
            letter = next(x[0] for x in q[4].split("   ") if x[2:] == "a square")
            out[q[1]] = ["a square", "B" if (q[3], f.stem.split("-")[-1][0]) in red or q[3] in red else "A", letter]
            asked.append((q[3], f.stem))
        a.write_text(json.dumps(out))
    return 0


swarm.run = checker
print("The studio line")
other = {p.stem for d in (HERE, HERE / "stage", HERE / "night", HERE / "soft", HERE / "places", HERE.parent / "assets" / "kit") for p in d.glob("*.py")}
twice = sorted({p.stem for p in (HERE / "gates").glob("*.py")} & other)
ok("no gate has the name of another program: Python would take the wrong one", not twice, twice)
line.round_(film, [])
M = material.Material(film)
P = {p.key for p in M.pieces("person")}
ok("every person was asked about once", sorted(k for k, _ in asked) == sorted(P), asked)
ok("a gate that breaks stops nobody else, and it is named", "zbroken" in (film / "out/line/rounds.csv").read_text())
ok("nobody told the checker which answer is right", not any("should be" in t or "right" in t.partition("## Pictures")[2] for _, t in seen_pages))
rows, faults, open_ = line.standing(M, *(lambda S, G: (S, line.wanted(M, G, line.words([])[0])))(*line.table()))
ok("everything has passed but the broken gate", not faults and {q[0] for q in open_} == {"zbroken"}, (faults, open_))

asked.clear()
line.round_(film, [])
ok("a second round asks nothing twice", not asked, asked)


def touch(name):
    f = film / "takes" / f"{name}.json.gz"
    t = json.loads(gzip.open(f).read())
    t["touched"] = t.get("touched", 0) + 1
    with gzip.open(f, "wb") as h:
        h.write(json.dumps(t).encode())


touch("ben-waits")
who = {p.key for p in material.Material(film).pieces("person") if (p.about["who"], "ben-waits") in material.Material(film).shot(p.shots[0])["every"]}
line.round_(film, [])
ok("a changed take opens its own gate again, and no other", {k for k, _ in asked} == who, (asked, who))

asked.clear(); touch("ben-waits")
one = sorted(who)[0]
red.add((one, "a"))                                            # the first checker says red, the second does not
line.round_(film, [])
two = [n for k, n in asked if k == one]
ok("what one checker names goes to another one", len(two) == 3 and two[1].split("-")[-1][0] == "x", two)
ok("and there it lies among healthy ones", len([k for k, n in asked if n == two[1]]) >= 4)
M = material.Material(film)
r = line.results(M, "zcolour")[one]
ok("one against two is something to look at, not a fault", r["weight"] == 1, r)

asked.clear(); touch("ben-waits"); red.clear(); red.update(who); claims.clear()
line.round_(film, ["by=kind"])
K = {f.stem: f.read_text() for f in (film / "out/line/orders").glob("*.md")}
ok("by=kind: one page for all faults of one kind, with every shot of it", len(K) == 1 and "drawing-zcolour" in K and all(f"zcolour {k}]" in K["drawing-zcolour"] for k in who) and "all faults of one kind, zcolour" in K["drawing-zcolour"] and "Repair one completely" in K["drawing-zcolour"], K)
for f in (film / "out/line/orders").iterdir():
    f.unlink()                                                 # nobody is at work
line.main(["orders", str(film), "by=kind"])
ok("orders FILM by=kind does the same, as the page says", [f.stem for f in (film / "out/line/orders").glob("*.md")] == ["drawing-zcolour"])
for f in (film / "out/line/orders").iterdir():
    f.unlink()

asked.clear(); touch("ben-waits"); red.clear(); red.add(one); claims.clear(); judge[0] = "C"
line.round_(film, [])
r = line.results(material.Material(film), "zcolour")[one]
ok("two who name it go to a judge, who hears what the film wants there", len(claims) == 1 and claims[0][1].count("The claim: ") == 1 and "the square is red" in claims[0][1] and "What the film wants in shot" in claims[0][1], claims)
ok("the judge says that it is meant: no fault, and nobody gets an order", r["weight"] == 0 and not r["open"] and not list((film / "out/line/orders").glob("drawing*.md")), r)

roomy = work / "my films" / "one"
shutil.copytree(film, roomy, ignore=shutil.ignore_patterns("out"))
R = material.Material(roomy)
text = line.order(R, *line.table(), next(s for s in line.table()[0] if s["id"] == "drawing"), "shot", "101", [(2, "zcolour", one, {"say": "red", "shots": ["101"]})], {})[0]
order_ = shlex.split(re.search(r"`([^`]*line\.py gate [^`]*)`", text)[1])
ok("the command on an order runs as it stands there, also in a folder with a space in its name", Path(order_[1]) == HERE / "line.py" and order_[2:5] == ["gate", str(R.home), "101"] and f"{HERE / 'chart.py'} make" in text, order_)

asked.clear(); touch("ben-waits"); claims.clear(); judge[0] = "A"
line.round_(film, [])
r = line.results(material.Material(film), "zcolour")[one]
ok("two who name it and a judge: a fault, with the reason of the judge", r["weight"] == 2 and "red" in r["say"] and "I looked at it" in r["say"], r)
O = [f.read_text() for f in (film / "out/line/orders").glob("*.md")]
ok("the order goes to the one who can repair it, with the picture and the fault", len(O) == 1 and "The drawings: shot 101" in O[0] and "ben-waits" in O[0] and "the square is red" in O[0] and "z-" in O[0], [t[:200] for t in O])
ok("the order says what the film wants here", "Shot " in O[0] and "says on picture" in O[0] or "Picture " in O[0], O[0][:900])

(film / "line.json").write_text(json.dumps({"waive": {f"zcolour {one}": "ok"}}))
try:
    line.own(material.Material(film)); said = False
except line.Wrong:
    said = True
ok("nobody gets past a gate with one word", said)
(film / "line.json").write_text(json.dumps({"waive": {f"zcolour {one}": "the client wants this square red"}, "off": {"zbroken": "this gate is broken in the test"}}))
ok("with a reason the piece is let through", line.done(film) == 0)
ok("and the report says so", "the client wants this square red" in (film / "out/line/report.md").read_text())
(film / "line.json").unlink()

(film / "short").write_text("")
touch("ann-turns"); asked.clear(); red.clear()
line.round_(film, [])
stopped = {s for s in ("101", "102", "103", "104") if ("ann", "ann-turns") in material.Material(film).shot(s)["every"]}
ok("nobody is asked about a shot that a program has stopped", not any(k.split("-")[0] in stopped for k, _ in asked), asked)
ok("the end refuses while a fault stands", line.done(film) == 1)
ok("a remark of the client is kept, and the report asks which gate finds it now", line.missed(film, "101", "her arm comes from nowhere") == 0 and line.done(film) == 1 and "NO GATE FINDS IT YET" in (film / "out/line/report.md").read_text())
O = lambda: {f.stem: f.stat().st_mtime_ns for f in (film / "out/line/orders").glob("*.md")}
before = O()
line.round_(film, [])
ok("what somebody is working on is not handed out twice", O() == before and len(line.out_now(material.Material(film))) == len(before), (before, O()))
name = sorted(before)[0]
line.back(film, name, "I have made it longer")
ok("who hands in is measured, the words are kept, and the next order is written at once", "I have made it longer" in (film / "out/line/hands.csv").read_text() and O()[name] != before[name] and json.loads((film / "out/line/orders/given.json").read_text())[name]["times"] == 2, O())
(film / "short").unlink()
touch("ann-turns")
line.back(film, name, "now it is long enough")
ok("and when the fault is gone, no order speaks of it any more", not any("too short" in f.read_text() for f in (film / "out/line/orders").glob("*.md")), O())
M = material.Material(film)
purse = line.Purse(M, ["tokens=100000"])
for d, much in ((film / "out/swarm", 60000), (line.cards.folder(film), 35000)):
    d.mkdir(parents=True, exist_ok=True)
    line.write(d / "spent.json", {**(line.read(d / "spent.json") or {}), "a-new-page": {"tokens": much, "model": "sonnet"}})
ok("a round has one purse: what the arms have cost is missing for the questions", (purse.used(), purse.left()) == (95000, 5000), (purse.used(), purse.left()))
touch("ben-waits"); asked.clear()
G = line.wanted(M, line.table()[1], line.words([])[0])
line.questions(material.Material(film), G, [], [], purse)
ok("and when it is empty, nobody is asked: what is left waits for the next round", not asked, asked)
line.questions(material.Material(film), G, [], [], line.Purse(M, []))
ok("which asks it", len(asked) > 0)

print("How many at once")
import contextlib
import io
(film / "short").write_text("")
touch("ann-turns")
for f in (film / "out/line/orders").iterdir():
    f.unlink()                                                 # nobody is at work
with contextlib.redirect_stdout(io.StringIO()) as h:
    line.programs(material.Material(film), G, [])
    line.orders(material.Material(film), line.table()[0], G)
ok("below the orders stands how many drawers may start", "one for each place for drawing on this computer. Start it now. Planners" in h.getvalue(), h.getvalue()[-600:])
(work / "queue" / ".turns").write_text("5")
M = material.Material(film)
say = lambda pages: line.may_start(M, pages)
ok("nobody draws: everybody may start, up to the number of places", "Start all 4 now." in say(4) and "At most 5 drawers" in say(9) and "Start 5 of these 9 now, and one more whenever" in say(9), say(9))
held = [open(work / "queue" / n, "a") for n in (".turn", ".turn2")]
for f in held:
    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
ticket = work / "queue" / f".turn-{1.:017.6f}-{os.getpid()}"
ticket.touch()
ok("two draw and one program waits: that many fewer", "2 places are taken, 1 program waits. Start 2 of these 9 now" in say(9), say(9))
(work / "queue" / ".turns").write_text("3")
ok("no place is free: nobody, until somebody has handed in", "Start nobody now, and one more whenever somebody has handed in" in say(2), say(2))
for f in held:
    f.close()
ticket.unlink()
given = line.read(film / "out/line/orders/given.json")
line.write(film / "out/line/guard.json", {"pages": {"agent-1": next(iter(given)), "agent-2": "a page that was handed in long ago"}})
ok("a drawer who only thinks holds no place, but the hooks have seen the page opened", "1 is at work. Start 2 of these 9 now" in say(9), say(9))
os.environ["STAGE_LOAD"] = "999"
ok("other work fills the computer: it says so", "fewer are faster" in say(2), say(2))
os.environ["STAGE_LOAD"] = "0"
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
