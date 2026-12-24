#!/usr/bin/env python3
"""The cards of the story: does a card show what happens, does the desk save and refuse, does "Change it" reach the planner with the client's words, and is the wish gone when the storyboard was changed? About half a minute.

  selftest_desk.py [KEEPDIR]"""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
os.environ["STAGE_TURN"] = "1"
import story
from material import Material, read

bad = []


def ok(what, good, got=""):
    print(f"  {'good' if good else 'BAD '}  {what}" + ("" if good else f"   {str(got)[:400]}"), flush=True)
    good or bad.append(what)


def run(name, *a):
    r = subprocess.run([sys.executable, "-B", str(HERE / f"{name}.py"), *map(str, a)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def main():
    keep = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    work = keep or Path(tempfile.mkdtemp(prefix="desk-"))
    film = work / "film"
    shutil.copytree(HERE.parent / "assets" / "example-film", film, ignore=shutil.ignore_patterns("*.mp4", "out"), dirs_exist_ok=True)
    M = Material(film)
    names = [s["shot"] for s in M.shots()]

    print("The cards")
    code, said = run("story", "page", film)
    t = (film / "story" / "index.html").read_text(encoding="utf-8") if code == 0 else said
    ok("the page is written, with one card for each shot and one for the scene", code == 0 and re.findall(r'data-name="([^"]+)"', t) == [f"scene {M.shots()[0]['scene']}", *names], said)
    ok("every line that is spoken stands on its card", all(story.e(q["says"]) in t for s in M.shots() for q in s["says"]))
    ok("every event stands there, and its picture is a file", all(story.e(a) in t for s in M.shots() for _, a in story.events(s)) and all((film / "story" / f).exists() for f in re.findall(r'data-src="([^"]+)"', t)))
    ok("without a printed film there is no button that plays nothing", 'class="watch"' not in t)
    before = {f.name: f.stat().st_mtime_ns for f in (film / "story").glob("*.jpg")}
    run("story", "page", film)
    ok("a second call draws nothing again", before == {f.name: f.stat().st_mtime_ns for f in (film / "story").glob("*.jpg")})

    print("The desk")
    p = subprocess.Popen([sys.executable, "-B", str(HERE / "story.py"), "desk", str(film)], stdout=subprocess.PIPE, text=True)
    line = ""
    while "http" not in line and p.poll() is None:
        line = p.stdout.readline()
    host, key = re.search(r"http://([\d.:]+)/([^/]+)/", line).groups()

    def ask(method, path, body=None, **head):
        c = http.client.HTTPConnection(host, timeout=30)
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers=head)
        r = c.getresponse()
        return r.status, r.read()
    a, b = names[1], names[2]
    stamp = lambda n: re.search(rf'data-name="{n}" data-print="([^"]+)"', t)[1]
    ok("an answer is saved at once", ask("POST", f"/{key}/save", {"name": a, "choice": "change", "note": "she must not look away here", "print": stamp(a)})[0] == 200 and read(film / "story" / "decisions.json")[a]["choice"] == "change")
    ok("it is there when the page is opened again", b"she must not look away here" in ask("GET", f"/{key}/")[1])
    ok("nobody without the key gets anything, and no other file goes out", ask("GET", "/")[0] == 404 and ask("GET", f"/{key}/../film.json")[0] == 404 and ask("GET", f"/{key}/decisions.json")[0] == 404)
    ok("another page in the same browser cannot answer", ask("POST", f"/{key}/save", {"name": a, "choice": "good"}, Origin="http://evil.example")[0] == 404)
    ok("what is no shot and no decision is refused", ask("POST", f"/{key}/save", {"name": "999", "choice": "good"})[0] == 400 and ask("POST", f"/{key}/save", {"name": a, "choice": "burn it"})[0] == 400)
    ask("POST", f"/{key}/done", {})
    said = p.communicate(timeout=60)[0]
    ok("\"I am done\" closes it and prints the answers as orders", p.returncode == 1 and "she must not look away here" in said and "1 to change" in said, said)

    print("What becomes of an answer")
    code, said = run("story", "say", film, b, "out", "we have seen that")
    ok("what somebody says in the chat counts as well", "has to go" in said or "this shot to go" in said, said)
    code, said = run("line", "gate", film, "only=client")
    ok("the line names both wishes, in the client's words", "she must not look away here" in said and "we have seen that" in said and "FAULT" in said, said)
    run("line", "orders", film)
    page = next((f.read_text(encoding="utf-8") for f in (film / "out" / "line" / "orders").glob("plan-*.md") if "she must not look away here" in f.read_text(encoding="utf-8")), "")
    ok("the order for the planner carries them", "she must not look away here" in page and "You are the planner" in page)
    f = next((film / "boards").glob("*.json"))
    q = json.loads(f.read_text(encoding="utf-8"))
    whole = f.read_text(encoding="utf-8")
    cut = q["shots"][0]["stop"]
    for s in q["shots"]:
        s.update({k: s[k] + 12 for k in ("first", "stop") if s[k] >= cut and s is not q["shots"][0]}, alive=[[x[0] + 12 * (x[0] >= cut), *x[1:]] for x in s["alive"]])
    q["shots"][0]["stop"] += 12
    for s in q["lines"]:
        s.update({k: s[k] + 12 for k in ("first", "stop") if s["first"] >= cut})
    f.write_text(json.dumps(q), encoding="utf-8")
    W = story.wishes(Material(film))
    ok("another shot got longer: both still wait", [w[1] for w in W] == [a, b], W)
    q = json.loads(whole)
    one = q["shots"][0]
    mid = (one["first"] + one["stop"]) // 2
    q["shots"][:1] = [{**one, "stop": mid, "alive": [x for x in one["alive"] if x[0] < mid]}, {**one, "first": mid, "alive": [x for x in one["alive"] if x[0] >= mid]}]
    f.write_text(json.dumps(q), encoding="utf-8")
    W = story.wishes(Material(film))
    ok("a new shot before them: both wait under their new numbers", [w[1:] for w in W] == [(names[2], "change", "she must not look away here"), (names[3], "out", "we have seen that")], W)
    run("story", "say", film, names[2], "change", "and slower")
    ok("a new answer under one of them does not wipe the other", [w[3] for w in story.wishes(Material(film))] == ["and slower", "we have seen that"], story.wishes(Material(film)))
    f.write_text(whole, encoding="utf-8")
    run("story", "say", film, a, "change", "she must not look away here")
    q = json.loads(whole)
    q["shots"][1]["because"] = "she looks at him all the time"
    f.write_text(json.dumps(q), encoding="utf-8")
    W = story.wishes(Material(film))
    ok("the shot whose storyboard was changed has got its answer, the other one still waits", [w[1] for w in W] == [b], W)
    ok("its card says what was wanted and asks again", "You wanted: Change it. “she must not look away here”" in story.page(Material(film)))
    run("story", "say", film, b, "good")
    ok("nobody has a wish left: the gate finds nothing", not story.wishes(Material(film)) and "she must not" not in run("line", "gate", film, "only=client")[1])
    if not keep:
        shutil.rmtree(work)
    print(f"{'ALL GOOD' if not bad else 'BAD: ' + '; '.join(bad)}")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
