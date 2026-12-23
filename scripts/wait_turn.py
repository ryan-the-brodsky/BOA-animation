#!/usr/bin/env python3
"""One of a few places on the computer. Put this in front of every program that draws, prints, measures or encodes for more than ten seconds:

    wait_turn.py python scripts/chart.py make FILM/charts/a.json

It waits until a place is free, runs the program, gives the place back (also after a crash) and hands on the exit code. Start it in the background, for waiting may take minutes.
How many places: the number in scripts/stage/.turns, else 3. Half the number of processor cores is right; the file may be changed at any time.
Why: one night 25 programs of several helpers drew at once on 8 cores. The memory was swapped to the disk, and every one of them took four times as long."""
import os, subprocess, sys
from pathlib import Path

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        sys.exit(__doc__)
    sys.path.insert(0, str(Path(__file__).resolve().parent / "stage"))
    import turn                                                # the queue that the stage has already. Programs started from here do not queue again
    turn.take("a place on the computer")
    try:
        sys.exit(subprocess.call(sys.argv[1:], preexec_fn=(lambda: os.nice(4)) if hasattr(os, "nice") else None))
    except FileNotFoundError:
        sys.exit(f"CANNOT RUN: there is no program {sys.argv[1]}")
