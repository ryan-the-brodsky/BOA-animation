"""Time. f is always the shot's own frame number: 0, 1, 2 … at 24 frames a second."""
import math


def clip(x, a=0., b=1.):
    """x, kept between a and b."""
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    """The value a fraction t of the way from a to b. Works for numbers, points and lists of numbers."""
    if isinstance(a, (tuple, list)):
        return tuple(lerp(x, y, t) for x, y in zip(a, b))
    return a + (b - a) * t


def ease(t):
    """0 to 1, slow at both ends. The normal way to move."""
    t = clip(t)
    return t * t * (3 - 2 * t)


def fast_in(t):
    """0 to 1, starts at once and lands softly: a glance, a snatch."""
    return 1 - (1 - clip(t)) ** 3


def slow_in(t):
    """0 to 1, starts slowly and arrives at speed: a fall, a blow."""
    return clip(t) ** 2


def twos(f, start=0):
    """The frame number held for two frames. Characters move on twos: write t = twos(f) once at the top of a shot."""
    return start + (f - start) // 2 * 2


def span(f, a, b, way=ease):
    """0 before frame a, 1 after frame b, eased in between."""
    return way(min(1., max(0., (f - a) / (b - a)))) if b > a else float(f >= a)


def keys(f, *k, way=ease):
    """keys(f, (0, 10), (12, 40), (30, 38)): a value that goes from pose to pose. The frames must rise. Values may be points. A third entry is that step's own way."""
    if any(p[0] >= q[0] for p, q in zip(k, k[1:])):
        raise ValueError(f"keys() needs its frames in rising order, not {[p[0] for p in k]}")
    if f <= k[0][0]:
        return k[0][1]
    for p, q in zip(k, k[1:]):
        if f <= q[0]:
            return lerp(p[1], q[1], (q[2] if len(q) > 2 else way)((f - p[0]) / (q[0] - p[0])))
    return k[-1][1]


def arc(t, a, via, b):
    """A curved way for a hand: from a (t = 0) through via (t = .5) to b (t = 1). Arms swing round the shoulder, so a hand seldom moves in a straight line."""
    return tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * (2 * q - (p + r) / 2) + t * t * r for p, q, r in zip(a, via, b))


def evenly(line, n=24):
    """The same line (a list of points) with n points at equal distances."""
    far = [0.]
    for p, q in zip(line, line[1:]):
        far.append(far[-1] + math.dist(p, q))
    out, i = [], 0
    for k in range(n):
        d = far[-1] * k / (n - 1)
        while i < len(line) - 2 and far[i + 1] < d:
            i += 1
        out.append(lerp(tuple(line[i]), tuple(line[i + 1]), clip((d - far[i]) / (far[i + 1] - far[i] or 1))))
    return out


def unroll(t, a, b, lag=1., n=24):
    """A tail, a rope, a tentacle or a long braid on its way from pose a (t = 0) to pose b (t = 1). Both are lists of points from the root to the tip.
    Every piece turns, none slides, so the limb never gets shorter or lies folded flat; and the turn runs from the root to the tip.
    lag: how much later the tip turns than the root (0 = all at once, stiff). If the way is too wide, go through a compact pose of your own in the middle."""
    a, b = evenly(a, n), evenly(b, n)
    turns = [[math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in zip(v, v[1:])] for v in (a, b)]
    for v in turns:                                                               # no jump of a whole turn along the limb
        for i in range(1, len(v)):
            v[i] += 2 * math.pi * round((v[i - 1] - v[i]) / (2 * math.pi))
    whole = 2 * math.pi * round((turns[0][0] - turns[1][0]) / (2 * math.pi))
    out, m = [], n - 1
    for i, (u, w) in enumerate(zip(*turns)):
        k = ease(t * (1 + lag) - lag * i / (m - 1))
        if not out:
            out.append(lerp(a[0], b[0], k))
        turn, long = lerp(u, w + whole, k), lerp(math.dist(a[i], a[i + 1]), math.dist(b[i], b[i + 1]), k)
        out.append((out[-1][0] + math.cos(turn) * long, out[-1][1] + math.sin(turn) * long))
    return out


def hold(f, *k):
    """hold(f, (0, 'rest'), (12, 'smile')): the last value whose frame has come. Nothing in between. Good for mouths, hands and poses."""
    if any(p[0] >= q[0] for p, q in zip(k, k[1:])):
        raise ValueError(f"hold() needs its frames in rising order, not {[p[0] for p in k]}")
    v = k[0][1]
    for a, b in k:
        if f >= a:
            v = b
    return v


def spring(f, start, size=1., period=10., calm=.14):
    """A wobble that dies away: size at first, then back and forth once every `period` FRAMES. period is a number of frames, not a speed."""
    if period < 4:
        raise ValueError("spring() takes a period in frames; under 4 frames it only flickers")
    t = f - start
    return 0. if t < 0 else size * math.exp(-calm * t) * math.sin(2 * math.pi * t / period)


def blink(f, *at):
    """0 open, 1 shut, for eyelids: a blink of six frames that starts at each of the frames given."""
    return max([0.] + [(.55, 1., .35)[(f - a) // 2] for a in at if 0 <= f - a < 6])
