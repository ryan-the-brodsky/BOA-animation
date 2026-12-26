#!/usr/bin/env python3
"""who.py on the printed example film as if nobody knew it, with a checker that is played by this program: are the boxes where the people are, does the program find them again on other pictures, do the questions and
the swarm get everybody? Under a minute, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import material, swarm, who

bad, work = 0, Path(tempfile.mkdtemp(prefix="who-"))


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


own, alien = work / "own", work / "alien"
shutil.copytree(HERE.parent / "assets" / "example-film", own)
alien.mkdir()
shutil.copy(next((own / "out").glob("*.mp4")), alien / "film.mp4")
(alien / "about.json").write_text('{"title": "a film that nobody knows", "movie": "film.mp4"}')
true, m = material.Material(own), material.Material(alien)
name = lambda s: s.replace("00", "10", 1)                      # the shots of the foreign film are 001 to 004
who.make(m)
page = next((alien / "out/line/who/tasks").glob("*.md"))
A = {}
for q in re.finditer(r"^- (\S+): (\S+)/(\S+)_(\d+)\.jpg$", page.read_text(), re.M):
    P = []
    for w, p in true.people(name(q[3]), int(q[4])).items():
        r = lambda v: round(v * who.WIDE / 1920 + swarm.EDGE)
        P.append([w, *map(r, p["box"]), r(p["joints"]["chin"][1]), "side", "feet"])
    A[q[1]] = P[::-1]
(alien / "out/line/who/answers" / f"{page.stem}.json").write_text(json.dumps(A))
who.take(m)
m = material.Material(alien)
ok("every shot was read once", len(m.joints()) == 4, m.joints().keys())
ok("p1 is the one on the left", m.joints()["001_084"]["p1"]["wears"] == "ann", m.joints()["001_084"])
far = []
for s in ("001", "002", "003", "004"):
    n = m.shot(s)["n"]
    for f in (round(.05 * n), n // 2, round(.95 * n)):
        T = true.people(name(s), f)
        for w, p in m.people(s, f).items():
            t = T[p["wears"]]["joints"]
            far.append((round(abs(p["joints"]["hair_top"][1] - t["hair_top"][1]) / (t["chin"][1] - t["hair_top"][1]), 2), s, f, w))
ok("on other pictures the program finds them again, but for the one who is getting up", len(far) == 17 and not any(q[1:] == ("004", 9, "p1") for q in far), far)
ok("and the hair is where it is, to half a head", max(far)[0] < .5, sorted(far)[-4:])
ok("every person of every shot is a piece of its own", [p.key for p in m.pieces("person")] == ["001-p1", "001-p2", "002-p1", "003-p1", "004-p1", "004-p2"], [p.key for p in m.pieces("person")])
import staging
C = staging.cards(m, m.pieces("person"), work)
ok("the question about the staging gets its cards", len(C) == 6, len(C))
who.to_swarm(m)
ok("the swarm of arms, hands and necks gets everybody", len(swarm.rows(alien / "out" / "swarm")) == 6)
ok("nobody is read twice", who.make(m) == 0 and len(list((alien / "out/line/who/tasks").glob("*.md"))) == 1)

J, L_ = m.joints(), [{**q, "people": ["ann"]} for q in m.shots()]
blind = type("M", (), {"shots": lambda self: L_})()
ok("a shot in which nobody was found although the list names somebody is called out, and only that one", (who.unseen(blind, J), who.unseen(blind, {**J, next(k for k in J if k.startswith("003")): {}})) == ([], ["003"]), who.unseen(blind, J))

who.names(m)                                                   # who is who? In a film whose list has no names yet, and then in one that has them
page = next((alien / "out/line/who/tasks").glob("names-*.md"))
L = re.findall(r"^- (\d+): (\S+: (.*))$", page.read_text(), re.M)
(alien / "out/line/who/answers" / f"{page.stem}.json").write_text(json.dumps({"people": {"ann": "the one with the tea"}, "who": {i: w for i, _, w in L[1:]}}))
who.take(m)
N = json.loads((alien / "names.json").read_text())
ok("a checker gives them names, and who they are", len(N["who"]) == len(L) - 1 > 2 and all(k.endswith(f": {n}") for k, n in N["who"].items()) and who.about(m, "ann") == "the one with the tea", N)
ok("a face is found by its name", all(m.joints()[f"{s}_{f:03d}"][p]["wears"] == n for s, q in who.faces(m).items() for n, (f, p) in q.items() if n), who.faces(m))
mine = L[1][1]
N["who"][mine] = "somebody"
(alien / "names.json").write_text(json.dumps(N))
who.names(m)
page = max((alien / "out/line/who/tasks").glob("names-*.md"))
ok("who has a name keeps it on the next page", f"{mine} = somebody" in page.read_text() and page.stem == "names-2", page.read_text()[-600:])
(alien / "out/line/who/answers" / f"{page.stem}.json").write_text(json.dumps({"who": {i: "other" for i, *_ in L}}))
who.take(m)
N = json.loads((alien / "names.json").read_text())["who"]
ok("what a person has written stays, only the missing one is filled in", N[mine] == "somebody" and N[L[0][1]] == "other" and list(N.values()).count("other") == 1, N)
ok("of a film of this skill the names are known", any("ann" in q for q in who.faces(true).values()), who.faces(true))
print("ALL GOOD" if not bad else f"{bad} BAD")
shutil.rmtree(work)
sys.exit(bool(bad))
