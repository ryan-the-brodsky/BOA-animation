"""Program gate, any film: does the place lean? What is upright in reality (posts, door frames, corners, window frames) is measured outside the people. The question "camera" did not see a room that leaned by 8 degrees; a number does."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2
import numpy as np
import plans                                                   # noqa: F401  it finds the other programs

WIDE = 960
LONG = .09                                                     # length of a line as a part of the picture height: shorter ones are drawing, not building
NEAR = 28                                                      # degrees from upright: beyond that it is a roof, a stair, an arm


def upright(p, boxes=()):
    """(degrees by which the upright lines of a picture lean, how much of the height all of them together have, spread). Lines that lean outwards on both sides (we look up or down) cancel each other out."""
    g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY)
    k = p.shape[1] / 1920
    L = cv2.createLineSegmentDetector().detect(g)[0]
    if L is None:
        return 0., 0., 0.
    L = np.asarray(L, float).reshape(-1, 4)
    a, b = L[:, :2], L[:, 2:]
    flip = a[:, 1] > b[:, 1]
    a[flip], b[flip] = b[flip].copy(), a[flip].copy()
    d = b - a
    n, t = np.hypot(*d.T), np.degrees(np.arctan2(d[:, 0], d[:, 1]))
    mid = (a + b) / 2
    keep = (n > LONG * p.shape[0]) & (abs(t) < NEAR)
    for x0, y0, x1, y1 in boxes:
        keep &= ~((mid[:, 0] > x0 * k) & (mid[:, 0] < x1 * k) & (mid[:, 1] > y0 * k) & (mid[:, 1] < y1 * k))
    n, t = n[keep], t[keep]
    if not len(n):
        return 0., 0., 0.
    o = np.argsort(t)
    c = np.cumsum(n[o]) / n.sum()
    q = lambda v: float(t[o][min(len(t) - 1, int(np.searchsorted(c, v)))])
    return q(.5), float(n.sum() / p.shape[0]), q(.8) - q(.2)


# Measured on 84 shots of a drawn film: 72 lean by less than 4 degrees; those that lean by more and yet have lines that agree with each other (spread) were two: the room of which the client had said that it
# seemed tilted (5.3), and a street with leaning gate posts (6.1). Ruins and explosions have a spread of 20 and more: nobody can say what is upright there
LEAN, LINES, AGREE = 4., 1., 10.
MOST = 15.                                                     # more than that is no room that leans: a floor from above, a page, a shadow
WHEN = (.1, .5, .9)


def look(m, pieces):
    """A look and no fault: of four shots that it named in 212, two did lean; an open book and a cloud of dust did not."""
    out = {}
    for p in pieces:
        s = m.shot(p.shots[0])
        F = sorted({round((s["n"] - 1) * k) for k in WHEN})
        P = m.pictures([(s["shot"], f) for f in F], WIDE)
        R = [upright(P[s["shot"], f], [q["box"] for q in m.people(s["shot"], f).values() if q.get("box")]) for f in F if (s["shot"], f) in P]
        T = [t for t, n, spread in R if n >= LINES and spread < AGREE]
        t = sorted(T, key=abs)[len(T) // 2] if T else 0.
        bad = len(T) >= 2 and LEAN < abs(t) < MOST and "slant" not in str(s["row"].get("meant", ""))
        out[p.key] = {"weight": 1 if bad else 0, "numbers": {"degrees": round(t, 1), "pictures": len(T)},
                      "say": f"the place leans by {abs(t):.0f} degrees to the {'left' if t > 0 else 'right'}: posts, door frames and corners are not upright. Hold the camera straight. Is it meant (somebody falls, a ship)? Then \"meant\": {{\"slant\": \"why\"}} in the shot" if bad else ""}
    return out
