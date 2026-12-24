#!/usr/bin/env python3
"""Tests the project folder: does bible.py find it, say enough and not too much, refuse to guess, and see planted faults? All people here are invented.

  selftest_bible.py          about 30 seconds. Needs numpy and opencv; the two tests with bodies need the 3D stage too. Nothing stays behind."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
import cv2
import numpy as np
import bible as B

bad = []


def ok(what, good, text=""):
    print(("ok    " if good else "FAULT ") + what)
    if not good:
        bad.append(what)
        print("      " + "\n      ".join(str(text).strip().splitlines()[-12:]))


def run(*a, at=None):
    r = subprocess.run([sys.executable, "-B", str(HERE / "bible.py"), *map(str, a)], capture_output=True, text=True, cwd=at)
    return r.returncode, r.stdout + r.stderr


def bgr(h):
    return tuple(int(h[i:i + 2], 16) for i in (4, 2, 0))


def times(h, m):
    return "".join("%02x" % round(int(h[i:i + 2], 16) * int(m[i:i + 2], 16) / 255) for i in (0, 2, 4))


def drawing(path, paint, wide=1920, pen=3, dark=1., clear=False):
    """A plain picture: a head and a coat, each half in shadow, with an outline. dark: the skin so many times as bright."""
    im = np.zeros((1080, 1920, 4), np.uint8)
    im[:] = (0, 0, 0, 0) if clear else (190, 200, 196, 255)
    skin = [tuple(int(v * dark) for v in bgr(c)) for c in paint["skin"]]
    coat = [bgr(c) for c in paint["coat"]]
    for x0, x1, i in ((0, 960, 0), (960, 1920, 1)):
        m = np.zeros(im.shape[:2], np.uint8)
        cv2.ellipse(m, (960, 330), (170, 230), 0, 0, 360, 255, -1)
        m[:, :x0] = m[:, x1:] = 0
        im[m > 0] = (*skin[i], 255)
        cv2.rectangle(im, (max(x0, 620), 600), (min(x1, 1300), 1079), (*coat[i], 255), -1)
    cv2.ellipse(im, (960, 330), (170, 230), 0, 0, 360, (*bgr("2a2230"), 255), pen, cv2.LINE_AA)
    cv2.rectangle(im, (620, 600), (1300, 1079), (*bgr("2a2230"), 255), pen)
    if wide != 1920:
        im = cv2.resize(im, None, fx=wide / 1920, fy=wide / 1920)
    cv2.imwrite(str(path), im if clear else im[..., :3])
    return path


def main():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t).resolve()
        b, deep = t / "film" / "production" / "bible", t / "film" / "scripts" / "shots"
        deep.mkdir(parents=True)

        # the template
        c, o = run("who", "mira", "--bible", B.TEMPLATE)
        ok(f"the filled example prints in {len(o.splitlines())} lines", c == 0 and 8 < len(o.splitlines()) <= B.WHO and "wears" in o and "(" + "why" not in o, o)

        # new
        ok("without a bible it says how to begin", "bible.py new" in run("who", at=deep)[1])
        c, o = run("new", b)
        ok("new makes an empty bible without the example", c == 0 and (b / "film.md").is_file() and not (b / "characters" / "mira").exists() and not (b / "characters" / "NAME").exists(), o)
        ok("new never writes over a bible", run("new", b)[0] == 2)
        c, o = run("lint", at=deep)
        ok("lint in an empty bible, found from a folder of scripts, names what is missing", c == 1 and "'look:' is missing" in o and "nobody yet" in o, o)

        # two people and a place
        for n in ("Ann", "Bo", "Cy", "Dee"):
            run("new-person", n, at=deep)
        run("new-place", "Kitchen", at=deep)
        ok("a card is never made twice", run("new-person", "ann", at=deep)[0] == 2)
        write = lambda p, x: (b / p).write_text(x if isinstance(x, str) else json.dumps(x), encoding="utf-8")
        write("film.md", "# Test | flat and calm\nwhat: a test\nframe: 1920 x 1080\nlook: flat\nalways: whole arms\nclient: \"no puppets\"\ndecides: the client\n")
        write("look.json", {"pen": {"width at 1920": [3, 6]}, "black at most": 3, "light": {"day": {"says": "from the left", "shadow times": "c8b8c0"}, "night": {"says": "one lamp", "all times": "808cb0", "shadow times": "b0b0b0"}}})
        ann = "# Ann | small, quick, never still\nalso: Annie, the baker\nwho: runs the shop\nwants: to sell it\nstands: wide\nmoves: hands first\nface: round\nnever: sits\nwears: green coat\nwears in ballroom, kitchen night: red cloak\nsides: ring on her left\nclient: \"like my aunt\"\n"
        write("characters/ann/card.md", ann)
        write("characters/ann/body.json", {"sex": "f", "age": 60, "height": 1.60, "kg": 75, "film_head": 1.3, "drawn": {"shoulders in drawn heads": 1.5}})
        P = {"skin": ["e3b795", "a98478"], "coat": ["4f7d5a", "3a5a45"], "red cloak": "a03038"}
        write("characters/ann/look.json", {"lines in the face": 14, "paint": P})
        write("characters/ann/draw.txt", "bust: people.ann(c, turn)")
        for n, k in (("bo", 1.86), ("cy", 1.75), ("dee", 1.70)):
            write(f"characters/{n}/card.md", f"# {n.title()} | tall and slow\nwho: a neighbour\nstands: bent\nnever: runs\nwears: brown coat\n" + "".join(f"{q}: {'word ' * 30}\n" for q in ("moves", "face", "hands", "sides", "wants", "client")))
            write(f"characters/{n}/body.json", {"sex": "m", "age": 40, "height": k, "kg": 80})
            write(f"characters/{n}/look.json", {"paint": {"skin": "c89070", "coat": "6a4a35"}})
            write(f"characters/{n}/draw.txt", "bust: people." + n)
        write("places/kitchen/card.md", "# Kitchen | low and warm\nwhere: door on our left\nin night: only the oven glows\n")
        write("places/kitchen/measures.json", {"table": ".75 m"})

        # add
        big = drawing(t / "big.png", P, wide=3000)
        c, o = run("add", "Annie", "good", big, "the round back and both hands", "--by", "client", at=deep)
        p = b / "characters/ann/good/01-round-back-and-both-hands.jpg"
        ok("add makes the picture small and writes the line", c == 0 and p.is_file() and cv2.imread(str(p)).shape[1] == B.WIDE and p.stat().st_size < B.HIGH and B.table(p.parent / "notes.csv")[0]["approved by"] == "client", o)
        noise = np.random.default_rng(1).integers(0, 255, (1200, 2000, 3), np.uint8)
        cv2.imwrite(str(t / "noise.png"), noise)
        run("add", "Ann", "bad", t / "noise.png", "far too much detail", at=deep)
        q = next((b / "characters/ann/bad").glob("*.jpg"), None)
        ok("a picture full of detail also stays under 300 KB", q and q.stat().st_size < B.HIGH)
        ok("the same picture twice is refused", run("add", "Ann", "good", big, "once more the same", at=deep)[0] == 2)
        ok("a picture without a reason is refused", "teaches nothing" in run("add", "Ann", "good", t / "noise.png", "nice", at=deep)[1])
        ok("only client or director can say yes", run("add", "Ann", "good", t / "noise.png", "one two three", "--by", "me", at=deep)[0] == 2)
        for i in range(B.GOOD - 1):
            cv2.imwrite(str(t / "x.png"), np.full((90, 160, 3), 20 * i + 9, np.uint8))
            run("add", "Ann", "good", t / "x.png", f"plain number {i}", at=deep)
        cv2.imwrite(str(t / "x.png"), np.full((90, 160, 3), 251, np.uint8))
        c, o = run("add", "Ann", "good", t / "x.png", "one too many", at=deep)
        ok("the ninth good picture is refused, and it asks which one teaches less", c == 2 and "teaches less" in o, o)
        run("add", "Kitchen", "night", t / "x.png", "the oven glows", at=deep)
        ok("a place has one picture for each light", (b / "places/kitchen/night.jpg").is_file() and run("add", "Kitchen", "night", t / "noise.png", "the oven again", at=deep)[0] == 2)

        # who and shot
        c, o = run("who", at=deep)
        ok("who: one line for each person", c == 0 and all(f"  {n}:" in o for n in ("ann", "bo", "cy", "dee")) and "yes from the client" in o, o)
        c, o = run("shot", "the baker, Bo, Cy and Dee; kitchen; night; Ann pours tea", at=deep)
        n = len(o.splitlines())
        ok(f"shot with four people: {n} lines", c == 0 and n <= B.SHOT and all(x in o for x in ("ANN", "BO", "CY", "DEE", "oven glows", "OPEN THIS", "Left out for space")), o)
        ok("clothes by place and light: red cloak by night, green coat by day", "red cloak" in o and "wears: green coat" not in o and "wears: green coat" in run("shot", "Ann; kitchen; day", at=deep)[1], o)
        ok("colours are already changed for the night", times("e3b795", "808cb0") in o, o)
        ok("a paint of other clothes is left out", "red cloak a03038" not in run("shot", "Ann; kitchen; day", at=deep)[1])
        c, o = run("shot", "An, Bo; cellar; noon", at=deep)
        ok("unknown person, place and light: said together, nobody guessed", c == 2 and "new-person" in o and "new-place" in o and "'noon'" in o and "ANN:" not in o, o)

        # check
        for what, k, want in (("the right colours pass", {}, ()), ("a cel without background passes", dict(clear=True), ()), ("skin a fifth too dark is seen", dict(dark=.8), ("skin in the shadow", "too dark")), ("a pen twice as thick is seen", dict(pen=14), ("the pen", "too thick"))):
            c, o = run("check", drawing(t / "a.png", P, **k), "Ann", at=deep)
            ok("check: " + what, c == int(bool(want)) and all(w in o for w in want), o)
        c, o = run("check", drawing(t / "a.png", {"skin": ["70c0d8", "4888a0"], "coat": ["d8d040", "a8a030"]}), "Ann", at=deep)
        ok("check: quite another person is not taken for her", c == 1, o)

        # same as, and the 3D stage
        write("characters/dee/body.json", {"same as": "ann", "kg": 60})
        ok("'same as' takes the other body with the own numbers on top", B.body(b, "dee")["height"] == 1.60 and B.body(b, "dee")["kg"] == 60 and "drawn" not in B.bodies(b)["dee"])
        if B.stage_folder(b):
            c, o = run("lineup", t / "row.jpg", "Ann", "Bo", at=deep)
            ok("lineup draws two bodies in one scale", c == 0 and (t / "row.jpg").is_file() and "1.86 m" in o, o)
            (t / "film" / "pose.py").write_text("scenes = dict(one=dict(people=[dict(who='ann', name='ann', pose='stand', at=(0, 0), face=10)], size=(960, 540), camera=dict(at=(0, -4, 1), to=(0, 0, .9), view=32)))\n")
            s = B.stage_folder(b)
            r = subprocess.run([sys.executable, "-B", "-c", "import sys, json, stage; print(json.dumps(stage.bible([stage.Path(sys.argv[1])])))", str(t / "film")], capture_output=True, text=True, cwd=s)
            ok("the stage reads the same bodies from this bible by itself", r.returncode == 0 and json.loads(r.stdout) == B.bodies(b), r.stdout + r.stderr)
            (t / "cast.py").write_text(f"PEOPLE = {B.bodies(b)!r}\n")
            r = subprocess.run([sys.executable, "-B", str(s / "stage.py"), str(t / "film" / "pose.py"), "--people", str(t / "cast.py"), "--out", str(t), "--quick"], capture_output=True, text=True)
            j = next(t.glob("pose-one*.json"), None)
            ok("a pose of her stands on the stage", bool(j), r.stdout + r.stderr)
            if j:
                im = np.full((1080, 1920, 3), 200, np.uint8)
                for n, part in json.loads(j.read_text())["people"]["ann"]["parts"].items():
                    for ring in part.get("outline", []):
                        cv2.fillPoly(im, [np.int32(np.round(np.float32(ring) * 2))], bgr(P["skin"][0] if "head" in n or "hand" in n else P["coat"][0]))
                cv2.imwrite(str(t / "on.png"), im)
                cv2.imwrite(str(t / "off.png"), np.roll(im, 500, 1))
                ok("check --pose: a drawing on the pose passes, one beside it does not", "every part of the posed body" in run("check", t / "on.png", "Ann", "--pose", j, at=deep)[1] and "the drawing left the pose" in run("check", t / "off.png", "Ann", "--pose", j, at=deep)[1])
                ok("check --pose: the body of somebody else is seen", "stands on the body 'ann'" in run("check", t / "on.png", "Bo", "--pose", j, "--person", "ann", at=deep)[1])
        else:
            print("no 3D stage here: lineup and check --pose were not tested")

        # lint
        c, o = run("lint", at=deep)
        ok("lint: a clean bible is OK", c == 0 and o.startswith("OK"), o)
        write("characters/cy/body.json", {"same as": "cy"})
        ok("a body that is the same as itself is named", "leads nowhere" in run("lint", at=deep)[1])
        write("characters/cy/body.json", {"sex": "m", "age": 40, "height": 1.86, "kg": 80})
        write("characters/bo/card.md", "# Bo | tall\nwho: a neighbour, 1.86 m\nmoves: " + "very " * 90 + "\n" + "face: x\n" * 25 + "a line without a key\n")
        write("characters/dee/card.md", "# Dee | short\nalso: Ann\nwants: rest\n")
        write("characters/dee/body.json", {"sex": "f", "age": 30, "height": 1.6, "arm": .7, "drawn_from": 1.3})
        write("voices.csv", "who,voice,record\nZed,deep,sk-" + "a1B2" * 5 + "\n")
        cv2.imwrite(str(b / "characters/bo/good/extra.jpg"), noise)
        with open(b / "characters/ann/good/notes.csv", "a") as fh:
            fh.write("gone.jpg,was here once,somebody,2020-01-01\n")
        (deep.parent / "people.py").write_text("PEOPLE = dict(ann=dict(sex='f', age=60, height=1.65, kg=75))\n")
        c, o = run("lint", at=deep)
        for what, w in (("a length in a card", "stands in the card"), ("a card that is too long", "at most 25"), ("a line nobody reads", "without a key"), ("a line that would be cut", "too long to be printed"), ("one name for two people", "also belongs to"),
                        ("two equal bodies", "typed twice"), ("a length that cannot be chosen, and nothing against the proportions of a smaller person", "body.json: arm cannot be chosen"), ("a missing who", "does not say: who"), ("a voice without a card", "has a voice and no card"), ("something like a key", "looks like a key"),
                        ("a picture without a reason", "has no reason"), ("a picture that is too heavy", "KB, at most"), ("a line without its picture", "which is not there"), ("a yes from nobody known", "client, director or nobody yet"), ("bodies typed in another file, and where they differ", "height 1.65 there, 1.6 here")):
            ok("lint sees " + what, w in o, o)
        ok("lint never prints the key itself", "a1B2a1B2" not in o)
        shutil.rmtree(b)
    print(f"{len(bad)} FAULTS" if bad else "ALL GOOD")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
