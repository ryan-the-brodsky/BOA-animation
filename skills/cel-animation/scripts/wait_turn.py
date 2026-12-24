#!/usr/bin/env python3
"""One of a few places on the computer. Put this in front of every program that draws, prints, measures or encodes for more than ten seconds:

    wait_turn.py python scripts/chart.py make FILM/charts/a.json
    wait_turn.py --job=03 python scripts/chart.py make FILM/charts/a.json      says after the program how many of your 45 minutes are used, and what should be finished by now

It waits until a place is free, runs the program, gives the place back (also after a crash) and hands on the exit code. Start it in the background, for waiting may take minutes.
How many places: the number in scripts/stage/.turns, else 3. Half the number of processor cores is right; the file may be changed at any time.
Why: one night 25 programs of several helpers drew at once on 8 cores. The memory was swapped to the disk, and every one of them took four times as long.
The clock: one shot, one helper, 45 minutes. A helper does not notice time passing. The clock of a name starts with its first use, waiting counts, and a name that nobody has used for three hours starts anew.
Two films at once? Put the film into the name: --job=harbour-03."""
import os, re, subprocess, sys, tempfile, time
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


def here(what="a place on the computer"):
    """For a program that is heavy itself: it waits for a place before it begins. Started by wait_turn.py or by a program that has a place, it goes on at once."""
    sys.path.insert(0, str(Path(__file__).resolve().parent / "stage"))
    try:
        import turn
        turn.take(what)
    finally:
        sys.path.pop(0)


if __name__ == "__main__":
    args, job = sys.argv[1:], None
    if args and args[0].startswith("--job="): job, args = args[0][6:], args[1:]
    if not args or args[0].startswith("-") or job == "":
        sys.exit(__doc__)
    if job: clock(job)                                         # it starts now, before the waiting
    sys.path.insert(0, str(Path(__file__).resolve().parent / "stage"))
    import turn                                                # the queue that the stage has already. Programs started from here do not queue again
    turn.take("a place on the computer")
    try:
        code = subprocess.call(args, preexec_fn=(lambda: os.nice(4)) if hasattr(os, "nice") else None)
    except FileNotFoundError:
        code = f"CANNOT RUN: there is no program {args[0]}"
    if job: print(clock(job), file=sys.stderr, flush=True)
    sys.exit(code)
