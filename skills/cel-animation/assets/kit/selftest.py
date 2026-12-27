"""Does every check catch the fault it is there for, and leave good work alone?   python selftest.py     (under a minute, exit code 0 if all is well)

For every check one small shot with that fault in it is made, and the check has to name it. Then the demo goes through the gate, which must find nothing.
What this does not prove: that a picture is beautiful, that a face says what it should, or that a hand of the right shape is the right gesture."""
import math
import random
import shutil
import sys
import tempfile
import time
from pathlib import Path
import elbows
import film
import gate
import hands
import legs
import limbs
import marks
import pen
import press
import sound
import style
from film import shot
from pen import *
from people import Person
from timing import evenly, span, unroll
from walk import Walk

HERE = Path(__file__).resolve().parent
WANT = {}                                                     # {shot: (kind of fault, words that have to be in the message)}; None: no fault at all


def plant(name, kind=None, words="", frames=2, **how):
    """Register a small shot, and what the gate has to say about it."""
    def add(fn):
        WANT[name] = kind and (kind, words)
        return shot(name, frames, "planted", **how)(fn)
    return add


def ground(c):
    wash(c, box(-60, -60, W + 120, H + 120), "wall")
    form(c, box(-60, 820, W + 120, 400), "wood", 5, 1, 0)


# ------------------------------------------------------------------ arms
@plant("good person", frames=24)
def good(c, f):
    t = f // 2 * 2
    ground(c)
    Person("mara", 900 + 3 * t, 480, 1.1, turn=.1).arm("R", "open", wrist=(1240 + 4 * t, 420 - 6 * t)).draw(c)


@plant("arm from nowhere", "arm", "its elbow is not")
def nowhere(c, f):
    ground(c)
    Person("mara", 960, 1340, 1.1).arm("R", "open", wrist=(1180, 960)).draw(c)


@plant("arm behind a wall", "arm", "hardly anything of its arm")
def covered(c, f):
    ground(c)
    p = Person("mara", 700, 460, 1.1).arm("R", "open", wrist=(1130, 520))
    p.draw(c)
    wash(c, Shape([(560, 200), (1105, 200), (1105, 1100), (560, 1100)], [1] * 4, True), "wall2")


@plant("hand without an arm", "arm", "without an arm")
def loose(c, f):
    ground(c)
    with at(c, 960, 560):
        hands.hand(c, hands.look_up("open", True), "right", True)


@plant("forgotten arm", "arm", "no arm on the shoulder")
def forgotten(c, f):
    ground(c)
    Person("teo", 960, 460, 1.1).arm("L", "fist", wrist=(640, 640)).body(c)


@plant("third arm", "arm", "2 arms")
def third(c, f):
    ground(c)
    p = Person("teo", 960, 460, 1.1).arm("L", "fist", wrist=(640, 640))
    p.draw(c)
    p.arm("L", "open", wrist=(620, 380)).arms(c)


@plant("too far away", "arm", "cannot reach")
def far(c, f):
    ground(c)
    Person("mara", 700, 460, 1.1).arm("R", "point", touch=(1800, 300)).draw(c)


@plant("elbow that flips", "arm", "elbow flips", 6)
def flips(c, f):
    ground(c)
    Person("teo", 860, 520, 1.2).arm("R", "point", wrist=[(1138, 819), (1200, 660)][f // 3]).draw(c)


@plant("good crowd", frames=2)
def good_crowd(c, f):
    ground(c)
    for i, view in enumerate(("front", "back", "left", "right")):                             # several people with one name are not one person with eight arms
        Person("mara", 300 + i * 400, None, .45, view=view).stand(1000, "L" if i < 2 else None).draw(c)


@plant("far arm in front", "arm", "in front of the body")
def far_arm(c, f):
    ground(c)
    Person("teo", 960, None, .55, view="right").stand(1000).arm("far", "open", swing=(40, 70), behind=False).draw(c)


@plant("inverted elbow", "elbows", "comes back out", 4)
def inverted(c, f):
    ground(c)
    Person("mara", 960, 460, 1.1).arm("R", "open", wrist=(1230, 610), elbow=(1010, 700)).draw(c)


@plant("inverted elbow, mirrored", "elbows", "comes back out", 4)
def inverted_mirrored(c, f):
    ground(c)
    with at(c, 1920, sx=-1):
        Person("teo", 960, 460, 1.1).arm("R", "open", wrist=(1230, 610), elbow=(1010, 700)).draw(c)


@plant("broken wrist", "elbows", "wrist is bent", 4)
def broken_wrist(c, f):
    ground(c)
    Person("teo", 960, 460, 1.1).arm("L", "open", wrist=(580, 590), elbow=(700, 780), bend=77).draw(c)


@plant("elbow backwards", "elbows", "bends backwards", 4)
def backwards(c, f):
    ground(c)
    Person("teo", 960, None, .55, view="right").stand(1000).arm("near", "relaxed", swing=(30, -50)).draw(c)


# ------------------------------------------------------------------ legs
EASY = Walk(200, 1000, .5).go(1500).turn("back").stay(4)
QUICK = Walk(2400, 1000, .62, "left").go(900, kind="quick").turn("right").go(1500, kind="old")


@plant("good walk", frames=EASY.end)
def good_walk(c, f):
    ground(c)
    EASY.person("teo", f // 2 * 2).draw(c)


@plant("good walk, camera pans", frames=QUICK.end)
def good_pan(c, f):
    wash(c, box(-60, -60, W + 120, H + 120), "wall")
    with camera(c, QUICK.x(f), 620, 1.1):
        form(c, box(-900, 960, 5000, 400), "wood", 5, 1, 0)
        QUICK.person("mara", f).draw(c)


@plant("sliding foot", "foot", "slides", 30)
def slide(c, f):
    ground(c)
    with at(c, -2 * f):
        EASY.person("teo", f).draw(c)


@plant("foot above the ground", "foot", "above it")
def above(c, f):
    ground(c)
    p = Person("mara", 960, None, .5, view="right").stand(960)
    p.y -= 40
    p.draw(c)


@plant("foot below the ground", "foot", "below the ground")
def below(c, f):
    ground(c)
    p = Person("mara", 960, None, .5).stand(960)
    p.legs["left"]["A"] = (p.legs["left"]["A"][0], p.legs["left"]["A"][1] + 14)
    p.y += 14
    p.draw(c)


@plant("knee that flips", "leg", "bends backwards", 4)
def knee(c, f):
    ground(c)
    right = legs.joint
    legs.joint = lambda S, G, a, b, way: right(S, G, a, b, -way if f == 2 else way)
    try:
        Person("teo", 960, None, .5, view="right").crouch(960).draw(c)
    finally:
        legs.joint = right


@plant("leg that grows", "leg", "changes its length", 4)
def grows(c, f):
    ground(c)
    right = legs.SHIN
    legs.SHIN = right + 12 * f
    try:
        Person("teo", 960, None, .5, view="left").sit(960).draw(c)
    finally:
        legs.SHIN = right


# ------------------------------------------------------------------ drawing, holding, moving
@plant("unpainted corner", "drawing", "not painted")
def corner(c, f):
    wash(c, box(0, 0, W - 30, H), "wall")
    wash(c, box(0, 0, W, H - 40), "wall")


@plant("wrong colour name", "drawing", "no colour called")
def broken(c, f):
    ground(c)
    wash(c, box(0, 0, 9, 9), "a colour that is not in the box")


@plant("random numbers", "drawing", "differently")
def dice(c, f):
    ground(c)
    wash(c, ell(900 + 60 * random.random(), 500, 90), "clay")


@plant("broken hold", "held", "should be one drawing", 12, hold=[(4, 11)])
def held(c, f):
    ground(c)
    Person("mara", 900, 480, 1.1, breath=.4 * (f > 8)).draw(c)


@plant("shimmer", "shimmer", "wobble", 14)
def boil(c, f):
    ground(c)
    form(c, ell(500, 480, 210, 160), "clay", 6, f)            # the fault: a seed made from the frame number
    form(c, box(1100, 250, 380, 480), "wood2", 6, f)


@plant("jump", "jump", "at once", 16)
def jump(c, f):
    ground(c)
    x = 900 + 3 * f + (260 if f >= 9 else 0)
    form(c, box(x - 300, 200, 520, 560), "clay", 6, 1)


@plant("meant jump", frames=16, hits=[9])
def meant(c, f):
    jump(c, f)


# ------------------------------------------------------------------ sound and press
@plant("a lift", "stiff", "one stiff piece", frames=26)
def lifted(c, f):
    ground(c)
    Person("mara", 900, 700 - 220 * span(f // 2 * 2, 4, 22), 1.).draw(c)


@plant("a real lift", frames=26, carried="the lift")
def real_lift(c, f):
    lifted(c, f)


@plant("gets up", frames=30)
def gets_up(c, f):
    ground(c)
    Person("teo", 700, None, .8, view="right").rise(980, span(f // 2 * 2, 2, 28)).draw(c)


def sound_tests():
    """Complaints, as text."""
    good, x = sound.cues(), sound.mix()
    out = [f"the sound check complains about the clean demo: {v}" for v in sound.check(x, good)]
    names = [q for q in good if q[1] not in sound.SLOW]
    if not names:
        return ["the demo has no sound with an attack"]
    late = [(n + 3, *q) if tuple(q) == tuple(names[1][1:]) and n == names[1][0] else (n, *q) for n, *q in good]
    if not any(names[1][4] in v for v in sound.check(sound.mix(late), good)):
        out.append("a sound that comes three frames late is not noticed")
    gone = [q for q in good if q is not names[0]]
    if not any(names[0][4] in v for v in sound.check(sound.mix(gone), good)):
        out.append("a sound that is missing is not noticed")
    if abs(sound.loudness(x) - sound.LOUD) > .5:
        out.append("the mix does not have the wanted loudness")
    return out


def walk_tests():
    """Twelve walks, only measured: three sizes, five speeds, both ways, with and without a camera that goes along. No foot may slide, float, sink or bend wrong."""
    out, worst, n, n0 = [], 0., 0, 0
    kinds = [dict(kind="easy"), dict(kind="quick"), dict(kind="old"), dict(step=9, stride=460), dict(step=15, stride=360)]
    for k in (.18, .5, 1.1):
        for faces in ("right", "left"):
            for i in (n0 % 5, (n0 + 3) % 5):
                n0, how = n0 + 1, kinds[i]
                d = 1 if faces == "right" else -1
                w = Walk(900, 900, k, faces).go(900 + d * 1900 * k, **how).turn("back").turn("left").go(900 + d * 1200 * k, **how)
                got, name = {}, f"size {k}, facing {faces}, {how}"
                for f in range(w.end + 4):
                    c = sk.PictureRecorder().beginRecording(sk.Rect(W, H))
                    pen.CAMERA[:], limbs.LOG[:] = [c.getTotalMatrix()], []
                    with camera(c, w.x(f) if i % 2 else 960, 540, 1.3 if i % 2 else 1):
                        p = w.person("teo" if i % 2 else "mara", f)
                        for own in p.legs:
                            legs.leg(c, p, own, False)
                    rows = [r for r in limbs.LOG if r["kind"] == "leg"]
                    got[f] = [None] * 8 + [rows]
                    out += [f"{name}, frame {f}: {t}" for _, t in gate.leg_faults(rows)]
                    n += 1
                slid = gate.slides(sorted(got), got)
                out += [f"{name}: {q} slides {max(v)}" for q, v in slid.items()]
                worst = max([worst] + [q for q in gate.slides(sorted(got), got, 0).values() for q in [max(z[1] for z in q)]])
    print(f"       {n} drawings of 12 walks measured, the largest slip of a standing foot is {worst:.4f} units")
    return out[:4]


def elbow_tests():
    """Arms whose answer is known, and the same arms by way of a table, as another engine would write it."""
    out = elbows.test(loud=False)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "joints.csv"
        p.write_text("frame,owner,side,shoulder x,shoulder y,elbow x,elbow y,wrist x,wrist y,upper length,fore length,hand x,hand y\n"
                     "1,anna,R,200,280,240,480,60,500,205,200,,\n3,anna,R,200,280,75,448,270,406,205,200,,\n5,anna,R,200,280,80,448,270,406,205,200,,\n3,ben,L,900,280,860,480,700,380,205,200,770,330\n")
        got = elbows.rows(elbows.table(p), 2)
        if [(q["owner"], q["first"], q["last"], q["v"].word) for q in got] != [("ben", 3, 3, "impossible"), ("anna", 3, 5, "impossible")]:
            out.append(f"elbows: the table is not read correctly: {got}")
    return out


def spine_tests():
    """A round back keeps its length, a straight one changes nothing, and whoever gets up arrives in the pose of somebody who stands."""
    out = []
    for view in ("front", "right", "left", "back"):
        p, q = Person("teo", 500, 400, .5, view=view), Person("teo", 500, 400, .5, view=view, curve=40)
        line = [(0, legs.HIP - legs.HIP * i / 40) for i in range(41)]
        long = [sum(math.dist(a, b) for a, b in zip(v, v[1:])) for v in (p.bend(line), q.bend(line))]
        if long[0] != legs.HIP or abs(long[1] - legs.HIP) > .5:
            out.append(f"spine, {view}: a round back is {long[1]:.0f} long instead of {legs.HIP}")
        if q.shoulder(q.sides[0])["S"] == p.shoulder(p.sides[0])["S"] or p.shoulder(p.sides[0]) != p.straight(p.sides[0]):
            out.append(f"spine, {view}: the shoulders do not follow the back")
    a, b = Person("mara", 700, None, .5, view="right").rise(900, 1), Person("mara", 0, None, .5, view="right").stand(900)
    if max(abs(a.y - b.y), abs(a.lean), abs(a.curve), abs(a.tilt)) > .01:
        out.append("rise(): t = 1 is not somebody who stands")
    return out


def timing_tests():
    """A tail on its way from pose to pose keeps its length, starts at the root, and begins and ends exactly in its poses."""
    out = []
    low = [(0, 0), (60, 90), (130, 120), (190, 90), (170, 40), (130, 50)]
    high = [(0, 0), (-40, -90), (10, -170), (90, -190), (140, -140), (120, -100)]
    long = lambda q: sum(math.dist(a, b) for a, b in zip(q, q[1:]))
    A, B = evenly(low), evenly(high)
    if max(math.dist(p, q) for t, v in ((0, A), (1, B)) for p, q in zip(unroll(t, low, high), v)) > .01:
        out.append("unroll() does not begin or end in the pose it was given")
    small, large = sorted((long(A), long(B)))
    if not all(small - .01 <= long(unroll(i / 20, low, high)) <= large + .01 for i in range(21)):
        out.append("unroll() lets the limb grow or shrink on the way")
    turned = lambda q, i: math.atan2(q[i + 1][1] - q[i][1], q[i + 1][0] - q[i][0])
    early = unroll(.25, low, high)
    if abs(turned(early, 0) - turned(A, 0)) < .2 or abs(turned(early, 22) - turned(A, 22)) > .01:
        out.append("unroll() does not start at the root")
    return out


def look_tests():
    """A film brings its own colours in a look.json. What is wrong in it is said in words, and finished strips notice the change."""
    out, keep, args = [], dict(vars(style.S)), sys.argv
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "look.json"
        try:
            f.write_text('{"like": "noir", "line": 2, "shadow": ["223344", 0.5], "paint": {"wool": "112233", "Ann": {"coat": "445566"}}}')
            style.S.use(f)
            if (style.S.line, style.S.second, style.S.shadow, *map(pen.hexa, ("wool", "coat", "lamp"))) != (2, 0, ("223344", .5), "112233", "445566", style.LOOKS["noir"]["paint"]["lamp"]):
                out.append("look.json: the look is not the one that stands there")
            a, b = style.S.stamp(), style.S.stamp({"wool"})
            f.write_text(f.read_text().replace("445566", "445567"))
            style.S.use(f)
            if a == style.S.stamp() or b != style.S.stamp({"wool"}):
                out.append("look.json: stamp() does not notice a new colour, or notices one that is not asked for")
            for text, word in (('{"lines": 1}', "'lines'"), ('{"paint": {"coat": "112233", "Ann": {"coat": "445566"}}}', "twice"), ('{"paint": {"coat": "red"}}', "six digits"), ('{"shadow": "112233"}', "how much"), ('{"like": "blue"}', "'blue'"), ('{"like" "warm"}', "cannot be read")):
                f.write_text(text)
                try:
                    style.S.use(f)
                    out.append(f"look.json: {text} is not refused")
                except (ValueError, KeyError) as e:
                    if word not in str(e):
                        out.append(f"look.json: {text} is refused, but the reason does not name {word}: {e}")
            (Path(d) / "places").mkdir()
            sys.argv = ["look.py", "a word", f"{d}/places"]
            if style.of_film() != f:
                out.append(f"look.json: not found from a file of the film ({style.of_film()})")
        finally:
            sys.argv = args
            vars(style.S).clear()
            vars(style.S).update(keep)
    lost = {n: sorted(set(style.LOOKS["warm"]["paint"]) - set(v["paint"])) for n, v in style.LOOKS.items()}
    return out + [f"the look {n} has no colour {', '.join(v)}" for n, v in lost.items() if v]


def line_tests():
    """An outline that leans is heavy on the side away from the light, whichever way it was drawn and also in a mirrored picture. A finer hand has shorter waves."""
    out, keep, ring = [], dict(vars(style.S)), [(200 + 130 * math.cos(i * math.pi / 6), 200 + 130 * math.sin(i * math.pi / 6)) for i in range(12)]
    def lower_right(points, mirrored=False, **how):
        """How much more ink lies there than at the upper left, where the light comes from."""
        s = sk.Surface.MakeRasterN32Premul(400, 400)
        c = s.getCanvas()
        c.clear(sk.ColorWHITE)
        if mirrored:
            c.translate(400, 0)
            c.scale(-1, 1)
        outline(c, pen.Shape(points, closed=True), 14, "ink", 3, **how)
        i = 255 - s.makeImageSnapshot().toarray()[..., 1].astype(float)
        return i[200:, 200:].sum() / i[:200, :200].sum()
    try:
        vars(style.S).update(second=0)
        flat, *lean = lower_right(ring), lower_right(ring, lean=1), lower_right(ring[::-1], lean=1), lower_right(ring, True, lean=1)
        if not .8 < flat < 1.25 or min(lean) < 1.6 * flat:
            out.append(f"an outline with lean=1 has {', '.join(f'{v:.2f}' for v in lean)} times as much ink below on the right as above on the left (drawn forwards, backwards, mirrored), without it {flat:.2f}")
        vars(style.S).update(lean=1)
        if abs(lower_right(ring) - lean[0]) > .01:
            out.append("lean in the look does not do what lean=1 does")
        def width(fine):
            """How wide a long line is, every 4 points of its way."""
            q = pen._nib(np.array([(x, 0.) for x in range(0, 1800, 10)]), 6, 1, 0, 0, .65, fine=fine)
            n = len(q) // 2
            return np.interp(np.arange(0, 1700, 4.), np.linspace(0, 1790, n), np.hypot(*(q[:n] - q[n:][::-1]).T))
        usual, fine = width(1)[::2], width(2)
        same, other = (np.corrcoef(usual, q[:len(usual)])[0, 1] for q in (fine, width(1)))
        if not same > .9 > .5 > other:                         # other: what a pen without this word would give
            out.append(f"fine: 2 should have the same waves, half as long. Alike by {same:.2f} (1 is the same), without the word {other:.2f}")
    finally:
        vars(style.S).clear()
        vars(style.S).update(keep)
    return out


def press_tests():
    """After a change, are the right strips out of date, and only those?"""
    out, used = [], {}
    shots = film.order()
    a, b = shots[0], shots[-1]
    for s in (a, b):
        press._listen()
        film.frame(s, 0, 320)
        used[s.name] = sorted(press.USED)
    sys.monitoring.set_events(3, 0)
    sig = lambda: [press.signature(used[s.name], 0) for s in (a, b)]
    with tempfile.TemporaryDirectory() as d:
        d = Path(d) / "kit"
        shutil.copytree(HERE, d, ignore=shutil.ignore_patterns("strips", "__pycache__", "*.jpg", "*.mp4"))
        press.HERE = d
        try:
            def after(file, old, new):
                p, text = d / file, (d / file).read_text()
                if text.count(old) < 1:
                    raise RuntimeError(f"selftest.py: {file} no longer contains {old!r}; adapt press_tests()")
                p.write_text(text.replace(old, new, 1))
                now = [x != y for x, y in zip(was, sig())]
                p.write_text(text)
                return now
            was = sig()
            file, fn = "shots/" + a.file, f"def {a.fn.__name__}(c, f):"
            for what, got, want in (
                    ("a comment", after(file, fn, "# a remark\n" + fn), [False, False]),
                    ("a function that only the first shot uses", after(file, fn, fn + "\n    c.save(); c.restore()"), [True, False]),
                    ("the pen", after("pen.py", "def wash(", "def wash_(*a): pass\ndef wash("), [False, False]),
                    ("a colour or a line width of the look", after("style.py", "LOOKS =", "LOOKS = {} or"), [True, True])):
                if got != want:
                    out.append(f"press: after a change of {what}, first and last shot are out of date: {got}, should be {want}")
        finally:
            press.HERE = HERE
    try:
        press.room(1e18)
        out.append("press: does not refuse when the disk is full")
    except SystemExit:
        pass
    return out


def paint_tests():
    """Paint and paper are kept in files for the next program: are they the ones of the recipe, also when a file is broken?"""
    out, before = [], tempfile.tempdir
    with tempfile.TemporaryDirectory() as d:
        tempfile.tempdir = d
        try:
            for name, make, take in (("paint", pen._make_tooth, pen._tooth), ("paper", lambda: pen._make_sheet(960, 540, W, H), lambda: pen._sheet(960, 540))):
                want = make()
                for what in ("made", "read", "after half a file"):
                    pen._tooth.cache_clear(), pen._sheet.cache_clear()
                    if what == "after half a file":
                        f.write_bytes(f.read_bytes()[:9999])
                    same = (np.stack(take()) == want).all()
                    f, *more = Path(d).iterdir()
                    if not same or more:
                        out.append(f"{name}: the sheet, {what}, is not the one of the recipe")
                f.unlink()
        finally:
            tempfile.tempdir = before
            pen._tooth.cache_clear(), pen._sheet.cache_clear()
    return out


def main():
    t, bad = time.time(), []
    demo = [s.name for s in film.order()]
    got = gate.check([film.SHOTS[n] for n in (*WANT, *demo)])
    faults_of = lambda name: [q for q in got[name] if q[0] == "FAULT" or q[0] and q[1] == "elbows"]             # a strange elbow is only a LOOK, but here nothing may be strange
    for name, want in WANT.items():
        faults = faults_of(name)
        hit = [q for q in faults if want and q[1] == want[0] and want[1] in q[2]]
        ok = bool(hit) if want else not faults
        print(f"  {'ok  ' if ok else 'BAD '} {name:24s} {(hit or faults or [('', '', 'nothing found')])[0][2][:110]}")
        if not ok:
            bad.append(name)
    for name in demo:
        faults = faults_of(name)
        print(f"  {'BAD ' if faults else 'ok  '} demo: {name:14s} {faults[0][2] if faults else 'nothing found, as it should be'}")
        bad += [name] if faults else []
    for title, test in (("elbows", elbow_tests), ("walk", walk_tests), ("spine", spine_tests), ("marks", lambda: marks.test(loud=False)), ("timing", timing_tests), ("paint", paint_tests), ("sound", sound_tests), ("line", line_tests), ("look", look_tests), ("press", press_tests)):
        v = test()
        print(f"  {'BAD ' if v else 'ok  '} {title:20s} {'; '.join(v) or 'finds its planted faults, leaves the demo alone'}")
        bad += v
    print(f"{'FAILED: ' + str(len(bad)) if bad else 'all checks work'}, {time.time() - t:.0f} s")
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main())
