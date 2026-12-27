#!/usr/bin/env python3
"""Tests the ruler for drawn hands (stylekit/handforms.py) and its gate (gates/handform.py). No checker is asked, no picture of anybody's film is needed. About twenty seconds."""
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

import cv2

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gates import handform
from material import Material
from stylekit import handforms as F
from stylekit import handproof as H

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


print("The ruler")
code, said = quiet(H.run, F)
ok("right hands pass, every spoilt one is refused for its own fault, also mirrored and turned", code == 0, "\n".join(q for q in said.splitlines() if q.startswith(("WRONG", "PROOF"))))

print("A kit of its own")
d = Path(tempfile.mkdtemp(prefix="hands-"))
try:
    B = d / "kit" / "bench"
    B.mkdir(parents=True)
    rows = {}

    def put(name, kind, real=True, **how):
        M, w, J = H.raster(*H.hand(**how))
        cv2.imwrite(str(B / f"{name}.png"), M)
        rows[name] = {"map": f"{name}.png", "kind": kind, "seen": "back", "wrist": w, "joints": J, "own": not real}
        return M, w, J

    for i in range(12):
        put(f"r{i}", "lies flat" if i % 2 else "open and relaxed", long=.95 + .035 * i, narrow=.45 + .02 * i, fan=14. + i)
    put("ours", "lies flat", False, long=1.95)
    (B / "hands.json").write_text(json.dumps(rows), encoding="utf-8")
    code, said = quiet(F.main, ["ranges", str(d / "kit")])
    R = json.loads((d / "kit" / "hands.json").read_text(encoding="utf-8")) if (d / "kit" / "hands.json").is_file() else {}
    ok("ranges come from the real hands of the kit alone", R.get("fingers", {}).get("all", {}).get("n") == 12 and R["fingers"]["all"]["high"] < 1.6, said)
    code, said = quiet(F.main, ["leave", str(d / "kit")])
    ok("each real hand against the others: at most one of twelve is refused", "0 would be refused" in said or "1 would be refused" in said, said)
    code, said = quiet(F.main, ["check", str(d / "kit")])
    ok("and the one that is not real is refused, with words and numbers", code == 1 and "REFUSED ours" in said and "of the back too long" in said, said)

    print("The gate, in a film with a machine of its own")
    f = d / "film"
    (f / "register").mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=8", "-pix_fmt", "yuv420p", str(f / "film.mp4")], check=True)
    N = {"001": ({"long": 1.1}, "lies flat", 400), "002": ({"long": 1.95}, "holds another hand", 400), "003": ({"long": 1.95}, "holds another hand", 40), "004": ({}, "lies flat", 400)}
    (f / "shots.csv").write_text("shot,first,stop,scene,who,says,what,place\n" + "".join(f"{n},{48 * i},{48 * i + 48},one,tom,,,bar\n" for i, n in enumerate(N)), encoding="utf-8")
    for n, (how, kind, large) in N.items():
        M, w, J = H.raster(*H.hand(**how))
        cv2.imwrite(str(f / "register" / f"{n}.png"), M)
        hand = {"box": [600, 300, 600 + large, 300 + large], "mask": f"{n}.png" if n != "004" else None, "kind": kind, "seen": "back", "wrist": w, "joints": J}
        (f / "register" / f"{n}.json").write_text(json.dumps([{"id": "tom", "kind": "person", "by": "tom.py", "where": {"place": "bar", "at": [1., 3.]}, "parts": {"left arm": {"begins": [600, 200], "bends": [640, 260], "ends": [660, 300]}, "left hand": hand, "right arm": None}}]), encoding="utf-8")

    def look(**about):
        (f / "about.json").write_text(json.dumps({"title": "own", "movie": "film.mp4", **about}), encoding="utf-8")
        M = Material(f)
        M.shot("001").setdefault("row", {})
        return handform.look(M, [type("P", (), {"key": n})() for n in N])

    q = look()
    ok("a style that says nothing about hands: open, not passed", all("open" in q.get(n, {}) and "Nothing to measure" in q[n]["open"] for n in N), q)
    q = look(style=str(d / "kit"))
    ok("a right hand passes, long fingers are refused in words for a draughtsman", "001" not in q and q.get("002", {}).get("weight") == 2 and "too long" in q["002"]["say"], q)
    ok("what is too small in the picture is not asked", "003" not in q, q)
    ok("a hand that is named, and nobody can see it, is refused", q.get("004", {}).get("weight") == 2 and "nobody can measure it" in q["004"]["say"], q)
    rows_2 = json.loads((f / "register" / "002.json").read_text(encoding="utf-8"))
    rows_2[0]["parts"]["left hand"]["posed"] = True
    (f / "register" / "002.json").write_text(json.dumps(rows_2), encoding="utf-8")
    ok("a hand that is inked over the bones of a posed body gets a remark and no order", look(style=str(d / "kit")).get("002", {}).get("weight") == 1)
    del rows_2[0]["parts"]["left hand"]["posed"]
    (f / "register" / "002.json").write_text(json.dumps(rows_2), encoding="utf-8")
    kit = HERE.parents[2] / "kits" / "anime-elegant" / "skills" / "anime-elegant" / "hands.json"
    if kit.is_file():
        q = look(style="anime-elegant")
        ok("the kit of the same repository is found by its name", q.get("002", {}).get("weight") == 2 and "001" not in q, q)
finally:
    shutil.rmtree(d, ignore_errors=True)

print(f"{len(bad)} BAD" if bad else "ALL GOOD")
sys.exit(bool(bad))
