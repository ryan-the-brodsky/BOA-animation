#!/usr/bin/env python3
"""The screening page (screening.py): is every part of the film exact, is only that made again which has changed, does a note arrive by each of its three ways, does it become an order and hold up the end until it has an answer?
A small film with a number in every picture. The page itself runs in a browser engine that is on this computer (Apple's on a Mac, else a Chrome), started once for all its questions; is there none, that part is left out and it says so.
It asks for a place on the computer by itself (wait_turn.py). STAGE_LAST=1 in front lets everybody go first who draws. About a minute and a half, nothing leaves the computer.

  selftest_screening.py [--keep FOLDER] [page twice notes desk calls line machine browser]      only these pieces. CEL_BROWSER=chrome or webkit: this engine"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import contextlib
import gzip
import http.client
import io
import json
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXAMPLE = HERE.parent / "assets" / "example-film"
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
import screening
import wait_turn
import selftest as st                                          # its film: four shots, and in every picture its number, which a program can read back
from material import read

fc, np, FPS, CUTS, bad = st.fc, st.np, st.FPS, st.CUTS, []
SMALL = ["limit=0.2", "height=240"]                            # so small that seven seconds need several parts


def ok(what, good, got=""):
    print(f"  {'good' if good else 'BAD '}  {what}" + ("" if good else f"   {str(got)[:900]}"), flush=True)
    good or bad.append(what)


def quiet(f, *a):
    """-> (how it ended, what it said)"""
    with contextlib.redirect_stdout(io.StringIO()) as t:
        try:
            code = f(*a)
        except SystemExit as e:
            code = e.code
    return code, t.getvalue()


call = lambda *a: quiet(screening.main, [str(x) for x in a])
data_of = lambda out: json.loads(re.search(r'type="application/json">(.*?)</script>', (out / "index.html").read_text(encoding="utf-8"), re.S)[1])
video = lambda f: [m for _, m in fc.packets(f)]


def ff(*a):
    subprocess.run([fc.FF, "-nostdin", "-v", "error", "-y", *map(str, a)], check=True)


def film(file, other=(), tone=330):
    """The film as the film machine joins it: every shot packed by itself and then copied, so that a shot nobody has touched is the same to the last bit. other: shots that are drawn otherwise, tone: another sound."""
    d = file.parent / "strips"
    d.mkdir(exist_ok=True)
    for i, (a, b) in enumerate(zip(CUTS, CUTS[1:])):
        f = d / f"{i}{'-other' * (i in other)}.mp4"
        if not f.exists():
            st.movie(f, (st.film(x, "cup" if i in other else None) if i in other and i == 1 else np.roll(st.film(x), 0, 1) if i not in other else marked(st.film(x)) for x in range(a, b)))
    lst = d / "list.txt"
    lst.write_text("".join(f"file '{(d / (str(i) + '-other' * (i in other) + '.mp4')).as_posix()}'\n" for i in range(4)))
    ff("-f", "concat", "-safe", "0", "-i", lst, "-f", "lavfi", "-i", f"sine=f={tone}:r=48000:d={CUTS[-1] / FPS},volume=-6dB", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", file)
    return file


def marked(a):
    a[20:90, 500:600] = (40, 40, 220)
    return a


def has_mark(a):
    """Is this picture out of a shot that was drawn otherwise? In any size."""
    return bool(np.abs(a[a.shape[0] * 50 // st.H, a.shape[1] * 550 // st.W].astype(int) - (40, 40, 220)).max() < 40)


INFO = dict(title="Pic <nic> & more", chapters=[dict(at=0, name="One"), dict(at="f88", name="Two")], changes=[dict(at=["0:01.5", "f100"], text="A </script> hand")], unsure=["Is it clear?"])


def made(d, name="page", other=(), tone=330, info=INFO, *more):
    """A page of the small film -> (its folder, what the program said)"""
    (d / "film.json").write_text(json.dumps(info), encoding="utf-8")
    (d / "c.srt").write_text("1\n00:00:01,000 --> 00:00:04,500\nHello\n", encoding="utf-8")
    code, said = call(film(d / "master.mp4", other, tone), d / name, d / "film.json", *SMALL, f"captions={d / 'c.srt'}", *more)
    return d / name, code, said


# -------------------------------------------------------------------- the page
class Seen(HTMLParser):
    """Every word that stands on a page before a program runs."""
    def __init__(s, t):
        super().__init__()
        s.words, s.hide = [], 0
        s.feed(t)

    def handle_starttag(s, tag, attrs):
        s.hide += tag in ("script", "style", "title")
        s.words += [v for k, v in attrs if k in ("aria-label", "placeholder", "alt")]

    def handle_endtag(s, tag):
        s.hide -= tag in ("script", "style", "title")

    def handle_data(s, t):
        s.words += [t.strip()] if t.strip() and not s.hide else []


def page(d):
    print("The page")
    out, code, said = made(d)
    t, D = (out / "index.html").read_text(encoding="utf-8") if code == 0 else "", data_of(out) if code == 0 else {}
    P = D.get("parts", [])
    exact = all(st.read_number(a) == p["first"] + f for p in P for f, a in fc.Source(out / p["src"]).grab([0, p["count"] // 2, p["count"] - 1], 640).items())
    ok("parts under the size limit, cut at the chapter, exact to the frame", code == 0 and len(P) > 1 and 88 in [p["first"] for p in P] and exact and sum(p["count"] for p in P) == CUTS[-1] and all((out / p["src"]).stat().st_size < 200000 for p in P), said + str(P))
    S = [{s["codec_type"]: s for s in fc.Source(out / p["src"]).info["streams"]} for p in P]
    ok("each part has its own sound, from its first picture to its last", all(abs(float(s["audio"]["duration"]) - p["count"] / FPS) < .06 and abs(float(s["audio"].get("start_time", 0))) < .03 for s, p in zip(S, P)), [s["audio"]["duration"] for s in S])
    keys = [[i for i, (k, _) in enumerate(fc.packets(out / p["src"])) if k] for p in P]
    ok("every shot begins with a whole picture, so that a jump to it is quick", all(c - p["first"] in k for p, k in zip(P, keys) for c in CUTS[:-1] if 0 <= c - p["first"] < p["count"]), keys)
    ok("words are safe, captions are there, nothing is asked from outside", "Pic &lt;nic&gt; &amp; more</title>" in t and D["captions"] == [[1.0, 4.5, "Hello"]] and D["changes"][0]["at"] == [36, 100] and not re.search(r"https?://|@import|{{|src=\"//", t), said)
    ok("nothing on it says where it was made", str(Path.home()) not in t and str(d) not in t)
    ok("the cuts were found: a small picture for each of the four shots, and it is one of that shot", [s[0] for s in D["shots"]] == CUTS[:-1] and tiles(out, D) == [0, 1, 2, 3], (D["shots"], tiles(out, D)))
    ok("the scenes are the chapters", D["scenes"] == [[0, "One"], [88, "Two"]], D["scenes"])

    (d / "shots.csv").write_text("second,name,what one sees\n0,The pier,\"She waits, and it rains\"\nf40,The rope,\n0:03.6667,102,He comes\n5.42,Morning,\n", encoding="utf-8")
    (d / "shots.json").write_text(json.dumps({"scenes": [[0, "Night"], ["f130", "Day"]], "shots": [[0, "The pier", "She waits"], ["f40", "The rope", ""], ["f130", "Morning", "Gulls"]]}), encoding="utf-8")
    a, b = made(d, "csv", (), 330, {"title": "T"}, f"shots={d / 'shots.csv'}")[0], made(d, "json", (), 330, {"title": "T"}, f"shots={d / 'shots.json'}")[0]
    ok("a table of shots from a csv: second, name, what one sees", [s[:3] for s in data_of(a)["shots"]] == [[0, "The pier", "She waits, and it rains"], [40, "The rope", ""], [88, "102", "He comes"], [130, "Morning", ""]], data_of(a)["shots"])
    ok("and from a json, with scenes", [s[:3] for s in data_of(b)["shots"]] == [[0, "The pier", "She waits"], [40, "The rope", ""], [130, "Morning", "Gulls"]] and data_of(b)["scenes"] == [[0, "Night"], [130, "Day"]], data_of(b))
    home = d / "example"
    shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("line", "screening"))
    code, said = call("film", home)
    D = data_of(home / "out" / "screening") if code == 0 else {"shots": [], "scenes": [], "captions": []}
    ok("a film of this skill: names, scenes, what one sees and the captions come from its folder", [s[:2] for s in D["shots"]] == [[0, "101"], [168, "102"], [312, "103"], [456, "104"]] and D["scenes"] == [[0, "The last stop"]] and "The watch, he speaks" in D["shots"][1][2] and "Then I walk." in D["shots"][2][2] and len(D["captions"]) == 3, said + str(D["shots"]))
    import board
    about = read(home / "about.json")
    quiet(board.film, home)
    (home / "about.json").write_text(json.dumps({**about, "screening": {"line": "For you", "changes": [{"at": 1, "text": "The light"}]}}), encoding="utf-8")
    ok("the words for the page in about.json make no table old, and the film machine never meets them", not board.outdated(home) and quiet(board.film, home)[0] == 0 and "screening" not in read(home / "film.json") and call("film", home)[0] == 0 and data_of(home / "out" / "screening")["changes"] == [{"at": [24], "text": "The light"}], board.outdated(home))
    ok("the last line says how to show it", "calls" in said.splitlines()[-1] and "desk" in said.splitlines()[-1] and said.splitlines()[-1].startswith("Show it"), said)

    other = {k: f"¤{k}¤" + "".join(re.findall(r"\{\w+\}", v)) for k, v in screening.TEXTS.items()}
    out = made(d, "words", (), 330, {"title": "¤", "line": "¤", "language": "de", "texts": other, "kinds": {"hand": "¤Hand¤", "sound": "¤Ton¤"}})[0]
    t = (out / "index.html").read_text(encoding="utf-8")
    ok("every word can be another one, for a page in another language", '<html lang="de">' in t and not [w for w in Seen(t).words if "¤" not in w] and data_of(out)["kinds"] == [["hand", "¤Hand¤"], ["sound", "¤Ton¤"]], [w for w in Seen(t).words if "¤" not in w])
    code_ = re.sub(r"/\*.*?\*/|(?<=[;,{ ])// .*", "", t.rpartition("<script>")[2])
    loose = [w for w in re.findall(r"'([^'\n]*)'", code_) if re.search(r"[A-Z][a-z]+ ?[a-z]|[a-z]{3,} [a-z]{3,}", w) and w not in ("Enter", "ArrowLeft", "ArrowRight", "Arrow", "Box")]
    ok("and the program of the page brings none of its own", not loose and set(re.findall(r"\bW\.(\w+)", code_)) <= set(screening.TEXTS), loose)
    code, said = made(d, "old", (), 330, {"title": "T", "texts": {"note": "Bei", "done": "Dazu", "hint": "x", "step_back": "x"}, "colours": {"back": "#17181c", "panel": "#24262d", "button": "#3a3e49", "text": "#f3efe6", "accent": "#f2c14e"}})[1:]
    ok("a list of words and colours for the page before this one still works", code == 0 and data_of(d / "old")["texts"]["add"] == "Dazu", said)
    ok("what it does not know it names", all(made(d, "x", (), 330, {"title": "T", **q})[1] == 2 for q in ({"texts": {"pley": "x"}}, {"colours": {"back": "red"}}, {"colour": {}}, {"chapters": [{"at": "9:00", "name": "late"}]})))
    ok("colours that nobody can read are named", made(d, "grey", (), 330, {"title": "T", "colours": {"text": "#555555"}})[1] == 1)


def tiles(out, D):
    """Which shot each small picture is from, read off its number."""
    import cv2
    n, w = [], screening.SMALL
    for i in range(len(D["shots"])):
        im = cv2.imread(str(out / D["sheets"][i // 100]))
        h = im.shape[0] // max(1, -(-min(100, len(D["shots"]) - i // 100 * 100) // 10))
        r, c = divmod(i % 100, 10)
        f = st.read_number(im[r * h:(r + 1) * h, c * w:(c + 1) * w])
        n.append(sum(f >= s[0] for s in D["shots"]) - 1)
    return n


def twice(d):
    print("Made once more")
    out, code, said = made(d, "again")
    (out / "holiday.mp4").write_bytes(b"of somebody else")
    look = lambda: {f.name: f.stat().st_mtime_ns for f in out.glob("*.mp4")}
    one, D1 = look(), data_of(out)
    said = made(d, "again")[2]
    ok("nothing has changed: no part is made again", look() == one and "as they were" in said, said)
    said = made(d, "again", (), 330, {**INFO, "title": "Another title"})[2]
    ok("another title: the page is new, the parts are not", look() == one and "Another title" in (out / "index.html").read_text(encoding="utf-8"), said)
    said = made(d, "again", (3,))[2]
    two, D2 = look(), data_of(out)
    P, Q = ([(p["src"], p["first"]) for p in D["parts"]] for D in (D1, D2))
    ok("the last shot is drawn anew: only its part is new, under a new name, and the old one is gone", P[:-1] == Q[:-1] and all(one[n] == two[n] for n, _ in P[:-1]) and P[-1][0] != Q[-1][0] and not (out / P[-1][0]).exists() and "(1 new)" in said, (P, Q, said))
    last = fc.Source(out / Q[-1][0]).grab([CUTS[3] - Q[-1][1] - 1, CUTS[3] - Q[-1][1]], 640)
    ok("  and one sees the new shot in it", [has_mark(a) for a in last.values()] == [False, True], last)
    ok("what others have put into the folder stays there", (out / "holiday.mp4").exists())
    before = {p["src"]: video(out / p["src"]) for p in D2["parts"]}
    began = time.time()
    said = made(d, "again", (3,), 500)[2]
    D3 = data_of(out)
    ok("only the sound is another one: no picture is packed again", [video(out / p["src"]) for p in D3["parts"]] == [before[p["src"]] for p in D2["parts"]] and {p["src"] for p in D3["parts"]}.isdisjoint(before) and said.count("only the sound is new") == len(D3["parts"]), said)
    three = look()
    code, said = made(d, "again", (3,), 500, {**INFO, "line": "A new line"}, "page=only")[1:]
    ok("page=only writes the words and touches no part", code == 0 and look() == three and "A new line" in (out / "index.html").read_text(encoding="utf-8"), said)
    ok("  and refuses when there are none", made(d, "empty", (3,), 500, INFO, "page=only")[1] == 2)


# -------------------------------------------------------------------- the notes
def note(D, t, text, i="n1abc", **more):
    """A note as the page writes it."""
    s = next(s for s in reversed(D["shots"]) if s[0] <= t * D["fps"])
    return {"id": i, "t": t, "into": round(t - s[0] / D["fps"], 3), "shot": s[1], "print": s[3], "film": D["version"], "kind": "", "text": text, "made": f"2026-12-20T10:00:0{len(i) % 10}.000Z", "state": "here", "reply": "", **more}


def saved(out, notes, name):
    D = data_of(out)
    f = Path(os.environ["CEL_DOWNLOADS"]) / name
    f.write_text(json.dumps({"name": D["name"], "title": D["title"], "version": D["version"], "saved": "2026-12-20T11:00:00.000Z", "notes": notes}), encoding="utf-8")
    return f


def notes(d):
    print("What the client has said")
    out = made(d, "said")[0]
    D = data_of(out)
    ok("no note: nothing waits", call("notes", out)[0] == 0)
    f = saved(out, [note(D, 4.0, "Hand: \"the thumb\"\nis on the <b>wrong</b> side", "n2bbbb", kind="hand"), note(D, 1.0, "too dark", "n1aaa")], f"notes-{D['name']} (1).json")
    saved(out, [{**note(D, 1, "of another film", "n9zzzz")}], f"notes-{D['name']}-2.json")
    g = Path(os.environ["CEL_DOWNLOADS"]) / f"notes-{D['name']}-2.json"
    g.write_text(g.read_text().replace(f"\"name\": \"{D['name']}\"", "\"name\": \"another\""))
    code, said = call("notes", out)
    N = read(out / "notes.json") or []
    ok("the file that the page has saved is taken in by itself, and it says so", code == 1 and [n["id"] for n in N] == ["n1aaa", "n2bbbb"] and str(f) in said and f.exists(), said)
    ok("the notes of another film with nearly the same name stay out", "another film" not in str(N))
    ok("one note as an agent can work with it: id, time, shot, what one sees there, the words, the state, a picture", re.search(r"n2bbbb  0:04\.00  shot 3, picture 8 of it  \[new\]  Hand: \"the thumb\"\nis on the <b>wrong</b> side", said) and "picture: " in said, said)
    S = [fc.load(q["still"]) for q in json.loads(call("notes", out, "--json")[1])]
    ok("the picture is that of the moment, as large as the film", [st.read_number(a) for a in S] == [24, 96] and all(a.shape[:2] == (st.H, st.W) for a in S), [(st.read_number(a), a.shape) for a in S])
    code, said = call("notes", out)
    ok("a second time it takes nothing twice, and the client can see that it was read", "taken in" not in said and {n["state"] for n in read(out / "notes.json")} == {"read"}, said)
    ok("--json is for programs", [q["words"] for q in json.loads(call("notes", out, "--json")[1])][0] == "too dark")
    letter = f"[a comment] {D['title']}, 0:02 (shot 2, 2.50 s): Face: she looks past him\nand laughs [cel screening: note n3cccc of {D['version']}]"
    code, said = call("notes", out, letter)
    q = next((n for n in read(out / "notes.json") if n["id"] == "n3cccc"), {})
    ok("a message from the artifact is taken in as it came", q.get("text") == "Face: she looks past him\nand laughs" and q["shot"] == "2" and q["picture"] == 60 and '"path": "notes/n3cccc", "data": {"state": "read"}' in said, said)
    lst = d / "list.jsonl"
    lst.write_text("\n".join(json.dumps({"id": i, "data": {k: v for k, v in note(D, 5.5, w, i, state=s, reply=r).items() if k != "id"}, "version": 3}) for i, w, s, r in (("n4dddd", "the door", "sent", ""), ("n1aaa", "too dark", "done", "there is a lamp now"))), encoding="utf-8")
    call("notes", out, lst)
    N = {n["id"]: n for n in read(out / "notes.json")}
    ok("the list of the artifact too, with the answers that stand there already", N["n4dddd"]["shot"] == "4" and (N["n1aaa"]["state"], N["n1aaa"]["reply"]) == ("done", "there is a lamp now"), N)
    call("notes", out, f"X, 0:03 (shot 2, {83 / FPS:.3f} s): just begun [cel screening: note n7last of {D['version']}]" + "\n" + f"X, 0:03 (shot 2, {87.9 / FPS:.3f} s): {'long ' * 90}[cel screening: note n8last of {D['version']}]")
    N = {n["id"]: n for n in read(out / "notes.json")}
    ok("a time that was rounded still means its picture, and several messages may come at once", [(N[i]["picture"], N[i]["shot"]) for i in ("n7last", "n8last") if i in N] == [(83, "2"), (87, "2")], N)
    bad_ = [{"id": "../../x", "t": 1, "text": "a"}, {"id": "n5eeee", "t": float("nan"), "text": "a"}, {"id": "n6ffff", "t": 1, "text": " "}, {"id": "n7gggg", "t": "1", "text": "a"}, "x", None]
    saved(out, bad_, f"notes-{D['name']} (2).json")
    call("notes", out)
    ok("what is no note is left out, and no name of a file comes from outside", len(read(out / "notes.json")) == 6)

    code, said = call("answer", out, "n2bbbb", "done", "repaired")
    ok("\"done\" and \"meant\" want a sentence", code == 2 and call("answer", out, "n2bbbb", "meant")[0] == 2 and "at least four words" in said, said)
    ok("a word that is no answer, a note that is not there", call("answer", out, "n2bbbb", "no", "that is not so at all")[0] == 2 and call("answer", out, "someone", "read")[0] == 2)
    code, said = call("answer", out, "n2bbbb", "done", "the thumb is drawn anew")
    ok("an answer is kept, and it waits no more", "OK n2bbbb" in said and "n2bbbb" not in [n["id"] for n in screening.waiting(out)] and next(n for n in read(out / "notes.json") if n["id"] == "n2bbbb")["reply"] == "the thumb is drawn anew", said)
    ok("\"done\" about a shot that still looks the same: it is told that this is not in the film yet", code == 1 and "LOOK shot 3 still shows the very pictures" in said, said)
    code, said = call("answer", out, "n3cccc", "work", "")
    ok("for the artifact it prints the row to write", json.dumps([{"op": "merge", "path": "notes/n3cccc", "data": {"state": "work"}}]) in said, said)
    ok("  also for a note that nobody has taken in, and says that it is not kept here", (q := call("answer", out, "n8hhhh", "done", "the lamp is brighter now"))[0] == 1 and "notes/n8hhhh" in q[1] and "nothing was kept" in q[1], q)

    # the next version: the third shot is drawn anew, and a table gives new names to all of them
    old = read(out / "made.json")["version"]
    saved(out, [note(D, 6.0, "the gull", "n5iiii"), note(D, 2.0, "the cup", "n6jjjj")], f"notes-{D['name']} (3).json")
    call("notes", out)
    for f in (out / "notes").iterdir():
        f.unlink()
    (d / "new.csv").write_text("0,A\nf40,B\nf88,C\nf130,D\n")
    made(d, "said", (3,), 330, INFO, f"shots={d / 'new.csv'}")
    N = json.loads(call("notes", out, "--json")[1])
    q = {n["id"]: n for n in N}
    a = fc.load(out / "notes" / "n5iiii.jpg") if (out / "notes" / "n5iiii.jpg").exists() else None
    ok("a new version: the picture of an open note was taken before the old one went away", a is not None and st.read_number(a) == 144 and not has_mark(a), q["n5iiii"])
    ok("  and after a new print it is content", call("answer", out, "n5iiii", "done", "the gull has two wings")[0] == 0)
    ok("a note goes with its shot, also when the shots have other names now", (q["n6jjjj"]["now"] or {}).get("shot") == "B" and q["n6jjjj"]["shot"] == "2" and q["n6jjjj"]["version"] == "an earlier one", q["n6jjjj"])
    return out


# -------------------------------------------------------------------- the desk
@contextlib.contextmanager
def opened(out):
    """The desk of a page -> (its address, its key, the program)"""
    p = subprocess.Popen([sys.executable, "-B", str(HERE / "screening.py"), "desk", str(out)], stdout=subprocess.PIPE, text=True)
    try:
        host, key = re.search(r"http://([\d.:]+)/([^/]+)/", p.stdout.readline()).groups()
        yield host, key, p
    finally:
        p.kill()
        p.wait()


def ask(host, method, path, body=None, **head):
    c = http.client.HTTPConnection(host, timeout=300)
    c.request(method, path, body=json.dumps(body) if body is not None else None, headers={k.replace("_", "-"): v for k, v in head.items()})
    r = c.getresponse()
    try:
        got = r.read()
    except http.client.IncompleteRead as e:                    # fewer than it has promised
        got = e.partial
    return r.status, got, dict(r.getheaders())


def at_the_desk(d):
    print("The desk")
    out = made(d, "desk")[0]
    D, code = data_of(out), {}
    with opened(out) as (host, key, p):
        q = note(D, 2.5, "Hand: six fingers", "n1desk", kind="hand")
        ok("the page and its pictures come", ask(host, "GET", f"/{key}/")[0] == 200 and all(ask(host, "GET", f"/{key}/{f}")[0] == 200 for f in [*D["sheets"], D["poster"]]))
        code = ask(host, "POST", f"/{key}/note", q)[0]
        N = read(out / "notes.json") or []
        ok("a note is in the file at once, with its shot and picture", code == 200 and [(n["id"], n["shot"], n["picture"], n["text"], n["way"]) for n in N] == [("n1desk", "2", 60, "Hand: six fingers", "desk")], N)
        ok("and the agent who has opened the desk hears of it at once", heard(p, "NOTE n1desk"))
        ok("a wrong key gets nothing and changes nothing", ask(host, "GET", "/wrong/")[0] == ask(host, "GET", "/")[0] == ask(host, "GET", "/wrong/notes")[0] == ask(host, "POST", "/wrong/note", {**q, "id": "n2desk"})[0] == 404 and len(read(out / "notes.json")) == 1)
        ok("another page in the same browser cannot write, read or close", [ask(host, m, f"/{key}/{w}", b, Origin="http://evil.example")[0] for m, w, b in (("POST", "note", {**q, "id": "n3desk"}), ("GET", "notes", None), ("POST", "done", {}))] == [404] * 3 and len(read(out / "notes.json")) == 1 and p.poll() is None)
        ok("nor somebody who has given this computer another name", ask(host, "GET", f"/{key}/", Host="evil.example")[0] == 404)
        for _ in range(50):                                    # the picture of the note is made beside the answer
            if not (there := (out / "notes" / "n1desk.jpg").exists()):
                time.sleep(.1)
        ok("no other file goes out", there and all(ask(host, "GET", f"/{key}/{w}")[0] == 404 for w in ("made.json", "notes.json", "notes.js", "../film.json", "../master.mp4", "%2e%2e/master.mp4", str(d / "master.mp4"), "notes/n1desk.jpg", "/etc/hosts")), there)
        ok("what is no note is refused", [ask(host, "POST", f"/{key}/note", b)[0] for b in ({"id": "../x", "t": 1, "text": "a"}, {"id": "n4desk", "t": 1}, [1], "x")] == [400] * 4)
        f = out / D["parts"][0]["src"]
        b, n = f.read_bytes(), f.stat().st_size
        got = [ask(host, "GET", f"/{key}/{f.name}", Range=r) for r in ("bytes=100-199", "bytes=-50", f"bytes={n - 10}-", f"bytes={n}-")]
        ok("a film is given piece by piece, as a browser asks for it", [g[0] for g in got] == [206, 206, 206, 416] and [g[1] for g in got[:3]] == [b[100:200], b[-50:], b[-10:]] and got[0][2]["Content-Range"] == f"bytes 100-199/{n}" and ask(host, "GET", f"/{key}/{f.name}")[1] == b, [g[0] for g in got])
        big = out / "film-00000000.mp4"                        # as long as a whole evening, without taking any room
        with open(big, "wb") as h:
            h.truncate(3_000_000_000)
        M = read(out / "made.json")
        (out / "made.json").write_text(json.dumps({**M, "files": [*M["files"], big.name]}), encoding="utf-8")
        c = http.client.HTTPConnection(host, timeout=300)
        c.request("GET", f"/{key}/{big.name}", headers={"Range": "bytes=0-"})
        r = c.getresponse()
        some = r.read(30_000_000)
        held = int(subprocess.run(["ps", "-o", "rss=", "-p", str(p.pid)], capture_output=True, text=True).stdout or 0) / 1000
        c.close()
        big.unlink()
        ok("and never lies in the memory as a whole", r.status == 206 and len(some) == 30_000_000 and held < 500, f"{held:.0f} MB")
        (out / "made.json").write_text(json.dumps(M), encoding="utf-8")
        call("answer", out, "n1desk", "work", "somebody is drawing it now")
        q = json.loads(ask(host, "GET", f"/{key}/notes")[1])
        ok("an answer that is given meanwhile is on the page", q["desk"] and q["version"] == D["version"] and [(n["state"], n["reply"]) for n in q["notes"]] == [("work", "somebody is drawing it now")], q)
        ask(host, "POST", f"/{key}/note", note(D, 1, "a slip", "n5desk"))
        ok("a note can be taken back as long as nobody has read it, and no other", ask(host, "POST", f"/{key}/drop", {"id": "n5desk"})[0] == 200 and ask(host, "POST", f"/{key}/drop", {"id": "n1desk"})[0] == 400 and [n["id"] for n in read(out / "notes.json")] == ["n1desk"])
        made(d, "desk", (3,))
        ok("a new version while the desk is open: the page can know of it", json.loads(ask(host, "GET", f"/{key}/notes")[1])["version"] != D["version"] and data_of(out)["version"].encode() in ask(host, "GET", f"/{key}/")[1])
        ask(host, "POST", f"/{key}/done", {})
        said = p.communicate(timeout=300)[0]
        ok("\"I am done\" closes it and says what is to be done", p.returncode == 1 and "Hand: six fingers" in said and "1 waits for an answer" in said, said)


def heard(p, word, seconds=120):
    """Does a running program say this, without waiting for its end?"""
    there = threading.Event()

    def listen():
        for t in p.stdout:
            if word in t:
                return there.set()
    threading.Thread(target=listen, daemon=True).start()
    return there.wait(seconds)


def calls(d):
    print("As an artifact")
    out = made(d, "online")[0]
    M = read(out / "made.json")
    size = {f"film-{i}{i}{i}{i}aaaa.mp4": 25_000_000 for i in range(5)}
    for f, n in size.items():
        with open(out / f, "wb") as h:
            h.truncate(n)
    (out / "made.json").write_text(json.dumps({**M, "files": [*M["files"], *size]}), encoding="utf-8")
    call("notes", out)
    code, said = call("calls", out)
    Q = [json.loads(r) for r in said.splitlines() if r.startswith("{")]
    F = [[Path(f["path"]) for f in q["files"]] for q in Q]
    ok("every file once, no upload above 60 MB, the page in the first", code == 0 and len(Q) > 2 and all(sum(f.stat().st_size for f in L) < 60e6 for L in F) and sorted(f.name for L in F for f in L) == sorted([*M["files"], *size]) and "index.html" in [f.name for f in F[0]] and all(f["as"] == Path(f["path"]).name for q in Q for f in q["files"]), said)
    ok("a title for the first, a slug for the others", Q[0]["title"] == M["title"] and "slug" not in Q[0] and all({"slug", "base_version"} <= set(q) for q in Q[1:]), said)
    ok("nothing that is only for this computer goes online", not re.search(r"made\.json\"|notes\.js", " ".join(str(f) for L in F for f in L)))
    ok("what has to be declared: comments, and a list for the owner alone", '"comments": {}' in said and '"db": {"rules": [{"path": "", "read": "owner", "write": "owner"}]}' in said, said)
    with open(out / "film-0000aaaa.mp4", "wb") as h:
        h.truncate(31_000_000)
    ok("a file above 29 MB is refused", (q := call("calls", out))[0] == 2 and "film-0000aaaa.mp4" in q[1], q)


# -------------------------------------------------------------------- the line
def in_the_line(d):
    print("In the line")
    import cards
    import line
    from material import Material, Wrong
    (d / "stations").mkdir()
    (d / "forms").mkdir()
    for f in "00-line.json", "70-viewers.json":                # these stations and no other gate, so that this test does not change with them
        shutil.copy(HERE.parent / "assets" / "stations" / f, d / "stations")
    was, line.TABLES, cards.FORMS = (line.TABLES, cards.FORMS), d / "stations", d / "forms"
    try:
        home = d / "lined"
        shutil.copytree(EXAMPLE, home, ignore=shutil.ignore_patterns("line", "screening"))
        go = lambda *w: quiet(line.main, [w[0], str(home), *w[1:]])
        off = json.dumps({"off": {"watched": "it wants a print of today and a yes"}})
        (home / "line.json").write_text(off)
        code, said = go("done")
        ok("no page: nothing is asked, and the end says OK", code == 0 and "notes" not in line.wanted(Material(home), line.table()[1], line.words([])[0]), said)
        call("film", home)
        out = home / "out" / "screening"
        ok("a page and no note: the same", go("done")[0] == 0)
        D = data_of(out)
        saved(out, [note(D, 8.0, "Hand: the thumb is on the wrong side", "n1line", kind="hand"), note(D, 9.0, "and the watch is gone", "n2line"), note(D, 25.0, "Sound: too loud", "n3line", kind="sound")], f"notes-{D['name']}.json")
        code, said = go("done")
        ok("an open note keeps \"line done\" from saying OK, and nobody had to say that it was saved", code == 1 and "not finished" in said and "the thumb is on the wrong side" in said, said)
        go("orders")
        O = {f.stem: f.read_text(encoding="utf-8") for f in (home / "out" / "line" / "orders").glob("*.md")}
        t = O.get("drawing-102", "")
        ok("it becomes an order for whoever draws hands: the shot, the words, the picture", "You are the drawer" in t and "shot 102" in t and "Hand: the thumb is on the wrong side" in t and "and the watch is gone" in t and (m := re.search(r"Look at it: (\S+n1line\.jpg)", t)) and Path(m[1]).is_file(), sorted(O))
        ok("a note about the sound goes to the sound maker", "Sound: too loud" in O.get("sound-1-stop", ""), sorted(O))
        ok("line.py next names them too", "FAULT notes 102" in go("next")[1])
        try:
            line.verdict(home, ["notes", "102", "no", "it looks good to me"])
            got = "it was taken"
        except Wrong as e:
            got = str(e)
        ok("nobody turns down the words of the client with a verdict", "screening.py answer" in got, got)
        (home / "line.json").write_text(json.dumps({**json.loads(off), "waive": {"notes 102": "we have talked about it already"}}))
        try:
            line.own(Material(home))
            got = "it was let through"
        except Wrong as e:
            got = str(e)
        ok("  nor with a waiver", "screening.py answer" in got, got)
        (home / "line.json").write_text(off)
        for i, w in (("n1line", ("done", "the thumb is drawn anew")), ("n2line", ("meant", "he has given it to her"))):
            call("answer", out, i, *w)
        t = go("next")[1]
        ok("answered: this shot is free, the other one still waits", "notes 102" not in t and "FAULT notes 104" in t, t)
        call("answer", out, "n3line", "work", "it is being mixed again now")
        ok("\"work\" is no answer yet", go("done")[0] == 1)
        call("answer", out, "n3line", "done", "the bell is half as loud")
        code, said = go("done")
        ok("all are answered: the way is free", code == 0, said)
        r = (home / "out" / "line" / "report.md").read_text(encoding="utf-8")
        ok("and the report tells what they said and what they were told", "he has given it to her" in r and "and the watch is gone" in r, r[-900:])
        b = home / "boards" / "1-stop.json"
        q = json.loads(b.read_text(encoding="utf-8"))
        saved(out, [note(D, 8.0, "again", "n4line")], f"notes-{D['name']} (1).json")
        q["shots"][0]["because"] += ", again"
        b.write_text(json.dumps(q), encoding="utf-8")
        ok("another shot was changed meanwhile: the note still waits", go("done")[0] == 1 and "FAULT notes 102" in go("next")[1])
        take = home / "takes" / "ben-reads-watch.json.gz"
        take.write_bytes(gzip.compress(json.dumps({**json.loads(gzip.decompress(take.read_bytes())), "touched": 1}).encode()))
        t, u = go("next")[1], go("done")
        ok("its own shot is drawn anew: the note waits for the print, and the end still says no", "FAULT notes" not in t and "next: print" in t and u[0] == 1 and "waits for the print" in u[1], (t, u))
        call("film", home)                                     # as after a print
        shutil.rmtree(home / "out" / "line" / "orders")        # those of before have been handed in
        t, u, v, w = go("next")[1], go("hints")[1], go("done"), go("orders")
        ok("it is printed: somebody looks and answers, and nobody gets an order for it", "next: answer" in t and "Is it right now?" in u and "n4line" in u and v[0] == 1 and w[0] == 0 and not list((home / "out" / "line" / "orders").glob("*.md")), (t, u, w))
        call("answer", out, "n4line", "done", "it is one hand now")
        ok("and with the answer the way is free", go("done")[0] == 0, go("done")[1])
    finally:
        line.TABLES, cards.FORMS = was


# -------------------------------------------------------------------- the film machine
def machine(d):
    print("The film machine makes it by itself")
    import selftest_press as sp
    home = d / "bus"
    table = sp.small_film(home)
    cmd = lambda *a: subprocess.run([sys.executable, "-B", str(HERE / "night" / "night.py"), *map(str, a), "--wide", "320"], capture_output=True, text=True)
    r = cmd("print", home, "--room", "0", "--memory", "0")
    ok("a table without a film around it: no page", r.returncode == 0 and not (home / "out" / "screening").exists(), r.stdout + r.stderr)
    (home / "about.json").write_text(json.dumps({"title": "Ben waits", "screening": {"line": "For you", "unsure": ["Is he cold?"]}}))
    r, out = cmd("join", home), home / "out" / "screening"
    D = data_of(out) if out.exists() else {"shots": [], "unsure": []}
    ok("after a whole print the page is there, with the words of about.json", r.returncode == 0 and [s[1] for s in D["shots"]] == list("1234") and D["unsure"][0]["text"] == "Is he cold?", r.stdout + r.stderr)
    ok("and the last line says how to show it", "screening.py calls" in r.stdout.splitlines()[-1] and "screening.py desk" in r.stdout.splitlines()[-1], r.stdout)
    one = {f.name: f.stat().st_mtime_ns for f in out.glob("*.mp4")}
    r = cmd("join", home)
    ok("joined once more and nothing is new: its parts stay as they are", "as they were" in r.stdout and one == {f.name: f.stat().st_mtime_ns for f in out.glob("*.mp4")}, r.stdout + r.stderr)
    table["shots"][1]["camera"] = [1900, 1078, 3700]
    sp.write(home, table)
    r = cmd("print", home, "--room", "0", "--memory", "0")
    D = data_of(out)
    ok("a shot was printed anew: it stands under \"What changed\"", [c["at"] for c in D["changes"]] == [[10]], (r.stdout + r.stderr, D["changes"]))
    r = cmd("print", home, "2", "--again", "--room", "0", "--memory", "0")
    ok("a print of one shot makes no page", "page for the client" not in r.stdout, r.stdout)
    saved(out, [note(D, .5, "Face: he looks cold", "n1cold", kind="face")], f"notes-{D['name']}.json")
    call("notes", out)
    (home / "out" / "line" / "gates").mkdir(parents=True, exist_ok=True)      # as if the line had been at work: now a fault holds up a print
    (home / "line.json").write_text(json.dumps({"off": {"voices": "nobody speaks in this test"}}))
    r = cmd("join", home)
    ok("an open note does not hold up a print: that is how the client sees what was repaired", r.returncode == 0 and "what the client wrote still waits: shot 2" in r.stdout and "Show it" in r.stdout, r.stdout + r.stderr)
    (home / "about.json").write_text(json.dumps({"title": "Ben waits", "screening": "no, they come to the studio"}))
    r = cmd("join", home)
    ok("whoever wants no page says so once", r.returncode == 0 and "they come to the studio" in r.stdout and "Show it" not in r.stdout, r.stdout)
    (home / "about.json").write_text(json.dumps({"title": "Ben waits", "screening": {"nonsense": 1}}))
    r = cmd("join", home)
    ok("a page that cannot be made spoils no print", r.returncode == 0 and "LOOK the page for the client could not be made" in r.stdout and "nonsense" in r.stdout, r.stdout + r.stderr)


# -------------------------------------------------------------------- in a browser
SWIFT = """import WebKit
import AppKit
let a = CommandLine.arguments, app = NSApplication.shared; app.setActivationPolicy(.accessory)
let c = WKWebViewConfiguration(); c.mediaTypesRequiringUserActionForPlayback = []; c.websiteDataStore = .nonPersistent()
for k in ["hiddenPageDOMTimerThrottlingEnabled", "pageVisibilityBasedProcessSuppressionEnabled"] where c.preferences.responds(to: Selector(("_set" + k.prefix(1).uppercased() + k.dropFirst() + ":"))) { c.preferences.setValue(false, forKey: k) }
let w = WKWebView(frame: NSRect(x: 0, y: 0, width: Double(a[2])!, height: Double(a[3])!), configuration: c), u = URL(string: a[1])!
let win = NSWindow(contentRect: w.frame, styleMask: [.borderless], backing: .buffered, defer: false); win.contentView = w
// far outside of every screen, and counted as seen all the same: a hidden page gets no turn on a crowded computer
if w.responds(to: Selector(("_setWindowOcclusionDetectionEnabled:"))) { w.setValue(false, forKey: "windowOcclusionDetectionEnabled") }
win.setFrameOrigin(NSPoint(x: -20000, y: -20000)); win.orderFrontRegardless()
if u.isFileURL { w.loadFileURL(u, allowingReadAccessTo: u.deletingLastPathComponent()) } else { w.load(URLRequest(url: u)) }
let awake = ProcessInfo.processInfo.beginActivity(options: [.userInitiated, .latencyCritical], reason: "a test")
Timer.scheduledTimer(withTimeInterval: 2, repeats: true) { _ in if getppid() == 1 { exit(4) } }      // the test was stopped
DispatchQueue.main.asyncAfter(deadline: .now() + 3000) { exit(3) }
app.run()
"""
CHROMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge")
# before the page: no sound on this computer, a page that nobody sees counts as seen, faults are collected, what the page saves is caught, and it goes to the next page as soon as the test wants that
FIRST = """setInterval(() => fetch('EAR/next').then(r => r.text()).then(u => { if (u) location.href = u; }, () => {}), 300); {const {play, pause} = HTMLMediaElement.prototype; self.LATE = 0;      // LATE: a second player that takes so long to begin. Whoever stops it meanwhile has stopped it
HTMLMediaElement.prototype.pause = function () { this.stops = (this.stops || 0) + 1; return pause.call(this); };
HTMLMediaElement.prototype.play = function () { this.muted = true; const n = this.stops; return LATE && this.dataset.wait ? new Promise((yes, no) => setTimeout(() => this.stops === n ? yes() : no(new DOMException('stopped', 'AbortError')), LATE)).then(() => play.call(this)) : play.call(this); };
Object.defineProperty(document, 'hidden', {get: () => false}); self.ERR = []; addEventListener('error', e => { if (e.message) ERR.push(e.message + ' ' + e.lineno); }); addEventListener('unhandledrejection', e => ERR.push('promise ' + (e.reason?.message || JSON.stringify(e.reason))));
self.SAVED = []; const url = URL.createObjectURL; URL.createObjectURL = b => { b.text().then(t => { SAVED[0] = t; }); return url.call(URL, b); }; const click = HTMLAnchorElement.prototype.click; HTMLAnchorElement.prototype.click = function () { if (this.download) SAVED[1] = this.download; else click.call(this); };}"""
CLAUDE = """self.SENT = []; self.DOCS = {}; self.turn = null; self.push = () => turn && turn({docs: Object.entries(DOCS).map(([id, x]) => ({id, data: () => x})), metadata: {fromCache: false}});
self.claude = {use: async n => n === 'comments' ? {anchorFor: async () => ({path: '#pen', x: 1, y: 1}), canSendToClaude: async () => 'available', sendToClaude: async o => { if (o.threadId === 'th2') throw {code: 'reply_limit'}; if (/unreachable/.test(o.text)) throw {code: 'claude_unavailable'}; SENT.push(o); return {threadId: 'th' + SENT.length, commentId: 'c'}; }}
 : n === 'db' ? {doc: p => ({set: async x => { DOCS[p.split('/')[1]] = x; push(); }}), collection: () => ({onSnapshot: f => { turn = f; setTimeout(push, 50); }})} : null};"""
STEPS = """<script type="module">const g = i => document.getElementById(i), wait = ms => new Promise(r => setTimeout(r, ms)), all = q => [...document.querySelectorAll(q)], shown = () => document.querySelector('#screen video:not([data-wait])');
const until = async (f, s = 60 * SLOW) => { for (const end = Date.now() + s * 1000; Date.now() < end;) { try { if (f()) return true; } catch {} await wait(100); } return false; };
const report = (k, v) => fetch('EAR/PAGE/' + k, {method: 'POST', mode: 'no-cors', body: JSON.stringify({...v, errors: ERR})});
const write = async (kind, words, button = 'send') => { if (kind) g('kinds').querySelector(`[data-kind=${kind}]`).click(); g('words').value = words; g('words').dispatchEvent(new Event('input')); g(button).click(); await until(() => !/sending/.test(g('say').textContent)); return g('say').textContent; };
const rows = () => all('#notes li').map(li => ({at: li.querySelector('.at').textContent, words: li.querySelector('.words').textContent, state: li.querySelector('small').textContent, reply: li.querySelector('.reply')?.textContent || ''}));
try { GO } catch (e) { report('broken', {why: String(e), at: String(e.stack).slice(0, 300)}); }</script>"""


def engine(d):
    """-> (its name, a function that opens an address in it), or None"""
    want = os.environ.get("CEL_BROWSER", "")
    if want != "chrome" and sys.platform == "darwin" and shutil.which("swiftc"):
        (d / "look.swift").write_text(SWIFT)
        if subprocess.run(["swiftc", "-O", str(d / "look.swift"), "-o", str(d / "look")], capture_output=True).returncode == 0:
            return "Apple's engine", lambda url, w, h: subprocess.Popen([str(d / "look"), url, str(w), str(h)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    f = next((q for c in CHROMES if (q := shutil.which(c))), None)
    if want != "webkit" and f:
        return "Chrome", lambda url, w, h: subprocess.Popen([f, "--headless=new", f"--user-data-dir={tempfile.mkdtemp(dir=d)}", "--no-first-run", "--no-default-browser-check", "--mute-audio", "--allow-file-access-from-files", f"--window-size={w},{h}", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def in_a_browser(d):
    print("In a browser")
    if not (e := engine(d)):
        print("  (no browser engine here: what the page does in one was not tried)")
        return
    print(f"  {e[0]}")
    got, to, silent, nr, running = queue.Queue(), [], [], [0], []
    slow = min(3., max(1., os.getloadavg()[0] / (os.cpu_count() or 4))) if hasattr(os, "getloadavg") else 2.      # a computer that draws a film beside it takes its time

    class Ear(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def answer(self, text=""):
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(text.encode())

        def do_GET(self):                                      # /next: where to?
            self.answer(to.pop() if to else "")

        def do_POST(self):
            got.put((self.path[1:], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            self.answer()
    ear = ThreadingHTTPServer(("127.0.0.1", 0), Ear)
    ear.daemon_threads, ear.handle_error = True, lambda *_: None      # a browser that is closed in the middle of a word
    threading.Thread(target=ear.serve_forever, daemon=True).start()

    def told(name, seconds=150):
        """What the page of now reports under this name. A page that has fallen silent once is not waited for again."""
        end = time.time() + (2 if silent else seconds * slow)
        while time.time() < end:
            with contextlib.suppress(queue.Empty):
                k, v = got.get(timeout=max(.1, end - time.time()))
                if k in (f"{nr[0]}/{name}", f"{nr[0]}/broken"):
                    silent.extend([k] if k.endswith("broken") else [])
                    return {"broken": v} if k.endswith("broken") else v
        silent.append(name)
        return {"nothing": f"no word of {name}"}

    def acted(t, go, before=""):
        """The page with somebody who presses its buttons."""
        nr[0] += 1
        i, own = t.index("<style>"), lambda x: x.replace("EAR", f"http://127.0.0.1:{ear.server_port}").replace("PAGE", str(nr[0])).replace("SLOW", f"{slow:.1f}")
        return t[:i] + f"<script>{own(FIRST)}{before}</script>" + t[i:].replace("</body>", own(STEPS.replace("GO", go)) + "</body>")

    def visit(url):
        """One browser for all pages: it is started for the first one, and called to the next one wherever it is with its steps."""
        silent.clear()
        if running and running[0].poll() is None:
            to.append(url)
        else:
            running[:] = [e[1](url, 390, 844)]
    try:
        the_visits(d, slow, told, acted, visit)
    finally:
        for p in running:
            p.kill()
            p.wait()
        ear.shutdown()


def the_visits(d, slow, told, acted, visit):
    """Files first: a page from the net may not open a file."""
    out = made(d, "seen")[0]
    whole, D = (out / "index.html").read_text(encoding="utf-8"), data_of(out)
    second = D["parts"][1]

    def nothing_yet():
        """As if nobody had written anything."""
        shutil.rmtree(out / "notes", ignore_errors=True)
        for x in out / "notes.json", out / "notes.js", *Path(os.environ["CEL_DOWNLOADS"]).glob("notes-*.json"):
            x.unlink(missing_ok=True)

    # ---- opened as a file: it plays, over the border of two parts, marks what was seen, and gives its notes away as a file
    others = [s[3] for s in D["shots"] if s is not D["shots"][2]]
    (out / "as-file.html").write_text(acted(whole, f"""
      await until(() => shown().readyState); report('begin', {{none: g('none').textContent, clock: g('clock').textContent, news: all('.shot u').length, new_: all('.shot').findIndex(b => b.querySelector('u')), done: all('.shot.done').length, wide: document.documentElement.scrollWidth <= innerWidth, cues: shown().textTracks[0].cues.length + shown().textTracks[0].mode, finish: g('finish').hidden}});
      const ready = () => until(() => shown().readyState > 1 && !shown().seeking), still = async () => {{ if (!shown().paused) g('play').click(); await until(() => shown().paused); await ready(); }};
      g('play').click(); const over = await until(() => !shown().src.endsWith('{D["parts"][0]["src"]}') && shown().currentTime > .2); await until(() => /done/.test(all('.shot')[0].className), 5);
      report('played', {{over, clock: g('clock').textContent, first: all('.shot')[0].className, rest: g('rest').textContent, two: all('#screen video').length}}); await still();
      LATE = 2000 * SLOW; g('slow').click(); let word = '';      // slowly, so that the second player is ready in time; if it was not, once more
      for (let i = 0; i < 4 && !word; i++) {{ g('line').value = .05; g('line').oninput(); g('line').onchange(); await ready(); g('play').click(); if (await until(() => shown().ended && shown().src.endsWith('{D["parts"][0]["src"]}'), 8 * SLOW)) {{ word = g('play').textContent; g('play').click(); }} else await still(); }}
      await until(() => shown().src.endsWith('{second["src"]}')); await wait(400); report('gap', {{word, now: g('play').textContent, paused: shown().paused, at: shown().currentTime, clock: g('clock').textContent}}); LATE = 0; g('slow').click();
      const pic = () => Math.floor(shown().currentTime * {FPS} + .01), key = k => document.body.dispatchEvent(new KeyboardEvent('keydown', {{key: k, bubbles: true}}));
      all('.shot')[1].click(); await ready(); await still(); g('next').click(); await ready(); const a = g('where').textContent; g('back').click(); await ready(); const b = g('where').textContent, P = [pic()]; for (const k of ['.', '.', ',']) {{ key(k); await wait(50); await ready(); P.push(pic()); }}
      key('c'); report('moved', {{a, b, P, cc: shown().textTracks[0].mode, c2: g('cc').getAttribute('aria-pressed')}});
      all('.shot')[1].click(); await until(() => /2$/.test(g('where').textContent) && shown().currentTime > 0); const said = await write('hand', 'six fingers'); const at = g('stamp').textContent; g('send').click(); await wait(100); const empty = g('say').textContent;
      g('line').value = {CUTS[-1] / FPS} - .6; g('line').oninput(); g('line').onchange(); await ready(); g('play').click(); await until(() => shown().ended); await wait(300); const over_ = g('play').textContent; g('play').click(); await until(() => /^0:0[01] /.test(g('clock').textContent)); report('end', {{over_, clock: g('clock').textContent, paused: shown().paused}}); await still();
      g('save').click(); await until(() => SAVED[0]); report('saved', {{said, empty, file: SAVED[1], text: SAVED[0], rows: rows(), add: g('send').textContent, badge: all('.shot')[1].querySelector('em')?.textContent}});
      """, f"""localStorage.setItem('screening:{D["name"]}:version', JSON.stringify(['before', {json.dumps(others)}, []])); localStorage.setItem('screening:{D["name"]}:seen', JSON.stringify({{'{D["shots"][3][3]}': [0, 1]}}));"""), encoding="utf-8")
    visit((out / "as-file.html").as_uri())
    q = told("begin")
    ok("a page that was only opened: it says that the notes stay in this browser, and fits a phone", "stay in this browser" in q.get("none", "") and q["wide"] and q["clock"].startswith("0:00 of 0:07") and q["finish"], q)
    ok("one shot was drawn since the last visit: it is marked, and what was seen before is still seen", (q.get("news"), q.get("new_"), q.get("done")) == (1, 2, 1), q)
    ok("the captions run on the clock of their part", q.get("cues") == "1showing", q)
    q = told("played")
    ok("it plays over the border of two parts, with a second player", q.get("over") and q["two"] == 2, q)
    ok("what was watched has a bright edge, and the way to the rest is offered", "done" in q.get("first", "") and re.search(r"Seen \d+ %", q["rest"]), q)
    q = told("gap")
    ok("pause, pressed in the moment between two parts, stops the film at the next one and does not begin the old one again", (q.get("word"), q.get("now"), q.get("paused")) == ("Pause", "Play", True) and q["at"] < .5, q)
    q = told("moved")
    ok("shot by shot, and picture by picture with the keyboard", (q.get("a"), q.get("b")) == ("Two, shot 3", "One, shot 2") and [p - q["P"][0] for p in q["P"]] == [0, 1, 2, 1], q)
    ok("the captions can be taken away", (q.get("cc"), q.get("c2")) == ("hidden", "false"), q)
    q = told("end")
    ok("at the end the button says Play, and begins with the first picture", q.get("over_") == "Play" and q["clock"].startswith("0:0") and not q["paused"], q)
    q = told("saved")
    ok("a note: its word, its line and its time stand in the list and at the small picture", [r["words"] for r in q.get("rows", [])] == ["Hand: six fingers"] and "kept in this browser" in q["said"] and q["add"] == "Add" and q.get("badge") == "1", q)
    ok("an empty one is not taken", q.get("empty") == screening.TEXTS["empty"], q)
    ok("no fault in the program of the page", q.get("errors") == [], q)
    f = Path(os.environ["CEL_DOWNLOADS"]) / q.get("file", "none").replace(".json", " (1).json")
    ok("\"Save my notes\" gives a file with the name of the film", q.get("file") == f"notes-{D['name']}.json", q)
    f.write_text(q.get("text", "{}"), encoding="utf-8")
    code, said = call("notes", out)
    N = read(out / "notes.json") or [{}]
    ok("and it is taken in with its shot, its kind and its picture", code == 1 and (N[0].get("text"), N[0].get("shot"), N[0].get("kind")) == ("Hand: six fingers", "2", "hand") and 40 <= N[0]["picture"] < 88 and st.read_number(fc.load(out / "notes" / f"{N[0]['id']}.jpg")) == N[0]["picture"], said)
    call("answer", out, N[0].get("id", "none"), "done", "she has five fingers now")
    (out / "again.html").write_text(acted(whole, "await until(() => rows().length); report('again', {rows: rows()});", "localStorage.clear();"), encoding="utf-8")
    visit((out / "again.html").as_uri())
    q = told("again")
    ok("opened again, in a browser that knows nothing of it: it shows the answer", [(r["words"], r["reply"]) for r in q.get("rows", [])] == [("Hand: six fingers", "she has five fingers now")], q)

    # ---- on claude.ai, with a stand-in for Claude
    nothing_yet()
    (out / "as-artifact.html").write_text(acted(whole, """
      await until(() => /goes to Claude/.test(g('none').textContent)); await wait(300); all('.shot')[1].click(); await until(() => /2$/.test(g('where').textContent) && shown().currentTime > 0);
      const a = await write('hand', 'six fingers'), b = await write('', 'and "seven" on the left'), c = await write('', 'a third one'), d = await write('', 'unreachable just now'), long = await write('', '\\u00e4'.repeat(6000)); await wait(300);
      const first = Object.entries(DOCS).find(([, x]) => x.kind === 'hand'); DOCS[first[0]] = {...first[1], state: 'done', reply: 'she has five fingers now'}; push(); await wait(300);
      report('claude', {a, b, c, d, long, sent: SENT, docs: DOCS, rows: rows(), save: g('save').hidden, size: new TextEncoder().encode(SENT[SENT.length - 1].text).length});
      """, "localStorage.clear();" + CLAUDE), encoding="utf-8")
    visit((out / "as-artifact.html").as_uri())
    q = told("claude")
    S, docs = q.get("sent", []), q.get("docs", {})
    ok("on claude.ai a note goes to Claude at once, with film, time, shot and words", len(S) == 4 and "Claude has it" in q["a"] and re.fullmatch(r"Pic <nic> & more, 0:0\d \(shot 2, [\d.]+ s\): Hand: six fingers \[cel screening: note (n\w+) of " + D["version"] + r"\]", S[0]["text"]) and "anchor" in S[0], q)
    ok("the second one into the same thread, and into a new one when that is full", len(S) == 4 and S[1].get("threadId") == "th1" and "anchor" in S[2], S)
    ok("Claude cannot be reached: the note waits in the list, and the page says so", "not reachable" in q.get("d", "") and any(x["text"] == "unreachable just now" and x["state"] == "saved" for x in docs.values()), q.get("d"))
    ok("a very long one is cut for the comment and stays whole in the list", q.get("size", 9999) <= 4096 and "Claude has it" in q["long"] and any(len(x["text"]) == 6000 for x in docs.values()), q.get("size"))
    ok("state and answer come back out of the list", any((r["words"], r["reply"]) == ("Hand: six fingers", "she has five fingers now") and r["state"].startswith("Done") for r in q.get("rows", [])) and q["save"] and q["errors"] == [], q.get("rows"))
    code, said = call("notes", out, S[1]["text"] if len(S) > 1 else "x")
    ok("the message as it came is read by the program here", any(n["text"] == 'and "seven" on the left' and n["id"] in docs and n["way"] == "claude" for n in read(out / "notes.json") or []), said)

    # ---- the desk
    nothing_yet()
    (out / "index.html").write_text(acted(whole, """
      await until(() => !g('finish').hidden); all('.shot')[2].click(); await until(() => /3$/.test(g('where').textContent) && shown().currentTime > 0); const said = await write('face', 'he looks away', 'sendgo'); await wait(600);
      report('desk', {said, rows: rows(), none: g('none').hidden, plays: !shown().paused, send: g('send').textContent, save: g('save').hidden, wide: document.documentElement.scrollWidth <= innerWidth});
      await until(() => rows()[0].reply); report('answered', {rows: rows()});
      await write('', 'a slip'); const b = [...document.querySelectorAll('#notes li')][0].querySelector('button.quiet'); b.click(); const two = b.textContent; b.click(); await until(() => rows().length === 1); report('gone', {two, rows: rows()});
      await until(() => !g('newer').hidden); report('newer', {seen: !g('newer').hidden}); g('finish').click(); await wait(800); report('finished', {say: g('say').textContent});
      """), encoding="utf-8")
    with opened(out) as (host, key, p):
        visit(f"http://{host}/{key}/")
        q = told("desk")
        N = read(out / "notes.json") or [{}]
        ok("at the desk a note is in the file of this computer, and the film plays on", N[0].get("text") == "Face: he looks away" and N[0]["shot"] == "3" and "saved" in q.get("said", "") and q["plays"] and q["save"] and q["wide"] and q["send"] == "Send", (q, N))
        call("answer", out, N[0].get("id", "none"), "work", "somebody is at it now")
        q = told("answered")
        ok("the answer comes to the open page by itself", [(r["state"], r["reply"]) for r in q.get("rows", [])] == [("Your agent is working on it", "somebody is at it now")], q)
        q = told("gone")
        ok("a slip is taken back with two taps, here and in the file", q.get("two") == screening.TEXTS["sure"] and [r["words"] for r in q["rows"]] == ["Face: he looks away"] and len(read(out / "notes.json")) == 1, q)
        M = read(out / "made.json")
        (out / "made.json").write_text(json.dumps({**M, "version": "another0"}), encoding="utf-8")
        ok("a new version is offered, not forced", told("newer").get("seen"))
        (out / "made.json").write_text(json.dumps(M), encoding="utf-8")
        q = told("finished")
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(60 * slow)
        ok("\"I am done\" closes the desk", q.get("say") == screening.TEXTS["finished"] and p.returncode == 1 and q["errors"] == [], (q, p.returncode))


PIECES = dict(page=page, twice=twice, notes=notes, desk=at_the_desk, calls=calls, line=in_the_line, machine=machine, browser=in_a_browser)


def main(W):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))    # stopped from outside: the desk and the browser go too
    keep = Path(W.pop(W.index("--keep") + 1)).resolve() if "--keep" in W else None
    W = [w for w in W if w != "--keep"]
    if odd := set(W) - set(PIECES):
        print(f"there is no piece {', '.join(odd)}. There are: {', '.join(PIECES)}")
        return 2
    wait_turn.here("the test of the screening page")
    with tempfile.TemporaryDirectory(prefix="screening-") as t:
        d = keep or Path(t).resolve()
        d.mkdir(parents=True, exist_ok=True)
        for n, f in PIECES.items():
            if W and n not in W:
                continue
            began, os.environ["CEL_DOWNLOADS"] = time.time(), str(d / f"downloads-{n}")      # never the real folder of whoever runs this
            Path(os.environ["CEL_DOWNLOADS"]).mkdir(exist_ok=True)
            try:
                f(d)
            except (Exception, SystemExit) as e:               # what broke this piece says nothing about the others
                traceback.print_exc()
                ok(f"{n}: it came to its end", False, f"{type(e).__name__}: {e}")
            print(f"        {time.time() - began:.0f} s", flush=True)
    print("ALL GOOD" if not bad else f"BAD: {len(bad)}: " + "; ".join(bad))
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
