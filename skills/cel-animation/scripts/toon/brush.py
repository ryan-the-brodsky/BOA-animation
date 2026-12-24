"""The brush for things: a few strokes for everything that people hold, use or push, so that all of it comes from one hand. A sheet: python3 scripts/toon/toon.py sheet OUT.png brush

    # things/crate.py
    from toon.brush import *
    HEADS = 1.6                                                # how high its box is: 1 is the head of a grown-up, 23 cm
    BOX = (-60, -80, 60, 4)
    def draw(c, state):
        v = shape("-50,-70! 48,-72! 52,0! -52,0! z")
        frame(c, *BOX)
        coat(c, v, "wood", 1)                                  # paint first
        grain(c, v, "wood", 2, 5)
        dark(c, v, "wood", "10,-80! 60,-80! 60,10! 24,10! z")  # then its dark side, in one shape
        edge(c, v, 6, 3)                                       # the line last
        held(c, 0, -70)

For what moves or changes: every stroke is a line or a shape of the film machine, drawn again for each picture. What stands still for the whole shot is a place: gouache.py.

    edge(c, v, w, seed)            a contour: pulled in strokes from corner to corner, thick on the side away from the light, thin and here and there gone
                                   in the light; the strokes cross a little at the corners. A loose second pass wanders beside it
    coat(c, v, colour, seed)       paint. It does not meet the line everywhere: a sliver of the light undercoat stays
    dark(c, v, colour, *shapes)    hard-edged shadow shapes in the second colour, cut at the edge of the thing v. lit(...) the same in the light colour
    dry(c, v, w, colour, seed)     one pull of a dry brush: hairs that begin and end where they like
    grain(c, v, colour, ...)       wood
    scribble(c, x0, y0, x1, y1, h) a line of handwriting that nobody needs to read
    frame(c, x0, y0, x1, y1)       an invisible box: the film machine measures a thing by its box, and the box must not change with the state
    held(c, x, y)                  tells the film machine where a hand holds the thing (other canvases do not care)"""
import math

import numpy as np
import skia as sk

from . import pen
from .letters import _strip, block, dab, fit, line_path, lines_of, width, write  # noqa: F401  (they belong to the box of tools)
from .pen import Shape, at, box, clip, ell, ink, inside, mix, noise, path, rnd, shape, solid, tone, wash  # noqa: F401


def _light(c):
    try:
        return np.array(pen.to_light(c))
    except Exception:
        return np.array(pen.style.LIGHT) / np.hypot(*pen.style.LIGHT)


def _along(p, step):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < 1e-6:
        return None
    n = int(clip(s[-1] / step, 7, 700))
    u = np.linspace(0, s[-1], n)
    q = np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)
    t = np.gradient(q, axis=0)
    t /= np.hypot(*t.T)[:, None] + 1e-9
    return q, u, t


def edge(c, v, w=7., seed=0, color="ink", light=.36, gaps=.6, over=1., loose=.28, a=1., ends=.42):
    """The contour of a shape, or an open line. light: thickness in the light (1 = as thick as in the shade). gaps: how readily the line breaks off in the
    light. over: how far the strokes run past a corner. loose: strength of the second pass."""
    v = shape(v)
    p, L = pen._line(v), _light(c)
    if len(p) < 2:
        return
    runs = []
    if v.closed:
        ring = p[:-1]
        n = len(ring)
        area = float(np.sum(ring[:, 0] * np.roll(ring[:, 1], -1) - np.roll(ring[:, 0], -1) * ring[:, 1]))
        side = 1. if area > 0 else -1.
        k = np.flatnonzero(v.corner) * 10
        if len(k):
            for i, s in enumerate(k):
                e = k[(i + 1) % len(k)]
                runs.append((ring[np.arange(s, (e if e > s else e + n) + 1) % n], 0))
        else:                                                                    # a round thing: the pen begins where the light is, and its end crosses its beginning
            t = np.roll(ring, -2, 0) - np.roll(ring, 2, 0)
            o = np.stack([t[:, 1], -t[:, 0]], 1) * side
            s = (int(np.argmax(o @ L)) + int((rnd(seed, 1) - .5) * n * .12)) % n
            runs.append((ring[np.arange(s, s + n + max(2, n // 16)) % n], 1))
    else:
        side = 0.
        k = [0, *[i * 10 for i in np.flatnonzero(v.corner) if 0 < i < len(v.p) - 1], len(p) - 1]
        runs = [(p[i:j + 1], 0) for i, j in zip(k, k[1:])]
    main, second = sk.Path(), sk.Path()
    for j, (r, round_) in enumerate(runs):
        m = _along(r, max(2., w * .45))
        if m is None:
            continue
        q, u, t = m
        z, D = seed * 3.13 + j * 8.7 + .5, u[-1]
        n = np.stack([t[:, 1], -t[:, 0]], 1)
        dark = .5 - .5 * (n @ L) * side if side else .55 + .25 * np.abs(n @ L)
        h = .5 * w * (light + (1.18 - light) * dark ** 1.15) * (1 + .26 * noise(u / (w * 13) + z, 0) + .10 * noise(u / (w * 3.1) + z * 1.7, 1))
        far = np.minimum(u, D - u)
        h = h * np.clip(ends + (1 - ends) * far / min(w * 4.5, D * .4 + 1e-6), 0, 1)
        if side and gaps and D > w * 9:                                          # the line lets go for a moment
            for g in range(1 + int(D / (w * 60))):
                if rnd(seed, j, g, 3) < gaps:
                    at_ = D * (.12 + .76 * rnd(seed, j, g, 4))
                    i = int(np.argmin(np.abs(u - at_)))
                    if dark[i] < .42:
                        h = h * (1 - np.exp(-(np.abs(u - at_) / (w * (.7 + 1.3 * rnd(seed, j, g, 5)))) ** 4))
        q = q + n * (w * .20 * noise(u / (w * 11) + z * 1.3, 2) * np.clip(far / (w * 5), 0, 1))[:, None]
        if round_:                                                               # the end lies a little beside the beginning
            q = q - n * (np.clip((u - D * .93) / (D * .07), 0, 1) ** 2 * w * .75 * side)[:, None]
        past = over * w * .55
        q = np.vstack([q[0] - t[0] * past * rnd(seed, j, 6), q, q[-1] + t[-1] * past * (.4 + rnd(seed, j, 7))])
        n, h, u = np.vstack([n[:1], n, n[-1:]]), np.r_[h[0] * .6, h, h[-1] * .45], np.r_[u[0], u, u[-1]]
        e = .5 + .045 * w
        l, o = np.maximum(h + e * .42 * noise(u / 11.3 + z, 3), .12), np.maximum(h + e * .42 * noise(u / 9.7 + z * 2.1, 2), .12)
        gone = h < .35                                                           # where the line is gone it is really gone
        l, o = np.where(gone, .02, l), np.where(gone, .02, o)
        _strip(main, q + n * l[:, None], q - n * o[:, None])
        if loose and w > 3.2 and D > w * 7:                                      # the second pass: only along a piece of the way
            i0, i1 = int(len(q) * .45 * rnd(seed, j, 8)), int(len(q) * (1 - .45 * rnd(seed, j, 9)))
            if i1 - i0 > 8:
                s, uu, nn = q[i0:i1], u[i0:i1], n[i0:i1]
                s = s + nn * (w * (.25 * (side or 1) * (1 if rnd(seed, j, 2) < .7 else -1) + .85 * noise(uu / (w * 15) + z * 3.3, 1)))[:, None]
                f = np.minimum(uu - uu[0], uu[-1] - uu)
                b = .5 * w * .46 * np.clip(f / (w * 5), .1, 1) * (1 + .3 * noise(uu / (w * 6) + z, 3))
                _strip(second, s + nn * b[:, None], s - nn * b[:, None])
    if loose:
        c.drawPath(second, solid(color, a * loose))
    c.drawPath(main, solid(color, a))


def line(c, v, w=4., seed=0, color="ink", a=1., taper=(1, 1.4)):
    """An inner line: one stroke that lands and lifts. Many points are taken as they are, a few are joined by an even curve, as a wrist draws it."""
    if isinstance(v, (str, Shape)) or len(v) <= 24:
        v = shape(v) if isinstance(v, (str, Shape)) else Shape(np.asarray(v, float))
        v = pen._line(v) if v.corner.any() or v.closed else swing(v.p)
    ink(c, np.asarray(v, float), w, color, seed, taper, a, 0)


def swing(p, n=12):
    """A curve through a few points that is bent all the way and has no straight ends."""
    p = np.asarray(p, float)
    if len(p) < 3:
        return p[0] + (p[-1] - p[0]) * np.linspace(0, 1, 9)[:, None]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** .8 + 1e-6)]
    u = np.linspace(0, s[-1], n * (len(p) - 1) + 1)
    if len(p) == 3:
        a, b, d = ((u - s[j]) * (u - s[k]) / ((s[i] - s[j]) * (s[i] - s[k])) for i, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1)))
        return a[:, None] * p[0] + b[:, None] * p[1] + d[:, None] * p[2]
    from scipy.interpolate import CubicSpline
    return CubicSpline(s, p)(u)


def coat(c, v, color, seed=0, miss=2.6, under=.62):
    """Paint. Where the brush missed the line, the light undercoat is seen. Returns the path of the thing, for clipping."""
    p = v if isinstance(v, sk.Path) else path(v)
    if not miss:
        return wash(c, p, color)
    wash(c, p, tone(color, under))
    q, m, b = sk.Path(p), sk.Matrix(), p.getBounds()
    grow = 1 + miss * .35 / max(20., min(b.width(), b.height()))
    m.setScale(grow, grow, b.centerX(), b.centerY())
    m.postRotate((rnd(seed, 3) - .5) * 60 * miss / max(60., b.width(), b.height()), b.centerX(), b.centerY())
    m.postTranslate((rnd(seed, 1) - .35) * 1.7 * miss, (rnd(seed, 2) - .35) * 1.7 * miss)
    q.transform(m)
    with inside(c, p):
        wash(c, q, color)
    return p


def _tones(c, v, color, n, shapes, a):
    with inside(c, v):
        for q in shapes:
            wash(c, q, tone(color, n), a)


def dark(c, v, color, *shapes, n=-1., a=1.):
    """Shadow: shapes with a hard edge in the second colour, only on the thing v."""
    _tones(c, v, color, n, shapes, a)


def lit(c, v, color, *shapes, n=1., a=1.):
    """Light: shapes with a hard edge in the light colour, only on the thing v."""
    _tones(c, v, color, n, shapes, a)


def dry(c, v, w=14., color="white", seed=0, hairs=6, a=.95, long=.35):
    """One pull of a dry brush: hairs side by side that begin and end where they like. long: how much earlier or later."""
    m = _along(pen._line(shape(v)), 3.)
    if m is None:
        return
    q, u, t = m
    n, D, out = np.stack([t[:, 1], -t[:, 0]], 1), u[-1], sk.Path()
    for i in range(hairs):
        x = (i + .5) / hairs - .5 + (rnd(seed, i, 1) - .5) * .5 / hairs
        mid = 1 - abs(x) * 1.1
        s, e = D * long * rnd(seed, i, 2) * (1.3 - mid * .6), D * (1 - long * rnd(seed, i, 3) * (1.3 - mid * .6))
        k = np.flatnonzero((u >= s) & (u <= e))
        if len(k) < 5:
            continue
        f = np.minimum(u[k] - s, e - u[k])
        h = .5 * w / hairs * (.55 + 1.1 * rnd(seed, i, 4)) * np.clip(f / (D * .16 + 1e-6), .08, 1) * (1 + .5 * noise(u[k] / 17 + seed + i * 3.7, i % 4))
        if rnd(seed, i, 5) < .35:
            z = s + (e - s) * (.3 + .4 * rnd(seed, i, 6))
            h = h * (1 - np.exp(-((u[k] - z) / (D * .035 + 2)) ** 4))
        h = np.maximum(h, .03)
        g = q[k] + n[k] * (x * w + .06 * w * noise(u[k] / 40 + seed * 1.3 + i, 1))[:, None]
        _strip(out, g + n[k] * h[:, None], g - n[k] * h[:, None])
    c.drawPath(out, solid(color, a))


def grain(c, v, color, seed=0, n=6, turn=0., w=3., knots=0, amount=-1.):
    """The grain of wood inside a thing: a few lines of different length, never at even distances, that run round a knot. turn: 0 along x."""
    p = v if isinstance(v, sk.Path) else path(v)
    b = p.getBounds()
    x0, y0, R = b.centerX(), b.centerY(), .5 * math.hypot(b.width(), b.height())
    ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    half = .5 * (abs(b.width() * sa) + abs(b.height() * ca))                     # how far the wood reaches across the grain
    long = .5 * (abs(b.width() * ca) + abs(b.height() * sa))
    eyes = [((rnd(seed, i, 41) - .5) * 1.3 * long, (rnd(seed, i, 42) - .5) * 1.1 * half, half * (.16 + .12 * rnd(seed, i, 43))) for i in range(knots)]
    col = tone(color, amount)
    with inside(c, p):
        ys, y = [], -half
        while y < half and len(ys) < 60:
            y += 2 * half / n * (.35 + 1.3 * rnd(seed, len(ys), 1))
            ys.append(y)
        for i, y in enumerate(ys):
            s, e = -long * (1.05 - .8 * rnd(seed, i, 2) ** 2), long * (1.05 - .8 * rnd(seed, i, 3) ** 2)
            if e - s < long * .25:
                continue
            u = np.linspace(s, e, 40)
            d = y + half * .07 * noise(u / (long * .55) + seed + i * .37, 1) + half * .03 * noise(u / (long * .16) + seed + i, 2)
            for kx, ky, kr in eyes:                                              # the line makes way for the knot, the more the nearer it is
                g = np.exp(-((u - kx) / (kr * 2.6)) ** 2) * math.exp(-abs(y - ky) / (kr * 2.2))
                d = d + g * (1 if y > ky else -1) * kr * 1.45
            ink(c, np.stack([x0 + u * ca - d * sa, y0 + u * sa + d * ca], 1), w * (.6 + .8 * rnd(seed, i, 4)), col, seed + i, (2, 2), 1., 0)
        for i, (kx, ky, kr) in enumerate(eyes):
            x, y = x0 + kx * ca - ky * sa, y0 + kx * sa + ky * ca
            ink(c, ell(x, y, kr * 1.15, kr * .8, turn + 8).line()[4:-9], w, col, seed + 90 + i, (1, 1), 1., 0)
            wash(c, ell(x, y, kr * .45, kr * .33, turn), col)


def words(long, h=6., seed=0, fine=14):
    """A line of handwriting that nobody can read, lying on the x axis: one line of points for each word. The words are of different length and made of small
    loops, some letters stick out above or below."""
    out, u = [], 0.
    while u < long - h * 1.5:
        i = len(out)
        k = min(2 + int(5.5 * rnd(seed, i, 1)), max(2, int((long - u) / (h * .95))))      # letters of this word
        t = np.linspace(0, k, fine * k + 1)
        of = np.minimum(t.astype(int), k - 1)
        tall = np.array([1 + (1.5 if rnd(seed, i, q, 2) < .24 else 0) + .3 * rnd(seed, i, q, 3) for q in range(k)])[of]
        deep = np.array([1 + (1.4 if rnd(seed, i, q, 4) < .13 else 0) for q in range(k)])[of]
        loop = np.array([.10 + .42 * rnd(seed, i, q, 5) for q in range(k)])[of]
        v = np.cos(2 * math.pi * t)
        out.append(np.stack([u + h * (.95 * t + loop * np.sin(2 * math.pi * t)), h * .5 * np.where(v > 0, v * deep, v * tall)], 1))
        u += k * h * .95 + h * (.8 + .7 * rnd(seed, i, 6))
    return out


def scribble(c, x0, y0, x1, y1, h=6., seed=0, color="ink", w=2.6, a=1.):
    """A line of handwriting that nobody needs to read, from one point to another."""
    d = math.hypot(x1 - x0, y1 - y0)
    m = np.array((x1 - x0, y1 - y0)) / d
    n = np.array((-m[1], m[0]))
    for i, q in enumerate(words(d, h, seed)):
        ink(c, np.array((x0, y0)) + m * q[:, :1] + n * q[:, 1:], w, color, seed * 5 + i, (.8, 1.2), a, 0)


def frame(c, x0, y0, x1, y1):
    if hasattr(c, "grip"):                                                       # only the film machine needs it
        c.drawRect(sk.Rect.MakeLTRB(x0, y0, x1, y1), sk.Paint(Color=0))


def held(c, x, y):
    if hasattr(c, "grip"):
        c.grip(x, y)


def ribbon(a, b):
    """A closed shape between two lines of points."""
    return Shape(np.vstack([a, np.asarray(b)[::-1]]), None, True)


def bow(x0, y0, x1, y1, up=0., n=5):
    """A nearly straight line from one point to the other that bows a little to one side."""
    t = np.linspace(0, 1, n)[:, None]
    p, q = np.array((x0, y0), float), np.array((x1, y1), float)
    m = np.array((y1 - y0, x0 - x1)) / (math.hypot(x1 - x0, y1 - y0) + 1e-9)
    return p + (q - p) * t + m * up * 4 * t * (1 - t)
