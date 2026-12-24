"""Program gate, before anything is drawn: somebody is in the picture and neither speaks nor listens nor does anything."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from plans import scenes, told

# A shot as a whole may stand without anything new for "gap" seconds (heat.py: 4 in a talk). One of several people may rest somewhat longer, because we look at the other one. Both numbers are starting values, set so
# that the example film passes: there the longest waiting is 3.3 seconds
LOOK, FAULT = 1.5, 2.5                                         # times "gap"
SMALL = .06                                                    # head as a part of the picture height: smaller people are part of the place


def look(m, pieces):
    out = {}
    for p, c in scenes(m, pieces):
        bad, longest = [], 0.
        for who in sorted({w for i in range(len(c.shots)) for w in c.seen(i)}):
            B, run, begun = c.busy(who), 0, None

            def close(f):
                nonlocal longest
                t = run / c.fps
                longest = max(longest, t)
                if t > LOOK * c.warm["gap"]:
                    i = c.at(begun)
                    bad.append((2 if t > FAULT * c.warm["gap"] else 1, f"{who} is in the picture from picture {begun} of the scene ({c.name(i)}) for {t:.1f} s and neither speaks nor listens nor does anything. "
                                f"What is {who} busy with? Give {who} something that belongs to the story, or take {who} out of the picture."))
            for i, s in enumerate(c.shots):
                if who not in c.seen(i) or c.setup(i).get("heads", {}).get(who, 1) < SMALL:
                    if run:
                        close(s["first"])
                    run, begun = 0, None
                    continue
                f = s["first"]
                for a, z, _ in [b for b in B if b[1] > s["first"] and b[0] < s["stop"]] + [(s["stop"], s["stop"], "")]:
                    if a > f:
                        begun = f if begun is None else begun
                        run += a - f
                    if z > a:                                  # something happens: the waiting is over
                        if run:
                            close(a)
                        run, begun = 0, None
                    f = max(f, z)
            if run:
                close(c.shots[-1]["stop"])
        out[p.key] = told(bad, longest=round(longest, 1))
    return out
