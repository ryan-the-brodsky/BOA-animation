"""Program gate on the drawings, at every cut inside a scene: the same person sits before and stands after it, or two people have changed sides in the picture."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plans                                                   # noqa: F401  it finds the other programs

# Hips over the ground in heads: about 3.7 standing, 2.3 sitting, .5 lying (night/film.py). Half the way between two of them is another posture. In the example film a cut in the middle of getting up differs by .1
HIPS = .7
APART = 1.                                                     # heads between two people, before and after: nearer than that they may pass each other


def seen(m, shot, f):
    """{who: (hips over the ground, x of the head, size of the head)} of everybody whose head is in the picture."""
    from night import checks, film
    s, out = m.machine.shot(shot), {}
    s.arrange(1.)
    f = min(max(f, 0), s.n - 1)
    for p in s.persons:
        if isinstance(p, film.Taken) and p.there(f):
            x, y, k = checks.head_of(s, p, f)
            if checks.inside(x, y, k, m.machine.w, m.machine.h) > .5:
                try:
                    out[p.who] = p.hips_high(f), x, k
                except KeyError:
                    out[p.who] = None, x, k
    s.forget()
    return out


def look(m, pieces):
    out = {}
    for p in pieces:
        if not m.made or not p.about["same scene"]:
            continue
        a, b = p.about["from"], p.about["to"]
        A, B, bad = seen(m, a, m.shot(a)["n"] - 1), seen(m, b, 0), []
        both = sorted(set(A) & set(B))
        for w in both:
            if None not in (A[w][0], B[w][0]) and abs(A[w][0] - B[w][0]) > HIPS:
                bad.append((3, f"{w} has the hips {A[w][0]:.1f} heads over the ground on the last picture of shot {a} and {B[w][0]:.1f} on the first of shot {b}: another posture, and nobody has seen the way. "
                               f"Begin shot {b} where shot {a} ends (\"from\"), or show the movement."))
        for i, v in enumerate(both):
            for w in both[i + 1:]:
                d, e = (A[w][1] - A[v][1]) / A[v][2], (B[w][1] - B[v][1]) / B[v][2]
                if min(abs(d), abs(e)) > APART and d * e < 0 and "sides" not in str(m.shot(b)["row"].get("meant", "")):
                    bad.append((2, f"{v} is to the {'left' if d > 0 else 'right'} of {w} at the end of shot {a}, and to the {'left' if e > 0 else 'right'} at the start of shot {b}: they have changed sides with the cut."))
        out[p.key] = plans.told(bad, hips=round(max([abs(A[w][0] - B[w][0]) for w in both if None not in (A[w][0], B[w][0])] or [0.]), 2))
    return out
