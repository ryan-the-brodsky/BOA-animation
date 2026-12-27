#!/usr/bin/env python3
"""What lies somewhere stays there: one spot in metres, the right place and size in every painting, in every shot, until somebody takes it (lies.py, night/plan.py). About ten seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace as Some

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "stage")]
import attempts, board, lies
from night import checks, film, plan

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:700]}" if not yes else ""))


near = lambda a, b, spare: all(abs(x - y) <= spare for x, y in zip(a, b))


def refused(do, word):
    try:
        do()
    except (board.Wrong, film.Wrong) as e:
        return word in str(e)
    return False


home = Path(tempfile.mkdtemp(prefix="lies-")) / "film"
shutil.copytree(HERE.parent / "assets" / "example-film", home)
(home / "things").mkdir(exist_ok=True)
attempts.thing(home, "cup")
attempts.thing(home, "umbrella", 3.)
f = home / "boards" / "1-stop.json"
first = json.loads(f.read_text())


def told(more=(), change=None, where=f, **b):
    """The storyboard with things that lie there, as every program reads it: {shot: {name: row}}"""
    q = {**copy.deepcopy(first), **b}
    for i, rows in dict(more).items():
        q["shots"][i]["things"] = rows
    (change or (lambda q: None))(q)
    where.write_text(json.dumps(q))
    u = board.load(where)
    return [{lies.called(r): r for r in board.rows_of(u["setups"][s["setup"]], s, "things", "thing")} for s in u["shots"]]


CUP, HUNG = {"thing": "cup", "on": "ground", "spot": [.55, 4.6]}, {"thing": "umbrella", "spot": [.5, 4.4], "up": .5}
T = {n: json.loads((home / "places" / f"{n}.json").read_text()) for n in ("stop_wide", "stop_ann", "stop_ben")}

print("In every shot")
R = told(lies=[CUP])
seen = [0 <= (plan.seen_at(T[first["setups"][s["setup"]]["painting"]], CUP["spot"]) or [0, 9e9])[1] <= 2220 for s in first["shots"]]
ok("a cup is written down once and stands in every shot whose painting shows its spot, and in no other", [("cup" in r) for r in R] == seen and any(seen) and not all(seen), (R, seen))
ok("nothing changes in a storyboard without \"lies\"", told() == [{} for _ in first["shots"]])
one = T[first["setups"][first["shots"][0]["setup"]]["painting"]]
foot = next(((x / 10, y / 10, -u / 10) for u in range(5, 60) for x in range(-20, 60, 5) for y in range(10, 80, 5) if (at := plan.seen_at(one, [x / 10, y / 10], -u / 10)) and 200 < at[0] < 3600 and 2260 < at[1] < 2500), None)
hung = {"thing": "umbrella", "spot": list(foot[:2]), "up": foot[2]}
ok("a thing whose foot hangs below the picture is there if its upper end is in it", lies.shows(one, "", hung, set(), 1.) and not lies.shows(one, "", hung, set(), 0.), foot)
R = told({0: [{"thing": "cup", "changes": [[20, {"empty": True}]]}]}, lies=[CUP])
ok("a shot says only what changes: the cup stays where it was, and it stays empty", R[0]["cup"]["spot"] == CUP["spot"] and all(r["cup"]["state"] == {"empty": True} and r["cup"]["kept"] for r in R[1:] if "cup" in r) and "changes" not in R[3]["cup"], R)
R = told({0: [{"thing": "cup", "held": [[10, "ann left"]]}]}, lies=[CUP])
ok("she takes it: it begins where it stood", R[0]["cup"]["held"] == [[0, {"on": "ground", "spot": [.55, 4.6]}], [10, "ann left"]], R[0])
ok("after the cut it is in her hand, in every shot in which she is, and in no other", ["cup" in r for r in R] == [True, False, True, True] and R[2]["cup"]["held"] == [[0, "ann left"]] and "spot" not in R[3]["cup"], R)
R = told({0: [{"thing": "cup", "held": [[10, "ann left"]]}], 2: [{"thing": "cup", "held": [[40, {"on": "ground", "spot": [1.6, 4.5]}]]}]}, lies=[CUP])
ok("she puts it down elsewhere: there it stays", R[2]["cup"]["held"][0] == [0, "ann left"] and R[3]["cup"]["spot"] == [1.6, 4.5], R)
R = told({0: [{"thing": "cup", "out": True}]}, lies=[CUP])
ok("\"out\" takes it out of one shot only", "cup" not in R[0] and "cup" in R[3], R)
R = told(lies=[CUP], change=lambda q: q["states"].update(marks=[{"what": "cup", "is": "gone", "from": 2, "because": "the wind"}]))
ok("what is gone does not come back", "cup" in R[0] and "cup" not in R[3], R)
two = home / "boards" / "2-later.json"
told({3: [{"thing": "cup", "held": [[10, {"on": "ground", "spot": [1.6, 4.5]}]]}]}, lies=[CUP])
R = told(where=two, lies=["1-stop", HUNG])
ok("the next scene begins with what lay there at the end", R[0]["cup"]["spot"] == [1.6, 4.5] and "umbrella" in R[0], R[0])
two.unlink()
ok("a thing without a place is refused, and so is a storyboard that does not exist", refused(lambda: told(lies=[{"thing": "cup"}]), "spot") and refused(lambda: told(lies=["9-no"]), "no other storyboard"))
said = subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "check", str(f)], capture_output=True, text=True)
ok("board.py check says it in a sentence, without a crash", said.returncode and "no other storyboard" in said.stdout + said.stderr and "Traceback" not in said.stderr, said.stderr[-400:])

q = copy.deepcopy(first)
for k in "AC":                                                 # laid by hand into two paintings
    x, y = plan.seen_at(T[q["setups"][k]["painting"]], CUP["spot"])
    q["setups"][k]["things"] = [{"thing": "cup", "on": "ground", "x": x, "y": y}]
hand = board.by_hand(q, home)
ok("who lays a thing by hand into two paintings is given the finished row", len(hand) == 1 and near(json.loads(hand[0][1])["spot"], CUP["spot"], .02) and not board.by_hand({**q, "setups": {**q["setups"], "C": first["setups"]["C"]}}, home), hand)

print("In the painting")
told(lies=[CUP, HUNG])
board.film(home)
F = film.Film(home)
G = {}
for s in F.shots:
    s.arrange(1.)
    for t in s.things:
        G.setdefault(t.name, []).append((s, t))
ok("it stands on its spot in every painting", all(near(plan.metres(s.place.told, *t.at), CUP["spot"], .02) for s, t in G["cup"]), [(s.name, plan.metres(s.place.told, *t.at)) for s, t in G["cup"]])
size = [(t.size * plan.deep(s.place.told, CUP["spot"]) / plan.camera(s.place.told)[2] / s.camera.k) for s, t in G["cup"]]
ok("and it is as large as things are there: the same height in metres from everywhere", max(size) / min(size) < 1.02, size)
s, t = G["umbrella"][0]
who = {p.who: (round(p.away, 3), p.order) for p in s.persons}
ok("a thing that hangs before somebody is painted over them, behind somebody under them", all((t.order > o) == (t.away <= a + .004) for a, o in who.values()), (t.away, t.order, who))

print("One thing in another")
(home / "things" / "stand.py").write_text("""import skia as sk
HEADS = 2.1
def draw(c, state):
    c.drawRect([-120, -480, 120, 0], sk.Paint(AntiAlias=True, Color=0xff9a7440))
""", encoding="utf-8")
attempts.thing(home, "stick", 3.7, box="-20, -850, 20, 0", grip=-690)
STAND, STUCK = {"thing": "stand", "spot": [.55, 4.6]}, {"thing": "stick", "in": "stand"}


def film_of(lies):
    told(lies=lies)
    board.film(home)
    s = film.Film(home).shots[0]
    s.arrange(1.)
    return s, {t.name: t for t in s.things}


s, H = film_of([STAND, STUCK])
box, t = H["stand"], H["stick"]
ok("\"in\" is a place: it stands where the other one is", near(plan.metres(s.place.told, *t.base(0)), STAND["spot"], .1) and t.inside is box and t.free == s.n, (plan.metres(s.place.told, *t.base(0)), t.free))
seen, there, k = checks.alpha(s, 0, [t]) > .5, checks.alpha(s, 0, [box]) > .5, checks.SMALL
ok("what is in the stand is not seen, what stands out of it is", not (seen & there).any() and seen[:int(box.box().top() * k) - 1].sum() > 10, (int((seen & there).sum()), int(seen.sum())))
ok("  and nobody asks why it hangs there", not checks.insides(s, t) and not checks.insides(s, box), checks.insides(s, t))
x0, y0 = t.base(0)
m = s.place.head / t.away / .23                                # points in a metre


def lifted(up, aside, at=12):
    """A hand lifts it so many metres until picture 10, and goes aside from there on."""
    t.base = lambda f: (x0 + aside * m * min(max(f - 10, 0) / 10, 1), y0 - up * m * min(f / 10, 1))
    t.stands_in()
    return checks.insides(s, t)


ok("a hand that takes it aside before it is out is told how much is missing", (q := lifted(.2, .5)) and "through the side of the stand" in q[0][1] and "26 cm" in q[0][1], q)
ok("  a hand that lifts it over the edge first is not", not lifted(.6, .5) and t.free <= 10 and lifted(.6, .5) == [], t.free)
s, H = film_of([STAND, {"thing": "stick", "spot": [.55, 4.6], "up": .02}])
ok("two things in one place, and no word about it: a question", (q := checks.insides(s, H["stick"])) and "\"in\": \"stand\"" in q[0][1], q)
s, H = film_of([STAND, {"thing": "stick", "spot": [1.2, 4.6], "up": .02}])
ok("  beside each other: none", not checks.insides(s, H["stick"]), checks.insides(s, H["stick"]))
ok("in something that is not there: refused", refused(lambda: told(lies=[STUCK]), "no thing of that name"))

print("An empty hand")
s, _ = film_of([])
p = next(q for q in s.persons if q.who == "ben")
hands = [min(p.at_frame("grip", f, w)[0][0] for f in range(0, s.n, 4)) for w in ("left", "right")]
which = ("left", "right")[hands[0] > hands[1]]                 # the hand that is further left in the picture, free of the body
gx, gy = p.at_frame("grip", 0, which)[0]


def beside(heads):
    """A stick that stands so many heads beside this hand, in the picture."""
    told({0: [{"thing": "stick", "behind": "ben", "at": [(gx - heads * p.size - s.camera.w / 2) / s.camera.k + s.camera.x, (gy + 1.2 * p.size - s.camera.h / 2) / s.camera.k + s.camera.y]}]})
    board.film(home)
    q = film.Film(home).shots[0]
    q.arrange(1.)
    return checks.seems_held(q, next(t for t in q.things if t.name == "stick"))


ok("a stick stands just where an empty hand hangs: in the picture he holds it", (q := beside(0.)) and f"the {which} hand of ben is empty" in q[0][1], q)
ok("  with clear air between them: no word", not beside(.7), beside(.7))
told(lies=[CUP, HUNG])
table = home.with_name("table")                                # another film: a place is read once
shutil.copytree(home, table)
(table / "places" / "stop_wide.json").write_text(json.dumps({**T["stop_wide"], "tops": {"ground": [[0, 4], [1, 4], [1, 5], [0, 5]]}}))


def laid(spot):
    told(lies=[{**CUP, "spot": spot}], where=table / "boards" / "1-stop.json")
    board.film(table)
    s = film.Film(table).shots[0]
    s.arrange(1.)
    return s.things[0].at


ok("a spot beside the table is refused, with the corners of the table", refused(lambda: laid([1.4, 4.6]), "beside the ground") and near(plan.metres(T["stop_wide"], *laid([.9, 4.6])), [.9, 4.6], .02))
ok("inside and outside of a table that stands askew", plan.inside([[0, 0], [1, 1], [0, 2], [-1, 1]], [0, 1]) and plan.inside([[0, 2], [1, 1], [0, 0], [-1, 1]], [.4, 1]) and not plan.inside([[0, 0], [1, 1], [0, 2], [-1, 1]], [.8, .4]))
print("One size in every state")
(home / "things" / "door.py").write_text("""import skia as sk
HEADS = 9.
def draw(c, state):
    c.drawRect([-40, -160 if state.get("open") else -200, 40, 0], sk.Paint(AntiAlias=True, Color=0xff9a7440))
""", encoding="utf-8")
sys.path.insert(0, str(HERE / "gates"))
from gates import early_things
said = lambda *states: early_things.sizes(Some(home=home, shots=lambda: [{"shot": str(i + 1), "row": {"things": [{"thing": "door", "state": q}]}} for i, q in enumerate(states)]))
ok("a door that is drawn less high when it is open: after the cut it would be another door", (q := said({}, {"open": True})) and "160 high" in q[0] and "200 in shot 1" in q[0], q)
ok("  the same state twice: no word", not said({}, {}))

print("At a cut, in metres, whatever side it is seen from")


def cut(a, b):
    """What is said about the last picture before a cut and the first one after it, which has a painting of its own."""
    said = []
    checks.at_the_cut(Some(world=[{}, a], name="1", place="from the door"), Some(world=[b, {}], place="from the window"), lambda kind, text: said.append(f"{kind}: {text}"))
    return said


somebody = lambda at=(0., 0.), faces=0., hand=(.3, .2, .9): {"at": np.array(at), "faces": faces, "hips": 4., "wide": .4, "hands": {"left": np.array(hand)}}
lies_at = lambda at, held="": {"at": np.array(at), "held": held}
ok("nothing has happened: nobody asks", not cut({"mira": somebody(), "the hat": lies_at((1., 1., .8))}, {"mira": somebody(faces=20.), "the hat": lies_at((1.02, 1., .8))}))
ok("somebody has turned round with the cut", "turned by 132 degrees" in "".join(cut({"mira": somebody()}, {"mira": somebody(faces=132.)})), cut({"mira": somebody()}, {"mira": somebody(faces=132.)}))
ok("somebody stands a metre away", "1.0 m away" in "".join(cut({"mira": somebody()}, {"mira": somebody(at=(1., 0.), hand=(1.3, .2, .9))})))
ok("a hand is somewhere else", "44 cm away" in "".join(cut({"otto": somebody()}, {"otto": somebody(hand=(.3, .2, 1.34))})))
ok("a hat rises from the table with the cut", "already in the hand of otto, 68 cm away" in "".join(cut({"the hat": lies_at((0., 0., .8))}, {"the hat": lies_at((0., 0., 1.48), "otto")})), cut({"the hat": lies_at((0., 0., .8))}, {"the hat": lies_at((0., 0., 1.48), "otto")}))
ok("  a hand that closes round it where it lies: nobody asks", not cut({"the hat": lies_at((0., 0., .8))}, {"the hat": lies_at((.05, 0., .9), "otto")}))
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
