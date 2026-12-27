#!/usr/bin/env python3
"""Tests the list of what can be in a picture (assets/elements.json), the register and the attempts (evals.py). No checker is asked. About a minute.

  selftest_evals.py          a few attempts, among them such that have to get through because their gate was taken away
  selftest_evals.py all      every attempt, and the result has to be the one that was kept: another minute"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import attempts
import evals
import line
import register
from material import Material, read

bad = []


def ok(what, good, got=""):
    print(f"  {'good' if good else 'BAD '}  {what}" + ("" if good else f"   {str(got)[:600]}"))
    if not good:
        bad.append(what)


def quiet(f, *a):
    h = io.StringIO()
    with contextlib.redirect_stdout(h):
        code = f(*a)
    return code, h.getvalue()


print("The list")
E, G = read(evals.ELEMENTS), line.table()[1]
named = {g for c in E["cells"].values() for g in c["measured by"] + c["asked in"]} | {g for v in E["other checks"].values() for g in v}
ok("every gate that the list names is there", not named - set(G), named - set(G))
ok("every gate has a place in the list: what it looks at, and what can be wrong with that", not set(G) - named, set(G) - named)
cell = lambda c: c.partition(" ")[0] in E["what"] and c.partition(" ")[2] in E["wrong"]
ok("every cell is made of a thing and of something that can be wrong with it", all(map(cell, E["cells"])), [c for c in E["cells"] if not cell(c)])
ok("every attempt belongs to a cell, and somebody is there for it", all(a["cell"] in E["cells"] and (a["good"] or a["by"]) for a in attempts.ALL.values()), [n for n, a in attempts.ALL.items() if a["cell"] not in E["cells"]])
ok("and the gates that shall stop it are there", all(set(a["by"]) - {"refused"} <= set(G) for a in attempts.ALL.values()))
K = read(evals.KEPT)["attempts"]
ok("the kept result knows every attempt", set(K) == set(attempts.ALL), set(K) ^ set(attempts.ALL))
ok("nothing gets through in it, and no idea is forbidden", all(q["how"] in (("through", "hint") if q.get("allowed") else ("stopped", "refused", "hint")) for q in K.values()), [n for n, q in K.items() if q["how"] == "through" and not q.get("allowed")])

print("The register")
d = Path(tempfile.mkdtemp(prefix="register-"))
try:
    attempts.film(d / "film", HERE.parent / "assets" / "example-film")
    b = attempts.read(d / "film")
    attempts.ALL["own-drawing"]["do"](b, d / "film")
    attempts.write(d / "film", b)
    r = subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "film", str(d / "film")], capture_output=True, text=True)
    M = Material(d / "film")
    R = {n: {r["id"]: r for r in register.rows(M, n)} for n in ("101", "102")}
    a, z = (R[n]["ben"]["where"]["at"] for n in ("101", "102"))
    ok("he stands in one spot of the floor plan, seen from two sides", a and z and abs(a[0] - z[0]) < .05 and abs(a[1] - z[1]) < .05, (a, z))
    q = register.seen_at(M.machine.place("stop_ben").told, register.metres(M.machine.place("stop_ben").told, 2425, 3802))
    ok("from the painting to metres and back again", abs(q[0] - 2425) < 12 and abs(q[1] - 3802) < 12, q)
    ok("the arms of the stage are known, and those that an own drawing has named", all(R["101"][w]["parts"] is not None for w in ("ann", "ben", "guest")) and R["101"]["guest"]["parts"]["left arm"], {w: R["101"][w]["parts"] for w in ("ann", "ben", "guest")})
    ok("and so the questions about arms get to see that drawing", "guest" in M.people("101", 5) and M.people("101", 5)["guest"]["joints"]["left"]["elbow"], M.people("101", 5).get("guest"))
    ok("the cup is there, and how large one sees it", R["101"]["cup"]["seen"]["share"] == 1 and .02 < R["101"]["cup"]["seen"]["large"] < .08, R["101"]["cup"]["seen"])
finally:
    shutil.rmtree(d, ignore_errors=True)

print("A film with a machine of its own")
d = Path(tempfile.mkdtemp(prefix="own-machine-"))
try:
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=4", "-pix_fmt", "yuv420p", str(d / "film.mp4")], check=True)
    (d / "about.json").write_text(json.dumps({"title": "own", "movie": "film.mp4"}), encoding="utf-8")
    (d / "shots.csv").write_text("shot,first,stop,scene,who,says,what,place\n001,0,48,one,tom,,,bar\n002,48,96,one,tom,,,bar\n", encoding="utf-8")
    code, said = quiet(line.main, ["gate", str(d)])
    ok("without a register these gates do not look at it", not (d / "out/line/gates/world.json").exists(), said)
    (d / "register").mkdir()
    glass = lambda x: {"id": "glass", "kind": "thing", "by": "glass.py", "where": {"place": "bar", "at": [x, 2.]}}
    tom = {"id": "tom", "kind": "person", "where": {"place": "bar", "at": [1., 3.]}, "parts": {"left arm": {"begins": [600, 400], "bends": [640, 520], "ends": [660, 640]}, "right arm": None}}
    for n, x in ("001", .5), ("002", 1.4):
        (d / "register" / f"{n}.json").write_text(json.dumps([tom, glass(x)]), encoding="utf-8")
    quiet(line.main, ["gate", str(d)])
    q = read(d / "out/line/gates/world.json") or {}
    ok("with one, the glass that stands elsewhere after the cut is named", q.get("one", {}).get("weight") == 2 and "glass stands 0.9 m away" in q["one"]["say"].replace("The glass", "glass"), q)
    ok("and whoever says where the arms are is left alone", not (read(d / "out/line/gates/limbs.json") or {}).get("tom", {}).get("weight"), read(d / "out/line/gates/limbs.json"))
    (d / "register" / "002.json").write_text(json.dumps([{**tom, "parts": None}, glass(.5)]), encoding="utf-8")
    quiet(line.main, ["gate", str(d)])
    ok("a changed register opens the gates again: the glass is back, and now nobody knows an arm", not read(d / "out/line/gates/world.json")["one"]["weight"] and read(d / "out/line/gates/limbs.json")["tom"]["weight"] == 2, (read(d / "out/line/gates/world.json"), read(d / "out/line/gates/limbs.json")))
finally:
    shutil.rmtree(d, ignore_errors=True)

print("The attempts")
if "all" in sys.argv[1:]:
    code, said = quiet(evals.attempt, [])
    ok("every fault is stopped, every idea passes", code == 0, said)
else:
    code, said = quiet(evals.attempt, ["person-elsewhere", "thing-moves-itself", "own-arm-from-chest", "wind-takes-cup", "own-creature", "person-pushed"])
    ok("four faults are stopped, two ideas pass", code == 0 and "4 faults tried: 1 the form refuses, 3 are stopped" in said and "2 ideas tried: 2 pass" in said, said)
code, said = quiet(evals.attempt, ["person-elsewhere", "own-arm-from-chest", "without=world,limbs"])
ok("without their gates the same faults get through, and that is said", code == 1 and said.count("! GETS THROUGH") == 2, said)
code, said = quiet(evals.table)
ok("the table adds up to all faults that were counted", code == 0 and f"{sum(c['real'] for c in E['cells'].values())} faults of a real film" in said, said[-300:])

print(f"{len(bad)} BAD" if bad else "ALL GOOD")
sys.exit(bool(bad))
