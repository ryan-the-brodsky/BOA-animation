#!/usr/bin/env python3
"""Tests places.py: the same door from two cameras, feet on the floor, who stands before whom, the warnings, the ready plans, and that the film machine can open a painting.

  selftest_places.py [--keep FOLDER] [--all]     about a minute. --all also builds every ready plan. --keep leaves the small film there"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
KIT = next(p for p in (HERE, HERE / "places") if (p / "places.py").exists())
sys.path.insert(0, str(KIT))
sys.dont_write_bytecode = True
import places as P
from places_mesh import Chance

bad = []
PLAN = {"name": "test", "kind": "room", "size": [5, 4, 2.7], "hour": "noon", "outside": "town",
        "things": [{"window": "west", "at": 2.0}, {"door": "north", "at": 3.6}, {"counter": [2.0, 2.2], "size": [1.8, .6, 1.0], "with": ["cups"]}, {"shelf": "north", "at": 1.2, "size": [1.4, .3, 2.2], "holds": ["books", "jars"]}, {"coatstand": [4.4, 1.0]}],
        "people": {"ann": {"at": [2.0, 3.0], "faces": "ben"}, "ben": {"at": [3.4, 1.6], "faces": "ann"}},
        "views": {"wide": {"from": [2.5, -2.5], "to": [2.5, 2.0], "wide": 4.8}, "side": {"from": [.4, .5], "to": [3.0, 3.0], "wide": 3.6}, "covered": {"from": [4.9, .45], "to": "ann", "wide": 3.4}}}


def ok(what, good, got=""):
    print(f"  {'ok  ' if good else 'BAD '} {what}" + ("" if good else f": {str(got)[:600]}"), flush=True)
    if not good:
        bad.append(what)


def run(*a):
    r = subprocess.run([sys.executable, "-B", str(KIT / "places.py"), *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def metres(p, c, x, y, z):
    """a point of the painting that is z metres away -> the spot in the room"""
    e = c["eye"]
    return np.array(e.at) + z * ((x - e.cx) / e.k * np.array(e.r) + (e.cy - y) / e.k * np.array(e.u) + np.array(e.f))


def numbers(p):
    sc, boxes = p.scene("noon", (2.5, 2)), []
    for view in ("wide", "side"):
        c = p.camera(view, 1920, 1080)
        far, tid = sc.who(c["eye"], np.ones(len(p.G["T"]), bool) if view == "side" else np.array([(q or "") != "people" and q is not None for q in p.layers(c)[0]])[p.G["thing"]])
        y, x = np.nonzero((tid >= 0) & (p.G["thing"][tid.clip(0)] == p.index["door"]))
        q = np.array([metres(p, c, a + .5, b + .5, far[b, a]) for a, b in zip(x[::7], y[::7])])
        boxes.append([*q.min(0), *q.max(0)])
    a, b = np.array(boxes)[:, [0, 3, 5]]
    ok("the door has the same edges, in metres, from two cameras", np.abs(a - b).max() < .03 and abs((a[0] + a[1]) / 2 - 3.6) < .03, boxes)
    c = p.camera("wide", 1920, 1080)
    s = p.put(c, (3.4, 1.6))
    floor = metres(p, c, s[0], s[1], s[2])
    ok("a mark lies on the floor", abs(floor[2]) < 1e-6 and np.allclose(floor[:2], (3.4, 1.6)), floor)
    who = np.nonzero(p.G["thing"][sc.who(c["eye"], p.G["thing"] == p.index["ben"])[1].clip(0)] == p.index["ben"])
    tid = sc.who(c["eye"], p.G["thing"] == p.index["ben"])[1]
    y, x = np.nonzero(tid >= 0)
    ok("the feet of the grey person stand there", abs(y.max() - s[1]) < 26 and abs(x[y > y.max() - 40].mean() - s[0]) < 40, (y.max(), s, len(who)))
    ok("one metre has the promised size where the camera looks", abs(c["px"] - 1920 / 4.8) < 1e-6 and abs(p.put(c, (3.5, 2.0))[0] - p.put(c, (2.5, 2.0))[0] - c["px"]) < 1e-6)


def names():
    one = P.Place(PLAN, people=False)
    two = json.loads(json.dumps(PLAN))
    two["things"].insert(2, {"plant": [.5, .5]})
    other = json.loads(json.dumps(PLAN))
    other["things"][3]["name"] = "old shelf"
    of = lambda p, n: p.G["V"][np.unique(p.G["T"][p.G["thing"] == p.index[n]])]
    a, b, c = of(one, "shelf"), of(P.Place(two, people=False), "shelf"), of(P.Place(other, people=False), "old shelf")
    ok("the same name, the same shelf, whatever else stands in the room", a.shape == b.shape and np.allclose(a, b), (a.shape, b.shape))
    ok("another name, another shelf", a.shape != c.shape or not np.allclose(a, c))
    ok("chance belongs to the name", Chance("x")() == Chance("x")() != Chance("y")())


def pictures(p):
    size = (960, 540)
    t = time.process_time()
    out, f = p.paint("wide", size, 1, people=True, say=False)
    ok("a small painting costs little", time.process_time() - t < 40, time.process_time() - t)
    order = [n for n, _ in f["layers"]]
    ok("layers from far to near, the room itself without holes", order[0] == "sky" and [a for _, a in f["layers"]] == sorted((a for _, a in f["layers"]), reverse=True) and out["back"][:, :, 3].min() == 255, f["layers"])
    ok("what stands before a person is a layer of its own", "counter" in order and dict(f["layers"])["counter"] < f["marks"]["ann"]["away"] and "in_front_of" not in f["marks"]["ann"] and f["marks"]["ben"].get("in_front_of") == "counter", f["marks"])
    ok("who looks where: ann to the right, ben to the left", f["marks"]["ann"]["seen"]["looks"] > 0 > f["marks"]["ben"]["seen"]["looks"], f["marks"])
    ok("the counter is a ledge", "counter" in f["ledges"] and f["ledges"]["counter"][1][0] < f["marks"]["ann"]["stands"][0] < f["ledges"]["counter"][1][1], f["ledges"])
    ok("every ledge has its height in metres", set(f["high"]) == set(f["ledges"]) and f["high"]["ground"] == 0 and .95 < f["high"]["counter"] < 1.1, f["high"])
    day = P.flat(out, f).mean()
    dark = {}
    for hour in p.style["hours"]:
        o, g = p.paint("wide", (480, 270), 1, say=False, hour=hour)
        dark[hour] = float(P.flat(o, g).mean())
    ok("every hour can be painted, and night is darker than noon", len(dark) == 9 and dark["night"] < .8 * dark["noon"], (dark, day))
    snow, grey = [(p.paint("wide", (480, 270), 1, say=False, hour=h)[0]["back"][-60:, :, :3].min(2) > 215).mean() for h in ("snow", "grey")]
    street = P.Place(P.shelf()["street"], people=False).paint("across", (480, 270), 1, say=False, hour="snow")[0]["ground"]
    ok("snow lies in the street and not in the room", snow < grey + .1 and (street[-40:, :, :3].min(2) > 200).mean() > .3, (snow, grey, (street[-40:, :, :3].min(2) > 200).mean()))
    ink, no = [P.Place({**PLAN, "style": {"drawing": {"line": k}}}, people=False).paint("wide", size, 1, say=False)[0]["back"][:, :, :3].astype(int) for k in ("ink", "none")]
    ok("the line can be left out", np.abs(ink - no).max() > 30 and no.mean() > ink.mean(), np.abs(ink - no).max())


def traces():
    a, b = [P.Place(PLAN, people=k, shadows=False).paint("wide", (640, 360), 1, say=False)[0]["back"] for k in (True, False)]
    ok("the grey people leave no trace in a painting", np.array_equal(a, b), np.abs(a.astype(int) - b).max())


def warnings(p):
    say = lambda view: (p.paint(view, (960, 540), 1, say=False), p.last, p.scenes[next(iter(p.scenes))])
    def words(view):
        (_, f), (c, lay, out, facts), sc = say(view)
        tid = sc.who(c["eye"], np.array([x in ("back", "ground") for x in lay])[p.G["thing"]])[1]
        return " | ".join([*p.quiet(c, out, facts, tid), *p.covered(c, out, facts)])
    ok("a coat stand before a face is reported", "coatstand covers" in words("covered"), words("covered"))
    busy = P.Place({**PLAN, "people": {"ann": {"at": [1.2, 3.2]}}, "views": {"x": {"from": [1.2, .2], "to": "ann", "wide": 2.4}}})
    p = busy
    ok("a shelf behind a head is reported", "not quiet" in words("x"), words("x"))
    calm = P.Place({**PLAN, "things": PLAN["things"][:2], "people": {"ann": {"at": [1.2, 2.6]}}, "views": {"x": {"from": [1.2, .2], "to": "ann", "wide": 2.4}}})
    p = calm
    ok("a bare wall behind a head is not", words("x") == "", words("x"))
    for what, plan in {"nothing in": {"things": [{"tabel": [1, 1]}]}, "is no wall": {"things": [{"door": "left"}]}, "does not fit": {"things": [{"door": "north", "at": .2}]}}.items():
        try:
            P.Place({**PLAN, **plan})
            got = "no word"
        except SystemExit as e:
            got = str(e)
        ok(f"a mistake in the plan is named: ... {what} ...", what in got, got)


def long_things():
    """a garden wall that runs from beside the camera to far behind the people, and a stop where the town ends"""
    plan = {"name": "stop", "kind": "street", "along": [-16, 12], "hour": "evening", "ends": {"east": "fields"}, "north": [{"gap": 19, "with": "lawn"}, {"house": "plaster", "wide": 9, "floors": 2, "blind": [0], "corners": False}],
            "south": [{"gap": 28, "with": "lawn"}], "things": [{"lowwall": [-16, 6.15], "to": [3, 6.15], "high": .5}, {"stopsign": [1, 4.67], "turn": -60}, {"bench": [.25, 5.02], "size": [1.5, .42]}],
            "people": {"ann": {"at": [0, 5], "faces": "south", "posture": "sits"}, "ben": {"at": [1.1, 3.85], "faces": "west"}}, "views": {"wide": {"from": [-3.76, .25], "to": [.56, 4.43], "wide": 4.31, "hide": ["bench"]}}}
    out, f = P.Place(plan, people=False).paint("wide", (640, 360), 1, say=False)
    ok("a long wall behind the people lies behind them", {n for n, _ in f["layers"]} <= {"sky", "far", "back", "ground"}, f["layers"])
    x, y = f["marks"]["ann"]["stands"]
    a = out["back"][:, :, :3].astype(int)
    plan["things"].pop()
    b = P.Place(plan, people=False).paint("wide", (640, 360), 1, say=False)[0]["back"][:, :, :3].astype(int)
    d = (b - a)[y - 40:y + 10, x - 90:x + 120].mean(2)
    ok("what is hidden still throws its shadow", d.max() > 12 and d.mean() > .3, (float(d.max()), float(d.mean())))


def command(home):
    ok("a plan comes from the shelf", run("new", "cafe", "shop", home)[0] == 0 and (home / "places" / "cafe.plan.json").exists())
    code, said = run("plan", "cafe", home)
    ok("the floor is drawn", code == 0 and (home / "places" / "looks" / "cafe-plan.jpg").exists(), said)
    code, said = run("views", "cafe", home)
    ok("eight cameras", code == 0 and said.count('"from"') == 8 and (home / "places" / "looks" / "cafe-views.jpg").exists(), said)
    code, said = run("paint", "cafe", "wide", home, "rain")
    f = home / "places" / "cafe_wide_rain.json"
    ok("a painting at another hour, with rain that falls", code == 0 and f.exists() and json.loads(f.read_text())["effects"][0]["effect"] == "rain", said)
    code, said = run("paint", "cafe", "nowhere", home)
    ok("an unknown view is named, with those that there are", code and "wide" in said and "Traceback" not in said, said)
    machine = next((q for q in (KIT.parent, KIT.parent / "cel-animation" / "scripts") if (q / "night" / "film.py").exists()), None)
    if not machine:
        print("  --   the film machine is not here, so it did not open the painting")
        return
    sys.path.insert(0, str(machine))
    from night import film
    from night.drawing import Canvas
    place = film.Place(home, "cafe_wide_rain")
    for n, _ in place.layers:
        place.draw[n](Canvas(), {})
    ok("the film machine opens it, layer by layer", not place.missing and place.eye and len(place.layers) >= 4, place.layers)
    table = {"title": "Test", "shots": [{"shot": "01", "place": "cafe_wide_rain", "frames": 24, "camera": [1920, 1080, 3400]}]}
    (home / "film.json").write_text(json.dumps(table))
    im = film.Film(home).shot("01").picture(8, .25).toarray()[..., :3]
    ok("and prints a frame of it", im.std() > 15, im.std())


def page():
    text = (KIT / "Places.md").read_text()
    plan = json.loads(re.search(r"^```\n(\{.*?\})\n```", text, re.S | re.M).group(1))
    out, f = P.Place(plan).paint("ann", (640, 360), 1, say=False)
    ok("the example of the page can be painted", "ann" in f["marks"] and out["back"].std() > 10, f["marks"])
    ok("what the page calls ready is on the shelf", all(n in P.shelf() for n in ("street", "park", "roof", "shop")) and {11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 10: "ten"}[len(P.shelf())] + " ready plans" in text)


def clean():
    text = {f: f.read_text() for f in [*KIT.glob("*.py"), *KIT.glob("*.md"), *KIT.glob("*.json"), *KIT.glob("*.c"), *(KIT / "shelf").glob("*.json")]}
    ok("no path of one computer", not [f.name for f, t in text.items() if f.name != Path(__file__).name and re.search(r"/(Users|home|private|tmp)/|[A-Z]:\\\\", t)])
    ok("a painting never carries letters: only the working sheets write words", [f.name for f, t in text.items() if "drawString" in t and f.name != Path(__file__).name] == ["places.py"])
    ok("the page is short", len((KIT / "Places.md").read_text().split()) <= 900, len((KIT / "Places.md").read_text().split()))
    ok("at least ten ready plans, each with people and three views", len(P.shelf()) >= 10 and all(len(q["people"]) >= 2 and len(q["views"]) >= 3 and q["name"] == n for n, q in P.shelf().items()), list(P.shelf()))


def main():
    t = time.time()
    keep = Path(sys.argv[sys.argv.index("--keep") + 1]) if "--keep" in sys.argv else None
    clean()
    page()
    names()
    p = P.Place(PLAN)
    numbers(p)
    pictures(p)
    traces()
    warnings(p)
    long_things()
    if "--all" in sys.argv:
        for n, q in P.shelf().items():
            p = P.Place(q)
            got = [(v, x) for v, c in q["views"].items() if isinstance(c["to"], str) for x in p.covered(*(lambda o: (p.last[0], *o))(p.paint(v, (640, 360), 1, say=False))) if x.startswith(c["to"])]
            ok(f"{n}: nobody's face is covered in the view made for it", not got, got)
    with tempfile.TemporaryDirectory() as d:
        command(keep or Path(d))
    print(f"\n{'ALL GOOD' if not bad else f'{len(bad)} BAD: ' + '; '.join(bad)}  ({time.time() - t:.0f} s)")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
