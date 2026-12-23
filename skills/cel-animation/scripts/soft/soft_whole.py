"""Closes the seams between drawn parts: what is painted inside the block becomes ONE surface, whoever drew the parts and however many there are.

    with whole(c, 'skin') as c:           c: a plain skia canvas or the Canvas of scripts/night/drawing.py. The "as c" is needed: a sheet takes down what you paint
        forearm(c); palm(c); thumb(c)     fills with their outlines and shadows, exactly as you drew them before
    cuff(c)                               after the block c is the canvas again

What happens to them:
    fills of the first colour             are united and painted once, with one paper
    outlines of the parts                 go; one line runs round the whole, and where one part met the next it passes without a notch
    ends that lay inside                  go. Where a part sits on another at a sharp angle (thumb on palm, arm on chest) a short crease stays: it grows out of the outline and runs out
    fills of other colours on it          shadow and light: each colour is united, smoothed across the joints, cut to the form, painted once: no double darkness
    open lines on top                     stay and run out in points

whole(c, kind, bases=, w=, line=, crease=, soft=)    kind: 'skin' (small rounding, short creases) or 'cloth' (large rounding). bases: the colours that make up the surface, if it is not the first one alone; it is painted in that of its first part.
w, line: width and colour of the outline, otherwise those of the outlines you drew. crease: length of the short lines in widths of a part, 0 = none. soft: how far a joint is rounded, in widths of a part.
One surface for one block: skin in one, the sleeve in another, what lies in front later. A part that passes in front with a gap of air (a forearm before the chest) is NOT the same surface: give it its own block."""
import math
from contextlib import contextmanager, nullcontext
from types import SimpleNamespace
import cv2, numpy as np, skia as sk
from soft_brush import LINE, bright, color, ink, points
from soft_fields import blur
from soft_figure import Grid, form, pieces

KINDS = dict(skin=(.9, .20), cloth=(1.2, .42))                # length of a crease, rounding of a joint; both in widths of the smaller part


def _copy(m): return sk.Matrix.Concat(sk.Matrix(), m)
def _shape(call, *a): p = sk.Path(); getattr(p, call)(*a); return p


class Sheet:
    """Takes down what is painted, in the units the canvas has at the beginning of the block."""

    def __init__(s, c): s._c, s._m, s._clip, s._saved, s.items = c, sk.Matrix(), None, [], []

    def save(s): s._saved.append((_copy(s._m), s._clip)); return len(s._saved)
    def saveLayer(s, *_): return s.save()
    def restore(s): s._m, s._clip = s._saved.pop()
    def getSaveCount(s): return len(s._saved) + 1

    def restoreToCount(s, n):
        while len(s._saved) + 1 > n: s.restore()

    def translate(s, x, y): s._m.preTranslate(float(x), float(y))
    def scale(s, x, y): s._m.preScale(float(x), float(y))
    def rotate(s, a, x=0., y=0.): s._m.preRotate(float(a), float(x), float(y))
    def concat(s, m): s._m.preConcat(m)
    def getTotalMatrix(s): return sk.Matrix.Concat(s._c.getTotalMatrix(), s._m)

    def setMatrix(s, m):
        back = sk.Matrix(); s._c.getTotalMatrix().invert(back); s._m = sk.Matrix.Concat(back, m)

    def _placed(s, p): q = sk.Path(p); q.transform(s._m); return q

    def clipPath(s, p, *how):
        p = s._placed(p); out = any(h == sk.ClipOp.kDifference for h in how if isinstance(h, sk.ClipOp)); s._clip = sk.Op(s._clip or _shape('addRect', sk.Rect.MakeLTRB(-3e4, -3e4, 3e4, 3e4)), p, sk.PathOp.kDifference_PathOp if out else sk.PathOp.kIntersect_PathOp) or p

    def clipRect(s, r, *how): s.clipPath(_shape('addRect', r), *how)

    def drawPath(s, p, paint):
        q, how, S = s._placed(p), paint.getStyle(), sk.Paint.Style
        if how != S.kStroke_Style: s.items.append(SimpleNamespace(kind='fill', path=q if s._clip is None else sk.Op(q, s._clip, sk.PathOp.kIntersect_PathOp) or q, col=paint.getColor(), paint=paint))
        if how != S.kFill_Style: s.items += [SimpleNamespace(kind='line', p=r, shut=shut, w=max(.5, s._m.mapRadius(max(1., paint.getStrokeWidth()))), col=paint.getColor(), clip=s._clip) for r, shut in points(q)]

    def nib(s, p, col, w, seed, taper, rough, closed):
        """A brush line of soft_brush comes as a line, not as the shape of its ink."""
        p = np.asarray(p, float); m = [s._m.get(i) for i in range(6)]; s.items.append(SimpleNamespace(kind='line', p=np.stack([m[0] * p[:, 0] + m[1] * p[:, 1] + m[2], m[3] * p[:, 0] + m[4] * p[:, 1] + m[5]], 1), shut=closed, w=s._m.mapRadius(float(w)), col=color(col), clip=s._clip))

    def drawRect(s, r, paint): s.drawPath(_shape('addRect', r), paint)
    def drawOval(s, r, paint): s.drawPath(_shape('addOval', r), paint)
    def drawRoundRect(s, r, x, y, paint): s.drawPath(_shape('addRoundRect', r, float(x), float(y)), paint)

    def drawCircle(s, *a):
        x, y, r, paint = a if len(a) == 4 else (*a[0], *a[1:]); s.drawPath(_shape('addCircle', float(x), float(y), float(r)), paint)

    def drawLine(s, *a):
        x, y, u, v, paint = a if len(a) == 5 else (*a[0], *a[1], a[2]); p = sk.Path(); p.moveTo(float(x), float(y)); p.lineTo(float(u), float(v)); q = sk.Paint(paint); q.setStyle(sk.Paint.Style.kStroke_Style); s.drawPath(p, q)

    def part(s, name): return nullcontext(s)                  # one surface belongs to one part: the one that was open when the block began

    def __getattr__(s, name):
        """Letters and pictures are kept for the end; head(), hand(), feet(), grip() of the film machine go through at once."""
        if name.startswith('_'): raise AttributeError(name)
        own = getattr(s._c, name)
        if not callable(own): return own
        m, clip = _copy(s._m), s._clip

        def call(*a, **k):
            s._c.save(); clip is not None and s._c.clipPath(clip, sk.ClipOp.kIntersect, True); s._c.concat(m); r = own(*a, **k); s._c.restore(); return r
        return (lambda *a, **k: s.items.append(SimpleNamespace(kind='call', do=lambda: call(*a, **k)))) if name.startswith('draw') else call


class Through:
    """What the sheet is after the block: the canvas."""
    def __getattr__(s, name): return getattr(s.__dict__['_c'], name)


@contextmanager
def whole(c, kind='skin', bases=(), w=None, line=None, crease=None, soft=None):
    if kind not in KINDS: raise ValueError(f'whole() knows {" and ".join(KINDS)}, not {kind!r}')
    s = Sheet(c); yield s
    s.__class__ = Through
    if not s.items: raise ValueError('nothing was painted on the sheet of whole(). Write: with whole(c, "skin") as c:')
    k = KINDS[kind]; lay(c, s.items, bases, w, line, k[0] if crease is None else crease, k[1] if soft is None else soft)


# ---------------------------------------------------------------- the work
def _off(g, px, runs):
    """How far any point is from the outline of a part."""
    p = np.concatenate(runs); a, b = np.clip(((p.min(0) - g.o) / g.step).astype(int) - 9, 0, None), ((p.max(0) - g.o) / g.step).astype(int) + 9; m = np.ones(tuple(b - a)[::-1], 'u1'); cv2.polylines(m, [px(q) - np.int32(a * 16) for q in runs], True, 0, 1, shift=4); d = cv2.distanceTransform(m, cv2.DIST_L2, 5) * g.step

    def at(q): i = ((q - g.o) / g.step).round().astype(int) - a; ok = ((i >= 0) & (i < np.array(d.shape[::-1]))).all(1); i = np.where(ok[:, None], i, 0); return np.where(ok, d[i[:, 1], i[:, 0]], 1e9)
    return at


def _along(p): return np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
def _size(runs): a = sum(abs(cv2.contourArea(p.astype('f4'))) for p in runs); return a, 2 * a / max(1e-6, sum(_along(np.r_[p, p[:1]])[-1] for p in runs))      # area, and the mean width of a long shape


def _bend(a, ta, b, tb, step):
    """A smooth line from a to b that leaves and arrives in the given directions."""
    L = np.linalg.norm(b - a); t = np.linspace(0, 1, max(4, int(L / step)))[:, None]; u = 1 - t; return a * u ** 3 + (a + ta * L / 3) * 3 * u * u * t + (b - tb * L / 3) * 3 * u * t * t + b * t ** 3


def feather(c, p, w, col=LINE):
    """A line that begins with its full width and runs out to nothing."""
    if len(p) < 3: return
    t = _along(p); t = t / t[-1]; d = np.gradient(p, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]; a = color(col) & 0xffffff
    for end, dark, wide in ((1., .74, .92), (.90, .46, .60)):
        h = w * wide / 2 * np.clip(1 - (t / end) ** 1.7, 0, 1)[:, None]; q = sk.Path(); q.addPoly(list(map(tuple, np.concatenate([p + n * h, (p - n * h)[::-1]]).tolist())), True); c.drawPath(q, sk.Paint(Color=a | round(255 * dark) << 24, AntiAlias=True))


def lay(c, items, bases, w, line, crease, soft):
    fills = [i for i in items if i.kind == 'fill' and not i.path.isEmpty()]; first = next((i for i in fills if i.col >> 24 > 250), None)
    if first is None: raise ValueError('whole() needs at least one opaque fill: that is the surface')
    base = [color(b) for b in bases] or [first.col]; same = lambda a, b: all(abs((a >> i & 255) - (b >> i & 255)) < 9 for i in (0, 8, 16)); parts = [i for i in fills if i.col >> 24 > 250 and any(same(i.col, b) for b in base)]
    if not parts: raise ValueError(f'whole(): nothing in this block is painted in {", ".join(map(str, bases))}, the colours that bases= names')
    first = parts[0]; box = np.array([(r.left(), r.top(), r.right(), r.bottom()) for r in (i.path.getBounds() for i in parts)]); lo, hi = box[:, :2].min(0), box[:, 2:].max(0); size = float((hi - lo).max()); step = size / 700; g = Grid(lo - 12 * step, hi + 12 * step, step)
    for i in fills: i.runs = [p for p, _ in points(i.path, step * 1.5) if len(p) > 3]
    px = lambda p: np.round((p - g.o) / step * 16).astype('i4')

    def mask(runs): m = np.zeros(g.size, 'u1'); runs and cv2.fillPoly(m, [px(p) for p in runs], 1, shift=4); return m
    parts = [i for i in parts if i.runs]
    for i in parts: i.area, i.wide = _size(i.runs); i.edge = np.concatenate([_close(p, step) for p in i.runs]); i.off = _off(g, px, i.runs)
    W = float(np.median([i.wide for i in parts])); U = cv2.morphologyEx(np.max([mask(i.runs) for i in parts], 0), cv2.MORPH_CLOSE, np.ones((5, 5), 'u1'))
    n, own, stat, _ = cv2.connectedComponentsWithStats(1 - U, connectivity=4)      # pinholes between two parts
    for i in range(1, n):
        if stat[i][4] * step * step < (.12 * W) ** 2: U[own == i] = 1
    d = g.away(U)
    # ---- which lines are outlines of the parts, and which are drawn on them
    m = np.ones(g.size, 'u1'); cv2.polylines(m, [px(_close(p, step)) for i in parts for p in i.runs], True, 0, 1, shift=4); edge = cv2.distanceTransform(m, cv2.DIST_L2, 5) * step; drawn, detail, tone = [], [], []
    for i in items:
        if i.kind == 'line':
            p = _close(i.p, step * 1.2, i.shut); by = g.read(edge, p) < max(2 * step, .8 * i.w)
            if by.mean() > .8: drawn.append((i.w, i.col, len(p)))
            elif by.mean() > .15: detail += [SimpleNamespace(**{**vars(i), 'p': q, 'shut': False}) for q in pieces(p, ~by, 2) if _along(q)[-1] > 3 * i.w]; drawn.append((i.w, i.col, int(by.sum())))
            else: detail.append(i)
        elif i.kind == 'fill' and i not in parts and i.runs:
            a, wide = _size(i.runs); on = float((mask(i.runs) & U).sum()) * step * step / max(step * step, a); q = np.concatenate(i.runs)
            if wide < .03 * size and bright(f'{i.col & 0xffffff:06x}') < .35 and (g.read(edge, q) < 1.5 * wide + 2 * step).mean() > .75: drawn.append((wide, i.col, len(q)))      # the outline came as a shape of ink
            elif on > .6 and i.col >> 24 and wide > .012 * size: tone.append(i)
            else: detail.append(i)
        elif i.kind == 'call': detail.append(i)
    if drawn: best = max(drawn, key=lambda v: v[2]); w = best[0] if w is None else w; line = best[1] if line is None else line
    left = {i.col: np.zeros(g.size, 'u1') for i in tone}      # of shadow and light only what one still saw: a later part lies over that of an earlier one
    for i in fills:
        if any(i is q for q in tone): left[i.col] |= mask(i.runs)
        elif any(i is q for q in parts): seen = 1 - mask(i.runs); [np.multiply(v, seen, out=v) for v in left.values()]
    # ---- the outline: it knows at every point which part it follows
    out, seams, creases = [], [], []
    for p in g.lines(d, 12):
        p = _close(p, step, True)[:-1]; n = len(p); D = np.stack([i.off(p) for i in parts], 1); far = 2.1 * step; now = int(D[0].argmin()); cuts = []
        for j in range(1, n + 1):
            v = D[j % n]
            if v[now] > far and v.min() < far: new = int(v.argmin()); cuts.append((j % n, now, new)); now = new
        t = np.roll(p, -3, 0) - np.roll(p, 3, 0); t = t / np.maximum(1e-9, np.linalg.norm(t, axis=1))[:, None]; side = 1 if np.mean(g.read(d, p + np.stack([-t[:, 1], t[:, 0]], 1) * 3 * step) < 0) > .5 else -1      # on which hand the form lies
        joints = []
        for j, a, b in cuts:
            small = min(parts[a].wide, parts[b].wide)

            def turn(near, far): u, v = p[j - near] - p[j - far], p[(j + far) % n] - p[(j + near) % n]; return math.degrees(math.atan2(u[0] * v[1] - u[1] * v[0], u @ v)) * side
            m = max(4, int(.10 * small / step)); m = min(m, n // 8); sharp = turn(0, m) < -34 and turn(m, min(5 * m, n // 3)) < -42      # a corner in the small AND in the large; only in the small it is a step between two parts that go the same way
            joints.append([j, max(3, int((.05 if sharp else soft) * small / step)), sharp])
            if sharp and crease: creases.append((p[j], parts[max(a, b)], crease * small))
        out.append(_smooth(p, t, joints, step))
    for i in parts:                                           # the edges of the parts that lie inside
        inner = g.read(d, i.edge) < -2.5 * step; seams += pieces(i.edge, inner, 3)
    shape = form(out, 1)
    for i in items:                                           # painted before the surface: it stays behind it
        if i is parts[0]: break
        if any(i is q for q in detail): _again(c, i); detail = [q for q in detail if q is not i]
    c.drawPath(shape, first.paint)
    # ---- shadow and light: every colour once
    c.save(); c.clipPath(shape, sk.ClipOp.kIntersect, True); field = None
    for col in dict.fromkeys(i.col for i in tone):
        own = [i for i in tone if i.col == col]
        if not seams: [c.drawPath(i.path, i.paint) for i in own]; continue
        if field is None: m = np.ones(g.size, 'u1'); cv2.polylines(m, [px(q) for q in seams], False, 0, 1, shift=4); field = np.clip(1.25 - cv2.distanceTransform(m, cv2.DIST_L2, 5) * step / (.55 * W), 0, 1)
        S = left[col].astype('f4'); near = 0.
        for r, share in ((max(1.2, .035 * W / step), 1 - field), (max(2., .20 * W / step), field)): near = near + share * blur(S, r) / np.maximum(1e-3, blur(U.astype('f4'), r))
        q = form(g.lines((.5 - near) * 2.5 * max(1.2, .035 * W / step), max(24, int(1.6 * W / step))), 4)      # specks go
        if not q.isEmpty(): c.drawPath(q, own[0].paint)
    c.restore()
    # ---- one line round it, short creases, and what was drawn on top
    if w:
        col = LINE if line is None else line
        for p in out: ink(c, form([p], 1), w, col, dry=_dry(col), taper=.36)
        for at, i, long in creases:
            r = _inward(i, at, d, g, long, step)
            if r is not None: feather(c, r, w, col)
    for i in detail: _again(c, i)


def _close(p, step, shut=False):
    """The same line with points at equal distances."""
    p = np.r_[p, p[:1]] if shut and np.linalg.norm(p[0] - p[-1]) > 1e-6 else np.asarray(p, float); t = _along(p); n = max(3, int(t[-1] / step) + 1); u = np.linspace(0, t[-1], n); return np.stack([np.interp(u, t, p[:, i]) for i in (0, 1)], 1)


def _smooth(p, t, joints, step):
    """The outline without notches: round every joint it takes the way a hand would draw it, from the edge of one part into that of the next."""
    n = len(p); joints.sort(); runs = []
    for j, r, sharp in joints:                                # joints that lie close together are one
        r = min(r, n // 6)
        if runs and j - r <= runs[-1][1] and not (sharp or runs[-1][2]): runs[-1][1] = max(runs[-1][1], j + r)
        else: runs.append([j - r if not runs else max(j - r, runs[-1][1] + 1), j + r, sharp])
    if not runs: return p
    at, out = runs[0][0], []; end = at + n                    # begins at the first joint, so nothing lies across the ends of the list
    for a, b, _ in runs:
        if a < at: a = at
        b = min(b, end)
        if b - a < 3: continue
        out += [p[np.arange(at, a) % n], _bend(p[a % n], t[(a - 3) % n], p[b % n], t[(b + 3) % n], step)]; at = b + 1
    out.append(p[np.arange(at, end) % n]); return np.concatenate([o for o in out if len(o)])


def _inward(i, at, d, g, long, step):
    """From a sharp joint along the edge of the upper part into the form."""
    for run in i.runs:
        e = _close(run, step, True)[:-1]; j = int(((e - at) ** 2).sum(1).argmin()); n = len(e)
        if np.linalg.norm(e[j] - at) > 6 * step: continue
        best = None
        for sg in (1, -1):                                    # to which side does it go inside?
            q = e[(j + sg * np.arange(0, n // 2)) % n]; deep = -g.read(d, q)
            k = int(np.argmax(deep > 2.5 * step)) if (deep > 2.5 * step).any() else None
            if k is None or k > max(12, .3 * long / step): continue
            rest = np.flatnonzero(deep[k:] < 1.5 * step); m = k + (int(rest[0]) if len(rest) else len(q) - k)      # there it comes out again
            if best is None or m > len(best[0]): best = q[:m], len(rest) > 0
        if best: q, back = best; m = int(min(len(q) * (.5 if back else 1.), long / step)); return np.r_[at[None], q[2:max(m, 4)]] if m > 4 else None
    return None


def _dry(col): return 1. if color(col) >> 24 < 250 else .86      # a line that was taken from ink() has its dryness already


def _again(c, i):
    if i.kind == 'call': i.do(); return
    if i.kind == 'fill': c.drawPath(i.path, i.paint); return
    c.save()
    if i.clip is not None: c.clipPath(i.clip, sk.ClipOp.kIntersect, True)
    p = np.asarray(i.p, float); q = sk.Path(); q.addPoly(list(map(tuple, p.tolist())), bool(i.shut)); ink(c, q, i.w, i.col, dry=_dry(i.col)); c.restore()
