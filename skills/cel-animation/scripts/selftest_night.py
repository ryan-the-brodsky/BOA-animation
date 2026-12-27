#!/usr/bin/env python3
"""Tests the film machine and the person tool on the small film in scripts/test-film (its people are only for the test, never a norm for drawing): numbers, pictures, a small print, and planted faults that the checks must find.

  selftest_night.py [--keep FOLDER]     about a minute. Needs numpy, skia-python and ffmpeg. It works on a copy. --keep leaves the small film and its sheet there"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import copy
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DEMO = HERE / "test-film"
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from night import acting, checks, drawing, film, gate, sound

bad = []


def ok(what, good, got=""):
    print(f"  {'ok  ' if good else 'BAD '} {what}" + ("" if good else f": {str(got)[:600]}"), flush=True)
    if not good:
        bad.append(what)


def run(*args):
    r = subprocess.run([sys.executable, "-B", str(HERE / "night" / "night.py"), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def picture(shot, f, out=.25):
    return shot.picture(f, out).toarray()[..., :3].astype("i2")


# -------------------------------------------------------------------- numbers
def numbers(F):
    text, n = "Where do you want it?", 40
    m = acting.mouths(text, [(5, 30)], lambda f: 1., n)
    ok("a mouth for every second frame of a line, from one frame before the voice to its end", min(m) in (4, 5) and max(m) in range(26, 31) and all(f % 2 == 0 for f in m), sorted(m))
    m = acting.mouths("Maybe", [(4, 20)], lambda f: 1., 30)
    ok("lips shut on m and b", m[min(m)][0] == "seal" and [q for q, _ in m.values()].count("seal") >= 2, m)
    m = acting.mouths("Go. Home", [(0, 40)], lambda f: 1., 60, words=[("Go.", 4., 10.), ("Home", 30., 40.)])
    ok("a recorded line whose words have times: each at its own time, shut lips in the pause, and still with the end of the last word",
       {f for f in m if m[f][0] != "rest"} == {2, 4, 6, 8, 28, 30, 32, 34, 36, 38} and m[10][0] == "rest" and 20 not in m, sorted(m.items()))
    told = lambda w: [m for m, _ in acting.sounds(w, [False] * len(w))]
    ok("the y of my, by, why and type is a wide mouth, the y of every is not", told("my") == ["seal", "wide"] and told("type")[1] == "wide" and told("why")[-1] == "wide" and told("every")[-1] == "teeth", [told(w) for w in ("my", "type", "why", "every")])
    ok("the same blinks on every computer, never at a cut", acting.blinks(240, "a") == acting.blinks(240, "a") and all(10 <= f < 228 for f in acting.blinks(240, "a")) and acting.blinks(240, "a"), acting.blinks(240, "a"))
    face = gate.Trial(F.home, "mira", 100).face
    m = acting.mouths("GO, GO! Out of the house now.", [(10, 60)], lambda f: 1., 70); names = [m[f][0] for f in sorted(m)]
    ok("a word in capitals with an exclamation mark is shouted, the rest of the line is spoken", names[:4].count("shout") >= 2 and not {"shout", "yell"} & set(names[len(names) // 2:]) and not any(acting.shouted("Is the TV on?")), names)
    m = acting.mouths("Oh", [(10, 34)], lambda f: 1., 40); k = [m[f][1] for f in sorted(m)]
    ok("a long sound closes with every drawing and is never one frozen mouth", len(k) >= 8 and all(a > b for a, b in zip(k[1:7], k[2:8])), k)
    size = lambda q: np.ptp(np.asarray(q), axis=0); from night.face import numbers as told
    for name, upright in (("round", .8), ("shout", 1.3), ("yell", .4), ("wide", .4)):
        hole, teeth, below, tongue, *_ = face.opening(told(dict(mouth=name), face), 1); w, h = size(hole)
        ok(f"the mouth of \"{name}\" is no empty hole: teeth, tongue" + (", lower teeth" if below is not None else ""), teeth is not None and tongue is not None and h > upright * w and (name not in ("shout", "yell") or below is not None), (w, h, teeth is not None, tongue is not None))
    cry = acting.play(dict(blinks=False), 48, face, {20: ("shout", 1.), 22: ("shout", .9)}, "a"); nod = [cry[f // 2][0]["nod"] for f in (12, 16, 20, 22, 30, 34)]
    ok("the head goes back before a shout, forward with it, and comes to rest", nod[0] == 0 > nod[1] and nod[2] > 0 and nod[3] == max(nod) and nod[5] == 0, nod)
    talk = {10: ("round", 1.), 12: ("rest", 1.), 14: ("rest", 1.), 16: ("rest", 1.), 18: ("rest", 1.)}
    quiet, breath = (acting.play(dict(blinks=False, **row), 48, face, talk, "a") for row in ({}, dict(changes=[[14, dict(mouth="teeth")]])))
    ok("a mouth that a face brings in a pause of a line is seen; before it the pause is shut", acting.key(quiet[6][0]) == acting.key(breath[6][0]) and acting.key(quiet[9][0]) != acting.key(breath[9][0]) == acting.key(breath[11][0]), (quiet[9][0]["mouth"], breath[9][0]["mouth"], breath[11][0]["mouth"]))
    now = lambda f, **row: acting.play(dict(blinks=False, **row), 48, face, {}, "a", 20)[f // 2][0]
    heard = dict(changes=[["hears", dict(listen="against")]])
    ok("a listener changes when the word is heard, with one drawing in between", now(18, **heard)["smile"] == 0 > now(20, **heard)["smile"] > now(22, **heard)["smile"], [now(f, **heard)["smile"] for f in (18, 20, 22)])
    way = [[0, 0, 0, 0], [8, 0, 800, 0]]
    y = lambda ends: np.diff([film.along(way, f, "rests", ends)[1] for f in range(9)])
    ok("what strikes is fastest when it lands, what rests brakes", y("strikes")[-1] > 1.2 * y("strikes")[4] and y("rests")[-1] < .5 * y("rests")[4], (y("strikes"), y("rests")))
    s = F.shot("01")
    s.layout(.25)
    ok("the camera goes nearer: what is near grows more than what is far", s.camera.matrix(.92, 1).getScaleX() > s.camera.matrix(1.25, 1).getScaleX() > s.camera.matrix(2.4, 1).getScaleX() > 1)
    a, b = s.persons
    ok("everybody has the size that the place gives", abs(a.size - b.size) < 1e-6 and abs(a.size / F.h - 300 * F.w / 3560 / F.h) < 1e-3, (a.size, b.size))


# -------------------------------------------------------------------- pictures
def pictures(F):
    s = F.shot("02")
    a, b = picture(s, 0), picture(s, 28)
    who, k = s.persons[0], .25
    d = np.abs(a - b).max(2) > 12
    x, y, r = who.x * k, who.y * k, who.size * k
    v, u = np.mgrid[:d.shape[0], :d.shape[1]]
    head = (abs(u - x) < .55 * r) & (abs(v - y) < .75 * r)
    body = (abs(u - x) < .9 * r) & (v > y + .8 * r)
    ok("while he speaks, his face moves and his body stays the same point for point", d[head].sum() > 15 and not d[body].any(), (int(d[head].sum()), int(d[body].sum())))
    s = F.shot("05")
    shut, open_ = picture(s, 10), picture(s, 56)
    p = s.persons[0]
    x, y, r = p.x * k, p.y * k, p.size * k
    eyes = np.s_[int(y - .10 * r):int(y + .10 * r), int(x):int(x + .5 * r)]
    ok("she opens her eyes", (np.abs(shut - open_).max(2)[eyes] > 40).sum() > 12, int((np.abs(shut - open_).max(2)[eyes] > 40).sum()))
    ok("the same frame twice is the same picture", (picture(s, 56) == open_).all())
    s = F.shot("04")
    ok("the sack falls in front of him, and the cloud comes with the blow", (np.abs(picture(s, 4) - picture(s, 0)).max(2) > 20).mean() > .03 and (picture(s, 16).min(2) > 225).mean() > .15, float((picture(s, 16).min(2) > 225).mean()))
    for q in F.shots:
        q.forget()


def persons(home):
    for name, state in (("mira", {}), ("mira", dict(flour=True)), ("timo", {}), ("timo", dict(hands="up")), ("timo", dict(hands="rest"))):
        t = gate.Trial(home, name, 200, state)
        found = gate.faults(t)
        ok(f"the gate finds no fault in {name} {state or ''}", not found and len(t.face.eyes) == 2 and len(t.face.brows) == 2 and t.face.mouth is not None, found)
    ok("somebody has looked at both drawings of the demo, and they are unchanged since", all(gate.standing(DEMO, n) == "yes" for n in ("mira", "timo")), [gate.standing(DEMO, n) for n in ("mira", "timo")])


BENT = '''from cast import *


def draw(c, state):
    pen_for(c)
    c.hand("left", "back", (0, 1), (%s, .2))
    with at(c, 0, 0, MM):
        mira_head(%s)
'''


def bent_drawings(home):
    """Drawings with one fault each."""
    class_ = '''

class Wrong:
    """A canvas that spoils one thing."""

    def __init__(self, c):
        self.c, self.blocks = c, 0

    def __getattr__(self, name):
        return getattr(self.c, name)

    def part(self, name):
        return self.c.part(%s)
'''
    trial = lambda: gate.faults(gate.Trial(home, "wrong", 200))
    for what, thumb, canvas, part, word in (("a thumb on the wrong side", "1", "c", "name", "it is a right hand"), ("eyes without an iris", "-1", "Wrong(c)", '"eye" if name == "iris" else name', "iris"),
                                            ("a face that has no mouth", "-1", "Wrong(c)", '"face" if name == "mouth" else name', "cannot speak"), ("lids that are not in the face", "-1", "Wrong(c)", '"body" if name == "face" else name', "")):
        (home / "people" / "wrong.py").write_text(BENT % (thumb, canvas) + class_ % part)
        drawing._modules.pop(home / "people" / "wrong.py", None)
        found = trial()
        ok(f"the gate sees {what}", any(word in q for q in found) and found, found)
    (home / "people" / "wrong.py").unlink()


# -------------------------------------------------------------------- planted faults
def plant(table):
    """One fault each: what it is, the word in brackets, the shot, and the table with it."""
    def spoil(kind, what, shot, change):
        t = copy.deepcopy(table)
        change(t, {q["shot"]: q for q in t["shots"]})
        return kind, what, shot, t
    mira = lambda q: next(p for p in q["people"] if p["who"] == "mira")
    timo = lambda q: next(p for p in q["people"] if p["who"] == "timo")
    yield spoil("head", "the frame cuts a face in two", "03", lambda t, s: s["03"]["camera"].update(x=.97))
    yield spoil("chin", "the frame cuts a chin", "07", lambda t, s: s["07"]["camera"].update(y=.72))
    yield spoil("room", "the hair touches the upper edge", "05", lambda t, s: s["05"]["camera"].update(y=.285))
    yield spoil("scale", "a sack twice as large as it should be", "08", lambda t, s: s["08"]["things"][0].update(size=820))
    yield spoil("covered", "a sack before a face", "08", lambda t, s: s["08"]["things"].append(dict(thing="sack", name="second sack", at=[1290, 1000], in_front_of="mira")))
    yield spoil("grows", "a lamp grows out of a head", "08", lambda t, s: (timo(s["08"]).update(at=[1900, 380]), s["08"].update(camera=[1960, 900, 3200])))
    yield spoil("hovers", "a sack hangs in the air", "08", lambda t, s: s["08"]["things"][0].update(y=1380))
    yield spoil("hovers", "a sack ends its fall above the table", "04", lambda t, s: s["04"]["things"][0]["path"][-1].__setitem__(2, 1480))
    yield spoil("gone", "a person is missing at the cut", "08", lambda t, s: s["08"].update(people=[mira(s["08"])]))
    yield spoil("gone", "a thing is missing at the cut", "08", lambda t, s: s["08"].update(things=[]))
    yield spoil("jumps", "a person stands somewhere else after the cut", "08", lambda t, s: timo(s["08"]).update(at=[2250, 600]))
    yield spoil("still", "nothing new happens for nine seconds", "05", lambda t, s: s["05"].update(frames=240))
    yield spoil("quick", "a shot of half a second", "05", lambda t, s: s["05"].update(frames=12))
    yield spoil("same", "the same size twice in a row", "07", lambda t, s: (t["shots"].remove(s["06"]), s["07"]["camera"].update(head=.48)))
    yield spoil("edge", "the camera looks beyond the painting", "08", lambda t, s: s["08"].update(camera=[2600, 1042, 2860]))
    yield spoil("late", "a change after the end of the shot", "03", lambda t, s: mira(s["03"])["changes"].append([90, {"smile": 1}]))
    yield spoil("missing", "a thing that nobody has drawn", "08", lambda t, s: s["08"]["things"].append(dict(thing="cake", on="table", x=2900)))


    yield spoil("stops", "a head is told to turn, and the drawing has no parts", "05", lambda t, s: mira(s["05"]).update(drawing="stiff", changes=[[24, {"turn": .3, "look": [1, 0]}]]))
    yield spoil("mouth", "somebody speaks for long and only the mouth moves", "06", lambda t, s: s["06"].update(frames=260, says=[dict(who="timo", at=5, says="I carried it all the way up from the river in the rain, and nobody held the door, and nobody said a word, and now it is on the floor and on you.")]))


STIFF = """

import contextlib
_draw = draw


class NoParts:
    def __init__(self, c): self.c = c
    def __getattr__(self, name): return getattr(self.c, name)
    def part(self, name): return contextlib.nullcontext()


def draw(c, state): _draw(NoParts(c), state)
"""


def faults(home, table):
    hit = 0
    (home / "people" / "stiff.py").write_text((home / "people" / "mira.py").read_text(encoding="utf-8") + STIFF, encoding="utf-8")
    for kind, what, shot, t in plant(table):
        F = film.Film(home, t)
        i = [s.name for s in F.shots].index(shot)
        only = {s.name for s in F.shots[max(0, i - 1):i + 1]}      # the shot, and the one before it for the cut
        found, _ = checks.check(F, only)
        good = [q for q in found if q.kind == kind and q.shot == shot]
        ok(f"found: {what} [{kind}]", good, [str(q) for q in found])
        hit += bool(good)
    q = next(t for k, _, _, t in plant(table) if k == "still")
    next(s for s in q["shots"] if s["shot"] == "05")["meant"] = {"still": "the silence is the joke"}
    found, meant = checks.check(film.Film(home, q), {"05"})
    ok("a fault that is meant is told, but not counted", not found and [m.kind for m in meant] == ["still"], [str(m) for m in found])
    return hit


# -------------------------------------------------------------------- the print
def printed(home, table, F):
    first = [s.name for s in F.shots if F.print_shot(s, 480)]
    f = F.join(480)
    ok("all eight shots printed and joined", len(first) == 8 and f.exists(), first)
    r = subprocess.run([sound.tool("ffprobe"), "-v", "error", "-count_packets", "-show_entries", "stream=codec_type,width,height,nb_read_packets,duration", "-of", "json", str(f)], capture_output=True, text=True)
    v, a = sorted(json.loads(r.stdout)["streams"], key=lambda q: q["codec_type"], reverse=True)
    ok(f"the film has {F.n} pictures of 480 x 270, and sound of the same length", int(v["nb_read_packets"]) == F.n and (v["width"], v["height"]) == (480, 270) and abs(float(a["duration"]) - F.n / F.fps) < .05, r.stdout)
    raw = lambda at: np.frombuffer(subprocess.run([sound.tool("ffmpeg"), "-v", "error", "-i", str(f), "-vf", f"select=eq(n\\,{at})", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, "u1").reshape(270, 480, 3).astype("i2")
    s = F.shot("08")
    im = s.picture(20, .25).toarray(colorType=film.sk.ColorType.kRGBA_8888_ColorType)[..., :3].astype("i2")
    ok("colours and places in the film are those of the single picture", np.abs(raw(s.start + 20) - im).mean() < 4, float(np.abs(raw(s.start + 20) - im).mean()))
    s.forget()
    e = sound.loudness(sound.mix(F, 0, F.n), F.fps)
    blow = F.shot("04").start + 6
    ok("the loudest moment is the blow, on its frame", abs(int(np.argmax(e)) - blow) <= 1, (int(np.argmax(e)), blow))
    ok("a second print prints nothing", not any(F.print_shot(s, 480) for s in F.shots))
    t = copy.deepcopy(table)
    t["shots"][6]["people"][0]["changes"][0][1]["smile"] = .4
    G = film.Film(home, t)
    ok("a changed row prints its own shot only", [s.name for s in G.shots if G.stamp(s, 480) != F.strip(s, 480).with_suffix(".txt").read_text()] == ["07"])
    place = home / "places" / "bakery.py"
    place.write_text(place.read_text(encoding="utf-8") + "\n# the awning is mustard\n", encoding="utf-8")
    stamps = lambda: [F.stamp(s, 480) for s in F.shots]
    before, look = stamps(), home / "look.json"
    look.write_text('{"paint": {"a colour nobody names": "123456"}}', encoding="utf-8")
    same = stamps() == before
    look.write_text('{"paint": {"mustard": "654321"}}', encoding="utf-8")
    new = [a != b for a, b in zip(stamps(), before)]
    look.unlink()
    ok("another colour in look.json: what names it is printed anew, nothing else", same and new == [s.row["place"] == "bakery" for s in F.shots] and any(new), (same, new))
    return f


def by_pictures(home, F):
    """The same film from plain pictures: no code in it."""
    out = home / "pictures"
    for k in ("people", "places", "things"):
        (out / k).mkdir(parents=True)
    d = drawing.recorded(home, "people", "mira", {}, False, 300 * 1920 / 2600 / 196 * .25)      # lines for the size in which it will be seen
    b = d.box

    def save(ops, file):
        s = drawing.surface(b.width(), b.height())
        s.getCanvas().translate(-b.left(), -b.top())
        drawing.play(s.getCanvas(), ops)
        s.makeImageSnapshot().save(str(file), film.sk.kPNG)
    save(d.ops, out / "people" / "ann.png")
    save(d.front, out / "people" / "ann.front.png")
    q = lambda p: [round(float(p[0]) - b.left(), 1), round(float(p[1]) - b.top(), 1)]
    h = d.places["head"]
    (out / "people" / "ann.json").write_text(json.dumps(dict(head=dict(crown=q(h["crown"]), chin=q(h["chin"]), tilt=math.degrees(math.atan2(-h["down"][0], h["down"][1]))))))
    p = F.place("bakery")
    for n, _ in p.layers:
        s = drawing.surface(960, 540)
        s.getCanvas().scale(.25, .25)
        drawing.play(s.getCanvas(), p.ops(n, {}, .25))
        s.makeImageSnapshot().save(str(out / "places" / f"shop.{n}.png"), film.sk.kPNG)
    (out / "places" / "shop.json").write_text(json.dumps(dict(size=[p.w, p.h], head=p.head, layers=p.layers, light=p.light)))
    G = film.Film(out, dict(shots=[dict(shot="1", place="shop", frames=24, camera=[1700, 1000, 2600], people=[dict(who="ann", at=[1250, 760])])]))
    H = film.Film(home, dict(shots=[dict(shot="1", place="bakery", frames=24, camera=[1700, 1000, 2600], people=[dict(who="mira", at=[1250, 760], face=dict(look=[0, 0]))])]))
    a, c = picture(G.shots[0], 2), picture(H.shots[0], 2)
    half = np.s_[:, :200]                                      # without the window, where it rains
    ok("a film from plain pictures looks like the one from code", np.abs(a - c)[half].mean() < 6, float(np.abs(a - c)[half].mean()))
    ok("and the gate says that a picture cannot act", "cannot act" in gate.faults(gate.Trial(out, "ann"))[0])


def the_page(home):
    """The examples in Night.md, exactly as they stand there."""
    text, out = (HERE / "night" / "Night.md").read_text(encoding="utf-8"), home / "page"
    for block in re.findall(r"```python\n(.*?)```", text, re.S):
        f = out / block.split("\n")[0].strip("# ")
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(block)
    F = film.Film(out, json.loads(re.search(r"```json\n(.*?)```", text, re.S)[1]))
    found = gate.faults(gate.Trial(out, "ann", 200))
    ok("the drawing in Night.md passes the gate", not found, found)
    found, _ = checks.check(F)
    ok("the film in Night.md has no other question than the yes for its drawing", {q.kind for q in found} == {"approved"}, [str(q) for q in found])
    said = set(re.findall(r"`(\w+)`", text[text.index("## The checks"):text.index("## What it cannot do")]))
    ok("Night.md names every check", set(checks.KINDS) <= said, set(checks.KINDS) - said)
    every = film.SHOT | film.PERSON | film.THING | film.LINE | film.SOUND | film.MUSIC | film.BED | (film.FILM - {"note"})
    ok("and every field of the table", all(re.search(rf"[`\"]{k}[`\"]", text) for k in every), [k for k in every if not re.search(rf"[`\"]{k}[`\"]", text)])
    return F


def from_nothing(home):
    """The way of somebody who begins: start.py makes the folder, the storyboard becomes the table, a picture comes out. What start.py writes into about.json for the helpers must not stop the film machine."""
    new, shelf = home.parent / "new", HERE.parent / "assets" / "example-film"
    call = lambda f, *a: subprocess.run([sys.executable, "-B", str(HERE / f), *map(str, a)], capture_output=True, text=True)
    call("start.py", "film", new, "New")
    (new / "boards" / "1-first.json").unlink(missing_ok=True)
    for name in ("boards", "cast", "places", "stage", "charts", "takes"):
        shutil.copytree(shelf / name, new / name, dirs_exist_ok=True)
    a, b = call("board.py", "film", new), run("frame", new, "101", 10, "--wide", 320)
    ok("a film begun with start.py goes through board.py to a first picture", a.returncode == 0 and b[0] == 0 and list((new / "out").glob("101*.png")), (a.stdout + a.stderr)[-300:] + b[1][-300:])


def recordings(home):
    """A line with a recording: found with and without its ending, the mouth follows it, and nobody mumbles."""
    t = np.arange(sound.RATE) / sound.RATE
    v = np.where((t > .25) & (t < .75), .5 * np.sin(2 * np.pi * 220 * t), 0)
    sound.write(home / "sounds" / "line_01.wav", np.stack([v, v], 1))
    row = lambda file: dict(shots=[dict(shot="1", place="bakery", frames=30, camera=dict(on="mira"), people=[dict(who="mira", at=[1290, 846], blinks=False)], says=[dict(who="mira", says="oh oh oh", at=2, file=file)])])
    for name in ("line_01", "line_01.wav"):
        s = film.Film(home, row(name)).shot("1")
        s.layout(.25)
        spoken = sorted(f for f, (m, _) in s.persons[0].talk.items() if m != "rest")
        ok(f"a recording called {name} is used, and the mouth moves only while there is a voice", s.lines[0]["recorded"] and 6 <= spoken[0] <= 8 and 18 <= spoken[-1] <= 20, spoken)


def words(home):
    """The command itself."""
    code, t = run("check", DEMO)
    ok("check on the clean demo: OK, no question, and what it cannot tell", code == 0 and t.startswith("OK 8 shots") and "LOOK" not in t and "This cannot tell" in t, t)
    keep = (home / "film.json").read_text()
    (home / "film.json").write_text(keep.replace('"camera": [2130', '"kamera": [2130', 1))
    code, t = run("check", home)
    ok("a wrong word in the table is refused, and the right ones are named", code == 2 and t.startswith("CANNOT RUN") and "'kamera'" in t and "camera" in t, t)
    (home / "film.json").write_text(keep)
    many = [checks.Finding("01", i, "still", "nothing") for i in range(20)] + [checks.Finding("02", 3, "jumps", "the cup jumps")]
    top, rest = checks.sorted_out(many)
    ok("twenty equal questions are one line, and the rare one stands first", [q.kind for q in top] == ["jumps"] and list(rest) == ["still"] and len(rest["still"]) == 20, (top, rest))
    code, t = run("moves", home, home / "nothing.mp4")
    ok("movements of a film that was not printed: CANNOT RUN", code == 2 and "no printed film" in t, t)
    code, t = run("frame", home, "99", 0)
    ok("a shot that is not there: CANNOT RUN, and the shots there are", code == 2 and "01, 02" in t, t)
    (home / "cast.py").write_text((home / "cast.py").read_text() + "\n# changed\n")
    ok("a drawing that was changed after the yes needs a new one", gate.standing(home, "mira") == "it was changed after the yes", gate.standing(home, "mira"))


# -------------------------------------------------------------------- snow
def weather():
    from night.effects import Effect
    for name, most in (("snow", .55), ("leaves", .65)):
        e = Effect({"effect": name, "area": [0, 0, 3000, 2000], "amount": 30}, 230, "test")
        at = [{j: (x, y) for j, x, y, *_ in e._sinking(i, np.random.default_rng(e.seed), .06, 1.1)} for i in range(60)]
        steps = [(b[j][0] - a[j][0], b[j][1] - a[j][1]) for a, b in zip(at, at[1:]) for j in a if b[j][1] > a[j][1]]
        ok(f"{name}: every one goes its own way downwards, without a jump", len(steps) > .93 * 59 * 30 and max(math.hypot(*s) for s in steps) < most * 230, (len(steps), max(math.hypot(*s) for s in steps) / 230))
    e, lies = Effect({"effect": "bits", "at": [500, 300], "floor": 1500}, 230, "test"), []
    for f in (0, 8, 60):
        s = drawing.surface(1000, 1700)
        e.draw(s.getCanvas(), f)
        rows = np.nonzero(s.makeImageSnapshot().toarray()[..., 3].max(1) > 60)[0]
        lies.append((int(rows.min()), int(rows.max())) if len(rows) else None)
    ok("bits fall from the hand to the ground and stay there", (lies[0] is None or lies[0][1] < 450) and lies[1][1] > 450 and lies[2][0] > 1400, lies)


# -------------------------------------------------------------------- a program of somebody's own prints
def own_program():
    import os
    had, said = os.environ.pop("MallocLargeCache", None), []
    for switch in (None, "0"):
        if switch: os.environ["MallocLargeCache"] = switch
        film._lean.cache_clear()
        with contextlib.redirect_stderr(io.StringIO()) as q: film._lean(); film._lean()
        said.append(q.getvalue())
    os.environ.pop("MallocLargeCache", None); os.environ.update({"MallocLargeCache": had} if had else {}); film._lean.cache_clear()
    ok("who prints on a Mac without the memory switch is told so, once", said[1] == "" and said[0].count("MallocLargeCache=0") == (sys.platform == "darwin"), said)


# -------------------------------------------------------------------- the picture closes in a circle
def closing_circle():
    from night.effects import Effect
    row = {"effect": "iris", "at": [600, 250], "size": 1.2, "from": 10, "frames": 36, "deep": math.hypot(600, 350)}

    def black(e, f):
        """Which part of a picture of 1000 x 600 is black, and how far the hole reaches from its middle to the right and down."""
        s = drawing.surface(1000, 600)
        e.draw(s.getCanvas(), f)
        a = s.makeImageSnapshot().toarray()[..., 3] > 128
        return a.mean(), int(np.argmax(a[250, 600:])) if a[250, 600:].any() else 400, int(np.argmax(a[250:, 600])) if a[250:, 600].any() else 350
    e = Effect(row, 100, "test")
    ok("iris: nothing before it begins, and its first picture still shows everything", e.drawing(9) is None and black(e, 10)[0] < .001, black(e, 10))
    ok("iris: then it stands round the last thing, as large as it was told", all(abs(black(e, f)[1] - 120) < 4 and abs(black(e, f)[2] - 120) < 4 for f in (27, 32, 37)), [black(e, f) for f in (27, 32, 37)])
    ok("iris: after its frames it is shut, and it stays shut to the end of the shot", all(black(e, f)[0] == 1 for f in (45, 46, 80, 300)), [black(e, f)[0] for f in (44, 45, 46, 80, 300)])
    far = [black(e, f)[1] for f in range(10, 46)]
    ok("iris: it runs on ones and slows down before it stands: no picture twice while it closes, no jump at the end of the way", len({e.drawing(f) for f in range(10, 46)}) == 36 and all(a - b < 40 for a, b in zip(far[8:], far[9:])), far)
    o = Effect({**row, "like": "opens"}, 100, "test")
    ok("iris that opens: black before it begins, then it lets everything free and is gone", black(o, 0)[0] == 1 and black(o, 10)[0] == 1 and black(o, 45)[0] < .001 and o.drawing(46) is None, [black(o, f)[0] for f in (0, 10, 45)])


# -------------------------------------------------------------------- what moves inside a place
OFFICE = """from pen import *
from night.acts import between, hold, pulse, sway, swings
SIZE, HEAD, EYE = (3840, 2160), 230, 600
LAYERS = [("wall", 1.4)]
EFFECTS = [{"effect": "lamp", "layer": "wall"}]
def wall(c, state): wash(c, box(-900, -900, 5700, 4000), "e8dcc0")
def door(c, i, e): wash(c, box(400, 400, 10 + 1000 * between(e, i), 1200), "d02020")
def lamp(c, i, e): wash(c, box(2400, 100, 200, 200), ("3050c0", "30c050")[hold(i, 3, (2, 4))])
ACTS = {"door": door, "lamp": lamp}
"""


def acts_of_a_place(home):
    """A door that opens in a shot, a lamp that always lives there. Drawn by the file of the place."""
    from types import SimpleNamespace as Some

    from night import acts
    home = home / "acts"
    (home / "places").mkdir(parents=True)
    (home / "places" / "office.py").write_text(OFFICE)
    shot = lambda **more: film.Film(home, {"title": "acts", "shots": [{"shot": "1", "place": "office", "frames": 40, "camera": [1920, 1080, 3840], **more}]}).shots[0]
    s = shot(effects=[{"effect": "door", "layer": "wall", "at": [[0, 0], [10, 0], [20, 1]]}])
    im = [picture(s, f) for f in range(0, 40, 2)]
    wide = [8 * int(((q[125, :, 0] > 150) & (q[125, :, 2] < 90)).sum()) for q in im]
    ok("a door of the place opens on the pictures that the shot names", max(wide[:6]) < 40 and 350 < wide[7] < 460 and min(wide[10:]) > 960 and wide == sorted(wide), wide)
    ok("and is something new for the check", {10, 20} <= set(checks.events(s)), checks.events(s))
    blue = [bool(q[25, 312, 2] > 150) for q in im]
    ok("what always lives there needs no word in the shot, and does not go in a beat", {True, False} == set(blue) and not any((shot().picture(0, .25).toarray()[125, :, 0] > 150) & (shot().picture(0, .25).toarray()[125, :, 2] < 90)), blue)
    still = [bool(picture(shot(still=True), f)[25, 312, 2] > 150) for f in range(0, 40, 4)]
    ok("in a shot that is told to be still it keeps its first drawing", len(set(still)) == 1, still)

    def says(**more):
        try:
            picture(shot(**more), 0)
        except film.Wrong as e:
            return str(e)
        return ""
    q = says(effects=[{"effect": "gate", "layer": "wall"}])
    ok("refused: a movement nobody has drawn. The place's own ones are named", "no effect is called 'gate'" in q and "door, lamp" in q, q)
    (home / "places" / "office.py").write_text(OFFICE.replace('{"door": door', '{"dust": door'))
    drawing._modules.clear()
    film._places.clear()                                       # the film machine keeps every place that it has read
    q = says()
    ok("refused: a name that the machine has already", "dust is an effect of the film machine already" in q, q)
    e = Some(first=0, row={"at": [[10, 1.]]})
    far = [abs(acts.swings(e, i)) for i in range(60)]
    ok("what was knocked swings and comes to rest", max(far[:5]) == 0 and max(far[5:12]) > .6 and max(far[50:]) < .1 and max(far[20:30]) < max(far[5:12]), [round(q, 2) for q in far[::4]])
    light = [acts.pulse(i, 3) for i in range(200)]
    ok("a lamp that is not quite steady: bright most of the time, dark now and then, the same on every print", sum(q > .85 for q in light) > 140 and min(light) < .6 and light == [acts.pulse(i, 3) for i in range(200)], round(min(light), 2))


# -------------------------------------------------------------------- the background of a close-up
STRIPES = """from pen import *
from toon.gouache import painted
SIZE, HEAD, EYE = (3840, 2160), 230, 600
LAYERS = [("wall", 1.6)]
def wall(c, state):
    wash(c, box(-900, -900, 5700, 4000), "e8dcc0")
    for x in range(-900, 4800, 8): wash(c, box(x, -900, 3, 4000), "a03020")
"""


def behind_a_face(home):
    """Thin lines get soft behind a face. What is painted with a brush stays sharp."""
    from night import effects
    home = home / "near"
    shutil.copytree(DEMO, home, ignore=shutil.ignore_patterns("out", "__pycache__"))
    (home / "places" / "lines.py").write_text(STRIPES)
    (home / "places" / "strokes.py").write_text(STRIPES.replace("def wall", "@painted\ndef wall"))

    def seen(place, **more):
        """How strong the stripes of the wall are in the corner of a close-up."""
        film._places.clear(), effects._looks.clear()
        F = film.Film(home, {"title": "near", "marks": {place: {"mira": [1920, 900]}}, "shots": [
            {"shot": "1", "place": place, "frames": 24, "camera": {"on": "mira", "head": .6}, "people": [{"who": "mira"}], **more}]})
        return round(float(picture(F.shots[0], 0, .5)[20:80, 20:160].std(1).mean()), 1)
    soft, sharp = seen("lines"), seen("lines", blur=0)
    ok("behind a face thin lines get soft", soft < .5 * sharp, (soft, sharp))
    ok("a wall painted with a brush stays sharp there", seen("strokes") == seen("strokes", blur=0) > 2 * soft, (seen("strokes"), seen("strokes", blur=0)))
    (home / "look.json").write_text('{"like": "cartoon"}')
    ok("and every place of a film with the cartoon look, unless somebody wants it soft", (seen("lines"), seen("lines", blur=1)) == (sharp, soft), (seen("lines"), seen("lines", blur=1), sharp, soft))
    film._places.clear(), effects._looks.clear()


# -------------------------------------------------------------------- hands, things and a counter
SHOP = """from pen import *
SIZE, HEAD, EYE = (3840, 2160), 230, 600
LAYERS = [("wall", 1.4), ("counter", .99)]
LEDGES = dict(counter=["counter", [-400, 4240], [%d, %d]], floor=["wall", [0, 3840], [1900, 2100]])
def wall(c, state): wash(c, box(-900, -900, 5700, 4000), "e8dcc0")
def counter(c, state): wash(c, box(-900, %d, 5700, 2400), "3050c0")
"""
CUP = """from pen import *
HEADS = .4
def draw(c, state):
    wash(c, box(0, 0, 80, 100), "d02020")
    c.grip(40, 50)
"""


def things_in_hands(home):
    """One thing that goes from hand to hand and onto the counter; hands that reach over it; somebody who comes in later."""
    import board
    home = home / "shop"
    shutil.copytree(HERE.parent / "assets" / "example-film" / "takes", home / "takes", ignore=shutil.ignore_patterns("*.mp4", "*.jpg", "kept"))
    for d in ("places", "things"):
        (home / d).mkdir()
    ben = {"who": "ben", "take": "ben-reads-watch", "stands": [1500, 1950]}
    q = next(iter(film.takes.take(home, "ben-reads-watch")["people"].values()))
    where = lambda row, f, w: film.grip_at(F, F.place("first"), row, w, f)
    (home / "places" / "first.py").write_text(SHOP % (1100, 1180, 1100))
    (home / "things" / "cup.py").write_text(CUP)
    table = lambda people, things, n=60: {"title": "shop", "shots": [{"shot": "1", "place": "shop", "frames": n, "camera": [1920, 1080, 3840], "people": people, "things": things}]}
    F = film.Film(home, {"title": "shop", "shots": [{"shot": "1", "place": "first", "frames": 9, "camera": [1920, 1080, 3840]}]})
    last = q["rows"][-1]
    up = min(("left", "right"), key=lambda w: where(ben, last, w)[1])      # the hand with the watch goes up
    down = "right" if up == "left" else "left"
    n = last + 60
    edge = round((where(ben, last, up)[1] + where(ben, last, down)[1]) / 2)                     # a counter between the two hands
    (home / "places" / "shop.py").write_text(SHOP % (edge, edge + 90, edge))
    ann = {**ben, "who": "ann", "mirror": True, "stands": [2 * where(ben, last, up)[0] - 1500, 1950]}      # the same person as in a mirror: their hands meet at the end
    row = {"thing": "cup", "held": [[0, f"ben {up}"], ["meet", f"ann {up}"]]}
    F = film.Film(home, table([ben, ann], [row], n))
    s = F.shots[0]
    s.layout(.25)
    a, b = s.things
    near = lambda p, q, most: math.dist(p, q) < most * 230
    hand = lambda who, f: where(who, f, up)
    mid = lambda t, f: (lambda x: (x[0], x[1] - .2 * 230))(t.base(f))
    ok("one thing in \"held\" is in one place at a time", [sum(t.seen(f) for t in s.things) for f in range(n)] == [1] * n)
    ok("a held thing stays in the hand", all(near(mid(a, f), hand(ben, f), .1) for f in range(a.row["until"])), [(mid(a, 0), hand(ben, 0))])
    m = b.row["from"]
    ok("\"meet\" finds the picture on which the hands are nearest", near(hand(ben, m), hand(ann, m), .15), (m, hand(ben, m), hand(ann, m)))
    steps = [math.dist(mid(next(t for t in s.things if t.seen(f)), f), mid(next(t for t in s.things if t.seen(f + 1)), f + 1)) for f in range(m - 2, n - 1)]
    ok("it does not jump when it changes hands", max(steps) < .3 * 230, max(steps))
    rows = lambda **more: [(r["who"] if "who" in r else r["hand"], r["from"], r.get("until")) for r in film.Film(home, table([ben, ann], [{**row, **more}], n)).shots[0].thing_rows]
    ok("\"from\" beside \"held\": it is not there before", rows(**{"from": 5}) == [("ben", 5, m), ("ann", m, None)] and rows(**{"from": m + 1}) == [("ann", m + 1, None)], (m, rows(**{"from": 5}), rows(**{"from": m + 1})))
    # ---- set down: where the hand let it go, or a question if the hand is far above the counter
    deep = {**ben, "stands": [1500, 1950 + edge - round(where(ben, last, up)[1])]}
    down_row = {"thing": "cup", "held": [[0, f"ben {up}"], [n - 20, {"on": "counter"}]]}
    F = film.Film(home, table([deep], [down_row], n))
    F.shots[0].layout(.25)
    b, c = F.shots[0].things
    x, y = c.base(n - 1)
    ok("it stands on the counter where the hand let it go", edge <= y <= edge + 90 and abs(x - b.base(n - 20)[0]) < .2 * 230, (x, y, edge, b.base(n - 20)))
    ok("and the checks do not ask about it", not [q for q in checks.check(F)[0] if q.kind == "jumps"], [str(q) for q in checks.check(F)[0]])
    far = checks.check(film.Film(home, table([ben], [down_row], n)))[0]
    ok("found: a thing let go high above the counter [jumps]", [q for q in far if q.kind == "jumps"], [str(q) for q in far])
    # ---- the arms: over the counter if the hand is over it, else behind it
    s = film.Film(home, table([ben], [], n)).shots[0]
    im = picture(s, last)
    blue = lambda p: im[round(p[1] / 8), round(p[0] / 8), 0] < 100 < im[round(p[1] / 8), round(p[0] / 8), 2]
    ok("a hand over the counter is seen, a hand behind it is not", not blue(where(ben, last, up)) and blue(where(ben, last, down)), [im[round(p[1] / 8), round(p[0] / 8)].tolist() for p in (where(ben, last, up), where(ben, last, down))])
    tables = [film.Film(home, table([{**ben, "away": far}], [], n)).shots[0].layout(.25).persons[0].counter for far in (1., 1.6)]
    ok("a ledge that is much nearer than somebody is not their table", tables[0] is not None and tables[1] is None, tables)
    s = film.Film(home, table([{**ben, "leaves": 20}, ann, {**ben, "enters": 20}], [{"thing": "cup", "at": [1500, 1500], "behind": "ben"}], n)).shots[0].arrange(.25)
    ok("a thing behind somebody with two takes is behind both", s.things[0].order < min(p.order for p in s.persons), (s.things[0].order, [p.order for p in s.persons]))
    reach = {**ben, "stands": [1500, 1950 + edge + 60 - round(where(ben, last, up)[1])]}
    s = film.Film(home, table([{**reach, "arms_over": [up]}], [], n)).shots[0]
    im = picture(s, last)
    ok("an arm that is told to lie on the counter lies on it", not blue(where(reach, last, up)), im[round(where(reach, last, up)[1] / 8), round(where(reach, last, up)[0] / 8)].tolist())
    # ---- the hand that lies on the counter holds something: over the counter goes the whole arm, over the thing the hand alone
    s = film.Film(home, table([ben], [{"thing": "cup", "hand": "ben", "which": up, "size": 900}], n)).shots[0].arrange(.25)
    s.picture(last, .25)
    who, cup = s.persons[0], s.things[0]
    plate, thing = who.top(last), cup.laid(last)

    def over_it(p):
        c = film.surface(480, 270)
        c.getCanvas().scale(.25, .25)
        p.lay(c.getCanvas())
        t = film.surface(480, 270)
        t.getCanvas().scale(.25, .25)
        thing.lay(t.getCanvas())
        return int(((c.toarray()[..., 3] > 127) & (t.toarray()[..., 3] > 127)).sum())
    few, all_ = over_it(who.past(last, plate)), over_it(plate)
    ok("a sleeve over the counter bites nothing out of what its own hand holds", 0 < few < .6 * all_, (few, all_))
    # ---- a sheet of paper before the shoulder: the arm that holds it comes out from behind it, and does not grow out of its middle
    from types import SimpleNamespace as Some
    sk = film.sk

    def before_paper(way, side="right", paper=(40, 40, 200, 100), covers=True, **row):
        """One arm (shoulder, elbow, wrist, grip) laid over a sheet of paper that the right hand holds. Back: is the arm seen at this point?"""
        def plate_of(draw):
            s = film.surface(260, 200)
            draw(s.getCanvas())
            return film.Plate(s.makeImageSnapshot(), 0, 0, 1)
        path, who = sk.Path(), film.Taken.__new__(film.Taken)
        path.addPoly([sk.Point(*q) for q in way], False)
        who.row, who.size, who.tucked, who.key, who.arms = row, 100, {}, lambda f: (0, "arms"), lambda f: side[0].upper()
        bones = dict(zip((f"{side} shoulder", f"{side} elbow", f"{side} wrist", "grip"), way))
        who.at_frame = lambda name, f, which="right": [bones.get(name, (900, 900))] if name != "grip" or which == side else [(900, 900)]
        who.shot = Some(things=[Some(holder=who, seen=lambda f: True, row={"which": "right", "covers": covers}, key=lambda f: 1, laid=lambda f: plate_of(lambda c: c.drawRect(sk.Rect.MakeLTRB(*paper), sk.Paint(Color=0xffffffff))))])
        a = who.tuck(0, plate_of(lambda c: c.drawPath(path, sk.Paint(Color=0xff808080, Style=sk.Paint.kStroke_Style, StrokeWidth=14)))).image.toarray()[..., 3]
        return lambda *points: [bool(a[y, x] > 127) for x, y in points]
    arm = ((130, 60), (130, 150), (60, 150), (60, 80))
    seen = before_paper(arm)
    ok('"covers": a paper before the shoulder: the arm begins at its edge, the hand is before it', seen((130, 75), (130, 130), (60, 130), (60, 88)) == [False, True, True, True], seen((130, 75), (130, 130), (60, 130), (60, 88)))
    seen = before_paper(arm, covers=False)
    ok('without "covers" the arm lies before the paper as a whole', seen((130, 75), (130, 130)) == [True, True])
    seen = before_paper(arm, paper=(40, 70, 200, 82))
    ok("a pole covers no arm", seen((130, 76)) == [True])
    seen = before_paper(arm, arms_over=["right"])
    ok("an arm in \"arms_over\" stays before the paper as a whole", seen((130, 75)) == [True])
    seen = before_paper(((240, 190), (180, 150), (150, 120), (150, 70)), "left")
    ok("the other hand, when it lies on the paper, to write or to point, stays before it", seen((150, 80)) == [True])
    seen = before_paper(((130, 60), (130, 150), (200, 150), (240, 150)), "left")
    ok("the other arm, whose shoulder is behind the paper as well, does not grow out of it", seen((130, 75), (130, 130), (220, 150)) == [False, True, True], seen((130, 75), (130, 130), (220, 150)))
    # ---- the check asks for the word: a wide sheet before the chest, and the arm lies over it
    plain = film.Film(home, table([ben], [], n)).shots[0].layout(.25); c = plain.camera
    spots = [((q[0] - c.w / 2) / c.k + c.x, (q[1] - c.h / 2) / c.k + c.y) for q in (plain.persons[0].at_frame(name, last)[0] for name in ("left shoulder", "right shoulder", "hips middle"))]
    chest, held_at = [(spots[0][0] + spots[1][0]) / 2, .35 * (spots[0][1] + spots[1][1]) + .3 * spots[2][1]], where(ben, last, up)
    (home / "things" / "sheet.py").write_text(CUP.replace("HEADS = .4", "HEADS = 1.6").replace("box(0, 0, 80, 100)", "box(0, 0, 360, 160)").replace("c.grip(40, 50)", f"c.grip({180 + (held_at[0] - chest[0]) / 2.3:.1f}, {80 + (held_at[1] - chest[1]) / 2.3:.1f})"))

    def asked(who=ben, **row):
        q = film.Film(home, table([who], [{"thing": "sheet", "hand": "ben", "which": up, **row}], n)).shots[0].arrange(checks.SMALL)
        return checks.arms_over(q, q.things[0], last)
    ok("a sheet before the chest of somebody behind a counter: the hand lies over it, the sleeve does not", asked() <= checks.ARMS, asked())
    ok("found: arms that are told to lie over everything lie over it too [arms]", asked({**ben, "arms_over": [up]}) > checks.ARMS, asked({**ben, "arms_over": [up]}))
    ok("whoever has written \"covers\" is not asked, and nobody is asked about a cup", asked(covers=False) == asked(covers=True) == asked(thing="cup") == 0., (asked(covers=False), asked(covers=True), asked(thing="cup")))
    free = {**ben, "away": 1.6}                                # the counter is not his table: only his hand goes over the sheet
    alone, skin_of, film.skin_of = asked(free), film.skin_of, lambda *a: None
    glove, film.skin_of = asked(free), skin_of
    ok("away from a counter the hand alone lies over the sheet: no question. In a glove the whole arm does, and there is one", 0 < alone < checks.ARMS < glove, (alone, glove))
    # ---- one thing on both sides of a cut has one size
    two = lambda **second: film.Film(home, {"title": "shop", "shots": [{"shot": name, "place": "shop", "frames": 60, "camera": [1920, 1080, wide], "people": [ben], "things": [{"thing": "cup", "hand": "ben", "which": up, **more}]} for name, wide, more in (("1", 3840, {}), ("2", 2400, second))]})
    grown = lambda **second: [q for q in checks.check(two(**second))[0] if q.kind == "scale" and "shot 1" in q.text]
    ok("the camera comes nearer, the cup keeps its size beside the hand: no question", not grown(), [str(q) for q in grown()])
    s = two().shots[1].layout(.25); right = s.things[0].true; wrong = grown(size=round(1.3 * right))
    ok("found: after the cut the cup is a third larger, with the number that cures it [scale]", wrong and f'"size": {right:.0f}' in wrong[0].text and not grown(size=round(right)), ([str(q) for q in wrong], right))
    # ---- a low light behind somebody: a long shadow away from it, and the person stays as it was
    (home / "places" / "open.py").write_text(SHOP % (2140, 2150, 2140))      # no counter before the feet
    lit_by = lambda at: picture(film.Film(home, {"title": "shop", "shots": [{"shot": "1", "place": "open", "frames": n, "camera": [1920, 1080, 3840], "people": [ben], "things": [], **({"light": {"low": {"at": at}}} if at else {})}]}).shots[0], last).astype(int)
    plain, behind, before = lit_by(None), lit_by([600, 1300]), lit_by([1500, 2150])
    ys, xs = np.nonzero((plain - behind).max(2) > 12)
    ok("a low light behind somebody: a long shadow, away from the light", len(xs) > 200 and xs.mean() > 1500 / 8 and ys.mean() > 1950 / 8 - 4, (len(xs), xs.mean() if len(xs) else 0, ys.mean() if len(ys) else 0))
    ok("a low light before somebody: no shadow towards us", not np.abs(plain - before).max(), np.abs(plain - before).max())
    # ---- a walk: only the foot that stands has a dark patch
    step = {"joints": {"left ball of foot": [301, 679], "right ball of foot": [196, 676]}, "floor": [[291, 716], [198, 688]]}
    walks = type("Walks", (), {"told": {"drawings": [step], "head": 94.}, "away": 1., "number": lambda s, f: 0, "at_frame": lambda s, name, f: step["floor"]})()
    ok("a foot that swings past has no patch of its own", film.Feet(walks, 0).spots(0) == [[198, 688]], film.Feet(walks, 0).spots(0))
    step["joints"]["right ball of foot"] = [196, 639]
    ok("both feet in the air: both keep it", len(film.Feet(walks, 0).spots(0)) == 2)
    # ---- somebody who comes later, and goes
    s, empty = film.Film(home, table([ben, {**ann, "enters": 20, "leaves": 40}], [], n)).shots[0], film.Film(home, table([ben], [], n)).shots[0]
    same = [not np.abs(picture(s, f) - picture(empty, f)).max() for f in (10, 30, 45)]
    ok("\"enters\" and \"leaves\": before and after, nobody", same == [True, False, True], same)
    # ---- the storyboard keeps both rows
    rows = board.rows_of({"things": [{"thing": "cup", "on": "counter", "x": 900}]}, {"things": [{"thing": "cup", "hand": "ben", "until": 30}, {"thing": "cup", "on": "counter", "x": 1700, "from": 30}]}, "things", "thing")
    ok("two rows for one thing in a shot stay two rows", len(rows) == 2 and rows[0]["until"] == 30 and rows[1]["from"] == 30 and rows[1]["x"] == 1700, rows)
    for what, held, word in (("a hand that nobody has", [[0, "ben middle"]], "which hand"), ("a person who is not there", [[0, "tom left"]], "not in this shot"), ("pictures that go backwards", [[20, "ben left"], [10, {"on": "counter"}]], "must rise")):
        try:
            film.Film(home, table([ben], [{"thing": "cup", "held": held}], n)).shots[0].layout(.25)
            ok(f"told: {what}", False, "no word")
        except film.Wrong as e:
            ok(f"told: {what}", word in str(e), e)


def nobody_waits_to_look():
    """The only place on the computer is taken: every command of night.py answers at once, and a print looks at its film before it waits for a place."""
    import os
    with tempfile.TemporaryDirectory() as line:
        (Path(line) / ".turns").write_text("1")
        env = {**{k: v for k, v in os.environ.items() if k not in ("STAGE_TURN", "STAGE_FIRST", "STAGE_LAST")}, "STAGE_LINE": line}
        start = lambda *a, **how: subprocess.Popen([sys.executable, "-B", *map(str, a)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, **how)
        holds = start("-c", f"import sys; sys.path.insert(0, {str(HERE / 'stage')!r}); import turn; turn.take(); print('has it', flush=True); sys.stdin.read()", stdin=subprocess.PIPE)
        holds.stdout.readline()
        said = []
        for a in (("--help",), ("print", line)):
            q = start(HERE / "night" / "night.py", *a)
            try:
                said.append(q.communicate(timeout=60)[0])
            except subprocess.TimeoutExpired:
                q.kill()
                said.append("it waits")
        holds.communicate("")
    ok("somebody prints: any other command of night.py answers at once", "night.py yes" in said[0], said[0][-200:])
    ok("and a second print looks at its film first, before it waits for a place", "there is no film.json" in said[1], said[1][-200:])


def chin_over_sleeve():
    """What is cut by the head is cut by the head of that picture, and not by the head at rest: an arm that is painted once more over a table or a held thing, and a thing in a hand behind the chin."""
    from types import SimpleNamespace as Some
    from night import night
    sk, paint = film.sk, lambda colour: film.sk.Paint(Color=colour, AntiAlias=True)
    c, about = drawing.Canvas(), sk.Rect.MakeWH(200, 240)
    head = lambda c, jaw: c.drawOval(sk.Rect.MakeLTRB(70, 20, 130, 100 + jaw), paint(0xffd02020))
    for part, draw in (("body", lambda: c.drawRect(sk.Rect.MakeLTRB(50, 90, 150, 240), paint(0xff3050c0))), ("armR", lambda: c.drawRect(sk.Rect.MakeLTRB(30, 80, 170, 130), paint(0xffe0d0b0))), ("face", lambda: head(c, 0))):
        with c.part(part):
            draw()                                             # a sleeve that lies right under the chin

    class Jaw:                                                 # a head that is painted anew for every face, as a film's own code does it: a step that cannot say how large it is
        def span(self, ops): return 2, 3
        def steps(self, ops, s): yield lambda c: head(c, s["jaw"])
    jaws, over, who = [0, 40, 12, 0, 40], ["R"], film.Taken.__new__(film.Taken)
    who.row, who.size, who.away, who.life, who.counter, who.tucked = {}, 80, 1., None, None, {}
    who.told = {"rows": [0], "head": 80, "drawings": [{"face": {"points": {"crown": [100, 20], "chin": [100, 100]}}}]}
    who.states, who.pictures, who.fronts, who.tops, who.holds = {}, {}, {}, {}, []
    who.shot = Some(n=len(jaws), out=1., things=[], light={"strength": 0}, camera=Some(room=lambda away: (about, 1.)))
    who.drawing, who.head_now = lambda own: (Some(ops=c.ops, bare=c.ops, front=[], about=about), Jaw()), lambda f: (100, 60)
    who.now, who.matrix = lambda f: ({"jaw": jaws[f]}, {"_d": 0, "_a": over[0]}), lambda d: sk.Matrix()
    arms = film.Front(who, 1.)

    def on_paper(*draw):
        s = film.surface(200, 240)
        for q in draw:
            q(s.getCanvas())
        return s.makeImageSnapshot().toarray().astype(int)
    sleeve = [on_paper(lambda c: arms.paint(c, f))[..., 3] for f in range(len(jaws))]
    heads = [on_paper(lambda c: head(c, jaw))[..., 3] for jaw in jaws]
    on = [int((a[h == 255] > 0).sum()) for a, h in zip(sleeve, heads)]
    ok("a jaw falls over a sleeve that is painted once more: not one point of the arm lies inside the head", on == [0] * len(jaws), on)
    whole = [int((a[82:128, 32:168][h[82:128, 32:168] == 0] < 255).sum()) for a, h in zip(sleeve, heads)]
    ok("and beside the chin the sleeve is whole", whole == [0] * len(jaws) and all(a.max() == 255 for a in sleeve), whole)
    twice = [int(np.abs(on_paper(lambda c: who.paint(c, f)) - on_paper(lambda c: who.paint(c, f), lambda c: arms.paint(c, f))).max()) for f in range(len(jaws))]
    ok("with nothing in between one does not see that the arm is painted twice", max(twice) < 60, twice)      # a soft edge that lies there twice is a little darker
    ok("the same face again is the same arm, another face is another one", (sleeve[0] == sleeve[3]).all() and (sleeve[1] == sleeve[4]).all() and arms.key(0) == arms.key(3) != arms.key(1), [arms.key(f) for f in range(3)])
    over[0] = ""
    ok("where no arm is painted once more, nothing changes with the face", arms.key(0) == arms.key(1) and not on_paper(lambda c: arms.paint(c, 1)).any())

    def cup(y):
        """A cup in the right hand, its upper edge at this height. The arm is painted before the head, so the chin lies over the cup."""
        t = film.Thing.__new__(film.Thing)
        t.row, t.name, t.holder, t.shot, t.path, t.away, t.ledge, t.veils, t.plates, t.now, t.foot, t.unit = {"which": "right"}, "cup", who, who.shot, (), 1., None, {}, {}, "{}", (0, 0), 1.
        box = sk.Rect.MakeLTRB(80, y, 120, y + 40)
        q = drawing.Canvas()
        q.drawRect(box, paint(0xff20a040))
        t.drawing, t.place, t.matrix = lambda f: Some(ops=q.ops, box=box), lambda f: (0., 0., 0.), lambda *a: sk.Matrix()
        return t
    t, far = cup(95), cup(195)
    seen = [on_paper(lambda c: t.paint(c, f))[..., 3] for f in range(len(jaws))]
    on = [int((a[h == 255] > 0).sum()) for a, h in zip(seen, heads)]
    ok("a cup before the chin, and the jaw falls: not one point of the cup lies inside the head", on == [0] * len(jaws), on)
    whole = [int((a[96:134, 81:119][h[96:134, 81:119] == 0] < 240).sum()) for a, h in zip(seen, heads)]      # (a soft edge may differ by a hair)
    ok("and below the chin the cup is whole", whole == [0] * len(jaws), whole)
    ok("near the head a held thing is a new picture with every face, far from it it is not", t.key(0) == t.key(3) != t.key(1) and far.key(0) == far.key(1) == far.key(2), [q.key(f) for q in (t, far) for f in range(3)])
    s = Some(persons=[], items=[t], camera=Some(moves=False))
    acts = [night._acts(s, 0)]
    t.place = lambda f: (f / 9, 0., 0.)                        # the hand goes up and down with the breath
    acts.append(night._acts(s, 1))
    t.now = '{"empty": true}'
    ok("a breath and a word move the cup in the hand, and are nothing that somebody does. Another state of the cup is", acts[0] == acts[1] != night._acts(s, 1), acts)


def hand_over_the_thing():
    """Only the hand goes over what it holds. The upper sleeve behind it cut a wedge out of a matchbox."""
    import skia as sk
    from night import drawing
    rect = lambda *v: (lambda p: (p.addRect(sk.Rect.MakeLTRB(*v)), p)[1])(sk.Path())
    op = lambda part, colour, *v: drawing.Op("fill", part, 0, (), sk.Paint(Color=int(f"ff{colour}", 16)), rect(*v))
    ops = [op("body", "dca937", 0, 0, 200, 200), op("armL", "aa7829", 100, 0, 200, 200), op("armL", "e8c4a4", 60, 60, 120, 120), op("head", "e8c4a4", 0, 0, 200, 20)]      # trunk, sleeve, hand, and a head of the same colour
    m, room = sk.Matrix(), sk.Rect.MakeWH(200, 200)
    whole = drawing.visible(ops, {"armL"}, m, room, 1.)
    hand = drawing.cut_to(whole, *drawing.skin_of(ops, "armL", "e8c4a4"), m)
    see = lambda p, x, y: int(p.image.toarray()[int(y - p.y), int(x - p.x), 3])
    ok("the hand goes over the thing, the sleeve behind it does not", (see(whole, 160, 90), see(hand, 90, 90), see(hand, 160, 90)) == (255, 255, 0), (see(whole, 160, 90), see(hand, 90, 90), see(hand, 160, 90)))
    ok("an arm without skin of that colour, in a glove, goes over it as a whole", drawing.skin_of(ops, "armL", "123456") is None)
    two = drawing.together([hand, drawing.Plate(whole.image, 300, 40, 1.)])
    ok("two hands, one plate", (two.x, two.y, two.image.width(), two.image.height()) == (0, 0, 500, 240) and see(two, 90, 90) == see(two, 450, 130) == 255 and see(two, 250, 90) == 0, (two.x, two.y, two.image.width(), two.image.height()))
    # ---- the same in a film: who holds something, whose drawing it is, and what the words in the storyboard change
    from types import SimpleNamespace as Some
    d, who = Some(ops=ops, bare=ops), film.Taken.__new__(film.Taken)
    who.acted = lambda d, reading, face: d.ops

    def over(covers=False, rig=False, **row):
        """Is the hand painted once more over what the left hand holds, and is the sleeve?"""
        who.row, who.counter, who.holds = row, None, [(0, 9, ("left",), covers)]
        who.told = {"drawings": [{"rig": {}} if rig else {}], "look": {"skin": "e8c4a4"}}
        p = who.over(d, None, {}, {"_a": who.arms(0), "_h": who.arms(0, hands=True)}, m, room, 1.)
        return see(p, 90, 90) == 255, see(p, 160, 90) == 255
    ok("somebody holds a thing: the hand alone goes over it", over() == (True, False), over())
    ok("somebody whom a file of the film draws keeps the whole arm, whatever words that file has", over(rig=True) == (True, True), over(rig=True))
    ok("\"arms_over\" is the whole arm, and \"covers\" gets the whole arm to choose from", over(arms_over=["left"]) == over(covers=True) == (True, True), (over(arms_over=["left"]), over(covers=True)))
def eyes_find_somebody():
    """"look": "otto" by the name: she stands, he sits before her. And open eyes under a bent head look sly: who is bent shows the lids."""
    from types import SimpleNamespace as Some
    from night import face

    def eyes(up, his, turn=-60.):
        """Where do her eyes go when her head is turned so many degrees up (below zero: down) and his is there, in heads from hers?"""
        she, he = film.Taken.__new__(film.Taken), Some(who="otto", x=100. * his[0], y=100. * his[1], there=lambda f: True)
        she.who, she.x, she.y, she.size, she.row, she.start, she.told = "mira", 0., 0., 100., {}, 0, dict(head=100, rows=[0], drawings=[dict(face=dict(up=up, turn=turn))])
        she.head_now = lambda f: (0., 0.)
        return film.Shot.towards(Some(persons=[she, he], things=[], place=Some(told={}, singles={}), name="1"), she, "otto", 0)
    x, y = eyes(-10., (3., 1.2))
    ok("she stands and he sits: her eyes go down to his face, not over his head", x > .7 and .25 < y < .7, (x, y))
    ok("  her head is bent to him as far as that: the eyes stay in the middle", abs(eyes(-22., (3., 1.2))[1]) < .1, eyes(-22., (3., 1.2)))
    ok("  her head is bent lower than he sits: she looks up at him", eyes(-45., (3., 1.2))[1] < -.4, eyes(-45., (3., 1.2)))
    ok("two people of one size look straight at each other", eyes(0., (3., .1))[1] < .1 and eyes(0., (-3., .1))[0] < -.7, (eyes(0., (3., .1)), eyes(0., (-3., .1))))

    def lid(up, y=0., turn=0.):
        """How far the upper lids are down (1: shut) for a head bent so far, with the eyes so far down (below zero: up)."""
        f = face.Face.__new__(face.Face)
        f.bowed(dict(up=up, turn=turn))
        return f._lids(dict(lids=0., look=(0., y), squint=0.))[0]
    ok("who holds the head up has the eyes as they are drawn", lid(0.) == lid(-15.) == lid(30.) == 0., (lid(0.), lid(-15.), lid(30.)))
    ok("who bends over the table shows the lids", .6 < lid(-40.) < .9 and lid(-28.) < lid(-40.), (lid(-28.), lid(-40.)))
    ok("  and who looks up from under the brow does not", lid(-40., -.6) < 0, lid(-40., -.6))


def finished_drawings(home):
    """What only the real drawings can tell: is a head whole, do two takes of one person fit together, does a body move at all, does the camera go as fast as the one it follows?"""
    home = home / "shop"
    last = lambda name: next(iter(film.takes.take(home, name)["people"].values()))["rows"][-1]
    n = last("ann-turns") + 10
    one = {"who": "ann", "take": "ann-turns", "stands": [1500, 1950]}
    show = lambda people, frames, **more: film.Film(home, {"title": "shop", "shots": [{"shot": "1", "place": "shop", "frames": frames, "camera": [1500, 1150, 3000], "people": people, "things": [], **more}]}).shots[0].layout(.25)
    s = show([{**one, "leaves": n}, {**one, "take": "ann-stands-up", "from": n, "enters": n}], n + 40)
    ok("two takes that fit together: no question", not checks.joins(s), checks.joins(s))
    s = show([{**one, "leaves": n}, {**one, "take": "ann-stands-up", "from": n - last("ann-stands-up"), "enters": n}], n + 40)
    ok("found: she sits, and in the next drawing she stands [join]", checks.joins(s) and "begins" in checks.joins(s)[0][1], checks.joins(s))
    s = show([{**one, "leaves": n}, {**one, "take": "ann-stands-up", "from": n, "enters": n, "stands": [1600, 1950]}], n + 40)
    class Runs(film.Taken):
        """Runs to the left on twos, .4 heads a drawing."""
        def __init__(self, take, stands, **row):
            spot = lambda i: dict(face=dict(points=dict(crown=[-40 * i, 0], chin=[-40 * i, 100])), joints={"left shoulder": [60 - 40 * i, 130], "right shoulder": [-60 - 40 * i, 130], "hips middle": [-40 * i, 300]}, grip={})
            self.who, self.size, self.x, self.y, self.row, self.told = "ann", 100, stands, 50, dict(take=take, stands=[stands, 900], **row), dict(head=100, drawings=[spot(i) for i in range(10)])

        def number(self, f): return max(0, f - self.row.get("from", 0)) // 2

        def there(self, f): return self.row.get("enters", 0) <= f < self.row.get("leaves", 10 ** 9)
    from types import SimpleNamespace as Shot
    on = lambda x: checks.joins(Shot(persons=[Runs("ann-runs", 1000, leaves=20), Runs("ann-stops", x, **{"from": 20, "enters": 20})], n=40, camera=Shot(k=1.)))
    ok("two takes of a run that go on step by step: no question", not on(600), on(600))
    ok("found: she runs to the left and lands a step to the right, with the place where she belongs [join]", on(680) and "back, against its own way" in on(680)[0][1] and '"stands": [600, 900]' in on(680)[0][1], on(680))
    q = checks.joins(s); ok("found: she sits a little further to the right, with the numbers that cure it", q and '"stands": [150' in q[0][1] and "95" in q[0][1], q)
    whole = show([one], 60, camera=[1500, 1150, 3000]); p = whole.persons[0]; x, y, k = checks.head_of(whole, p, 0); top = y - checks.reach(p, 0)[0] * k; ok("a whole head: no question", not checks.cut_heads(whole), checks.cut_heads(whole))
    far = 1150 + (top + .03 * whole.film.h) / whole.camera.k; q = checks.cut_heads(show([one], 60, camera=[1500, far, 3000])); ok("found: the edge takes only the hair, shot, picture and side", q and "upper edge" in q[0][3] and "finished" in q[0][3], (q, top, far))
    joint = {"hips middle": [0, 300], "left elbow": [150, 200], "right elbow": [-150, 200]}; draw = lambda left: dict(face=dict(points=dict(crown=[0, 0], chin=[0, 100])), joints=joint, grip=dict(left=left, right=[-90, 420]))
    ok("a hand at the glasses, the chin and the hip is known; a hanging one is neither", [(checks.touched(draw(q), "left", 100) or [0])[0] for q in ([40, 45], [20, 105], [80, 240], [90, 420], [60, 330])] == ["eyes", "chin", "hip", 0, 0], [checks.touched(draw(q), "left", 100) for q in ([40, 45], [20, 105], [80, 240], [90, 420], [60, 330])])
    before = {**draw([80, 240]), "hands": dict(left=[1., "", 0., .38, True, 1., 0.], right=[1., "", 0., .05, True, 1., 0.])}; ok("a hand that lies on the table before them is not at the hip, though it looks so from the front", checks.touched(before, "left", 100) is None)
    class Holder(film.Taken):
        def __init__(self, hand): self.who, self.start, self.size, self.told = "ann", 0, 200, dict(rows=[0, 30, 90], head=100, drawings=[draw(q) for q in ([90, 420], hand, [90, 420])])
    from types import SimpleNamespace as Some
    rests = lambda hand, heat=None, **thing: checks.resting_hands(Some(row=dict(heat=heat) if heat else {}, persons=[Holder(hand)], camera=Some(k=1.), film=Some(h=1080, fps=24), n=120, thing_rows=[thing] if thing else []))
    ok("found: a hand at the chin for two and a half seconds [hand]; not in a quiet scene, not with a telephone in it", len(rests([20, 105])) == 1 and rests([20, 105])[0][0] == 30 and "chin" in rests([20, 105])[0][1] and not rests([20, 105], "quiet") and not rests([20, 105], held=[[0, "ann left"]]) and not rests([90, 415]), rests([20, 105]))
    # a bench belongs to its take: there before she comes, gone when her next take brings its own
    s = show([{**one, "leaves": 20}, {**one, "take": "ann-stands-up", "from": 20, "enters": 20}], 60).arrange(.25); seats = [[bool(i.key(f)) for i in s.items if isinstance(i, film.Furniture)] for f in (5, 40)]
    ok("one bench at a time for two takes of one person", len(seats[0]) == 4 and seats[0] == [not x for x in seats[1]] and sum(seats[0]) == 2, seats)
    s = show([{**one, "enters": 30}], 60).arrange(.25); ok("a bench stands there before its person comes", all(i.key(0) and i.key(59) for i in s.items if isinstance(i, film.Furniture)))
    # how alive is it: she turns at the beginning, then nothing for four seconds
    import contextlib, io
    from night import night
    F = film.Film(home, {"title": "shop", "shots": [{"shot": "1", "place": "shop", "frames": n + 100, "camera": [1500, 1150, 3000], "people": [{**one, "blinks": False}], "things": []}]}); out = io.StringIO()
    with contextlib.redirect_stdout(out): code = night.alive(F, type("A", (), {"shot": []}))
    ok("found before printing: a picture that stands still too long", code == 1 and "LOOK" in out.getvalue() and "longest stop" in out.getvalue(), out.getvalue())
    # a runner, and a camera that goes along: he stays where he is in the picture
    import gzip
    runs = json.loads(gzip.decompress((home / "takes" / "ann-turns.json.gz").read_bytes())); q = next(iter(runs["people"].values())); d = q["drawings"][0]; q["rows"], q["drawings"] = list(range(48)), []
    for i in range(48):
        e = json.loads(json.dumps(d)); go = lambda v: [v[0] + 12 * max(0, i - 10), *v[1:]]
        e["joints"], e["grip"], e["face"]["points"] = ({a: go(b) for a, b in w.items()} for w in (e["joints"], e["grip"], e["face"]["points"])); q["drawings"].append(e)
    (home / "takes" / "ann-runs.json.gz").write_bytes(gzip.compress(json.dumps(runs).encode()))
    s = show([{**one, "take": "ann-runs", "stands": [700, 1950]}], 48, camera=[1000, 1150, 1900], follow="ann", ease=[0, 47]); x = [checks.head_of(s, s.persons[0], f)[0] for f in range(16, 48)]
    ok("a camera that follows goes as fast as the runner", max(x) - min(x) < .02 * s.film.w and s.camera.go[0] > 200, (min(x), max(x), s.camera.go))


# -------------------------------------------------------------------- places that live
YARD = {"name": "yard", "kind": "open", "box": [-8, -6, 8, 9], "hour": "noon", "light": "southwest", "beyond": {q: "hills" for q in ("north", "south", "east", "west")}, "leaves": 1,
        "things": [{"tree": [2.2, 4.5], "size": 5.5}, {"tree": [-6, 7.5], "size": 6}, {"bush": [-1.2, 4.4]}, {"pond": [-2.6, 1.6], "size": [3, 1.6]}, {"lamppost": [3.4, 1.2]}],
        "people": {"ann": {"at": [-.6, .6], "faces": "south"}, "ben": {"at": [1.6, .7], "faces": "west"}},
        "views": {"wide": {"from": [0, -6], "to": [0, .8], "wide": 7, "high": 1.6}, "walk": {"from": [-3, -6], "to": [-3, .8], "wide": 7, "goes": 6, "high": 1.6}}}


def life(home):
    """A yard is painted in half size with everything that lives in it, and the film machine plays it without a word in the table."""
    from night import life as L
    from night.effects import Effect
    try:
        sys.path.insert(0, str(HERE / "places"))
        import cv2
        import places
        import places_life
    except ImportError as e:
        return print(f"  not tested: places that live ({e})")
    w = L.Wind("yard", .5)
    t = np.arange(0, 240, 1 / 24)
    near, far = w(t), w(t, 2 * L.SPEED)
    ok("the wind is calm half of the time, a gust comes at least every ten seconds, and it is two seconds later where the wind needs two seconds to",
       .45 < (near < .1).mean() < .85 and all(near[i:i + 240].max() > .3 for i in range(0, len(t) - 240, 48)) and np.abs(near[:-48] - far[48:]).max() < 1e-6, ((near < .1).mean(), near.max()))
    ph = [(q, i) for q in (0., .33, .67, 1.) for i in range(3)]
    for start in (0, 7):
        k = L.play("tree", ph, 480, start, 24, w, 3., "tree 1", set(range(100, 160)))
        new = [i for i in range(1, 480) if k[i] != k[i - 1]]
        gaps = np.diff(new)
        ok(f"a tree changes on twos, is never a clock, never jumps, and keeps still behind a face that speaks (shot at {start})",
           len(k) == 480 and all((i + start) % 2 == 0 for i in new) and len(set(gaps)) > 4 and max(abs(k[i] // 3 - k[i - 1] // 3) for i in new) <= 1 and not any(ph[k[i]][0] for i in range(120, 160)) and len([i for i in new if 110 < i < 160]) < 3, (new, sorted(set(gaps))))
    g = Effect({"effect": "gust", "area": [0, 1300, 3840, 2160], "eye": 900, "high": 1.6}, 230, "test", w).ground
    way = [g.at(i) for i in range(240)]
    step = np.array([np.hypot(b[0] - a[0], (b[1] - a[1])) for a, b in zip(way, way[1:])])
    ok("leaves lie, run with a gust, never faster than the wind, and lie again on the ground", (step < .004).mean() > .4 and (step > .08).mean() > .02 and np.sort(step.ravel())[-40:].min() < .6 and min(s[2].min() for s in way) >= 0 and all((a[2] < .8).all() for a in way), ((step < .004).mean(), (step > .08).mean(), step.max()))

    place = places.Place(copy.deepcopy(YARD), people=False)
    c = [place.camera(v) for v in ("wide", "walk")]
    q = [abs(place.put(x, (-.6, .6))[0] - place.put(x, (1.6, .7))[0]) for x in c]
    ok("a view that goes along for six metres is that much longer and has the same scale", c[0]["W"] == 3840 and abs(c[1]["W"] - 3840 * 13 / 7) < 3 and abs(q[0] / q[1] - 1) < .03, (c[1]["W"], q))
    d = home / "places"
    save = places_life.Saver(d, "yard_wide", places.save)
    _, facts = place.paint("wide", (1920, 1080), life=save, say=False)
    places_life.save(d, "yard_wide", place, facts, places.save)
    (d / "yard_wide.json").write_text(json.dumps(facts), encoding="utf-8")
    kinds = {q["kind"] for q in facts["alive"]}
    ok("trees, bush, grass and water live by themselves, leaves lie ready", {"tree", "bush", "grass", "water"} <= kinds and "gust" in [q["effect"] for q in facts["effects"]], (kinds, facts["effects"]))
    r = max((q for q in facts["alive"] if q["kind"] == "tree"), key=lambda q: q["box"][2] - q["box"][0])
    im, (x0, y0, x1, y1) = cv2.imread(str(d / r["file"]), -1)[..., 3], r["box"]
    cell = lambda i: im[i // r["across"] * (y1 - y0):][:y1 - y0, i % r["across"] * (x1 - x0):][:, :x1 - x0].astype("i2")
    rest, gale = cell(0), cell(len(r["phases"]) - 2)
    apart = np.abs(rest - gale).sum()
    slid = min(np.abs(rest - np.roll(gale, (y, x), (0, 1))).sum() for x in range(-24, 25, 2) for y in range(-6, 7, 2))
    ok("a gust is a new drawing of the tree, not the old one moved", slid > .5 * apart > 0, slid / max(apart, 1))

    row = {"shot": "91", "place": "yard_wide", "frames": 96, "camera": [960, 540, 1920]}
    talks = {**row, "shot": "94", "people": [{"who": "mira", "stands": [1500, 982], "away": .985}], "says": [{"who": "mira", "says": "On the table. Gently.", "at": 30}]}
    F = film.Film(home, {"title": "yard", "voices": json.loads((home / "film.json").read_text(encoding="utf-8")).get("voices", {}), "shots": [talks, row, {**row, "shot": "92", "still": True}, {**row, "shot": "93", "state": {"wind": 0}}]})
    keys = {n: [F.shot(n).arrange(.25).key(f) for f in range(96)] for n in ("91", "92", "93")}
    new = {n: sum(a != b for a, b in zip(k, k[1:])) for n, k in keys.items()}
    level = lambda n: max(q.row["phases"][q.key(f)][0] for q in F.shot(n).items if isinstance(q, film.Alive) and q.row["kind"] == "tree" for f in range(96))
    ok("it lives without a word: more than eight new drawings a second, no more than twelve; \"still\" stops it, \"wind\": 0 keeps the trees calm", 32 <= new["91"] <= 48 and new["92"] == 0 and level("93") == 0 < level("91"), (new, level("91"), level("93")))
    s = F.shot("94").arrange(.25)
    behind = [q for q in s.items if isinstance(q, film.Alive) and q.quiet()]
    ok("the tree behind a speaking face keeps still, the others do not", 0 < len(behind) < 4 and all(len({q.key(f) for f in range(min(q.quiet()) + 12, max(q.quiet()))}) == 1 for q in behind if q.row["kind"] == "tree"), [(q.name, [q.key(f) for f in sorted(q.quiet())]) for q in behind])
    a, b = (picture(F.shot("91"), f) for f in (0, 60))
    ok("and one sees it", (np.abs(a - b).max(2) > 12).mean() > .004, (np.abs(a - b).max(2) > 12).mean())


def main():
    start, keep = time.time(), Path(sys.argv[sys.argv.index("--keep") + 1]).resolve() if "--keep" in sys.argv else None
    with tempfile.TemporaryDirectory() as d:
        home = Path(d).resolve() / "demo"
        shutil.copytree(DEMO, home, ignore=shutil.ignore_patterns("out", "__pycache__"))
        F = film.Film(home)
        numbers(F)
        persons(home)
        bent_drawings(home)
        pictures(F)
        found, _ = checks.check(F)
        ok("the clean demo has no warning", not found, [str(q) for q in found])
        n = faults(home, F.table)
        f = printed(home, F.table, F)
        if keep:
            keep.mkdir(parents=True, exist_ok=True)
            shutil.copy(f, keep / f.name)
            print(run("sheet", home, "--out", keep / "night-demo.jpg")[1].strip())
        by_pictures(home, F)
        the_page(home)
        from_nothing(home)
        recordings(home)
        words(home)
        weather()
        closing_circle()
        acts_of_a_place(home)
        behind_a_face(home)
        own_program()
        nobody_waits_to_look()
        hand_over_the_thing()
        eyes_find_somebody()
        life(home)
        things_in_hands(home)
        chin_over_sleeve()
        finished_drawings(home)
    print(f"{len(bad)} FAULTS: {'; '.join(bad)}" if bad else f"ALL GOOD: {n} planted faults found, the clean film without a warning, {time.time() - start:.0f} seconds")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
