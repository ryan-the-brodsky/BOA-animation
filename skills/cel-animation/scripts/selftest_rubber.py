#!/usr/bin/env python3
"""Squash and stretch, the head that comes late, the smear (night/rubber.py): does a figure of rubber keep its volume, its feet on the floor and its things in the hand, and is it still where
the chart holds it? And is nothing at all different for everybody else? The figure is the example of toon/Toon.md. It hops down from a stool and throws up its arms.

  selftest_rubber.py [--keep FOLDER]     about a minute. It draws: put wait_turn.py in front when others work on this computer. --keep leaves the small film there"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import copy
import io
import json
import math
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import skia as sk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import person_words
from night import by, film, rubber, takes
from night.drawing import extent
from night.drawing import play as lay
from night.face import numbers
from selftest_by import bad, make, ok, small_film

STOOL, BESIDE = {"floor": .36, "at": [0, .02]}, {"at": [0, -.46]}
arms = lambda front, out, bend: {f"{s} arm": {"front": front, "out": out, "bend": bend} for s in ("left", "right")}
feet = lambda x, heel=0: {f"{s} foot": {"to": ["own", x * k, 0.], "heel": heel} for s, k in (("left", 1), ("right", -1))}
pose = lambda when, what, called, **more: {"at": when, "is": what, "name": called, "pose": {"pose": "stand", **more}}
between = lambda when, share, what="between", **more: {"at": when, "is": what, "share": share, **more}
HOP = {"who": "tom", "kind": "jump", "because": "a test", "leaves": "Tom stands beside the stool", "leads": "hips", "follows": {"chest": 1, "head": 2, "arm": 1, "hand": 2, "foot": 0}, "seen": {"looks": 62, "high": 1.35},
       "things": [{"name": "stool", "box": [.36, .3, .36], "at": [0, 0], "colour": "9a7b52"}], "air": [10, 21], "without": {k: "a test" for k in ("length", "still", "breakdown", "spacing", "tail", "drawings")},
       "drawings": [pose(0, "start", "on the stool", **STOOL, head={"nod": 16}, **arms(4, 14, 22)), between(2, .3), between(4, .75),
                    pose(6, "windup", "down into the knees, arms back", **STOOL, hips={"drop": .17, "tilt": 26, "shift": [0, 0.]}, spine={"bend": 26}, head={"nod": -4}, **arms(-52, 18, 12)), between(8, .5),
                    pose(10, "key", "stretched, on its toes", **STOOL, hips={"shift": [0, .1], "tilt": 0}, spine={"bend": -8}, head={"nod": -12}, **feet(.06, 42), **arms(130, 20, 10)), between(12, .4),
                    pose(14, "extreme", "highest, knees up", at=[0, -.22], hips={"up": 1.42, "tilt": 6}, spine={"bend": 14}, head={"nod": 8}, **{"left leg": {"front": 62, "out": 6, "bend": 84, "foot": 20}, "right leg": {"front": 50, "out": 6, "bend": 84, "foot": 20}}, **arms(120, 40, 14)),
                    between(16, .3), between(18, .6, "breakdown", name="legs reach down"), between(20, .88),
                    pose(21, "contact", "toes first", **BESIDE, hips={"shift": [0, -.02], "tilt": 2}, spine={"bend": 4}, head={"nod": 6}, **feet(.075, 24), **arms(118, 44, 10)), between(23, .65),
                    pose(25, "over", "deep down", **BESIDE, hips={"drop": .24, "tilt": 30, "shift": [0, 0.]}, spine={"bend": 34}, head={"nod": 10}, **feet(.075), **arms(30, 30, 16)), between(27, .3), between(29, .6, "breakdown", name="nearly up"), between(31, .82), between(33, .95),
                    {**pose(35, "rest", "straight as a candle", **BESIDE, head={"nod": 2}, **feet(.075), **arms(4, 12, 18)), "hold": 14}]}
POST = {"right hand": {"to": ["own", -.24, .30, .95]}, **{k: v for k, v in arms(4, 12, 18).items() if k == "left arm"}}
LEANS = {"who": "tom", "kind": "other", "because": "a test", "leaves": "Tom stands there again", "leads": "hips", "follows": {"chest": 1, "head": 2, "arm": 3}, "seen": {"looks": 40, "high": 1.35}, "without": {k: "a test" for k in ("windup", "length", "still", "breakdown", "spacing", "tail", "joints")},
         "contacts": [{"part": "right hand", "on": "the post", "at": 0, "until": 24}],
         "drawings": [pose(0, "start", "one hand on a post", **POST), between(2, .4), pose(4, "extreme", "quickly into the knees", **POST, hips={"drop": .24, "tilt": 12}, spine={"bend": 12}), between(6, .5), pose(8, "over", "up again", **POST, hips={"up": .93}), between(10, .6), {**pose(12, "rest", "stands", **POST), "hold": 12}]}


def cast(home, r):
    """Tom, so and so much of rubber. None: the word is not there."""
    f = home / "cast" / "tom.json"
    q = {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if k != "rubber"}
    f.write_text(json.dumps(q if r is None else {**q, "rubber": r}), encoding="utf-8")


def alpha(box, d, k=.8, mirror=False):
    """What is painted of a drawing, on nothing: a picture with its alpha."""
    s = sk.Surface(round((box[2] - box[0]) * k), round((box[3] - box[1]) * k))
    c = s.getCanvas()
    c.clear(0)
    c.scale(k, k)
    c.translate(-box[0], -box[1])
    lay(c, by.record(d, mirror=mirror))
    return s.toarray()


def factor(d):
    """How many times as tall: 1 for a drawing that is as drawn. In the air the longest way."""
    q = d.get("rubber")
    return 1. if not q else q["k"] if "k" in q else float(np.linalg.svd(np.reshape(q["m"], (2, 3))[:, :2])[1][0])


def round_box(*drawings):
    b = np.array([d["box"] for d in drawings])
    return (*(b[:, :2].min(0) - 30), *(b[:, 2:].max(0) + 30))


def nobody_else(home, raw):
    told = json.dumps(raw)
    for r in (None, 0):
        cast(home, r)
        ok(f"\"rubber\": {'not there' if r is None else 0}: the take is handed back as it is, the same drawings", rubber.on(raw, home) is raw and takes.take(home, "tom-hops") == raw)
        takes._open.cache_clear()
    f = home / "cast" / "tom.json"
    said = lambda v: person_words.wrong({**json.loads(f.read_text(encoding="utf-8")), "rubber": v}, "tom")
    ok("the cast file takes a number from 0 to 1, and nothing else", not said(.5) and not said(0) and said(2) and said("much"), (said(.5), said(2)))
    return told


def body(home, raw, told):
    cast(home, 1)
    p = raw["people"]["tom"]
    quiet = {**raw, "people": {"tom": {**p, "smear": "off"}}}
    new = rubber.on(quiet, home)["people"]["tom"]
    D, N, rows = p["drawings"], new["drawings"], p["rows"]
    ok("the same take gives the same drawings, and stays as it was", json.dumps(rubber.on(quiet, home)["people"]["tom"]) == json.dumps(new) and json.dumps(raw) == told)
    k = [factor(d) for d in N]
    ok("it is longer when it takes off and pressed together when it lands, between .8 and 1.25", max(k) > 1.08 and min(k) < .92 and .8 <= min(k) and max(k) <= 1.25 and rows[k.index(min(k))] in (21, 23, 25), dict(zip(rows, k)))
    ok("the first drawing and the one that is held are exactly as drawn", N[0] is D[0] and N[-1] is D[-1])
    way = rubber.Way(rows, D)
    worst, foot, still, air, hand, room, boxes = 0., 0., 0., 0., 0., 0, 0.
    spots = lambda d, s: [np.array([(q.x(), q.y()) for q in (o.path.getPoint(j) for j in range(o.path.countPoints()))]).reshape(-1, 2) if o.path is not None else np.zeros((0, 2)) for o in by.record(d) if o.part == f"arm{s}"]
    for i, (a, b) in enumerate(zip(D, N)):
        if a is b:
            continue
        box = round_box(a, b)
        x, y = alpha(box, a), alpha(box, b)
        worst = max(worst, abs((y[..., 3] > 127).sum() / (x[..., 3] > 127).sum() - 1))
        e, q = extent(by.record(b)), b["box"]
        boxes = max(boxes, q[0] - e.left(), q[1] - e.top(), e.right() - q[2], e.bottom() - q[3])
        if way.ground[i]:
            stands = [f"{s} ankle" for s, q in (("left", "L"), ("right", "R")) if way.stands[q][i]]
            foot = max([foot] + [math.dist(a["joints"][n][:2], b["joints"][n][:2]) for n in stands])
            under = int((b["rubber"]["low"] + 1 - box[1]) * .8) + 1
            still = max(still, (np.abs(x[under:].astype(int) - y[under:]) > 40).any(2).sum() / max(1, (x[under:, :, 3] > 0).sum()))
        else:
            mid = lambda d: np.mean([d["joints"]["hips middle"][:2], np.mean([d["face"]["points"][n] for n in ("crown", "chin")], 0)], 0)
            air = max(air, abs(float((mid(b) - mid(a))[0])) / (a["box"][3] - a["box"][1]))
        for s, n in (("L", "left"), ("R", "right")):
            pairs = [(v, w) for v, w in zip(spots(a, s), spots(b, s)) if len(v) == len(w)]      # lines that only went along: they have as many points as before
            v, w = (np.vstack([q[j] for q in pairs]) if pairs else np.zeros((0, 2)) for j in (0, 1))
            g, h = (np.array(d["grip"][n][:2]) for d in (a, b))
            j = np.argsort(np.hypot(*(v - g).T))[:16]
            if len(j) == 16 and np.hypot(*(v[j[-1]] - g)) < 40 and g[1] < b["rubber"].get("high", 1e9):      # where the lines of the hand have gone, there its grip has to be. A hand at the ankles is bent point by point, there is nothing to compare
                m = np.linalg.lstsq(np.c_[v[j] - g, np.ones(16)], w[j], rcond=None)[0]
                hand, room = max(hand, float(np.linalg.norm(m[2] - h))), room + 1
    ok("its volume stays: the painted surface is as large as before, within 2 percent", worst < .02, worst)
    ok("the foot that stands does not move by half a point", foot <= .5, foot)
    ok("and under the ankles the picture is the same, but for two pixels in a thousand on the edge of a line", still < .002, still)
    ok("in the air it stays round its own middle", air < .02, air)
    ok("the place where the hand holds something goes with the painted hand", room > 12 and hand < .5, (hand, room))
    ok("the box holds all of it", boxes <= 0, boxes)
    i = k.index(max(k))
    reading = by.Painted("tom", N[i], p["look"], "tom", {}, False).reading
    ops = by.record(N[i])
    a, b = reading.span(ops)
    box = round_box(N[i])

    def anew():
        s = sk.Surface(round((box[2] - box[0]) * .8), round((box[3] - box[1]) * .8))
        c = s.getCanvas()
        c.clear(0)
        c.scale(.8, .8)
        c.translate(-box[0], -box[1])
        lay(c, ops[:a])
        reading.paint(c, numbers({}))
        lay(c, ops[b:])
        return s.toarray().astype(int)
    ok("the head that speaks sits where the drawn one sits, as long as that", (np.abs(anew() - alpha(box, N[i]).astype(int)) > 24).any(2).mean() < 2e-3, (np.abs(anew() - alpha(box, N[i]).astype(int)) > 24).any(2).mean())
    side = (-box[2], box[1], -box[0], box[3])
    a, b = alpha(box, N[i]).astype(int), alpha(side, N[i], mirror=True)[:, ::-1].astype(int)
    ok("laid the other way round it is the mirrored drawing", abs((a[..., 3] > 127).sum() / (b[..., 3] > 127).sum() - 1) < .01 and ((np.abs(a - b) > 60).any(2)).mean() < .01, ((np.abs(a - b) > 60).any(2)).mean())
    return D, N


def leans(home):
    """One hand on a post, and the body goes down into the knees and up again."""
    raw, said = make(home, "tom-leans", LEANS)
    p, N = raw["people"]["tom"], rubber.on(raw, home)["people"]["tom"]["drawings"]
    t = np.array([0., 2., 4., 6.])
    says = lambda on, **more: rubber.touching([{"part": "right hand", "on": on, "at": 2, **more}], t, "right").tolist()
    ok("a chart says what a hand touches, and one's own logo is not the room", says("the handle", until=4) == [False, True, True, False] and says("the paper") == [False, True, False, False] and not any(says("the logo", until=6)) and p.get("contacts") == LEANS["contacts"], (says("the handle", until=4), says("the logo", until=6), p.get("contacts")))
    old = {**raw, "people": {"tom": {k: v for k, v in p.items() if k != "contacts"}}}
    ok("a take from before asks its chart", rubber.contacts(home, "tom-leans", "tom") == LEANS["contacts"] and json.dumps(rubber.on(old, home, "tom-leans")["people"]["tom"]["drawings"]) == json.dumps(N))
    way, k, moved, other = rubber.Way(p["rows"], p["drawings"]), [factor(d) for d in N], 0., 0.
    for a, b, on in zip(p["drawings"], N, way.leans["R"]):
        if on and a is not b:
            moved = max(moved, math.dist(a["grip"]["right"][:2], b["grip"]["right"][:2]), math.dist(a["joints"]["right wrist"][:2], b["joints"]["right wrist"][:2]))
            x, y = a["grip"]["right"][:2]
            x, y = (alpha((x - 14, y - 14, x + 14, y + 14), d, 2.).astype(int) for d in (a, b))
            other = max(other, (np.abs(x - y) > 60).any(2).mean())
    ok("a hand that lies on something stays there while the body gives way, and so does its picture", way.leans["R"].sum() >= 5 and min(k) < .97 and moved < .5 and other < .05, (way.leans["R"].tolist(), [round(v, 3) for v in k], moved, other))


def edges(d, new, side, half):
    """How much of its width an arm keeps at its narrowest: the two edges of a band round shoulder, elbow and wrist, before and after. Under 0 they have changed sides."""
    g, out = rubber.go(new), [1.]
    to = (lambda p: g.arm(side, p)) if side in g.q.get("stay", ()) else g.points
    way = np.array([d["joints"][f"{rubber.SIDE[side]} {n}"][:2] for n in ("shoulder", "elbow", "wrist")], float)
    for a, b in zip(way, way[1:]):
        long = float(np.hypot(*(b - a)))
        if long < 3 * half:
            continue
        t = (b - a) / long
        n = np.array([-t[1], t[0]])
        for u in np.linspace(.12, .88, 20):
            l, r, x, y = to(a + (b - a) * u + np.array([n * half, -n * half, -2 * t, 2 * t]))
            out.append(float((l - r) @ np.array([-(y - x)[1], (y - x)[0]]) / (math.dist(x, y) + 1e-9)) / (2 * half))
    return min(out)


def folds(home, raw):
    """Both hands hold on to something while the chart pulls the body as hard as it likes: the arms of the figure must not fold up, and the hands must stay."""
    p = raw["people"]["tom"]
    holds = [{"part": f"{s} hand", "on": "the rail", "at": 0, "until": 60} for s in ("left", "right")]
    at = lambda **more: rubber.on({**raw, "people": {"tom": {**p, **more}}}, home)["people"]["tom"]["drawings"]
    wide, off, much, turns = 9., 0., 0, 0
    for tall in (.7, .8, 1.25, 1.4):
        N = at(contacts=holds, rubber={str(t): tall for t in p["rows"][1:-1]})
        for a, b in zip(p["drawings"], N):
            for s in (b.get("rubber") or {}).get("stay", ()):
                wide, much = min(wide, edges(a, b, s, .03 * p["head"])), much + 1
                off = max(off, math.dist(a["grip"][rubber.SIDE[s]][:2], b["grip"][rubber.SIDE[s]][:2]))
            turns += len((b.get("rubber") or {}).get("elbow", ()))
    ok("an arm whose hand holds on keeps 70 percent of its width and never turns inside out, however hard a chart pulls the body", much > 60 and wide > .69, (much, round(wide, 2)))
    ok("its hand stays where it is for that", off < .5 and turns > 5, (off, turns))
    p = make(home, "tom-leans", LEANS)[0]["people"]["tom"]
    D, still = p["drawings"], [i for i in np.flatnonzero(rubber.Way(p["rows"], p["drawings"]).leans["R"]) if 0 < i < len(p["rows"]) - 1]
    N = rubber.on({**raw, "people": {"tom": {**p, "contacts": [], "rubber": {str(p["rows"][i]): 1.8 for i in still}}}}, home)["people"]["tom"]["drawings"]
    gone = [i for i in still if "stay" not in N[i]["rubber"]]
    ok("a hand that only hangs still in the air goes along with the body before its arm folds up, and the arm is as slim as the body then, not slimmer", gone and min(edges(D[i], N[i], "R", .03 * p["head"]) for i in still) > .98 / 1.8 and all(D[i]["grip"]["right"][1] - N[i]["grip"]["right"][1] > 20 for i in gone),
       (len(still), len(gone), [round(edges(D[i], N[i], "R", .03 * p["head"]), 2) for i in still]))


def words(home, raw):
    p = raw["people"]["tom"]
    rows = p["rows"]
    at = lambda **more: rubber.on({**raw, "people": {"tom": {**p, **more}}}, home)["people"]["tom"]["drawings"]
    N = at(rubber={"25": .85, "29": 1.1})
    ok("a chart says how tall on a picture, and so it is", factor(N[rows.index(25)]) == .85 and factor(N[rows.index(29)]) == 1.1, [factor(N[rows.index(n)]) for n in (25, 29)])
    ok("\"rubber\": 0 in a chart: this movement stays as it was drawn", at(rubber=0) is p["drawings"])
    cast(home, .3)
    k = [factor(d) for d in at()]
    ok("\"rubber\": .3 is a person whom one must still know: .93 to 1.08, and a hard skull", .93 <= min(k) < .99 and 1.01 < max(k) <= 1.08 and not any((d.get("rubber") or {}).get("late") for d in at()), (min(k), max(k)))
    cast(home, 1)


def late(home, raw):
    p = raw["people"]["tom"]
    N = rubber.on(raw, home)["people"]["tom"]["drawings"]
    much = [abs((d.get("rubber") or {}).get("late", 0)) for d in N]
    ok("the crown comes late, never more than 8 of the hundred units of a head", .5 < max(much) <= 8, max(much))
    i = much.index(max(much))
    q = {**N[i]["rubber"], "late": 0.}
    a, b = rubber.Go(q).head, rubber.Go(N[i]["rubber"]).head
    chin = np.array([*N[i]["rubber"]["chin"], 1.])
    ok("and the chin stays on its neck", float(np.linalg.norm(a @ chin - b @ chin)) < .05, float(np.linalg.norm(a @ chin - b @ chin)))
    rows = list(range(0, 40, 2))                               # somebody runs to the right and stops on picture 16
    way = object.__new__(rubber.Way)
    way.n, way.t, way.take = len(rows), np.array(rows, float), np.full(len(rows) - 1, 2 / 24)
    x = np.minimum(np.array(rows), 16) * 14.
    v = way.late(np.stack([x, 0 * x], 1), np.tile([0., -1.], (len(rows), 1)), 1.)
    ok("the head bends back while it runs, and six pictures after the stop it is upright", 1 < max(abs(v)) <= 8 and v[7] * v[8] > 0 and all(abs(v[11:]) < 1.), np.round(v, 2).tolist())


def smear(home, raw):
    p = raw["people"]["tom"]
    rows = p["rows"]
    at = lambda **more: rubber.on({**raw, "people": {"tom": {**p, **more}}}, home)["people"]["tom"]["drawings"]
    has = lambda D: {rows[i]: "".join(sorted(d["rubber"]["smear"])) for i, d in enumerate(D) if (d.get("rubber") or {}).get("smear")}
    N, S = at(), has(at())
    ok("the arms that fly up leave a smear, never on two drawings in a row, never on the first or the held one", S and rows[0] not in S and rows[-1] not in S and not any(rows[i] in S and rows[i + 1] in S for i in range(len(rows) - 1)), S)
    i = rows.index(next(iter(S)))
    side = S[rows[i]][0]
    ops, bare = by.record(N[i]), by.record({**N[i], "rubber": {k: v for k, v in N[i]["rubber"].items() if k != "smear"}})
    first = next(j for j, o in enumerate(ops) if o.part == f"arm{side}")
    n = sum(o.part == f"arm{side}" for o in ops) - sum(o.part == f"arm{side}" for o in bare)
    fresh = [o for o in ops[first:first + n]]
    ok("three to seven strokes behind the arm, over everything that lies behind it", 3 <= n <= 8 and all(o.kind == "fill" and not o.clips for o in fresh), n)
    box = round_box(N[i])
    a = alpha(box, N[i])
    by._records.clear()
    ok("the strokes are the same every time", (a == alpha(box, N[i])).all())
    ok("a chart takes them away, or says where", not has(at(smear="off")) and has(at(smear={"23": "R"})) == {23: "R"}, (has(at(smear="off")), has(at(smear={"23": "R"}))))
    return S


def machine(home):
    """In the film: a stick in the hand that flies up."""
    (home / "things").mkdir(exist_ok=True)
    (home / "things" / "stick.py").write_text("import skia as sk\n\nHEADS = 2.\n\n\ndef draw(c, state):\n    c.frame(-30, -500, 30, 20) if hasattr(c, 'frame') else None\n    c.grip(0, 0)\n"
                                             "    c.drawRect(sk.Rect.MakeLTRB(-9, -500, 9, 20), sk.Paint(Color=0xff5a3a20, AntiAlias=True))\n    c.drawRect(sk.Rect.MakeLTRB(-30, -500, 30, -380), sk.Paint(Color=0xffc03020, AntiAlias=True))\n", encoding="utf-8")
    shot = {"shot": "1", "place": "nowhere", "frames": 40, "camera": [1920, 1080, 3840], "wind": 0, "people": [{"who": "tom", "take": "tom-hops", "stands": [1920, 1950], "blinks": False}], "things": [{"thing": "stick", "hand": "tom", "which": "right", "turns": True}]}
    takes._open.cache_clear()
    s = film.Film(home, {"title": "test", "shots": [shot]}).shots[0]
    s.arrange(.5)
    t, who = s.things[0], s.persons[0]
    apart = []
    for f in range(0, 40, 2):
        x, y, _ = t.place(f)
        g = who.at_frame("grip", f, "right")[0]
        apart.append(math.dist(s.camera.spot(x, y), g))
    ok("in the film the thing stays in the hand, whatever becomes of the body", max(apart) < .5, max(apart))
    real, seen = rubber.sweep, []
    pics = [s.picture(f, .5, [t]).toarray() for f in range(40)]
    rubber.sweep = lambda *a: None
    bare = [s.picture(f, .5, [t]).toarray() for f in range(40)]
    rubber.sweep = real
    seen = sorted({who.told["rows"][who.number(f)] for f in range(40) if (pics[f] != bare[f]).any()})
    rows = who.told["rows"]
    ok("a stick that is swung leaves strokes behind it, never on two drawings in a row", seen and not any(a in seen and b in seen for a, b in zip(rows, rows[1:])) and len(seen) < 6, seen)
    on = [f for f in range(40) if (pics[f] != bare[f]).any()]
    i = next(i for i, d in enumerate(who.told["drawings"]) if (d.get("rubber") or {}).get("smear") and rows[i + 1] - rows[i] > 1)
    a, b = (len(who.drawing(who.now(rows[i] + n)[1])[0].ops) for n in (0, 1))
    ok("strokes of a hand or a thing lie there for one picture, however long the drawing stays", a > b and all(f in rows for f in on), (a, b, on))


def main(a):
    keep = Path(a[a.index("--keep") + 1]).resolve() if "--keep" in a else None
    begun = time.time()
    with tempfile.TemporaryDirectory() as t:
        home = keep or Path(t) / "film"
        if keep and keep.exists() and any(keep.iterdir()) and not (keep / "people" / "tom.py").exists():
            print(f"CANNOT RUN: {keep} is not empty. Name a new folder")
            return 2
        small_film(home)
        by.film(home)
        raw, said = make(home, "tom-hops", HOP)
        if not raw["people"]["tom"]["drawings"]:
            print("CANNOT RUN:", said)
            return 2
        told = nobody_else(home, copy.deepcopy(raw))
        body(home, raw, told)
        leans(home)
        folds(home, raw)
        words(home, raw)
        late(home, raw)
        smear(home, raw)
        machine(home)
    print(f"ALL GOOD, {time.time() - begun:.0f} seconds" if not bad else f"{len(bad)} BAD: " + "; ".join(bad))
    return int(bool(bad))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
