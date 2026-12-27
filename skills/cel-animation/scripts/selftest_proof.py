#!/usr/bin/env python3
"""proof.py: does a thin plan look thin, does a better one help, does the page show the worst first, does the desk save and refuse, and is an outside viewer really asked blind? About a minute.

  selftest_proof.py [KEEPDIR]"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import http.client
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ["STAGE_TURN"] = "1"                                 # a test that waits for itself waits for ever
import chart
import proof

bad = []


def ok(what, good, got=""):
    print(f"  {'good' if good else 'BAD '}  {what}" + ("" if good else f"   {str(got)[:400]}"), flush=True)
    good or bad.append(what)


def run(*a):
    r = subprocess.run([sys.executable, "-B", str(HERE / "proof.py"), *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def plans(home):
    print("A plan and its neighbours")
    f = home / "charts" / "ben-trips.json"
    subprocess.run([sys.executable, "-B", str(HERE / "chart.py"), "new", "trips and falls", "ben-trips", "ben", str(home)], capture_output=True)
    c = json.loads(f.read_text())
    f.write_text(chart.text({**c, "because": "his toe is caught", "leaves": "he lies there"}))
    thin = f.with_name("ben-trips-thin.json")
    shutil.copy(f, thin)
    was = {n: len(json.loads(x.read_text())["drawings"]) for n, x in (("full", f), ("thin", thin))}
    proof.use(thin, "keys")
    few = json.loads(thin.read_text())["drawings"]
    ok("the plan of the key drawings alone has far fewer, and every key is still there", len(few) < was["thin"] / 3 and {r["at"] for r in c["drawings"] if r["is"] in chart.KEYS} <= {r["at"] for r in few}, few)
    code, said = run("film", thin, home / "charts" / "ann-turns.json")
    ok("the thin plan is named, with the place and with what would help; the other one is not", code == 1 and re.search(r"LOOK ben-trips-thin: .*jumps \d\.\d heads.*very jerky.*proof\.py use", said) and "OK ann-turns:" in said, said)
    d = json.loads((home / "proofs" / "ben-trips-thin.json").read_text())
    ok("every plan has its numbers, and more drawings make smaller jumps", d["plans"]["plan"]["jump"] > 2 * d["plans"]["ones"]["jump"] > 0 and d["plans"]["ones"]["a_second"] > 20, d["plans"])
    files = [home / "proofs" / f"ben-trips-thin{x}" for x in (".mp4", "-alone.mp4", ".jpg")]
    ok("three files for each: all plans together, the plan alone, a still", all(x.exists() and x.stat().st_size > 5000 for x in files))
    proof.use(thin, "ones")
    q = proof.bodies(thin)
    ok("with a drawing on every picture the same movement is smooth", proof.numbers(q, proof.plans(q)["plan"])["verdict"] == "smooth")
    for name, thinner, better in (("ann-turns", "keys", "studio"), ("ben-reads-watch", None, "ones")):
        again = home / "charts" / f"{name}-again.json"
        shutil.copy(home / "charts" / f"{name}.json", again)
        thinner and proof.use(again, thinner)
        way = lambda: next(iter(proof.ways(proof.bodies(again)).values()))
        old, few = way(), len(json.loads(again.read_text())["drawings"])
        code, new, many = proof.use(again, better), way(), len(json.loads(again.read_text())["drawings"])
        gone = np.array([np.linalg.norm(new[t] - old[t], axis=1) for t in old if t in new])
        ok(f"{name}: more drawings, and the same movement", code == 0 and many > 1.5 * few and gone[:, :3].max() < .06 and np.median(gone.max(1)) < .03, (code, few, many, gone[:, :3].max(), np.median(gone.max(1))))
        again.unlink()
    proof.use(thin, "keys")
    print("Studio quality by itself")
    twos = home / "charts" / "ben-trips-twos.json"
    shutil.copy(f, twos)
    c = json.loads(twos.read_text())
    proof.write_plan(twos, c, set(range(0, 200, 2)), proof.bodies(twos))
    q = proof.bodies(twos)
    own = proof.plans(q)["plan"]
    before, after = proof.numbers(q, own), proof.numbers(q, proof.studio(q, own))
    ok("a fast fall on every second picture gets more drawings, and is smooth with them", before["verdict"] == "a little jerky" and after["verdict"] == "smooth" and 4 < after["drawings"] - before["drawings"] < 16, (before, after))
    small = home / "watch"                                     # a drawing on the way that says something about a hand is no key: the way does not begin at 0 again behind it
    shutil.copytree(Path(__file__).resolve().parents[1] / "assets" / "example-film", small, ignore=shutil.ignore_patterns("out", "takes", "places"))
    f_ = small / "charts" / "ben-reads-watch.json"
    d = json.loads(f_.read_text())
    k = next(i for i, (r, z) in enumerate(zip(d["drawings"], d["drawings"][1:])) if "share" in r and "share" in z and z["share"] - r["share"] > .05 and z["at"] - r["at"] > 1)
    for r in d["drawings"][k:k + 2]:
        r["pose"] = {"left hand": {"to": ["own", .1, .2, 1.], "shape": "relaxed"}}
    f_.write_text(json.dumps(d))
    t_, low_, high_ = d["drawings"][k]["at"] + 1, *(r["share"] for r in d["drawings"][k:k + 2])
    proof.write_plan(f_, d, {*(r["at"] for r in d["drawings"]), t_}, proof.bodies(f_))
    new_ = next(r for r in json.loads(f_.read_text())["drawings"] if r["at"] == t_)
    ok("a new drawing lies between its two neighbours, also when these say something about a hand", low_ < new_["share"] < high_, (low_, new_, high_))
    was = twos.read_text()
    twos.write_text(was.replace('"because"', '"without": {"drawings": "an old film that jerks"},\n "because"', 1) if '"without"' not in was else was.replace('"without": {', '"without": {"drawings": "an old film that jerks", ', 1))
    ok("not for whoever says why", proof.settle(twos) == 0)
    twos.write_text(was)
    r = subprocess.run([sys.executable, "-B", str(HERE / "chart.py"), "take", str(twos)], capture_output=True, text=True)
    ok("nobody has to think of it: before a take is made they are written into the chart", "more where the body is fast" in r.stdout and len(json.loads(twos.read_text())["drawings"]) > len(json.loads(was)["drawings"]) + 4, r.stdout + r.stderr)
    twos.unlink()
    calm = {n: (home / "charts" / f"{n}.json").read_text() for n in ("ann-stands-up", "ann-turns", "ben-reads-watch")}
    ok("a calm movement gets none, and a pause stays a pause", all(proof.settle(home / "charts" / f"{n}.json") == 0 and (home / "charts" / f"{n}.json").read_text() == t for n, t in calm.items()))
    slow = proof.bodies(home / "charts" / "ann-stands-up.json")
    says = {k: proof.numbers(slow, sorted(set(slow["T"][::k]) | {slow["T"][-1]}))["verdict"] for k in (8, 3, 2, 1)}
    ok("a slow movement: small jumps are not enough, three or eight drawings a second are seen one by one, twelve are not", says == {8: "very jerky", 3: "a little jerky", 2: "smooth", 1: "smooth"}, says)


def ground(home):
    print("The picture itself")
    q = proof.bodies(home / "charts" / "ben-trips.json")
    box, k = proof.frame(q)
    worst = 0
    for t in q["T"][::6]:
        p = q["P"]["ben"][t]
        im = proof.paint(q, t, box, k).astype(int)
        low = min(p.P[f"foot.{x}"][2] for x in "LR")
        shade = np.abs(im - (np.array(proof.FLOOR) * .70).astype(int)).sum(-1) < 12
        body = np.abs(im[..., 0] - im[..., 2]) > 8
        if low < p.b.J["foot.L"][2] + .03 and shade.any() and body.any():      # a foot is down: then the shadow begins at the foot. Once a figure hung thirty centimetres in the air for two whole tests, a viewer said so 28 times, and we had measured the model and not the picture
            worst = max(worst, np.nonzero(shade.any(1))[0].min() - np.nonzero(body.any(1))[0].max())
    ok("whoever has a foot on the ground stands on his own shadow", worst < 12, worst)


def page(home):
    print("The page and the desk")
    code, said = run("page", home)
    text = (home / "proofs" / "index.html").read_text()
    names = re.findall(r'data-name="([^"]+)"', text)
    ok("the page has every movement, the worst first", code == 0 and names[0] == "ben-trips-thin" and set(names) == {"ben-trips-thin", "ann-turns"}, names)
    ok("nothing on it comes from the internet", not re.search(r'(src|href)="https?:', text) and "{{" not in text)
    code, said = run("decided", home)
    ok("nobody has decided: a jerky plan does not pass by itself, a smooth one does", code == 1 and "ben-trips-thin: nobody has decided, and it is very jerky" in said and "ann-turns: nobody has decided, and the numbers are good" in said, said)
    p = subprocess.Popen([sys.executable, "-B", str(HERE / "proof.py"), "desk", str(home)], stdout=subprocess.PIPE, text=True)
    try:
        port, key = re.search(r"127\.0\.0\.1:(\d+)/([^/]+)/", p.stdout.readline()).groups()

        def get(path, method="GET", body=None, **h):
            c = http.client.HTTPConnection("127.0.0.1", int(port), timeout=9)
            c.request(method, path, body, h)
            r = c.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        ok("the desk shows the page and gives a part of a film", b"DESK = true" in get(f"/{key}/")[1] and get(f"/{key}/ann-turns.mp4", Range="bytes=0-99")[0] == 206)
        odd = "an odd #1 \u00fcber.mp4"
        shutil.copy(home / "proofs" / "ann-turns.mp4", home / "proofs" / odd)
        ok("a movement with spaces and other letters in its name is shown as well", get(f"/{key}/{proof.table.quote(odd)}")[0] == 200 and get(f"/{key}/..%2Fout.jpg")[0] == 404)
        no = [get("/"), get("/other/"), get(f"/{key}/../about.json"), get(f"/{key}/ann-turns.json"), get(f"/{key}/", Host="else.example"), get(f"/{key}/save", "POST", '{"name": "ann-turns", "choice": "ones"}', Origin="https://else.example"),
              get(f"/{key}/save", "POST", '{"name": "nobody", "choice": "ones"}'), get(f"/{key}/save", "POST", '{"name": "ann-turns", "choice": "delete"}'), get(f"/{key}/save", "POST", "hello")]
        ok("it refuses whoever has no key, other pages, other files, other words", all(r[0] >= 400 for r in no), [r[0] for r in no])
        get(f"/{key}/save", "POST", json.dumps(dict(name="ben-trips-thin", choice="ones", note="like a slide show")))
        ok("an answer is saved at once and is there when the page is opened again", proof.decisions(home)["ben-trips-thin"]["choice"] == "ones" and b"like a slide show" in get(f"/{key}/")[1])
        get(f"/{key}/done", "POST")
        said = p.communicate(timeout=20)[0]
        ok("it ends with \"I am done\" and says what follows", p.returncode == 1 and "every picture -> proof.py use charts/ben-trips-thin.json ones" in said and "they wrote: like a slide show" in said, said)
    finally:
        p.kill()
    f = home / "charts" / "ann-turns.json"
    was = f.read_text()
    f.write_text(was.replace('"because": "', '"because": "suddenly '))
    ok("a chart that was changed after its proof is asked again", "ann-turns: the chart has changed since" in run("decided", home)[1])
    f.write_text(was)


def again(home):
    print("After the answer")
    f = home / "charts" / "ben-trips-thin.json"
    d = next(d for d in proof.proofs(home) if d["name"] == f.stem)
    proof.table.keep(home / "proofs", f.stem, "ones", "like a slide show", d["chart"])
    ok("the order stands", "proof.py use charts/ben-trips-thin.json ones" in run("decided", home)[1])
    was, old = f.read_text(), (home / "proofs" / f"{f.stem}.json").read_text()
    run("use", f, "ones")
    (home / "proofs" / f"{f.stem}.json").write_text(json.dumps({**json.loads(old), "chart": proof.chart.stamp(f)}))      # proved again
    ok("the plan was used and proved again: the order is done", "proof.py use" not in run("decided", home)[1] and "slide show" not in proof.page(home, desk=True), run("decided", home)[1])
    f.write_text(was), (home / "proofs" / f"{f.stem}.json").write_text(old)


def viewer(home):
    print("An outside viewer")
    seen = home / "seen.txt"
    pretend = home / "viewer.py"
    pretend.write_text(f"""import os, sys, json
open({str(seen)!r}, "a").write(os.getcwd() + " " + " ".join(sorted(os.listdir("."))) + " " + sys.argv[1].replace(chr(10), " ") + chr(10))
print('Here it is: ' + json.dumps(dict(positions=5, movement="very jerky", approve=False, why="It jumps from pose to pose.")))""")
    c = dict(name="pretend", maker="Somebody", on=True, how="command", command=[sys.executable, str(pretend), "{prompt}"], say="Open it as a VIDEO with a frame rate of 12 frames per second (VideoOptions with FPS 12).", views=["clip"], price=1, at_once=1, minutes=1)
    (home / "critics.json").write_text(json.dumps(dict(budget="small", critics=[c], who=dict(clip=["pretend"]))))
    code, said = run("ask", home)
    ok("nothing is sent without --send", code == 1 and "nothing was sent" in said and not seen.exists(), said)
    code, said = run("ask", home, "--send")
    asked = seen.read_text()
    ok("then every proof is asked once", code == 1 and len(asked.splitlines()) == len([d for d in proof.proofs(home) if not d["old"]]) and "very jerky, 5 positions" in said, said)
    ok("blind: no name of a movement, no plan and no number of drawings in what the viewer gets", not re.search(r"trips|ben-|ann-|\bthin\b|on ones|on twos", asked) and "film.mp4" in asked, asked[:300])
    ok("and it is told to look at every picture, not at every second one", "24 frames per second" in asked and "FPS 24" in asked and "12 frames" not in asked)
    ok("numbers and viewer disagree: then somebody has to look at the clip itself", "The numbers say smooth: look at the clip itself" in said, said)
    ok("\"a little jerky\" is no fault where the numbers are good, \"very jerky\" always is", [proof.weigh(a, b)[0] for a, b in (("smooth", "smooth"), ("a little jerky", "smooth"), ("a little jerky", "a little jerky"), ("very jerky", "smooth"))] == [True, True, False, False])
    run("page", home)
    ok("the page tells what the viewer said", "Somebody watched it without knowing the plan: very jerky" in (home / "proofs" / "index.html").read_text())


with tempfile.TemporaryDirectory() as d:
    home = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(d) / "film"
    shutil.copytree(HERE.parent / "assets" / "example-film", home, ignore=shutil.ignore_patterns("out"))
    for part in (plans, ground, page, again, viewer):
        part(home)
print("\n" + (f"{len(bad)} BAD: " + "; ".join(bad) if bad else "ALL GOOD"))
sys.exit(bool(bad))
