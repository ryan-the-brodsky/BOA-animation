"""Somebody else draws this person: a figure of your own, in code, on the body of the stage. The page is scripts/toon/Toon.md.

    cast/tom.json     {"by": "tom", "body": {"sex": "m", "age": 7, "height": 1.70, "drawn_from": 1.22}, "state": {"hat": "on"}}
    people/tom.py     draws him

Charts, storyboards, the camera, speech, held things and the checks work as with the people of the plugin. A take keeps the BONES of every drawing and nothing painted. The film
machine hands them to people/tom.py whenever it needs the picture, so a better brush shows at once in the whole film, and no take has to be made again.

people/tom.py has

    parts(rig)            [(name, draw), ...]: the whole person from the back to the front. name: body legL legR armL armR head. draw(c) paints on a canvas with the calls of skia,
                          in the points of the rig (scripts/toon/rig.py: rig.see(rig.P["wrist.R"]) is a joint in the picture)
    head(c, turn, nod)    the head alone, upright, round (0, 0), in head units: 100 from crown to chin. It is painted anew for every face and every sound

and, if you like

    neck(rig)             where the head sits: {"at": (x, y) its middle, "turn", "nod", "tilt": degrees, "k": points for one head unit}. Without it: on the neck of the body
    STANDS = .83, 1.08    how high chin and crown are over the floor when this person stands, in heights of the BODY. A large head on the same neck stands higher than the real one, and "height"
                          in the cast file is the height one sees, to the crown: so the body is built smaller. chart.py measures it and says what to write here
    grip(rig, side)       where the hand "L" or "R" holds something. Without it the grip of the body's own hand
    furniture(c, things)  the chairs and tables of a take. Without it the clean boxes of the kit
    shadow(c, spots, size, colour)    what lies under the feet. Without it a flat patch with an uneven edge
    HEAD = .245           a head unit is a hundredth of this part of the height of the body (the usual one of rig.py)
    FINGERS = 3           without the thumb: the swarm counts them

Every function gets what it asks for by name: s (the face: night/face.py, numbers), seed (one number for each person, always the same: then no line boils), who, mirror (True when the
person is laid the other way round: letters have to be turned back), and every word of "state" in the cast file. A storyboard changes those: "state": {"hat": "off"}, "changes": [[24, {"hat": "on"}]]."""
import ast
import contextlib
import hashlib
import inspect
import json
import math
import sys
import traceback
import zlib
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk

from . import rubber
from .drawing import KIT, Canvas, Clip, Drawing, Op, Wrong, extent, filled, files_of, open_code, outlines
from .drawing import play as lay
from .face import CHANGES, numbers

HOME = [Path(".")]                                             # the film that is at work: here lie people/ and cast/
PART = dict(armL="armL", armR="armR", head="face")             # everything else belongs to the body
STANDS = .835, 1.08                                            # chin and crown of a head of .245 on the neck of a child of seven
FACE_WORDS = {"rig", "c", "turn", "nod", "s", "seed", "who", "mirror", "side"}      # what is no word of "state"


def film(home):
    HOME[0] = Path(home).resolve()


def cast(who):
    """The cast file of somebody, or {}."""
    f = HOME[0] / "cast" / f"{who}.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}


def is_by(person):
    """Is this person of a take (people/NAME in it) drawn by somebody else? {}: somebody without a take, whom a file of the film draws picture by picture."""
    D = person.get("drawings")
    return bool(D) and "rig" in D[0]


def big(person):
    """How much higher the drawn head is than the one the film counts in, that of a grown-up (23 cm). 1 for the plugin's own people."""
    if not is_by(person):
        return 1.
    p = person["drawings"][0]["face"]["points"]
    return float(np.hypot(*np.subtract(p["chin"], p["crown"]))) / person["head"]


def stands(look):
    """STANDS of people/NAME.py, read without running that file: a storyboard is checked in no time."""
    f = HOME[0] / "people" / f"{look['by']}.py"
    for n in ast.parse(f.read_text(encoding="utf-8")).body if f.exists() else ():
        if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "STANDS" for t in n.targets):
            return tuple(float(v) for v in ast.literal_eval(n.value))
    return STANDS


def large(who):
    """The same as big(), before there is a take: the cast file says how tall somebody is, people/NAME.py how much of that is head."""
    look = cast(who)
    if "by" not in look:
        return 1.
    chin, crown = stands(look)
    return (crown - chin) / crown * float((look.get("body") or {}).get("height") or 1.7) / .23


def knee(who):
    """How high the knees of this body are beside those of a grown-up of 1.70 m."""
    look = cast(who)
    return float((look.get("body") or {}).get("height") or 1.7) / stands(look)[1] / 1.7 if "by" in look else 1.


def measures(look, body):
    """The body for somebody who is as tall as the cast file says, with the large head on it."""
    k = stands(look)[1]
    return {**body, "height": body["height"] / k, **({"kg": body["kg"] / k ** 3} if body.get("kg") else {})}


@contextlib.contextmanager
def _plainly(who, name):
    """The code of a person belongs to the film, and somebody may be at work on it. If it stops, one sentence says where."""
    try:
        yield
    except Wrong:
        raise
    except Exception as e:
        mine = [q for q in traceback.extract_tb(e.__traceback__) if "site-packages" not in q.filename and q.filename != __file__]
        at = f" in {mine[-1].filename}, line {mine[-1].lineno}" if mine else ""
        raise Wrong(f"{who} cannot be drawn: people/{name}.py stops{at}: {type(e).__name__}: {e}") from e


def fingers(person):
    """How many fingers a hand of this person has, without the thumb."""
    return int(getattr(Somebody(person["drawings"][0]["rig"]["who"], person.get("look")).m, "FINGERS", 4)) if is_by(person) else 4


# -------------------------------------------------------------------- who draws
class Somebody:
    """The code of one person, with the words of this moment."""

    def __init__(self, who, look=None, state=None):
        own = cast(who)
        look = own if "by" in own else look or {}
        if "by" not in look:
            raise Wrong(f"cast/{who}.json does not say who draws {who}: \"by\": NAME of a file in people/")
        self.who, self.name = who, look["by"]
        self.file = HOME[0] / "people" / f"{self.name}.py"
        if not self.file.exists():
            raise Wrong(f"cast/{who}.json says \"by\": {self.name!r}, but there is no {self.file} (scripts/toon/Toon.md)")
        with _plainly(who, self.name):
            self.m = open_code(self.file, HOME[0])
        lost = [n for n in ("parts", "head") if not hasattr(self.m, n)]
        if lost:
            raise Wrong(f"{self.file}: the function {' and '.join(lost)} is missing (scripts/toon/Toon.md)")
        self.state = {**look.get("state", {}), **{k: v for k, v in (state or {}).items() if not k.startswith("_")}}
        self.seed = zlib.crc32(who.encode()) % 97
        self.asks = {n: inspect.signature(getattr(self.m, n)).parameters for n in ("parts", "neck", "head") if hasattr(self.m, n)}
        if self.state and not any(p.kind == p.VAR_KEYWORD for q in self.asks.values() for p in q.values()):
            knows = {k for q in self.asks.values() for k in q} - FACE_WORDS
            if odd := sorted(set(self.state) - knows - {*CHANGES, "listen"}):      # look, lids, mouth: the face plays them, wherever they stand
                raise Wrong(f"{who}: people/{self.name}.py knows no word {', '.join(map(repr, odd))} for \"state\". It knows: {', '.join(sorted(knows)) or 'none'}")

    def words(self, *names):
        """What of "state" these functions ask for."""
        asks = [q for n, q in self.asks.items() if n in names]
        free = any(p.kind == p.VAR_KEYWORD for q in asks for p in q.values())
        return {k: v for k, v in self.state.items() if free or any(k in q for q in asks)}

    def ask(self, name, *first, **more):
        """Call a function with what it asks for."""
        fn = getattr(self.m, name)
        p = inspect.signature(fn).parameters
        words = {"seed": self.seed, "who": self.who, **self.state, **more}
        free = any(q.kind == q.VAR_KEYWORD for q in p.values())
        with _plainly(self.who, self.name):
            return fn(*first, **{k: v for k, v in words.items() if (free or k in p) and k not in list(p)[:len(first)]})

    def neck(self, rig):
        return self.ask("neck", rig) if hasattr(self.m, "neck") else neck(rig)

    def head(self, c, neck, s, mirror=False):
        """The head at its place. The face may turn and nod it further than the body does."""
        c.save()
        c.translate(float(neck["at"][0]), float(neck["at"][1]))
        c.rotate(float(neck.get("tilt", 0)))
        c.scale(float(neck["k"]), float(neck["k"]))
        self.ask("head", c, turn=neck["turn"] + s["turn"], nod=neck["nod"] + s["nod"], s=s, mirror=mirror)
        c.restore()

    def parts(self, rig, neck, s, mirror=False):
        """The whole person from the back to the front, with the head where it belongs."""
        made, mine = list(self.ask("parts", rig, s=s, mirror=mirror)), ("head", lambda c: self.head(c, neck, s, mirror))
        if any(n == "head" for n, _ in made):
            return [mine if n == "head" else (n, f) for n, f in made]
        i = max([k for k, (n, _) in enumerate(made) if n == "body"], default=len(made) - 1) + 1
        return made[:i] + [mine] + made[i:]                    # a body without a head: it goes over the trunk, and behind an arm that lies nearer


def neck(rig):
    """The head on the neck of the body: turned, nodded and tilted as the bone is."""
    V, at = rig.turn("head"), rig.P["head"]                    # columns of V: to the right of the face, down, out of the face to us
    s, k = 1. if V[2, 2] >= 0 else -1., rig.f / float(rig.far(at)[0]) * rig.unit
    x, y = rig.see(at) + k * (V @ np.array([0, -25., 3.]))[:2]
    return dict(at=(float(x), float(y)), k=k, turn=math.degrees(math.atan2(-V[2, 0], s * math.sqrt(max(0., 1 - V[2, 0] ** 2)))),
                nod=math.degrees(math.atan2(-V[2, 1] * s, V[2, 2] * s)), tilt=math.degrees(math.atan2(V[1, 0] * s, V[0, 0] * s)))


def sources(who, look=None):
    """Every file this person is made of: a strip is printed anew when one of them has changed."""
    q = Somebody(who, look)
    return {Path(__file__), *files_of(HOME[0], q.file), *(f for f in [HOME[0] / "cast" / f"{who}.json"] if f.exists())}


# -------------------------------------------------------------------- the bones, small
def _rig():
    """The Rig of the film's own toon folder, else the one of the plugin. A film may have a folder toon with an __init__.py; the plugin's has none, so both are found."""
    for p in (str(Path(__file__).resolve().parents[1]), str(HOME[0])):
        if p not in sys.path:
            sys.path.append(p)
    from toon.rig import Rig
    return Rig


def _quats(M):
    """Turns as four numbers (x, y, z, w), out of matrices. The same as scipy's Rotation, which takes seconds to load on a busy computer."""
    M = np.asarray(M, float); out = np.empty((len(M), 4))
    for q, m in zip(out, M):
        i = int(np.argmax([*np.diag(m), np.trace(m)]))
        if i == 3:
            q[:] = m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], 1 + np.trace(m)
        else:
            j, k = (i + 1) % 3, (i + 2) % 3
            q[i], q[j], q[k], q[3] = 1 - np.trace(m) + 2 * m[i, i], m[j, i] + m[i, j], m[k, i] + m[i, k], m[k, j] - m[j, k]
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def _matrices(q):
    q = np.asarray(q, float)
    x, y, z, w = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
    return np.stack([x * x - y * y - z * z + w * w, 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), -x * x + y * y - z * z + w * w, 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), -x * x - y * y + z * z + w * w], -1).reshape(-1, 3, 3)


def pack(who, look, G, P, cam, body):
    """What a person file needs of one pose. A body "drawn_from" 1.22 m is told in metres of that height, whatever its size in the story: so it is the same drawing, larger."""
    k = float(body.H) / float((look.get("body") or {}).get("drawn_from") or body.H)
    names = [n for n in P if n in G]
    flat = lambda v, n=4: [round(float(x), n) for x in np.ravel(v)]
    return dict(who=who, at=[0, 0], tall=round(float(body.H) / k, 4), bones=names, turns=flat(_quats([G[n] for n in names])), places=flat(np.array([P[n] for n in names]) / k),
                eye=flat(np.asarray(cam["at"]) / k, 5), axes=flat([cam["right"], cam["up"], cam["fwd"]], 6), f=round(float(cam["f"]), 3), rest=flat(np.array([body.J[n] for n in names]) / k), ends=flat(np.array([body.T.get(n, body.J[n]) for n in names]) / k))


def unpack(t, somebody):
    Rig, n, v = _rig(), t["bones"], lambda k, w: np.reshape(t[k], (-1, w))
    G, P, J, T, axes = _matrices(v("turns", 4)), v("places", 3), v("rest", 3), v("ends", 3), v("axes", 3)
    more = {"head": somebody.m.HEAD} if hasattr(somebody.m, "HEAD") else {}
    r = Rig(dict(zip(n, G)), dict(zip(n, P)), dict(at=t["eye"], right=axes[0], up=axes[1], fwd=axes[2], f=t["f"]), dict(H=t["tall"], J=dict(zip(n, J)), T=dict(zip(n, T))), **more)
    r.seed = somebody.seed                                     # one person, one hand: a line keeps its small irregularities from drawing to drawing
    return r


# -------------------------------------------------------------------- painting, taken down
_records = OrderedDict()
_moments = OrderedDict()                                       # the same for bodies that live: the last few pictures


def _who(d, who, look):
    """Whose drawing? A take of one of a kind can be played by another one: the row says "who": "gina", and gina's cast file has the same \"by\"."""
    return who if who and "by" in cast(who) else d["rig"]["who"]


def record(d, look=None, who=None, state=None, mirror=False, head=True):
    """The whole person as steps of the film machine's canvas, with the face at rest. Kept, for a drawing is asked for again and again. Head and body are kept apart: where a hat comes off
    or a mark turns, the body is not painted again. And a bend carries along what is painted already.
    head=False: an empty step lies where the head belongs, for the film machine, which paints the head anew for every face."""
    t, who = d["rig"], _who(d, who, look)
    q, bends, rest = Somebody(who, look, state), d.get("bend", ()), numbers({})
    same = [str(HOME[0]), t["turns"], t["places"], t["eye"], t["axes"], t["f"], t["at"], who, bool(mirror)]

    def kept(paint, *what, there=_records, most=180):
        k = hashlib.sha1(json.dumps([*same, *what], sort_keys=True).encode()).hexdigest()
        if k not in there:
            there[k] = paint()
            while len(there) > most:                           # 90 drawings, 1.8 MB each
                there.popitem(last=False)
        there.move_to_end(k)
        return there[k]

    def steps(draws):
        base = sk.Matrix()
        if mirror:
            base.setScale(-1, 1)
        c = Canvas(base)
        c.translate(*t["at"])
        for name, draw in draws:
            with c.part(PART.get(name, "body")), _plainly(who, q.name):
                c.save()
                draw(c)
                c.restore()
        return c.ops

    def body():
        rig = unpack(t, q)
        made = q.parts(rig, q.neck(rig), rest, mirror)
        i = next(i for i, (n, _) in enumerate(made) if n == "head")
        return steps(made[:i]), steps(made[i + 1:])

    lives = any("late" in b for b in bends)                    # night/alive.py: every picture has another body, so only the last ones are kept

    def skull(d=d):
        neck = q.neck(unpack(t, q))
        return steps([("head", lambda c: q.head(c, neck, nodded(d, rest), mirror))])

    def carried():
        ops = kept(lambda: skull({**d, "bend": ()}), "head alone", q.words("neck", "head")) if lives else skull()
        for b in bends:
            ops = _carried(ops, b, mirror)
        return ops
    words = q.words("parts", "neck")
    under, over = kept(body, "body", words)
    if bends:
        points = kept(lambda: [_Points(v) for v in (under, over)], "points", words)
        moved = lambda: [v.bent(bends, mirror) for v in points]
        under, over = kept(moved, "bent", words, bends, there=_moments, most=4) if lives else kept(moved, "bent", words, bends)
    made = under + ([Op("fill", "face", "", (), sk.Paint(), sk.Path())] if not head else carried() if lives else kept(carried, "head", q.words("neck", "head"), bends)) + over
    return rubber.carry(made, d, mirror) if d.get("rubber") else made


def play(c, d, look=None, who=None, state=None, front=()):
    """A drawing of a take on the canvas of the film machine, or on a real one (the sheets of chart.py)."""
    taking = isinstance(c, Canvas)
    mirror = taking and c.getTotalMatrix().getScaleX() < 0
    ops = record(d, look, who, state, mirror)
    if not taking:
        return lay(c, ops)
    arms = {f"arm{q[-1]}" for q in front}                      # "hand.L": this arm lies on the table
    c.ops += [Op(o.kind, "front", o.block, o.clips, o.paint, o.path, o.what, o.matrix) if o.part in arms else o for o in ops]
    _tell(c, d)


def _tell(c, d):
    """Where head, hand and feet are."""
    p = d["face"]["points"]
    c.head(tuple(p["crown"]), tuple(p["chin"]))
    a, b = c._spot(p["crown"]), c._spot(p["chin"])
    c.places["head"]["down"] = (b - a) / (np.hypot(*(b - a)) or 1.)
    c.grip(*d["grip"]["right"][:2])
    if d.get("floor"):
        c.feet(*[tuple(q) for q in d["floor"]])


def furniture(c, take, things):
    """Chairs and tables as the film paints them. False: nobody has said how, the kit does it."""
    for who, q in take["people"].items():
        if is_by(q):
            s = Somebody(who, q.get("look"))
            if hasattr(s.m, "furniture"):
                s.m.furniture(c, sorted(things, key=lambda t: -t["far"]))
                return True
    return False


class Painted(Drawing):
    """A drawing of a take in the film machine. It is painted when somebody wants to see it. Where head, hand and feet are the take knows without that: a check of a scene asks two hundred
    drawings for it, and one of them may take a second to paint."""

    def __init__(self, name, told, look, who, state, mirror):
        self.name, self.kind, self.mirror, self.file, self.missing, self.heads = name, "people", mirror, None, False, 1.
        self.told, self.side, self._words, self._made = told, -1 if mirror else 1, (look, who, state), None
        base = sk.Matrix()
        if mirror:
            base.setScale(-1, 1)
        self.canvas = Canvas(base)
        _tell(self.canvas, told)
        self.places = self.canvas.places
        h, room = self.places["head"], lambda x0, y0, x1, y1: sk.Rect.MakeLTRB(*((-x1, y0, -x0, y1) if mirror else (x0, y0, x1, y1)))
        self.head = float((h["chin"] - h["crown"]) @ h["down"])
        self.middle = h["crown"] + h["down"] * self.head / 2
        self._room = room(*told["box"])
        self._bare, self._light = None, room(*told["about"]) if "about" in told else None
        self.reading = Head(self, look, who, state)

    def _steps(self):
        if self._made is None:
            play(self.canvas, self.told, *self._words)
            ops = self.canvas.ops
            self._made, self._room = ([o for o in ops if o.part != "front"], [o for o in ops if o.part == "front"]), extent(ops) or self._room
        return self._made

    @property
    def bare(self):
        """What the film machine keeps of a person. A body that lives (night/alive.py) comes without the head at rest: every picture paints the head of its moment, nobody sees the other one, and it costs a third of the whole person."""
        if "about" not in self.told:
            return self.ops
        if self._bare is None:
            self._bare = record(self.told, *self._words, self.mirror, head=False)
        return self._bare

    ops = property(lambda self: self._steps()[0])
    front = property(lambda self: self._steps()[1])
    box = property(lambda self: self._room)
    about = property(lambda self: self._light or self._room)   # the light goes by it: on a body that lives it stands still


# -------------------------------------------------------------------- the face
class Head:
    """Takes the place of night.face.Face. That one bends the lines of a drawn face; here the head is painted anew."""

    def __init__(self, d, look=None, who=None, state=None):
        t = d.told["rig"]
        self.d, self.mirror, self.at, who = d.told, d.mirror, t["at"], _who(d.told, who, look)
        self.q = Somebody(who, look, state)
        self.rig = unpack(t, self.q)
        self.neck = self.q.neck(self.rig)
        h = d.places["head"]
        self.told, self.crown, self.chin, self.middle, self.mm, self.ey = h, h["crown"], h["chin"], d.middle, d.head / 225, h["down"]
        self.ex = np.array((self.ey[1], -self.ey[0]))
        self.frown, self.open = -3., .4                        # a mild face with open eyes: what "listen" starts from
        self.eyes = self.brows = [self]                        # there is nothing a face can be told that this one has no part for
        self.mouth, self.irises, self.skin = self, {0: self}, []
        r = 1.05 * float(np.hypot(*(self.chin - self.crown)))
        x, y = (self.crown + self.chin) / 2
        self.room = sk.Rect.MakeLTRB(float(x - r), float(y - r), float(x + r), float(y + r))      # a mouth that shouts and a jaw that falls need more paper than a head at rest

    def span(self, ops):
        mine = [i for i, o in enumerate(ops) if o.part == "face"]
        return (mine[0], mine[-1] + 1) if mine else (0, 0)

    def steps(self, ops, s):
        yield lambda c: self.paint(c, s)

    def paint(self, c, s):
        c.save()
        if self.mirror:                                        # everything is said for the picture: a person laid the other way round looks the other way
            c.scale(-1, 1)
            s = {**s, "look": np.array([-float(s["look"][0]), float(s["look"][1])]), "turn": -s["turn"]}
        for b in reversed(self.d.get("bend", ())):
            c.concat(_bent(b).matrix)
        if self.d.get("rubber"):
            c.concat(rubber.head(self.d))
        c.translate(*self.at)
        self.q.head(c, self.neck, nodded(self.d, s), self.mirror)
        c.restore()


# -------------------------------------------------------------------- a bent drawing (scripts/bend.py): the same lines, carried along
def body_of(bend):
    """bend.Body for a figure whose head may be large. The plugin's own thinks that the chin lies half a grown-up's head under its middle."""
    ease = lambda u: (lambda v: v * v * (3 - 2 * v))(np.clip(u, 0, 1))
    turned = lambda p, a, o: (p - o) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + o

    class Body(bend.Body):
        def __init__(self, d, np_):
            super().__init__(d, np_)
            self.turn, self.big = float(d["face"].get("turn") or 0), float(np.hypot(*(self.chin - self.head))) / (.5 * self.T)
            self.front = False                                 # this head nods with a drawing of its own, so nothing becomes a tilt

        def chest(self, p, m):
            out = turned(self.belt + (1 + m["lean"]) * (p - self.belt), math.radians(m["tip"]) * self.way, self.belt) + np.array([m["side"], m["down"]]) * self.T
            if m.get("twist"):                                 # only from night/alive.py: the front of the chest goes to one side, its edges hardly. Seen from behind it is the back, and it goes the other way
                out[:, 0] += .42 * self.T * math.cos(math.radians(self.turn)) * np.sqrt(np.clip(1 - ((p[:, 0] - self.belt[0]) / (1.15 * self.T)) ** 2, 0, 1)) * math.sin(math.radians(m["twist"]))
            return out

        def seen_nod(self, m):
            """What of a nod is a turn in the picture: all of it from the side, nothing from the front."""
            return (m["nod"] * abs(math.sin(math.radians(self.turn))) + m["tip"]) * self.way + m.get("roll", 0.)

        def skull(self, q, m):
            return self.chest(self.neck[None], m)[0] + (1 + m["lean"]) * (turned(q, math.radians(self.seen_nod(m)), self.neck) - self.neck)

        def go(self, q, m, arm=None, stay=False):
            q, m = np.asarray(q, float).reshape(-1, 2), {"sway": 0., **m}
            if arm in ("L", "R"):
                return super().go(q, m, arm, stay)
            T, H, across = self.T, self.head, np.array([self.down[1], -self.down[0]])
            t, x, c = (q - H) @ self.down / T, (q - H) @ across / T, self.chest(q, m)
            c[:, 0] += (q[:, 0] - H[0]) * m["breath"] * np.exp(-((t - 1.35) / .55) ** 2)
            c[:, 1] -= m["shrug"] * T * ease((np.abs(x) - .18) / .55) * (1 - ease((t - .9) / 1.5))
            out = q + (c - q) * (1 - ease((t - 1.25) / max(.4, self.long - 1.25)))[:, None]
            u, side = t / self.big, (q - self.neck) @ across / T
            k = (1 - ease((u - .42) / .30)) * (1 - ease((np.abs(side) - .45) / .4)) if arm == "body" else 1 - ease((u - .60) / .30)      # a collar stays on the shoulders
            return out + (self.skull(q, m) - out) * k[:, None]
    return Body


class _Bend:
    """b: {"m": what is bent, "stay": do the hands stay, "from": the drawing it came from}, written by bent()."""

    def __init__(self, b):
        import bend
        self.b, self.body = b, body_of(bend)(b["from"], np)
        c, m, self.matrix = self.body.crown, b["m"], sk.Matrix()      # a head does not bend. It turns round the neck
        q, k = self.body.skull(c[None], m)[0], 1 + m["lean"]
        self.matrix.setRotate(self.body.seen_nod(m), float(c[0]), float(c[1]))
        self.matrix.postScale(k, k, float(c[0]), float(c[1]))
        self.matrix.postTranslate(*(float(v) for v in q - c))
        self.nod = m["nod"] * math.cos(math.radians(self.body.turn))
        if "late" in b:                                        # seen from behind a chin goes down as well
            self.nod = abs(self.nod) * (1 if m["nod"] > 0 else -1)

    def go(self, points, part):
        arm, stay = part[-1] if part in ("armL", "armR") else "body", self.b["stay"]
        stay = arm in stay if isinstance(stay, str) else stay
        if "late" in self.b:                                   # the cloth goes some pictures after the bones
            from . import alive
            return alive._through(self.body, points, [self.b["m"], *self.b["late"]].__getitem__, arm, stay)
        return self.body.go(points, self.b["m"], arm, stay)


@lru_cache(64)
def _bends(text):
    return _Bend(json.loads(text))


def _bent(b):
    return _bends(json.dumps(b, sort_keys=True))


def nodded(d, s):
    """The face, with what a bend nods the head and one does not see as a turn in the picture."""
    n = sum(_bent(b).nod for b in d.get("bend", ()))
    return {**s, "nod": s["nod"] + n} if n else s


def bent(bend, d, m, stay, late=None):
    """bend.drawing for these people: nothing is painted here, the drawing only learns how it is bent. night/alive.py: stay names the hands that stay ("L", "LR", ""), late has the bones 1, 2, 3 and 4 pictures ago."""
    b, more = body_of(bend)(d, np), {} if late is None else {"late": late}
    still = {} if late is None else {"about": d.get("about", d["box"])}      # the light on somebody who breathes stands still
    one = lambda p, who=None: [round(float(v), 1) for v in b.go(p, m, who, who in stay if isinstance(stay, str) and who else bool(stay))[0]]
    limb = lambda k: k.split()[0][0].upper() if k.split()[-1] in ("elbow", "wrist") else None
    room = max(abs(m[k]) for k in ("side", "down", "shrug")) * d["head"] + (abs(m["lean"]) + abs(m["breath"]) + math.radians(abs(m["tip"]) + abs(m["nod"]))) * max(d["box"][3] - d["box"][1], d["box"][2] - d["box"][0]) * .5
    return {**d, "face": {**d["face"], "points": {k: one(p) for k, p in d["face"]["points"].items()}}, "joints": {k: one(p, limb(k)) for k, p in d["joints"].items()},
            "grip": {k: one(p, k[0].upper()) for k, p in d["grip"].items()}, "box": [round(v + (-room if i < 2 else room), 1) for i, v in enumerate(d["box"])], **still,
            "bend": [*d.get("bend", ()), {"m": {k: float(v) for k, v in m.items()}, "stay": stay if isinstance(stay, str) else bool(stay), **more, "from": {
                "face": {"turn": d["face"].get("turn", 0), "points": {k: d["face"]["points"][k] for k in ("crown", "chin")}}, "head": d["head"], "joints": d["joints"]}}]}


class _Points:
    """The outlines of painted steps as points. They are found once for a drawing, and each bend moves all of them in one sum."""

    def __init__(self, ops):
        self.ops, self.at, rows, ends = ops, {}, {}, {}
        for o in ops:
            for p, part in [(q.path, q.part) for q in o.clips] + [(o.path, o.part)] * (o.path is not None):
                if (id(p), part) not in self.at:
                    self.at[id(p), part] = p, (cuts := [])
                    for v in outlines(p, 4.):
                        i = ends.get(part, 0)
                        ends[part] = i + len(v)
                        cuts.append((i, i + len(v)))
                        rows.setdefault(part, []).append(v)
        self.points = {part: np.vstack(v) for part, v in rows.items()}

    def bent(self, bends, mirror):
        P, flip, clips = self.points, np.array([-1. if mirror else 1., 1.]), {}
        for b in bends:
            P = {part: _bent(b).go(v * flip, part) * flip for part, v in P.items()}
        new = {k: filled([P[k[1]][i:j] for i, j in cuts], p) for k, (p, cuts) in self.at.items()}
        for o in self.ops:
            if id(o.clips) not in clips:
                clips[id(o.clips)] = tuple(Clip(new[id(q.path), q.part], q.how, q.part) for q in o.clips)
        return [Op(o.kind, o.part, o.block, clips[id(o.clips)], o.paint, None if o.path is None else new[id(o.path), o.part], o.what, o.matrix) for o in self.ops]


def _carried(ops, b, mirror):
    """A head does not bend. It goes along as a whole, turned round the neck."""
    m, seen = _bent(b).matrix, {}
    if mirror:
        f = sk.Matrix()
        f.setScale(-1, 1)
        m = sk.Matrix.Concat(sk.Matrix.Concat(f, m), f)

    def path(p):
        if id(p) not in seen:
            seen[id(p)] = sk.Path(p), p                        # p too: its number must not go to somebody else meanwhile
            seen[id(p)][0].transform(m)
        return seen[id(p)][0]
    return [Op(o.kind, o.part, o.block, tuple(Clip(path(q.path), q.how, q.part) for q in o.clips), o.paint, None if o.path is None else path(o.path), o.what, o.matrix) for o in ops]


# -------------------------------------------------------------------- what a chart asks for (scripts/chart.py)
# The points of a face in head units, seen from the front: right in the picture, down, towards us. The person's own left is on the right
FACE = {"crown": (0, -50, 0), "hairline": (0, -36, 26), "brow": (0, -14, 38), "nose bridge": (0, -8, 38), "nose tip": (0, 8, 50), "nose base": (0, 14, 42), "upper lip": (0, 22, 40), "mouth": (0, 26, 40), "lower lip": (0, 30, 39),
        "chin front": (0, 44, 32), "chin": (0, 50, 0), "nape": (0, 30, -30), "back of head": (0, -8, -46)}
_SIDES = {"eye outer": (22, -6, 30), "eye inner": (7, -6, 37), "nose wing": (7, 13, 40), "mouth corner": (15, 25, 34), "ear": (40, 4, -4), "ear top": (40, -8, -4), "ear lobe": (39, 14, -2), "cheek": (26, 14, 30), "jaw": (32, 32, 8), "temple": (34, -18, 14)}
FACE.update({f"{w} {n}": (x * q, y, z) for w, q in (("left", 1), ("right", -1)) for n, (x, y, z) in _SIDES.items()})


def points(n):
    """Every point of FACE in the points of the rig. n: what neck() says. Crown and chin lie on the axis of the drawn head: all sizes are measured from them."""
    a, b, t = (math.radians(n.get(k, 0)) for k in ("turn", "nod", "tilt"))
    out = {}
    for name, (x, y, z) in FACE.items():
        if name not in ("crown", "chin"):
            y, z = y * math.cos(b) + z * math.sin(b), z * math.cos(b) - y * math.sin(b)
            x = x * math.cos(a) + z * math.sin(a)
        out[name] = np.asarray(n["at"], float) + n["k"] * np.array([x * math.cos(t) - y * math.sin(t), x * math.sin(t) + y * math.cos(t)])
    return out


def places(q, look=None):
    """A drawing with everything the stage knows about it (q). The points of the small head of the body give way to those of the drawn head, and the hands to the drawn ones."""
    s = Somebody(q["rig"]["who"], look)
    rig, mid = unpack(q["rig"], s), np.array(q["rig"]["at"], float)
    n, one = s.neck(rig), lambda v: [round(float(x), 1) for x in np.asarray(v, float)[:2] + mid]
    q["face"] = {**q["face"], "points": {k: one(v) for k, v in points(n).items()}, "hidden": [], "turn": round(float(n["turn"]), 1)}
    if hasattr(s.m, "grip"):
        q["grip"] = {side: one(s.ask("grip", rig, side[0].upper())) for side in ("left", "right")}
    return q


class Wearer:
    """Takes the place of stage/dressed.py: ask(t) -> (name, draw). draw() gives the bones and the box of the drawing."""

    def __init__(self, who, look, body, pose, skin, cam, side="left", bones=False):
        self.who, self.look, self.body, self.pose, self.cam, self.middle, self.bones = who, look, body, pose, cam, (cam["W"] // 2, cam["H"] // 2), bones
        self.mind = q = Somebody(who, look)                    # what is wrong is said before the work begins
        rest = pack(who, look, {n: np.eye(3) for n in body.J}, body.J, dict(at=[0, -60, 1], right=[1, 0, 0], up=[0, 0, 1], fwd=[0, 1, 0], f=6000.), body)
        rig = unpack(rest, q)                                  # the body at rest, seen from far away: how high are chin and crown?
        n, one = q.neck(rig), 6000. / float(rig.far(rig.P["head"])[0])
        chin, crown = ((rig.eye[2] - (n["at"][1] + y * n["k"]) / one) / rig.H for y in (50, -50))
        if max(abs(a - b) for a, b in zip((chin, crown), stands(look))) > .015:
            print(f"  LOOK {who} is not as tall as cast/{who}.json says. Write into people/{look['by']}.py:  STANDS = {chin:.3f}, {crown:.3f}", flush=True)

    def ask(self, t):
        """The name of a kept drawing: its bones, seen from this camera, and the cast file. The code that paints is not in it, or one better brush stroke would throw away the work of
        everybody who is making a take. What is printed hangs on all the code: sources(). The box is the one of the day the drawing was made; Painted measures it anew."""
        q = pack(self.who, self.look, *self.pose(t), self.cam, self.body)
        if self.bones:                                         # chart.py take: no name, for nothing is painted and nothing kept
            return None, lambda: dict(rig=q, box=reckoned(unpack(q, self.mind), self.mind))
        return hashlib.sha1(json.dumps(["pose", self.look, q], sort_keys=True).encode()).hexdigest()[:24], lambda: self.draw(q)

    def draw(self, q):
        x, y = self.middle                                     # painted where moved() will lay it: then the strip and the clip find it painted already
        b = extent(record({"rig": {**q, "at": [x, y]}}, self.look))
        return dict(rig=q, box=[round(v, 1) for v in (b.left() - 4 - x, b.top() - 4 - y, b.right() + 4 - x, b.bottom() + 4 - y)])


def reckoned(rig, somebody):
    """The box round a person without painting: round every joint there is room for limb and cloth, round the head for hair and a hat. Always larger than the drawing. The film measures the drawing itself."""
    n, k = somebody.neck(rig), rig.f / float(rig.far(rig.P["spine01"])[0])
    v = [(*n["at"], 100. * abs(n["k"]))]                       # a head is 100 high, and the hat of the example on the page (toon/Toon.md) reaches almost 89 above its middle
    for bone, p in rig.P.items():
        r = k * (.11 if bone.startswith(("finger", "metacarpal", "wrist", "foot", "toes")) else .15 if bone.startswith(("lowerarm", "lowerleg")) else .17)
        v += [(*rig.see(q), r) for q in (p, rig.tip(bone))]
    x, y, r = np.array(v, float).T
    return [round(float(q), 1) for q in ((x - r).min(), (y - r).min(), (x + r).max(), (y + r).max())]


def moved(d, x, y):
    """The same drawing with its middle at (x, y)."""
    return {**d, "rig": {**d["rig"], "at": [x, y]}, "box": [round(v + (x, y)[i % 2], 1) for i, v in enumerate(d["box"])]}


# -------------------------------------------------------------------- under the feet
def shadow(c, person, spots, size, colour):
    """What lies under the feet of somebody who stands. spots: where the feet are; size: a head of the film (23 cm) in points."""
    who = person["drawings"][0]["rig"]["who"]
    s = Somebody(who, person.get("look"))
    if hasattr(s.m, "shadow"):
        return s.m.shadow(c, spots, size, colour)
    under, w = sk.Path(), size * .27 * big(person)
    edge = np.array([(-1.02, .02), (-.84, -.10), (-.42, -.15), (.10, -.12), (.62, -.15), (1.02, -.07), (1.20, .03), (.98, .12), (.44, .14), (-.10, .18), (-.66, .13)])      # drawn once by hand, a little longer on the side away from the light
    for i, (x, y) in enumerate(spots):
        q = edge * [1 - .08 * i, 1 + .1 * i]
        p, n = sk.Path(), len(q)
        mid = [(q[j] + q[(j + 1) % n]) / 2 for j in range(n)]
        p.moveTo(*(float(v) for v in mid[-1] * w + (x, y)))
        for j in range(n):
            p.quadTo(*(float(v) for v in q[j] * w + (x, y)), *(float(v) for v in mid[j] * w + (x, y)))
        p.close()
        under = sk.Op(under, p, sk.PathOp.kUnion_PathOp) or p  # both feet in one shape: where two shadows meet it does not get darker
    k = sk.Paint(AntiAlias=True, Color=int(colour, 16) | round(.42 * 255) << 24)
    k.setBlendMode(sk.BlendMode.kMultiply)
    c.drawPath(under, k)
