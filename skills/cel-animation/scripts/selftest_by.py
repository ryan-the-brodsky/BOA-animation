#!/usr/bin/env python3
"""People whom a file of the film draws ("by" in the cast file, scripts/toon/Toon.md): is it the same figure in a chart, a bend, the film machine, the storyboard and the swarm?
The figure is the example of that page, taken from the page itself. So this example is right as long as this says ALL GOOD; the others on that page nobody tests.

  selftest_by.py [--keep FOLDER]     about a minute. It draws: put wait_turn.py in front when others work on this computer. --keep leaves the small film there, with takes/*.jpg to look at"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import types
import time
from pathlib import Path

import cv2
import numpy as np
import skia as sk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import board
import chart
from night import by, checks, drawing, film
from night.face import numbers

bad = []


def ok(what, good, got=""):
    print(f"  {'ok  ' if good else 'BAD '} {what}" + ("" if good else f": {str(got)[:500]}"), flush=True)
    if not good:
        bad.append(what)


def quietly(fn, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        fn(*a)
    return out.getvalue()


def small_film(home):
    """The three files of the page, and the same person once more with a helper file and once broken."""
    page = (HERE / "toon" / "Toon.md").read_text(encoding="utf-8")
    code, cast = re.search(r"```python\n(# people/tom\.py\n.*?)```", page, re.S)[1], json.loads(re.search(r"```json\s*(\{\"by\": \"tom\".*?\})\s*```", page, re.S)[1])
    for d in ("cast", "charts", "people", "takes", "boards"):
        (home / d).mkdir(parents=True, exist_ok=True)
    write = lambda name, text: (home / name).write_text(text if isinstance(text, str) else json.dumps(text), encoding="utf-8")
    write("people/tom.py", code)
    write("people/tim.py", code.replace("import math\n", "import math\nfrom colours import SOCKS\n", 1))
    write("colours.py", 'SOCKS = "aa3322"\n')
    write("people/broken.py", "def parts(rig):\n    return [('body', lambda c: c.drawPath(rig.nothing))]\n\n\ndef head(c, turn, nod):\n    pass\n")
    write("people/short.py", "STANDS = .9, 1.3\n" + code)
    for name in ("tom", "tim", "broken", "short"):
        write(f"cast/{name}.json", {**cast, "by": name, **({"state": {}} if name == "broken" else {})})
    write("cast/ann.json", {"body": {"who": "woman"}})
    return cast


def turns():
    """The joints of a pose are packed as four numbers each: the same ones as scipy makes, for every kind of turn."""
    from scipy.spatial.transform import Rotation
    R = Rotation.from_quat(np.vstack([np.random.default_rng(3).normal(size=(3000, 4)), np.eye(4), -np.eye(4)[3:], [[1, 1, 0, 0], [0, 1, 1, 0], [1, 1, 1, 1]]]))
    M = R.as_matrix(); q = by._quats(M)
    ok("joints packed without scipy are the same", np.abs(q - Rotation.from_matrix(M).as_quat()).max() < 1e-12 and np.abs(by._matrices(q) - M).max() < 1e-12, (np.abs(q - Rotation.from_matrix(M).as_quat()).max(), np.abs(by._matrices(q) - M).max()))


def make(home, name, c):
    (home / "charts" / f"{name}.json").write_text(json.dumps(c), encoding="utf-8")
    said = quietly(chart.main, ["make", str(home / "charts" / f"{name}.json")])
    return json.loads(gzip.decompress((home / "takes" / f"{name}.json.gz").read_bytes())), said


def paint(box, draw, k=.8):
    """A picture of what draw(c) paints in this box of a take."""
    s = sk.Surface(round((box[2] - box[0]) * k), round((box[3] - box[1]) * k))
    c = s.getCanvas()
    c.clear(0xffc8c8c8)
    c.scale(k, k)
    c.translate(-box[0], -box[1])
    draw(c)
    return s.toarray()[..., :3].astype("i2")


def differ(a, b, by_=12):
    """Rows and columns in which two pictures differ: (top, bottom, left, right), or None."""
    y, x = np.nonzero((np.abs(a - b) > by_).any(2))
    return (y.min(), y.max(), x.min(), x.max()) if len(y) else None


def charts(home):
    pose = {"who": "tom", "kind": "pose", "because": "a test", "leaves": "Tom stands there", "seen": {"looks": 24, "high": 1.35},
            "drawings": [{"at": 0, "is": "rest", "name": "stands", "pose": {"pose": "stand", "left arm": {"front": 4, "out": 10, "bend": 16}, "right arm": {"front": 4, "out": 10, "bend": 16}}}]}
    take, said = make(home, "tom-stands", pose)
    p = take["people"]["tom"]
    d, size = p["drawings"][0], (home / "takes" / "tom-stands.json.gz").stat().st_size
    ok("a take keeps the bones, and nothing that is painted", "rig" in d and "ops" not in d and "paths" not in d and size < 9000 and not take["rough"], (sorted(d), size))
    points = d["face"]["points"]
    high = (take["origin"][1] - points["crown"][1]) / p["head"] * .23
    ok("the drawn crown is as high as the cast file says, 1.70 m", abs(high - 1.70) < .035 and "LOOK tom" not in said, (high, said))
    ok("the points of the face are those of the drawn head", abs(by.big(p) - by.large("tom")) < .06 * by.large("tom") and by.big(p) > 1.5, (by.big(p), by.large("tom")))
    ok("what is drawn is not drawn again", "were there already" in make(home, "tom-stands", pose)[1])
    ok("a wrong STANDS is measured, and the right line is told", (m := re.search(r"STANDS = ([\d.]+), ([\d.]+)", make(home, "short-stands", {**pose, "who": "short"})[1])) and abs(float(m[2]) - by.STANDS[1]) < .03, m)
    q = by.Somebody("tom", p["look"])
    rig = by.unpack(d["rig"], q)

    def straight(c):
        c.translate(*d["rig"]["at"])
        for _, draw in q.parts(rig, q.neck(rig), numbers({})):
            c.save()
            draw(c)
            c.restore()
    a, b = paint(d["box"], straight), paint(d["box"], lambda c: by.play(c, d, p["look"], "tom"))
    ok("written down and played it is the same picture as painted at once", ((np.abs(a - b) > 8).any(2)).mean() < 1e-3, ((np.abs(a - b) > 8).any(2)).mean())
    ok("the box holds all of it", not (np.abs(paint([d["box"][0] - 60, d["box"][1] - 60, d["box"][2] + 60, d["box"][3] + 60], lambda c: by.play(c, d, p["look"], "tom"), 1.)[[2, 30, -30, -2]] - 200) > 3).any())
    walk, _ = make(home, "tom-walks", {"who": "tom", "kind": "walk", "because": "a test", "leaves": "one metre further on", "seen": {"looks": 75, "high": 1.35}, "walk": {"mood": "calm", "way": [[0, 0], [0, -1]], "stop": True}})
    w = walk["people"]["tom"]
    x = [q["face"]["points"]["chin"][0] for q in w["drawings"]]
    ok("a walk of a metre: many drawings, each with other bones, to the right", len(x) > 9 and x[-1] - x[0] > .8 * p["head"] / .23 and len({str(q["rig"]["turns"]) for q in w["drawings"]}) > .8 * len(x), (len(x), x[0], x[-1]))
    said = quietly(chart.main, ["take", str(home / "charts" / "tom-walks.json")])
    b = json.loads(gzip.decompress((home / "takes" / "tom-walks.json.gz").read_bytes()))["people"]["tom"]
    ok("chart.py take: the same bones as make, and nobody is painted", b["rows"] == w["rows"] and [q["rig"] for q in b["drawings"]] == [q["rig"] for q in w["drawings"]] and "drawings were there" not in said, said)
    over = np.array([np.subtract(q["box"], p_["box"]) * [-1, -1, 1, 1] for q, p_ in zip(b["drawings"], w["drawings"])])
    sys.path.insert(0, str(HERE / "gates"))
    from gates import handflip
    piece, at = types.SimpleNamespace(key="tom-walks", about={"file": home / "takes" / "tom-walks.json.gz"}), types.SimpleNamespace(home=home)
    q = json.loads(gzip.decompress(piece.about["file"].read_bytes()))
    ok("the line asks after the hands of such a person by itself", set(handflip.look(at, [piece])) == {"tom-walks"}, handflip.look(at, [piece]))
    k = len(q["people"]["tom"]["drawings"]) // 2
    r = q["people"]["tom"]["drawings"][k]["rig"]                # on one drawing in the middle of the walk the right hand is 40 cm away
    r["places"][3 * r["bones"].index("wrist.R") + 2] += .4
    piece.about["file"] = home / "takes" / "planted.json.gz"
    piece.about["file"].write_bytes(gzip.compress(json.dumps(q).encode()))
    leapt = handflip.look(at, [piece])["tom-walks"]
    ok("  a hand that leaps for one drawing is named, with its picture", leapt["weight"] == 1 and "for one drawing" in leapt["say"], leapt)
    piece.about["file"].unlink()
    ok("its box comes from the joints and holds every drawing", over.min() >= 0 and over.max() < 1.6 * p["head"], (over.min(), over.max()))
    ok("the strip of the take before is gone, and it says so", not (home / "takes" / "tom-walks.jpg").exists() and not (home / "takes" / "tom-walks.mp4").exists() and "No strip" in said, said)
    ok("large: the page with head and hands", chart.main(["large", str(home / "charts" / "tom-stands.json")]) == 0 and (home / "takes" / "tom-stands-large.jpg").exists())
    return d, p


def bends(home, d, p):
    take, _ = make(home, "tom-nods", {"who": "tom", "kind": "bend", "of": "tom-stands", "because": "a test", "leaves": "the head is lower", "hands": "go",
                                      "drawings": [{"at": 0, "is": "start"}, {"at": 10, "is": "over", "nod": 9, "lean": .035}, {"at": 16, "is": "rest", "nod": 7, "lean": .03, "hold": 20}]})
    D, look = take["people"]["tom"]["drawings"], p["look"]
    show = lambda q: paint(d["box"], lambda c: by.play(c, q, look, "tom"))
    old = show(d)
    ok("a bend begins with the finished drawing itself", differ(old, show(D[0]), 30) is None or ((np.abs(old - show(D[0])) > 30).any(2)).mean() < 2e-3, differ(old, show(D[0]), 30))
    now, tall = differ(old, show(D[-1])), old.shape[0]
    ok("it moves head and trunk, and leaves the feet alone", now and now[0] < .2 * tall and .35 * tall < now[1] < .93 * tall, (now, tall))
    ask, nods, by._records = by.Somebody.ask, [], type(by._records)()
    by.Somebody.ask = lambda self, name, *a, **k: (nods.append(k["nod"]) if name == "head" else None, ask(self, name, *a, **k))[1]
    for q in (d, D[-1]):
        by.record(q)
    by.Somebody.ask = ask
    ok("the head is told how far it nods: 7 degrees, less the part that is seen as a turn from the side", len(nods) == 2 and 7 * .8 < nods[1] - nods[0] < 7, nods)
    made, parts = [], by.Somebody.parts
    by.Somebody.parts, by._records = lambda self, *a: (made.append(1), parts(self, *a))[1], type(by._records)()
    for q in D:
        by.record(q)
    by.Somebody.parts = parts
    ok("a bend carries along what is painted already: one body for all its drawings", len(made) == 1 and len(D) > 6, (len(made), len(D)))
    ok("the take says where the head is now", D[-1]["face"]["points"]["chin"] != d["face"]["points"]["chin"] and D[-1]["joints"].keys() == d["joints"].keys())


def machine(home, d, p):
    stands = lambda **more: {"who": "tom", "take": "tom-stands", "stands": [1500, 1950], "blinks": False, **more}
    shot = lambda name, row, **more: {"shot": name, "place": "nowhere", "frames": 48, "camera": [1920, 1080, 3840], "people": [row], "wind": 0, **more}
    table = {"title": "test", "shots": [shot("1", stands(changes=[[24, {"hat": "off"}]])), shot("2", stands(), says=[{"who": "tom", "says": "HELLO! Over there!", "at": 4}]),
                                        shot("3", stands(mirror=True, stands=[3840 - 1500, 1950]))]}
    painted, record = [], by.record
    by.record = lambda *a, **k: (painted.append(1), record(*a, **k))[1]
    F, out = film.Film(home, table), .5
    F.shots[0].arrange(out)
    who = F.shots[0].persons[0]
    asked = who.box(), who.at_frame("feet", 0), who.at_frame("grip", 0), who.head_now(0), len(painted)
    F.shots[0].picture(0, out)
    by.record = record
    ok("where somebody stands is told without painting", asked[-1] == 0 < len(painted) and all(asked[:3]), (asked, len(painted)))
    alone = lambda s, f: (s.arrange(out), s.picture(f, out, list(s.persons)).toarray().astype("i2"))[1]
    one, two, three = F.shots
    a, b = alone(one, 0), alone(one, 40)
    who = one.persons[0]
    middle, high = who.head_now(0), by.big(who.told) * who.size
    top, chin = (middle[1] - high / 2) * out, (middle[1] + high / 2) * out      # the camera shows the whole painting, two of its points for one of the frame
    there = differ(a[..., :3], b[..., :3])
    ok("a word of the storyboard changes the drawing on its picture: the hat comes off, nothing else moves", there and there[1] < (top + chin) / 2, (there, top, chin))
    mouths = [differ(alone(two, 0)[..., :3], alone(two, f)[..., :3]) for f in range(4, 34, 2)]
    ok("somebody who speaks: the head is painted anew, and only the head", sum(m is not None for m in mouths) > 6 and all(m is None or top - high < m[0] and m[1] < chin + .2 * high for m in mouths), mouths)
    c = alone(three, 0)[:, ::-1]
    ok("laid the other way round it is the mirrored picture", ((np.abs(a - c) > 40).any(2)).mean() < 4e-3, ((np.abs(a - c) > 40).any(2)).mean())
    foot = who.at_frame("feet", 0)
    ok("the feet stand where the storyboard says", foot and all(abs(y * 2 - 1950) < 60 for _, y in foot) or foot and all(abs(y - 1950) < 60 for _, y in foot), foot)
    G = film.Film(home, {**table, "paper": 1})
    plain, sheet = (q.shots[0].picture(0, .25).toarray()[..., :3].astype("i2") for q in (F, G))
    grain = sheet - plain
    ok("paper: a fine tooth over the whole picture, no other colour", 1 < grain.std() < 12 and abs(grain.mean()) < 1.5, (grain.std(), grain.mean()))
    before = F.stamp(one, 1920)
    os.environ["DRAFT"] = ".4"
    rough = F.stamp(one, 1920)
    del os.environ["DRAFT"]
    ok("a strip that was printed with small boards (DRAFT) does not count as finished", rough != before == F.stamp(one, 1920), (rough, before))
    (home / "people" / "tom.py").write_text((home / "people" / "tom.py").read_text(encoding="utf-8").replace('HAT = "', 'HAT = "', 1) + "\n# another brush\n", encoding="utf-8")
    ok("a strip is printed anew when the code of a person has changed", film.Film(home, table).stamp(film.Film(home, table).shots[0], 1920) != before)
    ok("and when a helper of that code has changed", (home / "colours.py").resolve() in {f.resolve() for f in by.sources("tim")}, by.sources("tim"))
    def again():
        """in a new program, where nothing is remembered"""
        r = subprocess.run([sys.executable, "-B", str(Path(chart.__file__).resolve()), "make", str(home / "charts" / "tom-stands.json")], capture_output=True, text=True)
        d = json.loads(gzip.decompress((home / "takes" / "tom-stands.json.gz").read_bytes()))["people"]["tom"]["drawings"][0]
        return (r.stdout + r.stderr)[-600:], d["box"][1]
    said, top = again()
    ok("but the drawings of a chart stay: a pose does not change because the brush does", "were there already" in said, said)
    cast = home / "cast" / "tom.json"
    old = cast.read_text(encoding="utf-8")
    cast.write_text(json.dumps({**json.loads(old), "state": {"hat": "off"}}), encoding="utf-8")
    said, bare = again()
    ok("another cast file, other drawings: without his hat the box is lower", "were there already" not in said and bare > top + 3, (said, top, bare))
    cast.write_text(old, encoding="utf-8")
    ok("and with the old one the old drawings are there again", "were there already" in (said := again()[0]), said)
    return F


def cuts(home):
    """Two takes of one person in one shot, as "then" makes them: at the cut only the one counts that is to be seen there."""
    t = json.loads(gzip.decompress((home / "takes" / "tom-stands.json.gz").read_bytes()))
    for q in t["posture"]["tom"].values():
        q["right hand"][2] += .6
    (home / "takes" / "tom-waves.json.gz").write_bytes(gzip.compress(json.dumps(t).encode()))
    row = lambda take, x=1500, **more: {"who": "tom", "take": take, "stands": [x, 1950], **more}
    shot = lambda name, rows: {"shot": name, "place": "nowhere", "frames": 48, "camera": [1920, 1080, 3840], "people": rows, "wind": 0}
    one, two = [row("tom-stands")], lambda x=1500: [row("tom-stands", x, leaves=20), row("tom-waves", x, enters=20)]

    def found(a, b):
        F, before, known = film.Film(home, {"title": "test", "shots": [shot("1", a), shot("2", b)]}), None, {}
        for s in F.shots:
            s.layout(.25)
            before, known, out = checks.between(F, before, s, known)
        return {q.kind for q in out} & {"posture", "jumps"}
    ok("a cut to somebody whose hand goes up later in the shot: no question", found(one, two()) == set(), found(one, two()))
    ok("a cut away while the hand is up, and then it is down: a question", found(two(), one) == {"posture"}, found(two(), one))
    ok("somebody with two takes who stands elsewhere after the cut: a question", "jumps" in found(one, two(2700)), found(one, two(2700)))


def sits(home):
    """Who sits down keeps the feet where they are. The empty chart says so, and a chart that forgets it is told."""
    c = {**chart.new("sit_down", "tom", 1.57), "because": "a test", "leaves": "Tom sits"}
    c["drawings"] = [c["drawings"][0], {"at": 8, "is": "breakdown", "name": "half way", "share": .5}, {**c["drawings"][-1], "at": 16}]      # three of its 22 drawings will do
    c.update(follows={"chest": 1, "hips": 2}, stops={}, without={k: "a test" for k in ("windup", "tail", "length", "drawings")})
    good = make(home, "tom-sits", c)[1]
    c["drawings"][0]["pose"] = {"pose": "stand"}
    hops = make(home, "tom-hops", c)[1]
    ok("somebody sits down as the empty chart has it: the feet stay", "That is a hop" not in good, good)
    ok("the hips do not go back: both feet hop, and the program says what helps", "That is a hop" in hops and re.search(r'the first pose "at": \[-?0.0, -0.3', hops), hops)
    c = {**chart.new("stand_up", "tom", 1.57), "because": "a test", "leaves": "Tom stands"}
    c["drawings"] = [{"at": 0, "is": "start", "name": "sits", "pose": {"pose": "sits, one hand on the seat"}}, {"at": 4, "is": "breakdown", "name": "the head goes first", "share": .4}, {"at": 8, "is": "windup", "name": "pulls the feet under", "pose": {"pose": "sit", "on": .45, "spine": {"bend": 36}, "left foot": {"to": [.12, -.26]}, "right foot": {"to": [-.12, -.2]}}},
                     {"at": 16, "is": "breakdown", "name": "half way", "share": .5}, {"at": 24, "is": "rest", "name": "stands", "hold": 12, "pose": {"pose": "stand", "at": [0, -.27]}}]
    c.update(follows={"chest": 1, "hips": 2}, stops={}, without={k: "a test" for k in ("windup", "tail", "length", "drawings")})
    up = make(home, "tom-up", c)[1]
    c["drawings"][-1]["pose"]["at"] = [0, -.5]
    far = make(home, "tom-hops-up", c)[1]
    ok("who still sits may pull both feet under the body; when the weight is on them, they stay", "That is a hop" not in up and "That is a hop" in far, (up, far))


def held(home):
    """Somebody with two takes in a shot holds something: it lies in the hand that is there, before and after the cut from one take to the other."""
    t = json.loads(gzip.decompress((home / "takes" / "tom-stands.json.gz").read_bytes()))
    for d in t["people"]["tom"]["drawings"]:
        d["grip"]["right"][1] -= 1.5 * d["head"]               # in the second take the hand is held higher
    (home / "takes" / "tom-lifts.json.gz").write_bytes(gzip.compress(json.dumps(t).encode()))
    row = lambda take, **more: {"who": "tom", "take": take, "stands": [1500, 1950], **more}
    s = film.Film(home, {"title": "test", "shots": [{"shot": "1", "place": "nowhere", "frames": 48, "camera": [1920, 1080, 3840], "wind": 0, "people": [row("tom-stands", leaves=20), row("tom-lifts", enters=20)],
                                                      "things": [{"thing": "cup", "hand": "tom"}]}]}).shots[0]
    ok("a film is read without working out the things of all its shots: whoever wants one picture does not wait for the others", s._thing_rows is None)
    s.arrange(.25)
    far = []
    for f in (0, 18, 19, 20, 21, 40):
        t = next(t for t in s.things if t.row.get("from", 0) <= f < t.row.get("until", s.n))
        hand = next(p for p in s.persons if p.there(f)).at_frame("grip", f, "right")[0]
        far.append(round(float(np.hypot(*np.subtract(s.camera.spot(*t.place(f)[:2]), hand)))))
    ok("a thing in the hand goes on in the next take of whoever holds it", len(s.things) == 2 and max(far) < 60, far)
    asked = [q for q in checks.one_shot(s.film, s) if q.kind == "jumps"]
    ok("and nobody hands it over there: no question", len(s.things) == 2 and s.things[1].jump() == 0 and not asked, asked)


def table(home):
    """Short legs: the table is lower than the hips, and from the front an arm that lies on it goes straight down."""
    t = json.loads(gzip.decompress((home / "takes" / "tom-stands.json.gz").read_bytes()))
    for q in t["posture"]["tom"].values():
        q["right hand"][1] = -.35
    (home / "takes" / "tom-leans.json.gz").write_bytes(gzip.compress(json.dumps(t).encode()))
    (home / "places").mkdir(exist_ok=True)
    (home / "places" / "room.py").write_text("SIZE, HEAD, EYE = (3840, 2160), 230, 600\nLAYERS = [('wall', 1.), ('table', .9)]\n"
                                             "LEDGES = {'wall': ['wall', [0, 3840], [1700, 2120]], 'table': ['table', [0, 3840], [1240, 1500]]}\n\n\ndef wall(c, state):\n    pass\n\n\ndef table(c, state):\n    pass\n", encoding="utf-8")
    arms = []
    for take in ("tom-stands", "tom-leans"):
        s = film.Film(home, {"title": "test", "shots": [{"shot": "1", "place": "room", "frames": 24, "camera": [1920, 1080, 3840], "people": [{"who": "tom", "take": take, "stands": [1920, 1950]}], "wind": 0}]}).shots[0]
        s.arrange(.25)
        arms.append(s.persons[0].arms(0))
    ok("behind a table: a hand that is held before the body lies on it, one that hangs stays behind it", arms == ["", "R"], arms)


def words(home, d, F):
    asked, parts = [], by.Somebody.parts
    by.Somebody.parts = lambda self, *a: (asked.append(self.state), parts(self, *a))[1]
    old, new = by.record(d), by.record(d, state={"hat": "off"})
    by.Somebody.parts = parts
    ok("a word that only the head knows does not paint the body again", {"hat": "off"} not in asked and len(new) < len(old), asked)

    def refused(fn, *say):
        try:
            fn()
        except drawing.Wrong as e:
            return all(w in str(e) for w in say) or str(e)
        return "nothing was said"
    ok("a word that the code does not know is refused, with those it knows", (r := refused(lambda: by.Somebody("tom", None, {"scarf": "red"}), "scarf", "hat")) is True, r)
    ok("a word of the face may stand in state too", (r := refused(lambda: by.Somebody("tom", None, {"look": [1, 0], "hat": "off"}))) == "nothing was said", r)
    row = {"who": "tom", "take": "tom-stands", "state": {"hat": "off", "look": [1, 0]}, "changes": [[12, {"smile": .5}], [40, {"scarf": "red"}]]}; wild = lambda **more: {"setups": {"A": {"people": [{**row, **more}]}}, "shots": [{"setup": "A", "people": [{"who": "tom", "changes": []}]}, {"setup": "A"}]}
    r = board.unknown_words(home, wild()); ok("the storyboard refuses it too, before anything is printed, with the shot", len(r) == 1 and r[0][0] == 1 and "scarf" in r[0][1] and "hat" in r[0][1], r)
    ok("and has nothing against words that the figure or its face knows", not board.unknown_words(home, wild(changes=[[12, {"smile": .5, "hat": "on"}]])) and not board.unknown_words(home, wild(who="ann", changes=[[3, {"scarf": 1}]])), board.unknown_words(home, wild(changes=[[12, {"smile": .5, "hat": "on"}]])))
    ok("code that stops is told in one sentence, with file and line", (r := refused(lambda: by.record({"rig": {**d["rig"], "who": "broken"}}), "broken.py, line 2", "nothing")) is True, r)
    setup = {"heads": {"tom": .195, "ann": .195}, "camera": [1960, 760, 2040], "people": [{"who": "tom", "stands": [1960, 1950]}]}
    small = {**setup, "heads": {"tom": .37}}
    ok("the storyboard knows the knee of a figure with a large head", board.feet(home, small, {}) == [] and board.feet(home, {**small, "camera": [1960, 1000, 2040]}, {}), board.feet(home, small, {}))
    ann = {"heads": {"ann": .2}, "camera": [1960, 1150, 2040], "people": [{"who": "ann", "stands": [1960, 1950]}]}
    ok("and for everybody else nothing has changed", board.large(home, "ann") == board.large(home, "nobody") == (1., 1.) and board.feet(home, ann, {}))
    import swarm
    q = next(q for part in swarm.FORM.values() for q in part["ask"] if q["id"] == "fingers")
    n = swarm._fewer(q, 3, "Tom")
    ok("the swarm counts three fingers and a thumb", by.fingers(F.shots[0].persons[0].told) == 3 and "3 fingers" in n["ask"] and any(a.startswith("3") for a, _ in n["answers"]) and [w for _, w in n["answers"]] == [w for _, w in q["answers"]], n)
    size = next(q for part in swarm.FORM.values() for q in part["ask"] if q["id"] == "ends")
    ok("and does not measure a cartoon hand by a real face", "eyebrows" in size["ask"] and "eyebrows" not in swarm._fewer(size, 3, "Tom")["ask"])
    ok("for everybody else it asks as before", swarm._fewer(q, 4, "Ann") is q and swarm._fewer(size, 4, "Ann") is size)


def sheets(home):
    """The own person on the sheets of scripts/toon/toon.py: all poses, and all faces."""
    def run(name, *words):
        r = subprocess.run([sys.executable, "-B", str(HERE / "toon" / "toon.py"), "sheet", str(home / "out" / name), str(home), *words], capture_output=True, text=True)
        f = home / "out" / name
        return r.returncode, (r.stdout + r.stderr)[-400:], cv2.imread(str(f)).astype("i2") if f.exists() else None
    code, said, a = run("tom.png", "tom")
    ok("a person of the film in all poses on one sheet", code == 0 and a is not None and a.shape[1] == 5 * 430 and a.shape[0] % 560 == 0, said)
    code, said, a = run("faces.png", "tom", "faces")
    code2, said2, b = run("faces-off.png", "tom", "faces", "hat=off")
    ok("the head with every face, with and without his hat", code == code2 == 0 and a.shape == b.shape and (np.abs(a - b) > 40).any(2).mean() > .02, (said, said2))
    cell = lambda i: a[i // 6 * 360 + 40:(i // 6 + 1) * 360, i % 6 * 320:(i % 6 + 1) * 320]
    ok("startled eyes are open wider than eyes at rest, and shut ones are shut", all((np.abs(cell(0) - cell(i)) > 40).any(2).sum() > 60 for i in (4, 7)), [(np.abs(cell(0) - cell(i)) > 40).any(2).sum() for i in (4, 7)])
    code, said, _ = run("no.png", "tom", "scarf=red")
    ok("a word that nobody knows is refused in one sentence", code == 2 and "scarf" in said and "Traceback" not in said, said)


def main(a):
    turns()
    keep = Path(a[a.index("--keep") + 1]).resolve() if "--keep" in a else None
    begun = time.time()
    with tempfile.TemporaryDirectory() as t:
        home = keep or Path(t) / "film"
        if keep and keep.exists() and any(keep.iterdir()) and not (keep / "people" / "tom.py").exists():
            print(f"CANNOT RUN: {keep} is not empty. Name a new folder")
            return 2
        if keep:
            shutil.rmtree(keep / "takes", ignore_errors=True)
        small_film(home)
        by.film(home)
        d, p = charts(home)
        bends(home, d, p)
        sits(home)
        cuts(home)
        held(home)
        table(home)
        words(home, d, machine(home, d, p))
        sheets(home)
    print(f"ALL GOOD, {time.time() - begun:.0f} seconds" if not bad else f"{len(bad)} BAD: " + "; ".join(bad))
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
