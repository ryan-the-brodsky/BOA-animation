"""Import this once and skia.Op no longer stops the work and no longer lies. Now and then Skia cannot cut one shape with another, because corners lie exactly on each other ("Failed to apply op"), or it says it
could and hands back a shred: of a shirt without the gap at its arm 2 percent were left, and 56 gates let the drawing pass. So every answer is measured on a small picture. A wrong one is tried again with the
second shape moved by a hundredth of a point; if nothing helps, both are cut as surfaces of fine points (an eighth of a point), which is always right."""
import numpy as np
import skia

_op = getattr(skia.Op, "plain", skia.Op)
SMALL, FINE, LEAST = 96, 8, 4                                  # the long side of the small picture; points of the fine cut in one point; so many wholly wrong points of the small picture are too many
P = skia.PathOp


def _seen(path, box, k):
    """What a path covers, 0 to 255, on a small picture of this box."""
    w, h = max(1, int(np.ceil(box.width() * k))), max(1, int(np.ceil(box.height() * k)))
    a = np.zeros((h, w), np.uint8)
    c = skia.Surface.MakeRasterDirect(skia.ImageInfo.MakeA8(w, h), a, w).getCanvas()
    c.scale(k, k)
    c.translate(-box.left(), -box.top())
    c.drawPath(path, skia.Paint(AntiAlias=True))
    return a


def wrong(a, b, how, got):
    """Is this not what the cut of a with b looks like?"""
    if got is None:
        return True
    if a.isInverseFillType() or b.isInverseFillType() or not got.isFinite():
        return not got.isFinite()
    box = a.getBounds()
    if how == P.kIntersect_PathOp:
        if not box.intersect(b.getBounds()):
            return not got.isEmpty()
    elif how != P.kDifference_PathOp:
        box.join(b.getBounds())
    if box.width() < 1e-6 or box.height() < 1e-6:
        return False
    k = SMALL / max(box.width(), box.height())
    A, B, G = (_seen(p, box, k).astype(np.int16) for p in (a, b, got))
    want = {P.kIntersect_PathOp: lambda: np.minimum(A, B), P.kUnion_PathOp: lambda: np.maximum(A, B), P.kDifference_PathOp: lambda: np.minimum(A, 255 - B),
            P.kReverseDifference_PathOp: lambda: np.minimum(B, 255 - A), P.kXOR_PathOp: lambda: np.abs(A - B)}[how]()
    return int((np.abs(want - G) > 200).sum()) > LEAST


def fine(a, b, how):
    """The same cut with surfaces of points: slower and with steps nobody sees, but never wrong."""
    m, back = skia.Matrix.Scale(FINE, FINE), skia.Matrix.Scale(1 / FINE, 1 / FINE)
    R = []
    for p in a, b:
        q = skia.Path(p)
        q.transform(m)
        r = skia.Region()
        r.setPath(q, skia.Region(q.getBounds().makeOutset(2, 2).roundOut()))
        R.append(r)
    R[0].op(R[1], {P.kIntersect_PathOp: skia.Region.kIntersect_Op, P.kUnion_PathOp: skia.Region.kUnion_Op, P.kDifference_PathOp: skia.Region.kDifference_Op,
                   P.kReverseDifference_PathOp: skia.Region.kReverseDifference_Op, P.kXOR_PathOp: skia.Region.kXOR_Op}[how])
    out = skia.Path()
    R[0].getBoundaryPath(out)
    out.transform(back)
    return out


def op(a, b, how):
    for d in 0, .011, -.017, .043, -.09:
        try:
            q = b
            if d:
                q = skia.Path(b)
                q.offset(d, -.7 * d)
            got = _op(a, q, how)
            if not wrong(a, b, how, got):
                return got
        except RuntimeError:
            pass
    try:
        got = fine(a, b, how)
        return a if wrong(a, b, how, got) else got
    except (RuntimeError, ValueError, TypeError):
        return a


op.plain = _op
skia.Op = op
