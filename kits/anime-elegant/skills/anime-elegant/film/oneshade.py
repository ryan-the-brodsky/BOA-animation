"""oneshade.py: one shadow for the whole head. In real frames one shadow lies over ear, jaw, neck and collar at once; drawn piece by piece each piece has a shade of its own.
OFF: BOA_JOIN=1 switches it on, for every person of a film, without a word in a table. Blind judges saw no gain in it (14 stills, 112 pairs: -0.3 / -0.2; children and pale women 4 to 5 lower), so no question of the gate asks for it. Make one shot with it and one without, and let an eye decide.
  1  the drawing is taken down once, stroke by stroke (Reel). Which stroke is what one knows from its colour: every colour comes out of parts.Pal under the name of its material (kit/labels.py)
  2  the strip of shadow that runs along the hair at one width is left out: it said "this lies on top"
  3  ONE shape, made of curves in the coordinates of the head, is laid over everything: out of the ear, along the jaw as a narrow band inside the face, over the neck, and on over neckcloth or collar with one free edge. Inside of it the same strokes are drawn once more in the shadow tone of
     each thing: nothing gets dark twice, and the lines stay on top
Not for a head smaller than LEAST, for heads without a jaw of their own (backs, profiles) and for drawings in names (labels.py). What it could not do stands in the record of the shot.
JOIN_PARTS=neck: only the shadow on neck and collar. JOIN_PALE=1: the pale plane on the cheek stays."""
import os, re, sys
import numpy as np, skia
import pen, parts, labels
from pen import path, polygon

ON = os.environ.get('BOA_JOIN', '0') != '0'
LEAST = 60.                                            # from the crown to the chin in points of a picture 1080 high: smaller heads have no neck shadow worth the name
HEAD = 236.0                                           # units from crown to chin (parts.py)
REG = {}                                               # colour (24 bits) -> (palette, name): what a stroke is


# ---------------------------------------------------------------- every colour knows its name
def _rgb(v):
    try: return pen.col(v) & 0xffffff
    except Exception: return None


def _base(k): return re.sub(r'[23_*]$', '', k)


def _install():
    """Every palette notes under which name it hands out a colour, also when a head tunes its palette later; a mixture of two tones of one thing belongs to that thing."""
    if getattr(parts.Pal, 'noted', 0): return
    def put(s, k, v): dict.__setitem__(s, k, v); q = _rgb(v); q is not None and isinstance(k, str) and REG.__setitem__(q, (s, k))
    parts.Pal.__setitem__ = put; parts.Pal.noted = 1; plain = parts.blend
    def blend(a, b, *r, **k):
        v = plain(a, b, *r, **k); q, x, y = _rgb(v), REG.get(_rgb(a) or -1), REG.get(_rgb(b) or -1)
        if q is not None and x and y and q not in REG and _base(x[1]) == _base(y[1]): REG[q] = (x[0], _base(x[1]) + '*')
        return v
    for m in list(sys.modules.values()):
        if getattr(m, 'blend', None) is plain: m.blend = blend


def _wrap_skull():
    """skull.marked says where a face begins, skull.plane which piece is the plane of the cheek. The band that skull.py lays along the jaw makes room for the one shadow."""
    import skull
    if getattr(skull, 'noted', 0): return
    skull.noted = 1; plane, band = skull.plane, skull.band
    def noted(c, K, P, S2, who):
        if not isinstance(c, Reel): return plane(c, K, P, S2, who)
        c.inplane = True
        try: return plane(c, K, P, S2, who)
        finally: c.inplane = False
    skull.marked = lambda c, view: c.face(view) if isinstance(c, Reel) else None; skull.plane = noted; skull.band = lambda c, *a, **k: None if isinstance(c, Reel) else band(c, *a, **k)


# ---------------------------------------------------------------- the drawing, taken down
class Op:
    m = key = pal = box = None; path = None; sex = 'm'; clip = cut = (); kind = 'state'; tone = 0; plane = group = False; n = -1


class Reel:
    """Stands in for the canvas: takes everything down and answers questions about matrix and clip like the canvas itself."""
    def __init__(s, c, w, h): s._c, s.m0, s.deep = c, c.getTotalMatrix(), []; s._r = skia.PictureRecorder(); s._k = s._r.beginRecording(skia.Rect.MakeWH(w, h)); s._k.setMatrix(s.m0); s.log, s.clips, s.cuts, s._stack, s.faces, s.inplane = [], (), (), [], [], False

    def face(s, who):
        """The outline of a face: the clip that is set right now."""
        if s.clips and (not s.faces or s.faces[-1]['clip'] is not s.clips[-1]): s.faces.append(dict(clip=s.clips[-1], who=who, at=len(s.log), m=s._k.getTotalMatrix(), sex=parts.SEX))

    def clear(s, *a, **k):
        """cut.paint_figure begins anew when a head does not know a word: what was drawn until then is gone."""
        s.log, s.faces = [o for o in s.log if not o.name.startswith('draw')], []; return s._say('clear', *a, **k)

    # state
    def _say(s, name, *a, **k): o = Op(); o.name, o.a, o.k = name, a, k; s.log.append(o); return getattr(s._k, name)(*a, **k)
    def save(s): s._stack.append((s.clips, s.cuts)); s.deep.append(0); return s._say('save')
    def saveLayer(s, *a, **k): s._stack.append((s.clips, s.cuts)); s.deep.append(1); return s._say('saveLayer', *a, **k)
    def saveLayerAlpha(s, *a, **k): s._stack.append((s.clips, s.cuts)); s.deep.append(1); return s._say('saveLayerAlpha', *a, **k)
    def restore(s): s.clips, s.cuts = s._stack.pop() if s._stack else (s.clips, s.cuts); s.deep and s.deep.pop(); return s._say('restore')
    def restoreToCount(s, n):
        while s._k.getSaveCount() > n: s.restore()
    def _clip(s, p, a, k):
        p.transform(s._k.getTotalMatrix()); how = [x for x in (*a, *k.values()) if isinstance(x, skia.ClipOp)]; s.cuts = s.cuts + ((p, how[0] if how else skia.ClipOp.kIntersect),)
        if not how or how[0] == skia.ClipOp.kIntersect: s.clips = s.clips + (p,)
    def clipPath(s, p, *a, **k): q = skia.Path(p); s._clip(q, a, k); r = s._say('clipPath', skia.Path(p), *a, **k); s.log[-1].path, s.log[-1].sex = q, parts.SEX; return r
    def clipRect(s, r, *a, **k): p = skia.Path(); p.addRect(r); s._clip(p, a, k); return s._say('clipRect', r, *a, **k)
    def clipRRect(s, r, *a, **k): p = skia.Path(); p.addRRect(r); s._clip(p, a, k); return s._say('clipRRect', r, *a, **k)

    # paint
    def _draw(s, name, shape, a, k, i):
        """i: where the paint stands among the arguments."""
        o = Op(); o.cut, o.group = s.cuts, any(s.deep); o.name, o.m, o.clip, o.plane, o.n, o.key, o.pal, o.kind, o.tone, o.box = name, s._k.getTotalMatrix(), s.clips, s.inplane, len(s.log), None, None, 'other', 0, None
        a = list(a)
        if shape is not None: a[0] = skia.Path(shape)
        p = a[i] if i is not None and i < len(a) else k.get('paint')
        if isinstance(p, skia.Paint):
            p = skia.Paint(p)
            if i is not None and i < len(a): a[i] = p
            else: k = dict(k, paint=p)
            r = REG.get(p.getColor() & 0xffffff)
            if r and p.getShader() is None: o.pal, o.key = r; o.kind = 'line' if o.key.endswith('_') else labels.kind(_base(o.key)); o.tone = 2 if o.key[-1] in '23' else 1
        o.a, o.k = tuple(a), k; s.log.append(o); return getattr(s._k, name)(*a, **k)

    def drawPath(s, p, *a, **k): return s._draw('drawPath', p, (p, *a), k, 1)
    def __getattr__(s, name):
        if name.startswith('_'): raise AttributeError(name)
        f = getattr(s._k, name)
        if not callable(f) or name.startswith('get') or name.startswith('is') or name in ('quickReject', 'imageInfo'): return f
        if name.startswith('draw'): return lambda *a, **k: s._draw(name, None, a, k, next((i for i, v in enumerate(a) if isinstance(v, skia.Paint)), None))
        return lambda *a, **k: s._say(name, *a, **k)

    def found(s):
        """The faces of this drawing: those that said so (skull.py), and every piece of lit skin that is at once set as a clip and gets two eyes: heads that draw their cheek by themselves."""
        L = s.log
        for i, o in enumerate(L):
            if o.name != 'clipPath' or o.path is None or i < 2: continue
            f = next((q for q in L[i - 1:max(0, i - 4):-1] if q.name == 'drawPath'), None)
            if f is None or f.kind != 'skin' or f.tone != 1 or f.key[-1] == '*': continue
            b, c = f.m.mapRect(f.a[0].getBounds()), o.path.getBounds()
            if max(abs(x - y) for x, y in zip(b, c)) > 1.5 or any(abs(q['at'] - i) < 60 and max(abs(x - y) for x, y in zip(q['clip'].getBounds(), c)) < 1.5 for q in s.faces): continue
            k = back(f.m); u = moved(o.path, k).getBounds(); E = []
            if not (105 < u.bottom() < 185 and 95 < u.width() < 230): continue                                          # not drawn in units of a head
            for e in L[i:i + 700]:
                if e.kind == 'eye' and e.name == 'drawPath':
                    r = moved(moved(e.a[0], e.m), k).getBounds()
                    if u.contains(r.centerX(), r.centerY()): E.append(r.centerX())
            if E and max(E) - min(E) > 22: s.faces.append(dict(clip=o.path, who='', at=i, m=f.m, sex=o.sex))
        s.faces.sort(key=lambda q: q['at']); return s.faces

    def play(s, c, colour=None, skip=(), first=0, last=None, base=None):
        """The strokes once more. colour(op) -> another colour, or None: as it was. skip: numbers of strokes that are left out. base: a matrix from the points of the picture to those of c, for a canvas of another size."""
        n0 = c.getSaveCount(); c.save(); last = len(s.log) if last is None else last
        for i, o in enumerate(s.log):
            if o.key is None and not o.name.startswith('draw'):
                if o.name == 'setMatrix' and base is not None: c.setMatrix(skia.Matrix.Concat(base, o.a[0])); continue
                if o.name == 'resetMatrix' and base is not None: c.setMatrix(base); continue
                getattr(c, o.name)(*o.a, **o.k); continue
            if i in skip or not first <= i < last: continue
            v = colour(o) if colour and o.name.startswith('draw') else None
            if v is None: getattr(c, o.name)(*o.a, **o.k); continue
            if v is False: continue
            a = list(o.a); k = o.k; j = next((j for j, x in enumerate(a) if isinstance(x, skia.Paint)), None); p = skia.Paint(a[j] if j is not None else k['paint']); p.setColor((p.getColor() & 0xff000000) | (v & 0xffffff))
            if j is not None: a[j] = p
            else: k = dict(k, paint=p)
            getattr(c, o.name)(*a, **k)
        c.restoreToCount(n0)

    def _one(s, c, o, v, m0):
        if v is False: return
        a, k = o.a, o.k
        if v is not None:
            a = list(a); j = next((j for j, x in enumerate(a) if isinstance(x, skia.Paint)), None); p = skia.Paint(a[j] if j is not None else k['paint']); p.setColor((p.getColor() & 0xff000000) | (v & 0xffffff))
            if j is not None: a[j] = p
            else: k = dict(k, paint=p)
        c.save(); c.setMatrix(m0); [c.clipPath(q, how, True) for q, how in o.cut]; c.setMatrix(skia.Matrix.Concat(m0, o.m)); getattr(c, o.name)(*a, **k); c.restore()

    def some(s, c, box, colour, skip=(), base=None, lines=True):
        """Only the strokes that touch the box (points of the picture): the same picture there, in a fraction of the time. Groups that are drawn as a whole (saveLayer) go the long way."""
        near = lambda o: o.name != 'drawPath' or box.intersects(o.m.mapRect(o.a[0].getBounds()).makeOutset(4, 4))
        if any(o.group and near(o) for o in s.log): c.save(); c.setMatrix(s.m0 if base is None else skia.Matrix.Concat(base, s.m0)); s.play(c, colour, skip=skip, base=base); c.restore(); return
        m0 = base if base is not None else skia.Matrix()
        for o in s.log:
            if not o.name.startswith('draw') or o.n in skip or not lines and o.kind == 'line': continue
            if not near(o): continue
            s._one(c, o, colour(o), m0)


# ---------------------------------------------------------------- the head in its own coordinates
def points(p, step=1.2):
    """The longest closed line of a path as points at equal distances."""
    m = skia.PathMeasure(p, True); best = None
    while True:
        L = m.getLength()
        if best is None or L > best[0]: n = max(24, int(L / step)); best = L, np.array([(q.x(), q.y()) for q in (m.getPosTan(L * i / n)[0] for i in range(n))])
        if not m.nextContour(): break
    return best[1]


def by(m, P):
    P = np.atleast_2d(np.asarray(P, float)); a = [m.get(i) for i in range(6)]; return np.stack([a[0] * P[:, 0] + a[1] * P[:, 1] + a[2], a[3] * P[:, 0] + a[4] * P[:, 1] + a[5]], 1)
def back(m): q = skia.Matrix(); m.invert(q); return q
def moved(p, m): q = skia.Path(p); q.transform(m); return q
def _s(v): v = np.clip(v, 0, 1); return v * v * (3 - 2 * v)
def smooth(P, closed=False, step=1.2): return pen.line(P, closed, step)[:, :2]


class Head:
    """One face of a drawing: outline, chin, jaw, ear, neck, collar, all in units of the head (x to the near side, y down)."""
    def __init__(s, R, F):
        s.R, s.F = R, F; s.m, s.i = F['m'], back(F['m']); s.unit = abs(s.m.getScaleX() * s.m.getScaleY() - s.m.getSkewX() * s.m.getSkewY()) ** .5; K = s.K = by(s.i, points(F['clip'], max(.8, s.unit)))
        b = int(K[:, 1].argmax()); s.chin = K[b]; K = np.roll(K, -b, 0); K = K if K[len(K) // 8, 0] > s.chin[0] else np.roll(K[::-1], 1, 0); s.front = 'front' in str(F['who']) if F['who'] else abs(s.chin[0]) < 12; s.woman = F['sex'] == 'w'      # from the chin on along the near jaw
        s.J = s._jaw(K); s.Jl = s._jaw(np.roll(K[::-1], 1, 0)); s.ear = s._ear(); s.first = F['at']

    def _jaw(s, K, top=44.):
        """From the chin to the height of the middle of the ear."""
        e = next((i for i in range(4, len(K)) if K[i, 1] < top), len(K) // 4); q = K[:e + 1]; d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.linspace(0, d[-1], 80); return np.stack([np.interp(u, d, q[:, i]) for i in (0, 1)], 1)

    def bounds(s, o):
        """The box of a stroke in units of the head."""
        if o.box is None:
            if o.name != 'drawPath': o.box = (0, 0, 0, 0)
            else: b = moved(moved(o.a[0], o.m), s.i).computeTightBounds(); o.box = b.left(), b.top(), b.right(), b.bottom()
        return o.box

    def _ear(s):
        """The near ear: a piece of skin that begins behind the jaw and ends beside it. -> (x at the face, top, x outside, lobe) or None"""
        best = None; jx = float(s.J[:, 0].max())
        for o in s.R.log[:s.F['at'] + 1]:
            if o.kind != 'skin' or o.tone != 1 or o.name != 'drawPath': continue
            x0, y0, x1, y1 = s.bounds(o)
            if jx + 5 < x1 < jx + 48 and 0 < y0 < 60 and 52 < y1 < 112 and 26 < y1 - y0 < 82 and x1 - x0 < 72: best = x0, y0, x1, y1
        if best: x0, y0, x1, y1 = best; w = (x1 - x0) / 1.6; best = x1 - w, y0, x1, y1
        return best


def codes(R, H, box, z):
    """What lies where, in the coordinates of the head: a map of kinds (labels.N), of tones, and whether it was painted before the face. box in units, z points for a unit."""
    x0, y0, x1, y1 = box; w, h = int((x1 - x0) * z), int((y1 - y0) * z); s = skia.Surface(w, h); c = s.getCanvas(); c.clear(0xff000000); m = skia.Matrix(); m.setScale(z, z); m.preTranslate(-x0, -y0); base = skia.Matrix.Concat(m, H.i); at = H.F['at']
    def colour(o): return (labels.N[o.kind] * 16 << 16) | (o.tone * 80 << 8) | (200 if o.n < at else 60)
    R.some(c, H.m.mapRect(skia.Rect.MakeLTRB(x0, y0, x1, y1)), colour, base=base, lines=False); a = s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType); return (a[..., 2].astype(int) + 8) // 16, (a[..., 1].astype(int) + 40) // 80, a[..., 0] > 130


SHADED = ('skin', 'neckwear', 'collar', 'cloth', 'metal'); CLOTH = [labels.N[k] for k in SHADED[1:]]


def say(what):
    """What the pass could not do stands in the record of the shot (cut.MISSING), under the name of the drawing: nobody is passed over in silence."""
    NOTE.append(what); K_ = sys.modules.get('cut'); K_ and K_.MISSING.add('one shadow: ' + what)


def over(how):
    """For cut.py: paint_figure with this pass behind it."""
    return lambda c, f, light, st: paint(c, f, light, st, how)


def paint(c, f, light, st, how):
    """Draws a person. how: cut.paint_figure."""
    if not ON or parts.Pal.__name__ == 'Named' or isinstance(c, Reel): return how(c, f, light, st)
    K_ = sys.modules.get('cut'); K_ and K_.USES.add('oneshade.py')                            # the film notices when this file changes
    z = c.getBaseLayerSize(); unit = pen.BASE                                                # points of this canvas for one point of a picture 1080 high
    R = Reel(c, z.width(), z.height()); how(R, f, light, st); lay(R, c, getattr(f, '__module__', '?'), unit)


def lay(R, c, name, unit, parts_=None):
    """The drawing that was taken down, with its one shadow. parts_: 'all', or 'neck': only what lies on neck and collar, cheek and hair stay as they were drawn (JOIN_PARTS)."""
    parts_ = parts_ or os.environ.get('JOIN_PARTS', 'all'); skip, lit, over = set(), set(), []; del KEPT[:-8]
    faces = R.found(); E = [r for r in (o.m.mapRect(o.a[0].getBounds()) for o in R.log if o.kind == 'eye' and o.name == 'drawPath') if r.height() * 236 / 14 / unit > LEAST * 1.6]; lost = [r for r in E if not any(q['clip'].getBounds().contains(r.centerX(), r.centerY()) for q in faces)]
    if len(lost) > 3: say(f'{name}: somebody has eyes but no face that could be recognised; no shadow of the head')
    for F in faces:
        if 'side' in str(F['who']): continue                                                  # a profile has its own shadow under the jaw (faceside.py)
        try: H = Head(R, F)
        except Exception as e: say(f"{name}, {F['who'] or 'a face'}: {e!r}"); continue
        if H.unit * HEAD / unit < LEAST: continue
        try: H.dark, H.soft = dark(R, H); q = shape(R, H, band=parts_ == 'all')
        except Exception as e: say(f"{name}, {F['who'] or 'a face'}: {e!r}"); continue
        KEPT.append(H)
        if q is None: continue
        lit |= old(R, H); over.append((H, q))
        if parts_ == 'all': skip |= strips(R, H); lit |= cheek(R, H) if not PALE else set()
    if not over: R.play(c); return
    up = lambda o: _rgb(o.pal[_base(o.key)]) if o.n in lit else None; R.play(c, up, skip=skip)
    for H, q in over:                                                                         # on a sheet of its own, cut out once: strokes that are each cut off at a soft edge let the hair behind the neck shine through as a hair line
        n0 = c.getSaveCount(); b = q.getBounds().makeOutset(2, 2); c.save(); c.setMatrix(skia.Matrix()); c.clipRect(b); c.saveLayer(b, None)
        try: R.some(c, b, H.dark, skip=skip); c.setMatrix(skia.Matrix()); c.saveLayer(b, skia.Paint(BlendMode=skia.BlendMode.kDstIn)); c.drawPath(q, skia.Paint(AntiAlias=True, Color=0xFFFFFFFF)); c.restore()
        except Exception as e: say(f"{name}, {H.F['who'] or 'a face'}: {e!r}"); c.clear(0)            # the pass never stops the film: then this head keeps its own shadow
        c.restoreToCount(n0)


NOTE, KEPT = [], []                                    # for looking: what did not work, the heads of the last drawings


def dark(R, H):
    """The same stroke in the shadow of the head. Hair, eyes and lines stay, and so does the skin of whatever was painted after the head and lies outside of the face: a hand before the neck is nearer to the light. The tone is the one with which this drawing shades the same thing near the neck."""
    at, F, (cx, cy) = H.F['at'], H.F['clip'], H.chin; best = {}
    for o in R.log:
        if o.pal is None or o.kind not in SHADED or not (o.tone == 2 and o.key[-1] == '2' or o.key[-1] == '*') or o.name != 'drawPath' or o.plane: continue
        a, b, c, d = H.bounds(o); a, b, c, d = max(a, cx - 60), max(b, cy - 90), min(c, cx + 120), min(d, cy + 90); k = _base(o.key), id(o.pal) if o.kind != 'skin' else 0
        if c > a and d > b and (c - a) * (d - b) > best.get(k, (0,))[0]:
            p = next((x for x in (*o.a, *o.k.values()) if isinstance(x, skia.Paint)), None); lit = _rgb(o.pal.get(k[0])); v = p.getColor() & 0xffffff
            s2 = _rgb(o.pal.get(k[0] + '2'))
            if p.getAlpha() > 250 and lit is not None and _light(v) < .93 * _light(lit) and (s2 is None or max(abs((v >> i & 255) - (s2 >> i & 255)) for i in (0, 8, 16)) < 42): best[k] = (c - a) * (d - b), v      # not the blue of a lamp or a tear that is mixed with skin
    hands = [skia.Rect.MakeLTRB(*H.bounds(o)) for o in R.log[at:] if o.kind == 'skin' and o.tone == 1 and o.name == 'drawPath' and not any(q is F for q in o.clip)]; hands = [r for r in hands if r.width() * r.height() > 260]; held = {}; shared = lambda p, r: max(0., min(p.right(), r.right()) - max(p.left(), r.left())) * max(0., min(p.bottom(), r.bottom()) - max(p.top(), r.top()))
    def holds(o):
        """A kerchief, a letter, a fan: cloth that was painted after the head and lies for a good part where a hand lies."""
        if o.n not in held:
            r = skia.Rect.MakeLTRB(*H.bounds(o)); held[o.n] = any(shared(h, r) > .3 * r.width() * r.height() for h in hands)
        return held[o.n]
    def colour(o):
        if o.pal is None or o.kind not in SHADED or o.kind == 'skin' and o.n > at and not any(q is F for q in o.clip): return None
        if hands and o.n > at and o.kind != 'skin' and o.name == 'drawPath' and holds(o): return None
        k = _base(o.key); v = best.get((k, id(o.pal) if o.kind != 'skin' else 0), (0, _rgb(o.pal.get(k + '2'))))[1]; return None if v is None or o.key.endswith('3') and o.kind != 'skin' else v
    f = next((o for o in R.log[max(0, at - 6):at][::-1] if o.kind == 'skin' and o.tone == 1 and o.pal), None); v = f and colour(f); return colour, _light(v) / max(1, _light(_rgb(f.pal[_base(f.key)]))) if v is not None and f else .6      # and how light the shadow is beside the lit skin


def _light(v): return .30 * (v >> 16 & 255) + .59 * (v >> 8 & 255) + .11 * (v & 255)


# ---------------------------------------------------------------- what is left out
def strips(R, H):
    """The shadow that the hair throws on the forehead as a copy of its own edge: skin shade inside the face that begins above the hairline or stands between two strokes of hair. Nose, eye sockets and cheek stay."""
    F = H.F['clip'].getBounds(); same = lambda q: max(abs(x - y) for x, y in zip(q.getBounds(), F)) < 1.5; seen, out = {}, set(); L = [o for o in R.log[H.F['at'] - 60 if H.F['at'] > 60 else 0:] if o.name.startswith('draw')]
    for i, o in enumerate(L):
        if o.kind != 'skin' or o.tone != 2 or o.plane or o.name != 'drawPath' or not o.clip or o.n < H.F['at'] - 60: continue
        if not any(seen.setdefault(id(q), same(q)) for q in o.clip): continue
        if H.bounds(o)[1] < 8 or any(q.kind == 'hair' for q in L[max(0, i - 2):i]) and any(q.kind == 'hair' for q in L[i + 1:i + 3]): out.add(o.n)
    return out


def cheek(R, H):
    """The pale plane on the near cheek and whatever pale piece lies on it: the band along the jaw takes their place."""
    L = [o for o in R.log[H.F['at']:H.F['at'] + 400] if o.kind == 'skin' and o.name == 'drawPath' and o.clip and (o.plane or o.key[-1] == '*')]; near = float(H.J[:, 0].max()); out = {o.n for o in L if o.plane and H.bounds(o)[3] - H.bounds(o)[1] > 38 and H.bounds(o)[2] > near - 26}; box = [H.bounds(o) for o in L if o.n in out]
    for o in L:
        a, b, c, d = H.bounds(o)
        if o.n not in out and any(a > x0 - 6 and b > y0 - 6 and c < x1 + 6 and d < y1 + 6 for x0, y0, x1, y1 in box) and a > H.chin[0] + 26 and b > 36: out.add(o.n)
    return out


def old(R, H):
    """The shadow that was drawn on the neck of somebody who is seen from the front and wears a collar: it goes back to the lit tone, ours takes its place."""
    out = set(); (cx, cy), (x0, y0, x1, y1) = H.chin, H.ear
    for o in R.log[:H.F['at']] if H.front and not H.bare else ():
        if o.kind != 'skin' or not (o.tone == 2 or o.key.endswith('*')) or o.name != 'drawPath': continue
        a, b, c, d = H.bounds(o)
        if d < y1 + 6 or d < cy - 40 or b > cy + 70 or c < cx - 60 or a > cx + 60 or d - b > 330: continue               # the ear itself, an arm, a breast
        out.add(o.n)
    return out


BAND, LONG, DEEP, PALE = 5.6, 44., 20., os.environ.get('JOIN_PALE', '0') != '0'                       # breadth of the band inside the face; how far the shadow of the head reaches below the jaw; at most so far over a collar (units)


def lie(R, H, z=3., box=(-150., 20., 160., 300.)):
    """What the shadow falls on, read off a small map of the drawing. For every column: where the cloth begins under the jaw, how much of the person lies above it (units). And how far to the near side the shadow goes that was drawn on the neck, row by row under the ear."""
    import cv2
    k, t, first = codes(R, H, box, z); X = lambda x: int(round((x - box[0]) * z)); Y = lambda y: int(round((y - box[1]) * z)); h, w = k.shape
    f = np.zeros(k.shape, np.uint8); cv2.fillPoly(f, [np.round((H.K - (box[0], box[1])) * z).astype(np.int32)], 1); on = np.isin(k, CLOTH[:-1]) & (f == 0); skin = (k == labels.N['skin']) & (f == 0) & first
    xs = np.arange(H.chin[0] - 70, H.chin[0] + 150, 1.); top, neck, air = np.full(len(xs), np.nan), np.zeros(len(xs)), np.zeros(len(xs)); need = max(3, int(2.2 * z))
    for i, x in enumerate(xs):
        c = X(x)
        if not 1 < c < w - 2: continue
        b = np.flatnonzero(f[:, c]); a = b[-1] + 1 if len(b) and b[-1] > Y(H.chin[1] - 75) else Y(H.chin[1] - 45); run = np.convolve(on[a:, c].astype(int), np.ones(need, int), 'valid') if h - a > need else np.zeros(0); g = np.flatnonzero(run == need)
        if len(g): e = a + int(g[0]); top[i] = e / z + box[1]; neck[i] = skin[a:e, c].sum() / z; air[i] = (k[a:e, c] == 0).sum() / z
    side = []                                                                                                          # (y, x): where the shadow that is drawn on the neck ends beside lit skin
    for y in np.arange(H.ear[3] + 3, H.ear[3] + 60, 1.):
        r = Y(y); q = np.flatnonzero(f[r]) if r < h else []
        if not len(q) or q[-1] + 5 >= w: continue
        a = q[-1] + 3; dark_ = skin[r] & (t[r] == 2)
        if not dark_[a:a + 4].any(): continue
        a += int(np.argmax(dark_[a:a + 4])); e = np.flatnonzero(~dark_[a:]); e = a + (int(e[0]) if len(e) else 0); x = e / z + box[0]; lit = skin[r, e + 2:e + 8] & (t[r, e + 2:e + 8] == 1)
        if side and abs(side[-1][1] - x) > 7: break
        side.append((y, x, len(lit) > 3 and lit.mean() > .6))
    return xs, top, neck, air, np.array(side), (k, t, first, f, box, z)


def longest(x, on):
    """The longest run of columns: (first, last), small gaps forgiven."""
    i = np.flatnonzero(on)
    if not len(i): return None
    r = max(np.split(i, np.flatnonzero(np.diff(i) > 3) + 1), key=len); return float(x[r[0]]), float(x[r[-1]])


def edge_of(x, y, on, x0):
    """The upper edge of the cloth as one calm line: from the column under the chin outwards, never steeper than 1.3."""
    i = np.flatnonzero(on & ~np.isnan(y)); m = np.array([np.median(y[max(0, k - 4):k + 5][~np.isnan(y[max(0, k - 4):k + 5])]) if (~np.isnan(y[max(0, k - 4):k + 5])).any() else np.nan for k in range(len(x))]); s = int(i[np.abs(x[i] - x0).argmin()]); out = np.empty(len(x)); out[s] = m[s]
    for k, d in ((range(s + 1, len(x)), -1), (range(s - 1, -1, -1), 1)):
        for j in k: p = out[j + d]; out[j] = p if np.isnan(m[j]) else min(p + 1.3, max(p - 1.3, m[j]))
    return x, out


def shape(R, H, band=True):
    """The one shadow of this head, as a path in points of the canvas. band: with the band along the jaw inside the face."""
    with_band = band
    J, (cx, cy) = H.J, H.chin; jx = float(J[:, 0].max()); H.ear = e = H.ear or (jx + 3, 30., jx + 24, 74.)               # a face so full that it hides its ears: where they would be
    x0, y0, x1, y1 = e; w, h = x1 - x0, y1 - y0; xs, top, neck, air, side, D = lie(R, H); H.map = D; u = np.linspace(0, 1, len(J)); at = lambda P, v: np.array([np.interp(v, u, P[:, k]) for k in (0, 1)])
    n = np.stack([-np.gradient(J[:, 1]), np.gradient(J[:, 0])], 1); n /= np.maximum(1e-6, np.hypot(*n.T))[:, None]; n = np.stack([np.convolve(np.pad(n[:, k], 6, 'edge'), np.ones(13) / 13, 'valid') for k in (0, 1)], 1); n = n if n[:, 1].mean() < 0 else -n      # into the face
    # inside the face: a narrow band along the jaw. It begins in a point before the lobe and gets thinner and thinner towards the chin
    b = BAND * (.5 if H.woman else 1) * float(np.clip((H.soft - .35) / .33, .45, 1)); low = float(np.interp(-(y1 + 9), -J[::-1, 1][::-1], u)) if J[-1, 1] < y1 + 9 < J[0, 1] else .7; tip = np.array([x0 + .05 * w, y0 + .73 * h]); q = lambda v, k: tuple(at(J, v * low) + at(n, v * low) * b * k) + (0,)
    K = [(*at(J, .18 * low), 1), q(.40, .12), q(.62, .36), q(.82, .70), q(1., 1.), (float(np.interp(-(y1 - .06 * h), -J[:, 1], J[:, 0])) - .16 * b, y1 - .06 * h, 0), (*tip, 1)]; inner_ = smooth(K)
    lobe, m_ = [tuple(v) for v in smooth([(*tip, 1), (x0 + .13 * w, y0 + .84 * h, 0), (x0 + .23 * w, y0 + .945 * h, 0), (x0 + .36 * w, y1 + .3, 1)])[1:]], int(low * (len(J) - 1)); deepin = (x0 + .30 * w, y1 + 9); band = polygon(np.concatenate([inner_, lobe, [deepin], (J - n * 1.2)[int(.18 * low * len(J)):m_ + 1][::-1]]))
    # under it: the neck, and what is worn round it
    ok = ~np.isnan(top); seen = ok & (neck > 2.5); near = ok & (air < 3) & (xs > cx - 6) & (xs < cx + (18 if H.front else 60)); gap = float(np.median(neck[near][:30])) if near.any() else 99.; deep = float(np.clip(LONG - gap, 0, DEEP)); H.bare = gap > 32; H.at = dict(gap=gap, deep=deep, low=low)
    if H.bare: under = None       # a bare neck keeps the shadow that was drawn for it: only its beginning is ours
    else:
        yc = lambda x: float(np.interp(x, xs[ok], top[ok])); far = tuple(at(H.Jl, .55)); a, z = longest(xs, seen) or (cx - 30., x0 + .5 * w); rx, ry = edge_of(xs, top, near | seen, cx + 10); rim = lambda x: float(np.interp(x, rx, ry))      # rim: the upper edge of what is worn round the neck, without leaps to other pieces of cloth
        if H.front:                                                                                                    # one edge from the far side of the jaw over neck and collar to the near side
            X, f_ = z - cx, a + .24 * (cx - a); P = [(z + 9, rim(z + 9) + .9 * deep), (cx + .62 * X, rim(cx + .62 * X) + 1.02 * deep), (cx + .20 * X, rim(cx + .20 * X) + .92 * deep), (cx - .30 * X, rim(cx - .30 * X) + .56 * deep), (f_, rim(f_)), (.45 * f_ + .55 * at(H.Jl, .40)[0], .45 * rim(f_) + .55 * at(H.Jl, .40)[1]), (*(at(H.Jl, .40) + (3, -6)), 0)][:7]; P = [q_[:2] for q_ in P]; right = [(x0 + .60 * w, y1 + 3), (z + 9, rim(z + 9) - 12)]; left = [(cx, cy - 20)]
        else:
            left = [(cx - 80, rim(cx - 40)), (cx - 80, cy - 30), far]; z = max(z, cx + 55.); X = z - cx; xh = x0 + .5 * w
            if len(side): m, c_ = np.polyfit(side[-24:, 0], side[-24:, 1], 1) if len(side) > 9 else (0., side[-1][1]); xh = float(np.clip(m * rim(side[-1][1]) + c_, side[-1][1] - 12, side[-1][1] + 12))      # on the neck ours ends where the drawn one ends: a lit nape stays lit
            right = [(xh - 10, yc(xh) - 9)] + [(v, yc(v) + .5) for v in np.linspace(xh - 7, max(xh, z), 8)]
            P = [(z + 16, rim(z + 16) - 1), (z + 2, rim(z + 2) + .55 * deep), (cx + .72 * X, rim(cx + .72 * X) + .95 * deep), (cx + .42 * X, rim(cx + .42 * X) + .98 * deep), (cx + .12 * X, rim(cx + .12 * X) + .72 * deep), (cx - 18, rim(cx - 18) + .36 * deep), (cx - 44, rim(cx - 40) + .04 * deep)]
        H.at.update(xh=P[0][0] if H.front else xh, a=a, z=z, rows=len(side)); under = np.concatenate([[lobe[-1]], right, smooth([(x, y, 0) for x, y in P]), left, [(cx, cy)], J[:m_ + 1], [deepin]])
    face_ = moved(H.F['clip'], H.i); q_ = band if under is None else pen._op(pen._op(polygon(under), face_, skia.PathOp.kDifference_PathOp, lambda a: a), band, skia.PathOp.kUnion_PathOp, lambda a: a)
    if not with_band: q_ = None if under is None else pen._op(polygon(under), face_, skia.PathOp.kDifference_PathOp, lambda a: a)
    H.path = q_; return None if q_ is None else moved(q_, H.m)


if ON: _install(); _wrap_skull()
