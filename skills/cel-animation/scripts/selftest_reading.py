#!/usr/bin/env python3
"""Draws a small film in which somebody goes up like a lift, and looks whether reading.py puts that first. Half a minute.

  selftest_reading.py [KEEPDIR]
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import io
import re
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reading
import selftest as st                                          # its rooms, its person and the number that a program can read back

cv2, np = st.cv2, st.np
LIFT, FLASH, CUT, END, FIRST = 50, 24, 78, 118, 1000
bad = []


def check(name, ok, said=""):
    print(("ok    " if ok else "FAULT ") + name + ("" if ok else f"   {said}"))
    if not ok:
        bad.append(name)


def picture(f):
    """Somebody waves on twos. In one drawing they are 44 pixels higher, and nothing pushed them. Before that a lamp flashes, after it comes a cut."""
    a, k = st.ROOMS[0 if f < CUT else 3].copy(), f // 2
    if f < CUT:
        still = 8 <= f < 20 or 58 <= f < 72                    # the second hold is the longer one
        st.person(a, 250, 216 if f < LIFT else 172, arm=.5 if still else .5 + .8 * np.sin(k * .9))
        if f in (FLASH, FLASH + 1):
            a = cv2.add(a, np.full_like(a, 45))
    else:
        st.person(a, 380 + 2 * (k - CUT // 2), 200, arm=.3 + .2 * np.sin(k * .7))
    y, x = (90, 130) if f < CUT else (90, 270)
    a = cv2.resize(a[y:y + st.H // 2 + 60, x:x + (st.H // 2 + 60) * 16 // 9][:, :370], (st.W, st.H))   # nearer, so that a waving arm counts
    st.number_on(a, f)
    return a


def ask(*args):
    said = io.StringIO()
    with redirect_stdout(said):
        try:
            code = reading.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, said.getvalue()


def cell(im, col, row, cols, high):
    """The frame that a small picture on a sheet really shows, read from its squares."""
    w = im.shape[1] // cols
    return st.read_number(im[row * high:row * high + high - reading.BAR, col * w:(col + 1) * w - (4 if cols == 2 else 0)])


def main(d):
    d.mkdir(parents=True, exist_ok=True)
    film, out, tale = d / "lift.mp4", d / "out", d / "story.txt"
    st.movie(film, [picture(f) for f in range(END)])
    tale.write_text("The bald one wears a blue shirt.\nlift: somebody waves.\nlift-02: the other room.\n", encoding="utf-8")
    code, said = ask(film, "--out", out, "--story", tale)
    check("runs and ends with 0", code == 0, said)
    made = {p.name for p in out.glob("*.jpg")}
    check("two scenes, five pictures each", made == {f"lift-0{k}-{e}.jpg" for k in (1, 2) for e in ("nine", "one", "one-a", "one-b", "steps")}, sorted(made))
    if bad:
        return 1
    P = {n: cv2.imread(str(out / n)) for n in made}
    check("every picture is 1380 wide and under 400 KB", all(P[n].shape[1] == 1380 and (out / n).stat().st_size < 400_000 for n in made))
    high = 1380 // 2 - 2
    high = round(high * st.H / st.W) + reading.BAR
    S = P["lift-01-steps.jpg"]
    pairs = [(cell(S, 0, r, 2, high), cell(S, 1, r, 2, high)) for r in range(S.shape[0] // high)]
    check("the lift is the first pair", pairs[0] == (LIFT - 1, LIFT), pairs)
    check("three pairs, each of two drawings that follow each other", len(pairs) == 3 and all(b - a == 1 for a, b in pairs), pairs)
    check("the flash of a lamp is not taken for the largest step", pairs[0][1] not in (FLASH, FLASH + 2), pairs)
    S = P["lift-02-steps.jpg"]
    more = [cell(S, 1, r, 2, high) for r in range(S.shape[0] // high)]
    check("the cut is not among the steps", CUT not in [b for _, b in pairs] + more and all(CUT < f < END for f in more), more)
    N = P["lift-01-nine.jpg"]
    shown = [cell(N, i % 3, i // 3, 3, N.shape[0] // 3) for i in range(9)]
    check("nine drawings in order, some before the lift and some after it", shown == sorted(set(shown)) and shown[0] < LIFT <= shown[-1] < CUT, shown)
    one = re.search(r"lift-01: .*large drawing (\d+)", said)
    L = P["lift-01-one.jpg"]
    check("the large drawing is the one that it says", one and st.read_number(L[:-reading.BAR]) == int(one[1]), said)
    C = np.array([.05] * 10 + [0] * 11 + [.05] * 9 + [0] * 15 + [.05] * 5)
    check("the large drawing is the middle of the longest hold, or of the shot", 34 <= reading.held(C, 0, 50) <= 38 and reading.held(C + .05, 0, 50) == 25, reading.held(C, 0, 50))

    for kind, ends in (("strip", ("steps", "nine")), ("large", ("one", "one-a", "one-b"))):
        t = (out / f"task-{kind}.txt").read_text(encoding="utf-8")
        listed = re.findall(r"^ +(\S.*\.jpg)$", t, re.M)
        check(f"task-{kind}.txt names its pictures, the people and the answer file, and no others",
              sorted(Path(p).name for p in listed) == sorted(f"lift-0{k}-{e}.jpg" for k in (1, 2) for e in ends) and all(Path(p).is_file() for p in listed)
              and "The bald one" in t and "lift-01: (somewhere in this clip) somebody waves." in t and "lift-02: the other room." in t and f"{kind}-READER.csv" in t and not re.search(r"\[(STORY|PICTURES|ANSWERS)\]", t), listed)

    shots = d / "shots.csv"                                    # a list of the whole film; the clip is a piece from its middle
    with open(shots, "w", newline="") as fh:
        csv.writer(fh).writerows([("first", "stop"), (900, FIRST), (FIRST, FIRST + CUT), (FIRST + CUT, FIRST + END), (FIRST + END, 2000)])
    code, said = ask(film, "--out", d / "film", "--first", FIRST, "--shots", shots, "--story", tale)
    check("numbers of the film with --first and --shots", code == 0 and f"largest steps into {FIRST + LIFT} " in said and f"cuts at {FIRST + CUT}" in said, said)
    code, said = ask(film, "--out", d / "wrong", "--first", 5000, "--shots", shots)
    check("a list of another film is refused", code == 2 and "CANNOT RUN" in said, said)
    print("ALL GOOD" if not bad else f"{len(bad)} FAULTS: {'; '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        raise SystemExit(main(Path(sys.argv[1])))
    with tempfile.TemporaryDirectory() as tmp:
        raise SystemExit(main(Path(tmp)))
