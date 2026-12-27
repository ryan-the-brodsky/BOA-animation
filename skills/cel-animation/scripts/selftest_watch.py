#!/usr/bin/env python3
"""The outside viewer is a switch in about.json, and the line calls it by itself (watch.py, gates/watched.py). Some seconds; the critic is a small program of this test, nothing leaves the computer."""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "gates")]
import filmcheck
import viewers
import watch
import watched
from material import Material, Piece, Wrong, read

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

    home2 = Path(t) / "other"
    home2.mkdir()
    for n in "film.mp4", "shots.csv":
        (home2 / n).write_bytes((home / n).read_bytes())
    home = home2
    about(watch={"who": "gemini", "yes": "the test, today"})
    critics([sys.executable, "-c", "import sys; sys.stderr.write('RESOURCE_EXHAUSTED: quota exceeded'); sys.exit(1)"])
    q = ask()
    ok("no quota: the piece stays open, and the next round asks again", q["weight"] == 1 and q.get("open"), q)

print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
