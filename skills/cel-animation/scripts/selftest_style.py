#!/usr/bin/env python3
"""Do the programs in scripts/stylekit measure what they say? A made-up style: 44 small pictures and three small films whose numbers are known, because this program draws them.
Then planted faults, and every one must be named: a thick pen, a figure that never rests, a low nose, a swollen neck, an arm with a step, a picture inside a kit, a critic without quota. About a minute."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import collections
import contextlib
import io
import json
import math
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "stylekit")]
sys.dont_write_bytecode = True
import blind
import bodyshare
import heads
import outlines
import stills
import stylekit
import votes

bad = []


def say(ok, what, got=""):
    print(f"  {'ok  ' if ok else 'BAD '} {what}" + ("" if ok else f": {str(got)[-900:]}"), flush=True)
    if not ok:
        bad.append(what)


def run(program, *words):
    """(exit code, what it printed), in this process: starting Python forty times would take longer than the tests."""
    with contextlib.redirect_stdout(io.StringIO()) as out:
        try:
            code = program.main([str(w) for w in words])
        except SystemExit as e:
            code = e.code
    return code, out.getvalue()


# ---------------------------------------------------------------- a head that speaks
def mouths(d):
    """(pictures whose mouth was read as it was drawn, all pictures)"""
    import collections
    import csv
    import subprocess
    import skia as sk
    order, high = "S H O H S O H S S H O O H S H O S H O H S O H S".split(), dict(S=0, H=26, O=54)      # thousandths of the head
    paint = lambda c, line=0: sk.Paint(AntiAlias=True, Color=sk.Color(*c), Style=sk.Paint.kStroke_Style if line else sk.Paint.kFill_Style, StrokeWidth=line)

    def frame(kind, dx, dy, lean):
        s = sk.Surface(960, 540)
        c = s.getCanvas()
        c.clear(sk.Color(96, 110, 128))
        for i in range(6):
            c.drawRect(sk.Rect.MakeXYWH(40 + 160 * i, 30, 90, 400), paint((80 + 9 * i, 90, 110)))
        c.translate(480 + dx, 280 + dy)
        c.rotate(lean)
        c.drawRect(sk.Rect.MakeXYWH(-120, 150, 240, 140), paint((60, 70, 120)))
        c.drawOval(sk.Rect.MakeXYWH(-95, -150, 190, 300), paint((240, 214, 190)))
        c.drawOval(sk.Rect.MakeXYWH(-95, -150, 190, 300), paint((60, 34, 34), 3))
        hair = sk.Path()
        hair.addArc(sk.Rect.MakeXYWH(-100, -154, 200, 220), 180, 180)
        hair.close()
        c.drawPath(hair, paint((70, 45, 40)))
        for x in (-38, 38):
            c.drawOval(sk.Rect.MakeXYWH(x - 17, -14, 34, 18), paint((250, 250, 250)))
            c.drawCircle(x + 2, -5, 8, paint((40, 60, 80)))
            c.drawLine(x - 20, -34, x + 18, -38, paint((60, 34, 34), 5))
        o = high[kind] * .3
        if o:
            m = sk.Path()
            m.moveTo(-23, 86)
            m.quadTo(0, 83, 23, 86)
            m.quadTo(0, 86 + 2 * o, -23, 86)
            m.close()
            c.drawPath(m, paint((110, 40, 44)))
            c.drawPath(m, paint((60, 30, 34), 2.4))
        else:
            c.drawLine(-23, 86, 23, 86, paint((60, 30, 34), 2.6))
        return s.toarray(colorType=sk.kBGRA_8888_ColorType)[..., :3].copy()
    truth = [k for k in order for _ in range(3)]
    v = cv2.VideoWriter(str(d / "mouth.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 24., (960, 540))
    for n, k in enumerate(truth):
        t, on = n / 72, n > 30
        v.write(frame(k, 14 * math.sin(3 * t) * on, 5 * math.sin(2 * t) * on, 2.5 * math.sin(2.2 * t) * on))
    v.release()
    subprocess.run([sys.executable, "-B", str(HERE / "stylekit" / "mouth.py"), str(d / "mouth.mp4"), "0", str(len(truth) - 1), "440,350,80,54", "300", "--name", "try", "--json", str(d / "m.json"), "--sheets", str(d / "sheet"), "--table", str(d / "m.csv")], capture_output=True)
    rows, by = list(csv.reader(open(d / "m.csv")))[1:] if (d / "m.csv").exists() else [], collections.defaultdict(collections.Counter)
    for r in rows:
        by[r[1]].update(truth[int(r[0])])
    return sum(c.most_common(1)[0][1] for c in by.values()), len(rows)


# ---------------------------------------------------------------- a made-up style
def drawing(rng, pen=3.0, soft=.8):
    """A picture 1080 lines high: a ground in one hue, a figure of flat paint with one shadow tone, lines round everything."""
    h = 40 + rng.uniform(-4, 4)
    a = np.full((1080, 1920, 3), (150 + h, 170, 190 - h), np.uint8)
    for _ in range(9):
        x, y = rng.integers(60, 1700), rng.integers(60, 800)
        w, t = rng.integers(120, 380), rng.integers(120, 260)
        c = np.array((110 + h, 140, 170), float) * rng.uniform(.6, 1.2)
        cv2.rectangle(a, (x, y), (x + w, y + t), c.clip(0, 255).tolist(), -1)
        cv2.rectangle(a, (x, y + t * 2 // 3), (x + w, y + t), (c * .7).clip(0, 255).tolist(), -1)
        cv2.rectangle(a, (x, y), (x + w, y + t), (30, 25, 40), int(round(pen)), cv2.LINE_AA)
    return cv2.GaussianBlur(a, (0, 0), soft)


def movie(path, shots, fps=24., like=False):
    """shots: for each one the pictures in which the figure is drawn anew. -> the share of the time in which a body moves, as bodyshare.py defines it"""
    v, on, n = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (640, 360)), 0, 0
    for i, (length, at) in enumerate(shots):
        x = 200 + 60 * (i % 3)
        g = np.full((360, 640, 3), ((90, 120, 150), (150, 110, 80), (70, 140, 100))[i % 3], np.uint8)
        if like:                                               # a room by the hand that drew the stills
            g = cv2.resize(drawing(np.random.default_rng(60 + i % 3)), (640, 360), interpolation=cv2.INTER_AREA)
        for k in range(0 if like else 12):
            cv2.circle(g, (int(53 * k + 20 * i) % 640, 40 + (k * 67) % 290), 14, (60 + 9 * k, 90, 130), -1)
        for p in range(length):
            d = abs((sum(1 for q in at if q <= p) * 9 + 50) % 100 - 50)          # to and fro. A figure that jumps back at once is a cut, and is read as one
            im = g.copy()
            cv2.ellipse(im, (x + d, 260), (62, 118), 0, 0, 360, (40, 40, 170), -1, cv2.LINE_AA)
            cv2.circle(im, (x + d + d // 3, 105), 44, (170, 200, 235), -1, cv2.LINE_AA)
            cv2.line(im, (x + d, 200), (x + d + 95, 170 - d), (40, 40, 170), 22, cv2.LINE_AA)
            v.write(im)
        on, n = on + int(bodyshare.moves(at, length)[1].sum()), n + length
    v.release()
    return on / n


def head(rng, low=0.):
    """A made-up face in three-quarter view, in head units."""
    j = lambda s: rng.normal(0, s)
    return dict(top=(.3, 0.), chin=(.08 + j(.01), 1.), en1=(.12, .55), en2=(.34 + j(.01), .545), en3=(.23, .52), en4=(.23, .575), ef1=(0., .55), ef2=(-.14 + j(.01), .545), ef3=(-.07, .52), ef4=(-.07, .575),
                nt=(-.04, .70 + low + j(.008)), nb=(0, .735 + low + j(.008)), m1=(-.05, .83), m2=(.12, .83), m3=(.03, .835 + j(.01)))


def read_heads(kit, rng, names):
    """Draws the faces, lays the grid over them and reads it as a person would: with a hand that is two pixels off."""
    lines, twice = [], []
    for i, name in enumerate(names):
        P, k, r = head(rng, .09 if name == "mine-low" else 0.), 700 * (1 + rng.uniform(-.2, .2)), math.radians(rng.uniform(-9, 9))
        c, s = math.cos(r) * k, math.sin(r) * k
        px = {n: (450 + c * u - s * v, 100 + s * u + c * v) for n, (u, v) in P.items()}
        im = np.full((1100, 1000, 3), 200, np.uint8)
        for x, y in px.values():
            cv2.circle(im, (int(x), int(y)), 4, (0, 0, 200), -1)
        f = kit / "bench" / f"{name}.png"
        cv2.imwrite(str(f), im)
        mid, g = (lambda a: np.mean([px[a + q] for q in "12"], 0)), (lambda p: ",".join(f"{v:.1f}" for v in p))
        run(heads, "grid", kit, f, kit / "bench" / f"{name}-grid.jpg", "--view", "34", "--kind", "m", "--eyes", g([*mid("en"), *mid("ef")]), "--chin", g(px["chin"]), "--top", g(px["top"]), *(["--own"] if name.startswith("mine") else []))
        M, a = heads.book(str(kit))[1][name], heads.WIN["34"][0]
        word = lambda F, off: f"{name}: " + "; ".join("{} {:.0f},{:.0f}".format(n, *[(q - o) * heads.K - .5 + rng.normal(0, off) for q, o in zip(F.un(p)[0], a)]) for n, p in px.items())
        lines.append(word(heads.Frame(**M["frame"]), 0) + "; - ear under hair")
        if i < 3:
            run(heads, "grid", kit, f, kit / "bench" / f"{name}-again.jpg", "--again", "1")
            twice.append(word(heads.shake(heads.frame_of(M), name, 1), 2))
    (kit / "bench" / "r1.txt").write_text("\n".join(lines), encoding="utf-8")
    run(heads, "store", kit, kit / "bench" / "r1.txt")
    (kit / "bench" / "r2.txt").write_text("\n".join(twice), encoding="utf-8")
    run(heads, "store", kit, kit / "bench" / "r2.txt", "--again", "1")


def neck(rng, hump=0, vase=0):
    """hump: it swells out below the head. vase: it leaves the head too wide and comes in again; width, foot and corner stay as they are."""
    j = lambda: float(rng.normal(0, 1.5))
    return dict(view="34", chin=[230, 385], eyes=[[185, 232], [292, 232]], near=[[331 + j() + vase, 362], [332 + j() + hump, 392], [334 + j() + hump * .6, 420], [346 + j(), 444], [398, 466], [452, 486]], far=[[233 + j(), 392], [237 + j(), 418], [238 + j(), 438], [222, 456], [168, 474]])


def arm(rng, step=0.):
    """A bent arm, built from its bones: shoulder, elbow, wrist, and a width at each place."""
    E, S, L = 100., np.array([300., 200.]), np.array([360., 400.])
    W = L + 190 * np.array([math.cos(.35), math.sin(.35)])
    wide = np.array([.72, .66, .58, .50, .33]) * E * rng.normal(1, .03)
    n = lambda a, b: np.array([(a - b)[1], (b - a)[0]]) / np.hypot(*(b - a))
    n1, n2 = -n(S, L), -n(L, W)
    out = lambda s: [(S + s * n1 * wide[0] / 2), (S + (L - S) * .55 + s * n1 * wide[1] / 2), (L + s * (n1 + n2) / (1 + n1 @ n2) * wide[2] / 2), (L + (W - L) * .5 + s * n2 * (wide[3] / 2 + (step * E if s < 0 else 0))), (W + s * n2 * wide[4] / 2)]
    A, B = out(-1), out(1)
    if step:                                                   # the width jumps within a tenth of the arm
        B.insert(3, L + (W - L) * .44 + n2 * wide[3] / 2)
        B[4] = L + (W - L) * .5 + n2 * (wide[3] / 2 - step * E)
    d = lambda P: [[round(float(x), 1), round(float(y), 1)] for x, y in P]
    return dict(kind="bare", E=E, shoulder=S.tolist(), elbow=L.tolist(), wrist=W.tolist(), outer=d(A), inner=d(B), seen=[.1, 1.95])


CRITIC = '''import json, re, sys
import cv2
from pathlib import Path
import numpy as np
page, output, mode, log = sys.argv[1:5]; at = Path(log); at.write_text((at.read_text() if at.exists() else "") + mode[0])
if mode == "empty" or mode == "short" and at.read_text().count("s") > 31:
    sys.stderr.write("You have hit your usage limit. Try again in 3 hours."); sys.exit(1)
F = sorted(Path(page).parent.glob("*.jpg"), key=lambda f: int(f.stem)); I = [cv2.imread(str(f)) for f in F]; white = [float((i.min(2) > 235).mean()) for i in I]
def eye(i):                                                    # how dark, which hue, how straight
    g = cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(int); e = np.abs(np.diff(g, axis=1)) > 40; return [(g < 70).mean() * 100, float(np.median(cv2.cvtColor(i, cv2.COLOR_BGR2HSV)[..., 0])), (e[3:] & e[:-3]).sum() / max(1, e.sum()) * 100]
E = np.array([eye(i) for i in I], float); odd = np.abs(E - np.median(E, 0)) / (.6, 5., 1.5); white = [w + .025 * float(np.clip(o - 2.5, 0, 6).max()) for w, o in zip(white, odd)]
if mode == "guess": white = list(np.random.default_rng(len(at.read_text())).uniform(0, .2, len(F)))
text = Path(page).read_text(encoding="utf-8"); order = sorted(range(1, len(F) + 1), key=lambda i: white[i - 1])
if "Rank all" in text: a = dict(quality_order=order, style_order=order, pictures=[dict(n=i, quality=80 - 300 * white[i - 1] + i % 3, style=80 - 300 * white[i - 1], fault="white patch" if white[i - 1] > .02 else "none") for i in order])
elif "point at the imitation" in text: a = dict(imitation=order[-1], certainty=90, first="a white patch", kind="other", smallest_change="paint it over")
else: a = dict(better=6 if white[5] < white[6] else 7, sure=90, why="no patch", worse_in="nothing")
Path(output).write_text("Here is my answer: " + json.dumps(a), encoding="utf-8")
'''


def read_(f):
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def main():
    rng = np.random.default_rng(5)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        code, text = run(stylekit, "new", "made-up", d)
        kit = d / "made-up"
        say(code == 0 and "NEXT  1" in text and (kit / "bench" / "stills").is_dir(), "a new kit begins at step 1", text)
        say("STYLE-NAME" not in "".join(p.read_text(encoding="utf-8") for p in kit.rglob("*") if p.is_file()), "its name stands in all its files")

        print("stills")
        for i in range(44):
            f = kit / "bench" / "stills" / ("close", "wide")[i % 2] / f"work{'abcd'[i // 11]}__{i:02d}.jpg"
            f.parent.mkdir(exist_ok=True)
            cv2.imwrite(str(f), drawing(rng, (3, 4)[i % 2]))
        L = votes.stills(kit)
        code, text = run(votes, "page", kit)
        say(code == 0 and all(json.dumps(f) in (kit / "bench" / "pick.html").read_text(encoding="utf-8") for f in L), "the picking page shows every still", text)
        V = {f: "no" if i % 11 == 0 else ("good", "best")[i % 2] for i, f in enumerate(L)}
        (d / "picks.json").write_text(json.dumps(V), encoding="utf-8")
        code, text = run(votes, "read", kit, d / "picks.json")
        say(code == 0 and len(votes.kept(kit)) == 40 and "4 no" in text, "40 of 44 are kept, the four others are not used", text)
        (d / "wrong.json").write_text(json.dumps({"stills/close/nobody__1.jpg": "good"}), encoding="utf-8")
        code, text = run(votes, "read", kit, d / "wrong.json")
        say(code == 2 and "CANNOT RUN" in text, "votes for stills that are not there are refused", text)
        a = np.full((1080, 1920, 3), (170, 190, 210), np.uint8)
        for i in range(9):
            cv2.line(a, (150 + i * 190, 100), (230 + i * 190, 980), (40, 30, 30), 2, cv2.LINE_AA)
        b = a.copy()
        for i in range(9):
            cv2.line(b, (150 + i * 190, 100), (230 + i * 190, 980), (40, 30, 30), 6, cv2.LINE_AA)
        x, y = stills.numbers(a)["line.width"], stills.numbers(b)["line.width"]
        say(1.5 < y / x < 3.2 and abs(stills.numbers(cv2.resize(b, (1280, 720), interpolation=cv2.INTER_AREA))["line.width"] - y) < .5, "a pen three times as wide reads wider, in every size of picture the same", (x, y))

        print("time")
        rest = [(120, [10 + 3 * k for k in range(8)]), (96, [30 + 3 * k for k in range(8)]), (144, [])]
        for w in "abc":
            (kit / "bench" / "clips" / w).mkdir(parents=True)
        true = [movie(kit / "bench" / "clips" / w / "talk.mp4", rest + more) for w, more in (("a", []), ("b", [(96, [20, 23, 26])]), ("c", [(96, [10 + 3 * k for k in range(20)])]))]
        before = {m["id"]: m["rule"] for m in stylekit.load(kit)["measures"]}
        code, text = run(stylekit, "measure", kit)
        P = stylekit.load(kit)
        M = stylekit.by_id(P)
        say(code == 0 and min(true) - .03 < M["film.body"]["low"] <= M["film.body"]["mid"] <= M["film.body"]["high"] < max(true) + .03, "a body moves for as much of the time as was drawn, to 3 %", (true, M["film.body"], text))
        say(M["line.width"]["n"] == 40 and M["film.body"]["n"] == 11 and before == {m["id"]: m["rule"] for m in P["measures"]}, "ranges say how many were measured, and the rules stay", (M["line.width"], M["film.body"]))
        M["film.body"].update(limit=[None, .45], limit_why="a test")
        stylekit.save(kit, P)
        movie(d / "good.mp4", rest * 2, like=True)
        movie(d / "other.mp4", rest * 2)
        movie(d / "lively.mp4", [(120, list(range(2, 118, 2))), (96, list(range(2, 94, 2)))])
        movie(d / "thirty.mp4", rest, 30.)
        code, text = run(stylekit, "film", kit, d / "good.mp4", "--json", d / "good.json")
        say(code == 0 and json.loads((d / "good.json").read_text())["pass"] is True and "NOT ASKED here: flashes" in text, "a film that rests as this style rests passes, and it is said what was not asked", text)
        code, text = run(stylekit, "film", kit, d / "other.mp4", "--json", d / "other.json")
        say(code == 1 and "this is another style" in text and json.loads((d / "other.json").read_text())["pass"] is False, "PLANTED: a film that rests as it should, in other light, colour and print, is another style", text)
        code, text = run(stylekit, "film", kit, d / "lively.mp4", "--meant", "film.body", "one long dance")
        say(code == 2 and "at least four words" in text, "a reason of three words is none", text)
        code, text = run(stylekit, "film", kit, d / "lively.mp4", "--json", d / "lively.json")
        say(code == 1 and "REFUSED a body moves" in text and json.loads((d / "lively.json").read_text())["pass"] is False, "PLANTED: a figure that never rests is refused, exit 1", text)
        movie(d / "dance.mp4", [(120, list(range(2, 118, 2))), (96, list(range(2, 94, 2)))], like=True)
        code, text = run(stylekit, "film", kit, d / "dance.mp4")
        say(code == 1 and "REFUSED a body moves" in text, "PLANTED: in the right light and colour it is refused as well", text)
        code, text = run(stylekit, "film", kit, d / "dance.mp4", "--meant", "film.body", "the whole scene is one long dance", "--meant", "shot.body", "the whole scene is one long dance", "--json", d / "dance.json")
        say(code == 0 and "one long dance" in (d / "dance.json").read_text(), "meant so, with the reason in the report, it passes", text)
        code, text = run(stylekit, "film", kit, d / "thirty.mp4")
        say(code == 2 and "30.00 pictures a second" in text, "PLANTED: a film with 30 pictures a second is not judged by mistake", text)
        for i in range(8):
            cv2.imwrite(str(d / f"mine{i}.png"), drawing(rng, 3))
        cv2.imwrite(str(d / "thick.png"), drawing(rng, 8))
        cv2.imwrite(str(d / "beam.png"), drawing(rng, 14))
        cv2.imwrite(str(d / "stamp.png"), cv2.resize(drawing(rng, 3), (640, 360)))
        code, text = run(stylekit, "still", kit, *[d / f"mine{i}.png" for i in range(8)])
        say(code == 0, "eight drawings of the same hand lie inside", text)
        code, text = run(stylekit, "still", kit, d / "thick.png")
        say(code == 1 and "middle width of the drawn lines" in text, "PLANTED: a pen twice as thick lies outside", text)
        code, text = run(stylekit, "still", kit, d / "beam.png", d / "stamp.png")
        say(code == 1 and "no line can be read" in text and "only 360 lines high" in text, "PLANTED: lines too thick to be read, and a picture too small: both are said, neither passes in silence", text)
        (d / "loud.csv").write_text("at,to\n10,14\n20,23\n70,90\n", encoding="utf-8")
        M["loud.apart"].update(limit=[30, None], limit_why="a test")
        M["loud.longest"].update(limit=[None, 10], limit_why="a test")
        stylekit.save(kit, P)
        code, text = run(stylekit, "moments", kit, d / "loud.csv")
        say(code == 1 and "only 10 s after" in text and "20 s long" in text and "3 loud moments, 2 against" in text, "PLANTED: a loud moment too early and one too long", text)

        print("heads, necks, arms")
        read_heads(kit, rng, [f"real{i}" for i in range(10)] + ["mine-good", "mine-low"])
        run(heads, "ranges", kit)
        code, text = run(heads, "check", kit, "mine-good")
        say(code == 0, "a head like the others lies inside", text)
        code, text = run(heads, "check", kit, "mine-low")
        say(code == 1 and "nose" in text, "PLANTED: a nose that sits too low is named", text)
        B = dict(necks={f"real {i}": neck(rng) for i in range(12)}, arms={f"real {i}": arm(rng) for i in range(12)})
        B["necks"].update({"mine good": dict(neck(rng), own=True), "mine hump": dict(neck(rng, 16), own=True), "mine large hump": dict(neck(rng, 36), own=True), "mine vase": dict(neck(rng, 0, 26), own=True)})
        B["arms"].update({"mine good": dict(arm(rng), own=True), "mine step": dict(arm(rng, .16), own=True)})
        (kit / "bench" / "outlines.json").write_text(json.dumps(B), encoding="utf-8")
        run(outlines, "ranges", kit)
        code, text = run(outlines, "check", kit, "mine good")
        say(code == 0, "a neck and an arm like the others lie inside", text)
        for w in ("mine hump", "mine large hump"):             # the large one was once taken for the shoulder: outside, but called by a wrong word
            code, text = run(outlines, "check", kit, w)
            say(code == 1 and "bulge" in text, f"PLANTED: {w[5:]} at the back of a neck, and it is called one", text)
        code, text = run(outlines, "check", kit, "mine vase")
        say(code == 1 and "nape_first" in text and not any(w in text for w in ("width", "corner", "bulge")), "PLANTED: a neck like a vase has the right width and the right foot, and is refused for the way its nape runs", text)
        code, text = run(outlines, "check", kit, "mine step")
        say(code == 1 and "mine step" in text, "PLANTED: a step in an arm is named", text)

        print("strangers")
        (d / "critic.py").write_text(CRITIC, encoding="utf-8")

        def critics(mode, *more):
            f = d / f"{mode.replace(':', '-')}.json"
            c = [dict(name=n, maker="nobody", on=True, how="command", command=[sys.executable, str(d / "critic.py"), "{page}", "{output}", m, str(d / f"{n}.log")], views=["large"], price=1, scenes=1, at_once=4, minutes=1, no_quota_until="") for n, m in ((n if ":" not in n else n.split(":")[0], n.split(":")[-1]) for n in [("stranger:" if ":" not in mode else "") + mode] + list(more))]
            f.write_text(json.dumps(dict(critics=c, who=dict(judge=[q["name"] for q in c]))), encoding="utf-8")
            return f

        for v in ("old", "new"):                               # the old version has a white patch, and the stranger dislikes white
            (d / v / "close").mkdir(parents=True)
            im = drawing(np.random.default_rng(9), 3)
            if v == "old":
                im[300:700, 700:1300] = 255
            cv2.imwrite(str(d / v / "close" / "her.png"), im)
        P["called"] = "frames of a made-up style"
        stylekit.save(kit, P)
        ask = lambda what, name, *w: run(blind, what, kit, name, *w, "--settings", critics("fine"))
        code, text = ask("place", "one", d / "old", "--looks", 3)
        say(code == 0 and "place 7.0 in quality" in text, "the drawing with the patch comes last of seven", text)
        code, text = ask("cue", "two", d / "old", "--looks", 3)
        say(code == 0 and "Found in 3 of 3" in text, "it is found among the real ones, with the reason", text)
        code, text = ask("pair", "three", d / "old/close/her.png", d / "new/close/her.png", "--shot", "close")
        say(code == 0 and "better in 12 of 12" in text and "Decided." in text, "without the patch it wins, whichever of the two lies first", text)
        code, text = ask("ab", "four", d / "old", d / "new", "--looks", 4)
        keys = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((kit / "bench/rounds/four").glob("*/key.json"))]
        sets, mine = collections.Counter(tuple(sorted(n for k, n in q["set"] if k == "real")) for q in keys), read_(kit / "bench/known/known.json")
        say(code == 0 and "BETTER" in text and set(sets.values()) == {2} and all(len(set(s)) == 7 for s in sets), "before and after in one round: better, and both stood among the same seven real frames in every look", (text, sets))
        say(len(mine) == 1 and next(iter(mine.values()))["quality"] > 5 and "First his exam" not in text and read_(kit / "bench/judges.json")["stranger"]["passed"], "who has passed his exam sits it once; and what he has decided is a question in the exam of the next one", (mine, text))
        shutil.copytree(d / "new", d / "third")
        real = sorted((kit / "bench/stills/close").glob("*.jpg"))
        cv2.imwrite(str(d / "third" / "close" / "her.png"), cv2.imread(str(real[3])))
        code, text = run(blind, "ab", kit, "versions", d / "old", d / "new", d / "third", "--looks", 5, "--settings", critics("fine"))
        keys = [json.loads(f.read_text(encoding="utf-8")) for f in (kit / "bench/rounds/versions").glob("*/key.json")]
        say(code == 0 and text.count("BETTER") == 2 and "third" in text and not any(real[3].stem in [n for k, n in q["set"] if k == "real"] for q in keys), "three versions at once; and a picture that is one of the real frames itself never lies beside its twin", text)
        code, text = run(blind, "ab", kit, "guesses", d / "old", d / "new", "--looks", 4, "--settings", critics("guesser:guess"))
        say(code == 2 and "does not count for this kit" in text, "PLANTED: a judge who guesses fails his exam, and nothing is said about the pictures", text)
        code, text = run(blind, "ab", kit, "after the guesser", d / "old", d / "new", "--looks", 4, "--settings", critics("guesser:guess", "second:fine"))
        say(code == 0 and "BETTER" in text and read_(kit / "bench/judges.json")["second"]["passed"], "and the next one takes his place, after his own exam", text)
        two = critics("short:short", "stranger:fine")
        code, text = run(blind, "ab", kit, "handed over", d / "old", d / "new", "--looks", 12, "--settings", two)
        by = collections.defaultdict(set)
        for f in (kit / "bench/rounds/handed over").glob("*/key.json"):
            q = json.loads(f.read_text(encoding="utf-8"))
            by[tuple(sorted(n for k, n in q["set"] if k == "real"))].add(q["judge"])
        say(code == 0 and "BETTER" in text and "Judged by" in text and "quota of short is empty" in text and "12 looks" in text and all("stranger" in v or v == {"short"} for v in by.values()), "PLANTED: the allowance ends in the middle of a round: the next one takes over, and asks both versions of that look himself", (text, by))
        say("so say before 100, after 0 of 100 judgements (24 read); frames of finished series 20, the real ones of this round" in text, "and by itself it says how often the judges called each version put together out of parts, and the real frames beside them", text[-700:])
        code, text = ask("place", "one", d / "old")
        say(code == 2 and "never mixed" in text, "a round is never mixed with an older one", text)
        code, text = run(blind, "place", kit, "dry", d / "old", "--dry", "--looks", 1)
        say(code == 0 and "Rank all 7" in (kit / "bench/rounds/dry/1/page.txt").read_text(encoding="utf-8"), "--dry writes the pages and asks nobody", text)
        code, text = ask("place", "many", d / "old", "--looks", 200)
        say(code == 2 and "200 questions" in text, "more questions than allowed are not asked", text)
        f = critics("empty")
        code, text = run(blind, "place", kit, "five", d / "old", "--settings", f)
        say(code == 2 and "quota of stranger is empty" in text and json.loads(f.read_text())["critics"][0]["no_quota_until"], "PLANTED: a critic without quota is said so, not counted as an answer", text)
        code, text = run(blind, "place", kit, "six", d / "old", "--settings", f)
        say(code == 2 and "none has quota" in text, "and is not asked again", text)

        print("handing on")
        code, text = run(stylekit, "check", kit)
        say(code == 0 and "bench" not in text, "the stills in bench/ are left alone", text)
        shutil.copy(d / "thick.png", kit / "kit" / "sample.png")
        (kit / "decisions.md").write_text((kit / "decisions.md").read_text(encoding="utf-8") + "\nsee /Users/" + "somebody/film\n", encoding="utf-8")
        P["measures"].append(dict(id="own.number", what="a number from nowhere", unit="", low=1, mid=2, high=3, rule="look"))
        stylekit.save(kit, P)
        code, text = run(stylekit, "check", kit)
        say(code == 1 and "sample.png" in text and "a path of one computer" in text and "own.number: a number without 'n'" in text, "PLANTED: a picture, a private path and a number without a source", text)
        code, text = run(stylekit, "pack", kit, d / "my-studio")
        say(code == 2 and not (d / "my-studio" / "skills").exists(), "such a kit is not packed", text)
        (kit / "kit" / "sample.png").unlink()
        (kit / "decisions.md").write_text("nothing yet\n", encoding="utf-8")
        P["measures"].pop()
        stylekit.save(kit, P)
        code, text = run(stylekit, "pack", kit, d / "my-studio")
        at = d / "my-studio" / "skills" / "made-up"
        say(code == 0 and (at / "SKILL.md").is_file() and (at / "profile.json").is_file() and not (at / "bench").exists() and json.loads((d / "my-studio/.claude-plugin/plugin.json").read_text())["name"] == "my-studio", "the clean one becomes a skill in a plugin of its own, without the stills", text)

    print("a mouth that is known: shut, half open, open, three pictures each, in a head that moves and leans")
    with tempfile.TemporaryDirectory() as d:
        right, of = mouths(Path(d))
        say(of == 72 and right == of, "mouth.py reads every picture right", (right, of))

    print("what comes with the skill")
    for name in ("template", "western-1940s"):                 # a kit that is a plugin of its own has a self test of its own, in kits/NAME
        code, text = run(stylekit, "check", name)
        say(code == 0, f"{name}: nothing wrong", text)
    print(f"\n{'BAD: ' + str(len(bad)) + ' of these are not true' if bad else 'OK: all true'}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
