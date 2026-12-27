"""Cloth, strips of paper, grain, chalk and the light of a projector: more tools for painted places, made of those in gouache.py. All on one sheet: python3 scripts/toon/toon.py sheet OUT.png cloth

    # places/cinema.py
    from toon.gouache import *
    from toon.cloth import *

    @painted
    def curtain(c, state):
        way = lambda u, t: (450 + 310 * u, 20 + 1500 * t)                    # the point of the cloth at u (0 left, 1 right) and t (0 above, 1 at the hem)
        drape(c, way, 6, "74253a", "341430", "d8674f", light_from=1, near=lambda u: .1 + .9 * u)

    CLOTH    folds(c, shape, dark, lit, n)            the folds of a heavy curtain, painted into a shape that is there already
             drape(c, way, n, base, dark, lit)        a hanging curtain, rib by rib. light_from: 1 the light stands on the right, -1 on the left. near: how much of it arrives
             swag(c, x0, x1, y0, y1, drop, ...)       one bow of a pelmet between two points of its rail
    PAPER    strip(c, way, (x, y), face, back)        a long strip that hangs, falls and rolls, as one pulls a flag along a way. Where it turns over one sees its back. ink: lines of writing on it
                                                      (x, y): its width. One sees the face where it hangs down with (90, 0), or runs to the right with (0, -90)
             in_folds(c, way, (x, y), seed, lamp)     the shade where it swings away from the lamp. lamp: 1 it hangs on the right, -1 on the left
             handwriting(c, way, (x, y), ink)         the lines alone. shift: so far the paper has moved on, and they with it
    EDGES    sides(c, quad, "tl", width, colour)      single edges of a four-cornered shape: each a line of its own that starts and ends beside the corner. line() through all corners bends round them
             veined(c, shape, colour, angle)          the grain of wood. smaller(shape, .8): the same shape round its middle
    LIGHT    glow(c, x, y, r, colour)                 the light round a lamp on a large dark wall. For a small one: halo()
             rays_in(c, i, seed, lamp, far)           the streaks in the beam of a projector, dust_in(...) the dust in it. For ACTS of the place (night/acts.py): i is the number of the drawing.
                                                      lamp: the point it comes from, far: the way along which the beam ends
             kept(name, draw), again(c, it, a)        painted once, then laid down stronger or weaker on every drawing
    WET, DRY drips(c, x0, x1, y, colour)              paint that runs down from an edge. chalk(c, (x0, y0, x1, y1), draw) everything that draw(c) paints, in chalk

Paint inside a @painted layer, except what moves."""
import math

import cv2
import numpy as np
import skia as sk
from night.acts import hold

from . import pen
from .gouache import SCREEN, SOFT, Shape, _image, clip, drift, flat, inside, light, line, mix, path, rnd, shade, shape, stroke, tone2


# ------------------------------------------------------------------ cloth
def folds(c, v, dark, lit, n=9, seed=1, w=70., way=None, deep=.8, bright=.7, wander=.35, hem=0.):
    """The folds of a heavy curtain inside a shape: first the deep ones, then the light on their backs. way(u, t): the point u (0 left .. 1 right) of the cloth at height t (0 top .. 1 hem)."""
    p = v if isinstance(v, sk.Path) else path(v)
    b = p.getBounds()
    way = way or (lambda u, t: (b.left() + b.width() * u, b.top() + b.height() * t))
    cuts = np.cumsum([.5 + rnd(seed, i, 1) for i in range(n + 1)])
    cuts = cuts / cuts[-1]
    with inside(c, p):
        for i in range(n):
            u, big = cuts[i], (.55 + .9 * rnd(seed, i, 2))
            d = wander / n
            line_ = [way(u + d * (rnd(seed, i, j, 3) - .5) * (j / 4), j / 4 * 1.04 - .02) for j in range(5)]
            stroke(c, line_, w * big, drift(dark, seed + i, 5), .18 + .3 * rnd(seed, i, 4), seed + i, deep, (.10, .05), .35)
            if rnd(seed, i, 5) < .8:
                s = .42 / n * (1 if rnd(seed, i, 6) < .8 else -1)
                a, e = .02 + .25 * rnd(seed, i, 7), .72 + .28 * rnd(seed, i, 8)
                lit_ = [way(u + s + d * (rnd(seed, i, j, 3) - .5) * (j / 4), a + (e - a) * j / 4) for j in range(5)]
                stroke(c, lit_, w * .5 * big, drift(lit, seed + i + 50, 6), .45 + .4 * rnd(seed, i, 9), seed + i + 50, bright, (.2, .35), .4)
        if hem:
            line(c, [way(j / 8, 1 - .01 * rnd(seed, j)) for j in range(9)], hem, lit, seed + 99, .6, .4)


def drape(c, way, n, base, dark, lit, seed=1, light_from=1, near=1., deep=.85, tail=.0, top=0., bottom=1., rows=7):
    """A hanging cloth made of n folds, each one a round rib with a lit and a dark side. way(u, t): point of the cloth, u 0 .. 1 across, t 0 .. 1 downwards.
    light_from: +1 the light stands on the side where u grows, -1 on the other. near: a number or a function of u, how much light arrives there. tail: how uneven the hem is."""
    cuts = np.cumsum([.55 + .9 * rnd(seed, i, 1) for i in range(n)])
    cuts = np.r_[0, cuts / cuts[-1]]
    T = np.linspace(top, bottom, rows)
    P = lambda u, t: np.array(way(u, t), float)
    for i in range(n):
        a, b = cuts[i], cuts[i + 1]
        m, w = (a + b) / 2, b - a
        k = near(m) if callable(near) else near
        sway = [w * .16 * (rnd(seed, i, j, 2) - .5) * min(1, 2 * t) for j, t in enumerate(T)]
        L = [P(a + s - .02 * w, t) for s, t in zip(sway, T)]
        R = [P(b + s * .7 + .02 * w, t) for s, t in zip(sway, T)]
        low = np.array((0., 1.)) * tail * (rnd(seed, i, 3) - .3)
        L[-1], R[-1] = L[-1] + low, R[-1] + low * .6
        mid_ = P(m, bottom) + low + (0, abs(tail) * .35)
        flat(c, Shape(L + [mid_] + R[::-1], [1] + [0] * (rows - 2) + [1, 0, 1] + [0] * (rows - 2) + [1], True), drift(mix(dark, base, .35 + .65 * k), seed + i, 6), seed=seed * 3 + i, edge=.8, angle=88, brush=.9)
        d0, d1 = (a, a + w * (.30 + .22 * rnd(seed, i, 4))) if light_from > 0 else (b, b - w * (.30 + .22 * rnd(seed, i, 4)))
        D = [P(d0 + s * .5 + (d1 - d0) * (.35 + .75 * rnd(seed, i, j, 5)) * (.25 + .75 * min(1, 1.6 * t + .1)), t) for j, (s, t) in enumerate(zip(sway, T))]
        E = [P(d0 + s * .8 - .02 * w * light_from, t) for s, t in zip(sway, T)]
        E[-1], D[-1] = E[-1] + low, D[-1] + low
        flat(c, Shape(E + D[::-1], [1] + [0] * (rows - 2) + [1, 1] + [0] * (rows - 2) + [1], True), drift(dark, seed + i + 9, 4), seed=seed * 3 + i + 40, edge=.8, angle=88, a=deep, rim=0, dry=max(8, float(np.hypot(*(P(b, .5) - P(a, .5)))) * .12), out=0 if light_from > 0 else 180)
        if k > .12:
            o = b - w * (.20 + .12 * rnd(seed, i, 6)) if light_from > 0 else a + w * (.20 + .12 * rnd(seed, i, 6))
            s0, s1 = .03 + .22 * rnd(seed, i, 7), .70 + .30 * rnd(seed, i, 8)
            q = [P(o + np.interp(t, T, sway), t) for t in np.linspace(top + (bottom - top) * s0, top + (bottom - top) * s1, 5)]
            wide = float(np.hypot(*(P(b, .5) - P(a, .5))))
            stroke(c, Shape(np.array(q)), wide * (.20 + .14 * rnd(seed, i, 9)), mix(base, lit, k), .40 + .35 * rnd(seed, i, 10), seed + i + 80, .55 + .4 * k, (.18, .35), .4)


def swag(c, x0, x1, y0, y1, drop, base, dark, lit, seed=1, near=1., fringe=None):
    """One bow of a pelmet between two points of its rail, lit from below. drop: how deep it hangs."""
    m, w = (x0 + x1) / 2, x1 - x0
    top = lambda u: np.array((x0 + w * u, y0 + (y1 - y0) * u))
    bow = lambda u, k: top(u) + (0, k * drop * (1 - (2 * u - 1) ** 2) ** .8 + 18 * k)
    U = np.linspace(0, 1, 9)
    v = Shape([top(0), top(1)] + [bow(u, 1) for u in U[::-1]], [1, 1, 1] + [0] * 7 + [1], True)
    flat(c, v, base, to=dark, way=270, steps=3, seed=seed, edge=.8, angle=2)
    with inside(c, v):
        for j, k in enumerate((.26, .47, .70)):                # the folds hang from both ends
            k = k + .08 * (rnd(seed, j) - .5)
            stroke(c, Shape(np.array([bow(u, k) for u in np.linspace(.02 + .1 * rnd(seed, j, 1), .98 - .1 * rnd(seed, j, 2), 7)])), drop * .15 * (.7 + .6 * rnd(seed, j, 3)), dark, .25, seed + j, .85, (.3, .3), .3)
            stroke(c, Shape(np.array([bow(u, k + .11) for u in np.linspace(.12 + .16 * rnd(seed, j, 4), .84 - .2 * rnd(seed, j, 5), 7)])), drop * .09, mix(base, lit, .35 + .65 * near), .55, seed + j + 10, .4 + .5 * near, (.3, .4), .3)
        stroke(c, Shape(np.array([bow(u, .96) for u in np.linspace(.08, .92, 7)])), drop * .10, mix(base, lit, near), .5, seed + 20, .85, (.2, .3), .3)
    if fringe:
        for j in range(int(w / 15)):
            u = (j + .5 + .6 * (rnd(seed, j, 6) - .5)) / int(w / 15)
            if rnd(seed, j, 7) < .93:
                a = bow(u, 1) - (0, 5)
                stroke(c, [a, a + (3 * (rnd(seed, j, 8) - .5), 15), a + (9 * (rnd(seed, j, 9) - .5), 27 + 9 * rnd(seed, j, 10))], 6.5, mix(dark, fringe, (.35 + .65 * near) * (.6 + .4 * rnd(seed, j, 11))), .3, seed + j, .95, (0, .4), 0)
        line(c, Shape(np.array([bow(u, 1) - (0, 4) for u in U])), 8, mix(dark, fringe, .3 + .7 * near), seed + 30, .9, .1)


# ------------------------------------------------------------------ strips of paper
def runs(p, w):
    """A strip is a way p that is pulled along w, as one draws a flag. Back: [(the points of one piece, do we see its face)]. A new piece begins where the paper turns over."""
    q = Shape(np.asarray(p, float)).line()
    d = np.diff(q, axis=0)
    side = d[:, 0] * w[1] - d[:, 1] * w[0] < 0
    out, a = [], 0
    for i in range(1, len(side) + 1):
        if i == len(side) or side[i] != side[a]:
            if i - a > 1 or not out:
                out.append((q[a:i + 1], bool(side[a])))
            a = i
    return out


def strip(c, p, w, face, back, seed=1, ink=None, gap=30., shift=0., margin=.80, edge=None, a=1.):
    """One strip of paper that hangs, falls and rolls. p: its middle line, w: (x, y) its width. face, back: the colours of its two sides. ink: colour of the lines of handwriting on its face, gap: from line to line."""
    W, far = np.array(w, float) / 2, 0.
    edge = edge or mix(back, "1a1012", .45)
    for j, (q, seen) in enumerate(runs(p, w)):
        v = Shape(np.concatenate([q + W, q[::-1] - W]), [k in (0, len(q) - 1, len(q), 2 * len(q) - 1) for k in range(2 * len(q))], True)
        flat(c, v, face if seen else back, seed=seed + 3 * j, edge=.5, angle=math.degrees(math.atan2(W[1], W[0])), a=a, brush=.35, rim=.2)
        long = float(np.hypot(*np.diff(q, axis=0).T).sum())
        if not seen and len(q) > 3:                            # inside the roll it is dark
            flat(c, Shape(np.concatenate([q[:len(q) // 2 + 1] + W, q[:len(q) // 2 + 1][::-1] - W]), None, True), edge, seed=seed + 3 * j + 1, a=.35, edge=.8, rim=0, dry=min(30., long * .2), out=math.degrees(math.atan2(*(q[-1] - q[0])[::-1])))
        for s in (-1, 1):
            if rnd(seed, j, s) < .8:
                line(c, q + s * W, 3.6, edge, seed + 5 * j + s, .75, .25)
        if ink and seen:
            handwriting(c, q, w, ink, seed, gap, shift + far, margin)
        far += long


def in_folds(c, p, w, seed, lamp, a=.52, colour="8c6a62"):
    """Where a strip swings away from the lamp it lies in its own shade: one pull of the brush for each fold, on this strip only. lamp: 1 it hangs on the right, -1 on the left."""
    W = np.array(w, float) / 2
    across = math.degrees(math.atan2(W[1], W[0]))
    for j, (q, seen) in enumerate(runs(p, w)):
        if not seen or len(q) < 8:
            continue
        t = np.gradient(q, axis=0)
        t /= np.hypot(*t.T)[:, None] + 1e-6
        away = t[:, 0] * lamp < -.16
        k = 0
        while k < len(q):
            if not away[k]:
                k += 1
                continue
            e = k
            while e + 1 < len(q) and away[e + 1]:
                e += 1
            r = q[max(0, k - 1):e + 2]
            long = float(np.hypot(*np.diff(r, axis=0).T).sum())
            if long > 34:
                c.save()                                       # it stays on the paper
                c.clipPath(path(Shape(np.concatenate([q + W, q[::-1] - W]), [m in (0, len(q) - 1, len(q), 2 * len(q) - 1) for m in range(2 * len(q))], True)), sk.ClipOp.kIntersect, True)
                shade(c, Shape(np.concatenate([r + 1.5 * W, r[::-1] - 1.5 * W]), None, True), colour, a * (.8 + .4 * rnd(seed, j, k)), seed + 31 * j + k, dry=min(74., .42 * long), angle=across + 8 * (rnd(seed, j, k, 2) - .5), edge=2)
                c.restore()
            k = e + 1


def handwriting(c, q, w, ink, seed=1, gap=30., shift=0., margin=.80, a=.75):
    """The lines on a strip. shift: so far the paper has moved on; every line keeps its own length on the way."""
    W = np.array(w, float) / 2
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    for k in range(int(math.ceil((shift + 6) / gap)), int((shift + d[-1] - 6) / gap) + 1):
        u = k * gap - shift
        m = np.array([np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])])
        t = np.array([np.interp(u + 4, d, q[:, 0]), np.interp(u + 4, d, q[:, 1])]) - m
        t = t / (np.hypot(*t) + 1e-6)
        long = .5 + 1.05 * rnd(seed, k, 61)
        x = np.linspace(-margin, -margin + min(long, 2 * margin), 6)
        up = np.array([rnd(seed, k, i, 62) - .5 for i in range(6)]) * gap * .22
        line(c, m + x[:, None] * W * (1 if W[0] >= 0 else -1) + up[:, None] * t, max(2.4, gap * .11), ink, seed + k % 97, a, .32, .25)      # writing begins on the left


# ------------------------------------------------------------------ edges and grain
def sides(c, q, which, w, colour, seed=0, a=.88, gaps=.12, run=5., bow=3.):
    """Single edges of a four-cornered shape as lines of their own, as a hand pulls them: each starts and ends a little beside the corner. which: some of "trbl"."""
    p = shape(q).p
    for i, k in enumerate("trbl"):
        if k in which:
            u, v = p[i], p[(i + 1) % 4]
            d = (v - u) / (np.hypot(*(v - u)) + 1e-9)
            n = np.array((-d[1], d[0]))
            r = [2 * rnd(seed, i, j) - 1 for j in range(4)]
            line(c, [u + d * run * r[0] * 1.6, (u + v) / 2 + n * bow * r[1], v + d * run * (r[2] * 1.4 + .4)], w * (.85 + .3 * rnd(seed, i, 9)), colour, seed * 3 + i, a, gaps)


def smaller(v, k, dx=0., dy=0., ky=None):
    """The same shape, smaller, round its middle."""
    v = shape(v)
    m = (v.p.min(0) + v.p.max(0)) / 2
    return Shape((v.p - m) * (k, k if ky is None else ky) + m + (dx, dy), v.corner, v.closed)


def veined(c, v, colour, angle=90., n=7, seed=1, w=6., dark=-.28, a=.55, long=.8):
    """The grain of wood: a few long wavy lines that keep out of each other's way. colour: that of the surface, the lines are a step darker (dark), some a step lighter."""
    p = path(v)
    b, t = p.getBounds(), math.radians(angle)
    d, m = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)])
    half, side = (abs(d[0]) * b.width() + abs(d[1]) * b.height()) / 2, (abs(m[0]) * b.width() + abs(m[1]) * b.height()) / 2
    o = np.array([b.centerX(), b.centerY()])
    with inside(c, p):
        for i in range(n):
            s = ((i + .5 + .9 * (rnd(seed, i) - .5)) / n * 2 - 1) * side
            L = 2 * half * long * (.55 + .6 * rnd(seed, i, 1))
            u = -half + (2 * half - L * .6) * rnd(seed, i, 2) + np.linspace(0, L, 7)
            q = o + d * u[:, None] + m * (s + min(side / n * .5, L * .022) * np.array([2 * rnd(seed, i, j, 3) - 1 for j in range(7)]))[:, None]
            stroke(c, Shape(q), w * (.5 + 1.2 * rnd(seed, i, 4)), tone2(colour, dark if rnd(seed, i, 5) < .7 else -.8 * dark), .55, seed + i, a, (.2, .5), 0)


# ------------------------------------------------------------------ light
def glow(c, x, y, r, colour, a=.5, seed=1, flat_=.86, turn=-24., rings=3):
    """The light round a lamp, laid on by hand: a few lopsided patches over each other, each brushed in its own direction. halo() brushes all of them level: on a large dark wall that looks like the lines of a television."""
    for j in range(rings):
        k = r * (1 - .27 * j) * (.94 + .12 * rnd(seed, j))
        p = [(x + .10 * r * (rnd(seed, j, 1) - .5) + k * (.86 + .26 * rnd(seed, j, m, 2)) * math.cos(.785 * m + .3 * j), y + .10 * r * (rnd(seed, j, 3) - .5) + k * flat_ * (.86 + .26 * rnd(seed, j, m, 4)) * math.sin(.785 * m + .3 * j)) for m in range(8)]
        light(c, Shape(p, None, True), colour, a * (.42 + .20 * j), seed + j, dry=r * (.34 - .06 * j), angle=turn + (0, 58, -31, 97)[j % 4])


def along(way, u):
    """The point at u, 0 to 1, of a way of straight pieces."""
    p = np.asarray(way, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return np.array([np.interp(u * d[-1], d, p[:, 0]), np.interp(u * d[-1], d, p[:, 1])])


def rays_in(c, i, seed, lamp, far, n=7, colour="fff0c4", a=.12):
    """What the film does to the beam: streaks that get stronger and weaker with the picture that is being shown."""
    o = np.array(lamp, float)
    for j in range(n):
        much = rnd(seed, j, hold(i, seed + j, (2, 8), 6), 1)
        if much < .3:
            continue
        m, w = (j + .15 + .7 * rnd(seed, j, 2)) / n, .02 + .07 * rnd(seed, j, 3)
        for h in range(4):                                     # a dry brush: slivers beside each other, none as long as the other
            u = clip(m + w * (h / 1.5 - 1 + .5 * (rnd(seed, j, h, 4) - .5)))
            e, g = along(far, u), along(far, clip(u + w * (.18 + .3 * rnd(seed, j, h, 5))))
            t0 = .05 + .25 * rnd(seed, j, h, 6)                # they run out of the picture: an end inside it would be a straight cut
            v = np.array([o + (e - o) * t0, o + (e - o) * 1.1, o + (g - o) * 1.1, o + (g - o) * (t0 + .06 * rnd(seed, j, h, 8))])
            k = pen.solid(colour, a * (much - .3) / .7 * (.6 + .4 * rnd(seed, j, h, 9)))
            k.setBlendMode(SCREEN)
            c.drawPath(sk.Path().addPoly([sk.Point(float(x), float(y)) for x, y in v], True), k)


def dust_in(c, i, seed, lamp, far, n=70, colour="fff3cf", size=5., near=.22, wander=130.):
    """Dust in a beam of light: flakes that sink, rise and turn, so that they flash up and are gone. lamp: where the light comes from, far: the way along which the beam ends."""
    o = np.array(lamp, float)
    for j in range(n):
        life = 34 + int(60 * rnd(seed, j, 1))                  # so many drawings until another flake takes its place
        t = i + int(life * rnd(seed, j, 2))
        turn, t = t // life, (t % life) / life
        q = lambda *k: rnd(seed, j, turn % 7, *k)
        e = along(far, .06 + .88 * q(3))
        p = o + (e - o) * (near + (1 - near) * q(4) ** .7)
        way = 6.283 * q(5)
        p = p + wander * (.4 + q(6)) * (t - .5) * np.array((math.cos(way), .55 * math.sin(way) + .25)) + 14 * np.array((math.sin(5 * t + 9 * q(7)), math.cos(4 * t + 5 * q(8))))
        r = size * (.45 + 1.5 * q(9) ** 3)
        flat_ = abs(math.cos(3.14 * (t * (2 + 5 * q(10)) + q(11))))                     # it turns: now we see its face, now its edge
        a = min(1., 5 * t, 5 * (1 - t)) * (.25 + .75 * flat_)
        k = way + 2 * t
        x, y = np.array((math.cos(k), math.sin(k))) * r, np.array((-math.sin(k), math.cos(k))) * r * (.25 + .65 * flat_)
        v = np.array([p - x, p - y * (.7 + .5 * q(12)), p + x * (.7 + .5 * q(13)), p + y])
        c.drawPath(pen.path(v), pen.solid(colour, .85 * a))


_kept = {}


def kept(name, draw):
    """Something painted once and remembered, for light that changes: again(c, kept("shine", draw), how strong)"""
    name = name, draw.__code__                                 # the same word in two places is not the same picture
    if name not in _kept:
        r = sk.PictureRecorder()
        draw(r.beginRecording(sk.Rect.MakeLTRB(-4000, -4000, 12000, 12000)))
        _kept[name] = r.finishRecordingAsPicture()
    return _kept[name]


def again(c, picture_, a=1., mode=None):
    """Lays it down, stronger or weaker."""
    if a > .004:
        k = sk.Paint(Alphaf=float(clip(a)))
        if mode is not None:
            k.setBlendMode(mode)
        c.saveLayer(None, k)
        c.drawPicture(picture_)
        c.restore()


# ------------------------------------------------------------------ wet paint and chalk
def drips(c, x0, x1, y, colour, n=6, long=120., w=12., seed=0, lit=None, a=1.):
    """Wet paint that runs down from an edge between x0 and x1: no two alike, each with a drop at its end. y: a number or a function of x."""
    for i in range(n):
        x = x0 + (x1 - x0) * (i + .15 + .7 * rnd(seed, i, 1)) / n
        top = y(x) if callable(y) else y
        L, r = long * (.18 + 1.1 * rnd(seed, i, 2) ** 2.2), w * (.6 + .7 * rnd(seed, i, 3))
        s = r * .5 * (rnd(seed, i, 4) - .5)
        drop = Shape([(x - r * 1.5, top - r * .8), (x - r * .55, top + r * .9), (x - r * .42 + s, top + L * .6), (x - r * .72 + s, top + L), (x + s, top + L + r * 1.05), (x + r * .74 + s, top + L * .98),
                      (x + r * .45 + s, top + L * .55), (x + r * .6, top + r * .7), (x + r * 1.6, top - r * .8)], [1, 0, 0, 0, 0, 0, 0, 0, 1], True)
        flat(c, drop, colour, seed=seed + i, edge=.3, rim=0, clouds=.5, a=a)
        if lit and L > r * 3:
            stroke(c, [(x - r * .3 + s, top + L * .55), (x - r * .38 + s, top + L * .95)], max(2., r * .3), lit, .2, seed + i, .85, (.3, .3), 0)


def _soft(rng, h, w, a, b=None):
    """Soft noise, about -1 to 1. a, b: size of a cloud across and down, in pixels."""
    b = b or a
    small = rng.normal(0, 1, (max(3, int(h / b) + 3), max(3, int(w / a) + 3))).astype("f4")
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)


def chalk(c, area, draw, seed):
    """Everything that draw(c) paints in this area (x0, y0, x1, y1), as chalk does it: the grain of the board shows through."""
    x0, y0, x1, y1 = area
    c.saveLayer(None, None)
    draw(c)
    rng, k = np.random.default_rng(seed), 1.7
    h, w = int((y1 - y0) / k), int((x1 - x0) / k)
    n = .62 * rng.normal(0, 1, (h, w)).astype("f4") + .55 * _soft(rng, h, w, 9, 3) + .5 * _soft(rng, h, w, 60)
    a = np.zeros((h, w, 4), "u1")
    a[..., 3] = (np.clip((n - .55) * 1.6, 0, .86) * 255).astype("u1")
    p = sk.Paint(AntiAlias=True)
    p.setBlendMode(sk.BlendMode.kDstOut)
    c.save()
    c.translate(x0, y0)
    c.scale(k, k)
    c.drawImage(_image(a), 0, 0, SOFT, p)
    c.restore()
    c.restore()


# ------------------------------------------------------------------ the sheet of toon.py
def demo(out):
    """Every tool once."""
    from .gouache import box, ell, quad, show, wonky

    def curtain(c):
        flat(c, box(40, 40, 580, 400), "74253a", seed=1)
        folds(c, box(40, 40, 580, 400), "341430", "c85f4c", 8, 2, 44, hem=5)

    def stage(c):
        for x, side in ((30, 1), (450, -1)):
            drape(c, lambda u, t: (x + 180 * u, 60 + 380 * t), 5, "74253a", "341430", "d8674f", 3 + x, side, lambda u: .2 + .8 * (u if side > 0 else 1 - u), tail=14)
        for i in range(3):
            swag(c, 20 + 206 * i, 226 + 206 * i, 40, 40, 84, "6a2238", "341430", "d8674f", 9 + i, (.3, 1, .6)[i], "d9a45a")

    def paper(c):
        way = [(90, 60), (240, 150), (330, 330), (240, 420), (170, 360), (260, 270), (420, 300), (560, 420)]
        strip(c, way, (0, -74), "f2e6c4", "b9a47c", 4, "5a3a3c", 20)
        hangs = [(500, 40), (560, 120), (490, 220), (550, 330)]
        strip(c, hangs, (90, 0), "f2e6c4", "b9a47c", 7, "5a3a3c", 24)
        in_folds(c, hangs, (90, 0), 5, 1)

    def frames(c):
        q = quad(80, 70, 580, 60, 590, 410, 70, 420)
        flat(c, q, "a5713c", seed=1)
        veined(c, q, "a5713c", 4, 9, 2)
        flat(c, smaller(q, .72, ky=.6), "2f655f", seed=3)
        sides(c, q, "trbl", 7, "4a2a1f", 4)
        sides(c, smaller(q, .72, ky=.6), "tl", 5, "163234", 5)

    def lamps(c):
        flat(c, box(-20, -20, 720, 520), "241f33", seed=2, edge=0)
        glow(c, 330, 230, 210, "f0b35c", .6, 3)
        flat(c, ell(330, 230, 20), "fff0c4", seed=4)

    def beam(c):
        flat(c, box(-20, -20, 720, 520), "241f33", seed=2, edge=0)
        rays_in(c, 9, 3, (60, 90), [(640, 60), (640, 440)], 7, "ffe9b4", .3)
        dust_in(c, 9, 5, (60, 90), [(640, 60), (640, 440)], 60, "fff3cf", 5., wander=60)

    def wet(c):
        flat(c, box(60, 60, 540, 90), "c8553d", seed=1)
        drips(c, 70, 590, 146, "c8553d", 7, 190, 15, 2, "e9896c")

    def board(c):
        flat(c, box(30, 40, 600, 400), "2f5a4c", seed=1)
        chalk(c, (30, 40, 630, 440), lambda c: (stroke(c, "110,330 300,110 470,340 100,325", 13, "f2ecd8", .4, 3), line(c, "120,390 520,380", 9, "f2ecd8", 4)), 5)

    def two(c):
        flat(c, wonky(box(60, 60, 240, 340), 5), "e9d9b4", seed=1)
        for i, k in enumerate((1, .7, .42)):
            flat(c, smaller(ell(460, 230, 130), k), ("c8744f", "e9a65e", "f6dfa4")[i], seed=5 + i)
        handwriting(c, np.array([(180., 80), (180, 380)]), (190, 0), "5a3a3c", 6, 26)
    show(out, [("folds", curtain), ("drape, swag", stage), ("strip ink=, in_folds", paper), ("veined, sides, smaller", frames), ("glow", lamps), ("rays_in, dust_in", beam), ("drips", wet), ("chalk", board), ("handwriting, smaller", two)])
