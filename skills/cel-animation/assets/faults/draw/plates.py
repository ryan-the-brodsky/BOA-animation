# BAD DRAWINGS ON PURPOSE are made with this file, never copy from here. To copy: assets/kit
"""The frame for all teaching pictures assets/faults/pictures/ID.jpg: the fault on the left (red corner), the same thing done right on the right (green corner).
For a movement the bad row is above and the good row below. The good halves are drawn with the kit as it is; the bad ones bend it on purpose.
The pictures themselves are in hands.py, arms.py and so on, beside this file. All of them are called in the same way:

    python hands.py                        all its pictures
    python hands.py hand-paw hand-hovers   these
    python hands.py list                   what each picture shows: how to see the fault, how to repair it
    python hands.py text=1 out=FOLDER ...  the same pictures with these two lines written under them, for people. Not for the exam: there the words would give the answer away

    python plates.py measure               measure the arms and legs of all good halves in all these files, draw nothing

A picture without a card in assets/faults/cards is drawn only into out=FOLDER. After drawing, the good half is measured too (see measure)."""
import importlib.util
import math
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[1] / "kit"
sys.path[0:1] = [str(KIT), str(KIT / "shots")]                 # before this folder: "hands" must be the hands of the kit
sys.path.append(str(HERE))
import cv2
import film
import pen
import limbs
import people
from pen import *
from pen import sk, solid
from people import Person
import hands as H
import sheets as X
from timing import evenly

HALF, HIGH, CELL, ROW = 550, 600, 275, 350
PLATES, TABLES = {}, []


def plate(name, see, repair, rows=0, tall=ROW):
    """Registers two functions: bad(c) and good(c) for a picture in two halves; bad(c, i) and good(c, i) for rows of `rows` drawings, each `tall` high (400 for whole figures)."""
    def add(cls):
        PLATES[name] = SimpleNamespace(see=see, repair=repair, rows=rows, tall=tall, bad=cls.bad, good=cls.good, cls=cls)
        return cls
    return add


# ------------------------------------------------------------------ helpers
def ground(c, color="wall"):
    wash(c, box(-50, -50, 1300, 900), color)


def sleeve(c, long=420, color="wool", wide=36):
    """A sleeve below a wrist at (0, 0), as long as you like."""
    form(c, Shape([(-wide + 2, 40), (wide - 2, 40), (wide + 14, long), (-wide - 14, long)], [1] * 4, True), color, 4.6, 5, 12)
    form(c, Shape([(-wide + 2, 14), (0, 8), (wide - 2, 14), (wide + 1, 54), (0, 48), (-wide - 1, 54)], [1, 0, 1, 1, 0, 1], True), color, 4.2, 3, 8)
    for i in range(6):
        x = (i - 2.5) * wide * .31
        ink(c, [(x, 17), (x * 1.05, 46)], 2.2, mix(color, "ink", .5), i, (.4, .8), .8, second=0)


def lone(c, name, palm, x, y, k=1.8, aim=0., own="right", d=None, held=None, paint=None, skin="skin", long=420, cloth="wool", bend=0.):
    """One large hand. The point that touches lies at (x, y). bend: how far the forearm turns away from the line of the hand."""
    d = dict(d or H.look_up(name, palm))
    m = H.mirrored(own, palm)
    if bend:                                                  # the wrist runs out of the hand in the direction of the forearm
        a = bend * m
        d["P"] = [limbs._spin((-25, 14), a), limbs._spin((-27, 0), a / 2), *d["P"][2:-2], limbs._spin((27, 0), a / 2), limbs._spin((25, 14), a)]
    gx, gy = d["grip"]

    def thing(c):
        fixed = "along" in d
        with at(c, gx, gy, turn=d["along"] if fixed else -aim * m, sx=1 if fixed else m):
            held(c)
    with at(c, x, y, k, turn=aim), at(c, -gx * m, -gy):
        H.OWNED[0] = True
        (paint or H.hand)(c, d, own, palm, skin, thing if held else None)
        if long:
            with at(c, turn=bend):
                sleeve(c, long, cloth)


def closed(c, d, k, skin, seed=0, r=None, w=4.6):
    """A finger as a sausage: a shape of its own, closed at the root too."""
    b = q, g, n, rr = H._bone(d, k)
    if r:
        b = q, g, n, rr = q, g, n, np.full_like(rr, r)
    v = Shape(np.vstack([q + n * rr, H._end(b, -1, 1), (q - n * rr)[::-1], H._end(b, 0, -1)[::-1]]), None, True)
    form(c, v, skin, w, seed, 8)
    return b


def with_k(c, k, draw):
    with at(c, k=k):
        draw(c)


def bony(*p):
    """A finger along straight lines with sharp corners at the joints."""
    p = np.array(p, float)
    return [tuple(q) for a, b in zip(p, p[1:]) for q in (a + (b - a) * .06, a + (b - a) * .5, a + (b - a) * .94)]


def without(d, *gone):
    """A hand from which some parts are missing."""
    return dict(d, order="".join(k for k in d["order"] if k not in gone))


@contextmanager
def changed(thing, name, new):
    """For a moment, something in the kit works differently."""
    old = getattr(thing, name)
    setattr(thing, name, new)
    try:
        yield old
    finally:
        setattr(thing, name, old)


def tube(c, line, r0, r1, color, shut=False, seed=3, w=4.8):
    """A limb without joints along a line. shut: closed at the root too."""
    p = np.asarray(evenly([tuple(q) for q in line], 40))
    g = np.gradient(p, axis=0)
    g /= np.hypot(*g.T)[:, None]
    n, r = np.stack([g[:, 1], -g[:, 0]], 1), np.linspace(r0, r1, len(p))[:, None]
    a, b = p + n * r, p - n * r
    cap = [p[0] - g[0] * r0 * k + n[0] * r0 * m for k, m in ((.7, -.7), (1, 0), (.7, .7))] if shut else []
    v = Shape(np.vstack([a, b[::-1], *([cap] if shut else [])]), None if shut else [1] + [0] * 38 + [1, 1] + [0] * 38 + [1], True)
    f = wash(c, v, color)
    shadow(c, f, tone(color, -1), r0 * .5)
    if shut:
        outline(c, v, w, "ink", seed)
    else:
        ink(c, a, w, "ink", seed, (.2, .2))
        ink(c, b, w, "ink", seed + 1, (.2, .2))


def curve(*p, n=24):
    """A soft line through points."""
    return Shape(p).line(n)


def stick(c):
    form(c, box(-15, -330, 30, 660, 6), "wood", 4.6, 2, 9)


def table(c, y, color="wood"):
    """A table in front of people. Its edge crosses a seated grown person just under the elbow; edge() says how far below the chin that is."""
    TABLES.append(c.getTotalMatrix().mapXY(0, y).y())
    form(c, box(-60, y, 1300, 500), color, 4.6, 2, 0)


@contextmanager
def framing(c, x=None, y=None, z=1., wide=HALF, tall=330):
    """The same place, seen closer: the point (x, y) lies in the middle of a picture of wide x tall, z times as large."""
    x, y = wide / 2 if x is None else x, tall / 2 if y is None else y
    with at(c, wide / 2 - x * z, tall / 2 - y * z, z):
        yield


def other_side(p, *sides):
    """The hands of these arms are taken from the other arm: their thumbs come out wrong."""
    own = p.own
    p.own = lambda s: ("left" if own(s) == "right" else "right") if s in sides else own(s)
    return p


@contextmanager
def head(k, dx=0, dy=0):
    """The head of a person k times as large, moved by dx, dy in the person's own coordinates."""
    wrap = lambda draw: lambda c, p: _moved(c, p, draw, k, dx, dy)
    with changed(people, "_head", wrap(people._head)), changed(people, "_hair_back", wrap(people._hair_back)):
        yield


def _moved(c, p, draw, k, dx, dy):
    with at(c, dx, dy, k):
        draw(c, p)


# ------------------------------------------------------------------ the program
def draw(name, text=False):
    """One picture, in the colours of cv2."""
    p = PLATES[name]
    high = 2 * p.tall if p.rows else HIGH

    def fn(c, f):
        for half, one in enumerate((p.bad, p.good)):
            if not p.rows:
                with at(c, half * HALF, 0), inside(c, box(0, 0, HALF, HIGH)):
                    one(c)
                continue
            wide = 1100 / p.rows
            for i in range(p.rows):
                with at(c, i * wide, half * p.tall), inside(c, box(0, 0, wide, p.tall)):
                    one(c, i)
    im, _, _ = film.frame(SimpleNamespace(name=name, n=1, fn=fn), 0, 1100, (0, 0, 1100, high))
    im = np.ascontiguousarray(im[:, :, ::-1])
    white = (240, 246, 248)
    if p.rows:
        cv2.rectangle(im, (0, p.tall - 6), (1100, p.tall + 5), white, -1)
        for i in range(1, p.rows):
            x, w = round(i * 1100 / p.rows), 8 if i == getattr(p.cls, "cut", 0) else 2       # a broad line where the film cuts to another shot
            cv2.rectangle(im, (x - w, 0), (x + w - 1, high), white, -1)
    else:
        cv2.rectangle(im, (HALF - 6, 0), (HALF + 5, high), white, -1)
    x, y = (0, p.tall + 6) if p.rows else (HALF + 6, 0)
    for (a, b), color in (((0, 0), (32, 28, 214)), ((x, y), (58, 160, 34))):
        cv2.fillPoly(im, [np.array([(a, b), (a + 46, b), (a, b + 46)])], color, cv2.LINE_AA)
    if text:
        foot = np.full((64, 1100, 3), 250, np.uint8)
        for i, (t, color) in enumerate(((p.see, (32, 28, 190)), (p.repair, (40, 120, 24)))):
            cv2.putText(foot, t[0].upper() + t[1:], (12, 25 + 27 * i), cv2.FONT_HERSHEY_SIMPLEX, min(.52, .52 * 1060 / max(1, cv2.getTextSize(t, 0, .52, 1)[0][0])), color, 1, cv2.LINE_AA)
        im = np.vstack([im, foot])
    return im


def main(args):
    out, text = HERE.parent / "pictures", False
    for a in [a for a in args if "=" in a]:
        args.remove(a)
        k, v = a.split("=", 1)
        if k == "out":
            out = Path(v)
        elif k == "text":
            text = v == "1"
    if args == ["list"]:
        for k, p in PLATES.items():
            print(f"{k}\n  bad:  {p.see}\n  good: {p.repair}")
        return
    wrong = [a for a in args if a not in PLATES]
    if wrong:
        raise SystemExit(f"no picture called {', '.join(wrong)}. There are: {' '.join(PLATES)}")
    if text and out == HERE.parent / "pictures":
        raise SystemExit("pictures with words go to a folder of their own: add out=FOLDER")
    out.mkdir(parents=True, exist_ok=True)
    film.load()
    for k in args or PLATES:
        im = draw(k, text)
        for q in range(92, 40, -4):                           # as good as 190 KB allow
            data = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
            if len(data) < 190_000:
                break
        if out == HERE.parent / "pictures" and not (HERE.parent / "cards" / f"{k}.md").exists():
            print(f"{k}: there is no card with this name yet, so the picture is not put into pictures/. Add out=FOLDER to see it")
            continue
        (out / f"{k}.jpg").write_bytes(data)
        print(f"{k}.jpg  {im.shape[1]} x {im.shape[0]}, {len(data) // 1000} KB")
        for t in measure(k):
            print(f"   the good half: {t}")


# ------------------------------------------------------------------ are the good halves good?
MEANT = {"body-head-grows": "table"}                           # picture: a word of the complaint that is meant there. Whoever leans in over a table comes closer to its edge


def measure(name, half="good"):
    """The arms of a good half: the forearm is .7 to 1.25 of the upper arm, the wrist bends by 70 degrees at most. Arms behind somebody are not to be seen and not measured.
    An elbow placed by hand is the usual reason for a stub: say swing=(upper arm, forearm) instead, then both keep their length.
    The legs: each one reaches its foot.
    The sleeve: it starts at the shoulder of the trunk, not further than a third of the upper arm away from it.
    The table: how far its edge has to be below the chin of whoever is seen from the front behind it, see edge(). Less looks like a child at the table of grown people."""
    p, out = PLATES[name], []
    fn, heads, trunks, tiny = getattr(p, half), [], {}, 160 / HALF                              # drawn small. The kit gives arms and legs back in the units of the picture

    def chin(c, q):
        m = c.getTotalMatrix()
        at_ = lambda y: m.mapXY(0, y - 186).y()
        heads.append((q.name, at_(-141), at_(132 + q.n["chin"]), m.mapRadius(1) / trunks[q.id][0], q.legs and not any(f.get("lap") for f in q.legs.values())))
        old(c, q)

    def trunk(q, c):                                          # where the drawn trunk has its shoulders
        with q.place(c):
            m = c.getTotalMatrix()
            trunks[q.id] = m.mapRadius(1), {s: tuple(v / tiny for v in m.mapXY(*map(float, q.shoulder(s)["S"]))) for s in q.sides}
        old_body(q, c)
    paint = pen._pigment(pen.hexa("wall"), pen.S.name)         # one colour for everything
    for i in range(p.rows or 1):
        TABLES.clear()
        heads.clear()
        with changed(pen, "_stroke", lambda *_: (None, None)), changed(pen, "_DRAWN", {}), changed(pen, "_pigment", lambda *_: paint), changed(Person, "body", trunk) as old_body, changed(people, "_head", chin) as old:      # no lines, one colour: only the bones are wanted, and it is faster
            parts = film.frame(SimpleNamespace(name="measure", n=1, fn=lambda c, f: fn(c, i) if p.rows else fn(c)), 0, 160, (0, 0, HALF, HIGH), paper=False)[2]
        where = f"drawing {i + 1}, " if p.rows else ""
        for who, a, b, size, stands in heads if len(TABLES) == 1 else ():
            lies = any(r["kind"] == "arm" and r["owner"] == who and r["W"][1] * tiny > TABLES[0] - .15 * (b - a) for r in parts)
            is_, want = (TABLES[0] - b) / (b - a), edge(size, "stands" if stands else "lies" if lies else "upright")
            if is_ < want * .95:
                out.append(f"{where}{who}: the edge of the table is only {is_:.2f} heads below the chin, it should be {want:.2f} or more")
        for r in parts:
            if r["kind"] == "leg" and not r["reach"]:
                out.append(f"{where}{r['owner']}: the {r['own']} leg is too short for its foot, so the foot hangs in the air")
            if r["kind"] != "arm" or r["behind"] or r["hand"] == "over":
                continue
            way = lambda a, b: math.degrees(math.atan2(b[0] - a[0], a[1] - b[1]))
            long = math.dist(r["E"], r["W"]) / math.dist(r["S"], r["E"])
            bent = abs((way(r["W"], r["H"]) - way(r["E"], r["W"]) + 180) % 360 - 180)
            off = math.dist(r["S"], trunks[r["id"]][1][r["side"]]) / math.dist(r["S"], r["E"]) if r["id"] in trunks else 0
            if off > .34:
                out.append(f"{where}{r['owner']} {r['side']}: the sleeve starts {off:.2f} of an upper arm away from the shoulder of the trunk")
            if not .7 <= long <= 1.25 or bent > 71:
                out.append(f"{where}{r['owner']} {r['side']}: forearm {long:.2f} of the upper arm, wrist {bent:.0f} degrees")
    return [t for t in out if name not in MEANT or MEANT[name] not in t]


def edge(size, how):
    """How far the edge of a table lies below the chin, in heights of the drawn head. Measured with posed 3D people at a table of 75 cm.
    size: how large the head is drawn for this body, 1 = like a real one. The people of the kit have heads of 1.5. how: upright, lies (forearms on the table) or stands."""
    return float(np.interp(1.5 * size, (1, 1.3, 1.5), dict(upright=(1.7, 1.25, 1.05), lies=(1.3, .9, .7), stands=(3.3, 2.5, 2.1))[how]))


def measure_all():
    """All good halves of all files in this folder. And two bad halves, to see that the measuring still finds something."""
    for f in sorted(HERE.glob("*.py")):
        if f.stem not in ("plates", "figures"):
            spec = importlib.util.spec_from_file_location("draw_" + f.stem, f)
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
    film.load()
    out = [f"{k}: {t}" for k in PLATES for t in measure(k)]
    for k, word in (("arm-too-short", "forearm"), ("arm-out-of-chest", "sleeve"), ("body-shelf", "table")):
        if not any(word in t for t in measure(k, "bad")):
            out.append(f"the measuring is broken: it does not see what is wrong in the bad half of {k}")
    print("\n".join([*out, f"{len(PLATES)} good halves measured, {len(out)} faults"]))
    return 1 if out else 0


if __name__ == "__main__":
    import plates                                              # the same file under its own name: there the pictures register
    raise SystemExit(plates.measure_all() if sys.argv[1:] == ["measure"] else __doc__)
