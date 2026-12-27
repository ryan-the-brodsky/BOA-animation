#!/usr/bin/env python3
"""The outside viewer is a switch in about.json, or once for a whole series in the line.json above its films, and the line calls it by itself (watch.py, gates/watched.py). Some seconds; the critic is a small program of this test, nothing
leaves the computer."""
if __name__ == "__main__":
    import right_python; right_python.go()
import contextlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import filmcheck
import line
import outside
import outsider
import viewers
import watched
from material import Material, Piece, Wrong, allowed, read

bad = 0


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {more}" if not yes else ""))


CRITIC = '''import sys, pathlib
here = pathlib.Path(sys.argv[1]); n = pathlib.Path(sys.argv[2]); n.write_text(str(int(n.read_text() or 0) + 1) if n.exists() else "1")
assert (here / "film.mp4").stat().st_size > 1000 and "Do not be polite" in (here / "sent.txt").read_text()
print("""Here is my answer:
{"story": "A square gets a neighbour.", "unclear": "why", "bothers": [
 {"from": "0:01.5", "to": 2.0, "sense": "picture", "seen": "her thumb sticks straight up", "why": "nobody holds a stick so", "cure": "close it", "how_much": 3, "sure": 3},
 {"from": 2.5, "to": 2.6, "sense": "sound", "seen": "the door makes no sound", "how_much": 2, "sure": 2},
 {"sense": "picture", "seen": "something, somewhere"}], "one": "the thumb"}""")
'''

with tempfile.TemporaryDirectory() as t:
    home, count = Path(t) / "film", Path(t) / "count"
    home.mkdir()
    (Path(t) / "critic.py").write_text(CRITIC)
    subprocess.run([filmcheck.FF, "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=24:d=4", "-f", "lavfi", "-i", "sine=f=300:d=4", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(home / "film.mp4")], check=True)
    (home / "shots.csv").write_text("shot,first,stop,scene,says\n1,0,48,a,\n2,48,96,a,\n")
    about = lambda **w: (home / "about.json").write_text(json.dumps({"movie": "film.mp4", **w}))
    critics = lambda command: (home / "critics.json").write_text(json.dumps({"critics": [{"name": "gemini", "maker": "a test", "on": False, "how": "command", "command": command, "views": ["clip"], "price": 1, "scenes": 1, "at_once": 1, "minutes": 1, "if_refuses": "leave", "no_quota_until": ""}]}))
    ask = lambda: watched.look(Material(home), [Piece("film", ["1", "2"], "x")])["film"]
    calls = lambda: int(count.read_text()) if count.exists() else 0

    about()
    critics([sys.executable, str(Path(t) / "critic.py"), "{folder}", str(count)])
    q = ask()
    ok("nobody has decided: the line asks once, and nothing is sent", q["weight"] == 1 and '"watch"' in q["say"] and calls() == 0, q)
    about(watch="no, the client keeps this film to themselves")
    ok("a no with a reason: it is quiet, and nothing is sent", ask()["weight"] == 0 and calls() == 0)
    about(watch={"who": "gemini", "yes": ""})
    ok("a name without a yes is no permission", ask()["weight"] == 1 and calls() == 0)
    about(watch={"who": "gemini", "yes": "the test, today"})
    q = ask()
    M = Material(home)
    B = viewers.book(home)
    C = list(B["claims"].values())
    ok("a yes: it watches by itself, although critics.json has not switched it on", calls() == 1 and q["weight"] == 0 and q["numbers"]["remarks that wait"] == 2, (calls(), q))
    ok("its seconds become pictures of the film, and the shot is found", [(c["shot"], c["pictures"]) for c in C] == [("1", [[36, 48]]), ("2", [[60, 62]])], [(c["shot"], c["pictures"]) for c in C])
    ok("a remark about the sound says so, one without a second is left out", len(C) == 2 and C[1]["seen"].startswith("SOUND: "), [c["seen"] for c in C])
    ok("they wait for a verdict like those of every other viewer", {p.key for p in viewers.pieces(M)} >= set(B["claims"]) and viewers.been(M))
    ask()
    ok("what it has watched as it is now it does not get again", calls() == 1, calls())
    ok("the story as it understood it is kept", any((read(f) or {}).get("story", "").startswith("A square") for f in (viewers.folder(home) / "answers").glob("*.json")))
    about(watch={"who": "somebody", "yes": "the test, today"})
    try:
        ask()
        ok("a critic who cannot watch a clip is named", False)
    except Wrong as e:
        ok("a critic who cannot watch a clip is named", "gemini" in str(e), e)

    def another(*folders):
        new = Path(t).joinpath(*folders)
        new.mkdir(parents=True)
        for n in "film.mp4", "shots.csv":
            (new / n).write_bytes((home / n).read_bytes())
        return new
    before, series = calls(), Path(t) / "series"
    home = another("series", "part one", "episode 12")
    said = lambda v: (series / "line.json").write_text(json.dumps({"guard": False, "about": v}))
    about()
    critics([sys.executable, str(Path(t) / "critic.py"), "{folder}", str(count)])
    G, piece = line.table()[1]["watched"], lambda: line.pieces(Material(home), G)[0].print
    empty = piece()
    said({"title": "a series"})
    ok("a line.json above the film that says nothing about it: nobody has decided, and the gate stays as it was", ask()["weight"] == 1 and calls() == before and piece() == empty, calls())
    said({"watch": {"who": "gemini", "yes": "the client, once for all"}, "ears": {"who": "gemini", "yes": "the client, once for all"}})
    ok("the yes of the series opens the gate again", piece() != empty)
    q = ask()
    ok("said once above all films: this one says nothing, and it is watched by itself", q["weight"] == 0 and calls() == before + 1 and q["numbers"]["remarks that wait"] == 2, (calls(), q))
    with contextlib.redirect_stdout(io.StringIO()) as h:
        line.done(home)
    for where, text in ("line.py FILM", h.getvalue()), ("the report", (home / "out/line/report.md").read_text()):
        ok(f"{where} says who allowed it, and in which file that stands", f'gemini may watch it and hear its voices: "the client, once for all" ({(series / "line.json").resolve()}, for every film below it)' in text, text[:600])
    ok("the ears have the same yes, and need no second switch in critics.json", outside.listener(home)[0]["name"] == "gemini", outside.listener(home))
    (series / "critics.json").write_text((home / "critics.json").read_text())
    (home / "critics.json").unlink()
    with contextlib.redirect_stdout(io.StringIO()):
        q = outsider.look(Material(home), Material(home).pieces("sound"))
    ok("and so has the stranger of the last look: he is asked, and what he does not answer stays open", calls() == before + 2 and "waits for ears" in q["a"]["open"], (calls(), q))
    about(watch="no, this one is a surprise", ears="no, this one is a surprise")
    ok("what the film says itself goes first: no", ask()["weight"] == 0 and calls() == before + 2 and outside.listener(home) == (None, "no, this one is a surprise") and "nobody outside may watch it and hear its voices" in line.lent(Material(home))[0], line.lent(Material(home)))
    about(watch={"who": "gemini", "yes": ""}, ears={"who": "gemini"})
    ok("half an answer in the film is no permission, whatever stands above it", ask()["weight"] == 1 and outside.listener(home)[0] is None and not line.lent(Material(home)) and calls() == before + 2, calls())
    about()
    (series / "critics.json").unlink()
    ok("without a critics.json the usual critics are taken", outside.listener(home)[0]["maker"] == "Google", outside.listener(home))
    (series / "line.json").write_text('["no", "form"]')
    ok("a line.json of another form breaks nothing", allowed(home, "watch") == (None, "", None))

    home = another("other")
    about(watch={"who": "gemini", "yes": "the test, today"})
    critics([sys.executable, "-c", "import sys; sys.stderr.write('RESOURCE_EXHAUSTED: quota exceeded'); sys.exit(1)"])
    q = ask()
    ok("no quota: the piece stays open, and the next round asks again", q["weight"] == 1 and q.get("open"), q)

print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
