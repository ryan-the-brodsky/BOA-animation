"""People from head to shoes, placed by their hips, for the pictures of whole bodies. The round back, the shrugged shoulders and the free feet are in the kit (people.py: curve, shrug, hip, feet).

    p = figure("teo", hip=(130, 215), k=.25, view="right", lean=40, curve=25, tilt=-20, feet=[(170, 0), (150, 0)], ground=378)

hip     the middle of the hips in the picture.  lean: how far the trunk leans from there.  curve: how much further the neck leans than the hips, a round back
feet    near foot and far foot (from the front: L and R of the picture), each (x, roll) or (x, roll, height above the ground)
shrug   (L, R) or (far, near): how high each shoulder is pulled up. Everything else is as in people.py"""
import pen
from people import Person


def figure(who, hip, k=.25, view="right", lean=0., curve=0., feet=None, ground=None, shrug=(0, 0), hips=1., lap=None, **how):
    p = Person(who, 0, 0, k, view=view, lean=lean, curve=curve, shrug=shrug, **how).hip(*hip)
    p.hips = hips
    if feet:
        p.feet(ground, *feet)
        if lap is not None and not p.dir:                     # sitting, seen from the front
            for f in p.legs.values():
                f.update(lap=True, knee=.2)
    return p


def floor(c, y, color="stone", wall="wall"):
    pen.wash(c, pen.box(-50, -50, 1300, 900), wall)
    pen.wash(c, pen.box(-50, y, 1300, 500), color)
    pen.ink(c, [(-20, y), (600, y)], 1.6, pen.mix(color, "ink", .5), 5, (0, 0), .6, second=0)


def chair(c, x, seat, ground, k=.25, way=1, back=True):
    """way 1: whoever sits there looks to the right. x: where the hips are."""
    w = lambda v: x + way * v * k
    if back:
        a, b = sorted((w(-138), w(-114)))
        pen.form(c, pen.box(a, seat - 330 * k, b - a, 330 * k + (ground - seat), 1), "wood", 9 * k + 1, 1, 2)
    for u in (-120, 84):
        a, b = sorted((w(u), w(u + 24)))
        pen.form(c, pen.box(a, seat, b - a, ground - seat), "wood", 9 * k + 1, 2, 2)
    a, b = sorted((w(-138), w(116)))
    pen.form(c, pen.box(a, seat, b - a, 30 * k, 1), "wood", 9 * k + 1, 3, 0)
