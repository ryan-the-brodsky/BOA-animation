"""Does the queue of turn.py keep its order?    python test_turn.py
On a copy with one place, in a folder of its own, so nobody waits for this test: who came first goes first, STAGE_FIRST=1 goes before them all,
never two at once, each one says how many are before it, and a program that crashes gives its place back. About ten seconds."""
import os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
try: import fcntl
except ImportError: sys.exit("no queue on this system")
HERE = Path(__file__).resolve().parent
BAD, ALL = [], []
WORK = """import os, sys, time; from pathlib import Path
here, name, go, more = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, str(here / "stage")); import turn
def say(what): f = open(here / "log", "a"); f.write(what + " " + name + "\\n"); f.close()
def work():
    say("in")
    while go and not (here / go).exists(): time.sleep(.05)
    time.sleep(.1); say("out")
turn.take("the test"); work()
if more == "crash": os._exit(3)
if more == "again": turn.next_please(); work()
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


def main():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "stage").mkdir(); shutil.copy(HERE / "turn.py", d / "stage"); shutil.copy(HERE.parent / "wait_turn.py", d); (d / "stage" / ".turns").write_text("1")
        env = {k: v for k, v in os.environ.items() if k not in ("STAGE_TURN", "STAGE_FIRST")}
        tickets = lambda: len(list((d / "stage").glob(".turn-*")))
        log = lambda: (d / "log").read_text().splitlines() if (d / "log").exists() else []

        def start(name, go="", more="", **e):
            ALL.append(subprocess.Popen([sys.executable, "-B", "-c", WORK, str(d), name, go, more], env={**env, **e}, stdout=subprocess.PIPE, text=True))
            return ALL[-1]

        def line_up(*names):
            """One after the other, each with its ticket in hand before the next one comes."""
            P = {}
            for n in names:
                k = tickets(); P[n] = start(n, STAGE_FIRST="1") if n == "express" else start(n); until(lambda: tickets() == k + 1, "the ticket of " + n)
            return P

        a = start("holds", "go"); until(lambda: log() == ["in holds"], "the first program")
        P = line_up("second", "third", "express"); inside = start("inside", STAGE_TURN="1"); end(inside)
        check("a program that was started by the one at work does not wait", log() == ["in holds", "in inside", "out inside"], log())
        (d / "log").write_text("in holds\n"); (d / "go").touch()
        said = {n: end(p) for n, p in P.items()}; end(a)
        order = [x[3:] for x in log() if x.startswith("in ")]
        check("who came first goes first, and STAGE_FIRST=1 goes before them", order == ["holds", "express", "second", "third"], " ".join(order))
        check("never two at once", log() == [f"{w} {n}" for n in order for w in ("in", "out")])
        check("each one says how many are before it", [said[n][:1] for n in ("second", "third", "express")] == [["next in line, waiting for the test"], ["1 before me, waiting for the test"], ["next in line, waiting for the test"]], said)

        (d / "log").unlink(); (d / "go").unlink()
        a = start("crash", "go", "crash"); until(lambda: log() == ["in crash"], "the program that will crash")
        P = line_up("after"); gone = subprocess.Popen([sys.executable, "-c", ""]); gone.wait()
        (d / "stage" / f".turn-{0:017.6f}-{gone.pid}").touch(); (d / "go").touch(); end(P["after"]); end(a)
        check("a crash gives the place back, and nobody waits for a ticket whose program is gone", a.returncode == 3 and log()[-1] == "out after", log())

        (d / "log").unlink(); (d / "go").unlink()
        a = start("long", "go", "again"); until(lambda: log() == ["in long"], "the long program")
        P = line_up("short"); (d / "go").touch(); end(P["short"]); end(a)
        check("next_please(): between two pieces of a long job a short one goes first", log() == ["in long", "out long", "in short", "out short", "in long", "out long"], log())

        r = subprocess.run([sys.executable, "-B", str(d / "wait_turn.py"), sys.executable, "-c", "import sys; sys.exit(7)"], env=env)
        check("wait_turn.py hands on the exit code", r.returncode == 7, r.returncode)
        check("no ticket is left", not tickets(), tickets())
    print("ALL GOOD" if not BAD else "WRONG: " + "; ".join(BAD))
    return bool(BAD)


if __name__ == "__main__":
    try: sys.exit(main())
    finally: [p.kill() for p in ALL if p.poll() is None]
