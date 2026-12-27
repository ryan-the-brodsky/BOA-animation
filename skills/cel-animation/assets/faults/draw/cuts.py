# BAD DRAWINGS ON PURPOSE, never copy from here. To copy: the good rows. One function draws each place, and every shot only looks at it through another frame
"""The teaching pictures for the cut cards: what stands before and after a cut. The broad white line is the cut. How to call it: see the top of plates.py."""
from plates import *
from plates import X, limbs, people, sk, solid
from figures import *
from timing import lerp

T = 330                                                        # how tall one picture is


# ------------------------------------------------------------------ places and things, each one drawn once
def window(c, x=44, y=44, w=112, h=126, view=None):
    form(c, box(x - 9, y - 9, w + 18, h + 18), "wood", 4, 3, 6)
    with inside(c, box(x, y, w, h)):
        if view:
            view(c)
        else:
            wash(c, box(x, y, w, h), "night")
            for i, (a, b) in enumerate(((.2, .25), (.7, .2), (.45, .6), (.82, .7), (.15, .8))):
                wash(c, ell(x + a * w, y + b * h, 2), "white")
            wash(c, Shape([(x - 5, y + h), (x + w * .3, y + h * .62), (x + w * .55, y + h * .8), (x + w * .8, y + h * .56), (x + w + 5, y + h * .8), (x + w + 5, y + h)], [1, 0, 0, 0, 1, 1], True), "roof")
    if not view:
        ink(c, [(x + w / 2, y), (x + w / 2, y + h)], 5, "wood2", 5, (0, 0), second=0)
        ink(c, [(x, y + h * .45), (x + w, y + h * .45)], 5, "wood2", 6, (0, 0), second=0)
    outline(c, box(x, y, w, h), 3.4, "ink", 7)


def lamp(c, x, y, r=1.):
    glow(c, x, y + 26 * r, 190 * r, "glow", .55)
    ink(c, [(x, -300), (x, y)], 3.4, "ink", 2, (0, 0), second=0)
    form(c, Shape([(x - 18 * r, y), (x + 18 * r, y), (x + 40 * r, y + 34 * r), (x - 40 * r, y + 34 * r)], [1] * 4, True), "lamp", 4, 3, 6)


def picture_(c, x, y, w=86, h=66, color="paper"):
    form(c, box(x - 7, y - 7, w + 14, h + 14), "wood2", 3.6, 4, 4)
    with inside(c, box(x, y, w, h)):
        wash(c, box(x, y, w, h), color)
        wash(c, Shape([(x, y + h), (x + w * .35, y + h * .35), (x + w * .6, y + h * .7), (x + w * .8, y + h * .5), (x + w, y + h)], [1, 1, 1, 1, 1], True), "leaf")
        wash(c, ell(x + w * .75, y + h * .25, 7), "clay")


def plant(c, x, y, k=1.):
    """A seedling in a pot; it stands on y."""
    ink(c, [(x, y - 30 * k), (x + 2 * k, y - 48 * k), (x - k, y - 62 * k)], 4.4 * k, "leaf", 3, (.2, .4))
    for s in (-1, 1):
        form(c, Shape([(x - k, y - 60 * k), (x + s * 14 * k, y - 78 * k), (x + s * 34 * k, y - 76 * k), (x + s * 20 * k, y - 60 * k)], [1, 0, 1, 0], True), "leaf", 3, 4 + s, 3)
    form(c, Shape([(x - 20 * k, y - 32 * k), (x + 20 * k, y - 32 * k), (x + 15 * k, y), (x - 15 * k, y)], [1] * 4, True), "clay", 3.6, 2, 6)


def bottle(c, x, y, k=1.):
    form(c, Shape([(x - 7 * k, y - 86 * k), (x + 7 * k, y - 86 * k), (x + 7 * k, y - 60 * k), (x + 17 * k, y - 44 * k), (x + 17 * k, y), (x - 17 * k, y), (x - 17 * k, y - 44 * k), (x - 7 * k, y - 60 * k)], [1, 1, 0, 0, 1, 1, 0, 0], True), "night2", 3.6, 5, 6)


def lighthouse(c, w=HALF, h=T):
    """A place far away: sea, a rock, a tower with its light."""
    k, x = h / 330, w * .6
    wash(c, box(-20, -20, w + 40, h + 40), "night2")
    for i in range(12):
        wash(c, ell(rnd(i, 1) * w, rnd(i, 2) * h * .45, 1.8 * k), "white")
    with inside(c, box(-20, -20, w + 40, h + 40)):
        wash(c, Shape([(x, 70 * k), (-60, 10 * k), (-60, 120 * k)], [1, 1, 1], True), "lamp", .35)
        glow(c, x, 70 * k, 130 * k, "glow", .8)
    wash(c, box(-20, 232 * k, w + 40, h), "steel")
    for i in range(7):
        a = rnd(i, 4) * w
        ink(c, [(a, (250 + 10 * i) * k), (a + 24 * k, (246 + 10 * i) * k), (a + 52 * k, (251 + 10 * i) * k)], 2.6 * k, tone("steel", 1), i, second=0)
    form(c, Shape([(x - 26 * k, 92 * k), (x + 26 * k, 92 * k), (x + 40 * k, 250 * k), (x - 40 * k, 250 * k)], [1] * 4, True), "white", 4 * k, 3, 12 * k)
    for y in (122, 178):
        wash(c, Shape([(x - (22 + y * .063) * k, y * k), (x + (22 + y * .063) * k, y * k), (x + (24.5 + y * .066) * k, (y + 28) * k), (x - (24.5 + y * .066) * k, (y + 28) * k)], [1] * 4, True), "check")
    form(c, box(x - 17 * k, 56 * k, 34 * k, 36 * k), "lamp", 3.6 * k, 4, 0)
    form(c, Shape([(x - 26 * k, 57 * k), (x, 30 * k), (x + 26 * k, 57 * k)], [1, 1, 1], True), "check", 4 * k, 5, 6 * k)
    form(c, Shape([(x - 130 * k, 268 * k), (x - 70 * k, 240 * k), (x, 246 * k), (x + 74 * k, 238 * k), (x + 128 * k, 272 * k)], [1, 0, 0, 0, 1], True), "stone", 4 * k, 6, 10 * k)


def house(c, w=366, h=T, lit=True):
    """Outside, at night: one house, one lit window."""
    wash(c, box(-20, -20, w + 40, h + 40), "night2")
    wash(c, Shape([(-20, 200), (90, 150), (200, 190), (330, 140), (420, 180), (420, 400), (-20, 400)], [1, 0, 0, 0, 1, 1, 1], True), "night")
    wash(c, ell(w * .86, 48, 20), "paper")
    form(c, box(w * .22, 130, 200, 260), "wall2", 4.6, 3, 26)
    form(c, Shape([(w * .22 - 24, 136), (w * .22 + 100, 40), (w * .22 + 224, 136)], [1, 1, 1], True), "roof", 4.6, 4, 12)
    a = w * .22 + 24
    form(c, box(a + 92, 212, 54, 120), "wood", 4, 5, 6)
    if lit:
        glow(c, a + 32, 196, 110, "glow", .8)
    form(c, box(a, 168, 62, 58), "lamp" if lit else "night", 4, 6, 0)
    ink(c, [(a + 31, 168), (a + 31, 226)], 4, "wood2", 7, (0, 0), second=0)
    ink(c, [(a, 194), (a + 62, 194)], 4, "wood2", 8, (0, 0), second=0)
    wash(c, box(-20, 306, w + 40, 60), "soil")
    ink(c, [(-20, 306), (w + 20, 306)], 3.4, "ink", 9, (0, 0), second=0)


def television(c, x, y, w, h):
    form(c, box(x - 14, y - 14, w + 28, h + 40, 8), "wood2", 4.4, 3, 8)
    with inside(c, box(x, y, w, h, 6)), at(c, x, y):
        lighthouse(c, w, h)
    outline(c, box(x, y, w, h, 6), 3.6, "ink", 4)
    for i in range(3):
        wash(c, ell(x + w - 10 - 18 * i, y + h + 13, 4.5), "brass")
    form(c, box(x - 40, y + h + 26, w + 80, 16), "wood", 4, 5, 4)
    for u in (x - 26, x + w + 12):
        form(c, box(u, y + h + 42, 14, 200), "wood", 3.6, 6, 3)


def couple(c, she=None, he=None, things=None, k=.36, wall=None):
    """The room of most cuts here: she on the left, he on the right, behind one table."""
    ground(c)
    (wall or walls)(c)
    a = Person("mara", 146, 154, k, **{**dict(turn=.25, look=(.7, 0)), **(she or {})})
    b = Person("teo", 410, 152, k, **{**dict(turn=-.25, look=(-.7, 0)), **(he or {})})
    a.arm("L", "rest", palm=False, swing=(12, -66), aim=92, rests=True)
    b.arm("R", "rest", palm=False, swing=(12, -62), aim=-100, rests=True).arm("L", "rest", palm=False, swing=(12, -62), aim=96, rests=True)
    (things or cup_right)(a)
    a.body(c)
    b.body(c)
    table(c, 246)
    if not things or things is cup_right:
        plant(c, 292, 268, .8)
    elif things is cup_left:
        bottle(c, 292, 268, .8)
    a.arms(c)
    b.arms(c)


def walls(c):
    window(c)
    lamp(c, 280, 26, .8)


def cup_right(p):
    p.arm("R", "hold", palm=False, held=X.mug, swing=(22, -112), aim=-72)


def cup_left(p):
    p.arm("R", "rest", palm=False, swing=(12, -66), aim=-100, rests=True).arm("L", "hold", palm=False, held=X.mug, swing=(22, -112), aim=72)


# ------------------------------------------------------------------ what is no longer the same
@plate("cut-thing-changes", "after the cut the cup is in her other hand, and a bottle stands where the seedling was", "cup, hand and seedling are where they were: one plan for the scene, one function for each thing", rows=2, tall=T)
class _:
    cut = 1

    def bad(c, i):
        if i == 0:
            return couple(c)
        with framing(c, 206, 152, 1.45):
            couple(c, things=cup_left)

    def good(c, i):
        if i == 0:
            return couple(c)
        with framing(c, 206, 152, 1.45):
            couple(c)


@plate("cut-pose-jumps", "the arm was up; after the cut both arms hang and he looks the other way", "the next shot begins in the pose in which the last one ended, and then the movement goes on", rows=3, tall=T)
class _:
    cut = 1

    def one(c, z, upper, fore, aim, **how):
        with framing(c, *((183, 165) if z == 1 else (196, 136)), z, 366):
            ground(c)
            window(c, 20, 40, 76, 96)
            p = Person("teo", 156, 186, .36, **how)
            (p.arm("R", "open", palm=True, swing=(upper, fore), aim=aim) if fore > 90 else p).draw(c)

    def bad(c, i):
        PLATES["cut-pose-jumps"].cls.one(c, (1, 1.4, 1.4)[i], *((44, 150, 8), (0, 0, 0), (0, 0, 0))[i], **(dict(look=(.9, -.1), turn=.2), dict(look=(-.8, .1), turn=-.3), dict(look=(-.8, .1), turn=-.3))[i])

    def good(c, i):
        PLATES["cut-pose-jumps"].cls.one(c, (1, 1.4, 1.4)[i], *((44, 150, 8), (48, 156, 10), (58, 174, 22))[i], look=(.9, -.1), turn=.2, **(dict(mouth="smile", smile=.6) if i == 2 else {}))


def facing(c, left="mara", right="teo"):
    """Two at a table, seen from the side."""
    ground(c)
    window(c, 30, 40, 84, 104)
    lamp(c, 275, 22, .9)
    k = .36
    for who, x, view, way in ((left, 118, "right", 1), (right, 432, "left", -1)):
        form(c, box(x - way * 52 - 5, 160, 11, 200), "wood", 3.6, 3, 4)
        p = Person(who, x, 156, k, view=view, look=(way, 0))
        p.arm("far", "flat", touch=(x + way * 112, 256), aim=way * 100, rests=True).arm("near", "flat", touch=(x + way * 96, 260), aim=way * 100, rests=True).body(c)
        p.arms(c)
    form(c, box(172, 262, 206, 15), "wood", 4, 5, 5)
    form(c, box(266, 277, 20, 120), "wood", 4, 6, 5)
    plant(c, 275, 262, .8)


@plate("cut-sides-swap", "after the cut he sits on the left and she on the right: the camera has jumped to the other side of the table", "the camera stays on its side of the line between them: everybody keeps the place and the way of looking", rows=2, tall=T)
class _:
    cut = 1

    def bad(c, i):
        if i == 0:
            return facing(c)
        with framing(c, 275, 148, 1.3):
            facing(c, "teo", "mara")

    def good(c, i):
        with framing(c, 275, 165 if i == 0 else 148, (1, 1.3)[i]):
            facing(c)


@plate("cut-size-jump", "after the cut she is a head smaller than he is, and the table comes up to her chin", "a closer frame makes everybody larger by the same amount: table and neighbour are the measure", rows=2, tall=T)
class _:
    cut = 1

    def bad(c, i):
        if i == 0:
            return couple(c)
        with framing(c, 280, 154, 1.36):
            ground(c)
            walls(c)
            b = Person("teo", 410, 152, .36, turn=-.25, look=(-.7, .5)).arm("R", "rest", palm=False, swing=(12, -62), aim=-100, rests=True).arm("L", "rest", palm=False, swing=(12, -62), aim=96, rests=True)
            a = Person("mara", 158, 226, .27, turn=.25, look=(.7, -.6)).arm("L", "over", touch=(114, 252), aim=4).arm("R", "over", touch=(204, 252), aim=-4)
            a.draw(c)
            b.body(c)
            table(c, 246)
            plant(c, 292, 268, .8)
            a.ends(c)
            b.arms(c)

    def good(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (280, 154, 1.36))):
            couple(c)


def sofa(c, both=True):
    ground(c)
    window(c, 420, 30, 96, 104)
    form(c, box(34, 172, 482, 300, 26), "clay", 4.6, 3, 26)
    ink(c, [(275, 178), (275, 420)], 3.4, mix("clay", "ink", .6), 4, second=0)
    Person("mara", 196, 166, .42, turn=.2, look=(.5, 0)).draw(c)
    if both:
        Person("teo", 330, 160, .42, turn=-.2, look=(-.5, .1)).draw(c)


@plate("cut-neighbour-gone", "two sit shoulder to shoulder; in the closer picture the place beside her is empty", "lay the new frame on the wide picture: his shoulder and his sleeve are inside it, so they are drawn", rows=2, tall=T)
class _:
    cut = 1

    def bad(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (182, 136, 1.6))):
            sofa(c, i == 0)

    def good(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (182, 136, 1.6))):
            sofa(c)


@plate("cut-wall-changes", "behind the same chair there is a window, and after the cut a door and a clock", "one function draws the room: closer, we still see the edge of the same window and the same picture", rows=2, tall=T)
class _:
    cut = 1

    def scene(c, other=False):
        ground(c)
        if other:
            form(c, box(96, 34, 84, 400), "wood", 4.4, 3, 12)
            wash(c, ell(166, 190, 6), "brass")
            form(c, ell(410, 92, 30), "paper", 4.4, 4, 5)
            ink(c, [(410, 74), (410, 92), (422, 98)], 4, "ink", 5, second=0)
        else:
            window(c, 60, 50, 116, 130)
            picture_(c, 388, 66)
        for x in (208, 332):
            form(c, box(x, 140, 13, 300), "wood", 4, 6, 4)
        form(c, box(208, 150, 137, 26), "wood", 4, 7, 5)
        Person("mara", 276, 170, .42, look=(.3, 0)).draw(c)

    def bad(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (268, 146, 1.6))):
            PLATES["cut-wall-changes"].cls.scene(c, i == 1)

    def good(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (268, 146, 1.6))):
            PLATES["cut-wall-changes"].cls.scene(c)


@plate("cut-nearly-same", "nearly the same picture again, a little larger and to the side: both people hop", "clearly another picture: closer by more than a third, or exactly the same frame", rows=2, tall=T)
class _:
    cut = 1

    def bad(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (256, 170, 1.08))):
            couple(c)

    def good(c, i):
        with framing(c, *((None, None, 1) if i == 0 else (410, 138, 1.6))):
            couple(c)


# ------------------------------------------------------------------ where are we, and what happens twice
def evening(c, person=True):
    """Inside that house: somebody watches television."""
    ground(c)
    window(c, 18, 36, 66, 84)
    television(c, 172, 78, 158, 112)
    glow(c, 250, 134, 190, "glow", .3)
    if person:
        form(c, box(28, 214, 142, 220, 22), "clay", 4.4, 3, 16)
        p = Person("mara", 100, 252, .40, view="back")
        p.body(c)
        form(c, box(20, 262, 158, 220, 22), "clay", 4.4, 5, 16)


@plate("cut-no-place", "a house, then a lighthouse, then a television set in some room: nobody knows where we are", "first the house, then inside with the person at the television, and only then what is on it", rows=3, tall=T)
class _:
    def bad(c, i):
        (house, lambda c: lighthouse(c, 366), lambda c: evening(c, False))[i](c)

    def good(c, i):
        (house, evening, lambda c: lighthouse(c, 366))[i](c)


def door(c, x, y, w, h, open_, room="lamp", hinge=-1, toward=False, who=None):
    """A door from the front. hinge: -1 left, 1 right. toward: it opens to our side. open_: 1 is a right angle. who(c): somebody in the opening, behind the leaf if it opens to us."""
    form(c, box(x - 9, y - 9, w + 18, h + 9), "wood2", 4, 3, 5)
    wash(c, box(x, y, w, h), room)
    if who:
        with inside(c, box(x, y, w, h + 2)):
            who(c)
    a, d = (x if hinge < 0 else x + w), (12 if toward else -9) * math.sin(open_ * math.pi / 2)
    b = a - hinge * w * math.cos(open_ * math.pi / 2) * (1 + .1 * (1 if toward else -1) * min(1, open_))
    form(c, Shape([(a, y), (b, y - d), (b, y + h + d), (a, y + h)], [1] * 4, True), "wood", 4.4, 5, 8)
    if open_ < .8:
        wash(c, ell(b + hinge * 11 * max(.4, 1 - open_), y + h * .52, 4.6), "brass")


@plate("cut-happens-twice", "outside the door opens; after the cut, seen from inside, it is shut and opens once more", "the first shot starts the door, the second one finishes it: after the cut it is already half open", rows=4, tall=T)
class _:
    cut = 2

    def outside(c, open_):
        ground(c, "stone")
        wash(c, box(-20, 306, 400, 60), "soil")
        door(c, 104, 82, 96, 226, open_)
        p = Person("teo", 122, None, .155, view="back").stand(306)
        p.arm("R", "flat", swing=((24, 62), (20, 46))[open_ > .2], aim=70).draw(c)

    def within(c, open_, there=False, far=False):
        ground(c)
        wash(c, box(-20, 306, 400, 60), "wood2")
        door(c, 74, 82, 96, 226, open_, "night2", 1, True, there and (lambda c: Person("teo", 108, None, .155, look=(.5, 0)).stand(306).draw(c)))
        if far:
            Person("teo", 126, None, .17, look=(.5, 0), mouth="smile", smile=.6).stand(322).draw(c)

    def bad(c, i):
        me = PLATES["cut-happens-twice"].cls
        me.outside(c, (0, .5)[i]) if i < 2 else me.within(c, (0, .72)[i - 2], i == 3)

    def good(c, i):
        me = PLATES["cut-happens-twice"].cls
        me.outside(c, (0, .4)[i]) if i < 2 else me.within(c, (.72, 1.45)[i - 2], i == 2, i == 3)


# ------------------------------------------------------------------ changes that show the next picture inside the old one
@plate("cut-person-twice", "he still stands at the door, and in the window he already sits at the table", "he has gone in, the door falls shut behind him; in the window she is alone, and then we find him inside", rows=2, tall=T)
class _:
    cut = 1

    def front(c, he_waits):
        ground(c, "stone")
        wash(c, box(-20, 306, 700, 60), "soil")

        def view(c):
            with at(c, 44, 66, .46):
                PLATES["cut-person-twice"].cls.room(c, he_waits)
        window(c, 48, 70, 246, 148, view)
        glow(c, 170, 146, 190, "glow", .35)
        if he_waits:
            door(c, 400, 84, 92, 224, 0)
            Person("teo", 372, None, .2, view="right").stand(312).arm("near", "knock", palm=False, touch=(412, 178), aim=40).draw(c)
        else:
            door(c, 400, 84, 92, 224, .35)

    def room(c, he=True):
        if he:
            return couple(c)
        ground(c)
        walls(c)
        a = Person("mara", 146, 154, .36, turn=.25, look=(.9, 0)).arm("L", "rest", palm=False, swing=(12, -66), aim=92, rests=True)
        cup_right(a)
        a.body(c)
        form(c, box(-60, 246, 1300, 500), "wood", 4.6, 2, 0)
        plant(c, 292, 268, .8)
        a.arms(c)

    def bad(c, i):
        couple(c) if i else PLATES["cut-person-twice"].cls.front(c, True)

    def good(c, i):
        couple(c) if i else PLATES["cut-person-twice"].cls.front(c, False)


@plate("cut-strip-of-old", "through the window into the next picture, but a strip of the old wall and frame stays at the edge", "measure the opening again after the last change, and make the new picture two or three per cent larger", rows=3, tall=T)
class _:
    def way(c, x, y, w, h):
        ground(c)
        if x > 100:
            picture_(c, 24, 60, 56, 50)

        def view(c):
            with at(c, x, y, w / 366):
                lighthouse(c, 366)
        window(c, x, y, w, h, view)

    def bad(c, i):
        PLATES["cut-strip-of-old"].cls.way(c, *((112, 70, 190, 171), (46, 32, 290, 262), (26, 17, 366, 330))[i])

    def good(c, i):
        if i == 2:
            with at(c, -5, -5, 1.03):
                return lighthouse(c, 366)
        PLATES["cut-strip-of-old"].cls.way(c, *((112, 70, 190, 171), (46, 32, 290, 262))[i])


@plate("cut-reveal-jumps", "the curtain opens onto the lighthouse, and three frames later we are in a room", "the curtain opens onto the shot that stays; only when we have seen it does something happen there", rows=4, tall=T)
class _:
    def curtain(c, open_):
        for s in (-1, 1):
            x = 137 + s * 137
            w = 137 * (1 - open_) + 14
            form(c, Shape([(x, -20), (x - s * w, -20), (x - s * (w + 8), 170), (x - s * w, 350), (x, 350)], [1, 1, 0, 1, 1], True), "check", 4.6, 3 + s, 10)
            for i in range(1, 4):
                ink(c, [(x - s * w * i / 4, -10), (x - s * (w * i / 4 + 5), 170), (x - s * w * i / 4, 340)], 3, mix("check", "ink", .5), 5 + i, second=0)

    def room(c, **how):
        ground(c)
        window(c, 200, 40, 60, 84)
        p = Person("mara", 124, 184, .42, **{k: v for k, v in how.items() if k != "wave"})
        if how.get("wave"):
            p.arm("R", "open", palm=True, swing=(24, 168), aim=10)
        p.draw(c)

    def bad(c, i):
        me = PLATES["cut-reveal-jumps"].cls
        if i < 2:
            lighthouse(c, 275)
            me.curtain(c, (.5, .96)[i])
        else:
            me.room(c, look=((-.2, .4), (.3, 0))[i - 2])

    def good(c, i):
        me = PLATES["cut-reveal-jumps"].cls
        me.room(c, **(dict(look=(-.7, .3)), dict(look=(-.7, .3)), dict(look=(.2, 0), face=.15), dict(look=(.2, 0), face=.15, wave=True, smile=.7, mouth="smile"))[i])
        if i < 2:
            me.curtain(c, (.5, .96)[i])


if __name__ == "__main__":
    main(sys.argv[1:])
