"""People for the exams of the checkers: drawn anew by the stage of this skill, in poses that mean something and in poses that mean nothing. Used by planted() in the gates, never by a film."""
import contextlib
import gzip
import io
import json
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]
sys.path[:0] = [p for p in (str(SKILL / "scripts"), str(SKILL / "scripts" / "gates"), str(SKILL / "assets" / "natural")) if p not in sys.path]
HANGS = {"front": 3, "out": 9, "bend": 20}
WAITS = {"pose": "contrapposto", "side": "left", "spine": {"bend": 4}}
CAST = {
    "man": {"body": {"who": "man"}, "skin": "d9a47c", "eyes": "3b3430", "hair": {"style": "short", "colour": "3a2a22"}, "top": {"kind": "shirt", "colour": "8a5a44", "sleeve": "long"}, "bottom": {"kind": "trousers", "colour": "39424f"}, "shoes": {"colour": "2b2523"}},
    "woman": {"body": {"who": "woman"}, "skin": "e6b48f", "eyes": "3f5a4a", "hair": {"style": "bob", "colour": "5a3524"}, "top": {"kind": "pullover", "colour": "4f7a86", "sleeve": "long", "neck": "round"}, "bottom": {"kind": "trousers", "colour": "4a4038"}, "shoes": {"colour": "2f2a2c"}}}


def meaning():
    """{name: (what it shows, pose, how the camera sees it)}: a stranger can say what these people do."""
    import poses as N
    own = lambda p: {k: v for k, v in p.items() if k not in ("who", "at")}
    H = lambda to, **k: {"to": to, "shape": "relaxed", **k}
    return {
        "telephone": ("talks on a telephone, the receiver at the ear", own(N.telephone(side="right", face=0)), 20),
        "points": ("points at somebody", own(N.point_at((1.7, -.4, 1.5), side="left")), 10),
        "hip": ("stands and waits, one hand on the hip", {"pose": "stands, one hand on the hip"}, 15),
        "leans": ("leans on a table with both hands", own(N.lean_on(top=.75)), 40),
        "head low": ("sits bent forward, elbows on the knees", {"pose": "sits, hands between the knees"}, 40),
        "cheers": ("throws both arms up and cheers", {"pose": "stand", "right arm": {"front": 20, "out": 150, "bend": 20}, "left arm": {"front": 20, "out": 146, "bend": 26}, "head": {"nod": -10}}, 10),
        "belly": ("holds the belly in pain", {"pose": "stand", "spine": {"bend": 34}, "head": {"nod": 12}, "right hand": H("belly"), "left hand": H("left waist")}, 35),
        "lies": ("lies on the back", {"pose": "lie on the back"}, 70),
        "crouches": ("crouches, both knees bent deeply", {"pose": "crouch"}, 40),
        "walks": ("walks", {"pose": "walk", "phase": .05}, 75),
        "sits": ("sits, the hands on the thighs", {"pose": "sits, hands on the thighs"}, 35),
        "waits": ("stands and waits, both arms hanging", {**WAITS, "right arm": HANGS, "left arm": HANGS}, 20),
        "scratches": ("scratches the head", {"pose": "contrapposto", "side": "left", "head": {"nod": 6}, "right hand": H("crown", elbow="out"), "left arm": HANGS}, 5),
    }


def nothing():
    """{name: (pose, camera)}: an arm goes somewhere and nobody can say why."""
    H = lambda x, y, z, **k: {"to": ["own", x, y, z], "shape": "relaxed", **k}
    return {
        "scoop": ({**WAITS, "right hand": H(-.10, .34, 1.08, palm="up", elbow="down back"), "left arm": HANGS}, 25),
        "limp hand": ({**WAITS, "right hand": H(-.24, .36, 1.32, palm="down", elbow="out down"), "left arm": HANGS}, 30),
        "side arm": ({**WAITS, "right arm": {"front": 4, "out": 78, "bend": 30}, "left arm": HANGS}, 10),
        "two paws": ({"pose": "stand", "right hand": H(-.17, .33, 1.22, palm="down", elbow="out down"), "left hand": H(.17, .33, 1.18, palm="down", elbow="out down")}, 25),
        "across": ({**WAITS, "right hand": H(.16, .30, 1.30, palm="down", elbow="out"), "left arm": HANGS}, 15),
        "wing": ({**WAITS, "left hand": H(.46, .20, 1.36, elbow="out"), "right arm": HANGS}, 10),
        "sits and scoops": ({"pose": "sits, hands on the thighs", "right hand": H(-.16, .40, .98, palm="up", elbow="down back")}, 35),
        "small lift": ({**WAITS, "right hand": H(-.30, .26, 1.02, palm="in", elbow="down back"), "left arm": HANGS}, 25)}


def draw(jobs, grey=False):
    """jobs: {name: (pose, camera angle, who)} -> {name: take}. A pose that the stage refuses is left out and named. What was drawn once is kept in the folder for temporary files: several exams use the same people."""
    import chart
    from material import sha
    home, out = Path(tempfile.gettempdir()) / f"cel-exam-people-{'grey' if grey else 'ink'}", {}
    for n, (pose, looks, who) in jobs.items():
        k = f"{n.replace(' ', '-')}-{who}-{sha(pose, looks, CAST[who])[:6]}"
        t, said = home / "takes" / f"{k}.json.gz", io.StringIO()
        if t.exists():
            out[n] = json.loads(gzip.open(t).read())
            continue
        for d, what in (("cast", CAST[who]), ("charts", {"who": who, "kind": "pose", "seen": {"looks": looks, "high": 1.35}, "drawings": [{"at": 0, "is": "rest", "name": n, "pose": pose}]})):
            f = home / d / f"{who if d == 'cast' else k}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(what))
        try:
            with contextlib.redirect_stdout(said):
                chart.make(home / "charts" / f"{k}.json", quick=grey)
        except (chart.Wrong, SystemExit) as e:
            said.write(str(e))
        if t.exists():
            out[n] = json.loads(gzip.open(t).read())
        else:
            print(f"  left out, the stage refuses it: {k}: {said.getvalue().strip()[:300]}")
    return out
