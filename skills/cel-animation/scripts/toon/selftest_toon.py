"""Does the cartoon look work on this computer? Each module is tried alone, so several calls can run side by side. Together under a minute.

    python3 scripts/toon/selftest_toon.py                    everything
    python3 scripts/toon/selftest_toon.py rig poses          only these. The names are the functions below"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path[0] = str(HERE.parent)
    import right_python
    right_python.go()
sys.dont_write_bytecode = True
os.environ["KIT_LOOK"] = "cartoon"                             # whatever look.json lies about where this is started
import subprocess
import tempfile
import time

import cv2
import numpy as np
import skia as sk

from toon import pen as brush
from toon import rig, style

BAD = []
GREY = "c8c8c8"


def check(name, ok, more=""):
    print(("ok     " if ok else "WRONG  ") + name + (f"   {more}" if more else ""))
    ok or BAD.append(name)


def picture(draw, w=640, h=640, how="plain", back=GREY):
    """What draw(c) paints on an even ground. how="film": on the canvas of the film machine, which only writes down what is drawn, and played from there."""
    from night import drawing
    s = sk.Surface.MakeRasterN32Premul(w, h)
    c = s.getCanvas()
    c.clear(0xff000000 | int(back, 16))
    if how == "film":
        n = drawing.Canvas()
        draw(n)
        drawing.play(c, n.ops)
    else:
        draw(c)
    return s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3].astype(int)


def told(work, *errors):
    """What a call says when it refuses, or an empty text."""
    try:
        work()
    except (errors or (KeyError, ValueError)) as e:
        return str(e)
    return ""


def same_everywhere(name, draw, least=.01, far=.6, **how):
    """What everything painted here must do: the same call is the same picture, something is seen, and the film machine shows what a plain canvas shows."""
    a, b, f = picture(draw, **how), picture(draw, **how), picture(draw, how="film", **how)
    ground = [int(how.get("back", GREY)[i:i + 2], 16) for i in (0, 2, 4)]
    seen = (np.abs(a - ground).max(-1) > 6).mean()
    check(f"{name}: twice the same picture, also in the film machine", not (a - b).any() and seen > least and np.abs(a - f).mean() < far, f"{seen:.0%} painted, mean difference {np.abs(a - f).mean():.2f} of 255")
    return a


# ------------------------------------------------------------------ one pen, one look
def pen():
    import pen as p
    import style as s
    import timing as t
    from toon import timing
    check("toon.pen, toon.style and toon.timing are the kit's own", brush is p and style is s and timing is t and brush.S is s.S and Path(p.__file__).parts[-3:] == ("assets", "kit", "pen.py"))
    with tempfile.TemporaryDirectory() as d:
        Path(d, "timing.py").write_text("A = 1\n")
        r = subprocess.run([sys.executable, "-B", "-c", f"import sys; sys.path[:0] = [{d!r}, {str(HERE.parent)!r}]; from toon import timing"], capture_output=True, text=True)
    check("another file with the name of a file of the kit is told", r.returncode and "Give it another name" in r.stderr, r.stderr.strip()[-200:] if "Give it" not in r.stderr else "")
    import cutsafe
    import skia
    a, b, plain, tries = skia.Path().addCircle(50, 50, 30), skia.Path().addRect(skia.Rect.MakeLTRB(50, 0, 100, 100)), cutsafe._op, []

    def fails(a, b, how):                                      # what Skia does now and then, when corners lie exactly on each other
        tries.append(1)
        if len(tries) < 3: raise RuntimeError("Failed to apply op")
        return plain(a, b, how)
    cutsafe._op = fails
    try: got = skia.Op(a, b, skia.PathOp.kIntersect_PathOp)
    finally: cutsafe._op = plain
    check("a shape that Skia cannot cut does not stop the brush", len(tries) == 3 and 28 < got.getBounds().width() < 32, f"{len(tries)} tries, {got.getBounds().width():.1f} wide")
    same_everywhere("a form, a line, a coat of paint", lambda c: (brush.wash(c, brush.box(40, 380, 560, 200), "wall"), brush.form(c, brush.ell(320, 260, 150, 170), "skin", 5, 3), brush.ink(c, "60,600 300,560 600,610", 7, "ink", 4)))


# ------------------------------------------------------------------ whoever loads the pen waits for a place on the computer
def queue():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "tries.py")
        f.write_text(f"""import multiprocessing, sys, types
def paint(stub=True):
    sys.path.insert(0, {str(HERE.parent)!r})
    if stub:                                                   # nobody waits in the real queue for this test
        t = sys.modules["turn"] = types.ModuleType("turn")
        t.take = lambda what="": print("in line", end=", ", flush=True)
        t.next_please = lambda: print("others first", end=", ", flush=True)
    from toon import pen, style, timing
    print("painting", end="", flush=True)
    if sys.argv[1] == "sheet":
        from toon.sheet import sheet
        sheet({str(Path(d, "s.png"))!r}, [("a", lambda c: None), ("b", lambda c: None)], 60, 60, 2)
if __name__ == "__main__":
    if sys.argv[1] == "worker":
        p = multiprocessing.get_context("spawn").Process(target=paint)
        p.start(), p.join()
    else:
        paint(sys.argv[1] in ("stub", "sheet"))
""", encoding="utf-8")

        def run(how, *words, **more):
            env = {k: v for k, v in os.environ.items() if k not in ("STAGE_TURN", "TOON_NOW")}
            return subprocess.run([sys.executable, "-B", str(f), how, *words], env={**env, **more}, capture_output=True, text=True, timeout=60).stdout
        a, b, w = run("stub"), run("stub", TOON_NOW="1"), run("worker")
        check("whoever loads the pen waits in line, once. TOON_NOW=1 and a worker go past", (a, b, w) == ("in line, painting", "painting", "painting"), (a, b, w))
        check("who only asks for help does not wait", (h := run("stub", "--help")) == "painting", h)
        check("after wait_turn.py nobody waits a second time", (r := run("real", STAGE_TURN="1")) == "painting", r)
        check("a sheet lets others go first between two drawings", (r := run("sheet")).startswith("in line, paintingothers first, others first, "), r)


# ------------------------------------------------------------------ the bones as points of the picture
def sticks(c, r, w=640, h=640):
    from toon.sheet import place
    place(c, r, w, h)
    for s in "LR":
        for limb in ("upperarm01 lowerarm01 wrist", "upperleg01 lowerleg01 foot"):
            brush.ink(c, np.array([r.see(r.P[f"{b}.{s}"]) for b in limb.split()]), 4 * r.k, "ink", 3, (.4, .4))
    brush.form(c, brush.ell(*r.see(r.P["head"]), 40 * r.k, 50 * r.k), "skin", 2 * r.k, 5)


def _rig():
    R = rig.load()
    r = R["stand"]
    check("the bench has its poses, and a wrong name is told", len(R) >= 15 and "hand on hip" in told(lambda: rig.load("juggles")), f"{len(R)} poses")
    head = np.linalg.norm(r.see(r.P["head"] + [0, 0, rig.HEAD * r.H]) - r.see(r.P["head"]))
    check("a head is 100 units high", abs(head / r.k - 100) < 4, f"{head / r.k:.1f}")
    a, b = (np.sign(q.see(q.P["upperarm01.L"])[0] - q.see(q.P["upperarm01.R"])[0]) for q in (r, r.around(180)))
    check("seen from behind, left is on the other side", a == 1 and b == -1)
    near = [n for n, q in R.items() if n.startswith("walk") and q.far(q.P["wrist.R"])[0] < q.far(q.P["wrist.L"])[0]]
    check("in a walk to the right of the picture the right arm lies nearer", len(near) == 4, ", ".join(near))
    check("every drawing has a seed of its own", len({q.seed for q in R.values()}) == len(R))
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "two.json.gz"
        rig.save(f, {n: R[n] for n in ("stand", "sits")})
        q = rig.load("sits", f)
        check("a bench of your own is read as it was written", max(np.abs(q.see(q.P[b]) - R["sits"].see(R["sits"].P[b])).max() for b in q.P) == 0 and q.seed == R["sits"].seed)
    same_everywhere("a person of sticks", lambda c: sticks(c, r))


# ------------------------------------------------------------------ sheets
def sheet():
    from toon.sheet import BACK, sheet as make
    with tempfile.TemporaryDirectory() as d:
        make(f"{d}/new/a.png", [("one", lambda c: sticks(c, rig.load("stand"), 300, 300)), ("two", lambda c: brush.wash(c, brush.box(-500, 120, 2000, 100), "accent")), ("", lambda c: None)], 300, 300, 2, paper=False)
        im = cv2.imread(f"{d}/new/a.png")[..., ::-1].astype(int)
        make(f"{d}/b.png", [("", lambda c: None)], 300, 300, 1, big=2)
        paper = cv2.imread(f"{d}/b.png").astype(int)
    ink = lambda x, y: (np.abs(im[y + 8:y + 32, x + 10:x + 60] - [0x2a, 0x1a, 0x1c]).max(-1) < 30).sum()
    check("a label stands in its corner, whatever the drawing did to the canvas", ink(0, 0) > 30 and ink(300, 0) > 30 and ink(0, 300) == 0)
    red = (im[..., 0] - im[..., 1]) > 80
    check("no drawing leaves its cell", im.shape == (600, 600, 3) and red[130:210, 310:590].mean() > .9 and not red[:, :298].any() and not red[302:].any())
    ground = np.array([int(BACK[i:i + 2], 16) for i in (4, 2, 0)])
    check("big and paper", paper.shape == (600, 600, 3) and paper.std() > 1 and np.abs(paper.mean((0, 1)) - ground).max() < 12)


# ------------------------------------------------------------------ poses from the stage
def poses():
    from toon.make_bench import poses as make
    made = make({"proud": {"pose": "stand", "right hand": {"to": "breastbone", "shape": "flat"}, "left hand": {"to": "left hip", "shape": "fist"}}, "never": {"pose": "stand", "right arm": {"front": 150, "out": 30, "bend": 400}}, "walks": {"walk": {"mood": "brisk", "way": [[0, 0], [0, -4]]}}}, looks=62, at=(24, 30))
    check("words become poses, and what nobody can do is not made", list(made) == ["proud", "walks 24", "walks 30"], ", ".join(made))
    q = rig.load("walk 24")
    check("a walk is the walk of the charts", "walks 24" in made and max(np.abs(made["walks 24"].see(v) - q.see(q.P[b])).max() for b, v in made["walks 24"].P.items()) < .01)


# ------------------------------------------------------------------ letters
def letters():
    from toon import letters as L
    signs = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,:;!?'\"-/%&()+#"
    lost = [h + " " + q for h in L.HANDS for q in signs if L.line_path(q, 100, h)[0].countPoints() < 12]
    check("every hand has every sign, and another one is told", not lost and "A-Z a-z" in told(lambda: L.width("Straße", 50)), " ".join(lost))
    a, b, d = (L.line_path("e", 100, "note", seed=s)[0].computeTightBounds() for s in range(3))
    check("three variants of a letter", len({(round(q.width(), 2), round(q.height(), 2)) for q in (a, b, d)}) == 3)
    off = []
    for hand in L.HANDS:
        for text in ("Tea room", "BACK AT FIVE", "Why? (12 % more)"):
            path, wide = L.line_path(text, 80, hand)
            q = path.computeTightBounds()
            off += [abs(q.left()) / 80, abs(q.right() - wide) / 80, abs(-q.top() / 80 - 1) if text.isupper() else 0]
    check("width() is as wide as the paint, and h is the height of a capital", max(off) < .14, f"at most {max(off):.0%} of the height beside it")
    text = "A long text is broken into lines and never runs over the edge of its paper"
    rows = L.lines_of(text, 40, 420, "note")
    h, lines = L.fit(text, 600, 200, 3)
    check("lines_of() and fit() keep inside, and no word is lost", " ".join(rows) == " ".join(lines) == text and max(L.width(q, 40, "note") for q in rows) <= 420 and len(lines) <= 3 and .8 * 600 < max(L.width(q, h) for q in lines) <= 600, f"{len(rows)} lines; {h:.0f} high on {len(lines)} lines")
    same_everywhere("a sign and a note", lambda c: (L.write(c, "Tea room", 320, 150, 90, "accent", align="center"), L.block(c, "Back at five. Knock twice!", 40, 300, 60, 560)))
    seen = np.abs(same_everywhere("a title with its drop side", lambda c: L.title(c, "Tram", 60, 400, 150)) - 200).max(-1) > 6
    x = np.flatnonzero(seen.any(0))
    wide = L.title_width("Tram", 150)
    check("title_width() is as wide as the title, up to its outline", abs(60 - x[0]) < 15 and abs(x[-1] - 60 - wide) < 15, f"painted from {x[0] - 60} to {x[-1] - 60}, said {wide:.0f}")


# ------------------------------------------------------------------ paint
PLACE = '''from toon.gouache import *
SIZE = (400, 300)
LAYERS = [("wall", 1.6), ("lamp", 1.)]
TIMES = []


@painted(size=SIZE)
def wall(c, state):
    TIMES.append("wall")
    flat(c, box(20, 20, 360, 260), "cloth", seed=3)


@painted(size=SIZE, knows={"night": 0})
def lamp(c, state):
    TIMES.append("lamp")
    flat(c, ell(200, 150, 60), "ffdc8c" if state["night"] else "93a4a8", seed=4)
'''


def gouache():
    from night import drawing
    from toon import gouache as G
    quiet = dict(edge=0, clouds=0, brush=0, rim=0, tooth=0)

    def coats(c):
        G.flat(c, "40,60! 300,48! 312,250! 52,262! z", "clay", to="roof", way=90, seed=2)
        G.flat(c, "340,60! 600,70! 590,250! 350,240! z", "wool", seed=3, dry=60, out=0)
        G.drybrush(c, G.box(40, 300, 260, 140), "lamp", 0, .45, 1)
        G.scumble(c, G.box(340, 300, 260, 140), "roof", .5, 3)
        G.stroke(c, "40,560 300,500 600,570", 40, "accent", .4, 5)
        G.line(c, "40,610 600,600", 5, seed=4)
    a = same_everywhere("coats, dry paint, strokes", coats, far=1.2)
    seen = np.abs(a - 200).max(-1) > 6
    check("a coat keeps to its shape", seen[72:240, 64:290].all() and not (seen[:36].any() or seen[274:290].any() or seen[:, :26].any()), f"{seen[72:240, 64:290].mean():.1%} of it painted, {seen[:36].sum() + seen[274:290].sum() + seen[:, :26].sum()} points beside it")
    same_everywhere("sky, cloud, bush, grass, palm", lambda c: (G.sky(c, ["5f7f92", "e59a7c", "ffd68a"], 0, 640, -30, 670, w=90, seed=4), G.cloud(c, 380, 160, 420, 70, seed=5), G.foliage(c, "40,600 30,470 120,380 300,470 290,600 z", seed=2), G.blades(c, 440, 620, 600, 90, seed=3), G.palm(c, 380, 620, 330, 26, 190, 3, 50)), far=2.5)
    same_everywhere("planks, bricks, a surface in perspective", lambda c: (G.boards(c, G.quad(40, 40, 300, 52, 292, 330, 50, 340), "wood", 6, 2), G.flat(c, G.box(340, 40, 260, 290), "clay", seed=9), G.bricks(c, G.box(340, 40, 260, 290), "check", 44, 4, 5), G.flat(c, G.plane(G.quad(40, 380, 600, 420, 600, 560, 40, 610), 28, 9)("3,2! 9,2! 9,9! 3,9! z"), "roof")), far=1.2)
    a = picture(lambda c: (G.flat(c, G.box(-20, -20, 700, 700), "808080", **quiet), G.shade(c, G.box(60, 60, 200, 500), a=.8), G.light(c, G.box(360, 60, 200, 500), a=.8)))
    check("shade() darkens and light() lightens what lies under it", a[300, 160].sum() + 60 < a[300, 310].sum() < a[300, 460].sum() - 60, f"{a[300, 160].sum() // 3}, {a[300, 310].sum() // 3}, {a[300, 460].sum() // 3}")

    def reworked(c):
        G.flat(c, G.box(0, 0, 320, 640), "clay", seed=1)
        G.flat(c, G.box(320, 0, 320, 640), "wall2", seed=2)
        G.rework(c, G.box(200, 100, 240, 440), 20, 34, seed=3)
        G.hole(c, G.box(60, 60, 80, 120))
    b = G.board(reworked, 640, 640, 1)
    check("rework() knits two shapes together, hole() cuts one out", (b[90:150, 80:120, 3] == 0).all() and b[300, 40, 3] == 255 and len(np.unique((b[120:520, 300:340, 0] > 130).sum(1))) > 5)
    C, plain = G.paints(dict(olive="7f7b45")), lambda c, q, colour: G.flat(c, G.box(*q), colour, **quiet)

    def mixed(n, most=9.):
        with G.at_most(most), G.level(n):
            return G.rgb(C("olive")).sum()
    a = [mixed(n) for n in (0, 1, 2)] + [mixed(2, 1.)]
    check("a colour of paints() is mixed for the light: shade, half light, lamp, and at_most() keeps the lamp out", a[0] + 60 < a[1] < a[2] - 60 and a[3] == a[1] and G.now() == 0, str([round(float(q)) for q in a]))
    with G.at_most(1), G.at_most(2), G.level(2):
        a = G.now()
    check("an at_most() inside another one lets no more light in", (a, G.now()) == (1, 0), a)
    same_everywhere("a room in lamplight, a lamp that goes out", lambda c: (G.lamplight(c, "200,560! 260,120 380,120 460,560! z", lambda c: G.flat(c, G.box(0, 0, 640, 640), C("olive"), seed=2), seed=3),
                    G.dim(c, .5, lambda c: G.flat(c, G.box(40, 400, 160, 160), "d2a758", seed=4)), G.dim(c, .7, coats=G.NIGHT, stays=[G.box(420, 40, 160, 160)])))
    a = [picture(lambda c, how=how: G.dim(c, 1, lambda c: plain(c, (60, 60, 200, 200), "d2a758"), **how)) for how in ({}, dict(coats="5a6078"), dict(dark=lambda c: plain(c, (60, 60, 200, 200), "332211")))]
    check("dim() darkens a layer and not what is beside it", all(q[160, 160].sum() + 120 < 0xd2 + 0xa7 + 0x58 and (q[300:] == 200).all() for q in a), str([q[160, 160].tolist() for q in a]))
    a = picture(lambda c: G.dim(c, 1, coats=G.NIGHT, stays=[G.box(60, 60, 200, 200)]))
    check("dim(stays=) leaves the window its light", (a[80:240, 80:240] == 200).all() and a[400, 400].sum() < 300, str(a[400, 400].tolist()))
    b = G.board(lambda c: G.flat(c, G.box(60, 60, 500, 500), "f0dcb4", seed=2, dry=90, clouds=0, brush=0, rim=0), 640, 640, 1)
    a = picture(lambda c: (c.scale(.37, .37), c.drawImage(G._image(b), 0, 0, G.SOFT)), 240, 240, back="f0dcb4")
    check("a board laid down smaller has no dark edge", (b[..., 3] < 250).any() and np.abs(a - [0xf0, 0xdc, 0xb4]).max() < 14, f"farthest from the colour of the paint: {np.abs(a - [0xf0, 0xdc, 0xb4]).max()}")
    with tempfile.TemporaryDirectory() as d:
        home, look = Path(d).resolve(), dict(vars(style.S))
        (home / "places").mkdir()
        f = home / "places" / "shop.py"

        def paint(**state):
            """As in a new program: how often it was painted, and the picture."""
            drawing._modules.pop(f, None)
            m = drawing.open_code(f, home)
            a = picture(lambda c: [getattr(m, n)(c, state) for _ in (0, 1) for n, _ in m.LAYERS], 400, 300)
            return m.TIMES, a
        try:
            f.write_text(PLACE)
            style.S.paint = {**style.S.paint, "cloth": "b4573f"}
            (one, a), (two, b), (night, n), (again, _) = paint(), paint(), paint(night=1), paint(night=1, door=1)
            check("a layer is painted once and kept, once more for a state that it knows", (one, two, night, again) == (["wall", "lamp"], [], ["lamp"], []) and not (a - b).any() and (a - n).any(), f"{one} {two} {night} {again}")
            with G.level(2):
                lit = paint()[0]
            check("and once for every light in which it is asked for", (lit, paint()[0]) == (["wall", "lamp"], []), f"{lit}")
            with G.level(-1):
                paint()
            boards = set((home / "out" / "paint").glob("*.png"))
            lights = {p for p in boards if "_in_the_light" in p.name}
            for p in boards - lights:
                p.unlink()
            check("the plain layer painted anew leaves the boards of the lights alone", (paint()[0], len(lights)) == (["wall", "lamp"], 4) and all(p.exists() for p in lights), sorted(p.name for p in lights))
            style.S.paint = {**style.S.paint, "scarf": "112233"}
            other = paint()[0]
            style.S.paint = {**style.S.paint, "cloth": "5d8683"}
            mine = paint()[0]
            f.write_text(PLACE.replace("seed=4", "seed=5"))
            check("a new colour repaints only who uses it, and a change of the file is seen", other == [] and mine == ["wall", "lamp"] and paint()[0] == ["wall", "lamp"], f"{other} {mine}")
            kept, trial = set((home / "out" / "paint").iterdir()), home / "trial"
            trial.mkdir()
            (trial / "places").symlink_to(home / "places")     # a copy of the film that is made of links, to try something
            style.S.paint = {**style.S.paint, "cloth": "884422"}
            drawing._modules.pop(trial / "places" / "shop.py", None)
            m = drawing.open_code(trial / "places" / "shop.py", trial)
            picture(lambda c: [getattr(m, n)(c, {}) for n, _ in m.LAYERS], 400, 300)
            check("a copy of the film made of links deletes no board of the film", m.TIMES == ["wall", "lamp"] and all(p.exists() for p in kept) and len(kept) >= 4, f"{m.TIMES} {[p.name for p in kept if not p.exists()]}")
            style.S.paint = {**style.S.paint, "cloth": "5d8683"}
            f.write_text(PLACE.replace("seed=4", "seed=6"))
            drawing._modules.pop(f, None)
            m = drawing.open_code(f, home)                     # it is loaded, then somebody changes it, and only then it is painted
            f.write_text(PLACE.replace("seed=4", "seed=7"))
            picture(lambda c: [getattr(m, n)(c, {}) for n, _ in m.LAYERS], 400, 300)
            check("a place that is changed while a program paints it gets no old picture under the new name", (m.TIMES, paint()[0]) == (["wall", "lamp"], ["wall", "lamp"]), f"{m.TIMES}")
        finally:
            vars(style.S).clear()
            vars(style.S).update(look)


def cloth():
    from toon import cloth as C, gouache as G
    way = lambda u, t: (60 + 260 * u, 60 + 480 * t)
    same_everywhere("curtains and a pelmet", lambda c: (C.drape(c, way, 5, "74253a", "341430", "d8674f", 3, tail=12), C.folds(c, G.box(360, 60, 240, 480), "341430", "c85f4c", 5, 2), C.swag(c, 40, 340, 40, 40, 80, "6a2238", "341430", "d8674f", 4, fringe="d9a45a")), far=1.2)
    roll = [(90, 60), (240, 150), (330, 330), (240, 420), (170, 360), (260, 270), (420, 300), (560, 420)]
    hangs = [(480, 40), (540, 120), (470, 220), (530, 330)]
    same_everywhere("a strip of paper that rolls, with writing on it and shade in its folds", lambda c: (C.strip(c, roll, (0, -74), "f2e6c4", "b9a47c", 4, "5a3a3c", 20), C.strip(c, hangs, (90, 0), "f2e6c4", "b9a47c", 7), C.in_folds(c, hangs, (90, 0), 5, 1)), far=1.2)
    seen = [q for _, q in C.runs(roll, (0, -74))]
    a = picture(lambda c: C.strip(c, roll, (0, -74), "ff0000", "0000ff", 4))
    red, blue = ((a[..., k] > 150) & (a[..., 2 - k] < 90) for k in (0, 2))
    check("where a strip turns over one sees its back", seen == [True, False, True] and red.sum() > 2 * blue.sum() > 4000, f"{seen}, face {red.sum()}, back {blue.sum()}")
    q = np.array([(100., 100), (100, 500)])
    a, b = (picture(lambda c, s=s: C.handwriting(c, q, (120, 0), "202020", 3, 40, s)).sum(-1) < 400 for s in (0, 20))
    check("the lines of writing move with the paper", a.any() and (a[120:460] & np.roll(b, 20, 0)[120:460]).sum() > .6 * a[120:460].sum(), f"{a.sum()} points of ink")
    same_everywhere("grain, edges, light on a wall, paint that runs", lambda c: (G.flat(c, G.box(40, 40, 560, 260), "a5713c", seed=1), C.veined(c, G.box(40, 40, 560, 260), "a5713c", 4), C.sides(c, G.quad(40, 40, 600, 40, 600, 300, 40, 300), "tl", 6, "4a2a1f"), C.glow(c, 320, 460, 120, "f0b35c"), C.drips(c, 60, 580, 300, "c8553d")), far=1.2)
    a = np.abs(picture(lambda c: C.sides(c, G.quad(100, 100, 540, 100, 540, 540, 100, 540), "tl", 8, "202020")) - 200).max(-1) > 40
    check("sides() draws the edges it is asked for and no others", a[80:120, 150:500].any(0).mean() > .6 and a[150:500, 80:120].any(1).mean() > .6 and not a[500:, 150:500].any() and not a[150:500, 500:].any())
    a = np.abs(picture(lambda c: C.chalk(c, (60, 60, 580, 580), lambda c: G.flat(c, G.box(100, 100, 440, 440), "ffffff", edge=0, clouds=0, brush=0, rim=0), 5)) - 200).max(-1)
    check("chalk lets the grain of the board through", .05 < (a[140:500, 140:500] < 25).mean() < .7 and (a[140:500, 140:500] > 45).mean() > .1, f"{(a[140:500, 140:500] < 25).mean():.0%} of the board is seen")
    times, last = [], G.box(100, 100, 200, 200)
    draw = lambda c: (times.append(1), G.flat(c, last, "ffffff", edge=0, clouds=0, brush=0, rim=0))
    a = [picture(lambda c, k=k: C.again(c, C.kept("shine", draw), k))[200, 200].sum() for k in (.2, .6, 1.)]
    check("kept() paints once, again() lays it down stronger and weaker", len(times) == 1 and a[0] + 20 < a[1] < a[2] - 20, f"painted {len(times)} times, {a}")
    beam = lambda i: picture(lambda c: (C.rays_in(c, i, 3, (60, 90), [(640, 60), (640, 440)], 7, "ffe9b4", .3), C.dust_in(c, i, 5, (60, 90), [(640, 60), (640, 440)], 60, "ffffff")), back="241f33")
    a, b, d = beam(9), beam(9), beam(10)
    check("dust and streaks in a beam: the same on every print, another drawing on the next one, nothing behind the lamp", not (a - b).any() and (a - d).any() and (a[:, 100:] - [0x24, 0x1f, 0x33]).max() > 40 and not (a[300:, :60] - [0x24, 0x1f, 0x33]).any())


# ------------------------------------------------------------------ things
def _things():
    import re

    from night import drawing
    from toon import brush as B
    from toon.toon import crate
    same_everywhere("a crate out of all strokes", lambda c: (c.translate(320, 400), crate(c)))
    same_everywhere("handwriting that nobody can read", lambda c: B.scribble(c, 40, 100, 600, 130, 12, 3), least=.003)
    a = picture(lambda c: B.edge(c, B.box(120, 120, 400, 400), 14, 1, gaps=0, loose=0)).sum(-1) < 300
    thick = [np.median(q.sum(1 - k)[250:390]) for q, k in ((a[:, 90:160], 0), (a[:, 490:560], 0), (a[90:160], 1), (a[490:560], 1))]
    check("a contour is thin towards the light (upper left) and thick away from it", max(thick[0], thick[2]) + 2 < min(thick[1], thick[3]), "left {:.0f}, right {:.0f}, above {:.0f}, below {:.0f}".format(*thick))
    a = picture(lambda c: (p := B.coat(c, B.ell(320, 320, 150, 150), "clay", 2), B.dark(c, p, "clay", B.box(300, 0, 600, 640)), B.grain(c, p, "clay", 3), B.lit(c, p, "clay", B.box(0, 0, 640, 200))))
    y, x = np.mgrid[:640, :640]
    out = np.hypot(x - 320, y - 320) > 153
    check("paint, shadow, light and grain stay on their thing", not (np.abs(a - 200).max(-1) > 6)[out].any() and a[280:360, 360:450].mean() + 8 < a[280:360, 190:280].mean())
    code = re.search(r"    # things/crate\.py\n(.*?)\n\n", B.__doc__, re.S)[1].replace("\n    ", "\n").strip()
    n, words = drawing.Canvas(), {}
    exec(code, words)
    words["draw"](n, {})
    box = drawing.extent(n.ops)
    check("the example at the top runs, and the film machine knows where it is held and how large it is", np.allclose(n.places["grip"], (0, -70)) and abs(box.left() + 60) < 2 and abs(box.bottom() - 4) < 8, f"{box.width():.0f} x {box.height():.0f}")


# ------------------------------------------------------------------ figures
def _figure():
    from toon import figure as F
    from toon.sheet import place
    R = rig.load()
    r = R["stand"]
    f, calm = F.Figure(r), ["wrist.L", "wrist.R", "foot.L", "foot.R"]
    check("the pushed pose leaves hands and feet where the stage put them", all(np.allclose(f.P[n], r.P[n]) for n in calm) and not np.allclose(f.P["lowerarm01.L"], r.P["lowerarm01.L"]))
    a = F.Limb(f, f.P["upperarm01.L"], f.P["lowerarm01.L"])
    p, q = a.pt(.5, 12, 1), a.pt(.5, 12, -1)
    check("a place beside a limb", np.allclose((p + q) / 2, (a.a + a.b) / 2) and abs(np.hypot(*(p - q)) - 24 * a.k(.5)) < .01 and abs((p - q) @ a.way) < .01)
    line, box = F.run((0, 0), (200, 0)), np.array([(80, -20), (120, -20), (120, 20), (80, 20.)])
    ends = [[round(float(x)) for x in (s[0, 0], s[-1, 0])] for s, *_ in F.cut(line, under=[box]) + F.cut(line, into=[box], reach=15)]
    check("a line stops where something nearer lies before it, and runs on a little into what it has grown together with", len(ends) == 4 and np.abs(np.array(ends) - [(0, 80), (120, 200), (0, 95), (105, 200)]).max() <= 3, ends)
    names = {n: [m for m, _ in F.plain(q)] for n, q in R.items()}
    check("every pose has all its parts", all(sorted(v) == ["armL", "armR", "body", "head", "legL", "legR"] for v in names.values()))
    order = {n: v.index("armR") - v.index("head") for n, v in names.items()}
    far = [n for n, v in names.items() if min(v.index("armL"), v.index("armR")) < v.index("body")]
    check("a hand at the face lies over the head, an arm that swings behind lies under the body", order["megaphone"] > 0 > order["arms down"] and "walk 36" in far and "arms down" not in far, f"behind: {', '.join(far)}")

    def person(name, **how):
        def draw(c):
            place(c, R[name], 320, 320)
            for _, d in F.plain(R[name], **how):
                d(c)
        return draw
    a = same_everywhere("a plain person", person("stand"), w=320, h=320)
    b = picture(person("stand", seed=1), 320, 320)
    check("another seed is another hand with the same person", 0 < np.abs(a - b).mean() < 4, f"mean difference {np.abs(a - b).mean():.2f}")
    stool = [dict(colour="wood", faces=[([60, 140, 200, 140, 200, 260, 60, 260], -.4), ([200, 140, 260, 100, 260, 220, 200, 260], -.8), ([60, 140, 200, 140, 260, 100, 120, 100], 1.)])]
    same_everywhere("a stool of a chart", lambda c: F.furniture(c, stool), w=320, h=320)
    up = {n: F.neck(R[n]) for n in ("stand", "sits leaning")}
    check("neck() says where the head belongs and how it leans", abs(up["stand"]["tilt"]) < 12 and up["sits leaning"]["tilt"] - up["stand"]["tilt"] > 8 and abs(up["stand"]["k"] / r.k - 1) < .15, ", ".join(f"{n}: {v['tilt']:.0f} degrees" for n, v in up.items()))


def collar():
    """figure.crosses(): no rib of a thick collar lies on a sleeve that is raised before the neck, and a hanging arm looks as before."""
    import copy

    from toon import figure as F
    from toon.sheet import place
    R, clouds = rig.load(), style.S.wash
    style.S.wash = 0

    def raised(x, up):
        """Somebody who stands and holds one elbow towards us before the neck, so many units higher than its root."""
        r = copy.deepcopy(R["stand"])
        s = 1 if x == "L" else -1
        to = {n: r.P["neck01"] + r.unit * (np.array(xy) @ r.C[:2] + 70. * r.C[2]) for n, xy in ((f"lowerarm01.{x}", (6. * s, -up)), (f"wrist.{x}", (-75. * s, -up - 20.)))}
        go = to[f"wrist.{x}"] - r.P[f"wrist.{x}"]
        r.P.update({n: p + go for n, p in r.P.items() if n.startswith("finger") and n.endswith("." + x)}, **to)
        return r

    def red(r, ask):
        """The person with a red collar, painted without a head. ask(limb, collar): may the sleeve stay whole? -> the picture, the shapes of both upper arms, what crosses() says"""
        f = F.Figure(r, 0)
        ring = np.vstack([f.ring(-3., 20.), f.ring(10., 17.)[::-1]])
        arms = {x: F.Limb(f, f.P[f"upperarm01.{x}"], f.P[f"lowerarm01.{x}"]) for x in "LR"}

        def draw(c):
            place(c, r, 320, 320)
            for n, d in F.plain(r):
                c.save()
                if n[:3] == "arm" and not ask(arms[n[3]], ring):
                    c.clipPath(F.poly(ring), sk.ClipOp.kDifference, True)
                n == "head" or d(c)
                c.restore()
                if n == "body":
                    c.drawPath(F.poly(ring), sk.Paint(Color=0xffff0000))
        return picture(draw), {x: F.hull(F.disc(a.a, 10, a.ka), F.disc(a.b, 10, a.kb)) for x, a in arms.items()}, {x: F.crosses(a, ring) for x, a in arms.items()}

    def on_sleeve(r, x, ask):
        """How many points of the collar shine through the upper arm."""
        a, sleeves, says = red(r, ask)
        inside = picture(lambda c: (place(c, r, 320, 320), c.drawPath(F.poly(sleeves[x]), sk.Paint(Color=0xff00ff00))))[..., 1] > 250
        return int(((a[..., 0] > 240) & (a[..., 1] < 20) & inside).sum()), says
    cut_always, rule = (lambda a, q: False), F.crosses
    for x, up in (("L", 0.), ("R", 0.), ("R", 12.)):
        (fault, _), (none, says) = on_sleeve(raised(x, up), x, cut_always), on_sleeve(raised(x, up), x, rule)
        check(f"an arm raised before the neck ({x}, elbow {up:.0f} up): no rib of the collar on the sleeve", fault > 30 and none == 0 and says == {x: True, "LR".replace(x, ""): False}, f"{fault} points without the question, {none} with it")
    down = [n for n in ("stand", "arms down", "walk 36", "points") if n in R]
    same = {n: np.array_equal(red(R[n], cut_always)[0], red(R[n], rule)[0]) for n in down}
    check("where the arms hang, nothing changes by a single point", len(down) > 2 and all(same.values()), same)
    style.S.wash = clouds


def piece():
    """one_piece.py: a whole person is called whole, and every planted fault is found."""
    import copy

    from night import by
    from toon import figure as F
    from toon import one_piece as O
    R, clouds = rig.load(), style.S.wash
    r, style.S.wash = R["stand"], 0                            # even paint, as one_piece.py itself wants it
    k, spine, side = r.k, r.see(r.P["spine03"]), r.see(r.P["spine01"])
    odd = {n: b for n, b in ((n, O.ask(F.plain(q), q)[0]) for n, q in R.items()) if b}
    check("a whole person is called whole in every pose", not odd, str(odd or ""))

    def lower(c, draw):
        c.save(), c.translate(0, 110 * k), draw(c), c.restore()      # farther than the shirt hangs over the trousers

    def holed(c, draw):
        c.save(), c.clipPath(brush.path(brush.ell(*spine, 12 * k)), sk.ClipOp.kDifference, True), draw(c), c.restore()

    def in_the_air(c, draw):
        draw(c), brush.ink(c, [(side[0] - 90 * k, side[1] - 120 * k), (side[0] - 60 * k, side[1] - 110 * k)], 3 * k)

    def painted_over(c, draw):                                 # a coat that has swallowed a piece of the outline
        draw(c), brush.wash(c, brush.box(spine[0] - 60 * k, spine[1] - 15 * k, 120 * k, 30 * k), "wool")
    for what, name, change in (("torn", "leg", lower), ("hole", "body", holed), ("stray", "body", in_the_air), ("open", "body", painted_over)):
        parts = [(n, (lambda c, d=d: change(c, d)) if n.startswith(name) else d) for n, d in F.plain(r)]
        parts = [p for p in parts if what == "torn" or not p[0].startswith("arm")]      # the arms would hide it
        bad = O.ask(parts, r)[0]
        check(f"a planted fault is found: {what}", what in bad, str(bad))
    style.S.wash = clouds
    lost = {n: c for n, c in ((n, O.crossing(q, F.neck(q))) for n, q in R.items()) if c}
    q = copy.copy(r)
    way = r.P["head"] + [0, 0, r.m(25)] - r.P["wrist.R"]       # the hand goes into the middle of the drawn head
    q.P = {n: p + way if n.endswith(".R") and n.startswith(("wrist", "finger")) else p for n, p in r.P.items()}
    bad = O.crossing(q)
    check("no arm of the poses runs through the drawn head, and one that does is named", not lost and {"right forearm in the head", "right hand in the head"} <= set(bad) and not any("left" in k for k in bad), f"{lost or ''} {bad}")
    kept = by.Somebody, by.unpack                              # a take without a film: the bones themselves instead of their numbers
    by.Somebody, by.unpack = lambda who: type("", (), {"neck": staticmethod(F.neck)}), lambda d, me: d["it"]
    try:
        said = O.arms({"rows": [4, 6, 8, 10], "drawings": [{"rig": {"who": "x", "it": p}} for p in (r, q, r, q)]})
    finally:
        by.Somebody, by.unpack = kept
    check("chart.py can say it, one sentence for an arm", len(said) == 1 and said[0].startswith("picture 10: right ") and " on 6 too" in said[0], str(said))


def order():
    """An arm behind the head must not be painted over it. Only the names of the parts count, nothing is painted."""
    import copy

    from toon import one_piece

    def pose(far):
        """The left forearm goes across the picture of the head, so many units behind its middle (far > 0) or before it."""
        r = copy.deepcopy(rig.load("stand"))
        to = {n: r.P["head"] + r.unit * (np.array(xy) @ r.C[:2] - far * r.C[2]) for n, xy in (("lowerarm01", (75., 5.)), ("wrist", (-10., -25.)))}
        go = to["wrist"] - r.P["wrist.L"]
        for n in [n for n in r.P if n.startswith("finger") and n.endswith(".L")]:
            r.P[n] = r.P[n] + go
        for n, p in to.items():
            r.P[n + ".L"] = p
        return r
    over, under = (lambda *n: [(q, None) for q in n]), []
    behind, before, stands = pose(90.), pose(-90.), rig.load("stand")
    said = one_piece.order(over("legL", "body", "head", "armL"), behind)
    check("an arm behind the head, painted over it, is named", list(said) == ["left arm behind the head, painted over it"] and said.popitem()[1] > 30, said)
    halves = one_piece.order(over("armL", "head", "armL"), behind)
    check("also when only its forearm is painted over the head", len(halves) == 1, halves)
    right = [one_piece.order(over("armL", "body", "head"), behind), one_piece.order(over("body", "head", "armL"), before), one_piece.order(over("body", "armL", "head", "armR"), stands)]
    check("the right orders are silent", not any(right), right)
    check("a person whose arms hang is not even built for the question", one_piece.order(lambda: under.append(1) or [], stands) == {} and not under and one_piece.order(lambda: under.append(1) or over("head", "armL"), behind) != {} and under == [1])


def handcheck():
    """handcheck.py: a quiet take has no finding, and every planted fault is found, on its picture and on its hand. Only numbers, nothing is painted."""
    import copy
    import gzip
    import json
    from types import SimpleNamespace

    from night import by
    from toon import handcheck as H
    base = rig.load("arms up")                                 # the left palm looks at us, its fingers point up
    hand, elbow = [b for b in base.P if b.endswith(".L") and b.startswith(("wrist", "finger", "metacarpal"))], ["lowerarm01.L", "lowerarm02.L"]
    joints = {f"{side} {j}": f"{b}.{s}" for b, j in (("upperarm01", "shoulder"), ("lowerarm01", "elbow"), ("wrist", "wrist"), ("upperleg01", "hip")) for s, side in (("R", "right"), ("L", "left"))}
    place = lambda right, up, near: np.array([right, -up, near], float) @ base.C      # metres of the picture -> of the room

    def moved(bones, right=0., up=0., near=0., r=base):
        r = copy.deepcopy(r)
        for b in bones:
            r.P[b] = r.P[b] + place(right, up, near)
        return r

    def turned(bones, about, axis, degrees):
        r, M = copy.deepcopy(base), cv2.Rodrigues(np.asarray(axis, float) / np.linalg.norm(axis) * np.radians(degrees))[0]
        for b in bones:
            r.P[b], r.G[b] = base.P[about] + M @ (r.P[b] - base.P[about]), M @ r.G[b]
        return r

    def take(rigs, face=None):
        body = SimpleNamespace(H=rigs[0].H, J=rigs[0].J, T=rigs[0].T)
        rows = [dict(rig=by.pack("ann", {}, r.G, r.P, r.cam, body), joints={n: r.see(r.P[b]).tolist() for n, b in joints.items()}, face=face or {}) for r in rigs]
        return dict(length=2 * len(rigs), people={"ann": dict(head=100 * base.k, rows=[2 * i for i in range(len(rigs))], drawings=rows)})

    found = lambda rigs, **more: [(kind, s, a, z) for kind, _, s, a, z, *_ in H.check("", "", take(rigs, **more))]
    once = lambda r: [base] * 5 + [r] + [base] * 6            # one drawing of twelve, on twos: picture 10

    def planted(name, rigs, want, **more):
        got = found(rigs, **more)
        check(f"{name} is found where it was planted", want in got and all(s == want[1] for _, s, *_ in got), got)

    check("a quiet take has no finding", found([base] * 12) == [], found([base] * 12))
    along, across = base.P["finger3-1.L"] - base.P["wrist.L"], base.P["finger2-1.L"] - base.P["finger5-1.L"]
    over = turned(hand, "wrist.L", along, 180)
    planted("a palm that turns over and back", once(over), ("turns over", "L", 10, 10))
    planted("a hand that rolls round and back", once(turned(hand, "wrist.L", along, 80)), ("rolls", "L", 10, 10))
    planted("a hand that goes from palm to back without a drawing from the edge", [base] * 6 + [over] * 6, ("no edge", "L", 10, 12))
    away = once(moved(hand, right=.3))
    planted("a hand that is somewhere else for one drawing", away, ("leaps", "L", 10, 10))
    planted("a wrist bent too far", [base] * 4 + [turned(hand, "wrist.L", across, 100)] * 4 + [base] * 4, ("folded", "L", 8, 14))
    fore = base.P["wrist.L"] - base.P["lowerarm01.L"]
    planted("a forearm that points at us", [base] * 4 + [turned(hand + elbow, "lowerarm01.L", np.cross(fore, place(0, 0, 1)), 90)] * 4 + [base] * 4, ("at the camera", "L", 8, 14))
    planted("an elbow that leaps while the hand is quiet", once(moved(elbow, right=.1)), ("elbow jumps", "L", 10, 10))
    nose = base.P["head"] + place(0, 0, .14)
    points = {"nose tip": base.see(nose).tolist(), "mouth": base.see(nose + place(0, -.05, 0)).tolist()}
    go = base.C @ (nose + place(0, 0, .1) - base.P["finger3-2.L"])
    planted("a hand that covers the nose", [moved(hand, go[0], -go[1], go[2])] * 12, ("on the face", "L", 0, 22), face={"points": points})
    planted("a head tilted too far", [base] * 12, ("head", "", 0, 22), face={"up": 70})

    def crossed(left):
        """Both forearms cross before the chest. left: so many metres the left one is nearer to us."""
        r = copy.deepcopy(base)
        for s, way in (("L", 1), ("R", -1)):
            near = .3 + (left / 2 if s == "L" else -left / 2)
            e, w = (base.P["spine02"] + place(way * x, y, near) for x, y in ((.2, -.15), (-.12, 0.)))
            go = w - r.P["wrist." + s]
            for b in [b for b in r.P if b.endswith("." + s) and b.startswith(("wrist", "finger", "metacarpal"))]:
                r.P[b] = r.P[b] + go
            r.P["lowerarm01." + s], r.P["lowerarm02." + s] = e, (e + w) / 2
        return r
    got = found([crossed(.02)] * 5 + [crossed(-.02)] + [crossed(.02)] * 6)
    check("two crossed arms that change places for one drawing are found", ("changes places", "", 10, 10) in got, got)
    check("and crossed arms that keep their places are not", not any(k == "changes places" for k, *_ in found([crossed(.02)] * 12)))
    got = found([moved(hand, right=.15 * (-1) ** i) for i in range(12)])
    check("a hand that scribbles does not leap", not any(k == "leaps" for k, *_ in got), got)
    kinds = {}
    for n in ("point", "relaxed"):                             # one finger, and an open hand, from four sides and with the picture upright, lying and upside down
        r = rig.load(file=HERE / "bench-hands.json.gz")[n]
        for side in range(0, 360, 90):
            for roll in range(0, 360, 90):
                q, a = r.around(side), np.radians(roll)
                q.C = np.array([[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ q.C
                kinds.setdefault(n, set()).update(k for k, *_ in found([q] * 3))
    check("a finger that points with the thumb underneath, and one raised finger seen from the back, are named; an open hand is neither", {"thumb below", "from the back"} <= kinds["point"] and not {"thumb below", "from the back"} & kinds["relaxed"], kinds)
    with tempfile.TemporaryDirectory() as d:
        for f in ("takes", "charts"):
            os.mkdir(os.path.join(d, f))
        q = take(away)
        q["people"]["bob"] = dict(rows=[0], drawings=[{}])     # somebody of the stage in ink: no bones
        with gzip.open(os.path.join(d, "takes", "waves.json.gz"), "wt") as f:
            json.dump(q, f)
        run = lambda *more: subprocess.run([sys.executable, "-B", str(HERE / "handcheck.py"), d, *more], capture_output=True, text=True)
        a, b, c = run(), run("waves", "--numbers", "--from", "10", "--to", "10"), run("nobody")
        check("the program names picture, hand and whoever it cannot judge", a.returncode == 0 and "waves 10 (2 pictures) ann, left hand: the hand is 30 cm away" in a.stdout and "SKIPPED: 1 people" in a.stdout, a.stdout + a.stderr)
        check("--numbers says in words what a hand does", b.returncode == 0 and b.stdout.count("\n") == 3 and "left hand  palm" in b.stdout, b.stdout + b.stderr)
        check("a take that is not there is no clean bill", c.returncode == 2, c.stdout + c.stderr)


def page():
    """The person in Toon.md, people/tom.py: what stands there can be drawn."""
    from toon.sheet import place
    text = (HERE / "Toon.md").read_text(encoding="utf-8").split("```python\n# people/tom.py\n", 1)[1].split("```", 1)[0]
    own, r = {}, rig.load("points")
    exec(text, own)
    names = [n for n, _ in own["parts"](r, 3)]
    check("the person of Toon.md has all it promises", {"legL", "legR", "body", "armL", "armR", "head"} == set(names) and {"at", "turn", "nod", "tilt", "k"} <= set(own["neck"](r)) and len(own["grip"](r, "R")) == 3 and own["FINGERS"] == 3, " ".join(names))
    late = {q: [n for n in ("armL", "armR") if order.index(n) > order.index("head")] for q, r_ in rig.load().items() for order in [[n for n, _ in own["parts"](r_, 3)]]}
    check("the head lies over a near sleeve, and under a hand that touches the face", late["points"] == [] and any(late.values()) and not all(late.values()), late)
    same_everywhere("the person of Toon.md", lambda c: (place(c, r, 320, 320), [d(c) for _, d in own["parts"](r, 3)]), w=320, h=320)


PARTS = {"pen": pen, "queue": queue, "rig": _rig, "sheet": sheet, "poses": poses, "letters": letters, "gouache": gouache, "cloth": cloth, "brush": _things, "figure": _figure, "collar": collar, "piece": piece, "order": order, "handcheck": handcheck, "page": page}


def main(names):
    odd = [n for n in names if n not in PARTS]
    if odd:
        print(f"there is no part {', '.join(odd)}. There are: {', '.join(PARTS)}")
        return 2
    t = time.time()
    for n in names or PARTS:
        t0 = time.time()
        PARTS[n]()
        print(f"       {n}: {time.time() - t0:.1f} s")
    print(f"{'ALL GOOD' if not BAD else 'WRONG: ' + '; '.join(BAD)}   {time.time() - t:.0f} s")
    return bool(BAD)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
