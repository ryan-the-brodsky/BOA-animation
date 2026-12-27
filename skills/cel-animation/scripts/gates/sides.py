"""Program gate, before anything is drawn: who stood left stands right after a cut, or two people who talk look the same way."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import board
from plans import scenes, told
from material import read

ASIDE = 15                                                     # degrees: less than that is a face from the front, it looks at nobody (board.py, turned_away)
APART = .5                                                     # heads between two people: nearer than that nobody stands left or right of the other


def turn(m, row):
    """To which side the head looks at the start of this take: degrees, right is more. None if the chart does not say it."""
    c = read(m.home / "charts" / f"{row.get('take')}.json")
    t = ((c or {}).get("seen") or {}).get("looks")
    return None if t is None else t * (-1 if row.get("mirror") else 1)


def goes(m, row):
    """Does this person walk in the shot, in the first take or in one that comes "then"?"""
    C = [read(m.home / "charts" / f"{name}.json") or {} for name in [row.get("take"), *(q[1] for q in row.get("then", ()) if len(q) > 1)]]
    return "way" in row or any(c.get("kind") in ("walk", "run") or "walk" in c or "run" in c for c in C)


def look(m, pieces):
    out = {}
    for p, c in scenes(m, pieces):
        bad, left, moved = [], {}, set()                       # left[a, b] = (is a left of b, shot)
        for i, s in enumerate(c.shots):
            u, rows = c.setup(i), {q["who"]: q for q in reversed(c.rows(i))}
            place = (u.get("place"), u.get("line"))
            at = {w: q["stands"][0] for w, q in rows.items() if "stands" in q}
            size = lambda w: u.get("heads", {}).get(w, .1) * u["camera"][2] * 9 / 16 if isinstance(u.get("camera"), list) else 100
            pairs = [(a, b) for a in at for b in at if a < b and abs(at[a] - at[b]) > APART * size(a)]
            for a, b in pairs:
                now, old = at[a] < at[b], left.get((place, a, b))
                if old and old[0] != now and s.get("reason") != "WHERE" and not {a, b} & moved:
                    l, r = (a, b) if now else (b, a)
                    bad.append((2, f"{c.name(i)}: {l} stands left of {r}, but in {c.name(old[1])} it was the other way round, and nobody has seen them change places. "
                                   "Put the camera back on its side of the two, or show how they change places."))
                left[place, a, b] = now, i
            moved = {w for w, q in rows.items() if goes(m, q)} | (moved - set(at))
            order = {(a, b): v[0] for (q, a, b), v in left.items() if q == place}
            # who is alone in the picture looks to where the other one is
            here = c.seen(i)
            if i and len(here) == 1 and len(c.seen(i - 1)) == 1 and here != c.seen(i - 1) and c.setup(i - 1).get("place") == u.get("place"):
                a, b = next(iter(c.seen(i - 1))), next(iter(here))
                qa, qb = next((q for q in c.rows(i - 1) if q["who"] == a), {}), rows.get(b, {})
                ta, tb = turn(m, qa), turn(m, qb)
                if ta is not None and tb is not None and min(abs(ta), abs(tb)) > ASIDE and ta * tb > 0 and any(q["who"] in (a, b) and c.shots[i - 1]["first"] <= q["first"] < s["stop"] for q in c.lines):
                    bad.append((2, f"{c.name(i - 1)} and {c.name(i)}: {a} and {b} talk to each other, but both look to the {'right' if ta > 0 else 'left'}. Turn one of them round (\"looks\" in the chart), or put one on the other side."))
            for w, q in rows.items():                          # the eyes, where the storyboard moves them
                other = {b if a == w else a: (a == w) == v for (a, b), v in order.items() if w in (a, b)}
                if len(other) != 1:
                    continue
                to, o = (1 if next(iter(other.values())) else -1), next(iter(other))
                E = [(f, v["look"][0]) for f, v in q.get("changes", ()) if isinstance(v, dict) and isinstance(v.get("look"), list)]
                for q_ in c.lines:
                    if q_["who"] != w or not s["first"] <= q_["first"] < s["stop"]:
                        continue
                    e = [x for f, x in E if isinstance(f, (int, float)) and f <= q_["first"] - s["first"] + 4]
                    if e and e[-1] * to <= -.5:
                        bad.append((1, f"{c.name(i)}: {w} speaks and looks to the {'right' if e[-1] > 0 else 'left'}, but {o} is on the {'right' if to > 0 else 'left'}. Does {w} speak to somebody else, or into the air?"))
        out[p.key] = told(bad)
    return out
