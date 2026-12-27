#!/usr/bin/env python3
"""Faults planted into the storyboard and the table of the example film, one at a time: do the gates speakers, sides, idle, arrive and posture_cut find each of them, and are they silent about what is right?
About half a minute, costs nothing. The narrow questions have their own exam: cards.py exam cut (view, staging, retell, why)."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import importlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import material

work, bad = Path(tempfile.mkdtemp(prefix="story-")), 0
film = work / "film"
shutil.copytree(HERE.parent / "assets" / "example-film", film)
BOARD, TABLE = json.loads((film / "boards" / "1-stop.json").read_text()), json.loads((film / "film.json").read_text())


def ask(gate, change=None, table=None, second=None):
    """The gate on the example with one change. -> (weight, sentence)"""
    b, t = copy.deepcopy(BOARD), copy.deepcopy(TABLE)
    if change:
        change(b)
    if table:
        table({r["shot"]: r for r in t["shots"]})
    (film / "boards" / "1-stop.json").write_text(json.dumps(b))
    (film / "film.json").write_text(json.dumps(t))
    (film / "boards" / "2-next.json").unlink(missing_ok=True)
    if second:
        n = copy.deepcopy(BOARD)
        second(n)
        (film / "boards" / "2-next.json").write_text(json.dumps(n))
    m = material.Material(film)
    per = "cut" if gate == "posture_cut" else "scene"
    R = importlib.import_module(gate).look(m, m.pieces(per, ("103", "104")) if per == "cut" else m.pieces(per))
    r = max(R.values(), key=lambda q: q["weight"], default={"weight": 0, "say": ""})
    return r["weight"], r["say"]


def see(what, gate, weight, part="", **how):
    global bad
    w, said = ask(gate, **how)
    good = (w >= weight if weight else w == 0) and part in said
    bad += not good
    print(f"{'  good' if good else '  BAD '}  {gate:12}{what}" + ("" if good else f"   wanted {weight} {part!r}, got {w} {said!r}"))


def line(k, **new):
    return lambda b: b["lines"][k].update(new)


def add(**new):
    return lambda b: b["lines"].append(new)


def both(*F):
    return lambda b: [f(b) for f in F]


print("Nothing is planted")
for g in "speakers", "sides", "idle", "faces", "arrive", "posture_cut":
    see("the example is right", g, 0)

print("Speakers")
see("he answers while we look at her", "speakers", 2, "ann says", change=line(1, who="ann"))
see("a voice we do not know", "speakers", 2, "Whose voice", change=add(who="driver", first=20, stop=60, text="Anybody there?"))
see("two at once, for a second", "speakers", 2, "same time", change=add(who="ben", first=116, stop=150, text="What?"))
see("two at once, for half a second", "speakers", 2, "same time", change=add(who="ben", first=128, stop=165, text="What?"))
see("one person says two things at once", "speakers", 3, "two lines", change=add(who="ann", first=120, stop=160, text="Hello?"))
see("longer than the scene", "speakers", 3, "scene ends", change=line(2, first=600, stop=660))
see("most of the line lies over another picture", "speakers", 1, "longer than the shot", change=both(line(0, first=150, stop=200), lambda b: b["shots"][1].update(reason="NEW")))
see("interrupted, and the board says so", "speakers", 0, change=add(who="ben", first=128, stop=165, text="What?", over=True))
see("a voice through a door, and the board says so", "speakers", 0, change=add(who="driver", first=20, stop=60, text="Anybody there?", off="from the bus"))
see("a quick answer", "speakers", 0, change=add(who="ben", first=138, stop=165, text="What?"))
see("the line runs on over the listener", "speakers", 0, change=both(line(1, first=280, stop=330)))

print("Faces")
smiles = lambda b: b["shots"][2].update(alive=[[380, "Ann smiles at him"]])
face = lambda *q: lambda t: t["103"]["people"].__setitem__(1, {**t["103"]["people"][1], **dict(q)})
see("a smile that nobody has set", "faces", 2, "ann's face does not change", change=smiles)
see("the smile is set", "faces", 0, change=smiles, table=face(("changes", [[66, {"smile": .7}]])))
see("a change of the face at another moment", "faces", 2, change=smiles, table=face(("changes", [[10, {"smile": .7}]])))
see("a blink that nobody has set", "faces", 2, "a blink", change=lambda b: b["shots"][2].update(alive=[[380, "Ann blinks"]]))
see("the blink is set", "faces", 0, change=lambda b: b["shots"][2].update(alive=[[380, "Ann blinks"]]), table=face(("blinks", [70])))


def bare(near=None):
    """Nobody in shot 103 has a mood, and the camera stands near or far."""
    def change(t):
        for q in t["103"]["people"]:
            q.pop("changes", None), q.pop("face", None)
        if near:
            t["103"]["camera"] = near
    return change


see("somebody is seen large for six seconds, and the face is blank", "faces", 2, "the face is blank", table=bare({"on": "ann", "head": .3}))
see("the same, with the camera given as a window", "faces", 2, "the face is blank", table=bare([1900, 900, 1500]))
see("in a wide picture nobody reads a face", "faces", 0, table=bare([1900, 1080, 3700]))
see("a mood from the first picture on is enough", "faces", 0, table=lambda t: (bare({"on": "ann", "head": .3})(t), [q.update(face={"brow": "worried"}) for q in t["103"]["people"]]))

print("Sides")
def swap(b):
    b["setups"]["D"] = copy.deepcopy(b["setups"]["A"])
    P = b["setups"]["D"]["people"]
    P[0]["stands"], P[1]["stands"] = P[1]["stands"], P[0]["stands"]
    b["shots"][3]["setup"] = "D"
see("they have changed places in the last shot", "sides", 2, "other way round", change=swap)
see("the same, and the shot shows where they are now", "sides", 0, change=both(swap, lambda b: b["shots"][3].update(reason="WHERE")))
def same_way(b):
    b["shots"][1]["people"] = [{"who": "ben", "take": "ben-left"}]
    b["shots"][2]["people"] = [{"who": "ann", "take": "ann-left"}]
def charts(a, z):
    for n, t in ("ben-left", a), ("ann-left", z):
        (film / "charts" / f"{n}.json").write_text(json.dumps({"kind": "pose", "seen": {"looks": t}}))
charts(-40, -35)
see("both look to the left", "sides", 2, "both look", change=same_way)
charts(-40, 35)
see("they look at each other", "sides", 0, change=same_way)
charts(-40, 8)
see("one looks into the camera", "sides", 0, change=same_way)
see("she speaks to him and looks away", "sides", 1, "looks to the left", change=lambda b: b["shots"][0]["people"][0].update(changes=[[50, {"look": [-1, 0]}]]))

print("Somebody waits")
def long(n):
    def f(b):
        b["shots"][3]["stop"] += n
    return f
see("both stand 9 seconds more", "idle", 1, "neither speaks", change=long(216))
see("both stand 14 seconds more", "idle", 2, "neither speaks", change=long(336))
def third(b):
    for s in "A":
        b["setups"][s]["heads"]["carl"] = .1
    b["lines"] = []
    b["states"]["start"]["carl"] = {"posture": "stands"}
see("a third man stands there and nobody speaks", "idle", 1, "carl", change=third)
def far(b):
    third(b)
    b["setups"]["A"]["heads"]["carl"] = .04
    b["lines"] = BOARD["lines"]
see("somebody far away", "idle", 0, change=far)

print("How did they get there")
def leap(b):
    b["states"]["changes"] = [{"at": 312, "who": "ben", "what": "posture", "from": "stands", "to": "sits", "because": "he is tired"}]
see("he sits when we come back to him", "arrive", 2, "ben sits", change=leap)
def pops(b):
    b["shots"][3].update(reason="WHERE")
    b["states"]["changes"][0]["at"] = 456
see("she stands on the first picture after the cut", "arrive", 2, "ann stands", change=pops)
def coat(b):
    b["states"]["changes"].append({"at": 200, "who": "ann", "what": "wears", "from": "red jumper", "to": "a blue coat", "because": "it is cold"})
see("she wears a coat now", "arrive", 2, "blue coat", change=coat)
see("she wears a coat now, and says so", "arrive", 0, change=both(coat, lambda b: b["lines"].insert(2, dict(who="ann", first=318, stop=350, text="Good that I have my coat."))))
def elsewhere(b):
    b["setups"]["C"]["place"] = "barn"
see("a new place, and we do not see where we are", "arrive", 2, "new place", change=elsewhere)
def next_door(b):
    for u in b["setups"].values():
        u["place"] = "kitchen"
see("the next scene is in a kitchen", "arrive", 1, "How did they get there", second=next_door)
see("the same, and the board says how", "arrive", 0, second=both(next_door, lambda b: b["states"].update(meanwhile="we see her door and hear the key")))

print("In the drawings")
see("she stands already after the cut", "posture_cut", 3, "another posture", table=lambda R: R["104"]["people"][0].update({"from": -60}))
def sides(R):
    P = R["103"]
    P["people"], P["place"], P["camera"] = copy.deepcopy(R["104"]["people"][1:2]) + copy.deepcopy(R["104"]["people"][:1]), "stop_wide", R["104"]["camera"]
    P["people"][0].update(stands=[1207, 1905]), P["people"][0].pop("leaves", 0), P["people"][1].update(stands=[2633, 1905])
see("he is on the left and she on the right", "posture_cut", 2, "changed sides", table=sides)
import camera, pictures, slant
stage, small = pictures.Stage(), []
G = stage.get([("101", 100), ("102", 60), ("103", 60), ("104", 178), ("104", 30), ("102", 5)])
for (shot, f), im in G.items():
    B = [q["box"] for q in stage.m.people(shot, f).values()]
    t, n, spread = slant.upright(pictures.fit(im, slant.WIDE), B)
    ok_ = n < slant.LINES or spread >= slant.AGREE or abs(t) <= slant.LEAN
    lean = [slant.upright(pictures.fit(camera.turned(im, d), slant.WIDE)) for d in (6, -9)]
    found = [abs(q[0]) > slant.LEAN and q[1] >= slant.LINES and q[2] < slant.AGREE for q in lean]
    good = ok_ and (found[1] or shot == "103")               # 103 shows a meadow and one corner of a wall: too little to measure
    small += [found[0]] * (shot != "103")
    bad += not good
    print(f"{'  good' if good else '  BAD '}  slant       shot {shot}, picture {f}: straight as it is, found when the camera leans by 9 degrees" + ("" if good else f"   {t, n, spread} {lean}"))
stage.close()
bad += sum(small) < 4
print(f"{'  good' if sum(small) > 3 else '  BAD '}  slant       6 degrees are found in {sum(small)} of {len(small)}")
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
