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
import desk
import story
from material import Material, read

bad = []
PLAY = r"""const [,, file, store, plays] = process.argv, fs = require("fs");
const html = fs.readFileSync(file, "utf8"), kept = JSON.parse(store), sent = [], L = {};
const thing = (dataset, text = "") => { const T = {}; return { dataset, textContent: text, value: "", style: {}, addEventListener: (k, f) => { (T[k] ||= []).push(f) }, fire: k => (T[k] || []).map(f => f({})), setAttribute() { }, querySelector() { }, querySelectorAll: () => [] } };
const cards = [...html.matchAll(/<article[^>]*data-name="([^"]*)" data-print="([^"]*)"/g)].map(m => { const c = thing({ name: m[1], print: m[2] }), B = ["good", "change"].map(k => thing({ choice: k }, k)), t = thing({});
  return Object.assign(c, { t, B, querySelector: q => q === "textarea" ? t : B.find(b => q.includes(`"${b.dataset.choice}"`)), querySelectorAll: () => B }) });
const parts = {}, document = { title: "one title", getElementById: k => parts[k] ||= thing({}), querySelectorAll: q => q.startsWith("article[") ? cards : [] };
const localStorage = { getItem: k => kept[k] ?? null, setItem: (k, v) => { kept[k] = v } }, fetch = (to, q) => new Promise(r => setTimeout(() => { sent.push([to, q.body && JSON.parse(q.body)]); r({ ok: true }) }, sent.length ? 1 : 60));
new Function("document", "localStorage", "fetch", "matchMedia", "IntersectionObserver", "navigator", "addEventListener", html.match(/<script>([^]*)<\/script>/)[1])(document, localStorage, fetch, () => ({}), class { observe() { } }, {}, () => { });
const read = () => cards.map(c => [c.dataset.name, c.t.value]);
const before = read();
for (const [k, what, words] of JSON.parse(plays)) { if (what === "note") { cards[k].t.value = words; cards[k].t.fire("input") } else if (what === "done") parts.done.fire("click"); else cards[k].B.find(b => b.dataset.choice === what).fire("click") }
setTimeout(() => { console.log(JSON.stringify({ before, kept, sent })); process.exit() }, 900);"""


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

    import line
    M, g = Material(film), line.table()[1]["speakers"]
    p = line.pieces(M, g)[0]
    (M.out / "gates").mkdir(parents=True, exist_ok=True)
    (M.out / "gates" / "speakers.json").write_text(json.dumps({p.key: {"weight": 2, "say": "two lines at once", "shots": [names[1]], "print": line.mark(M, g, p), "by": "program", "back": "plan"}}), encoding="utf-8")
    there = "two lines at once" in story.page(M)
    run("line", "verdict", film, "speakers", p.key, "no", "she interrupts him")
    ok("a card names what the checks have found, until somebody turns it down", there and "two lines at once" not in story.page(Material(film)))
    shutil.rmtree(film / "out")

    print("The desk")
    p = subprocess.Popen([sys.executable, "-B", str(HERE / "story.py"), "desk", str(film)], stdout=subprocess.PIPE, text=True)
    line = ""
    while "http" not in line and p.poll() is None:
        line = p.stdout.readline()
    host, key = re.search(r"http://([\d.:]+)/([^/]+)/", line).groups()

    def ask(method, path, body=None, **head):
        c = http.client.HTTPConnection(host, timeout=300)          # the desk draws shots anew before it answers: on a computer that prints a film beside it this took over 30 seconds
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers=head)
        try:
            r = c.getresponse()
            return r.status, r.read()
        except (OSError, http.client.HTTPException) as x:
            return 0, str(x).encode()
    a, b = names[1], names[2]
    stamp = lambda n: re.search(rf'data-name="{n}" data-print="([^"]+)"', t)[1]
    ok("an answer is saved at once", ask("POST", f"/{key}/save", {"name": a, "choice": "change", "note": "she must not look away here", "print": stamp(a)})[0] == 200 and read(film / "story" / "decisions.json")[a]["choice"] == "change")
    ok("it is there when the page is opened again", b"she must not look away here" in ask("GET", f"/{key}/")[1])
    ask("POST", f"/{key}/save", {"name": names[3], "choice": "good", "note": "long " * 2000})
    ok("a long note is kept to its last word", len(read(film / "story" / "decisions.json")[names[3]]["note"]) == 10000)
    ok("nobody without the key gets anything, and no other file goes out", ask("GET", "/")[0] == 404 and ask("GET", f"/{key}/../film.json")[0] == 404 and ask("GET", f"/{key}/decisions.json")[0] == 404)
    ok("another page in the same browser cannot answer", ask("POST", f"/{key}/save", {"name": a, "choice": "good"}, Origin="http://evil.example")[0] == 404)
    ok("what is no shot and no decision is refused", ask("POST", f"/{key}/save", {"name": "999", "choice": "good"})[0] == 400 and ask("POST", f"/{key}/save", {"name": a, "choice": "burn it"})[0] == 400)
    row, look = film / "film.json", lambda: [f.read_bytes() for f in sorted((film / "story").glob(f"{a}-*.jpg"))]
    now, empty = look(), json.loads(row.read_text(encoding="utf-8"))
    was = row.read_text(encoding="utf-8")
    empty["shots"][1]["people"] = []
    row.write_text(json.dumps(empty), encoding="utf-8"), ask("GET", f"/{key}/")
    gone = look()
    row.write_text(was, encoding="utf-8"), ask("GET", f"/{key}/")
    ok("a shot that changes twice while the desk is open is drawn anew both times", gone != now and look() == now)
    board, table = next((film / "boards").glob("*.json")), film / "film.json"
    was, q, r = (board.read_text(encoding="utf-8"), table.read_text(encoding="utf-8")), json.loads(board.read_text(encoding="utf-8")), json.loads(table.read_text(encoding="utf-8"))
    end = q["shots"][-1]["stop"]
    q["shots"].append({**q["shots"][-1], "first": end, "stop": end + 48, "alive": [[end + 4, "nothing more"]]})
    board.write_text(json.dumps(q), encoding="utf-8")
    code, said = ask("GET", f"/{key}/")
    ok("a page that cannot be made now says why", code == 500 and b"105" in said and b"Your answers are kept" in said, said)
    r["shots"].append({**r["shots"][-1], "shot": "105", "frames": 48})
    table.write_text(json.dumps(r), encoding="utf-8")
    code, said = ask("GET", f"/{key}/")
    ok("a shot that is new since the desk was opened can be decided as well", code == 200 and b'data-name="105"' in said and ask("POST", f"/{key}/save", {"name": "105", "choice": "good"})[0] == 200, code)
    board.write_text(was[0], encoding="utf-8"), table.write_text(was[1], encoding="utf-8")
    ask("POST", f"/{key}/done", {})
    said = p.communicate(timeout=60)[0]
    ok("\"I am done\" closes it and prints the answers as orders", p.returncode == 1 and "she must not look away here" in said and "1 to change" in said, said)

    two = work / "two"
    two.mkdir(exist_ok=True)
    P = [subprocess.Popen([sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import desk; [desk.keep({str(two)!r}, f'{w}-{{i}}', 'good', '', '') for i in range(80)]"], stderr=subprocess.DEVNULL) for w in "ab"]
    codes = [p.wait() for p in P]
    try:
        kept = len(desk.decisions(two))
    except ValueError as x:
        kept = f"the file is broken: {x}"
    ok("two desks at once lose no answer", codes == [0, 0] and kept == 160, (codes, kept))

    if node := shutil.which("node"):
        def play(cards, plays, store=None, kept=None):
            """The page as a browser runs it, without a browser."""
            (work / "play.js").write_text(PLAY, encoding="utf-8")
            (work / "play.html").write_text(desk.page("T", "", "".join(f'<article data-name="{n}" data-print="{p}"></article>' for n, p in cards), "story", kept), encoding="utf-8")
            r = subprocess.run([node, str(work / "play.js"), str(work / "play.html"), json.dumps(store or {}), json.dumps(plays)], capture_output=True, text=True)
            return json.loads(r.stdout) if r.returncode == 0 else {"before": r.stderr, "kept": {}, "sent": []}
        q = play([("101", "p")], [[0, "change"], [0, "note", "she must cry"], [0, "done"]], kept={})
        ok("a note is saved also when \"I am done\" is pressed right after the last letter", [x[0] for x in q["sent"]][-2:] == ["save", "done"] and q["sent"][-2][1]["note"] == "she must cry", q)
        one = play([("101", "p")], [[0, "note", "of the first scene"]])["kept"]
        two = play([("201", "q")], [[0, "note", "of the second"]], one)["kept"]
        ok("published pages with one title keep each other's answers", play([("101", "p"), ("201", "q")], [], two)["before"] == [["101", "of the first scene"], ["201", "of the second"]], two)
        ok("a shot that was changed since does not come with the old answer", play([("101", "new")], [], one)["before"] == [["101", ""]])
    else:
        print("  (no node here: what the page does in a browser was not tried)")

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
    was, q = f.read_text(encoding="utf-8"), json.loads(f.read_text(encoding="utf-8"))
    run("story", "say", film, names[0], "out"), run("story", "say", film, names[2], "change", "he must cry here")
    cut = q["shots"].pop(0)["stop"]
    for x in q["shots"] + (L := [x for x in q["lines"] if x["first"] >= cut]):
        x["first"], x["stop"] = x["first"] - cut, x["stop"] - cut
    for x in q["shots"]:
        x["alive"] = [[t[0] - cut, *t[1:]] for t in x["alive"]]
        if x.get("move"):
            x["move"] = [t - cut for t in x["move"]]
    f.write_text(json.dumps({**q, "lines": L}), encoding="utf-8")
    W = story.wishes(Material(film))
    ok("a shot is left out and the others move up: what was wanted of the third is wanted of the second now", [(w[1], w[3]) for w in W] == [(names[1], "he must cry here")], W)
    run("story", "say", film, names[2], "good")
    ok("and it still is when somebody answers about the shot that has its old number", [w[1] for w in story.wishes(Material(film))] == [names[1]], story.wishes(Material(film)))
    run("story", "say", film, names[1], "good")
    desk.keep(film / "story", names[2], "out", "no, away with it", story.stamp(Material(film), Material(film).shot(names[1])))
    ok("a window that was open before the numbers changed: the last word counts, not the number", [w[1:] for w in story.wishes(Material(film))] == [(names[1], "out", "no, away with it")], story.wishes(Material(film)))
    f.write_text(was, encoding="utf-8")
    if not keep:
        shutil.rmtree(work)
    print(f"{'ALL GOOD' if not bad else 'BAD: ' + '; '.join(bad)}")
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main())
