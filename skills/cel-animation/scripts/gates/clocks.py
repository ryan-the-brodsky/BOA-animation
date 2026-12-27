"""Movements that nobody can ever see, read out of the storyboard itself: times that run backwards, what is over before the shot begins or begins when it has ended, a glide of less than three pictures, a card that nobody can read, a movement without an end and
without a reason. A storyboard does not show them, because the drawings are still missing there; four of them were once found by somebody who made the sounds. Costs nothing, and comes before anything is drawn."""
import math
import re

import owed
from plans import told

GLIDE, FAR = 3, 60                                             # pictures; points of the painting: a shorter way may be a trembling
READ, WORD = 1.5, .3                                           # seconds for the shortest card, and for each of its words
CARD = re.compile(r"title|caption|card\b|headline|subtitle", re.I)
READS = re.compile(r"\b(one|we|you|the audience) reads?\b|\bit says\b|\bsays the (card|sign|letter|title)\b", re.I)
SWING = 3                                                      # so often at the same spot: to and fro

number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)


def times(L):
    """The pictures of [[8, ..], [20, ..]] or of [8, 20]. "meet" is worked out later."""
    return [t for q in (L if isinstance(L, list) else []) for t in [q[0] if isinstance(q, list) and q else q] if number(t)]


def rows(c, i):
    """[(what it is, its row)] of a shot, the set-up completed by the shot as in board.rows_of, but before "then" has become rows of its own"""
    u, s, out = c.setup(i), c.shots[i], []
    for kind, name in ("people", "who"), ("things", "thing"), ("effects", "effect"):
        called, some = lambda q: q.get("name", q.get(name)), lambda v: [q for q in v.get(kind) or () if isinstance(q, dict)]
        old = {called(q): q for q in some(u)}
        mine = {called(q) for q in some(s)}
        out += [(called(q), q) for q in some(u) if called(q) not in mine]
        out += [(called(q), {**old.pop(called(q), {}), **q}) for q in some(s)]      # a second row of the shot for the same thing is one of its own
    return [(n, q) for n, q in out if not q.get("out")]


def shot(c, i):
    """-> [(weight, sentence)]"""
    s, n, out = c.shots[i], c.shots[i]["stop"] - c.shots[i]["first"], []
    say = lambda what, why, w=2: out.append((w, f"{c.name(i)}, {what}: {why}."))
    for name, q in rows(c, i):
        for k in ("changes", "then", "held", "path", "blinks", "at"):
            T = times(q.get(k)) if k != "at" or isinstance(q.get("at"), list) and q["at"] and isinstance(q["at"][0], list) else []
            if not T:
                continue
            what = f"\"{k}\" of {name}"
            if any(b < a for a, b in zip(T, T[1:])):
                say(what, f"the pictures run backwards ({', '.join(f'{t:g}' for t in T[:8])})")
            elif max(T) < 0 and k != "changes" or k == "path" and len(T) > 1 and max(T) <= 0:
                say(what, "all of it is over before the shot begins, so nobody sees it. Pictures count from the beginning of the shot")
            elif min(T) >= n:
                say(what, f"it begins on picture {min(T):g}, and the shot has {n}")
            elif max(T) >= n and k in ("then", "held"):
                say(what, f"picture {max(T):g} lies behind the end of the shot ({n} pictures)")
            elif k == "path" and min(T) <= -GLIDE and s.get("reason") != "ACTION":
                say(what, f"it begins {-min(T):g} pictures before the shot: one sees somebody in the middle of what they never began", 1)
        P = [p for p in q.get("path") or () if isinstance(p, list) and len(p) > 2 and all(map(number, p[:3]))]
        way = [(b[0] - a[0], math.dist(a[1:3], b[1:3])) for a, b in zip(P, P[1:])]
        if len([1 for _, d in way if d > FAR]) == 1 and any(d > FAR and 0 <= t < GLIDE for t, d in way) and q.get("begins") != "thrown" and q.get("ends") != "strikes":
            say(f"\"path\" of {name}", f"it is elsewhere after less than {GLIDE} pictures: nobody has seen it go. Give it time, or say that it is \"thrown\" or \"strikes\"")
        if P and not q.get("because") and max(sum(math.dist(a[1:3], b[1:3]) < FAR for b in P) for a in P) >= SWING and any(d > FAR for _, d in way):
            say(f"\"path\" of {name}", "it goes to and fro without an end, and nobody says why (\"because\"). One way, then it rests")
        lives = q.get("lives")
        if isinstance(lives, dict) and number(lives.get("drift")) and lives["drift"] > 0 and f"drift {name}" not in (s.get("meant") or {}):
            say(f"\"lives\" of {name}", f"\"drift\" moves this body without an end, and nobody says why. Whoever sleeps, weeps, laughs or has just run may: \"meant\": {{\"drift {name}\": \"why\"}}. Everybody else moves once and then stands")
        a, z = (next((q[k] for k in K if number(q.get(k))), d) for K, d in ((("from", "enters") if "take" not in q else ("enters",), 0), (("until", "leaves"), n)))
        z = a + q["frames"] if number(q.get("frames")) and "effect" in q else z
        if z <= a or a >= n or z <= 0:
            say(str(name), f"it is there from picture {a:g} to {z:g}, and the shot has the pictures 0 to {n}")
        elif "thing" in q and CARD.search(f"{q.get('thing')} {q.get('name', '')}") and (seen := (min(z, n) - max(a, 0)) / c.fps) < (need := max(READ, WORD * max((len(re.findall(r"\w+", v)) for v in (q.get("state") or {}).values() if isinstance(v, str)), default=0) + .5)):
            say(str(name), f"it is there for {seen:.1f} s, and nobody reads it in less than {need:.1f}")
    for e in s.get("alive") or ():
        if isinstance(e, (list, tuple)) and len(e) > 1 and number(e[0]) and READS.search(str(e[1])) and 0 < (left := (s["stop"] - e[0]) / c.fps) < READ:
            say(f"\"{str(e[1])[:60]}\"", f"after {left:.1f} s comes the cut, and nobody reads anything in less than {READ:g} s")
    m, k = s.get("move"), s.get("camera") if isinstance(s.get("camera"), dict) else {}
    if isinstance(m, list) and len(m) > 1 and all(map(number, m[:2])) and m[1] <= m[0]:
        say("\"move\"", f"it ends on picture {m[1]:g} and begins on {m[0]:g}")
    if number(k.get("first")) and number(k.get("stop")):
        if k["stop"] - k["first"] < GLIDE:
            say("\"camera\"", f"it goes from picture {k['first']:g} to {k['stop']:g}: a way of less than {GLIDE} pictures is a cut" if k["stop"] > k["first"] else f"it ends on picture {k['stop']:g} and begins on {k['first']:g}")
        elif k["stop"] <= s["first"] or k["first"] >= s["stop"]:
            say("\"camera\"", f"it moves from picture {k['first']:g} to {k['stop']:g} of the scene, and the shot has {s['first']} to {s['stop']}")
    return out


def look(M, P):
    out = {}
    for p in P:
        try:
            if not (c := owed.scene(M, p.key)).ok:
                continue
            bad, last = [x for i in range(len(c.shots)) for x in shot(c, i)], c.shots[-1]["stop"]
            bad += [(2, f"\"states\", {q.get('who')}, {q.get('what')}: it changes on picture {q['at']}, and the scene has {c.shots[0]['first']} to {last}.") for q in (c.b.get("states") or {}).get("changes") or () if number(q.get("at")) and not c.shots[0]["first"] <= q["at"] < last]
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as e:      # it is asked whenever somebody looks: one slip of the pen must not stop the line
            bad = [(2, f"A row of the storyboard has another form than it should ({type(e).__name__}: {e}), so its times cannot be read. board.py check says where.")]
        if bad:
            out[p.key] = told(bad)
    return out
