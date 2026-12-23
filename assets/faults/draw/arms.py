# BAD DRAWINGS ON PURPOSE, never copy from here. To copy: assets/kit/limbs.py and the examples in assets/kit/shots/sheets.py
"""The teaching pictures for the arm cards. How to call it: see the top of plates.py."""
from plates import *
from plates import H, X, limbs, people, sk, solid
from timing import arc, unroll


# ------------------------------------------------------------------ helpers
@contextmanager
def forced(side, E=None, W=None, aim=None, S=None):
    """The joints of one arm are put where no arm would put them. Points of the picture."""
    def pose(p, s, *a, **k):
        q = old(p, s, *a, **k)
        if s == side:
            for name, v in (("S", S), ("E", E), ("W", W)):
                if v is not None:
                    q[name] = p.inward(v)
            if aim is not None:
                q["angle"] = aim
            q["turn"] = (q["angle"] - math.degrees(math.atan2(q["W"][0] - q["E"][0], q["E"][1] - q["W"][1])) + 180) % 360 - 180
        return q
    with changed(limbs, "pose", pose) as old:
        yield


def joints(p, side):
    """Shoulder, elbow and wrist of an arm, in the picture."""
    q = limbs.pose(p, side, **p.does[side])
    return [np.array(p.outward(q[k])) for k in "SEW"]


def across(S, E, W):
    """The elbow on the other side of the line from shoulder to wrist: the second solution."""
    u = (W - S) / np.hypot(*(W - S))
    return S + 2 * u * (u @ (E - S)) - (E - S)


def mitten(c, p, W, aim, hand="open", palm=True, own="left", color="wool", k=None):
    """A hand with its cuff at a point of the picture."""
    k = k or p.k * p.hand
    with at(c, *W, k, turn=aim):
        H.OWNED[0] = True
        H.hand(c, H.look_up(hand, palm), own, palm, p.skin)
        form(c, Shape([(-31, 10), (0, 4), (31, 10), (34, 44), (0, 38), (-34, 44)], [1, 0, 1, 1, 0, 1], True), color, 4.2, 3, 8)


# ------------------------------------------------------------------ what the client caught first
@plate("arm-too-short", "the forearm is a stub, half as long as the upper arm, and the hand is bent off it by 90 degrees", "elbow to wrist is .85 of shoulder to elbow, the wrist bends by less than 70 degrees. Let it hang: the elbow is at the waist")
class _:
    def scene(c, **how):
        ground(c)
        Person("mara", 300, 236, .88, look=(-.5, .3)).arm("L", "hold", palm=False, held=X.mug, **how).draw(c)

    def bad(c):
        with forced("L", E=(112, 470), W=(142, 388), aim=108):
            PLATES["arm-too-short"].cls.scene(c, swing=(8, 200))

    def good(c):
        PLATES["arm-too-short"].cls.scene(c, elbow=(112, 470), wrist=(188, 338), aim=82)


@plate("arm-out-of-chest", "to the side, forward, across the body: the sleeve begins in the middle of the chest, and the shoulder of the jacket stays behind, empty", "the shoulder belongs to the arm: one line from the collar over the shoulder into the sleeve. The trunk keeps no corner of its own", rows=3)
class _:
    def one(i):
        """The person, the arm, and where the sleeve begins in the bad row."""
        if i == 0:
            return Person("mara", 128, 176, .47, look=(.7, 0), turn=.1).arm("R", "open", palm=True, swing=(82, 146), aim=8), "R", (40, 122)
        if i == 1:
            return Person("mara", 96, 176, .47, view="right").arm("near", "open", palm=False, swing=(62, 84), aim=70), "near", (62, 150)
        return Person("mara", 186, 176, .47, look=(-.4, .3)).arm("R", "flat", palm=False, elbow=(248, 289), wrist=(167, 261), aim=-76), "R", (34, 150)

    def bad(c, i):
        ground(c, "wall2" if i == 1 else "wall")
        p, side, S = PLATES["arm-out-of-chest"].cls.one(i)
        q = limbs.pose(p, side, **p.does[side])
        color, how = p.wear["main"], p.does.pop(side)
        p.arm("near" if side == "far" else side, "relaxed")    # for the trunk: an arm that is not drawn
        with changed(p, "arms", lambda c: None):
            p.body(c)
        other = "far" if side == "near" else "L"
        if side == "R":
            limbs.arm(c, p, other, **p.does.get(other, dict(hand="relaxed")))
        with p.place(c):
            j = p.shoulder(side)
            (x, y), (u, v) = j["S"], j["pit"]
            if side == "R":                                   # the shoulder of the jacket, as if it hung on a hanger
                empty = Shape([(56, 8), (x * .62, 12), (x + 26, 26), (x + 30, 66), (u + 6, v + 8), (u - 40, v + 20), (40, 90)], [1, 0, 1, 0, 1, 1, 1], True)
                edge_ = [(56, 8), (x * .62, 12), (x + 26, 26), (x + 30, 66), (u + 6, v + 8), (u + 2, 300)]
                corner = [1, 0, 1, 0, 0, 0]
            else:
                empty = Shape([(-46, 6), (-88, 34), (-96, 90), (-88, 180), (-20, 180), (0, 40)], [1, 1, 0, 1, 1, 1], True)
                edge_, corner = [(-44, 4), (-92, 30), (-99, 92), (-86, 190)], [1, 1, 0, 0]
            f = wash(c, empty, color)
            if side == "R":
                shadow(c, f, tone(color, -1), 14, 3)
            ink(c, Shape(edge_, corner), 4.8, "ink", 3, (.2, .4))
            E, W = q["E"], q["W"]
            u = (E - np.array(S)) / np.hypot(*(E - np.array(S)))
            tube(c, [S, tuple(S + (E - S) * .5), tuple(E + u * 14)], 50, 42, color, shut=True, seed=5)
            tube(c, [tuple(E), tuple(E + (W - E) * .5), tuple(W)], 41, 33, color, shut=True, seed=7)
            wash(c, ell(*(E + (W - E) * .06), 37), color)      # no seam at the elbow
            with changed(p, "k", 1):
                mitten(c, p, W, q["angle"], how["hand"], q["palm"], p.own(side), tone(color, -.2), 1.)
        q = dict(q, S=np.array(S, float))
        PLATES["arm-out-of-chest"].cls.log(c, p, side, q)

    def log(c, p, side, q):
        """So that the measuring sees where this sleeve starts."""
        with p.place(c):
            m = c.getTotalMatrix()
            at_ = lambda v: tuple(m.mapXY(*map(float, v)))
            limbs.LOG.append(dict(kind="arm", id=p.id, owner=p.name, side=side, own=p.own(side), hand="", behind=False, r=20, S=at_(q["S"]), E=at_(q["E"]), W=at_(q["W"]), H=at_(q["W"] + (q["W"] - q["E"]) * .2)))

    def good(c, i):
        ground(c, "wall2" if i == 1 else "wall")
        PLATES["arm-out-of-chest"].cls.one(i)[0].draw(c)


@plate("arm-elbow-backwards", "the elbow lies in front of the belly and the forearm comes back out: no arm can do that", "the elbow stays on its owner's own side, outside the line from shoulder to hand: low beside the waist. Then do the pose yourself")
class _:
    def bad(c):
        ground(c)
        with forced("R", E=(262, 460), W=(400, 366), aim=30):
            Person("teo", 240, 236, .82, look=(.5, 0)).arm("R", "open", palm=True, swing=(6, 170)).draw(c)
        wash(c, ell(347, 299, 8, 9), "shirt")                  # a scrap of skin that this impossible pose leaves on the sleeve

    def good(c):
        ground(c)
        Person("teo", 240, 236, .82, look=(.5, 0)).arm("R", "open", palm=True, elbow=(424, 452), wrist=(450, 326), aim=20).draw(c)


@plate("arm-from-edge", "a sleeve comes in at the edge of the picture. Nobody stands there: whose arm is it?", "first the person, then the arm: shoulder, elbow and hand come in together, or we saw before that they stand there", rows=3)
class _:
    def scene(c, i, who):
        ground(c)
        Person("mara", 84, 168, .5, look=(.9, .1), brow=(0, .4 * i)).draw(c)

    def bad(c, i):
        PLATES["arm-from-edge"].cls.scene(c, i, False)
        if i:
            x = (0, 330, 268)[i]
            tube(c, [(430, 236), (x + 40, 229)], 23, 17, "roof")
            lone(c, "cup", False, x, 220, .5, -78, "left", held=X.cup, skin="skin2", long=60, cloth="roof")

    def good(c, i):
        PLATES["arm-from-edge"].cls.scene(c, i, True)
        if i:
            Person("teo", (0, 344, 326)[i], 160, .5, view="left", look=(1, .1)).arm("near", "cup", swing=((0, 0), (4, 58), (16, 76))[i], aim=(0, -78, -84)[i], held=X.cup).draw(c)


# ------------------------------------------------------------------ shape and joints
@plate("arm-hose", "a smooth curve like a pipe: you cannot point at the elbow", "a V: two straight parts and a corner. Folds on the inner side of the bend, none on the outer side")
class _:
    def bad(c):
        ground(c)
        p = Person("mara", 230, 250, .86, look=(.5, 0)).arm("R", "open", palm=True, swing=(10, 168))
        p.body(c)
        tube(c, curve((318, 304), (356, 330), (372, 400), (404, 446), (446, 430), (462, 370), (452, 300)), 36, 24, "wool")
        mitten(c, p, (451, 296), 4)

    def good(c):
        ground(c)
        Person("mara", 230, 250, .86, look=(.5, 0)).arm("R", "open", palm=True, elbow=(404, 474), wrist=(446, 334), aim=16).draw(c)


@plate("arm-doll-joint", "an ink arc runs over the top of the shoulder: the arm is a closed piece, plugged on like a doll's", "one line from the collar over the shoulder and down the outside of the arm, without a break. Only the armpit has a short inner line")
class _:
    def bad(c):
        ground(c)
        p = Person("teo", 290, 226, .92, turn=.1, look=(-.4, 0), wear=dict(sleeve=2., main="shirt", cuff="shirt")).arm("L", "flat", palm=False, swing=(12, -96), aim=88)
        S, E, W = joints(p, "L")
        p.draw(c)
        tube(c, [S + (6, -2), E], 45, 38, "shirt", True)
        c.save()
        c.clipPath(path(ell(*S, 60, 70)), sk.ClipOp.kDifference, True)
        p.arms(c)
        c.restore()
        ink(c, [S + (-40, 34), S + (-46, -10), S + (-14, -46), S + (30, -36), S + (50, 6), S + (44, 40)], 5.4, "ink", 7, (.6, .6))

    def good(c):
        ground(c)
        Person("teo", 290, 226, .92, turn=.1, look=(-.4, 0), wear=dict(sleeve=2., main="shirt", cuff="shirt")).arm("L", "flat", palm=False, swing=(12, -96), aim=88).draw(c)


@plate("arm-dead-shoulder", "the arm goes up and the shoulder does not know: the arm turns like paper on a pin", "the shoulder rises with the arm, towards the ear, and the folds pull from the armpit. The other shoulder sinks")
class _:
    def bad(c):
        ground(c)
        p = Person("mara", 250, 344, .68, look=(.4, -.6))
        p.arm("R", "open", palm=True, swing=(10, 10))
        p.body(c)
        S = np.array(p.outward(p.shoulder("R")["S"]))
        tube(c, [S + (0, 6), S + (22, -120), S + (38, -214)], 32, 21, "wool", True)
        form(c, ell(*(S + (0, 4)), 7), "brass", 3, 2, 2)
        mitten(c, p, S + (40, -222), 8)

    def good(c):
        ground(c)
        Person("mara", 244, 356, .68, lean=-3, tilt=-2, look=(.4, -.6)).arm("R", "open", palm=True, swing=(158, 176), aim=10).draw(c)


@plate("arm-kite-elbow", "a sharp corner sticks out of the bent sleeve like the tip of a kite", "the outside of the elbow is round. The inner lines stop at the crease")
class _:
    def scene(c):
        ground(c)
        p = Person("mara", 310, 236, .92, turn=-.1, look=(-.5, .2)).arm("L", "relaxed", palm=False, elbow=(118, 470), wrist=(196, 350), aim=36)
        p.draw(c)
        return p

    def bad(c):
        p = PLATES["arm-kite-elbow"].cls.scene(c)
        S, E, W = joints(p, "L")
        spike = Shape([E + (-37, -44), E + (-62, 74), E + (40, 20), E + (10, -34)], [1, 1, 1, 1], True)
        wash(c, spike, "wool")
        ink(c, [E + (-38, -60), E + (-62, 74)], 5, "ink", 3, (.8, .1))
        ink(c, [E + (-62, 74), E + (48, 12)], 5, "ink", 4, (.1, .8))

    def good(c):
        PLATES["arm-kite-elbow"].cls.scene(c)


@plate("arm-third", "a new arm lies over a sleeve that hangs there already: three arms", "take the hanging sleeve off first, then draw the new arm in its place, for the whole gesture. Then count")
class _:
    def bad(c):
        ground(c)
        Person("mara", 196, 250, .8, look=(.5, 0)).draw(c)
        Person("mara", 196, 250, .8, look=(.5, 0)).arm("R", "open", palm=True, swing=(30, 146), aim=26).arms(c)

    def good(c):
        ground(c)
        Person("mara", 196, 250, .8, look=(.5, 0)).arm("R", "open", palm=True, swing=(30, 146), aim=26).draw(c)


# ------------------------------------------------------------------ two people, and people behind things
def friends():
    return (Person("mara", 160, 262, .74, turn=.35, look=(.7, 0), mouth="smile", smile=1), Person("teo", 368, 250, .74, turn=-.2, look=(-.6, 0)))


@plate("arm-round-shoulder", "the whole arm lies in front of the other person: it is one layer", "draw the arm twice: all of it behind the back, then only the finger ends that come over the far shoulder")
class _:
    def bad(c):
        ground(c)
        she, he = friends()
        he.draw(c)
        she.arm("R", "rest", palm=False, elbow=(376, 372), wrist=(432, 262), aim=70).draw(c)

    def good(c):
        ground(c)
        she, he = friends()
        she.arm("R", "over", touch=(478, 280), aim=24, behind=True)
        she.draw(c)
        he.draw(c)
        she.ends(c)


@plate("arm-starts-in-neighbour", "a sleeve begins in the middle of somebody else's chest", "the one in front has a clear edge over the arm behind, with a small shadow on that sleeve. The arm starts at its owner's shoulder")
class _:
    def two():
        he = Person("teo", 140, 252, .78, look=(.6, 0), smile=1, wear=dict(sleeve=2., cuff="shirt")).arm("R", "open", palm=True, swing=(56, 160), aim=14)
        she = Person("mara", 288, 282, .78, look=(-.3, -.2))
        return he, she

    def bad(c):
        ground(c)
        he, she = PLATES["arm-starts-in-neighbour"].cls.two()
        he.body(c)
        she.draw(c)
        with inside(c, box(306, -100, 400, 900)):
            he.arms(c)

    def good(c):
        ground(c)
        he, she = PLATES["arm-starts-in-neighbour"].cls.two()
        he.draw(c)
        she.draw(c)


@plate("arm-poles", "the rim hides the shoulders, and straight arms stand up from the boat like poles", "raise the people until both shoulders show above the rim. Then the sleeves start above it and the elbows bend over it")
class _:
    def water(c):
        ground(c, "wall2")
        wash(c, "-20,470! 120,462 275,474 430,464 580,472! 580,700! -20,700! z", "night")

    def boat(c):
        form(c, "24,392! 275,414 526,392! 500,470 440,532! 110,532! 50,470 z", "wood", 5, 2, 12)
        ink(c, "30,420 275,444 520,420", 3, mix("wood", "ink", .5), 3, a=.8)
        for i in range(5):
            ink(c, [(30 + 108 * i, 548 + 7 * (i % 2)), (76 + 108 * i, 542), (120 + 108 * i, 550)], 3.4, tone("night", 1), i, a=.7)

    def bad(c):
        me = PLATES["arm-poles"].cls
        me.water(c)
        for who, x in (("teo", 170), ("mara", 380)):
            p = Person(who, x, 398, .5, smile=1, wear=dict(sleeve=2., cuff="shirt") if who == "teo" else None)
            for s in "LR":
                p.arm(s, "open", palm=True, swing=(176, 180), aim=-4 if s == "L" else 4)
            with inside(c, box(0, 0, HALF, 440)):
                p.draw(c)
        me.boat(c)

    def good(c):
        me = PLATES["arm-poles"].cls
        me.water(c)
        a = Person("teo", 168, 262, .5, smile=1, look=(.4, 0)).arm("L", "rest", palm=False, elbow=(70, 384), wrist=(132, 410), aim=86, rests=True)
        b = Person("mara", 378, 266, .5, smile=1).arm("R", "open", palm=True, swing=(16, 164), aim=12)
        with inside(c, box(0, 0, HALF, 440)):
            a.body(c)
            b.draw(c)
        me.boat(c)
        a.arms(c)


# ------------------------------------------------------------------ movements
def reach(c, i, thing=True):
    ground(c)
    form(c, box(262, 252, 200, 200), "wood", 4.6, 2, 0)
    if i < 2:
        with at(c, 318, 224, .46):
            X.mug(c)


@plate("arm-grows", "the elbow stays, the wrist slides to the cup, and the forearm gets longer with every drawing", "turn the angles at shoulder and elbow: both halves keep their length. The elbow leads, the hand follows, the body leans", rows=3)
class _:
    def bad(c, i):
        reach(c, i)
        W = ((172, 262), (226, 244), (276, 230))[i]
        with forced("R", E=(152, 292), W=W, aim=(110, 84, 80)[i]):
            Person("mara", 78, 160, .46, look=(.9, .4), turn=.2).arm("R", ("relaxed", "relaxed", "hold")[i], palm=True, swing=(8, 60), held=X.mug if i == 2 else None).draw(c)

    def good(c, i):
        reach(c, i)
        p = Person("mara", (78, 84, 92)[i], (160, 162, 165)[i], .46, look=(.9, .4), turn=.2, lean=(0, 3, 7)[i])
        p.arm("R", ("relaxed", "relaxed", "hold")[i], palm=True, **({"touch": (318, 226), "aim": 78, "elbow": (208, 284)} if i == 2 else {"swing": ((8, 30), (14, 74))[i], "aim": (150, 96)[i]}), held=X.mug if i == 2 else None).draw(c)


@plate("arm-elbow-flips", "in the second drawing the elbow has jumped to the other side of the arm", "the elbow stays on one side for the whole gesture. If it must change, it passes through a nearly straight arm", rows=3)
class _:
    def wave(c, i):
        ground(c)
        return Person("mara", 104, 176, .48, look=(.5, 0), turn=.1).arm("R", "open", palm=True, swing=((26, 118), (34, 142), (40, 164))[i], aim=(66, 34, 12)[i])

    def bad(c, i):
        p = PLATES["arm-elbow-flips"].cls.wave(c, i)
        if i == 1:
            S, E, W = joints(p, "R")
            with forced("R", E=tuple(across(S, E, W)), W=tuple(W), aim=34):
                return p.draw(c)
        p.draw(c)

    def good(c, i):
        PLATES["arm-elbow-flips"].cls.wave(c, i).draw(c)


@plate("arm-odd-way", "to scratch the chin the arm first swings far out to the side and up, like a windmill", "the short way, slightly curved, close to the body: the elbow stays low and the forearm turns up", rows=3)
class _:
    def bad(c, i):
        ground(c)
        p = Person("teo", 140, 184, .46, look=(.2, 0))
        p.arm("R", "relaxed", palm=i < 2, swing=((8, 24), (108, 158), (24, 208))[i], aim=(150, 14, -40)[i]).draw(c)

    def good(c, i):
        ground(c)
        p = Person("teo", 140, 184, .46, look=(.2, 0))
        p.arm("R", "relaxed", palm=False, swing=((8, 24), (16, -112), (24, 208))[i], aim=(150, -66, -40)[i]).draw(c)


@plate("arm-piece-missing", "for one drawing a piece of the forearm is gone: a hole that flashes by", "after every joining or cutting of shapes, test a point that must lie inside. If it does not, repeat with a tiny shift", rows=3)
class _:
    def wave(c, i):
        ground(c)
        return Person("mara", 110, 176, .5, look=(.6, 0), smile=1).arm("R", "open", palm=True, swing=((34, 128), (36, 142), (38, 156))[i], aim=(44, 28, 14)[i])

    def bad(c, i):
        p = PLATES["arm-piece-missing"].cls.wave(c, i)
        if i == 1:
            _, E, W = joints(p, "R")
            m, u = E * .52 + W * .48, (W - E) / np.hypot(*(W - E))
            n = np.array((-u[1], u[0]))
            c.save()
            c.clipPath(path(Shape([m - u * 24 - n * 44, m - u * 15 + n * 44, m + u * 26 + n * 44, m + u * 14 - n * 44], [1] * 4, True)), sk.ClipOp.kDifference, True)
            p.draw(c)
            c.restore()
        else:
            p.draw(c)

    def good(c, i):
        PLATES["arm-piece-missing"].cls.wave(c, i).draw(c)


@plate("arm-sleeve-vanishes", "the arm comes down, and in the last drawing it is gone, sleeve and all", "the last drawing of the arm is the same as the body at rest: same width, same folds, same hand", rows=3)
class _:
    def lower(c, i):
        ground(c)
        p = Person("teo", 144, 172, .5, look=((.4, 0), (.2, .2), (0, 0))[i], wear=dict(sleeve=2., cuff="shirt"))
        return p.arm("R", ("open", "relaxed", "relaxed")[i], palm=i < 2, swing=((20, 156), (10, 58), (3, 1))[i], aim=(10, 104, 178)[i])

    def bad(c, i):
        p = PLATES["arm-sleeve-vanishes"].cls.lower(c, i)
        (p.body if i == 2 else p.draw)(c)

    def good(c, i):
        PLATES["arm-sleeve-vanishes"].cls.lower(c, i).draw(c)


@plate("arm-twin-gesture", "both arms do the same on every word, like a picture and its mirror, and the shoulders bounce along", "one gesture for one line, with one arm. The other arm rests, or answers later and smaller", rows=3)
class _:
    def bad(c, i):
        ground(c)
        a, b = ((10, 140), (22, 168), (10, 140))[i]
        p = Person("mara", 183, (176, 164, 176)[i], .43, mouth=("ah", "ee", "oh")[i], brow=(1, 1))
        for s, m in (("L", -1), ("R", 1)):
            p.arm(s, "open", palm=True, swing=(a, b), aim=m * (34, 14, 34)[i])
        p.draw(c)

    def good(c, i):
        ground(c)
        p = Person("mara", 183, 176, .43, mouth=("ah", "ee", "oh")[i], tilt=(0, 3, 2)[i], turn=(0, .1, .1)[i])
        if i:
            p.arm("R", ("", "open", "relaxed")[i], palm=True, swing=((0, 0), (18, 160), (10, 128))[i], aim=(0, 14, 62)[i])
        p.draw(c)


@plate("arm-tentacle-folds", "half-way the arm of the octopus lies folded and has become short: its points slid from pose to pose", "every short piece turns, from the root to the tip. The length stays, and the tip arrives last (unroll in timing.py)", rows=4)
class _:
    A = [(150, 250), (190, 262), (226, 290), (250, 322), (238, 334), (216, 322)]
    B = [(150, 250), (178, 206), (184, 154), (166, 104), (134, 84), (112, 104)]

    def beast(c, line):
        ground(c, "wall2")
        for v in ("70,276 40,300 34,330 12,336", "96,284 88,318 100,340 84,352", "122,282 136,312 128,340 148,350"):
            tube(c, curve(*[tuple(map(float, q.split(","))) for q in v.split()]), 13, 5, "clay", seed=len(v), w=4)
        tube(c, line, 15, 4.5, "clay", w=4.4)
        form(c, "44,250 30,196 58,146 104,140 146,172 150,222 140,266 96,288 60,280 z", "clay", 5, 3, 14)
        for x in (84, 122):
            form(c, ell(x, 214, 12, 15), "white", 3.4, x, 2)
            wash(c, ell(x + 4, 212, 5.5, 8), "ink")

    def bad(c, i):
        me = PLATES["arm-tentacle-folds"].cls
        a, b = (np.array(evenly(v, 24)) for v in (me.A, me.B))
        me.beast(c, a + (b - a) * (0, .42, .62, 1)[i])

    def good(c, i):
        me = PLATES["arm-tentacle-folds"].cls
        me.beast(c, unroll((0, .4, .68, 1)[i], me.A, me.B))


# ------------------------------------------------------------------ one body
@plate("shoulder-two-humps", "from the collar to the elbow the outline has TWO humps, and a seam runs from the shoulder into the armpit: a sleeve sewn to a flat trunk", "ONE hump. The chest runs into the arm without a line, and the folds start at the armpit. Trunk, shoulders and arms are one body in one pose")
class _:
    def one():
        return Person("mara", 330, 246, 1.02, look=(-.6, .2), turn=-.15, wear=dict(top="jumper")).arm("L", "relaxed", palm=False, swing=(24, -28), aim=150)

    def bad(c):
        ground(c)
        p = PLATES["shoulder-two-humps"].cls.one()
        q = limbs.pose(p, "L", **p.does["L"])
        how = p.does.pop("L")
        with changed(p, "arms", lambda c: None), changed(limbs, "arm", lambda c, who, side, **a: old(c, who, side, **a) if side == "R" else None) as old:
            p.body(c)
        with p.place(c):
            j, color, dark = p.shoulder("L"), "wool", tone("wool", -1)
            (x, y), (u, v) = j["S"], j["pit"]
            trunk = Shape([(-68, 12), (x * .60, 8), (x * .92, 20), (x - 2, 62), (x + 8, 130), (u + 10, v + 40), (-20, 170)], [1, 0, 0, 0, 0, 1, 1], True)
            wash(c, trunk, color)
            ink(c, Shape([(-70, 8), (x * .60, 6), (x * .92, 18), (x - 4, 58), (x + 4, 100)], [1, 0, 0, 0, 0]), 4.8, "ink", 3, (.2, .4))
            S = np.array((x - 10., y + 42.))                  # the sleeve has a shoulder of its own, lower and further out
            E, W = q["E"] + (-14, 26), q["W"] + (-14, 26)
            u_ = (E - S) / np.hypot(*(E - S))
            tube(c, [tuple(E - u_ * 8), tuple(E + (W - E) * .5), tuple(W)], 42, 34, color, shut=True, seed=7)
            tube(c, [tuple(S), tuple(S + (E - S) * .5), tuple(E + u_ * 10)], 52, 42, color, shut=True, seed=5)
            wash(c, ell(*(E + (W - E) * .08), 38), color)
            for i, (a, b) in enumerate((((x + 24, 26), (u + 24, v + 26)), ((x + 33, 28), (u + 33, v + 26)))):     # the seam, sewn twice
                ink(c, [a, ((a[0] + b[0]) / 2 + 10, (a[1] + b[1]) / 2), b], (4.6, 2.4)[i], ("ink", dark)[i], 9 + i, (.2, .2))
            with changed(p, "k", 1):
                mitten(c, p, W, q["angle"], how["hand"], q["palm"], p.own("L"), tone(color, -.2), p.hand)

    def good(c):
        ground(c)
        PLATES["shoulder-two-humps"].cls.one().draw(c)


@plate("far-shoulder-too-far", "she is turned three quarters, and both shoulders are equally far from the neck: a flat trunk under a turned head", "the shoulder that is further away from us comes close to the neck, and the chest comes round. Look at the buttons: less than half as much cloth beyond them")
class _:
    def one(c, far):
        ground(c)
        Person("mara", 270, 262, .98, turn=0. if far else .9, face=1., look=(.7, 0)).draw(c)

    def bad(c):
        PLATES["far-shoulder-too-far"].cls.one(c, True)

    def good(c):
        PLATES["far-shoulder-too-far"].cls.one(c, False)


if __name__ == "__main__":
    main(sys.argv[1:])
