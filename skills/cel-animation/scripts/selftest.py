#!/usr/bin/env python3
"""Draws small test films with one planted fault each, and a clean one for each check. Fails if a check misses its fault or complains about the clean film.

  selftest.py [KEEPDIR]      with a folder name the test films are kept there, otherwise nothing stays behind
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import filmcheck as fc
import screening
import cv2
import numpy as np

W, H, FPS = 640, 360, 24
rng = np.random.default_rng(7)
ROOMS = []
for base, seed in (((150, 190, 205), 1), ((95, 70, 60), 2), ((120, 170, 110), 3), ((90, 110, 190), 4)):
    r = np.random.default_rng(seed)
    a = np.full((H, W, 3), base, np.uint8)
    for _ in range(9):                                         # furniture: some shapes with dark outlines
        x, y, w, h = r.integers(0, W - 80), r.integers(0, H - 80), r.integers(40, 160), r.integers(30, 120)
        cv2.rectangle(a, (x, y), (x + w, y + h), tuple(int(v) for v in np.clip(np.array(base) + r.integers(-55, 55, 3), 0, 255)), -1)
        cv2.rectangle(a, (x, y), (x + w, y + h), (25, 20, 25), 2)
    ROOMS.append(cv2.add(a, cv2.resize(r.integers(0, 14, (H // 4, W // 4, 3), np.uint8), (W, H))))


def number_on(a, f):
    """The frame number as twelve black or white squares, so that a program can read it back from the picture."""
    for b in range(12):
        cv2.rectangle(a, (8 + b * 16, H - 24), (8 + b * 16 + 15, H - 9), (255,) * 3 if f >> b & 1 else (0,) * 3, -1)


def read_number(a):
    s = a.shape[1] / W
    return sum(1 << b for b in range(12) if a[int((H - 16) * s), int((16 + b * 16) * s)].mean() > 128)


def person(a, x, y=200, arm=0., eyes=True):
    cv2.ellipse(a, (int(x), y + 70), (38, 60), 0, 0, 360, (60, 60, 170), -1, cv2.LINE_AA)
    cv2.circle(a, (int(x), y), 30, (150, 190, 235), -1, cv2.LINE_AA)
    cv2.circle(a, (int(x), y), 30, (25, 20, 25), 2, cv2.LINE_AA)
    for d in (-10, 10):
        cv2.circle(a, (int(x) + d, y - 4), 4, (25, 20, 25) if eyes else (150, 190, 235), -1, cv2.LINE_AA)
    end = (int(x + 38 + 60 * np.cos(arm)), int(y + 60 - 60 * np.sin(arm)))
    cv2.line(a, (int(x) + 30, y + 60), end, (60, 60, 170), 14, cv2.LINE_AA)
    cv2.circle(a, end, 11, (150, 190, 235), -1, cv2.LINE_AA)


def on_twos(f):
    """Somebody walks for 21 drawings, each two frames long. The last one stays for 20 frames."""
    a = ROOMS[0].copy()
    person(a, 150 + 14 * min(f // 2, 20))
    return a


def street(f, steps=True):
    """Somebody crosses the picture on twos. With steps: legs that swing and a body that bobs. Without: the same drawing, pushed along."""
    a, k = ROOMS[2].copy(), f // 2
    x, q = 90 + 11 * k, k * 1.05 if steps else 0.
    y = 170 - round(5 * abs(np.cos(q))) if steps else 168
    for d in (0, np.pi):
        foot = (int(x + 40 * np.sin(q + d)) if steps else int(x + (8 if d else -8)), int(y + 160 - (14 * max(0, np.cos(q + d)) if steps else 0)))
        cv2.line(a, (int(x), y + 100), foot, (70, 40, 30), 14, cv2.LINE_AA)
    person(a, x, y, arm=-1.2 + (.6 * np.sin(q) if steps else 0))
    return a


def lay(a, f, x, y, size=1.6, alive=False):
    """The same person larger, with a striped shirt, a talking mouth and walking legs, drawn on a sheet of their own and laid on the picture with the neck at x, y.
    alive: the head bobs, the shoulders sway, the arm swings. Otherwise head, chest and arm are one stiff drawing."""
    q, both = f // 2 * .9, []
    for ground in (0, 255):                                    # once on black and once on white: the difference is what one can see through
        s, u = np.full((H, W, 3), ground, np.uint8), 150 - round(7 * abs(np.cos(q))) if alive else 150
        for d in (0, np.pi):
            cv2.line(s, (320, 270), (int(320 + 34 * np.sin(q + d)), int(330 - 12 * max(0, np.cos(q + d)))), (70, 40, 30), 14, cv2.LINE_AA)
        person(s, 320, u, arm=.8 * np.sin(q) if alive else -.6)
        for k in range(5):
            cv2.line(s, (292 - 6 * (k in (1, 2, 3)), u + 45 + 14 * k), (348 + 6 * (k in (1, 2, 3)), u + 45 + 14 * k), (235, 225, 215), 3, cv2.LINE_AA)
        cv2.ellipse(s, (320, u + 14), (9, 2 + f // 2 % 3 * 3), 0, 0, 360, (40, 30, 90), -1, cv2.LINE_AA)
        both.append(s)
    paint, key = both[0], 255 - (both[1] - both[0])
    if alive:                                                  # the spine gives: every height of the body leans another way
        row = np.arange(H, dtype=np.float32)[:, None]
        at = np.arange(W, dtype=np.float32)[None] - 9 * np.sin(q + row / 38), np.repeat(row, W, 1)
        paint, key = (cv2.remap(v, at[0].astype(np.float32), at[1], cv2.INTER_LINEAR) for v in (paint, key))
    M = np.float32([[size, 0, x - 320 * size], [0, size, y - 180 * size]])
    paint, key = (cv2.warpAffine(v, M, (W, H)) for v in (paint, key))
    return cv2.add(paint, cv2.multiply(a, 255 - key, scale=1 / 255))


def stiffly(f, how):
    """Somebody gets about on twos, in one of these ways: glide, rise, near, walk. With pan: the camera moves on every picture, and somebody else is in the room. pan glide: both."""
    k = f // 2
    if how.startswith("pan"):
        a = np.hstack(ROOMS[:3])
        a = a[:, 4 * f:4 * f + W].copy()
        return lay(a, f, 130 + 12 * k + 4 * (k * 2 - f), 150) if "glide" in how else lay(a, f, 420 - 4 * f, 150, alive=True)
    if how == "blank" and (f < 10 or f in (24, 40) or f > 48):
        return np.full((H, W, 3), 255 if f < 6 or f == 24 else 0, np.uint8)
    a = ROOMS[0].copy()
    return lay(a, f, 320, 400 - 13 * k) if how == "rise" else lay(a, f, 320, 190, 1.2 * 1.045 ** k) if how == "near" else lay(a, f, 110 + 13 * k, 150, alive=how == "walk")


def table(f):
    """Two people. The left one talks with an arm, the right one is a single drawing."""
    a = ROOMS[1].copy()
    person(a, 150, arm=.9 * np.sin(f // 2 / 3))
    person(a, 470, arm=.2)
    return a


def about(f, flip=True):
    """Somebody stands there and looks the other way from one drawing to the next. flip: it is the same drawing, mirrored. Otherwise a new pose."""
    if f < 40 or not flip:
        a = ROOMS[1].copy()
        person(a, 320 if f < 40 else 312, 200 if f < 40 else 206, arm=.9 if f < 40 else -.5)
        return a
    a = ROOMS[1][:, ::-1].copy()
    person(a, W - 1 - 320, arm=.9)
    return a[:, ::-1].copy()


CUTS = [0, 40, 88, 130, 168]                                   # four shots


def wall(f, soft=()):
    """A wall full of fine lines, and somebody who waves before its right half. In the pictures `soft` the left half is out of focus, as when a finished picture of a layer is enlarged."""
    a = ROOMS[1].copy()
    for y in range(6, H, 9):
        cv2.line(a, (0, y), (W, y + 5), (30, 24, 26), 1, cv2.LINE_AA)
    if f in soft:
        a[:, :300] = cv2.GaussianBlur(a, (0, 0), .8)[:, :300]
    person(a, 470, arm=.9 * np.sin(f // 2 / 3))
    return a


def film(f, fault=None, still=False, numbered=True):
    """Frame f of the test film: a person walks, waves on twos, a disc crosses, the camera slides in shot 3."""
    k = max(i for i, c in enumerate(CUTS[:-1]) if c <= f)
    g, t = f - CUTS[k], (f - CUTS[k]) // 2 * 2                  # drawn on twos
    room = ROOMS[k]
    if k == 2:                                                 # a camera move
        room = np.roll(room, -3 * g, 1)
    a = room.copy()
    if not still:
        cv2.circle(a, (40 + 9 * g, 60), 18, (70, 200, 240), -1, cv2.LINE_AA)
    x = 160 + (2.2 * t if k != 1 and not still else 60)
    person(a, x, arm=.9 * np.sin(t / 7) if not still else .3)
    if fault == "hand" and f == 60:                            # one drawing with a hand that belongs to nobody
        cv2.circle(a, (470, 250), 16, (150, 190, 235), -1, cv2.LINE_AA)
        cv2.line(a, (470, 250), (500, 300), (60, 60, 170), 12, cv2.LINE_AA)
    if fault == "cup" and 40 <= f < 66:                        # a cup that stands there and is gone from one frame to the next
        cv2.rectangle(a, (440, 230), (470, 268), (225, 230, 235), -1)
        cv2.rectangle(a, (440, 230), (470, 268), (25, 20, 25), 2)
    if fault == "stray" and f == 61:                           # one picture of another scene
        a = ROOMS[3].copy()
    if fault == "tremble":
        for q in range(6):                                     # long lines in a wall that should stand still
            j = [0, 2, 1, 3][f // 2 % 4]
            cv2.line(a, (430 + j, 120 + 26 * q), (610, 120 + 26 * q + (j % 3)), (25, 20, 25), 2, cv2.LINE_AA)
    elif fault == "calm lines":
        for q in range(6):
            cv2.line(a, (430, 120 + 26 * q), (610, 120 + 26 * q), (25, 20, 25), 2, cv2.LINE_AA)
    if fault == "strobe" and 44 <= f < 84 and f % 4 < 2:
        a = cv2.convertScaleAbs(a, alpha=.9)
    if fault == "flashes" and 44 <= f < 84 and f % 5 == 0:
        a = np.full_like(a, 255)
    if fault == "black" and f == 100:
        a[:] = 0
    if numbered:
        number_on(a, f)
    return a


def movie(path, frames, sound=None, extra=(), rate=FPS):
    """Writes a movie. sound: seconds of a quiet tone."""
    cmd = [fc.FF, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(rate), "-i", "-"]
    if sound:
        cmd += ["-f", "lavfi", "-i", f"sine=f=330:r=48000:d={sound},volume=-6dB"]
    cmd += list(extra) + ["-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", "-threads", "2", "-g", "50", "-bf", "2"]
    p = subprocess.Popen(cmd + ["-c:a", "aac", str(path)], stdin=subprocess.PIPE)
    for a in frames:
        p.stdin.write(a.tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("the test film could not be written")
    return path


def ask(*args):
    """Runs a command as a user would. -> (exit code, what it said)"""
    out = io.StringIO()
    with redirect_stdout(out):
        try:
            code = fc.main([str(a) for a in args])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


RESULT = []


def check(name, ok, said=""):
    RESULT.append(bool(ok))
    print(("pass  " if ok else "FAIL  ") + name)
    if not ok:
        print("      it said: " + said.strip().replace("\n", "\n      ")[:700])


def main(d):
    t0, n = time.time(), CUTS[-1]
    F = range(n)
    jobs = dict(clean=lambda: movie(d / "clean.mp4", (film(f) for f in F), n / FPS),
                hand=lambda: movie(d / "hand.mp4", (film(f, "hand") for f in F)),
                steady=lambda: movie(d / "steady.mp4", (film(f, numbered=False) for f in F)),
                cup=lambda: movie(d / "cup.mp4", (film(f, "cup", numbered=False) for f in F)),
                stray=lambda: movie(d / "stray.mp4", (film(f, "stray") for f in F)),
                walk=lambda: movie(d / "walk.mp4", (street(f) for f in range(80))),
                glide=lambda: movie(d / "glide.mp4", (street(f, False) for f in range(80))),
                **{"stiff " + how: lambda how=how: movie(d / f"stiff-{how.replace(' ', '-')}.mp4", (stiffly(f, how) for f in range(56 if how == "blank" else 40))) for how in ("glide", "rise", "near", "walk", "pan", "pan glide", "blank")},
                table=lambda: movie(d / "table.mp4", (table(f) for f in range(60))),
                flip=lambda: movie(d / "flip.mp4", (about(f) for f in range(80))),
                pose=lambda: movie(d / "pose.mp4", (about(f, False) for f in range(80))),
                twos=lambda: movie(d / "twos.mp4", (on_twos(f) for f in range(60))),
                tremble=lambda: movie(d / "tremble.mp4", (film(40 + f % 48, "tremble") for f in range(72))),
                calm=lambda: movie(d / "calm.mp4", (film(40 + f % 48, "calm lines") for f in range(72))),
                blinks=lambda: movie(d / "blinks.mp4", (wall(f, (20, 21, 44, 45, 46, 47)) for f in range(72))),
                pull=lambda: movie(d / "pull.mp4", (wall(f, range(30, 72)) for f in range(72))),
                strobe=lambda: movie(d / "strobe.mp4", (film(f, "strobe") for f in F)),
                flashes=lambda: movie(d / "flashes.mp4", (film(f, "flashes") for f in F)),
                frozen=lambda: movie(d / "frozen.mp4", (film(f if f < 50 else 50 if f < 110 else f - 60, numbered=False) for f in range(n + 60))),
                black=lambda: movie(d / "black.mp4", (film(f, "black") for f in F), n / FPS - 1.5),
                loud=lambda: movie(d / "loud.mp4", (film(f) for f in F), n / FPS, ["-af", "volume=28dB"]),
                parts=lambda: [movie(d / f"p{i}.mp4", (film(f) for f in range(a, b))) for i, (a, b) in enumerate(((0, 50), (50, 120), (120, n)))],
                lost=lambda: movie(d / "lost.mp4", (film(f) for f in F if f != 77), (n - 1) / FPS),
                swapped=lambda: movie(d / "swapped.mp4", (film(f) for f in [*range(50, 120), *range(50), *range(120, n)])))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda j: j(), jobs.values()))
    whole = (d / "clean.mp4").read_bytes()
    (d / "damaged.mp4").write_bytes(whole)                     # damage in the middle of the pictures
    with open(d / "damaged.mp4", "r+b") as fh:
        fh.seek(len(whole) // 2)
        fh.write(rng.integers(0, 256, 20000, np.uint8).tobytes())
    subprocess.run([fc.FF, "-v", "error", "-y", "-i", str(d / "clean.mp4"), "-c", "copy", "-movflags", "+faststart", str(d / "web.mp4")], check=True)
    whole = (d / "web.mp4").read_bytes()
    (d / "cut-off.mp4").write_bytes(whole[:len(whole) * 2 // 3])       # a copy that stopped half way
    for x in ("folder", "films", "out", "out/picnic"):
        (d / x).mkdir(exist_ok=True)
    (d / "films/picnic.mp4").write_bytes((d / "clean.mp4").read_bytes())
    for f in range(30, 60):
        if f != 47:
            cv2.imwrite(str(d / f"folder/scene_{f:04d}.png"), film(f))
    clean = d / "clean.mp4"

    subprocess.run([fc.FF, "-v", "error", "-y", "-i", str(clean), "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "30", "-threads", "2", str(d / "small.mp4")], check=True)

    # exact frames, from a movie and from a folder
    src = fc.Source(clean)
    want = [0, 1, 39, 40, 97, 98, 149, 167]
    got = {f: read_number(a) for f, a in src.grab(want, 640).items()}
    check("sheet: every picture is the frame its label says (movie)", got == {f: f for f in want}, str(got))
    c, s = ask("sheet", clean, d / "sheet.jpg", "0-30/6", 167)
    im = cv2.imread(str(d / "sheet.jpg"))
    check("sheet: writes a sheet and is content", c == 0 and im is not None and im.shape[1] > 1500, s)
    c, s = ask("sheet", clean, d / "sheet2.jpg", 160, 168)
    check("sheet: says when a frame does not exist", c == 1 and "168" in s, s)
    got = {f: read_number(a) for f, a in fc.Source(d / "folder").grab([30, 46, 59], 640).items()}
    c, s = ask("sheet", d / "folder", d / "sheet3.jpg", "30-59/5")
    check("sheet: a folder goes by its file names, and a missing picture is reported", got == {30: 30, 46: 46, 59: 59} and "MISSING" in s and "47" in s, f"{got} {s}")
    c, s = ask("pair", clean, d / "lost.mp4", d / "pair.jpg", "70-98/7", "offset=-1")
    check("pair: finds the same pictures one frame apart", c == 0 and "3 of them look the same in A and B: 84, 91, 98" in s, s)
    c, s = ask("drawings", d / "twos.mp4", d / "draw.jpg")
    im = cv2.imread(str(d / "draw.jpg"))
    m = re.search(r"(\d+) drawings in 60 frames", s)
    check("drawings: a film on twos shows every drawing once, 21 on four rows of six", c == 0 and m and int(m[1]) == 21 and im is not None and im.shape[0] == 4 * (225 + 4), s)

    # two versions of one film
    c, s = ask("changed", clean, d / "small.mp4", d / "ch0.csv", d / "ch0.jpg")
    check("changed: content with the same film in a smaller file", c == 0 and "no shot looks different (168 pictures" in s and not (d / "ch0.jpg").exists(), s)
    c, s = ask("changed", d / "steady.mp4", d / "cup.mp4", d / "ch1.csv", d / "ch1.jpg")
    r = list(csv.DictReader(open(d / "ch1.csv")))
    check("changed: finds the one shot in which a cup was added, its pictures and the place", c == 1 and len(r) == 1 and [r[0][q] for q in ("first", "stop", "changed", "first_changed", "last_changed")] == ["40", "88", "26", "40", "65"]
          and abs(int(r[0]["x"]) - 455) < 40 and (d / "ch1.jpg").exists(), s)
    c, s = ask("drawings", d / "cup.mp4", d / "ch1-only.jpg", f"only={d / 'ch1.csv'}")
    check("drawings: shows only the changed stretch, with half a second after it", c == 0 and re.search(r"1[5-9] drawings in 38 frames", s), s)
    c, s = ask("changed", clean, d / "lost.mp4", d / "ch2.csv", d / "ch2.jpg")
    check("changed: says when the versions are not equally long", c == 1 and "168 pictures, the new one 167" in s, s)

    # one shot after a repair
    speck = lambda f: cv2.circle(table(f), (300, 100), 4, (30, 30, 240), -1) if 20 <= f < 23 else table(f)
    movie(d / "before.mp4", (table(f) for f in range(48))), movie(d / "after.mp4", (speck(f) for f in range(48)))
    c, s = ask("changed", d / "before.mp4", d / "after.mp4", d / "near.csv", d / "near.jpg", "near=yes")
    r = [{q: int(v) for q, v in x.items()} for x in csv.DictReader(open(d / "near.csv"))]; im = cv2.imread(str(d / "near.jpg"))
    check("changed near=yes: finds a dot of eight pixels on three pictures, and where", c == 1 and "3 of 48 pictures differ: 20-22" in s and all(abs(q["left"] - 296) < 5 and abs(q["top"] - 96) < 5 and q["width"] < 16 for q in r), s)
    check("changed near=yes: cuts it out, large, each drawing once", im is not None and im.shape[1] == 2 * 464, im is not None and im.shape)
    c, s = ask("changed", d / "before.mp4", d / "before.mp4", d / "near.csv", d / "near.jpg", "near=yes")
    check("changed near=yes: content with the same shot, and the old sheet is gone", c == 0 and "all look the same" in s and not (d / "near.jpg").exists(), s)
    c, s = ask("changed", d / "before.mp4", d / "after.mp4", d / "ch1.csv", d / "near.jpg", "near=yes")
    check("changed near=yes: does not write over a list of another kind", c == 2 and "not overwritten" in s, s)

    # cuts
    c, s = ask("shots", clean, d / "shots.csv")
    rows = list(csv.DictReader(open(d / "shots.csv")))
    check("shots: finds the three cuts and no others", [int(r["first"]) for r in rows] == CUTS[:-1] and int(rows[-1]["stop"]) == n and c == 0, s)
    c, s = ask("shots", d / "stray.mp4", d / "shots2.csv")
    check("shots: one stray picture is not taken for a cut", [int(r["first"]) for r in csv.DictReader(open(d / "shots2.csv"))] == CUTS[:-1], s)
    (d / "hand.csv").write_text("Name;In;Last\nhall;0;39\nstairs;40;87\nstreet;88;129\nroof;130;167\n")
    L = fc.read_shots(d / "hand.csv", fc.Source(clean))
    check("shots: reads a list made by hand, with last frames instead of stop frames", [r[:2] for r in L] == list(zip(CUTS, CUTS[1:])) and L[1][2] == "stairs", str(L))
    c, s = ask("joins", clean, d / "shots.csv", d / "joins.jpg")
    check("joins: shows the three joins and is content", c == 0 and s.startswith("OK: 3 joins"), s)
    (d / "false.csv").write_text("first,stop\n0,60\n60,168\n")
    c, s = ask("joins", clean, d / "false.csv", d / "joins2.jpg")
    check("joins: notices a join where the picture does not change", c == 1 and "59 | 60" in s, s)

    # one drawing too many
    c, s = ask("pops", clean, d / "pops0.csv", d / "pops0.jpg")
    check("pops: content with walking, waving, a crossing disc and a camera move", c == 0, s)
    c, s = ask("pops", d / "hand.mp4", d / "pops1.csv", d / "pops1.jpg")
    r = list(csv.DictReader(open(d / "pops1.csv")))
    check("pops: finds the hand that is there for one frame, first in its list", c == 1 and r and r[0]["frame"] == "60" and abs(int(r[0]["x"]) + int(r[0]["width"]) / 2 - 480) < 40, s)
    c, s = ask("pops", d / "stray.mp4", d / "shots.csv", d / "pops2.csv", d / "pops2.jpg")
    r = list(csv.DictReader(open(d / "pops2.csv")))
    check("pops: finds a picture from another scene", c == 1 and r and r[0]["frame"] == "61", s)
    c, s = ask("pops", clean, d / "shots.csv", d / "pops3.jpg")
    check("pops: does not write over a shot list by mistake", c == 2 and (d / "shots.csv").read_text().startswith("shot,"), s)

    # suddenly there or gone, and it stays like that
    c, s = ask("steps", d / "steady.mp4", d / "steps0.csv", d / "steps0.jpg")
    check("steps: content with walking, waving, a crossing disc and a camera move", c == 0, s)
    c, s = ask("steps", d / "cup.mp4", d / "steps1.csv", d / "steps1.jpg")
    r = list(csv.DictReader(open(d / "steps1.csv")))
    check("steps: finds the cup that is gone from one frame to the next", c == 1 and r and r[0]["frame"] == "66" and r[0]["what"] == "is gone" and abs(int(r[0]["x"]) + int(r[0]["width"]) / 2 - 455) < 40, s)
    c, s = ask("steps", d / "cup.mp4", d / "shots.csv", d / "steps2.csv", d / "steps2.jpg", "from=50", "to=90")
    r = list(csv.DictReader(open(d / "steps2.csv")))
    check("steps: finds it in a part of the film too", c == 1 and [q["frame"] for q in r] == ["66"], s)
    c, s = ask("steps", d / "cup.mp4", d / "steps5.csv", d / "steps5.jpg", f"old={d / 'steps1.csv'}")
    check("steps: says nothing about what the version before had, too", c == 0 and "nothing new among 1" in s and len(open(d / "steps5.csv").readlines()) == 1, s)
    c, s = ask("steps", d / "cup.mp4", d / "steps6.csv", d / "steps6.jpg", f"old={d / 'steps0.csv'}")
    r = list(csv.DictReader(open(d / "steps6.csv")))
    check("steps: shows what the version before did not have", c == 1 and [q["frame"] for q in r] == ["66"], s)
    c, s = ask("steps", d / "flip.mp4", d / "steps3.csv", d / "steps3.jpg")
    r = list(csv.DictReader(open(d / "steps3.csv")))
    check("steps: says that somebody turned round by being mirrored", c == 1 and [(q["frame"], q["what"]) for q in r] == [("40", "is the same drawing mirrored")], s)
    c, s = ask("steps", d / "pose.mp4", d / "steps4.csv", d / "steps4.jpg")
    r = list(csv.DictReader(open(d / "steps4.csv")))
    check("steps: does not say so of a new pose", c == 1 and r and r[0]["frame"] == "40" and not any("mirrored" in q["what"] for q in r), s)
    c, s = ask("pops", d / "cup.mp4", d / "pops4.csv", d / "pops4.jpg")
    check("pops: does not see it, which is why there are two commands", c == 0, s)

    # cut-outs
    c, s = ask("slides", d / "walk.mp4", d / "slides0.csv", d / "slides0.jpg")
    check("slides: content with somebody who walks on two legs", c == 0, s)
    c, s = ask("slides", d / "glide.mp4", d / "slides1.csv", d / "slides1.jpg")
    r = list(csv.DictReader(open(d / "slides1.csv")))
    check("slides: finds somebody who is pushed across the picture, from where to where", c == 1 and len(r) == 1 and int(r[0]["first"]) <= 6 and int(r[0]["last"]) >= 74 and abs(int(r[0]["right"]) - 11 * (int(r[0]["last"]) - int(r[0]["first"])) / 2) < 25, s)
    c, s = ask("slides", d / "glide.mp4", d / "shots.csv", d / "slides2.jpg")
    check("slides: does not write over a shot list by mistake", c == 2 and (d / "shots.csv").read_text().startswith("shot,"), s)
    for how, found, way, what in (("glide", 1, "right", "finds somebody who glides while mouth and legs move"), ("rise", 1, "up", "finds somebody who comes up like a lift"),
                                  ("near", 1, "towards us", "finds somebody who only grows, and says that they come towards us"), ("walk", 0, "", "content with somebody who bobs, sways and swings an arm"),
                                  ("pan", 0, "", "content with a camera move over somebody who stays where they are"), ("pan glide", 1, "right", "finds somebody who glides while the camera moves"),
                                  ("blank", 1, "right", "white and black pictures do not stop it, and it still finds the glide")):
        n0, stem = 56 if how == "blank" else 40, "stiff-" + how.replace(" ", "-")
        c, s = ask("stiff", d / f"{stem}.mp4", d / f"{stem}.csv", d / f"{stem}.jpg")
        r = list(csv.DictReader(open(d / f"{stem}.csv"))) if c < 2 else []
        long = sum(int(q["last"]) - int(q["first"]) for q in r)
        check("stiff: " + what, c == found and f"Read: {n0} of {n0} pictures" in s and (d / f"{stem}.jpg").exists() == bool(found) and all(q["direction"] == way for q in r) and (long >= 24 if found else not r), s)
    c, s = ask("stiff", d / "stiff-glide.mp4", d / "stiff1.csv", d / "stiff1.jpg", "from=500", "to=600")
    c1, s1 = ask("stiff", d / "cut-off.mp4", d / "stiff2.csv", d / "stiff2.jpg", "from=160")
    c2, s2 = ask("stiff", d / "cut-off.mp4", d / "stiff3.csv", d / "stiff3.jpg")
    check("stiff: never calls it good when nothing or not everything could be read", c == c1 == 2 and "no picture from 500 to 599" in s and "not one picture" in s1 and c2 == 1 and "NOT EVERYTHING" in s2, s + s1 + s2)
    (d / "crumbs.csv").write_text("first,stop\n0,1\n1,2\n2,5\n")
    c, s = ask("stiff", d / "stiff-glide.mp4", d / "crumbs.csv", d / "stiff4.csv", d / "stiff4.jpg")
    check("stiff: says that shots of one or two pictures are too little to tell", c == 1 and "too little here to tell" in s and "3 of 3 shots" in s, s)
    c, s = ask("stiff", d / "stiff-glide.mp4", d / "shots.csv", d / "stiff5.jpg")
    check("stiff: does not write over a shot list by mistake", c == 2 and (d / "shots.csv").read_text().startswith("shot,"), s)
    c, s = ask("life", d / "table.mp4", d / "life.jpg")
    im = cv2.imread(str(d / "life.jpg"))
    k = im.shape[1] / 4 / W if im is not None else 1
    look = lambda x0, x1: float(im[int(170 * k):int(300 * k), int(x0 * k):int(x1 * k)].astype(int).__sub__(0).max(2).__sub__(im[int(170 * k):int(300 * k), int(x0 * k):int(x1 * k)].min(2)).mean()) if im is not None else 0
    check("life: the one who talks is in colour, the one who is a single drawing is grey", c == 0 and look(430, 510) < 6 < 25 < look(200, 240), f"{look(200, 240):.0f} {look(430, 510):.0f} {s}")

    # light and trembling
    c, s = ask("flicker", clean)
    check("flicker: content with the clean film", c == 0, s)
    c, s = ask("flicker", d / "calm.mp4")
    check("flicker: content with lines that stand still", c == 0, s)
    c, s = ask("flicker", d / "tremble.mp4")
    m = re.search(r"box=(\d+),(\d+),(\d+),(\d+)", s)
    check("flicker: finds lines that tremble, and where", c == 1 and m and 360 <= int(m[1]) <= 480, s)
    c, s = ask("flicker", d / "strobe.mp4")
    check("flicker: finds light that goes up and down", c == 1 and "strobing" in s and "UNSAFE" not in s, s)
    c, s = ask("flicker", d / "flashes.mp4")
    check("flicker: finds more than three flashes a second", c == 1 and "UNSAFE" in s, s)

    # soft for a moment
    c, s = ask("focus", d / "blinks.mp4", d / "focus.csv", d / "focus.jpg")
    r = list(csv.DictReader(open(d / "focus.csv")))
    check("focus: finds the half of a wall that turns soft twice, its pictures and the place", c == 1 and [[q[k] for k in ("softer_or_sharper", "first", "last")] for q in r] == [["softer", "20", "21"], ["softer", "44", "47"]]
          and int(r[0]["x"]) == 0 and 240 <= int(r[0]["width"]) <= 320 and int(r[0]["height"]) > 300 and (d / "focus.jpg").exists(), s)
    c, s = ask("flicker", d / "blinks.mp4")
    check("flicker: does not see it, which is why there is a command of its own", c == 0, s)
    c, s = ask("focus", d / "blinks.mp4", d / "focus.csv", d / "focus.jpg", "box=340,0,300,360")
    check("focus box=: content with the other half, and the old sheet is gone", c == 0 and "only inside the box" in s and not (d / "focus.jpg").exists(), s)
    c, s = ask("focus", d / "blinks.mp4", d / "focus.csv", d / "focus.jpg", "from=30", "to=60")
    check("focus from= to=: finds the one in this part, under its own numbers", c == 1 and "1 time: frames 44-47 " in s and "counted from the start of the part" in s, s)
    c, s = ask("focus", d / "pull.mp4", d / "focus.csv", d / "focus.jpg")
    check("focus: content with a wall that turns soft and stays soft, which may be meant", c == 0, s)
    c, s = ask("focus", clean, d / "focus.csv", d / "focus.jpg")
    check("focus: content with the clean film", c == 0, s)

    # stillness
    c, s = ask("holds", clean)
    check("holds: content when something always moves", c == 0, s)
    c, s = ask("holds", d / "frozen.mp4")
    check("holds: finds two and a half seconds without movement", c == 1 and "frames 50-1" in s, s)

    # the voices: three words in a hum, at 0.5, 1.5 and 2.0 seconds, and a pause of 1.2 seconds before a fourth
    t = np.arange(48000 * 5) / 48000
    v = .002 * np.sin(2 * np.pi * 150 * t)
    for at, size in ((.5, .2), (1.0, .5), (1.5, .25), (3.4, .4)):
        v += size * np.exp(-((t - at) / .07) ** 2) * np.sin(2 * np.pi * 220 * t)
    subprocess.run([fc.FF, "-v", "error", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-", str(d / "voice.wav")], input=v.astype("<f4").tobytes(), check=True)
    c, s = ask("accents", d / "voice.wav")
    m = re.findall(r"strongest (\d+), stressed ([\d ]+)", s)
    check("accents: finds two stretches of speech and the loudest word in each", c == 0 and len(m) == 2 and abs(int(m[0][0]) - 24) <= 1 and abs(int(m[1][0]) - 81) <= 1, s)
    (d / "lines.csv").write_text("first,stop,text\n6,30,well well\n30,48,quite\n")
    c, s = ask("accents", d / "voice.wav", d / "lines.csv", d / "accents.csv")
    got = list(csv.DictReader(open(d / "accents.csv")))
    check("accents: takes the lines you give it", c == 0 and [r["text"] for r in got] == ["well well", "quite"] and abs(int(got[1]["strongest"]) - 36) <= 1, s)

    # the finished file
    good = ["frames=168", "fps=24", "size=640x360", "peak=-1"]
    c, s = ask("movie", clean, *good)
    loud = float(m[1]) if (m := re.search(r"loudness (-[\d.]+)", s)) else 0
    check("movie: content with a sound file", c == 0, s)
    c, s = ask("movie", clean, "frames=170", "size=1920x1080", f"loud={loud + 6:.0f}", "captions=yes")
    check("movie: finds a wrong length, size and loudness, and missing captions", c == 1 and all(x in s for x in ("170 wanted", "1920x1080 wanted", "wanted (1 up", "LOOK  no captions")), s)
    c, s = ask("movie", d / "black.mp4")
    check("movie: finds a black frame in the middle, and sound that ends early", c == 1 and "frames 100-100" in s and "before the picture" in s, s)
    c, s = ask("movie", d / "damaged.mp4")
    check("movie: finds damage inside the file", c == 1 and "error" in s, s)
    c, s = ask("movie", d / "cut-off.mp4")
    check("movie: finds a file that stops half way", c == 1 and "the file says 168" in s, s)
    c, s = ask("movie", d / "loud.mp4", "peak=-1")
    check("movie: finds sound that is too high", c == 1 and "over the limit" in s, s)

    # put together right?
    P = [d / f"p{i}.mp4" for i in range(3)]
    c, s = ask("same", clean, *P)
    check("same: content when the parts are all there", c == 0, s)
    c, s = ask("same", d / "lost.mp4", *P)
    check("same: finds one lost picture, and where", c == 1 and "1 missing" in s and "part 2" in s and re.search(r"until film frame 7[678]", s), s)
    c, s = ask("same", d / "swapped.mp4", *P)
    check("same: finds two parts in the wrong order", c == 1 and "part 1 (p0.mp4) starts at film frame 70, but should start at 0" in s, s)

    # pictures for a stranger
    c, s = ask("blind", d / "films/picnic.mp4", d / "out/set-1", 5, 60, 100, "w=640", f"key={d / 'keys/one.csv'}")
    k = list(csv.DictReader(open(d / "keys/one.csv")))
    inside = sorted(p.name for p in (d / "out/set-1").iterdir())
    raw = b"".join(p.read_bytes() for p in (d / "out/set-1").iterdir())
    right = all(read_number(cv2.imread(str(d / "out/set-1" / r["picture"]))) == int(r["frame"]) for r in k)
    check("blind: plain numbers, right key, nothing written into the pictures", c == 0 and inside == ["1.jpg", "2.jpg", "3.jpg"] and len(k) == 3 and right and b"Exif" not in raw and b"picnic" not in raw, s)
    c, s = ask("blind", d / "films/picnic.mp4", d / "out/picnic/set-3", 5)
    check("blind: notices that the path to the folder names the film", c == 1 and "'picnic'" in s, s)
    c, s = ask("blind", clean, d / "wrong-hand-test", 5)
    check("blind: refuses a folder name that gives something away", c == 2, s)
    c, s = ask("blind", clean, d / "set-2", 5, f"key={d / 'set-2/key.csv'}")
    check("blind: refuses to put the key next to the pictures", c == 2, s)
    # the film for somebody who has never seen it
    (d / "said.csv").write_text("first,stop,text\n0,6,Hello\n20,28,again\n40,43,Zoë\n")
    (d / "mine.txt").write_text("1. Who is that?\n\n- Where do they go?\n")
    c, s = ask("first", d / "films/picnic.mp4", d / "set-5", f"words={d / 'said.csv'}", "to=59", "cols=2", "rows=2", "w=320", "about=scene 3 of 7.", f"ask={d / 'mine.txt'}")
    page, key = (d / "set-5/ask.md").read_text(), (d / "KEEP-AWAY-set-5.md").read_text()
    names = sorted(p.name for p in (d / "set-5").iterdir())
    check("first: two pictures a second on pages, one page of questions, the key outside", c == 0 and names == ["ask.md", "page-1.jpg", "page-2.jpg"] and all(str(d.resolve() / "set-5" / x) in page for x in names[1:]), s + str(names))
    check("first: your own questions stand between the story and the four that are always asked", [x[:12] for x in re.findall(r"^\d\. (.*)$", page, re.M)] == ["What happens", "Who is that?", "Where do the", "Every moment", "The best mom", "Stretches wh", "Anything tha"] and "It is scene 3 of 7. Read" in page, page)
    check("first: the key says which picture is what, and has to be filled in before", "| 1 to 4 | 0 to 36 | 0:00.0 | page-1.jpg |" in key and "| 5 to 5 | 48 to 48 | 0:02.0 | page-2.jpg |" in key and "before you read an answer" in key, key)
    sheet = cv2.imread(str(d / "set-5/page-1.jpg")).astype(int)
    cell = lambda i: sheet[(i // 2) * 214:(i // 2) * 214 + 210, (i % 2) * 324:(i % 2) * 324 + 320]
    lit = [int((cell(i)[180:, 98:].max(2) > 150).sum()) for i in range(4)]                    # letters in the strip below the picture
    check("first: a word stands once, under the picture on which it begins", lit[0] > 40 and lit[1] > 40 and lit[2] == 0 and lit[3] > 30, lit)
    check("first: the pictures are the right ones", [read_number(np.uint8(cell(i)[:180])) for i in range(4)] == [0, 12, 24, 36], [read_number(np.uint8(cell(i)[:180])) for i in range(4)])
    (d / "said.srt").write_text("1\n00:00:01,000 --> 00:00:02,000\n<i>One two</i>\nthree\n")
    H = fc.heard(str(d / "said.srt"), fc.Source(clean))
    check("first: the words of a caption are spread over it by their length", [x for *_, x in H] == ["One", "two", "three"] and abs(H[0][0] - 24) < .1 and abs(H[2][0] - (24 + 24 * 8 / 14)) < .1 and abs(H[2][1] - 48) < .1, H)
    c, s = ask("first", clean, d / "whodunit")
    check("first: refuses a folder name that gives something away", c == 2 and "set-1" in s, s)
    c, s = ask("first", d / "films/picnic.mp4", d / "out/picnic/set-6", "to=30")
    check("first: notices that the path to the folder names the film", c == 1 and "'picnic'" in s and "without any words" in s, s)
    (d / "mine.txt").write_text("a?\nb?\nc?\nd?\ne?\n")
    c, s = ask("first", clean, d / "set-7", f"ask={d / 'mine.txt'}")
    check("first: more than four questions of your own tell too much", c == 2 and "At most four" in s and not (d / "set-7").exists(), s)
    # the page
    (d / "film.json").write_text(json.dumps(dict(title="Pic <nic> & more", chapters=[dict(at=0, name="One"), dict(at="f88", name="Two")], changes=[dict(at=["0:01.5", "f100"], text="A </script> hand")], unsure=["Is it clear?"])))
    (d / "c.srt").write_text("1\n00:00:01,000 --> 00:00:04,500\nHello\n")
    said = io.StringIO()
    with redirect_stdout(said):
        try:
            c = screening.main([str(d / "clean.mp4"), str(d / "page"), str(d / "film.json"), "limit=0.2", "height=240", f"captions={d / 'c.srt'}"])
        except SystemExit as e:
            c = e.code
    s = said.getvalue()
    page = (d / "page/index.html").read_text() if c == 0 else ""
    data = json.loads(re.search(r'type="application/json">(.*?)</script>', page, re.S)[1]) if page else dict(parts=[], captions=[])
    P = data["parts"]
    exact = all(read_number(a) == p["first"] + f for p in P for f, a in fc.Source(d / "page" / p["src"]).grab([0, p["count"] - 1], 640).items())
    check("screening: parts under the size limit, cut at the chapter, exact to the frame", c == 0 and len(P) > 1 and 88 in [p["first"] for p in P] and exact and sum(p["count"] for p in P) == n and all((d / "page" / p["src"]).stat().st_size < 200000 for p in P), s + str(P))
    check("screening: words are safe, captions are there, nothing is asked from outside", "Pic &lt;nic&gt; &amp; more</title>" in page and data["captions"] == [[1.0, 4.5, "Hello"]] and data["changes"][0]["at"] == [36, 100] and not re.search(r"https?://|{{", page), s)
    # everything at once
    c, s = ask("all", d / "hand.mp4", d / "look")
    form = (d / "look/look.md").read_text() if (d / "look/look.md").exists() else ""
    check("all: a form with every shot and every cut, and the pictures it names", c == 1 and all(f"| {a - 1} / {a} |" in form for a in CUTS[1:-1]) and form.count("| 40-87 |") == 3 and "frame 60" in form
          and all((d / "look" / x).exists() for x in set(re.findall(r"`([a-z]+[-0-9]*\.jpg)`", form))), s + form[:900])
    c, s = ask("all", d / "hand.mp4", d / "look")
    check("all: does not write into a folder that is in use", c == 2 and "not an empty folder" in s, s)
    c, s = ask("all", d / "folder", d / "look2")
    check("all: works for a folder of pictures", c == 1 and "| 39 / 40 |" in (d / "look2/look.md").read_text(), s)
    c, s = ask("all", d / "folder", d / "look3", "fps=0.05")
    check("all: sends a long film to the single commands", c == 2 and "up to 5 minutes" in s and not (d / "look3").exists(), s)
    print(f"{sum(RESULT)} of {len(RESULT)} passed in {time.time() - t0:.0f} s.")
    print("This proves that every check finds one plain fault and leaves one clean film alone. It does not prove that it finds every fault in a real film.")
    return 0 if all(RESULT) else 1


if __name__ == "__main__":
    if len(sys.argv) > 1:
        if Path(sys.argv[1]).exists() and any(Path(sys.argv[1]).iterdir()):
            raise SystemExit("KEEPDIR has to be a new or an empty folder.")
        Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
        raise SystemExit(main(Path(sys.argv[1]).resolve()))
    with tempfile.TemporaryDirectory(prefix="set-") as t:
        raise SystemExit(main(Path(t).resolve()))
