#!/usr/bin/env python3
"""One of a few places on the computer. Put this in front of every program that draws, prints, measures or encodes for more than ten seconds:

    wait_turn.py python scripts/chart.py make FILM/charts/a.json
    wait_turn.py --job=03 python scripts/chart.py make FILM/charts/a.json      says after the program how many of your 45 minutes are used, and what should be finished by now
    wait_turn.py --nap python scripts/selftest_swarm.py                        a long test that makes room: it sleeps while somebody else wants its place

It waits until a place is free, runs the program, gives the place back (also after a crash) and hands on the exit code. Start it in the background, for waiting may take minutes. It says how many are before it.
A quick look (cut.py look, still; chart.py large; night.py frame, sheet) needs no word for it: it has a line and a place of its own, two if several wait.
STAGE_FIRST=1 in front of the command goes before all who have waited less than 20 minutes. That is for the one or two pieces that hold everybody up, never for all.
STAGE_LAST=1 lets the others go first for three hours. That is for whatever nobody waits for: self-tests, measurements, a prettier version of something that is good enough.
--nap is the same and more: the program also makes room in the middle of its work. It is stopped with everything it has started as soon as somebody else waits, and goes on when nobody
does. Nothing is lost, but it keeps its memory while it sleeps, so two may sleep at a time. Not for a program that measures time or gives another one a time limit: the clock goes on.
A script with ten programs in it holds one place for all ten: put this in front of each of them instead. A long program of your own calls turn.next_please() (scripts/stage/turn.py) between two pieces of its work.
How many places: the number in scripts/stage/.turns, else one for every 3 GB of memory (16 GB: 5). The file may be changed at any time. All copies of this skill on a computer stand in one line.
On a full computer (a load of more than 1.25 for each processor) the program gets one thread instead of all.
Why: one night 25 programs of several helpers drew at once on 8 cores. The memory was swapped to the disk, and every one of them took four times as long.
The clock: one shot, one helper, 45 minutes. A helper does not notice time passing. The clock of a name starts with its first use, waiting counts, and a name that nobody has used for three hours starts anew.
Two films at once? Put the film into the name: --job=harbour-03."""
import os, re, shutil, signal, subprocess, sys, tempfile, time
from pathlib import Path

CAP, FORGET = 45, 3 * 3600
STEPS = (10, "by 10 the grey test is finished and looked at"), (25, "by 25 the key drawings are finished"), (40, "by 40 everything is drawn and looked at, large"), (CAP, "FINISH: hand over by 45, and say what is missing")


def clock(job, now=None):
    """How long this job has been running, and what should be finished."""
    now, name = now or time.time(), "clock-" + re.sub(r"[^\w.-]", "_", job)
    for room in (Path(__file__).resolve().parent / "stage" / ".clocks", Path(tempfile.gettempdir()) / "cel-clocks"):
        f = room / name
        try:
            room.mkdir(exist_ok=True)
            try: began, last = map(float, f.read_text().split())
            except (OSError, ValueError): began = last = now
            if now - last > FORGET: began = now
            f.write_text(f"{began} {now}"); break
        except OSError: began = now
    m = (now - began) / 60
    say = next((text for end, text in STEPS if m < end), "TIME IS UP: draw nothing more. Hand over what is finished, and say what is missing")
    return f"[clock of {job}: {m:.0f} of {CAP} minutes; {say}]"


def _turn():
    sys.path.insert(0, str(Path(__file__).resolve().parent / "stage"))
    try:
        import turn
        return turn
    finally:
        sys.path.pop(0)


def here(what="a place on the computer", last=False):
    """For a program that is heavy itself: it waits for a place before it begins. Started by wait_turn.py or by a program that has a place, it goes on at once. last: nobody waits for it, so it lets others go first."""
    if last:
        os.environ.setdefault("STAGE_LAST", "1")
    _turn().take(what)


def crew(most):
    """How many programs a program may start side by side: never count the processors yourself (stage/turn.py)"""
    return _turn().crew(most)


def looking():
    """with wait_turn.looking(): a place for a judge or a checker, for the whole computer"""
    return _turn().looking()


def room():
    """(places for drawing on this computer, how many are taken, how many programs wait, is it full of other work): line.py says by it how many drawers may start"""
    t = _turn()
    return (*t.now(), t.full())


if __name__ == "__main__":
    args, job, nap = sys.argv[1:], None, False
    while args and (args[0] == "--nap" or args[0].startswith("--job=")):
        a = args.pop(0)
        if a == "--nap": nap = True
        else: job = a[6:]
    if not args or args[0].startswith("-") or job == "":
        sys.exit(__doc__)
    if not shutil.which(args[0]):                              # said at once, not after half an hour in the line
        sys.exit("CANNOT RUN: " + (f"{args[0]} is not marked as a program. chmod +x {args[0]}, or write what runs it in front: {'python' if args[0].endswith('.py') else 'bash'} {args[0]}" if Path(args[0]).is_file() else f"there is no program {args[0]}"))
    if job: clock(job)                                         # it starts now, before the waiting
    sys.path.insert(0, str(Path(__file__).resolve().parent / "stage"))
    import turn                                                # the queue that the stage has already. Programs started from here do not queue again
    PLACE = "a place on the computer"
    if nap: os.environ[turn.LATER] = "1"
    mine = {turn.MINE: f"{os.getpid()}@{turn.FILE.name}"} if turn.take(PLACE) and turn.FILE else {}
    nap = nap and bool(mine) and hasattr(os, "killpg")

    def begin():                                               # in the new program, before it starts
        try: os.nice(4)
        except OSError: pass                                   # it is the last in the line already, further back the system does not let it go
        if nap: os.setpgid(0, 0)                               # a group of its own: it sleeps with everything it starts. Should this program be killed meanwhile, the system ends the sleeping group

    def tell(p, what):
        try: os.killpg(p.pid, what); return True
        except (ProcessLookupError, PermissionError): return False      # it has just ended
    try:
        with subprocess.Popen(args, env={**os.environ, **mine, **turn.threads()}, preexec_fn=begin if hasattr(os, "nice") else None) as p:
            try:
                while p.poll() is None:
                    try: p.wait(1)
                    except subprocess.TimeoutExpired:
                        turn.asked(PLACE)                      # a long program lets others go first between two pieces of its work: turn.next_please()
                        if nap and turn.sooner() and tell(p, signal.SIGSTOP):
                            at = time.time(); turn.take(PLACE, again=True); tell(p, signal.SIGCONT)
                            print(f"[has slept {(time.time() - at) / 60:.1f} minutes, others went first]", file=sys.stderr, flush=True)
            except BaseException:
                if nap: tell(p, signal.SIGKILL)
                p.kill(); raise
        code = p.returncode
    except OSError as e:
        code = f"CANNOT RUN: {args[0]}: {e.strerror}"
    if job: print(clock(job), file=sys.stderr, flush=True)
    sys.exit(code)
