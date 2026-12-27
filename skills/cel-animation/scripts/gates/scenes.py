"""Is there a storyboard for every scene? The scenes of a film stand in its about.json, "scenes": ["1-stop", "2-kitchen"], if somebody knows them before they are drawn; otherwise every file in boards is one."""
import re

import board
from material import read, readable

plain = lambda t: re.sub(r"^\d+[-_ ]*", "", str(t)).strip().lower().replace(" ", "-")


def look(m, P):
    names, units, says = {f.stem: b for f, b in m.boards()}, [], []
    if not names and not m.shots() and not m.about.get("scenes"):
        units, says = ["1-first"], ["There is no storyboard yet"]
    for x in m.about.get("scenes", ()):
        if plain(x) not in map(plain, names):
            units.append(str(x)), says.append(f"the scene {x} has no storyboard")
    for n, b in names.items():
        if not readable(b) or read(m.home / "boards" / f"{n}.json") is None:
            units.append(n), says.append(f"the storyboard {n} cannot be read: board.py check says where")
        elif not b.get("sentence") and all(not s.get("because") for s in b["shots"]):
            units.append(n), says.append(f"the storyboard {n} is still the empty form: no sentence of the scene, no shot with a reason")
    return {p.key: {"weight": 3, "say": ". ".join(says), "units": units, "shots": []} if units else {} for p in P}
