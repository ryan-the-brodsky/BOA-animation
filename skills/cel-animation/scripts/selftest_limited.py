#!/usr/bin/env python3
"""Limited animation (limited.py, limited_plan.py, the hook, the joining): faults are planted in made-up movies, charts and storyboards, and each has to be refused by its name. What moves as real work does has to pass, and a film without a style that has measured its movement is never asked. Under a minute."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cv2
import numpy as np
import board
import chart
import heat
import limited
import limited_plan

work, bad = Path(tempfile.mkdtemp(prefix="limited-")).resolve(), 0
PLUGIN, EXAMPLE = HERE.parents[2], HERE.parent / "assets" / "example-film"


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:900]}" if not yes else ""), flush=True)


MOTION = {"about": "a made-up style", "heat": {"quiet": "quiet", "talk": "talk", "tense": "talk", "wild": "lively"},
          "kinds": {"quiet": {"body": [.2, .3], "nothing": [.5, .35], "basis": "test"}, "talk": {"body": [.3, .42], "nothing": [.35, .24], "basis": "test"}, "lively": {"body": [.42, .5], "nothing": [.24, .15], "basis": "test"}, "action": {"basis": "Not measured"}},
          "move": {"pictures": 18, "drawings": 10.5, "middle": [12, 4], "rare": [57, 18], "rest": 6, "longest": 75, "basis": "test"},
          "steps": {"longer": .2, "of": 8, "evenly": .95, "evenly of": 12, "asked": ["quiet", "talk"], "basis": "test"},
          "shot": {"still": .04, "body": .714, "basis": "test"}, "window": {"seconds": 30, "least": 15, "wider": 0, "lower": 0, "glides": .5, "row": 3, "basis": "test"}, "around": {"parts": 7, "largest": .65, "basis": "test"}, "snap": {"drawn": 1.5, "share": .22, "of": 4, "basis": "test"}, "plan": {"order": 3, "at once": 3, "basis": "test"}}
(work / "style").mkdir()
(work / "style/profile.json").write_text(json.dumps({"name": "still-style", "motion": MOTION, "measures": []}))
R = limited.style(work / "style")


# ---------------------------------------------------------------- movies: a figure that is drawn anew on the pictures we say
def movie(path, shots, mouth=()):
    """shots: [(pictures, [the pictures with a new body])]"""
    path.parent.mkdir(parents=True, exist_ok=True)
    v = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 24, (640, 360))
    for i, (n, at) in enumerate(shots):
        x, g = 200 + 60 * (i % 3), np.full((360, 640, 3), ((90, 120, 150), (150, 110, 80), (70, 140, 100))[i % 3], np.uint8)
        for k in range(12):
            cv2.circle(g, (int(53 * k + 20 * i) % 640, 40 + (k * 67) % 290), 14, (60 + 9 * k, 90, 130), -1)
        for p in range(n):
            d, im = abs((sum(1 for q in at if q <= p) * 9 + 50) % 100 - 50), g.copy()
            cv2.ellipse(im, (x + d, 260), (62, 118), 0, 0, 360, (40, 40, 170), -1, cv2.LINE_AA)
            cv2.circle(im, (x + d + d // 3, 105), 44, (170, 200, 235), -1, cv2.LINE_AA)
            cv2.line(im, (x + d, 200), (x + d + 95, 170 - d), (40, 40, 170), 22, cv2.LINE_AA)
            v.write(im)
    v.release()
    return path


GLIDES, CALM = list(range(20, 68, 2)), [30, 33, 36, 40]
rules = lambda q, what="refuse": {r for x in (*q["shots"], *q["windows"], *q["scenes"]) for w, r, _ in x["said"] if w == what}
print("Movies")
q = limited.look(movie(work / "glide.mp4", [(96, GLIDES)]), None, R, kind="quiet")
ok("24 drawings on even twos are asked about as gliding and as a clock, and one shot alone is not refused", rules(q, "ask") == {"glide", "even twos"} and q["pass"], rules(q, "ask"))
ok("the sheet has one sign for each picture", limited.sheet(q["shots"][0]["s"], q["shots"][0]["c"])[0].count("B") + limited.sheet(q["shots"][0]["s"], q["shots"][0]["c"])[0].count(".") == 72, limited.sheet(q["shots"][0]["s"], q["shots"][0]["c"]))
q = limited.look(movie(work / "calm.mp4", [(96, CALM)]), None, R, kind="quiet")
ok("a hold, four drawings on threes and a hold pass", q["pass"] and not rules(q, "look"), q["shots"][0]["said"])
import motion
f_ = movie(work / "parts.mp4", [(90, CALM), (100, GLIDES), (85, CALM), (95, GLIDES)])
A_, limited.LONG = motion.scan(str(f_), 0, 10 ** 9), 100
limited.scanned.cache_clear()
B_, limited.LONG = limited.scanned(str(f_), 0, 10 ** 9), 1500
ok("a movie read in three parts gives the same numbers, to the last digit", all(np.array_equal(A_[k], B_[k], equal_nan=A_[k].dtype.kind == "f") for k in A_), {k: (A_[k].shape, B_[k].shape) for k in A_})
q = limited.look(movie(work / "snap.mp4", [(96, [30, 32, 34, 36])]), None, R, kind="quiet")
ok("one short snap on twos passes", q["pass"], q["shots"][0]["said"])
q = limited.look(work / "glide.mp4", None, R, kind="action")
ok("action is not measured: nothing is refused, and it is said", q["pass"] and any(r == "not measured" for _, r, _ in q["shots"][0]["said"]), q["shots"][0]["said"])
long = list(range(30, 72, 3))
q = limited.look(movie(work / "long.mp4", [(150, long)]), None, R, kind="talk")
ok("one long movement on threes is a look and no refusal: half of real shots have one", q["pass"] and "long movement" in rules(q, "look"), q["shots"][0]["said"])
row = [(100, sorted({*range(5, 47, 3), *range(60, 90, 3)}))] * 4
q = limited.look(movie(work / "busy.mp4", row), None, R, kind="talk")
ok("four shots, each allowed, are too much for a stretch of film", rules(q) == {"movement"} and not any(w == "ask" for x in q["shots"] for w, *_ in x["said"]), (rules(q), q["windows"]))
s = {"n": 120, "body": list(range(0, 118, 3)), "small": [], "camera": []}
ok("a body that never rests is asked about", {"no rest"} == {r for w, r, _ in limited.judge(s, R, "talk")[1] if w == "ask"})
s = {"n": 100, "body": GLIDES, "small": [], "camera": []}
said = limited.judge(s, R, "quiet", strong="he crushes the paper in his hand")[1]
ok("the strong movement of a scene has its written reason, and it is said", not any(w in ("ask", "refuse") for w, *_ in said) and any("crushes the paper" in t for w, _, t in said if w == "meant"), said)
said = limited.judge(s, R, "quiet", meant="the machine beats like a clock")[1]
ok("what is meant so passes and is said every time", not any(w in ("ask", "refuse") for w, *_ in said) and any(w == "meant" and "beats like a clock" in t for w, _, t in said), said)
trembling = {"n": 60, "body": [20, 23, 26], "small": list(range(60)), "camera": list(range(60))}
ok("small spots on every picture under a moving camera are its trembling, no drawings", sum(limited.counted(trembling)["steps"].values()) == 2, limited.counted(trembling)["steps"])

part = lambda n, at, name, kind="talk", free="": {"shot": name, "n": n, "kind": kind, "s": {"n": n, "body": at, "small": [], "camera": []}, "free": free}
stands = lambda name, n=240, **k: part(n, [100, 103, 106], name, **k)
runs = lambda name, n=240, **k: part(n, list(range(0, n - 60, 3)), name, **k)
no = lambda W: [w for w in W if any(k == "refuse" for k, *_ in w["said"])]
W = limited.windows([runs("a", 200)], R)
ok("one shot alone is never refused for how much it moves, it is only said", not no(W) and W[0]["said"][0][0] == "look", W)
row = [stands(f"a{i}") for i in range(6)] + [runs("b1"), runs("b2")] + [stands(f"c{i}") for i in range(6)]
W = limited.windows(row, R)
ok("two lively shots in 140 seconds: the 30 seconds around them are refused, the film is not", no(W) and not any(w["whole"] for w in no(W)) and all({"b1", "b2"} & set(w["shots"]) for w in no(W)), no(W))
ok("and they are named as what weighs most", {h[0] for h in no(W)[0]["heavy"]} == {"b1", "b2"} and len(limited.worst(W)) == 1, no(W)[:1])
ok("the windows go on by one second and end with the film", [w["from"] for w in W[:3]] == [0, 24, 48] and W[-2]["to"] == W[-1]["to"] == 14 * 240 and W[-1]["whole"], W[-2:])
ok("a lively shot between calm ones passes", not no(limited.windows([stands("a"), runs("b"), stands("c")], R)), limited.windows([stands("a"), runs("b"), stands("c")], R))
W = limited.windows([stands("a", 360, kind="quiet"), stands("b", 360, kind="lively")], R)
ok("the limit of a window comes from its scenes, by their length", W[0]["limit"] == [.4, .25], W)
W = limited.windows([runs("a", kind="action"), runs("b", kind="action"), stands("c", 400), stands("d", 400)], R)
ok("action, which is not measured, does not count", not no(W) and any(w["counted"] < 720 for w in W), no(W))
ok("a reason for the whole scene takes it out", not no(limited.windows([runs(x, 400, free="they run for their lives") for x in "ab"], R)) and no(limited.windows([runs(x, 400) for x in "ab"], R)))
WIDE = {**R, "window": {**R["window"], "wider": .08, "lower": .06}}
W, V = limited.windows(row, WIDE), limited.windows(row, R)
ok("a piece may differ more than the whole: 30 seconds get the wider limit, the film does not", [round(W[0]["limit"][k] - V[0]["limit"][k], 3) for k in (0, 1)] == [.08, -.06] and W[-1]["limit"] == V[-1]["limit"], (W[0], W[-1]))
ok("and what is far too much is refused by the wider limit too", no(limited.windows([runs(x, 400) for x in "ab"], WIDE)))
glides = lambda name, n=120, **k: {**part(n, list(range(20, 50, 2)), name), "said": [("ask", "glide", "it glides")], **k}
W = limited.windows([glides("a"), stands("b", 120), stands("c", 120), glides("d"), stands("e")], R)
ok("two shots that glide among calm ones are only asked about", not no(W) and W[0]["glides"] == round(1 / 3, 3), W)
W = limited.windows([glides("a"), glides("b"), stands("c", 120), glides("d"), glides("e"), stands("f", 120)], R)
ok("when they fill more than half of the 30 seconds these are refused, though the body does not move too much", {r for w in no(W) for _, r, _ in w["said"]} == {"gliding"} and "a, b, d, e" in W[0]["said"][0][2], W)
ok("two long ones are no row, whatever they fill", not no(limited.windows([glides("a", 300), glides("b", 300), stands("c", 120)], R)))
ok("a shot that glides on purpose does not count there", not no(limited.windows([{**glides(x), "said": [("meant", "glide", "why")]} if x in "ab" else glides(x) for x in "abcd"] + [stands("e", 240)], R)))
FALL = "feathers fall past him slowly"
s_ = {"n": 100, "body": list(range(0, 100, 2)), "small": [], "camera": []}
o = limited.own(s_, {"around": FALL, "planned": [10, 13, 16]})
c_ = limited.counted(o)
ok("what the storyboard names as surroundings is no body, only the charts are", c_["on"] < .12 and c_["around"] > .8 and c_["nothing"] < .1 and not limited.judge(o, R, "talk")[0]["moves"][1:], c_)
ok("without a reason of four words it counts as a body", limited.own(s_, {"around": "feathers"}) is s_ and limited.counted(s_)["on"] > .95)
o = limited.own(s_, {"exact": .2})
ok("a machine that counts its own drawings knows how much of it is a body", limited.counted(o)["on"] == .2 and limited.windows([{"shot": "a", "n": 100, "kind": "talk", "s": o, "free": ""}], R)[0]["body"] == .2, limited.counted(o))
ok("but a small difference changes nothing", limited.own(s_, {"exact": .9}) is s_)
ok("many separate changes are only a question", [w for w, r, _ in limited.judge({**s_, "body": CALM, "scattered": [9, .4]}, R, "talk")[1] if r == "surroundings?"] == ["look"])
C_ = [{"at": a, "n": n} for a, n in ((0, 50), (50, 60), (110, 71), (181, 40), (221, 30), (251, 44))]
T_ = [{"shot": str(i), "n": n, "joined": True, "exact": .1} for i, n in enumerate((50, 60, 40, 40, 30, 44))]
L_ = limited.along(T_, C_)
ok("a shot that was filmed again since is found in an old cut, by its neighbours, and its new count is not used", [x["n"] for x in L_] == [50, 60, 71, 40, 30, 44] and L_[2]["exact"] is None and L_[3]["exact"] == .1, L_)
ok("a cut that nobody found is no harm", [x["n"] for x in limited.along([{**x, "n": n} for x, n in zip(T_, (50, 60, 71, 40, 30, 44))], C_[:2] + [{"at": 110, "n": 111}] + C_[4:])] == [50, 60, 71, 40, 30, 44])
ok("a film whose shots do not lie in the cut is not guessed", limited.along([{**x, "n": 33} for x in T_], C_) == [])
ok("the table has a row for it", any("REFUSED" in x and "b1" in x for x in limited.window_table(limited.windows(row, R))), limited.window_table(limited.windows(row, R)))

# ---------------------------------------------------------------- charts
print("Charts")
R0 = {**R, "free": ""}
for kind in ("gesture", "reach_take", "lean", "sit_down", "nod"):
    c = {**limited_plan.form(chart.new(kind, "ann")), "because": "she hears it", "leaves": "she knows"}
    for r in c["drawings"]:
        r["name"] = "said" if str(r.get("name", "")).isupper() else r.get("name", "")
    ok(f"the new form of {kind} passes: {len(c['drawings']) - 1} drawings", not chart.check(c, style=R0), chart.check(c, style=R0))
bent = chart.new("bend", "ann")
ok("the form of a small bend stays as it is", limited_plan.form(bent) == bent)
full = {**chart.new("gesture", "ann"), "because": "she hears it", "leaves": "she knows"}
said = " ".join(limited_plan.chart(full, R0)[0])
ok("the form of full animation is refused, with what to do", "Take drawings out" in said or "Hold, one large step" in said, said)
ok("and without the style it is asked as before", not any("puppet" in t or "clock" in t for t in chart.check(full)), chart.check(full))
base = {"who": "ann", "kind": "gesture", "because": "a", "leaves": "b", "leads": "arm", "drawings": [{"at": 0, "is": "start"}, *({"at": 3 * i, "is": "between", "share": round(i / 6, 3)} for i in range(1, 6)), {"at": 18, "is": "rest", "hold": 12}]}
ok("small even steps are refused", any("small steps" in t for t in limited_plan.chart(base, R0)[0]), limited_plan.chart(base, R0))
late = copy.deepcopy(base)
late["drawings"] = [{"at": 0, "is": "start", "hold": 6}, {"at": 6, "is": "breakdown", "share": .6}, {"at": 9, "is": "between", "share": .88}, {"at": 12, "is": "rest", "hold": 12}]
ok("threes, a hold and one large step pass, and nobody asks for a breath before or a tail", not chart.check(late, style=R0), chart.check(late, style=R0))
late["stops"] = {"head": 0, "arm": 3, "hand": 7, "hair": 12}
ok("parts that arrive one after another are refused, hair may come later", any("hand" in t and "hair" not in t.split("only")[0] for t in limited_plan.chart(late, R0)[0]), limited_plan.chart(late, R0))
late["without"] = {"motion": "her sleeve is caught on the chair"}
ok("a reason of four words lets it pass", not limited_plan.chart(late, R0)[0])
late["without"] = {"motion": "looks nice"}
ok("two words are none", limited_plan.chart(late, R0)[0])
late.pop("without"), late.pop("stops")
late["drawings"][-1]["hold"] = 2
ok("a movement without a rest is refused", any("rest" in t for t in chart.check(late, style=R0)), chart.check(late, style=R0))

# ---------------------------------------------------------------- a film
print("A film")
plain, home = work / "plain", work / "film"
for h in (plain, home):
    shutil.copytree(EXAMPLE, h, ignore=shutil.ignore_patterns("out"))
    (h / "cel").write_text("#!/bin/sh\n")
about = json.loads((home / "about.json").read_text())
(home / "about.json").write_text(json.dumps({**about, "style": str(work / "style")}))
f = home / "boards/1-stop.json"
old = json.loads(f.read_text())
ok("a film without such a style is not asked", limited.style(plain) is None and limited_plan.of_take(plain, "ann-turns") is None and heat.near(plain, "tense") == heat.HEAT["tense"])
r = subprocess.run([sys.executable, "-B", str(HERE / "chart.py"), "new", "gesture", "ann-new", "ann", str(home)], capture_output=True, text=True)
c = json.loads((home / "charts/ann-new.json").read_text())
c.update(because="she hears it", leaves="she knows")
c["drawings"][1]["name"] = "the elbow is ahead"
(home / "charts/ann-new.json").write_text(json.dumps(c))
r = subprocess.run([sys.executable, "-B", str(HERE / "chart.py"), "check", str(home / "charts/ann-new.json")], capture_output=True, text=True)
ok("chart.py new writes the form of the style, and chart.py check takes it", len(c["drawings"]) == 4 and r.returncode == 0, r.stdout + r.stderr)
r = subprocess.run([sys.executable, "-B", str(HERE / "limited.py"), "plan", str(home)], capture_output=True, text=True)
ok("limited.py plan names the charts of full animation in it", r.returncode == 1 and "REFUSED chart ann-stands-up" in r.stdout and "ann-new" not in r.stdout, r.stdout[-600:] + r.stderr)
ok("in a film with it, a warm scene asks nobody to move more", heat.near(home, "tense")["drawings"] <= heat.HEAT["talk"]["drawings"])
b = copy.deepcopy(old)
b["moves"] = "quiet"
f.write_text(json.dumps(b))
ok("the scene says its kind", {t["kind"] for t in limited.table(home, R)} == {"quiet"})
b["moves"] = "sleepy"
try:
    board.shape(b, f)
    ok("an unknown kind is named", False)
except board.Wrong as e:
    ok("an unknown kind is named", "quiet" in str(e) and "action" in str(e), e)
b["moves"] = "quiet"
for s in b["shots"]:
    s["strong"] = "she gets up and leaves"
said = limited_plan.board(b, home, R)
ok("a scene has one strong movement, not one in each shot", any(w == "FAULT" and "strong" in t for w, _, t in said), said)
b = copy.deepcopy(old)
two = next(s for s in b["shots"] if s["stop"] - s["first"] >= 60)
who = [{"who": w, "take": f"{w}-busy", "from": 10} for w in ("ann", "ben")]
for w in ("ann", "ben"):
    (home / f"charts/{w}-busy.json").write_text(json.dumps({**base, "who": w}))
b["setups"][two["setup"]] = {**b["setups"][two["setup"]], "people": who}
two["people"] = []
said = limited_plan.board(b, home, R)
ok("two people who move at once are refused", any(w == "FAULT" and "same time" in t for w, _, t in said), said)
ok("a plan with too much movement is refused by its windows", any(w == "FAULT" and "Calm first" in t for w, _, t in limited_plan.too_much([runs("a", 400), runs("b", 400)], R)))
two["meant"] = {"motion": "both hear the shot outside"}
ok("unless the shot says why", not any("same time" in t for *_, t in limited_plan.board(b, home, R)), limited_plan.board(b, home, R))
f.write_text(json.dumps(old))
for h, yes in ((plain, True), (home, False)):
    subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "film", str(h)], capture_output=True, text=True)
    lives = [p.get("lives") for s in json.loads((h / "film.json").read_text())["shots"] for p in s.get("people", ()) if "take" in p]
    ok("everybody breathes by default" if yes else "with such a style nobody breathes unless the storyboard says so", bool(lives) and any(lives) == yes, lives)

# ---------------------------------------------------------------- the strips, the joining, the hook
print("Joining, showing, sending")
T = limited.table(home, R)
S = home / "out/strips"
calm = lambda n: [k for a in range(20, n - 30, 90) for k in (a, a + 3, a + 6)]
for t in T:
    movie(S / f"{t['shot']}_640.mp4", [(t["n"], calm(t["n"]))])
q = limited.several(home, sorted(S.glob("*.mp4")), R)
ok("strips that stand and move by turns pass", q["pass"], limited.short(q))
ok("each result is kept", all(limited.place(home, m, R).exists() for m in S.glob("*.mp4")))
old_ = limited.look(movie(work / f"cut-{T[0]['shot']}-{T[1]['shot']}.mp4", [(90, CALM), (70, CALM)]), home, R)
ok("an old cut whose shots had other lengths is still known by its name", [x["shot"] for x in old_["shots"]] == [T[0]["shot"], T[1]["shot"]], [x["shot"] for x in old_["shots"]])
wrong = S / f"{T[1]['shot']}_640.mp4"
movie(wrong, [(T[1]["n"], list(range(4, T[1]["n"] - 4, 2)))])
q = limited.passed(home, wrong, R)
ok("a strip that is another one now is measured again, asked about, and not refused by itself", q["pass"] and len(limited.asked(q)) == 1, q["shots"][0]["said"])
q = limited.several(home, sorted(S.glob("*.mp4")), R)
ok("and one such strip among calm ones does not stop the film", q["pass"] and limited.asked(q), limited.short(q))
ALL = [list(range(4, t["n"] - 4, 2)) for t in T]
for t, at in zip(T, ALL):
    movie(S / f"{t['shot']}_640.mp4", [(t["n"], at)])

import types
from night import film as machine, night
F = types.SimpleNamespace(home=home, out=home / "out", shots=[types.SimpleNamespace(name=t["shot"]) for t in T])
try:
    night.moving(F, 640)
    q = limited.several(home, [S / f"{t['shot']}_640.mp4" for t in T], R); ok("the film machine does not join it", False, (q["pass"], q["movies"], [(x["shot"], x["said"]) for x in q["shots"]]))
except machine.Wrong as e:
    ok("the film machine does not join a film of them, and says what to do", "gliding" in str(e) and "one large step" in str(e), e)
night.moving(F, 640, T[0]["shot"], T[0]["shot"])
F.home = plain
night.moving(F, 640)
ok("a part without it, and a film without a style, are joined", True)


def hook(tool, cwd="/", **what):
    env = {**os.environ, "CLAUDE_PLUGIN_ROOT": str(PLUGIN), "TMPDIR": str(work), "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"}
    r = subprocess.run(["sh", str(PLUGIN / "hooks/guard.sh"), "before"], input=json.dumps({"cwd": str(cwd), "session_id": "t", "tool_name": tool, "tool_input": what}), capture_output=True, text=True, env=env, cwd="/")
    q = json.loads(r.stdout) if r.stdout.strip() else {}
    return q.get("hookSpecificOutput", {}).get("permissionDecision", "said" if q else ""), q.get("hookSpecificOutput", {}).get("permissionDecisionReason", "") or q.get("systemMessage", "") or r.stderr


if not (PLUGIN / "hooks").is_dir():
    print("  the skill alone, without the plugin: there are no hooks here to test")
else:
    good = S / f"{T[0]['shot']}_640.mp4"
    movie(good, [(T[0]["n"], calm(T[0]["n"]))])
    d, why = hook("Bash", command=f"open {wrong}")
    ok("one strip that glides may be looked at, and it is said", d == "said" and "ASKED shot" in why, (d, why))
    wrong = movie(home / f"out/cut-{T[0]['shot']}-{T[-1]['shot']}.mp4", [(t["n"], at) for t, at in zip(T, ALL)])
    (home / "out/list.txt").write_text(f"file 'strips/{good.name}'\nfile '{wrong.name}'\n")
    (home / "out/page.html").write_text(f"<video src='{wrong.name}'></video>")
    for what, tool, args in (("joining by a list", "Bash", dict(command=f"ffmpeg -f concat -i {home}/out/list.txt -c copy {home}/out/all.mp4")),
                             ("joining by a filter, from inside the film", "Bash", dict(command=f"cd {home}/out/strips && ffmpeg -i {good.name} -i ../{wrong.name} -filter_complex concat=n=2 ../x.mp4")),
                             ("a variable and a star", "Bash", dict(command=f"F={home}; for f in $F/out/strips/*.mp4; do open $f; done; open $F/out/strips/*_640.mp4")),
                             ("showing", "Bash", dict(command=f"open \"{wrong}\"")),
                             ("copying it out of the film", "Bash", dict(command=f"cp {wrong} /tmp/")),
                             ("uploading", "Bash", dict(command=f"curl -T {wrong} https://example.org/x")),
                             ("a program that publishes", "Bash", dict(command=f"python3 publish_cut.py {wrong}")),
                             ("sending it to the person", "SendUserFile", dict(files=[str(wrong)])),
                             ("a page with it in it", "mcp__pages__publish_files", dict(files=[{"path": f"{home}/out/page.html"}]))):
        d, why = hook(tool, **args)
        ok(f"{what}: refused", d == "deny" and "does not move like" in why, (d, why))
    for what, tool, args in (("a good strip is shown", "Bash", dict(command=f"open {good}")), ("pictures are taken out of a bad one", "Bash", dict(command=f"ffmpeg -i {wrong} -vf select=1 {home}/out/a.png")),
                             ("it is copied inside the film", "Bash", dict(command=f"cp {wrong} {home}/out/old.mp4")), ("a note that names it", "mcp__tracker__add_comment", dict(text=f"look at {wrong} again")), ("it is measured", "Bash", dict(command=f"python3 limited.py check {wrong} {home}")),
                             ("a film without the style", "Bash", dict(command=f"open {movie(plain / 'out/a.mp4', [(96, GLIDES)])}"))):
        d, why = hook(tool, **args)
        ok(f"{what}: nobody stops it", d == "", (d, why))
    # Antigravity (Gemini) calls the same tools by other names and reads another answer
    def agy(command, cwd="/"):
        env = {**os.environ, "TMPDIR": str(work), "PATH": f"{Path(sys.executable).parent}:{os.environ['PATH']}"}
        r = subprocess.run(["sh", str(PLUGIN / "hooks/guard.sh"), "before"], input=json.dumps({"cwd": str(cwd), "conversationId": "a", "toolCall": {"name": "run_command", "args": {"CommandLine": command}}}), capture_output=True, text=True, env=env, cwd="/")
        q = json.loads(r.stdout) if r.stdout.strip() else {}
        return q.get("decision", ""), q.get("reason", "") or r.stderr
    d, why = agy(f"open {wrong}")
    ok("Antigravity shows it: refused", d == "deny" and "does not move like" in why, (d, why))
    d, why = agy(f"ffmpeg -f concat -i {home}/out/list.txt -c copy {home}/out/all.mp4")
    ok("Antigravity joins it: refused", d == "deny" and "does not move like" in why, (d, why))
    d, why = agy(f"open {good}")
    ok("Antigravity shows a good one: nobody stops it", d == "", (d, why))
    ok("a result is not written by hand", hook("Write", file_path=str(home / "out/motion/x.json"), content="{}")[0] == "deny")
    b = copy.deepcopy(old)
    b["moves"] = {"is": "talk", "meant": "the sewing machine runs without end"}
    f.write_text(json.dumps(b))
    d, why = hook("Bash", command=f"open {wrong}")
    ok("with a reason in the storyboard it goes through, and the reason is said", d == "said" and "sewing machine" in why, (d, why))
    d, why = hook("Bash", command=f"open {wrong}")
    ok("and said again the next time", d == "said" and "sewing machine" in why, (d, why))
print(work) if bad else shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
