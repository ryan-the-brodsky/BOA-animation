"""The list of shots. A shot is a function(c, f) in any file of shots/, with a line above it:

    @shot("sprout", 84, "She touches it", "The one thing the scene is about: a finger on a leaf", cues=dict(touch=52))
    def sprout(c, f): ...             # c is the canvas, a field of 1920 x 1080. f runs from 0 to 83

shots/order.txt lists the names of the shots in the order of the film, one on a line. To put a new shot between two others, write its name between theirs.
Nothing is numbered, so nothing has to be renumbered. A shot that is not in the list is not in the film, but can still be looked at.

    python film.py              the running order        python film.py 130        which shot and frame film frame 130 is"""
import importlib
import sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import skia as sk
import hands
import limbs
import pen
import style

HERE = Path(__file__).resolve().parent
SHOTS = {}


def shot(name, frames, title="", why="", cues=None, hold=(), hits=(), alive="", carried=""):
    """Register a drawing function as a shot.
    cues: {name: frame}, the frames that matter; sound.py reads them too.   hold: [(first, last)] frames that must be one and the same drawing.
    hits: frames where a big change in one frame is meant.   alive: say what moves in every frame (snow, water), or the gate calls it shimmer.
    carried: what moves somebody who does not move (a lift, a train), or the gate calls them stiff."""
    def add(fn):
        if name in SHOTS and SHOTS[name].fn.__code__ is not fn.__code__:
            raise ValueError(f"two shots are called {name!r}")
        SHOTS[name] = SimpleNamespace(name=name, n=int(frames), title=title, why=why, cues=cues or {}, hold=list(hold), hits=list(hits), alive=alive, carried=carried, fn=fn, file=Path(fn.__code__.co_filename).name)
        return fn
    return add


def load():
    """Read every file in shots/. Files whose name starts with _ are left out."""
    sys.modules.setdefault("film", sys.modules[__name__])
    for d in (HERE, HERE / "shots"):
        if str(d) not in sys.path:
            sys.path.insert(0, str(d))
    for p in sorted((HERE / "shots").glob("[!_]*.py")):
        if (HERE / p.name).exists():
            raise ValueError(f"shots/{p.name} has the same name as a file of the kit; please rename it")
        importlib.import_module(p.stem)                       # so that one file of shots can use things from another:  from demo import flakes
    return SHOTS


def order():
    """The shots of the film, in order."""
    load()
    names = [w.split("#")[0].strip() for w in (HERE / "shots/order.txt").read_text().splitlines()]
    names = [w for w in names if w]
    for w in names:
        if w not in SHOTS:
            raise KeyError(f"shots/order.txt names {w!r}, but no file in shots/ has a shot called that")
    if len(set(names)) < len(names):
        raise ValueError("a shot stands twice in shots/order.txt")
    return [SHOTS[w] for w in names]


def where(n):
    """The shot and the frame inside it that film frame n is."""
    for s in order():
        if n < s.n:
            return s, n
        n -= s.n
    raise IndexError("the film is shorter than that")


def start(name):
    """The film frame on which a shot begins."""
    n = 0
    for s in order():
        if s.name == name:
            return n
        n += s.n
    raise KeyError(name)


def length():
    """The number of frames in the film."""
    return sum(s.n for s in order())


def find(name):
    """A shot by its name, also one that is not in the film."""
    load()
    if name not in SHOTS:
        raise KeyError(f"no shot called {name!r}; there are {', '.join(SHOTS)}")
    return SHOTS[name]


def frame(s, f, width=960, region=None, paper=True, watch=None):
    """Draw frame f of shot s. Returns the picture (rgb), the number of unpainted pixels and the list of arms.
    region: (x, y, w, h), a part of the field drawn as large as the picture."""
    W, H = style.FIELD
    x, y, w, h = region or (0, 0, W, H)
    k = width / w
    f0 = sk.Surface.MakeRasterN32Premul(width, round(h * k))
    c = f0.getCanvas()
    c.clear(0)
    c.scale(k, k)
    c.translate(-x, -y)
    pen.SCALE[0] = k
    limbs.LOG.clear()
    hands.LOOSE.clear()
    limbs.AFTER[0] = watch and (lambda c, row: watch(f0, row))
    base, count = c.getTotalMatrix(), c.getSaveCount()
    pen.CAMERA[:] = [base]
    try:
        s.fn(c, f)
    finally:
        limbs.AFTER[0] = None
    if c.getSaveCount() != count:
        raise RuntimeError("a layer was left open: always write  with at(...):  with inside(...):  and so on")
    a = f0.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    back = lambda q: (q[0] / k + x, q[1] / k + y)
    arms = [dict(r, **{j: back(r[j]) for j in "SEWH"}, r=r["r"] / k) if r["kind"] == "arm" else r for r in limbs.LOG]
    arms += [dict(kind="loose", H=back(q)) for q in hands.LOOSE]
    rgb = np.ascontiguousarray(a[:, :, :3])
    return pen.develop(rgb) if paper else rgb, int((a[:, :, 3] < 250).sum()), arms


if __name__ == "__main__":
    if len(sys.argv) > 1:
        s, f = where(int(sys.argv[1]))
        print(f"{s.name} frame {f} of {s.n}: {s.title}")
    else:
        n = 0
        for s in order():
            print(f"{n:6d}  {s.n / style.FPS:5.2f} s  {s.name:16s} {s.file:14s} {s.title}. {s.why}")
            n += s.n
        print(f"{n:6d}  frames, {n / style.FPS:.1f} s")
