#!/usr/bin/env python3
"""The rulers for necks and arms in drawings of your own (gates/ownlimbs.py): every fault is planted once and has to be found, and beside it lies the same drawing done well, which has to pass. The people are those of the attempts (attempts.GUEST) and of
the kit. Then: an excuse that falls with the drawing, a result that falls with its ruler. Under a minute, no checkers, no tokens."""
if __name__ == "__main__":
    import right_python; right_python.go()
import ast
import json
import math
import re
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import cards                                                   # first: it lets one gate find another
import numpy as np
import skia as sk

import attempts
import line
import ownlimbs as O
import unmeasured
import unruled
from material import Material, excused
from night import drawing

bad = 0
G = {}
exec(attempts.GUEST, G)
P, limb, body = G["P"], G["limb"], G["draw"]
INK, CLOTH, SKIN = 0x2b2027, 0x5b7d8c, 0xd49b74
work = Path(tempfile.mkdtemp(prefix="ownlimbs-"))


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""), flush=True)


def person(*draw, base=body):
    def paint(c):
        base(c, {})
        for f in draw:
            f(c)
    return drawing.Drawing(work, "people", "x", paint=paint)


def bones(up, fore, s=(170., 210.)):
    way = lambda a: np.array((math.sin(math.radians(a)), math.cos(math.radians(a))))
    e = np.array(s) + 215 * way(up)
    return tuple(map(tuple, (np.array(s), e, e + 225 * way(up + fore))))


def stroke(c, a, b, wide, colour):
    c.drawLine(*map(float, (*a, *b)), sk.Paint(AntiAlias=True, Color=0xff000000 | colour, StrokeWidth=wide, StrokeCap=sk.Paint.kRound_Cap))


def arm(p, more=None, told=True, lies=None, plain=True):
    def f(c):
        with c.arm("left", *p, lies=lies):
            if plain:
                limb(c, *p)
            if more:
                more(c, *map(np.array, p))
    return f


def found(d, side="left"):
    return sorted({(q[0], q[1]) for q in O.joints(d, side)})


print("Elbow and wrist")
GOOD = [bones(u, f) for u in (-15, 20, 60) for f in (-60, -20, 25, 70, 120)]
L = [found(person(arm(p))) for p in GOOD]
ok("fifteen sound arms, straight, bent and bent sharply: nothing", not any(L), L)
S, E, W = p = bones(20, 25)


def cuff(c, s, e, w):
    u = (w - e) / np.hypot(*(w - e))
    n = np.array([-u[1], u[0]])
    for wide, col in ((22, INK), (14, CLOTH)):
        stroke(c, w - 14 * u - 40 * n, w - 14 * u + 40 * n, wide, col)


def folds(c, s, e, w):
    u = (w - e) / np.hypot(*(w - e))
    n = np.array([-u[1], u[0]])
    for t in (.1, .3, .5):
        q = e + (w - e) * t
        stroke(c, q + 24 * n, q + 6 * n + 14 * u, 4, INK)


ok("a cuff wider than its sleeve is no step", not found(person(arm(p, cuff))), found(person(arm(p, cuff))))
def turned(c, s, e, w, by=45):
    a = math.atan2(*(w - e)[::-1]) + math.radians(by)
    for wide, col in ((52, INK), (42, SKIN)):
        stroke(c, w, w + 80 * np.array((math.cos(a), math.sin(a))), wide, col)


for by in (45, -45):
    ok(f"a hand bent by {abs(by)} degrees to the {'left' if by < 0 else 'right'} is no step", not found(person(arm(p, lambda *q: turned(*q, by=by)))), O.joints(person(arm(p, lambda *q: turned(*q, by=by))), "left"))
ok("folds that run across the sleeve are no second outline", not found(person(arm(p, folds))), found(person(arm(p, folds))))


def shifted(c, s, e, w, by=34.):
    limb(c, s, e)
    u = (w - e) / np.hypot(*(w - e))
    n = np.array([-u[1], u[0]]) * by
    for wide, col in ((64, INK), (54, CLOTH)):
        c.drawLine(*map(float, (*(e + n), *(w + n))), sk.Paint(AntiAlias=True, Color=0xff000000 | col, StrokeWidth=wide))


def beside(c, s, e, w):
    u = (w - e) / np.hypot(*(w - e))
    n = np.array([-u[1], u[0]])
    for wide, col in ((64, INK), (54, CLOTH)):
        for a, b in ((s, e), (e, w)):
            c.drawLine(*map(float, (*a, *b)), sk.Paint(AntiAlias=True, Color=0xff000000 | col, StrokeWidth=wide, StrokeCap=sk.Paint.kButt_Cap if a is e else sk.Paint.kRound_Cap))
    stroke(c, w + 30 * n, w + 70 * u + 30 * n, 60, SKIN)


r = found(person(arm(p, shifted, plain=False)))
ok("the forearm sits beside the end of the upper arm: a step at the elbow", ("step", "elbow") in r, r)
r = found(person(arm(p, beside, plain=False)))
ok("the hand sits beside the end of the sleeve: a step at the wrist", ("step", "wrist") in r, r)
r = found(person(arm(p, lambda c, s, e, w: stroke(c, e, e + (60, -14), 6, INK))))
ok("the end of a line sticks out at the elbow: a hook", ("hook", "elbow") in r, r)


def twice(c, s, e, w):
    u = (w - e) / np.hypot(*(w - e))
    n = np.array([-u[1], u[0]])
    stroke(c, e + 50 * u + 16 * n, w - 10 * u + 16 * n, 5, INK)


r = found(person(arm(p, twice)))
ok("a second outline runs beside the first: the sleeve was drawn twice", ("double", "arm") in r, r)

print("Which lies in front")
ACROSS = ((170., 210.), (230., 400.), (-20., 460.))
say = lambda d, side="left": [w for w, _ in O.order(d, side)]
ok("an arm that hangs beside the body: nobody has to say anything", say(person(arm(bones(20, 0)))) == [], O.order(person(arm(bones(20, 0))), "left"))
ok("a forearm across the belly, and nothing says that it lies in front: that is asked", say(person(arm(ACROSS))) == [1], say(person(arm(ACROSS))))
ok("the drawing says it, and the paint agrees", say(person(arm(ACROSS, lies="before"))) == [])


def first(c, _=None):
    arm(ACROSS, lies="before")(c)
    body(c, {})


d = drawing.Drawing(work, "people", "x", paint=first)
ok("said to lie in front, and the trunk is painted over it: a fault", say(d) == [2], O.order(d, "left"))
ok("said to lie behind, and painted over the trunk: a fault", say(person(arm(ACROSS, lies=("before", "behind")))) == [2])
d = drawing.Drawing(work, "people", "x", paint=lambda c: (arm(ACROSS, lies="behind")(c), body(c, {})))
ok("really behind the back: fine", say(d) == [], O.order(d, "left"))

print("The neck")


def back(long=.3, wide=.45, named=True, collar=0.):
    """Somebody from behind: hair, a neck, the shoulders. In heads of 226 points"""
    H, y = 226., 60.
    def f(c):
        c.head((0, -113), (0, 113))
        def skin():
            q = sk.Path()
            w, z = wide * H / 2, y + long * H
            q.addPoly([sk.Point(*map(float, v)) for v in ((-w, y - 60), (w, y - 60), (w, z), (w + 90, z + 40), (-w - 90, z + 40), (-w, z))], True)
            c.drawPath(q, P(SKIN))
        if named:
            with c.neck((0, y), (0, y + long * H), seen="behind"):
                skin()
        else:
            skin()
        c.drawRoundRect([-190, y + long * H + 36 - collar * H, 190, 760], 60, 60, P(CLOTH))
        with c.part("hair"):
            c.drawOval([-90, -130, 90, 70], P(0x4a3530))
    return drawing.Drawing(work, "people", "x", paint=f)


m = O.neck(back())
ok("from behind the neck is measured from the hair to where it becomes wide", m and abs(m["long"] - .3) < .08 and abs(m["narrow"] - .45) < .03 and not O.neck_wrong(m), m)
for what, d in (("too long", back(long=.75)), ("too thin", back(wide=.22)), ("too thick", back(wide=.85))):
    ok(f"  {what}: named", any(what in q for q in O.neck_wrong(O.neck(d))), O.neck(d))
ok("the collar covers all of it: nothing to measure, and that is no pass", O.neck(back(collar=.5)) == {}, O.neck(back(collar=.5)))


def waits_(d, answer="some"):
    """Does a neck of this drawing wait for a sentence? answer: which pictures there are"""
    kept = O.drawings, unmeasured.waits, unmeasured.spots, unmeasured._tall
    q = SimpleNamespace(key="1-x", shots=["1"], about={"who": "x"})
    m = SimpleNamespace(made=True, out=work / "neck", home=work, pictures=lambda F, wide: {f: np.zeros((1080, 1920, 3), np.uint8) for f in F} if answer else {})
    O.drawings, unmeasured.waits, unmeasured.spots, unmeasured._tall = lambda *_: [({}, d)], lambda *_: False, lambda *_: {"x": [{0: ([800, 200, 1100, 900], ([950, 200], 200), {})}]}, lambda *_: 1080
    try:
        return unruled.look(m, [q]).get("1-x")
    finally:
        O.drawings, unmeasured.waits, unmeasured.spots, unmeasured._tall = kept


ok("measured from behind: nobody has to write a sentence", waits_(back()) is None, waits_(back()))
r = waits_(back(collar=.5))
ok("a body stands there and the ruler has no number: that is not asked, so it waits for a sentence", r and r["weight"] == 1, r)
r = waits_(back(collar=.3))
ok("  the same with only a strip of skin", r and r["weight"] == 1, (r, O.neck(back(collar=.3))))
r = waits_(back(collar=.5), "")
ok("  and without a picture to look at it stays open", r and r.get("open"), r)
ok("nobody has named it: None", O.neck(back(named=False)) is None)

print("Beside the next drawing")


def coloured(hair=0x4a3530, shirt=CLOTH, turn=0.):
    def base(c, state):
        body(c, state)
        with c.part("hair"):
            c.drawOval([-90 + turn, -130, 90 + turn, 10], P(hair))
        c.drawRoundRect([-190, 150, 190, 760], 60, 60, P(shirt))
    return O.colours(person(base=base))


a = coloured()
ok("the head turns and everything keeps its colour", O.recoloured(a, coloured(turn=25.)) == [], O.recoloured(a, coloured(turn=25.)))
ok("a shade of a cel more or less is no other colour", O.recoloured(a, coloured(shirt=0x567886)) == [])
ok("the hat is red and then green", [q[0] for q in O.recoloured(coloured(hair=0x9c2f2a), coloured(hair=0x2f7a45))] == ["hair or hat"])
ok("the collar changes with the head", [q[0] for q in O.recoloured(a, coloured(shirt=0xb08a3a))] == ["cloth at the neck"])
A, B = person(arm(bones(20, 0))), person(arm(bones(60, 40)))
gone = person(lambda c: c.arm("left"))
short = person(arm(((170., 210.), (200., 280.), (240., 330.))))
ok("raised in three drawings: fine", O.between([A, person(arm(bones(40, 20))), B]) == [])
ok("there, gone, there again: asked", [q[:2] for q in O.between([A, gone, B])] == [(1, 1)])
ok("half as long on the way: asked", [q[:2] for q in O.between([A, short, B])] == [(1, 1)])
ok("gone at the end, because she has put it behind her back: fine", O.between([A, B, gone]) == [])

print("In a film")
base = work / "base"
attempts.film(base, HERE.parent / "assets" / "example-film")
import subprocess


def film(name, *draw, meant=None):
    d = work / name
    shutil.copytree(base, d)
    a = json.loads((d / "about.json").read_text(encoding="utf-8"))
    (d / "about.json").write_text(json.dumps({**a, "begun": O.DAY}), encoding="utf-8")
    b = attempts.read(d)
    attempts.guest(b, d, [], "".join(f"    {q}\n" for q in draw))
    for s in b["shots"]:
        if meant:
            s.setdefault("meant", {}).update(meant)
    attempts.write(d, b)
    subprocess.run([sys.executable, "-B", str(HERE / "board.py"), "film", str(d)], capture_output=True)
    return d


STEP = 'with c.arm("left", (170, 210), (250, 410), (330, 610)):\n        limb(c, (170, 210), (250, 410)); limb(c, (290, 396), (370, 596))'
T, G_ = line.table()


def seen(d):
    drawing._recorded.clear()                                  # as in a program that has just begun
    drawing._modules.clear()
    M = Material(d)
    line.one(d, "ownlimbs", ())
    q = [p for p in M.pieces("cast") if p.key == "guest"]
    R = (line.read(M.out / "gates" / "ownlimbs.json") or {}).get("guest") or {}
    return M, q[0], R


d = film("step", STEP)
M, p, R = seen(d)
ok("the gate names the broken arm of a person drawn by a file", R.get("weight") == 2 and "elbow" in R["say"], R)
f = d / "people" / "guest.py"
was = line.mark(M, G_["ownlimbs"], p)
kept = f.read_text(encoding="utf-8")
f.write_text(kept.replace("limb(c, (290, 396), (370, 596))", "limb(c, (250, 410), (330, 610))"), encoding="utf-8")
M, p, R = seen(d)
ok("the arm is drawn anew: the old result falls although the file in cast/ is the same, and the new one is fine", line.mark(M, G_["ownlimbs"], p) != was and R.get("weight") == 0, R)

print("An excuse belongs to a drawing")
d = film("excuse", STEP, meant={"arms guest": "a wooden doll with a loose joint"})
M, p, R = seen(d)
ok("the excuse is heard", R.get("weight") == 0, R)
f = d / "people" / "guest.py"
f.write_text(f.read_text(encoding="utf-8").replace("(290, 396)", "(296, 396)"), encoding="utf-8")
M, p, R = seen(d)
ok("drawn anew: the old excuse has fallen, the fault is named again", R.get("weight") == 2, R)
q = json.loads((d / "film.json").read_text(encoding="utf-8"))
for s in q["shots"]:
    s.setdefault("meant", {})["arms guest"] = "a wooden doll, looked at again: the joint hangs a little lower"
(d / "film.json").write_text(json.dumps(q), encoding="utf-8")
M, p, R = seen(d)
ok("a new sentence about the new drawing counts", R.get("weight") == 0, R)

print("A result belongs to its ruler")
g = {**G_["limbs"], "tools": ["swarm.py"]}
ok("a gate says with which files it measures, and its result falls with them", line.mark(Material(d), g, p) != line.mark(Material(d), G_["limbs"], p))
OWN = {q.relative_to(HERE).as_posix(): q for q in [*HERE.glob("*.py"), *(HERE / "gates").glob("*.py"), *(HERE / "stylekit").glob("*.py")]}
EXAMS = {"gates/exam_people.py", "gates/onedrawing.py", "gates/twolegs.py"}      # they only draw the planted cards of these questions
PLUMBING = {"material.py", "line.py", "cards.py", "register.py", "books.py", "right_python.py", "board.py", "mode.py", "desk.py"}      # they fetch and keep, and measure nothing; register.py counts for every gate anyway


def tools(f, seen_=()):
    """Every file of the skill that this one measures with, also through another one"""
    out = set()
    for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
        names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module or "", *(f"{n.module}.{a.name}" for a in n.names)] if isinstance(n, ast.ImportFrom) else []
        for x in names:
            for k in (f"{x.replace('.', '/')}.py", f"gates/{x}.py"):
                if k in OWN and k not in PLUMBING and not k.startswith("night/"):
                    out.add(k)
    return out


for n in ("limbs", "ownlimbs", "handform", "unruled", "unasked"):
    need = tools(HERE / "gates" / Path(G_[n].get("run", n).partition(":")[0].removesuffix(".py")).with_suffix(".py").name)
    ok(f"{n}: every file it measures with is named in the table", need <= set(G_[n].get("tools", ())), need - set(G_[n].get("tools", ())))
for n, q in cards.forms().items():
    if q.get("each"):
        need = tools(HERE / "gates" / f"{n}.py") - EXAMS
        ok(f"{n}: and so are those of this question", need <= set(q.get("tools", ())), need - set(q.get("tools", ())))

shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
