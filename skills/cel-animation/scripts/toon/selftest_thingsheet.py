"""Does thingsheet.py show every thing of a film, and does it name what a picture does not show? A small film with planted faults is written on the spot. Half a minute.

    python3 scripts/toon/selftest_thingsheet.py                  everything
    python3 scripts/toon/selftest_thingsheet.py boards words     only these. The names are the functions below"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path[0] = str(HERE.parent)
    import right_python
    right_python.go()
sys.dont_write_bytecode = True
import contextlib
import io
import json
import subprocess
import tempfile
import time

import cv2
import numpy as np

from toon import thingsheet as T
from toon.selftest_toon import BAD, check

CRATE = """from toon.brush import *
HEADS = 1.
def draw(c, state):
    q = box(-60, -110, 120, 110)
    p = coat(c, q, "clay", 1)
    edge(c, q, 5, 2)
    if state.get("back"):                       # nobody sees what is written on its front
        return
    if state.get("open"):
        coat(c, box(-60, -110 - 80 * float(state["open"]), 120, 20), "clay", 3)
    if state.get("wide"):
        coat(c, box(-90, -110, 180 / state["wide"], 20), "clay", 4)
    for k in state.get("dots", ()):
        coat(c, ell(k, -50, 9, 9), "ink", 5)
"""
TILE = """from toon.brush import *
from toon.gouache import painted
HEADS = 1.
@painted(size=(160, 160))
def tile(c, state):
    coat(c, box(20, 20, 110, 110), "clay", 1)
def draw(c, state):
    tile(c)
"""


def film(d, **boards):
    """A film folder with two things and these storyboards: a list of shots, or {"setups": ..., "shots": [...]}."""
    (d / "things").mkdir(parents=True)
    (d / "things" / "crate.py").write_text(CRATE)
    (d / "things" / "tile.py").write_text(TILE)
    for name, shots in boards.items():
        (d / "boards").mkdir(exist_ok=True)
        (d / "boards" / f"{name}.json").write_text(json.dumps({"scene": name, **(shots if isinstance(shots, dict) else {"shots": shots})}))
    return d


def run(*a):
    """What the program says and how it ends."""
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = T.main([str(q) for q in a])
    return code, said.getvalue()


def crate(**state):
    return "crate:" + json.dumps(state)


# -------------------------------------------------------------------- the parts
def words(d):
    """Which words of a state has a drawing asked for, in whatever way it asks?"""
    ways = {"get": lambda s: s.get("a"), "[]": lambda s: s["a"], "in": lambda s: "a" in s, "pop": lambda s: s.pop("a"), "get what is not there": lambda s: s.get("b")}
    got = {}
    for name, way in ways.items():
        s = T.Asked(a=1, c=2)
        way(s)
        got[name] = "a" in s.read, "c" in s.read
    check("one word asked for is one word read", all(v == (name != "get what is not there", False) for name, v in got.items()), str(got))
    whole = [T.Asked(a=1, c=2) for _ in range(4)]
    for s, way in zip(whole, (lambda s: {**s}, lambda s: list(s.items()), lambda s: [k for k in s], lambda s: dict(s))):
        way(s)
    check("who takes the whole state has read all of it", all({"a", "c"} <= s.read for s in whole), str([sorted(s.read) for s in whole]))
    f = film(d / "film")
    code, said = run(f, "--out", d / "a.png", crate(open=.5), crate(open=1, colour="red"), crate(back=1, dots=[0]))
    check("a word that nobody asks for is named, once, and the program ends with 1", code == 1 and said.count("never read") == 1 and "open 1, colour red: never read colour" in said, said.strip())
    code, said = run(f, "--out", d / "a.png", crate(dots=[-20, 20]), crate(back=1, dots=[0]))
    check("a word that another word silences is no fault, if a second picture reads it", code == 0 and "never read" not in said, said.strip())


def sheet(d):
    """The picture: as large as asked for, every state in its own cell, and the part that was asked for."""
    f = film(d / "film")
    r = subprocess.run([sys.executable, str(HERE / "thingsheet.py"), str(f), "--cell", "300x260", "--cols", "2", "crate", crate(back=1), crate(dots=[-20, 0, 20])], capture_output=True, text=True)
    im = cv2.imread(str(f / "out" / "things.png"))
    ok = r.returncode == 0 and im is not None and im.shape[:2] == (520, 600)
    check("started as a program: three cells of 300 x 260 in rows of two, FILM/out/things.png, ends with 0", ok, (r.stdout + r.stderr[-300:]).strip())
    if ok:
        dark = (im.astype(int).sum(-1) < 190)[60:250]
        third = (im.astype(int).sum(-1) < 190)[320:510, :300]
        check("each state is drawn in its own cell", third[60:140, 110:190].sum() > dark[60:140, 110:190].sum() + 60, f"dark points in the middle: {dark[60:140, 110:190].sum()}, with dots {third[60:140, 110:190].sum()}")
    code, _ = run(f, "--out", d / "part.png", "--box=-15,-65,15,-35", crate(dots=[0]))
    im = cv2.imread(str(d / "part.png"))
    check("--box shows that part of it large", code == 0 and (im.astype(int).sum(-1) < 190)[60:, :].mean() > .1, f"{(im.astype(int).sum(-1) < 190).mean():.0%} dark")


def remarks(d):
    """What the print would stumble over."""
    f = film(d / "film")
    code, said = run(f, "--out", d / "a.png", "crate", crate(wide=0, open=0), crate(dots=5), crate(open="a bit"))
    check("a state that cannot be drawn is named with its error, and the others are drawn all the same", code == 1 and said.count("stops") == 2 and "TypeError" in said and "ValueError" in said and (d / "a.png").exists(), said.strip())
    code, said = run(f, "--out", d / "a.png", "crate", crate(open=1))
    check("a thing that is higher in the state a row begins with is named", code == 1 and "other size" in said and "with open 1" in said, said.strip())
    code, said = run(f, "--out", d / "a.png", "crate", crate(back=1))
    check("nothing is said about a good one", code == 0 and said.strip().endswith("OK 2 pictures of 1 thing"), said.strip())


def boards(d):
    """--used: every state once, whether a row begins with it, and which shot asks."""
    row = lambda state, *changes: {"thing": "crate", "state": state, "changes": [list(c) for c in changes]}
    a = [{"things": [row({"back": 1}, [4, {"open": 1}], [8, {"open": 0}], [12, {"open": 1}])]}, {"things": [row({"back": 1})], "people": [{"held": row({"dots": [0]})}]}]
    f = film(d / "film", **{"1-a": a, "2-b": [{"things": [row({"dots": [9]}), {"thing": "tile"}, {"thing": "ghost"}]}, {"things": [row({"colour": "red"})]}]})
    u = T.used(f)
    q = {k: v for k, v in u["crate"].items()}
    check("each state once, with all changes before it, wherever a thing stands in the storyboard", len(q) == 6 and json.dumps({"back": 1, "open": 1}) in q and json.dumps({"dots": [0]}) in q, str(list(q)))
    check("the state a row begins with is known, and the first shot that asks", q[json.dumps({"back": 1})] == [True, "1-a shot 1"] and q[json.dumps({"back": 1, "open": 1})] == [False, "1-a shot 1"] and q[json.dumps({"dots": [9]})][1] == "2-b shot 1", str(q))
    s = T.used(film(d / "cameras", **{"3-c": {"setups": {"A": {"things": [row({"open": 1})]}, "B": {"things": [row({"back": 1})]}}, "shots": [{"setup": "A", "things": [row({"back": 0})]}, {"setup": "A"}]}}))
    check("what stands in every shot of a camera is seen too, if a shot has this camera", s == {"crate": {'{"open": 1}': [True, "3-c shot 1"], '{"back": 0}': [True, "3-c shot 1"]}}, str(s))
    code, said = run(f, "--used", "--out", d / "a.png")
    check("--used draws them, says which shot has the wrong word, and which thing has no drawing", code == 1 and "never read colour   (2-b shot 2)" in said and "ghost            has no drawing yet" in said and "7 pictures of 2 things" in said, said.strip())
    code, said = run(f, "--used", "crate", "hat", "--out", d / "a.png")
    check("--used with names takes only these", "6 pictures of 1 thing" in said and "hat              is not used" in said, said.strip())
    (f / "boards" / "1-a.json").unlink()
    (f / "boards" / "2-b.json").unlink()
    (f / "film.json").write_text(json.dumps({"shots": [{"shot": "07", "things": [{"thing": "crate", "state": {"back": 1}}]}]}))
    check("without storyboards it reads the print", T.used(f) == {"crate": {json.dumps({"back": 1}): [True, "film shot 07"]}}, str(T.used(f)))


def refuses(d):
    """One sentence and 2, never a heap of error text."""
    f = film(d / "film")
    asked = {"no film": (d / "nothing", "crate"), "no such thing": (f, "hat"), "a state that is no JSON": (f, "crate:{open: 1}"), "no thing at all": (f,), "a word it does not know": (f, "--large", "crate"),
             "a cell that is no size": (f, "--cell", "big", "crate"), "neither storyboards nor a print": (f, "--used")}
    got = {k: run(*a) for k, a in asked.items()}
    check("what cannot run ends with 2 and says why", all(code == 2 and said.startswith("CANNOT RUN: ") and said.count("\n") == 1 for code, said in got.values()), "; ".join(f"{k}: {said.strip()}" for k, (_, said) in got.items()))


def paint(d):
    """Painted pieces take minutes in a real film. A quick look must not throw the good ones away."""
    f = film(d / "film")
    calm = {k: v for k, v in os.environ.items() if k != "DRAFT"}                  # main() above has asked for small ones, in this process
    r = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path[:0] = [sys.argv[1]]; from pathlib import Path; from night.drawing import Drawing; Drawing(Path(sys.argv[2]), 'things', 'tile', {})", str(HERE.parent), str(f)],
                       capture_output=True, text=True, env=calm, cwd=d)
    good = {p.name: p.stat().st_mtime_ns for p in (f / "out" / "paint").glob("*.png")}
    r = subprocess.run([sys.executable, str(HERE / "thingsheet.py"), str(f), "tile"], capture_output=True, text=True, env=calm, cwd=d)
    now = {p.name: p.stat().st_mtime_ns for p in (f / "out" / "paint").glob("*.png")}
    check("the pieces for the film stay as they are, the quick look has small ones of its own", len(good) == 1 and r.returncode == 0 and len(now) == 2 and all(now.get(k) == v for k, v in good.items()), f"{sorted(good)} -> {sorted(now)} {r.stderr[-200:]}")


PARTS = {q.__name__: q for q in (words, sheet, remarks, boards, refuses, paint)}


def main(names):
    odd = [n for n in names if n not in PARTS]
    if odd:
        print(f"there is no part {', '.join(odd)}. There are: {', '.join(PARTS)}")
        return 2
    t = time.time()
    for n in names or PARTS:
        with tempfile.TemporaryDirectory() as d:
            PARTS[n](Path(d))
    print(f"{'ALL GOOD' if not BAD else 'WRONG: ' + '; '.join(BAD)}   {time.time() - t:.0f} s")
    return bool(BAD)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
