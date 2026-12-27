#!/usr/bin/env python3
"""The question about a narrator: who is one, over which shots a text runs, what a checker gets to see, and that nobody is asked twice. No checker is asked: what the question finds stands in its form (assets/forms/coversentence.json). Half a minute."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import gzip
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import cards
import coversentence as C
import line
import swarm
from material import Material, read

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:600]}" if not yes else ""))


work = Path(tempfile.mkdtemp(prefix="narrator-"))
film = work / "film"
shutil.copytree(HERE.parent / "assets" / "example-film", film, ignore=shutil.ignore_patterns("*.mp4", "strips"))
first = json.loads((film / "boards" / "1-stop.json").read_text())
board = lambda *lines, **more: (film / "boards" / "1-stop.json").write_text(json.dumps({**first, "lines": [*first["lines"], *lines], **more}))
text_ = lambda who, a, z, text, **more: {"who": who, "first": a, "stop": z, "text": text, **more}
seen, real = [], C.sheet


def sheet(file, rows, words):                                  # what a checker would read
    seen.append(([(m, t, p is not None) for m, t, p in rows], words))
    return real(file, rows, words)


C.sheet = sheet
try:
    ok("a film without a narrator: there is nothing to ask", not Material(film).pieces("narrated"))
    board(text_("teller", 150, 200, "He looked at his watch. It was a present from his mother."), text_("mother", 210, 230, "Ben?", off="on the telephone"), text_("radio", 240, 260, "Rain tomorrow."), text_("old Tom", 480, 520, "The last stop."), text_("narrator", 500, 620, "She stood up, and she went home."))
    M = Material(film)
    P = {p.about["who"]: p for p in M.pieces("narrated")}
    ok("a narrator is called so, or speaks, is never seen and has no cast file. A voice from off the picture is none, a radio is none, and Ann is none", set(P) == {"teller", "narrator", "old Tom"}, P)
    ok("a text belongs to every shot over which it runs", P["teller"].shots == ["101", "102"] and P["teller"].about["near"] == ["101", "102", "103"] and P["narrator"].shots == ["104"], [(p.shots, p.about["near"]) for p in P.values()])
    ok("a key is one word of a command", all(" " not in p.key for p in P.values()), [p.key for p in P.values()])
    Q = cards.program("coversentence").cards(M, list(P.values()), work)
    C.cards(M, list(P.values()), work)
    ok("each text has a card, but nobody asks about the title of the film", len(Q) == 2 and not any(w == "The last stop." for _, w in seen), seen)
    rows = next(r for r, w in seen if w.startswith("He looked"))
    ok("on it the shots in their order, with one picture each, the last one after the text", [m for m, *_ in rows] == ["shot 1", "shot 2", "the shot after it"] and all(p for *_, p in rows), rows)
    ok("what is seen and what others say, but neither the narrator nor the planner's reason", "The watch." in rows[1][1] and 'Ben says: "The last bus was yesterday."' in rows[1][1] and "present" not in str(rows) and "his face says it before he does" not in str(rows), rows)
    said = "By morning every button was in its place: awl, soap, and all."
    ok("what the plan quotes of the narrator is taken out, what somebody else says stays", C.without('A bag. "Awl, soap, and all." A voice: "All present!"', said) == 'A bag. [...] A voice: "All present!"', C.without('A bag. "Awl, soap, and all." A voice: "All present!"', said))
    before = {p.about["who"]: p.print for p in M.pieces("narrated")}
    f = film / "takes" / "ben-waits.json.gz"
    t = json.loads(gzip.open(f).read())
    with gzip.open(f, "wb") as h:
        h.write(json.dumps({**t, "touched": 1}).encode())
    now = lambda: {p.about["who"]: p.print for p in Material(film).pieces("narrated")}
    ok("a new drawing asks nothing again", now() == before)
    shots = [{**s, "alive": [[a, "he hides the watch" if w == "the watch" else w] for a, w in s["alive"]]} for s in first["shots"]]
    board(text_("teller", 150, 200, "He looked at his watch. It was a present from his mother."), text_("narrator", 500, 620, "She stood up."), shots=shots)
    ok("another event in the shot, or other words, do", now()["teller"] != before["teller"] and now()["narrator"] != before["narrator"], (now(), before))

    print("Through the line, with checkers that are played")
    board(text_("narrator", 150, 200, "He looked at his watch."), text_("teller", 500, 560, "It was the last bus of her life."))
    P = {p.about["who"]: p for p in Material(film).pieces("narrated")}
    asked, one = [], P["narrator"].key

    def checker(d, s):
        """Would take out what the narrator says, and keep the teller. The judge agrees."""
        book = read(d / "book.json")["coversentence"]
        for f in sorted((d / "tasks").glob("*.md")):
            if not (a := d / "answers" / f"{f.stem}.json").exists():
                here = [c for c in book.values() if f"- {c['id']}: " in f.read_text(encoding="utf-8")]
                asked.append((f.stem.split("-")[0], [c["key"] for c in here]))
                a.write_text(json.dumps({c["id"]: ["I looked", "A" if f.stem.startswith("claims-") or c["key"] != one else "E"] for c in here}))
        return 0
    swarm.run = checker
    with contextlib.redirect_stdout(io.StringIO()):
        M = Material(film)
        G = {"coversentence": line.table()[1]["coversentence"]}
        line.questions(M, G, [], ["light"])
    R = read(film / "out/line/gates/coversentence.json")
    ok("one checker names it, a second one too, then a judge: a fault for the planner. The other sentence has passed", R[one]["weight"] == 2 and R[one]["back"] == "plan" and "reads the picture aloud" in R[one]["say"] and R[P["teller"].key]["weight"] == 0 and not R[P["teller"].key]["open"], (R, asked))
    ok("and nobody has read more than that", [k for k, _ in asked] == ["coversentence", "coversentence", "claims"] and one in asked[1][1] and asked[2][1] == [one], asked)
    asked.clear()
    with contextlib.redirect_stdout(io.StringIO()):
        line.questions(Material(film), G, [], ["light"])
        line.orders(Material(film), line.table()[0], G)
    page = film / "out/line/orders/plan-1-stop.md"
    ok("a second round asks nothing again, and the planner's page has the sentence for the repair", not asked and page.exists() and "Take the sentence out, keep the shot as long as it is" in page.read_text(encoding="utf-8"), (asked, page.exists()))
    print("A film from elsewhere")

    own = work / "own"
    own.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=6", "-pix_fmt", "yuv420p", str(own / "film.mp4")], check=True)
    (own / "about.json").write_text(json.dumps({"movie": "film.mp4", "title": "Rain"}))
    (own / "shots.csv").write_text("shot,first,stop,scene,who,says,what\n1,0,48,a,tom,tom: Good evening.,a door\n2,48,96,a,tom,narrator: It rained for nine days.,rain on a window\n3,96,144,a,tom,narrator: It rained for nine days.|tom: Who is there?,the street\n")
    M = Material(own)
    P = M.pieces("narrated")
    ok("in the list of a film from elsewhere a text that runs on over a cut is one text", len(P) == 1 and P[0].shots == ["2", "3"] and P[0].about["near"] == ["1", "2", "3"], P)
    seen.clear()
    C.cards(M, P, work)
    ok("  and what one sees comes out of the film and its list", [(m, t) for m, t, p in seen[0][0] if p] == [("the shot before", 'A door. Tom says: "Good evening."'), ("shot 1", "Rain on a window."), ("shot 2", 'The street. Tom says: "Who is there?"')], seen)

    (own / "shots.csv").write_text("shot,first,stop,scene,who,says,what\n1,0,24,a,,narrator: The street was empty...,a street\n2,24,48,a,,narrator: ...and so was the shop.,\"\"\"...and so was the shop.\"\" A shop without anybody\"\n3,48,72,a,,narrator: While they danced...,a ball\n"
                                   "4,72,96,a,,,shoes\n5,96,120,a,,\"narrator: ...the house burned.\",smoke\n6,120,144,a,,narrator: ...as if nothing had happened.,morning\n")
    P = Material(own).pieces("narrated")
    ok("  and so is one that stands there in pieces, with three dots at the cut, also after a pause", [(p.shots, p.about["says"]) for p in P] == [(["1", "2"], "The street was empty ... and so was the shop."), (["3", "4", "5"], "While they danced ... the house burned."), (["6"], "...as if nothing had happened.")], [(p.shots, p.about["says"]) for p in P])
    seen.clear()
    C.cards(Material(own), P[:1], work)
    ok("  and what the list quotes of a piece is taken out too", seen[0][0][1][1] == "[...] A shop without anybody.", seen[0][0])

    T = C.planted(work)
    ok("the exam has as many needless sentences as good ones, and every card is a picture", sum(t == {"missing": [4]} for _, t in T) == sum(not t for _, t in T) == 10 and all(Path(c["file"]).stat().st_size > 1000 for c, _ in T), len(T))
finally:
    shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
