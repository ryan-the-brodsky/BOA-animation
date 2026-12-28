#!/usr/bin/env python3
"""Little scenes for the exams of the questions shelf, moves, cutout, meal, stillthere and silentlips: the people of the drawing kit in front of tables, on their feet and with a glass in the hand, once as it should be and once with a fault that was
put in on purpose. Never copy from here for a film. planted() in the gates calls scene(NAME); it runs in a Python of its own, because the kit has a film.py and a timing.py too."""
import json
import math
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1] / "assets"
WIDE, HIGH = 480, 270                                          # the field in which every scene is drawn


def scene(name):
    """[(name of the card, right answers, [pictures], more)] of one exam, drawn by the kit."""
    import cv2
    import tempfile
    with tempfile.TemporaryDirectory(prefix="scenes-") as d:
        def part(k):
            r = subprocess.run([sys.executable, "-B", str(HERE / "exam_scenes.py"), name, d, str(k)], capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"exam_scenes.py {name}: {r.stderr[-1500:]}")
        with ThreadPoolExecutor(3) as ex:
            list(ex.map(part, range(3)))
        out = [x for k in range(3) for x in json.loads((Path(d) / f"{k}.json").read_text())]
        return [(n, truth, [cv2.imread(f) for f in F], more) for _, n, truth, F, more in sorted(out)]


def film(n=6):
    """The same kind of rows out of the example film: {name: (is it a fault, [n pictures])}. A fault: somebody holds one drawing, and the place where they stand goes along."""
    import gzip
    import shutil
    import tempfile
    from attempts import side_by_side
    from material import Material
    home = Path(tempfile.mkdtemp(prefix="exam-film-")) / "film"
    shutil.copytree(KIT / "example-film", home, ignore=shutil.ignore_patterns("*.mp4", "out"))
    table = side_by_side(json.loads((home / "film.json").read_text(encoding="utf-8")))
    (home / "film.json").write_text(json.dumps(table), encoding="utf-8")
    alone = json.loads(gzip.open(home / "takes" / "ann-stands-up.json.gz").read())      # the bench is furniture of her take: it stays where it is
    with gzip.open(home / "takes" / "ann-alone.json.gz", "wt") as f:
        json.dump({**alone, "things": []}, f)
    M, out, part = Material(home), {}, lambda a, b: [round(a + (b - a) * i / (n - 1)) for i in range(n)]
    for name, shot, F in (("ann gets up", "104", part(2, 40)), ("ann sits down", "104", part(40, 2)), ("ben looks at his watch", "102", part(8, 38))):
        P = M.pictures([(shot, f) for f in F], 1280)
        out[name] = False, [P[shot, f] for f in F]
    for name, shot, who, row, dx, dy in (("ann slides", "104", 0, {"from": -9999}, 760, 0), ("ann goes up", "104", 0, {"from": 9999}, 0, -420), ("ben slides", "101", 1, {}, -620, 0)):
        P = []
        for i in range(n):
            t = json.loads(json.dumps(table))
            people = next(r for r in t["shots"] if r["shot"] == shot)["people"]
            p = people[who]
            if p["who"] == "ann":
                people.insert(0, {**p, "only_things": True})
                p["take"] = "ann-alone"
            p.update(row, stands=[p["stands"][0] + dx * i / (n - 1), p["stands"][1] + dy * i / (n - 1)])
            (home / "film.json").write_text(json.dumps(t), encoding="utf-8")
            P.append(Material(home).pictures([(shot, 60)], 1280)[shot, 60])
        out[name] = True, P
    shutil.rmtree(home.parent)
    return out


if __name__ == "__main__":
    sys.path[0] = str(KIT / "faults" / "draw")                 # not beside the gates: they have a faces.py too
    import plates                                              # puts the kit in front of everything else
    from figures import chair, figure, floor
    from plates import H, Person, Shape, X, at, box, changed, ell, form, ink, inside, limbs, mix, np, wash
    from bodies import horse, knee
    from faces import glass
    from walk import Walk
    import cv2
    import film as machine
    from types import SimpleNamespace

G, K = 256, .185                                                # the ground, and the size of a whole figure
UP, SEAT = G - 650 * K, G - 310 * K


# -------------------------------------------------------------------- small helpers
def soft(u):
    u = min(1., max(0., u))
    return u * u * (3 - 2 * u)


def between(keys, u):
    """Key poses, and what lies between them. u: 0 to 1 over the whole row."""
    x = min(max(u, 0), 1) * (len(keys) - 1)
    i = min(int(x), len(keys) - 2)
    t = x - i

    def go(a, b):
        if isinstance(a, dict):
            return {k: go(a[k], b[k]) if k in b else a[k] for k in a}
        if isinstance(a, (tuple, list)):
            return tuple(go(p, q) for p, q in zip(a, b))
        return a + (b - a) * t if isinstance(a, (int, float)) and isinstance(b, (int, float)) else (a if t < .5 else b)
    return go(keys[i], keys[i + 1])


def room(c, picture=None, ground=G, wall="wall"):
    floor(c, ground - 10, wall=wall)
    wash(c, box(300, ground - 10, 400, 300), "stone")
    if picture is not None:
        form(c, box(picture, 46, 40, 52), "wood2", 3, 3, 0)
        wash(c, box(picture + 6, 52, 28, 40), "roof")


def flipped(fn):
    def new(c, u):
        with at(c, WIDE, 0, sx=-1):
            fn(c, u)
    return new


def feet(*q):
    return [(*f, 0, 0)[:3] for f in q]


# -------------------------------------------------------------------- whole figures that move. Each one: fn(c, u), u from 0 to 1
def slides(who="teo", x0=110, x1=330, view="front", mug=True, picture=230):
    def fn(c, u):
        room(c, picture)
        x = x0 + (x1 - x0) * u
        p = figure(who, (x, UP), K, view, feet=[(x - 14, 0), (x + 14, 0)] if view == "front" else [(x + 2, 0), (x - 6, 0)], ground=G)
        if mug:
            p.arm("R", "hold", palm=True, swing=(12, 150), aim=0, held=X.mug)
        p.draw(c)
    return fn


def steps_aside(c, u):
    room(c, 230)
    q = between([dict(hip=(130, UP), feet=feet((116, 0), (146, 0)), lean=0, curve=0, tilt=4, a=(12, 150), b=(-2, 4)), dict(hip=(152, UP + 5), feet=feet((116, 0), (200, 0, 12)), lean=9, curve=7, tilt=-6, a=(4, 140), b=(18, 30)),
                 dict(hip=(196, UP + 15), feet=feet((118, 0), (236, 0)), lean=-7, curve=-7, tilt=6, a=(-6, 128), b=(24, 44)), dict(hip=(222, UP + 4), feet=feet((190, 0, 10), (238, 0)), lean=4, curve=6, tilt=-4, a=(6, 146), b=(10, 18)),
                 dict(hip=(224, UP + 1), feet=feet((210, 0), (238, 0)), lean=2, curve=4, tilt=-2, a=(16, 156), b=(4, 10))], u)
    a, b = q.pop("a"), q.pop("b")
    figure("teo", ground=G, k=K, view="front", look=(.8, .1), turn=.2, **q).arm("R", "hold", palm=True, swing=a, aim=-4, held=X.mug).arm("L", "relaxed", swing=b).draw(c)


def rises(who="teo", x=190, down=False):
    def fn(c, u):
        room(c, 60)
        p = Person(who, x, None, K, view="right", look=(1, 0)).rise(G, 1 - u if down else u)
        chair(c, x, p.seat, G, K)
        p.draw(c)
    return fn


def lifted(who="teo", x=190):
    """The sitting drawing goes straight up, like a lift: knees, back and arms stay as they were."""
    def fn(c, u):
        room(c, 60)
        p = Person(who, x, None, K, view="right", look=(1, 0)).rise(G, 0)
        chair(c, x, p.seat, G, K)
        with at(c, 24 * u, -50 * u):
            p.draw(c)
    return fn


def plank(who="mara", x=200):
    """Tips over as one stiff drawing."""
    def fn(c, u):
        room(c, 60)
        with at(c, x, G, 1, 52 * u):
            figure(who, (0, -650 * K), K, "right", feet=[(6, 0), (-6, 0)], ground=0).draw(c)
    return fn


def walks(who="teo", kind="easy", glide=False, x0=40, frames=22):
    def fn(c, u):
        room(c, 400)
        way = Walk(-300, G, K).go(900, kind=kind)
        t0 = way.steps[3][0] + 1
        t = t0 + frames * u
        dx = x0 + 60 - way.x(t0)
        with at(c, dx, 0):
            p = way.person(who, t)
            if glide:                                          # the legs walk, everything over the belt is one drawing on rails
                still = way.person(who, t0)
                p.y, p.lean, p.tilt, p.swing, p.late = still.y + 6 * K, 0, 0, (0, 0), None
                for s in ("near", "far"):
                    p.arm(s, "relaxed", swing=(0, 10))
            p.draw(c)
    return fn


def leaps(c, u, k=.175):
    room(c)
    form(c, ell(230, G - 1, 60, 7), "night", 2.6, 3, 0)
    q = between([dict(hip=(120, G - 440 * k), lean=30, curve=20, tilt=-24, feet=feet((132, 0), (124, 0)), a=(-46, -30), b=(-40, -22)), dict(hip=(166, G - 676 * k), lean=14, curve=4, tilt=-8, feet=feet((216, -12, 54), (136, 48)), a=(-30, -4), b=(50, 84)),
                 dict(hip=(230, G - 800 * k), lean=10, curve=6, tilt=-8, feet=feet((298, -22, 56), (162, 48, 78)), a=(58, 96), b=(96, 128)), dict(hip=(300, G - 500 * k), lean=20, curve=18, tilt=-18, feet=feet((322, 0), (232, 52, 32)), a=(84, 116), b=(40, 76)),
                 dict(hip=(330, G - 600 * k), lean=6, curve=8, tilt=-8, feet=feet((326, 0), (316, 0, 4)), a=(10, 30), b=(10, 30))], u)
    a, b = q.pop("a"), q.pop("b")
    figure("teo", ground=G, k=k, look=(1, 0), **q).arm("near", "relaxed", swing=a).arm("far", "relaxed", swing=b).draw(c)


def glides_over(c, u, k=.165):
    room(c)
    form(c, ell(230, G - 1, 60, 7), "night", 2.6, 3, 0)
    with at(c, 110 + 230 * u, G - 50 * math.sin(math.pi * u)):
        figure("teo", (0, -650 * k), k, feet=[(2, 0), (-6, 0)], ground=0).draw(c)


def ball(c, x, y, r=7):
    form(c, ell(x, y, r, r), "accent", 3, 3, 4)


def throws(whole, who="teo", k=.18):
    """whole: the weight goes back and then over the front foot, the shoulder leads, the arm comes last. Otherwise nothing but the arm works."""
    g = G

    def fn(c, u):
        room(c, 24)
        with at(c, 60, 0):
            play(c, u)

    def play(c, u):
        up = g - 650 * k
        z = lambda x, y=0, *f: (150 + (x - 150) * k / .3, y, *(v * k / .3 for v in f))
        h = lambda x, y: (150 + (x - 150) * k / .3, up + y * k / .3)
        q = between([dict(hip=h(150, 6), feet=feet(z(186), z(112)), lean=-6, curve=-6, tilt=4, a=(-20, 30), b=(30, 60)), dict(hip=h(128, 18), feet=feet(z(206, -10, 22), z(108)), lean=-18, curve=-14, tilt=16, a=(-96, -150), b=(70, 90)),
                     dict(hip=h(158, 22), feet=feet(z(214), z(108, 14)), lean=2, curve=-10, tilt=4, a=(-120, -196), b=(50, 80)), dict(hip=h(182, 20), feet=feet(z(214), z(112, 34)), lean=20, curve=14, tilt=-18, a=(-236, -262), b=(-10, 20)),
                     dict(hip=h(192, 24), feet=feet(z(214), z(120, 44, 4)), lean=32, curve=26, tilt=-30, a=(-316, -300), b=(-40, -20)), dict(hip=h(194, 18), feet=feet(z(214), z(140, 40, 6)), lean=24, curve=20, tilt=-24, a=(-336, -326), b=(-20, 0))], u)
        a, b = q.pop("a"), q.pop("b")
        if not whole:
            q, b = dict(hip=(154, up), feet=feet((160, 0), (148, 0)), lean=0, curve=2, tilt=0), (0, 12)
        p = figure(who, ground=g, k=k, look=(1, -.2), **q)
        p.arm("near", "hold" if u < .55 else "open", swing=a, palm=False).arm("far", "relaxed", swing=b)
        p.draw(c)
        if u < .55:
            ball(c, *p.grip("near"))
        else:
            v = (u - .55) / .45
            ball(c, 246 + 160 * v, 66 - 20 * v + 34 * v * v)
    return fn


def crate(c, x, y, k):
    form(c, box(x - 130 * k, y - 210 * k, 260 * k, 210 * k), "clay", 4, 3, 8)
    for s in (-70, 0, 70):
        ink(c, [(x + s * k, y - 205 * k), (x + s * k, y - 5 * k)], 2.4, "soil", 5, (.2, .2), second=0)


def lifts(whole, k=.185, who="teo"):
    """A heavy crate. Not whole: the body stands there upright, and the arms alone bring it up."""
    g, x = G, 190

    def fn(c, u):
        room(c, 60)
        q = between([dict(hip=(x - 130 * k, g - 370 * k), lean=50, curve=22, tilt=-40, top=(60, 0)), dict(hip=(x - 128 * k, g - 385 * k), lean=48, curve=26, tilt=-36, top=(60, 8)), dict(hip=(x - 100 * k, g - 470 * k), lean=34, curve=18, tilt=-24, top=(110, 150)),
                     dict(hip=(x - 80 * k, g - 590 * k), lean=8, curve=6, tilt=-4, top=(180, 400)), dict(hip=(x - 74 * k, g - 630 * k), lean=-10, curve=-6, tilt=6, top=(200, 480))], u)
        up = q.pop("top")[1]
        if not whole:
            q, up = dict(hip=(x - 60 * k, g - 645 * k), lean=0, curve=2, tilt=0), 230 + 480 * u
        far = x + 270 * k if whole and up < 100 else x + (270 - 60 * soft(up / 400)) * k if whole else x + 200 * k
        if not whole:                                          # it stands on a low box, so that the straight arms reach it
            form(c, box(far - 150 * k, g - 230 * k, 300 * k, 230 * k), "wood", 4, 3, 4)
        p = figure(who, ground=g, k=k, look=(1, .3), feet=[(x + 10 * k, 0), (x - 120 * k, 24 if whole and up < 300 else 0)] if whole else [(x - 40 * k, 0), (x - 80 * k, 0)], **q)
        p.arm("far", "flat", touch=(far - 40 * k, g - (up + 90) * k), aim=110)
        p.arm("near", "flat", palm=False, touch=(far - 90 * k, g - (up + 80) * k), aim=110)
        p.body(c)
        crate(c, far, g - up * k, k)
        p.arms(c)
    return fn


def reaches(whole, k=.36):
    """A mug far away on a counter."""
    def fn(c, u):
        wash(c, box(-50, -50, 700, 400), "wall")
        t = soft(u / .8)
        q = between([dict(lean=0, curve=0, tilt=0, shrug=(0, 0)), dict(lean=6, curve=5, tilt=-4, shrug=(0, 4)), dict(lean=18, curve=16, tilt=-18, shrug=(0, 26))], t) if whole else {}
        p = figure("mara", (130, 300), k, "right", look=(1, .4), **q)
        a = between([dict(a=(2, 14)), dict(a=(26, 104)), dict(a=(92, 112) if whole else (88, 90))], t)["a"]
        p.arm("near", "relaxed" if u < .3 else "open", palm=False, swing=a)
        p.draw(c)
        form(c, box(300, 226, 300, 14), "wood", 4, 2, 0)
        with at(c, 372, 195, .5):
            X.mug(c)
    return fn


def pushes(c, u, k=.2):
    g, x = G, 150 + 90 * soft(u)
    room(c, 24)
    s = math.sin(2 * math.pi * u)
    p = Person("mara", 0, 0, k, view="right", lean=22 + 10 * s, curve=14 + 12 * s, tilt=-18 - 12 * s, shrug=14 + 14 * s).hip(x - 40 * k, g - (584 - 36 * abs(s)) * k)
    a, b = (150 + 60 * k, 150 - 250 * k), (150 + 60 * k + 100, 150 - 250 * k + 100)
    lift = lambda t: 40 * k * math.sin(math.pi * t) if 0 < t < 1 else 0
    v, w = min(1, max(0, (u - .05) / .45)), min(1, max(0, (u - .5) / .45))
    p.feet(g, (a[0] + (b[0] - a[0]) * soft(w), 0, lift(w)), (a[1] + (b[1] - a[1]) * soft(v), 34 * (1 - lift(v) / 20 if v < 1 else 1), lift(v)))
    p.arm("near", "open", palm=False, swing=(66 + 12 * s, 88 + 12 * s), aim=24).arm("far", "open", palm=True, swing=(70 + 12 * s, 92 + 12 * s), aim=24)
    form(c, box(p.grip("near")[0] - 24 * k, g - 860 * k, 300 * k, 860 * k), "clay", 4, 2, 12)
    p.draw(c)


def pot_falls(c, u, hangs=False):
    """From the shelf to the ground, faster and faster, and there it lies in pieces. hangs: it goes sideways through the air by itself and stops there."""
    room(c)
    form(c, box(60, 84, 130, 10), "wood", 3, 3, 0)
    figure("mara", (380, UP), K, "left", feet=[(378, 0), (386, 0)], ground=G, look=(1, 0)).draw(c)
    x, y, turn = (150 + 130 * u, 82 - 14 * math.sin(math.pi * u), 0) if hangs else (166 + 40 * u, 82 + 172 * min(1, u / .8) ** 2, 70 * u)
    if hangs or u < .8:
        with at(c, x, y, 1., turn):
            form(c, "-20,-34! 20,-34! 14,0! -14,0! z", "clay", 3.4, 4, 8)
            form(c, box(-23, -42, 46, 12), "clay", 3.4, 5, 3)
            for a, b in ((-14, -72), (0, -84), (14, -70)):
                ink(c, [(a * .2, -42), (a, b)], 4, "soil", 3, second=0)
                form(c, ell(a, b, 10, 9), "lamp", 2.6, 4, 3)
    else:
        for j, (a, b, t) in enumerate(((176, 246, 20), (200, 252, -30), (228, 248, 70), (214, 238, 10))):
            with at(c, a, b, .9, t):
                form(c, "-14,-8! 10,-12! 14,8! -8,10! z", "clay", 3, j, 4)
        form(c, ell(204, 240, 13, 7), "lamp", 2.6, 4, 3)


def mug_flies(c, u):
    """A mug leaves the table and goes through the air by itself, while she looks on."""
    wash(c, box(-50, -50, 700, 400), "wall")
    p = Person("mara", 130, 150, .42, view="right", look=(1, 0))
    p.draw(c)
    form(c, box(-60, 232, 700, 200), "wood", 4, 2, 0)
    with at(c, 400 - 150 * u, 206 - 90 * math.sin(math.pi * .5 * u), .5):
        X.mug(c)


def talks(c, u, who="teo"):
    wash(c, box(-50, -50, 700, 400), "wall")
    i = min(5, int(u * 6))
    Person(who, 240, 176, .46, mouth=("rest", "ah", "ee", "oh", "ah", "mm")[i], look=((0, 0), (0, 0), (.6, 0), (.6, 0), (0, 0), (0, 0))[i]).draw(c)


def pans(c, u):
    """The camera goes along a wall with somebody who stands still."""
    with at(c, -150 * u, 0):
        floor(c, G - 10)
        wash(c, box(300, G - 10, 600, 300), "stone")
        for x in (40, 330, 560):
            form(c, box(x, 46, 40, 52), "wood2", 3, 3, 0)
        figure("teo", (270, UP), K, "front", feet=[(256, 0), (284, 0)], ground=G, look=(.4, 0)).draw(c)


def canters(alive):
    """A horse. Not alive: one drawing of it goes along."""
    def fn(c, u):
        floor(c, 246)
        wash(c, box(300, 246, 400, 300), "stone")
        i = int(round(u * 5)) % 4 if alive else 1
        with at(c, 120 + 220 * u, 158 + ((0, -14, -5, 6)[i] if alive else 0), .9, (-9, -2, 9, 2)[i] if alive else 0):
            horse(c, i)
    return fn


def door(c, u):
    """A door is pushed aside in its rail."""
    room(c, 40)
    wash(c, box(190, 40, 110, G - 50), "night")
    form(c, box(180, 30, 230, 10), "wood", 3, 2, 0)
    form(c, box(190 + 100 * u, 40, 110, G - 50), "wood2", 4, 2, 6)
    form(c, ell(204 + 100 * u, 150, 5, 9), "brass", 3, 2, 2)


def car(c, u):
    floor(c, 210, wall="snow")
    wash(c, box(300, 210, 400, 300), "stone")
    form(c, box(30, 60, 90, 150), "clay", 4, 3, 0)
    with at(c, 110 + 230 * u, 212):
        form(c, "-90,0! -92,-34 -60,-40 -36,-74 34,-74 58,-40 92,-32 92,0! z", "accent", 4, 4, 10)
        form(c, "-46,-42! -30,-66! 0,-66! 0,-42! z", "snow", 3, 4, 0)
        form(c, "8,-42! 8,-66! 30,-66! 46,-42! z", "snow", 3, 4, 0)
        for x in (-52, 52):
            form(c, ell(x, 2, 18, 18), "soil", 4, 3, 2)
            form(c, ell(x, 2, 7, 7), "steel", 3, 3, 0)


def cloud(c, u):
    wash(c, box(-50, -50, 700, 400), "steel")
    wash(c, Shape([(-40, 230), (120, 190), (260, 222), (420, 180), (560, 226), (560, 400), (-40, 400)], [1, 0, 0, 0, 1, 1, 1], True), "leaf")
    with at(c, 110 + 180 * u, 96):
        form(c, "-86,20! -92,-8 -56,-26 -34,-52 6,-50 24,-34 58,-36 88,-6 82,20! z", "white", 3.4, 4, 10)


def sinks(who="mara", bends=False):
    """Behind a counter. bends: crouches, the back goes round and the head turns down first. Otherwise the same drawing goes down like a lift."""
    def fn(c, u):
        wash(c, box(-50, -50, 700, 400), "wall")
        t = soft(u)
        if bends:
            q = between([dict(lean=0, curve=0, tilt=0, y=0), dict(lean=14, curve=16, tilt=8, y=14), dict(lean=28, curve=34, tilt=16, y=40)], t)
            y = q.pop("y")
            Person(who, 190, 136 + y, .36, view="right", **q).arm("near", "relaxed", swing=(20 + 30 * t, 40 + 30 * t)).draw(c)
        else:
            Person(who, 230, 136 + 76 * t, .36, look=(.3, 0)).draw(c)
        form(c, box(-60, 206, 700, 200), "wood", 4, 2, 0)
    return fn


def round_the_door(bends):
    """Comes from behind a door post."""
    def fn(c, u):
        wash(c, box(-50, -50, 700, 400), "wall")
        k = .4
        if bends:
            p = figure("teo", k=k, view="front", look=(.7, 0), **between([dict(hip=(110, 340), lean=26, curve=28, tilt=-16), dict(hip=(140, 324), lean=20, curve=16, tilt=-10), dict(hip=(270, 312), lean=5, curve=-4, tilt=2)], u))
        else:
            p = figure("teo", (160 + 150 * u, 146 + 420 * k), k, "front", look=(.6, 0))
        p.draw(c)
        form(c, box(-20, -20, 174, 460), "wall2", 4, 1, 0)
        form(c, box(144, -20, 24, 460), "wood2", 4, 2, 6)
    return fn


def nods(c, u):
    wash(c, box(-50, -50, 700, 400), "wall")
    Person("mara", 240, 172, .46, turn=.2, look=(.3, .2), nod=.7 * math.sin(math.pi * u), tilt=3 * math.sin(math.pi * u), breath=u).draw(c)


# -------------------------------------------------------------------- behind an edge
def shelves():
    """How much is free: in heads of the person from the chin to the edge. head(): what the eye measures, from the crown to the chin."""
    def behind(c, who, x, edge, free, k, arms="table", **how):
        """Puts the person so that free heads of the body show over the edge."""
        chin_ = -186 + 132 + Person(who, 0, 0, 1).n["chin"]
        head = chin_ - (-327)
        p = Person(who, x, edge - free * head * k - chin_ * k, k, **how)
        if arms == "over":
            for s, d in (("L", -1), ("R", 1)):
                p.arm(s, "over", touch=(x + d * 200 * k, edge + 10 * k), aim=-4 * d)
        elif arms == "table":
            p.arm("L", "rest", palm=False, swing=(14, -74), aim=92, rests=True).arm("R", "rest", palm=False, swing=(10, -68), aim=-100, rests=True)
        return p

    def put(c, P, edge, front):
        for p, arms in P:
            (p.body if arms == "table" else p.draw)(c)
        front(c, edge)
        for p, arms in P:
            (p.arms if arms == "table" else p.ends if arms == "over" else lambda c: None)(c)

    def desk(c, y):
        form(c, box(-60, y, 700, 300), "wood", 4, 2, 0)
        form(c, box(-60, y, 700, 12), "wood2", 3, 2, 0)

    def rail(c, y):
        form(c, box(-60, y, 700, 16), "wood2", 4, 2, 0)
        for x in range(-20, 520, 26):
            form(c, box(x, y + 16, 12, 260), "wood2", 3, 2, 0)

    def sofa(c, y):
        form(c, box(-60, y, 700, 300, 14), "accent", 4.4, 2, 12)

    def cardoor(c, y):
        form(c, box(-60, y, 700, 300), "wool2", 4.4, 2, 10)
        form(c, box(330, y + 34, 54, 10, 3), "steel", 3, 2, 2)

    def one(who, free, edge, k, front=desk, arms="none", x=240, **how):
        def fn(c, u):
            wash(c, box(-50, -50, 700, 400), "wall")
            form(c, box(40, 30, 46, 58), "wood2", 3, 3, 0)
            put(c, [(behind(c, who, x, edge, free, k, arms, **how), arms)], edge, front)
        return fn

    def two(a, b, edge, k, front=desk):
        def fn(c, u):
            wash(c, box(-50, -50, 700, 400), "wall")
            P = [(behind(c, who, x, edge, free, k, arms, **how), arms) for who, free, x, arms, how in (a, b)]
            put(c, P, edge, front)
        return fn

    def full(c, u):
        room(c, 60)
        figure("teo", (180, UP), K, "front", feet=[(166, 0), (194, 0)], ground=G, look=(.6, 0)).draw(c)
        figure("mara", (300, UP), K, "left", feet=[(298, 0), (306, 0)], ground=G).draw(c)

    def close(c, u):
        wash(c, box(-50, -50, 700, 400), "wall")
        Person("mara", 240, 232, .62, turn=.3, look=(.6, 0)).draw(c)

    def bent(c, u):
        """Far over the table, to write."""
        wash(c, box(-50, -50, 700, 400), "wall")
        p = Person("teo", 0, 0, .36, view="right", lean=44, curve=30, tilt=-34, look=(1, .8)).hip(120, 262)
        p.arm("near", "rest", touch=(330, 236), aim=100, rests=True).arm("far", "rest", touch=(372, 232), aim=100, behind=False, rests=True)
        p.body(c)
        desk(c, 216)
        p.arms(c)

    def at_table_behind(c, u):
        """Somebody stands in front of a table: it is behind her and cuts nobody."""
        room(c, 60)
        form(c, box(250, 170, 200, 12), "wood", 4, 2, 0)
        for x in (258, 430):
            form(c, box(x, 182, 10, G - 182), "wood", 3, 2, 0)
        figure("mara", (230, UP), K, "right", feet=[(236, 0), (226, 0)], ground=G).draw(c)

    return [
        ("ok teo at a desk", {}, one("teo", 1.2, 212, .33, arms="table")), ("ok mara at a desk", {}, one("mara", 1.25, 216, .33, arms="table", turn=.2, look=(.5, 0))),
        ("ok two at a desk", {}, two(("teo", 1.2, 140, "table", {}), ("mara", 1.2, 340, "table", {}), 214, .32)), ("ok stands behind a counter", {}, one("teo", 1.7, 220, .27, look=(.5, 0))),
        ("ok stands at a rail", {}, one("mara", 1.8, 216, .26, rail, turn=.3)), ("ok nobody behind an edge", {}, full), ("ok close, no edge", {}, close), ("ok bends far over", {}, bent), ("ok table behind her", {}, at_table_behind),
        ("ok in a car", {}, one("teo", 1.2, 214, .33, cardoor, look=(.7, 0))), ("ok behind a sofa", {}, one("mara", 1.45, 218, .3, sofa, look=(-.5, 0))),
        ("chin on the desk", {"free": [3]}, one("teo", .02, 190, .4, arms="over")), ("throat", {"free": [3]}, one("mara", .2, 200, .4, turn=.2)), ("collar", {"free": [3]}, one("teo", .3, 204, .4, look=(.6, 0))),
        ("armpits", {"free": [3]}, one("mara", .42, 206, .38, look=(-.5, 0))), ("sunk in a car", {"free": [3]}, one("teo", .22, 200, .4, cardoor, look=(.7, 0))), ("sunk behind a sofa", {"free": [3]}, one("mara", .3, 200, .4, sofa)),
        ("low behind a rail", {"free": [3]}, one("teo", .25, 200, .38, rail, turn=-.2)), ("one of two sunk", {"free": [3]}, two(("teo", 1.2, 140, "none", {}), ("mara", .15, 340, "none", {}), 214, .32)),
        ("the other of two sunk", {"free": [3]}, two(("teo", .25, 130, "none", dict(look=(.8, 0))), ("mara", 1.25, 330, "none", dict(look=(-.8, 0))), 214, .32)),
        ("both sunk", {"free": [3]}, two(("teo", .3, 140, "none", {}), ("mara", .25, 340, "none", {}), 206, .38))]


# -------------------------------------------------------------------- a glass, a mug, a roll and a mouth
def roll(eaten, turn):
    """A long roll of bread that looks out of the hand. eaten: how much of it is gone, in points."""
    def draw(c):
        top = -126 + eaten
        with at(c, turn=turn):
            form(c, Shape([(-28, 60), (-32, top + 30), (-24, top + 6), (0, top - (8 if not eaten else -14)), (24, top + 6), (32, top + 30), (28, 60)], [1, 0, 1 if eaten else 0, 1 if eaten else 0, 1 if eaten else 0, 0, 1], True), "glow", 4.6, 3, 14)
            for y in range(int(top) + 34, 50, 34):
                ink(c, [(-16, y + 8), (14, y - 6)], 3.4, "wood", 5, second=0)
    return draw


def mouthful(keys, who="teo", thing="glass", k=.5, x=150, y=188):
    """Eight pictures of a head in side view. Each key: (where the rim is, tilt of the head, turn of the thing, how full, mouth, lids, eyes). Where: "lip", or an offset from the lips in points, or None: nothing in the hand."""
    def fn(c, u):
        i = min(len(keys) - 1, int(round(u * (len(keys) - 1))))
        where, tilt, turn, level, mouth, lids, look = keys[i]
        wash(c, box(-50, -50, 700, 400), "wall")
        p = Person(who, x, y, k, view="right", tilt=tilt, mouth=mouth, lids=lids, look=look)
        if where is not None:
            a, b = math.radians(tilt), math.radians(turn)
            lx, ly = 90, 80
            mx, my = p.x + k * (lx * math.cos(a) - ly * math.sin(a)), p.y + k * (-186 + lx * math.sin(a) + ly * math.cos(a))
            dx, dy = (0, 0) if where == "lip" else where
            rim = {"glass": (-29, -118), "mug": (-48, -56), "roll": (-14, -122 + (1 - level) * 100)}[thing]
            grip = (mx + dx - k * (rim[0] * math.cos(b) - rim[1] * math.sin(b)), my + dy - k * (rim[0] * math.sin(b) + rim[1] * math.cos(b)))

            def held(c):
                with at(c, turn=turn if thing == "mug" else 0):
                    (glass(level, turn) if thing == "glass" else X.mug if thing == "mug" else roll((1 - level) * 100, turn))(c)
            p.arm("near", "hold", palm=False, held=held, touch=grip, aim=-34 if turn < -20 else 0)
        p.draw(c)
    return fn


def meals():
    ahead, down, R = (.8, .3), (.7, .7), "rest"
    low, mid = (105, 118), (56, 60)
    # where, tilt, turn, level, mouth, lids, look
    sip = [(low, 0, 0, .8, R, 0, down), (mid, 0, -6, .8, R, 0, down), ((16, 14), 0, -20, .8, "oh", .1, down), ("lip", -6, -34, .8, "oh", .3, ahead), ("lip", -14, -56, .7, "oh", .5, ahead), ("lip", -22, -74, .5, "oh", .6, ahead), (mid, 0, -8, .35, "mm", .2, ahead), (low, 0, 0, .35, "smile", 0, ahead)]
    shut = lambda K_, gap=(0, 0), mouth=R: [(gap if w == "lip" else w, t, r, v, mouth, 0., l) for w, t, r, v, m, _, l in K_]
    level_head = lambda K_: [(w, 0, r, v, m, i, l) for w, t, r, v, m, i, l in K_]
    bite = [(low, 0, 0, 1, R, 0, down), (mid, 0, -16, 1, R, 0, down), ((14, 8), 0, -44, 1, "ah", 0, down), ((-7, 2), 3, -50, 1, "ah", .3, down), ((-9, 3), 6, -50, 1, "ah", .5, down), ((44, 34), 0, -30, .7, "mm", .2, ahead), (mid, 0, -16, .7, "ee", 0, ahead), (low, 0, 0, .7, "mm", 0, ahead)]
    no_bite = [(low, 0, 0, 1, R, 0, down), (mid, 0, -16, 1, R, 0, down), ((40, 20), 0, -40, 1, R, 0, down), ((34, 12), 0, -46, 1, R, 0, down), ((40, 14), 0, -46, .7, R, 0, down), ((48, 26), 0, -36, .7, R, 0, ahead), (mid, 0, -16, .7, R, 0, ahead), (low, 0, 0, .7, R, 0, ahead)]
    held = lambda level=.8, m=(R,) * 8: [((18 + d, 12 + e), t, -8, level, m[i], 0, ahead) for i, (d, e, t) in enumerate(((0, 0, 0), (1, 1, 0), (0, 2, 1), (-1, 1, 1), (0, 0, 0), (1, 0, 0), (2, 1, -1), (1, 1, 0)))]
    way = lambda a, b, level=.8: [((a[0] + (b[0] - a[0]) * soft(i / 7), a[1] + (b[1] - a[1]) * soft(i / 7)), 0, -10 * i / 7, level, R, 0, down) for i in range(8)]
    none = lambda *m: [(None, t, 0, 0, x, 0, ahead) for x, t in zip(m, (0, 0, -3, -3, 0, 2, 2, 0))]
    off = lambda dx, dy: [((dx, dy) if w == "lip" else w, t, r, v, R, i, l) for w, t, r, v, m, i, l in level_head(sip)]
    F = flipped
    return [
        ("ok glass teo", {}, mouthful(sip)), ("ok glass mara", {}, F(mouthful(sip, "mara"))), ("ok mug teo", {}, F(mouthful(sip, "teo", "mug"))), ("ok mug mara", {}, mouthful(sip, "mara", "mug")),
        ("ok bites teo", {}, mouthful(bite, "teo", "roll")), ("ok bites mara", {}, F(mouthful(bite, "mara", "roll"))), ("ok talks teo", {}, mouthful(none(R, "ah", "ee", "oh", R, "ah", "mm", R))), ("ok talks mara", {}, F(mouthful(none(R, "ee", "ah", "ah", "oh", "ee", R, R), "mara"))),
        ("ok on its way", {}, mouthful(way((130, 130), (22, 18)))), ("ok puts it down", {}, F(mouthful(way((14, 14), (130, 136), .3), "mara"))), ("ok mug on its way", {}, F(mouthful(way((130, 134), (24, 16)), "teo", "mug"))),
        ("lips shut teo", {"mouth": [3]}, mouthful(shut(sip))), ("lips shut mara", {"mouth": [3]}, F(mouthful(shut(sip, mouth="mm"), "mara"))), ("tips before the lips", {"mouth": [3]}, mouthful(shut(level_head(sip), (34, 0)), "mara")),
        ("bitten far off", {"mouth": [3]}, F(mouthful(no_bite, "teo", "roll"))), ("at the cheek", {"mouth": [4]}, mouthful(off(-46, -10), "mara")), ("at the nose", {"mouth": [4]}, F(mouthful(off(10, -34), "teo"))), ("at the chin", {"mouth": [4]}, mouthful(off(-8, 40), "teo", "mug")),
        ("held up glass", {"mouth": [5]}, mouthful(held(), "mara")), ("held up mug", {"mouth": [5]}, F(mouthful(held(), "teo", "mug"))), ("held up roll", {"mouth": [5]}, mouthful(held(1), "mara", "roll"))]


def lips():
    """Twelve pictures of one or two faces in a shot without words."""
    def face(mouths, who="teo", k=.46, x=240, y=176, lids=None, tilt=None, view="front", other=None):
        def fn(c, u):
            i = min(11, int(round(u * 11)))
            wash(c, box(-50, -50, 700, 400), "wall")
            if other:
                Person(other, 350, y, k, look=(-.6, 0)).draw(c)
            Person(who, x, y, k, view=view, mouth=mouths[i], lids=lids[i] if lids else 0., tilt=tilt[i] if tilt else 3 * math.sin(2 * u)).draw(c)
        return fn
    R, F, many = "rest", flipped, lambda *q: [m for m, n in q for _ in range(n)]
    blink = [0, 0, 0, .6, 1, .4, 0, 0, 0, 0, 0, 0]
    talk, ask, chat = many((R, 1), ("ah", 1), ("ee", 1), ("mm", 1), ("oh", 2), (R, 1), ("ee", 1), ("ah", 1), ("mm", 1), ("ee", 1), (R, 1)), many(("oh", 1), ("ah", 1), (R, 2), ("ee", 1), ("oh", 1), ("mm", 1), ("ah", 2), (R, 1), ("ee", 1), ("mm", 1)), many((R, 2), ("ah", 1), (R, 1), ("oh", 1), ("ee", 1), (R, 1), ("ah", 1), ("mm", 1), ("oh", 1), (R, 2))
    sip = next(fn for n, _, fn in meals() if n == "ok glass teo")
    bite = next(fn for n, _, fn in meals() if n == "ok bites mara")
    return [("ok rests", {}, face([R] * 12, lids=blink)), ("ok rests, turned", {}, F(face([R] * 12, "mara", view="right", lids=blink))), ("ok looks up", {}, face([R] * 12, "mara", tilt=[-i for i in range(12)])), ("ok smiles", {}, face(many((R, 5), ("smile", 7)))),
            ("ok gasps", {}, face(many((R, 4), ("oh", 8)), "mara")), ("ok two rest", {}, face([R] * 12, x=130, k=.38, other="mara", lids=blink)), ("ok drinks", {}, sip), ("ok bites", {}, bite), ("ok a yawn", {}, face(many((R, 3), ("ah", 5), (R, 4)), lids=[0, 0, .3, .7, 1, 1, 1, .8, .4, .2, 0, 0])),
            *((n, {"lips": [3]}, fn) for n, fn in (("talks", face(talk)), ("asks", F(face(ask, "mara"))), ("chats", face(chat, "mara", k=.3)), ("talks to the side", face(talk, view="right")), ("one of two talks", face(ask, x=130, k=.38, other="mara")), ("talks far away", F(face(talk, "mara", k=.2))), ("chats, eyes closed", face(chat, lids=[.8] * 12))))]


def moving():
    """{name: scene}. The two questions about movement share them."""
    F = flipped
    good = {"gets up": rises(), "sits down": F(rises("mara", down=True)), "walks": walks(), "walks fast": F(walks("mara", "quick", frames=16)), "steps aside": steps_aside, "leaps": leaps, "throws": throws(True), "lifts": lifts(True), "reaches": reaches(True),
            "pushes": pushes, "pot falls": pot_falls, "talks": talks, "pans": pans, "horse": canters(True), "door": door, "car": car, "cloud": cloud, "crouches": sinks(bends=True), "looks round": round_the_door(True), "nods": nods}
    bad = {"slides": slides(), "slides sideways": F(slides("mara", view="right", mug=False)), "lifted": lifted(), "plank": plank(), "glides over": glides_over, "throws": throws(False), "lifts": F(lifts(False)), "reaches": reaches(False), "walks": walks(glide=True),
           "walks fast": F(walks("mara", "quick", True, frames=16)), "mug flies": mug_flies, "pot hangs": lambda c, u: pot_falls(c, u, True), "horse": canters(False), "sinks": sinks(), "looks round": round_the_door(False)}
    return good, bad


def still():
    """One table, drawn twice. frame: (middle of the picture, how near). Faulty: something is another one or gone that nobody has touched, though the frame shows its place."""
    def table(c, frame=(240, 135, 1.), dark=False, left=True, right=True, look=0., arm=False, mouth="rest", case=True, vases=2, bottle=150, mug=300, glass_=True, window=True, door_="wood2"):
        x, y, z = frame
        with at(c, 240 - x * z, 135 - y * z, z):
            wash(c, box(-300, -200, 1100, 700), "wall")
            form(c, box(196, 34, 78, 240), door_, 4, 2, 0)
            form(c, ell(264, 132, 4, 7), "brass", 2.4, 2, 2)
            if window:
                form(c, box(24, 34, 62, 66), "wood2", 3, 3, 0)
                wash(c, box(31, 41, 48, 52), "night")
                form(c, ell(62, 58, 9, 9), "lamp", 2, 2, 0)
            form(c, box(146, 66, 46, 7), "wood", 3, 2, 0)
            for i in range(vases):
                form(c, box(152 + 19 * i, 38, 13, 28, 5), "roof", 2.6, i, 4)
            if case:                                           # a tall machine with two dials
                form(c, box(384, 16, 88, 250, 5), "steel", 4, 3, 4)
                for i in 0, 1:
                    form(c, ell(408 + 40 * i, 48, 14, 14), "snow", 3, i, 2)
                    ink(c, [(408 + 40 * i, 48), (414 + 34 * i, 40)], 3, "soil", 3, second=0)
            P = [Person(who, px, 142, .27, look=(look, 0), mouth=mouth) for who, px, there in (("teo", 124, left), ("mara", 330, right)) if there]
            for i, p in enumerate(P):
                if arm and not i:
                    p.arm("L", "rest", palm=False, swing=(14, -74), aim=92, rests=True).arm("R", "over", touch=(210, 196), aim=20)
                else:
                    p.arm("L", "rest", palm=False, swing=(14, -74), aim=92, rests=True).arm("R", "rest", palm=False, swing=(10, -68), aim=-100, rests=True)
                p.body(c)
            form(c, box(-300, 206, 1100, 300), "wood", 4, 2, 0)
            for p in P:
                p.arms(c)
            if bottle:
                form(c, box(bottle + 50, 172, 20, 56, 6), "wool2", 3, 2, 6)
                form(c, box(bottle + 56, 152, 8, 22, 2), "wool2", 3, 3, 2)
            if mug:
                with at(c, mug - 40, 222, .34):
                    X.mug(c)
            if glass_:
                with at(c, 384, 212, .32):
                    glass(.6)(c)
            if dark:
                wash(c, box(-300, -200, 1100, 700), "night", .45)
    near, left_, right_ = (240, 150, 1.4), (150, 140, 1.6), (330, 140, 1.6)
    good = {"the same": ({}, {}), "nearer": ({}, dict(frame=near)), "wider": (dict(frame=near), {}), "left half": ({}, dict(frame=left_)), "right half": ({}, dict(frame=right_)), "from the left to all": (dict(frame=left_), {}), "looks": (dict(look=-.8), dict(look=.8, mouth="ah")),
            "arm": ({}, dict(arm=True, look=.5)), "darker": ({}, dict(dark=True, frame=near)), "one to the other": (dict(frame=(110, 130, 1.9)), dict(frame=(345, 130, 1.9))), "no case at all": (dict(case=False), dict(case=False, frame=right_, mouth="ah")), "speaks, nearer": (dict(mouth="oh"), dict(frame=(200, 140, 1.25), look=.7))}
    bad = {"case": ({}, dict(case=False), [2]), "case, nearer": ({}, dict(case=False, frame=right_), [2]), "window": (dict(look=.6), dict(window=False), [2]), "neighbour": ({}, dict(right=False, look=.7), [3]), "neighbour, nearer": ({}, dict(left=False, frame=near), [3]),
           "bottle over there": ({}, dict(bottle=300, mug=130, look=.5), [4]), "mug and glass": (dict(frame=near), dict(mug=0, glass_=False), [4]), "bottle, nearer": ({}, dict(bottle=0, frame=near), [4]), "door": ({}, dict(door_="roof", mouth="ah"), [2, 5]), "no vases": ({}, dict(vases=0, frame=left_), [2])}
    pair = lambda a, b: lambda c, u: table(c, **(b if u else a))
    return [(f"ok {n}", {}, pair(a, b)) for n, (a, b) in good.items()] + [(n, {"change": t}, pair(a, b)) for n, (a, b, t) in bad.items()]


def exams(name):
    """[(name, right answers, fn, moments, width, more)]"""
    if name == "shelf":
        return [(n, t, fn, [0], 1000, {}) for n, t, fn in shelves()]
    if name == "meal":
        return [(n, t, fn, [i / 7 for i in range(8)], 480, {}) for n, t, fn in meals()]
    if name == "stillthere":
        return [(n, t, fn, [0, 1], 960, {}) for n, t, fn in still()]
    if name == "silentlips":
        return [(n, t, fn, [i / 11 for i in range(12)], 960, {}) for n, t, fn in lips()]
    good, bad = moving()
    if name == "moves":
        use = "gets up,sits down,walks,walks fast,steps aside,leaps,throws,lifts,reaches,pushes,pot falls,talks,pans".split(",")
        what = {"slides": 2, "slides sideways": 2, "lifted": 2, "plank": 2, "glides over": 2, "throws": 3, "lifts": 3, "reaches": 3, "walks": 4, "walks fast": 4, "mug flies": 6, "pot hangs": 6}
        return [(f"ok {n}", {}, good[n], [i / 5 for i in range(6)], 960, {}) for n in use] + [(n, {"how": [a]}, bad[n], [i / 5 for i in range(6)], 960, {}) for n, a in what.items()]
    use = "gets up,walks,steps aside,horse,door,car,cloud,pans,crouches,looks round,nods,reaches".split(",")
    return [(f"ok {n}", {}, good[n], [0, .4, .8], 960, {}) for n in use] + [(n, {"what": [3]}, bad[n], [0, .4, .8], 960, {}) for n in ("slides", "slides sideways", "lifted", "plank", "glides over", "horse", "sinks", "looks round")]


def main(name, folder, part):
    machine.load()
    out = []
    for i, (n, truth, fn, when, wide, more) in enumerate(exams(name)):
        if i % 3 != part:
            continue
        F = []
        for j, u in enumerate(when):
            im = machine.frame(SimpleNamespace(name=n, n=1, fn=lambda c, f: fn(c, u)), 0, wide, (0, 0, WIDE, HIGH))[0]
            F.append(str(Path(folder) / f"{i:02d}-{j}.png"))
            cv2.imwrite(F[-1], im[:, :, ::-1])
        out.append((i, n, truth, F, more))
    (Path(folder) / f"{part}.json").write_text(json.dumps(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]))
