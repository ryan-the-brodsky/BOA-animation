#!/usr/bin/env python3
"""The gate that tells drawn movement from traced movement (gates/rotoscope.py): recorded people who are played evenly must be named, the same people from pose to pose and the takes of the example film must pass.
Then the cards of the question "filmed". Some ten seconds, costs nothing."""
if __name__ == "__main__":
    import right_python; right_python.go()
import copy
import json
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import filmed, line, moving, rotoscope as R

FILM, bad = HERE.parent / "assets" / "example-film", 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


print("Recorded people (assets/natural/real.npz)")
W = [(t, R.seen(X, 37 * i % 90)) for i, (_, t, X) in enumerate(R.recorded())]
ok("more than two hundred stretches of four seconds", len(W) > 200, len(W))
for on, least in (1, 85), (2, 75), (3, 55):
    V = [R.judge(*R.played(t, X, on)) for t, X in W]
    k = 100 * np.mean([w == 2 for w, o in V if o["way"] >= R.WAY])
    ok(f"a new drawing on every {('', '', '2nd ', '3rd ')[on]}picture: at least {least} of 100 are named", k >= least, f"{k:.0f}")
for beat in 12, 8:
    k = 100 * np.mean([R.judge(*R.posed(t, X, beat))[0] == 2 for t, X in W])
    ok(f"the same people from pose to pose, a pose on every {beat}th picture: at most 2 of 100", k <= 2, f"{k:.0f}")

print("Somebody who turns round")
man = lambda a: np.stack([np.stack([np.cos(a + p) * r, np.full_like(a, h)], -1) for p, r, h in ((0, .1, -1), (0, .4, -.95), (3.14, .4, -.95), (0, .5, -.6), (3.14, .5, -.6), (.4, .6, -.3), (3.5, .6, -.3), (0, .2, 0), (3.14, .2, 0), (0, .2, .8), (3.14, .2, .8), (0, .2, 1.6), (3.14, .2, 1.6))], 1)
slow, twos, threes, full = [0, .02, .05, .09, .5, .93, .97, 1.], np.arange(0, 96, 2), np.arange(0, 96, 3), 2 * np.pi
said = lambda T, a: R.judge(T, man(a), 96, np.degrees(a))[0]
ok("30 drawings a turn, nearly alike: a turntable", said(twos, np.cumsum(full / 30 * (1 + .12 * np.sin(np.arange(48))))) == 2)
ok("two views that stand and a quick way between them pass", said(np.arange(0, 96, 4), np.array([(i // 8 + slow[i % 8]) * np.pi for i in range(24)])) == 0)
ok("a turn in eight drawings passes", said(threes, np.arange(32) * full / 8) == 0)
ok("a loop of four drawings passes", said(threes, np.tile(np.sin(np.arange(4) / 4 * full + .3) * .8, 8)) == 0)

print("Takes")
take = lambda n: (moving.read(FILM / "takes" / f"{n}.json.gz"), json.loads((FILM / "charts" / f"{n}.json").read_text()))
names = lambda t, c: " ".join(f[2] for T in moving.tracks(t).values() for f in R.found(t, T, c) if f[0] > 1)
for n in "ann-takes-it-in", "ann-turns", "ann-stands-up", "ben-looks-up", "ben-reads-watch":
    ok(f"{n} passes", not names(*take(n)), names(*take(n)))


def danced(t, X, T):
    """A take of the example film whose person does what somebody in the table does."""
    q, c = copy.deepcopy(take("ben-reads-watch")[0]), {"who": "ben", "kind": "gesture"}
    p, one = q["people"]["ben"], q["people"]["ben"]["drawings"][0]
    p["rows"], p["drawings"], q["length"], q["touch"] = [int(v) for v in T], [], int(T[-1]) + 6, {}
    for Y in R.at(t, X, np.asarray(T) / 24.) * 2.4 * p["head"]:
        j = dict(zip(R.JOINTS, Y.tolist()))
        j["hips middle"] = [(a + b) / 2 for a, b in zip(j["left hip"], j["right hip"])]
        p["drawings"].append({**one, "joints": {**one["joints"], **j}})
    return q, c


T = np.arange(0, 92, 2)
named = [names(*danced(t, X, T)) for t, X in W[::12]]
ok("a recording that somebody has put into a take is named in most cases, with words", np.mean([bool(n) for n in named]) > .6 and any("somebody has filmed" in n for n in named), np.mean([bool(n) for n in named]))
q, c = next(danced(t, X, T) for (t, X), n in zip(W[::12], named) if n)
ok("a walk is not asked", not names(q, {**c, "kind": "walk"}))
ok("and with a reason in the chart it passes", not names(q, {**c, "without": {"rotoscope": "he walks in his sleep"}}))

print('The line and the question "filmed"')
S, G = line.table()
ok("the line knows the gate and the question, both at the station of the movements", G.get("rotoscope", {}).get("station") == G.get("filmed", {}).get("station") == "motion")
with tempfile.TemporaryDirectory() as d:
    P = filmed.planted(d)
    form = json.loads((HERE.parent / "assets" / "forms" / "filmed.json").read_text(encoding="utf-8"))
    ok("twelve traced and twelve drawn ones", [sum(bool(t) for _, t in P), sum(not t for _, t in P)] == [12, 12], [sum(bool(t) for _, t in P), len(P)])
    ok("every card is a picture", all(Path(c["file"]).stat().st_size > 9000 for c, _ in P))
    ok("and the right answers stand in the form", all(0 < i < len(next(a for a in form["ask"] if a["id"] == k)["answers"]) for _, t in P for k, v in t.items() for i in v))
print("ALL GOOD" if not bad else f"BAD: {bad}")
sys.exit(bool(bad))
