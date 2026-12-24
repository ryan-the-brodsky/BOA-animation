#!/usr/bin/env python3
"""People who talk and listen (night/alive.py): the numbers of their movements, the example shot of two people drawn and measured, and planted cut-out figures. A minute on a free computer.

  selftest_alive.py [KEEPDIR]       KEEPDIR keeps the printed shot"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FILM = HERE.parent / "assets" / "example-film"
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
from night import alive, film

bad = []


def ok(what, good, got=""):
    print(f"  {'ok  ' if good else 'BAD '} {what}" + ("" if good else f": {str(got)[:700]}"), flush=True)
    if not good:
        bad.append(what)


def run(*a):
    r = subprocess.run([sys.executable, "-B", *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def largest(s, at):
    """The largest step of a head or a shoulder from drawing to drawing, as a part of its way from one turning point to the next. Ways under two degrees do not count."""
    t, worst = sorted(set(at)), 0.
    for c, least in dict(turn=2, nod=2, roll=2, shrug=.02).items():
        d, i = np.diff(s.v[c][alive.EARLY:][t]), 0
        while i < len(d):
            j = i + 1
            while j < len(d) and d[j] * d[i] > 0:
                j += 1
            if abs(way := d[i:j].sum()) > least:
                worst = max(worst, float(np.abs(d[i:j]).max() / abs(way)))
            i = j
    return worst


def numbers():
    step = {b: max(largest(s, alive.pictures(s, p)) for p in (0, 1) for s in [alive.score(90, beats=[(30, b)], drift=0, much=1.6, seed=b)]) for b in alive.BEATS}
    ok("no step of any beat is larger than a quarter of its way", max(step.values()) <= .25, step)
    q = dict(said=[(12, 50, [20, 41]), (70, 118, [80, 97])], heard=[], mood="angry", beats=[(60, "nod 3"), (100, "left 3")], much=1.7)
    s = alive.score(144, seed="a", **q)
    ok("even much too much stays inside what a drawing bears: 9 degrees of turn, 8 of nod", all(np.abs(s.v[c]).max() <= m + 1e-9 for c, m in alive.MOST.items()) and np.abs(s.v["nod"]).max() > 5, {c: float(np.abs(s.v[c]).max()) for c in alive.MOST})
    again, other = alive.score(144, seed="a", **q), alive.score(144, seed="b", **q)
    ok("the same on every computer and in every run, and different for the next person", all((s.v[c] == again.v[c]).all() for c in s.v) and any((s.v[c] != other.v[c]).any() for c in s.v))
    quiet = alive.score(400, seed="c")
    turns = [np.flatnonzero(np.diff(np.sign(np.diff(quiet.v[c]))) != 0) for c in ("turn", "nod", "roll")]
    gaps = np.diff(np.sort(np.concatenate(turns)))
    import skia
    from night import drawing
    box, face = skia.Path(), skia.Path()                       # "everything but the face" was once cut out of such a box, and one drawing took half a second instead of nothing
    box.addRect(skia.Rect.MakeLTRB(-1e5, -1e5, 1e5, 1e5))
    face.addCircle(300, 200, 90)
    far, near = (sum(map(len, drawing.outlines(q, 3.))) for q in (skia.Op(box, face, skia.PathOp.kDifference_PathOp), face))
    text = alive.fine("M-100000 -100000L100000 -100000L100000 100000L-100000 100000ZM200 200L400 200L400 400Z", 22.)
    ok("the edge of a giant box round a face stays in one piece, the face gets all its points", 180 < near <= far < near + 9 and 28 < text.count("L") < 45, (far, near, text.count("L")))
    ok("no rhythm in a long rest", len(gaps) > 12 and gaps.std() / gaps.mean() > .3, gaps)
    v = alive.speed(quiet)[alive.EARLY:alive.EARLY + 400]
    ok("and nothing stands still for a second", max(len(x) for x in "".join("." if q > .004 else "#" for q in v).split(".")) < 24)
    s = alive.score(80, looks=[(30, 1., 0.)], drift=0)
    begin = next(f for f in range(80) if abs(s.at(f)["turn"] - s.at(20)["turn"]) > .05)
    ok("the eyes go first, the head follows 2 to 5 pictures later", 32 <= begin <= 36, begin)
    s = alive.score(120, said=[(40, 90, [52, 74])], drift=0)
    ok("a thought before the sentence: the head is up when the first word comes, and the chest is full", s.at(39)["nod"] < s.at(28)["nod"] - 1 and s.at(39)["breath"] > .9, (s.at(28), s.at(39)))
    ok("the cloth comes later than the bones, the head does not", alive.late(np.array([.2]), np.array([0.]))[0] == 0 and 2 <= alive.late(np.array([1.6]), np.array([.1]))[0] <= 4.1 and alive.late(np.array([1.6]), np.array([1.2]))[0] >= 3.5)
    s = alive.score(120, heard=[(10, 50, [22, 38])], mood="hurt", drift=0)
    ok("who listens answers 5 to 9 pictures after the strong word", any(38 + 4 <= a <= 38 + 9 and w == "swallow" for a, w in s.acts), s.acts)
    for q in (dict(mood="happy"), dict(beats=[(3, "dance")])):
        try:
            alive.score(40, **q)
            ok(f"refused: {q}", False)
        except ValueError as e:
            ok(f"refused, and it says what there is: {q}", "There are" in str(e))


def two_people(home, keep):
    for f in (home / "boards").glob("*.json"):
        f.unlink()
    shutil.copy(FILM / "talk.json", home / "boards" / "1-talk.json")
    code, said = run(HERE / "board.py", "film", home)
    ok("the example shot has no fault", code == 0, said)
    code, said = run(HERE / "night" / "night.py", "alive", home)
    new, still = map(float, re.search(r"all together ([\d.]+) new drawings a second and nothing moves for (\d+)", said).groups())
    ok(f"one talks, one listens: {new} new drawings a second, nothing moves for {still:.0f} %, and nobody is named", code == 0 and 14 <= new <= 20 and still < 15 and "is seen for" not in said, said)
    run(HERE / "night" / "night.py", "print", home, "--wide", 960, "--room", 0, "--memory", 0)      # one small shot need not wait for room on the disk
    movie = next((home / "out").glob("*_960.mp4"))
    _, said = run(HERE / "filmstats.py", movie, "--name", "talk", "--out", home / "stats")
    q = {k: float(re.search(k + r"\D+?([\d.]+)", said)[1]) for k in ("new drawings a second, camera taken away", "nothing moves, % of time")}
    ok(f"the same in the printed film, by filmstats.py: {list(q.values())}", 14 <= q["new drawings a second, camera taken away"] <= 20 and q["nothing moves, % of time"] < 15, said)
    if keep:
        shutil.copy(movie, keep)
    table = json.loads((home / "film.json").read_text(encoding="utf-8"))
    dead = copy.deepcopy(table)
    for p in dead["shots"][0]["people"]:
        p.pop("lives")
    (home / "film.json").write_text(json.dumps(dead), encoding="utf-8")
    code, said = run(HERE / "night" / "night.py", "alive", home)
    ok("planted: the same two as cut-outs. Both are named", code == 1 and "ann is seen for 6.0 s" in said and "ben is seen for 6.0 s" in said and "lives" in said, said)
    dead["shots"][0]["heat"] = "quiet"
    (home / "film.json").write_text(json.dumps(dead), encoding="utf-8")
    ok("in a quiet scene nobody is named", "is seen for" not in run(HERE / "night" / "night.py", "alive", home)[1])
    dead["shots"][0].update(heat="talk", frames=40)
    (home / "film.json").write_text(json.dumps(dead), encoding="utf-8")
    ok("nor in a shot under two seconds", "is seen for" not in run(HERE / "night" / "night.py", "alive", home)[1])
    a, b = film.Film(home, table).shots[0].layout(1.), film.Film(home, {**dead, "shots": [{**dead["shots"][0], "frames": 144}]}).shots[0].layout(1.)
    away = {}
    for p, q in zip(a.persons, b.persons):
        for j in ("neck", "right shoulder", "hips middle", "right wrist"):
            v = np.array([np.subtract(p.at_frame(j, f)[0], q.at_frame(j, f)[0]) / p.size for f in range(0, 144, 9)])
            away[p.who, j] = float(np.hypot(*v.T).max())
    ok("the body moves in itself: neck and shoulders go, the hips stay. Nobody slides, and a hand that hangs goes along", all(away[w, "neck"] > .03 and away[w, "right shoulder"] > .02 and away[w, "right wrist"] > .01 and away[w, "hips middle"] < .3 * away[w, "neck"] for w in ("ann", "ben")), away)
    c = film.Film(home, table).shots[0].layout(1.).persons[0]
    c.holds.append((0, 144, ("right",), False))                # this is how the film machine notes who holds a thing
    far = {j: max(float(np.hypot(*np.subtract(c.at_frame(j, f)[0], b.persons[0].at_frame(j, f)[0]))) / c.size for f in range(0, 144, 9)) for j in ("neck", "right wrist")}
    ok("a hand that holds something stays where it is while the body moves; without the thing it went along", far["right wrist"] < .003 and far["neck"] > .03 and away[c.who, "right wrist"] > .01, far)
    p, d = a.persons[1], a.persons[1].told["drawings"][0]
    old = {o[5] for o in d["ops"] if o[1] == "line"}
    new = alive.bent(d, p.life.bones(80, -50., 1))
    ok("the pen stays as wide as it was, and no line is missing", {o[5] for o in new["ops"] if o[1] == "line"} == old and len(new["ops"]) == len(d["ops"]) and new["paths"][:9] != d["paths"][:9])
    shared = [i for i in range(len(d["paths"])) if len({o[0] for o in d["ops"] if o[3] == i}) > 1]
    apart = [{o[0] for o in new["ops"] if o[3] == i} for i in range(len(new["paths"]))]
    q = a.persons[0].told["drawings"][-1]
    shared += [i for i in range(len(q["paths"])) if len({o[0] for o in q["ops"] if o[3] == i}) > 1]
    ok("a shadow that lies on the chest and on a sleeve goes with each of them", shared and all(len({x for x in s if x.startswith(("arm", "body"))}) <= 1 for s in apart), (shared, apart))
    wrong = copy.deepcopy(table)
    wrong["shots"][0]["people"][0]["lives"] = {"moood": "sad"}
    try:
        film.Film(home, wrong).shots[0].layout(.25)
        ok("a wrong word is refused", False)
    except film.Wrong as e:
        ok("a wrong word is refused, and it says which there are", "moood" in str(e) and "mood" in str(e), e)


def over_a_take(home):
    """While a take moves by itself, and where one take hands over to the next, nothing jumps."""
    table = json.loads((FILM / "film.json").read_text(encoding="utf-8"))
    lives = copy.deepcopy(table)
    for s in lives["shots"]:
        for p in s["people"]:
            p["lives"] = True
    a, b = film.Film(home, lives).shots[3].layout(1.), film.Film(home, table).shots[3].layout(1.)
    at = lambda s, f: next(p for p in s.persons if p.who == "ben" and p.there(f))
    v = np.array([np.subtract(at(a, f).at_frame("neck", f)[0], at(b, f).at_frame("neck", f)[0]) / at(a, f).size for f in range(66, 96)])
    ok("where one take hands over to the next the living body goes on without a jump", len([p for p in a.persons if p.who == "ben"]) == 2 and np.hypot(*np.diff(v, axis=0).T).max() < .05 and np.hypot(*v.T).max() > .01, np.hypot(*np.diff(v, axis=0).T))


def in_code(d):
    """Somebody drawn in code (people/NAME.py) lives too."""
    home = d / "code"
    shutil.copytree(HERE / "test-film", home, ignore=shutil.ignore_patterns("out", "__pycache__"))
    table = json.loads((home / "film.json").read_text(encoding="utf-8"))
    row = next(s for s in table["shots"] if s["shot"] == "07")
    for lives in (False, True):
        row["people"][0]["lives"] = lives
        s = film.Film(home, copy.deepcopy(table)).shot("07")
        im = [s.picture(f, .25, [p for p in s.arrange(.25).items if isinstance(p, film.Person)]).toarray()[..., :3].astype(int) for f in range(0, 52, 2)]
        n = sum(int((np.abs(a - b).max(-1) > 40).sum()) >= 40 for a, b in zip(im, im[1:])) * 24 / 52
        ok(f"a person in code {'with' if lives else 'without'} the word: {n:.1f} new drawings a second", n >= 8 if lives else n < 8, n)


def holes():
    """The opening of a cuff is a hole in the sleeve. On a body that breathes every path is written anew, and the mark of the hole was lost: wool grew over the wrist, only in the film, in no drawing."""
    import skia as sk
    sys.path.insert(0, str(HERE / "stage"))
    import dressed
    text = "EM0 0L100 0L100 100L0 100ZM30 30L70 30L70 70L30 70Z"
    p = dressed.path(alive.fine(text, 9))
    ok("a shape with a hole keeps its hole on a body that breathes", p.contains(10, 10) and not p.contains(50, 50), alive.fine(text, 30)[:60])


def smiles(home):
    """A full smile on a face that a chart has drawn was a flat line: the mouth is drawn as an arch, and the smile only pulled it straight. And the line round an open mouth was pale: it took the paint of the shade below the lip."""
    import skia as sk
    from night import face, film
    seen, was = [], face.Face.__init__

    def init(self, drawing):
        was(self, drawing)
        seen.append(self)
    face.Face.__init__ = init
    s = film.Film(home).shot("103")
    s.arrange(.5)
    s.picture(40, .5)
    face.Face.__init__ = was
    mine = [f for f in seen if f.mouth]
    ok("faces with a mouth are found in a take", mine)
    for f in mine[:3]:
        a, line = np.array([.08, .5, .92]), {}
        for k in 0, 1:
            p = f.mouth.world(a, f.mouth.line(a))
            q = f.bend(p, "mouth", 0, face.numbers({"smile": k})) @ f.ey
            line[k] = (q[1] - (q[0] + q[2]) / 2) / f.mm
        ok("a full smile: the corners stand clearly above the middle", line[1] > 3 and line[1] > line[0] + 3, line)
        up = f.opening(face.numbers({"mouth": "open", "smile": 1}), 2.)[0][:41] @ f.ey
        ok("a laugh too", up[20] - (up[1] + up[39]) / 2 > 1.5 * f.mm, (up[20] - (up[1] + up[39]) / 2) / f.mm)
        c = f.lip_ink.paint.getColor()
        ok("the line round an open mouth is ink", max(sk.ColorGetR(c), sk.ColorGetG(c), sk.ColorGetB(c)) < 90, hex(c))


def main(keep=None):
    numbers()
    holes()
    smiles(FILM)
    with tempfile.TemporaryDirectory() as t:
        d = Path(t).resolve()
        home = d / "two"
        shutil.copytree(FILM, home, ignore=shutil.ignore_patterns("*.mp4", "kept", "out"))
        two_people(home, keep)
        over_a_take(home)
        in_code(d)
    print(f"{len(bad)} FAULTS: {'; '.join(bad)}" if bad else "ALL GOOD")
    return int(bool(bad))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else None))
