"""pen, style and timing are files of the drawing kit (assets/kit). toon.pen, toon.style and toon.timing are the same modules under a second name: a film has ONE pen and ONE look, however a file imports them.
Whoever imports one of them also finds the other programs of the skill, for example night.face, and has taken a place in the queue of this computer (wait_turn.py) without asking for it."""
import importlib
import multiprocessing
import os
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
KIT = SCRIPTS.parent / "assets" / "kit"
KNOWN = dict(pen="wash", style="of_film", timing="span")       # by this one knows the right file


def queue():
    """Small tries that went past wait_turn.py once brought a computer to a standstill, so whoever loads the pen waits by himself.
    It goes on at once after wait_turn.py, below a program that has its place, for --help, and for something that paints nothing: TOON_NOW=1 python ..."""
    if os.environ.get("TOON_NOW") or {"-h", "--help"} & set(sys.argv[1:]) or multiprocessing.parent_process():      # a worker that waited here would hold up the program it works for
        return
    sys.path.insert(0, str(SCRIPTS / "stage"))
    try:
        import turn
    finally:
        sys.path.remove(str(SCRIPTS / "stage"))
    if turn.take("a place on the computer. This goes on by itself, do not start it twice") and hasattr(os, "nice"):
        try:
            os.nice(4)                                         # like wait_turn.py: what a person does on this computer goes first
        except OSError:
            pass                                               # it is the last in the line already


def next_please():
    """Between two drawings: a program that has been at work for some minutes lets others go first, if somebody waits."""
    turn = sys.modules.get("turn")
    if hasattr(turn, "next_please"):
        turn.next_please()


queue()
sys.path += [p for p in (str(SCRIPTS), str(KIT)) if p not in sys.path]      # at the end, as the film machine does it: a film's own files win
import cutsafe                                                 # noqa: E402,F401  a shape that Skia cannot cut does not stop the brush


def same(name):
    """Called by toon/NAME.py: from now on toon.NAME is the module NAME of the kit."""
    short = name.rpartition(".")[2]
    m = importlib.import_module(short)
    if not hasattr(m, KNOWN[short]):
        raise ImportError(f"toon needs {KIT / short}.py. {m.__file__} has the same name and is another file, or an old copy of it. Give it another name")
    sys.modules[name] = m
