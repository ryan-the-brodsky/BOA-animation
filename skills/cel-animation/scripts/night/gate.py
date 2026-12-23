"""The gate: a drawing of a person is tried out before a film uses it, and somebody says yes after looking at it.

Why a gate: a wrong thumb or a mouth on the chin costs a minute here, and a night when it is found in the finished film.
The program tries every face and looks for what it can measure. It cannot tell whether the drawing is good: that is what the yes is for.
A yes belongs to the files of the drawing. Change one of them and the yes is gone."""
import hashlib
import json

import numpy as np
import skia as sk

from .drawing import HEAD, Drawing, Wrong, files_of, find, play, surface
from .effects import paint
from .face import Face, numbers

TRIES = [("as drawn", {}), ("open", dict(mouth="open")), ("wide", dict(mouth="wide", brow="surprised", lids=-.2)), ("round", dict(mouth="round")), ("shouts", dict(mouth="shout", brow="angry")), ("yells", dict(mouth="yell", brow="angry")), ("oo", dict(mouth="purse")), ("seal", dict(mouth="seal")), ("teeth, angry", dict(mouth="teeth", brow="angry")),
         ("half shut", dict(lids=.5)), ("shut", dict(lids=1)), ("looks left", dict(look=[-1, 0])), ("looks right", dict(look=[1, 0])), ("looks down", dict(look=[0, 1])), ("worried", dict(brow="worried", smile=-.6)),
         ("smile", dict(smile=1, squint=.4)), ("turned left, nods", dict(turn=-8, nod=4)), ("turned right", dict(turn=8)), ("interest", dict(listen="interest")), ("against", dict(listen="against")), ("hurt", dict(listen="hurt"))]
MUST_CHANGE = {"open", "wide", "round", "shouts", "yells", "oo", "teeth, angry", "shut", "looks left", "looks right", "smile"}


class Trial:
    """One drawing on the bench: its head 300 points high."""

    def __init__(self, home, name, size=300, state=None):
        self.home, self.name, self.size = home, name, size
        self.file = find(home, "people", name)
        if self.file is None:
            raise Wrong(f"there is no drawing {name} in {home}/people")
        d = Drawing(home, "people", name, state)
        self.d = Drawing(home, "people", name, state, False, size / d.head)
        self.face, self.k = Face(self.d), size / self.d.head

    def picture(self, words, w=1.7, h=1.8, ground="d8d3cb"):
        s = surface(self.size * w, self.size * h)
        c = s.getCanvas()
        c.clear(int(ground, 16) | 0xff000000)
        c.translate(self.size * w / 2, self.size * h * .54)
        c.scale(self.k, self.k)
        c.translate(-self.d.middle[0], -self.d.middle[1])
        play(c, self.face.steps(self.d.ops, numbers(words, self.face)))
        play(c, self.d.front)
        return s.makeImageSnapshot()


def pixels(im):
    return im.toarray()[..., :3].astype("i2")


def where(p, face):
    """A point in millimetres of the head: right of its middle, below its middle."""
    q = (np.asarray(p) - face.middle) / face.mm
    return float(q @ face.ex), float(q @ face.ey)


def _marked(trial, words):
    """How much of the whites is seen: they are painted in a colour that no face has."""
    old = [(e.op, e.op.paint) for e in trial.face.eyes]
    try:
        for op, _ in old:
            op.paint = paint("ff00ff")
        im = pixels(trial.picture(words))
    finally:
        for op, p in old:
            op.paint = p
    return int(((im[..., 0] > 190) & (im[..., 1] < 90) & (im[..., 2] > 190)).sum())


def faults(trial):
    """What can be measured. An empty list is no praise, it only says: nothing was found."""
    out, f, d = [], trial.face, trial.d
    acts = bool([o for o in d.ops if o.part in HEAD])
    if not acts and trial.file.suffix == ".png":
        return ["it is a picture: it is held as it is, and its face cannot act. Use it for wide shots and for people who look away"]
    if not f.eyes:
        out.append("no part \"eye\": this face cannot blink or look")
    if f.mouth is None:
        out.append("no part \"mouth\": this face cannot speak")
    for e in f.eyes:
        x, y = where(e.world([.5], [0])[0], f)
        if not -32 < y < 34 or abs(x) > 85:
            out.append(f"an eye lies {y:+.0f} mm from the middle of the head, usual is -20 to +20. Are crown and chin right? The crown is the skull, not the hair")
    if len(f.eyes) == 2:
        a, b = (where(e.world([.5], [0])[0], f)[1] for e in f.eyes)
        if abs(a - b) > 9:
            out.append(f"one eye lies {abs(a - b):.0f} mm higher than the other. A tilted head: draw it upright and tilt the canvas, then call c.head")
    if len(f.eyes) > 2 or len(f.brows) > 2:
        out.append(f"{len(f.eyes)} eyes and {len(f.brows)} brows: use one block of c.part for each eye and each brow, and no block for its details")
    if f.mouth is not None:
        x, y = where(f.mouth.world([.5], [f.mouth.line(.5)])[0], f)
        if not 38 < y < 98:
            out.append(f"the mouth lies {y:+.0f} mm from the middle of the head, usual is +55 to +80 (the chin is at +112)")
        if not 22 < f.mouth.length / f.mm < 95:
            out.append(f"the line of the shut mouth is {f.mouth.length / f.mm:.0f} mm long, usual is 40 to 60. Is it the first shape in the part \"mouth\"?")
        if float((f.mouth.low - f.mouth.up).max()) / f.mm > 9:
            out.append("the mouth is drawn open. Draw it shut: the tool opens it")
    for eye in f.eyes:
        if not any(e is eye for e, _ in f.irises.values()):
            out.append("an eye has no part \"iris\": it cannot look anywhere")
    rest = pixels(trial.picture({}))
    y, x = np.mgrid[:rest.shape[0], :rest.shape[1]]
    q = np.stack([x.ravel() + .5 - rest.shape[1] / 2, y.ravel() + .5 - rest.shape[0] * .54], 1) / trial.size * 225
    across, down = q @ f.ex, q @ f.ey
    head = (np.abs(across) < 118).reshape(rest.shape[:2]) & (np.abs(down) < 152).reshape(rest.shape[:2])
    if f.eyes:
        open_, shut = _marked(trial, {}), _marked(trial, dict(lids=1))
        if shut > .15 * open_:
            out.append(f"the shut lids leave {100 * shut / max(open_, 1):.0f} % of the white. Draw the white first in its block and the lines of the lids after it, in the part \"face\"")
    for name, words in TRIES[1:]:
        now = pixels(trial.picture(words))
        moved = np.abs(now - rest).max(2) > 25
        if (moved & ~head).any():
            out.append(f"\"{name}\" changes {int((moved & ~head).sum())} points outside the head. Is something in a part of the head that belongs to the body?")
        if name in MUST_CHANGE and moved.sum() < 25 and not (("eye" if name in ("shut", "looks left", "looks right") else "mouth") == "eye" and not f.eyes or f.mouth is None):
            out.append(f"\"{name}\" changes nothing. Something lies over the face, or the parts are named wrong")
        if name in ("open", "wide", "shouts", "yells") and f.mouth is not None:
            hole = f.opening(numbers(words, f), 1)[0]
            skin = next((o.path for o in f.skin if o.path.getBounds().height() > 90 * f.mm), None)
            if skin is not None and np.mean([skin.contains(float(a), float(b)) for a, b in hole]) < .93:
                out.append(f"\"{name}\": the open mouth leaves the skin of the face")
    for block, (eye, m) in f.irises.items():
        op = next(o for o in d.ops if o.part == "iris" and o.block == block)
        p = np.vstack(op.lines)
        c = (p.min(0) + p.max(0)) / 2
        disc = c + (p - c) * np.random.default_rng(1).uniform(0, 1, (len(p), 1)) ** .5
        for way in ([-1, 0], [1, 0]):
            a, v = eye.local(disc + f.gaze(block, numbers(dict(look=way))))
            up, low = eye.edges(a)
            if np.mean((v > up) & (v < low)) < .38:
                out.append(f"when it looks {'left' if way[0] < 0 else 'right'}, less than 40 % of an iris is left. The iris is too large for this eye, or lies in its corner")
    for h in d.places.get("hands", ()):
        a, b = h["fingers"] / np.hypot(*h["fingers"]), h["thumb"] / np.hypot(*h["thumb"])
        turn = a[0] * b[1] - a[1] * b[0]                       # plus: the thumb lies clockwise of the fingers
        drawn = "left" if (turn > 0) == (h["side"] == "back") else "right"
        if abs(turn) > .12 and drawn != h["arm"]:
            out.append(f"the {h['side']} of a {h['arm']} hand is announced, but with the thumb there it is a {drawn} hand")
    return list(dict.fromkeys(out))


# -------------------------------------------------------------------- yes and no
def stamp(home, name):
    """A number for the files of a drawing. Ends of lines do not count, so the yes survives another computer."""
    file, h = find(home, "people", name), hashlib.sha256()
    if file is None:
        return ""
    for f in files_of(home, file):
        h.update(f.name.encode() + (f.read_bytes() if f.suffix == ".png" else f.read_text(encoding="utf-8").replace("\r\n", "\n").encode()))
    return h.hexdigest()[:16]


def answers(home):
    f = home / "approved.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def answer(home, name, yes, why=""):
    if find(home, "people", name) is None:
        raise Wrong(f"there is no drawing {name} in {home}/people")
    a = answers(home)
    a[name] = dict(answer="yes" if yes else "no", files=stamp(home, name), **(dict(why=why) if why else {}))
    (home / "approved.json").write_text(json.dumps(dict(sorted(a.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def standing(home, name):
    """yes, or what is missing."""
    a = answers(home).get(name)
    if a is None:
        return "nobody has said yes to it"
    if a["answer"] != "yes":
        return f"somebody said no: {a.get('why', '')}"
    return "yes" if a["files"] == stamp(home, name) else "it was changed after the yes"
