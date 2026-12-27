"""up.py: hair that is combed back or pinned up, built like the real drawings (three stills, read under a grid).

Every lock is a LINE with a narrow shadow lying along its lower side: 5 to 7 units wide, 40 to 70 long, pointed at both ends. The lines fan out from the hairline in groups of two and three, none as long
as its neighbour. The part away from the light is one connected shadow whose edge ends in long teeth along the comb. The shine is one broken band of short lenses across the locks, never a row of arcs.
Loose strands keep one width, bend once, and end in a point; each throws a thin shadow on the skin.

    mass(c, shape, P, K, conv)      K = dict(D=[...], W=[(curve, width[, side])], L=[(curve, weight, start, end)], S=[(curve, width)])
    strand(c, curve, w, P, ...)     one loose strand
Curves are written in the coordinates of the head (parts.py). ladies.py shows a whole one. conv: a function points -> points, if somebody has read them off a leaning head."""
import numpy as np
from pen import ink
from parts import *
from parts import _even
import small as SM


def _n(s):
    d = np.gradient(s, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]
    return np.stack([-d[:, 1], d[:, 0]], 1)


def points(K, conv=None):
    Q = [(x, y) for x, y, _ in row(K)] if isinstance(K, str) else [(p[0], p[1]) for p in K]
    if conv is not None: Q = [tuple(p) for p in np.asarray(conv(np.array(Q, float)))]
    return [(x, y, 0) for x, y in Q]


def corners(K, conv=None):
    """Like points, but the corners of a shape ("x,y!") stay corners."""
    R = row(K); Q = np.array([(x, y) for x, y, _ in R], float); Q = np.asarray(conv(Q)) if conv is not None else Q
    return [(x, y, r[2]) for (x, y), r in zip(Q, R)]


def wedge(K, w, side=1, peak=.40):
    """The shadow of one lock: it lies along the curve on one side (1 = below, for a curve drawn from left to right) and is pointed at both ends."""
    s = _even(K, 44); t = np.linspace(0, 1, 44); h = np.interp(t, (0, peak * .45, peak, peak + (1 - peak) * .5, 1), (0, .74, 1, .56, 0)) * w * side
    return poly(s, (s + _n(s) * h[:, None])[::-1])


def lens(K, w):
    s = _even(K, 30); h = (np.sin(np.pi * np.linspace(0, 1, 30)) ** .75 * w / 2)[:, None]; N = _n(s)
    return poly(s + N * h, (s - N * h)[::-1])


def mass(c, shape, P, K, conv=None, base='hair', dark='hair2', line_='hair_', light=.50, w=.98):
    if SM.now(c): SM.hair(c, shape, P, K, lambda k: points(k, conv), lambda d: corners(d, conv), wedge, base, dark, line_, light); w and cline(c, shape, P[line_], W * w, .0, .0, closed=True); return
    fill(c, shape, P[base])
    with inside(c, shape):
        for d in K.get('D', ()): fill(c, corners(d, conv), P[dark])
        for q_ in K.get('W', ()): c.drawPath(wedge(points(q_[0], conv), q_[1], q_[2] if len(q_) > 2 else 1), paint(P[dark]))
        for k, h in K.get('S', ()): c.drawPath(lens(points(k, conv), h), paint(blend(P[base], P['shine'], light)))
        for q_ in K.get('W', ()): ink(c, points(q_[0], conv), W * 1.12, P[line_], .10, .45, .06, weight=0)
        for k, u, a, b in K.get('L', ()): ink(c, points(k, conv), W * u, P[line_], a, b, .06, weight=0)
    if w: cline(c, shape, P[line_], W * w, .0, .0, closed=True)


def strand(c, K, w, P, conv=None, sway=0, base='hair', dark='hair2', line_='hair_', skin=None, face=None, root=.55, off=(1.9, 2.6)):
    """One loose strand. root: width at the root, as a share of the full width (it comes out from under the hair)."""
    if (tiny := SM.now(c)) and w < 4.5: return                       # a hair by itself is dirt on a small head
    Q = points(K, conv); n = len(Q) - 1; L = max(1., abs(Q[-1][1] - Q[0][1])); up_ = L - (L * L - min(.7 * L, abs(sway)) ** 2) ** .5                 # a lock that swings out does not get longer: its tip rises
    Q = [(x + sway * (i / n) ** 1.6, y - up_ * (i / n) ** 1.6 * (1 if Q[-1][1] > Q[0][1] else 0), 0) for i, (x, y, _) in enumerate(Q)]; s = _even(Q, 56); t = np.linspace(0, 1, 56); N = _n(s)
    h = np.interp(t, (0, .22, .62, .84, 1), (root, 1, .84, .46, 0))[:, None] * w / 2; A, B = s + N * h, s - N * h
    if skin is not None and face is not None:
        with inside(c, face), posed(c, 0, (0, 0), *off): c.drawPath(poly(A, B[::-1]), paint(skin))
    c.drawPath(poly(A, B[::-1]), paint(P[base]))
    if w > 2.6: c.drawPath(poly(s + N * h * .1, (s + N * h * (1 if N[20][0] > 0 else -1))[::-1]), paint(P[dark]))
    for e in (A, B)[:1 if tiny else 2]: ink(c, e, W * .86, P[line_], .10, .08, .14, weight=.15)


def underside(c, shape, P, K, conv=None, dark='hair3'):
    """The hair lifts off the forehead: along the hairline one looks into the dark, in flat crescents."""
    if SM.now(c): return
    with inside(c, shape):
        for q_ in K: c.drawPath(wedge(points(q_[0], conv), q_[1], q_[2], .5), paint(P[dark]))
