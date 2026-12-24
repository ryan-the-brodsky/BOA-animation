"""Program gate, before anything is drawn: a place that nobody has shown us, people who are suddenly somewhere else, and somebody who has another posture since we saw them last."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plans import Scene, scenes, told

SHOW = 3                                                       # shots: so soon after the first look at a place we see the whole of it (board.py has the same rule for the start of a scene)
BLINK = 6                                                      # pictures, a quarter of a second: what changes sooner after a cut reads as a jump, because nobody has seen the old state
WHAT = {"posture": "", "wears": "wears ", "left hand": "has in the left hand: ", "right hand": "has in the right hand: "}


def words(text):
    return {w.strip(".,!?;:\"'").lower() for w in str(text).split()}


def look(m, pieces):
    order, out = [f.stem for f, _ in m.boards()], {}
    for p, c in scenes(m, pieces):
        bad, known = [], set()
        for i in range(len(c.shots)):                          # a new place
            u = c.setup(i)
            if u.get("place") in known or u.get("aside"):
                continue
            known.add(u.get("place"))
            soon = [c.setup(j) for j in range(i, min(i + SHOW, len(c.shots))) if c.setup(j).get("place") == u.get("place")]
            if i and not any(q.get("master") for q in soon):
                bad.append((2, f"{c.name(i)}: we are in a new place ({u.get('place')}), and none of its first {SHOW} shots shows the whole of it. Where are we? Show the place first, wide enough to know it again."))
        who_last = {}                                          # person -> (shot, states) when we saw them last
        for i, s in enumerate(c.shots):
            meant = " ".join([str(s.get("meant", "")), str(c.b.get("meant", ""))])
            begin, end = c.states(s["first"] + BLINK), c.states(s["stop"] - 1)
            for w in sorted(c.seen(i)):
                now = begin.get(w, {})
                if w in who_last:
                    j, old = who_last[w]
                    for k, word in WHAT.items():
                        x, y = old.get(k), now.get(k)
                        if x is None or y is None or x == y:
                            continue
                        at = max((q["at"] for q in c.b.get("states", {}).get("changes", ()) if q.get("who") == w and q.get("what") == k and q.get("at", 1e9) <= s["first"] + BLINK), default=0)
                        over = s.get("reason") == "ACTION" and s.get("move") and s["move"][0] <= at <= s["move"][1] + BLINK
                        line = any(c.shots[j]["stop"] - 24 <= q["first"] <= s["first"] + 48 and words(q["text"]) & (words(y) - {"the", "a", "in", "on"}) for q in c.lines)
                        if not over and not line and k not in meant and w not in meant:
                            bad.append((2, f"{c.name(i)}: {w} {word}{y}. When we saw {w} last ({c.name(j)}), it was: {x}. Nobody has seen it happen. Let it happen in the picture, cut on the movement, or let somebody say it."))
                who_last[w] = i, end.get(w, {})
        n = order.index(p.key)                                 # from the scene before to this one
        if n and (b := Scene(m, order[n - 1])).ok:
            here, there = c.setup(0).get("place"), b.setup(len(b.shots) - 1).get("place")
            both = b.seen(len(b.shots) - 1) & set().union(*(c.seen(i) for i in range(min(2, len(c.shots)))))
            told_ = str((c.b.get("states") or {}).get("meanwhile", "")).strip()
            said = words(" ".join(q["text"] for q in b.lines[-3:] + c.lines[:1])) & words(str(here).replace("_", " ").replace("-", " "))
            if here != there and both and not told_ and not said:
                bad.append((1, f"{c.name(0)}: {' and '.join(sorted(both))} {'was' if len(both) == 1 else 'were'} in {there} a moment ago and {'is' if len(both) == 1 else 'are'} in {here} now. How did they get there, and why? "
                               "One word before, a way, a door, or a picture of the new place from outside; then say it in \"states\": \"meanwhile\"."))
        out[p.key] = told(bad)
    return out
