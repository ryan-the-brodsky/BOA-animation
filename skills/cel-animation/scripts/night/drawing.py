"""A drawing, taken down as filled shapes instead of being painted at once.

Why: only so can a face in it move while everything else stays exactly where it is, and only so are the lines
sharp in a wide shot and in a close-up. A drawing is a file in people/, places/ or things/:

    NAME.py      def draw(c, state): ...      c takes the calls of a skia canvas, so the drawing kit works on it
    NAME.png     a picture with a clear background from any program. NAME.json tells the places (see Night.md).
                 It is held as it is: its face cannot act. NAME.STATE.png is the same drawing in another state,
                 NAME.front.png the arms that lie on a table

What the canvas knows beyond skia:

    c.head(crown, chin)            two points: the top of the skull without the hair, and the lowest point of the chin. Every size is measured
                                   from them. Draw the head upright and tilt the canvas: then the tool knows the tilt too
    with c.part("face"): ...       what this belongs to. PARTS below says what each part does
    with c.arm("left", (150, 365), (240, 480), (300, 610)): ...      an arm, and where it begins, bends and ends. Draw it however you like: only so do the checks know it is there. c.arm("right") alone: one does not see it
                                   lies="before" or "behind" (its own trunk), or two words, one for the upper arm and one for the forearm: wherever arm and trunk lie over each other the gate "ownlimbs" compares it with the paint
    with c.neck((0, 80), (0, 200), seen="behind"): ...      a neck: the middle under the skull, the pit between the collar bones (from behind: where the shoulders begin), and from where one sees it (front, side, behind). Its skin is drawn under it: then a ruler can say how long and
                                   how wide it is. c.neck(seen="covered"): hair, a collar or a scarf hides it
    c.hand(arm, side, fingers, thumb)      for the gate: whose hand is it, does the thumb sit on the right side?
    with c.hand("left", "back", (0, 1), (1, .2), kind="rests on an edge", wrist=(x, y), joints={"index": [(x, y), ...], ...}): ...      and what is drawn under it is this hand: then a ruler can say whether anybody has such a hand
    c.feet((x, y), ...)            where the feet stand. A person without feet must be cut by the frame or hidden by a table
    c.grip(x, y)                   where a hand holds this thing, or where this person's hand holds something
    c.zoom                         points of the picture for one unit of the drawing. For lines that stay equally thin: 3 / c.zoom ** .6
"""
import ast
import importlib.util
import json
import math
import sys
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk


class Wrong(ValueError):
    """Something cannot be understood. The text says where, and what to write instead."""


LINEAR = sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kNone)
KIT = Path(__file__).resolve().parents[2] / "assets" / "kit"
PARTS = dict(
    body="never moves",
    face="skin, nose, lines of the lids, ears, folds: bends with mouth, lids, brows and smile",
    eye="the white of ONE eye first, then what lies on it. The lid covers it. One block for each eye",
    iris="iris, pupil and the light in it: moves when the eye looks somewhere",
    lid="how the closed lid looks. Seen only as far as the lid is down. Not needed: then it gets the paint of the skin",
    brow="ONE brow, its shape first, then the hairs. One block for each brow",
    mouth="the line between the shut lips first, then what belongs to it. Gives way to the open mouth",
    hair="hair, hat, glasses, earrings: turn with the head and do not bend",
    front="arms and hands that lie on a table: laid down after the layer that hides the body",
    armL="the left arm, of a take or drawn under c.arm (the kit's p.arm does it by itself): seen once more in front of a counter when the hand is over it",
    armR="the right arm",
)
HEAD = {"face", "eye", "iris", "lid", "brow", "mouth", "hair"}


class Op:
    """One step of a drawing: a filled shape, a picture, some letters, or the begin and the end of a layer."""

    def __init__(self, kind, part, block, clips, paint=None, path=None, what=None, matrix=None):
        self.kind, self.part, self.block, self.clips = kind, part, block, clips
        self.paint, self.path, self.what, self.matrix = paint, path, what, matrix
        self.lines = self.role = None                          # the shape as points, only for what a face bends, and its work in the face


class Clip:
    def __init__(self, path, how, part):
        self.path, self.how, self.part, self.lines = path, how, part, None


class Canvas:
    """Writes down what is drawn on it."""

    def __init__(self, base=None, zoom=1.):
        self.zoom, self.ops, self.places, self.axes = zoom, [], {}, ((1., 0., 0.), (0., 1., 0.), (0., 0., 1.))
        self._matrix, self._clips, self._saved = _copy(base or sk.Matrix()), (), []
        self._part, self._block, self._blocks = "body", 0, 0

    # ---------------------------------------------------------------- the places
    @contextmanager
    def part(self, name):
        if name not in PARTS:
            raise ValueError(f"no part is called {name!r}. There are: {', '.join(PARTS)}")
        old = self._part, self._block
        self._blocks += 1
        self._part, self._block = name, self._blocks
        try:
            yield self
        finally:
            self._part, self._block = old

    def _spot(self, p):
        q = self._matrix.mapXY(float(p[0]), float(p[1]))
        return np.array((q.x(), q.y()))

    def head(self, crown, chin, **mouth):
        """Two points. mouth: pen= thickness of the line round the open mouth, inside= teeth= tongue= its colours."""
        if "pen" in mouth:
            mouth["pen"] = self._matrix.mapRadius(float(mouth["pen"]))
        o, d = self._spot((0, 0)), self._spot((0, 1))
        self.places["head"] = dict(crown=self._spot(crown), chin=self._spot(chin), down=(d - o) / (np.hypot(*(d - o)) or 1.), **mouth)

    def see(self, right, down, deep=0.):
        """A point of a solid thing that somebody wears (worn.py), as one sees it from here. deep: towards the back of the head."""
        x, y, _ = np.array((right, down, deep), float) @ np.array(self.axes, float)
        return float(x), float(y)

    def away(self, right, down, deep=0.):
        """How much farther from us than the middle is this point? More than nothing: on the far side, there the head may hide it."""
        return float(np.array((right, down, deep), float) @ np.array(self.axes, float)[:, 2])

    def arm(self, side, begins=None, bends=None, ends=None, lies=None):
        """side: "left" or "right" of the person; whoever has more of them gives them names ("third", "tentacle 2"). Then the points of shoulder, elbow and wrist. Without them this arm is not to be seen.
        What is drawn under `with` belongs to the arm, the rest is trunk: so it can be measured whether the arm begins at the edge of the trunk or in the middle of the chest.
        lies: "before" or "behind" the own trunk, or a word for the upper arm and one for the forearm, ("before", "behind")."""
        two = (lies, lies) if lies is None or isinstance(lies, str) else tuple(lies)
        if len(two) != 2 or set(two) - {None, "before", "behind"}:
            raise ValueError(f'c.arm("{side}", lies={lies!r}): "before" or "behind", or two of these words, for the upper arm and the forearm')
        self.places.setdefault("lies", {})[str(side)] = two
        if begins is not None and (bends is None or ends is None):
            raise ValueError(f'c.arm("{side}", ...) needs three points: where the arm begins, bends and ends')
        self.places.setdefault("arms", {})[str(side)] = None if begins is None else {k: self._spot(p) for k, p in (("shoulder", begins), ("elbow", bends), ("wrist", ends))}
        return self._limb(str(side))

    @contextmanager
    def _limb(self, side, of=None):
        with self.part("front" if self._part == "front" else {"left": "armL", "right": "armR"}.get(of or side, "body")):      # an arm that lies on a table stays in front of it
            self.places.setdefault("drawn", {})[side] = self._block      # which strokes are this arm
            yield self

    def hand(self, arm, side, fingers, thumb, at=None, kind=None, wrist=None, joints=None):
        """arm: 'left' or 'right', of the person. side: do we see the 'back' or the 'palm'? fingers, thumb: directions (x, y), y goes down.
        kind: what it does: rests on an edge, lies flat, lies on somebody, holds another hand, holds a thin thing, holds a thick thing, open and relaxed, points, fist. wrist: its middle. joints: of each finger that one sees knuckle, middle
        joint, last joint and tip, the thumb is called "thumb"; None for a point that is hidden. What is drawn under `with` belongs to the hand: its skin, its shade, its lines, what it holds."""
        o = self._spot((0, 0))
        spots = {f: [None if p is None else self._spot(p) for p in P] for f, P in (joints or {}).items()}
        self.places.setdefault("hands", []).append(dict(arm=arm, side=side, fingers=self._spot(fingers) - o, thumb=self._spot(thumb) - o, at=None if at is None else self._spot(at), kind=kind, wrist=None if wrist is None else self._spot(wrist), joints=spots))
        return self._limb(f"{arm} hand", arm)

    def neck(self, skull=None, pit=None, seen="front"):
        """skull: the middle of the neck where it goes under the skull. pit: where it ends between the shoulders. seen: "front", "side", "behind", or "covered" without points. What is drawn under `with` is its skin."""
        if seen not in ("front", "side", "behind", "covered") or (seen != "covered") != (skull is not None and pit is not None):
            raise ValueError('c.neck((x, y) under the skull, (x, y) between the shoulders, seen="front", "side" or "behind"), or c.neck(seen="covered")')
        self.places["neck"] = None if seen == "covered" else dict(skull=self._spot(skull), pit=self._spot(pit), seen=seen)
        return self._limb("neck")

    def feet(self, *spots):
        self.places["feet"] = [self._spot(p) for p in spots]

    def grip(self, x, y):
        self.places["grip"] = self._spot((x, y))

    # ---------------------------------------------------------------- what skia calls these things
    def save(self):
        self._saved.append((_copy(self._matrix), self._clips, False))
        return len(self._saved)

    def saveLayer(self, bounds=None, paint=None, *_):
        self._saved.append((_copy(self._matrix), self._clips, True))
        self.ops.append(Op("layer", self._part, self._block, self._clips, sk.Paint(paint) if paint else sk.Paint()))
        self._clips = ()                                       # they cut the layer as a whole
        return len(self._saved)

    def restore(self):
        self._matrix, self._clips, layer = self._saved.pop()
        if layer:
            self.ops.append(Op("end", self._part, self._block, ()))

    def getSaveCount(self):
        return len(self._saved) + 1

    def restoreToCount(self, n):
        while len(self._saved) + 1 > n:
            self.restore()

    def translate(self, x, y):
        self._matrix.preTranslate(float(x), float(y))

    def scale(self, x, y):
        self._matrix.preScale(float(x), float(y))

    def rotate(self, degrees, x=0., y=0.):
        self._matrix.preRotate(float(degrees), float(x), float(y))

    def concat(self, m):
        self._matrix.preConcat(m)

    def getTotalMatrix(self):
        return _copy(self._matrix)

    def setMatrix(self, m):
        self._matrix = _copy(m)

    def _placed(self, path):
        q = sk.Path(path)
        q.transform(self._matrix)
        return q

    def clipPath(self, path, *how):
        way = next((h for h in how if isinstance(h, sk.ClipOp)), sk.ClipOp.kIntersect)
        self._clips += (Clip(self._placed(path), way, self._part),)

    def clipRect(self, rect, *how):
        self.clipPath(_path("addRect", _box(rect)), *how)

    def drawPath(self, path, paint):
        paint = sk.Paint(paint)
        if paint.getStyle() != sk.Paint.Style.kFill_Style:     # a stroke becomes the shape of its line
            line = sk.Path()
            if paint.getStrokeWidth() <= 0:
                paint.setStrokeWidth(1)
            paint.getFillPath(path, line)
            path = line
            paint.setStyle(sk.Paint.Style.kFill_Style)
        if paint.getShader():                                  # the texture stays with the paper, it does not bend with the skin
            paint = _textured(paint, paint.getShader().makeWithLocalMatrix(self._matrix))
        self.ops.append(Op("fill", self._part, self._block, self._clips, paint, self._placed(path)))

    def drawRect(self, rect, paint):
        self.drawPath(_path("addRect", _box(rect)), paint)

    def drawOval(self, rect, paint):
        self.drawPath(_path("addOval", _box(rect)), paint)

    def drawCircle(self, *a):
        x, y, r, paint = a if len(a) == 4 else (*a[0], *a[1:])
        self.drawPath(_path("addCircle", float(x), float(y), float(r)), paint)

    def drawRoundRect(self, rect, rx, ry, paint):
        self.drawPath(_path("addRoundRect", _box(rect), float(rx), float(ry)), paint)

    def drawLine(self, *a):
        x0, y0, x1, y1, paint = a if len(a) == 5 else (*a[0], *a[1], a[2])
        line, paint = sk.Path(), sk.Paint(paint)
        line.moveTo(float(x0), float(y0))
        line.lineTo(float(x1), float(y1))
        paint.setStyle(sk.Paint.Style.kStroke_Style)
        self.drawPath(line, paint)

    def drawPaint(self, paint):
        self.drawPath(_path("addRect", sk.Rect.MakeLTRB(-2e4, -2e4, 2e4, 2e4)), paint)

    def drawImage(self, image, x=0, y=0, *rest):
        m = _copy(self._matrix)
        m.preTranslate(float(x), float(y))
        paint = next((sk.Paint(r) for r in rest if isinstance(r, sk.Paint)), sk.Paint(AntiAlias=True))
        self.ops.append(Op("image", self._part, self._block, self._clips, paint, _path("addRect", sk.Rect.MakeWH(image.width(), image.height())), image, m))
        self.ops[-1].path.transform(m)

    def drawString(self, text, x, y, font, paint):
        m = _copy(self._matrix)
        m.preTranslate(float(x), float(y))
        w, h = font.measureText(text), font.getSize()
        self.ops.append(Op("text", self._part, self._block, self._clips, sk.Paint(paint), _path("addRect", sk.Rect.MakeLTRB(0, -h, w, h * .3)), (text, font), m))
        self.ops[-1].path.transform(m)

    def __getattr__(self, name):
        raise AttributeError(name if name.startswith("_") else f"this canvas does not know {name}(). Move it with translate, scale, rotate, concat. Draw with drawPath, drawCircle, drawOval, drawRect, "
                             "drawRoundRect, drawLine, drawImage, drawString; cut with clipPath, clipRect; saveLayer for see-through groups")


def _copy(m):
    return sk.Matrix.Concat(sk.Matrix(), m)


def _textured(paint, shader):
    """The same paint with another texture. Not with setShader(): that packs and unpacks the whole picture, a third of a second for each stroke."""
    p = sk.Paint(Shader=shader, Color=paint.getColor(), AntiAlias=paint.isAntiAlias())
    p.setBlendMode(paint.getBlendMode())
    for name in ("MaskFilter", "ColorFilter", "ImageFilter"):
        v = getattr(paint, f"get{name}")()
        if v:
            getattr(p, f"set{name}")(v)
    return p


def _box(r):
    """A copy of a box. Boxes and points may also be given as plain numbers."""
    return sk.Rect.MakeLTRB(*(r if isinstance(r, (tuple, list)) else (r.left(), r.top(), r.right(), r.bottom())))


def _path(call, *a):
    p = sk.Path()
    getattr(p, call)(*a)
    return p


# -------------------------------------------------------------------- shapes as points
GIANT = 4000                                                   # steps, forty heads. An edge as long as this is on no figure: it is the box out of which "everything but the face" was cut


def outlines(path, step):
    """A path as arrays of points, none further apart than step. Only points can be bent. A giant edge stays in one piece: it once got a quarter of a million points in every drawing, and a check took half an hour."""
    out, now, walk = [], [], sk.Path.Iter(path, True)
    V = sk.Path.Verb
    while True:
        verb, p = walk.next()
        if verb == V.kDone_Verb:
            break
        if verb == V.kClose_Verb:
            continue
        q = [(v.x(), v.y()) for v in p]
        if verb == V.kMove_Verb:
            if len(now) > 2:
                out.append(np.array(now))
            now = [q[0]]
            continue
        n = max(1, math.ceil(sum(map(math.dist, q, q[1:])) / step))
        n = n if n < GIANT else 1
        if n == 1:                                             # most pieces are short: then only the end counts
            now.append(q[-1])
            continue
        q, t = np.array(q), np.arange(1, n + 1)[:, None] / n
        if verb == V.kLine_Verb:
            now.extend(q[0] + (q[1] - q[0]) * t)
        elif verb == V.kCubic_Verb:
            now.extend(q[0] * (1 - t) ** 3 + 3 * q[1] * (1 - t) ** 2 * t + 3 * q[2] * (1 - t) * t * t + q[3] * t ** 3)
        else:
            w = walk.conicWeight() if verb == V.kConic_Verb else 1.
            a, b, d = (1 - t) ** 2, 2 * w * t * (1 - t), t * t
            now.extend((q[0] * a + q[1] * b + q[2] * d) / (a + b + d))
    if len(now) > 2:
        out.append(np.array(now))
    return out


def filled(lines, like=None):
    """Arrays of points as a path."""
    p = sk.Path()
    for q in lines:
        p.addPoly([tuple(v) for v in np.asarray(q, float).tolist()], True)
    if like is not None:
        p.setFillType(like.getFillType())
    return p


# -------------------------------------------------------------------- back on a real canvas
def cut(c, clips):
    for q in clips:
        c.clipPath(q.path, q.how, True)


def play(c, ops):
    """Paint the steps of a drawing. An op may also be a function that paints something itself."""
    held = None                                                # neighbours that are cut by the same shapes share the cut: that saves most of the time

    def let_go():
        nonlocal held
        if held:
            c.restore()
        held = None
    for op in ops:
        if callable(op):
            let_go()
            op(c)
        elif op.kind == "layer":
            let_go()
            c.save()
            cut(c, op.clips)
            c.saveLayer(None, op.paint)
        elif op.kind == "end":
            let_go()
            c.restore()
            c.restore()
        else:
            if op.clips is not held:
                let_go()
                if op.clips:
                    c.save()
                    cut(c, op.clips)
                    held = op.clips
            if op.kind == "fill":
                c.drawPath(op.path, op.paint)
                continue
            c.save()
            c.concat(op.matrix)
            if op.kind == "image":
                c.drawImage(op.what, 0, 0, sk.SamplingOptions(sk.FilterMode.kLinear, sk.MipmapMode.kLinear), op.paint)
            else:
                c.drawString(op.what[0], 0, 0, op.what[1], op.paint)
            c.restore()
    let_go()


def extent(ops):
    """The box round everything that is seen of these steps, or None."""
    box = None
    for op in ops:
        if op.path is None:
            continue
        b = op.path.computeTightBounds() if op.kind == "fill" else op.path.getBounds()
        b = _box(b)
        if not all(b.intersect(q.path.getBounds()) for q in op.clips if q.how == sk.ClipOp.kIntersect) or b.isEmpty():
            continue
        if box is None:
            box = b
        else:
            box.join(b)
    return box


class Plate:
    """A picture that is laid down again and again. It knows where it belongs: (x, y) in points of the frame, k pixels for each point."""

    def __init__(self, image, x, y, k):
        self.image, self.x, self.y, self.k = image, x, y, k

    def lay(self, c, paint=None):
        c.save()
        c.translate(self.x, self.y)
        c.scale(1 / self.k, 1 / self.k)
        c.drawImage(self.image, 0, 0, LINEAR, paint)
        c.restore()


def surface(w, h):
    return sk.Surface.MakeRasterN32Premul(max(1, int(w)), max(1, int(h)))


def sheet_for(box, room, k):
    """The part of the box that can be seen, on whole pixels. Whole pixels, because a held drawing that lies between two pixels is a soft drawing."""
    b = _box(box)
    if not b.intersect(room):
        return None
    x0, y0 = math.floor(b.left() * k), math.floor(b.top() * k)
    return x0, y0, math.ceil(b.right() * k) - x0, math.ceil(b.bottom() * k) - y0


def plate(ops, matrix, room, k, box=None):
    """The steps of a drawing as a plate. matrix: from the drawing to the frame. room: the part of the frame that is needed. box: how large it is, if one of the steps cannot say it (a head that acts)."""
    box = extent(ops) if box is None else box
    s = sheet_for(matrix.mapRect(box), room, k) if box is not None else None
    if s is None:
        return None
    f = surface(*s[2:])
    c = f.getCanvas()
    c.translate(-s[0], -s[1])
    c.scale(k, k)
    c.concat(matrix)
    play(c, ops)
    return Plate(f.makeImageSnapshot(), s[0] / k, s[1] / k, k)


def visible(ops, parts, matrix, room, k, box=None):
    """Of a whole drawing only what one sees of these parts: everything that is painted over them later takes its piece away. box: as for plate."""
    box = extent(ops) if box is None else box
    s = sheet_for(matrix.mapRect(box), room, k) if box is not None else None
    if s is None:
        return None
    groups, deep = [], 0
    for o in ops:
        mine = getattr(o, "part", None) in parts
        if not groups or groups[-1][0] != mine and not deep:
            groups.append((mine, []))
        groups[-1][1].append(o)
        deep += {"layer": 1, "end": -1}.get(getattr(o, "kind", None), 0)
    f = surface(*s[2:])
    c = f.getCanvas()
    c.translate(-s[0], -s[1])
    c.scale(k, k)
    c.concat(matrix)
    seen = False
    for mine, run in groups:
        if not mine and not seen:
            continue
        seen = True
        c.saveLayer(None, sk.Paint(BlendMode=sk.BlendMode.kSrcOver if mine else sk.BlendMode.kDstOut))
        play(c, run)
        c.restore()
    return Plate(f.makeImageSnapshot(), s[0] / k, s[1] / k, k) if seen else None


def skin_of(ops, part, colour):
    """The skin of one arm, a hand or a hand with a bare arm: (its shape, how wide its line is). Nothing if this arm has no skin of that colour, for example in a glove."""
    want, out, wide = int(colour, 16), None, 0.
    for o in ops:
        if getattr(o, "part", None) != part or o.kind != "fill":
            continue
        if o.paint.getStyle() != sk.Paint.kFill_Style:
            wide = max(wide, o.paint.getStrokeWidth())
        elif o.paint.getColor() & 0xffffff == want:
            p = o.path
            for q in o.clips:
                p = sk.Op(p, q.path, sk.PathOp.kIntersect_PathOp if q.how == sk.ClipOp.kIntersect else sk.PathOp.kDifference_PathOp) or p
            out = p if out is None else sk.Op(out, p, sk.PathOp.kUnion_PathOp) or out
    return (out, wide) if out is not None and not out.isEmpty() else None


def cut_to(p, shape, wide, matrix):
    """Of a plate only what lies inside a shape of the drawing, with the line round it. wide: how wide that line is."""
    f = surface(p.image.width(), p.image.height())
    c = f.getCanvas()
    c.drawImage(p.image, 0, 0)
    c.saveLayer(None, sk.Paint(BlendMode=sk.BlendMode.kDstIn))
    c.scale(p.k, p.k)
    c.translate(-p.x, -p.y)
    c.concat(matrix)
    c.drawPath(shape, sk.Paint(AntiAlias=True))
    c.drawPath(shape, sk.Paint(AntiAlias=True, Style=sk.Paint.kStroke_Style, StrokeWidth=1.15 * wide, StrokeJoin=sk.Paint.kRound_Join))
    c.restore()
    return Plate(f.makeImageSnapshot(), p.x, p.y, p.k)


def together(plates):
    """Several plates with the same number of pixels for a point as one."""
    k = plates[0].k
    x0, y0 = (min(getattr(p, a) for p in plates) for a in "xy")
    w, h = (max(round((getattr(p, a) - o) * k) + getattr(p.image, b)() for p in plates) for a, o, b in (("x", x0, "width"), ("y", y0, "height")))
    f = surface(w, h)
    for p in plates:
        f.getCanvas().drawImage(p.image, round((p.x - x0) * k), round((p.y - y0) * k))
    return Plate(f.makeImageSnapshot(), x0, y0, k)


def over_the_hand(ops, arms, matrix, room, k):
    """What the body paints over a hand: all that comes after the last piece of these arms and is no arm of them. A thing in that hand lies behind it as well."""
    last = max((i for i, o in enumerate(ops) if getattr(o, "part", None) in arms), default=None)
    if last is None:
        return None
    deep = 0
    for i, o in enumerate(ops[:last + 1]):                     # a group that is still open at the last piece ends first
        deep += {"layer": 1, "end": -1}.get(getattr(o, "kind", None), 0)
    while deep > 0 and last + 1 < len(ops):
        last += 1
        deep += {"layer": 1, "end": -1}.get(getattr(ops[last], "kind", None), 0)
    ops, box = ops[last + 1:], None
    if any(map(callable, ops)):                                # a head that acts: it may be anywhere in the room
        back = sk.Matrix()
        matrix.invert(back)
        box = back.mapRect(room)
    return plate(ops, matrix, room, k, box)


# -------------------------------------------------------------------- files
_modules, _images = {}, {}


def open_code(file, home):
    """Run a drawing's file once. It may import the drawing kit, and the helper files that lie in the film's own folder."""
    if file not in _modules:
        for p in (str(KIT), str(home)):
            if p not in sys.path:
                sys.path.append(p)
        clash = [p.name for p in Path(home).glob("*.py") if (KIT / p.name).exists()]
        if clash:
            raise Wrong(f"{', '.join(clash)} in {home} has the same name as a file of the drawing kit. Give it another name.")
        spec = importlib.util.spec_from_file_location(f"night_drawing_{len(_modules)}_{file.stem}", file)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _modules[file] = m
    return _modules[file]


def open_picture(file):
    if file not in _images:
        _images[file] = sk.Image.open(str(file))
    return _images[file]


def find(home, kind, name):
    """The file of a drawing, code before picture, or None."""
    return next((f for f in (Path(home) / kind / f"{name}.py", Path(home) / kind / f"{name}.png") if f.exists()), None)


@lru_cache(maxsize=512)
def _names(f, changed):
    """What a file imports: [(how many folders up, or 0, [parts of the name]), ...]."""
    out = []
    for q in ast.walk(ast.parse(Path(f).read_text(encoding="utf-8"))):
        if isinstance(q, ast.Import):
            out += [(0, n.name.split(".")) for n in q.names]
        elif isinstance(q, ast.ImportFrom):
            base = q.module.split(".") if q.module else []
            out += [(q.level, base)] * bool(base) + [(q.level, [*base, n.name]) for n in q.names]
    return out


def _imported(home, f):
    """The files that a file of the film imports out of packages ("from toon import hands"): in the film, beside the file itself, or in the scripts of the skill. Not what is installed on the computer."""
    real, out = f.resolve(), []
    roots = [Path(home), real.parents[1], Path(__file__).resolve().parents[1]]
    for up, parts in _names(str(f), f.stat().st_mtime_ns):
        if up:                                                 # "from . import pen": beside this file, or in a folder of the same name that belongs to the same package
            own = real.parents[up - 1]
            where = [own, *(r / own.name for r in roots)]
        else:
            where = roots
            if len(parts) < 2 and not any((r / parts[0] / "__init__.py").exists() for r in where):      # single files are found by files_of
                continue
        out += [p for p in (next((p for w in where for p in (w.joinpath(*parts).with_suffix(".py"), w.joinpath(*parts) / "__init__.py") if p.exists()), None),) if p]
    return out


@lru_cache(4096)
def _needs(home, f, changed):
    """The files that this one needs at first hand. Looked up once for each saved version of it: for a long film the disk was asked 400 000 times."""
    if f.suffix == ".py":
        words = f.read_text(encoding="utf-8").replace(",", " ").split()
        return [p for p in Path(home).glob("*.py") if p.stem in words] + _imported(home, f)
    return [p for p in f.parent.glob(f.stem.split(".")[0] + ".*") if p.suffix in (".png", ".webp", ".json")]


def files_of(home, file):
    """The file, and every file of the film that it needs. A drawing has changed when one of these has changed."""
    out, todo = set(), [Path(file)]
    while todo:
        f = todo.pop()
        if f not in out:
            out.add(f)
            todo += _needs(home, f, f.stat().st_mtime_ns)
    return sorted(out)


class Drawing:
    """One drawing in one state. Without a file it is a grey stand-in, so that a film can be seen before it is drawn."""

    def __init__(self, home, kind, name, state=None, mirror=False, zoom=1., paint=None):
        """paint: a function that draws on the canvas, instead of a file. The drawings of a take come like this."""
        self.name, self.kind, self.mirror = name, kind, mirror
        self.reading = None                                    # what the face tool has found in it. Read once, used in every shot
        self.file = None if paint else find(home, kind, name)
        self.missing = self.file is None and paint is None
        base = sk.Matrix()
        if mirror:
            base.setScale(-1, 1)
        c = self.canvas = Canvas(base, zoom)
        self.heads = 1.
        if paint:
            paint(c)
        elif self.missing:
            (_nobody if kind == "people" else _nothing)(c, name)
        elif self.file.suffix == ".py":
            m = open_code(self.file, home)
            self.heads = float(getattr(m, "HEADS", 1.))
            if kind == "things" and not hasattr(m, "HEADS"):
                raise Wrong(f"{self.file.name} does not say how big the thing is. Write HEADS = ... (its height, 1 = the head of a grown-up, 23 cm).")
            c.axes = (state or {}).get("_axes", c.axes)        # a solid thing on a head that is turned
            if getattr(m, "SOLID", 0):
                c.places["high"] = float(m.SOLID)
            m.draw(c, {k: v for k, v in (state or {}).items() if k != "_axes"})
            if c._saved:
                raise Wrong(f"{self.file.name} saves the canvas {len(c._saved)} times more than it restores it.")
        else:
            self._from_picture(c, state or {})
        self.ops = [o for o in c.ops if o.part != "front"]
        self.front = [o for o in c.ops if o.part == "front"]
        self.places = c.places
        self.box = extent(c.ops) or sk.Rect.MakeWH(1, 1)
        if kind == "people":
            if "head" not in self.places:
                raise Wrong(f"{name} does not say where the head is. Write c.head(crown, chin) in the drawing, or \"head\" in the .json of the picture.")
            h = self.places["head"]
            self.head = float((h["chin"] - h["crown"]) @ h["down"])
            self.middle = h["crown"] + h["down"] * self.head / 2

    bare = property(lambda self: self.ops)                     # what the film machine keeps of a person, and the box its light goes by. night/by.py has its own
    about = property(lambda self: self.box)

    def _from_picture(self, c, state):
        side = self.file.with_suffix(".json")
        told = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
        self.heads = float(told.get("heads", 1.))
        words = [k if v is True else str(v) for k, v in state.items() if v]
        file = next((f for f in (self.file.with_name(f"{self.file.stem}.{w}.png") for w in words) if f.exists()), self.file)
        c.drawImage(open_picture(file), 0, 0)
        over = file.with_name(f"{file.stem}.front.png")        # arms on a table: a second picture of the same size
        if over.exists():
            with c.part("front"):
                c.drawImage(open_picture(over), 0, 0)
        if "head" in told:
            h, a = told["head"], math.radians(told["head"].get("tilt", 0))
            c.head(h["crown"], h["chin"])
            c.places["head"]["down"] = np.array((-math.sin(a) * (-1 if self.mirror else 1), math.cos(a)))
        for h in told.get("hands", ()):
            c.hand(h["arm"], h["side"], h["fingers"], h["thumb"], h.get("at"))
        for side_, arm in (told.get("arms") or {}).items():
            c.arm(side_, *(arm or ()))
            c.places.setdefault("drawn", {})[side_] = c.ops[0].block      # one picture for everything
        if told.get("feet"):
            c.feet(*told["feet"])
        if told.get("grip"):
            c.grip(*told["grip"])

    def spot(self, name):
        return self.places.get(name)


_recorded = {}


def recorded(home, kind, name, state=None, mirror=False, zoom=1.):
    """The same drawing in nearly the same size is recorded once in a run. The size goes in small steps, so the lines do not depend on who asked first."""
    zoom = 2 ** (round(math.log2(max(zoom, 1e-3)) * 8) / 8)
    k = str(home), kind, name, json.dumps(state or {}, sort_keys=True), bool(mirror), zoom
    if k not in _recorded:
        if len(_recorded) > 60:
            _recorded.pop(next(iter(_recorded)))
        _recorded[k] = Drawing(home, kind, name, state, mirror, zoom)
    return _recorded[k]


# -------------------------------------------------------------------- stand-ins
def _grey(v, a=255):
    return sk.Paint(AntiAlias=True, Color=sk.ColorSetARGB(a, v, v, v))


def font(size):
    """Some plain letters, whatever this computer has."""
    m = sk.FontMgr()
    for name in ("Helvetica", "Arial", "DejaVu Sans", "Liberation Sans", "Noto Sans"):
        t = m.matchFamilyStyle(name, sk.FontStyle())
        if t is not None:
            return sk.Font(t, size)
    return sk.Font(m.matchFamilyStyle(m.getFamilyName(0), sk.FontStyle()) if m.countFamilies() else None, size)


def _name(c, text, x, y, size):
    letters = font(size)
    c.save()
    if c.getTotalMatrix().getScaleX() < 0:                     # never mirrored letters
        c.scale(-1, 1)
        x = -x
    c.drawString(text, x - letters.measureText(text) / 2, y, letters, _grey(30))
    c.restore()


def _nobody(c, name):
    """A grey person, seven and a half heads high, in the right size."""
    c.head((0, -113), (0, 113), pen=3)
    body = sk.Path()
    body.moveTo(-40, 80)
    for q in ((-48, 160, -190, 160, -222, 260), (-250, 420, -230, 600, -214, 700), (-200, 900, -170, 1200, -160, 1580), (160, 1580, 160, 1580, 160, 1580), (170, 1200, 200, 900, 214, 700), (230, 600, 250, 420, 222, 260), (190, 160, 48, 160, 40, 80)):
        body.cubicTo(*q)
    c.drawPath(body, _grey(150))
    with c.part("face"):
        c.drawOval(sk.Rect.MakeLTRB(-82, -116, 82, 113), _grey(178))
    for x in (-34, 34):
        with c.part("eye"):
            c.drawOval(sk.Rect.MakeLTRB(x - 15, -11, x + 15, 7), _grey(238))
        with c.part("iris"):
            c.drawCircle(x, -2, 7, _grey(40))
    with c.part("mouth"):
        c.drawRect(sk.Rect.MakeLTRB(-24, 60, 24, 63), _grey(60))
    c.feet((-80, 1580), (80, 1580))
    _name(c, name, 0, 420, 70)


def _nothing(c, name):
    c.drawRoundRect(sk.Rect.MakeLTRB(-100, -160, 100, 0), 14, 14, _grey(165))
    _name(c, name, 0, -66, 34)
