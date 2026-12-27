"""whole.py: one skin is one shape, one cloth is one shape.

After the plugin's clean-up pass (clean-up.md, soft_whole.py), rebuilt for our line: hard shadow edge, contour 2.36 and inner line 2.0 at 1080 lines, tapered ends. What the posed body gives as parts (forearm, heel of
the hand, thumb) becomes ONE outline before it is inked: a step or a corner at the joint is drawn out over the length that a real joint needs, and the shadow of the arm runs on into the hand and ends in one point.
A shot has nothing to do for it: wear.bare_arm leaves the last bit of the arm to the hand, handwork, grasp and inked paint it together with the hand (own, at_arm), and an arm that no hand comes to finishes itself (Rest).
For somebody who draws a new part: paint with the points of the drawn line (drawn), unite shadows that touch before you paint them (shade, one_shadow), let a fold begin under the thing it comes from (under, looks_out).
A thing that passes in front with air between is another surface and keeps its whole line (Sides.shape, cast). Switch: BOA_OLD=whole. Check: seamcheck.py."""
import functools, weakref, numpy as np, skia, pen, parts
from pen import polygon, path, paint


def lath(Z, w, stiff):
    """The calmest line that stays near a row of points, as a thin lath bends round pins: one stroke instead of pieces with a dent or a ball where they meet. Z: points at equal distances. w: how firmly each of them holds it. stiff: at 1 cm between the points 150 smooths away whatever is shorter than about 12 cm."""
    Z, w = np.asarray(Z, float), np.asarray(w, float); n = len(Z); D = np.zeros((n - 2, n)); i = np.arange(n - 2); D[i, i], D[i, i + 1], D[i, i + 2] = 1, -2, 1
    return np.linalg.solve(np.diag(w) + stiff * D.T @ D, w[:, None] * Z)


def even(K, step):
    """The same line in points at equal distances, about `step` apart."""
    K = np.asarray(K, float)[:, :2]; s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; u = np.linspace(0, s[-1], max(4, int(round(s[-1] / step)) + 1)); return np.stack([np.interp(u, s, K[:, i]) for i in (0, 1)], 1)


def rings(p, step):
    """Every closed line of a path as evenly spaced points."""
    m, R = skia.PathMeasure(path(p), True), []
    while True:
        L = m.getLength()
        if L > 6 * step: n = max(12, int(L / step)); R.append(np.array([(q.x(), q.y()) for q in (m.getPosTan(L * i / n)[0] for i in range(n))]))
        if not m.nextContour(): return R


def drawn_out(K, w, sigma, closed=True):
    """A row of evenly spaced points, smoothed over sigma points where w is 1, untouched where it is 0."""
    K = np.array(K, float); w = np.asarray(w, float)[:, None] * .5; d = np.empty_like(K)
    for _ in range(int(sigma * sigma)):
        np.add(K[:-2], K[2:], out=d[1:-1]); d[0], d[-1] = K[-1] + K[1], K[-2] + K[0]; d -= 2 * K                       # what np.roll did, a third of the time
        if not closed: d[0] = d[-1] = 0
        K += w * d
    return K


def near(K, at, inner, outer):
    """1 within `inner` of one of the points, 0 beyond `outer`, a soft slope between."""
    d = np.min([np.hypot(*(K - np.asarray(p, float)).T) for p in at], 0); x = np.clip((outer - d) / max(1e-6, outer - inner), 0, 1); return x * x * (3 - 2 * x)


def joint(S, at, s, inner=20, outer=42, sigma=10, keep=()):
    """The shape S with its outline drawn out round the joint: a step between forearm and hand becomes one curve. at: the joint (one point or several); s: the size of a hundredth and a half of a hand (handwork's unit). keep: paths that must stay covered."""
    at = [at] if np.ndim(at) == 1 else at; st = max(.6, .55 * s); out = skia.Path(); out.setFillType(skia.PathFillType.kWinding)
    for K in rings(S, st):
        w = near(K, at, inner * s, outer * s); K = drawn_out(K, w, sigma * s / st) if w.max() > 0 else K; out.addPath(polygon(K))
    out = skia.Simplify(out) or out
    for q in keep: out = pen._op(out, q, skia.PathOp.kUnion_PathOp, lambda a: a)
    return out


def _across(D, a, b, n=60):
    """Which part of the line from a to b lies in one of the paths D: (from, to) as fractions, or None."""
    t = (np.arange(n) + .5) / n; on = np.array([any(q.contains(*map(float, a + (b - a) * v)) for q in D) for v in t])
    return (float(t[on][0] - .5 / n), float(t[on][-1] + .5 / n)) if on.any() else None


def run_out(c, D, A, B, S, s, colour, back=16, far=44):
    """The shadow of the forearm runs on over the joint and ends in one point on the edge of the hand; until now it stopped at the end of the arm. D: its shadows (paths). A, B: the two sides of the forearm up to the joint. S: the whole shape."""
    A, B = (np.asarray(x, float)[:, :2] for x in (A, B)); d = [x if isinstance(x, skia.Path) else path(x) for x in D]
    if not d: return
    i = max(0, len(A) - 1 - int(back * s)); j = max(0, len(B) - 1 - int(back * s)); k0, k1 = _across(d, A[i], B[j]), _across(d, A[-1], B[-1])
    if not k0 or not k1:                                                                                               # nothing to lead on: it ends with the arm
        v = (A[-1] + B[-1]) / 2 - (A[i] + B[j]) / 2; v = v / max(1e-6, float(np.hypot(*v))) * 200 * s; o = (A[-1] - B[-1]) * 3
        c.save(); c.clipPath(S, skia.ClipOp.kIntersect, True); c.clipPath(polygon(np.array([A[-1] + o, B[-1] - o, B[-1] - o - v, A[-1] + o - v])), skia.ClipOp.kIntersect, True); [c.drawPath(x, paint(colour)) for x in d]; c.restore(); return
    on_a = k1[0] < 1 - k1[1]; ax = (A[-1] + B[-1]) / 2 - (A[i] + B[j]) / 2; ax /= max(1e-6, float(np.hypot(*ax))); e, o = (A[-1], B[-1]) if on_a else (B[-1], A[-1]); e0, o0 = (A[i], B[j]) if on_a else (B[j], A[i]); out = e - o; out /= max(1e-6, float(np.hypot(*out)))
    f0, f1 = (k0[1], k1[1]) if on_a else (1 - k0[0], 1 - k1[0]); p0, p1 = e0 + (o0 - e0) * f0, e + (o - e) * f1
    K = max(rings(S, max(1., s)), key=len); y = (K - e) @ ax; x = (K - e) @ out; ok = np.flatnonzero((np.abs(y - far * s) < 3 * s)); tip = K[ok[int(x[ok].argmax())]] if len(ok) else e + ax * far * s
    q = p1 + ax * far * .42 * s; q = q + (tip - q) * .30
    from body import area
    c.save(); c.clipPath(S, skia.ClipOp.kIntersect, True); c.save(); c.clipPath(polygon(np.array([e0 + out * 60 * s, o0 - out * 60 * s, o0 - out * 60 * s - ax * 200 * s, e0 + out * 60 * s - ax * 200 * s])), skia.ClipOp.kIntersect, False); [c.drawPath(x, paint(colour)) for x in d]; c.restore()
    area(c, [(*(p0 - ax * 2.5), 1), (*p0, 0), (*p1, 0), (*q, 0), (*tip, 1), (*(tip + out * 40 * s), 1), (*(e0 + out * 40 * s - ax * 2.5), 1)], colour); c.restore()      # both pieces overlap over the whole width: on the outer side they only touched, a dotted hair of light


def one_shadow(parts, S, r, colour, c, z=1.5, at=None, cm=1.):
    """Several shadow shapes of one surface as one: united, hooks and islands narrower than r left out, notches narrower than r filled, then painted once."""
    import cv2
    L = [q if isinstance(q, skia.Path) else path(q) for q in parts]; bx = path(S).computeTightBounds(); lo = np.array([bx.left() - 3 * r, bx.top() - 3 * r]); w, h = int((bx.width() + 6 * r) * z) + 2, int((bx.height() + 6 * r) * z) + 2
    if not L or w * h > 9e6 or min(w, h) < 4: [c.drawPath(q, paint(colour)) for q in L]; return
    m = skia.Surface(w, h); k = m.getCanvas(); k.scale(z, z); k.translate(*(-float(v) for v in lo)); [k.drawPath(q, skia.Paint(Color=0xFFFFFFFF, AntiAlias=True)) for q in L]; a = m.makeImageSnapshot().toarray()[..., 3]
    m2 = skia.Surface(w, h); k = m2.getCanvas(); k.scale(z, z); k.translate(*(-float(v) for v in lo)); k.drawPath(path(S), skia.Paint(Color=0xFFFFFFFF, AntiAlias=True)); out_ = 255 - m2.makeImageSnapshot().toarray()[..., 3]
    e = lambda k: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(1, int(round(r * k * z))) * 2 + 1,) * 2); a = cv2.morphologyEx(cv2.morphologyEx(a, cv2.MORPH_CLOSE, e(1.)), cv2.MORPH_OPEN, e(.45)); a = cv2.GaussianBlur(a, (0, 0), max(.6, r * z * .30))
    rim = cv2.morphologyEx(np.maximum(a, out_), cv2.MORPH_CLOSE, e(.40)); a = np.maximum(a, np.where(cv2.dilate(a, e(.40)) > 127, rim, 0)).astype(np.uint8)      # no sliver of light between the shadow and the edge of the cloth
    out = skia.Path(); out.setFillType(skia.PathFillType.kEvenOdd)
    for K in cv2.findContours((a > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)[0]:
        if len(K) < 13: continue
        K = K[:, 0].astype(float); K = drawn_out(K, np.ones(len(K)), 2.2)
        if at is not None and len(K) > 60:                                                                             # across the elbow the edge is one sweep, not the corner where two strips meet
            K = K[::3]; q = K / z + lo; free_ = cv2.distanceTransform((out_ < 128).astype(np.uint8), cv2.DIST_L2, 3); y, x = (np.clip(np.round(K[:, i]).astype(int), 0, free_.shape[1 - i] - 1) for i in (1, 0)); K = drawn_out(K, near(q, [at], 5 * cm, 10 * cm) * np.clip(free_[y, x] / (1.2 * cm * z), 0, 1), max(1., .8 * cm * z / 3))
        out.addPath(polygon(K / z + lo))
    c.save(); c.clipPath(path(S), skia.ClipOp.kIntersect, True); c.drawPath(out, paint(colour)); c.restore()


def under(p, way, cm, sleeve, coat):
    """Where a fold begins that comes out from under a sleeve: from p on along `way` until the point lies 1 cm under the sleeve or outside the coat. A fold that began on open cloth had a blunt dark end there."""
    p, way = np.asarray(p, float), np.asarray(way, float); inside = lambda s, q: s.contains(float(q[0]), float(q[1]))
    for k in np.arange(0, 14, .5):
        q = p + way * k * cm
        if inside(sleeve, q) or not inside(coat, q): return q + way * 1.0 * cm
    return p


class Rest:
    """The bit that is still missing of an arm. As soon as nobody holds that arm any more no hand can come to it, and the bit is painted, at that moment, so also in that place of the order: a shot whose hands are out of the picture need not know of it (dame, little)."""
    def __init__(s, f, first=None): s.f, s.first = f, first                                                            # first: what of this arm lies before the head (before_head); it is painted at the moment the hand comes
    def lay(s): g, s.first = s.first, None; g and g()
    def __bool__(s): return s.f is not None
    def __call__(s): s.lay(); f, s.f = s.f, None; f and f()
    def clear(s): s.lay(); s.f = None
    def __del__(s): s.f is not None and s()


class Limb(tuple):
    """The two sides of a painted forearm, whose last bit before the hand is still missing. A hand that makes one skin with its arm says own(limb) and paints that bit itself; for any other the bit is painted as soon as it asks for the sides."""
    def __new__(cls, sides, rest): s = tuple.__new__(cls, sides); s.rest = rest if isinstance(rest, Rest) else Rest(rest); return s
    def finish(s): s.rest()
    def __iter__(s): s.finish(); return tuple.__iter__(s)
    def __getitem__(s, i): s.finish(); return tuple.__getitem__(s, i)


class Sides(tuple):
    """The two sides of a forearm. shape: an arm that comes towards us lies there already, complete, as this path; its hand lies in front of it, a closed form."""
    shape = None


def own(limb):
    """The sides alone; the hand that asks this paints the end of the arm."""
    if isinstance(limb, Limb): limb.rest.clear(); q = Sides(tuple.__iter__(limb)); q.shape = getattr(limb, 'shape', None); return q
    return limb


def plain(limb): return tuple(tuple.__iter__(limb)) if isinstance(limb, Limb) else limb


def before_head(b, side, wide=.23, nearer=.05):
    """From where on (1 the elbow, 2 the wrist) a forearm lies before the head or the hair behind it, or None. The shots paint the arm, then the head, then the hand: without this only the hand lay on the brow, and its end was a bare cut across the bun."""
    k = getattr(b, 'J3', {}).get('skull on neck')
    if k is None or not parts.new('fore'): return None
    E, W = (np.asarray(b.J3[f'{side} {j}'], float) for j in ('elbow', 'wrist')); at = np.asarray(b.J['skull on neck'], float)[:2] + b.up * .08 * b.m1
    for t in np.linspace(0, 1, 21):
        p = E + (W - E) * t
        if np.hypot(*(np.asarray(b.at(p), float)[:2] - at)) < wide * b.m1: return 1 + max(.12, t - .10) if b.far(p) < b.far(k) - nearer else None
    return None


def last_bit(b, side, t0=1.80, t1=None):
    """The piece of the picture that holds the forearm from t0 to the hand (or to t1), or None where the arm comes towards us so far that this piece would cover the arm behind it."""
    E, W = (np.asarray(b.J[f'{side} {j}'], float)[:2] for j in ('elbow', 'wrist')); v = W - E; l = float(np.hypot(*v))
    if l < .155 * b.m1:                                                                                                # it comes towards us: only where the end of it lies clear of the upper arm
        S = np.asarray(b.J[side + ' shoulder'], float)[:2]; u = E - S; t = np.clip((W - S) @ u / max(1e-6, u @ u), 0, 1)
        if l < .075 * b.m1 or np.hypot(*(S + u * t - W)) < .075 * b.m1: return None
    v = v / l; n = np.array([-v[1], v[0]]); a, z = E + v * l * (t0 - 1), W + v * .06 * b.m1 if t1 is None else E + v * l * (t1 - 1); h = n * .065 * b.m1; return polygon(np.array([a - h, a + h, z + h, z - h]))


def stitch(c, D, A, B, back, colour):
    """Where the paint of the hand begins on the arm, its soft edge lets a hair of light through the shadow: the shadow once more over that place. back: how far before the joint (points)."""
    i, j = (max(1, len(X) - 1 - int(back)) for X in (A, B)); p, q = np.asarray(A[i][:2], float), np.asarray(B[j][:2], float); v = np.asarray(A[min(len(A) - 1, i + 4)][:2], float) - np.asarray(A[max(0, i - 4)][:2], float); v = v / max(1e-6, float(np.hypot(*v))) * 3.; o = (q - p) * .15
    c.save(); c.clipPath(polygon(np.array([p - o - v, q + o - v, q + o + v, p - o + v])), skia.ClipOp.kIntersect, True)
    c.clipPath(polygon(np.concatenate([np.asarray(A)[max(0, i - 9):i + 9, :2], np.asarray(B)[max(0, j - 9):j + 9, :2][::-1]])), skia.ClipOp.kIntersect, True)
    for q_ in D: c.drawPath(q_ if isinstance(q_, skia.Path) else path(q_), paint(colour))
    c.restore()


def crescent(S, d, light=None):
    """The shape without itself moved towards the light: a dark edge that is widest where the light does not reach."""
    L = np.asarray(pen.LIGHT if light is None else light, float); L = L / max(1e-6, float(np.hypot(*L))); q = skia.Path(path(S)); q.offset(*map(float, L * d)); return pen.minus(S, q)


def free(p, e, sleeve, n=40):
    """How much of the way from p to e lies outside the sleeve: a fold of which only the tip looks out is a thorn at its edge."""
    p, e = np.asarray(p, float), np.asarray(e, float); return float(np.hypot(*(e - p))) * float(np.mean([not sleeve.contains(*map(float, p + (e - p) * v)) for v in (np.arange(n) + .5) / n]))


def looks_out(p, over, least):
    """The shadow p as far as it looks out from under `over` (a sleeve painted later), without islands smaller than `least` (square points): the tip of a spike beside a sleeve is a thorn."""
    q = pen.minus(p, over); out = skia.Path(); L = rings(q, 1.)
    for K in L:
        if abs(float(np.sum(K[:, 0] * np.roll(K[:, 1], -1) - np.roll(K[:, 0], -1) * K[:, 1]))) / 2 >= least: out.addPath(polygon(K))
    return out


def cast(c, U, on, by, least, colour):
    """The shadow that U throws on the surface `on` behind it; slivers that fall across a gap on another part of it are left out."""
    q = looks_out(pen.common(pen.moved(U, *map(float, by)), on), U, least); k = paint(colour); k.setStyle(skia.Paint.kStrokeAndFill_Style); k.setStrokeWidth(1.5)
    c.save(); c.clipPath(on, skia.ClipOp.kIntersect, True); c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDarken)); c.drawPath(q, k); c.restore(); c.restore()


def shade(c, parts, colour):
    """Several shadow shapes as one, with nothing done to their edges: laid down one after the other, two that touch leave a hair of light between them."""
    out = None
    for q in parts: q = q if isinstance(q, skia.Path) else path(pen_r0(q)); out = q if out is None else pen._op(out, q, skia.PathOp.kUnion_PathOp, lambda a: a)
    c.drawPath(out, paint(colour))


def pen_r0(K):
    from body import R0
    return R0(K)


def onto(k, A, B, reach):
    """The outline of a hand, its two ends led onto the lines that the pen has drawn along the arm, and a little way back on them: the paint of the hand covers half of the arm's line there, a jog that is seen."""
    K = np.array(k, float)[:, :2]; L = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]
    if len(K) < 4: return K
    add = {}
    for end, s in ((0, L), (-1, L[-1] - L)):
        E, best = K[end].copy(), None
        for X in (np.asarray(A, float)[:, :2], np.asarray(B, float)[:, :2]):
            v = np.diff(X, axis=0); t = np.clip(((E - X[:-1]) * v).sum(1) / np.maximum(1e-9, (v * v).sum(1)), 0, 1); F = X[:-1] + v * t[:, None]; d = np.hypot(*(F - E).T); i = int(d.argmin())
            if d[i] < reach and (best is None or d[i] < best[0]): best = d[i], F[i] - E, X, i
        if best: w = np.clip(1 - s / max(1e-6, min(5 * reach, .45 * L[-1])), 0, 1); w = w * w * (3 - 2 * w); K += w[:, None] * best[1]
        if best:
            X, i = best[2:]; to = K[1] - K[0] if end == 0 else K[-2] - K[-1]; R = X[:i + 1][::-1] if (X[min(i + 1, len(X) - 1)] - X[i]) @ to > 0 else X[i + 1:]; m = np.r_[0, np.cumsum(np.hypot(*np.diff(R, axis=0).T))] if len(R) > 1 else np.zeros(len(R)); add[end] = R[(m < (max(1.6 * reach, 10.) if parts.new('join') else 1.6 * reach)) & (np.hypot(*(R - K[end]).T) > 1.)]      # at least ten points: stitch() paints a fixed three points beyond the joint, and in a figure from head to foot the share was shorter than that, a hole in the outline at every wrist
    return np.concatenate([add[0][::-1] if 0 in add else K[:0], K, add[-1] if -1 in add else K[:0]])


def size(p):
    """The area of a path in square points."""
    return sum(abs(float(np.sum(K[:, 0] * np.roll(K[:, 1], -1) - np.roll(K[:, 0], -1) * K[:, 1]))) / 2 for K in rings(p, 1.5))


# ---- a hand and its arm find each other, in whatever order a shot draws them ------------------------------------------------
def at_arm(f):
    """For every function that lays a hand at a posed arm, f(c, b, P, side, limb, dark, ...). A shot that has painted the bare arm but hands over a fresh piece of it gets the painted one; a hand that is laid first (somebody
    seen from behind) is noted, and bare_arm lays it once more on the arm as soon as that is painted: until now a hole or a step stayed between the two."""
    @functools.wraps(f)
    def hand(c, b, P, side, limb, dark=(), *a, **k):
        if not parts.new('whole'): return f(c, b, P, side, limb, dark, *a, **k)
        if not isinstance(limb, Limb):
            c_, sides, r, shape, d = getattr(b, 'open_arm', {}).get(side, (None, (), None, None, ())); r = r and r()
            if c_ is c and r: limb, dark = Limb(sides, r), d; limb.shape = shape
        alone = not isinstance(limb, Limb); out = f(c, b, P, side, limb, dark, *a, **k)
        if alone: b.first_hand = {**getattr(b, 'first_hand', {}), side: (c, lambda l, d: f(c, b, P, side, l, d, *a, **k))}
        return out
    return hand


def painted(c, b, side, limb, dark):
    """bare_arm has painted an arm up to its last bit: a hand that lies there already is laid once more, on the arm; otherwise the arm waits for its hand."""
    c_, again = getattr(b, 'first_hand', {}).get(side, (None, None))
    if c_ is c: b.first_hand = {s: v for s, v in b.first_hand.items() if s != side}; again(limb, dark); limb.finish()
    else: b.open_arm = {**getattr(b, 'open_arm', {}), side: (c, plain(limb), weakref.ref(limb.rest), getattr(limb, 'shape', None), dark)}
    return limb, dark


def done(arm):
    """Nobody will lay a hand at this arm any more: its last bit is painted now."""
    arm and isinstance(arm[0], Limb) and arm[0].finish()


def drawn(K, step=2., every=3):
    """The points of a line as the pen draws it, as corners of a shape: paint that shall end exactly at that line."""
    L = np.asarray(pen.line(K, step=step), float)[:, :2]; L = L if len(L) <= every else np.concatenate([L[:-1][::every], L[-1:]]); return [(*p, 1) for p in L]


def pinholes(S, most):
    """The small holes of a shape (closed inner lines round less than `most` square points), each a little larger than it is, to be laid over it: where three pieces of a hand meet, the ground showed through."""
    k = skia.Paint(Style=skia.Paint.kStrokeAndFill_Style, StrokeWidth=2.5, StrokeJoin=skia.Paint.kRound_Join); out = []
    for K in rings(S, .8):
        a = abs(float(np.sum(K[:, 0] * np.roll(K[:, 1], -1) - np.roll(K[:, 0], -1) * K[:, 1]))) / 2; m = K.mean(0)
        if 1 < a < most and not S.contains(float(m[0]), float(m[1])): q = skia.Path(); k.getFillPath(polygon(K), q); out.append(q)
    return out


def fewer(p, step):
    """The same shape with a point every `step`: cutting shapes against each other costs as much time as they have points, and out of the tracing they come with one at every pixel."""
    out = skia.Path(); out.setFillType(skia.PathFillType.kEvenOdd)
    for K in rings(p, step): out.addPath(polygon(K))
    return out


def closed(shape, r):
    """A shape without the gaps, notches and hard inner corners that are narrower than 2 r: made thicker by r all round, then thinner again."""
    def rim(p): k = skia.Paint(); k.setStyle(skia.Paint.kStroke_Style); k.setStrokeWidth(2 * r); k.setStrokeJoin(skia.Paint.kBevel_Join); d = skia.Path(); k.getFillPath(p, d); return d
    try: s = fewer(shape, max(1.5, r / 5)); big = pen._op(s, rim(s), skia.PathOp.kUnion_PathOp, lambda a: None); return shape if big is None else pen.minus(big, rim(big))
    except RuntimeError: return shape                                                                                 # now and then Skia cannot: then the corner stays
