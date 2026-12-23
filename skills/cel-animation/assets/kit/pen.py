"""Pen, paint and paper. Everything in the film is drawn with the handful of tools in this file.

A shape is written as points the pen passes through:   "0,0 40,-10! 80,30 z"     ! makes a corner, z closes the shape. A list of points works too.
Colours are names from style.py. tone('wool', -1) is the dark side of a colour, tone('wool', 1) the light side.
Every wobble comes from `seed`. Never build a seed from the frame number: the line would boil."""
import math
from contextlib import contextmanager
from functools import lru_cache
import numpy as np
import skia as sk
import style
from style import S
from timing import clip

W, H = style.FIELD
LINEAR = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)
MULTIPLY, SCREEN = sk.BlendMode.kMultiply, sk.BlendMode.kScreen


# ------------------------------------------------------------------ colour
def hexa(c):
    """A colour name, or a number like 'c23b3b', as six hex digits."""
    c = S.ink if c == "ink" else S.paint.get(c, c)
    if len(c) != 6 or c.strip("0123456789abcdefABCDEF"):
        raise KeyError(f"no colour called {c!r} in the look {S.name!r} (style.py, or look.json of the film); there are ink, {', '.join(S.paint)}")
    return c


def mix(a, b, t):
    """The colour a fraction t of the way from a to b."""
    a, b = hexa(a), hexa(b)
    return "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


def tone(c, n):
    """The colour in shadow (n = -1), in light (n = 1) or anything between."""
    d, k = S.shadow if n < 0 else S.shine
    return mix(c, d, k * abs(n))


def solid(c, a=1.):
    """An even paint of one colour. a is its strength, 0 to 1."""
    return sk.Paint(AntiAlias=True, Color=int(hexa(c), 16) | round(clip(a) * 255) << 24)


# ------------------------------------------------------------------ shapes
class Shape:
    """Points, which of them are corners, and whether the line closes."""
    def __init__(self, p, corner=None, closed=False):
        self.p = np.asarray(p, float).reshape(-1, 2)
        self.corner = np.zeros(len(self.p), bool) if corner is None else np.asarray(corner, bool)
        self.closed = closed
        self.curve = {}

    def moved(self, x=0, y=0, sx=1, sy=None, turn=0):
        """The same shape scaled, then turned (degrees, clockwise), then moved."""
        a, q = math.radians(turn), self.p * (sx, sx if sy is None else sy)
        q = np.stack([q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a)], 1)
        return Shape(q + (x, y), self.corner, self.closed)

    def line(self, n=10):
        """The smooth curve through the points."""
        if n not in self.curve:
            self.curve[n] = smooth(self.p, self.corner, self.closed, n)
        return self.curve[n]


@lru_cache(8192)
def _read(text):
    pts, corner = [], []
    for w in text.replace("z", " ").split():
        corner.append(w.endswith("!"))
        pts.append([float(v) for v in w.rstrip("!").split(",")])
    return Shape(pts, corner, text.rstrip().endswith("z"))


def shape(v):
    """Anything that describes a shape, as a Shape."""
    return v if isinstance(v, Shape) else _read(v) if isinstance(v, str) else Shape(v)


def smooth(p, corner, closed, n=10):
    """A curve through all points that does not balloon between them."""
    if len(p) < 3:
        return p
    nx, pv = np.roll(p, -1, 0), np.roll(p, 1, 0)
    if not closed:
        nx[-1], pv[0] = 2 * p[-1] - p[-2], 2 * p[0] - p[1]
    dn, dp = (np.linalg.norm(q, axis=1, keepdims=True) + 1e-6 for q in (nx - p, p - pv))
    en, ep = (nx - p) / dn, (p - pv) / dp
    t = (ep * dn + en * dp) / (dn + dp)
    k = corner[:, None]
    out, inn = np.where(k, en, t), np.where(k, ep, t)
    a, b, d, o, i = (p, nx, dn, out, np.roll(inn, -1, 0)) if closed else (p[:-1], p[1:], dn[:-1], out[:-1], inn[1:])
    u = np.linspace(0, 1, n, endpoint=False)[:, None]
    q = a[:, None] * (1 - u) ** 3 + (a + o * d / 3)[:, None] * 3 * (1 - u) ** 2 * u + (b - i * d / 3)[:, None] * 3 * (1 - u) * u * u + b[:, None] * u ** 3
    return np.vstack([q.reshape(-1, 2), p[:1] if closed else p[-1:]])


BENT = [None]                                                 # while a trunk with a round back is drawn: where the spine takes each point


@contextmanager
def bent(way):
    """Everything inside is drawn bent. way: a function from points to points, or None."""
    old, BENT[0] = BENT[0], way
    try:
        yield
    finally:
        BENT[0] = old


def _line(v):
    """The curve of a shape as it is drawn: along the spine, if there is one."""
    p = shape(v).line()
    if BENT[0] is None:
        return p
    if len(p) == 2:                                           # a straight line may become a curve
        p = p[0] + (p[1] - p[0]) * np.linspace(0, 1, 9)[:, None]
    return BENT[0](p)


def path(*vs):
    """Shapes as one skia path, for filling and clipping."""
    out = sk.Path()
    for v in vs:
        if isinstance(v, sk.Path):
            out.addPath(v)
        else:
            out.addPoly([tuple(q) for q in (v if isinstance(v, np.ndarray) else _line(v)).tolist()], True)
    return out


def ell(x, y, rx, ry=None, turn=0):
    """An oval round (x, y)."""
    t = np.arange(12) * math.pi / 6 - math.pi / 2
    return Shape(np.stack([rx * np.cos(t), (rx if ry is None else ry) * np.sin(t)], 1), None, True).moved(x, y, turn=turn)


def box(x, y, w, h, r=0):
    """A box from its upper left corner, with round corners if r is given."""
    if not r:
        return Shape([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], [1] * 4, True)
    r, k = min(r, w / 2 - .1, h / 2 - .1), .29
    p = []
    for cx, cy, a, b in ((x + w, y, -1, 1), (x + w, y + h, -1, -1), (x, y + h, 1, -1), (x, y, 1, 1)):
        q = [(cx + a * r, cy), (cx + a * r * k, cy + b * r * k), (cx, cy + b * r)]
        p += q if (a, b) in ((-1, 1), (1, -1)) else q[::-1]
    return Shape(p, [1, 0, 1] * 4, True)


# ------------------------------------------------------------------ the line
_TABLE = [np.random.default_rng(k).uniform(-1, 1, 4096) for k in (11, 23, 37, 53)]


def noise(x, k=0):
    """Smooth noise along a line, the same every time."""
    x = np.asarray(x, float)
    i = np.floor(x).astype(int)
    t = x - i
    t, v = t * t * (3 - 2 * t), _TABLE[k % 4]
    return v[i % 4096] * (1 - t) + v[(i + 1) % 4096] * t


def rnd(*k):
    """A number from 0 to 1 that depends only on the numbers given. Use it instead of random()."""
    h = 2166136261
    for v in k:
        h = ((h ^ (int(v * 1000) & 0xffffffff)) * 16777619) & 0xffffffff
        h = ((h ^ h >> 13) * 0x5bd1e995) & 0xffffffff
        h ^= h >> 15
    return (h & 0xffffff) / 0x1000000


def _even(p, step):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = int(clip(s[-1] / step, 5, 900))
    u = np.linspace(0, s[-1], n)
    x, y = np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])
    tx, ty = np.gradient(x), np.gradient(y)
    m = np.hypot(tx, ty) + 1e-9
    return u, x, y, ty / m, -tx / m


def _nib(p, w, seed, a, b, rough):
    """The outline of one pen stroke. It swells, leans on the side away from the light, and thins out at the ends."""
    u, x, y, nx, ny = _even(p, max(2.2, w * .7))
    L, q = u[-1], seed * 7.13 + 3.1
    r = .5 * w * (.92 + .30 * noise(u / 88 + q, 0) + .12 * noise(u / 19 + q * 1.7, 1)) * (.92 + .22 * np.abs(nx * style.LIGHT[0] + ny * style.LIGHT[1]))
    for t, d in ((a, u), (b, L - u)):
        if t:
            r = r * np.clip(d / (min(w * 9 * t, L * .48) + 1e-6), .06, 1) ** .62
    e = rough * min(1., .35 + w / 7)
    l, m = (np.maximum(r + e * noise(u / k + q * j, 2 + i), .15) for i, (k, j) in enumerate(((13.5, 2.3), (11.9, 3.1))))
    d = e * .8 * noise(u / 41 + q * .7, 1) * np.clip(np.minimum(u, L - u) / 18, 0, 1)
    return np.vstack([np.stack([x + nx * (l + d), y + ny * (l + d)], 1), np.stack([x - nx * (m - d), y - ny * (m - d)], 1)[::-1]])


_DRAWN = {}                                                   # strokes that were drawn before. A held drawing costs almost nothing


def ink(c, v, w=5., color="ink", seed=0, taper=(1, 1), a=1., second=None):
    """One pen line. w is its thickness, taper how long the start and the end thin out (0 = blunt). second: strength of the loose second pass."""
    p = v if isinstance(v, np.ndarray) else _line(v)
    w = w * S.line
    second = S.second if second is None else second
    second = second if w > 2 else 0
    key = p.tobytes(), w, seed, taper, S.rough, bool(second)
    if key not in _DRAWN:
        if len(_DRAWN) > 8000:
            _DRAWN.clear()
        _DRAWN[key] = _stroke(p, w, seed, taper, second)
    main, loose = _DRAWN[key]
    if loose:
        c.drawPath(loose, solid(color, a * second))
    if main:
        c.drawPath(main, solid(color, a))


def _stroke(p, w, seed, taper, second):
    """The two passes of the pen as paths."""
    if len(p) < 2 or np.hypot(*np.diff(p, axis=0).T).sum() < 1.5:
        return None, None
    loose = None
    if second:                                                # the hand wanders off and comes back
        u, x, y, nx, ny = _even(p, 8)
        k = w * (.15 + .95 * noise(u / (w * 17) + seed * 3.7, 2))
        loose = path(_nib(np.stack([x + nx * k, y + ny * k], 1), w * .9, seed + 31, 1, 1, S.rough * 1.5))
    return path(_nib(p, w, seed, *taper, S.rough)), loose


def outline(c, v, w=5., color="ink", seed=0, a=1.):
    """The contour of a closed shape. The pen lifts at each corner."""
    v = shape(v)
    p, k = _line(v), np.flatnonzero(v.corner) * 10
    if not v.closed:
        ink(c, p, w, color, seed, (.5, .5), a)
    elif not len(k):
        o = len(p) // 8
        ink(c, np.vstack([p[o:-1], p[:o + 6]]), w, color, seed, (.3, .3), a)
    else:
        ring = p[:-1]
        for j, s in enumerate(k):
            e = k[(j + 1) % len(k)]
            ink(c, ring[np.arange(s, (e if e > s else e + len(ring)) + 1) % len(ring)], w, color, seed + 3 * j, (.15, .15), a)


# ------------------------------------------------------------------ the paint
@lru_cache(1)
def _tooth():
    """A sheet of cloudy watercolour that repeats without a seam."""
    import cv2
    r, n = np.random.default_rng(5), 768

    def soft(sx, sy=None):
        k = cv2.GaussianBlur(np.tile(r.normal(0, 1, (n, n)).astype("f4"), (3, 3)), (0, 0), sigmaX=sx, sigmaY=sy or sx)[n:2 * n, n:2 * n]
        return k / k.std()
    cloud = .62 * soft(46) + .46 * soft(19) + .4 * soft(8.5) + .22 * soft(3.6)
    rim = np.exp(-((cloud / cloud.std() + .35) / .1) ** 2) * np.clip(soft(40), 0, 1.4)
    weave = .62 * soft(7.5, .72) + .62 * soft(.72, 7.5) + .3 * soft(2.1)
    light = 6.4 * cloud / cloud.std() + 1.75 * weave / weave.std() + 1.7 * soft(.7) - 4.2 * rim
    return light, .7 * soft(60) + .5 * soft(15)


@lru_cache(600)
def _pigment(color, look):
    light, drift = _tooth()
    base = np.array([int(color[i:i + 2], 16) for i in (0, 2, 4)], "f4")
    k = S.wash * (.55 + .45 * base.mean() / 160)
    im = np.full(light.shape + (4,), 255, "u1")
    im[..., :3] = np.clip(base + light[..., None] * k + drift[..., None] * np.array([1.7, .3, -1.9], "f4") * S.wash, 0, 255)
    return sk.Image.fromarray(im, colorType=sk.ColorType.kRGBA_8888_ColorType).withDefaultMipmaps()


def wash(c, v, color, a=1.):
    """A flat coat of paint on paper: no gradient, but it is cloudy like real pigment. In a look with wash=0 it is even, like paint on a cel."""
    p = sk.Paint(AntiAlias=True, Shader=_pigment(hexa(color), S.name).makeShader(sk.TileMode.kRepeat, sk.TileMode.kRepeat, LINEAR)) if S.wash else sk.Paint(AntiAlias=True, Color=int(hexa(color), 16) | 0xff000000)
    p.setAlphaf(clip(a))
    v = v if isinstance(v, sk.Path) else path(v)
    c.drawPath(v, p)
    return v


def to_light(c):
    """The direction of the light in the coordinates used at this moment, also when they are turned or mirrored."""
    m = c.getTotalMatrix()
    a, b, d, e = m.getScaleX(), m.getSkewX(), m.getSkewY(), m.getScaleY()
    x, y = style.LIGHT
    q = a * e - b * d or 1e-9
    x, y = (e * x - b * y) / q, (a * y - d * x) / q
    n = math.hypot(x, y) or 1
    return x / n, y / n


def shadow(c, v, color, size, turn=5):
    """The dark side of a shape: what is left of it when the same shape moves towards the light. size is how far, in units."""
    p = v if isinstance(v, sk.Path) else path(v)
    b, (x, y), size = p.getBounds(), to_light(c), size * S.shade
    m = sk.Matrix()
    m.setRotate(turn, b.centerX(), b.centerY())                # turned a little, so the shadow is a wedge and not a border
    m.postTranslate(x * size, y * size)
    q = sk.Path(p)
    q.transform(m)
    with inside(c, p):
        c.clipPath(q, sk.ClipOp.kDifference, True)
        wash(c, p, color)


def form(c, v, color, w=5., seed=0, dark=None, turn=5, shade=(), light=(), line="ink"):
    """A thing with a light and a dark side: paint, shadow, light, line. dark: size of the shadow in units (0 = none).
    shade, light: extra shapes in the dark or light tone, cut off at the edge of the form."""
    v = shape(v)
    p = wash(c, v, color)
    b = p.getBounds()
    dark = .2 * min(b.width(), b.height()) if dark is None else dark
    if dark:
        shadow(c, p, tone(color, -1), dark, turn)
    with inside(c, p):
        for q in shade:
            wash(c, q, tone(color, -1))
        for q in light:
            wash(c, q, tone(color, 1))
    if w:
        outline(c, v, w, line, seed)
    return p


# ------------------------------------------------------------------ light and air
def glow(c, x, y, r, color, a=.5, mode=SCREEN):
    """A soft pool of light. Lay it on the scenery before you draw people."""
    k = int(hexa(color), 16)
    q = lambda s: k | round(clip(a * s) * 255) << 24
    p = sk.Paint(AntiAlias=True, Shader=sk.GradientShader.MakeRadial((x, y), r, [q(1), q(.4), k], [0, .4, 1]))
    p.setBlendMode(mode)
    c.drawCircle(x, y, r, p)


def grade(c, color, a0, a1, y0=0, y1=H, mode=MULTIPLY):
    """A veil of colour over the whole field, strength a0 at height y0 and a1 at height y1."""
    k = int(hexa(color), 16)
    p = sk.Paint(Shader=sk.GradientShader.MakeLinear([(0, y0), (0, y1)], [k | round(clip(a) * 255) << 24 for a in (a0, a1)], [0, 1]))
    p.setBlendMode(mode)
    c.drawRect(sk.Rect.MakeLTRB(-W, -H, 2 * W, 2 * H), p)


# ------------------------------------------------------------------ where to draw
@contextmanager
def at(c, x=0, y=0, k=1., turn=0, sx=None):
    """Draw in moved coordinates: (0, 0) lies at (x, y), k times as large, turned by degrees. sx=-1 mirrors."""
    c.save()
    try:
        c.translate(x, y)
        c.rotate(turn)
        c.scale(k if sx is None else k * sx, k)
        yield c
    finally:
        c.restore()


@contextmanager
def inside(c, v):
    """Draw only inside a shape."""
    c.save()
    try:
        c.clipPath(v if isinstance(v, sk.Path) else path(v), True)
        yield c
    finally:
        c.restore()


CAMERA = [None]


@contextmanager
def camera(c, x=W / 2, y=H / 2, zoom=1., far=1.):
    """Look at point (x, y), zoom times closer. far below 1: a level that is further away and moves less."""
    z = 1 + (zoom - 1) * far
    c.save()
    try:
        c.translate(W / 2, H / 2)
        c.scale(z, z)
        c.translate(-(W / 2 + (x - W / 2) * far), -(H / 2 + (y - H / 2) * far))
        before, CAMERA[0] = CAMERA[0], c.getTotalMatrix()      # the gate asks where things are in the world, whatever the camera does
        CAMERA.append(tuple(round(CAMERA[0].get(i), 3) for i in (0, 2, 5)))                   # … and whether the camera moves
        try:
            yield c
        finally:
            CAMERA[0] = before
    finally:
        c.restore()


@contextmanager
def layer(c, a=1., mode=None, blur=0):
    """Draw several things as one, then lay them down at strength a."""
    p = sk.Paint(AntiAlias=True)
    p.setAlphaf(clip(a))
    if mode is not None:
        p.setBlendMode(mode)
    if blur:
        p.setImageFilter(sk.ImageFilters.Blur(blur, blur))
    c.saveLayer(None, p)
    try:
        yield c
    finally:
        c.restore()


PLATES = {}
IN_PLATE = [False]
SCALE = [1.]                                                  # pixels for one unit of the field; film.py sets it


def plate(c, name, draw, w=W, h=H, k=1.):
    """Scenery that does not move: draw(canvas) is painted once and then laid down in every frame. No people in a plate.
    k: painted k times as large, for scenery the camera goes close to."""
    s = min(k * SCALE[0], 4200 / w)
    key = name, S.name, round(s, 3), w, h
    if key not in PLATES:
        f = sk.Surface.MakeRasterN32Premul(math.ceil(w * s), math.ceil(h * s))
        q = f.getCanvas()
        q.scale(s, s)
        IN_PLATE[0] = True
        try:
            draw(q)
        finally:
            IN_PLATE[0] = False
        PLATES[key] = f.makeImageSnapshot().withDefaultMipmaps()
    with at(c, 0, 0, 1 / s):
        c.drawImage(PLATES[key], 0, 0, LINEAR)


@lru_cache(4)
def _sheet(w, h):
    """The tooth of the paper, the same for every frame."""
    import cv2
    r = np.random.default_rng(11)
    v = np.zeros((H, W), "f4")
    for s, k in ((.75, .8), (1.25, 2.2), (2, 2.4), (3.2, 1.2), (6, 1.2), (14, 1.5), (34, 1.6)):
        g = cv2.GaussianBlur(r.normal(0, 1, (H, W)).astype("f4"), (0, 0), s)
        v += k * g / g.std()
    return v if w == W else cv2.resize(v, (w, h), interpolation=cv2.INTER_AREA)


def develop(rgb):
    """The last step: the finished frame printed on paper. rgb in, rgb out."""
    if not S.grain:
        return rgb
    a = rgb.astype("f4")
    y = a @ np.array([.299, .587, .114], "f4")
    a += (_sheet(rgb.shape[1], rgb.shape[0]) * np.interp(y, (0, 45, 130, 205, 255), (.3, 1, 1, .5, .4)).astype("f4") * S.grain)[..., None]
    return np.clip(a + .5, 0, 255).astype("u1")
