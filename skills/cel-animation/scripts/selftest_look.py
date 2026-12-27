#!/usr/bin/env python3
"""Does lookcheck.py measure what it says? First its own test with exact lines, then a planted wrong look: thick pen, much black, deep shadow. About a minute."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import functools
import io
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import lookcheck

INK, LIGHT, DARK = (20, 22, 28), np.float32([165, 201, 241]), np.float32([.74, .72, .73])
bad = []


def say(ok, what, got=""):
    print(f"  {'ok  ' if ok else 'BAD '} {what}" + ("" if ok else f": {got}"))
    if not ok:
        bad.append(what)


def picture(path, pen, black=.02, step=1., move=0):
    """A wall with ink lines, a patch of light and shadow without a line between them, and a black thing. 1920 wide."""
    a = np.full((1080, 1920, 3), (150, 175, 205), np.uint8)
    a[40:460, 60:1060] = lookcheck.draw([(60 + i * 150 + move, 30, 120 + i * 150 + move, 390, pen, INK) for i in range(6)], paper=(150, 175, 205))
    a[500:900, 100:500], a[800:900, 100:500] = LIGHT, LIGHT * DARK * step
    high = int(1920 * 1080 * black / 700)
    a[20:20 + high, 1190:1890] = (6, 6, 8)
    cv2.imwrite(str(path), a)
    return f"{path}@100,500,400,400"


def run(*args):
    r = subprocess.run([sys.executable, "-B", str(HERE / "lookcheck.py"), *map(str, args)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def compare(*names):
    """compare, in this program, so that every reference is measured only once."""
    with contextlib.redirect_stdout(io.StringIO()) as out:
        lookcheck.main(["compare", *names])
    return out.getvalue()


def main():
    lookcheck.measure = functools.lru_cache(lookcheck.measure)
    code, text = run("selftest")
    say(code == 0 and "FAIL" not in text, "exact lines from 1 to 9 pixels, two flat tones, share of shadow", text)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        wanted = [picture(d / f"wanted{i}.png", pen, black, 1, 7 * i) for i, (pen, black) in enumerate(((1.9, .02), (2.1, .03), (2.3, .025)))]
        last = lambda t: t.strip().splitlines()[-1]
        t = compare(picture(d / "same.png", 2.1, .025, 1, 3), *wanted)
        say("nothing that these numbers can see" in last(t), "a picture in the wanted look: nothing to change", t)
        t = compare(picture(d / "thick.png", 6, .025), *wanted)
        say("line, middle width" in last(t) and "too thick" in t, "a pen three times too thick is named first", t)
        t = compare(picture(d / "black.png", 2.1, .33), *wanted)
        say("nearly black" in last(t) or "dark, whole picture" in last(t), "a third of the picture black is named first", t)
        t = compare(picture(d / "deep.png", 2.1, .025, .7), *wanted)
        say("shadow, light = 100" in last(t) and "too deep" in t, "a shadow that is too deep is named first", t)
        code, t = run("line", d / "thick.png", "box=1,2,3")
        say(code != 0 and "four numbers" in t, "a wrong box is refused with a word of help", t)
    print(f"FAILED: {len(bad)}" if bad else "ALL GOOD")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
