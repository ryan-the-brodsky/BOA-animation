#!/usr/bin/env python3
"""Does the hand at rest still look like a hand? Run it after every change of scripts/stage/wardrobe.py or pose.py.

It draws only the hand, in ink, from eight sides, for three bodies, standing and walking, left and right, large and small. Two faults are counted that make a hand read as a rake:
a finger tip that runs into a spike, and a finger that stands alone with background between it and its neighbour. About a minute. An argument OUT.jpg also saves the drawings, to look at."""
import sys
from pathlib import Path
if __name__ == "__main__":
    import right_python; right_python.go()
sys.path[:0] = [str(Path(__file__).resolve().parent / "stage")]
import cv2, numpy as np, skia as sk
import body as B, drawn, ink, pose as PO, wardrobe as W
from body import PARTS

HAND = ("hand", "thumb", "index", "middle", "ring", "little")
FINGER = {n: i + 1 for i, n in enumerate(("index", "middle", "ring", "little", "thumb"))}
SPIKE, KEEP, FINE = .12, .28, 40      # a spike is deeper than .12 of a finger's width; a disc of .28 of the width is rolled through the outline from inside; the finger is made 40 points wide for it


def drawing(b, p, side, turn, size, mesh):
    """One hand with its forearm. size: points for a metre. -> picture, what is known about it"""
    V, N, T, part = B.fine(b, mesh, 1)
    use = np.isin(part, [PARTS.index(f"{n}.{side}") for n in ("forearm",) + HAND])
    name = [PARTS[q].split(".")[0] for q in part[use]]
    finger, hand = np.array([FINGER.get(n, 0) for n in name]), np.array([n in HAND for n in name])
    w = h = int(.30 * size)
    c, a = p.P["wrist." + side] * .4 + p.P["finger3-3." + side] * .6, np.radians(turn)
    fwd, right = np.array([-np.sin(a), np.cos(a), 0.]), np.array([np.cos(a), np.sin(a), 0.])
    v = ink.View(c - fwd * 7, right, np.cross(right, fwd), fwd, 7 * size, w / 2, h / 2).scaled(2)
    s = W.Sheet(v, w * 2, h * 2, drawn.SUN, 2)
    q = s.add("arm" + side, V, T[use], W.two("e9bd9c"), N=N, eps=5., blur=4., least=140)
    s.look()
    s.top = np.zeros((h * 2, w * 2), "i2")
    long = float(np.linalg.norm(b.J["finger3-3.R"] - b.J["wrist.R"]) + np.linalg.norm(b.T["finger3-3.R"] - b.J["finger3-3.R"]))
    got = W.handed(s, q, finger, hand, long * v.f / 7.)
    im = np.zeros((h, w, 4), "u1")
    u = sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(w, h, sk.kBGRA_8888_ColorType, sk.kPremul_AlphaType), im)
    g = u.getCanvas(); g.clear(0xffd2d2d2); g.scale(.5, .5)
    g.drawPath(got["path"], ink.pen(3.9)); g.drawPath(got["path"], ink.fill(W.two("e9bd9c")[0])); g.clipPath(got["path"], sk.ClipOp.kIntersect, True)
    for line, x, y in got["lines"]:
        g.drawPath(ink.brush(line, 2.3 * x, 2.3 * y, 1.4), ink.fill(ink.INK))
    u.flushAndSubmit()
    return im[..., :3].copy(), got, q, v


def spikes(path, wide, keep):
    k = FINE / wide; r = path.computeTightBounds(); m = 16
    w, h = int(r.width() * k) + 2 * m, int(r.height() * k) + 2 * m
    a = np.zeros((h, w), "u1")
    u = sk.Surface.MakeRasterDirect(sk.ImageInfo.Make(w, h, sk.kAlpha_8_ColorType, sk.kPremul_AlphaType), a)
    g = u.getCanvas(); g.translate(m - r.left() * k, m - r.top() * k); g.scale(k, k); g.drawPath(path, sk.Paint(AntiAlias=False)); u.flushAndSubmit()
    full = (a > 127).astype("u1")
    round_ = cv2.morphologyEx(full, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(round(KEEP * FINE)) + 1,) * 2))
    deep = cv2.distanceTransform(1 - round_, cv2.DIST_L2, 5) * full / FINE
    ys, xs = np.nonzero(deep > .03)
    ok = keep(np.stack([(xs - m) / k + r.left(), (ys - m) / k + r.top()], 1))
    t = np.zeros(full.shape, "f4"); t[ys[ok], xs[ok]] = deep[ys[ok], xs[ok]]
    n, lab, _, _ = cv2.connectedComponentsWithStats((t > 0).astype("u1"))
    return [float(t[lab == i].max()) for i in range(1, n)]


def alone(form, finger, wide, way):
    """Background between two fingers on the same level, wider than .15 and longer than .5 of a finger's width. The thumb is not asked."""
    h, w = form.shape; s = int(np.hypot(h, w)) + 4
    R = cv2.getRotationMatrix2D((w / 2, h / 2), -np.degrees(np.arctan2(way[0], way[1])), 1.); R[:, 2] += [(s - w) / 2, (s - h) / 2]
    M = cv2.warpAffine(form.astype("u1"), R, (s, s), flags=cv2.INTER_NEAREST) > 0
    L = cv2.warpAffine(finger.astype("u1"), R, (s, s), flags=cv2.INTER_NEAREST)
    F = M & (L > 0) & (L < 5)
    gap = (np.maximum.accumulate(F, 1) & np.maximum.accumulate(F[:, ::-1], 1)[:, ::-1] & ~M).astype("u1")
    gap = cv2.morphologyEx(gap, cv2.MORPH_OPEN, np.ones((1, 2 * max(1, int(round(.075 * wide))) + 1), "u1"))
    return int((cv2.connectedComponentsWithStats(gap)[2][1:, 3] > .5 * wide).sum())


if __name__ == "__main__":
    all_, sharp, apart, worst, rows, where = 0, 0, 0, 0., [], []
    for who in ("man", "woman", "heavy man"):
        b = W.body_of({"body": {"who": who}}); W.at_rest(b)
        for name, spec in (("standing", {"pose": "stand", "face": 0}), ("walking", {"pose": "walk", "phase": .25, "face": 0})):
            p = PO.Person(b, spec); mesh = p.mesh()
            for side in "RL":
                for size in (330, 160):
                    row = []
                    for turn in range(0, 360, 45):
                        im, got, q, v = drawing(b, p, side, turn, size, mesh)
                        a, z = v(p.P["wrist." + side][None])[0, :2], v(p.P["finger3-3." + side][None])[0, :2]
                        way = (z - a) / (np.linalg.norm(z - a) + 1e-9)
                        bad = spikes(got["path"], got["fw"], lambda x: (x - a) @ way > .1 * np.linalg.norm(z - a))
                        h = q.hand
                        gaps = alone(h["form"], h["lab"], h["fw"] * h["k"], way)
                        all_ += 1; sharp += sum(x > SPIKE for x in bad); apart += gaps; worst = max([worst, *bad])
                        if gaps or any(x > SPIKE for x in bad):
                            where.append(f"{who}, {name}, {side}, seen from {turn} degrees, {size} points a metre")
                        row.append(cv2.resize(im, (200, 200), interpolation=cv2.INTER_CUBIC))
                    if size == 330:
                        rows.append(np.hstack(row))
    if len(sys.argv) > 1:
        cv2.imwrite(sys.argv[1], np.vstack(rows))
    good = sharp + apart <= all_ // 50
    print("%s: %d drawings of a hand at rest, %d tips too sharp, %d gaps between fingers, deepest spike %.2f of a finger's width (limit %.2f)" % ("ALL GOOD" if good else "FAULT", all_, sharp, apart, worst, SPIKE))
    for x in where[:10]:
        print("  look at:", x)
    sys.exit(0 if good else 1)
