"""graphic.py: what takes the place of the room when somebody says something too large for it: C.ground(G('burst'), hold=2). One such ground is here as an example, rays that turn slowly round a face. The rule for all of them: a loud moment
30 seconds apart at least, 10 seconds long at most (STYLE.md). Your own: a function name(t, w=1920, h=1080, colours=(...), seed=1, ...) in a graphic module of the film, named in style.json: "graphic": ["mine"].

t = picture number at 24 a second; the function itself holds a drawing for two or three pictures. Grounds return BGR 0..1 (h, w, 3), things on top premultiplied BGRA (h, w, 4). at=(x, y): where the face is, in units of a picture 1920 x 1080.
Nothing here flashes more than three times a second."""
import functools, math, random
import numpy as np, cv2, skia
from pen import row, line, paint, col
from parts import oval, poly, soft, rgb, blend
W0, H0, AT, TAU = 1920, 1080, (1110, 430), 2 * math.pi
store = functools.lru_cache
def _view(w, h): k = max(w / W0, h / H0); return k, (w - W0 * k) / 2, (h - H0 * k) / 2


class Sheet:
    """Something to draw on, in units of a 1920 x 1080 picture, whatever size it really has."""
    def __init__(self, w, h, colour=None):
        self.a = np.zeros((h, w, 4), np.uint8); self.s = skia.Surface(self.a, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType); self.c = self.s.getCanvas()
        if colour: self.c.clear(col(colour))
        k, x, y = _view(w, h); self.c.translate(x, y); self.c.scale(k, k)
    def rgb(self): return self.a[..., :3].astype(np.float32) * (1 / 255)
    def rgba(self): return self.a.astype(np.float32) * (1 / 255)
def _byte(a): return (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
def _float(a): return a.astype(np.float32) * (1 / 255)


@store(48)
def _noise(h, w, sy, sx, seed):
    """Cloudy noise with spots of sy x sx pixels, mean 0, deviation 1. It wraps at the edges."""
    r = np.random.RandomState(seed); ky, kx = max(1, int(sy / 2.5)), max(1, int(sx / 2.5)); hh, ww = max(4, h // ky), max(4, w // kx); e = 6
    n = np.pad(r.randn(hh, ww).astype(np.float32), 16, mode='wrap'); n = cv2.GaussianBlur(n, (0, 0), sigmaX=max(.3, sx / kx), sigmaY=max(.3, sy / ky))[16 - e:16 + hh + e, 16 - e:16 + ww + e]
    fy, fx = h / hh, w / ww; py, px = int(round(e * fy)), int(round(e * fx)); n = cv2.resize(n, (w + 2 * px, h + 2 * py), interpolation=cv2.INTER_CUBIC)[py:py + h, px:px + w]
    return (n - n.mean()) / (n.std() + 1e-6)


@store(8)
def _grid(w, h, d=2):
    k, x, y = _view(w, h); X = ((np.arange(-(-w // d)) + .5) * d - x) / k; Y = ((np.arange(-(-h // d)) + .5) * d - y) / k
    return [m.astype(np.float32) for m in np.meshgrid(X, Y)]
def _big(f, w, h): return cv2.resize(f, (w, h), interpolation=cv2.INTER_LINEAR)


@store(4)
def _wash(w, h, seed):
    r = random.Random(seed); s = Sheet(w // 2, h // 2, '#808080')
    for i in range(80): x, y = r.uniform(-300, 2100), r.uniform(-60, 1140); a = math.radians(r.gauss(-9, 13)); l = r.uniform(420, 1100); v = int(128 + r.choice([-1, 1]) * r.uniform(5, 15)); b = r.uniform(-60, 60); brush(s.c, np.array([[x + math.cos(a) * l * u - math.sin(a) * b * math.sin(3.14 * u), y + math.sin(a) * l * u + math.cos(a) * b * math.sin(3.14 * u)] for u in np.linspace(0, 1, 12)]), r.uniform(90, 230), '#%02x%02x%02x' % (v, v, v), r.randrange(9), r.uniform(.5, .9), .6)
    f = cv2.GaussianBlur(s.a[..., 0].astype(np.float32) / 128 - 1, (0, 0), 1.6) * .42 + _noise(h // 2, w // 2, 70 * w / W0, 90 * w / W0, seed) * .014; return _big(f, w, h) + _noise(h, w, .8, .8, seed + 3) * .011


@store(6)
def _gouache(w, h, seed=1, k=1.0):
    """Paint on paper: the overlapping washes of a wide brush and the tooth of the paper. A factor round 1."""
    return (1 + _wash(w, h, 1) * k)[..., None]


@store(64)
def _bristle(seed, dry):
    """One stroke of a flat brush that runs dry, as a mask: 640 long, 96 across."""
    L, B = 640, 96; r = np.random.RandomState(900 + seed); u = np.linspace(0, 1, L, dtype=np.float32)[None]; v = np.linspace(-1, 1, B, dtype=np.float32)[:, None]
    def n(sy, sx): q = cv2.GaussianBlur(r.randn(B, L).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy); return q / q.std()
    hair = n(1.1, 400)[:, :1]; hair = hair / hair.std(); load = 1.6 - dry * 2.3 * u ** 1.5; side = n(.5, 9)[:1] * .045
    a = np.clip((u - .012 - .010 * np.abs(hair)) / .006, 0, 1); b = 1 - np.clip((u - .955 + .05 * np.abs(hair)) / .02, 0, 1); body = 1 - np.clip((np.abs(v) - .88 - side) / .05, 0, 1)
    m = np.clip((load + .45 * hair + .5 * n(.8, 42) + .18 * n(.6, 5) - .30) / .28, 0, 1) * a * b * body; return skia.Image.fromarray((m * 255).astype(np.uint8).reshape(B, L, 1).copy(), skia.kAlpha_8_ColorType, skia.kPremul_AlphaType)


def brush(c, P, w, colour, seed=0, dry=.6, alpha=1.0, taper=(.12, .3), thin=.35, turn=False, mode=None):
    """A stroke of a dry brush along any curve: bristles, ragged ends, less and less paint."""
    q = P if isinstance(P, np.ndarray) else line(P, step=16); d = np.gradient(q, axis=0); d = d / np.maximum(1e-6, np.hypot(d[:, 0], d[:, 1]))[:, None]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); s = s / s[-1]
    k = np.minimum(1, thin + (1 - thin) * np.minimum(s / max(1e-3, taper[0]), (1 - s) / max(1e-3, taper[1]))); N = np.stack([-d[:, 1], d[:, 0]], 1) * (w / 2 * k)[:, None]; A, B = q + N, q - N; X = []; T = []
    for i in range(len(q)): x = float((1 - s[i] if turn else s[i]) * 639); X += [skia.Point(float(A[i, 0]), float(A[i, 1])), skia.Point(float(B[i, 0]), float(B[i, 1]))]; T += [skia.Point(x, 0), skia.Point(x, 95)]
    p = skia.Paint(AntiAlias=True, Color=col(colour, alpha), Shader=_bristle(seed % 9, round(dry, 1)).makeShader(skia.TileMode.kClamp, skia.TileMode.kClamp, skia.SamplingOptions(skia.FilterMode.kLinear)))
    if mode: p.setBlendMode(getattr(skia.BlendMode, 'k' + mode))
    c.drawVertices(skia.Vertices(skia.Vertices.kTriangleStrip_VertexMode, X, T), p)


def shapes(c, polys, colour, alpha=None, grow=0):
    """Many cut shapes in one colour. grow: an even coat round them."""
    p = skia.Path()
    for q in polys: p.addPoly([skia.Point(float(x), float(y)) for x, y in q], True)
    k = paint(colour, alpha)
    if grow: k.setStyle(skia.Paint.kStrokeAndFill_Style); k.setStrokeWidth(grow); k.setStrokeJoin(skia.Paint.kMiter_Join); k.setStrokeMiter(3)
    c.drawPath(p, k)


@store(6)
def _polar(w, h, cx, cy, T=4096, R=720, far=1800):
    X, Y = _grid(w, h, 1); return cv2.convertMaps(((np.arctan2(Y - cy, X - cx) / TAU % 1) * T).astype(np.float32), (np.hypot(X - cx, Y - cy) * R / far).astype(np.float32), cv2.CV_16SC2)


def _round(a, w, h, at):
    """A sheet painted as angle x distance (4096 x 720, distance up to 1800) is bent round the point at."""
    a = np.concatenate([a, a[:, :2]], 1); m = _polar(w, h, *at); return cv2.remap(a, m[0], m[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class _Bent:
    """Canvas of angle x distance; every shape is drawn twice where it crosses the seam."""
    def __init__(self, colour=None):
        self.a = np.zeros((720, 4096, 4), np.uint8); self.s = skia.Surface(self.a, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType); self.c = self.s.getCanvas()
        if colour: self.c.clear(col(colour))
    def wedge(self, deg, half, r0, r1, colour, r, kink=.5, point=False, alpha=None):
        """A wedge cut by hand: its edges have two or three kinks. point: it starts in a point."""
        x = deg / 360 * 4096 % 4096; hw = half / 360 * 4096; R = np.linspace(r0, r1, 5) * .4; j = lambda: r.uniform(-kink, kink) / 360 * 4096
        L = [(x - hw * (0 if point and i == 0 else 1) + (j() if i else 0), y) for i, y in enumerate(R)]; M = [(x + hw * (0 if point and i == 0 else 1) + (j() if i else 0), y) for i, y in enumerate(R)]
        for o in (0, 4096 if x < 2048 else -4096): shapes(self.c, [[(a + o, b) for a, b in L + M[::-1]]], colour, alpha)
    def stroke(self, deg, width, r0, r1, colour, seed, dry=.8, inward=False, alpha=1.0, thin=.2):
        x = deg / 360 * 4096 % 4096; a, b = (r1, r0) if inward else (r0, r1); P = np.stack([np.full(14, x), np.linspace(a, b, 14) * .4], 1)
        for o in (0, 4096 if x < 2048 else -4096): brush(self.c, P + [o, 0], width / 360 * 4096, colour, seed, dry, alpha, (.02, .6), thin)


@store(6)
def _burst(i, w, h, colours, seed, at):
    a0, a1, b0, b1 = colours; f = random.Random(seed * 77); r = random.Random(seed * 77 + i + 1); S = _Bent(a0); x = f.uniform(0, 20)      # f: what stays in every drawing, r: what the hand does anew
    for k in range(70): S.stroke(f.uniform(0, 360), f.uniform(1.2, 7), f.uniform(200, 600), 1800, a1 if k % 3 else blend(a0, b0, .22), f.randrange(9), f.uniform(.3, .9), True)
    big = [15, 5, 10, 3, 18, 6, 12, 4, 9, 14, 3.5, 11, 6]; gap = [9, 5, 12, 3, 8, 11, 4, 13, 6, 10, 4, 7, 12]; k = f.randrange(13); x0 = x
    while x < x0 + 356:
        q = big[k % 13] * f.uniform(.85, 1.2); y = x + r.uniform(-.45, .45); p = q * r.uniform(.93, 1.07); S.wedge(y + p / 2, p / 2, 0, 1800, b0, r, .55); e = f.random()
        if e < .75: S.stroke(y + (p if e < .4 else 0), p * .5 + 1.6, 260, 1800, b0, f.randrange(9), 1.0)                      # one side of the cut runs out in bristles
        if q > 9: S.stroke(y + q * f.uniform(.3, .7), q * .28, f.uniform(420, 700) * r.uniform(.8, 1.2), 1800, blend(b0, a0, .30), f.randrange(9), .9, True)
        x += q + gap[k % 13] * f.uniform(.8, 1.25); k += 1
    for k in range(24): S.wedge(r.uniform(0, 360), r.uniform(.10, .36), r.uniform(360, 1100), 1800, (b1, a0, b1)[k % 3], r, .4)      # slivers that shoot outwards
    o = Sheet(w, h); o.a[:] = _round(S.a, w, h, at); c = o.c; c.translate(*at)
    for z, (n, lo, hi, colour) in enumerate(((17, 330, 900, blend(b0, b1, .55)), (15, 250, 600, b1))):                               # the torn star behind the head
        P = []; g = f.uniform(0, TAU)
        for j in range(n): u = g + (j + f.uniform(-.22, .22) + r.uniform(-.05, .05)) / n * TAU; q = (lo + (hi - lo) * f.random() ** 1.5) * f.uniform(1.1, 1.3) * r.uniform(.90, 1.10); e = g + (j + .5 + f.uniform(-.15, .15)) / n * TAU; R = lo * f.uniform(.72, .95) * r.uniform(.97, 1.03); P += [(math.cos(u) * q * 1.18, math.sin(u) * q), (math.cos(e) * R * 1.12, math.sin(e) * R)]
        shapes(c, [P], colour)
    return _byte(o.rgb() * _gouache(w, h, seed, 1.3))


def burst(t, w=W0, h=H0, colours=('#b3121f', '#7d0a1c', '#f0a526', '#fff0bd'), seed=1, at=AT, hold=2):
    """Uneven wedges cut by hand, in two colours, and a torn star behind the head. Four drawings in turn; the wedges stay in their place, so that nothing flashes."""
    return _float(_burst(int(t) // hold % 4, w, h, tuple(colours), seed, tuple(at)))
