"""The heavy measurements of a printed film: each is made once for each movie and list of shots, and kept in FILM/out/line/measured. No gate by itself; printed.py asks it.

    measured(M, "stats")     filmstats.py: life, camera and cuts of every shot          "frames"   small pictures of the whole film, where a drawing is new, what is black
    measured(M, "pops")      also steps, slides, stiff, flicker of filmcheck.py         "strobe"   strobe.py: light that pumps, paper that jumps
    measured(M, "flash")     flashtest.py: every second with too many flashes

Two gates that need the same measurement at the same time: one measures, the other waits."""
import contextlib
import csv
import fcntl
import io
import json
import shutil
import sys

import numpy as np

import filmcheck
import filmstats
import flashtest
import line
import strobe
from material import read, sha, write


def edges(M):
    """[(shot, first picture in the film, the one after the last)]"""
    return [(s["shot"], s["first"], s["first"] + s["n"]) for s in M.shots()]


def measured(M, what):
    known = M.__dict__.setdefault("_measured", {})
    if what not in known:
        movie, E = line.printed(M), edges(M)
        d = M.out / "measured" / sha(line.file_mark(M, movie), E)
        d.mkdir(parents=True, exist_ok=True)
        with open(d / f"{what}.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not (d / f"{what}.json").exists():
                table = d / f"{what}.shots.csv"
                table.write_text("shot,first,stop\n" + "".join(f"{s},{a},{b}\n" for s, a, b in E), encoding="utf-8")
                with contextlib.redirect_stdout(io.StringIO()) as said:
                    try:
                        got = globals()[f"_{what}"](M, movie, E, d, table)
                    except SystemExit:
                        raise line.Wrong(f"{what} could not be measured in {movie.name}: {said.getvalue().strip()[-300:]}") from None
                write(d / f"{what}.json", got, default=float)
                for old in sorted((q for q in d.parent.iterdir() if q != d), key=lambda q: -q.stat().st_mtime)[1:]:      # this film and the one before: older ones go
                    shutil.rmtree(old, ignore_errors=True)
        known[what] = read(d / f"{what}.json")
        known[what, "folder"] = d
    return known[what]


def folder(M, what):
    measured(M, what)
    return M._measured[what, "folder"]


def _stats(M, movie, E, d, table):
    filmstats.measure(str(movie), "film", 0., 1e9, str(d), False, edges=[a for _, a, _ in E[1:]])
    j = json.loads((d / "film.json").read_text())
    k = .8 if j["film"]["pulled"] else 1
    j["shots"] = [{**s, "shot": min(E, key=lambda e: abs(e[1] * k - s["first"]))[0]} for s in j["shots"]]
    with open(d / "film.cuts.csv", newline="") as f:
        cuts = list(csv.DictReader(f))
    return {"film": {q: j["film"][q] for q in ("fps", "pulled", "seconds", "pictures", "jumps_in_place")}, "shots": j["shots"], "values": filmstats.values(str(d), "film"),
            "cuts": [{**c, "from": j["shots"][int(c["cut"]) - 1]["shot"], "to": j["shots"][int(c["cut"])]["shot"], "goes back to": j["shots"][int(c["back_to"])]["shot"] if c["back_to"] else ""} for c in cuts]}


def _table(command, M, movie, d, table):
    out = d / f"{command}.csv"
    if filmcheck.COMMANDS[command]([str(movie), str(table), str(out), str(d / f"{command}.jpg")]) > 1:
        raise SystemExit(2)
    with open(out, newline="") as f:
        return list(csv.DictReader(f))


_pops, _steps, _slides, _stiff = ((lambda M, movie, E, d, table, c=c: _table(c, M, movie, d, table)) for c in ("pops", "steps", "slides", "stiff"))


def _flicker(M, movie, E, d, table):
    filmcheck.flicker([str(movie), str(table), f"out={d / 'flicker.csv'}"])
    with open(d / "flicker.csv", newline="") as f:
        return list(csv.DictReader(f))


def _strobe(M, movie, E, d, table):
    return [{k: q[k] for k in ("name", "first", "last", "n", "level", "most", "box")} for q in strobe.look([(0, str(movie), 0, None)])[1]]


def _frames(M, movie, E, d, table):
    import cv2
    src = filmcheck.Source(movie)
    w, h = src.size(480)
    small, new, dark, old = [], [], [], None
    for _, im in src.read(w, h):
        x = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (3, 3), 0)
        new.append(old is None or int((cv2.absdiff(x, old) > 9).sum()) >= 12)
        dark.append(float(np.percentile(x, 99.5)) < 14)
        small.append(filmcheck.thumb(im))
        old = x
    np.save(d / "small.npy", np.stack(small))
    return {"n": len(small), "new": "".join("01"[q] for q in new), "dark": "".join("01"[bool(q)] for q in dark)}


def small(M):
    """Every picture of the film, 64 x 36, in colour."""
    return np.load(folder(M, "frames") / "small.npy", mmap_mode="r")


def _flash(M, movie, E, d, table):
    return [[int(a), int(b), int(n), round(float(share), 3), name] for a, b, n, share, name in flashtest.spans(small(M), M.fps)]
