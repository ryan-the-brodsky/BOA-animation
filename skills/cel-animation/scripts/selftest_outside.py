#!/usr/bin/env python3
"""Cuts a small film for an outside viewer and lets a program that is no model answer: are the pieces right, is nothing sent unasked, does only count what may count? Half a minute, costs nothing.

  selftest_outside.py [KEEPDIR]
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import io
import json
import re
import sys
import tempfile
import wave
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import outside
import selftest as st

np, fc = st.np, outside.fc
bad = []
FAKE = '''import os, subprocess, sys
page, *films = sys.argv[1:]
open(os.environ["OUTSIDE_LOG"], "a").write(os.getcwd() + "\\n")
def size(f):
    b = subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-v", "error", "-i", f, "-vn", "-f", "u8", "-ac", "1", "-ar", "8000", "-"], capture_output=True).stdout
    return sum(abs(v - 128) for v in b)
if len(films) == 2:                    # the sound: the louder one, whatever it is called; the picture: always the file called a
    big = "a" if size(films[0]) > size(films[1]) else "b"
    print(f'BEGIN\\nquestion,better,second,fault\\npicture,a,1.0,"stiff"\\nsound,{big},2.0,"no room"\\nwhole,same,0,""\\nEND')
elif os.environ.get("OUTSIDE_EMPTY"):
    sys.stderr.write("Error 429: quota exceeded. Resets in 3h21m\\n"); sys.exit(1)
else:
    print('Here it is.\\nBEGIN\\nsecond,sense,fault,grade\\n4.0,picture,"the picture is frozen",3\\n1.0,picture,"she is frozen",2\\n0:02.5,sound,"dead silence, then a voice from a booth",3\\n,sound,"somewhere it is too loud",1\\nEND')
'''


def check(name, ok, said=""):
    print(("ok    " if ok else "FAULT ") + name + ("" if ok else f"   {str(said)[:900]}"))
    if not ok:
        bad.append(name)


def ask(*args):
    said = io.StringIO()
    with redirect_stdout(said):
        try:
            code = outside.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, said.getvalue()


def picture(f):
    """Shots of 3 seconds. In each the person moves for two seconds and a half; the second shot stands still from its first second on."""
    k, g = divmod(f, 72)
    a = st.ROOMS[k % 4].copy()
    st.person(a, 200 + 3 * (min(g, 24 if k == 1 else 72) // 2), 200, arm=.3 + .3 * np.sin((min(g, 24 if k == 1 else 72) // 2) * .8))
    return a


def movie(path, many, loud):
    import subprocess
    t = np.arange(int(many / 24 * 48000)) / 48000
    with wave.open(str(path.with_suffix(".wav")), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((loud * np.random.default_rng(1).standard_normal(len(t)) * 3000).clip(-32000, 32000).astype("<i2").tobytes())
    st.movie(path.with_name("silent.mp4"), [picture(f) for f in range(many)])
    subprocess.run([fc.FF, "-v", "error", "-y", "-i", str(path.with_name("silent.mp4")), "-i", str(path.with_suffix(".wav")), "-c:v", "copy", "-c:a", "aac", str(path)], check=True)


def main(d):
    import os
    d.mkdir(parents=True, exist_ok=True)
    log = d / "log.txt"
    os.environ.update(OUTSIDE_LOG=str(log), PYTHONDONTWRITEBYTECODE="1")
    many = lambda: len(log.read_text().split("\n")) - 1 if log.exists() else 0
    b = outside.borders([(i * 240, i * 240 + 240, str(i)) for i in range(10)], 24, 30)
    check("whole shots become pieces of about thirty seconds, and no picture is lost", [(q[1] - q[0]) / 24 for q in b] == [30, 30, 40] and b[0][0] == 0 and b[-1][1] == 2400 and all(x[1] == y[0] for x, y in zip(b, b[1:])), b)
    film, tool = d / "film.mp4", d / "fake.py"
    movie(film, 288, .1)
    tool.write_text(FAKE)
    (d / "shots.csv").write_text("shot,first,stop\nA,0,72\nB,72,144\nC,144,216\nD,216,288\n")
    code, said = ask(film, d / "shots.csv", "--out", d / "one", "--seconds", 6)
    P = json.loads((d / "one" / "outside.json").read_text())
    src = [fc.Source(d / "one" / "pieces" / q["name"] / "film.mp4") for q in P["pieces"]]
    check("two pieces of two shots, each in a folder of its own, with sound and exact length", code == 0 and [s.count for s in src] == [144, 144] and all(map(outside.heard, src)) and [q["shots"] for q in P["pieces"]] == [["A", "B"], ["C", "D"]], (said, [s.count for s in src]))
    real, piece = next(iter(fc.Source(film).read(320, 180, start=144)))[1], next(iter(src[1].read(320, 180)))[1]
    check("the second piece begins with the first picture of its shot", np.abs(real.astype(int) - piece).mean() < 6, np.abs(real.astype(int) - piece).mean())
    text = (d / "one" / "pieces" / "01" / "prompt.txt").read_text()
    check("the prompt asks for picture and sound apart and for seconds", "PICTURE." in text and "SOUND." in text and "second,sense,fault,grade" in text and "[" not in text, text)
    check("it says that nothing was sent and that pieces leave the computer", "Nothing was sent" in said and "LEAVE THIS COMPUTER" in said, said)
    check("older answers are never written over", ask(film, "--out", d / "one")[0] == 2)
    code, said = ask(film, "--out", d / "found", "--seconds", 6)
    check("without a list it finds the cuts by itself", code == 0 and [q["start"] for q in json.loads((d / "found" / "outside.json").read_text())["pieces"]] == [0, 6], said)

    critic = dict(name="watcher", maker="Somebody", on=True, how="command", command=[sys.executable, str(tool), "{page}", "{pictures}"], views=["clip"], at_once=2, minutes=1, no_quota_until="")
    (d / "critics.json").write_text(json.dumps(dict(critics=[critic], who={"clip": ["watcher"]}, budgets={}, budget="")))
    (d / "nobody.json").write_text(json.dumps(dict(critics=[dict(critic, on=False)], who={}, budgets={}, budget="")))
    S = "--settings", d / "critics.json"
    code, said = ask("ask", d / "one", *S)
    check("ask without --send sends nothing and names the company", code == 1 and many() == 0 and "Somebody" in said and "nothing was sent" in said, said)
    code, said = ask("ask", d / "one", "--send", "--settings", d / "nobody.json")
    check("nobody can watch: it says how to do it by hand", code == 2 and many() == 0 and "by hand" in said and "answer.txt" in said, said)
    check("a page without an answer cannot be made", ask("page", d / "one")[0] == 2)
    os.environ["OUTSIDE_EMPTY"] = "1"
    code, said = ask("ask", d / "one", "--send", *S)
    check("an empty quota is noted, and nobody is asked again", code == 1 and "no quota until" in said and json.loads((d / "critics.json").read_text())["critics"][0]["no_quota_until"] and ask("ask", d / "one", "--send", *S)[0] == 2, said)
    del os.environ["OUTSIDE_EMPTY"]
    (d / "critics.json").write_text(json.dumps(dict(critics=[critic], who={"clip": ["watcher"]}, budgets={}, budget="")))
    n = many()
    code, said = ask("ask", d / "one", "--send", *S)
    check("with --send every piece is asked once, in its own folder", code == 0 and many() - n == 2 and {Path(q).name for q in log.read_text().split("\n")[n:-1]} == {"01", "02"}, said)
    code, said = ask("page", d / "one")
    t = (d / "one" / "outside.html").read_text()
    times = re.findall(r"#t=[\d.]+'>([\d:.]+)<", t)
    check("one page, sorted by the second of the film", code == 1 and times == ["0:01.0", "0:02.5", "0:04.0", "0:07.0", "0:08.5", "0:10.0"], times)
    check("frozen counts only where the meter agrees", t.count("the meter agrees:") == 2 and t.count("the meter says no") == 2, t)
    check("a remark without a second is left out, and that is said", "2 remarks had no second" in t and "too loud" not in t, t)
    check("the page says that pieces leave the computer", "LEAVE THIS COMPUTER" in t)

    other = d / "other.mp4"
    movie(other, 288, 2.)
    code, said = ask("ab", film, other, d / "shots.csv", "--out", d / "two", "--seconds", 6)
    size = lambda *p: d.joinpath("two", "pieces", *p).read_bytes()
    check("two versions: every piece in both orders", code == 0 and size("01-first", "a.mp4") == size("01-swapped", "b.mp4") and size("01-first", "b.mp4") == size("01-swapped", "a.mp4") != size("01-first", "a.mp4"), said)
    names = (d / "two" / "pieces" / "01-first" / "prompt.txt").read_text()
    check("the prompt does not tell which version is which", "film.mp4" not in names and "other" not in names.replace("another", ""), names)
    ask("ask", d / "two", "--send", *S)
    code, said = ask("page", d / "two")
    check("who always chooses the file called a decides nothing", "picture: undecided 2" in said, said)
    check("what is said in both orders counts, for the right version", "sound: other.mp4 2" in said, said)
    check("equal in both orders is equal", "whole: equal 2" in said, said)
    movie(d / "short.mp4", 144, .1)
    check("versions of another length are refused", ask("ab", film, d / "short.mp4", "--out", d / "three")[0] == 2)
    print("ALL GOOD" if not bad else f"{len(bad)} FAULTS")
    return int(bool(bad))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main(Path(sys.argv[1])))
    with tempfile.TemporaryDirectory() as t:
        raise SystemExit(main(Path(t)))
