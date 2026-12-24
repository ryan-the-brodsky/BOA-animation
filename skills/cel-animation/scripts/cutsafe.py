"""Import this once and skia.Op no longer stops the work. Now and then Skia cannot cut one shape with another, because corners lie exactly on each other ("Failed to apply op"). One such place must
not cost a whole take: the second shape moves by a hundredth of a point and it is tried again. If nothing helps, the first shape stays as it is."""
import skia

_op = getattr(skia.Op, "plain", skia.Op)


def op(a, b, how):
    for d in 0, .011, -.017, .043, -.09:
        try:
            if d:
                b = skia.Path(b)
                b.offset(d, -.7 * d)
            got = _op(a, b, how)
            if got is not None:
                return got
        except RuntimeError:
            pass
    return a


op.plain = _op
skia.Op = op
