"""What the gates of the storyboard have in common: who is in which shot, who does something when, and how a finding is put together. Not a gate."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parent, HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import board
import heat
from material import read

GUESS = board.GUESS                                            # pictures that a movement lasts if no chart says it


class Scene:
    """One storyboard, asked the way a gate asks."""
    def __init__(self, m, key):
        self.m, self.key = m, key
        self.file = m.home / "boards" / f"{key}.json"
        self.b = read(self.file)
        self.ok = isinstance(self.b, dict) and bool(self.b.get("shots")) and isinstance(self.b.get("setups"), dict) and all(s.get("setup") in self.b["setups"] for s in self.b["shots"])
        if not self.ok:
            return
        b = self.b
        self.fps, self.shots, self.S, self.lines = b.get("fps", 24), b["shots"], b["setups"], sorted(b.get("lines", ()), key=lambda q: q["first"])
        self.warm = heat.HEAT.get(b.get("heat", "talk"), heat.HEAT["talk"])
        self.states = board.ledger(b)[1]
        self.names = [s["shot"] for s in m.shots() if s["scene"] == key]
        self.cast = {w: str((read(m.home / "cast" / f"{w}.json") or {}).get("body", {}).get("who", "")) for s in self.S.values() for w in s.get("heads", {})}

    def name(self, i):
        return f"shot {self.names[i] if i < len(self.names) else i + 1}"

    def setup(self, i):
        return self.S[self.shots[i]["setup"]]

    def rows(self, i):
        return [q for q in board.rows_of(self.setup(i), self.shots[i], "people", "who") if not q.get("out")]

    def seen(self, i):
        away = {q["who"] for q in self.shots[i].get("people", ()) if q.get("out")}
        return ({q["who"] for q in self.rows(i)} | set(self.setup(i).get("heads", {}))) - away

    def at(self, f):
        return next((i for i, s in enumerate(self.shots) if s["first"] <= f < s["stop"]), None)

    def means(self, text, here):
        """Of whom does this event speak? By name; "she" and "he" by the cast; if only one person is there, of that one."""
        text = text.lower()
        named = {w for w in here if re.search(rf"\b{re.escape(w.lower())}\b", text)}
        if named or len(here) == 1:
            return named or set(here)
        w = set(re.findall(r"[a-z]+", text))
        women = {x for x in here if re.search(r"woman|girl", self.cast.get(x, ""))}
        men = {x for x in here if re.search(r"\b(man|boy)\b", self.cast.get(x, ""))}
        out = (women if w & {"she", "her"} else set()) | (men if w & {"he", "his", "him"} else set())
        return out | (set(here) if w & {"they", "both", "everybody", "all"} else set())

    def length(self, take):
        """Pictures that a movement lasts, by its chart; a pose that only stands is none."""
        c = read(self.m.home / "charts" / f"{take}.json") or {}
        keys = [k.get("at") for k in c.get("keys", ()) if isinstance(k, dict) and isinstance(k.get("at"), (int, float))]
        return int(max(keys) - min(keys)) + 8 if len(keys) > 1 else GUESS

    def busy(self, who):
        """[(first, stop, "speaks" | "listens" | "does")] of one person, in pictures of the scene, where one sees them."""
        out = []
        for i, s in enumerate(self.shots):
            a, z, here = s["first"], s["stop"], self.seen(i)
            if who not in here:
                continue
            add = lambda x, y, what: out.append((max(a, int(x)), min(z, int(y)), what)) if min(z, y) > max(a, x) else None
            for q in self.lines:
                add(q["first"], q["stop"], "speaks" if q["who"] == who else "listens")
            for e in s.get("alive", ()):
                if who in self.means(str(e[1]), here):
                    add(e[0], e[0] + GUESS, "does")
            if s.get("move") and (len(here) == 1 or who in self.means(s.get("because", ""), here)):
                add(*s["move"][:2], "does")
            if s.get("camera", {}).get("who") == who:
                add(s["camera"]["first"], s["camera"]["stop"], "does")
            for q in self.rows(i):
                if q["who"] == who:
                    for f, _ in q.get("changes", ()):
                        if isinstance(f, (int, float)) and f > 0:
                            add(a + f, a + f + board.SMALL_MOVE, "does")
                    if isinstance(q.get("from"), (int, float)) and q.get("take") and q["from"] < z - a:
                        add(a + q["from"], a + q["from"] + self.length(q["take"]), "does")
        for c in (self.b.get("states") or {}).get("changes", ()):
            if c.get("who") == who and isinstance(c.get("at"), (int, float)):
                out.append((c["at"] - 12, c["at"] + 12, "does"))
        return sorted(out)


def scenes(m, pieces):
    """[(piece, Scene)] of those pieces that have a storyboard one can read."""
    return [(p, s) for p in pieces for s in [Scene(m, p.key)] if s.ok]


def told(found, **numbers):
    """[(weight, sentence)] -> the result of one piece. The heaviest first."""
    found = sorted(dict.fromkeys(found), key=lambda q: -q[0])
    return {"weight": found[0][0] if found else 0, "say": " ".join(s for _, s in found)[:900], "numbers": {"found": len(found), **numbers}}
