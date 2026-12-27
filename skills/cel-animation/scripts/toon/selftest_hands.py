"""Are the cartoon hands (hands.py) right: thumbs, grips, what lies in front of what? Half a minute.

    python3 scripts/toon/selftest_hands.py"""
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path[0] = str(Path(__file__).resolve().parents[1])
    import right_python
    right_python.go()
sys.dont_write_bytecode = True
os.environ.setdefault("KIT_LOOK", "cartoon")
import math
import time

import numpy as np

from toon import hands as H
from toon import pen, rig
from toon.make_bench import poses
from toon.selftest_toon import BAD, check, picture, same_everywhere


def middle(c, r, side, size=3.):
    """The hand of a pose in the middle of a picture of 640 x 640, size points for one head unit."""
    x, y = r.see(r.P["wrist." + side])
    c.translate(320, 320)
    c.scale(size / r.k, size / r.k)
    c.translate(-x, -y)


def thumbs(R):
    """The rule of the gate: does the thumb sit where it belongs, on every hand and from every side?"""
    from night import drawing
    told, wrong, gate = 0, [], {}
    for name, r in R.items():
        for turn in range(0, 360, 45):
            for side in "LR":
                n = drawing.Canvas()
                H.tell(n, H.Drawing(r.around(turn), side, "glove" if turn % 90 else "skin"))
                for h in n.places.get("hands", ()):
                    told += 1
                    a, b = (np.asarray(h[k], float) / np.hypot(*h[k]) for k in ("fingers", "thumb"))
                    x = a[0] * b[1] - a[1] * b[0]
                    if abs(x) > .12 and h["arm"] != ("left" if (x > 0) == (h["side"] == "back") else "right"):
                        wrong.append(f"{name} {turn} {side}")
    check("thumbs sit where they belong", told > 8 * len(R) and not wrong, f"{told} hands judged, those from the edge are not. " + ", ".join(wrong[:6]))


def grips():
    where = {"to": ["own", -.16, .24, .80], "along": "up", "palm": "left back", "at": "grip"}
    R = poses({f"holds {t}": {"pose": "stand", "right hand": {**where, "hold": t}} for t in (.01, .04)}, looks=0)
    thin, thick = R["holds 0.01"], R["holds 0.04"]
    a, b = H.thickness(thin, "R"), H.thickness(thick, "R")
    check("a grip is as thick as the pose says", abs(a * thin.unit - .01) < .006 and abs(b * thick.unit - .04) < .008, f"{a * thin.unit:.3f} m for 0.01, {b * thick.unit:.3f} m for 0.04")
    from night import drawing
    n = drawing.Canvas()
    with H.in_hand(n, thick, "R"):
        o, u = n._spot((0, 0)), n._spot((0, -10))
    x, y, turn = H.grip(thick, "R")
    up = np.array([math.sin(math.radians(turn)), -math.cos(math.radians(turn))])
    check("in_hand() is the place that grip() names, and the stick of the pose stands upright", np.hypot(*(o - (x, y))) < .01 and np.hypot(*((u - o) / np.hypot(*(u - o)) - up)) < .01 and abs(turn) < 15, f"{turn:.0f} degrees")

    def stick(c):
        with H.in_hand(c, q, "R"):
            pen.wash(c, pen.box(-b / 2, -60, b, 120), "2050ff")
    blue = lambda a: (a[..., 2] - a[..., 0] > 90)
    for turn, name in ((0, "from the front"), (90, "from the side of the thumb"), (225, "from behind")):
        q = thick.around(turn)
        alone = blue(picture(lambda c: (middle(c, q, "R"), stick(c)))).sum()
        one = picture(lambda c: (middle(c, q, "R"), H.hand(c, q, "R", holds=stick)))
        three = picture(lambda c: (middle(c, q, "R"), H.hand(c, q, "R"), stick(c), H.fingers(c, q, "R")))
        part = blue(one).sum() / alone
        check(f"{name}: fingers lie over the stick and the stick over the rest, in one go or in three", .3 < part < .95 and (np.abs(one - three).max(-1) > 60).mean() < .01,
              f"{part:.0%} of the stick is seen, {(np.abs(one - three).max(-1) > 60).mean():.2%} of the picture differs")


def looks(R):
    r = R["open hands"]
    same_everywhere("a bare hand with a ring, a glove", lambda c: (middle(c, r, "L", 4), H.hand(c, r, "L", ring=True), c.translate(-330, 0), H.hand(c, r, "R", "glove")))
    p = R["points"]                                            # where the finger with the ring does not point at us
    one = lambda side, ring: picture(lambda c: (middle(c, p, side), H.hand(c, p, side, ring=ring)))
    check("a ring is seen on the left hand and never on the right one", (one("L", True) - one("L", False)).any() and not (one("R", True) - one("R", False)).any())
    shapes, on = rig.load(file=Path(H.__file__).with_name("bench-hands.json.gz")), {}
    for n in ("relaxed", "fist", "point", "spread"):
        on[n] = [H.ring_at(H.Drawing(shapes[n].around(d), "L", "skin")) is not None for d in range(0, 360, 10)]
    seen = {n: sum(v) for n, v in on.items()}
    check("the ring is seen from nearly every side of an open hand, on a fist wherever its finger looks out beside the back of the hand, and not where the hand covers it",
          min(seen["relaxed"], seen["spread"]) > 32 and seen["fist"] > 9 and seen["point"] > 12 and not on["fist"][0] and not on["fist"][20], {n: "".join(".o"[q] for q in v) for n, v in on.items()})
    w = H.wrist(R["points"], "R")
    check("wrist() knows an arm that comes at us", w["over"] and w["deep"] and not H.wrist(R["arms down"], "R")["over"] and abs(math.hypot(*w["way"]) - 1) < 1e-6)


if __name__ == "__main__":
    t, R = time.time(), rig.load()
    thumbs({n: R[n] for n in ("stand", "sits", "open hands", "arms up", "chin", "walk 30", "walk 42")})
    grips()
    looks(R)
    print(f"{'ALL GOOD' if not BAD else 'WRONG: ' + '; '.join(BAD)}   {time.time() - t:.0f} s")
    sys.exit(bool(BAD))
