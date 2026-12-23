# BAD DRAWINGS ON PURPOSE, never copy from here. To copy: the good rows, with the people of figures.py, and assets/kit/walk.py
"""The teaching pictures for the body cards. How to call it: see the top of plates.py."""
from plates import *
from plates import X, limbs, people, sk
from figures import *
import legs
from walk import Walk

G, K = 382, .25                                                # whole figures in cells of 275 x 400: the ground, the size
UP = G - 650 * K                                               # the hips of somebody who stands
SEAT = G - 310 * K


def picture(c, x=26, y=84, color="roof"):
    """Something on the wall, so that one sees who moves."""
    form(c, box(x, y, 44, 58), "wood2", 3, 3, 0)
    wash(c, box(x + 7, y + 7, 30, 44), color)


def knee(p, side):
    """The knee of one leg, in the picture."""
    k = legs.solve(p, p.own(side))[1]
    return p.x + k[0] * p.k, p.y + (legs.HIP + k[1]) * p.k


def stands(x, spread=16):
    return [(x - spread, 0), (x + spread, 0)]


# ------------------------------------------------------------------ the whole figure as one piece
@plate("body-stiff-slide", "the same drawing further along: head, arms, cup and feet travel together, and nothing pushes", "a foot steps out, the hips follow, then the chest, the head, and the cup last. Every drawing has another outline", rows=4, tall=400)
class _:
    def room(c):
        floor(c, G - 12)
        picture(c)

    def bad(c, i):
        PLATES["body-stiff-slide"].cls.room(c)
        x = (78, 106, 134, 162)[i]
        figure("teo", (x, UP), K, "front", feet=stands(x), ground=G, look=(.6, 0)).arm("R", "hold", palm=True, swing=(12, 150), aim=0, held=X.mug).draw(c)

    def good(c, i):
        PLATES["body-stiff-slide"].cls.room(c)
        q = (dict(hip=(76, UP), feet=stands(78), look=(1, 0), face=.45, turn=.1, tilt=4),
             dict(hip=(94, UP + 5), feet=[(62, 0), (134, 0, 12)], lean=9, curve=7, turn=.35, tilt=-6, look=(1, .2)),
             dict(hip=(134, UP + 15), feet=[(64, 0), (172, 0)], lean=-7, curve=-7, turn=.35, tilt=6, look=(.8, .1)),
             dict(hip=(164, UP + 1), feet=stands(162), lean=2, curve=4, turn=.1, tilt=-2, look=(.3, 0)))[i]
        a = ((12, 150), (4, 140), (-6, 128), (16, 156))[i]
        figure("teo", ground=G, k=K, view="front", **q).arm("R", "hold", palm=True, swing=a, aim=(0, -4, -14, 6)[i], held=X.mug).arm("L", "relaxed", swing=((-2, 4), (18, 30), (24, 44), (4, 10))[i]).draw(c)


@plate("body-lift", "gets up like a lift: the back stays upright, the hips rise straight up, and the feet stand too far in front to carry anybody", "the feet come back, chest and head go forward over them, only then the hips leave the seat. The back unrolls, the head comes up last", rows=4, tall=400)
class _:
    def bad(c, i):
        floor(c, G - 12)
        chair(c, 74, SEAT, G)
        q = (dict(hip=(74, SEAT - 15), curve=6), dict(hip=(74, SEAT - 40), curve=6), dict(hip=(76, SEAT - 62), curve=6), dict(hip=(92, UP + 6), curve=2))[i]
        p = figure("teo", ground=G, k=K, feet=[(146, 0), (132, 0)], **q)
        for side in ("near", "far"):
            p.arm(side, "flat" if i == 0 else "relaxed", swing=((22, 60), (4, 24), (0, 14), (-3, 9))[i])
        p.draw(c)

    def good(c, i):
        floor(c, G - 12)
        chair(c, 74, SEAT, G)
        q = (dict(hip=(74, SEAT - 15), curve=6, feet=[(146, 0), (132, 0)]),
             dict(hip=(76, SEAT - 15), lean=32, curve=30, tilt=-32, feet=[(122, 0), (108, 0)]),
             dict(hip=(92, SEAT - 44), lean=38, curve=30, tilt=-34, feet=[(126, 0), (112, 0)]),
             dict(hip=(116, SEAT - 78), lean=12, curve=24, tilt=-8, feet=[(126, 0), (112, 0)]))[i]
        p = figure("teo", ground=G, k=K, look=(1, 0), **q)
        for side, dx in (("near", 0), ("far", 8)):             # the hands push on the knees
            p.arm(side, "relaxed" if i == 3 else "flat", **({"touch": (knee(p, side)[0] - 4 + dx, knee(p, side)[1] - 16)} if i in (1, 2) else {"swing": (22, 60) if i == 0 else (-14, 2)}))
        p.draw(c)


# ------------------------------------------------------------------ steps
@plate("body-no-steps", "glides past like a chess piece: legs closed, shoulders level, arms still", "steps: a foot lands and the body sinks, it rises over the standing leg, the arms swing against the legs", rows=4, tall=400)
class _:
    def bad(c, i):
        floor(c, G - 12)
        picture(c, 200)
        x = (58, 104, 150, 196)[i]
        figure("mara", (x, UP), K, feet=[(x + 2, 0), (x - 6, 0)], ground=G).draw(c)

    def good(c, i):
        floor(c, G - 12)
        picture(c, 200)
        way = Walk(-190, G, K).go(700)
        t = way.steps[1][0] + 1 + (0, 5, 9, 13)[i]
        with at(c, 58 - way.x(way.steps[1][0] + 1)):
            way.person("mara", t).draw(c)


@plate("body-feet-slide", "the standing foot slides off the orange mat although nobody lifts it: skating", "the standing foot stays on its spot until it lifts. The body goes over it, only as far as this leg allows", rows=4, tall=400)
class _:
    def scene(c, i, slip):
        k, g = .4, 372
        floor(c, g - 20)
        way = Walk(-400, g, k).go(900)
        t0 = way.steps[2][0] + 1
        f = way.feet_at(t0)[0]
        near = max(f, key=lambda o: f[o]["A"][0])
        dx = 92 - f[near]["A"][0]
        form(c, box(60, g - 12, 92, 18, 3), "clay", 2.6, 3, 0)
        with at(c, dx + slip * i):
            way.person("teo", t0 + 3.4 * i).draw(c)

    def bad(c, i):
        PLATES["body-feet-slide"].cls.scene(c, i, 22)

    def good(c, i):
        PLATES["body-feet-slide"].cls.scene(c, i, 0)


@plate("body-step-no-weight", "a foot lifts and swings out, but the body stays in the middle and upright: it would fall over", "first the hips go over the standing foot and the head with them, then the other foot can lift. It lands, and the weight goes across", rows=4, tall=400)
class _:
    def bad(c, i):
        floor(c, G - 12)
        feet = ([(118, 0), (150, 0)], [(118, 0), (154, 0, 14)], [(118, 0), (186, 0, 18)], [(118, 0), (190, 0)])[i]
        figure("teo", (134, UP + (0, 0, 2, 5)[i]), K, "front", feet=feet, ground=G, look=(.5, 0)).draw(c)

    def good(c, i):
        floor(c, G - 12)
        q = (dict(hip=(134, UP), feet=[(118, 0), (150, 0)], look=(.6, 0), face=.3),
             dict(hip=(112, UP + 1), feet=[(116, 0), (152, 0, 2)], lean=6, curve=-9, tilt=4, look=(.8, .3)),
             dict(hip=(110, UP + 2), feet=[(116, 0), (180, 0, 20)], lean=-7, curve=-3, tilt=9, turn=.15, look=(.8, .4)),
             dict(hip=(176, UP + 8), feet=[(118, 0, 3), (190, 0)], lean=-8, curve=12, tilt=-3, turn=.2, look=(.7, .1)))[i]
        figure("teo", ground=G, k=K, view="front", **q).arm("L", "relaxed", swing=((-2, 4), (10, 16), (34, 48), (22, 36))[i]).arm("R", "relaxed", swing=((-2, 4), (6, 10), (22, 40), (4, 12))[i]).draw(c)


# ------------------------------------------------------------------ nearer
@plate("body-only-bigger", "comes nearer like a photograph under a magnifying glass: one drawing, four sizes", "steps: another leg in front each time, the head dips when a foot lands, the feet come down lower, the eyes stay on the horizon", rows=4, tall=400)
class _:
    def bad(c, i):
        floor(c, 214)
        k = (.13, .18, .235, .30)[i]
        x, y = 137, 178 - 340 * k
        figure("teo", (x, y + 420 * k), k, "front", feet=stands(x, 64 * k), ground=y + 1070 * k).draw(c)

    def good(c, i):
        floor(c, 214)
        k, s = (.13, .18, .235, .30)[i], (1, -1, 1, -1)[i]     # s = 1: the foot on the viewer's right is in front
        x = 137 + (0, 3, -2, 2)[i]
        y = 72 + (190 + (0, 14, 0, 14)[i]) * k                 # the eyes stay on the horizon, and dip a little when a foot lands
        near, back = (x + s * 46 * k, 0, -52 * k), (x - s * 56 * k, 0, 62 * k)
        p = figure("teo", (x + s * 12 * k, y + 424 * k), k, "front", feet=[back, near] if s > 0 else [near, back], ground=y + 1014 * k, lean=-3 * s, curve=6 * s, tilt=-2 * s, turn=.12 * s, look=(0, .1))
        p.arm("R" if s > 0 else "L", "relaxed", swing=(12, 20)).arm("L" if s > 0 else "R", "relaxed", swing=(4, -34), aim=(152 if s > 0 else -152)).draw(c)


@plate("body-head-grows", "only the head gets bigger, evenly, like a balloon. Chest, shoulders and hands do not know", "the chest leans in from the hips: head nearer and lower over the collar, shoulders up, hands stay on the table and the elbows bend", rows=3, tall=400)
class _:
    def scene(c, i, k, y, big, **q):
        ground(c)
        p = figure("mara", (183, y + 420 * k), k, "front", look=(0, .1), brow=(0, .3 * i), **q)
        for s, x in (("L", 132), ("R", 234)):
            p.arm(s, "rest", palm=False, touch=(x, 354), aim=92 if s == "L" else -92, rests=True)
        with head(big, 0, 0):
            p.body(c)
        table(c, 322)
        p.arms(c)

    def bad(c, i):
        PLATES["body-head-grows"].cls.scene(c, i, .46, 184, (1, 1.18, 1.38)[i])

    def good(c, i):                                            # sizes measured with a posed 3D body that bends at the hips by 0, 15 and 30 degrees
        PLATES["body-head-grows"].cls.scene(c, i, (.46, .497, .52)[i], (184, 196, 226)[i], (1, 1.04, 1.065)[i], shrug=((0, 0), (6, 6), (16, 16))[i], nod=(0, .2, .3)[i])


# ------------------------------------------------------------------ somebody else, or something funny
@plate("body-no-reaction", "a push that moves nobody: she stands upright and only her arm goes out, he stands like a post", "her weight goes into the push from the hind foot. His chest gives way first, the head comes after it, then a foot steps back", rows=4, tall=400)
class _:
    def bad(c, i):
        floor(c, G - 12)
        he = figure("teo", (186, UP), K, "left", feet=[(184, 0), (193, 0)], ground=G)
        she = figure("mara", (66, UP), K, "right", feet=[(68, 0), (60, 0)], ground=G)
        she.arm("near", "relaxed" if i == 0 else "open", palm=False, swing=((-3, 9), (40, 78), (74, 88), (74, 88))[i], aim=(170, 30, 20, 20)[i])
        he.draw(c)
        she.draw(c)

    def good(c, i):
        floor(c, G - 12)
        he = (dict(hip=(186, UP), feet=[(184, 0), (193, 0)], look=(-1, 0)),
              dict(hip=(187, UP), feet=[(184, 0), (193, 0)], look=(-1, .2)),
              dict(hip=(194, UP + 5), feet=[(182, 0), (204, -10, 8)], lean=12, curve=14, tilt=-30, brow=(1, .5), mouth="oh"),
              dict(hip=(212, UP + 14), feet=[(184, -14), (240, 0)], lean=12, curve=-14, tilt=-6, brow=(1, .3), mouth="oh"))[i]
        she = (dict(hip=(56, UP), feet=[(58, 0), (50, 0)]),
               dict(hip=(60, UP + 8), feet=[(90, 0), (30, 20)], lean=10, curve=6, tilt=-8),
               dict(hip=(78, UP + 13), feet=[(98, 0), (30, 34)], lean=20, curve=8, tilt=-14),
               dict(hip=(80, UP + 10), feet=[(98, 0), (34, 26)], lean=8, curve=6, tilt=-8))[i]
        he = figure("teo", ground=G, k=K, view="left", **he)
        he.arm("near", "relaxed", palm=False, swing=((-3, 9), (-3, 9), (16, 34), (-26, 10))[i])
        if i > 1:
            he.arm("far", "relaxed", palm=True, swing=((0, 0), (0, 0), (26, 46), (34, 62))[i])
        she = figure("mara", ground=G, k=K, view="right", **she)
        if i == 2:                                             # her hand is on his chest
            she.arm("near", "open", palm=False, wrist=tuple(np.array(he.outward(he.bend([(-104, 150)])[0])) - (14, -10)), aim=24)
        else:
            she.arm("near", "relaxed" if i == 0 else "open", palm=False, swing=((-3, 9), (4, 112), 0, (62, 84))[i], aim=(170, 60, 0, 40)[i])
        he.draw(c)
        she.draw(c)


@plate("body-only-face", "laughs with the face alone: the body under it sits there like furniture", "breath in: shoulders up, head back. Then it bursts: the chest folds forward, the hand slaps the knee. The head comes up last", rows=4, tall=400)
class _:
    def scene(c, q, arm):
        k, x, seat = .36, 100, 326
        ground(c)
        chair(c, x, seat, 500, k)
        p = figure("mara", (x, seat - 58 * k), k, feet=[(x + 292 * k, 0), (x + 222 * k, 0)], ground=seat + 300 * k, **q)
        p.arm("near", **arm).arm("far", "flat", palm=True, touch=(x + 92, seat - 34)).draw(c)

    FACE = (dict(), dict(mouth="ee", smile=.6, lids=.3), dict(mouth="ah", smile=1, lids=1), dict(mouth="smile", smile=1, lids=.4))

    def bad(c, i):
        me = PLATES["body-only-face"].cls
        me.scene(c, dict(me.FACE[i], curve=6), dict(hand="flat", palm=False, touch=(178, 294)))

    def good(c, i):
        me = PLATES["body-only-face"].cls
        q = (dict(curve=6), dict(lean=-4, curve=-10, tilt=-8, shrug=(16, 16)), dict(lean=16, curve=36, tilt=-6), dict(lean=2, curve=12, tilt=-14, shrug=(6, 6)))[i]
        a = (dict(hand="flat", palm=False, touch=(178, 294)), dict(hand="relaxed", palm=False, swing=(12, 78), aim=70), dict(hand="flat", palm=False, touch=(196, 296)), dict(hand="flat", palm=False, swing=(6, 128), aim=-8))[i]
        me.scene(c, dict(me.FACE[i], **q), a)


@plate("body-frozen", "one drawing for the whole line. Only the lips move", "one change of pose, on the word that matters: the eyes, then the head, then shoulder and hand. Then hold", rows=3)
class _:
    def scene(c, i, arms, **q):
        ground(c)
        p = figure("teo", (150, 168 + 420 * .45), .45, "front", mouth=("ah", "oh", "ee")[i], **q)
        for s, a in arms.items():
            p.arm(s, **a)
        p.body(c)
        table(c, 292)
        p.arms(c)

    REST = dict(L=dict(hand="rest", palm=False, touch=(120, 326), aim=94, rests=True), R=dict(hand="rest", palm=False, touch=(180, 332), aim=-94, rests=True))

    def bad(c, i):
        me = PLATES["body-frozen"].cls
        me.scene(c, i, me.REST)

    def good(c, i):
        me = PLATES["body-frozen"].cls
        q = (dict(), dict(look=(.9, 0), face=.35, tilt=3), dict(look=(.8, 0), turn=.25, face=.5, tilt=8, lean=5, curve=5, shrug=(0, 16), brow=(1, 0)))[i]
        me.scene(c, i, dict(L=me.REST["L"], R=(me.REST["R"], me.REST["R"], dict(hand="open", palm=True, swing=(16, 146), aim=30))[i]), **q)


# ------------------------------------------------------------------ order in time
@plate("body-all-at-once", "eyes, head, chest and hand start together and arrive together, like a door on a hinge", "spread out: first the eyes, then the head, then chest and shoulder, the hand arrives last", rows=4)
class _:
    REST = dict(hand="relaxed", swing=(-2, 2))
    THERE = dict(hand="hold", palm=False, swing=(26, 142), aim=66)
    LAST = dict(look=(1, 0), face=.5, turn=.3, lean=8, curve=2, tilt=-1)

    def scene(c, arm, **q):
        me = PLATES["body-all-at-once"].cls
        new = lambda q: figure("mara", (70, 172 + 420 * .37), .37, "front", **q)
        ground(c)
        x, y = new(me.LAST).arm("R", **me.THERE).grip("R")     # the cup stands where the hand will be
        form(c, box(x - 26, y + 23, 160, 12), "wood", 3.4, 3, 0)
        if arm is not me.THERE:
            with at(c, x, y, .4):
                X.mug(c)
        new(q).arm("R", **arm, held=X.mug if arm is me.THERE else None).draw(c)

    def bad(c, i):
        me = PLATES["body-all-at-once"].cls
        if i > 1:
            return me.scene(c, me.THERE, **me.LAST)
        t = .5 * i
        me.scene(c, dict(hand="relaxed", palm=False, swing=(10, 112), aim=88) if i else me.REST, look=(t, 0), face=.5 * t, turn=.3 * t, lean=8 * t, curve=2 * t, tilt=-t)

    def good(c, i):
        me = PLATES["body-all-at-once"].cls
        q = (dict(look=(1, 0)), dict(look=(1, 0), face=.5, tilt=3), dict(look=(1, .1), face=.5, turn=.3, lean=8, curve=6, tilt=-3, shrug=(0, 12)), me.LAST)[i]
        me.scene(c, (me.REST, me.REST, dict(hand="relaxed", palm=False, swing=(6, 116), aim=88), me.THERE)[i], **q)


def flowerpot(c, i):
    """0 on the shelf, 1 falling, 2 and 3 in pieces."""
    form(c, box(196, 128, 120, 10), "wood", 3, 3, 0)
    if i < 2:
        with at(c, 232, (126, 262)[i], .8, (0, 38)[i]):
            form(c, "-20,-34! 20,-34! 14,0! -14,0! z", "clay", 3.4, 4, 8)
            form(c, box(-23, -42, 46, 12), "clay", 3.4, 5, 3)
            for x, y in ((-14, -72), (0, -84), (14, -70)):
                ink(c, [(x * .2, -42), (x, y)], 4, "soil", 3, second=0)
                form(c, ell(x, y, 10, 9), "lamp", 2.6, 4, 3)
    else:
        for j, (x, y, a) in enumerate(((206, 372, 20), (226, 378, -30), (252, 374, 70), (240, 366, 10))):
            with at(c, x, y, .8, a):
                form(c, "-14,-8! 10,-12! 14,8! -8,10! z", "clay", 3, j, 4)
        form(c, ell(230, 368, 13, 7), "lamp", 2.6, 4, 3)


@plate("body-early-reaction", "jumps back while the pot still stands on the shelf, and is calm again when it breaks", "first the reason, then the answer: it falls, it breaks, the eyes and the head go there, then the body jumps back", rows=4, tall=400)
class _:
    CALM = dict(hip=(92, UP), feet=stands(92))
    JUMP = dict(hip=(80, UP + 13), feet=[(40, 0), (108, 0, 5)], lean=-9, curve=-9, tilt=8, shrug=(26, 26), look=(.9, .9), face=.4, brow=(1, .4), mouth="oh", lids=-.3)

    def scene(c, i, q):
        floor(c, G - 12)
        flowerpot(c, i)
        p = figure("teo", ground=G, k=K, view="front", **q)
        if q is PLATES["body-early-reaction"].cls.JUMP:
            p.arm("L", "open", palm=True, swing=(38, 120), aim=-46).arm("R", "open", palm=True, swing=(22, 146), aim=24)
        p.draw(c)

    def bad(c, i):
        me = PLATES["body-early-reaction"].cls
        me.scene(c, i, me.JUMP if i < 2 else me.CALM)

    def good(c, i):
        me = PLATES["body-early-reaction"].cls
        me.scene(c, i, (me.CALM, me.CALM, dict(me.CALM, look=(.9, .9), face=.45, nod=.5, tilt=3, brow=(1, 0)), me.JUMP)[i])


@plate("body-card-on-stick", "slides in from the side, upright and all at once, like a card on a stick", "bends at the hips, outside the picture: the tilted head arrives first, a hand holds on to the frame, then the shoulders come", rows=3)
class _:
    def scene(c, i, p, hand=False):
        ground(c)
        p.draw(c)
        form(c, box(-20, -20, 134, 460), "wall2", 4, 1, 0)
        form(c, box(96, -20, 24, 460), "wood2", 4, 2, 6)
        if hand:
            p.ends(c)

    def bad(c, i):
        k = .5
        PLATES["body-card-on-stick"].cls.scene(c, i, figure("teo", ((40, 120, 200)[i], 170 + 420 * k), k, "front", look=(.6, 0)))

    def good(c, i):
        k = .5
        q = (dict(hip=(32, 420), lean=24, curve=26, tilt=-14), dict(hip=(66, 396), lean=20, curve=16, tilt=-10, shrug=(0, 8)), dict(hip=(188, 386), lean=5, curve=-4, tilt=2))[i]
        p = figure("teo", k=k, view="front", look=(.7, 0), **q)
        if i < 2:
            p.arm("L", "over", touch=(122, (262, 270)[i]), aim=70, behind=True)
        PLATES["body-card-on-stick"].cls.scene(c, i, p, i < 2)


@plate("body-flips", "looks to the other side, and the whole person is mirrored: buttons, streak of hair and shadow jump across", "only the head turns, by way of a view from the front. The body stays as it is, the shoulders follow later or not at all", rows=3)
class _:
    def one(c, face, look, turn=-.25):
        Person("mara", 183, 176, .47, turn=turn, face=face, look=(look, 0)).draw(c)

    def bad(c, i):
        ground(c)
        with at(c, 0 if i == 0 else 366, 0, sx=1 if i == 0 else -1):
            PLATES["body-flips"].cls.one(c, -.6, -.8)

    def good(c, i):
        ground(c)
        PLATES["body-flips"].cls.one(c, (-.6, 0, .6)[i], (-.8, .7, .9)[i], (-.25, -.25, -.15)[i])


@plate("body-rocks", "talks, and the whole figure swings from side to side like a bowling pin", "the body rests on its feet. When there is a reason the head moves, and after it the shoulders", rows=4, tall=400)
class _:
    def bad(c, i):
        floor(c, G - 12)
        with at(c, 137, G, 1, (-9, 9, -9, 9)[i]):
            figure("mara", (0, -650 * K), K, "front", feet=stands(0), ground=0, mouth=("ah", "ee", "oh", "ah")[i]).draw(c)

    def good(c, i):
        floor(c, G - 12)
        q = (dict(), dict(look=(.4, 0)), dict(look=(.8, 0), face=.35, tilt=8), dict(look=(.8, 0), face=.4, turn=.2, tilt=9, curve=5, shrug=(0, 14)))[i]
        p = figure("mara", (137, UP), K, "front", feet=stands(137), ground=G, mouth=("ah", "ee", "oh", "ah")[i], **q)
        if i == 3:
            p.arm("R", "open", palm=True, swing=(14, 112), aim=74)
        p.draw(c)


# ------------------------------------------------------------------ jumping and riding
@plate("body-leap-glides", "over the puddle like a paper figure on a thread: legs closed, arms down, no push, no landing", "bent knees, then the hind foot pushes off; in the air the legs are open; the front foot lands and the knee gives", rows=4, tall=400)
class _:
    def scene(c, p):
        floor(c, G - 14)
        form(c, ell(124, G - 1, 42, 7), "night", 2.6, 3, 0)
        p.draw(c)

    def bad(c, i):
        k = .22
        x, up = ((44, 0), (94, 58), (152, 58), (202, 0))[i]
        PLATES["body-leap-glides"].cls.scene(c, figure("teo", (x, G - 650 * k - up), k, feet=[(x + 2, 0, up), (x - 6, 0, up)], ground=G))

    def good(c, i):
        k = .22
        q = (dict(hip=(46, G - 440 * k), lean=30, curve=20, tilt=-24, feet=[(60, 0), (52, 0)]),
             dict(hip=(84, G - 676 * k), lean=14, curve=4, tilt=-8, feet=[(142, -12, 62), (56, 48)]),
             dict(hip=(126, G - 800 * k), lean=10, curve=6, tilt=-8, feet=[(200, -22, 60), (52, 48, 84)]),
             dict(hip=(166, G - 500 * k), lean=20, curve=18, tilt=-18, feet=[(188, 0), (86, 52, 34)]))[i]
        p = figure("teo", ground=G, k=k, look=(1, 0), **q)
        a, b = (((-46, -30), (-40, -22)), ((-30, -4), (50, 84)), ((58, 96), (96, 128)), ((84, 116), (40, 76)))[i]
        PLATES["body-leap-glides"].cls.scene(c, p.arm("near", "relaxed", swing=a).arm("far", "relaxed", swing=b))


def horse(c, i):
    """A horse in four moments of a canter, facing right. (0, 0) is the middle of its body."""
    legs_ = (((-46, 8), (-70, 46), (-94, 66), (-108, 92)), ((-46, 8), (-50, 48), (-72, 72), (-68, 100)), ((-46, 8), (-34, 46), (-50, 74), (-40, 104)), ((-46, 8), (-56, 48), (-76, 72), (-84, 100))), \
        (((46, 8), (66, 44), (90, 62), (104, 86)), ((46, 8), (58, 48), (62, 78), (70, 106)), ((46, 8), (48, 48), (44, 78), (48, 106)), ((46, 8), (70, 38), (62, 66), (54, 84)))
    for far in (1, 0):
        for v in legs_:
            q = np.array(v[(i + far) % 4], float) + (8 * far, -4 * far)
            tube(c, [tuple(e) for e in q], 11, 5, tone("wood", -.6) if far else "wood", seed=3 + far, w=3.2)
            form(c, Shape([q[-1] + (-6, -4), q[-1] + (6, -4), q[-1] + (9, 7), q[-1] + (-7, 7)], [1] * 4, True), "soil", 2.8, 4, 2)
    ink(c, [(-62, -18), (-86, -8), (-96, 30)], 13, "soil", 5, (0, .7), second=0)
    form(c, "-64,-18 -44,-34 0,-27 34,-36 60,-74 78,-92 83,-106! 91,-90 108,-70 124,-48 116,-38 98,-44 84,-52 64,-10 54,18 10,27 -30,22 -58,20 -70,2 z", "wood", 3.6, 6, 14)
    ink(c, [(32, -38), (52, -72), (78, -96)], 11, "soil", 6, (.2, .2), second=0)
    wash(c, ell(97, -72, 2.6, 3.2), "ink")
    ink(c, [(118, -47), (108, -44)], 2.2, "ink", 7, second=0)
    form(c, "-26,-32 0,-29 24,-34 20,-18 0,-14 -22,-17 z", "roof", 3, 8, 4)


@plate("body-stiff-rider", "horse and rider go up and down as one piece, as if glued together", "the horse goes up, the hips follow, the back bends, the head comes last and stays most level. The hands go with the reins", rows=4, tall=400)
class _:
    TURN, UP_ = (-9, -2, 9, 2), (2, -14, -4, 6)

    def ride(c, i, p, turn, up):
        with at(c, 126, 268 + up, turn=turn):
            horse(c, i)
        p.legs.pop(p.own("far"), None)
        p.draw(c)
        a = math.radians(turn)
        mouth = (126 + 104 * math.cos(a) + 50 * math.sin(a), 268 + up + 104 * math.sin(a) - 50 * math.cos(a))
        hand = p.grip("near")
        ink(c, [hand, ((hand[0] + mouth[0]) / 2, (hand[1] + mouth[1]) / 2 + 5), mouth], 2, "ink", 5, (.2, .2), second=0)

    def person(hip, reins=(24, 82), **q):
        k = .2
        p = figure("mara", hip, k, feet=[(hip[0] + 22, -8), (hip[0], 0)], ground=hip[1] + 560 * k, wear=dict(bottom="trousers", low="wall2"), **q)
        return p.arm("near", "fist", swing=reins).arm("far", "fist", swing=(reins[0] + 4, reins[1] - 2))

    def bad(c, i):
        me = PLATES["body-stiff-rider"].cls
        floor(c, G - 14)
        t, u = me.TURN[i], me.UP_[i]
        with at(c, 126, 268 + u, turn=t), at(c, -126, -268):
            me.ride(c, i, me.person((124, 226)), 0, 0)

    def good(c, i):
        me = PLATES["body-stiff-rider"].cls
        floor(c, G - 14)
        t, u = me.TURN[i], me.UP_[i]
        q = (dict(hip=(120, 230), lean=10, curve=10, tilt=-14), dict(hip=(122, 213), lean=4, curve=20, tilt=-16), dict(hip=(127, 217), lean=-10, curve=14, tilt=0, reins=(34, 64)), dict(hip=(124, 234), lean=-4, curve=6, tilt=-2))[i]
        me.ride(c, i, me.person(**q), t, u)


# ------------------------------------------------------------------ how a body stands and sits
@plate("body-one-leg", "on the left one leg is missing, on the right the legs are crossed like scissors: nothing carries the person", "two knees and two shoes. The weight is on one leg: this hip is higher, the shoulder above it lower, the head over this foot")
class _:
    def bad(c):
        k, g = .37, 566
        floor(c, g - 18)
        p = figure("teo", (150, g - 650 * k), k, "right", feet=[(150, 0), (150, 0)], ground=g)
        p.legs.pop(p.own("far"))
        p.draw(c)
        x = 400
        figure("mara", (x, g - 640 * k), k, "front", feet=[(x + 46, 0), (x - 46, 0)], ground=g).draw(c)

    def good(c):
        k, g = .37, 566
        floor(c, g - 18)
        figure("teo", (146, g - 640 * k), k, "right", feet=[(172, 0), (118, 0)], ground=g, lean=-2, curve=5).draw(c)
        x = 400
        figure("mara", (x - 14, g - 634 * k), k, "front", feet=[(x - 24, 0), (x + 34, 0, -4)], ground=g, lean=5, curve=-9, tilt=3).arm("R", "relaxed", swing=(4, 12)).draw(c)


@plate("body-shelf", "the edge of the table is at the chin and the hands reach up to it: a child at the table of grown people", "the edge of the table is at elbow height: collar, shoulders and upper chest are above it, the forearms can lie on it")
class _:
    def bad(c):
        ground(c)
        p = Person("teo", 275, 444, .62)
        p.arm("L", "over", touch=(150, 410), aim=4).arm("R", "over", touch=(400, 410), aim=-4)
        p.draw(c)
        table(c, 404)
        p.ends(c)

    def good(c):
        ground(c)
        p = Person("teo", 275, 236, .62)
        p.arm("L", "rest", palm=False, swing=(14, -74), aim=92, rests=True).arm("R", "rest", palm=False, swing=(10, -68), aim=-100, rests=True)
        p.body(c)
        table(c, 404)
        p.arms(c)


@plate("body-bottom-edge", "leans up behind the table, and below the shirt there is a strip of wall: one sees where the drawing ends", "the body is drawn far down and cut off by the table itself. Test the highest pose")
class _:
    def scene(c, end):
        ground(c)
        p = Person("mara", 262, 206, .66, look=(.4, -.5)).arm("R", "open", palm=True, swing=(24, 158), aim=12)
        with inside(c, box(0, -50, HALF, end + 50)):
            p.draw(c)
            if end < 500:
                ink(c, [(120, end), (420, end)], 5, "ink", 3, (0, 0))
        if end < 500:                                          # the line belongs to the body only
            with inside(c, box(0, end - 4, 152, 60)):
                ground(c)
            with inside(c, box(378, end - 4, 200, 60)):
                ground(c)
        table(c, 470)

    def bad(c):
        PLATES["body-bottom-edge"].cls.scene(c, 424)

    def good(c):
        PLATES["body-bottom-edge"].cls.scene(c, 600)


@plate("body-coat-tone", "at the waist the coat changes its tone along a straight line: an upper and a lower drawing were put together", "one coat from the collar to the hem, with one shadow that runs all the way down")
class _:
    def scene(c, two):
        k, g = .4, 582
        floor(c, g - 20)
        for low in (0, 1) if two else (0,):
            wear = dict(top="coat", main="wool2" if not low else tone("wool2", .8), cuff="coat", sleeve=2., trim="wool2")
            with inside(c, box(0, 322 if low else -50, HALF, 700)):
                figure("teo", (275, g - 644 * k), k, "front", feet=[(252, 0), (300, 0, -4)], ground=g, wear=wear).draw(c)

    def bad(c):
        PLATES["body-coat-tone"].cls.scene(c, True)

    def good(c):
        PLATES["body-coat-tone"].cls.scene(c, False)


if __name__ == "__main__":
    main(sys.argv[1:])
