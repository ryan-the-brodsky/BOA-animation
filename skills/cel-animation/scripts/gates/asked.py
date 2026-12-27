"""Gates that ask the film machine about a film of this skill before it is printed: what `night.py check` and `board.py film` have always said and nobody had to answer. One result for each shot and each cut,
with the pictures. A question that was answered in the storyboard ("meant": {"still": "the silence is the joke"}) is not asked again."""
import re

import numpy as np

import board
from material import card
from night import checks
from registered import AWAY, moved

FAULT = {"stops", "missing", "jumps", "join", "gone", "posture", "hovers", "grasp", "inside", "head", "chin", "ends", "empty", "edge", "covered", "flips", "horizon", "same", "still", "rough", "approved"}      # the others are questions
BACK = {**dict.fromkeys("join hand mouth unfinished late still".split(), "motion"), **dict.fromkeys("stops missing rough approved ends".split(), "drawing"), **dict.fromkeys("edge grows horizon".split(), "place")}      # everything else is the camera or the staging: plan
ORDER = "plan pose drawing motion place shot sound".split()
SIZE = .85, 1.18               # a head may differ so much from the form, as in board.py
BUSY = .6, 2.5                 # GUESS: a listener whose body moves for more than this share of a line of at least so many seconds


def _whose(q):
    """The station that can repair a finding (weight, kind, picture, words)."""
    return "sound" if "how it sounds" in q[3] else "plan" if q[1] == "missing" and q[3].startswith(("the clip on", "the effect ")) else BACK.get(q[1], "plan")      # both stand in the storyboard


def _result(M, gate, key, found, pictures):
    """found: [(weight, kind, picture, words)], the worst first. An order goes to one person: only what the same station can repair is said now, the rest comes up when that is done."""
    top = max(q[0] for q in found)
    mine = min((_whose(q) for q in found if q[0] == top), key=ORDER.index)
    found = [q for q in found if _whose(q) == mine]
    found = sorted(found, key=lambda q: (-q[0], checks.WEIGHT.index(q[1]) if q[1] in checks.WEIGHT else 99))
    worst = [q for q in found if q[0] == found[0][0]]
    P = pictures(found[:4])
    return {"weight": found[0][0], "say": ". ".join(f"Picture {f}: {t}" for _, _, f, t in found[:4]) + (f". And {len(found) - 4} more: night.py check" if len(found) > 4 else ""), "numbers": {"kinds": sorted({q[1] for q in found})},
            "picture": str(card(M.out / "looks" / f"{gate}-{key}.jpg", [p for p, _ in P], across=2, letters=[t for _, t in P])), "back": mine}


def _cuts(M):
    """{shot: [Finding]} of everything that happens at a cut, {shot: {who: height of the head}}, {shot: the shot it was compared with}"""
    F, known, before, places, out, sizes, beside = M.machine, {}, None, {}, {}, {}, {}
    for s in F.shots:
        s.layout(checks.SMALL)
        last = before
        before, known, out[s.name] = checks.between(F, before, s, known, places)
        checks.remember(places, before, known)
        sizes[s.name], beside[s.name] = before.sizes, before.since or (last.name if last else None)
        s.forget()
    return out, sizes, beside


def _meant(s):
    return s.row.get("meant", {})


def shots(M, P):
    F, out, want = M.machine, {}, {p.key for p in P}
    pace = checks.pace(F, _cuts(M)[1])
    boards = dict((f.stem, b) for f, b in M.boards())
    for s in F.shots:
        if s.name not in want:
            continue
        found = [(2 if q.kind in FAULT else 1, q.kind, q.frame, q.text) for q in checks.one_shot(F, s) + [q for q in pace if q.shot == s.name] if q.kind not in _meant(s) and not (q.kind == "missing" and ("no drawing of the" in q.text or "is not drawn yet" in q.text or "is not recorded" in q.text))]      # places, things and takes have gates of their own
        found += [(w, k, f, t) for w, k, f, t in _promised(M, F, s, boards) if k not in _meant(s)]
        s.forget()
        if found:
            out[s.name] = _result(M, "asked", s.name, found, lambda Q, n=s.name: [(im, f"{n} / {f}") for (_, f), im in M.pictures([(n, f) for f in sorted({q[2] for q in Q})], 640).items()])
    return out


def _promised(M, F, s, boards):
    """Is a head as large as the form says, does somebody sit who is said to sit? Until now board.py measured it, said it, and went on."""
    me = M.shot(s.name)
    setup = boards.get(me["scene"], {}).get("setups", {}).get(me["setup"])
    if not setup:
        return []
    s.layout(checks.SMALL)
    out, real = [], {}
    for p in s.persons:
        out += [(1, "late", 0, t) for t in (board.trembles(s, p), board.outside(s, p)) if t]
        for f in (0, s.n // 2, s.n - 1):
            if p.there(f):
                x, y, k = checks.head_of(s, p, f)
                if checks.inside(x, y, k, F.w, F.h) > .5:
                    real[p.who] = k / F.h, f
                    break
        if hasattr(p, "hips_high"):
            for says, f in (me["begins"], 0), (me["ends"], s.n - 1):
                if not p.there(f):
                    continue
                how, high = says.get(p.who) or "", p.hips_high(f)
                a, z = next((v for k, v in board.POSTURE.items() if k in how), (-9, 99))
                if not a <= high <= z:
                    out.append((2, "posture", f, f"the storyboard says that {p.who} {how}, but in the drawing the hips are {high:.1f} heads over the ground"))
    for who in sorted(set(setup.get("heads", {})) | set(real)):
        a, (z, f) = setup.get("heads", {}).get(who), real.get(who, (None, 0))
        if a is None or z is None:
            out.append((2, "scale", f, f"{who} is {'in the picture, but not in the form of the set-up' if a is None else 'in the form of the set-up, but not in the picture'}"))
        elif not SIZE[0] < z / a < SIZE[1]:
            out.append((2, "scale", f, f"the head of {who} is {z:.2f} of the picture high, planned was {a:.2f}. Change the camera or the form"))
    return out


def cuts(M, P):
    found, _, beside = _cuts(M)
    out, boards = {}, {f.stem: b for f, b in M.boards()}
    for p in P:
        a, b = p.about["from"], p.about["to"]
        s, me, was = M.machine.shot(b), M.shot(b), M.shot(beside.get(b) or a)
        left = was.get("begins at", 0) + was["n"]              # the picture of the scene on which this place was last seen
        known = lambda text, me=me, left=left: any(re.search(rf"\b{re.escape(str(c.get('who')))}\b", text) and moved(boards.get(me["scene"], {}), {"id": c.get("who")}, left, me) for c in (boards.get(me["scene"], {}).get("states") or {}).get("changes", ()))
        soon = me.get("begins at", 0) - left < AWAY            # before ten seconds are over the audience still knows who stood there
        Q = [(2 if q.kind in FAULT and (q.sure or q.kind == "gone" and soon) else 1, q.kind, q.frame, q.text) for q in found[b] if q.kind not in _meant(s) and not (q.kind in ("jumps", "gone") and known(q.text))]
        if Q:
            other = beside[b] or a
            out[p.key] = _result(M, "goeson", p.key, Q, lambda _: [(im, f"{n} / {f}") for (n, f), im in M.pictures([(other, M.shot(other)["n"] - 1), (b, 0)], 640).items()])
    return out


def fidget(M, P):
    F, out, want = M.machine, {}, {p.key for p in P}
    for s in F.shots:
        if s.name not in want:
            continue
        s.layout(checks.SMALL)
        lines, worst = list(F.lines_in(s)), None
        for p in s.persons:
            if not isinstance(p, checks.Taken) or not p.there(s.n // 2) or checks.head_of(s, p, s.n // 2)[2] < .08 * F.h:
                continue
            steps = checks.body_steps(s, p)
            for q, at in lines:
                a, z = max(0, at), min(s.n, at + len(q["loud_at"]))
                mine = [f for f in steps if a <= f < z]
                if q["who"] == p.who or z - a < BUSY[1] * F.fps or not mine or any(o["who"] == p.who and b < z and b + len(o["loud_at"]) > a for o, b in lines):
                    continue
                moves = np.zeros(z - a, bool)
                for f in mine:
                    moves[max(0, f - a - 1):f - a + 3] = True
                starts = 1 + sum(v - u > 6 for u, v in zip(mine, mine[1:]))
                if moves.mean() > BUSY[0] and (worst is None or moves.mean() > worst[0]):
                    worst = float(moves.mean()), p.who, q["who"], a, z, starts
        s.forget()
        if worst:
            share, who, speaks, a, z, starts = worst
            F6 = [(s.name, a + (z - 1 - a) * k // 5) for k in range(6)]
            out[s.name] = {"weight": 1, "say": f"While {speaks} speaks (pictures {a} to {z}) the body of {who} moves for {100 * share:.0f} % of the time, in {starts} start{'s' * (starts > 1)}: it takes the eye away from the one who speaks. One answer on the strongest word, then stillness",
                           "numbers": {"share": round(share, 2), "starts": starts}, "picture": str(card(M.out / "looks" / f"fidget-{s.name}.jpg", [im for im in M.pictures(F6, 640).values()], across=3, letters=[f"{f}" for _, f in F6]))}
    return out
