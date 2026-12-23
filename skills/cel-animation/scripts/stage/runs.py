"""runs.py: a run of any length for every body, out of one recorded round of two steps.

In a chart it is one line, and no drawings:   "run": {"for": 72, "on": 1}
    for      pictures the run lasts
    on       2 drawings on twos; 1 a new drawing on every picture: always when the camera goes with the runner, otherwise the runner trembles in the picture
    phase    0 to 1: where in the round it begins (0 the left foot has just landed, .5 the right one). Two runners never have the same
    start    metres before (-) or behind the mark on picture 0
    round    pictures of two steps. By itself 12 for a child and 16 for a grown-up, so that every landing is on a beat of two
The way follows from the body: a grown man makes about 1.9 metres with two steps, 2.9 metres a second. The foot that carries is nailed to the ground.
What this moment needs otherwise goes into "curves" beside it: {"hyaw": 40} looks over the left shoulder, {"hnod": 15} looks at the ground (words: REST in doll.py).
The idea to repeat the round of the shelf's "runs, trips and falls" for anybody came from the second trial of this skill by a stranger."""
import math

PARTS, STEP = 12, 1.296                                        # pictures and metres of the recorded round, for the leg of the movement file
WORDS = {"for", "on", "phase", "start", "round"}


def length(leg, big):
    return max(12, 4 * round(PARTS * math.sqrt(big) / 4))


def metres(run, leg, m):
    """How far it goes in all."""
    big = leg / m["leg"]; return run["for"] / (run.get("round") or length(leg, big)) * STEP * big


def curves(m, leg, run):
    """m: the movement of the shelf, leg: height of the hips of this body. -> joint curves for doll.py."""
    big, c, n = leg / m["leg"], m["curves"], run["for"]
    P = run.get("round") or length(leg, big); go, first, start = STEP * big, run.get("phase", 0) * P, run.get("start", 0); rounds = range(-1, int((n + first) // P) + 3)
    at = lambda r, i: round((r * PARTS + i) * P / PARTS - first, 3); there = lambda t: start + (t + first) / P * go
    lay = lambda v, shift=0, k=1.: [[at(r, i), round(v[(i + shift) % PARTS] * k, 4)] for r in rounds for i in range(PARTS)]
    out = {k: lay(c[k]) for k in ("tilt", "bend", "lean", "turn")}; out["z"] = lay(c["z"], 0, big)
    for k in ("th", "bn", "ft", "ua", "fa", "uo", "fo", "ts"): out[k + "R"], out[k + "L"] = lay(c[k + "R"]), lay(c[k + "R"], 6)      # the left side is the right one, half a round later
    out["twist"] = lay([-8, 0, 9, 13, 12, 8, 8, 0, -9, -13, -12, -8])
    out["s"] = [[-2 * P, round(there(-2 * P), 4), go / P], [n + 40, round(there(n + 40), 4), go / P]]
    out.update(hyaw=0, hnod=4, fcL=round(c["fcL"][0] * big, 4), fcR=round(c["fcR"] * big, 4))
    for x, lands in ("R", 6), ("L", 0):
        out.update({"palm" + x: 15, "wrist" + x: 4, "fist" + x: .75, "to" + x: 1, "fy" + x: 6}); before = (c["fs" + x][lands] - c["s"][lands]) * big; nail, how = [], []
        for r in rounds:
            t, s = at(r, lands), 0; s = round(there(t) + before, 4)
            nail += [[round(t - 3, 3), s, "flat"], [round(t + 6, 3), s, "flat"]]; how += [[round(t - .7, 3), 0], [t, 1], [round(t + 4 * P / 16, 3), 1], [round(t + 5.4 * P / 16, 3), .85], [round(t + 6.7 * P / 16, 3), 0]]
        out["fs" + x], out["pinf" + x] = nail, how
    return out
