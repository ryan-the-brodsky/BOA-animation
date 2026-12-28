#!/usr/bin/env python3
"""hooks/news.sh: who hears of a new version, when, and what is asked for it. With a git that this program plays: no network. Some seconds."""
if __name__ == "__main__":
    import right_python; right_python.go()
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLUGIN, bad = Path(__file__).resolve().parents[3], 0
if not (PLUGIN / "hooks").is_dir():
    sys.exit(print("the skill alone, without the plugin: there are no hooks here to test") or 0)
work = Path(tempfile.mkdtemp(prefix="news-")).resolve()
OLD, NEW = "a" * 12, "b" * 12
(work / "bin").mkdir()
(work / "bin/git").write_text('#!/bin/sh\necho "$@" >> "$ASKED"\n[ -z "$OFFLINE" ] || exit 128\nprintf "%s\\trefs/heads/main\\n" "$NEWEST"\n')
(work / "bin/git").chmod(0o755)
SILENT = ("BOA_NEWS", "CI", "DISABLE_UPDATES", "DISABLE_AUTOUPDATER", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC")


def ok(what, yes, more=""):
    global bad
    bad += not yes
    print(f"{'  good' if yes else '  BAD '}  {what}" + (f"   {str(more)[:600]}" if not yes else ""), flush=True)


class User:
    """Somebody with a copy of the plugin, as Claude Code installs it."""

    def __init__(self, name, folder=OLD, auto=None):
        self.home = work / name
        self.put(folder)
        entry = {"source": {"source": "github", "repo": "somebody/something"}, "installLocation": "/x"} | ({} if auto is None else {"autoUpdate": auto})
        (self.home / "plugins/known_marketplaces.json").write_text(json.dumps({"other": {"source": {"source": "github"}, "autoUpdate": True}, "boa-animation": entry}, indent=2))

    def put(self, folder):
        self.root = self.home / "plugins/cache/boa-animation/boa-animation" / folder
        shutil.copytree(PLUGIN / "hooks", self.root / "hooks")

    def run(self, word, **env):
        e = {k: v for k, v in os.environ.items() if k not in SILENT}
        e |= {"PATH": f"{work / 'bin'}:{e['PATH']}", "ASKED": str(self.home / "asked.txt"), "NEWEST": NEW * 3 + "bbbb", "CLAUDE_PLUGIN_DATA": str(self.home / "data")} | env
        r = subprocess.run(["sh", str(self.root / "hooks/news.sh"), word], input="{}", capture_output=True, text=True, env=e, timeout=20)
        ok(f"{self.home.name}: {word} ends well and complains of nothing", r.returncode == 0 and not r.stderr, r)
        return json.loads(r.stdout)["systemMessage"] if r.stdout.strip() else ""

    def asked(self):
        f = self.home / "asked.txt"
        return f.read_text().splitlines() if f.exists() else []

    def later(self, hours):
        for f in (self.home / "data").iterdir():
            os.utime(f, (time.time() - 3600 * hours,) * 2)


u = User("old copy")
ok("before anybody has asked, nothing is said", u.run("tell") == "")
ok("asking shows nothing", u.run("ask") == "")
said = u.run("tell")
ok("a newer version is told, with the way to get it", "new version" in said and "Update marketplace" in said and len(said) < 220, said)
ok("not twice", u.run("tell") == "")
u.run("ask")
ok("GitHub is asked once a day", len(u.asked()) == 1, u.asked())
ok("and only for the newest commit, without a password", "ls-remote" in u.asked()[0] and "credential.helper= " in u.asked()[0] and str(work) not in u.asked()[0], u.asked())
u.later(25)
ok("the next day the same version is not told again", u.run("tell") == "")
u.run("ask", NEWEST="d" * 40)
ok("but asked again, and the version after it is told, once", len(u.asked()) == 2 and u.run("tell") != "" and u.run("tell") == "")
u.later(25)
u.put("c" * 12)
ok("after an update the old answer is not told", u.run("tell") == "")

u = User("newest copy", NEW)
u.run("ask")
ok("who has the newest hears nothing", u.asked() and u.run("tell") == "")
u = User("by itself", auto=True)
u.run("ask")
ok("where updates come by themselves nobody asks and nobody tells", not u.asked() and u.run("tell") == "")
u = User("switched off again", auto=False)
u.run("ask")
ok("auto-update turned off: it is told", u.run("tell") != "")
u = User("a clone", "BOA-animation")
u.run("ask")
ok("a clone or a folder of one's own is left alone", not u.asked() and u.run("tell") == "")
u = User("offline")
u.run("ask", OFFLINE="1")
ok("without a network: silence", u.run("tell") == "")
u = User("nonsense")
u.run("ask", NEWEST='"},{x')
ok("an answer that is no commit is thrown away", u.run("tell") == "")
for k in SILENT:
    u = User(f"with {k}")
    u.run("ask", **{k: "off" if k == "BOA_NEWS" else "1"})
    quiet = not u.asked()
    u.run("ask")
    ok(f"{k} keeps it quiet", quiet and u.run("tell", **{k: "off" if k == "BOA_NEWS" else "1"}) == "")


def turn(u, folder, event="end"):
    """The end of a turn, through the hook that Claude Code really calls."""
    e = {k: v for k, v in os.environ.items() if k not in SILENT} | {"PATH": f"{work / 'bin'}:{os.environ['PATH']}", "ASKED": str(u.home / "asked.txt"), "NEWEST": NEW * 3 + "bbbb", "CLAUDE_PLUGIN_DATA": str(u.home / "data"), "TMPDIR": str(u.home)}
    r = subprocess.run(["sh", str(u.root / "hooks/guard.sh"), event], input=json.dumps({"cwd": str(folder), "session_id": "s"}), capture_output=True, text=True, env=e, timeout=20)
    for _ in range(20):                                         # what goes on in the background
        if (u.home / "data/newest").exists(): break
        time.sleep(.1)
    return r.stdout


film, elsewhere = work / "film", work / "elsewhere"
(film / "boards").mkdir(parents=True)
(film / "cel").write_text("")
elsewhere.mkdir()
u = User("forgotten")
said = [turn(u, elsewhere, e) for e in ("start", "end", "end")]
ok("who does not work on a film is never told, and GitHub is never asked", not any(said) and not u.asked(), (said, u.asked()))
u = User("at work")
said = [turn(u, film, e) for e in ("start", "end", "end", "end")]
ok("who works on a film is told once, at the end of a turn", [bool(x.strip()) for x in said] == [False, False, True, False] and "new version" in said[2] and len(u.asked()) == 1, (said, u.asked()))
H = (PLUGIN / "hooks/hooks.json").read_text()
ok("no hook of its own: nothing is said at the start of a session", "news.sh" not in H, H)
shutil.rmtree(work, ignore_errors=True)
print("ALL GOOD" if not bad else f"{bad} BAD")
sys.exit(bool(bad))
