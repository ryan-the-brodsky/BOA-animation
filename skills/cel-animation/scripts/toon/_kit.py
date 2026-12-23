"""pen, style and timing are files of the drawing kit (assets/kit). toon.pen, toon.style and toon.timing are the same modules under a second name: a film has ONE pen and ONE look, however a file imports them.
Whoever imports one of them also finds the other programs of the skill, for example night.face."""
import importlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
KIT = SCRIPTS.parent / "assets" / "kit"
KNOWN = dict(pen="wash", style="of_film", timing="span")       # by this one knows the right file

sys.path += [p for p in (str(SCRIPTS), str(KIT)) if p not in sys.path]      # at the end, as the film machine does it: a film's own files win


def same(name):
    """Called by toon/NAME.py: from now on toon.NAME is the module NAME of the kit."""
    short = name.rpartition(".")[2]
    m = importlib.import_module(short)
    if not hasattr(m, KNOWN[short]):
        raise ImportError(f"toon needs {KIT / short}.py. {m.__file__} has the same name and is another file, or an old copy of it. Give it another name")
    sys.modules[name] = m
