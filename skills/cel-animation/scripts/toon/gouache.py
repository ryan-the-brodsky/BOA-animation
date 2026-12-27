"""Gouache on paper: the painting tools for the places of a film. A sheet with all of them: python3 scripts/toon/toon.py sheet OUT.png gouache

    # places/station.py
    from toon.gouache import *
    SIZE, HEAD, EYE = (3840, 2160), 230, 600
    LAYERS = [("wall", 1.6), ("floor", 1.)]

    @painted                                       # painted once on a board of its own (a few seconds), kept in FILM/out/paint, then only laid down
    def wall(c, state):
        flat(c, box(-40, -40, 3920, 1500), "wall2", to="roof", way=70)               # a big calm shape
        light(c, "900,1500! 1300,200! 1900,180! 2500,1500! z", "ffd98f", a=.8)       # where people act
        stroke(c, "200,300 900,260 1500,330", 60, "9fc2b4")                          # one pull of the brush

    @painted(knows=("door",))                      # a layer that looks different when state["door"] changes. All others are not painted anew
    def floor(c, state): ...                       # knows={"night": 0, "lamps": 3}: with the values that hold when a shot says nothing

    DRAFT=.4 python ...                            # boards of .4 of the size: a quick look in a fraction of the time

SHAPES are written as in pen.py: "0,0 40,-10! 80,30 z" (! corner, z closed), box(), ell(), quad(), an array of points. COLOURS are names of the look
(FILM/look.json) or six hex digits. ANGLES: 0 to the right, 90 downwards. SEEDS: give every shape its own number; the same number is always the same picture. SIZES are points of
the painting, also inside at(): the brush stays the same brush.

    flat(c, shape, colour, to=, way=, dry=, out=)   a coat of paint with clouds and brush marks. to: drifts into a second colour in visible bands along `way`.
                                                    dry: so many points before the edge the brush runs dry (out: only on this side, an angle)
    stroke(c, points, width, colour, dry=)          one pull of the brush with its hairs. strokes() many of them inside a shape. A list of points gets a curve, an array of more than 7 is taken as it is
    drybrush(c, shape, colour, angle, amount=)      hairs of paint dragged over what is there: wood, light that rakes over a wall, wear at edges
    scumble(c, shape, colour, amount=)              thin broken paint: haze, dirt, a soft way from one tone into another
    light(c, shape, colour, a=)                     the shape of the light. One edge clean, one broken (out=). What lies under it stays visible
    shade(c, shape, colour, a=)                     the shape of a shadow, a glaze: what lies under it stays visible
    halo(c, x, y, r, colour)                        a lamp in the evening: two or three rings of thin paint, no gradient
                                                    shade() and halo() change what lies under them ON THE SAME board. On a layer of its own nothing lies there: use halo(mode=None), and flat(a=.7) in a dark colour
    lamplight(c, shape, room, n=2)                  the same room painted once more in another light, seen only inside the shape. C = paints(table) mixes its colours for the light, level(n) sets it
    dim(c, much, layer)                             a lamp goes out: a finished layer, or everything that is there, with less light
    sky(c, colours, y0, y1)                         the evening in broad pulls of a brush. cloud(c, x, y, w, h, light, dark)
    foliage(c, shape, dark, mid, lit, size=)        bushes and crowns, dabbed with a sponge. blades() a row of grass, tuft() one tuft of weeds, palm() a palm
    boards(c, quad, colour, n)                      a wall or floor of planks, uneven. bricks(c, shape, colour) a few bricks here and there, never all
    line(c, points, width, colour)                  a thin coloured line that breaks off. lines are a step darker than the surface: tone2(colour, -.4)
    plane(corners, w, h)                            a slanting wall or floor: things are written flat and come out in perspective
    rework(c, shape, angle, width)                  goes over a finished part once more with colours it finds there: knits hard shapes together
    hole(c, shape)                                  a door or a window in this layer: one sees the layers behind it
    speckle(c, shape, colour)                       a flick of the brush: grit, sparks, stars

Paint inside a @painted layer. Outside of it everything is painted anew for every picture of the film: that is all right for one flat() or stroke() that moves, not for a palm.

HOW A BACKGROUND IS BUILT: 1 the three or four big shapes with flat(), nothing else, look at it small and grey. 2 ONE light() shape where people act, shade() and
darker, quieter paint towards the frame. 3 rework() on the big shapes, but calm behind heads. 4 lines and details only in a few places, most of them where light
meets shade. Nothing parallel, nothing evenly spaced: wonky(shape, 8) makes a drawn shape out of a ruled one."""
import contextlib
import functools
import hashlib
import math
import os
import re
import sys
from pathlib import Path

import cv2
import numpy as np
import skia as sk

from . import pen, style
from .pen import MULTIPLY, SCREEN, Shape, at, box, clip, ell, hexa, inside, mix, path, rnd, shape, tone  # noqa: F401  (they belong to the box of tools)

VERSION = 3                                                    # goes up when a call would paint something else than before: then every board is painted anew
DRAFT = float(os.environ.get("DRAFT", 1))                      # size of the boards. .4 for a quick look
K = [1.]                                                       # pixels of the board for one point of the painting, while a layer is painted
RGBA, A8 = sk.ColorType.kRGBA_8888_ColorType, sk.ColorType.kAlpha_8_ColorType
SOFT = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear)


# ------------------------------------------------------------------ boards
def painted(f=None, *, knows=(), size=(3840, 2160), k=1.):
    """Makes a layer that is painted once and kept on the disk. knows: the states of the place it depends on, as names or with their usual value: {"night": 0, "lights": 6}.
    k: painted so many times as large, for a camera that goes very near."""
    def wrap(f):
        made, home = {}, _home(f)
        f.texts = _sources(home) if home.is_file() else None   # now, while the place is loaded

        @functools.wraps(f)
        def layer(c, state=None):
            own = {q: (state or {}).get(q, knows[q] if isinstance(knows, dict) else 0) for q in knows}
            own = {q: v if isinstance(v, str) else int(v) if float(v).is_integer() else round(float(v), 3) for q, v in own.items()}
            if (_now[0], _most[0]) != (0., 9.):                # painted once for every light in which it is asked for
                own["_in_the_light"] = f"{_now[0]:g}-{_most[0]:g}"      # a long name: _board() takes ten letters after the name of a layer for the stamp of an older version, and deletes it
            key = repr(sorted(own.items()))
            if key not in made:
                made[key] = _board(f, own, size, k * DRAFT)
            im, x, y, s = made[key]
            if im is not None:
                c.save()
                c.translate(x, y)
                c.scale(1 / s, 1 / s)
                c.drawImage(im, 0, 0, SOFT) if isinstance(c, sk.Canvas) else c.drawImage(im, 0, 0)
                c.restore()
        layer.paint = f
        return layer
    return wrap(f) if f else wrap


def _home(f):
    """The file of the place. Not out of sys.modules: the film machine runs a place without entering it there."""
    return Path(getattr(f, "__wrapped__", f).__code__.co_filename).resolve()


def _borrowed(f):
    """Is this the place of another film, which this one only has a link to? Both share the painted boards then, and only the film that has the place itself deletes old ones."""
    p = Path(os.path.abspath(getattr(f, "__wrapped__", f).__code__.co_filename))
    return p.parents[1].resolve() / p.parent.name / p.name != p.resolve()


@functools.lru_cache(None)
def _loaded(file):
    """The text of a helper as this program has loaded it. What is changed later counts for the next program."""
    return file.read_text(encoding="utf-8")


def _sources(home):
    """The file of the place, and every helper it imports, and what those import. Read when the place is loaded: whoever changes a place while a program paints would else get the old picture under the new name."""
    texts, todo = {}, [home, Path(pen.__file__)]
    while todo:
        t = todo.pop()
        if t not in texts:
            texts[t] = home.read_text(encoding="utf-8") if t == home else _loaded(t)
            todo += [p for p in _helpers(texts[t], home) if p.stem not in ("gouache", "pen", "timing", "sheet")]
    return texts


def _file(f, own, size, k):
    """Where the painted board lies. The name changes with everything it depends on."""
    home = _home(f)
    texts = getattr(f, "texts", None) or _sources(home)
    words = set(re.findall(r"\w+", " ".join(texts.values())))   # of the colours of the look only those that are named there: a new one for somebody else repaints nothing
    h = hashlib.sha1(repr((VERSION, sorted(own.items()), size, round(k, 3), style.S.stamp(words))).encode())
    for t in sorted(texts.values()):                           # not by their paths: the folder of the film may be moved
        h.update(t.encode())
    name = f"{home.stem}.{f.__name__}" + "".join(f".{q}{v}" for q, v in sorted(own.items())) + (f".draft{k:g}" if k != 1 else "")
    return home.parents[1] / "out" / "paint" / f"{name}.{h.hexdigest()[:10]}.png"


def _board(f, own, size, k):
    """The painted board as (picture, x, y, scale), cut to what is painted. From the disk, if nothing it depends on has changed."""
    file = _file(f, own, size, k)
    if file.exists():
        a = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
        x, y = (int(v) for v in file.with_suffix(".txt").read_text().split())
        return _image(a[..., [2, 1, 0, 3]]), x / k, y / k, k
    a = board(lambda c: f(c, dict(own)), *size, k)
    seen = a[..., 3] > 0
    if not seen.any():
        return None, 0, 0, k
    ys, xs = np.flatnonzero(seen.any(1)), np.flatnonzero(seen.any(0))
    x, y = int(xs[0]), int(ys[0])
    a = a[y:ys[-1] + 1, x:xs[-1] + 1]
    file.parent.mkdir(parents=True, exist_ok=True)
    for old in () if _borrowed(f) else file.parent.glob(f"{file.name[:-15]}.??????????.*"):      # the same layer from an older version of the file
        old.unlink(missing_ok=True)
    file.with_suffix(".txt").write_text(f"{x} {y}")
    part = file.with_name(f"part{os.getpid()}.png")
    cv2.imwrite(str(part), a[..., [2, 1, 0, 3]], [cv2.IMWRITE_PNG_COMPRESSION, 1])
    part.replace(file)
    return _image(a), x / k, y / k, k


@functools.lru_cache(256)
def _helpers(text, home):
    """The files of this folder and of the film that a file imports. Read from its import lines, so that every program comes to the same answer."""
    names = re.findall(r"^\s*from\s+(?:toon)?\.(\w+)\s+import", text, re.M) + re.findall(r"^\s*(?:from\s+(\w+)\s+import|import\s+(\w+))", text, re.M)
    for q in re.findall(r"^\s*from\s+(?:toon|\.)\s+import\s+([\w, ]+)", text, re.M):
        names += [n.strip().split(" ")[0] for n in q.split(",")]
    names = sorted({n for q in names for n in (q if isinstance(q, tuple) else (q,)) if n})
    folders = [Path(p) for p in sys.modules[__package__].__path__] if __package__ else [Path(__file__).parent]
    return [p for n in names for p in [next((d / f"{n}.py" for d in (*folders, home.parent, home.parents[1]) if (d / f"{n}.py").exists()), None)] if p]


def board(draw, w=3840, h=2160, k=None):
    """Paint on an empty board: draw(c). Gives an array height x width x 4."""
    k = DRAFT if k is None else k
    s = sk.Surface.MakeRasterN32Premul(math.ceil(w * k), math.ceil(h * k))
    c = s.getCanvas()
    c.scale(k, k)
    old, K[0] = K[0], k
    try:
        draw(c)
    finally:
        K[0] = old
    return s.makeImageSnapshot().toarray(colorType=RGBA)


def _image(a):
    a = a.astype("u2")                                         # colour times alpha: else Skia mixes the black of the empty pixels into every dry edge as soon as it lays the board down smaller
    a[..., :3] = (a[..., :3] * a[..., 3:] + 127) // 255
    return sk.Image.fromarray(np.ascontiguousarray(a.astype("u1")), colorType=RGBA, alphaType=sk.AlphaType.kPremul_AlphaType).withDefaultMipmaps()


# ------------------------------------------------------------------ colour
def rgb(c):
    c = hexa(c)
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], "f4")


def hex6(v):
    return "".join(f"{int(clip(round(float(q)), 0, 255)):02x}" for q in v)


def tone2(c, n):
    """A colour darker (n < 0) or lighter (n > 0), as a painter mixes it: dark goes to plum and blue, light goes to gold. n from -1 to 1."""
    return mix(c, "3a2348" if n < 0 else "ffe2a6", abs(n))


def drift(c, seed, n=7.):
    """The same colour, mixed anew: a little lighter or darker, warmer or colder."""
    v = rgb(c) + n * (rnd(seed, 1) - .5) * 2 + n * .6 * (rnd(seed, 2) - .5) * 2 * np.array((1, .1, -1.1))
    return hex6(v)


# ------------------------------------------------------------------ noise, always at the same place of the painting
_LATTICE = [np.random.default_rng(900 + i).normal(0, 1, (512, 512)).astype("f4") for i in range(6)]


@functools.lru_cache(6)
def _long(i):
    """The same lattice, drawn out eight times along the hairs of the brush. OpenCV knows only 32 places between two points: a long hair would get steps, and many hairs look woven."""
    a = np.concatenate([_LATTICE[i][:, -4:], _LATTICE[i], _LATTICE[i][:, :4]], 1)
    return cv2.resize(a, None, fx=8, fy=1, interpolation=cv2.INTER_CUBIC)[:, 32:32 + 4096].copy()


def _noise(seed, x0, y0, w, h, su, sv=None, angle=0.):
    """Soft noise, about -1 to 1. su, sv: size of a cloud along the angle and across it, in points of the painting."""
    sv = su if sv is None else sv
    f = max(1, int(min(su, sv) * K[0] / 9))                    # big clouds are worked out small and then enlarged
    k, t = K[0] / f, math.radians(angle)
    ww, hh = math.ceil(w / f) + 3, math.ceil(h / f) + 3
    co, si = math.cos(t), math.sin(t)
    ax, ay = x0 / K[0] - 1 / k, y0 / K[0] - 1 / k
    ox, oy = 511 * rnd(seed, 7.1), 511 * rnd(seed, 3.3)
    e = 8 if su > 4 * sv else 1
    m = np.array([[co / su / k * e, si / su / k * e, ((co * ax + si * ay) / su + ox) * e + (e - 1) / 2], [-si / sv / k, co / sv / k, (-si * ax + co * ay) / sv + oy]], "f4")
    q = cv2.warpAffine(_long(int(seed) % 6) if e > 1 else _LATTICE[int(seed) % 6], m, (ww, hh), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_WRAP)
    if f > 1:
        q = cv2.resize(q, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
        return q[f:f + h, f:f + w]
    return q[1:1 + h, 1:1 + w]


def _step(v, a, b):
    """0 below a, 1 above b, soft between."""
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the coat of paint
def _place(c, v, pad):
    """The shape in pixels of the board, and the box of pixels it touches."""
    p = sk.Path(v) if isinstance(v, sk.Path) else path(v)
    m = c.getTotalMatrix()
    p.transform(m)
    b = p.getBounds()
    x0, y0, x1, y1 = b.left() - pad, b.top() - pad, b.right() + pad, b.bottom() + pad
    if isinstance(c, sk.Canvas):
        q = c.getDeviceClipBounds()
        x0, y0, x1, y1 = max(x0, q.left()), max(y0, q.top()), min(x1, q.right()), min(y1, q.bottom())
    else:
        x0, y0, x1, y1 = max(x0, -4000), max(y0, -4000), min(x1, 8000), min(y1, 8000)
    x0, y0 = math.floor(x0), math.floor(y0)
    w, h = math.ceil(x1) - x0, math.ceil(y1) - y0
    return (p, x0, y0, w, h) if w > 0 and h > 0 else None


def _mask(p, x0, y0, w, h):
    a = np.zeros((h, w), "u1")
    c = sk.Canvas(a, colorType=A8)
    c.translate(-x0, -y0)
    c.drawPath(p, sk.Paint(AntiAlias=True))
    return a.astype("f4") / 255


def _slip(m, seed, x0, y0, w, h, edge):
    """The same shape cut out by a hand: its edge wavers."""
    n = edge * K[0]
    dx = n * (2.4 * _noise(seed + 1, x0, y0, w, h, 190) + .75 * _noise(seed + 2, x0, y0, w, h, 34) + .3 * _noise(seed + 2, x0, y0, w, h, 6))
    dy = n * (2.4 * _noise(seed + 3, x0, y0, w, h, 190) + .75 * _noise(seed + 4, x0, y0, w, h, 34) + .3 * _noise(seed + 4, x0, y0, w, h, 6))
    return cv2.remap(m, dx + np.arange(w, dtype="f4")[None], dy + np.arange(h, dtype="f4")[:, None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)      # at the edge of the board the shape goes on


def _inwards(m, far, out):
    """How deep in the shape each pixel lies: 0 at the edge, 1 `far` pixels inside. out: only the edge on this side counts."""
    if out is None:
        q = np.minimum(cv2.distanceTransform((m > .5).astype("u1"), cv2.DIST_L2, 3), 1e5) / max(far, 1e-3)
        return np.minimum(q, 1.5)
    deep = np.zeros_like(m)
    for o in out if isinstance(out, (tuple, list)) else (out,):
        dx, dy, one = math.cos(math.radians(o)), math.sin(math.radians(o)), np.full_like(m, 1.5)
        n = int(clip(far / 14, 8, 24))
        for i in range(n, 0, -1):
            s = far * i / n
            there = cv2.warpAffine(m, np.array([[1, 0, dx * s], [0, 1, dy * s]], "f4"), (m.shape[1], m.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
            one = np.where(there < .5, (i - 1 + 2 * np.clip(there, 0, .5)) / n, one)
        deep = one if deep is None or not deep.any() else np.minimum(deep, one)
    return cv2.GaussianBlur(deep, (0, 0), max(.6, far / 20))


def _hairs(seed, x0, y0, w, h, angle, fine=1., tooth=.45):
    """The marks of the hairs of a brush, 0 to 1, evenly spread. tooth: how much the paint only catches on the grain of the paper."""
    q = .52 * _noise(seed + 11, x0, y0, w, h, 210, 5.5 * fine, angle) + .50 * _noise(seed + 12, x0, y0, w, h, 60, 2.3 * fine, angle) + .42 * _noise(seed + 13, x0, y0, w, h, 330, 24 * fine, angle)
    if tooth:
        fine_ = max(2.1, 1.5 / K[0])                           # askew, or a grain as fine as the pixels beats with them and the paint looks woven
        q = q * (1 - .45 * tooth) + tooth * (.75 * _noise(seed + 14, x0, y0, w, h, fine_, angle=33) + .55 * _noise(seed + 15, x0, y0, w, h, 5.2, 3.6, angle + 21))
    return 1 / (1 + np.exp(-2.3 * q))


def flat(c, v, colour, to=None, way=90., steps=4, seed=0, clouds=1., brush=.6, angle=None, edge=1., dry=0., out=None, rim=.35, a=1., mode=None, amount=None, tooth=.45, patch=1.):
    """A coat of paint. See the head of this file.
    steps: how many bands lead from colour to `to` (0: no bands). clouds, brush: how strong the clouds of the pigment and the marks of the brush are.
    angle: how the brush went (usual: along the longer side). edge: how much the edge wavers. rim: pigment that gathers at the edge.
    amount: less than 1 covers only a part, in hairs and clouds (this is what scumble and drybrush do). tooth: 0 only hairs, 1 only the grain of the paper. patch: how cloudy."""
    pad = (8 * edge + 4) * K[0]
    g = _place(c, v, pad)
    if g is None:
        return
    p, x0, y0, w, h = g
    b = p.getBounds()
    if angle is None:
        angle = (rnd(seed, 5) - .5) * 9 + (0 if b.width() >= .8 * b.height() else 90)
    big = min(b.width(), b.height()) / K[0]
    N = functools.partial(_noise, x0=x0, y0=y0, w=w, h=h)
    n = lambda i, su, sv=None, an=0.: N(seed * 17 + i, su=su, sv=sv, angle=an)
    m = _mask(p, x0, y0, w, h)
    if edge:
        m = _slip(m, seed * 17, x0, y0, w, h, min(edge, big / 30 + .1))
    if dry:
        hair = _hairs(seed * 17, x0, y0, w, h, angle)
        often = np.clip(.72 + .5 * n(20, 170), .05, 1.25)      # here the brush was full, there it was nearly empty
        m = m * _step(_inwards(m, dry * K[0], out) - hair * often, -.05, .12)
    if amount is not None:
        hair = (1 - .34 * patch) * _hairs(seed * 17 + 5, x0, y0, w, h, angle, 1.2, tooth) + .34 * patch * (.5 + .45 * n(21, 150) + .25 * n(22, 46))
        m = m * _step(amount - hair, -.09, .13)
    big1, big2 = n(3, 300), n(4, 96)
    line = n(5, 520, 11, angle)
    val = clouds * (4.6 * big1 + 3.1 * big2 + 1.5 * n(6, 27)) + brush * (4. * line * (.65 + .35 * big1) + 1.9 * n(7, 170, 3, angle)) + .9 * n(8, max(1.7, 1.4 / K[0]), None, 38)
    if rim:
        q = np.minimum(cv2.distanceTransform((m > .5).astype("u1"), cv2.DIST_L2, 3), 1e5) / K[0]
        val -= rim * 15 * np.exp(-q / 3.) * np.clip(.55 + .6 * big2, 0, 1)
    warm = clouds * 1.9 * n(9, 380)
    base = rgb(colour)
    if to is not None:
        u, r = math.radians(way), None
        X, Y = np.arange(w, dtype="f4")[None] + x0, np.arange(h, dtype="f4")[:, None] + y0
        cx, cy = math.cos(u), math.sin(u)
        ends = [cx * x + cy * y for x in (b.left(), b.right()) for y in (b.top(), b.bottom())]
        t = (cx * X + cy * Y - min(ends)) / max(max(ends) - min(ends), 1) + .085 * big1 + .05 * big2 + .035 * line
        if steps:
            q = t * steps
            f = np.floor(q)
            t = .22 * t + .78 * (f + _step(q - f + .13 * line, .62, 1.)) / steps
        t = np.clip(t, 0, 1)
        other = rgb(to)
    im = np.empty((h, w, 4), "u1")
    for i, (k, d) in enumerate(((1.04, 1.), (1., .1), (.9, -1.1))):
        q = base[i] if to is None else base[i] + (other[i] - base[i]) * t
        im[..., i] = np.clip(q + val * k + warm * d, 0, 255) * m + .5
    im[..., 3] = m * 255 + .5
    np.minimum(im[..., :3], im[..., 3:], out=im[..., :3])      # paint is never brighter than it is thick, or it turns into neon specks
    _lay(c, im, x0, y0, a, mode)


def _lay(c, im, x0, y0, a=1., mode=None):
    q = sk.Paint(AntiAlias=False)
    q.setAlphaf(clip(a))
    if mode is not None:
        q.setBlendMode(mode)
    s = sk.Image.fromarray(im, colorType=RGBA, alphaType=sk.AlphaType.kPremul_AlphaType)
    c.save()
    if isinstance(c, sk.Canvas):
        c.setMatrix(sk.Matrix())
        c.drawImage(s, x0, y0, sk.SamplingOptions(), q)
    else:
        c.setMatrix(sk.Matrix())
        c.drawImage(s, x0, y0, q)
    c.restore()


def drybrush(c, v, colour, angle=0., amount=.4, seed=0, a=1., edge=2., dry=60., **more):
    """Hairs of paint dragged over what is already there. amount: how much of it is covered, 0 to 1."""
    flat(c, v, colour, seed=seed, angle=angle, amount=amount, a=a, edge=edge, dry=dry, rim=0, **more)


def scumble(c, v, colour, amount=.5, seed=0, a=.6, angle=None, dry=140., tooth=.85, patch=1.7, **more):
    """Thin broken paint over a finished part: haze, dirt, the way from one tone into the next."""
    flat(c, v, colour, seed=seed, angle=(rnd(seed, 9) - .5) * 50 if angle is None else angle, amount=amount, a=a, edge=3, dry=dry, rim=0, tooth=tooth, patch=patch, **more)


def light(c, v, colour="ffdf9e", a=.8, seed=0, dry=40., out=None, angle=None, edge=1., **more):
    """The shape of the light, painted. What lies under it shines through. out: the side on which its edge is broken (an angle), None: all round."""
    flat(c, v, colour, seed=seed, a=a, dry=dry, out=out, angle=angle, edge=edge, rim=0, **more)


def shade(c, v, colour="6d5a8c", a=.75, seed=0, dry=0., out=None, edge=1., **more):
    """The shape of a shadow: a glaze that darkens. What lies under it stays visible. One calm shape with one edge."""
    flat(c, v, colour, seed=seed, a=a, dry=dry, out=out, edge=edge, rim=.2, mode=MULTIPLY, **more)


def halo(c, x, y, r, colour="ffc46a", a=.5, rings=3, seed=0, flatness=1., mode=SCREEN):
    """Light in the evening air: a few rings of thin paint, spattered at their edges. No gradient.
    mode=None on a layer of its own (nothing under it on the same board): thin paint instead of added light. The same holds for shade(): there it needs a flat() in a dark colour instead."""
    g = _place(c, ell(x, y, r, r * flatness), 2)
    if g is None:
        return
    _, x0, y0, w, h = g
    m = c.getTotalMatrix()
    q, R = m.mapXY(x, y), m.mapRadius(r)
    X, Y = (np.arange(w, dtype="f4")[None] + x0 - q.x()) / R, (np.arange(h, dtype="f4")[:, None] + y0 - q.y()) / (R * flatness)
    N = functools.partial(_noise, x0=x0, y0=y0, w=w, h=h)
    big = r / 7
    t = 1.03 - np.hypot(X, Y) + .055 * N(seed * 17 + 1, su=max(big, 9)) + .035 * N(seed * 17 + 2, su=max(big / 5, 4)) + .05 * N(seed * 17 + 3, su=2.)
    v = 0
    for i in range(rings):                                     # each ring a little brighter, its edge in small spots
        v = v + _step(t, (i / rings) ** 1.25, (i / rings) ** 1.25 + .07) * (.6 + .5 * i / rings)
    v = np.clip(v / rings / .85, 0, 1) * (1 + .10 * N(seed * 17 + 4, su=46))
    im = np.empty((h, w, 4), "u1")
    for i, k in enumerate(rgb(colour)):
        im[..., i] = np.clip(k * np.clip(v, 0, 1), 0, 255)
    im[..., 3] = np.clip(v * 255, 0, 255)
    np.minimum(im[..., :3], im[..., 3:], out=im[..., :3])
    _lay(c, im, x0, y0, a, mode)


# ------------------------------------------------------------------ one room in two lights
_now, _most = [0.], [9.]                                       # the light of this moment, and the most there can be


@contextlib.contextmanager
def level(n):
    """The light in which everything inside is painted: 0 shade, 1 half light, 2 the lamp, in between too. Colours that come from paints() follow it, six digits stay as they are."""
    old, _now[0] = _now[0], min(float(n), _most[0])
    try:
        yield
    finally:
        _now[0] = old


@contextlib.contextmanager
def at_most(n):
    """The lamp is out: nothing inside gets more light than this, whatever level() says there, or another at_most()."""
    old, _most[0] = _most[0], min(_most[0], float(n))
    try:
        with level(_now[0]):
            yield
    finally:
        _most[0] = old


def now():
    """The light of this moment. with level(now() * .6): the part of a wall that gets less of the lamp."""
    return _now[0]


def paints(table=(), dark=((.43, .425, .43), (15, 13, 15)), half=((.86, .82, .76), (0, 0, 0)), full=((.80, .76, .62), (84, 69, 31)), lit="ffe8b0"):
    """The colours of a place, mixed for the light they lie in, as a painter mixes a second paint for the lamp instead of laying a glaze over the first one.
        C = paints(dict(olive="7f7b45", door="868a62"))       names of your own. Names of the look and six digits go too
        C("olive"), C("olive", -.4), C("olive", .3)            in the light of this moment, a step darker, a step lighter
    dark, half, full: how a colour becomes the one in the shade, in half light, in the lamp: times (red, green, blue), plus (red, green, blue). The usual ones are a warm bulb in a
    brown room. For the moon through a window full=((.8, .9, 1), (30, 44, 70)). lit: where a lighter step leads to."""
    table, ways, top = dict(table), [np.array(q, float) for q in (dark, half, full)], rgb(lit).astype(float)

    def C(c, n=0.):
        v, t = rgb(table.get(c, c)).astype(float), min(max(_now[0], -1.), 2.4)
        d, h, f = (v * q[0] + q[1] for q in ways)
        v = d * (1 + .42 * t) if t < 0 else d + (h - d) * t if t < 1 else h + (f - h) * (t - 1)
        if n:
            v = v * (1 + .55 * n) if n < 0 else v + (top - v) * n * (.30 + .22 * min(max(t, 0), 2))
        return hex6(np.clip(v, 0, 255))
    return C


def lamplight(c, v, draw, n=2., dry=70., seed=1, a=1., angle=None, edge=2., out=None):
    """The same thing, draw(c), painted once more in the light n and seen only inside this shape. Its edge was laid down with a brush that ran dry (out: only on this side).
    A lamp on a wall: wall(c), then lamplight(c, "900,300! 1500,200 ... z", wall). light() lays one colour over everything, here every colour becomes another one."""
    b = path(v).getBounds()
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(b.left() - 6, b.top() - 6, b.right() + 6, b.bottom() + 6))
    c.saveLayer(None, sk.Paint(Alphaf=float(a)))
    with level(n):
        draw(c)
    flat(c, v, "ffffff", seed=seed, dry=dry, angle=angle, edge=edge, out=out, rim=0, clouds=0, brush=0, mode=sk.BlendMode.kDstIn)
    c.restore()
    c.restore()


LAMP_OUT = (("1e1418", .6, None),)                             # one layer when its lamp goes out
NIGHT = (("5a7f8c", .9, MULTIPLY), ("142c36", .62, None))      # a whole room before somebody has found the switch


def dim(c, much, draw=None, dark=None, coats=LAMP_OUT, stays=()):
    """Less light on what is painted already. much: 0 as it was painted, 1 dark. In between a lamp flickers or burns down.
        dim(c, much, draw)                 this layer, draw(c), under a thin dark coat. It lies only where the layer is painted: what one sees beside it keeps its light
        dim(c, much, draw, dark=other)     it turns into other(c), its own dark board: the same room, painted in level(0). The best way for walls and floors
        dim(c, much, coats=NIGHT)          everything that lies there already, the people too: for an effect in the foremost layer
    coats: one colour that takes light away ("5a6078"), or a row of (colour, how strong, MULTIPLY, or None for paint that covers). stays: shapes that keep their light, a window."""
    much = clip(float(much))
    if much <= .01:
        return draw(c) if draw else None
    if draw:
        c.saveLayer(None, sk.Paint())
        draw(c)
    else:
        c.save()
    for q in stays:
        c.clipPath(path(q), sk.ClipOp.kDifference, True)
    if dark:
        c.saveLayer(None, sk.Paint(Alphaf=much))
        dark(c)
        c.restore()
    for colour, a, mode in () if dark else ((coats, 1., MULTIPLY),) if isinstance(coats, str) else coats:
        p = pen.solid(colour)
        p.setAlphaf(a * much)
        p.setBlendMode(mode or sk.BlendMode.kSrcOver)
        if draw and mode == MULTIPLY:                          # on a layer that is empty in places, multiplied paint would stay where nothing lies under it
            p = pen.solid(mix("ffffff", colour, a * much))
            p.setBlendMode(sk.BlendMode.kModulate)
        elif draw:
            p.setBlendMode(sk.BlendMode.kSrcATop)
        c.drawRect(sk.Rect.MakeLTRB(-4000, -4000, 12000, 12000), p)
    c.restore()


# ------------------------------------------------------------------ one pull of the brush
@functools.lru_cache(64)
def _bristle(level, kind):
    """The print of a brush: along (0 to 1) x across. level: 0 full of paint ... 5 nearly dry."""
    n, m, r = 96, 768, np.random.default_rng(100 * level + kind)
    grow = lambda a, w, h: cv2.resize(a.astype("f4"), (w, h), interpolation=cv2.INTER_CUBIC)
    load = .55 * grow(r.normal(0, 1, (n // 3, 1)), 1, n) + .5 * grow(r.normal(0, 1, (9, 1)), 1, n)       # some hairs carry more paint than others
    run = .42 * grow(r.normal(0, 1, (n // 2, 22)), m, n) + .3 * grow(r.normal(0, 1, (n, 90)), m, n)
    t, v = np.linspace(0, 1, m, dtype="f4")[None], np.linspace(-1, 1, n, dtype="f4")[:, None]
    d = level / 5
    need = -2.6 + d * 1.5 + (1.1 + 2.6 * d) * t ** (2.4 - 1.5 * d) + 1.4 * np.clip((t - .93) / .07, 0, 1)
    side = .94 + .05 * grow(r.normal(0, 1, (2, 26)), m, 2)
    near = np.where(v < 0, side[:1] + v, side[1:] - v)         # the two long sides are not cut with a knife
    q = _step(load + run - need, -.10, .34) * _step(near, 0, .045)
    a0 = .012 + .010 * (1 + grow(r.normal(0, 1, (14, 1)), 1, n)) + .035 * v * v
    a1 = 1 - (.03 + .05 * d) * (1 + grow(r.normal(0, 1, (20, 1)), 1, n)).clip(0) - .03 * v * v
    q = q * _step(t, a0, a0 + .012) * (1 - _step(t, a1, a1 + .02))
    return sk.Image.fromarray(np.ascontiguousarray((q * 255).astype("u1")), colorType=A8).withDefaultMipmaps()


def _apart(c, p, pad, draw):
    """What the canvas of a film machine cannot take (it writes a list of what is drawn) is painted beside it and laid down as a picture."""
    m = c.getTotalMatrix()
    q = np.array([(o.x(), o.y()) for o in (m.mapXY(float(x), float(y)) for x, y in p)])
    r = m.mapRadius(pad) + 2
    x0, y0, x1, y1 = math.floor(q[:, 0].min() - r), math.floor(q[:, 1].min() - r), math.ceil(q[:, 0].max() + r), math.ceil(q[:, 1].max() + r)
    s = sk.Surface.MakeRasterN32Premul(max(1, x1 - x0), max(1, y1 - y0))
    k = s.getCanvas()
    k.translate(-x0, -y0)
    k.concat(m)
    draw(k)
    c.save()
    c.setMatrix(sk.Matrix())
    c.drawImage(s.makeImageSnapshot(), x0, y0)
    c.restore()


def stroke(c, v, w, colour, dry=.35, seed=0, a=1., taper=(0., 0.), hairs=.5, mode=None):
    """One pull of the brush through the points. dry: 0 full of paint, 1 it scratches. taper: how much of the start and of the end gets thin (0 to 1). hairs: second tone in the hairs."""
    p = v if isinstance(v, np.ndarray) and len(v) > 7 else pen._line(v)
    if not isinstance(c, sk.Canvas):
        return _apart(c, p, w, lambda k: stroke(k, p, w, colour, dry, seed, a, taper, hairs, mode)) if len(p) > 1 else None
    long = float(np.hypot(*np.diff(p, axis=0).T).sum())
    if long < 1:
        return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = int(clip(long / max(w * .45, 6), 6, 44))
    u = np.linspace(0, long, n)
    x, y = np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])
    tx, ty = np.gradient(x), np.gradient(y)
    l = np.hypot(tx, ty) + 1e-9
    t = u / long
    r = w / 2 * (1 + .10 * pen.noise(t * 3 + seed * 1.7, 1) + .05 * pen.noise(t * 11 + seed * .7, 2))
    if taper[0]:
        r = r * np.clip(t / taper[0], .04, 1) ** .7
    if taper[1]:
        r = r * np.clip((1 - t) / taper[1], .04, 1) ** .7
    nx, ny = -ty / l * r, tx / l * r
    top = -1 if rnd(seed, 3) < .5 else 1
    P = np.empty((2 * n, 2))
    P[0::2], P[1::2] = np.stack([x - nx * top, y - ny * top], 1), np.stack([x + nx * top, y + ny * top], 1)
    T = np.empty((2 * n, 2))
    T[0::2], T[1::2] = np.stack([t * 768, 0 * t], 1), np.stack([t * 768, 0 * t + 96], 1)
    V = sk.Vertices(sk.Vertices.kTriangleStrip_VertexMode, [sk.Point(*q) for q in P.tolist()], [sk.Point(*q) for q in T.tolist()])
    level = int(clip(round(dry * 5), 0, 5))
    q = sk.Paint(AntiAlias=True, Color=int(hexa(colour), 16) | round(clip(a) * 255) << 24, Shader=_bristle(level, int(rnd(seed, 1) * 5)).makeShader(sk.TileMode.kClamp, sk.TileMode.kClamp, SOFT))
    if mode is not None:
        q.setBlendMode(mode)
    c.drawVertices(V, q)
    if hairs:                                                  # paint is never quite mixed: a few hairs carry another tone
        q = sk.Paint(AntiAlias=True, Color=int(mix(colour, "fff0d0" if rnd(seed, 4) < .55 else "3c2446", .16), 16) | round(clip(a * hairs) * 255) << 24,
                     Shader=_bristle(5, int(rnd(seed, 2) * 5)).makeShader(sk.TileMode.kClamp, sk.TileMode.kClamp, SOFT))
        if mode is not None:
            q.setBlendMode(mode)
        c.drawVertices(V, q)


def strokes(c, v, w, colour, n=30, angle=0., long=6., dry=.5, seed=0, a=1., spread=8., bend=.06, n_colours=(), mode=None):
    """Many pulls inside a shape, cut off at its edge. long: length of a pull in widths. spread: degrees they differ. n_colours: more colours to choose from."""
    p = v if isinstance(v, sk.Path) else path(v)
    b, all_ = p.getBounds(), (colour, *n_colours)
    with inside(c, p):
        for i in range(n):
            x, y = b.left() + b.width() * rnd(seed, i, 1), b.top() + b.height() * (i + rnd(seed, i, 2)) / n
            an, L = math.radians(angle + spread * (2 * rnd(seed, i, 3) - 1)), w * long * (.6 + .9 * rnd(seed, i, 4)) / 2
            dx, dy, s = math.cos(an) * L, math.sin(an) * L, L * bend * (2 * rnd(seed, i, 5) - 1) * 2
            stroke(c, [(x - dx, y - dy), (x - dy / L * s, y + dx / L * s), (x + dx, y + dy)], w * (.6 + .8 * rnd(seed, i, 6)), drift(all_[int(rnd(seed, i, 7) * len(all_))], seed + i * 1.3), dry * (.7 + .6 * rnd(seed, i, 8)), seed + i, a, mode=mode)


def line(c, v, w=5., colour="5b3550", seed=0, a=1., gaps=.25, dry=.35):
    """A thin coloured line of the brush that breaks off now and then. gaps: how much of it is missing."""
    p = v if isinstance(v, np.ndarray) else pen._line(v)
    if len(p) < 2:
        return
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    L, u, i = s[-1], -.02 * s[-1] * rnd(seed, 1), 0
    while u < L and i < 400:
        part = max(w * 5, L * (.22 + .5 * rnd(seed, i, 2)) if L < 900 else 150 + 500 * rnd(seed, i, 2))
        e = min(L, u + part)
        if L - e < w * 4:
            e = L
        n = max(3, int((e - u) / max(w * 4, 14)))
        t = np.linspace(max(u, 0), e, n)
        q = np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], 1)
        q += w * .22 * np.stack([pen.noise(t / 46 + seed, 1), pen.noise(t / 46 + seed + 40, 2)], 1)
        if e - max(u, 0) > w:
            stroke(c, q if n > 7 else Shape(q), w * (.75 + .5 * rnd(seed, i, 3)), colour, dry * (.6 + .8 * rnd(seed, i, 4)), seed * 7 + i, a, (.10, .22), 0)
        u = e + (gaps * part * rnd(seed, i, 5) * 1.1 if rnd(seed, i, 6) < .75 else -w * 2)
        i += 1
        if e >= L:
            break


# ------------------------------------------------------------------ going over it once more
def rework(c, v, angle=0., w=46., long=5., amount=.5, jitter=6., dry=.55, seed=0, spread=14., a=.9, clean=False, far=.6):
    """Goes over a painted part once more: pulls of the brush that take their colour from what is there. It knits shapes together and takes the ruler out of them.
    amount: how densely. angle: a number, or a function (x, y) -> degrees. clean: do not cross the edge of the shape. Only on a board (inside a @painted layer)."""
    if not isinstance(c, sk.Canvas):
        return
    p = v if isinstance(v, sk.Path) else path(v)
    b, m = p.getBounds(), c.getTotalMatrix()
    a_ = c.getSurface().makeImageSnapshot().toarray(colorType=RGBA) if c.getSurface() else c.toarray(colorType=RGBA)
    small = cv2.GaussianBlur(a_, (0, 0), max(.8, w * K[0] * .10))
    step = w * .95 / max(amount, .05) ** .5
    nx, ny = max(1, int(b.width() / (step * 1.9))), max(1, int(b.height() / step))
    order = sorted(range(nx * ny), key=lambda i: rnd(seed, i, 11))
    c.save()
    if clean:
        c.clipPath(p, True)
    for i in order:
        x = b.left() + b.width() * (i % nx + rnd(seed, i, 1)) / nx
        y = b.top() + b.height() * (i // nx + rnd(seed, i, 2)) / ny
        if not p.contains(x, y):
            continue
        q = m.mapXY(x + w * far * (rnd(seed, i, 3) - .5), y + w * far * (rnd(seed, i, 4) - .5))
        px, py = int(q.x()), int(q.y())
        if not (0 <= px < a_.shape[1] and 0 <= py < a_.shape[0]) or small[py, px, 3] < 250:
            continue
        an = math.radians((angle(x, y) if callable(angle) else angle) + spread * (2 * rnd(seed, i, 5) - 1))
        L = w * long * (.5 + rnd(seed, i, 6)) / 2
        dx, dy, s = math.cos(an) * L, math.sin(an) * L, L * .10 * (2 * rnd(seed, i, 7) - 1)
        stroke(c, [(x - dx, y - dy), (x - dy / L * s, y + dx / L * s), (x + dx, y + dy)], w * (.55 + .8 * rnd(seed, i, 8)), drift(hex6(small[py, px, :3]), seed + i * .7, jitter), dry * (.6 + .7 * rnd(seed, i, 9)), seed + i, a, hairs=.3)
    c.restore()


def hole(c, v, seed=0, edge=.8):
    """Cuts a hole into the layer that is being painted: a door, a window through which one sees the layers behind it."""
    flat(c, v, "000000", seed=seed, edge=edge, rim=0, mode=sk.BlendMode.kDstOut)


def wonky(v, n=6., seed=0, lean=0.):
    """A shape as a hand draws it: every point is a little off, and the whole leans (degrees)."""
    v = shape(v)
    q = v.p + n * np.array([[2 * rnd(seed, i, 1) - 1, 2 * rnd(seed, i, 2) - 1] for i in range(len(v.p))])
    if lean:
        m = q.mean(0)
        q = q + np.stack([-(q[:, 1] - m[1]) * math.tan(math.radians(lean)), 0 * q[:, 0]], 1)
    return Shape(q, v.corner, v.closed)


def quad(*p):
    """Four corners, or more: x0, y0, x1, y1, ... Every one a real corner."""
    q = np.array(p, float).reshape(-1, 2)
    return Shape(q, [1] * len(q), True)


def plane(corners, w=1., h=1.):
    """A surface seen in perspective. corners: upper left, upper right, lower right, lower left in the picture. Gives a function: points on the surface (0,0 upper left to w,h
    lower right), as a shape or as x, y, become the same in the picture. So a door on a slanting wall gets its slant by itself:   on = plane(quad(...), 28, 9);  flat(c, on("3,2! 9,2! 9,9! 3,9! z"), ...)"""
    m = cv2.getPerspectiveTransform(np.array([(0, 0), (w, 0), (w, h), (0, h)], "f4"), shape(corners).p.astype("f4"))

    def on(v, y=None):
        if y is not None:
            q = m @ np.array((v, y, 1.))
            return np.array((q[0] / q[2], q[1] / q[2]))
        v = shape(v)
        q = np.c_[v.line() if len(v.p) > 2 and not v.corner.all() else v.p, np.ones(len(v.line() if len(v.p) > 2 and not v.corner.all() else v.p))] @ m.T
        q = q[:, :2] / q[:, 2:]
        return Shape(q[:-1] if v.closed and np.allclose(q[0], q[-1]) else q, None if len(q) != len(v.p) else v.corner, v.closed)
    return on


# ------------------------------------------------------------------ sky
def sky(c, colours, y0=0., y1=1000., x0=-60., x1=3900., w=150., seed=1, tilt=-2., dry=.4, wave=30.):
    """The sky from top to bottom in broad pulls of a big brush. The colours meet in the hairs, not in a gradient."""
    cols, n = [rgb(q) for q in colours], len(colours) - 1
    flat(c, box(x0, y0 - w, x1 - x0, (y1 - y0) * .55 + w), colours[0], to=colours[n // 2], way=90, steps=n, seed=seed, edge=0, rim=0)
    flat(c, box(x0, y0 + (y1 - y0) * .5, x1 - x0, (y1 - y0) * .5 + w * .5), colours[n // 2], to=colours[-1], way=90, steps=n, seed=seed + 1, edge=0, rim=0)
    y, i = y0 - w * .4, 0
    while y < y1 + w * .3:
        x = x0 - 500 * rnd(seed, i, 1)
        while x < x1:
            L = 500 + 1300 * rnd(seed, i, 2)
            t = clip((y - y0) / (y1 - y0) + .075 * (2 * rnd(seed, i, 3) - 1)) * n
            j = min(int(t), n - 1)
            col = cols[j] + (cols[j + 1] - cols[j]) * _step(t - j, .1, .9)
            s, yy = wave * (2 * rnd(seed, i, 4) - 1), y + w * .5 * (rnd(seed, i, 5) - .5)
            d = math.tan(math.radians(tilt + 2.5 * (2 * rnd(seed, i, 6) - 1))) * L
            stroke(c, [(x, yy - d / 2), (x + L * .35, yy - d * .15 + s), (x + L * .7, yy + d * .2 + s * .6), (x + L, yy + d / 2)], w * (.6 + .8 * rnd(seed, i, 7)), drift(hex6(col), seed + i, 4), dry * (.5 + rnd(seed, i, 8)), seed + i, .92, hairs=.35)
            x += L * (.55 + .5 * rnd(seed, i, 9))
            i += 1
        y += w * .46


def cloud(c, x, y, w, h, lit="ffd9a0", dark="c98a92", seed=0, a=.95, n=3):
    """An evening cloud round (x, y): long, with a flat belly that catches the low light, and dry ends. n: how many banks lie over one another."""
    for i in range(n):
        u = (i - (n - 1) / 2) / max(n, 2)
        W, H = w * (.95 - .22 * i) * (.8 + .4 * rnd(seed, i, 1)), h * (.75 - .1 * i) * (.8 + .4 * rnd(seed, i, 2))
        X, Y = x + w * .34 * (2 * rnd(seed, i, 3) - 1), y + h * .75 * u
        k = 7
        up = [(X - W / 2 + W * (j + .7 * (rnd(seed, i, j, 4) - .5)) / k, Y - H * math.sin(math.pi * (j + .25) / (k + .5)) ** .8 * (.45 + .6 * rnd(seed, i, j, 5))) for j in range(k + 1)]
        low = [(X + W * .5, Y + H * .10), (X + W * .18, Y + H * (.16 + .1 * rnd(seed, i, 6))), (X - W * .2, Y + H * (.10 + .12 * rnd(seed, i, 7))), (X - W * .52, Y + H * .08)]
        v = Shape(up + low, None, True)
        flat(c, v, dark if i < n - 1 or n == 1 else mix(dark, lit, .3), to=mix(dark, lit, .55), way=90, steps=3, seed=seed * 5 + i, angle=-2 + 4 * rnd(seed, i, 8), edge=3, dry=min(W * .24, 190), out=(0, 180), rim=0, a=a)
        for j in range(2 + int(W / 260)):                      # the light from below, in a few long pulls
            q, L = X + W * (.72 * rnd(seed, i, j, 9) - .36), W * (.16 + .3 * rnd(seed, i, j, 10))
            yy = Y + H * (.10 - .16 * rnd(seed, i, j, 11))
            stroke(c, [(q - L / 2, yy + H * .02), (q, yy - H * .05), (q + L / 2, yy + H * .03)], H * (.13 + .16 * rnd(seed, i, j, 12)), drift(lit, seed + j, 6), .55 + .4 * rnd(seed, i, j, 13), seed + 7 * i + j, a, (.12, .4), .2)


# ------------------------------------------------------------------ things that grow
@functools.lru_cache(16)
def _sponge(kind):
    n, r = 192, np.random.default_rng(70 + kind)
    grow = lambda k: cv2.resize(r.normal(0, 1, (k, k)).astype("f4"), (n, n), interpolation=cv2.INTER_CUBIC)
    X, Y = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    d = np.hypot(X, Y)
    q = _step(.78 + .22 * grow(6) + .16 * grow(14) + .16 * grow(34) - d - .35 * (grow(26) > 1.1), 0, .08)
    return sk.Image.fromarray(np.ascontiguousarray((np.clip(q, 0, 1) * (d < .99) * 255).astype("u1")), colorType=A8).withDefaultMipmaps()


def dab(c, x, y, r, colour, seed=0, flatness=.8, a=1., turn=None):
    """One print of a sponge."""
    if not isinstance(c, sk.Canvas):
        return _apart(c, [(x, y)], r * 1.1, lambda k: dab(k, x, y, r, colour, seed, flatness, a, turn))
    c.save()
    c.translate(x, y)
    c.rotate(360 * rnd(seed, 1) if turn is None else turn)
    c.scale(r / 96, r / 96 * flatness)
    q = sk.Paint(AntiAlias=True, Color=int(hexa(colour), 16) | round(clip(a) * 255) << 24, Shader=_sponge(int(rnd(seed, 2) * 6)).makeShader(sk.TileMode.kDecal, sk.TileMode.kDecal, SOFT, sk.Matrix.Translate(-96, -96)))
    c.drawRect(sk.Rect.MakeLTRB(-96, -96, 96, 96), q)
    c.restore()


def foliage(c, v, dark="35504a", mid="5f7a4c", lit="c9b45e", size=44., seed=0, amount=1., sun=(-.6, -.8), a=1.):
    """A bush or a crown: a dark mass whose edge is dabbed with a sponge, middle tones in clumps, light only on the side of the sun."""
    p = v if isinstance(v, sk.Path) else path(v)
    flat(c, p, dark, seed=seed, edge=min(7., size / 7), rim=0, brush=.2)
    ring = _along(p, size * .55)
    for i, (x, y) in enumerate(ring):
        dab(c, x + size * .5 * (rnd(seed, i, 1) - .5), y + size * .5 * (rnd(seed, i, 2) - .5), size * (.35 + .45 * rnd(seed, i, 3)), drift(dark, seed + i, 6), seed + i, a=a)
    b = p.getBounds()
    W, H = b.width(), b.height()
    clumps = max(3, int(W * H / (size * size * 15)))
    for part, col, many, r in ((0, mid, 17, .50), (1, lit, 11, .30)):
        for j in range(clumps):
            x, y = b.left() + W * rnd(seed, j, 21), b.top() + H * rnd(seed, j, 22)
            if part and rnd(seed, j, 23) + .75 * ((x - b.centerX()) / W * sun[0] + (y - b.centerY()) / H * sun[1]) < .42:
                continue
            for i in range(int(many * amount)):
                q = 6.283 * rnd(seed, j, i, part)
                far = size * 2.1 * rnd(seed, j, i, 4) ** .6
                px, py = x + far * math.cos(q) * 1.25 + sun[0] * size * (.7 * part), y + far * math.sin(q) * .75 + sun[1] * size * (.9 * part)
                if p.contains(px, py + size * .2):
                    dab(c, px, py, size * r * (.45 + .8 * rnd(seed, j, i, 5)), drift(col, seed + 9 * j + i, 9), seed + 100 * part + 10 * j + i, a=a * .95)


def _along(p, step):
    """Points along the outline of a path."""
    out, m = [], sk.PathMeasure(p, True)
    while True:
        L = m.getLength()
        for i in range(int(L / step)):
            q = m.getPosTan(i * step)
            if q:
                out.append((q[0].x(), q[0].y()))
        if not m.nextContour():
            return out


def blades(c, x0, x1, y, h=70., colour="4d5a43", lit="b9a65a", n=40, seed=0, lean=0., w=None):
    """Grass and weeds on a line of ground: no two the same, in tufts, never a comb."""
    for i in range(n):
        tuft = x0 + (x1 - x0) * rnd(seed, i // 5, 1)
        x = tuft + (x1 - x0) * .03 * (rnd(seed, i, 2) - .5) * 2 + h * .5 * (rnd(seed, i, 3) - .5)
        H = h * (.35 + .9 * rnd(seed, i, 4)) * (.6 + .7 * rnd(seed, i // 5, 5))
        s = H * (.55 * (rnd(seed, i, 6) - .5) + lean + .5 * (x - tuft) / h)
        yy = y(x) if callable(y) else y
        stroke(c, [(x, yy + h * .06), (x + s * .25, yy - H * .55), (x + s, yy - H)], w or max(3., h * .075) * (.6 + .8 * rnd(seed, i, 7)), drift(lit if rnd(seed, i, 8) < .28 else colour, seed + i, 9), .25, seed + i, 1, (.05, .75), .3)


def tuft(c, x, y, h=120., dark="33504a", mid="4f6b55", lit="a9a25e", n=13, seed=0, lean=0., wide=.5):
    """One tuft of weeds on (x, y): the blades come out of one foot, the outer ones bend over, some are broken. Better than blades() where one sees them from near."""
    for i in range(3):
        dab(c, x + h * .16 * (rnd(seed, i, 1) - .5) * 2, y - h * .02, h * (.14 + .08 * rnd(seed, i, 2)), dark, seed + i, .45)
    order = sorted(range(n), key=lambda i: rnd(seed, i, 3))
    for j, i in enumerate(order):
        u = 2 * (i + rnd(seed, i, 4)) / n - 1
        H = h * (.45 + .65 * rnd(seed, i, 5)) * (1 - .35 * u * u)
        s = H * (wide * u * 1.25 + lean + .16 * (rnd(seed, i, 6) - .5))
        a, b, e = (x + h * .11 * u, y + h * .03), (x + h * .11 * u + s * .30, y - H * .62), (x + s, y - H * (1 - .30 * abs(u)))
        q = [a, b, e] if rnd(seed, i, 7) < .8 else [a, b, (b[0] + s * .9, b[1] + H * .06)]
        stroke(c, Shape(q, [0, 0 if len(q) == 3 and rnd(seed, i, 7) < .8 else 1, 0]), h * (.045 + .04 * rnd(seed, i, 8)), drift(dark if j < n * .4 else lit if rnd(seed, i, 9) < .16 else mid, seed + i, 8), .2, seed + i, 1, (.08, .8), .25)


# ------------------------------------------------------------------ things that were built
def _in_quad(q, u, v):
    """A point of a four-cornered surface: u along the upper edge, v downwards, both 0 to 1. Corners: upper left, upper right, lower right, lower left."""
    a, b, d, e = q
    return (a * (1 - u) + b * u) * (1 - v) + (e * (1 - u) + d * u) * v


def boards(c, q, colour, n=9, seed=0, across=False, dark=None, lit=None, w=5., paint=True, gaps=.3, differ=.5, nails=.3):
    """Planks on a four-cornered surface (upper left, upper right, lower right, lower left). across: they lie. No two are equally wide, some are of another tone, the joints break off."""
    P = shape(q).p
    dark, lit = dark or tone2(colour, -.45), lit or tone2(colour, .3)
    if paint:
        flat(c, q, colour, seed=seed, angle=0 if across else 90)
    t = np.cumsum([.55 + rnd(seed, i, 1) for i in range(n)])
    t = np.r_[0, t / t[-1]]
    spot = (lambda s, r: _in_quad(P, r, s)) if across else (lambda s, r: _in_quad(P, s, r))
    for i in range(n):
        if rnd(seed, i, 2) < differ:
            k = quad(*np.array([spot(t[i], 0), spot(t[i], 1), spot(t[i + 1], 1), spot(t[i + 1], 0)]).ravel())
            flat(c, k, lit if rnd(seed, i, 3) < .45 else dark, seed=seed + i, a=.10 + .22 * rnd(seed, i, 4), rim=0, angle=0 if across else 90)
    for i in range(1, n):
        a, b = spot(t[i], .0 + .04 * rnd(seed, i, 5)), spot(t[i] + .006 * (rnd(seed, i, 6) - .5), 1 - .05 * rnd(seed, i, 7))
        m = (a + b) / 2 + w * .5 * (rnd(seed, i, 8) - .5)
        line(c, [a, m, b], w * (.6 + .7 * rnd(seed, i, 9)), dark, seed + i, gaps=gaps)
        if rnd(seed, i, 10) < .55:                             # the edge of the next board catches the light
            o = np.array((0, w * .9)) if across else np.array((w * .9, 0))
            f, g = .1 + .5 * rnd(seed, i, 11), .2 + .3 * rnd(seed, i, 12)
            line(c, [a + (b - a) * f + o, a + (b - a) * min(1, f + g) + o], w * .55, lit, seed + i + 50, .7, gaps=.5)
        if nails and rnd(seed, i, 13) < nails:
            for r in (.06, .93):
                x, y = spot((t[i] + t[i + 1]) / 2 if i < n else .5, r)
                dab(c, x, y, w * .9, dark, seed + i, 1, .8)


def bricks(c, v, colour="b4573f", size=62., n=5, seed=0, many=(4, 9), lit=None, dark=None, lean=0., a=1.):
    """A few bricks that show through, in n patches inside a shape. Never a whole wall of them."""
    p = v if isinstance(v, sk.Path) else path(v)
    b, dark, lit = p.getBounds(), dark or tone2(colour, -.4), lit or tone2(colour, .35)
    hh, i, done = size * .42, 0, 0
    while done < n and i < 60:
        x, y = b.left() + b.width() * rnd(seed, i, 1), b.top() + b.height() * rnd(seed, i, 2)
        i += 1
        if not p.contains(x, y):
            continue
        done += 1
        for j in range(int(many[0] + (many[1] - many[0]) * rnd(seed, i, 3))):
            row = int(rnd(seed, i, j, 4) * 4) - 2
            col = int(rnd(seed, i, j, 5) * 4) - 2
            px, py = x + (col + .5 * (row % 2)) * size * 1.08, y + row * hh * 1.14
            if not (p.contains(px, py) and p.contains(px + size, py + hh)):
                continue
            f = rnd(seed, i, j, 6)
            with at(c, px, py, 1, lean + 2.4 * (rnd(seed, i, j, 7) - .5)):
                k = wonky(box(0, 0, size * (.86 + .1 * rnd(seed, i, j, 8)), hh * .92), size * .035, seed + j)
                if f < .72:
                    flat(c, k, dark if f < .22 else lit if f < .42 else colour, seed=seed + 13 * i + j, edge=.7, a=a * (.55 + .4 * rnd(seed, i, j, 9)), rim=.2)
                if f > .45:
                    line(c, [k.p[3], k.p[2]], size * .06, dark, seed + j, a * .8)
                    line(c, [k.p[2], k.p[1]], size * .05, dark, seed + j + 9, a * .7)


def speckle(c, v, colour="fff0c8", n=60, r=3., seed=0, a=.8):
    """A flick of the brush: little spots, a few larger ones."""
    p = v if isinstance(v, sk.Path) else path(v)
    b = p.getBounds()
    for i in range(n):
        x, y = b.left() + b.width() * rnd(seed, i, 1), b.top() + b.height() * rnd(seed, i, 2)
        if p.contains(x, y):
            k = r * (.35 + 1.5 * rnd(seed, i, 3) ** 3)
            c.drawPath(path(wonky(ell(x, y, k, k * (.6 + .5 * rnd(seed, i, 4)), 180 * rnd(seed, i, 5)), k * .2, i)), pen.solid(drift(colour, seed + i, 8), a * (.4 + .6 * rnd(seed, i, 6))))


# ------------------------------------------------------------------ palms
def palm(c, x, y, high, w=34., crown=300., seed=0, lean=60., dark="3f4a4c", mid="5c6e52", lit="d6a85a", trunk="6b4a4c", trunk_lit="c98a5c", sway=0., n=11):
    """A palm that stands on (x, y). lean: how far its top is to the right of its foot. sway -1 to 1 bends the leaves for a breath of wind. lit None: far away, without light on it."""
    top = np.array((x + lean, y - high))
    way = Shape([(x, y), (x + lean * .12, y - high * .36), (x + lean * .5, y - high * .72), tuple(top)])
    p = way.line()
    stroke(c, p, w, trunk, .12, seed, 1, (0, .0), .5)
    for i in range(int(high / (w * .9))):                      # rings, only here and there
        if rnd(seed, i, 1) < .5:
            q = p[min(len(p) - 1, int(len(p) * (i + rnd(seed, i, 2)) / (high / (w * .9))))]
            line(c, [q + (-w * .42, -w * .06), q + (0, w * .10), q + (w * .4, -w * .05)], w * .13, tone2(trunk, -.4), seed + i, .8, 0)
    k = p[int(len(p) * .05):int(len(p) * .96)] + (-w * .26, 0)
    line(c, k, w * .24, trunk_lit, seed + 5, .9, .35, .5)
    leaves = []
    for i in range(n):
        q = math.radians(-178 + 176 * (i + .5 + .5 * (rnd(seed, i, 3) - .5)) / n)
        L = crown * (.72 + .42 * rnd(seed, i, 4))
        leaves.append((rnd(seed, i, 5), q, L, i))
    for order, q, L, i in sorted(leaves):
        _frond(c, top, q, L, sway, seed + 31 * i, dark if order < .45 else mid if order < .86 or lit is None else mix(mid, lit, .45), lit if order > .4 and math.cos(q) < .5 else None)
    for i in range(4):                                         # dry leaves that hang
        s = (i - 1.5) * w * .5
        stroke(c, [top + (s * .5, 0), top + (s * 1.4, crown * .13), top + (s * 1.5 + 6 * sway, crown * (.22 + .16 * rnd(seed, i, 9)))], w * .36, mix(trunk, trunk_lit, .35 * rnd(seed, i, 8)), .4, seed + i, 1, (0, .7))


def _frond(c, o, q, L, sway, seed, colour, lit):
    """One leaf of a palm: a rib that rises and falls over, and blades that hang from it, uneven and torn."""
    d, fall = np.array((math.cos(q), math.sin(q))), .55 + .35 * abs(math.cos(q))
    t = np.linspace(0, 1, 9)
    rib = np.stack([o[0] + L * (d[0] * t + .10 * sway * t * t), o[1] + L * (d[1] * t * (1 - .35 * t) + fall * t * t * t * .9 + .05 * sway * t * t)], 1)
    side = np.gradient(rib, axis=0)
    side /= np.hypot(*side.T)[:, None] + 1e-9
    n = int(clip(L / 13, 9, 30))
    for i in range(n):
        u = (i + .7) / (n + .5)
        a = np.array([np.interp(u, t, rib[:, 0]), np.interp(u, t, rib[:, 1])])
        s = np.array([np.interp(u, t, side[:, 0]), np.interp(u, t, side[:, 1])])
        for hand in (-1, 1):
            if rnd(seed, i, hand + 3) < .10:
                continue
            long = L * (.30 * math.sin(math.pi * min(1, u * .86 + .12)) ** .8 + .05) * (.7 + .5 * rnd(seed, i, hand + 5))
            b = s * .72 + np.array((-s[1], s[0])) * hand * (.75 - .35 * u) + np.array((.12 * sway, .42))
            e = a + b / np.hypot(*b) * long
            stroke(c, [a, (a + e) / 2 + (0, -long * .07), e + (0, long * .10)], max(2.5, L * .024) * (.7 + .6 * rnd(seed, i, hand + 7)), drift(colour, seed + i, 7), .2, seed + 2 * i + hand, 1, (.05, .8), 0)
    line(c, rib, max(2.5, L * .014), mix(colour, lit or "2f3040", .5), seed, .9, .2)
    if lit:
        k = int(n * .7)
        for i in range(k):
            u = (i + .5 + rnd(seed, i, 21)) / (n + 1)
            a = np.array([np.interp(u, t, rib[:, 0]), np.interp(u, t, rib[:, 1])])
            if rnd(seed, i, 22) < .55:
                long = L * .14 * (.5 + .8 * rnd(seed, i, 23))
                stroke(c, [a, a + (long * .5 * d[0] - 2, -long * .02), a + (long * d[0], long * .32)], max(2., L * .014), lit, .4, seed + i, .85, (.1, .7), 0)


# ------------------------------------------------------------------ the sheet of toon.py
def show(out, cells, W=660, H=470):
    """A sheet of small paintings, three beside each other: cells = [(name, draw(c)), ...]. Also for a place of your own that you try out in pieces."""
    from night.drawing import font
    letters = font(20)

    def cell(name, f):
        def draw(c):
            flat(c, box(-40, -40, W + 80, H + 80), "4f6d72", seed=3, edge=0)
            f(c)
            c.drawString(name, 12, 26, letters, sk.Paint(AntiAlias=True, Color=0xffffffff))
        return board(draw, W, H, 1)[..., :3]
    done = [cell(*q) for q in [*cells, *[("", lambda c: None)] * (-len(cells) % 3)]]
    im = pen.develop(np.concatenate([np.concatenate(done[i:i + 3], 1) for i in range(0, len(done), 3)], 0))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(out), im[..., ::-1]):
        raise ValueError(f"{out} cannot be written. A name like sheet.png or sheet.jpg is needed")
    print(out, im.shape[1], "x", im.shape[0])


def demo(out):
    """Every tool once."""
    H = 470

    def flats(c):
        flat(c, "40,60! 300,48! 312,250! 52,262! z", "c8744f", seed=1)
        flat(c, "340,60! 600,70! 590,250! 350,240! z", "e9a65e", to="7d4a63", way=90, seed=2)
        flat(c, "40,300! 300,290! 310,440! 50,430! z", "e3b56a", seed=3, dry=60, out=0)
        flat(c, "340,300! 600,290! 590,440! 330,430! z", "8a5570", seed=4, dry=40)

    def pulls(c):
        for i, d in enumerate((0, .2, .4, .6, .8, 1)):
            stroke(c, [(40, 60 + i * 62), (250, 40 + i * 62), (600, 70 + i * 62)], 46, "e8b36a", d, i)
        stroke(c, "60,440 200,410 330,450 560,425", 12, "f4d69a", .3, 9)
        line(c, "60,460 600,452", 5, "2c2a3c", 4)

    def thin(c):
        drybrush(c, box(30, 40, 270, 180), "f0c27a", 0, .45, 1)
        drybrush(c, box(340, 40, 270, 180), "f0c27a", 78, .35, 2)
        scumble(c, box(30, 260, 270, 180), "e88f6a", .5, 3)
        scumble(c, box(340, 260, 270, 180), "2b2140", .6, 4, .8)

    def lights(c):
        flat(c, box(-20, -20, 720, 330), "6b5572", seed=4, edge=0)
        flat(c, box(-20, 300, 720, 200), "4b4560", seed=5, edge=0)
        light(c, "250,310! 330,310! 560,480! 120,480! z", "ffcf7e", .85, 6, out=0, dry=50)
        light(c, "60,310! 200,60! 330,60! 240,310! z", "e9a878", .7, 7, out=180, dry=60)
        shade(c, "360,60! 620,40! 640,310! 420,310! z", "4c3f74", .8, 8)
        halo(c, 520, 120, 130, "ffbf62", .6, seed=3)
        flat(c, ell(520, 120, 16), "fff0c0", seed=2)

    def skies(c):
        sky(c, ["5f7f92", "a08aa0", "e59a7c", "f6b96c", "ffd68a"], 0, 470, -30, 690, w=70, seed=4)
        cloud(c, 380, 200, 460, 70, "ffdca0", "c07f8c", 5)

    def green(c):
        foliage(c, "40,430 30,300 120,210 240,250 330,200 400,320 390,440 z", seed=2)
        blades(c, 430, 540, 430, 120, seed=3)
        for i, (x, h) in enumerate(((566, 90), (606, 170), (640, 60))):
            tuft(c, x, 436, h, "24504a", "4f8a63", "e8c987", 13, 5 + i, .08 * (i - 1))

    def palms(c):
        sky(c, ["7f8fa0", "e59a7c", "ffd68a"], 0, 470, -30, 690, w=70, seed=6)
        palm(c, 250, 480, 300, 26, 210, 3, 50)
        palm(c, 520, 480, 200, 17, 130, 8, -30, n=9)

    def built(c):
        boards(c, quad(40, 40, 300, 52, 292, 430, 50, 440), "3f6f6c", 8, 2)
        boards(c, quad(340, 50, 610, 40, 600, 230, 350, 240), "a5693f", 6, 3, across=True)
        flat(c, box(340, 270, 270, 170), "b06a50", seed=9)
        bricks(c, box(340, 270, 270, 170), "b4573f", 44, 4, 5)

    def again(c):
        for q in (0, 1):
            with at(c, 320 * q, 0):
                flat(c, box(20, 40, 280, 390), "d98a5e", seed=1, edge=0)
                flat(c, "160,40! 300,40! 300,430! 90,430! z", "5d4a6c", seed=2, edge=.3)
                flat(c, ell(150, 200, 60), "f3cf8c", seed=3)
        rework(c, box(345, 45, 270, 380), 70, 30, seed=3, amount=.7)
        speckle(c, box(20, 40, 280, 390), "fff0c8", 60, 3, 4)

    C = paints(dict(olive="7f7b45", wood="a5713c", rail="3d3427", cup="ddd2b2"))

    def room(c):
        flat(c, box(-30, -30, 720, 300), C("wood"), seed=2, edge=0)
        flat(c, box(-30, 262, 720, 250), C("olive"), seed=3, edge=0)
        flat(c, wonky(box(-30, 250, 720, 20), 3), C("rail"), seed=4)

    def cup(c):
        flat(c, "0,-70! 62,-74! 54,0! 8,2! z", C("cup"), seed=5)
        flat(c, "40,-72! 62,-74! 54,0! 34,0! z", C("cup", -.4), seed=6, rim=0)

    def lamps(c):
        room(c)
        lamplight(c, "300,480! 330,150 420,60 520,60 600,160 640,480! z", room, 2, seed=7)
        for x, n in ((60, 0), (190, 1), (440, 2)):
            with at(c, x, 400), level(n):
                cup(c)

    def out_goes(c):
        def bright(c):
            with level(2):
                room(c)
        for i, much in enumerate((0, .5, 1)):
            with at(c, 220 * i, 0):
                c.save()
                c.clipRect(sk.Rect.MakeWH(212, H))
                dim(c, much, bright, dark=room)
                with at(c, 70, 400), level(2):
                    dim(c, much, cup)
                c.restore()

    def nights(c):
        with level(1.6):
            room(c)
            with at(c, 90, 400):
                cup(c)
        flat(c, box(400, 60, 180, 150), "9fb4b0", seed=8)
        dim(c, 1, coats=NIGHT, stays=[box(400, 60, 180, 150)])

    show(out, [("flat    to=   dry= out=0   dry=", flats), ("stroke dry 0 .. 1, thin, line", pulls), ("drybrush, scumble", thin), ("light out=, shade, halo", lights), ("sky, cloud", skies),
             ("foliage, blades, tuft", green), ("palm", palms), ("boards, bricks", built), ("before | rework, speckle", again), ("lamplight, a cup in level 0 | 1 | 2", lamps),
             ("dim 0 | .5 | 1", out_goes), ("dim coats=NIGHT, stays=", nights)])
