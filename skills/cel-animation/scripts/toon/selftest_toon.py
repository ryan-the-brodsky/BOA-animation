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
            style.S.paint = {**style.S.paint, "scarf": "112233"}
            other = paint()[0]
            style.S.paint = {**style.S.paint, "cloth": "5d8683"}
            mine = paint()[0]
            f.write_text(PLACE.replace("seed=4", "seed=5"))
            check("a new colour repaints only who uses it, and a change of the file is seen", other == [] and mine == ["wall", "lamp"] and paint()[0] == ["wall", "lamp"], f"{other} {mine}")
        finally:
            vars(style.S).clear()
            vars(style.S).update(look)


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


PARTS = {"pen": pen, "queue": queue, "rig": _rig, "sheet": sheet, "poses": poses, "letters": letters, "gouache": gouache, "brush": _things, "figure": _figure}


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
