#!/usr/bin/env python3
"""Tests the print and the join of a film (night/press.py) on four short shots out of the example film, and plants what went wrong in real nights: an old take, half a strip, a strip that is
one picture too short, a missing shot, a full disk, a program that the system ends, two programs at once.

  selftest_press.py [--keep FOLDER]     under two minutes on a crowded laptop, under 500 MB. Needs numpy, skia-python, opencv and ffmpeg. It works on a copy. --keep leaves the small film there"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import gzip
import io
import json
import os
import pickle
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parent / "assets" / "example-film"
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from night import press                                        # nothing heavy is loaded with it

WIDE = 320
bad, largest = [], [0]


def ok(what, good, got=""):
    print(f"  {'ok  ' if good else 'BAD '} {what}" + ("" if good else f": {str(got)[:700]}"), flush=True)
    if not good:
        bad.append(what)


POSTER = '''"""A photograph on the wall. Nobody tells the machine about the file."""
from pathlib import Path
import skia as sk
HEADS = 2


def draw(c, state):
    c.save()
    c.translate(-200, -300)
    c.scale(5, 5)
    c.drawImage(sk.Image.open(str(Path(__file__).parents[1] / "photos" / "wall.png")), 0, 0)
    c.restore()
'''
BALL = '''import skia as sk
HEADS = 1


def draw(c, state):
    c.drawCircle(0, -60, 60, sk.Paint(Color=0xffc04030, AntiAlias=True))
'''


def small_film(home):
    """Ben waits for the bus, four times."""
    for kind, names in (("takes", ["ben-waits.json.gz"]), ("cast", ["ben.json"]), ("places", [p.name for p in (EXAMPLE / "places").glob("stop_wide.*")])):
        (home / kind).mkdir(parents=True)
        for n in names:
            shutil.copy(EXAMPLE / kind / n, home / kind / n)
    for kind in ("things", "photos"):
        (home / kind).mkdir()
    (home / "things" / "poster.py").write_text(POSTER)
    (home / "things" / "ball.py").write_text(BALL)
    photo(home, 90)
    ben = dict(who="ben", take="ben-waits", stands=[2633, 1905], posture="stands")
    row = lambda name, n, **more: dict(shot=name, place="stop_wide", frames=n, camera=[1920, 1078, 3780], people=[ben], **more)
    ball = dict(thing="ball", at=[1300, 1905])
    table = dict(title="Ben waits", rooms=dict(stop_wide="street night"), shots=[
        row("1", 10, things=[ball]), row("2", 9, things=[dict(thing="poster", at=[900, 1400]), ball]), row("3", 12, says=[dict(who="ben", says="No.", at=2)]), row("4", 8, things=[ball])])
    write(home, table)
    return table


def photo(home, grey):
    import cv2
    import numpy as np
    cv2.imwrite(str(home / "photos" / "wall.png"), np.full((60, 80, 3), grey, "u1"))


def write(home, table):
    (home / "film.json").write_text(json.dumps(table), encoding="utf-8")


# -------------------------------------------------------------------- the real thing
def two_at_once(home, table):
    """The same command in two windows."""
    cmd = [sys.executable, "-B", str(HERE / "night" / "night.py"), "print", str(home), "--wide", str(WIDE), "--room", "0", "--memory", "0"]
    both = [subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in range(2)]
    said = [p.communicate()[0] for p in both]
    lines = [r for t in said for r in t.splitlines() if "printed in" in r]
    ok("two programs at once: both end well, and each shot was painted once", [p.returncode for p in both] == [0, 0] and sorted(r.split()[0] for r in lines) == list("1234"), said)
    ok("each says why it painted", all("(never printed)" in r for r in lines), lines)
    ok("and the film is joined, as long as the storyboards", any("39 pictures as in the storyboards" in t for t in said) and press.packed(home / "out" / f"ben-waits_{WIDE}.mp4")["n"] == 39, said)
    ok("all three cuts lie on a sheet beside it, and somebody is asked to look", all("3 cuts, the last picture of a shot beside the first of the next. What was left behind?" in t for t in said if "OK " in t) and (home / "out" / f"ben-waits_{WIDE}-cuts.jpg").exists(), said)
    ok("nothing is left behind", not [p.name for p in (home / "out").rglob("*part*")], list((home / "out").rglob("*part*")))
    for t in said:
        largest[0] = max([largest[0], *(int(r.split()[-2]) for r in t.splitlines() if "programs held" in r)])


def reasons(home, table):
    """What is old, and why. In this program, for nothing is painted here."""
    from night import film
    strips = home / "out" / "strips"

    def why(table=table):
        F = film.Film(home, table)
        return {s.name: q for s in F.shots if (q := F.why(s, WIDE))}

    @contextlib.contextmanager
    def other(file, change):
        """The file is another one for a moment. Its time comes back too."""
        before, s = file.read_bytes(), file.stat()
        change(file)
        try:
            yield
        finally:
            file.write_bytes(before)
            os.utime(file, ns=(s.st_atime_ns, s.st_mtime_ns))
    ok("nothing is old after the print", why() == {}, why())
    t = json.loads(json.dumps(table))
    t["shots"][0].update(sounds=[dict(sound="bell", at=3)], note="Another note.", meant=dict(quick="a test"))
    ok("a new noise and a new note print nothing", why(t) == {}, why(t))
    t = json.loads(json.dumps(table))
    t["shots"][1]["camera"], t["shots"][2]["says"][0]["says"] = [1900, 1078, 3780], "Yes."
    ok("another camera, another line: only these two, and it says what", why(t) == {"2": "its row: camera", "3": "a line of ben"}, why(t))

    def take(file):
        v = json.loads(gzip.decompress(file.read_bytes()))
        v["note"] = "drawn once more"
        file.write_bytes(gzip.compress(json.dumps(v).encode()))
    with other(home / "takes" / "ben-waits.json.gz", take):
        ok("an old take", why() == {k: "takes/ben-waits.json.gz" for k in "1234"}, why())
    with other(home / "things" / "poster.py", lambda f: f.write_text(POSTER + "# another line\n")):
        ok("an old thing: only the shot where it is seen", why() == {"2": "things/poster.py"}, why())
    with other(home / "photos" / "wall.png", lambda f: photo(home, 200)):
        ok("a photograph that a thing loads without telling anybody", why() == {"2": "photos/wall.png"}, why())
    with other(strips / f"3_{WIDE}.mp4", lambda f: f.write_bytes(f.read_bytes()[:-1500])):
        ok("a half written strip", why() == {"3": "it cannot be read"}, why())
        refuses(home, "a join does not take it", "the strip of 3 cannot be read")
    with other(strips / f"2_{WIDE}.mp4", lambda f: shorter(f, 8)):
        ok("a strip that is one picture too short", why() == {"2": "it has 8 of 9 pictures"}, why())
        refuses(home, "a join does not take it", "the strip of 2 has 8 pictures and not 9")
    with other(strips / f"4_{WIDE}.txt", lambda f: f.unlink()):
        ok("a print that was interrupted", why() == {"4": "its print was not finished"}, why())
    ok("and everything is right again", why() == {}, why())
    F = film.Film(home)
    asked = dict(what="print", home=str(home), out=str(home / "out"), shot="2", wide=WIDE, again=True)
    os.environ["STAGE_TURN"] = "a test"                        # it has a place, so it does not stand in the queue
    got = press._one(asked, F.sources(F.shot("2"))[0].stat().st_mtime - 1e6, lambda **v: None)
    ok("a program that is older than a file of the shot does not paint it", got["did"] == "again" and "things/poster.py" in got["why"], got)


def shorter(file, n):
    part = file.with_name("short.mp4")
    subprocess.run([press_tool(), "-y", "-v", "error", "-i", str(file), "-c", "copy", "-frames:v", str(n), str(part)], check=True, stdin=subprocess.DEVNULL)
    part.replace(file)


def press_tool():
    from night.sound import tool
    return tool("ffmpeg")


def refuses(home, what, words, **more):
    """The join says no in these words, and the film of before is still there."""
    from night import film
    F, old = film.Film(home), home / "out" / f"ben-waits_{WIDE}.mp4"
    before = old.read_bytes()
    try:
        said = f"it was joined: {F.join(WIDE, **more)}"
    except film.Wrong as e:
        said = str(e)
    ok(f"{what}, and the film of before stays", words in said and old.read_bytes() == before and not list(old.parent.glob("*part*")), said)


def joins(home, table):
    from night import film, sound
    strips, wav = home / "out" / "strips", home / "own.wav"
    lost = strips / f"3_{WIDE}.mp4"
    lost.rename(strips / "elsewhere")
    refuses(home, "a missing shot", f"not printed in {WIDE}: 3")
    (strips / "elsewhere").rename(lost)
    s, before = lost.stat(), lost.read_bytes()
    subprocess.run([press_tool(), "-y", "-v", "error", "-i", str(lost), "-c:v", "libx264", "-refs", "1", "-profile:v", "baseline", "-video_track_timescale", "24000", str(strips / "other.mp4")], check=True, stdin=subprocess.DEVNULL)
    (strips / "other.mp4").replace(lost)
    refuses(home, "a strip that is packed in another way", "the strip of 3 is packed in another way")
    lost.write_bytes(before)
    os.utime(lost, ns=(s.st_atime_ns, s.st_mtime_ns))
    import numpy as np
    sound.write(wav, np.zeros((round(39 / 24 * sound.RATE) - 4000, 2)))
    refuses(home, "a sound of your own that is two pictures too short", "too short", own=wav)
    t = json.loads(json.dumps(table))
    t["shots"][0]["camera"] = [1900, 1078, 3780]
    write(home, t)
    refuses(home, "the final film takes no old strip", "shot 1 is an old strip: its row: camera", final=True)
    t["shots"][0]["people"] = [dict(who="ben", take="ben-runs", stands=[2633, 1905], posture="stands")]
    write(home, t)
    refuses(home, "and no grey stand-in", "shot 1: ben-runs is not drawn", final=True)
    write(home, table)
    sound.write(wav, np.zeros((round(39 / 24 * sound.RATE), 2)))
    F = film.Film(home)
    got = press.packed(F.join(WIDE, own=wav, final=True))
    ok("a sound of the right length: 39 pictures, and picture and sound end together", got["n"] == 39 and abs(got["sound"] - got["seconds"]) < 1 / 24, got)
    whole, shots = home / "out" / f"ben-waits_{WIDE}.mp4", F.joined["shots"]
    old = whole.with_name(f"{whole.stem}-cuts-2.jpg")
    old.write_bytes(b"from a longer film")
    said = press.cuts(whole, shots)
    ok("the sheet of the cuts shows the last picture and the first one, and an old sheet goes", at_the_cuts(home, shots) and not old.exists(), said)
    ok("the four shots have the same picture: it asks at every cut, with the names of the shots", all(any(f"shot {a} to {b}: is it a cut at all" in q for q in said) for a, b in ("12", "23", "34")), said)
    press.cuts(whole, [(n, a - (a > 0), b - (b < 39)) for n, a, b in shots])
    ok("planted: a sheet that is one picture early is not taken for right", not at_the_cuts(home, shots))
    ok("a film that cannot be read: it says so and stops nothing", "could not be made" in press.cuts(home / "film.json", shots)[0])


def at_the_cuts(home, shots):
    """Is every picture on the sheet of the cuts nearer to the strip it should come from than to its neighbour?"""
    import cv2
    import numpy as np

    import filmcheck
    sheet = cv2.imread(str(home / "out" / f"ben-waits_{WIDE}-cuts.jpg")).astype(int)
    strip = lambda name, f: filmcheck.Source(str(home / "out" / "strips" / f"{name}_{WIDE}.mp4")).grab([f], 300)[f][30:].astype(int)      # without the words in the corner
    apart = lambda x, y: cv2.blur(np.abs(x[:y.shape[0]] - y).max(2).astype(np.float32), (5, 5)).max()
    good = []
    for i, ((a, first, stop), (b, _, _)) in enumerate(zip(shots, shots[1:])):
        last, new = strip(a, stop - first - 1), strip(b, 0)
        left, right = (sheet[30:, 616 * i + x:616 * i + x + 300] for x in (0, 302))
        good.append(apart(left, last) < .6 * apart(left, new) and apart(right, new) < .6 * apart(right, last))
    return all(good)


def asks(home, table):
    """The checks shot by shot, each in a program of its own, find what they find in one program."""
    from night import checks, film
    table["shots"][2]["people"][0] = {**table["shots"][2]["people"][0], "stands": [2300, 1905]}      # he jumps at the cut, and the ball is gone: both need to know what the shot before has shown
    write(home, table)
    keep, press.KEEP = press.KEEP, 1
    try:
        got = [tuple(q) for _, (v, _) in press.through(home, "check", ["2", "3"])[1] for q in v]
    finally:
        press.KEEP = keep
    found = [(q.shot, q.frame, q.kind, q.text) for q in checks.check(film.Film(home), {"2", "3"})[0]]
    ok("a check in three programs finds what one program finds, also at the cuts", {"jumps", "gone"} <= {q[2] for q in got if q[0] == "3"} and sorted(got) == sorted(q for q in found if q in got) and len(found) - len(got) <= 1, (got, found))


# -------------------------------------------------------------------- the part that waits and counts, with programs that only pretend to paint
PRETENDS = '''
import os, pickle, signal, sys, threading, time
threading.Thread(target=lambda: (os.read(0, 1), os._exit(4)), daemon=True).start()
sys.path.insert(0, sys.argv[2])
from night import press
from pathlib import Path
job = pickle.loads(Path(sys.argv[1]).read_bytes())
file, name = Path(sys.argv[1] + ".answer"), job["shot"]
seen = Path(job["out"]) / f"tries_{name}"
seen.write_text(seen.read_text() + "x" if seen.exists() else "x")
how = job["home"] and (Path(job["home"]) / "plan").read_text()
if "queue" in how and sys.argv[3] == "False":
    time.sleep(60)
mine = press.claim(Path(job["out"]) / "strips" / f"{name}_{job['wide']}.mp4")
file.write_bytes(pickle.dumps(dict(did="began")))
time.sleep(.15)
if f"killed {name}" in how and len(seen.read_text()) == 1:
    os.kill(os.getpid(), signal.SIGKILL)
did = "again" if f"saved {name}" in how else "failed" if f"wrong {name}" in how or f"full {name}" in how and len(seen.read_text()) == 1 else "printed"
with open(Path(job["out"]) / "order", "a") as f: f.write(name)
file.write_bytes(pickle.dumps(dict(did=did, why="things/cup.py", wrong="no such drawing", way="", held=1)))
'''


def waits_and_counts(home, table):
    whys = {"1": "its row: camera", "2": press.NEVER, "3": "things/cup.py", "4": press.NEVER}
    real = press._begin, press.through, press.free_disk, press.free_memory
    press.through = lambda home, what, names, wide, out: (WIDE, [(k, dict(n=10, why=q, lacks=[])) for k, q in whys.items()])
    free = [9e9]

    def begin(desk, job, place=True):
        file = Path(desk) / f"{time.monotonic_ns()}"
        file.write_bytes(pickle.dumps(job))
        return subprocess.Popen([sys.executable, "-B", "-c", PRETENDS, str(file), str(HERE), str(place)], stdin=subprocess.PIPE, start_new_session=True), Path(f"{file}.answer")

    done = home / "pretended" / "order"                        # the names of the shots, one letter each, as they are finished

    def then(what, letters):
        """Does something as soon as these shots are finished."""
        def wait():
            while not (done.exists() and set(letters) <= set(done.read_text())):
                time.sleep(.02)
            what()
        q = threading.Thread(target=wait)
        q.start()
        return q

    def go(plan="", first=lambda: None, **more):
        """-> (what print_shots answers, what it said, the shots in the order in which they were finished)"""
        out = home / "pretended"
        shutil.rmtree(out, ignore_errors=True)
        (out / "strips").mkdir(parents=True)
        (home / "plan").write_text(plan)
        said, helper = io.StringIO(), first()
        with contextlib.redirect_stdout(said):
            got = press.print_shots(home, out=out, **more)
        if helper:
            helper.join()
        return got, said.getvalue(), done.read_text() if done.exists() else ""
    press._begin, press.free_disk, press.free_memory = begin, lambda folder: free.pop(0) if len(free) > 1 else free[0], lambda: 9e9
    try:
        got, said, order = go()
        ok("what was never printed comes first, the rest in the order of the film", order == "2413" and got["left"] == [] and "4 of 4 shots are old" in said, (order, said))
        free[:] = [.2e9]
        got, said, order = go(patience=0)
        ok("a full disk: nothing begins, and it says how much is free", order == "" and "0.2 GB of the disk" in (got["stopped"] or "") and len(got["left"]) == 4, (got, said))
        free[:] = [.2e9, .2e9, 9e9]
        got, said, order = go()
        ok("there is room again: it goes on by itself", order == "2413" and got["stopped"] is None and "it waits: 0.2 GB" in said, said)
        press.free_memory = lambda: .3e9
        got, said, order = go(patience=0)
        ok("too little memory: the same", order == "" and "0.3 GB of memory" in (got["stopped"] or ""), got)
        press.free_memory = lambda: 9e9
        got, said, order = go("killed 2, wrong 4", hands=2)
        ok("the system ends a program: once more, with one hand less. A drawing that cannot be painted stops no other shot", sorted(order) == list("1234") and got["left"] == ["4"] == list(got["failed"]) and "the system has ended" in said, (got, said))
        free[:] = [9e9, 9e9, .2e9, .2e9, 9e9]
        got, said, order = go("full 4")
        ok("the disk runs full while a shot is painted: it waits, and paints that shot once more", order == "24413" and got["left"] == [] and "the disk ran full" in said and "it waits" in said, (got, said, order))
        got, said, order = go("saved 3")
        ok("a file that is saved again and again: three times, then it says so", order.count("3") == press.TIMES and "3" in got["failed"] and "things/cup.py" in got["failed"]["3"], (order, said))
        got, said, order = go("queue", hands=3)
        ok("two hands stand in the queue for ever: the first one does their work", sorted(order) == list("1234") and got["left"] == [], (got, said))

        def others():
            c = press.claim(done.parent / "strips" / f"3_{WIDE}.mp4")
            return then(lambda: (time.sleep(1), c.close()), "124")
        got, said, order = go(first=others)
        ok("another program is at a shot: this one waits for it, and nobody paints it twice at a time", order == "2413" and "another program is at it" in said, (order, said))
        got, said, order = go(first=lambda: then(lambda: os.kill(os.getpid(), signal.SIGTERM), "2"))
        ok("a wish to stop: the shot at work is finished, no other begins", 0 < len(order) < 4 and got["stopped"] == "you have stopped it" and len(got["printed"]) == len(order), (got, order))
    finally:
        press._begin, press.through, press.free_disk, press.free_memory = real
    strip = home / "pretended" / "strips" / "x.mp4"
    p = subprocess.Popen([sys.executable, "-B", "-c", f"import sys, time; sys.path.insert(0, {str(HERE)!r})\nfrom night import press; from pathlib import Path\nc = press.claim(Path({str(strip)!r})); print(1, flush=True); time.sleep(60)"], stdout=subprocess.PIPE)
    p.stdout.readline()
    held = press.claim(strip) is None
    p.kill()
    p.wait()
    ok("a claim ends with its program, also when that is killed", held and press.claim(strip) is not None)


def whats_new(home, table):
    """After a print: what looks different from the film before, the old one above and the new one below. Strips of one colour are enough."""
    import types
    import numpy as np
    from night import sound, whatsnew
    out = home / "new"
    (out / "strips").mkdir(parents=True)
    ff = lambda *a: subprocess.run([sound.tool("ffmpeg"), "-y", "-v", "error", *map(str, a)], check=True)
    strip = lambda s, wide=320: out / "strips" / f"{s.name}_{wide}.mp4"
    paint = lambda s, colour, n: ff("-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=24", "-frames:v", n, "-pix_fmt", "yuv420p", strip(s))
    S = [types.SimpleNamespace(name=n, start=a) for n, a in (("1", 0), ("2", 14), ("3", 24))]
    for s, colour, n in zip(S, ("red", "blue", "green"), (12, 10, 8)):
        paint(s, colour, n)
    F = types.SimpleNamespace(out=out, shots=S, strip=strip, fps=24, w=1920, h=1080)
    movie = out / "film.mp4"
    ff("-f", "lavfi", "-i", "color=c=black:s=320x180:r=24", "-f", "lavfi", "-i", "anullsrc", "-t", 2, movie)
    first = whatsnew.make(F, movie, 320)
    for s, colour, n in ((S[0], "white", 20), (S[0], "yellow", 14), (S[1], "blue", 10)):      # shot 1 is printed twice before anybody sees the film
        whatsnew.keep(strip(s))
        strip(s).unlink()                                      # a new file, as the press puts it there: the old one lives on in "before"
        paint(s, colour, n)
    said = whatsnew.make(F, movie, 320)
    r = subprocess.run([sound.tool("ffmpeg"), "-v", "error", "-i", str(out / "whats-new.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    q = np.frombuffer(r, np.uint8).reshape(-1, 1080, 960, 3) if r else np.zeros((0, 1080, 960, 3))
    ok("the first print has nothing to compare with", first == "")
    ok("after a print: the shot that looks different and no other, the old one above, the new one below", "before: 1. " in said and len(q) == 14 and q[0, 300, 480, 0] > 200 > 90 > q[0, 300, 480, 1] and min(q[0, 840, 480, :2]) > 200 > 90 > q[0, 840, 480, 2], (said, len(q), len(q) and (q[0, 300, 480], q[0, 840, 480])))
    ok("  and the next print is compared with this one", not (out / "before").exists())
    look = lambda: np.frombuffer(subprocess.run([sound.tool("ffmpeg"), "-v", "error", "-i", str(out / "whats-new.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout, np.uint8).reshape(-1, 1080, 960, 3)
    plan = lambda name, start, n, note: types.SimpleNamespace(name=name, start=start, n=n, row={"place": "bar", "note": note})
    F.shots = [plan("1", 0, 24, "A. he waits"), plan("2", 24, 20, "B. she comes"), plan("3", 44, 12, "A. they talk")]
    for s, colour in zip(F.shots, ("red", "blue", "green")):
        paint(s, colour, s.n)
    ff("-f", "lavfi", "-i", "color=c=black:s=320x180:r=24", "-f", "lavfi", "-i", "sine=440", "-t", 3, movie)
    whatsnew.make(F, movie, 320)
    S = [plan("1", 0, 24, "A. he waits"), plan("2", 24, 11, "B. she comes"), plan("3", 35, 9, "C. her hand on the door"), plan("4", 44, 12, "A. they talk")]
    for s in F.shots[1:]:
        whatsnew.keep(strip(s))
    for s, colour in zip(S[1:], ("yellow", "white", "green")):
        strip(s).unlink(missing_ok=True)
        paint(s, colour, s.n)
    (out / "screening").mkdir()
    (out / "screening" / "notes.json").write_text(json.dumps([{"shot": "2", "text": "too long, and where is her hand?", "state": "done"}]))
    ff("-f", "lavfi", "-i", "color=c=black:s=320x180:r=24", "-f", "lavfi", "-i", "anullsrc", "-t", 3, movie)
    F.shots = S
    said, q = whatsnew.make(F, movie, 320), look()
    ok("one shot has become two: the old one stands beside both of them, and the shot behind them, which only has another number, is not new", "before: 2, 3 (2 has become 2 and 3)" in said and len(q) == 20 and q[5, 300, 480, 2] > 200 and q[5, 840, 480, :2].min() > 200 > 90 > q[5, 840, 480, 2]
       and q[15, 840, 480].min() > 200, (said, len(q), q[5, 840, 480], q[15, 840, 480]))
    heard = np.frombuffer(subprocess.run([sound.tool("ffmpeg"), "-v", "error", "-i", str(out / "whats-new.mp4"), "-f", "f32le", "-ac", "1", "-"], capture_output=True).stdout, np.float32)
    ok("  with the sound of the old cut, though the new film is silent", len(heard) and np.abs(heard).mean() > .02, np.abs(heard).mean() if len(heard) else 0)
    ok("  and what the client wrote stands on the picture", whatsnew.wrote(F, {"2"}) == "You wrote: too long, and where is her hand?" and whatsnew.wrote(F, {"4"}) == "")


def main():
    t = time.time()
    keep = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else None
    with tempfile.TemporaryDirectory(prefix="cel-selftest-") as d:
        os.environ["STAGE_LINE"] = str(Path(d) / "line")       # a queue of its own
        home = Path(d) / "film"
        table = small_film(home)
        try:
            for part in (whats_new, waits_and_counts, two_at_once, reasons, joins, asks):
                if part in (reasons, joins, asks) and bad:     # without a print there is nothing to ask the rest about
                    break
                a = time.time()
                part(home, table)
                print(f"       {time.time() - a:.0f} s", flush=True)
        finally:
            if keep:
                shutil.copytree(home, keep, dirs_exist_ok=True)
    print(f"{'ALL GOOD' if not bad else 'BAD: ' + '; '.join(bad)}: {time.time() - t:.0f} seconds, the largest painting program held {largest[0]} MB, this one {press.held() / 1e6:.0f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
