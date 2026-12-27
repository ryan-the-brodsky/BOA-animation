"""Does the queue of turn.py keep its order?    python test_turn.py
On two copies of it and a line of their own with one place, so nobody waits for this test: who came first goes first, STAGE_FIRST=1 goes before all but the one who has waited very long, STAGE_LAST=1 after all,
never two at once, each one says how many are before it, a crash gives the place back, a long job lets others in between, and the number of places may change while programs wait. On a full computer a program gets one thread. wait_turn.py --nap: the program sleeps with everything it has
started while somebody else wants its place, goes on afterwards, and does not sleep for ever if wait_turn.py is killed meanwhile. About fifteen seconds. Nothing that it starts outlives it, also when somebody stops it in the middle."""
import importlib.util, os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path
try: import fcntl
except ImportError: sys.exit("no queue on this system")
HERE = Path(__file__).resolve().parent
BAD, ALL, HOME = [], [], []
WANTED = """import os, time
begun, folder, test = time.time(), os.environ["TEST_FOLDER"], int(os.environ["TEST_PID"])
def wanted():
    try: os.kill(test, 0)
    except ProcessLookupError: return False
    return os.path.exists(folder) and time.time() < begun + 600
"""                                                            # nobody works on when the test or its folder is gone, or longer than ten minutes
WORK = """import os, sys, time; from pathlib import Path
here, copy, name, go, more = Path(sys.argv[1]), *sys.argv[2:]
sys.path[:0] = [str(here), str(here / copy / "stage")]; import turn; from wanted import wanted
now = time.time
if name[:3] == "old": time.time = lambda: now() - 1500       # has waited 25 minutes
def say(what): f = open(here / "log", "a"); f.write(what + " " + name + "\\n"); f.close()
def work():
    say("in")
    while go and wanted() and not (here / go).exists(): time.sleep(.05)
    time.sleep(.1); say("out")
turn.take("the test"); work()
if more == "crash": os._exit(3)
if more == "again": turn.LONG = 0; turn.next_please(); work()
if more == "soon": turn.next_please(); work()
if more == "slow": turn.LONG = 0; place = turn.place; turn.place = lambda: (time.sleep(.6), place())[1]; turn.next_please(); work()      # a busy computer
"""


BUSY = """import os, subprocess, sys, time; from pathlib import Path
d = Path(sys.argv[1]); sys.path.insert(0, str(d)); from wanted import wanted
beat = "import sys, time\\nsys.path.insert(0, sys.argv[2]); from wanted import wanted\\nwith open(sys.argv[1], 'a') as f:\\n    while wanted(): f.write('.'); f.flush(); time.sleep(.02)"
q = subprocess.Popen([sys.executable, "-c", beat, str(d / "beat"), str(d)]); (d / "pids").write_text(f"{os.getpid()} {q.pid}")
while wanted() and not (d / "enough").exists(): time.sleep(.02)
q.kill(); sys.exit(5)
"""


def check(name, ok, more=""):
    print(("ok     " if ok else "WRONG  ") + name + (f"   {more}" if more != "" else ""), flush=True)
    ok or BAD.append(name)


def until(true, what):
    """This computer may be busy: nothing here relies on a number of seconds."""
    end = time.time() + 60
    while not true():
        if time.time() > end: sys.exit(f"WRONG  waited a minute for: {what}")
        time.sleep(.05)


def end(p):
    """What the program said. Whoever waits for ever is stopped."""
    try: return p.communicate(timeout=60)[0].splitlines()
    except subprocess.TimeoutExpired: p.kill(); return p.communicate()[0].splitlines() + ["STILL WAITING AFTER A MINUTE"]


def running():
    """The programs of this test that still run, also those whose parent is gone: each has the folder of the test in its command line."""
    found, pid = set(), 0
    for row in subprocess.run(["ps", "-axww", "-o", "pid=,args="], capture_output=True, text=True).stdout.splitlines():
        m = re.match(r"\s*(\d+) ", row); pid = int(m[1]) if m else pid      # a program that is written in the command line has several lines
        if any(d in row for d in HOME) and pid != os.getpid(): found.add(pid)
    return sorted(found)


def clear():
    """Nobody stays behind: first a word, and one that sleeps is woken for it. Whoever does not listen is killed."""
    for ways in ((signal.SIGTERM, signal.SIGCONT), (signal.SIGKILL,)):
        for pid in running():
            for how in ways:
                try: os.kill(pid, how)
                except ProcessLookupError: pass
        t = time.time() + 5
        while running() and time.time() < t: time.sleep(.1)
    for p in ALL: p.wait()


def main():
    with tempfile.TemporaryDirectory() as d:
        HOME.append(d); d = Path(d); line = d / "line"; line.mkdir(); (line / ".turns").write_text("1"); (d / "wanted.py").write_text(WANTED)
        for copy in ("one", "two"):                            # an installed skill and a working copy of it
            (d / copy / "stage").mkdir(parents=True); shutil.copy(HERE / "turn.py", d / copy / "stage"); shutil.copy(HERE.parent / "wait_turn.py", d / copy)
        env = {**{k: v for k, v in os.environ.items() if k not in ("STAGE_TURN", "STAGE_FIRST", "STAGE_LAST", "STAGE_ONE_THREAD")}, "STAGE_LOAD": "0", "STAGE_LINE": str(line), "TEST_FOLDER": str(d), "TEST_PID": str(os.getpid())}
        tickets = lambda: len(list(line.glob(".turn-*")))
        log = lambda: (d / "log").read_text().splitlines() if (d / "log").exists() else []

        def start(name, more="", go="", copy="one", before=(), **e):
            ALL.append(subprocess.Popen([*before, sys.executable, "-B", "-c", WORK, str(d), copy, name, go, more], env={**env, **e}, stdout=subprocess.PIPE, text=True))
            return ALL[-1]

        def scene(first, *others, full=False, **how):
            """The first one is at work until all others have their tickets, each before the next one comes. -> the order, what they said, the first one"""
            for f in ("log", "go"): (d / f).unlink(missing_ok=True)
            a, P = start(first, how.pop("more", ""), "go", **how), {}
            until(lambda: log() == ["in " + first], first)
            for n in others:
                k = tickets(); P[n] = start(n, copy="two", **{"express": {"STAGE_FIRST": "1"}, "whenever": {"STAGE_LAST": "1"}}.get(n, {})); until(lambda: tickets() == k + 1, "the ticket of " + n)
            if first == "crash":
                gone = subprocess.Popen([sys.executable, "-c", ""]); gone.wait(); (line / f".turn-{0:017.6f}-{gone.pid}").touch()
            if first == "holds": end(start("inside", STAGE_TURN="1"))
            if full: [t.write_text("half finished") for t in line.glob(".turn-*")]
            (d / "go").touch(); said = {n: end(p) for n, p in P.items()}; end(a)
            L = [x for x in log() if x[-6:] != "inside"]
            L == [f"{w} {x[3:]}" for x in L[::2] for w in ("in", "out")] or check("never two at once", False, L)
            return " ".join(x[3:] for x in log() if x[:3] == "in "), said, a

        order, said, _ = scene("holds", "whenever", "second", "third", "old", "express")
        check("who was started by the one at work does not wait. Then who has waited 25 minutes, STAGE_FIRST=1, the others as they came, STAGE_LAST=1", order == "holds inside old express second third whenever", order)
        check("each one says how many are before it", [said[n][:1] for n in ("second", "third", "express")] == [["next in line, waiting for the test"], ["1 before me, waiting for the test"], ["1 before me, waiting for the test"]], said)
        order, *_ = scene("holds", *(f"old{i}" for i in range(9)))
        check("nine have waited 25 minutes: one after the other all the same, as they came. Waiting long is no place", order == "holds inside " + " ".join(f"old{i}" for i in range(9)), order)
        order, _, a = scene("crash", "after", more="crash")
        check("a crash gives the place back, and nobody waits for a ticket whose program is gone", order == "crash after" and a.returncode == 3, order)
        order, *_ = scene("long", "a", "b", "c", more="again")
        check("next_please(): a long job lets as many others in as there are places, then it goes on", order == "long a long b c", order)
        order, *_ = scene("long", "a", "b", more="slow")
        check("... also when the computer is so busy that the first of them is at work before the long job stands in the line again", order == "long a long b", order)
        (line / ".turns").write_text("4"); (d / "cut.py").write_text("import sys; del sys.argv[1]\n" + WORK); (d / "log").unlink(missing_ok=True); at = {}; seen_ = lambda: {x[3:] for x in log() if x[:3] == "in "}

        def comes(name, look=False, enters=True):              # it works until the file go-NAME is there
            (d / f"go-{name}").unlink(missing_ok=True); k = tickets() + len(list(line.glob(".look-*")))
            if look: ALL.append(subprocess.Popen([sys.executable, "-B", str(d / "two" / "wait_turn.py"), sys.executable, "-B", str(d / "cut.py"), "look", str(d), "one", name, f"go-{name}", ""], env=env, stdout=subprocess.PIPE, text=True)); at[name] = ALL[-1]
            else: at[name] = start(name, go=f"go-{name}")
            until((lambda: name in seen_()) if enters else (lambda: tickets() + len(list(line.glob(".look-*"))) == k + 1), name)
        [comes(n) for n in ("film 1", "film 2", "film 3")]; comes("film 4", enters=False); comes("look 1", True); comes("look 2", True, False); comes("look 3", True, False); early = sorted(seen_())
        (d / "go-film 3").touch(); until(lambda: "look 2" in seen_() or "film 4" in seen_(), "the free place"); free = "look 2" in seen_() and "film 4" not in seen_()
        (d / "go-film 1").touch(); until(lambda: "film 4" in seen_(), "film 4"); [(d / f"go-{n}").touch() for n in at]; [end(p) for p in at.values()]; (line / ".turns").write_text("1")
        check("four places: the last one is kept for a quick look, and the next free one, too, when several wait; then the films go on", early == ["film 1", "film 2", "film 3", "look 1"] and free, (early, log()))
        wait = [sys.executable, "-B", str(d / "two" / "wait_turn.py")]
        order, _, a = scene("long", "a", "b", more="again", before=wait)
        check("the same after wait_turn.py, which holds the place for its program", order == "long a long b" and a.returncode == 0, order)
        order, *_ = scene("long", "a", "b", more="again", before=wait, full=True)
        check("but not when two half-finished jobs wait already: they keep their memory", order == "long long a b", order)
        order, *_ = scene("long", "a", more="soon", before=wait)
        check("in its first minutes a program keeps its place", order == "long long a", order)
        order, *_ = scene("long", more="again")
        check("and also when nobody waits", order == "long long", order)
        r = subprocess.run([*wait, sys.executable, "-c", "import sys; sys.exit(7)"], env=env)
        check("wait_turn.py hands on the exit code", r.returncode == 7, r.returncode)

        # ---- how many places, and how many threads
        import turn
        had, os.environ[turn.LINE] = os.environ.get(turn.LINE), str(line); fake = {"SC_PAGE_SIZE": 2 ** 30}
        places = lambda gb, cores: (setattr(turn.os, "sysconf", lambda k: fake.get(k, gb)), setattr(turn.os, "cpu_count", lambda: cores), turn.usual())[2]
        was = os.sysconf, os.cpu_count
        try: got = [places(*q) for q in ((4, 8), (8, 4), (16, 8), (64, 8), (128, 32))]
        finally: os.sysconf, os.cpu_count = was
        check("one place for every 3 GB of memory, at least 3, and not more than processors", got == [3, 3, 5, 8, 32], got)
        for f in ("log", "go"): (d / f).unlink(missing_ok=True)       # or the holder finds the word of the last scene and holds nothing
        a = start("holder", go="go"); until(lambda: log() == ["in holder"], "holder"); b = start("waits", copy="two"); until(lambda: tickets() == 1, "the ticket of waits")
        seen = turn.now(); (d / "go").touch(); end(a); end(b); free = turn.now()
        check("now(): places, how many are taken, how many programs wait. Asking takes none away", seen == (1, 1, 1) and free == (1, 0, 0), (seen, free))
        os.environ.update({turn.LINE: had} if had else {}); had or os.environ.pop(turn.LINE)
        tell = "import os; print([os.environ.get(k) for k in ('STAGE_ONE_THREAD', 'OMP_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')])"
        said = [subprocess.run([*wait, sys.executable, "-c", tell], env={k: v for k, v in {**env, "STAGE_LOAD": n}.items() if "_THREADS" not in k}, capture_output=True, text=True).stdout.strip() for n in ("0", "999")]
        alone = [turn.crew(7) for os.environ["STAGE_LOAD"] in ("0", "99")]; os.environ[turn.MINE] = "1"; below = turn.crew(7); os.environ.pop(turn.MINE); os.environ["STAGE_LOAD"] = "0"
        check("crew(): half of the processors at most, one on a full computer, one below a program that has a place", alone == [min(7, max(1, (os.cpu_count() or 4) // 2)), 1] and below == 1, (alone, below))
        os.environ.update({turn.LINE: str(d), "JUDGE_PLACES": "1"}); seen_eyes = []
        def looks(n):
            with turn.looking(): seen_eyes.append("in " + n); time.sleep(.2); seen_eyes.append("out " + n)
        import threading; L = [threading.Thread(target=looks, args=(n,)) for n in "abc"]; [q.start() for q in L]; [q.join() for q in L]; [os.environ.pop(k) for k in (turn.LINE, "JUDGE_PLACES")]
        check("looking(): one judge after the other, when there is one place for them", [x[:3] for x in seen_eyes] == ["in ", "out"] * 3, seen_eyes)
        alone = [f"{f.name}, line {n}" for f in sorted(HERE.parent.rglob("*.py")) if f.name != "test_turn.py" for n, x in enumerate(f.read_text(encoding="utf-8").split("\n"), 1) if re.search(r"(PoolExecutor|\bPool)\([^#]*cpu_count|^\s*many = [^#]*cpu_count", x)]
        check("nobody starts a pool of his own by counting the processors: turn.crew()", not alone, alone)
        check("a full computer: the program behind wait_turn.py gets one thread, otherwise nobody touches it", said == ["[None, None, None]", "['1', '1', '1']"], said)
        if importlib.util.find_spec("cv2"):
            tell = "import sys; sys.path[:0] = [sys.argv[1], sys.argv[2]]; import cv2; L = []; cv2.setNumThreads = L.append; import turn, right_python; right_python.one_thread(); turn.few_threads(); print(L)"
            said = [subprocess.run([sys.executable, "-B", "-c", tell, str(HERE), str(HERE.parent)], env={**env, "STAGE_LOAD": "0", **more}, capture_output=True, text=True).stdout.strip() for more in ({}, {"STAGE_ONE_THREAD": "1"})]
            check("... and OpenCV is told from inside, by whatever starts first", said == ["[]", "[1, 1]"], said)

        # ---- a program that sleeps while somebody else wants its place
        size = lambda: (d / "beat").stat().st_size if (d / "beat").exists() else 0
        def still():
            a = size(); time.sleep(.4); return a == size()
        def grows():
            a = size(); until(lambda: size() > a, "the heart of the busy one"); return True
        def busy():
            for f in ("log", "go", "beat", "enough", "pids"): (d / f).unlink(missing_ok=True)
            ALL.append(subprocess.Popen([*wait, "--nap", sys.executable, "-B", "-c", BUSY, str(d)], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)); until(lambda: (d / "pids").exists() and size(), "the busy one"); return ALL[-1]
        if hasattr(os, "killpg"):
            b = busy(); other = start("whenever", STAGE_LAST="1"); until(lambda: tickets() == 1, "the ticket of whenever"); time.sleep(1.5)
            check("--nap: somebody who has time as well does not stop it", not still() and not log(), log())
            q = start("quick", go="go"); until(lambda: log() == ["in quick"], "quick"); asleep = still(); (d / "go").touch(); end(q); awake = grows()
            check("--nap: somebody wants its place, and it sleeps with everything it has started. Then it goes on, before those who have time", asleep and awake and log() == ["in quick", "out quick"], (asleep, awake, log()))
            (d / "enough").touch(); said = b.communicate(timeout=60)[1]; end(other)
            check("... and hands on its exit code, and says how long it has slept", b.returncode == 5 and "has slept" in said, (b.returncode, said[-200:]))
            b = busy(); q = start("quick", go="go"); until(lambda: log() == ["in quick"], "quick"); pids = [int(x) for x in (d / "pids").read_text().split()]
            b.kill(); b.communicate(timeout=60)
            def gone(pid):
                try: os.kill(pid, 0); return False
                except ProcessLookupError: return True
            try: until(lambda: all(map(gone, pids)), "the end of the sleeping ones"); left = []
            except SystemExit: left = [x for x in pids if not gone(x)]; [os.kill(x, signal.SIGKILL) for x in left]
            check("--nap: if wait_turn.py is killed while its program sleeps, nobody is left asleep", not left, left)
            (d / "go").touch(); end(q)
        for f in ("log", "go"): (d / f).unlink(missing_ok=True)
        a, plain = start("holder", go="go"), d / "plain.sh"; plain.write_text("echo hello\n"); until(lambda: log() == ["in holder"], "holder")
        r = [subprocess.run([*wait, str(q)], env=env, capture_output=True, text=True, timeout=60) for q in (plain, d / "nothing")]
        if all(map(importlib.util.find_spec, ("numpy", "cv2"))):    # the stage needs them, the queue does not
            try: q = subprocess.run([sys.executable, "-B", str(HERE / "stage.py"), "names"], env=env, capture_output=True, text=True, timeout=120)
            except subprocess.TimeoutExpired: q = None
            check("stage.py names only tells words: at once, also when every place is taken", q and q.returncode == 0 and "resting poses" in q.stdout, "it stood in the line" if q is None else q.stderr[-300:])
        (d / "go").touch(); end(a)
        check("what cannot be started is said before the waiting, not after it", all(q.returncode and "CANNOT RUN" in q.stderr and "waiting" not in q.stdout + q.stderr for q in r) and "chmod" in r[0].stderr, [q.stderr.strip()[-50:] for q in r])

        # ---- the number of places is changed while programs wait
        for f in ("log", "go", "go2"): (d / f).unlink(missing_ok=True)
        a = start("holder", go="go"); until(lambda: log() == ["in holder"], "holder"); b = start("waits", go="go2", copy="two"); until(lambda: tickets() == 1, "the ticket of waits")
        (line / ".turns").write_text("2"); t = time.time() + 20
        while time.time() < t and "in waits" not in log(): time.sleep(.05)
        check("a place that is opened while programs wait goes to the first of them", log() == ["in holder", "in waits"], log())
        c = start("third"); until(lambda: tickets() == 1, "the ticket of third"); (line / ".turns").write_text("1"); time.sleep(.5); (d / "go2").touch(); end(b); time.sleep(1.5); (d / "go").touch(); end(a); end(c)
        check("a place that is closed while programs wait is not given away again", log()[-3:] == ["out holder", "in third", "out third"], log())
        [(line / f".turn{i}").unlink(missing_ok=True) for i in (1, 2, 3)]
        t = time.time() + 60
        while running() and time.time() < t: time.sleep(.1)
        check("nobody of all these is still running", not running(), running())
        check("nothing is left in the line", sorted(p.name for p in line.iterdir()) == [".turn", ".turns"], sorted(p.name for p in line.iterdir()))
    print("ALL GOOD" if not BAD else "WRONG: " + "; ".join(BAD))
    return bool(BAD)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *a: sys.exit("stopped"))      # so it tidies up then as well
    try: sys.exit(main())
    finally: clear()
