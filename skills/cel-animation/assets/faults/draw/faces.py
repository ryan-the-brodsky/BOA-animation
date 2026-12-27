# BAD DRAWINGS ON PURPOSE, never copy from here. To copy: the good rows, and assets/kit/people.py
"""The teaching pictures for the face cards and for two people together. How to call it: see the top of plates.py."""
from plates import *
from plates import X, limbs, people, sk, solid
from timing import lerp
import views


# ------------------------------------------------------------------ helpers
@contextmanager
def profile(way, **face):
    """People seen from the front, with their heads in side view: they look over the shoulder. way: right or left."""
    def draw(c, p):
        q = Person(p.name if p.name in people.CAST else "mara", 0, 0, p.k, view=way, look=p.look, lids=p.lids, smile=p.smile, brow=p.brow, mouth=p.mouth, wear=p.wear)
        q.n, q.skin = p.n, p.skin
        with people._in_head(c, p), at(c, sx=q.dir):
            views._side_head(c, q)
    with changed(people, "_head", draw), changed(people, "_hair_back", lambda c, p: None):
        yield


@contextmanager
def sticker(t, up=0., wide=1.):
    """Only eyes, nose and mouth turn. Skull, ears and hair stay as they are, seen from the front."""
    def flat(fn, slide=False):
        def new(*a):
            q = next(v for v in a if isinstance(v, Person))
            keep, q.t = q.t, 0.
            try:
                return fn(*(a[:2] + (lambda x, d: x,) if slide else a))
            finally:
                q.t = keep
        return new

    def moved(fn, i):
        def new(c, *a):
            with at(c, 0, up):
                fn(c, *a)
        return new
    parts = [changed(people, n, flat(getattr(people, n), n == "_hair_front")) for n in ("_skull", "_ear", "_hair_front", "_hair_back")] + [changed(people, n, moved(getattr(people, n), 0)) for n in ("_eye", "_nose", "_mouth")]
    for q in parts:
        q.__enter__()
    try:
        yield
    finally:
        for q in reversed(parts):
            q.__exit__(None, None, None)


def pupils(left, right):
    """Each eye looks where it wants."""
    def new(c, x, y, w, lids, look, smile, skin, line, s, age):
        old(c, x, y, w, lids, left if s < 0 else right, smile, skin, line, s, age)
    old = people._eye
    return changed(people, "_eye", new)


def voice(c, x, y, way=1, k=1.):
    """Small arcs in front of a mouth: somebody speaks."""
    for i in range(3):
        r = (16 + 13 * i) * k
        ink(c, [(x + way * r * math.cos(a), y + r * math.sin(a)) for a in (-.55, -.2, .2, .55)], 3.4 * k, "lamp", 3 + i, (.6, .6), second=0)


def glass(level, turn=0.):
    """A tall glass of water for held=. Its rim on the side of the drinker is at (-29, -118) before it turns. level: how full, 1 to 0. The water stays level."""
    def draw(c):
        q = Shape([(-29, -118), (29, -118), (23, 56), (-23, 56)], [1] * 4, True)
        b = math.radians(-turn)
        top = lerp(50, -112, level)
        with at(c, turn=turn):
            f = wash(c, q, "white", .55)
            with inside(c, f):                                # the line of the water, level in the picture however the glass is held
                m = [(x * math.cos(b) - (y - top) * math.sin(b), top + x * math.sin(b) + (y - top) * math.cos(b)) for x, y in ((-300, top), (300, top), (300, top + 400), (-300, top + 400))]
                wash(c, Shape(m, [1] * 4, True), mix("lamp", "clay", .45))
                ink(c, m[:2], 3, mix("clay", "ink", .3), 3, second=0)
            outline(c, q, 4.4, "ink", 4)
    return draw


# ------------------------------------------------------------------ faces
@plate("face-flips", "left side view, a blink, right side view: between the two drawings there is nothing", "the eyes go first, the head follows through the front, a little lower and with half closed lids. The shoulders stay", rows=4)
class _:
    def one(c, i, way=None, lids=0., look=None, face=0., nod=0.):
        ground(c)
        p = Person("teo", 137, 268, .72, look=look or ({"left": -1, "right": 1}.get(way, 0), 0), lids=lids, nod=nod, turn=0., face=face)
        if way:
            with profile(way):
                p.draw(c)
        else:
            p.draw(c)

    def bad(c, i):
        PLATES["face-flips"].cls.one(c, i, *(("left",), ("left", 1.), ("right", 1.), ("right",))[i])

    def good(c, i):
        PLATES["face-flips"].cls.one(c, i, **(dict(way="left"), dict(face=-.75, look=(.7, .2), lids=.46, nod=.8), dict(face=.55, look=(1, .1), lids=.34, nod=1.), dict(way="right"))[i])


@plate("face-drinks-closed", "the glass comes to the chin, the lips stay shut, the glass does not tip and stays full", "lips part before the glass arrives; its rim lies on the lower lip; glass and head tip together; afterwards there is less in it", rows=4)
class _:
    def one(c, tilt=0, turn=0, level=.8, lip=False, grip=None, aim=6, mouth="rest", lids=0., look=(.6, .5)):
        ground(c)
        k = .60
        p = Person("teo", 92, 236, k, view="right", tilt=tilt, mouth=mouth, lids=lids, look=look)
        if lip:                                               # the rim lies on the lower lip: from there we find the hand
            a, b, (x, y), (u, v) = math.radians(tilt), math.radians(turn), (90, 80), (-29, -118)
            mx, my = p.x + k * (x * math.cos(a) - y * math.sin(a)), p.y + k * (-186 + x * math.sin(a) + y * math.cos(a))
            grip = (mx - k * (u * math.cos(b) - v * math.sin(b)), my - k * (u * math.sin(b) + v * math.cos(b)))
        p.arm("near", "hold", palm=False, held=glass(level, turn), touch=grip, aim=aim).draw(c)

    def bad(c, i):
        PLATES["face-drinks-closed"].cls.one(c, grip=((204, 304), (150, 258), (152, 250), (204, 304))[i])

    def good(c, i):
        PLATES["face-drinks-closed"].cls.one(c, **(dict(tilt=3, turn=-6, grip=(196, 276), aim=0, mouth="oh", look=(.8, .8)),
                                                  dict(tilt=-5, turn=-30, lip=True, aim=-34, mouth="oh", lids=.35, look=(.8, .6)),
                                                  dict(tilt=-22, turn=-74, level=.62, lip=True, aim=-34, mouth="oh", lids=.6, look=(.8, .6)),
                                                  dict(level=.1, grip=(204, 304), mouth="mm", lids=.15))[i])


@plate("face-eyes-miss", "each pupil has its own direction and none of them meets the seedling in the hand", "both pupils aim at one point, the head bends after them")
class _:
    def one(c, **how):
        ground(c)
        p = Person("mara", 330, 330, .98, **how)
        p.arm("L", "hold", palm=False, held=PLATES["face-eyes-miss"].cls.plant, swing=(14, 172), aim=-10)
        return p

    def plant(c):
        ink(c, [(0, -70), (4, -100), (-2, -134)], 8, "leaf", 3, (.2, .4))
        for s in (-1, 1):
            form(c, Shape([(-2, -130), (s * 28, -164), (s * 64, -160), (s * 40, -130)], [1, 0, 1, 0], True), "leaf", 4, 4 + s, 6)
        form(c, Shape([(-58, -76), (58, -76), (44, 58), (-44, 58)], [1] * 4, True), "clay", 4.4, 2, 12)

    def bad(c):
        with pupils((.55, -.8), (-.1, .1)):
            PLATES["face-eyes-miss"].cls.one(c, turn=-.25).draw(c)

    def good(c):
        PLATES["face-eyes-miss"].cls.one(c, turn=-.4, tilt=-7, look=(-.95, .55), smile=.5, mouth="smile", lids=.12).draw(c)


@plate("face-no-skull", "eyes, nose and mouth are small, sit high and lie flat on a ball, the ear is too far back", "eyes at half the height of the head, the far eye narrower, the nose over the far cheek, the ear between brow and nose")
class _:
    def bad(c):
        ground(c)
        ball = np.array([(118 * math.sin(a), -8 - 130 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 15)[:-1]])

        def small(fn):
            def new(c, *a):
                with at(c, 16, -44, .60):
                    if fn is people_eye:                      # small brows of their own
                        ink(c, [(a[0] - 26, a[1] - 34), (a[0], a[1] - 42), (a[0] + 26, a[1] - 34)], 8, "hair", 3, second=0)
                    fn(c, *a)
            return new
        people_eye = people._eye

        def ear(c, p, s):
            if s < 0:
                with at(c, -34, -30, .8):
                    old(c, p, s)
        old = people._ear
        parts = [changed(people, n, small(getattr(people, n))) for n in ("_eye", "_nose", "_mouth")]
        with changed(people, "_skull", lambda p, grow=0: ball * (1 + grow)), changed(people, "_ear", ear), parts[0], parts[1], parts[2]:
            p = Person("mara", 262, 440, 1.24, turn=.5, look=(.4, 0))
            p.n = dict(p.n, age=0, brow=0, streak=None)
            p.draw(c)

    def good(c):
        ground(c)
        Person("mara", 250, 440, 1.24, turn=.5, look=(.5, 0)).draw(c)


@plate("face-lips-loop", "she speaks, but his mouth chews all the time, and hers is the same in every drawing", "only the one who speaks moves the lips, in changing shapes. The other one listens with a closed mouth", rows=3)
class _:
    def two(c, a, b, who, looks=0.):
        ground(c)
        Person("mara", 98, 262, .56, turn=.45, look=(.8, 0), mouth=a).draw(c)
        Person("teo", 270, 262, .56, turn=-.45, look=(-.8, 0), mouth=b, lids=.05).draw(c)
        if who == "mara":
            voice(c, 146, 206, 1, .8)
        else:
            voice(c, 222, 206, -1, .8)

    def bad(c, i):
        PLATES["face-lips-loop"].cls.two(c, "ah", ("ee", "oh", "ah")[i], "mara")

    def good(c, i):
        PLATES["face-lips-loop"].cls.two(c, *(("ah", "rest", "mara"), ("oh", "rest", "mara"), ("rest", "ee", "teo"))[i])


@plate("face-changed", "after the cut the face is paler, younger, narrower: somebody else in the same clothes", "the same head, only nearer: same jaw, nose, brows, beard and colours")
class _:
    def cut(c, same):
        with inside(c, box(0, 0, HALF, 296)):
            ground(c)
            Person("teo", 275, 150, .42).draw(c)
            form(c, box(-60, 266, 700, 100), "wood", 4.6, 2, 0)
        wash(c, box(0, 296, HALF, 8), "white")
        with inside(c, box(0, 304, HALF, 296)):
            ground(c)
            p = Person("teo", 275, 604, .98, look=(.2, 0))
            if not same:
                p.n = dict(p.n, nose=.8, jaw=-.06, chin=-8, brow=6, age=0, blush=.45, hair="hair", beard=False)
                p.skin = "skin"
            p.draw(c)

    def bad(c):
        PLATES["face-changed"].cls.cut(c, False)

    def good(c):
        PLATES["face-changed"].cls.cut(c, True)


@plate("face-mask", "eyes, nose and mouth slide over the head like a mask; ears, hair and skull stay where they were", "nose, ears and hairline turn with the eyes. Looking down: the features sink, the ears rise, we see more of the crown", rows=4)
class _:
    def bad(c, i):
        ground(c)
        t, up = ((0, 0), (.7, 0), (1.35, 0), (0, 34))[i]
        with sticker(t, up):
            Person("mara", 137, 292, .80, face=t, look=(0, 0)).draw(c)

    def good(c, i):
        ground(c)
        p = Person("mara", 137, 292, .80, face=(0, .5, 1., 0)[i], look=((0, 0), (.4, 0), (.7, 0), (0, .8))[i], lids=(0, .06, 0, .35)[i], tilt=(0, 0, 1, 0)[i])
        if i < 3:
            p.draw(c)
            return

        def lower(fn, dy, sy=1.):
            def new(c, *a):
                c.save()
                c.translate(0, dy - 141 * (1 - sy))
                c.scale(1, sy)
                fn(c, *a)
                c.restore()
            return new
        with changed(people, "_eye", lower(people._eye, 20)), changed(people, "_nose", lower(people._nose, 26)), changed(people, "_mouth", lower(people._mouth, 24, 1.)), changed(people, "_ear", lower(people._ear, -26)), \
                changed(people, "_hair_front", lower(people._hair_front, 0, 1.14)):
            p.nod, p.brow, p.lids = 1.6, (-.9, 0), .5
            p.draw(c)


@plate("face-bored", "the lids cut the pupils in half: sleepy, although this person listens", "the upper lid just touches the iris: awake")
class _:
    def one(c, **how):
        ground(c)
        Person("mara", 262, 452, 1.32, turn=.3, look=(.55, .05), **how).draw(c)

    def bad(c):
        PLATES["face-bored"].cls.one(c, lids=.56)

    def good(c):
        PLATES["face-bored"].cls.one(c, lids=.03, brow=(.25, .1))


@plate("face-patch-stays", "the head turns, but the red of the cheeks and the white lights of the eyes stay in the old place", "every light and every patch belongs to its part, is cut off at its edge and moves with it", rows=3)
class _:
    def one(c, i, stays):
        ground(c)
        t = (-.1, -.55, -1.)[i]
        p = Person("mara", 190, 366, 1.06, face=t, look=((.0, 0), (-.7, 0), (-1, 0))[i])
        blush = p.n["blush"]
        p.n = dict(p.n, blush=0 if stays else .8)
        p.draw(c)
        if stays:
            with p.place(c), at(c, 0, -186):
                for x, s in ((-54, 12), (62, -12)):
                    wash(c, ell(x, 44, 27, 16, s), "blush", .75)
                for x in (-54, 32):
                    ink(c, [(x, -14), (x + 14, -10), (x + 26, -12)], 8, "white", 3, (.2, .2), second=0)

    def bad(c, i):
        PLATES["face-patch-stays"].cls.one(c, i, True)

    def good(c, i):
        PLATES["face-patch-stays"].cls.one(c, i, False)


# ------------------------------------------------------------------ two together
@plate("body-not-together", "pasted side by side: both straight, no overlap, each looks past the other, the light falls on each from another side", "one job for two: the one leans in and points, the other holds the page. They overlap, both look at it, one light")
class _:
    def bad(c):
        ground(c)
        a = Person("teo", 146, 250, .56, look=(-.9, -.1)).arm("L", "rest", palm=False, swing=(14, -70), aim=92, rests=True).arm("R", "rest", palm=False, swing=(10, -66), aim=-100, rests=True)
        b = Person("mara", 412, 250, .56, look=(.9, -.2)).arm("L", "rest", palm=False, swing=(14, -70), aim=92, rests=True).arm("R", "rest", palm=False, swing=(10, -66), aim=-100, rests=True)
        a.body(c)
        with at(c, 824, 0, sx=-1):                             # her light comes from the other side
            b.look = (-.9, -.2)
            b.body(c)
        table(c, 410)
        form(c, Shape([(238, 440), (306, 436), (314, 476), (232, 480)], [1] * 4, True), "paper", 3.6, 3, 4)
        a.arms(c)
        with at(c, 824, 0, sx=-1):
            b.arms(c)

    def good(c):
        ground(c)
        a = Person("teo", 168, 236, .60, lean=9, curve=8, tilt=0, face=.5, turn=.2, look=(.5, .9), lids=.2)
        b = Person("mara", 392, 270, .56, turn=-.25, face=-.4, tilt=-6, look=(-.6, .95), lids=.25, smile=.5, mouth="smile")
        a.arm("L", "point", palm=False, touch=(262, 470), aim=88)
        b.arm("L", "rest", palm=False, swing=(12, -60), aim=70, rests=True).arm("R", "rest", palm=False, swing=(12, -66), aim=-100, rests=True)
        a.body(c)
        b.body(c)
        table(c, 424)
        form(c, Shape([(204, 452), (330, 446), (346, 512), (196, 520)], [1] * 4, True), "paper", 3.6, 3, 4)
        for y in (468, 482, 496):
            ink(c, [(222, y + 2), (310, y - 2)], 2, mix("paper", "ink", .5), y, a=.6, second=0)
        b.arms(c)
        a.arms(c)


# ------------------------------------------------------------------ the mirror
@plate("mirror-does-not-blink", "she blinks and turns her head a little, and the woman in the mirror goes on looking: a photograph in a frame", "whatever the face does, the reflection does in the same drawing, the other way round", rows=3)
class _:
    def one(c, i, alive):
        ground(c)
        how = lambda i: dict(lids=(0., 1., .15)[i], tilt=(0, 3, 5)[i], nod=(0, 1, 0)[i])
        form(c, box(196, 26, 152, 330, 60), "brass", 4.6, 2, 8)
        glass = box(208, 38, 128, 306, 50)
        f = wash(c, glass, "wall2")
        with inside(c, f):
            j = i if alive else 0
            with at(c, 278, 0, sx=-1), at(c, -278, 0):
                Person("mara", 270, 200, .44, face=.75, turn=.8, look=(.8, 0), **how(j)).draw(c)
            for x in (0, 26):                                 # the shine of the glass
                ink(c, [(222 + x, 120), (262 + x, 50)], 4 if x else 8, "white", 3 + x, (.5, .5), .5, second=0)
        outline(c, glass, 3.6, "ink", 5)
        Person("mara", 74, 216, .56, face=.75, turn=.8, look=(.8, 0), **how(i)).draw(c)

    def bad(c, i):
        PLATES["mirror-does-not-blink"].cls.one(c, i, False)

    def good(c, i):
        PLATES["mirror-does-not-blink"].cls.one(c, i, True)


if __name__ == "__main__":
    main(sys.argv[1:])
