#!/usr/bin/env python3
"""Does the shade stay on the cloth? (scripts/stage/steady.py, ink.flowing) Every test has its counter-test: lit drawing by drawing, as before 26 December 2026, it has to fail. About 15 seconds."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "stage"), str(HERE)]
import ink
import steady

bad = []


def ok(what, good, more=""):
    print(("ok    " if good else "WRONG ") + what + ("" if good else f"   {more}"), flush=True)
    good or bad.append(what)


# ---- one piece of cloth, 30 x 30 corners, on 24 pictures: what the light on it does is written down here
n, T0 = 30, list(range(0, 48, 2))
i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
T = np.concatenate([np.stack([i, i + 1, i + n], 1), np.stack([i + 1, i + n + 1, i + n], 1)])
x, y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
flat, area, rng = x.ravel(), np.ones(n * n), np.random.default_rng(3)


def film(light, hidden=lambda t: 0 * flat):
    return [({"coat": (light(t).astype("f4"), hidden(t).astype("f4"))}, {}, {"coat": (("coat",), T, area)}) for t in T0]


def sides(rows, **k): return np.stack([steady.settle(T0, rows, **k)[t]["coat"] > 0 for t in T0])


def changes(S): return (S[1:] != S[:-1]).mean(), ((S[1:-1] != S[:-2]) & (S[2:] == S[:-2])).mean()


tremble = film(lambda t: .5 * flat + rng.normal(0, .09, n * n) + .06 * np.sin(t))
ok("a body that only breathes: its shade stands still", changes(sides(tremble))[0] < .002, changes(sides(tremble)))
ok("  lit drawing by drawing it would tremble", changes(sides(tremble, hold=0))[0] > .01, changes(sides(tremble, hold=0)))
turn = film(lambda t: np.sin(np.radians(-40 + 80 * t / 46)) + .3 * flat + rng.normal(0, .05, n * n))
S = sides(turn)
ok("a body that turns to the light: every spot changes sides once, and none goes back", S[0].mean() < .1 and S[-1].mean() > .9 and (S[1:] != S[:-1]).sum(0).max() <= 1, ((S[1:] != S[:-1]).sum(0).max(), S[0].mean(), S[-1].mean()))
passing = film(lambda t: .4 + 0 * flat, lambda t: (np.abs(flat) < .3) * (18 <= t <= 24.))
ok("an arm that swings past throws no shadow for four drawings", sides(passing).all(), 1 - sides(passing).mean())
staying = film(lambda t: .4 + 0 * flat, lambda t: (np.abs(flat) < .4) * (t >= 18.))
ok("  an arm that stays before the chest does", not sides(staying)[-1].reshape(n, n)[n // 2, n // 2] and sides(staying)[0].all())
chest = flat < 0                                               # a shirt: chest and sleeve are two pieces over the same corners, the chest stands in the shadow of an arm, and the whole person is lit a little brighter than the lamp alone would


def shirt(says):
    """says: what the sleeve reports about corners that belong to the chest."""
    rows = [({"chest": (np.where(chest, .4, 0).astype("f4"), chest.astype("f4")), "sleeve": (np.where(chest, says, .4).astype("f4"), 0 * flat.astype("f4"))}, {"chest": .3, "sleeve": .3}, {"shirt": (("chest", "sleeve"), T, area)}) for _ in T0]
    return steady.settle(T0, rows)[T0[-1]]["chest"].reshape(n, n)[2:-2]      # away from the edge


ok("a sleeve does not light the chest: what is in the shadow stays in it", (shirt(0.)[:, 2:12] < 0).all() and (shirt(0.)[:, 18:28] > 0).all(), ((shirt(0.)[:, 2:12] < 0).mean(), (shirt(0.)[:, 18:28] > 0).mean()))
ok("  if it had a say there, the shadow would be gone, as in the café on 26 December", (shirt(.2)[:, 2:12] > 0).all(), (shirt(.2)[:, 2:12] > 0).mean())
size = lambda t: .245 + .045 * np.sin(t / 1.6)                 # a patch of light just as large as a patch has to be, sometimes a little more, sometimes less
patch = film(lambda t: np.where((flat + 1) / 2 < size(t), .5, -.5))
blinks = lambda S: sum(bool(a.any()) != bool(b.any()) for a, b in zip(S, S[1:]))
calm = steady.CALM
steady.CALM = .1                                               # the patch itself, not its average
S = sides(patch)
ok("a patch of light that is just large enough comes once and stays", blinks(S) <= 1 and S[-1].any(), [bool(s.any()) for s in S])
keep, steady.STAY = steady.STAY, 1.2
ok("  without a memory it would come and go", blinks(sides(patch)) > 2, [bool(s.any()) for s in sides(patch)])
steady.STAY, steady.CALM = keep, calm
crumb = film(lambda t: np.where(np.hypot(flat - .3, y.ravel() - .2) < .12, -.5, .5))
ok("a crumb of shade in the middle of the light is left out", sides(crumb).all(), 1 - sides(crumb).mean())

# ---- the line of the border
h, w = 260, 320
Y, X = np.mgrid[:h, :w]
mask = np.hypot((X - 160) / 150, (Y - 130) / 120) < 1


def border(k, flow):
    """The painted shade of a shape whose border has a small notch that is a little deeper on every second drawing."""
    import skia as sk
    dark = mask & (X > 150 + 18 * np.sin(Y / 60) + (9. + 3. * (k % 2)) * np.exp(-((Y - 130) / 16) ** 2))
    p = ink.flowing(dark, mask, 11., 60, (0, 0), 1.86) if flow else ink.angular(dark, 11., 60)
    f = sk.Surface(w, h)
    f.getCanvas().clear(0xff000000)
    f.getCanvas().drawPath(p, sk.Paint(Color=0xffffffff))
    return (f.toarray()[..., 0] > 127) & mask, dark


moved = lambda flow: max((border(k, flow)[0] ^ border(k + 1, flow)[0]).sum() for k in range(3))
ok("a small change of the shape is a small change of its border", moved(True) < 150, moved(True))
ok("  the border with as few corners as possible jumps by more", moved(False) > 1.5 * moved(True), (moved(False), moved(True)))
got, dark = border(0, True)
ok("  and the smooth border still lies where the shade is", (got ^ dark).sum() < .02 * mask.sum(), (got ^ dark).sum() / mask.sum())
ok("all in the shade is all in the shade, up to the edge", ink.flowing(mask, mask, 11., 60, (0, 0), 1.86).contains(12., 130.) and ink.flowing(mask & False, mask, 11., 60, (0, 0), 1.86).isEmpty())

print("ALL GOOD" if not bad else f"WRONG: {len(bad)}: " + "; ".join(bad))
sys.exit(bool(bad))
