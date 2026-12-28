"""Two neighbouring pictures of a shot, where it changes most: does somebody appear, vanish, change the side or the size? Works for any film. Page: systems/2-state.md"""
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np

import moving
from attempts import side_by_side
from material import Material, card, read

FAR = 8                                                       # pictures between two places that are looked at


def places(M, s):
    """The pictures of a shot before which something may jump: where the table lets somebody come, go or change, and where most changes."""
    n = s["n"]
    if not M.made:
        small = M.small().astype(float)
        if not len(small) or n < 3:
            return []
        d = np.abs(np.diff(small[s["first"]:s["first"] + n], axis=0))
        d = d.max(1) + 4 * d.mean(1)                           # a small thing that pops counts beside a camera that travels
    else:
        d, known = np.zeros(max(n - 1, 0)), {}
        for r in s["row"].get("people", ()):
            mark(d, r.get("enters", 0), r.get("leaves", 0))
            file = M.take_file(r.get("take", ""))
            if file.exists() and r.get("who"):
                if file not in known:
                    known[file] = moving.tracks(moving.read(file)).get(r["who"])
                T = known[file]
                for i, x in enumerate(sum(moving.steps(q) for q in T.J.values()) if T else ()):
                    f = int(T.rows[i + 1] + r.get("from", 0))
                    if r.get("enters", 0) < f < min(n, r.get("leaves", n)):
                        d[f - 1] += x
        for r in s["row"].get("things", ()):
            mark(d, r.get("from", 0), r.get("until", 0))
    out = []
    for i in np.argsort(-d):
        if d[i] <= 0 or len(out) == 2 or out and d[i] < .5 * d[out[0] - 1]:
            break
        if all(abs(i + 1 - f) >= FAR for f in out):
            out.append(int(i) + 1)
    return out


def mark(d, *when):
    for f in when:
        if isinstance(f, (int, float)) and 0 < f <= len(d):
            d[int(f) - 1] += 100


def pair(P, s, f, file):
    return str(card(file, [P[s, f - 1], P[s, f]], across=1, letters=["1", "2"]))


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        F = places(M, M.shot(p.key))
        P = M.pictures([(p.key, g) for f in F for g in (f - 1, f)], wide=900) if F else {}
        out += [{"key": f"{p.key}-{f:03d}", "piece": p.key, "shot": p.key, "seconds": p.seconds, "file": pair(P, p.key, f, Path(folder) / f"pops-{p.key}-{f:03d}.jpg")} for f in F if (p.key, f - 1) in P and (p.key, f) in P]
    return out


def planted(folder):
    """Pairs of the example film. In the faulty ones the second picture comes from a table in which one person is changed."""
    home = Path(tempfile.mkdtemp(prefix="pops-")) / "film"
    shutil.copytree(Path(__file__).resolve().parents[2] / "assets" / "example-film", home, ignore=shutil.ignore_patterns("*.mp4", "out"))
    table = side_by_side(json.loads((home / "film.json").read_text(encoding="utf-8")))
    (home / "film.json").write_text(json.dumps(table), encoding="utf-8")
    good = [("101", 60), ("101", 100), ("101", 30), ("102", 20), ("102", 26), ("102", 60), ("103", 40), ("103", 134), ("103", 142), ("104", 12), ("104", 24), ("104", 90)]
    bad = [("101", 100, "ben", "gone", 0, 1), ("104", 60, "ben", "gone", 0, 1), ("101", 60, "ann", "gone", 0, 1), ("102", 60, "ben", "mirror", 0, 3), ("101", 40, "ben", "mirror", 0, 3), ("103", 60, "ann", "size", 1.15, 2),
           ("102", 40, "ben", "size", 1.25, 2), ("104", 100, "ben", "move", 260, 2), ("101", 130, "ann", "move", 110, 2), ("104", 30, "ann", "mirror", 0, 3)]
    M, out, large = Material(home), [], {}
    for s, f, who, how, *_ in bad:
        if how == "size":
            shot = M.machine.shot(s)
            shot.arrange(1.)
            large[s, who] = next(p.size for p in shot.persons if p.who == who)
            shot.forget()
    P = M.pictures([(s, g) for s, f, *_ in good + bad for g in (f - 1, f)], wide=900)
    for n, (s, f) in enumerate(good, 1):
        out.append(({"key": str(n), "file": pair(P, s, f, Path(folder) / f"pops-{n}.jpg")}, {}))
    for n, (s, f, who, how, much, answer) in enumerate(bad, len(good) + 1):
        t = json.loads(json.dumps(table))
        row = next(r for r in t["shots"] if r["shot"] == s)
        if how == "gone":
            row["people"] = [p for p in row["people"] if p["who"] != who]
        for p in row["people"]:
            if p["who"] == who and how == "mirror":
                p["mirror"] = not p.get("mirror", False)
            if p["who"] == who and how == "move":
                p["stands"] = [p["stands"][0] + much, p["stands"][1]]
            if p["who"] == who and how == "size":
                p["size"] = round(large[s, who] * much, 1)
        (home / "film.json").write_text(json.dumps(t), encoding="utf-8")
        Q = Material(home).pictures([(s, f)], wide=900)
        out.append(({"key": str(n), "file": pair({**P, (s, f): Q[s, f]}, s, f, Path(folder) / f"pops-{n}.jpg")}, {"same": [answer]}))
    shutil.rmtree(home.parent)
    return out
