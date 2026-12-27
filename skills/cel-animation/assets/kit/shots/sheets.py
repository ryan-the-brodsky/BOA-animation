"""Reference sheets, not part of the film: look at them before you choose a hand or an arm.   python look.py out.jpg w=1400 cols=1 hands@0 hands@1 hands@2 uses@0 uses@1 arms@0 cast@0 walk@0 walk@1 poses@0 bends@0"""
from types import SimpleNamespace
import numpy as np
from film import shot
from pen import *
from pen import H as TALL, sk, solid
from people import Person
from timing import clip, lerp, twos
from walk import Walk
import hands as H


def paper(c, color="wall"):
    """A plain painted ground."""
    wash(c, box(-50, -50, W + 100, TALL + 100), color)


def cuff(c):
    form(c, Shape([(-34, 16), (0, 10), (34, 16), (35, 60), (-35, 60)], [1, 0, 1, 1, 1], True), "wool", 4)


def mug(c):
    """A cup, upright, the middle of its body at (0, 0)."""
    form(c, Shape([(44, -28), (78, -30), (80, 22), (42, 28), (42, 14), (62, 8), (62, -14), (44, -14)], [1, 0, 0, 1, 1, 0, 0, 1], True), "china", 4, 3, 6)
    form(c, Shape([(-48, -56), (48, -56), (42, 54), (0, 62), (-42, 54)], [1, 1, 0, 0, 0], True), "china", 4.6, 1, 20)
    form(c, ell(0, -56, 48, 11), "check", 4, 2, 3)


def wine(c):
    """A glass with a stem, the middle of the stem at (0, 0)."""
    form(c, ell(0, 100, 34, 8), "steel", 3.4, 3, 2)
    form(c, Shape([(-4, -44), (4, -44), (3.4, 97), (-3.4, 97)], [1] * 4, True), "steel", 3.2, 2, 2)
    bowl = Shape([(-34, -132), (34, -132), (40, -92), (22, -54), (0, -44), (-22, -54), (-40, -92)], [1, 1, 0, 0, 0, 0, 0], True)
    wash(c, bowl, "white", .5)
    with inside(c, bowl):
        wash(c, box(-60, -100, 120, 80), "accent")
    outline(c, bowl, 4, "ink", 5)


def tumbler(c):
    """A plain glass, 76 wide. We see the thumb through it."""
    glass = Shape([(-40, -78), (40, -78), (34, 66), (0, 72), (-34, 66)], [1, 1, 1, 0, 1], True)
    wash(c, glass, "white", .5)
    with inside(c, glass):
        wash(c, box(-60, -34, 120, 120), "lamp", .85)
    outline(c, glass, 4.2, "ink", 5)


def cup(c):
    """A cup that is held by its handle: the outer bar of the handle is at (0, 0), the cup to the right of it."""
    form(c, Shape([(22, -52), (120, -52), (112, 26), (92, 52), (50, 52), (30, 26)], [1, 1, 0, 0, 0, 0], True), "china", 4.6, 1, 16)
    form(c, ell(71, -52, 49, 10), "check", 4, 2, 3)
    form(c, Shape([(26, -34), (4, -36), (-9, -14), (-6, 14), (12, 26), (32, 24), (31, 12), (14, 13), (6, 4), (5, -12), (12, -22), (27, -21)], [1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1], True), "china", 4, 3, 5)


def pencil(c):
    """Turns with the hand (all other things stay upright): its tip up, (0, 0) between finger and thumb."""
    form(c, Shape([(-5.5, -28), (5.5, -28), (5.5, 150), (-5.5, 150)], [1] * 4, True), "wool2", 3.6, 2, 3)
    form(c, Shape([(-5.5, -28), (0, -52), (5.5, -28)], [1] * 3, True), "lamp", 3.2, 2, 2)


def button(c, down=0):
    """The finger touches its upper side at (0, 0)."""
    form(c, box(-22, 0, 44, 30), "accent", 4, 1, 3)
    form(c, box(-60, 12 - down, 120, 40), "steel", 4, 2, 5)


def handle(c):
    """The lever of a door, lying."""
    form(c, ell(-104, 0, 25, 31), "brass", 4, 4, 6)
    form(c, box(-112, -13, 226, 26, 9), "brass", 4.4, 3, 7)


def receiver(c, side=False):
    """The receiver of a telephone. Turns with the hand: the earpiece on the side of the thumb. (0, 0) is the middle of the handle. We look at its outer side; side: at its narrow one, the two shells look down."""
    if side:                                                  # as it lies on the cradle
        return form(c, Shape([(-124, -4), (-100, -26), (0, -22), (100, -26), (124, -4), (122, 38), (60, 38), (64, 10), (0, 14), (-64, 10), (-60, 38), (-122, 38)], [0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1, 1], True), "clay", 4.4, 2, 7)
    turn = lambda x, a: (x + 36 * np.cos(np.radians(a)), 36 * np.sin(np.radians(a)))
    form(c, Shape([(-78, -20), (78, -20), *[turn(108, a) for a in (-120, -75, -30, 30, 75, 120)], (78, 20), (-78, 20), *[turn(-108, a) for a in (60, 105, 150, 210, 255, 300)]], [1, 1, 0, 0, 0, 0, 0, 0] * 2, True), "clay", 4.4, 2, 7)
    for s in (-1, 1):                                         # where handle and shell meet
        ink(c, [(s * 80, -15), (s * 74, 0), (s * 80, 15)], 2.6, mix("clay", "ink", .5), 5, second=0)


def telephone(c):
    """The apparatus with its cradle, seen from the front. (0, 0) is where the middle of the handle lies."""
    for x in (-58, 58):
        form(c, box(x - 9, -14, 18, 44, 5), "steel", 3.6, 2, 3)
    form(c, Shape([(-66, 24), (66, 24), (104, 118), (-104, 118)], [0, 0, 1, 1], True), "clay", 4.4, 2, 9)
    form(c, ell(0, 74, 34, 26), "china", 3.8, 3, 4)
    wash(c, ell(0, 74, 12, 9), "steel")


def page(c):
    """A sheet of paper. (0, 0) lies under the thumb, the edge is 44 to the left of it."""
    form(c, box(-44, -96, 170, 200), "white", 4, 3, 4)


def tray(c):
    """A tray from the side."""
    form(c, box(-62, -7, 230, 14), "wood", 4, 3, 4)


def ledge(c):
    """Something to lie on: a table top, a rail."""
    form(c, box(-54, -86, 200, 190, 26), "wood", 4, 3, 10)


def wall(c):
    """Its upper edge goes through (0, 0)."""
    form(c, box(-130, 0, 260, 84), "clay", 4.4, 3, 0)


def door(c):
    form(c, box(0, -130, 70, 260), "wood", 4, 3, 8)


# how a hand is held in life: direction of the fingers, the thing in it, or the thing it touches
LIFE = {"hold": (80, mug), "stem": (75, wine), "tumbler": (80, tumbler), "cup": (85, cup), "pen": (150, pencil), "press": (165, button), "pressed": (165, lambda c: button(c, 9)), "lever": (-20, handle), "receiver": (28, receiver),
        "edge": (80, page), "tray": (88, tray), "rest": (75, ledge), "over": (0, wall), "shake": (92, None), "knock": (78, door)}


def in_life(c, name, palm, right, k=1., held=None):
    """One hand with its thing, the place of the grip at (0, 0). right: it comes from the viewer's right."""
    aim, thing = LIFE.get(name, (0, None))
    thing = held or thing
    own = "right" if palm == right else "left"                # so that the thumb is up when the hand points to the side
    skin = "skin2" if name == "shake" and right else "skin"
    d, m, aim = H.look_up(name, palm), 1 if palm == (own == "right") else -1, -aim if right else aim
    with at(c, k=k):
        front = thing if "ends" in d else None                # a hand behind an edge: hand, thing, ends of the fingers
        if thing and "O" not in d["order"] and not front:
            with at(c, sx=-1 if right else 1):
                thing(c)
            thing = None
        with at(c, turn=aim):
            with at(c, -d["grip"][0] * m, -d["grip"][1]):
                def turned(c):
                    fixed = "along" in d
                    with at(c, *d["grip"], turn=d["along"] if fixed else -aim * m, sx=1 if fixed else m * (-1 if right else 1)):
                        thing(c)
                H.OWNED[0] = True
                H.hand(c, d, own, palm, skin, turned if thing and not front else None)
                cuff(c)
        if front:
            front(c)
            with at(c, turn=aim), at(c, -d["grip"][0] * m, -d["grip"][1]):
                H.ends(c, d, own, palm, skin)


def label(c, text, x, y):
    c.drawString(text, x, y, sk.Font(None, 24), solid("ink"))


@shot("hands", 6, "All hands", "0: the seven simple hands, upper row palms, lower row backs. 1 and 2: the hands that hold and touch things, palm and back. 3 to 5: the same, coming from the viewer's right")
def hands_sheet(c, f):
    paper(c, "paper")
    right, names = f > 2, list(H.HANDS)
    if f % 3 == 0:
        for i, name in enumerate(names[:7]):
            label(c, name, 150 + i * 270 - 26, 556)
            for j, palm in enumerate((True, False)):
                with at(c, 150 + i * 270, 440 + j * 510, 1.45):
                    H.OWNED[0] = True
                    H.hand(c, H.look_up(name, palm), "left" if right else "right", palm)
                    cuff(c)
        return
    todo = [(n, s == "palm") for n in names[7:] for s in ("palm", "back") if s in H.HANDS[n]]
    cols = 5                                                  # the first page has 14 pictures, the second 13
    for i, (name, palm) in enumerate(todo[:14] if f % 3 == 1 else todo[14:]):
        with at(c, i % cols * W / cols, i // cols * 360), inside(c, box(0, 0, W / cols, 360)):
            one(c, name, palm, right, W / cols)
    if f % 3 == 2:                                            # two right hands, or two left ones
        with at(c, 3 * W / cols, 720):
            both(c, right, W / cols)


UP = {"lever": -40, "pen": 64, "press": 64, "pressed": 64, "stem": -6, "over": -10}


def one(c, name, palm, right, wide):
    """One hand with its name, in a field wide x 360."""
    label(c, f"{name}, {'palm' if palm else 'back'}", 16, 346)
    x = {"over": .5, "tray": .47, "edge": .52}.get(name, .6)  # where the grip lies in the field
    with at(c, wide * (1 - x if right else x), 190 + UP.get(name, 0)):
        in_life(c, name, palm, right, 1. if name in ("stem", "tray", "edge", "rest") else 1.1)


def both(c, right, wide):
    """The two hands of a handshake."""
    label(c, "shake, both", 16, 346)
    with at(c, wide / 2, 170, 1.1), at(c, sx=-1 if right else 1):
        in_life(c, "shake", True, True)
        in_life(c, "shake", False, False, held=H.clasp("skin2"))


def one_hand(name):
    """For  python look.py out.jpg hand:stem@0  : one hand large, palm and back beside each other. @1: it comes from the viewer's right."""
    H.look_up(name, H.side(name, True))                       # an unknown name says which ones there are

    def draw(c, f):
        paper(c, "paper")
        i = 0
        for s in ("palm", "back"):
            if s in H.HANDS[name]:
                with at(c, 0, i * 360):
                    if name in LIFE:
                        one(c, name, s == "palm", f == 1, 480)
                    else:
                        label(c, f"{name}, {s}", 16, 346)
                        with at(c, 240, 262, 1.02):
                            H.OWNED[0] = True
                            H.hand(c, H.look_up(name, s == "palm"), "left" if f else "right", s == "palm")
                            cuff(c)
                i += 1
        if name == "shake":
            with at(c, 0, 720):
                both(c, f == 1, 480)
    return SimpleNamespace(name=f"hand:{name}", n=2, fn=draw, box=(0, 0, 480, 360 * (len(H.HANDS[name]) + (name == "shake"))))


# ------------------------------------------------------------------ the hands on people. Copy from here: each function is one picture of 480 x 540, the neck at about (240, 250)
def stem_glass(c):
    """The upper arm hangs down beside the body, the forearm goes up."""
    Person("mara", 262, 250, .72, turn=-.1).arm("L", "stem", palm=False, elbow=(109, 445), wrist=(88, 331), aim=26, held=wine).draw(c)


def drinks_water(c):
    Person("teo", 270, 250, .72, view="left").arm("near", "tumbler", touch=(160, 380), aim=-72, held=tumbler).draw(c)


def cup_of_tea(c):
    Person("mara", 200, 250, .72, view="right").arm("near", "cup", touch=(300, 385), aim=75, held=cup).draw(c)


def writes(c):
    """The elbows stay near the ribs, the forearms come together in front. Say first what the arms do, then draw: body, table, arms."""
    p = Person("teo", 240, 180, .66, turn=-.1, look=(-.1, 1), lids=.35, nod=.5)
    p.arm("L", "pen", elbow=(82, 359), wrist=(150, 440), aim=140, held=pencil, rests=True).arm("R", "rest", elbow=(402, 358), wrist=(384, 461), aim=-104, rests=True)
    p.body(c)
    form(c, box(-60, 424, 700, 400), "wood", 4, 2, 0)
    form(c, box(196, 440, 170, 160), "white", 3)
    p.arms(c)


def presses(c, t=1.):
    """t: 0 the finger lies on the button, 1 it is pressed. The button gives way together with the finger, never before."""
    x, y = 356, 470 + 6 * t
    p = Person("mara", 180, 250, .72, view="right", look=(1, .8), nod=.3).arm("near", "press", to="pressed", t=t, touch=(x, y), aim=138)
    p.body(c)
    form(c, box(200, 509, 400, 300), "wood", 4, 2, 0)
    with at(c, x, y, .72):
        button(c, 9 * t)
    p.arms(c)


def carries_tray(c):
    """Seen from the side: elbow at the waist, forearm forward."""
    p = Person("teo", 180, 210, .72, view="right")
    p.arm("far", "tray", touch=(330, 412), aim=88)
    p.arm("near", "tray", touch=(312, 424), aim=88, held=tray)
    p.draw(c)


def in_half(c, left, thing):
    """One half of a thing that two hands hold. 2 more than half, so that no seam is left."""
    with inside(c, box(-200, -200, 441, 1000) if left else box(239, -200, 441, 1000)):
        thing(c)


def shows_a_page(c):
    """The page is drawn by the hands themselves: the fingers are behind it, the thumbs in front. Each hand draws the half on its own side."""
    page_ = lambda c: form(c, box(156, 172, 168, 108), "white", 4, 3, 5)
    p = Person("mara", 240, 200, .72, turn=.1)
    p.arm("L", "edge", palm=True, elbow=(92, 396), wrist=(117, 294), aim=40, between=lambda c: in_half(c, True, page_))
    p.arm("R", "edge", palm=True, elbow=(388, 396), wrist=(363, 294), aim=-40, between=lambda c: in_half(c, False, page_))
    p.draw(c)


def reads_a_letter(c):
    """We see the back of the letter. The hands hold it at its sides: the fingers come in over the edge, the thumbs are behind it, the letter stays free."""
    letter = lambda c: form(c, "154,172! 326,172! 332,292! 148,292! z", "white", 4, 3, 5)
    p = Person("teo", 240, 196, .68, look=(0, 1), lids=.35, nod=.5)
    p.arm("L", "edge", palm=False, elbow=(82, 381), wrist=(91, 282), aim=56, between=lambda c: in_half(c, True, letter))
    p.arm("R", "edge", palm=False, elbow=(398, 381), wrist=(389, 282), aim=-56, between=lambda c: in_half(c, False, letter))
    p.draw(c)


def opens_door(c):
    """The upper arm hangs, the forearm goes out to the side, the hand lies on the handle from above."""
    form(c, box(290, -50, 300, 700), "wood2", 4, 2, 0)
    with at(c, 400, 484, .72):
        handle(c)
    Person("mara", 78, 240, .72, turn=.3, look=(.8, .8)).arm("R", "lever", elbow=(216, 438), wrist=(330, 450), aim=118).draw(c)


def knocks(c):
    form(c, box(358, -50, 300, 700), "wood2", 4, 2, 0)
    Person("teo", 200, 250, .72, view="right").arm("near", "knock", touch=(358, 290), aim=62).draw(c)


def shake_hands(c):
    """Right hand with right hand: hers is the near one, his the far one. Hers also draws his thumb and finger ends, which lie over her hand."""
    she, he = Person("mara", 76, 210, .6, view="right"), Person("teo", 404, 196, .6, view="left")
    he.arm("far", "shake", touch=(242, 372), aim=-92)
    she.arm("near", "shake", touch=(242, 372), aim=88, held=H.clasp(he.skin))
    he.draw(c)
    she.draw(c)


def round_the_shoulder(c):
    """Her arm goes behind his back, and the ends of her fingers come over his far shoulder."""
    she = Person("mara", 128, 262, .66, turn=.35, look=(.7, 0), mouth="smile", smile=1).arm("R", "over", touch=(416, 276), aim=24, behind=True)
    he = Person("teo", 318, 250, .66, turn=-.2, look=(-.6, 0))
    she.draw(c)
    he.draw(c)
    she.ends(c)


def leans_on_a_chair(c):
    """The chair is lower than the elbows, so the arms come from above: the hands LIE on it, the fingers hang over the edge."""
    p = Person("teo", 240, 170, .72, turn=-.1).arm("L", "rest", touch=(140, 452), aim=172, rests=True).arm("R", "rest", touch=(340, 452), aim=-172, rests=True)
    p.body(c)
    for x in (92, 362):
        form(c, box(x, 450, 26, 200), "wood", 4.4, 2, 6)
    form(c, box(80, 446, 320, 62, 16), "wood", 4.6, 1, 8)
    p.arms(c)


def behind_a_chair(c):
    """The back of the chair is as high as the shoulders: the arms are behind it, only the ends of the fingers come over the edge."""
    p = Person("mara", 240, 246, .72, look=(-.7, 0)).arm("L", "over", touch=(164, 306), aim=4, elbow=(104, 452)).arm("R", "over", touch=(322, 306), aim=-6, elbow=(376, 452))
    p.draw(c)
    form(c, box(52, 304, 376, 420, 34), "clay", 4.6, 1, 10)
    for x in (146, 240, 334):
        ink(c, [(x, 330), (x + 3, 440), (x, 560)], 3, mix("clay", "ink", .5), x, (.5, .5), .8, second=0)
    p.ends(c)


def over_the_wall(c):
    """Somebody looks over a wall."""
    p = Person("teo", 240, 400, .72, look=(-.8, 0)).arm("L", "over", touch=(108, 372), aim=2).arm("R", "over", touch=(372, 372), aim=-2)
    p.draw(c)
    form(c, box(-60, 370, 700, 400), "clay", 4.6, 3, 0)
    p.ends(c)


def round_the_door(c):
    """Somebody looks round the edge of a door."""
    p = Person("mara", 262, 236, .72, turn=-.4, look=(-.8, 0)).arm("R", "over", touch=(238, 420), aim=-84)
    p.draw(c)
    form(c, box(238, -40, 330, 700), "wood2", 4.6, 3, 10)
    p.ends(c)


def telephones(c):
    """The earpiece lies on the ear, the mouthpiece before the chin, and the elbow hangs under the hand. One sees knuckles, no finger ends."""
    Person("teo", 214, 330, .72, view="right", mouth="half").arm("near", "receiver", touch=(243, 252), aim=46, elbow=(262, 470), held=receiver).draw(c)


def hangs_up(c, t=1.):
    """t: 0 the receiver is on its way, 1 it lies. The wrist has turned: fingers down, knuckles to us, the two shells look at the cradle. The hand stays closed until it lies; only then the fingers open and go."""
    def lying(c):
        with at(c, turn=180):
            receiver(c, True)
    p = Person("mara", 150, 236, .72, view="right", look=(1, .8), nod=.3)
    p.body(c)
    form(c, box(196, 520, 400, 300), "wood", 4, 2, 0)
    with at(c, 346, 446, .72):
        telephone(c)
    p.arm("near", "receiver", touch=(346, lerp(350, 432, t)), aim=176, elbow=(226, 322), held=lying)
    p.arms(c)


USES = [stem_glass, cup_of_tea, drinks_water, writes, presses, carries_tray, knocks, shows_a_page, reads_a_letter, opens_door, shake_hands, round_the_shoulder, behind_a_chair, round_the_door, over_the_wall, leans_on_a_chair, telephones, hangs_up]


@shot("uses", 3, "What hands do", "People who hold, press, carry and touch, one function each, to be copied")
def uses_sheet(c, f):
    paper(c)
    for i, fn in enumerate(USES[8 * f:8 * f + 8]):
        with at(c, i % 4 * 480, i // 4 * 540), inside(c, box(0, 0, 480, 540)):
            wash(c, box(0, 0, 480, 540), ("wall", "stone")[(i + i // 4) % 2])
            fn(c)


POSES = [
    ("mara", dict(turn=.1), dict(R=dict(hand="open", wrist=(300, -40)))),
    ("mara", dict(turn=.3), dict(R=dict(hand="point", wrist=(262, 40)))),
    ("mara", dict(), dict(L=dict(hand="flat", touch=(-20, 170)))),
    ("mara", dict(turn=-.3), dict(L=dict(hand="hold", touch=(-20, 250), aim=80, held=mug))),
    ("teo", dict(), dict(R=dict(hand="fist", wrist=(200, -20)), L=dict(hand="pinch", wrist=(-250, 60)))),
    ("teo", dict(turn=-.4), dict(L=dict(hand="point", wrist=(-300, -150)), R=dict(hand="flat", touch=(110, -90)))),
    ("mara", dict(turn=.2), dict(R=dict(hand="relaxed", behind=True, wrist=(60, 300)), L=dict(hand="open", palm=False, wrist=(-120, -330)))),
    ("teo", dict(turn=.2), dict(R=dict(hand="relaxed", touch=(60, -80)), L=dict(hand="flat", touch=(170, 210)))),
]


@shot("arms", 1, "Eight arms", "Raised, bent, folded back, holding, on the chest, behind the body")
def arms_sheet(c, f):
    paper(c)
    for i, (who, how, does) in enumerate(POSES):
        x, y = i % 4 * 480, i // 4 * 540
        with inside(c, box(x, y, 480, 540)):
            wash(c, box(x, y, 480, 540), ("wall", "stone")[(i + i // 4) % 2])
            p = Person(who, x + 240, y + 270, .62, **how)
            for s, a in does.items():
                a = dict(a)
                for k in ("touch", "wrist"):
                    if k in a:
                        a[k] = (p.x + a[k][0] * p.k, p.y + a[k][1] * p.k)
                p.arm(s, **a)
            p.draw(c)


@shot("cast", 1, "The cast", "Turned, and the six mouths")
def cast_sheet(c, f):
    paper(c, "wall")
    for i, (who, t) in enumerate((("mara", 0), ("mara", .5), ("teo", 0), ("teo", -.5))):
        Person(who, 240 + i * 480, 330, .8, turn=t, look=(t, 0), mouth=("rest", "smile", "rest", "smile")[i], smile=i % 2).draw(c)
    wash(c, box(0, 700, W, 400), "wall2")
    for i, m in enumerate(("rest", "smile", "ah", "ee", "oh", "mm")):
        with inside(c, box(i * 320, 712, 314, 400)):
            wash(c, box(i * 320, 712, 314, 400), "stone")
            Person("mara" if i % 2 == 0 else "teo", i * 320 + 157, 1060, 1., turn=(i - 2.5) * .16, mouth=m, brow=((0, 0), (.3, 0), (1, .3), (0, -1), (1, 1), (0, 1))[i],
                   smile=m == "smile", lids=(0, .2, -.2, .3, -.3, .5)[i], look=((0, 0), (.8, 0), (0, -.5), (-.8, .5), (0, 0), (.5, .8))[i]).draw(c)


COAT = dict(top="coat", main="check", trim="wool2", cuff="coat", sleeve=2, low="stone")


@shot("walk", 2, "The eight drawings of a walk", "Contact, down, passing, up, and the same with the other leg. 0: easy. 1: her quick walk and his old one. The line is the height of the hips when standing")
def walk_sheet(c, f):
    paper(c)
    for j, (who, kind, wear) in enumerate((("mara", ("easy", "quick")[f], None), ("teo", ("easy", "old")[f], COAT))):
        g, k = 510 + 540 * j, .355
        wash(c, box(-20, g - 14, W + 40, 60), "stone")
        ink(c, [(0, g - 650 * k), (W, g - 650 * k)], 1.6, "paper", 5, (0, 0), .5, second=0)
        way = Walk(0, g, k).go(2400, kind=kind)
        t0, step = way.steps[2][0], way.steps[3][0] - way.steps[2][0]
        for i in range(8):
            t = t0 + step * (i // 4 + (0, .18, .5, .8)[i % 4])
            with at(c, 118 + i * 240 - way.x(t)):
                way.person(who, t, wear=wear).draw(c)


@shot("poses", 1, "From head to shoes", "Sitting from the side and from the front, crouching, a foot on a step, standing, from the back, from the side")
def poses_sheet(c, f):
    paper(c)
    for j, who in enumerate(("mara", "teo")):
        g, k = 510 + 540 * j, .35
        wash(c, box(-20, g - 20, W + 40, 70), "stone")

        def new(x, view):
            return Person(who, x, None, k, view=view)

        def chair(p):
            for x in (-50, 38):
                form(c, box(p.x + x, p.seat, 11, g - p.seat), "wood", 4)
            form(c, box(p.x - 54, p.seat, 108, 14), "wood", 4)

        p = new(130, "right").sit(g)
        chair(p)
        p.draw(c)
        p = new(400, "front").sit(g)
        chair(p)
        p.draw(c)
        new(660, "right").crouch(g).arm("near", "point", touch=(800, g - 60)).draw(c)
        form(c, box(950, g - 35, 170, 40), "wood", 4)
        new(900, "right").step_up(g, 35).draw(c)
        new(1230, "front").stand(g, "L").draw(c)
        new(1480, "back").stand(g, "R").arm("L", "open", wrist=(1376, g - 415)).draw(c)
        new(1770, "left").stand(g).arm("near", "point", touch=(1610, g - 380)).arm("far", "hold", touch=(1676, g - 250), aim=-80).draw(c)


# ------------------------------------------------------------------ people who bend: to be copied
def stool(c, x, seat, ground):
    for u in (-50, 38):
        form(c, box(x + u, seat, 11, ground - seat), "wood", 4)
    form(c, box(x - 54, seat, 108, 14), "wood", 4)


def pushes(c, x, g, k):
    """The weight comes from the hind foot: hips low and in front of it, chest forward, head up again."""
    p = Person("mara", 0, 0, k, view="right", lean=20, curve=10, tilt=-16).hip(x - 40 * k, g - 590 * k).feet(g, x + 60 * k, (x - 250 * k, 34))
    p.arm("near", "open", palm=False, swing=(66, 88), aim=24).arm("far", "open", palm=True, swing=(70, 92), aim=24)
    form(c, box(p.grip("near")[0] - 24 * k, g - 860 * k, 300 * k, 860 * k), "clay", 4, 2, 12)
    p.draw(c)


def laughs(c, x, g, k, t):
    """t = 0: breath in, head back. t = 1: it bursts, the chest folds, a hand on the knee."""
    p = Person("mara", x, None, k, view="right", mouth="ah", smile=1, lids=t, lean=lerp(-4, 16, t), curve=lerp(-10, 34, t), tilt=lerp(-8, -4, t), shrug=16 * (1 - t)).sit(g)
    a, b = p.knee("near")
    p.arm("near", "flat", touch=(a - lerp(70, 26, t) * k, b - lerp(140, 66, t) * k), aim=lerp(70, 96, t))
    stool(c, x, p.seat, g)
    p.draw(c)


def takes_fright(c, x, g, k):
    """Away from it with the whole body, one foot back, shoulders up. The eyes stay on it."""
    p = Person("teo", 0, 0, k, lean=-9, curve=-9, tilt=8, shrug=26, look=(.9, .6), face=.4, brow=(1, .4), mouth="oh", lids=-.3).hip(x - 20 * k, g - 598 * k).feet(g, x - 180 * k, x + 90 * k)
    p.arm("L", "open", palm=True, swing=(38, 120), aim=-46).arm("R", "open", palm=True, swing=(22, 146), aim=24).draw(c)


def steps_aside(c, x, g, k):
    """The hips go over the foot that stays, the head with them; only then the other foot can lift."""
    p = Person("teo", 0, 0, k, lean=-7, curve=-3, tilt=9, turn=.15, look=(.8, .4)).hip(x - 60 * k, g - 642 * k).feet(g, x - 40 * k, (x + 220 * k, 0, 80 * k))
    p.arm("L", "relaxed", swing=(34, 48)).arm("R", "relaxed", swing=(22, 40)).draw(c)


def looks_round(c, x, g, k):
    """Bent at the hips behind the edge: the tilted head arrives first."""
    p = Person("teo", 0, 0, k, lean=24, curve=26, tilt=-14, look=(.7, 0)).hip(x - 150 * k, g - 560 * k).arm("L", "over", touch=(x + 14 * k, g - 880 * k), aim=70, behind=True)
    p.draw(c)
    form(c, box(x - 470 * k, g - 1330 * k, 470 * k, 1330 * k), "wood2", 4, 1, 0)
    p.ends(c)


def picks_up(c, x, g, k):
    """Something heavy: feet close to it, knees and hips bend, the back is only a little round, both arms long."""
    form(c, box(x + 140 * k, g - 210 * k, 260 * k, 210 * k), "clay", 4, 3, 8)
    p = Person("teo", 0, 0, k, view="right", lean=50, curve=22, tilt=-40, look=(1, .3)).hip(x - 130 * k, g - 370 * k).feet(g, x + 10 * k, (x - 120 * k, 24))
    p.arm("near", "flat", palm=False, touch=(x + 190 * k, g - 60 * k), aim=150).arm("far", "flat", touch=(x + 240 * k, g - 66 * k), aim=150).draw(c)


@shot("bends", 1, "People who bend", "Above: p.rise(ground, t) from the chair to standing. Below: pushes, laughs, takes fright, steps aside, looks round a door, picks something up")
def bends_sheet(c, f):
    paper(c)
    for g in (510, 1050):
        wash(c, box(-20, g - 20, W + 40, 70), "stone")
    for i, t in enumerate((0, .16, .32, .42, .52, .64, .8, 1)):
        p = Person("teo" if i % 2 else "mara", 110 + 236 * i, None, .34, view="right").rise(510, t)
        stool(c, 110 + 236 * i, p.seat, 510)
        p.draw(c)
    k = .3
    pushes(c, 110, 1050, k)
    laughs(c, 420, 1050, k, 0)
    laughs(c, 640, 1050, k, 1)
    takes_fright(c, 965, 1050, k)
    steps_aside(c, 1240, 1050, k)
    looks_round(c, 1560, 1050, k)
    picks_up(c, 1775, 1050, k)


@shot("rises", 60, "Gets up", "Somebody gets up from a chair and sits down again: rise() with t from 0 to 1 and back")
def rises(c, f):
    t = twos(f)
    paper(c)
    wash(c, box(-20, 950, W + 40, 200), "stone")
    go = clip((t - 4) / 26) - clip((t - 38) / 20)
    p = Person("teo", 700, None, .8, view="right", look=(1, 0)).rise(980, go)
    for u in (-118, 86):
        form(c, box(700 + u, p.seat, 24, 980 - p.seat), "wood", 5)
    form(c, box(700 - 126, p.seat, 246, 28), "wood", 5)
    p.draw(c)
