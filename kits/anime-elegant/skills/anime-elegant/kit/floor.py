"""floor.py: whoever stands on a floor touches it. Blind judges found every company floating, and the kit had a program for it that three drawings called. So nobody calls it any more: figures.py lays it under everybody it draws, posed.py of the film machine under
everybody else, all of them before the first person is painted, or the shadow of one would lie across the feet of another.

    stands(c, b, gown)      a small dark contact under the hem or under each sole, and a soft shape away from the lamp or the sun of the shot. Nothing for somebody who sits, kneels, leaps, or stands on a stair
    under_the_sky()         inside of this everybody throws his own outline on the ground, laid flat towards us, as a low sun does it: open ground, not a room (posed.SHOTS: open=True). An oval there was named as a missing shadow by every judge
    lay(c, outline, x, y)   the same for a drawing that is made line by line, an animal for example: its outline as a path, and the point where it stands

Both lie in points of the frame. The floor is not turned over with somebody who looks to the right: b.at undoes what `mirrored` does."""
import contextlib, math
import numpy as np, skia, cv2
import pen
from pen import paint
NEAR, LEVEL = .055, .20                                              # a sole or an ankle that is higher over the floor than this, in metres, does not touch it
DARK, SOFT = '#0a0810', '#120e18'
SKY = [None]                                                         # the way of the sun, while the ground is open: to the right, away from us, up
LOW = (.55, -1., -1.15)                                              # it stands behind the people and rather low: the outline comes towards us, a little shorter than they are


@contextlib.contextmanager
def under_the_sky(ray=LOW):
    SKY[0] = np.array(ray, float)
    try: yield
    finally: SKY[0] = None


def painted():
    """Is this a drawing in paint, or one in names, in which the gate reads what is skin and what is cloth (labels.py)? There a shadow is nothing"""
    import parts; return parts.Pal.__name__ == 'Pal'


def _soft(colour, a, r): p = paint(colour, a); p.setAntiAlias(True); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, max(.6, r))); return p
def _ring(m, r, z=None, n=20): a = np.linspace(0, 2 * np.pi, n, endpoint=False); return np.stack([m[0] + r * np.cos(a), m[1] + r * np.sin(a), np.full(n, m[2] if z is None else z)], 1)
def _hull(b, P): return skia.Path().addPoly([skia.Point(*map(float, q)) for q in cv2.convexHull(np.asarray(b.at(np.asarray(P, float)), np.float32))[:, 0]], True)


def touches(b):
    """The sides whose foot is on the floor. () for somebody who sits: his hips are hardly higher than his knees"""
    if min(b.J3[s + ' hip'][2] - b.J3[s + ' knee'][2] for s in ('left', 'right')) < .20: return ()
    return tuple(s for s in ('left', 'right') if b.J3[s + ' ankle'][2] < LEVEL and min(b.T3[f'{s} {p}'][0][2] for p in ('heel', 'toe')) < NEAR)


def away(b):
    """Where the shade falls on the floor: away from the lamp, or from the sun, of this shot"""
    f = (b.J3['left ankle'] + b.J3['right ankle']) / 2; light = b.made[0].get('light') or {}; v = f - np.array(light['lamp'], float) if isinstance(light.get('lamp'), (list, tuple)) else np.array(light.get('sun', (.5, .5, -.7)), float); v = v * (1, 1, 0); l = float(np.linalg.norm(v)); return v / l if l > .05 else np.array([1., 0., 0.])


def outline(b, ray, gown):
    """What the body throws on the floor along this ray, as one shape"""
    fall = lambda P: (lambda P: P + ray * (P[:, 2:] / -ray[2]))(np.asarray(P, float)); S = []; K = [k for k in ('trunk', 'left arm', 'right arm', 'neck', *(() if gown else ('left leg', 'right leg'))) if k in b.R]
    for k in K: P = b.R[k][2][::2]; S += [_hull(b, np.concatenate([fall(p), fall(q)])) for p, q in zip(P, P[1:])]
    h = (b.J3['spine top'] + (b.J3['spine top'] - b.J3['spine middle']) * .62); S.append(_hull(b, np.concatenate([fall(_ring(h + (0, 0, z), r)) for z, r in ((-.10, .07), (0, .105), (.09, .08))])))      # the head
    if gown: f = (b.J3['left ankle'] + b.J3['right ankle']) / 2; m = b.J3['hips middle']; R = [_ring(f, .34, .01), _ring(f * .6 + m * .4, .26, .45), _ring(m, .17)]; S += [_hull(b, np.concatenate([fall(p), fall(q)])) for p, q in zip(R, R[1:])]
    else: S += [_hull(b, np.concatenate([_ring(b.T3[f'{s} heel'][0], .045, 0.), _ring(b.T3[f'{s} toe'][0], .045, 0.), fall(_ring(b.J3[f'{s} ankle'], .05))])) for s in ('left', 'right')]
    o = skia.Path()
    for p in S: o = skia.Op(o, p, skia.PathOp.kUnion_PathOp)
    return o


def stands(c, b, gown=False):
    """Once for each drawing of a body, whoever asks first"""
    if getattr(b, 'stood', False) or not (on := touches(b)): return
    b.stood = True
    if not painted(): return
    A = (b.J3['left ankle'] + b.J3['right ankle']) / 2 * (1, 1, 0); r = .012 * b.m1
    if SKY[0] is not None: c.drawPath(outline(b, SKY[0], gown), _soft(SOFT, .52, .35 * r))
    else:
        d = away(b); q = np.array([-d[1], d[0], 0.]); e = lambda m, a, w: _hull(b, [m + d * a * math.cos(t) + q * w * math.sin(t) for t in np.linspace(0, 6.283, 36, endpoint=False)]); L, W = (.62, .22) if gown else (.54, .15)
        for m, a, w, al in ((A + d * L * .62, L, W, .20), (A + d * L * .40, L * .72, W * .9, .30)): c.drawPath(e(m, a, w), _soft(SOFT, al, r))
    if gown: c.drawPath(_hull(b, _ring(A, .335, .0)), _soft(DARK, .55, r)); return
    for s in on: c.drawPath(_hull(b, np.concatenate([_ring(b.T3[f'{s} {p}'][0], .050, 0.) for p in ('heel', 'toe')])), _soft(DARK, .55, .5 * r))


def lay(c, shape, x, y, flat=.42, slant=.55, dark=.5):
    """An outline as its own shadow on open ground: turned over at the line on which it stands (y), flat, a little to the side. x: where the feet are"""
    if not painted(): return
    m = skia.Matrix(); m.setAll(1, -slant, slant * y, 0, -flat, y * (1 + flat), 0, 0, 1); q = skia.Path(shape); q.transform(m); c.drawPath(q, _soft(SOFT, dark, 1.2))
