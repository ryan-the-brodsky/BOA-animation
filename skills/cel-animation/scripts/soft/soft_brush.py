"""Paper, pigment and brush: what every drawing in the soft look is painted with. c is a plain skia canvas, the Canvas of scripts/night/drawing.py, or the sheet of soft_whole.whole().

    draw(c, shape, wash('c4623f'))        a shape in one pigment on paper: 'M0 0 L9 0 Q…Z', a skia path or an array of points
    fill(c, shape, 'c4623f', 3)           the same with a brush line round it (width 0: none)
    ink(c, line, 2.7)                     a brush line that is pressed and lifted; several lines: 'M…|M…'
    with layer(c, x, y, size, degrees, clipper=shape): ..."""
import math, re
from contextlib import contextmanager
from functools import lru_cache
import numpy as np, skia as sk
import soft_fields as F

LINE, LIGHT = '382932', 'fff0be'                              # the brush line, and the light on cloth
SHEET, GAIN = 1024, 3.2                                       # one sheet of paper in units of the drawing: wider than the picture, so it never repeats in it
LINEAR = sk.SamplingOptions(sk.FilterMode.kLinear)


# ---------------------------------------------------------------- colour
@lru_cache(4096)
def color(s): return s if isinstance(s, int) else int(s.lstrip('#'), 16) | (0xff000000 if len(s.lstrip('#')) == 6 else 0)


def alpha(c, t): return (color(c) & 0xffffff) | (round(255 * min(1, max(0, t))) << 24)
def tone(c, k): return ''.join(f'{max(0, min(255, round((color(c) >> i & 255) * k))):02x}' for i in (16, 8, 0))
def mixed(a, b, t): return ''.join(f'{round((color(a) >> i & 255) * (1 - t) + (color(b) >> i & 255) * t):02x}' for i in (16, 8, 0))
def bright(c): return (.213 * (color(c) >> 16 & 255) + .715 * (color(c) >> 8 & 255) + .072 * (color(c) & 255)) / 255


@lru_cache(None)
def _sheet(k): return sk.Image.fromarray(F.paper(SHEET, 1009 * k + 83, GAIN), colorType=sk.ColorType.kRGBA_8888_ColorType).makeRasterImage()


BASE = {}                                                     # the pigment of every wash, for whoever asks what colour a paint is


@lru_cache(720)
def wash(base, amount=1., seed=83):
    """A pigment laid on paper. The seed picks the sheet and where on it the paint falls, never the colour: a colour that fades must not make the paper jump. amount: how much of the paper one sees."""
    col = color(base); h = (seed * 2654435761) & 0xffffffff
    g = _sheet((h >> 3) % 5).makeShader(sk.TileMode.kRepeat, sk.TileMode.kRepeat, LINEAR, sk.Matrix.Translate(float((h >> 7) % SHEET), float((h >> 18) % SHEET)))
    s = amount / GAIN; r = [((col >> i) & 255) / 255 - 128 / 255 * s for i in (16, 8, 0)]
    p = sk.Paint(AntiAlias=True, Shader=g.makeWithColorFilter(sk.ColorFilters.Matrix([s, 0, 0, 0, r[0], 0, s, 0, 0, r[1], 0, 0, s, 0, r[2], 0, 0, 0, 1, 0])))      # given at birth: setShader() copies it through a PNG
    p.setColor(col); BASE[p.getColor()] = col
    return p


@lru_cache(4096)
def _flat(col): return sk.Paint(Color=col, AntiAlias=True)


def paint(col): return col if isinstance(col, sk.Paint) else _flat(color(col))


# ---------------------------------------------------------------- shapes
@lru_cache(2048)
def _shape(s):
    p, mode, i, a = sk.Path(), 'M', 0, re.findall(r'[MLCQZ]|[-+]?(?:\d*\.)?\d+(?:[Ee][-+]?\d+)?', s); n = dict(M=2, L=2, C=6, Q=4, Z=0); do = dict(M=p.moveTo, L=p.lineTo, C=p.cubicTo, Q=p.quadTo, Z=p.close)
    while i < len(a):
        if a[i] in n: mode = a[i]; i += 1
        do[mode](*map(float, a[i:i + n[mode]])); i += n[mode]
        if mode in 'MZ': mode = 'L'
    return p


def path(v, closed=True):
    if isinstance(v, sk.Path): return v
    if isinstance(v, str): return _shape(v)
    p = sk.Path(); p.addPoly([tuple(q) for q in np.asarray(v, float).tolist()], closed); return p


def points(p, step=4.):
    """[(close points, closed)] for every run of a path. The last point of a closed run is its first."""
    out, now, shut = [], [], False

    def end():
        if len(now) > 1:
            q = np.array(now); keep = np.r_[True, np.linalg.norm(np.diff(q, axis=0), axis=1) > .02]; q = q[keep]
            if len(q) > 1: out.append((q, shut))
    it = sk.Path.Iter(path(p), False); V = sk.Path.Verb
    while True:
        verb, q = it.next()
        if verb == V.kDone_Verb: break
        q = np.array([(v.x(), v.y()) for v in q])
        if verb == V.kMove_Verb: end(); now, shut = [q[0]], False; continue
        if verb == V.kClose_Verb:
            if len(now) > 1 and np.hypot(*(now[-1] - now[0])) > .02: q = np.array([now[-1], now[0]])
            else: shut = True; now and now.__setitem__(-1, now[0]); continue
            shut = True
        n = max(2 if len(q) > 2 else 1, min(310, math.ceil(np.linalg.norm(np.diff(q, axis=0), axis=1).sum() / (step if len(q) > 2 else step * 1.4)))); t = np.arange(1, n + 1)[:, None] / n; u = 1 - t
        if len(q) == 2: now.extend(q[0] * u + q[1] * t)
        elif len(q) == 3: w = it.conicWeight() if verb == V.kConic_Verb else 1.; now.extend((q[0] * u * u + q[1] * 2 * w * u * t + q[2] * t * t) / (u * u + 2 * w * u * t + t * t))
        else: now.extend(q[0] * u ** 3 + q[1] * 3 * u * u * t + q[2] * 3 * u * t * t + q[3] * t ** 3)
    end(); return out


def draw(c, v, col): c.drawPath(path(v), paint(col))


def pen(c, p, col=LINE, w=3., seed=0, taper=.9, rough=.7, closed=False):
    """One stroke through close points."""
    if w <= 0 or len(p) < 2: return
    if hasattr(c, 'nib'): return c.nib(p, col, w, seed, taper, rough, closed)
    o = F.nib(p, w, seed, taper, rough, closed); q = sk.Path(); q.addPoly(list(map(tuple, o.tolist())), True); c.drawPath(q, paint(col))


def ink(c, v, w=2.7, col=LINE, seed=17, dry=.86, taper=.82):
    """A brush line. A thick one is laid twice: the second tip does not follow the first exactly, so it is dense in the middle and dry at the ends."""
    if w <= 0: return
    lines = [q for j, t in enumerate(v.split('|')) for q in points(t)] if isinstance(v, str) else points(v) if isinstance(v, sk.Path) else [(np.asarray(v, float), False)]
    a = (color(col) >> 24) / 255 * dry
    for j, (p, shut) in enumerate(lines):
        pen(c, p, alpha(col, a), w, seed + j, taper, .5, shut)
        if w > 1.51 and not hasattr(c, 'nib'): pen(c, p, alpha(col, .61 * a), w * .52, seed + j + 76, min(.985, taper + .13), .95, shut)


def fill(c, v, col, w=3.2, edge=LINE, seed=17):
    draw(c, v, wash(col) if isinstance(col, str) else col)
    if w: ink(c, path(v), w, edge, seed, taper=.36)


def oval(c, x, y, rx, ry, col, edge=None, w=2.):
    p = sk.Path(); p.addOval(sk.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry)); draw(c, p, wash(col) if isinstance(col, str) and len(col) == 6 else col)
    if edge: ink(c, p, w, edge)


@contextmanager
def layer(c, x=0., y=0., k=1., ang=0., flip=False, clipper=None):
    c.save()
    try:
        if x or y: c.translate(x, y)
        if ang: c.rotate(ang)
        if k != 1 or flip: c.scale(-k if flip else k, k)
        if clipper is not None: c.clipPath(path(clipper), sk.ClipOp.kIntersect, True)
        yield c
    finally: c.restore()


@contextmanager
def part(c, name):
    """For the Canvas of the film machine: what this belongs to ('face', 'eye', 'hair', 'armL' …). On a plain canvas it does nothing."""
    f = getattr(c, 'part', None) if not isinstance(c, sk.Canvas) else None
    if f is None: yield c
    else:
        with f(name): yield c


def shades(main, cuff=None):
    """The three pigments of a cloth from its one colour: the shade leans to violet, the light to warm yellow."""
    v = bright(main); return dict(main=main, shade=mixed(tone(main, .60 + .18 * v), '4a2c46', .16), light=mixed(main, LIGHT, .42), cuff=cuff or main)


def skin(main): return main, ''.join(f'{round((color(main) >> i & 255) * k):02x}' for i, k in ((16, .78), (8, .655), (0, .60)))
