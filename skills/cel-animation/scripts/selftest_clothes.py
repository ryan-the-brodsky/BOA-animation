#!/usr/bin/env python3
"""Clothes that hang and lie: a wide skirt over walking legs, a collar round the neck, the knot of a tie. Half a minute, no checker is asked."""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "stage")]
import cv2
import numpy as np
import chart, dressed, necks, wardrobe

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


def parts(im, *colours, least=60):
    """The pieces of these colours in a picture: (area, x, y of the middle, highest y)."""
    m = np.zeros(im.shape[:2], bool)
    for h in colours:
        m |= np.abs(im[..., :3].astype(int) - [int(h[i:i + 2], 16) for i in (4, 2, 0)]).max(2) < 12
    _, _, info, mid = cv2.connectedComponentsWithStats(cv2.morphologyEx(m.astype("u1"), cv2.MORPH_CLOSE, np.ones((5, 5), "u1")))
    return [(int(a[4]), *(int(v) for v in c), int(a[1])) for a, c in zip(info[1:], mid[1:]) if a[4] > least]


print("Collar and tie")
LOW = {"kind": "trousers", "colour": "2f3440"}
SUIT = {"body": {"who": "man"}, "hair": {"style": "short", "colour": "4a3428"}, "top": {"kind": "shirt", "colour": "dfe3e6", "neck": "collar"}, "tie": {"colour": "7a2f35"}, "bottom": LOW,
        "coat": {"kind": "jacket", "colour": "3a4a66", "open": True}}
WHITE, RED = ("dfe3e6", wardrobe.shade("dfe3e6")), ("7a2f35", wardrobe.shade("7a2f35"))
for az in 100, 140, 180, 220, 260:
    p = parts(necks.shown(SUIT, az, {}, size=520)[0], *WHITE)
    ok(f"seen from {az} degrees the shirt collar is one band above the jacket collar", len(p) == 1, p)
im, at = necks.shown(SUIT, 0, {}, size=520)[:2]
p, r = parts(im, *WHITE), parts(im, *RED)
ok("no scrap of the shirt lies on a shoulder", all(abs(x - 260) < 90 for _, x, _, _ in p), p)
ok("the tie has a knot, up between the points of the collar", min(y for *_, y in r) < min(y for a, *_, y in p if a > 400) + 45, (r, p))
TAN = "e0a878"


def red_of(im, close=5):
    m = np.zeros(im.shape[:2], "u1")
    for h in RED:
        m |= (np.abs(im[..., :3].astype(int) - [int(h[i:i + 2], 16) for i in (4, 2, 0)]).max(2) < 12).astype("u1")
    return cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((close, close), "u1")) > 0


for az, turn in (0, 0), (30, 40), (330, -60):                  # before, one saw the throat beside the knot at 30 degrees
    im = necks.shown({**SUIT, "skin": TAN}, az, {"head": {"turn": turn}}, size=520)[0]
    y, x = np.nonzero(red_of(im))
    y0, x0 = int(y.min()) + 6, int(np.median(x[y < y.min() + 24]))
    near = parts(im[y0:y0 + 60, max(0, x0 - 34):x0 + 34], TAN, wardrobe.shade(TAN), least=8)
    ok(f"seen from {az} degrees there is shirt beside the knot, no skin", not near, near)
for az in 12, 348:                                             # a broad chest: there the knot hung beside the tie, 10 to 12 hundredths of its width
    m = red_of(necks.shown({**SUIT, "body": {"who": "heavy man"}, "coat": {**SUIT["coat"], "open": False}}, az, {}, size=1200)[0], 13)
    top = int(np.flatnonzero(m.any(1))[0])
    edge = np.array([np.flatnonzero(m[y])[[0, -1]] for y in range(top + 8, top + 110) if m[y].any()])
    step = float(np.abs(edge[6:] - edge[:-6]).max() / np.median(edge[:20, 1] - edge[:20, 0]))
    ok(f"seen from {az} degrees the tie hangs under its knot, not beside it", step < .085, round(step, 3))
old = {**SUIT, "body": {"who": "old man"}, "coat": {"kind": "uniform", "colour": "5d6b4e"}}
p = [q for q in parts(necks.shown(old, 180, {}, size=520)[0], *WHITE) if q[2] > 290]
ok("no window in the back of the uniform where the neck bends forward", not p, p)

print("A bent arm before a jumper of one colour")
import ink, pose

JUMPER = {"body": {"who": "man"}, "top": {"kind": "pullover", "colour": "d9a52f"}, "bottom": LOW}


def edges(az, **arms):
    """How long the edges of forearms on their own upper arms are, in heads."""
    found, was = [], wardrobe.crook

    def spy(S, *a):
        out = was(S, *a)
        found.extend(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / wardrobe.tall(S) for q in out)
        return out
    wardrobe.crook = spy
    o, k = wardrobe.person(JUMPER)
    p = pose.Person(o.b, {"pose": "stand", **arms})
    a = np.radians(az)
    fwd, right = np.array([-np.sin(a), np.cos(a), 0.]), np.array([np.cos(a), np.sin(a), 0.])
    wardrobe.draw(k, wardrobe.still(o, p), ink.View(p.P["spine01"] - fwd * 5, right, (0, 0, 1.), fwd, 2400, 500, 500), 1000, 1000, 2)
    wardrobe.crook = was
    return [round(float(q), 2) for q in found]


holds = {"left hand": {"to": [.06, -.30, 1.22], "shape": "relaxed", "elbow": "out down"}}
e = [edges(az, **holds) for az in (-30, 0, 30)]
ok("the forearm has its edge on the upper arm too, from the cuff to the crook of the elbow", max(map(sum, e)) > .25, e)
ok("an arm that hangs has none", not edges(0, **{"left arm": {"front": 2, "out": 9, "bend": 10}, "right arm": {"front": 2, "out": 9, "bend": 10}}))

print("The edge of a face")


def jaw(az, nod):
    """The line of the lower jaw in heads: how far its middle lies below the chin of the skeleton, how wide it is, how much of the underside one sees."""
    seen, was = [], wardrobe.underjaw

    def spy(S, o, skin):
        was(S, o, skin)
        seen.append((S, o))
    wardrobe.underjaw = spy
    at = necks.shown(SUIT, az, {"nod": nod} if nod else {}, size=520)[1]
    wardrobe.underjaw = was
    S, o = seen[-1]
    if not S.jaw:
        return None
    q, h = S.jaw[0], wardrobe.tall(S)
    return round(float(np.ptp(q[:, 0])) / h, 2), round(float(cv2.contourArea(S.jaw[1].astype("f4"))) / h ** 2, 3), at


for az in 0, 32, 80:
    a, b = jaw(az, 0), jaw(az, -28)
    ok(f"from {az} degrees the face ends at the jaw, and whoever looks up shows more of the underside", a and b and a[0] > .25 and b[1] > a[1] + (.02 if az < 60 else .005), (a and a[:2], b and b[:2]))

print("A shape that cannot be cut")
import skia
import cutsafe
circle, box, plain, tries = skia.Path().addCircle(50, 50, 30), skia.Path().addRect(skia.Rect.MakeLTRB(50, 0, 100, 100)), cutsafe._op, []


def fails(a, b, how, often=2):
    tries.append(b)
    if len(tries) <= often:
        raise RuntimeError("Failed to apply op")
    return plain(a, b, how)


cutsafe._op = fails
half = skia.Op(circle, box, skia.PathOp.kDifference_PathOp)
ok("is tried again, a hundredth of a point beside", len(tries) == 3 and abs(half.computeTightBounds().right() - 50) < .1, (len(tries), half.computeTightBounds().right()))
cutsafe._op = lambda a, b, how: fails(a, b, how, 99)
half = skia.Op(circle, box, skia.PathOp.kDifference_PathOp).computeTightBounds()
ok("and if nothing helps, it is cut as a surface of fine points", abs(half.right() - 50) < .2 and abs(half.left() - 20) < .2, (half.left(), half.right()))
shred = skia.Path().addCircle(30, 50, 4)                       # what Skia made of a shirt: no error, only 2 percent of it
ok("a shred is seen", cutsafe.wrong(circle, box, skia.PathOp.kDifference_PathOp, shred) and not cutsafe.wrong(circle, box, skia.PathOp.kDifference_PathOp, plain(circle, box, skia.PathOp.kDifference_PathOp)))
cutsafe._op = lambda a, b, how: shred
ok("and never gets into a drawing", all(abs(getattr(skia.Op(circle, box, how).computeTightBounds(), side)() - x) < .2 for how, side, x in (
    (skia.PathOp.kDifference_PathOp, "right", 50), (skia.PathOp.kIntersect_PathOp, "left", 50), (skia.PathOp.kUnion_PathOp, "right", 100))))
cutsafe._op = plain

print("A wide skirt")
work = Path(tempfile.mkdtemp(prefix="clothes-"))
(work / "cast").mkdir()
(work / "film.json").write_text("{}")
(work / "cast" / "rose.json").write_text(json.dumps({"body": {"who": "woman"}, "top": {"kind": "dress", "colour": "b8483f", "sleeve": "short", "neck": "round", "length": .72, "loose": 1.6}}))
here = os.getcwd()
os.chdir(work)
chart.main(["new", "walk", "rose-walks", "rose", "."])
c = json.loads((work / "charts" / "rose-walks.json").read_text())
(work / "charts" / "rose-walks.json").write_text(json.dumps({**c, "because": "she goes home", "leaves": "she is gone"}))


class Enough(Exception):
    pass


def drawn(d, wear, *more):
    raise Enough(next(iter(wear.values())))


chart._drawn, kept = drawn, chart._drawn
try:
    chart.main(["make", "charts/rose-walks.json"])
except Enough as e:
    wearer = e.args[0]
chart._drawn = kept
os.chdir(here)
D = wearer.cloth
o, g = D.o, D.o.garment("top")
net = g.get("swings", g["net"])
hem, low = net.V[:, 2] < net.V[:, 2].min() + .03, net.V[:, 2] < o.R - .15
legs = np.unique(o.b.faces[np.isin(o.b.face_part, [wardrobe.PARTS.index(x) for x in ("thigh.L", "thigh.R", "shin.L", "shin.R")])])
a = np.arange(16) * np.pi / 8
U, width, out = np.stack([np.cos(a), np.sin(a)]), [], 0.
for t in range(24, 58, 2):
    st = D.to(t)
    X, L = D.soft["top"].X, st["V"][legs]
    way = st["G"]["root"] @ np.array([0, -1., 0])
    width.append(np.ptp(X[hem] @ way))
    Y = st["top"]
    ends = X[hem][(X[hem][:, :2] @ U).argmax(0), 2]            # how low the cloth hangs on each side: a lifted heel raises it, and below it one sees the leg
    for z in np.arange(X[low, 2].min() + .04, o.R - .22, .05):
        q, k = Y[np.abs(Y[:, 2] - z) < .03], L[np.abs(L[:, 2] - z) < .012]
        if len(q) > 20 and len(k):
            out = max(out, (((k[:, :2] @ U).max(0) - (q[:, :2] @ U).max(0)) * (ends < z - .03)).max())
w = np.array(width) * 100
ok("does not open and shut with every step like a bellows", np.abs(np.diff(w)).mean() < 4.5 and w.max() / w.min() < 1.4, w.round().tolist())
ok("no leg goes through it", out < .015, f"{out * 100:.1f} cm")
shutil.rmtree(work)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
