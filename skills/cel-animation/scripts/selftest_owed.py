#!/usr/bin/env python3
"""What the storyboard owes to whoever draws (owed.py, gates/owes.py, gates/clocks.py): each question finds the fault that was planted for it and leaves the right plan alone, the side of a hand is held against the bodies of the stage, and what the plan says stands in
the order of whoever draws. About half a minute, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import copy
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "stage")]
import board
import line
import owed
from material import Material

bad, work = 0, Path(tempfile.mkdtemp(prefix="owed-")).resolve()
EXAMPLE = HERE.parent / "assets" / "example-film"
BOARD = json.loads((EXAMPLE / "boards" / "1-stop.json").read_text(encoding="utf-8"))


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:900]}" if not yes else ""), flush=True)


def film(name, drawn=False):
    """The example film. Without drawn nobody has made a take, a painting or a person yet: then everything is asked."""
    home = work / name
    shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("*.mp4", "strips", "out"))
    if not drawn:
        shutil.rmtree(home / "takes")
        shutil.rmtree(home / "charts")
        for f in (home / "places").glob("stop_*"):
            f.unlink()
    return home


def write(home, b, name="1-stop"):
    (home / "boards" / f"{name}.json").write_text(json.dumps(b), encoding="utf-8")


def ask(gate, home):
    """What a gate says about this film as it is now: {scene: sentence}"""
    M = Material(home)
    return {k: r["say"] for k, r in line.look(M, gate, line.table()[1][gate])[1].items() if r["weight"]}


def planted(gate, what, change, words, home=None):
    b = copy.deepcopy(BOARD)
    change(b)
    write(home or plain, b)
    R = ask(gate, home or plain)
    ok(what, all(w in " ".join(R.values()) for w in ([words] if isinstance(words, str) else words)) if words else not R, R)
    write(home or plain, BOARD)


def page(home, station, unit, u, shots=("101",), say="something"):
    M = Material(home)
    S, G = line.table()
    return line.order(M, S, G, next(s for s in S if s["id"] == station), unit, u, [(3, "board", "1-stop", {"say": say, "shots": list(shots)})], {})[0]


GATES = ("clocks", "handlines", "keyposes", "necklines", "models", "lightline", "floorplan", "crowd", "pictureplan", "specials", "garments", "address", "quiet")
shot = lambda b, n: b["shots"][n - 1]
start = lambda b, who: b["states"]["start"][who]
try:
    print("Which side of a hand one sees")
    RULE = [("left", "in", "the back"), ("left", "down", "the edge with the little finger"), ("left", "up", "the edge with the thumb"), ("right", "in", "the palm"), ("right", "down", "the edge with the thumb"), ("right", "up", "the edge with the little finger")]
    ok("somebody looks to the left and stretches a hand forward: the six rules of the hand", all(owed.side(k, -90, palm, "front")[1].startswith(sees) and owed.side(k, -90, palm, "front")[0] is (k == "left") for k, palm, sees in RULE), [owed.side(k, -90, p, "front") for k, p, _ in RULE])
    ok("looking to the right it is the other arm that is nearer, and the other way round", all(owed.side("right" if k == "left" else "left", 90, palm, "front")[1].startswith(sees) for k, palm, sees in RULE))
    ok("a hand that points at us shows its tips, and a hand on the own chest its back", owed.side("left", 0, "down", "front")[1].startswith("the fingertips") and owed.side("right", 0, "back", "in")[1].startswith("the back"))
    import numpy as np
    import stage
    n, wrong = 0, []
    for turned in (-90, -40, 0, 60):
        for which, q in ("left", 1), ("right", -1):
            for palm, points, to in ("down", "front", (q * .2, .45, 1.2)), ("in", "up", (q * .12, .2, 1.45)), ("back", "in", (q * .05, .25, 1.25)):
                sc = stage.Scene({"people": [{"who": "man", "pose": "stand", "face": turned, f"{which} hand": {"to": ("own", *to), "shape": "flat", "palm": palm, "fingers": {"front": "forward"}.get(points, points)}}]}, {})
                sc.build()
                h = stage.hand_frame(sc.people[sc.names[0]], "L" if which == "left" else "R")
                P, F, T = (np.array([h[k][0], h[k][2], -h[k][1]]) for k in ("palm", "fingers", "thumb_side"))
                if P @ np.array(owed.way(palm, turned, which)) < .75 or F @ np.array(owed.way(points, turned, which)) < .75:
                    continue                                   # no arm gets there: the stage has taken another way
                V = {"the palm": P[2], "the back of the hand": -P[2], "the edge with the thumb": T[2], "the edge with the little finger": -T[2], "the fingertips": F[2], "the wrist": -F[2]}
                n, best, said = n + 1, max(V, key=V.get), owed.side(which, turned, palm, points)[1]
                if best not in said and V[best] - max(v for k, v in V.items() if k in said) > .15:
                    wrong.append((turned, which, palm, points, best, said))
    ok(f"the same as on {n} posed bodies of the stage", n > 15 and not wrong, (n, wrong))

    print("A plan that says everything")
    plain, finished = film("plain"), film("finished", drawn=True)
    (plain / "models").mkdir()
    (plain / "models" / "judge.jpg").write_bytes(b"x")
    ok("the example film, nothing of it drawn: no question is left", not any(ask(g, plain) for g in GATES), {g: ask(g, plain) for g in GATES})
    M = Material(finished)
    c = owed.scene(M, "1-stop")
    ok("the floor plan and the paintings agree on which way somebody is turned", [owed.by_the_floor(M, c, i, w) for i, w in ((0, "ann"), (0, "ben"), (1, "ben"), (2, "ann"))] == [46, -44, -2, 43])
    bare = copy.deepcopy(BOARD)
    for q in [*bare["setups"].values(), *bare["shots"], *bare["states"]["start"].values(), bare]:
        for k in board.TOLD:
            q.pop(k, None)
    write(finished, bare)
    ok("a finished film that never had these words: nobody asks for them", not any(ask(g, finished) for g in GATES), {g: ask(g, finished) for g in GATES})
    write(plain, bare)
    R = {g: ask(g, plain) for g in GATES}
    ok("the same plan with nothing drawn: hands, poses, necks, faces and light are missing", all(R[g] for g in ("handlines", "keyposes", "necklines", "models", "lightline", "pictureplan", "address")) and not R["clocks"] and not R["floorplan"] and not R["crowd"], R)
    write(plain, BOARD)

    print("The picture, and what only some pictures need")
    because = lambda n, t, **more: lambda b: shot(b, n).update(because=t, **more)
    pic = lambda b, k="D": b["setups"][k]["picture"]
    planted("pictureplan", "nobody has said what the picture is", lambda b: b["setups"]["C"].pop("picture"), ["set-up C", "first; lightest", '"heads"'])
    planted("pictureplan", "one head without its ground", lambda b: pic(b)["heads"].pop("ben"), ["set-up D", "heads of ben"])
    planted("pictureplan", "two people, and nobody has said what lies between them", lambda b: pic(b).pop("gap"), "gap (how wide")
    planted("pictureplan", "a light without hard or soft", lambda b: pic(b, "B").update(light="one, from the left, over hair and cheek"), "light")
    planted("pictureplan", "several lights, and none leads", lambda b: pic(b, "B").update(light="several, soft: the sky, a lamp, the snow"), "light")
    planted("pictureplan", "a shot says only what is different", because(3, "what she does matters more", picture={"first": "her hands"}), "")
    planted("specials", "tears without a word more", because(3, "she looks at the road and her tears fall"), ["shot 103", '"tears"', "from which eye"])
    planted("specials", "  and with it", because(3, "her tears fall", special={"tears": {"ann": "from the left eye, along the nose, gathers at the chin and falls"}}), "")
    planted("specials", "  a letter that somebody tears up is none", because(3, "she tears the ticket up, he cries out"), "")
    planted("specials", "they hold each other", because(4, "ann embraces ben"), ["shot 104", '"contact"', "who gives way"])
    planted("specials", "  who holds her cup holds nobody", because(4, "ben holds her cup, and ann pushes her hair back"), "")
    planted("specials", "one eye closes", because(2, "he winks before he looks at the watch"), '"alone"')
    planted("specials", "wind in the hair", because(3, "she waits", wind=.8), '"hair"')
    planted("specials", "somebody kneels", lambda b: shot(b, 1)["poses"]["ann"][0].update(pose="kneels before the bench, chin low"), '"ground"')
    planted("garments", "a hat, and nobody knows where its shadow lies", lambda b: start(b, "ben").update(wears="a wide straw hat", garment="it sits far back and leans to the left, one sees the hair"), ["straw hat", "shadow on the face"])
    planted("garments", "  and with it", lambda b: start(b, "ben").update(wears="a wide straw hat", garment="it leans to the left and covers the brow, its shadow lies over both eyes"), "")

    print("Hands")
    hand = lambda b: shot(b, 2)["hands"]["ben"]["left"]
    planted("handlines", "a large hand without a line", lambda b: shot(b, 2).pop("hands") and b["setups"]["C"].pop("hands"), ["shot 102", "the left and the right hands of ben do", '"palm"'])
    planted("handlines", "only one of the two", lambda b: b["setups"]["C"].pop("hands"), "what the right hand of ben does")
    planted("handlines", "none, and nobody says why", lambda b: b["setups"]["B"]["hands"].update(ann="none"), "is no line")
    planted("handlines", "the palm faces where the fingers point", lambda b: hand(b).update(palm="in"), "stand across each other")
    planted("handlines", "a word that is no direction", lambda b: hand(b).update(points="to the left"), "is one of up, down")
    planted("handlines", "nobody says what it touches", lambda b: hand(b).update(touch="the watch"), "touch: too short")
    planted("handlines", "a cup is in a hand that is not in the picture", lambda b: shot(b, 2).update(things=[{"thing": "cup", "held": [[0, "ben right"]]}]), "holds the cup")
    planted("handlines", "small hands need no line", lambda b: [b["setups"][k]["heads"].update({w: .1 for w in b["setups"][k]["heads"]}) or b["setups"][k].pop("hands") for k in "BC"] and shot(b, 2).pop("hands"), "")
    planted("handlines", "  but they do when the camera goes near", lambda b: (b["setups"]["A"].update(master=True), shot(b, 1).update(to=[1207, 1000, 1800])), "shot 101")
    P = json.loads((plain / "places" / "stop.plan.json").read_text(encoding="utf-8"))
    (plain / "places" / "stop.plan.json").unlink()
    planted("handlines", "nobody knows to which side he is turned", lambda b: (shot(b, 2)["hands"]["ben"].pop("turned"), shot(b, 2).pop("poses")), "to which side is ben turned")
    (plain / "places" / "stop.plan.json").write_text(json.dumps(P), encoding="utf-8")
    planted("handlines", "  the floor plan knows it", lambda b: (shot(b, 2)["hands"]["ben"].pop("turned"), shot(b, 2).pop("poses")), "")

    planted("handlines", "hands not seen is a full answer", lambda b: b["setups"]["B"]["hands"].update(ann="hands not seen"), "")
    planted("handlines", "  so is arms down, also with a thing in the hand", lambda b: (b["setups"]["B"]["hands"].update(ann="arms down"), shot(b, 3).update(things=[{"thing": "cup", "held": [[0, "ann right"]]}])), "")
    planted("handlines", "  but nobody holds a cup in a hand that is not seen", lambda b: (b["setups"]["B"]["hands"].update(ann="hands not seen"), shot(b, 3).update(things=[{"thing": "cup", "held": [[0, "ann right"]]}])), "holds the cup")

    print("For whom, and where the drawing goes")
    planted("quiet", "a hand does something, and nobody says for whom", lambda b: hand(b).pop("for"), ["shot 102, ben left: for whom?", "arms down"])
    planted("quiet", "  for the audience", lambda b: hand(b).update({"for": "the audience: they should see the watch"}), "is for effect")
    planted("quiet", "  to look lively", lambda b: hand(b).update({"for": "ann: so that he looks more expressive"}), "is for effect")
    planted("quiet", "  a name and no reason", lambda b: hand(b).update({"for": "ann"}), "needs both")
    planted("quiet", "arms that fly about", lambda b: shot(b, 4)["poses"]["ben"][1].update(pose="throws up both arms and turns"), ["Arms fly about", "shot 104, ben", "throws up both arms"])
    planted("quiet", "  the plan says for whom", lambda b: shot(b, 4)["poses"]["ben"][1].update({"pose": "throws up both arms and turns", "for": "ann: she walks out before the bus"}), "")
    planted("quiet", "  in a dance nobody asks", lambda b: shot(b, 4).update(fluid="she dances for joy") or shot(b, 4)["poses"]["ann"][1].update(pose="spreads her arms, spins"), "")
    planted("address", "no place for the drawing", lambda b: shot(b, 3).pop("detail"), ["shot 103: which one place", "Few, clear, uneven"])
    planted("address", "  two places", lambda b: shot(b, 3).update(detail="the eyes and the hands: both matter very much"), "is not one place")
    planted("address", "  folds because it looks richer", lambda b: shot(b, 3).update(folds={"sleeve": "it looks richer with more"}), "nothing pulls there")
    planted("address", "  nobody says what stays empty", lambda b: shot(b, 3).pop("bare"), "what stays empty on purpose?")
    planted("address", "  said once in the set-up for all its shots", lambda b: b["setups"]["B"].update({k: shot(b, 3).pop(k) for k in ("detail", "folds", "bare")}), "")
    about = plain / "about.json"
    kept = about.read_text(encoding="utf-8")
    b = copy.deepcopy(BOARD)
    shot(b, 3).pop("detail")
    hand(b).pop("for")
    shot(b, 4)["poses"]["ben"][1].update(pose="throws up both arms and turns")
    write(plain, b)
    heavy = lambda: [line.look(M, g, line.table()[1][g])[1]["1-stop"]["weight"] for M in [Material(plain)] for g in ("address", "quiet")]
    was = heavy()
    about.write_text(json.dumps({**json.loads(kept), "begun": "2026-12-28"}), encoding="utf-8")
    ok("a film from before these questions gets hints, one that was begun since is refused", (was, heavy()) == ([1, 1], [2, 2]), (was, heavy()))
    hand(b)["for"] = "ann: she has asked for the bus"
    write(plain, b)
    ok("  words about flying arms alone are never more than a hint", heavy() == [2, 1], heavy())
    about.write_text(kept, encoding="utf-8")
    write(plain, BOARD)

    print("Key poses")
    planted("keyposes", "she gets up, and nobody says how", lambda b: shot(b, 4)["poses"].pop("ann"), ["shot 104: ann acts and has no key pose", '"weight"'])
    planted("keyposes", "from sitting to standing in one pose", lambda b: shot(b, 4)["poses"].update(ann=shot(b, 4)["poses"]["ann"][:1]), "two key poses at least")
    planted("keyposes", "no weight", lambda b: shot(b, 2)["poses"]["ben"][1].pop("weight"), "ben, pose 2: weight too short or missing")
    planted("keyposes", "one number for hips and shoulders", lambda b: shot(b, 2)["poses"]["ben"][0].update(turned=-35), "hips and shoulders")
    planted("keyposes", "she sits, and nobody says what the seat does", lambda b: [p.pop("seat") for p in shot(b, 1)["poses"]["ann"]], '"seat"')
    planted("keyposes", "he only stands there, and one sees him from head to foot", lambda b: b["setups"]["A"].pop("poses"), ["shot 101: one sees ben to the waist or farther", "easier pose"])
    planted("keyposes", "  of a head and shoulders nobody asks that", lambda b: (b["setups"]["A"].pop("poses"), b["setups"]["A"]["heads"].update(ben=.4)), "")
    lap = lambda t: lambda b: shot(b, 1)["poses"]["ann"][0].update(lap=t) if t else shot(b, 1)["poses"]["ann"][0].pop("lap")
    planted("keyposes", "she sits, and nobody says what covers her lap", lap(""), ["ann sits, and what covers the lap?", "covered (something lies over it"])
    planted("keyposes", "  from the front, without a reason", lap("open: both thighs"), "what covers the lap?")
    planted("keyposes", "  from the front, because she sits like a statue", lap("open: she sits like a statue and does not dare to lean, that is the joke"), "")

    print("Necks and faces")
    planted("necklines", "nothing about a neck", lambda b: start(b, "ann").pop("neck"), ["ann: nobody has said what lies at the neck", "none (no collar"])
    planted("necklines", "a word that is none of the four", lambda b: start(b, "ben").update(neck="a green collar like a cushion"), "begins with none of shut")
    planted("necklines", "a collar on a jumper with a round neckline", lambda b: start(b, "ann").update(neck="shut: a high collar with two hooks"), "round neckline")
    planted("models", "nobody has said where a new face comes from", lambda b: start(b, "ben").pop("model"), ["ben: nobody has said which picture", "never the likeness"])
    planted("models", "whiskers, and the plan says plain", lambda b: start(b, "ben").update(wears="green shirt, grey whiskers"), 'speaks of "whiskers"')
    planted("models", "a picture that is not there", lambda b: start(b, "ben").update(model="models/other.jpg: from the ear to the mouth, short"), "no picture 'models/other.jpg'")
    planted("models", "a picture, and nobody says what is taken from it", lambda b: start(b, "ben").update(model="models/judge.jpg"), "what is taken from models/judge.jpg")
    planted("models", "a picture and how it sits there", lambda b: start(b, "ben").update(wears="green shirt, grey whiskers", model="models/judge.jpg: from the ear down to the corner of the mouth, short and flat"), "")

    print("Light and floor")
    planted("lightline", "a place without its sentence", lambda b: b.pop("places"), ["stop: light, dark, free, stands", '"dark": what lies in it'])
    planted("lightline", "seven things stand there", lambda b: b["places"]["stop"].update(stands=list("abcdefg")), "7 things stand there, at most 5")
    planted("lightline", "nobody says where the floor is free", lambda b: b["places"]["stop"].pop("free"), "free too short or missing")
    (plain / "places" / "stop.plan.json").rename(plain / "kept.json")
    planted("floorplan", "four shots in one place and no plan from above", lambda b: None, ["4 shots play in stop, and it has no floor plan", "cel places new"])
    planted("floorplan", "no plan can show it, and the storyboard says why", lambda b: b["places"]["stop"].update(plan="none: he falls through the sky"), "")
    (plain / "kept.json").rename(plain / "places" / "stop.plan.json")
    planted("floorplan", "a painted side that is no view of the plan", lambda b: b["setups"]["B"].update(painting="stop_back"), "stop_back: no such view in the plan of stop. There are: stop_wide")

    def third(b):
        b["states"]["start"]["carl"] = {**start(b, "ben")}
        b["setups"]["A"]["people"].append({"who": "carl", "take": "carl-waits", "stands": [2000, 1905]})
        b["setups"]["A"]["heads"]["carl"] = .1
    planted("floorplan", "somebody of whom the plan does not say where they stand", third, "the plan does not say where carl stands")
    (plain / "places" / "stop.plan.json").write_text(json.dumps({**P, "people": {**P["people"], "carl": {"at": [.4, 4.6], "faces": "south"}}}), encoding="utf-8")
    planted("floorplan", "by the plan he stands before the camera, and he is not in the picture", third, ["shot 103: by the plan carl stands", "gone carl"])
    planted("floorplan", "  the shot says why not", lambda b: (third(b), shot(b, 3).update(meant={"gone carl": "we see her as he sees her"}), shot(b, 2).update(meant={"gone carl": "we see him as she sees him"}), shot(b, 4).update(meant={"gone carl": "only the two of them count now"})), "")
    planted("floorplan", "  or he has gone by the ledger", lambda b: (third(b), start(b, "carl").update(place="at the wall"), b["states"]["changes"].insert(0, {"at": 160, "who": "carl", "what": "place", "from": "at the wall", "to": "round the corner", "because": "he goes home"})), "")
    (plain / "places" / "stop.plan.json").write_text(json.dumps(P), encoding="utf-8")

    side_by_side = lambda *x: {**P, "people": {**P["people"], **{w: {"at": [v, 4.6], "faces": "south"} for w, v in zip(("ann", "ben", "carl"), x)}}}
    spread = lambda *x: (plain / "places" / "stop.plan.json").write_text(json.dumps(side_by_side(*x)), encoding="utf-8")
    alone = lambda b: (third(b), [shot(b, n).update(meant={"gone carl": "the other one looks", "gone ann": "he looks", "gone ben": "she looks"}) for n in (2, 3, 4)])
    spread(-1.1, 0., 1.15)
    planted("floorplan", "three people like fence posts", alone, "ann, ben, carl stand in a row at equal distances")
    planted("floorplan", "  the shot says why", lambda b: (alone(b), shot(b, 1).update(meant={"row": "they wait in a queue that nobody admits"})), "")
    spread(-1.1, -.75, 1.15)
    planted("floorplan", "  two of them close together, one apart", alone, "")
    (plain / "places" / "stop.plan.json").write_text(json.dumps(P), encoding="utf-8")
    again = lambda **heads: lambda b: b["setups"].update({k: {**copy.deepcopy(b["setups"]["A"]), "master": False, "heads": {"ann": .2, "ben": .2, **(heads if k == "E" else {})}} for k in "DE"})
    planted("floorplan", "three set-ups with two people, and all of them in one plane", again(), ["set-ups A, D, E", "the back of a head at the edge"])
    planted("floorplan", "  in one of them the shoulder of the listener is near", again(ben=.32), "")

    print("A crowd")
    GROUP = {"the market": {"the baker": {"look": "round, flour on the left sleeve", "habit": "weighs everything in his hand"}, "the twins": {"look": "small, one coat for both", "habit": "whisper behind a hand"}}}
    CROWD = {"front": ["the baker", "the twins"], "behind": "14 more in two dense groups, darker", "free": "the way from the kerb to the sign", "does": {"the baker": "turns his head first"}}

    def crowd(b, groups=GROUP, **more):
        b["crowds"] = copy.deepcopy(groups)
        shot(b, 1).update(because="where we are: evening, a crowd waits for the bus", crowd={**copy.deepcopy(CROWD), **more})
    planted("crowd", "a crowd, and nobody says who they are", lambda b: shot(b, 1).update(because="where we are: evening, a crowd waits for the bus"), ['shot 101 speaks of "crowd"', '"habit"'])
    planted("crowd", "people with names, the others behind them, the free floor", crowd, "")
    planted("crowd", "somebody whom the group does not know", lambda b: crowd(b, front=["the baker", "the smith"]), "the smith: not in the group")
    SMITH = {"the market": {**GROUP["the market"], "the smith": {"look": "tall, a burnt apron", "habit": "counts under his breath"}}}
    planted("crowd", "three in front, and nobody says who stands with whom", lambda b: crowd(b, SMITH, front=["the baker", "the twins", "the smith"]), ["who stands with whom?", "somebody alone"])
    planted("crowd", "  two over one another, one alone", lambda b: crowd(b, SMITH, front=["the baker", "the twins", "the smith"], knots=[["the baker", "the twins"], ["the smith"]]), "")
    planted("crowd", "ten whole people", lambda b: crowd(b, front=["the baker"] * 10), "10 people stand in front")
    planted("crowd", "nobody says how many stand behind them", lambda b: crowd(b, behind=""), '"behind"')
    planted("crowd", "seven seconds, and nobody does anything", lambda b: crowd(b, does={}), "longer than four seconds")
    planted("crowd", "a name without a habit", lambda b: crowd(b, {"the market": {**GROUP["the market"], "the baker": {"look": "round, flour on the left sleeve"}}}), "the baker of \"the market\" needs a look and a habit")
    planted("crowd", "a crowd that one only hears", lambda b: shot(b, 1).update(because="a crowd behind the wall", crowd="none: one only hears them through the wall"), "")

    print("Clocks")
    of = lambda b, n, who: next(q for q in shot(b, n)["people"] if q["who"] == who)
    cup = lambda **q: lambda b: shot(b, 1).update(things=[{"thing": "cup", "on": "ground", **q}])
    planted("clocks", "a face that changes on picture 90 and then on 40", lambda b: of(b, 1, "ann").update(changes=[[90, {"brow": "worried"}], [40, {"look": [1, 0]}]]), ['"changes" of ann', "run backwards (90, 40)"])
    planted("clocks", "a movement that is over before the shot begins", cup(path=[[-30, 500, 1900, 0], [-6, 900, 1900, 0]]), "over before the shot begins")
    planted("clocks", "one that begins when the shot is over", lambda b: of(b, 2, "ben").update(changes=[[160, {"brow": "worried"}]]), "begins on picture 160, and the shot has 144")
    planted("clocks", "a glide of two pictures", cup(path=[[20, 500, 1900, 0], [22, 1500, 1900, 0]]), "nobody has seen it go")
    planted("clocks", "  the same thing thrown", cup(path=[[20, 500, 1900, 0], [22, 1500, 1900, 0]], begins="thrown"), "")
    planted("clocks", "a card for one second", lambda b: shot(b, 1).update(things=[{"thing": "title-card", "x": 900, "y": 900, "from": 10, "until": 34}]), "it is there for 1.0 s, and nobody reads it")
    planted("clocks", "  and for two and a half", lambda b: shot(b, 1).update(things=[{"thing": "title-card", "x": 900, "y": 900, "from": 10, "until": 70}]), "")
    planted("clocks", "seven words in two seconds", lambda b: shot(b, 1).update(things=[{"thing": "title-card", "x": 900, "y": 900, "from": 10, "until": 58, "state": {"text": "The last bus went at half past nine"}}]), "nobody reads it in less than 2.9")
    planted("clocks", "a cup that is there to picture 40 in the set-up, and from 60 to 100 in the shot", lambda b: (b["setups"]["A"].update(things=[{"thing": "cup", "on": "ground", "x": 620, "until": 40}]), shot(b, 1).update(things=[{"thing": "cup", "from": 60, "until": 100}])), "")
    planted("clocks", "  and one that is gone before it comes", cup(**{"from": 60, "until": 40}), "it is there from picture 60 to 40")
    planted("clocks", "a cup that goes to and fro for ever", cup(path=[[k * 20, 500 + 300 * (k % 2), 1900, 0] for k in range(7)]), "goes to and fro without an end")
    planted("clocks", "a body that never stops", lambda b: of(b, 1, "ann").update(lives={"drift": 1}), "moves this body without an end")
    planted("clocks", "  she has just run, and the shot says so", lambda b: (of(b, 1, "ann").update(lives={"drift": 1}), shot(b, 1).update(meant={"drift ann": "she has just run"})), "")
    planted("clocks", "a camera that needs no time", lambda b: shot(b, 1).update(camera={"kind": "follow", "who": "ann", "first": 60, "stop": 61}), "a way of less than 3 pictures is a cut")
    planted("clocks", "a change of the ledger behind the end of the scene", lambda b: b["states"]["changes"][0].update(at=700), "it changes on picture 700")

    planted("clocks", "a field of another form: the line goes on and says so", lambda b: b["setups"]["C"].update(heads=[["ben", .3]]), "cannot be read")
    planted("handlines", "  the same for the hands", lambda b: b["setups"]["C"].update(heads=[["ben", .3]]), "has another form than it should")

    print("A shot that flows")
    found = lambda: [x for x in board.found(plain / "boards" / "1-stop.json")[2] if "flow" in x[2]]
    for what, change, word in (("184 pictures of it", lambda b: shot(b, 4).update(fluid="she dances for joy"), "it flows for 184 pictures"), ("120 are right", lambda b: (shot(b, 4).update(fluid="she dances for joy", stop=576), b["lines"].clear()), ""),
                               ("two of them side by side", lambda b: (shot(b, 3).update(fluid="why"), shot(b, 4).update(fluid="why")), "side by side"), ("a waltz that nobody has called so", lambda b: shot(b, 4)["alive"][0].__setitem__(1, "she waltzes round the sign"), '"waltzes" for 184 pictures')):
        b = copy.deepcopy(BOARD)
        change(b)
        write(plain, b)
        ok(what, any(word in x[2] for x in found()) if word else not found(), found())
    write(plain, BOARD)

    print("A small mouth")
    planted("speakers", "she speaks, and her head is a twentieth of the picture", lambda b: b["setups"]["A"]["heads"].update(ann=.05), ["shot 101: ann says", "5.0 % of the picture high"])
    planted("speakers", "  the camera goes near while she speaks", lambda b: (b["setups"]["A"]["heads"].update(ann=.05), shot(b, 1).update(to=[1207, 1000, 1800])), "")
    planted("speakers", "the example is right", lambda b: None, "")
    from night import acting
    m, loud = acting.mouths("Was that the last bus?", [(0, 40)], lambda f: 1., 50), lambda f: 1. if 16 <= f < 22 else .3
    w = acting.widest(m, loud)
    ok("a small head opens its mouth once as wide as it goes, on the loudest vowel, and nowhere else", 1 <= sum(m[f] != w[f] for f in m) <= 2 and all(16 <= f < 24 and w[f] == ("wide", 1.05) for f in m if m[f] != w[f]) and set(m) == set(w), (m, w))

    print("The order of whoever draws")
    b = copy.deepcopy(BOARD)
    crowd(b)
    start(b, "ben").update(wears="green shirt, grey whiskers", model="models/judge.jpg: from the ear down to the corner of the mouth, short and flat")
    write(plain, b)
    t = page(plain, "pose", "shot", "102", ["102"])
    ok("hands, poses and necks stand in it, and which side of the hand one sees", all(x in t for x in ("## What the plan says for the drawing", "- Shot 102, ben, left hand (the arm nearer to us): lifts the watch", "ONE SEES the back of the hand", "- Shot 102, ben, right hand: not in the picture (both hang below the edge of the picture).",
                                                                                                "- Shot 102, ben, pose 2 of 2: the forearm level", "- The neck of ben: open: a shirt")), t[-3500:])
    ok("where the drawing goes, what pulls, what stays empty, and for whom the hand does it", all(x in t for x in ("Few, clear, uneven", "- Shot 102: The drawing goes to ONE place, the hand: the watch says it", "Folds only here: elbow (the arm is bent", "Empty on purpose: his shirt", "For: ann: she has asked for the last bus")), t[-3500:])
    ok("whoever stands gets no page about sitting", "How somebody sits" not in t)
    ok("and what the picture is", "- Shot 102, the picture. One sees first: his face, then the watch." in t and "The head of ben: dark on light" in t, t[-3500:])
    t = page(plain, "drawing", "shot", "101", ["101"])
    ok("whoever sits does, once, with the nearer knee", t.count("How somebody sits") == 1 and "The right knee is nearest to us" in t, t[-3500:])
    ok("small hands and the crowd", "Small, one closed outline with a thumb" in t and "the baker: round, flour on the left sleeve; weighs everything in his hand." in t and "the way from the kerb to the sign" in t and "whole drawing with a face of their own" in t, t[-3500:])
    t = page(plain, "drawing", "shot", "104", ["104"])
    ok("whoever draws a shot in depth hears who is near, who is far, and what cuts them", "Shot 104 is staged in depth. Near and large: ann. Far: ben. The lower edge cuts" in t, t[-1500:])
    now = json.loads((plain / "boards" / "1-stop.json").read_text(encoding="utf-8"))
    jump = copy.deepcopy(now)
    shot(jump, 1)["whole"] = "ann leaps up and catches her hat"
    write(plain, jump)
    t = page(plain, "drawing", "shot", "101", ["101"])
    ok("  and what somebody does who is seen from head to foot", "Shot 101, seen from head to foot: ann leaps up and catches her hat." in t and "staged in depth" not in t, t[-1500:])
    write(plain, now)
    t = page(plain, "people", "person", "ben", ["101", "102"])
    ok("the person: neck and model, with the file to open", f"are taken from {plain / 'models' / 'judge.jpg'}" in t and "never the likeness" in t and "- The neck of ben" in t and "The neck of ann" not in t and "left hand" not in t.partition("## What the plan")[2], t[-2500:])
    t = page(plain, "place", "place", "stop", ["101"])
    ok("the place: light, dark, things, free floor", all(x in t for x in ("The light in stop: from the evening sky", "In the dark: the undersides", "What stands there: the bench, the sign, two lamps", "The floor is free here: the kerb", "In shot 101 a crowd stands here. Free floor: the way from the kerb")) and "The neck of" not in t, t[-2500:])
    ok("the planner gets the form with the refusal, and not the own words back", "## What the plan says" not in page(plain, "plan", "scene", "1-stop"))
    write(plain, bare)
    with contextlib.redirect_stdout(io.StringIO()):
        line.main(["orders", str(plain)])
    O = {f.stem: f.read_text(encoding="utf-8") for f in (plain / "out/line/orders").glob("*.md")}
    ok("as long as it is missing only the planner has work", set(O) == {"plan-1-stop"} and all(f"[{g} 1-stop]" in O["plan-1-stop"] for g in ("handlines", "keyposes", "necklines", "models", "lightline")), list(O))

    second = copy.deepcopy(BOARD)
    for w in "ann", "ben":
        [second["states"]["start"][w].pop(k) for k in ("neck", "model")]
    second.pop("places")
    second["states"]["meanwhile"] = "it is the next evening, and she has come back to the bench"
    write(plain, second, "2-road")
    write(plain, BOARD)
    ok("what was said once holds for the next scene", not any(ask(g, plain) for g in GATES), {g: ask(g, plain) for g in GATES})
    empty = {"start": {"ann": {"posture": "stands", "neck": "", "model": "plain"}}}
    ok("  also where the field of the empty form has stayed empty, and two ways to say it want a reason", board.ledger({"states": empty, "setups": {}}, {"ann": {"posture": "stands", "neck": "shut: high, two hooks"}})[0] == []
       and len(board.ledger({"states": {"start": {"ann": {"neck": "open: two corners, no tie"}}}, "setups": {}}, {"ann": {"neck": "shut: high, two hooks"}})[0]) == 1)
    b = copy.deepcopy(BOARD)
    start(b, "ben").pop("model")
    b.pop("places")
    write(plain, b)
    (plain / "cast" / "ben.json").rename(plain / "ben.json")
    R = line.look(Material(plain), "models", line.table()[1]["models"])[1]
    ok("a missing model is asked of one planner, and all shots with this person wait, in both scenes", {k for k, r in R.items() if r["weight"]} == {"1-stop"} and R["1-stop"]["shots"] == ["101", "102", "104", "201", "202", "204"], R)
    with contextlib.redirect_stdout(io.StringIO()):
        subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "film", str(plain)], capture_output=True)
        line.main(["orders", str(plain)])
    O = {f.stem for f in (plain / "out/line/orders").glob("*.md")}
    ok("  so no order for a new face or a place goes out before it", O == {"plan-1-stop"}, O)
    write(plain, BOARD)
    with contextlib.redirect_stdout(io.StringIO()):
        line.main(["orders", str(plain)])
    O = {f.stem for f in (plain / "out/line/orders").glob("*.md")}
    ok("  and with it both go out, once", {"people-ben", "place-stop"} <= O, O)

    print("What it does not touch")
    write(finished, BOARD)
    before = [p.print for p in Material(finished).pieces("scene")], board.stamps(finished)
    b = copy.deepcopy(BOARD)
    hand(b).update(does="lifts the watch slowly before his chest, as if it were heavy")
    b["places"]["stop"]["dark"] = "the whole wall behind the bench"
    write(finished, b)
    ok("a better word makes no table old and asks nothing about the scene again", ([p.print for p in Material(finished).pieces("scene")], board.stamps(finished)) == before)
    import story
    M = Material(finished)
    one = story.stamp(M, M.shot("102"))
    write(finished, BOARD)
    M = Material(finished)
    ok("  and it is no answer to a wish of the client", story.stamp(M, M.shot("102")) == one)
    b = copy.deepcopy(BOARD)
    of(b, 2, "ben")["state"] = {"hands": "up"}
    ok("\"hands\" in the state of a drawing is something else and stays", board.without(b)["shots"][1]["people"][0]["state"] == {"hands": "up"} and "hands" not in board.without(b)["shots"][1])
finally:
    shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
