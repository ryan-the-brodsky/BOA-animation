"""Dust, bits and gust with the brush (night/puffs.py): python3 scripts/selftest_puffs.py. Ten seconds, needs no film."""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np

from night import by, effects, puffs
from night.drawing import surface

bad = 0


def ok(what, good, more=""):
    global bad
    bad += not good
    print(("ok    " if good else "BAD   ") + what + ("" if good else f"   {more}"), flush=True)


def paint(e, f, w=1000, h=800):
    s = surface(w, h)
    e.draw(s.getCanvas(), f)
    return s.makeImageSnapshot().toarray()


with tempfile.TemporaryDirectory() as d:
    flat, painted = Path(d) / "flat", Path(d) / "painted"
    for f, like in ((flat, "warm"), (painted, "cartoon")):
        f.mkdir()
        (f / "look.json").write_text('{"like": "%s"}' % like)
    row = {"effect": "dust", "at": [500, 600], "size": 2, "frames": 40, "from": 10, "colour": "d6b0a0", "dark": "6b5a78"}
    by.film(flat)
    a = effects.Effect(row, 230, "test")
    ok("a flat film keeps its flat shapes", not a.brush and effects.Effect({**row, "brush": True}, 230, "test").brush)
    by.film(painted)
    e = effects.Effect(row, 230, "test")
    ok("a painted film gets the brush by itself, a row can say no", e.brush and not effects.Effect({**row, "brush": False}, 230, "test").brush)
    ok("rain and smoke stay as they are", not effects.Effect({"effect": "rain", "area": [0, 0, 9, 9]}, 230, "x").brush and not effects.Effect({"effect": "smoke", "at": [0, 0]}, 230, "x").brush)
    p = {f: paint(e, f) for f in (9, 10, 11, 12, 20, 24, 48, 49, 50)}
    ok("the same picture twice is the same drawing, and each drawing lies on two pictures", (p[10] == p[11]).all() and (paint(effects.Effect(row, 230, "test"), 20) == p[20]).all() and not (p[10] == p[12]).all())
    ok("nothing before it begins, nothing after it has ended", not p[9].any() and not p[50].any())
    much = {f: int((v[..., 3] > 128).sum()) for f, v in p.items()}
    ok("it is a cloud in the middle and nearly gone in its last drawing", much[24] > 40000 and much[48] < .12 * much[24], much)
    y = np.nonzero((p[24][..., 3] > 128).sum(1) > 20)[0]
    ok("it sits on its surface", 590 <= y.max() <= 625, y.max())
    rgb = p[24][p[24][..., 3] > 250][:, :3].astype(int)
    near = lambda c: (np.abs(rgb - np.array(c)).max(1) < 14).mean()
    lo, hi = (0x78, 0x5a, 0x6b), (0xa0, 0xb0, 0xd6)           # as they lie in the memory: either way round
    ok("its two colours are those of the row", max(near(hi), near(hi[::-1])) > .12 and max(near(lo), near(lo[::-1])) > .05, (near(hi), near(hi[::-1]), near(lo), near(lo[::-1])))
    small = effects.Effect({**row, "size": .4, "frames": 12}, 230, "test")
    ok("a small, short one is seen and ends too", paint(small, 14)[..., 3].any() and not paint(small, 22)[..., 3].any())
    b = effects.Effect({"effect": "bits", "like": "shavings", "at": [500, 100], "floor": 700, "size": 1, "colour": "eacc92", "dark": "aa7835"}, 230, "test")
    top = [np.nonzero(paint(b, f)[..., 3].max(1) > 60)[0].min() for f in (6, 14, 80)]
    ok("shavings fall and come to lie on the floor, and stay there", top[0] < top[1] < 640 < top[2] and (paint(b, 80) == paint(b, 90)).all(), top)
    g = effects.Effect({"effect": "gust", "like": "paper", "area": [0, 420, 1000, 800], "eye": 300, "out": [500, 360], "amount": 5, "every": 6, "from": 0}, 230, "test")
    seen = [sum(np.isfinite(g.ground.at(i)[1])) for i in (0, 4, 13, 40)]
    x, dist, high, *_ = g.ground.at(80)
    ok("paper comes out of the door one after the other and lies down all over the place", seen[0] == 1 and seen[1] == 2 and seen[2] == 5 == seen[3] and high.max() < 1e-6 and np.ptp(g.ground.mid + x * g.ground.near / dist / g.ground.high) > 400, (seen, high))
    ok("and it is painted", paint(g, 40)[..., 3].any())
    ground = np.tile([[120, 100, 110.], [100, 84, 96.], [150, 120, 118.]], (50, 1))
    light, dark = puffs.colours(ground)
    grey = lambda c: np.dot([int(c[i:i + 2], 16) for i in (0, 2, 4)], [.3, .59, .11])
    ok("colours from a painting: the light one stands out from the ground, the dark one from both", grey(light) - 107 > 40 and grey(light) - grey(dark) > 45 and abs(grey(dark) - 107) > 6, (light, dark))
print("\nALL GOOD" if not bad else f"\n{bad} BAD")
sys.exit(bool(bad))
