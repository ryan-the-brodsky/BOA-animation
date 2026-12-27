#!/usr/bin/env python3
"""Draws small people, lets a program answer in the place of the checkers, and looks whether swarm.py cuts out, asks, counts and judges as its page says. Half a minute, calls no model, costs nothing.

  selftest_swarm.py [KEEPDIR]
"""
if __name__ == "__main__":
    import right_python; right_python.go()
import csv
import gzip
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import neck_examples
import start
import swarm

bad = []
SHOULDER, TIP, W, H = (255, 0, 255), (0, 255, 0), 900, 700      # two colours that nothing else has: are they in the piece that was cut out?
FAKE = '''#!%s
import json, os, re, sys
a = sys.argv[1:]
word = lambda k: a[a.index(k) + 1]
page = re.search(r"Read (.+?) and do exactly", word("-p")).group(1)
name = os.path.basename(page)[:-3]
json.loads(word("--agents"))[word("--agent")]["prompt"]
with open(os.environ["LOG"], "a") as f:
    f.write(json.dumps([name, word("--model"), word("--effort"), word("--tools"), os.getcwd()]) + "\\n")
t, plant = open(page).read(), json.load(open(os.environ["PLANT"]))
out = re.search(r"with the Write tool into (.+?)[.] Then reply", t).group(1)
if name in plant.get("silent", []):
    print(json.dumps({"is_error": True, "result": "the limit of the subscription is reached"})); sys.exit(1)
A = {}
if name.startswith("places"):
    A = {k: plant["points"][k] for k in re.findall(r"^- (\\S+) \\(", t, re.M)}
else:
    form = json.load(open(os.environ["FORM"]))["pages"]
    for k in re.findall(r"^- (\\S+): /", t, re.M):
        asks = form[k.rsplit("-", 1)[1]]["ask"]
        want = {**plant.get(k, {}), **plant.get(name + " " + k, {})}
        A[k] = ["what I see"] + [chr(65 + next(i for i, (x, w) in enumerate(q["answers"]) if (want[q["id"]] in x if q["id"] in want else x == "cannot tell" or q["answers"][-1][0] != "cannot tell"))) for q in asks]
json.dump(A, open(out, "w"))
print(json.dumps({"is_error": False, "result": "done", "total_cost_usd": 0.01, "usage": {"input_tokens": 100, "cache_creation_input_tokens": 900, "cache_read_input_tokens": 5000, "output_tokens": 50}}))
''' % sys.executable


def check(name, ok, said=""):
    print(("ok    " if ok else "FAULT ") + name + ("" if ok else f"   {str(said)[:1500]}"))
    if not ok:
        bad.append(name)


def ask(*args):
    said = io.StringIO()
    with redirect_stdout(said):
        code = swarm.main([str(a) for a in args])
    return code, said.getvalue()


def person(i, x, colour, right=((-70, 130), (-20, 210), (30, 240)), left=((70, 130), (60, 235), (55, 285))):
    """One small person at x; the arms as places of elbow, wrist and tips below the neck. Gives the joints back."""
    y = 170
    cv2.circle(i, (x, y - 60), 48, (170, 200, 235), -1)
    cv2.rectangle(i, (x - 45, y), (x + 45, y + 330), colour, -1)
    a = {"hair_top": [x, y - 108], "chin": [x, y - 12]}
    for name, side, places in (("right", -1, right), ("left", 1, left)):
        S = (x + side * 52, y + 20)
        E, w, t = ((x + p, y + q) for p, q in places)
        for p, q in ((S, E), (E, w)):
            cv2.line(i, p, q, (20, 20, 20), 34)
            cv2.line(i, p, q, colour, 28)
        cv2.line(i, w, t, (170, 200, 235), 22)
        cv2.circle(i, S, 5, SHOULDER, -1)
        cv2.circle(i, t, 5, TIP, -1)
        a[name] = dict(zip(swarm.JOINTS, map(list, (S, E, w, t))))
    return a


def picture(file, *people):
    i = np.full((H, W, 3), (205, 215, 220), "u1")
    cv2.putText(i, file.stem, (12, 680), 0, .6, (90, 90, 90), 1)
    out = {w: person(i, x, c, **arms) for w, x, c, arms in people}
    cv2.imwrite(str(file), i)
    return out


def seen(i, colour):
    return bool((np.abs(i.astype(int) - colour).max(-1) < 60).sum() > 8)


def result(d):
    return {(r["picture"], r["person"], r["side"]): r for r in csv.DictReader(open(d / "faults.csv", encoding="utf-8"))}


def more_necks(d, plant, film):
    """What main() does not ask about necks: somebody without arms or seen from behind, and that a neck nobody could see is never passed. main() has put the false checker in its place."""
    d.mkdir()
    red, blue = (60, 60, 200), (200, 120, 60)
    J = {n: picture(d / f"{n}.png", ("ann", 230, red, {}), ("ben", 640, blue, {})) for n in ("one", "two")}
    i = cv2.imread(str(d / "two.png"))
    cv2.ellipse(i, (230, 132), (16, 8), 0, 0, 360, (40, 30, 120), -1)      # ann speaks
    cv2.imwrite(str(d / "two.png"), i)
    a = J["one"]["ann"]
    S = {f"{w} shoulder": a[w]["shoulder"] for w in swarm.SIDES}
    box = lambda **k: swarm.neck_box({**a, **k}, W, H)
    whole, back = box(), box(chin=None)
    check("a neck: known as well if no arm is to be seen, or if we look from behind and there is no chin", box(right=None, left=None, neck=S) == whole
          and back[0] < 178 and back[1] < 62 and back[2] > 282 and back[3] > 205 and box(chin=None, right=None, left=None) is None, (whole, back))
    check("a neck: the true chin of a tilted head counts, and null means that it is not in the picture", box(chin=[a["chin"][0] + 60, a["chin"][1]])[2] > whole[2] + 40 and box(neck=None) is None)
    check("the same person twice in one picture gets two names", [swarm._called("ben", there) for there in ((), ("ann", "ben"), ("ben", "ben+2"))] == ["ben", "ben+2", "ben+3"])
    J["two"]["ben"]["neck"] = None
    f = d / "film"
    ask("new", f, *(d / f"{n}.png" for n in J))
    swarm.write_rows(f, [dict(zip(swarm.COLUMNS, [n, w, "somebody", x - 160, 20, x + 160, 560, "front", 24])) for n in J for w, x in (("ann", 230), ("ben", 640))])
    (f / "joints.json").write_text(json.dumps(J))
    code, said = ask("make", f)
    book = {b["key"]: b["also"] for b in json.loads((f / "asked.json").read_text()) if b["kind"] == "neck"}
    check("a neck: asked about once, even if the mouth is another one", book == {"ann-one": ["two"], "ben-one": []}, book)
    check("a neck: what is not in the picture is skipped and named", "1 necks are not in the picture and are skipped: ben two" in said, said)
    ask("judge", f)
    plant.write_text(json.dumps({"ben-one-neck": {"like": "like R3"}}))                                    # the chin covers it
    ask("run", f)
    code, said = ask("judge", f)
    check("a neck: what nobody could see is skipped, and not passed", all(x in said for x in ("2 necks of 4 people were looked at", "1 necks are skipped, that is not passed. They are covered in the drawing: ben one",
          "1 necks are skipped, that is not passed. They are not in the picture, or not asked yet: ben two")), said)
    names = [a[5:7] for a, _ in swarm.FORM["neck"]["ask"][0]["answers"] if a.startswith("like ")]
    sheet = cv2.imread(str(swarm.HERE.parent / "assets" / swarm.FORM["neck"]["examples"]))
    neck_examples.sheet(d / "sheet.jpg")
    check("a neck: every example that can be answered is drawn, and the sheet is the one the program draws", names == [t[:2] for t in neck_examples.T] and np.abs(sheet.astype(int) - cv2.imread(str(d / "sheet.jpg"))).mean() < 1, names)
    J, chins = swarm.read(film / "joints.json", {}), []
    for n, q in J.items():
        i = cv2.imread(str(film / "pictures" / f"{n}.png"))
        for a in q.values():
            (x, y), top = a["chin"], a["hair_top"]
            x, y = int(x + .08 * (top[0] - x)), int(y + .08 * (top[1] - y))
            b, g, r = i[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3).mean(0)
            chins.append(r > g > b and r - b > 25)
    check("a neck: in a film of this skill the chin lies on the drawing, and a close-up without arms is asked about too", len(chins) >= 8 and all(chins) and any(not a["right"] and not a["left"] for q in J.values() for a in q.values()), chins)


def side_by_side(d):
    """A hand at the edge of the picture, people who share a page, and the same person twice in one picture."""
    d.mkdir()
    big = np.full((H, W, 3), 200, "u1")
    arm = lambda x: {"hair_top": [x - 200, 60], "chin": [x - 200, 140], "right": {"shoulder": [x - 160, 200], "elbow": [x - 100, 260], "wrist": [x - 30, 300], "tips": [x + 30, 300]}}
    hands = lambda x: [i for kind, _, i, _ in swarm.pieces(big, arm(x)) if kind == "hand"]
    pink = lambda x: [round(float((np.abs(i.astype(int) - swarm.OUTSIDE).max(2) < 12).mean()), 2) for i in hands(x)]
    check("a hand at the edge of the picture: what lies outside is plain pink. A hand that is wholly outside asks nothing", pink(W - 300) == [0] and .4 < (pink(W) or [0])[0] < .6 and not pink(W + 40), [pink(x) for x in (W - 300, W, W + 40)])

    red, blue = (60, 60, 200), (200, 120, 60)
    J = {"one": picture(d / "one.png", ("ann", 150, red, {}), ("ben", 450, blue, {}), ("cem", 750, red, {}))}
    f = d / "few"
    ask("new", f, d / "one.png")
    swarm.write_rows(f, [dict(zip(swarm.COLUMNS, ["one", w, "somebody", x - 140, 20, x + 140, 560, "front", 24])) for w, x in (("ann", 150), ("ben", 450), ("cem", 750))])
    (f / "joints.json").write_text(json.dumps(J))
    (f / "fingers.json").write_text(json.dumps({"ann": 3, "cem": 3}))
    ask("make", f)
    pages = {g: (f / "tasks" / f"{g}.md").read_text() for b in json.loads((f / "asked.json").read_text()) if b["kind"] != "neck" for g in b["pages"]}
    check("people with few pictures share a page, but only those whose hands have as many fingers", set(pages) == {"r1a-several1", "r1a-several1-3"} and "with 3 fingers and a thumb" in pages["r1a-several1-3"] and not re.search(r"ben", pages["r1a-several1-3"])
          and "cartoon" not in pages["r1a-several1"], {k: v[:200] for k, v in pages.items()})

    g = d / "twice"
    ask("new", g, d / "one.png")
    (g / "pictures" / "one.png").rename(g / "pictures" / "101_004.png")
    swarm.write_rows(g, [dict(zip(swarm.COLUMNS, ["101_004", w, "a guard", 0, 0, 100, 100, "front", 24])) for w in ("guard", "guard+2")])
    (g / "asked.json").write_text(json.dumps([dict(person=w, picture="101_004", also=[], side="left", kind="hand", key=f"{w}-101_004-left", file="x.jpg", pages=["r1a-guard"]) for w in ("guard", "guard+2")]))
    with open(g / "faults.csv", "w", encoding="utf-8", newline="") as h:
        c = csv.DictWriter(h, ["state", "picture", "person", "side", "checkers", "signs", "also", "judge"])
        c.writeheader()
        c.writerow(dict(state="FAULT", picture="101_004", person="guard+2", side="left", checkers=1, signs="hand: six fingers", also="", judge="one finger too many"))
    piece = lambda who: SimpleNamespace(shots=["101"], about={"who": who}, key=f"101-{who}", print="")
    r = swarm.told(g, [piece("guard"), piece("guard-2")], "chart")
    check("the same person twice in one picture: a fault of the double is told, and not for somebody who is really called guard-2", r["101-guard"]["weight"] == 2 and "six fingers" in r["101-guard"]["say"] and not r["101-guard"]["open"]
          and r["101-guard-2"]["weight"] == 0, r)


def held_sheet():
    """Somebody holds a sheet from picture 2 to 19 that covers both shoulders. One of its drawings stands four pictures; there an arm may end in the open, and nowhere else."""
    class Box:
        def __init__(self, *q): self.q = q
        left, top, right, bottom = (lambda self, n=n: self.q[n] for n in range(4))

    class Ann:
        who, row, arms = "ann", {}, staticmethod(lambda f: "LR")
        there = staticmethod(lambda f: True)
        at_frame = staticmethod(lambda name, f: ((100 if "left" in name else 40, 90 if "shoulder" in name else 160), 0))

    class Thing:
        row, holder, seen = {"from": 2, "until": 20, "which": "left"}, Ann, staticmethod(lambda f: 2 <= f < 20)
        box = staticmethod(lambda f: Box(0, 50, 140, 200))

    class Shot:
        things, n = [Thing], 30
    runs = [(a, z, n) for n, (a, z) in enumerate(((0, 2), (2, 4), (4, 6), (6, 8), (8, 12), (12, 14), (14, 16), (16, 18), (18, 20), (20, 30)))]
    got = swarm._covered(Ann, Shot, runs)
    both = {f for f, why, _ in got if why == "covered" and {(f, why, w) for w in swarm.SIDES} <= set(got)}
    check("a held sheet covers the shoulders: every second drawing is asked about, and the one between them that stands a little", {3, 7, 10, 13, 17, 19} <= both, got)
    check("the drawings before and after a hand takes a thing and lets it go are asked about, for this hand", {(f, "covered", "left") for f in (1, 2, 19, 20)} <= set(got), got)
    Thing.box = staticmethod(lambda f: Box(90, 170, 110, 190))
    check("a pen in the hand covers no shoulder: only where it is taken and let go", {f for f, *_ in swarm._covered(Ann, Shot, runs)} == {1, 2, 19, 20}, got)


def main(d):
    d.mkdir(parents=True, exist_ok=True)
    held_sheet()
    side_by_side(d / "side-by-side")
    tool, plant, log = d / "bin" / "claude", d / "plant.json", d / "log.txt"
    tool.parent.mkdir(exist_ok=True)
    tool.write_text(FAKE)
    tool.chmod(0o755)
    before = os.environ["PATH"]
    os.environ.update(PATH=f"{tool.parent}{os.pathsep}{before}", PLANT=str(plant), LOG=str(log), FORM=str(HERE.parent / "assets" / "swarm-form.json"))
    asked = lambda: [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []

    # pictures, people, joints
    red, blue, short = (60, 60, 200), (200, 120, 60), dict(right=((-70, 130), (-68, 160), (-68, 190)))
    (d / "own").mkdir(exist_ok=True)
    J = {"one": picture(d / "own" / "one.png", ("ann", 230, red, {}), ("ben", 640, blue, short)),
         "two": picture(d / "own" / "two.png", ("ann", 230, red, dict(right=((-90, 90), (-60, 20), (-40, -20)))), ("ben", 640, blue, short))}
    f = d / "film"
    code, said = ask("new", f, d / "own" / "one.png", d / "own" / "two.png")
    check("pictures of any film are taken over", code == 0 and (f / "pictures" / "two.png").exists() and "EVERY person" in said, said)
    R = [dict(zip(swarm.COLUMNS, [n, w, f"somebody in {c}", x - 160, 20, x + 160, 560, "front", 24])) for n in J for w, x, c in (("ann", 230, "red"), ("ben", 640, "blue"))]
    swarm.write_rows(f, R)
    code, said = ask("make", f)
    check("nobody knows the joints: it cannot run, and says what to do", code == 2 and "points" in said, said)
    (f / "joints.json").write_text(json.dumps(J))
    code, said = ask("make", f)
    book = json.loads((f / "asked.json").read_text())
    check("every arm, hand and neck of every person once, and the same drawing not twice", code == 0 and len(book) == 15 and sum(b["also"] == ["two"] for b in book) == 5 and sum(b["kind"] == "neck" for b in book) == 3, (said, [(b["file"], b["also"]) for b in book]))
    q = d / "known"                                            # a film with a machine of its own says which drawings are the same: nothing is compared, no picture is needed
    shutil.copytree(f, q)
    (q / "joints.json").write_text(json.dumps({**J, "three": {"ann": {**J["one"]["ann"], "same": {"right": "two", "left": "one", "neck": None}}, "ben": J["two"]["ben"] | {"same": {"right": "one", "left": "one", "neck": "one"}}}}))
    swarm.write_rows(q, R + [{**r, "picture": "three"} for r in R[:2]])
    code2, said2 = ask("make", q)
    B = {(b["person"], b["picture"], b["side"], b["kind"]): b["also"] for b in json.loads((q / "asked.json").read_text())}
    check("whoever knows which drawings are the same says so, and none of them is cut out or asked again", code2 == 0 and len(B) == 15 and "three" in B["ann", "two", "right", "arm"] and "three" in B["ann", "one", "left", "hand"] and "three" in B["ben", "one", "neck", "neck"]
          and not any("three" in v for (w, _, s, _), v in B.items() if (w, s) == ("ann", "neck")) and "three" not in B["ann", "one", "right", "arm"], (said2, B))
    check("one page for each person and one for all necks, and the price before anything starts", "3 pages for 3 checkers" in said and "tokens" in said and not asked(), said)
    cuts = {(b["key"], b["kind"]): cv2.imread(str(f / "cuts" / b["file"])) for b in book}
    check("the whole shoulder and the finger tips are in every picture of an arm", all(seen(i, SHOULDER) and seen(i, TIP) for (_, k), i in cuts.items() if k == "arm"), [k for k, i in cuts.items() if k[1] == "arm" and not (seen(i, SHOULDER) and seen(i, TIP))])
    check("the hand is in every picture of a hand", all(seen(i, TIP) for (_, k), i in cuts.items() if k == "hand"))
    check("hair, chin and both shoulders are in every picture of a neck", all(seen(i, SHOULDER) and i.shape[0] > 400 for (_, k), i in cuts.items() if k == "neck"), {k: i.shape for k, i in cuts.items()})
    page = (f / "tasks" / "r1a-ann.md").read_text()
    necks = (f / "tasks" / "r1a-necks.md").read_text()
    check("the necks have a page of their own, with the examples of right and wrong ones", "## Questions for the pictures whose name ends with neck" in necks and "- ann-one-neck: " in necks and "- ben-one-neck: " in necks and "-neck: " not in page
          and str(f / "cuts" / "neck-examples.jpg") in necks and (f / "cuts" / "neck-examples.jpg").exists() and "neck-examples" not in page, necks[-900:])
    check("the page says whose arm, from which side, and where its hand lies", "ann's right arm; this arm comes from the left side, its hand is about" in page and "ann's left hand; its sleeve comes from the right side" in page, page[-900:])

    # checkers and judge
    plant.write_text(json.dumps({
        "ann-one-right-arm": {"forearm": "half of that or less", "cuff": "it lies beside that end"},              # two strong signs
        "ann-one-left-arm": {"elbow": "a wide bow"},                                                              # one strong sign
        "ann-one-neck": {"like": "like W1", "edge": "in pieces"},                                                # a strong sign and a weak one
        "ann-two-neck": {"like": "like W2"},
        "ben-one-neck": {"edge": "in pieces"},
        "ann-two-right-hand": {"lie": "bend another way"},                                                        # one weak sign
        "ben-one-left-hand": {"faces": "back", "points": "down", "thumb": "to the left edge"}}))                   # the back of a hand that hangs, thumb at the left edge: a left one
    code, said = ask("run", f, "effort=low", "neck_effort=high", "at_once=2")
    L = asked()
    check("one small checker for each page, with the model and the effort of the words, two tools, in this folder", code == 0 and sorted(x[0] for x in L) == ["r1a-ann", "r1a-ben", "r1a-necks"] and all(x[1:4] == ["sonnet" if "necks" not in x[0] else "opus", "high" if "necks" in x[0] else "low", "Read,Write"] and Path(x[4]).resolve() == f.resolve() for x in L), (said, L))
    check("it says what they have really used", "Used: 3,150 tokens, 150 of them written; 15,000 more were read again" in said and "0.03 dollars" in said, said)
    paid = json.loads((f / "spent.json").read_text())
    check("and keeps it for every page, with the model", set(paid) == {p.stem for p in (f / "tasks").glob("*.md")} and sum(p["tokens"] for p in paid.values()) == 3150 and all(p["model"] for p in paid.values()), paid)
    code, said = ask("run", f)
    check("what is answered is not asked again", code == 0 and len(asked()) == 3, said)
    code, said = ask("judge", f)
    r = result(f)
    check("two strong signs are a fault, one is worth a look, a weak one stays a sign", code == 1 and [r[k]["state"] for k in (("one", "ann", "right"), ("one", "ann", "left"), ("two", "ann", "right"))] == ["FAULT", "look", "one weak sign"], r)
    check("a neck is judged by itself, not with the arms", [r[k]["state"] for k in (("one", "ann", "neck"), ("two", "ann", "neck"), ("one", "ben", "neck"))] == ["FAULT", "look", "one weak sign"] and "2 arms" not in said and "8 arms and 4 necks" in said, (said, r))
    check("a named neck: look at all necks of this person", "ann: 2 necks named" in said and "look at every neck of ann" in said and "ben: " in said and "necks of ben" not in said, said)
    check("a forearm that is too short is measured without a reader, and alone it is only a sign", r[("one", "ben", "right")]["state"] == "one weak sign" and "of the upper arm" in r[("one", "ben", "right")]["signs"], r)
    check("the same drawing in another picture is named with it", r[("one", "ben", "right")]["also"] == "two" and ("two", "ben", "right") not in r, r)
    check("a left hand on the left arm is right", ("one", "ben", "left") not in r, r)
    check("what was named lies on a sheet, large", (f / "faults-1.jpg").exists() and not (f / "faults-2.jpg").exists())
    (f / "fingers.json").write_text(json.dumps({"ann": 3}))                                                    # ann is a cartoon with large gloves: they hide half a forearm
    ask("judge", f)
    check("the large glove of a cartoon: a forearm counts as short only if the joints say so too", result(f)[("one", "ann", "right")]["state"] == "look", result(f))
    (f / "fingers.json").unlink()
    ask("judge", f)

    # the stronger reader: no fault becomes an order before somebody has seen the whole picture
    q = d / "court"
    shutil.copytree(f, q)
    K = json.loads((q / "court.json").read_text())
    page = (q / "tasks" / "claims-r1-j1.md").read_text()
    check("what two signs call a fault goes to a stronger reader first, with the whole picture beside the place", r[("one", "ann", "right")]["judge"] == "waits" and "2 of the faults wait" in said and len(K) == 2 and page.count("- claim-") == 2 and "red frame" in page
          and all(cv2.imread(str(f / "cuts" / f"{k['id']}.jpg")).shape[1] > 900 for k in K.values()), (said, page[-600:]))
    (q / "answers" / "claims-r1-j1.json").write_text(json.dumps({K["one ann right"]["id"]: ["the hand sits on the elbow", "A"], K["one ann neck"]["id"]: ["the collar covers it", "C"]}))
    code, said = ask("judge", q)
    r2 = result(q)
    check("it is so: a fault, with the reader's words. It is not so: nobody hears of it again", r2[("one", "ann", "right")]["state"] == "FAULT" and r2[("one", "ann", "right")]["judge"] == "the hand sits on the elbow" and ("one", "ann", "neck") not in r2 and "turned down 1" in said, (r2, said))
    code, said = ask("judge", q)
    check("what was judged is not asked again", len(list((q / "tasks").glob("claims-*"))) == 1 and "wait for the stronger" not in said, said)
    B = json.loads((q / "answers" / "r1a-ann.json").read_text())
    B["ann-one-right-arm"][-1] = "A"
    (q / "answers" / "r1a-ann.json").write_text(json.dumps(B))
    ask("judge", q)
    check("another claim about the same arm is a new question", [x["said"] for k, x in json.loads((q / "court.json").read_text()).items() if k == "one ann right"] in ([""], ["A"]))

    # a hand on the wrong arm; a repair; two rounds
    new = picture(f / "pictures" / "two.png", ("ann", 230, red, dict(right=((-90, 90), (-60, 20), (-40, -20)))), ("ben", 640, blue, dict(right=((-80, 120), (-140, 190), (-170, 220)))))
    J["two"] = new
    (f / "joints.json").write_text(json.dumps(J))
    code, said = ask("make", f, "normal")
    book = json.loads((f / "asked.json").read_text())
    again = [b for b in book if b["round"] == 2]
    check("after a repair only what looks different is asked, in two rounds", {("ben-two-right", "arm"), ("ben-two-right", "hand")} <= {(b["key"], b["kind"]) for b in again} and len(again) <= 4 and all(b["pages"] == (["r2a-necks", "r2b-necks"] if b["kind"] == "neck" else ["r2a-ben", "r2b-ben"]) for b in again), (said, [(b["key"], b["kind"], b["pages"]) for b in again]))
    plant.write_text(json.dumps({"ben-two-right-hand": {"faces": "back", "points": "down", "thumb": "to the left edge"}, "r2b-ben ben-two-right-arm": {"cuff": "it lies beside that end"}}))
    ask("run", f)
    code, said = ask("judge", f)
    r = result(f)
    check("three plain answers show a left hand on the right arm", "looks like a left hand on the right arm" in r[("two", "ben", "right")]["signs"] and r[("two", "ben", "right")]["state"] == "FAULT", r)
    check("one of two rounds is enough to be named", r[("two", "ben", "right")]["checkers"] == "2" and "it lies beside that end" in r[("two", "ben", "right")]["signs"], r)

    # necks alone: people share a page. A neck that is known is measured
    q = d / "necks"
    ask("new", q, d / "own" / "one.png", d / "own" / "two.png")
    swarm.write_rows(q, R)
    N = json.loads(json.dumps(J))
    N["one"]["ann"].update(neck_l=[222, 160], neck_r=[238, 160], right=None, left=None)                            # thinner than a third of the head, and nobody knows the shoulders
    N["two"]["ben"].update(chin=[640, 690])                                                                        # the neck lies below the picture
    (q / "joints.json").write_text(json.dumps(N))
    code, said = ask("make", q, "only=neck")
    book = json.loads((q / "asked.json").read_text())
    page = (q / "tasks" / "r1a-necks.md").read_text()
    check("only=neck: one page for all people, and nothing else is asked", code == 0 and {b["kind"] for b in book} == {"neck"} and len(book) == 3 and "1 pages for 1 checkers" in said and "of 2 people" in page and "(ben's neck; somebody in blue)" in page and "arms are not" not in said, (said, page[-500:]))
    plant.write_text("{}")
    ask("run", q)
    ask("judge", q)
    r = result(q)
    check("a neck as thin as a stick is measured without a reader", r[("one", "ann", "neck")]["state"] == "one weak sign" and "heads wide" in r[("one", "ann", "neck")]["signs"], r)
    size = lambda chin=(100, 100), cloth=(100, 128), kind="closed", l=(76, 110), r=(124, 110), top=(100, 0): swarm.neck_size(dict(hair_top=list(top), chin=list(chin), cloth=list(cloth), neckline=kind, neck_l=list(l), neck_r=list(r)))
    check("a neck that is too long above a closed collar is named, above a round neckline it is not", "too long: 0.28" in str(size()) and not size(kind="round") and not size(cloth=(100, 116)) and "too long" in str(size(cloth=(100, 152), kind="open")))
    check("a neck that is too thick is named; a head bent aside, a hidden neck and an unknown neckline pass", "too thick" in str(size(cloth=(100, 110), l=(60, 110), r=(135, 110))) and not size(top=(40, 0)) and not swarm.neck_size(dict(hair_top=[0, 0], chin=[0, 90])) and not size(kind=None))
    N["one"]["ann"].update(neck_l=[205, 160], neck_r=[255, 160], cloth=[N["one"]["ann"]["chin"][0], N["one"]["ann"]["chin"][1] + 60], neckline="closed")
    (q / "joints.json").write_text(json.dumps(N))
    code, said = ask("judge", q)
    check("judge prints the length of the neck as a finding of its own", code == 1 and "NECK of ann: too long" in said and "NECK of ben" not in said and result(q)[("one", "ann", "neck")]["state"] == "look", said)
    ten = [[50 + 10 * n, 60 + 10 * n] for n in range(10)]
    (q / "joints.json").unlink()
    (q / "answers").mkdir(exist_ok=True)
    (q / "answers" / "points-1.json").write_text(json.dumps({"ann-one": ten, "ben-one": [*ten, [9, 200], [9, 9], [90, 9], "A"]}))
    P = swarm.joints(q, swarm.rows(q))
    check("the neck is read from the page of the places, and older answers without it still count", P["one", "ann"]["cloth"] is None and P["one", "ann"]["left"]["tips"] and P["one", "ben"]["neckline"] == "closed" and P["one", "ben"]["cloth"][1] > P["one", "ben"]["chin"][1], P)
    (q / "answers" / "points-1.json").unlink()
    (q / "joints.json").write_text(json.dumps(J))
    code, said = ask("make", q, "only=neck")
    check("the same necks are not asked twice by themselves", "0 necks to look at" in said, said)
    code, said = ask("make", q, "only=neck", "again")
    check("again: the same necks once more, on a new page", "3 necks to look at" in said and (q / "tasks" / "r2a-necks.md").exists() and (q / "answers" / "r1a-necks.json").exists(), said)
    plant.write_text(json.dumps({"r2a-necks ann-two-neck": {"like": "like W1"}}))
    ask("run", q)
    ask("make", q, "only=neck", "again")
    check("and a third time", (q / "tasks" / "r3a-necks.md").exists() and len(json.loads((q / "asked.json").read_text())) == 3)
    plant.write_text("{}")
    ask("run", q)
    ask("judge", q)
    r = result(q)
    check("what one of the rounds has named stays named", r[("two", "ann", "neck")]["state"] == "look" and r[("two", "ann", "neck")]["checkers"] == "1", r)
    check("a kind that does not exist is refused", ask("make", q, "only=foot")[0] == 2)
    (q / "fingers.json").write_text(json.dumps({"ann": 3}))
    ask("make", q, "only=hand")
    pages = {f.stem.split("-", 1)[1]: f.read_text() for f in (q / "tasks").glob("r4a-*.md")}
    check("only=hand: who has as many fingers shares a page, and the page says how many", set(pages) == {"hands-3", "hands"} and "with 3 fingers and a thumb" in pages["hands-3"] and "cartoon" not in pages["hands"], {k: v[:300] for k, v in pages.items()})

    # a limit, missing answers, levels, wrong words
    g = d / "limit"
    shutil.copytree(f, g)
    for x in ("asked.json", "tasks", "answers", "cuts"):
        shutil.rmtree(g / x) if (g / x).is_dir() else (g / x).unlink()
    code, said = ask("make", g, "tokens=1")
    book = json.loads((g / "asked.json").read_text())
    check("the limit: the most doubtful arm goes first, the rest waits and is named", {b["key"] for b in book} == {"ben-one-right"} and "more wait" in said, (said, [b["key"] for b in book]))
    code, said = ask("make", g, "tokens=1000000", "normal")
    check("the next call brings the rest", len(json.loads((g / "asked.json").read_text())) >= 17 and "more wait" not in said, said)
    a, b = ((g / "tasks" / f"r2{x}-ann.md").read_text() for x in "ab")
    order = lambda t: re.findall(r"^- (\S+-arm): ", t, re.M)
    check("the second round sees the pictures in another order and does not know of the first", len(order(a)) == 4 and order(b) == order(a)[::-1] and "r2a" not in b, (order(a), order(b)))
    plant.write_text(json.dumps({"silent": ["r2a-ann"]}))
    code, said = ask("run", g)
    check("a checker who stops is named with the reason", code == 1 and "NO ANSWER" in said and "limit of the subscription" in said, said)
    code, said = ask("judge", g)
    check("missing answers are no silence: nobody has looked there", code == 1 and "answers are missing" in said, said)
    check("a wrong word is refused", ask("make", g, "tokn=5")[0] == 2 and ask("make", g, "heavy")[0] == 2)
    (g / "about.json").write_text(json.dumps({"checkers": {"level": "off", "effort": "high"}}))
    code, said = ask("make", g)
    check("the settings of the film count: off", code == 0 and "off for this film" in said, said)
    check("a word of the command counts more", swarm.settings(g, ["normal"])[0] == {**swarm.USUAL, "level": "normal", "effort": "high"}, swarm.settings(g, ["normal"]))
    (g / "about.json").write_text(json.dumps({"checkers": {"level": "much"}}))
    check("a level that does not exist is refused", ask("make", g)[0] == 2)
    check("every new film has the usual settings in its about.json", start.CHECKERS == swarm.USUAL, start.CHECKERS)
    small = HERE.parent.parent.parent / "agents" / "drawing-checker.md"
    if small.exists():
        t = small.read_text(encoding="utf-8").split("---", 2)[2]
        check("the checker of the plugin has the same words as the one that run starts", re.sub(r"\s+", " ", t).strip() == re.sub(r"\s+", " ", swarm.AGENT["drawing-checker"]["prompt"]).strip(), t)

    # joints that somebody reads from a ruler
    p = d / "points"
    ask("new", p, d / "own" / "one.png")
    swarm.write_rows(p, R[:2])
    code, said = ask("points", p)
    x0, y0, k = R[0]["x0"], R[0]["y0"], swarm.SIZE["points"] / 540
    rule = lambda a: [[round((q[0] - x0) * k) + swarm.EDGE, round((q[1] - y0) * k) + swarm.EDGE] if q else None for q in (a["hair_top"], a["chin"], *a["right"].values(), *a["left"].values())]
    P = rule(J["one"]["ann"])
    x0 = R[1]["x0"]
    Q = rule(J["one"]["ben"])
    Q[4] = [400, None]                                         # one number is missing: this point counts as not seen
    plant.write_text(json.dumps({"points": {"ann-one": P, "ben-one": Q}}))
    ask("run", p)
    got = swarm.joints(p, swarm.rows(p))
    check("points from the ruler lie where they were drawn", code == 0 and max(swarm.far(got["one", "ann"][s][j], J["one"]["ann"][s][j]) for s in swarm.SIDES for j in swarm.JOINTS) < 1.5 and got["one", "ben"]["right"]["wrist"] is None, got)
    code, said = ask("make", p)
    check("and the arms are cut out by them", code == 0 and len(json.loads((p / "asked.json").read_text())) == 10, said)

    # between two poses: where does the arm go?
    b = d / "between"
    ask("new", b, d / "own" / "one.png", d / "own" / "two.png")
    M = json.loads(json.dumps(J))
    M["one"]["ann"]["left"].update(elbow=None, wrist=None)                                                         # a hand is seen, its shoulder too, and nobody knows where the arm is
    (b / "joints.json").write_text(json.dumps(M))
    swarm.write_rows(b, [{**r, "why": "comes in" if r["picture"] == "two" else "", "follow": "right" if r["picture"] == "two" else ""} for r in R])
    code, said = ask("make", b)
    book = json.loads((b / "asked.json").read_text())
    page = (b / "tasks" / "r1a-follow.md").read_text() if (b / "tasks" / "r1a-follow.md").exists() else ""
    keys = {(x["key"], x["kind"]) for x in book}
    check("at a picture between two poses only one thing is asked: where does the arm go", {k for k in keys if "-two" in k[0]} == {("ann-two-right", "follow"), ("ben-two-right", "follow")} and "where the arms go" in page and page.count("\n1. ") == 2, (keys, page[-700:]))
    check("a hand whose arm nobody could place is asked too, also in a drawing that stands", ("ann-one-left", "follow") in keys and ("ann-one-right", "follow") not in keys, keys)
    i = cv2.imread(str(b / "cuts" / next(x["file"] for x in book if x["key"] == "ben-two-right" and x["kind"] == "follow")))
    check("hand, elbow and shoulder are in its picture", seen(i, SHOULDER) and i.shape[0] > 300)
    plant.write_text(json.dumps({"ann-two-right-follow": {"goes": "it ends, nothing is there"}, "ben-two-right-follow": {"goes": "out of the picture"}, "ann-one-left-follow": {"goes": "behind the body"}}))
    ask("run", b)
    code, said = ask("judge", b)
    r = result(b)
    check("an arm that ends in nothing is a fault by itself", r[("two", "ann", "right")]["state"] == "FAULT" and "it ends, nothing is there" in r[("two", "ann", "right")]["signs"], r)
    check("an arm that is said to be outside, although its shoulder is in the picture: a fault", r[("two", "ben", "right")]["state"] == "FAULT" and "its shoulder is in it" in r[("two", "ben", "right")]["signs"], r)
    check("an arm behind the body is none", ("one", "ann", "left") not in r, r)
    M["two"]["ben"]["right"].update(elbow=[620, H + 40])
    (b / "joints.json").write_text(json.dumps(M))
    ask("judge", b)
    check("nor is one whose elbow lies below the picture", ("two", "ben", "right") not in result(b), result(b))
    M["two"]["ben"]["right"].update(elbow=J["two"]["ben"]["right"]["elbow"], wrist=[620, H + 20], tips=[620, H + 70])
    (b / "joints.json").write_text(json.dumps(M))
    ask("judge", b)
    check("nor one whose hand lies below it: that arm does run up to the edge", ("two", "ben", "right") not in result(b), result(b))
    shutil.rmtree(b / "tasks"), (b / "asked.json").unlink()
    code, said = ask("make", b, "tokens=1")
    check("what does not fit into the limit is named by its kind", "Left out for now" in said and "that come in" in said and "drawings that stand" in said, said)
    v = cv2.VideoWriter(str(d / "arm.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 180))
    for f_ in range(60):                                                                                           # an arm comes in from the left at 20, goes on to 30, rests, and is gone from 50 on
        i = np.full((180, 320, 3), 200, "u1")
        if f_ >= 20:
            cv2.line(i, (-20, 90), ((min(f_, 30) - 20) * 14 - max(0, f_ - 44) * 24, 90), (40, 60, 160), 26)
        v.write(i)
    v.release()
    code, said = ask("new", d / "arm", d / "arm.mp4", "between")
    L = [(int(x["picture"]), x["why"]) for x in csv.DictReader(open(d / "arm" / "moments.csv"))]
    first, last = [n for n, w in L if w == "comes in"], [n for n, w in L if w == "goes out"]
    check("in any film: the first and the last picture of an arm at the edge, and the middle of its ways", code == 0 and len(first) == len(last) == 1 and 19 <= first[0] <= 22 and 46 <= last[0] <= 51 and any(23 <= n <= 28 for n, w in L if w == "moves") and all((d / "arm" / "pictures" / f"{n}.png").exists() for n, _ in L), (L, said))
    swarm.write_rows(d / "arm", [dict(zip(swarm.COLUMNS, [first[0], "arm", "a sleeve", 0, 0, 320, 180, "front"]))])
    check("and every hand on them is asked where its arm goes", swarm.rows(d / "arm")[0]["follow"] == ["right", "left"] and swarm.rows(d / "arm")[0]["why"] == "comes in")

    # a film made with this skill: pictures and joints by themselves
    home = d / "example"
    shutil.copytree(HERE.parent / "assets" / "example-film", home, ignore=shutil.ignore_patterns("*.mp4", "kept", "out"))
    done = subprocess.run([sys.executable, str(HERE / "board.py"), "film", str(home)], capture_output=True, text=True)
    code, said = ask("film", home)
    check("board.py film writes down from which storyboards the table is made", set(json.loads((home / "film.json").read_text(encoding="utf-8")).get("made_of", ())) == {"1-stop", "about.json"}, done.stdout[-300:])
    w = home / "out" / "swarm"
    J, R = swarm.read(w / "joints.json", {}), swarm.rows(w) if (w / "people.csv").exists() else []
    check("a film of this skill needs no form: pictures, people and joints", code == 0 and len(R) >= 8 and len(J) >= 5 and {r["person"] for r in R} == {"ann", "ben"}, (done.stdout[-300:], said))
    skin, all_ = 0, 0
    for n, q in J.items():
        i = cv2.imread(str(w / "pictures" / f"{n}.png"))
        for a in q.values():
            for s in swarm.SIDES:
                if a[s] and a[s]["wrist"]:
                    x, y = (int(.55 * u + .45 * v) for u, v in zip(a[s]["wrist"], a[s]["tips"]))
                    if 4 < x < i.shape[1] - 4 and 4 < y < i.shape[0] - 4:
                        b, g_, r_ = i[y - 4:y + 5, x - 4:x + 5].reshape(-1, 3).mean(0)
                        all_ += 1
                        skin += r_ > g_ > b and r_ - b > 25
    check("its joints lie on the drawing: where the hand should be there is skin", all_ >= 8 and skin >= .8 * all_, (skin, all_))
    # planted: a hand comes before the body without its sleeve, on two drawings that nobody holds. The sleeve is there in every pose that stands
    comes = lambda: [r for r in swarm.rows(w) if r["picture"].startswith("102_") and r["why"] == "comes in" and "left" in r["follow"]]
    at = int(comes()[0]["picture"][4:]) - 8                    # where it does so in the sound film: his take begins on picture 8 of the shot
    asked = lambda: {(b["picture"], b["side"]) for b in swarm.read(w / "asked.json", []) if b["kind"] == "follow"}
    check("an arm that comes in is asked about on a picture that shows its hand", (comes()[0]["picture"], "left") in asked(), (comes(), asked()))
    take = home / "takes" / "ben-reads-watch.json.gz"
    whole = take.read_bytes()
    q = json.loads(gzip.decompress(whole))
    hole = [n for n in q["people"]["ben"]["rows"] if n + 1 >= at][:2]
    for n, x in zip(q["people"]["ben"]["rows"], q["people"]["ben"]["drawings"]):
        if n in hole:
            x["ops"] = [o for o in x["ops"] if o[0] != "armL" or o[4] not in ("4f6d68", "3d4d4d", "1c1715")]
    take.write_bytes(gzip.compress(json.dumps(q).encode()))
    ask("film", home, "102")
    come = [r for r in comes() if hole[0] <= int(r["picture"][4:]) - 8 < hole[1] + 2]
    check("a hand that comes in without an arm, between two good poses, is among the pictures that are asked", len(come) == 1 and any(b["kind"] == "follow" and b["picture"] == come[0]["picture"] and b["side"] == "left" for b in swarm.read(w / "asked.json", [])), swarm.rows(w))
    take.write_bytes(whole)
    ask("film", home, "102")
    J, R = swarm.read(w / "joints.json", {}), swarm.rows(w)
    from night import film as machine
    stay = {}                                                  # so many pictures somebody is there at a stretch
    for s in machine.Film(home).shots:
        s.arrange(1.)
        for q in s.persons:
            stay[s.name, q.who] = max(stay.get((s.name, q.who), 0), sum(q.there(k) for k in range(s.n)))
        s.forget()
    check("nobody is looked at before they enter or after they have left", all(float(r["stands"]) <= stay[r["picture"].rpartition("_")[0], r["person"]] for r in R), [(r["picture"], r["person"], r["stands"]) for r in R])
    shots = {n.rpartition("_")[0] for n in J}
    first = sorted(shots)[0]
    (w / "joints.json").write_text(json.dumps({k: v for k, v in J.items() if k.rpartition("_")[0] != first}))
    ask("film", home, first)
    check("one shot again: the others stay as they are", swarm.read(w / "joints.json", {}).keys() == J.keys() and len(swarm.rows(w)) == len(R))
    check("a shot that does not exist is refused", ask("film", home, "99x")[0] == 2)
    more_necks(d / "more-necks", plant, w)
    os.environ["PATH"] = before
    print("ALL GOOD" if not bad else f"{len(bad)} FAULTS: {'; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main(Path(sys.argv[1]).resolve()))
    with tempfile.TemporaryDirectory() as tmp:
        raise SystemExit(main(Path(tmp).resolve()))
