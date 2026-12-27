"""A film of which there is only the file: is a figure drawn anew when it moves, or is one drawing pushed, turned and made larger? The measurement is that of movement.py. For films made here chart.py and night.py moves do it.
Page: systems/4-movement.md"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from material import card

MOST = 60             # pictures round the liveliest moment of a shot. With 40 there is too little to tell the ground from the figure
HEAD = 1 / 7          # of the height of the picture: nobody has told us how large the people are. A guess, the head of a person who is seen down to the knees
# It cannot tell a figure from a door or a shadow, which may be pushed. So it says "look" and refuses nothing
PUSHES = 1            # so many steps may be only pushed. 23 professional movements, movement.py LIMITS


def window(small, first, n):
    """The stretch of a shot in which most changes, without the pictures at the cuts."""
    a, b = first + 1, first + n - 2
    if b - a <= MOST:
        return a, b
    d = np.abs(np.diff(small[a:b + 1].astype(np.int16), axis=0)).mean(1)
    i = int(np.convolve(np.minimum(d, np.percentile(d, 95)), np.ones(MOST), "valid").argmax())
    return a + i, a + i + MOST


def apart(job):
    """In a process of its own: a pool of processes would start the calling program anew."""
    r = subprocess.run([sys.executable, "-B", __file__, json.dumps(job)], capture_output=True, text=True)
    if r.returncode or not r.stdout.strip():
        raise RuntimeError(f"shot {job[0]}: {r.stderr.strip()[-300:]}")      # a shot that was not measured has not passed
    return json.loads(r.stdout.splitlines()[-1])


def measured(job):
    key, film, a, b, head = job
    import cv2
    import movement
    cv2.setNumThreads(1)
    try:
        r = movement.measure(movement.Movement(film, a, b, head))
    except (SystemExit, cv2.error, ValueError) as e:
        return key, a, {"error": str(e)[:80]}
    return key, a, {"pushes": [int(x) for x in r.get("pushes", ())], "steps": len(r.get("steps", ()))}


def look(M, pieces):
    if M.made or not pieces:
        return {}
    import cv2
    v = cv2.VideoCapture(str(M.movie))
    head = v.get(cv2.CAP_PROP_FRAME_HEIGHT) * HEAD
    v.release()
    jobs, out, small = [], {}, M.small()
    for p in pieces:
        s = M.shot(p.key)
        a, b = window(small, s["first"], s["n"])
        if b - a >= 8:
            jobs.append((p.key, str(M.movie), a, b, head))
    with ThreadPoolExecutor(max(1, min(4, (os.cpu_count() or 4) // 2))) as pool:
        for key, a, r in pool.map(apart, jobs):
            if "error" in r or len(r["pushes"]) <= PUSHES:
                out[key] = {"weight": 0, "numbers": r}
                continue
            first, F = M.shot(key)["first"], [a + x for x in r["pushes"][:3]]
            P = M.pictures([(key, f - first + k) for f in F for k in (-2, 0)], wide=520)
            f = card(M.out / "cards" / "pushed" / f"{key}.jpg", [P[key, f - first + k] for f in F for k in (-2, 0)], across=2, letters=[f"picture {f - first + k}" for f in F for k in (-2, 0)])
            out[key] = {"weight": 1, "numbers": r, "picture": f, "say": f"on {len(r['pushes'])} of {r['steps']} steps nothing is drawn anew: one drawing is shifted, turned or made larger like a paper figure (pictures "
                        f"{', '.join(str(x - first) for x in F)} of the shot). Is it a person or an animal? Then every step needs its own drawing, in which limbs, trunk and cloth have gone on"}
    return out


if __name__ == "__main__":
    print(json.dumps(measured(json.loads(sys.argv[1]))))
