# BAD DRAWINGS ON PURPOSE, never copy from here. To copy: assets/kit/hands.py and the examples in assets/kit/shots/sheets.py
"""The teaching pictures for the hand cards, and four for bodies and looks. How to call it: see the top of plates.py."""
from plates import *
from plates import H, X, limbs, people, sk, solid


# ------------------------------------------------------------------ one hand, large
@plate("hand-thumb-stuck-on", "a dark line runs across the root of the thumb: it lies on the hand like a piece of its own", "one line from the wrist over the ball of the thumb, round the tip and down into the web. Paint thumb and hand in one go")
class _:
    def bad(c):
        ground(c)

        def paint(c, d, own, palm, skin, held):
            H.hand(c, without(d, "T"), own, palm, skin)
            with at(c, sx=H.mirrored(own, palm)):
                b = closed(c, dict(d, T=[(10, -34), (46, -58), (66, -84), (74, -116)]), "T", skin, 3, 17)
                H._nail(c, b, 12.5, skin, 3)
        lone(c, "rest", False, 300, 270, 1.95, 62, paint=paint)

    def good(c):
        ground(c)
        lone(c, "rest", False, 300, 270, 1.95, 62)


@plate("hand-paw", "four short round stubs with gaps, fanned out, no knuckles", "one block: a row of four knuckles, the fingers side by side bend away from us, the thumb comes round the side. The stick shows above and below")
class _:
    def bad(c):
        ground(c)

        def paint(c, d, own, palm, skin, held):
            with at(c, sx=H.mirrored(own, palm)):
                held(c)
            with changed(H, "_back", lambda *a: None):         # no knuckles
                H.hand(c, without(H.look_up("tumbler", False), "O", *"IMRL"), own, palm, skin)
            with at(c, sx=H.mirrored(own, palm)):
                for i, (x, y, a) in enumerate(((36, -96, 32), (13, -108, 10), (-12, -108, -10), (-36, -96, -32))):
                    with at(c, x, y, turn=a):
                        form(c, Shape([(-13, 6), (-14.5, -14), (-10, -27), (0, -32), (10, -27), (14.5, -14), (13, 6), (0, 11)], None, True), skin, 4.4, i, 7)
        lone(c, "fist", False, 285, 290, 2., 78, held=stick, paint=paint)

    def good(c):
        ground(c)
        lone(c, "fist", False, 285, 290, 2., 78, held=stick)


@plate("hand-no-thumb", "four fingers lie on the glass and nothing holds it from the other side", "the thumb presses from the other side, opposite the first two fingers. At least its tip or its root is to be seen")
class _:
    def bad(c):
        ground(c)
        lone(c, "tumbler", True, 300, 270, 1.9, 74, "left", d=without(H.look_up("tumbler", True), "T"), held=X.tumbler)

    def good(c):
        ground(c)
        lone(c, "tumbler", True, 300, 270, 1.9, 74, "left", held=X.tumbler)


@plate("hand-lies-not-holds", "the open hand lies in front of the glass like a sticker. If the glass were heavy, it would fall", "palm, glass, then the finger ends and the thumb, painted in this order. The fingers bend round it as far as it is thick")
class _:
    def bad(c):
        ground(c)
        with at(c, 330, 270, 1.9):
            X.tumbler(c)
        lone(c, "flat", True, 312, 276, 1.9, 74, "left")

    def good(c):
        ground(c)
        lone(c, "tumbler", True, 330, 270, 1.9, 74, "left", held=X.tumbler)


@plate("hand-sausages", "fat fingers of one length, round at both ends, that lie on the hand and point back at the wrist", "the fingers grow out of the hand, open at the root, on a curve. Three lengths, a little thinner towards the tip, parted by a line")
class _:
    def bad(c):
        ground(c)

        def paint(c, d, own, palm, skin, held):
            with at(c, sx=H.mirrored(own, palm)):
                form(c, Shape(H.PALM, [1] + [0] * 10 + [1], True), skin, 4.6, 2, 9)
                for i, (k, x, a) in enumerate((("L", -40, -13), ("R", -15, -4), ("M", 14, 4), ("I", 42, 13))):
                    s = math.tan(math.radians(a))
                    b = closed(c, {k: [(x * .55 + s * t, -52 - t) for t in (0, 40, 80, 122)]}, k, skin, i, 17.5)
                    H._nail(c, b, 12, skin, i)
                b = closed(c, dict(T=[(22, -20), (44, -42), (66, -64), (86, -84)]), "T", skin, 9, 18)
                H._nail(c, b, 12, skin, 9)
        lone(c, "flat", False, 275, 262, 1.95, 0, paint=paint)

    def good(c):
        ground(c)
        lone(c, "flat", False, 275, 262, 1.95, 0)


@plate("hand-fist-loops", "four rings in a row, and the thumb lies beside them", "the fingers are one block, parted by short lines. The thumb lies across the first two and points at the little finger")
class _:
    def bad(c):
        ground(c)

        def paint(c, d, own, palm, skin, held):
            with at(c, sx=H.mirrored(own, palm)):
                closed(c, dict(T=[(34, -30), (62, -52), (74, -84), (74, -122)]), "T", skin, 9, 15)
                form(c, Shape(H.FIST, [1] + [0] * 10 + [1], True), skin, 4.6, 2, 9)
                for i, x in enumerate((-36, -12, 12, 36)):
                    form(c, ell(x, -88, 14.5, 30), skin, 4.6, i, 6)
                    form(c, ell(x, -86, 6, 17), tone(skin, -1), 3, i, 0)
        lone(c, "fist", True, 275, 270, 2.2, 0, paint=paint)

    def good(c):
        ground(c)
        lone(c, "fist", True, 275, 270, 2.2, 0)


@plate("hand-spidery", "long thin fingers with sharp bends, no flesh between them, the palm too small", "the palm is as long as the middle finger. The fingers begin on an arc, touch at the root and get only a little thinner")
class _:
    def bad(c):
        ground(c)

        def paint(c, d, own, palm, skin, held):
            thin = dict(d, P=[(x * .74, y * .8) for x, y in H.SLIM], thick=dict(T=(8.5, 5), I=(7.5, 5), M=(7.5, 5), R=(7.5, 5), L=(6.5, 4.5)),
                        T=bony((16, -22), (66, -48), (72, -100), (92, -128)), I=bony((21, -64), (64, -146), (58, -206), (78, -246)), M=bony((7, -72), (22, -168), (12, -234), (24, -276)),
                        R=bony((-9, -71), (-34, -158), (-28, -222), (-46, -262)), L=bony((-24, -62), (-72, -126), (-68, -178), (-90, -212)))
            H.hand(c, thin, own, palm, skin)
        lone(c, "open", False, 270, 270, 1.55, 0, paint=paint, d=dict(H.look_up("open", False), grip=(2, -126)))

    def good(c):
        ground(c)
        lone(c, "open", False, 270, 270, 1.75, 0, d=dict(H.look_up("open", False), grip=(2, -84)))


# ------------------------------------------------------------------ hands on people
@plate("hand-thumb-wrong-side", "hand on the own heart, seen from the back, and the thumb points DOWN", "do it yourself: the thumb is on top. Back of a right hand, fingers up: thumb on the viewer's left. Turn that picture")
class _:
    def oath(c, wrong):
        ground(c)
        p = Person("mara", 262, 214, 1.02, turn=.1).arm("L", "flat", palm=False, touch=(330, 378), aim=74, rests=True)
        (other_side(p, "L") if wrong else p).draw(c)

    def bad(c):
        PLATES["hand-thumb-wrong-side"].cls.oath(c, True)

    def good(c):
        PLATES["hand-thumb-wrong-side"].cls.oath(c, False)


@plate("hand-wrong-hand", "both hands are left ones: both thumbs point to the same side", "name the arm first, then take its hand. Both palms raised to us: both thumbs point to the own head")
class _:
    def up(c, wrong):
        ground(c)
        p = Person("teo", 275, 262, .76, brow=(-1, -1)).arm("L", "open", palm=True, wrist=(108, 350), aim=-8, elbow=(116, 472)).arm("R", "flat", palm=True, wrist=(450, 362), aim=12, elbow=(436, 473))
        (other_side(p, "L") if wrong else p).draw(c)

    def bad(c):
        PLATES["hand-wrong-hand"].cls.up(c, True)

    def good(c):
        PLATES["hand-wrong-hand"].cls.up(c, False)


@plate("hand-palm-or-back", "this should say STOP, but we see the back of the hand, with knuckles and nails", "who stops, refuses, offers or asks shows the PALM. Who touches the own body, a table or a shoulder shows the back")
class _:
    def stop(c, palm):
        ground(c)
        Person("mara", 215, 300, .98, turn=.15, look=(.2, 0), brow=(-1, -1)).arm("R", "flat", palm=palm, wrist=(420, 330), aim=6, elbow=(432, 512)).draw(c)

    def bad(c):
        PLATES["hand-palm-or-back"].cls.stop(c, False)

    def good(c):
        PLATES["hand-palm-or-back"].cls.stop(c, True)


@plate("hand-hovers", "a gap between hand and shoulder: the hand floats beside what it should touch", "hand and shoulder overlap by a finger's width, the hand has a small hard shadow under it, the shoulder sinks a little")
class _:
    def pat(c, gap):
        ground(c)
        Person("teo", 402, 322 + (0 if gap else 4), .78, view="back").draw(c)
        Person("mara", 92, 272, .78, view="right", look=(1, 0)).arm("near", "rest", touch=(300 - gap, 380 - gap), aim=104, rests=not gap).draw(c)

    def bad(c):
        PLATES["hand-hovers"].cls.pat(c, 62)

    def good(c):
        PLATES["hand-hovers"].cls.pat(c, 0)


@plate("hand-covers", "the hand lies on the one word that we must read", "thumb in front and fingers behind, at the lower corners. Then look at it in the size of a phone: can you read the word?")
class _:
    def sign(c):
        form(c, box(182, 178, 186, 120), "white", 4.4, 3, 5)
        c.drawString("OPEN", 199, 250, sk.Font(sk.Typeface("Helvetica", sk.FontStyle.Bold()), 55), solid("ink"))

    def bad(c):
        ground(c)
        p = Person("mara", 275, 206, .84).arm("L", "flat", palm=False, elbow=(102, 435), wrist=(152, 324), aim=54).arm("R", "flat", palm=False, elbow=(448, 435), wrist=(398, 330), aim=-56)
        p.body(c)
        PLATES["hand-covers"].cls.sign(c)
        p.arms(c)

    def good(c):
        ground(c)
        sign = PLATES["hand-covers"].cls.sign

        def half(left):
            def draw(c):
                with inside(c, box(-200, -200, 476, 1000) if left else box(274, -200, 476, 1000)):
                    sign(c)
            return draw
        p = Person("mara", 275, 206, .84)
        p.arm("L", "edge", palm=True, elbow=(102, 435), wrist=(136, 317), aim=40, between=half(True)).arm("R", "edge", palm=True, elbow=(448, 435), wrist=(414, 317), aim=-40, between=half(False))
        p.draw(c)


@plate("hand-wrist-twist", "the hand stands off from the forearm by more than 70 degrees, like a broken twig", "turn the whole arm, not only the wrist: move the elbow first, then the hand follows the forearm")
class _:
    def wave(c):
        ground(c)
        Person("mara", 158, 290, .9, turn=.15, look=(.5, 0), smile=1).arm("R", "open", palm=True, wrist=(364, 352), aim=14, elbow=(332, 486)).draw(c)

    def bad(c):
        def pose(*a, **k):
            q = old(*a, **k)
            q["angle"] += 108 if a[1] == "R" else 0
            return q
        with changed(limbs, "pose", pose) as old:
            PLATES["hand-wrist-twist"].cls.wave(c)

    def good(c):
        PLATES["hand-wrist-twist"].cls.wave(c)


@plate("hand-mirrored", "both hands are twins: same fingers, same angle, same height", "one hand leads. The other is lower, more closed, or comes one or two drawings later")
class _:
    def bad(c):
        ground(c)
        Person("mara", 275, 262, .8, mouth="ah").arm("L", "open", palm=True, wrist=(113, 362), aim=-14, elbow=(122, 482)).arm("R", "open", palm=True, wrist=(437, 362), aim=14, elbow=(428, 482)).draw(c)

    def good(c):
        ground(c)
        Person("mara", 275, 262, .8, mouth="ah", tilt=4, turn=-.1).arm("L", "open", palm=True, wrist=(113, 352), aim=-8, elbow=(122, 480)).arm("R", "relaxed", palm=False, wrist=(321, 448), aim=-84, elbow=(445, 479)).draw(c)


@plate("hand-too-big", "one hand like a giant's glove, the other like a child's", "a hand is as long as the face from the chin to the hairline. Lay it over the face to test it")
class _:
    def bad(c):
        ground(c)
        p = Person("mara", 275, 262, .8).arm("L", "open", palm=True, wrist=(118, 366), aim=-12, elbow=(122, 482)).arm("R", "flat", palm=True, wrist=(440, 354), aim=12, elbow=(428, 482))
        p.body(c)
        for s, k in (("L", 1.5), ("R", .5)):
            p.hand = k
            limbs.arm(c, p, s, **p.does[s])

    def good(c):
        ground(c)
        Person("mara", 275, 262, .8).arm("L", "open", palm=True, wrist=(112, 366), aim=-10, elbow=(122, 482)).arm("R", "flat", palm=True, wrist=(440, 354), aim=12, elbow=(428, 482)).draw(c)


@plate("hand-through-things", "the fingers go through the paper: they end in the middle of the sheet, where there is no edge", "decide for each finger: in front or behind. Fingers, sheet, then the thumb. A finger changes sides only at an edge")
class _:
    def sheet(c):
        form(c, box(-30, -118, 230, 250), "white", 2.6, 3, 5)

    def bad(c):
        ground(c)
        with at(c, 290, 262, 1.7):
            PLATES["hand-through-things"].cls.sheet(c)
        with inside(c, box(-50, -50, 384, 800)):
            lone(c, "flat", True, 290, 262, 1.7, 78, "left")

    def good(c):
        ground(c)
        lone(c, "edge", True, 290, 262, 1.7, 78, "left", held=lambda c: PLATES["hand-through-things"].cls.sheet(c))


# ------------------------------------------------------------------ movements: a bad row and a good row
def press_at(c, name, y, down, d=None, aim=150, own="left"):
    """A finger over a button on a desk. y: height of the finger tip above the button."""
    ground(c)
    table(c, 262)
    with at(c, 150, 262):
        with inside(c, box(-90, -90, 180, 90)):                # what goes down disappears in the plate
            form(c, box(-52, -26 + down, 104, 40), "accent", 4.4, 2, 5)
        form(c, box(-66, -4, 132, 14), "steel", 4.4, 3, 4)
    lone(c, name, False, 150, 236 + (down if y == 0 else 0) - y, .92, aim, "right", d=d, long=300)


@plate("hand-stiff-press", "drawings 1 and 2: the finger is on the button before anything happens, straight as a stick. 3 and 4: the button gives way before it is touched", "above it, on it, pressed, away. The last joint bends when it presses, and the button goes down together with the finger, never before", rows=4)
class _:
    def bad(c, i):
        name = "point"
        press_at(c, name, (0, 0, 74, 0)[i], (0, 16, 16, 16)[i])

    def good(c, i):
        press_at(c, ("press", "press", "pressed", "press")[i], (66, 0, 0, 48)[i], (0, 0, 16, 0)[i])


@plate("hand-from-nowhere", "a straight sleeve rises from the lower edge. Nobody in the picture has moved an arm: whose hand is it?", "draw the whole arm first: collar, shoulder, sleeve, elbow, cuff, hand. Every drawing shows whose it is", rows=4)
class _:
    def scene(c, i):
        ground(c)
        form(c, box(196, 236, 200, 200), "wood", 4.6, 2, 0)
        if i < 3:
            with at(c, 236, 206, .5):
                X.mug(c)
        return Person("mara", 86, 158, .5, look=(1, .8), nod=.3, turn=.2)

    def bad(c, i):
        PLATES["hand-from-nowhere"].cls.scene(c, i).draw(c)
        if i:
            d = H.blend(H.look_up("relaxed", False), H.look_up("hold", False), (0, .3, 1, 1)[i])
            lone(c, "hold", False, 236, (0, 322, 210, 174)[i], .5, 4, "left", d=d, held=X.mug if i == 3 else None)

    def good(c, i):
        p = PLATES["hand-from-nowhere"].cls.scene(c, i)
        if i:
            p.arm("R", "relaxed", palm=True, to="hold", t=(0, .3, 1, 1)[i], elbow=((0, 0), (178, 296), (178, 296), (182, 292))[i], wrist=((0, 0), (174, 222), (191, 215), (194, 196))[i], aim=(0, 54, 70, 58)[i], held=X.mug if i == 3 else None)
        p.draw(c)


@plate("hand-frozen", "the gesture is over, but the hand still stands in the air while its owner talks on", "land the gesture on a word, hold it to the end of the thought, then let it sink: wrist first, fingers last. Then it rests", rows=4)
class _:
    def talk(c, i, wrist, aim, elbow, hand="open", to=None, t=0.):
        ground(c)
        p = Person("teo", 116, 172, .5, mouth=("ah", "rest", "ee", "oh")[i], look=((.6, 0), (.2, .3), (-.6, 0), (.3, -.2))[i], tilt=(3, 0, -3, 2)[i], turn=(.2, .1, -.1, .1)[i])
        if hand == "rest":                                    # on the way down it lies on the belly for a moment
            p.arm("R", "flat", palm=False, wrist=(144, 290), aim=-78, elbow=(222, 308), rests=True)
        elif wrist:
            p.arm("R", hand, palm=True, wrist=wrist, aim=aim, elbow=elbow, **(dict(to=to, t=t) if to else {}))
        p.draw(c)

    def bad(c, i):
        PLATES["hand-frozen"].cls.talk(c, i, (226, 196), 10, (212, 276))

    def good(c, i):
        PLATES["hand-frozen"].cls.talk(c, i, *(((226, 196), 10, (212, 276)), ((230, 232), 46, (208, 290), "open", "relaxed", .6), ((0, 0), 0, (0, 0), "rest"), (None, 0, None))[i])


@plate("hand-stiff-swing", "waving: forearm, cuff and hand turn together like one stick, and the fingers never change", "the elbow leads, the wrist comes two frames later, the fingers last. On the way the hand hangs back, at the end it goes over", rows=3)
class _:
    def wave(c, fore, bend, to=None, t=0.):
        ground(c)
        p = Person("mara", 108, 172, .52, look=(.6, 0), turn=.2, smile=1)
        e = np.array((204., 308.))
        a = math.radians(fore)
        p.arm("R", "open", palm=True, wrist=tuple(e + 90 * np.array((math.sin(a), -math.cos(a)))), elbow=tuple(e), aim=fore + bend, **(dict(to=to, t=t) if to else {})).draw(c)

    def bad(c, i):
        PLATES["hand-stiff-swing"].cls.wave(c, (-12, 8, 28)[i], 0)

    def good(c, i):
        PLATES["hand-stiff-swing"].cls.wave(c, (-4, 14, 24)[i], (-40, -12, 24)[i], *((("relaxed", .6), ("relaxed", .25), ())[i]))


@plate("hand-before-cuff", "finger ends push up over the lower edge, and the sleeve follows some drawings later", "bring the cuff in first: the hand rises close in front of the chest, and forearm and elbow are there from the first drawing", rows=4)
class _:
    def bad(c, i):
        ground(c)
        Person("mara", 116, 160, .46, look=(.4, .3)).draw(c)
        lone(c, "open", True, 222, (330, 310, 226, 174)[i], .42, 6, "left")

    def good(c, i):
        ground(c)
        w, a, e = (((138, 264), -72, (206, 286)), ((156, 234), -50, (206, 286)), ((190, 214), -12, (206, 286)), ((214, 204), 8, (206, 286)))[i]
        Person("mara", 116, 160, .46, look=(.4, .3)).arm("R", "relaxed", palm=i > 1, wrist=w, aim=a, elbow=e, **(dict(to="open", t=(0, 0, .6, 1)[i]) if i > 1 else {})).draw(c)


@plate("hand-pops-in", "the table is empty, and one drawing later a hand lies on it", "at least one drawing with the hand half-way, sleeve and all. Then it lands: heel of the hand first, then the fingers", rows=3)
class _:
    def scene(c, wrist=None, aim=0, elbow=None, rests=False):
        ground(c)
        p = Person("teo", 160, 146, .54, turn=.1)
        if wrist:
            p.arm("R", "rest", palm=False, wrist=wrist, aim=aim, elbow=elbow, rests=rests)
        p.body(c)
        table(c, 290)
        p.arms(c)

    def bad(c, i):
        PLATES["hand-pops-in"].cls.scene(c, *(((None,), ((200, 325), -84, (280, 296), True), ((200, 325), -84, (280, 296), True))[i]))

    def good(c, i):
        PLATES["hand-pops-in"].cls.scene(c, *(((None,), ((211, 253), -58, (280, 296)), ((200, 325), -84, (280, 296), True))[i]))


# ------------------------------------------------------------------ more hands
@plate("hand-cuff-triangle", "a corner of bare skin sticks out between hand and cuff: the wrist goes straight on, the forearm does not", "the wrist leaves the hand in the direction of the forearm. The cuff sits square on the forearm and folds on the inner side")
class _:
    def bad(c):
        ground(c)

        def paint(c, d, own, palm, skin, held):
            H.hand(c, dict(d, P=[(-27, 38), (-28, 0), *H.look_up("rest", False)["P"][2:-2], (28, 0), (27, 38)]), own, palm, skin)
            with at(c, sx=H.mirrored(own, palm)):
                ink(c, [(-28, 0), (-27, 38), (27, 38), (28, 0)], 4.4, "ink", 5)
        lone(c, "rest", False, 300, 230, 1.8, 84, bend=-62, paint=paint)

    def good(c):
        ground(c)
        lone(c, "rest", False, 300, 230, 1.8, 84, bend=-62)


@plate("hand-palm-missing", "finger ends and cuff are there, but between them is a hole: the palm is not painted", "paint the back half of the hand once more, over the sleeve, from the cuff on. Then the thing, then the finger ends")
class _:
    def bad(c):
        ground(c)
        lone(c, "tumbler", True, 330, 270, 1.9, 74, "left", d=without(H.look_up("tumbler", True), "P", "T"), held=X.tumbler)

    def good(c):
        ground(c)
        lone(c, "tumbler", True, 330, 270, 1.9, 74, "left", held=X.tumbler)


@plate("hand-spread-fingers", "a hand at rest, and all its fingers are stiff and wide apart like a fork", "at rest the fingers are a little bent and close together, in twos. Spread fingers mean fright or joy")
class _:
    def bad(c):
        ground(c, "wood")
        d = dict(H.look_up("open", False), T=[(20, -26), (62, -40), (96, -50), (128, -58)], I=[(29, -80), (56, -124), (76, -158), (92, -186)], M=[(9, -90), (14, -144), (19, -184), (22, -216)],
                 R=[(-13, -88), (-30, -138), (-44, -172), (-56, -200)], L=[(-32, -78), (-64, -108), (-88, -130), (-110, -150)], grip=(2, -90))
        lone(c, "open", False, 285, 280, 1.7, 40, d=d)

    def good(c):
        ground(c, "wood")
        lone(c, "relaxed", False, 285, 280, 1.7, 40, d=dict(H.look_up("relaxed", False), grip=(2, -90)))


@plate("hand-under-sleeve", "the cuff and the finger ends lie like patches on the shirt: the upper sleeve was painted over the hand", "forearm, cuff and hand are painted last when they come back over the upper arm")
class _:
    def scene(c):
        ground(c)
        p = Person("mara", 300, 250, .92, look=(-.5, .3), turn=-.1).arm("L", "flat", palm=False, wrist=(151, 370), aim=24, elbow=(122, 508))
        p.draw(c)
        return p

    def bad(c):
        p = PLATES["hand-under-sleeve"].cls.scene(c)
        q = limbs.pose(p, "L", **p.does["L"])
        g = limbs._outline(q, np.array(limbs.CLOTH) * p.arm_width)
        with p.place(c), inside(c, box(-400, -100, 800, 700)):
            limbs._half(c, q, g, "upper", "wool", True)
            ink(c, g["inner_u"][:-4], 4.6, "ink", 34, (.3, .8))
            ink(c, np.vstack([g["cap"][:-1], g["outside"]]) if g["outer"] else g["cap"], 5, "ink", 35, (.25, .1))

    def good(c):
        PLATES["hand-under-sleeve"].cls.scene(c)


@plate("hand-alone-closeup", "two sleeves side by side, straight from below: do these hands belong to one person or to two?", "elbows out, forearms coming together at the angle of arms that belong to one body. And show first who is about to do it")
class _:
    def parcel(c):
        ground(c, "wood")
        form(c, box(165, 150, 220, 170), "paper", 4.6, 3, 9)
        for v in ("275,150 275,320", "165,235 385,235"):
            ink(c, v, 7, "accent", 3, (.6, .6))

    def bad(c):
        PLATES["hand-alone-closeup"].cls.parcel(c)
        lone(c, "rest", False, 158, 330, 1.2, 0, "left")
        lone(c, "rest", False, 392, 330, 1.2, 0, "right")

    def good(c):
        PLATES["hand-alone-closeup"].cls.parcel(c)
        lone(c, "rest", False, 190, 316, 1.2, 36, "left", bend=6)
        lone(c, "pinch", False, 296, 222, 1.1, -38, "right", bend=-6)


@plate("hand-crosses-neighbour", "on its way down the hand passes over the body of the person beside", "bring the hand back to its owner first, then down: a point in the middle, in front of the own chest", rows=3)
class _:
    def two(c, how):
        ground(c)
        Person("mara", 288, 186, .48, look=(.6, -.3)).draw(c)
        p = Person("teo", 84, 176, .5, look=(.6, -.3))
        (p.arm("R", **how) if how else p).draw(c)

    def bad(c, i):
        PLATES["hand-crosses-neighbour"].cls.two(c, (dict(hand="open", palm=True, wrist=(190, 224), aim=4, elbow=(188, 312)), dict(hand="relaxed", palm=False, wrist=(262, 276), aim=94, elbow=(188, 312)), None)[i])

    def good(c, i):
        PLATES["hand-crosses-neighbour"].cls.two(c, (dict(hand="open", palm=True, wrist=(190, 224), aim=4, elbow=(188, 312)), dict(hand="relaxed", palm=False, wrist=(112, 288), aim=-70, elbow=(188, 312)), None)[i])


@plate("hand-unclear-gesture", "is this a wave, an oath, or a stop? The hand stands in front of the body, straight and still", "say in one word what it is, then draw its most typical moment: beside the head, tilted, fingers open. Black on white you still see a wave")
class _:
    def bad(c):
        ground(c)
        Person("teo", 275, 286, .86).arm("R", "flat", palm=True, wrist=(330, 420), aim=2, elbow=(412, 486)).draw(c)

    def good(c):
        ground(c)
        Person("teo", 205, 286, .86, smile=1, mouth="ee", tilt=-3, look=(.3, 0)).arm("R", "open", palm=True, wrist=(420, 322), aim=24, elbow=(384, 460)).draw(c)


# ------------------------------------------------------------------ bodies and looks
@plate("body-sinks-not-leans", "leaning in, seen from the front: the head goes down behind the table and stays as small as before", "forward means towards us: a bend of 15 degrees, 12 per cent more head, 8 more shoulder. It covers the collar and goes down only a little")
class _:
    def before(c):
        with inside(c, box(0, 0, HALF, 296)):
            ground(c)
            p = Person("teo", 275, 124, .47)
            p.arm("L", "rest", wrist=(243, 276), aim=88, elbow=(168, 260), rests=True).arm("R", "rest", wrist=(308, 283), aim=-78, elbow=(382, 260), rests=True)
            p.body(c)
            table(c, 248)
            p.arms(c)
        wash(c, box(0, 296, HALF, 8), "white")

    def bad(c):
        PLATES["body-sinks-not-leans"].cls.before(c)
        with inside(c, box(0, 304, HALF, 296)):
            ground(c)
            p = Person("teo", 275, 506, .47)
            p.arm("L", "rest", touch=(200, 576), aim=74, elbow=(120, 530), rests=True).arm("R", "rest", touch=(350, 584), aim=-62, elbow=(430, 530), rests=True)
            p.body(c)
            table(c, 552)
            p.arms(c)

    def good(c):
        PLATES["body-sinks-not-leans"].cls.before(c)
        with inside(c, box(0, 304, HALF, 296)):
            ground(c)
            p = Person("teo", 275, 446, .508, nod=.2)      # shoulders 8 per cent, head 12: a bend of 15 degrees, camera at 2.4 m
            p.arm("L", "rest", wrist=(241, 580), aim=88, elbow=(163, 566), rests=True).arm("R", "rest", wrist=(310, 587), aim=-78, elbow=(387, 566), rests=True)
            with head(1.04, 0, 80):
                p.body(c)
            table(c, 552)
            p.arms(c)


@plate("body-no-skeleton", "the head is too big for the shoulders, there is no neck, the arms start at the ribs, the hands are as big as the face", "pose a real body first and draw over it. Shoulders two and a half to three heads wide, elbow at the waist, wrist at the hip joint")
class _:
    def bad(c):
        ground(c)
        p = Person("mara", 262, 176, .6, lean=5)
        p.n = dict(p.n, wide=.70)
        p.hand *= 1.7
        old = p.straight

        def low(side):
            j = old(side)
            return dict(j, S=(j["S"][0] * .92, j["S"][1] + 62), top=(j["top"][0] * 1.5, j["top"][1] + 44), pit=(j["pit"][0], j["pit"][1] + 62))
        p.straight = low
        with head(1.12, 0, 34):
            p.draw(c)

    def good(c):
        ground(c)
        with head(.70, 0, -8):
            Person("mara", 275, 160, .68, turn=.12, look=(.4, 0)).draw(c)


@plate("look-painted-skin", "soft tones that run into each other, airbrush on the cheeks, a glow and a light rim round the figure, a blurred ground", "one tone in the light, one in the shadow, a hard edge between them that follows brow, cheek bone, nose and jaw")
class _:
    def face(c):
        Person("mara", 275, 560, 1.75, turn=.15, look=(-.3, 0)).draw(c)

    def bad(c):
        ground(c)
        for x, y, q, col in ((80, 120, 130, "lamp"), (470, 90, 110, "glow"), (500, 420, 150, "lamp"), (40, 420, 120, "accent")):
            glow(c, x, y, q, col, .55)
        with layer(c, .8, SCREEN, blur=16):
            for q, w in ((0, 1),):
                form(c, ell(280, 285, 182, 262), "lamp", 1, 1, 0)
        PLATES["look-painted-skin"].cls.face(c)
        for x, y, q, col, a, m in ((176, 392, 86, "accent", .55, MULTIPLY), (372, 392, 86, "accent", .6, MULTIPLY), (275, 200, 120, "white", .5, SCREEN), (240, 330, 60, "white", .45, SCREEN), (275, 470, 60, "white", .4, SCREEN),
                                   (390, 300, 120, "wood2", .75, MULTIPLY), (150, 300, 90, "wood", .5, MULTIPLY), (330, 520, 120, "wood2", .7, MULTIPLY), (200, 270, 50, "lamp", .4, SCREEN), (275, 372, 46, "accent", .4, MULTIPLY)):
            glow(c, x, y, q, col, a, m)

    def good(c):
        ground(c)
        PLATES["look-painted-skin"].cls.face(c)


@plate("look-lines-for-nothing", "scratches on cheeks, forehead and sleeve that belong to no form", "every line has a reason: something overlaps, a plane turns, cloth is pulled. Cover it with a finger: nothing missing? Take it out")
class _:
    def face(c):
        Person("mara", 275, 430, 1.3, turn=.1, look=(.3, 0)).draw(c)

    def bad(c):
        PLATES["look-lines-for-nothing"].cls.good(c)
        n = 0
        for x, y, w, h, many, a in ((186, 268, 52, 60, 9, 62), (318, 268, 52, 60, 10, 118), (212, 150, 130, 24, 9, 8), (250, 368, 60, 16, 6, 30), (70, 520, 110, 70, 12, 70), (380, 500, 120, 90, 13, 112), (238, 214, 16, 40, 4, 80)):
            for i in range(many):
                n += 1
                px, py, l = x + w * rnd(n, 1), y + h * rnd(n, 2), 16 + 26 * rnd(n, 3)
                b = math.radians(a + 26 * (rnd(n, 4) - .5))
                ink(c, [(px - l * math.cos(b) / 2, py - l * math.sin(b) / 2), (px + 3, py + 1), (px + l * math.cos(b) / 2, py + l * math.sin(b) / 2)], 3, "ink", n, (.5, .9), .85, second=0)

    def good(c):
        ground(c)
        PLATES["look-lines-for-nothing"].cls.face(c)


# ------------------------------------------------------------------ swapped, heavy
@plate("hand-swapped", "drawings 2 and 3: the hand is suddenly one and a half lengths further on and shows its palm. Two hands, and nothing between them", "two drawings between them: first the elbow goes and the hand hangs behind it, then we see the hand from its edge, then the palm", rows=4)
class _:
    def one(c, i):
        ground(c)
        p = Person("mara", 92, 172, .43, look=((0, .2), (.4, .1), (.8, 0), (.8, 0))[i], turn=(0, .05, .12, .15)[i])
        edge = H.HANDS["tray"]["palm"]                        # the hand from its thumb side
        with_edge = dict(H.HANDS, edge_on=dict(back=edge, palm=edge))
        with changed(H, "HANDS", with_edge):
            if i == 0:
                p.arm("R", "flat", palm=False, touch=(104, 232), aim=-58)
            elif i == 1:
                p.arm("R", "relaxed", palm=False, elbow=(190, 254), wrist=(142, 240), aim=-48)
            elif i == 2:
                p.arm("R", "edge_on", palm=False, elbow=(182, 262), wrist=(198, 206), aim=-4)
            else:
                p.arm("R", "open", palm=True, elbow=(172, 266), wrist=(209, 210), aim=44)
            p.draw(c)

    def bad(c, i):
        PLATES["hand-swapped"].cls.one(c, (0, 0, 3, 3)[i])

    def good(c, i):
        PLATES["hand-swapped"].cls.one(c, i)


@plate("heavy-wrist", "a woman's hand with a wrist as wide as its palm and fingers that are a third of the hand: a shovel", "the wrist is two thirds of the palm, the fingers are half of the hand and get thinner. The hand grows wider from the wrist to the knuckles")
class _:
    def bad(c):
        ground(c)
        d = H.look_up("relaxed", False)
        short = {k: [(x * 1.12, -84 + (y + 84) * .42) if y < -84 else (x * 1.12, y) for x, y in d[k]] for k in "IMRL"}
        P = [(-46, 26), (-47, 0), (-48, -34), (-49, -66), (-44, -90), (-12, -101), (16, -103), (43, -92), (49, -62), (48, -30), (47, 0), (46, 26)]
        lone(c, "relaxed", False, 285, 250, 1.9, 0, long=0, d=dict(d, **short, nails="TIMRL", P=P, T=[(28, -20), (56, -46), (62, -72), (56, -92)], thick=dict(T=(17, 13), I=(15, 12), M=(15, 12), R=(15, 12), L=(13, 11)), grip=(2, -72)))
        with at(c, 281, 387, 1.9):
            sleeve(c, 420, wide=54)

    def good(c):
        ground(c)
        lone(c, "relaxed", False, 285, 250, 1.9, 0, d=dict(H.look_up("relaxed", False), nails="TIMRL", grip=(2, -92)))


if __name__ == "__main__":
    main(sys.argv[1:])
