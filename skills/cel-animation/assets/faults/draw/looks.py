# BAD DRAWINGS ON PURPOSE are made with this file, never copy from here. To copy: assets/kit
"""Pictures about line and paint that are drawn with the people of the stage (scripts/stage), not with the kit. Called like hands.py."""
import sys

from plates import *

STAGE = HERE.parents[2] / "scripts" / "stage"
MAN = {"body": {"who": "slim man"}, "skin": "d9a077", "eyes": "4a3524", "hair": {"style": "short", "colour": "6b4a2c"}, "top": {"kind": "tshirt", "colour": "d0a13c"}, "bottom": {"kind": "trousers", "colour": "4b4f5e"}, "shoes": {"kind": "shoe", "colour": "3a2f2a"}}
WAITS = {"pose": "contrapposto", "side": "right", "left arm": {"front": 3, "out": 11, "bend": 30}, "right arm": {"front": 6, "out": 14, "bend": 48, "palm": 30}, "head": {"turn": -8, "nod": 4}, "spine": {"twist": -4}}


def person(look, spec, looks, head=110.):
    """One person of the stage in one pose: the shapes, and where the middle of the hips lies. looks: to which side of the picture, minus is left. head: points for 23 cm."""
    old = list(sys.path)
    sys.path[:0] = [str(STAGE), str(STAGE.parent)]
    kit = {n: sys.modules.pop(n) for n in ("body", "pose", "ink", "hands", "drawings") if n in sys.modules}      # the kit has files with the same names
    try:
        import clothes
        import dressed
        import plain
        import pose
        import wardrobe
        b = wardrobe.body_of(look)
        wardrobe.at_rest(b)
        b.cloth = .013
        p = pose.Person(b, spec)
        V, a = p.mesh(), math.radians(-looks)
        eye = np.array([math.sin(a) * 6, -math.cos(a) * 6, 1.4])
        cam = plain.camera(tuple(eye), (0, 0, .9), (1000, 1000), wide=2.)
        cam = dict(cam, f=head / .23 * float((np.array([0, 0, .9]) - eye) @ cam["fwd"]), W=1000, H=1000, ortho=False)
        d = dressed.Wearer(look, b, lambda t: (p.G, p.P), lambda t: V, cam).at(0)
        return d, [(dressed.path(s)) for s in d["paths"]], clothes.places(p, V, cam)["joints"]["hips middle"]
    finally:
        sys.path[:] = old
        sys.modules.update(kit)


def show(c, look, spec, looks, x, y, k=1., head=110.):
    """That person on the canvas, the hips at (x, y), k times as large."""
    d, paths, (hx, hy) = person(look, spec, looks, head)
    with at(c, x - hx * k, y - hy * k, k):
        for part, kind, clip, shape, color, wide in d["ops"]:
            c.save()
            if clip is not None:
                c.clipPath(paths[clip], sk.ClipOp.kIntersect, True)
            how = dict(Style=sk.Paint.kStroke_Style, StrokeWidth=wide, StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join) if kind == "line" else {}
            c.drawPath(paths[shape], sk.Paint(AntiAlias=True, Color=0xff000000 | int(color, 16), **how))
            c.restore()


@plate("look-traced", "arms like even tubes, a shirt like a skin, thin slivers of shade: somebody has traced a 3D model", "an arm with its muscle and a corner, cloth that hangs, a third of the figure in a few large pieces of shade")
class _:
    def one(c, much):
        c.drawColor(0xffe6e1d6)
        show(c, dict(MAN, drawn=much), WAITS, -42, 292, 520, 1.1)

    def bad(c):
        PLATES["look-traced"].cls.one(c, 0)

    def good(c):
        PLATES["look-traced"].cls.one(c, 1)


if __name__ == "__main__":
    main(sys.argv[1:])
