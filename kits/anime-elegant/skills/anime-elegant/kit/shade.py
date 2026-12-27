"""shade.py: the light of a shot as one designed shape. Finished series light a room with one hard edge: a window frame throws it over the wall and, a little lower and broken, over the people. It belongs to the
shot, not to the person: whoever moves, moves through it. (Blind, neutral room, this edge and a closer camera together: decisions.md, the second largest step of all.)

A light:  dict(edge=((x, y), (x, y)))   below this line lies the shade. Points of the picture, 1920 x 1080; it may start and end outside
          lift=150      how much higher the same edge runs on the wall, which stands farther away
          step=(-260, -70, 46)   where the edge breaks on the people: how far left of its middle, how far up, how far down after the break. None: straight
          corner='left' | 'right' | None   a dark upper corner on the wall
          bars=[(offset, thickness), ...]  further stripes of shade above the edge (window bars)
          wall=[polygon, ...], people=[polygon, ...]   any other shape of shade, instead of the edge or beside it
          tone=SHADE    what is left of red, green and blue in it"""
import contextlib
import cv2, numpy as np, skia
from parts import new

SHADE = (.60, .55, .62) if new('tone') else (.60, .55, .70)
SOFT = (.74, .69, .74)


def _shapes(L, wall):
    """The shade of this light as polygons: on the wall, or on the people."""
    out = [list(q) for q in L.get('wall' if wall else 'people', ())]
    if not L.get('edge'): return out
    (x0, y0), (x1, y1) = L['edge']
    dy = -L.get('lift', 150) if wall else 0
    f = lambda x: y0 + (y1 - y0) / max(1, x1 - x0) * (x - x0) + dy
    a = [(-60, f(-60)), (1980, f(1980))]
    st = L.get('step', (-260, -70, 46))
    if st and not wall:
        xm = 960 + st[0]
        a = [a[0], (xm, f(xm) + st[1]), (xm + 240, f(xm + 240) + st[2]), a[1]]
    out.append(a + [(1980, 1300), (-60, 1300)])
    for o, t in L.get('bars', ()): out.append([(-60, f(-60) - o - t), (1980, f(1980) - o - t), (1980, f(1980) - o), (-60, f(-60) - o)])
    if wall and L.get('corner', 'left') == 'left': out.append([(-40, -40), (520, -40), (-40, 300)])
    if wall and L.get('corner') == 'right': out.append([(1960, -40), (1400, -40), (1960, 300)])
    return out


def forms(bodies):
    """The people as simple solids, from the farthest to the nearest, in points of the picture: (polygon, half its thickness, how much lower the edge lies there, how round it is)."""
    out = []
    for b in bodies:
        fl = (lambda q: np.stack([1920 - q[:, 0], q[:, 1]], 1)) if b.mirror else (lambda q: q)

        def limb(kind, T, off, base, k):
            try: E = [b.ends(kind, t, off) for t in T]
            except Exception: return
            A, B = fl(np.array([e[0] for e in E], float)), fl(np.array([e[1] for e in E], float))
            out.append((np.concatenate([A, B[::-1]]), float(np.median(np.hypot(*(A - B).T))) / 2, base, k))
        limb('neck', (0, .5, 1.), 0, -30, .34)
        limb('trunk', (.2, .35, .5, .6, .7, .8, .9, 1.), .015, 0, .30)
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        out.append((fl(np.array([b.H(20 + 118 * np.cos(v), 6 + 132 * np.sin(v)) for v in a], float)), 118 * b.u, -34, .42))
        for s in sorted(('left', 'right'), key=lambda s: -b.far(b.J3[s + ' elbow'])): limb(s + ' arm', (0, .3, .6, 1., 1.5, 2.), .03, 20, .42)
    return out


def _on(F, x, y):
    """How much lower the edge lies at this point."""
    for K, half, base, k in reversed(F):
        P, Q = K, np.roll(K, -1, 0)
        m = (P[:, 1] <= y) != (Q[:, 1] <= y)
        if not m.any(): continue
        X = np.sort(P[m, 0] + (y - P[m, 1]) / (Q[m, 1] - P[m, 1]) * (Q[m, 0] - P[m, 0]))
        for a, z in zip(X[::2], X[1::2]):
            if a <= x <= z:
                u = (x - (a + z) / 2) / max(1, (z - a) / 2)
                return base + k * min((z - a) / 2, half * 1.3) * max(0, 1 - u * u) ** .5
    return 0.


def bent(L, F):
    """The edge as it runs over these forms: a list of points."""
    (x0, y0), (x1, y1) = L['edge']
    f = lambda x: y0 + (y1 - y0) / max(1, x1 - x0) * (x - x0)
    X = np.arange(-60, 1986, 6)
    O = np.array([_on(F, x, f(x) + _on(F, x, f(x))) for x in X])
    # at the rim of a form the two steps above can fall on the head for one column and on the neck for the next: spikes under the chin. No drawn edge does that: what is narrower than 60 points goes, the rest is rounded
    P = np.pad(O, 5, mode='edge')
    O = np.median(np.lib.stride_tricks.sliding_window_view(P, 11), axis=1)
    g = np.exp(-(np.arange(-5, 6) / 2.2) ** 2 / 2)
    O = np.convolve(np.pad(O, 5, mode='edge'), g / g.sum(), 'valid')
    return [(float(x), float(f(x) + o)) for x, o in zip(X, O)]


def on_wall(im, L):
    """im: picture, floats 0 to 1 or bytes. Returns the picture with the shade on it."""
    if not L or not new('shade'): return im
    h, w = im.shape[:2]
    s = w / 1920
    m = np.zeros((h, w), np.float32)
    for q in _shapes(L, True): cv2.fillPoly(m, [(np.array(q, np.float64) * s).round().astype(np.int32)], 1.)
    m = cv2.GaussianBlur(m, (0, 0), L.get('soft', 5) * s)[..., None]
    t = np.array(L.get('tone', SHADE)[::-1], np.float32)
    out = im.astype(np.float32).copy()
    out[..., :3] *= 1 - m * (1 - t)
    return out.astype(im.dtype) if im.dtype == np.uint8 else out


@contextlib.contextmanager
def on_people(c, L, middle=(960, 540), people=None):
    """Everything drawn inside lies in the light of this shot. middle: which point of the picture is 0,0 of the canvas. people: the posed bodies in the order in which they are drawn; then the edge bends over them."""
    if not L or not new('shade'):
        yield
        return
    c.saveLayer(None, None)
    yield
    p = skia.Path()
    S = _shapes(L, False)
    if people and 'edge' in L and new('form'): S = [bent(L, forms(people)) + [(1980, 1300), (-60, 1300)]] + _shapes(dict(L, edge=None), False)
    for q in S: p.addPoly([skia.Point(float(x - middle[0]), float(y - middle[1])) for x, y in q], True)
    p.setFillType(skia.PathFillType.kWinding)
    c.drawPath(skia.Simplify(p) or p, skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*L.get('tone', SHADE), 1), BlendMode=skia.BlendMode.kModulate))
    c.restore()


def graded(a, chroma=.48, bright=.94):
    """The painted room as finished series photograph it: half as colourful as ours was, a little darker (97 frames: chroma in the middle 13, ours 20; grey areas 41 percent of the picture, ours 12)."""
    if not new('grade'): return a
    u = a.dtype == np.uint8
    q = cv2.cvtColor((a.astype(np.float32) / 255 if u else np.clip(a, 0, 1).astype(np.float32))[..., :3], cv2.COLOR_BGR2Lab)
    q[..., 1:] *= chroma
    q[..., 0] *= bright
    b = np.clip(cv2.cvtColor(q, cv2.COLOR_Lab2BGR), 0, 1)
    if u: b = (b * 255 + .5).astype(np.uint8)
    return b if a.shape[2] == 3 else np.dstack([b, a[..., 3:]])
