#!/usr/bin/env python3
"""The gates in front of the drawings (assets/stations/10-programs-early.json) with planted faults: films that are empty, half made or out of date, bad charts and bodies, events that nobody acts, necks, the swarm as a
gate with checkers that are played by this program, and the print that refuses. About two minutes, costs nothing.   selftest_early.py [quick]   leaves out what has to paint"""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import copy
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import numpy as np

import line
import material
import swarm

EXAMPLE, bad = HERE.parent / "assets" / "example-film", 0
work = Path(tempfile.mkdtemp(prefix="early-"))


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:900]}" if not yes else ""), flush=True)


def new(name):
    shutil.copytree(EXAMPLE, work / name)
    return work / name


def change(file, how):
    q = json.loads(file.read_text(encoding="utf-8"))
    how(q)
    file.write_text(json.dumps(q), encoding="utf-8")


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        code = f(*a)
    return code, out.getvalue()


def quick(film, only=None):
    """The gates that take no time: {gate: {key: result}} of what stands or waits."""
    M = material.Material(film)
    S, G = line.table()
    G = {n: g for n, g in line.wanted(M, G, line.words([])[0]).items() if g.get("quick")}
    line.refresh(M, G)
    _, faults, _ = line.standing(M, S, G)
    out = {n: {k: r for _, m, k, r in faults if m == n} for n in G}
    return out if only is None else out[only]


def orders(film):
    """The names of the pages after a round with nothing but the quick gates."""
    names, places = [n for n, g in line.table()[1].items() if g.get("quick")], [q["id"] for q in line.table()[0]]
    (film / "out/line/orders/given.json").unlink(missing_ok=True)      # nobody is at work
    _, said = quiet(line.round_, film, ["free", "only=" + ",".join(names)])
    return sorted((f.stem for f in (film / "out/line/orders").glob("*.md")), key=lambda n: (places.index(n.split("-")[0]), n)), said


def look(film, gate, key):
    """As in a round: every gate in a process of its own."""
    r = subprocess.run([sys.executable, "-B", str(HERE / "line.py"), "_one", str(film), gate], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stdout + r.stderr)
    return line.results(material.Material(film), gate).get(key, {})


print("What is not made yet")
film = work / "empty"
subprocess.run([sys.executable, "-B", str(HERE / "start.py"), "film", str(film), "Nothing yet"], capture_output=True)
O, said = orders(film)
ok("a new film: one order, for the planner", O == ["plan-1-first"], (O, said))
r = subprocess.run([sys.executable, "-B", str(HERE / "start.py"), "where", str(film)], capture_output=True, text=True)
ok("start.py where says what the line says", "still the empty form" in r.stdout and "next: The storyboard" in r.stdout and r.returncode == 1, r.stdout + r.stderr)
(film / "boards/1-first.json").unlink()
ok("no storyboard at all: the same order", orders(film)[0] == ["plan-1-first"])
change(film / "about.json", lambda q: q.update(scenes=["1-first", "2-kitchen"]))
ok("scenes that about.json names: an order for each", orders(film)[0] == ["plan-1-first", "plan-2-kitchen"], orders(film))
(film / "boards/1-first.json").write_text("{ this is no form")
ok("a storyboard that cannot be read stops nothing else", orders(film)[0] == ["plan-1-first", "plan-2-kitchen"], orders(film))

healthy = {n: list(R) for n, R in quick(new("example")).items() if R}
ok("the example film: nothing is missing but the recordings", healthy == {"voices": ["101", "102", "103"]}, healthy)
film = new("no-takes")
shutil.rmtree(film / "takes")
O = orders(film)[0]
ok("no takes: an order for each shot, and the voices beside them", [x for x in O if x.startswith("drawing-")] == [f"drawing-10{k}" for k in (1, 2, 3, 4)] and O[-1] == "sound-1-stop", O)
film = new("no-charts")
shutil.rmtree(film / "takes"), shutil.rmtree(film / "charts")
O = orders(film)[0]
ok("no charts either: the charts first, nobody draws yet", sum(x.startswith("pose-") for x in O) == 4 and not any(x.startswith("drawing") for x in O), O)
(film / "cast/ben.json").unlink()
O = orders(film)[0]
ok("nobody knows what Ben looks like: the person first, the shot with Ann alone goes on", "people-ben" in O and [x for x in O if x.startswith("pose-")] == ["pose-103"], O)
for f in (film / "places").glob("stop_ben*"):
    f.unlink()
ok("a place that is missing is painted beside the charts, the whole room by one", "place-stop" in orders(film)[0], orders(film))
(film / "film.json").unlink()
O = orders(film)[0]
ok("no film.json: the planner first, and nobody else", O == ["plan-1-stop"], O)
film = new("nothing-to-do")
change(film / "boards/1-stop.json", lambda b: (b["setups"]["C"]["people"][0].pop("take"), b["shots"][1]["people"][0].pop("take")))
(film / "film.json").unlink()
ok("somebody stands there and has nothing to do", list(quick(film, "parts")) == ["102-ben"], quick(film, "parts"))

print("What is out of date")
film = new("old")
t = json.loads(gzip.open(film / "takes/ann-turns.json.gz").read())
import chart
chart.whole(film / "takes/ann-turns.json.gz", {**t, "chart": chart.stamp(film / "charts/ann-turns.json")})
ok("a take that knows its chart is of now", not quick(film, "drawn"))
change(film / "charts/ann-turns.json", lambda q: q.update(note="only a note"))
ok("a note in a chart makes no drawing old", not quick(film, "drawn"), quick(film, "drawn"))
change(film / "charts/ann-turns.json", lambda q: q["drawings"][3].update(share=.44))
os.utime(film / "charts/ann-turns.json", (1, 1))
ok("one number of the chart has changed, whatever the clock says", list(quick(film, "drawn")) == ["ann-turns"], quick(film, "drawn"))
a = chart.stamp(film / "charts/ben-looks-up.json")
change(film / "charts/ben-looks-up.json", lambda q: q.update(of="ben-waits"))
b = chart.stamp(film / "charts/ben-looks-up.json")
change(film / "charts/ben-waits.json", lambda q: q["drawings"][0].update(name="waits, tired"))
ok("a movement that goes on from another one is old when that one is", len({a, b, chart.stamp(film / "charts/ben-looks-up.json")}) == 3 or a == b != chart.stamp(film / "charts/ben-looks-up.json"))
change(film / "cast/ben.json", lambda q: q["top"].update(colour="ffffff"))
ok("Ben has another shirt: his three takes are old", {"ben-waits", "ben-looks-up", "ben-reads-watch"} <= set(quick(film, "drawn")), quick(film, "drawn"))
chart.whole(film / "takes/ann-stands-up.json.gz", {**json.loads(gzip.open(film / "takes/ann-stands-up.json.gz").read()), "rough": True})
ok("a grey line test is no drawing", "grey" in quick(film, "drawn")["ann-stands-up"]["say"])
change(film / "boards/1-stop.json", lambda b: (b["shots"][1].update(stop=320), b["shots"][2].update(first=320)))
q = quick(film, "table")
ok("film.json is older than the storyboard", "102" in q["film"]["say"] and q["film"]["shots"] == ["101", "102", "103", "104"], q)

print("Storyboard, chart, body, movement")
film = new("bad")
ok("the storyboard of the example has only a question", look(film, "board", "1-stop")["weight"] == 1, look(film, "board", "1-stop"))
change(film / "boards/1-stop.json", lambda b: b["shots"][1].update(reason="VARIETY"))
ok("a cut without a reason", look(film, "board", "1-stop")["weight"] == 3 and "no reason from the list" in look(film, "board", "1-stop")["say"])
M = material.Material(film)
ok("the six charts of the example have no fault", not [k for k, r in line.look(M, "timing", line.table()[1]["timing"])[1].items() if r["weight"]])
change(film / "charts/ann-turns.json", lambda c: c["drawings"][-1].pop("hold"))
ok("a chart without a rest at the end", "needs \"hold\"" in look(film, "timing", "ann-turns")["say"])
change(film / "charts/ann-turns.json", lambda c: c.update(without={"rest": "so"}))
ok("a reason of one word is asked about", look(film, "timing", "ann-turns")["weight"] == 1)
made = dict(sunk=[(4, "left", .7)], short=[(4, "right", .2)], scoop={"left": 40}, still=(8, 12), after=.2, largest=.6, trunk=.5, card=[(2, 4, .8)], hang=[(3, .2)])
c = {**chart.load(EXAMPLE / "charts/ann-turns.json"), "kind": "gesture", "things": None}
kinds = {chart.note_of(t) for t in chart.check(c, made)}
ok("every message about a body belongs to a gate", set(made) <= kinds, sorted(set(made) - kinds))
film = new("body")
G = line.table()[1]
for g in "natural", "body", "movement":
    r = look(film, g, "ann-turns")
    ok(f"the example: the gate {g} has nothing against Ann who turns", r.get("weight") == 0 and not r.get("open"), r)


def spoil(c):
    p = c["drawings"][-1]["pose"]
    p.update(spine={"bend": -28, "lean": 34}, head={"turn": -60, "nod": -30})


change(film / "charts/ann-turns.json", spoil)
ok("a pose in which nobody was ever seen", look(film, "natural", "ann-turns")["weight"] == 2, look(film, "natural", "ann-turns"))
film = new("inside")
change(film / "charts/ann-turns.json", lambda c: c["drawings"][-1]["pose"].update({"left hand": {"to": [0, 0, 1.05]}}))
r = look(film, "body", "ann-turns")
ok("a hand inside the body, or a joint that nobody has", r["weight"] == 2 and {"sunk", "joint"} & set(r["numbers"]["kinds"]), r)
_, said = quiet(line.gate, film, ["101", "until=pose", "only=body"])
ok("whoever repairs the pose hears of it before handing in", "body ann-turns" in said and "FAULT" in said, said)
film = new("stiff")
change(film / "charts/ann-stands-up.json", lambda c: c.pop("leads"))
ok("no body is measured from a chart with faults, and the gate stays open", "open" in look(film, "body", "ann-stands-up"), look(film, "body", "ann-stands-up"))

print("Necks")
t = json.loads(gzip.open(EXAMPLE / "takes/ann-turns.json.gz").read())["people"]["ann"]
d, skin = t["drawings"][0], t["look"]["skin"]


def neck(up=0., wide=0., tell=swarm.neck_size):
    """The same drawing with the head so many heads higher on a longer neck, or with a neck so many heads wide."""
    q, T, (x, y) = copy.deepcopy(d), d["head"], d["face"]["points"]["chin"]
    head = {"face", "mouth", "hair"}
    is_head = lambda o: o[0] in head or o[0].startswith(("eye", "iris", "brow"))
    from bend import path
    paths, ops = list(q["paths"]), []
    for o in q["ops"]:
        if is_head(o):
            for i in (2, 3):
                if o[i] is not None:
                    paths.append(path(q["paths"][o[i]], lambda p: np.reshape(p, (-1, 2)) - [0, up * T]))
                    o = [*o[:i], len(paths) - 1, *o[i + 1:]]
        ops.append(o)
    w = (wide or .5) * T / 2
    paths.append(f"M{x - 8 - w:.1f} {y - .6 * T:.1f}L{x - 8 + w:.1f} {y - .6 * T:.1f}L{x - 8 + w:.1f} {y + .14 * T:.1f}L{x - 8 - w:.1f} {y + .14 * T:.1f}Z")
    first = next(i for i, o in enumerate(ops) if o[0] == "face" and o[1] == "fill")      # over the pullover. The back of the hair is painted long before it
    ops.insert(first, ["body", "fill", None, len(paths) - 1, skin, 0])
    P = {k: [a, b - up * T] for k, (a, b) in q["face"]["points"].items()}
    j = {**q["joints"], "skull on neck": [x - 8, q["joints"]["skull on neck"][1] - up * T], "neck": [x - 8, y + .1 * T]}
    return tell(swarm.neck_of({**q, "paths": paths, "ops": ops, "face": {**q["face"], "points": P}, "joints": j}, t["look"]))


N = neck(up=.1, wide=.5, tell=lambda n: n)
ok("a drawing of the skill tells the end of the skin, both sides and the neckline", {"cloth", "neck_l", "neck_r"} <= set(N) and N["neckline"] == "round", N)
ok("a neck that is half a head too long, and one that is a little too long", "too long" in str(neck(up=.5)) and "too long" in str(neck(up=.38)), (neck(up=.5), neck(up=.38)))
ok("a neck as thick as the head, and one that is a little too thick", "too thick" in str(neck(up=.2, wide=1.)) and "too thick" in str(neck(up=.2, wide=.85)), (neck(up=.2, wide=1.), neck(up=.2, wide=.85)))
ok("the same neck in its right size", not neck(up=.1, wide=.5), neck(up=.1, wide=.5))

from night import film as machine, night
if sys.argv[1:] != ["quick"]:
    print("The swarm as a gate")
    film, asked, wrong = new("swarm"), [], set()

    def checker(d, s):
        """Answers every page: the healthy letter, but for the arms in `wrong` the worst one."""
        for f in sorted((d / "tasks").glob("*.md")):
            if (d / "answers" / f"{f.stem}.json").exists():
                continue
            out = {}
            if f.stem.startswith("claims-"):                   # the stronger reader: what is claimed is so
                K = json.loads((d / "court.json").read_text())
                (d / "answers" / f"{f.stem}.json").write_text(json.dumps({q["id"]: ["the arm is wrong", "A"] for q in K.values() if q["page"] == f.stem}))
                continue
            for b in json.loads((d / "asked.json").read_text()):
                if f.stem in b["pages"]:
                    ask = swarm.FORM[b["kind"]]["ask"]
                    pick = max if (b["person"], b["picture"], b["kind"]) in wrong or (b["person"], b["kind"]) in wrong else min
                    out[f"{b['key']}-{b['kind']}"] = ["a drawing"] + [chr(65 + pick(range(len(q["answers"])), key=lambda i: q["answers"][i][1])) for q in ask]
                    asked.append(b["key"])
            (d / "answers" / f"{f.stem}.json").write_text(json.dumps(out))
        return 0
    swarm.run = checker
    M = material.Material(film)
    G = {"swarm": line.table()[1]["swarm"]}
    wrong.add(("ben", "arm"))
    quiet(line.checkers, M, G, ["101", "102"], ["light", "tokens=900000"])
    R = line.results(M, "swarm")
    J = json.loads((film / "out/swarm/joints.json").read_text())
    ok("the joints of a film of this skill have the neck", J and all({"neckline", "chin", "hair_top", "neck"} <= set(a) for q in J.values() for a in q.values()), str(J)[:500])
    ok("a wrong arm of Ben is a fault of Ben in both shots, with its picture", R["101-ben"]["weight"] == R["102-ben"]["weight"] == 2 and Path(R["102-ben"]["picture"]).exists() and "arm" in R["102-ben"]["say"] and "[the judge: the arm is wrong]" in R["102-ben"]["say"], R)
    ok("Ann is not blamed for it", R["101-ann"]["weight"] < 2, R["101-ann"])
    before = len(asked)
    quiet(line.checkers, material.Material(film), G, ["101", "102"], ["light", "tokens=900000"])
    ok("nobody is asked twice", len(asked) == before)
    M = material.Material(film)
    quiet(line.checkers, M, G, ["103"], ["light", "tokens=12000"])
    ok("what does not fit into the budget stays open", line.results(M, "swarm")["103-ann"]["open"], line.results(M, "swarm").get("103-ann"))

    print("Is it alive")
    M = material.Material(film)
    s, told = M.machine.shot("102"), M.shot("102")
    s.arrange(.25)
    r = {"acts": [night._acts(s, f) for f in range(s.n)]}
    ok("what the storyboard of the example promises happens", not night.kept(s, told, r), night.kept(s, told, r))
    lies = {**told, "alive": [[100, "Ben waves to somebody"]]}
    ok("an event that nobody acts", len(night.kept(s, lies, r)) == 1 and "no new drawing of ben" in night.kept(s, lies, r)[0][2], night.kept(s, lies, r))
    s, told = M.machine.shot("104"), M.shot("104")
    s.arrange(.25)
    r = {"acts": [night._acts(s, f) for f in range(s.n)]}
    ok("and if it is said of the wrong person", bool(night.kept(s, {**told, "alive": [[18, "Ben sits down"]]}, r)) and not night.kept(s, {**told, "alive": [[18, "Ann gets up"]]}, r))

print("An effect in a hand")
film = new("flame")
change(film / "film.json", lambda t: t["shots"][1].update(effects=[{"effect": "flame", "at": "ben left", "size": .3, "from": 0, "frames": 120}]))
s = machine.Film(film).shot("102")
s.arrange(.25)
fx, ben = next(q for q in s.items if type(q).__name__ == "Fx" and q.goes_with), next(q for q in s.persons if q.who == "ben")
grip = lambda f: ben.at_frame("grip", f, "left")[0]
way = lambda A, B: sum((x - y) ** 2 for x, y in zip(A, B)) ** .5
ok("a flame in a hand goes the way of the hand", way(fx._spot(4), fx._spot(60)) > 20 and abs(way(fx._spot(4), fx._spot(60)) * s.camera.k - way(grip(4), grip(60))) < 1, (fx._spot(4), fx._spot(60), grip(4), grip(60)))
change(film / "film.json", lambda t: t["shots"][1]["effects"][0].update(at="nobody left"))
from night import checks
said = [q.text for q in checks.check(machine.Film(film), {"102"})[0] if "neither a hand" in q.text]
ok("a hand that is not there is named, and the shot can still be painted", len(said) == 1 and machine.Film(film).shot("102").picture(4, .1).width() > 100, said)

print("A thing in a hand")
from night.drawing import Canvas, over_the_hand
film = new("held")
(film / "things").mkdir(exist_ok=True)
CARD = "import skia as sk\n\nHEADS = {h}\n\n\ndef draw(c, state):\n    c.drawRect([0, 0, 60, 100], sk.Paint(AntiAlias=True, Color=0xffe8d8a0))\n    c.grip(30, {g})\n"
card_ = lambda h, g: (film / "things" / "card.py").write_text(CARD.format(h=h, g=g))
card_(.6, 95)
change(film / "film.json", lambda t: (t["shots"][2].update(things=[{"thing": "card", "held": [[0, "ann right"]]}]), t["shots"][1].update(things=[{"thing": "card", "held": [[0, "ben left"]]}])))
s = machine.Film(film).shot("103")
s.arrange(.25)
off = {}
for f in (6, 60, 138):
    t, who = next(q for q in s.things if q.seen(f)), next(q for q in s.persons if q.there(f))
    x, y, _ = t.place(f)
    g = who.at_frame("grip", f, "right")[0]
    off[f] = way(((g[0] - s.camera.w / 2) / s.camera.k + s.camera.x, (g[1] - s.camera.h / 2) / s.camera.k + s.camera.y), (x, y)) / s.place.head
ok("what somebody holds goes on with the next take", max(off.values()) < .5, off)
import skia as sk
change(film / "film.json", lambda t: t["shots"][2]["things"][0].update(until=16))
s = machine.Film(film).shot("103")
s.arrange(.25)
ok("a thing that is gone does not come back with the next take", [(t.row["from"], t.row["until"]) for t in s.things] == [(0, 16)], [(t.row["from"], t.row.get("until")) for t in s.things])
change(film / "film.json", lambda t: t["shots"][2]["things"][0].pop("until"))
said = [q.text for q in checks.check(machine.Film(film), {"103"})[0] if "both hands hold" in q.text]
ok("and nobody takes the hand of the next take for a second hand", not said, said)
c = Canvas(zoom=1.)
for box, part in (((0, 0, 100, 100), "armR"), ((40, 0, 140, 100), "body")):
    c.drawRect(sk.Rect.MakeLTRB(*box), sk.Paint(AntiAlias=True, Color=0xffaa7829))
    c.ops[-1].part = part
veil = over_the_hand(c.ops, {"armR"}, sk.Matrix(), sk.Rect.MakeLTRB(-20, -20, 200, 200), 1.)
a = veil.image.toarray()[..., 3]
ok("the body that lies over a hand covers what the hand holds", a[int(50 - veil.y), int(90 - veil.x)] > 200 and (veil.x > 30 or a[int(50 - veil.y), int(20 - veil.x)] < 20), (veil.x, veil.y, a.shape))
seen_ = {"102": look(film, "things_seen", "102")}
ok("a card that looks out of the hand is seen", seen_["102"]["weight"] == 0, seen_["102"])
card_(.12, 50)
seen_ = {"102": look(film, "things_seen", "102")}
ok("a card that is smaller than the hand is not", seen_["102"]["weight"] == 2 and "nobody sees the card" in seen_["102"]["say"] and seen_["102"]["units"] == ["things"], seen_["102"])

print("Print and join")
film = new("print")
call = lambda *a: subprocess.run([sys.executable, "-B", str(HERE / "night/night.py"), a[0], str(film), *a[1:]], capture_output=True, text=True)
r = call("join")
ok("a film on which the line was never run is only told so", "never run" in r.stdout and "are not printed" in r.stdout, r.stdout + r.stderr)
change(film / "boards/1-stop.json", lambda b: (b["shots"][1].update(stop=320), b["shots"][2].update(first=320)))
r = call("print")
ok("film.json is older than a storyboard: no print, one line", r.returncode == 2 and "older than the storyboard 1-stop" in r.stdout, r.stdout + r.stderr)
shutil.copy(EXAMPLE / "boards/1-stop.json", film / "boards/1-stop.json")
M = material.Material(film)
material.write(M.out / "gates/movement.json", {"ann-turns": {"weight": 2, "say": "pushed", "print": next(line.mark(M, line.table()[1]["movement"], p) for p in line.pieces(M, line.table()[1]["movement"]) if p.key == "ann-turns"), "shots": ["101"], "back": "motion", "by": "program"}})
r = call("print")
ok("a gate stands on FAULT: no print", r.returncode == 2 and "on FAULT" in r.stdout and "movement ann-turns" in r.stdout, r.stdout + r.stderr)
r = call("join", "--anyway", "because")
ok("one word is no reason", r.returncode == 2 and "at least four words" in r.stdout, r.stdout + r.stderr)
r = call("join", "--anyway", "the client wants to hear the voices tonight")
quiet(line.done, film)
ok("with a reason it goes on, and the report says so", "goes on" in r.stdout and "hear the voices tonight" in (film / "out/line/report.md").read_text(), r.stdout + r.stderr)
(film / "out/strips").mkdir(parents=True, exist_ok=True)
(film / "out/strips/102_1920.mp4").write_bytes(b"old"), (film / "out/strips/102_1920.txt").write_text("of yesterday")
r = call("join")
ok("a strip of yesterday", "strips of 102 are out of date" in r.stdout, r.stdout + r.stderr)
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
