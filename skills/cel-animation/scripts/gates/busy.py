"""How much moves at the same time while somebody speaks? The eye follows one thing. Page: systems/6-acting-and-voice.md"""
import numpy as np

import moving

MOVES = .02           # heads a part goes in one picture: less is breath
PEOPLE = .25          # share of the speaking time in which more than one body moves arm, trunk or legs. A rule of the trade (not at the same time), the number is ours, not measured in studio films: 0.00 in the three shots with talk of the example film
PARTS = .5            # share of it in which one body moves four parts or more at once. 0.00 in the same shots, so this one only says look
LEAST = 12            # pictures


def moving_parts(M, s, r, f0, f1, known):
    """{part: moves on picture f (True/False)} for one row of the table; None if there is no take with joints."""
    file = M.take_file(r.get("take", ""))
    if not file.exists():
        return None
    if file not in known:
        t = moving.read(file)
        known[file] = moving.Track(t, r["who"]) if r["who"] in t.get("people", {}) else None
    T = known[file]
    n = f1 - f0
    there = (np.arange(f0, f1) >= r.get("enters", 0)) & (np.arange(f0, f1) < r.get("leaves", 10 ** 9))
    if T is None or not T.ok or not there.any():
        return {}, there
    own = np.arange(f0, f1) - r.get("from", 0)
    speed = {}
    for k, w in (("trunk", ("neck", "hips middle")), ("head", ("skull on neck", "neck")), ("left arm", ("left wrist", "left shoulder")), ("right arm", ("right wrist", "right shoulder")), ("legs", ("left ankle", "hips middle")), ("legs 2", ("right ankle", "hips middle"))):
        q = T.world[w[0]] - T.world[w[1]]
        gap = np.diff(T.rows)
        v = moving.steps(q) / gap                               # heads in a picture, over the time until the drawing comes
        at = np.searchsorted(T.rows, own, side="left") - 1
        go = np.zeros(n, bool)
        ok = (at >= 0) & (at < len(v)) & there
        go[ok] = (v[at[ok]] > MOVES) & (gap[at[ok]] <= moving.STEP)
        speed[k] = go
    speed["legs"] = speed["legs"] | speed.pop("legs 2")
    return speed, there


def look(M, pieces):
    out, known = {}, {}
    for p in pieces:
        s = M.shot(p.key)
        rows = [r for r in s["row"].get("people", ()) if r.get("take")]
        talk = [(max(0, int(q["at"])), min(s["n"], int(q["at"] + (q["for"] or 2 * M.fps)))) for q in s["says"]]
        if not rows or not talk:
            continue
        bodies, most, count = [], [], 0
        for a, b in talk:
            if b <= a:
                continue
            by = {}
            for r in rows:
                if (q := moving_parts(M, s, r, a, b, known)) and q[0]:
                    old = by.setdefault(r["who"], {k: np.zeros(b - a, bool) for k in q[0]})
                    for k, v in q[0].items():
                        old[k] |= v
            big = [np.any([v for k, v in q.items() if k != "head"], axis=0) for q in by.values()]
            bodies.append(np.sum(big, axis=0) if big else np.zeros(b - a, int))
            most.append(np.max([np.sum(list(q.values()), axis=0) for q in by.values()], axis=0) if by else np.zeros(b - a, int))
            count += b - a
        if not count:
            continue
        two, four = int(np.sum(np.concatenate(bodies) > 1)), int(np.sum(np.concatenate(most) >= 4))
        q = {"numbers": {"two bodies": round(two / count, 2), "four parts": round(four / count, 2)}, "weight": 0, "say": ""}
        if two >= LEAST and two / count > PEOPLE:
            q.update(weight=2, say=f"while somebody speaks more than one body moves for {two / count * 100:.0f} percent of the time ({two} pictures): the eye does not know where to look. Let the one who matters move, the others hold their pose and answer afterwards")
        elif four >= LEAST and four / count > PARTS:
            q.update(weight=1, say=f"while somebody speaks trunk, head, arms and legs of one person move at once for {four / count * 100:.0f} percent of the time. One gesture for one thought: let the rest be quiet")
        out[p.key] = q
    return out
