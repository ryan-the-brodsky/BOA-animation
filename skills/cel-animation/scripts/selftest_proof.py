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
    code, said = run("film", thin, f, home / "charts" / "ann-turns.json")
    ok("the thin plan is named, with the place and with what would help; the two others are not", code == 1 and re.search(r"LOOK ben-trips-thin: .*jumps \d\.\d heads.*very jerky.*proof\.py use", said) and "OK ben-trips:" in said and "OK ann-turns:" in said, said)
    d = json.loads((home / "proofs" / "ben-trips-thin.json").read_text())
    ok("every plan has its numbers, and more drawings make smaller jumps", d["plans"]["plan"]["jump"] > 2 * d["plans"]["ones"]["jump"] > 0 and d["plans"]["ones"]["a_second"] > 20, d["plans"])
    files = [home / "proofs" / f"ben-trips-thin{x}" for x in (".mp4", "-alone.mp4", ".jpg")]
    ok("three files for each: all plans together, the plan alone, a still", all(x.exists() and x.stat().st_size > 5000 for x in files))
    proof.use(thin, "ones")
    ok("with a drawing on every picture the same movement is smooth", proof.film(thin)["plans"]["plan"]["verdict"] == "smooth")
    turns = home / "charts" / "ann-turns-again.json"
    shutil.copy(home / "charts" / "ann-turns.json", turns)
    first = [(r["at"], r.get("share")) for r in json.loads(turns.read_text())["drawings"]]
    proof.use(turns, "keys")
    code = proof.use(turns, "twos")
    now = dict((r["at"], r.get("share")) for r in json.loads(turns.read_text())["drawings"])
    ok("drawings that were taken out and come back lie where they lay, also after the bit too far", code == 0 and all(abs((now[a] or 0) - (s or 0)) < .25 for a, s in first), (first, now))
    proof.use(thin, "keys")
    proof.film(thin)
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
    ok("the page has every movement, the worst first", code == 0 and names[0] == "ben-trips-thin" and set(names) >= {"ben-trips", "ann-turns"}, names)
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
        ok("the desk shows the page and gives a part of a film", b"DESK = true" in get(f"/{key}/")[1] and get(f"/{key}/ben-trips.mp4", Range="bytes=0-99")[0] == 206)
        no = [get("/"), get("/other/"), get(f"/{key}/../about.json"), get(f"/{key}/ben-trips.json"), get(f"/{key}/", Host="else.example"), get(f"/{key}/save", "POST", '{"name": "ben-trips", "choice": "ones"}', Origin="https://else.example"),
              get(f"/{key}/save", "POST", '{"name": "nobody", "choice": "ones"}'), get(f"/{key}/save", "POST", '{"name": "ben-trips", "choice": "delete"}'), get(f"/{key}/save", "POST", "hello")]
        ok("it refuses whoever has no key, other pages, other files, other words", all(r[0] >= 400 for r in no), [r[0] for r in no])
        get(f"/{key}/save", "POST", json.dumps(dict(name="ben-trips-thin", choice="ones", note="like a slide show")))
        ok("an answer is saved at once and is there when the page is opened again", proof.decisions(home)["ben-trips-thin"]["choice"] == "ones" and b"like a slide show" in get(f"/{key}/")[1])
        get(f"/{key}/done", "POST")
        said = p.communicate(timeout=20)[0]
        ok("it ends with \"I am done\" and says what follows", p.returncode == 1 and "every picture -> proof.py use charts/ben-trips-thin.json ones" in said and "they wrote: like a slide show" in said, said)
    finally:
        p.kill()
    f = home / "charts" / "ann-turns.json"
    f.write_text(f.read_text().replace('"because": "', '"because": "suddenly '))
    ok("a chart that was changed after its proof is asked again", "ann-turns: the chart has changed since" in run("decided", home)[1])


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
    for part in (plans, ground, page, viewer):
        part(home)
print("\n" + (f"{len(bad)} BAD: " + "; ".join(bad) if bad else "ALL GOOD"))
sys.exit(bool(bad))
