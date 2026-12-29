"""Somebody moves, stops, moves again, and nobody has said why. The storyboard names what happens: an event in "alive", a line somebody speaks, a change in "states", the "because" of a movement and of a chart. This gate counts the movements of
every body and lays them beside what is named. One movement without a name is life; three within ten seconds is fidgeting, and the audience looks for a meaning that is not there.
plan: before anything is drawn, the key poses of a shot against its events. look: the finished takes, and the states of a drawing by a file of the film."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plans
from material import newer, read
from night import checks

DAY = "2026-12-28"
SPAN, HINT, FAULT, MANY = 10., 2, 3, 5                         # GUESS: within so many seconds so many movements without a name; of MANY movements two are enough. The example film has none
STILL = 6                                                      # pictures of rest between two movements, as in asked.fidget
LONG = 2.                                                      # seconds: a movement that goes on longer is more than one, except a walk, a run, a dance
EARLY, LATE = .5, 1.5                                          # seconds: the body begins so long before its event or so long after it
GOES = {"walk", "run", "dance", "loop"}


def named(M, me, who):
    """[(first, stop)] in pictures of this shot: everything that is a reason for this person to move"""
    out, fps = [(q["at"], q["at"] + (q["for"] or 2 * M.fps)) for q in me["says"] if q["who"] == who], M.fps
    c = plans.Scene(M, me["scene"]) if me.get("scene") and (M.home / "boards" / f"{me['scene']}.json").exists() else None
    if c and c.ok and me["shot"] in c.names:
        i = c.names.index(me["shot"])
        s, here = c.shots[i], c.seen(i) | {who}
        out += [(e[0] - s["first"],) * 2 for e in s.get("alive", ()) if who in c.means(str(e[1]), here)]
        out += [(q["at"] - s["first"],) * 2 for q in (c.b.get("states") or {}).get("changes", ()) if q.get("who") == who and isinstance(q.get("at"), (int, float)) and s["first"] <= q["at"] < s["stop"]]
        if s.get("move") and s.get("because") and (len(here) == 1 or who in c.means(s["because"], here)):
            out.append((s["move"][0] - s["first"], s["move"][1] - s["first"]))
    return [(a - EARLY * fps, z + LATE * fps) for a, z in out]


def starts(M, s, p):
    """([pictures on which this body begins to move], the picture on which a reason in its chart holds, or None)"""
    if not isinstance(p, checks.Taken):                        # drawn by a file of the film: another state is another drawing
        own = lambda f: {k: v for k, v in p.now(f)[1].items() if k != "_l"}
        steps = [f for f in range(1, s.n) if p.there(f) and p.there(f - 1) and own(f) != own(f - 1)]
        return [b for a, b in zip([-99, *steps], steps) if b - a > STILL], None
    steps, chart = checks.body_steps(s, p), read(M.home / "charts" / f"{p.row.get('take', '')}.json") or {}
    out, last, begun = [], -99, 0
    for f in steps:
        if f - last > STILL or f - begun > LONG * M.fps and chart.get("kind") not in GOES and not (chart.get("walk") or chart.get("run")):
            out.append(f)
            begun = f
        last = f
    return out, out[0] if out and chart.get("because") else None


def look(M, P):
    F, out, want = M.machine, {}, {p.key for p in P}
    for s in F.shots:
        if s.name not in want:
            continue
        s.layout(checks.SMALL)
        by, me = {}, M.shot(s.name)
        for p in s.persons:
            if p.row.get("wanted") or p.row.get("only_things") or p.size * s.camera.k < .08 * s.film.h and isinstance(p, checks.Taken):
                continue
            all_, told = starts(M, s, p)
            a, b = by.setdefault(p.who, (set(), set()))
            a |= set(all_)
            b |= {told} - {None}
        s.forget()
        found = []
        for who, (all_, told) in by.items():
            why = named(M, me, who)
            free = sorted(f for f in all_ - told if not any(a <= f <= z for a, z in why))
            most = max(([q for q in free if f <= q < f + SPAN * M.fps] for f in free), key=len, default=[])
            if len(most) >= HINT:
                every = max(sum(f <= q < f + SPAN * M.fps for q in all_) for f in all_)
                found.append((2 if (len(most) >= FAULT or every >= MANY) and newer(M, DAY) else 1, f"{who} moves {every} times within {SPAN:g} s, and for {len(most)} of them nobody has said why (pictures {', '.join(map(str, most))} of the shot). Each movement answers something one sees or hears: "
                              f"say it in \"alive\" (\"{who} looks up: the bell\"), or let {who} hold the pose"))
        out[s.name] = plans.told(found)
    return out


def plan(M, P):
    out = {}
    for p, c in plans.scenes(M, P):
        found = []
        for i, s in enumerate(c.shots):
            here = c.seen(i)
            for who, Q in (s.get("poses") or {}).items():
                if who not in here or not isinstance(Q, list) or len(Q) - 1 < FAULT:
                    continue
                T = sorted([e[0] for e in s.get("alive", ()) if who in c.means(str(e[1]), here)] + [q["first"] for q in c.lines if q["who"] == who and s["first"] <= q["first"] < s["stop"]]
                           + [q["at"] for q in (c.b.get("states") or {}).get("changes", ()) if q.get("who") == who and s["first"] <= q.get("at", -1) < s["stop"]])
                n = sum(b - a > c.fps / 2 for a, b in zip([-999, *T], T))      # "he speaks", his line and a change of the same moment are one reason
                if len(Q) - 1 > n:
                    found.append((2 if newer(M, DAY) else 1, f"{c.name(i)}: {who} goes through {len(Q)} key poses, and the plan names {n} reason{'s' * (n != 1)} to move (events of {who} in \"alive\", lines, changes in \"states\"). Fewer poses, or an event for each"))
        out[p.key] = plans.told(found)
    return out
