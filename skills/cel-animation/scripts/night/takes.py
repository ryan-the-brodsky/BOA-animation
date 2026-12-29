"""Takes: what chart.py made from a chart. Every drawing of a person who moves (or one pose that is held), dressed and in ink, ready for the film machine."""
import gzip
import json
import sys
from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

from . import by, rubber
from .drawing import KIT, Canvas, Drawing, Wrong


STAND_IN = "stand-in "                                          # who has no take yet is a grey figure that stands, sits or lies


def file_of(home, name):
    if name.startswith(STAND_IN):
        return KIT / "stand-ins" / f"{name[len(STAND_IN):]}.json.gz"
    return home / "takes" / f"{name}.json.gz"


def or_stand_in(home, row):
    """A film can be seen before anybody is drawn: the row of a person whose take is not made yet gets the grey figure."""
    if "take" not in row and ("stands" not in row or "at" in row or "drawing" in row) or "take" in row and file_of(home, row["take"]).exists():
        return row
    how = str(row.get("posture", ""))
    return {**row, "take": STAND_IN + ("sits" if "sit" in how else "lies" if "lie" in how or "lying" in how else "stands"), "wanted": row.get("take", "")}


@lru_cache(maxsize=24)
def _open(path, changed):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return rubber.on(json.load(f), path.parent.parent, path.name.removesuffix(".json.gz"))


def take(home, name):
    f = file_of(home, name)
    if not f.exists():
        chart = home / "charts" / f"{name}.json"
        raise Wrong(f"the take {name!r} is not made yet. " + (f"Run: chart.py make {chart}" if chart.exists() else f"There is no chart for it either: chart.py new KIND {name} WHO {home}"))
    return _open(f, f.stat().st_mtime_ns)


@lru_cache(maxsize=1)
def figure():
    """figure.py of the kit. assets/natural has one too, and in a process that has drawn exam people "import figure" gives that one."""
    if str(KIT) not in sys.path:
        sys.path.insert(0, str(KIT))
    import figure as tool
    if Path(tool.__file__).resolve().parent != KIT.resolve():
        at = spec_from_file_location("figure_of_the_kit", KIT / "figure.py")
        tool = module_from_spec(at)
        at.loader.exec_module(tool)
    return tool


def number(rows, f):
    """Which drawing lies there on picture f of the take."""
    return max(int(np.searchsorted(rows, f, side="right")) - 1, 0)


def play_one(c, person, i, zoom=1., front=()):
    """Draws drawing i with the pen of the kit, on a canvas of the machine or on any other. Who is drawn "by" somebody else is painted by that file."""
    if "rig" in person["drawings"][i]:
        return by.play(c, person["drawings"][i], person["look"], front=front)
    figure().draw(c if isinstance(c, Canvas) else _Plain(c, zoom), person["drawings"][i], person["look"], front)


def furniture(c, take, front, zoom=1.):
    """The things of a take that stand behind the people, or in front of them."""
    things = [t for t in take.get("things", ()) if t["front"] == front]
    if things and not by.furniture(c, take, things):
        figure().furniture(c if isinstance(c, Canvas) else _Plain(c, zoom), things)


class _Plain:
    """A real canvas that hears the names of parts and forgets them."""
    def __init__(self, c, zoom):
        self.c, self.zoom = c, zoom

    def __getattr__(self, n):
        return getattr(self.c, n)

    def part(self, name):
        return figure().Nothing()

    def head(self, *a, **k):
        pass

    grip = feet = head


def box(take):
    made = [np.reshape(d["box"], (2, 2)) for q in take["people"].values() for d in q["drawings"] if "box" in d]
    v = np.concatenate([np.asarray(p, float).reshape(-1, 2) for q in take["people"].values() for d in q["drawings"] for ps in d.get("shapes", {}).values() for p in ps] + made + [np.reshape(f, (-1, 2)) for t in take.get("things", ()) for f, _ in t["faces"]])
    return (*v.min(0), *v.max(0))


_drawn = {}


def drawing(home, name, who, i, mirror=False, zoom=1., front=()):
    """Drawing i of a person in a take, recorded like any other drawing of the film."""
    zoom = 2 ** (round(np.log2(max(zoom, 1e-3)) * 8) / 8)
    t = take(home, name)
    k = str(home), name, id(t), who, i, bool(mirror), zoom, tuple(front)
    if k not in _drawn:
        if len(_drawn) > 80:
            _drawn.pop(next(iter(_drawn)))
        person = t["people"][who]
        d = _drawn[k] = Drawing(home, "people", name, None, mirror, zoom, paint=lambda c: play_one(c, person, i, front=front))
        d.told, d.side = person["drawings"][i], -1 if mirror else 1
    return _drawn[k]


def things(home, name, front, mirror=False, zoom=1.):
    """The furniture of a take as a drawing."""
    zoom = 2 ** (round(np.log2(max(zoom, 1e-3)) * 8) / 8)
    t = take(home, name)
    k = str(home), name, id(t), "things", front, bool(mirror), zoom
    if k not in _drawn:
        _drawn[k] = Drawing(home, "things", name, None, mirror, zoom, paint=lambda c: furniture(c, t, front))
    return _drawn[k]


def middle(person, i):
    """The middle of the head in drawing i, in points of the take."""
    p = person["drawings"][i]["face"]["points"]
    return (np.array(p["crown"]) + p["chin"]) / 2
