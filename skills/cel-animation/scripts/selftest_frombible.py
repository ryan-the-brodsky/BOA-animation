#!/usr/bin/env python3
"""The bible of a film is a step and no advice: does the order of a planner and of a drawer begin with it, is a plan refused that was made without it, and is a good one left alone? About ten seconds; the bible here is invented."""
if __name__ == "__main__":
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
import bible
import board
import line
from material import Material

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:700]}" if not yes else ""))


def quiet(f, *a):
    with contextlib.redirect_stdout(io.StringIO()) as h:
        code = f(*a)
    return code, h.getvalue()


BIBLE = """# Stops: the bible of a series
Why: "I want to see how people wait." Drawn, because a drawing can make an evening as long as it feels.
## Tones
- **Plain talk**: nothing but two people. No trick.
- **The long evening**: the light goes on wandering while nobody moves.
Never: a joke about the poor.
"""
GOOD = {"1-stop": {"tone": "Plain talk", "drawing": "nothing: two people tell each other the truth", "unlike": ""},
        "2-road": {"tone": "the long evening", "drawing": "one evening passes over her face in four drawings", "unlike": "no lamp any more, the sky fills the picture"}}
work = Path(tempfile.mkdtemp(prefix="frombible-")).resolve()
series, film = work / "series", work / "series" / "one"
shutil.copytree(HERE.parent / "assets" / "example-film", film, ignore=shutil.ignore_patterns("*.mp4", "strips"))
about = json.loads((film / "about.json").read_text())
first = json.loads((film / "boards" / "1-stop.json").read_text())


def plan(parts, home=film):
    for n in GOOD:
        b = {**first, **({bible.PART: parts[n]} if n in parts else {})}
        (home / "boards" / f"{n}.json").write_text(json.dumps(b))


def asked(home=film):
    """-> (is there such a gate, {scene: what it says})"""
    M = Material(home)
    G = line.wanted(M, line.table()[1], line.words([])[0])
    return "frombible" in G, {k: r["say"] for k, r in line.look(M, "frombible", line.table()[1]["frombible"])[1].items() if r["weight"] > 2} if "frombible" in G else {}


def page(station, unit, u, home=film):
    M = Material(home)
    S, G = line.table()
    return line.order(M, S, G, next(s for s in S if s["id"] == station), unit, u, [(3, "board", "1-stop", {"say": "something", "shots": ["101"]})], {})[0]


try:
    plan({})
    ok("a film without a bible: nobody asks, and no order speaks of it", asked() == (False, {}) and "bible of this film" not in page("plan", "scene", "1-stop"))
    code, said = quiet(line.worth_, [film])
    ok("  and the accounts of a film without a bible know no such gate", code == 0 and "frombible" not in said, said)
    ok("  also when somebody answers all hints of a gate at once, and the whole table is gone through", line.look(Material(film), "frombible", line.table()[1]["frombible"])[1]["1-stop"]["weight"] == 0)
    (series / "BIBLE.md").write_text(BIBLE)
    (series / "line.json").write_text(json.dumps({"about": {"bible": "BIBLE.md"}}))
    there, R = asked()
    ok("named once above the films: a plan without its part is refused, scene by scene", there and set(R) == set(GOOD) and all("is missing" in x and str(series / "BIBLE.md") in x and "tone, drawing, unlike" in x for x in R.values()), R)
    code, said = quiet(line.main, ["gate", str(film), "station=plan", "only=frombible"])
    ok("the gate that the planner has to pass says so", code == 1 and said.count("FAULT frombible") == 2, said)
    quiet(line.main, ["orders", str(film)])
    O = {f.stem: f.read_text() for f in (film / "out/line/orders").glob("plan-*.md")}
    head = lambda t: [x for x in t.splitlines() if x.startswith("## ")][0]
    ok("the planner's order begins with the bible: which file, and what the plan has to say", set(O) == {"plan-1-stop", "plan-2-road"} and all(head(t) == "## First of all: the bible of this film" and f"Read {series / 'BIBLE.md'} from beginning to end" in t and '"from the bible": {"tone"' in t for t in O.values()), list(O.values())[:1])
    plan(GOOD)
    ok("a plan with it passes: nothing to do is an answer too, if it says why", asked() == (True, {}), asked())
    t = page("motion", "shot", "101")
    ok("the drawer's order begins with it as well, and says what the plan has taken out of it", head(t) == "## First of all: the bible of this film" and '- Scene "1-stop", Plain talk: nothing: two people tell each other the truth.' in t and "Say it in the plan" not in t, t[:900])
    ok("one page for all faults of a kind says it for each storyboard, not for one that is called like the gate", "boards/SCENE.json" in page("plan", "kind", "board") and "boards/board.json" not in page("plan", "kind", "board"), page("plan", "kind", "board")[:900])
    ok("whoever makes the sound is not sent there", "bible of this film" not in page("sound", "scene", "1-stop"))

    print("Planted faults, one at a time")
    change = lambda n, **v: {**GOOD, n: {**GOOD[n], **v}}
    for what, parts, scene, word in (("a scene without its part", {"1-stop": GOOD["1-stop"]}, "2-road", "is missing"), ("a tone that the bible does not know", change("2-road", tone="slapstick"), "2-road", 'the bible knows no tone "slapstick"'),
                                     ("no tone at all", change("2-road", tone=""), "2-road", "it has no tone"), ("nothing that only drawing can do, and no reason", change("2-road", drawing="nothing"), "2-road", "that a camera could not"),
                                     ("the answer of the scene before, copied", change("2-road", drawing=GOOD["1-stop"]["drawing"]), "2-road", "word for word"), ("another tone, and nobody says what looks different", change("2-road", unlike=""), "2-road", "nobody says what looks different"),
                                     ("an essay", change("2-road", unlike="light " * 60), "2-road", "or nobody reads it")):
        plan(parts)
        R = asked()[1]
        ok(what, word in R.get(scene, "") and (set(R) == {scene} or what.startswith("the answer")), R)
    plan(change("2-road", tone="plain talk", unlike=""))
    ok("two neighbours with one tone need no word about it", asked()[1] == {}, asked())
    plan(GOOD)
    asked()
    (series / "BIBLE.md").write_text(BIBLE.replace("The long evening", "Dusk"))
    ok("the bible changes a tone: the plan is asked again", "knows no tone" in asked()[1].get("2-road", ""), asked())
    (series / "BIBLE.md").unlink()
    ok("a bible that is not where it was said to be is no excuse", all("is not there" in x for x in asked()[1].values()) and len(asked()[1]) == 2, asked())
    (series / "bible").mkdir()
    (series / "bible" / "film.md").write_text(BIBLE)
    (series / "line.json").write_text(json.dumps({"about": {"bible": "bible"}}))
    ok("a folder of cards counts by its film.md, and the client's wishes in it reach every film below", asked() == (True, {}) and str(series / "bible" / "film.md") in page("plan", "scene", "1-stop") and "I want to see how people wait" in page("plan", "scene", "1-stop"), asked())
    (film / "about.json").write_text(json.dumps({**about, "bible": "no, this one was finished before there was a bible"}))
    ok("the film's own word goes first", asked() == (False, {}))
    (film / "about.json").write_text(json.dumps(about))

    print("The storyboard, the film with a machine of its own, the start command")
    (film / "boards" / "2-road.json").unlink()
    code, said = quiet(board.film, film)
    ok("the storyboard has a field for it, and the film machine never sees it", code == 0 and bible.PART not in (film / "film.json").read_text(), said[-500:])
    before = [p.print for p in Material(film).pieces("scene")]
    (film / "boards" / "1-stop.json").write_text(json.dumps({**first, bible.PART: {**GOOD["1-stop"], "drawing": "she grows as small as the road is long"}}))
    ok("a better answer costs nothing: no table is old, no question about the scene is asked again", not board.outdated(film) and [p.print for p in Material(film).pieces("scene")] == before, board.outdated(film))
    quiet(board.new, "3-end", film)
    b = json.loads((film / "boards" / "3-end.json").read_text())
    ok("an empty storyboard has the three empty answers in it", b[bible.PART] == {"tone": "", "drawing": "", "unlike": ""} and "3-end" in asked()[1], b)

    own = series / "own"
    own.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=24:d=4", "-pix_fmt", "yuv420p", str(own / "film.mp4")], check=True)
    (own / "shots.csv").write_text("shot,first,stop,scene\n1,0,48,1\n2,48,96,2\n")
    (own / "about.json").write_text(json.dumps({"movie": "film.mp4"}))
    ok("of a file nobody has planned anything here: no gate", asked(own) == (False, {}))
    (own / "register").mkdir()
    M = Material(own)
    R = line.look(M, "frombible", line.table()[1]["frombible"])[1]
    ok("a film with a machine of its own that does not say where its plan stands has not passed", asked(own)[0] and len(R) == 2 and all('"plan"' in str(r.get("open")) for r in R.values()), R)
    (own / "about.json").write_text(json.dumps({"movie": "film.mp4", "plan": "script.md"}))
    table = "# A script\n\n## From the bible\n\n| Scene | Tone | What drawing does here | Unlike the scene before |\n|---|---|---|---|\n| 1 | Plain talk | nothing: they tell each other the truth | |\n"
    (own / "script.md").write_text(table + "\n## Scene 1\n| 2 | Plain talk | this row belongs to another table | |\n")
    there, R = asked(own)
    ok("its plan is a page that about.json names, with one row for each scene", there and set(R) == {"2"} and "## From the bible" in R["2"], R)
    (own / "script.md").write_text(table + "| 2 | the long evening | the sky goes round once while he waits | the ground is gone |\n\n## Scene 1\n")
    ok("  and with all rows it passes", asked(own) == (True, {}), asked(own))
    (own / "shots.csv").write_text("shot,first,stop,scene\n1,0,48,1-the-door\n2,48,96,2-the-hall\n")
    for a, b in ("1", "2"), ("1-the-door", "2-the-hall"), ("Scene 1", "2 The hall"):
        (own / "script.md").write_text((table + "| 2 | the long evening | the sky goes round once while he waits | the ground is gone |\n").replace("| 1 |", f"| {a} |").replace("| 2 |", f"| {b} |"))
        ok(f"  a scene is called there by its name or its number: {a}, {b}", asked(own) == (True, {}), asked(own))
    (own / "script.md").unlink()
    ok("  and without the page nothing has been said", set(asked(own)[1]) == {"1-the-door", "2-the-hall"}, asked(own))

    start = lambda folder: subprocess.run([sys.executable, "-B", str(HERE / "start.py"), "film", str(folder), "New"], capture_output=True, text=True).stdout
    alone, again = start(work / "others" / "a"), start(work / "others" / "b")
    ok("no bible: the start command says once what one would answer, and is quiet with the next film", all(q in alone for q in bible.QUESTIONS) and "no bible" not in again, (alone, again))
    T = start(series / "two")
    ok("there is one: it is named at once", f"Its bible: {series / 'bible' / 'film.md'}" in T and not any(q in T for q in bible.QUESTIONS), T)
finally:
    shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
