#!/usr/bin/env python3
"""Tests mode.py, highres.py and the clock of wait_turn.py on a small film with three shots: words, begin, plan, pair, judge, keep both ways, ties, locks, and the proof that the film was not touched. About a minute, calls no model.

  selftest_modes.py [KEEPDIR]
"""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import highres
import mode
import swarm
import wait_turn

bad = []


def check(name, ok, said=""):
    print(("ok    " if ok else "FAULT ") + name + ("" if ok else f"   {str(said)[:1500]}"), flush=True)
    if not ok:
        bad.append(name)


def ask(tool, *args):
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        code = tool.main([str(a) for a in args])
    return code, said.getvalue()


def change(f, **own):
    a = json.loads(f.read_text())
    a.update(own)
    f.write_text(json.dumps({k: v for k, v in a.items() if v is not None}))


def small(home):
    """Three shots of half a second. The person of shot 01 has a file of her own, 02 and 03 share one. A place is a link."""
    shutil.copytree(HERE / "test-film", home, ignore=shutil.ignore_patterns("out", "__pycache__", "film.json"))
    (home / "sounds" / "a.txt").write_text("a voice")
    for n in ("mira1", "mira2"):
        shutil.copy(home / "people" / "mira.py", home / "people" / f"{n}.py")
    (home.parent / "elsewhere").mkdir()
    shutil.move(home / "places" / "bakery.py", home.parent / "elsewhere" / "bakery.py")
    (home / "places" / "bakery.py").symlink_to(home.parent / "elsewhere" / "bakery.py")
    shot = lambda n, who: dict(shot=n, place="bakery", frames=12, camera=[1500, 900, 1900], people=[dict(who="mira", drawing=who, at=[1290, 846], blinks=False)], meant={k: "a test" for k in ("still", "same", "quick")})
    (home / "film.json").write_text(json.dumps(dict(title="Small", shots=[shot("01", "mira1"), shot("02", "mira2"), shot("03", "mira2")])))
    (home / "about.json").write_text(json.dumps(dict(title="Small")))
    for n in ("mira1", "mira2"):
        highres.call("night/night.py", "yes", home, n)


def redraw(home, name):
    """Another drawing: a large pale spot over the face."""
    f = home / "people" / f"{name}.py"
    t = f.read_text()
    f.write_text(t + '\n\n_before = draw\n\n\ndef draw(c, state):\n    _before(c, state)\n    wash(c, "-60,-60 60,-60 60,60 -60,60 z", "flour", 1.)\n')


def modes(d):
    f = d / "words"
    f.mkdir()
    (f / "about.json").write_text('{"title": "Words"}')
    code, t = ask(mode, f)
    check("a film without the word is normal", code == 0 and t.startswith("normal:") and "says no mode" in t, t)
    check("without the word it is printed as before", mode.wide(f, 1280) == 1280 and mode.wide(f, 3840) == 3840 and mode.critics(f) is None)
    code, t = ask(mode, f, "sketch")
    a = mode.about(f)
    check("sketch: the word, the swarm off, 960 wide, no critics", code == 0 and a["mode"] == "sketch" and a["checkers"]["level"] == "off" and mode.wide(f, 1920) == 960 and mode.critics(f / "x.mp4") == "off" and a["title"] == "Words", (t, a))
    check("the swarm hears the mode", swarm.settings(f, [])[0]["level"] == "off")
    code, t = ask(mode, f, "normal")
    check("back to normal: the swarm is light again, and critics.json decides", code == 0 and "was off" in t and swarm.settings(f, [])[0]["level"] == "light" and mode.critics(f) is None, t)
    before = (f / "about.json").read_text()
    code, t = ask(mode, f, "wild")
    check("an unknown mode is refused and the others are named", code == 2 and "sketch, normal, high-res" in t and (f / "about.json").read_text() == before, t)
    code, t = ask(mode, f, "high-res")
    check("high-res is never set in the film itself", code == 2 and "highres.py begin" in t and (f / "about.json").read_text() == before, t)
    change(f / "about.json", modes={"normal": {"wide": 1280, "critics": "small", "helpers": {"claude": {"model": "opus"}}}})
    w, t, _ = mode.of(f)
    check("the film's own modes win, field by field", (t["wide"], t["critics"], t["helpers"]["claude"]["model"], t["helpers"]["claude"]["effort"], t["swarm"]) == (1280, "small", "opus", "high", "light") and mode.critics(f) == "small", t)
    for own, word in ({"normal": {"swam": "off"}}, "swam"), ({"normal": {"swarm": "much"}}, "the swarm is one of"), ({"normal": {"wide": 961}}, "even number"):
        change(f / "about.json", modes=own)
        code, t = ask(mode, f)
        check(f"a slip in modes is refused: {word}", code == 2 and word in t, t)
    check("a folder that is no film is refused", ask(mode, d / "nothing")[0] == 2)


def clock(d):
    name, now = f"selftest-{os.getpid()}", time.time()
    say = [wait_turn.clock(name, now + 60 * m) for m in (0, 9, 11, 26, 41, 46)]
    check("the clock says what should be finished by now", all(w in s for w, s in zip(("0 of 45", "grey test", "key drawings", "looked at", "FINISH", "TIME IS UP"), say)), say)
    check("a clock that nobody used for three hours starts anew", ": 0 of 45" in wait_turn.clock(name, now + 60 * 46 + 4 * 3600))
    r = subprocess.run([sys.executable, "-B", str(HERE / "wait_turn.py"), f"--job={name}", sys.executable, "-c", "print('done'); raise SystemExit(3)"], capture_output=True, text=True)
    check("the program runs, its exit code comes back, and the clock is said", r.returncode == 3 and "done" in r.stdout and f"[clock of {name}:" in r.stderr, (r.returncode, r.stdout, r.stderr))
    r = subprocess.run([sys.executable, "-B", str(HERE / "wait_turn.py"), sys.executable, "-c", "print('done')"], capture_output=True, text=True)
    check("without a job there is no clock", r.returncode == 0 and "clock" not in r.stdout + r.stderr, r.stderr)
    if shutil.which("nice"):
        r = subprocess.run(["nice", "-n", "20", sys.executable, "-B", str(HERE / "wait_turn.py"), sys.executable, "-c", "print('done')"], capture_output=True, text=True)
        check("somebody who has the lowest priority already gets a turn too", r.returncode == 0 and "done" in r.stdout, r.stderr[-300:])
    for f in (HERE / "stage" / ".clocks", Path(tempfile.gettempdir()) / "cel-clocks"):
        (f / f"clock-{name}").unlink(missing_ok=True)


def answer(high, name, wanted):
    """The letter that means this version, which only the test may look up."""
    A = json.loads((high / "highres.json").read_text())["shots"][name]["A"]
    return "A" if A == wanted else "B"


def second_pass(d):
    film, high = d / "small", d / "small-high"
    small(film)
    code, t = ask(highres, "begin", film)
    check("a film that nobody approved is refused, and it says what is missing", code == 2 and '"approved"' in t and not high.exists(), t)
    change(film / "about.json", approved="23 December, by the client", mode="normal")
    (film / "out" / "swarm").mkdir(parents=True)
    faults = film / "out" / "swarm" / "faults.csv"
    faults.write_text("state,picture,person,side,checkers,signs,also\nFAULT,03_004,mira,left,2,hand: six fingers,\n")
    code, t = ask(highres, "begin", film)
    check("a film with an open fault is refused", code == 2 and "1 arms, hands or necks are FAULT" in t and "approved\"" not in t and not high.exists(), t)
    faults.write_text(faults.read_text().replace("FAULT,", "look,"))
    own = film / ".venv" / "bin" / "python"
    own.parent.mkdir(parents=True)
    own.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    own.chmod(0o755)
    code, t = ask(highres, "begin", film)
    check("begin copies the film and sets the mode", code == 0 and mode.of(high)[0] == "high-res" and mode.about(high)["checkers"]["level"] == "full" and mode.of(film)[0] == "normal", t)
    if code:
        return
    p = high / "places" / "bakery.py"
    check("a link became a real file, and nothing in the copy is a link", p.is_file() and not any(q.is_symlink() for q in high.rglob("*")) and p.read_bytes() == (film / "places" / "bakery.py").read_bytes())
    r = subprocess.run([str(high / ".venv" / "bin" / "python"), "-c", "import numpy, skia; print('here')"], capture_output=True, text=True)
    check("the packages are not copied, but the copy finds them", r.stdout == "here\n" and [q.name for q in (high / ".venv").rglob("*") if q.is_file()] == ["python"], r.stderr)
    check("nothing shares its content with the film", all(not (high / n).samefile(q) for n, q in highres.walk(film)))
    check("an existing copy is never written over", ask(highres, "begin", film)[0] == 2)

    code, t = ask(highres, "plan", high)
    order = [x.split()[0] for x in t.splitlines() if x[:2] in ("01", "02", "03")]
    check("plan: all shots, the one with a named hand first, with time and tokens, and how sure that is", code == 0 and order[0] == "03" and sorted(order) == ["01", "02", "03"] and "148,000" in t and "ONE shot" in t, t)
    code, t = ask(highres, "plan", high, "google")
    check("plan for a model that nobody measured says so and names no price", code == 1 and "nobody has measured" in t and "tokens" not in t, t)

    code, t = ask(highres, "pair", high, "01")
    check("pair of an untouched shot: nothing to judge", code == 0 and "nothing to judge" in t, t)
    code, t = ask(highres, "keep", high, "01", "new")
    check("keep new without a new drawing is refused", code == 2, t)
    redraw(high, "mira1")
    code, t = ask(highres, "keep", high, "01", "new")
    check("keep new without a judge is refused", code == 2 and "nobody has judged" in t, t)
    code, t = ask(highres, "pair", high, "01")
    box = high / "pairs" / "01-1"
    check("pair makes a clip, a sheet and a question, and does not say which is new", code == 0 and all((box / n).stat().st_size > 100 for n in ("pair.mp4", "sheet.jpg", "ask.md")) and not any(w in (box / "ask.md").read_text().lower() for w in ("old", "new ", "original")) and "A is" not in t, t)
    if code:
        return
    code, t = ask(highres, "judge", high, "01", "perhaps")
    check("another answer than A, B, equal is refused", code == 2, t)
    code, t = ask(highres, "judge", high, "01", answer(high, "01", "new"), "the hand")
    check("one answer for the new one", code == 0 and "1 for the new one" in t and t.strip().endswith("01 new"), t)
    ask(highres, "judge", high, "01", "equal")
    code, t = ask(highres, "keep", high, "01", "new")
    check("a tie keeps the old one", code == 2 and "a tie keeps the old one" in t, t)
    code, t = ask(highres, "report", high)
    check("report names the shot that nobody has decided", code == 1 and "NOBODY HAS DECIDED: 1   01" in t and "untouched" in t, t)
    ask(highres, "judge", high, "01", answer(high, "01", "new"), "the face")
    new = (high / "people" / "mira1.py").read_bytes()
    code, t = ask(highres, "keep", high, "01", "new")
    check("keep new: the new drawing stays, the old one lies in tried", code == 0 and (high / "people" / "mira1.py").read_bytes() == new and (high / "tried" / "01" / "old" / "people" / "mira1.py").read_bytes() == (film / "people" / "mira1.py").read_bytes(), t)

    redraw(high, "mira2")
    drawn = (high / "people" / "mira2.py").read_bytes()
    code, t = ask(highres, "keep", high, "02", "old")
    check("a drawing that two shots share is decided once", code == 2 and "02 03 old" in t and (high / "people" / "mira2.py").read_bytes() == drawn, t)
    code, t = ask(highres, "keep", high, "02", "03", "old")
    check("keep old: the old drawing is back, the new one lies in tried", code == 0 and (high / "people" / "mira2.py").read_bytes() == (film / "people" / "mira2.py").read_bytes() and (high / "tried" / "02+03" / "new" / "people" / "mira2.py").read_bytes() == drawn, t)
    code, t = ask(highres, "report", high)
    check("report: one replaced, two stayed, the film untouched, OK", code == 0 and "replaced: 1   01" in t and "the old one stays: 2   02, 03" in t and "OK the film itself is untouched" in t, t)

    f = high / "people" / "mira1.py"
    f.write_text(f.read_text() + "\n# drawn again\n")
    check("an old answer does not count for a drawing that was changed later", ask(highres, "report", high)[0] == 1 and "drawn again after" in ask(highres, "judge", high, "01", "A")[1])
    (high / "tried" / "01" / "old" / "people" / "mira1.py").write_bytes(new)
    code, t = ask(highres, "keep", high, "01", "old")
    check("a second try gets a folder of its own, nothing in tried is written over", code == 0 and (high / "tried" / "01-2" / "new" / "people" / "mira1.py").exists() and (high / "tried" / "01" / "old" / "people" / "mira1.py").read_bytes() == new, t)
    f = high / "people" / "mira1.py"
    f.write_text(f.read_text() + "\n# only a remark\n")
    code, t = ask(highres, "pair", high, "01")
    check("two versions that look the same need no judge: a tie", code == 0 and "look the same" in t and ask(highres, "keep", high, "01", "new")[0] == 2 and ask(highres, "keep", high, "01", "old")[0] == 0, t)

    keep = (high / "film.json").read_text()
    (high / "film.json").write_text(keep.replace('"frames": 12', '"frames": 14', 1))
    (high / "sounds" / "a.txt").write_text("another voice")
    code, t = ask(highres, "report", high)
    check("changed timing and sound are named: they are locked", code == 1 and "film.json differs from the film in shot 01" in t and "sounds/a.txt" in t, t)
    (high / "film.json").write_text(keep)
    shutil.copy(film / "sounds" / "a.txt", high / "sounds" / "a.txt")
    check("put back, everything is OK again", ask(highres, "report", high)[0] == 0)

    f = film / "people" / "timo.py"
    f.write_text(f.read_text() + "\n# somebody was here\n")
    (film / "extra.txt").write_text("new")
    code, t = ask(highres, "report", high)
    check("a changed film is said loudly, with the names", code == 1 and "THE FILM ITSELF HAS CHANGED since begin: 2 files" in t and "people/timo.py   has another content" in t and "extra.txt   is new" in t and "untouched" not in t, t)
    redraw(film, "mira1")
    code, t = ask(highres, "pair", high, "01")
    check("and nothing is compared with a changed drawing", code == 2 and "THE FILM ITSELF" in t and "mira1.py" in t, t)
    (film / "gone").symlink_to(film / "nowhere")
    check("a link that leads nowhere is refused", (lambda r: r[0] == 2 and "leads nowhere" in r[1])(ask(highres, "begin", film, d / "third")) and not (d / "third").exists())


def main():
    began = time.time()
    with tempfile.TemporaryDirectory() as t:
        d = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(t).resolve() / "films"
        d.mkdir(parents=True)
        modes(d)
        clock(d)
        second_pass(d)
    print(f"{len(bad)} FAULTS: {'; '.join(bad)}" if bad else f"ALL GOOD in {time.time() - began:.0f} seconds")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
