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
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=4", "-pix_fmt", "yuv420p", "-qp", "0", str(d / "film.mp4")], check=True)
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
    ok("a changed register opens the gates again: the glass is back, and now nobody knows an arm", not read(d / "out/line/gates/world.json")["one"]["weight"] and "Nobody knows where the arms of tom are" in read(d / "out/line/gates/limbs.json")["tom"].get("open", ""), (read(d / "out/line/gates/world.json"), read(d / "out/line/gates/limbs.json")))
    q = lambda n: read(d / "out/line/gates" / f"{n}.json") or {}
    ok("what the register does not say is open, not passed: touches, patches, how much one sees", all(str(q(n).get("001", {}).get("open", "")).startswith("the register does not say") for n in ("chance", "patches", "visible")), [q(n).get("001") for n in ("chance", "patches", "visible")])
    ok("somebody who is in the picture and in no joints.json is shown to nobody, and so that shot is open", "tom" in q("unfound").get("002", {}).get("open", ""), q("unfound"))
    quiet(line.main, ["orders", str(d), "only=limbs,unfound"])
    ok("what nobody has said is no job for a drawer: there is no page for it", not list((d / "out/line/orders").glob("*.md")), list((d / "out/line/orders").glob("*.md")))
    said_all = {"touches": [], "patches": [], "seen": {"share": 1., "large": .5, "first": 0, "stop": 48}}
    whole = {**tom, **said_all, "parts": {"left arm": {"begins": "outside", "bends": [640, 520], "ends": [660, 640]}, "right arm": None}}
    for n in ("001", "002"):
        (d / "register" / f"{n}.json").write_text(json.dumps([whole, {**glass(.5), **said_all}]), encoding="utf-8")
    man = lambda x: {"box": [x - 120, 300, x + 120, 1080], "hair_top": [x, 300], "chin": [x, 480], "wears": "man in a blue coat", "seen": "front", "whole": False, "right": None,
                     "left": {"shoulder": [x + 80, 560], "elbow": [x + 110, 760], "wrist": [x + 60, 900], "tips": [x + 40, 980]}, "neck_l": [x - 40, 510], "neck_r": [x + 40, 510], "neckline": "closed"}
    (d / "joints.json").write_text(json.dumps({"001_024": {"tom": man(700)}, "002_024": {"tom": man(1200)}}), encoding="utf-8")
    quiet(line.main, ["gate", str(d)])
    ok("an empty list is an answer: nobody has to say it twice, and an arm may come from outside the picture", not any(r.get("open") or r["weight"] for n in ("chance", "patches", "visible", "limbs", "unfound", "world", "itself") for r in q(n).values()), {n: q(n) for n in ("chance", "limbs", "unfound")})
    M = Material(d)
    ok("with the places of arms and throats the checkers of arms, hands and necks look at such a film", "swarm" in line.wanted(M, line.table()[1], line.words([])[0]) and {p.key for p in M.pieces("person")} == {"001-tom", "002-tom"}, M.pieces("person"))
    import swarm
    import who
    quiet(who.to_swarm, M, ["001", "002"])
    code, said = quiet(swarm.make, d / "out" / "swarm", {**swarm.USUAL, "level": "light"})
    asked = {(b["person"], b["picture"], b["kind"]) for b in read(d / "out/swarm/asked.json") or ()}
    ok("they get his arm, his hand and his neck, by his own name", code == 0 and {("tom", n, k) for n in ("001_024", "002_024") for k in ("arm", "hand", "neck")} <= asked | {("tom", x, b["kind"]) for b in read(d / "out/swarm/asked.json") for x in b["also"]}, (said, asked))
    (d / "out/swarm/answers").mkdir(exist_ok=True)
    (d / "out/swarm/answers/r1.json").write_text("{}")
    (d / "out/swarm/faults.csv").write_text("state,picture,also,person,side,checkers,signs,judge\nFAULT,001_024,,tom,left,2,a hose,so it is\n", encoding="utf-8")
    hear = lambda: quiet(line.main, ["round", str(d), "free", "only=swarm"])[1]

    def swarm_():
        now = {p.key: p.print for p in Material(d).pieces("person")}
        return {k: r["weight"] for k, r in line.results(Material(d), "swarm").items() if r["print"] == now.get(k)}
    said = hear()
    first = swarm_()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=4", "-vf", "negate=enable='lt(t,2)'", "-pix_fmt", "yuv420p", "-qp", "0", str(d / "film.mp4")], check=True)
    said = hear()
    ok("a fault that was found stands, and when that shot is drawn anew it is open: the old answer says nothing about the new drawing", first.get("001-tom") == 2 and "001-tom" not in swarm_() and "002-tom" in swarm_(), (first, swarm_(), said[-500:]))
    quiet(who.to_swarm, M, ["002"])
    ok("a shot that is asked again leaves the others in the book", {r["picture"] for r in swarm.rows(d / "out" / "swarm")} == {"001_024", "002_024"} and set(read(d / "out/swarm/joints.json")) == {"001_024", "002_024"}, swarm.rows(d / "out" / "swarm"))
    (d / "register" / "002.json").unlink()
    quiet(line.main, ["gate", str(d)])
    ok("a shot without a register is not passed either", "register/002.json is missing" in str(q("chance")["002"].get("open")) and "register/002.json is missing" in str(q("world")["one"].get("open")), (q("chance")["002"], q("world")))
finally:
    shutil.rmtree(d, ignore_errors=True)

print("Its pages of work")
d = Path(tempfile.mkdtemp(prefix="own-orders-"))
try:
    import wave

    import cards
    import numpy as np
    t = np.arange(6 * 48000) / 48000

    def film_with(left, right):
        with wave.open(str(d / "a.wav"), "wb") as h:
            h.setnchannels(2), h.setsampwidth(2), h.setframerate(48000)
            h.writeframes((np.stack([left, right], 1) * 32000).clip(-32767, 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=6", "-i", str(d / "a.wav"), "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", str(d / "film.mov")], check=True)

    calm = .25 * np.sin(2 * np.pi * 220 * t)
    film_with(*[np.where((t > 4.6) & (t < 4.9), np.sin(2 * np.pi * 300 * t), calm)] * 2)
    (d / "about.json").write_text(json.dumps({"title": "own", "movie": "film.mov"}), encoding="utf-8")
    (d / "shots.csv").write_text("shot,first,stop,scene,who,says,what,place\n001,0,48,one,tom,,,bar\n002,48,96,two,tom,,,bar\n003,96,144,three,tom,,,bar\n", encoding="utf-8")
    (d / "register").mkdir()
    for n, by in ("001", "coat_flat"), ("002", "coat_flat"), ("003", "coat_new"):
        (d / "register" / f"{n}.json").write_text(json.dumps([{"id": "tom", "kind": "person", "by": by, "where": {"place": "bar"}, "parts": {"left arm": None, "right arm": None}, "touches": [], "patches": [], "seen": {"share": 1., "large": .5, "first": 0, "stop": 48}}]), encoding="utf-8")
    page = lambda: sorted(f.stem for f in (d / "out/line/orders").glob("*.md"))
    quiet(line.main, ["round", str(d), "free", "only=mix"])
    q = (read(d / "out/line/gates/mix.json") or {}).get("film", {})
    ok("a peak lies somewhere: its shot is named, and only whoever has that scene gets the page", q.get("shots") == ["003"] and q.get("units") == ["three"] and "shot 003" in q["say"] and page() == ["sound-three"], (q, page()))
    film_with(calm, .02 * calm)
    shutil.rmtree(d / "out")
    quiet(line.main, ["round", str(d), "free", "only=mix"])
    text = (d / "out/line/orders/sound-film.md").read_text(encoding="utf-8") if page() == ["sound-film"] else ""
    ok("one ear only, that is the whole film: one page and not one for every scene", "the whole film" in text and 'Scene "two"' in text and "one ear hears" in text, (page(), text[:300]))
    code, said = quiet(line.main, ["back", str(d), "sound-film", "done"])
    ok("and whoever hands it in hears only about that", "What stood on their page now: 1 faults" in said, said)

    man = lambda x: {"box": [x - 120, 300, x + 120, 1080], "hair_top": [x, 300], "chin": [x, 480], "wears": "man in a blue coat", "seen": "front", "whole": False, "right": None, "left": {"shoulder": [x + 80, 560], "elbow": [x + 110, 760], "wrist": [x + 60, 900], "tips": [x + 40, 980]}}
    hand = {"box": [1500, 500, 1800, 700], "wears": "one hand of a guest", "seen": "front", "whole": False, "left": None, "right": {"wrist": [1780, 600], "tips": [1520, 600]}}
    (d / "joints.json").write_text(json.dumps({"001_024": {"tom": man(500), "ann": man(1000), "guest": hand}}), encoding="utf-8")
    F, M = cards.forms(), Material(d)
    every = [n for n, q in F.items() if not q.get("own films only") and not q.get("ear")]
    broken, got = {}, {}
    for n in every:
        (d / "try").mkdir(exist_ok=True)
        try:
            got[n] = cards.program(n).cards(M, [p for p in M.pieces(F[n]["per"], ["001"])], d / "try")
        except Exception as e:                                 # every question by itself: one that breaks must not hide the next
            broken[n] = repr(e)
    ok("no question breaks over somebody of whom one sees only a hand", not broken and len(got["space"]) == 1, broken)
    (d / "joints.json").unlink()
    shutil.rmtree(d / "out/line/ask", ignore_errors=True)

    quiet(cards.main, ["make", str(d), "001", "002", "only=armsseen", "light", "all"])
    f = d / "out/line/ask/book.json"
    B, bad_, fine = read(f), ["A", "A", "B", "C"], ["A", "A", "A", "A"]

    def told(pages):
        """pages: {shot: [(page, letters)]}, one for each of its pictures"""
        for n in pages:
            for c, (by, said_) in zip(sorted((c for c in B["armsseen"].values() if c["shot"] == n), key=lambda c: c["key"]), pages[n]):
                c.update(seen=[{"by": by, "sees": "his left arm is a hose", "said": said_}], pages=[], asked=False, doubt=False)
        f.write_text(json.dumps(B), encoding="utf-8")
        for x in (d / "out/line/ask/tasks").glob("*.md"):
            x.unlink()
        quiet(cards.judge, d)
        return [c for c in (read(f) or {})["armsseen"].values()]

    ok("three pictures of each shot are asked about", all(sum(c["shot"] == n for c in B["armsseen"].values()) == 3 for n in ("001", "002")), [c["key"] for c in B["armsseen"].values()])
    C = told({"001": [("p1", bad_), ("p2", bad_), ("p1", bad_)], "002": [("p1", bad_), ("p1", bad_), ("p1", fine)]})
    of = lambda n, k: [c for c in C if c["shot"] == n and c.get(k)]
    ok("two checkers who name the same arm on two pictures of a shot are two looks: one claim goes to the judge", len(of("001", "court")) == 1 and len(of("001", "like")) == 2 and not of("001", "doubt"), of("001", "doubt"))
    ok("one checker who names it twice has looked once: one picture is asked again, not two", len(of("002", "doubt")) == 1 and len(of("002", "like")) == 1 and not of("002", "court"), (of("002", "doubt"), of("002", "court")))
    quiet(cards.make, d, ["001", "002", "only=armsseen", "light"])
    T = {x.stem: x.read_text(encoding="utf-8") for x in (d / "out/line/ask/tasks").glob("*.md")}
    B = read(f)
    for n in T:
        (d / "out/line/ask/answers" / f"{n}.json").write_text(json.dumps({c["id"]: ["his arm is a hose", "A"] if n.startswith("claims") else ["a hose", *(bad_ if c.get("doubt") else fine)] for c in B["armsseen"].values() if f"- {c['id']}" in T[n]}), encoding="utf-8")
    quiet(cards.judge, d)
    quiet(cards.make, d, ["001", "002", "only=armsseen", "light"])
    for x in (d / "out/line/ask/tasks").glob("claims-*.md"):
        if not (d / "out/line/ask/answers" / f"{x.stem}.json").exists():
            (d / "out/line/ask/answers" / f"{x.stem}.json").write_text(json.dumps({c["id"]: ["his arm is a hose", "A"] for c in read(f)["armsseen"].values() if f"- {c['id']}" in x.read_text(encoding="utf-8")}), encoding="utf-8")
    code, said = quiet(line.main, ["round", str(d), "free", "only=armsseen", "by=drawing"])
    R = read(d / "out/line/gates/armsseen.json") or {}
    ok("a free round listens to what checkers have answered who were started by hand", {k for k, r in R.items() if r["weight"] == 2} == {"001", "002"}, R)
    ok("a shot that nobody has given to them is open, and not \"nothing to ask\"", "003" not in R and "open armsseen" in said, (R.get("003"), said))
    text = (d / "out/line/orders/drawing-coat_flat.md").read_text(encoding="utf-8") if [x for x in page() if x.startswith("drawing")] == ["drawing-coat_flat"] else ""
    ok("one drawing that is wrong in two shots is one page of work", "stands in 2 shots: 001, 002" in text and "[armsseen 001]" in text and "[armsseen 002]" in text, (page(), text[:400]))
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
