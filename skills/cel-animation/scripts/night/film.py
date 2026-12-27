"""The film machine: one table of layouts (film.json) becomes pictures, sheets, clips and the finished film.

Everything in the table is said in points of the painting of the place. A person who stands at one point of the room in the wide shot
stands at the same point in the close-up: only the camera moves. That is why nobody jumps at a cut, and why a close-up needs no numbers of its own.

Layers slide against each other when the camera travels. At the first frame of every shot they lie exactly as painted."""
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia as sk

from . import acting, airs, alive, by, life, plan, press, rubber, sound, takes, worn
from .drawing import KIT, Canvas, Plate, Wrong, cut_to, extent, files_of, find, open_code, open_picture, over_the_hand, plate, play, recorded, sheet_for, skin_of, surface, together, visible
from .effects import FIELDS as EFFECT_FIELDS
from .effects import USUAL, Effect, paint, painted
from .face import Face

FILM = {"made_of", "title", "frame", "fps", "voices", "marks", "beds", "rooms", "loudness", "paper", "shots", "note"}
SHOT = {"shot", "place", "frames", "camera", "to", "ease", "follow", "depth", "state", "people", "things", "effects", "light", "blur", "says", "sounds", "music", "note", "gone", "meant", "wind", "still", "clip", "heat"}
CLIP = {"clip", "look", "start", "clip_from", "until", "after", "each", "fit", "focus", "grain", "bare", "mask", "screen", "layer"}      # a real film on a drawn screen: the words of toon/screen.py
PERSON = {"who", "take", "posture", "wanted", "only_things", "stands", "arms_over", "from", "drawing", "at", "head", "size", "away", "mirror", "in_front_of", "face", "changes", "state", "blinks", "light", "enters", "leaves", "lives"}
THING = {"thing", "which", "turns", "name", "on", "x", "y", "at", "in", "hand", "path", "ends", "begins", "size", "away", "mirror", "in_front_of", "covers", "behind", "state", "changes", "from", "until", "shadow", "held", "over", "because", "worn", "spot", "up", "kept"}
LINE = {"who", "says", "at", "file", "loud", "pan", "near"}
SOUND = {"sound", "how", "at", "for", "loud", "pan", "hit"}
MUSIC = {"music", "how", "at", "for", "hits", "leave", "loud", "pan"}
BED = {"sound", "how", "from", "to", "loud", "pan", "fade"}
SILENT = {"sound", "soundkit", "soundtest", "waves", "rooms", "noises", "music", "cartoon", "orchestra", "megaphone", "players", "hearing", "aftermix", "checks", "gate", "night", "press"}      # files of this folder that draw nothing: a new note in the music prints no shot anew. What a line does to a mouth is in the stamp by its loudness
UNSEEN = {"says", "sounds", "music", "note", "meant", "gone", "heat"}      # fields of a shot that change nothing in its pictures. A line counts as it is heard (parts)
EYE = 32.                       # degrees: so far down (or up) eyes turn, the rest is done by the head
LONG = 3.5                      # a held thing so many times longer than wide turns with the hand
LIGHT = dict(warm="ffffff", cold="ffffff", angle=20., strength=.5, shadow="33243a", veil=None, low=None)      # low: a light near the ground behind the people, {"at": [x, y] on the ground of the painting}. Then they throw a long shadow


def known(where, row, fields, needed=()):
    bad = [k for k in row if k not in fields]
    if bad:
        raise Wrong(f"{where}: no field is called {', '.join(map(repr, bad))}. There are: {', '.join(sorted(fields))}")
    for k in needed:
        if k not in row:
            raise Wrong(f"{where}: {k!r} is missing")


_number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
_point = lambda v: isinstance(v, (list, tuple)) and len(v) == 2 and all(map(_number, v))
_rows = lambda good: lambda v: isinstance(v, (list, tuple)) and all(isinstance(q, (list, tuple)) and good(q) for q in v)
_when = lambda v: _number(v) or isinstance(v, str)             # a picture of the shot, or "hears", "meet"
SHAPES = {                                                     # how a word is written that has more than one part: {word: (is it right?, what it looks like)}
    "path": (_rows(lambda q: len(q) in (3, 4) and all(map(_number, q))), "[[picture, x, y], ...]"),
    "changes": (_rows(lambda q: len(q) == 2 and _when(q[0]) and isinstance(q[1], dict)), "[[picture, {what changes}], ...]"),
    "held": (_rows(lambda q: len(q) == 2 and _when(q[0]) and isinstance(q[1], (str, dict))), "[[picture, \"ann left\" or {\"on\": \"table\"}], ...]"),
    "stands": (_point, "[x, y]"), "head": (_point, "[x, y]"), "state": (lambda v: isinstance(v, dict), "{\"word\": value}"), "face": (lambda v: isinstance(v, dict), "{\"brow\": \"worried\", ...}"),
    **{k: (_number, "a number") for k in ("size", "away", "x", "y")}}


def shaped(where, row):
    """A word in the wrong form is named here, with the right one beside it. Else every program after this one stops at it with words of its own."""
    for k, v in row.items():
        good, form = SHAPES.get(k, (None, None))
        if good and v is not None and not good(v):
            raise Wrong(f"{where}: \"{k}\" is written {form}, not {str(v)[:80]}")


def screens(home):
    """toon/screen.py, which lays a real clip on a drawn screen. The folder of the film comes onto the path first, as for its places: a toon/ of its own wins, and the plugin's is found too."""
    if str(home) not in sys.path:
        sys.path.append(str(home))
    from toon import screen
    return screen


# -------------------------------------------------------------------- places
class Place:
    """A painted place in layers, from far to near. away: how far a layer is, 1 is where people stand, 2 twice as far, .8 nearer than they are."""

    def __init__(self, home, name):
        self.name, self.home = name, home
        self.file = next((f for f in (Path(home) / "places" / f"{name}.py", Path(home) / "places" / f"{name}.json") if f.exists()), None)
        self.missing = self.file is None
        told, self.acts = {}, {}
        if self.missing:
            told = dict(size=(3840, 2160), head=230, eye=600, layers=[["room", 1.]], ledges=dict(floor=["room", [0, 3840], [1850, 2100]], table=["room", [0, 3840], [1190, 1230]]))
            self.draw = {"room": _room}
        elif self.file.suffix == ".py":
            m = open_code(self.file, home)
            told = {k: getattr(m, k.upper()) for k in ("size", "head", "layers", "ledges", "light", "singles", "effects", "blur", "eye") if hasattr(m, k.upper())}
            self.draw, self.acts = {n: getattr(m, n) for n, _ in told.get("layers", ())}, dict(getattr(m, "ACTS", {}))      # acts: what moves inside it (acts.py)
            if twice := sorted(set(self.acts) & set(USUAL)):
                raise Wrong(f"place {name}, ACTS: {', '.join(twice)} is an effect of the film machine already. Give yours another name")
        else:
            told = json.loads(self.file.read_text(encoding="utf-8"))
            self.draw = {n: self._picture(n, told) for n, _ in told["layers"]}
        if "head" not in told or "layers" not in told:
            raise Wrong(f"place {name}: HEAD (how high a head is in this painting) and LAYERS (name and distance, from far to near) are needed")
        self.told = told
        self.w, self.h = told.get("size", (3840, 2160))
        self.head, self.layers = float(told["head"]), sorted(((n, float(a)) for n, a in told["layers"]), key=lambda q: -q[1])
        self.away = dict(self.layers)
        self.ledges, self.light, self.singles, self.effects = told.get("ledges", {}), {**LIGHT, **told.get("light", {})}, told.get("singles", {}), told.get("effects", ())
        self.alive = [q for q in told.get("alive", ()) if q["layer"] in self.away]       # what lives in it, each with a strip of its phases
        made, self.deep = (told.get("made") or {}).get("camera"), None      # how far away the things on the ground are, and one metre at one metre
        if made and told.get("deep"):
            self.deep = .5 * 240 ** (open_picture(self.file.parent / told["deep"]).toarray()[..., 0] / 255.), made["distance"] * made["points_for_a_metre"], told["size"][0]
        brush = painted() or any(hasattr(q, "paint") for q in self.draw.values())      # strokes of a brush, softened by a filter, look like a photograph. toon/gouache.py marks its layers with "paint"
        self.blur, self.eye = float(told.get("blur", 0. if brush else 1.)), told.get("eye")       # eye: the line of the horizon in this painting, or None
        self.last_far = max([i for i, (_, a) in enumerate(self.layers) if a >= 1], default=-1)
        self._ops = {}

    def _picture(self, layer, told):
        def draw(c, state):
            words = [k if v is True else str(v) for k, v in state.items() if v]
            base = self.file.parent
            file = next((f for f in [base / f"{self.name}.{layer}.{w}.png" for w in words] + [base / f"{self.name}.{layer}.png"] if f.exists()), None)
            if file is None:
                raise Wrong(f"place {self.name}: the picture {self.name}.{layer}.png is missing")
            im = open_picture(file)
            c.save()
            x, w = told.get("beyond", {}).get(layer, (0, self.w))      # a near layer of a painting that goes along is longer than the others
            c.translate(x, 0)
            c.scale(w / im.width(), self.h / im.height())
            c.drawImage(im, 0, 0)
            c.restore()
        return draw

    def ops(self, layer, state, zoom):
        k = layer, json.dumps(state, sort_keys=True), round(math.log2(max(zoom, .01)) * 4)      # lines are drawn anew for another size, not for every small push
        if k not in self._ops:
            c = Canvas(zoom=zoom)
            self.draw[layer](c, dict(state))
            self._ops[k] = c.ops
        return self._ops[k]


def _room(c, state):
    """An empty room in the usual scale: people stand on 1950, one metre is 1000 points, the eye is 1.35 m high and 6 m away. The wall is 3 m behind them, a sideboard stands at it."""
    c.drawRect(sk.Rect.MakeWH(3840, 2160), paint("b8b4ae"))
    c.drawRect(sk.Rect.MakeLTRB(0, 1500, 3840, 2160), paint("a39d95"))
    line = paint("948e86")
    for z in (3, 2, 1, 0, -1):                                 # a line on the floor for each metre
        y = 600 + 1350 * 6 / (6 + z)
        c.drawRect(sk.Rect.MakeLTRB(0, y, 3840, y + 5), line)
    for x in range(-9, 10):
        p, k = sk.Path(), 6 / 9
        p.moveTo(1920 + 1000 * x * k, 1500), p.lineTo(1920 + 1000 * x * 1.4, 600 + 1350 * 1.4)
        c.drawPath(p, sk.Paint(AntiAlias=True, Color=sk.Color(0x94, 0x8e, 0x86), Style=sk.Paint.kStroke_Style, StrokeWidth=5))
    c.drawRect(sk.Rect.MakeLTRB(0, 1190, 3840, 1230), paint("a8a29a"))


# -------------------------------------------------------------------- the camera
def slow(t, a=.24):
    """0 to 1 with a soft start and a soft end, even in between."""
    t = min(max(t, 0.), 1.)
    v = 1 / (1 - a)
    if t < a:
        return v * t * t / (2 * a)
    if t > 1 - a:
        return 1 - v * (1 - t) ** 2 / (2 * a)
    return v * (t - a / 2)


class Camera:
    """The middle of the picture and its width in the painting, at the beginning and at the end."""

    def __init__(self, film, first, last, when, depth, way=None):
        self.w, self.h, self.way = film.w, film.h, way         # way: how much of the move is done on every picture, for a camera that goes with somebody
        (x0, y0, w0), (x1, y1, w1) = first, last or first
        self.x, self.y, self.width = x0, y0, w0
        self.k = film.w / w0                                   # points of the frame for one point of the painting
        self.push, self.go = 1 - w1 / w0, ((x1 - x0) * self.k, (y1 - y0) * self.k)
        self.moves = abs(self.push) > 1e-6 or math.hypot(*self.go) > .01
        self.when, self.depth = when, depth

    def u(self, f):
        if self.way is not None and self.moves:
            return float(np.interp(f, np.arange(len(self.way)), self.way))
        return slow((f - self.when[0]) / max(1, self.when[1] - self.when[0])) if self.moves else 0.

    def spot(self, x, y):
        """A point of the painting in the first frame."""
        return (x - self.x) * self.k + self.w / 2, (y - self.y) * self.k + self.h / 2

    def paint(self):
        m = sk.Matrix()
        m.setScale(self.k, self.k)
        m.postTranslate(self.w / 2 - self.x * self.k, self.h / 2 - self.y * self.k)
        return m

    def step(self, away, u):
        """What the movement does to something at this distance: how much larger it gets round the middle, and where it goes."""
        q = 1 + (1 / away - 1) * self.depth
        k = 1 / max(.15, 1 - self.push * u * q)
        s = u * (.3 + .7 * q) * k
        return k, -self.go[0] * s, -self.go[1] * s

    def matrix(self, away, u):
        k, x, y = self.step(away, u)
        m = sk.Matrix()
        m.setScale(k, k)
        m.postTranslate(self.w / 2 * (1 - k) + x, self.h / 2 * (1 - k) + y)
        return m

    def room(self, away):
        """The part of the first frame, larger than the frame if needed, that this distance shows during the whole shot. And the largest size."""
        box, big = None, 1.
        for i in range(0, 9 if self.moves else 1):
            m, back = self.matrix(away, i / 8), sk.Matrix()
            m.invert(back)
            r = back.mapRect(sk.Rect.MakeWH(self.w, self.h))
            big = max(big, m.getScaleX())
            if box is None:
                box = r
            else:
                box.join(r)
        return box, big


# -------------------------------------------------------------------- what lies in a picture, one behind the other
class Item:
    """One thing in the picture. order: what is drawn later lies in front. key(f): two frames with the same key look the same."""
    away, order = 1., 0.

    def key(self, f):
        return None

    def paint(self, c, f):
        raise NotImplementedError


class Layer(Item):
    def __init__(self, shot, name, away, order):
        self.name, self.away, self.order = name, away, order
        cam = shot.camera
        room, big = cam.room(away)
        state = {k: v for k, v in shot.row.get("state", {}).items() if k not in ("wind", "still")}
        ops = shot.place.ops(name, {**state, "alive": True} if shot.lives and shot.place.alive else state, cam.k * shot.out)      # NAME.LAYER.alive.png: the layer without what lives in it
        k = shot.out * min(big, 2.5)
        k = math.ceil(room.width() * k - 1e-3) / room.width()  # whole pixels, or the edge of the painting shows as a dark line
        self.plate = plate(ops, cam.paint(), room, k)
        soft = shot.blur(away) * k
        if self.plate and soft > .4:
            f = surface(self.plate.image.width(), self.plate.image.height())
            f.getCanvas().drawImage(self.plate.image, 0, 0, sk.SamplingOptions(), sk.Paint(ImageFilter=sk.ImageFilters.Blur(soft, soft, sk.TileMode.kClamp)))
            self.plate.image = f.makeImageSnapshot()

    def paint(self, c, f):
        if self.plate:
            self.plate.lay(c)


class Alive(Item):
    """Something of the place that lives: a tree, the grass, a curtain, water. Every phase is a painting of its own, and the wind says which one lies there."""

    def __init__(self, shot, row, order):
        self.shot, self.row, self.order, self.name, self.away = shot, row, order, row["name"], shot.place.away[row["layer"]]
        self.now = self.plates = None

    def quiet(self):
        """The pictures on which somebody speaks before it: then it keeps still."""
        (x0, y0), (x1, y1) = self.shot.camera.spot(*self.row["box"][:2]), self.shot.camera.spot(*self.row["box"][2:])
        out = set()
        for p in self.shot.persons:
            r = 1.1 * p.size
            if getattr(p, "talk", None) and x0 - r < p.x < x1 + r and y0 - r < p.y < y1 + r:
                out |= set(range(min(p.talk) - 6, max(p.talk) + 9))
        return out

    def key(self, f):
        if self.now is None:                                   # all at once and always in this order: each looks for a moment at which nobody else moves
            all_ = [p for p in self.shot.items or () if isinstance(p, Alive)]
            taken = np.zeros(self.shot.n)
            for p in all_ if self in all_ else [self]:
                p.plan(len(all_), taken)
                taken[1:] += [a != b for a, b in zip(p.now, p.now[1:])]
        return self.now[min(max(f, 0), len(self.now) - 1)]

    def plan(self, many, taken):
        s, q = self.shot, self.row
        self.now = life.play(q["kind"], [tuple(v) for v in q["phases"]], s.n, s.start % 2, s.film.fps, s.wind, q.get("along", 0.), f"{s.place.name} {s.name} {self.name}", self.quiet(), many, taken)

    def _paint_all(self):
        q, s = self.row, self.shot
        room, big = s.camera.room(self.away)
        k = s.out * min(big, 2.5)
        k, soft, (x0, y0, x1, y1) = math.ceil(room.width() * k - 1e-3) / room.width(), s.blur(self.away) * k, q["box"]
        strip = sk.Image.open(str(s.place.file.parent / q["file"])).makeRasterImage()      # pieces are cut out of the picture itself: by way of an array the edges would get a black seam
        w, h, self.plates = x1 - x0, y1 - y0, {}
        for i in {self.key(f) for f in range(s.n)} - {None}:
            c = Canvas(zoom=1.)
            c.translate(x0, y0)
            a, b = i // q["across"] * h, i % q["across"] * w
            c.drawImage(strip.makeSubset(sk.IRect.MakeXYWH(b, a, w, h)), 0, 0)
            p = plate(c.ops, s.camera.paint(), room, k)
            if p and soft > .4:
                pad = math.ceil(3 * soft)
                f = surface(p.image.width() + 2 * pad, p.image.height() + 2 * pad)
                f.getCanvas().drawImage(p.image, pad, pad, sk.SamplingOptions(), sk.Paint(ImageFilter=sk.ImageFilters.Blur(soft, soft, sk.TileMode.kDecal)))
                p = Plate(f.makeImageSnapshot(), p.x - pad / p.k, p.y - pad / p.k, p.k)
            self.plates[i] = p

    def paint(self, c, f):
        if self.plates is None:
            self._paint_all()
        p = self.plates.get(self.key(f))
        if p:
            p.lay(c)


class Person(Item):
    """A held drawing whose face acts. Two plates: what stands behind the table, and what lies on it."""

    def __init__(self, shot, row, order, number):
        self.shot, self.row, self.order, self.who = shot, row, order, row["who"]
        self.name = row.get("drawing", row["who"])
        cam, place = shot.camera, shot.place
        self.away = float(row.get("away", 1.))
        mark = shot.film.marks.get(place.name, {}).get(self.who)
        self.true = place.head / self.away * cam.k             # how high a head is at this spot, in points of the frame
        self.size = float(row.get("size", self.true))
        if "head" in row:
            self.x, self.y = row["head"]
            self.at = ((self.x - cam.w / 2) / cam.k + cam.x, (self.y - cam.h / 2) / cam.k + cam.y)
        else:
            self.at = row.get("at", mark)
            if self.at is None:
                raise Wrong(f"shot {shot.name}, {self.who}: where? Say \"at\": [x, y] (the middle of the head, in the painting), or give {self.who} a place in \"marks\" of {place.name}")
            self.x, self.y = cam.spot(*self.at)
        self.states, self.pictures, self.fronts, self.tops, self.life = {}, {}, {}, {}, None
        self.first = self.drawing({**row.get("state", {}), **acting.split(row.get("face", {}))[1]})
        self.reading = self.first[1]

    # ---- the drawing in one of its own states
    def drawing(self, own):
        k = json.dumps({q: v for q, v in own.items() if q != "_l"}, sort_keys=True)
        if k not in self.states:
            home, name, mirror = self.shot.film.home, self.name, bool(self.row.get("mirror"))
            file = find(home, "people", name)
            words = {q: v for q, v in own.items() if q != "_l"}
            d = recorded(home, "people", name, words, mirror)
            if file and file.suffix == ".py":                  # now the size is known: once more, with lines for this size
                d = recorded(home, "people", name, words, mirror, self.size / d.head * self.shot.out)
            d.reading = d.reading or Face(d)
            self.states[k] = d, d.reading
        if "_l" in own and self.life and self.states[k][0].file and self.states[k][0].file.suffix == ".py":      # the same drawing on a body that has moved a little
            q = alive.bent_ops(self.states[k][0], self.life.bones(own["_l"], 0., -1 if self.row.get("mirror") else 1))
            return q, Face(q)
        return self.states[k]

    def matrix(self, d):
        k = self.size / d.head
        m = sk.Matrix()
        m.setScale(k, k)
        m.postTranslate(self.x - d.middle[0] * k, self.y - d.middle[1] * k)
        return m

    def act(self, faces):
        self.faces = faces

    def now(self, f):
        if not self.life:
            return self.faces[min(f // 2, len(self.faces) - 1)]
        f = min(max(f, 0), self.shot.n - 1)
        (face, own), t = self.faces[max(0, min((f - self.life.phase) // 2, len(self.faces) - 1))], self.life.at[f]
        return self.life.face(face, t, None if by.is_by(getattr(self, "told", {})) else self.turned(f)), {**own, "_l": t}

    def turned(self, f):
        """How far the drawn head looks to a side, in degrees, where that is known."""
        return 0.

    def there(self, f):
        """Has this person come into the shot already, and not left it? "enters": 12, "leaves": 90."""
        return self.row.get("enters", 0) <= f < self.row.get("leaves", 10 ** 9)

    def key(self, f):
        if not self.there(f):
            return False
        face, own = self.now(f)
        return acting.key(face), json.dumps(own, sort_keys=True)

    def picture(self, f):
        """The plate of this drawing. The last ones are kept, for a mouth comes back again and again."""
        k = self.key(f)
        if not k:
            return None
        if k not in self.pictures:
            if len(self.pictures) > 14:
                self.pictures.pop(next(iter(self.pictures)))
            face, own = self.now(f)
            d, reading = self.drawing(own)
            while self.life and len(self.fronts) > 14:         # every drawing of a living body is a new one: only the last ones are kept
                self.fronts.pop(next(iter(self.fronts)))
            room, big = self.shot.camera.room(self.away)
            big = self.shot.out * min(big, 2.5)
            m = self.matrix(d)
            if k[1] not in self.fronts:
                self.fronts[k[1]] = self._held(d.bare, reading, m, room, big)
            under, over, sheet, i, j = self.fronts[k[1]]
            if sheet is None:
                self.pictures[k] = None
                return None
            s = surface(*sheet[2:])
            c = s.getCanvas()
            if under:
                c.drawImage(under, 0, 0)
            c.save()
            c.translate(-sheet[0], -sheet[1])
            c.scale(big, big)
            c.concat(m)
            play(c, reading.steps(d.bare[i:j], face))
            c.restore()
            if over:
                c.drawImage(over, 0, 0)
            self.pictures[k] = self._lit(Plate(s.makeImageSnapshot(), sheet[0] / big, sheet[1] / big, big), m.mapRect(d.about))
        return self.pictures[k]

    def top_key(self, f):
        """Two frames with the same key have the same arms in front of the table."""
        k = self.key(f)
        return k and k[1]

    def top(self, f):
        """The plate of what lies in front of the table on this frame. The last ones are kept."""
        k = self.top_key(f)
        if not k:
            return None
        if k not in self.tops:
            while len(self.tops) > 14:
                self.tops.pop(next(iter(self.tops)))
            face, own = self.now(f)
            d, reading = self.drawing(own)
            (room, big), m = self.shot.camera.room(self.away), self.matrix(d)
            self.tops[k] = self._lit(self.over(d, reading, face, own, m, room, self.shot.out * min(big, 2.5)), m.mapRect(d.about))
        return self.tops[k]

    def over(self, d, reading, face, own, m, room, big):
        """What lies in front of the table: the arms on it."""
        return plate(d.front, m, room, big)

    def acted(self, d, reading, face):
        """The steps of the whole drawing with the head of this picture in it. (d.ops has the head at rest: whatever is cut by that one lies on a jaw that falls.)"""
        i, j = reading.span(d.bare)
        return [*d.bare[:i], *reading.steps(d.bare[i:j], face), *d.bare[j:]]

    def _held(self, ops, reading, m, room, big):
        """What lies under the head and what lies over it is painted once. So it is the same in every frame, pixel for pixel."""
        box = extent(ops)
        box = m.mapRect(box) if box else None
        if box:
            box.outset(.2 * self.size, .2 * self.size)         # a chin that goes down needs room
            if getattr(reading, "room", None):
                box.join(m.mapRect(reading.room))
        sheet = sheet_for(box, room, big) if box else None
        i, j = reading.span(ops)
        if sheet is None:
            return None, None, None, i, j
        out = []
        for part in (ops[:i], ops[j:]):
            if not part:
                out.append(None)
                continue
            s = surface(*sheet[2:])
            c = s.getCanvas()
            c.translate(-sheet[0], -sheet[1])
            c.scale(big, big)
            c.concat(m)
            play(c, part)
            out.append(s.makeImageSnapshot())
        return *out, sheet, i, j

    def _lit(self, p, box):
        return lit(p, box, {**self.shot.light, **self.row.get("light", {})})

    def paint(self, c, f):
        p = self.picture(f)
        if p:
            p.lay(c)

    def spot(self, name):
        """A place of the drawing in the first frame."""
        d = self.first[0]
        v = d.places.get(name)
        if v is None:
            return None
        m = self.matrix(d)
        q = [m.mapXY(float(p[0]), float(p[1])) for p in (v if isinstance(v, list) else [v])]
        q = [(p.x(), p.y()) for p in q]
        return q if isinstance(v, list) else q[0]

    def box(self):
        d = self.first[0]
        return self.matrix(d).mapRect(d.box)


class Taken(Person):
    """A person who moves: every drawing of a take (chart.py make) lies on its own picture. All have one size, one scale and one place on the floor, so nothing slides."""

    def __init__(self, shot, row, order, number):
        self.spot_of(shot.film, row)
        self.start = int(row.get("from", 0))
        self.moved, self.lived, self.points, self.touches = {}, {}, {}, None      # for a body that lives: its last drawings, where everything is on each picture (of a painted one, of one in ink), and what the hands touch
        self.counter, self.holds, self.tucked = None, [], {}   # the table this person stands behind; (from, until, sides, is there "covers") of what the hands hold; its arms without what a held thing covers
        super().__init__(shot, {**row, "at": head_at(shot, row)} if "head" not in row else row, order, number)

    def spot_of(self, film, row):
        self.whole = takes.take(film.home, row["take"])
        who = row["who"] if row["who"] in self.whole["people"] else next(iter(self.whole["people"])) if len(self.whole["people"]) == 1 else None
        if who is None:
            raise Wrong(f"{row['who']} is not in the take {row['take']}. There are: {', '.join(self.whole['people'])}")
        self.actor, self.told = who, self.whole["people"][who]

    def number(self, f):
        return takes.number(self.told["rows"], f - self.start)

    def turned(self, f):
        return float(self.told["drawings"][self.number(f)]["face"].get("turn") or 0)

    def lives_at(self, i, l):
        """Drawing i of the take on the body of picture l: where everything is, and how the painted steps are bent. The drawing itself, if this body cannot be bent."""
        if (i, l) not in self.lived:
            told = self.told["drawings"][i]
            self.lived[i, l] = self.life.bend(told, l, bool(self.row.get("mirror")), self.lying(i, l)) or told
        return self.lived[i, l]

    def contacts(self):
        """What the hands and feet of this person touch, as the chart says it: [{"part": "left hand", "on": "the table", "at": 12, "until": 40}]."""
        return self.told["contacts"] if "contacts" in self.told else rubber.contacts(self.shot.film.home, self.row["take"], self.actor)

    def lying(self, i, l):
        """The hands that stay where they are while the body breathes: what holds a thing, touches something or somebody, or lies on a table or a knee."""
        if self.life.hands in ("stay", "go"):
            return "LR" if self.life.hands == "stay" else ""
        if self.touches is None:
            rows = np.array(self.told["rows"], float)
            self.touches = {w: rubber.touching(self.contacts(), rows, w) for w in ("left", "right")}
        holds = {w for a, z, sides, _ in self.holds if a <= l < z for w in sides}
        lie = alive.lay(self.told["drawings"][i])
        return "".join(w[0].upper() for w in ("left", "right") if w in holds or w[0].upper() in lie or self.touches[w][i] or self.counter and self.high(l, w))

    def drawing(self, own):
        i = own.get("_d", 0)
        if by.is_by(self.told):
            return self._by(i, {**self.row.get("state", {}), **{k: v for k, v in own.items() if not k.startswith("_")}}, "_calm" in own, own.get("_l") if self.life else None)
        if "_l" in own and self.life:
            if (i, own["_l"]) not in self.moved:
                while len(self.moved) > 5:
                    self.moved.pop(next(iter(self.moved)))
                d = self.life.drawing(self.shot.film.home, self.row["take"], self.told, i, own["_l"], bool(self.row.get("mirror")), self.size / self.told["head"] * self.shot.out, (), self.lying(i, own["_l"]))
                self.moved[i, own["_l"]] = (d, Face(d)) if d else None
            if self.moved[i, own["_l"]]:
                return self.moved[i, own["_l"]]
        if i not in self.states:
            d = takes.drawing(self.shot.film.home, self.row["take"], self.actor, i, bool(self.row.get("mirror")), self.size / self.told["head"] * self.shot.out)
            d.reading = d.reading or Face(d)
            self.states[i] = d, d.reading
        return self.states[i]

    def _by(self, i, state, calm=False, l=None):
        """Drawing i of somebody whom a file of the film draws, in one state: another hat, a badge, whatever that file knows. calm: without its smear. l: on the body of this picture, for somebody who lives."""
        k, look, mirror = json.dumps([i, state, calm, *([] if l is None else [l])], sort_keys=True), self.told["look"], bool(self.row.get("mirror"))
        if k not in self.states:
            if len(self.states) > (30 if l is None else 5):    # a long take: the last drawings are enough
                self.states.pop(next(iter(self.states)))
            told = self.told["drawings"][i] if l is None else self.lives_at(i, l)
            d = by.Painted(self.row["take"], rubber.calm(told) if calm else told, look, self.row["who"], state, mirror)
            self.states[k] = d, d.reading
        return self.states[k]

    def matrix(self, d):
        k, side = self.size / self.told["head"], -1 if self.row.get("mirror") else 1
        first = takes.middle(self.told, 0)
        m = sk.Matrix()
        m.setScale(k, k)
        m.postTranslate(self.x - side * first[0] * k, self.y - first[1] * k)
        return m

    def now(self, f):
        face, own = super().now(f)
        only = self.arms(f, hands=True)
        return face, {**own, "_d": self.number(f), "_a": self.arms(f), **({"_h": only} if only else {}), **({"_calm": 1} if rubber.later(self.told, f - self.start) else {})}

    def arms(self, f, hands=False):
        """Whose arm is painted once more over what lies in front of the body: those named in "arms_over", those that hold something, and every hand that is over the table and not behind it.
        hands: only those that are there because they hold something. Of them the hand alone goes over the thing: the upper sleeve lies behind it, and it cut a wedge out of a matchbox.
        A thing with "covers": true gets the whole arm, and tuck() decides which pieces of it come round the edge."""
        told = self.row.get("arms_over")
        out = set(told or ())
        if told is None and self.counter:
            out |= {w for w in ("left", "right") if self.high(f, w)}
        holds = [q for q in self.holds if q[0] <= f < q[1]]
        hold = {w for q in holds for w in q[2]}
        out = hold - out - {w for q in holds if q[3] for w in q[2]} if hands else out | hold
        return "".join(w[0].upper() for w in ("left", "right") if w in out)

    def in_room(self, f, which, joint="hand"):
        """Where a hand (or "elbow", "shoulder") is on picture f: metres to the right of the camera, before it, over the ground. None if the take does not know it (an older one) or the painting does not (it was not made from a floor plan)."""
        q = self.whole.get("room", {}).get(self.actor, {}).get(str(self.told["rows"][self.number(f)]), {}).get(f"{which} {joint}")
        ground = plan.before(self.shot.place.told, *self.row["stands"]) if q and "stands" in self.row else None
        return None if ground is None else (ground[0] + (-q[0] if self.row.get("mirror") else q[0]), ground[1] - q[1], q[2])

    def high(self, f, which):
        """Is this hand over the table? Else it hangs behind it. In a painting from a floor plan the metres say it: a hand before the chest of somebody who stands two steps behind the table is not over it, however high it is."""
        if not self.counter:
            return True
        told, q = self.shot.place.told, self.in_room(f, which)
        if q and self.counter_name in told.get("tops", {}) and self.counter_name in told.get("high", {}) and (reach := plan.reaches(told, told["tops"][self.counter_name], q[0])):
            return q[1] < reach[1] + .02 and q[2] > told["high"][self.counter_name] - .06
        (x0, x1, y1), (x, y) = self.counter, self.at_frame("grip", f, which, True)[0]
        return not x0 < x < x1 or (y < y1 and not self.hangs(f, which))

    def hangs(self, f, which):
        """Does this arm simply hang? Its hand is lower than the hips, and the arm is long and upright. Then it is not on a counter, whatever the picture of a slanting counter says."""
        d = self.told["drawings"][self.number(f)]
        j, g = d["joints"], d["grip"][which]
        s, hips = j.get(f"{which} shoulder"), j.get("hips middle")
        if not s or not hips or g[1] < hips[1]:
            return False
        at = self.whole.get("posture", {}).get(self.actor, {}).get(str(self.told["rows"][self.number(f)]), {}).get(f"{which} hand")
        if at and at[1] < -.25:                                # metres before the hips. From the front this arm looks as if it hung, but it lies on the table
            return False
        return abs(g[0] - s[0]) < .5 * (g[1] - s[1])

    def top_key(self, f):
        """Arms that are painted once more change with the face too: a jaw that falls covers another piece of the sleeve."""
        k = self.key(f)
        return k and (k if self.now(f)[1]["_a"] else k[1])

    def over(self, d, reading, face, own, m, room, big):
        """The arms as one sees them, and only what one sees of them: an arm behind the chest stays behind the chest, and a sleeve behind the chin stays behind the chin of this moment.
        Cut by the head at rest, the sleeve was a step in the beard, in 64 of 106 faces of one shot.
        Of an arm that is there only because it holds something, the hand alone. Somebody whom a file of the film draws has no skin that this file knows: there it is the whole arm, as it is for a hand in a glove."""
        arms, only = own.get("_a", ""), own.get("_h", "")
        if not arms:
            return None
        ops, box, skin = self.acted(d, reading, face), extent(d.bare), None if by.is_by(self.told) else (self.told.get("look") or {}).get("skin")
        whole = {f"arm{e}" for e in arms if not (skin and e in only)}
        plates = [visible(ops, whole, m, room, big, box)] if whole else []
        for e in only if skin else "":
            front = self.before_thing(d, e)
            if front is not None:                              # the stage has measured what lies before the thing: fingers, a sleeve, a chin. The palm is behind it
                p = None if front.isEmpty() else plate(ops, m, room, big, box)
                plates.append(cut_to(p, front, 0., m) if p else None)
                continue
            p, hand = visible(ops, {f"arm{e}"}, m, room, big, box), skin_of(d.ops, f"arm{e}", skin)
            plates.append(cut_to(p, *hand, m) if p and hand else p)
        plates = [p for p in plates if p]
        return together(plates) if len(plates) > 1 else plates[0] if plates else None

    def before_thing(self, d, e):
        """What of this drawing lies nearer to us than the thing in the hand "L" or "R": a path of the drawing, empty if nothing does. None: the take does not say it (an older one, or a hand that does not close round anything)."""
        text = ((getattr(d, "told", None) or {}).get("fronts") or {}).get({"L": "left", "R": "right"}[e])
        if text is None:
            return None
        q = sk.Path(takes.figure()._paths({"paths": [text]})[0]) if text else sk.Path()
        if getattr(d, "side", 1) < 0:
            q = sk.Path(q)
            q.transform(sk.Matrix.Scale(-1, 1))
        return q

    def past(self, f, p):
        """A hand that is over the counter and holds something. Over the counter goes the whole arm, over the thing the hand alone: else the sleeve bites a piece out of the letter, in some drawings and not in others."""
        skin, holds = None if by.is_by(self.told) else (self.told.get("look") or {}).get("skin"), [q for q in self.holds if q[0] <= f < q[1] and not q[3]]
        face, own = self.now(f)
        mine = "".join(e for e in own.get("_a", "") if e not in own.get("_h", "") and any(w[0].upper() == e for q in holds for w in q[2]))
        held = [t for t in self.shot.things if t.holder is self and not t.row.get("covers") and t.laid(f)] if mine and skin and self.row.get("arms_over") is None else ()
        if not held:
            return p
        k = "past", self.key(f), tuple(t.key(f) for t in held)
        if k not in self.tucked:
            if len(self.tucked) > 8:
                self.tucked.pop(next(iter(self.tucked)))
            (d, reading), (room, big) = self.drawing(own), self.shot.camera.room(self.away)
            part = lambda **a: self.over(d, reading, face, a, self.matrix(d), room, self.shot.out * min(big, 2.5))
            others, whole, hand = part(_a="".join(e for e in own["_a"] if e not in mine), _h=own.get("_h", "")), part(_a=mine), part(_a=mine, _h=mine)
            if whole:
                s = surface(whole.image.width(), whole.image.height())
                c = s.getCanvas()
                c.drawImage(whole.image, 0, 0)
                c.scale(whole.k, whole.k)
                c.translate(-whole.x, -whole.y)
                c.saveLayer(None, sk.Paint(BlendMode=sk.BlendMode.kDstOut))
                for t in held:
                    t.laid(f).lay(c)
                c.restore()
                whole = Plate(s.makeImageSnapshot(), whole.x, whole.y, whole.k)
            plates = [q for q in (others, whole, hand) if q]
            self.tucked[k] = together(plates) if len(plates) > 1 else plates[0] if plates else p
        return self.tucked[k]

    def tuck(self, f, p):
        """The arms that are painted over a held thing. If its row says "covers": true, without the pieces that belong behind it: the upper arm, and an arm that would begin in the middle of the thing. Forearm and hand come round its edge to the front.
        Painted over it as a whole, the arm grows out of the middle of a sheet of paper and covers the writing. Look at every drawing of the shot before you write the word: each is judged by itself, and an arm that lies behind in one and in front in the next one jumps."""
        held = [t for t in self.shot.things if t.holder is self and t.row.get("covers") and t.laid(f)]
        if not held:
            return p
        k = self.key(f), tuple(t.key(f) for t in held)
        if k not in self.tucked:
            if len(self.tucked) > 8:                           # a plate is as big as the whole person
                self.tucked.pop(next(iter(self.tucked)))
            import cv2
            deep = lambda a: cv2.distanceTransform(a.astype(np.uint8), cv2.DIST_L2, 5)
            parts = lambda a: cv2.connectedComponents(a.astype(np.uint8), connectivity=8)[1]
            both, w, h, r = p.image.toarray(), p.image.width(), p.image.height(), max(1., 2 * p.k)
            gone, arms = np.zeros((h, w)), {e: both for e in ("left", "right") if e[0].upper() in self.arms(f)}
            for t in held:
                s = surface(w, h)
                c = s.getCanvas()
                c.scale(p.k, p.k)
                c.translate(-p.x, -p.y)
                t.laid(f).lay(c)
                cover = s.makeImageSnapshot().toarray()[..., 3]
                lies = cover > 127
                if not (lies & (both[..., 3] > 90)).any():
                    continue
                if len(arms) == 2 and arms["left"] is both:    # each arm by itself: one hand often touches the other sleeve
                    face, own = self.now(f)
                    (d, reading), (room, big) = self.drawing(own), self.shot.camera.room(self.away)
                    one = {e: self.over(d, reading, face, {"_a": e[0].upper(), "_h": e[0].upper() if e[0].upper() in own.get("_h", "") else ""}, self.matrix(d), room, self.shot.out * min(big, 2.5)) for e in arms}
                    arms = {e: q.image.toarray() if q else np.zeros_like(both) for e, q in one.items()}
                for e, a in arms.items():
                    line = [self.at_frame(*q) for q in ((f"{e} shoulder", f), (f"{e} elbow", f), (f"{e} wrist", f), ("grip", f, e))]
                    if e in (self.row.get("arms_over") or ()) or None in line:
                        continue
                    line = [(np.array(q[0]) - (p.x, p.y)) * p.k for q in line]

                    def where(piece):                          # which bone it lies along (0 upper arm, 1 forearm, 2 hand), how far down the arm, how near to the grip
                        q, far, way = np.argwhere(piece)[:, ::-1].astype(float), [], []
                        for n, (i, j) in enumerate(zip(line, line[1:])):
                            u = np.clip((q - i) @ (j - i) / max((j - i) @ (j - i), 1e-6), 0, 1)
                            far.append(np.hypot(*(q - i - u[:, None] * (j - i)).T))
                            way.append(n + u)
                        far = np.array(far)
                        return far.mean(1).argmin(), np.array(way)[far.argmin(0), np.arange(len(q))].mean(), np.hypot(*(q - line[3]).T).min()
                    arm, light = a[..., 3] > 90, a[..., :3].mean(2)
                    on, off = parts(deep(arm & lies) > r), parts(deep(arm & ~lies) > r)       # without the thin links along an edge
                    wide, thick, go, stay = deep(lies), deep(arm), np.zeros((h, w), bool), np.zeros((h, w), bool)

                    def comes(piece):                          # it comes over the edge of the thing: the arm goes on outside, towards the shoulder. Else it begins in the middle of the thing
                        near = set(np.unique(off[deep(~piece) < 4 * r + 3]).tolist()) - {0} if piece.any() else ()
                        return any(where(off == j)[1] < where(piece)[1] for j in near)
                    pieces = [(on == i, *where(on == i)) for i in range(1, on.max() + 1)]
                    for here, bone, _, grip in pieces:
                        much = 1.3 * thick[here].max()
                        if (deep(~(wide > much)) <= much)[here].mean() < .5:        # it lies on a pole, a handle, a string
                            stay |= here
                            continue
                        hand = grip < 45 * p.k and grip == min(q[3] for q in pieces)
                        if not hand and (bone == 0 or not comes(here)):
                            go |= here
                        else:                                  # several parts of the arm in one piece: the lines between them divide it
                            fields = parts(deep(here & (light > .5 * np.median(light[here]))) > r)
                            bones = [where(fields == i) for i in range(1, fields.max() + 1)]
                            upper = np.isin(fields, [i + 1 for i, q in enumerate(bones) if q[0] == 0])
                            if (upper.sum() > 120 * p.k ** 2 or not comes(here)) and not comes((fields > 0) & ~upper):
                                upper = np.isin(fields, [i + 1 for i, q in enumerate(bones) if q[0] == 0 or q[1] < 1.85])      # what stays would begin in the middle: only what lies beyond the wrist stays
                            lower = (fields > 0) & ~upper
                            if upper.sum() < 120 * p.k ** 2:
                                stay |= here
                            elif lower.sum() < 300 * p.k ** 2:
                                go |= here
                            else:
                                go |= upper
                                stay |= lower
                    if go.any():
                        mine = deep(~go) < deep(~stay) - 7 * p.k if stay.any() else True          # the line stays with the forearm
                        rest = 1 - sum((b[..., 3] / 255 for n, b in arms.items() if n != e), np.zeros((h, w)))
                        gone = np.maximum(gone, np.where((a[..., 3] > 8) & mine, cover * rest, 0))
            if gone.any():
                s = surface(w, h)
                c = s.getCanvas()
                c.drawImage(p.image, 0, 0)
                c.drawImage(sk.Image.fromarray(np.dstack([gone.astype(np.uint8)] * 4).copy(order="C")), 0, 0, sk.SamplingOptions(), sk.Paint(BlendMode=sk.BlendMode.kDstOut))
                p = Plate(s.makeImageSnapshot(), p.x, p.y, p.k)
            self.tucked[k] = p
        return self.tucked[k]

    def head_now(self, f):
        """The middle of the head on frame f, in points of the first picture."""
        k, side = self.size / self.told["head"], -1 if self.row.get("mirror") else 1
        d = (takes.middle(self.told, self.number(f)) - takes.middle(self.told, 0)) * k
        return self.x + side * d[0], self.y + d[1]

    def hips_high(self, f):
        """How high the hips are over the ground, in heads of a grown-up of 1.70 m, also for a child: about 3.7 standing, 2.3 sitting, .5 lying."""
        d = self.told["drawings"][self.number(f)]
        return (self.whole["origin"][1] - d["joints"]["hips middle"][1]) / self.told["head"] * 1.7 / self.told.get("tall", 1.7)

    def spots(self, f):
        """The joints and grips on frame f. Of a body that lives only these points are moved, not its lines: whoever asks where a hand is, asks for every picture."""
        i = self.number(f)
        if not self.life:
            return self.told["drawings"][i]
        k = i, self.life.at[min(max(f, 0), self.shot.n - 1)]
        if by.is_by(self.told):
            return self.lives_at(*k)
        if k not in self.points:
            self.points[k] = self.life.spots(self.told, *k, bool(self.row.get("mirror")), self.lying(*k)) or self.told["drawings"][i]
        return self.points[k]

    def at_frame(self, name, f, which="right", held=False):
        """A place of the drawing that lies there on frame f. held: as the take holds it, before a body that lives has moved it."""
        told, side = self.told["drawings"][self.number(f)] if held else self.spots(f), -1 if self.row.get("mirror") else 1
        v = [told["grip"][which]] if name == "grip" else [told["joints"][name]] if name in told["joints"] else told.get("floor") if name == "feet" else told.get("held", {}).get(which, {}).get("line") if name == "line" else None
        if name == "line" and not v:
            return None
        d = None if v else self.drawing({"_d": self.number(f), **({"_l": self.life.at[min(max(f, 0), self.shot.n - 1)]} if self.life else {})})[0]
        m, v = self.matrix(d), [[side * q[0], q[1]] for q in v] if v else d.places.get(name)
        if v is None:
            return None
        q = [m.mapXY(float(p[0]), float(p[1])) for p in v]
        return [(p.x(), p.y()) for p in q]


def head_at(shot, row):
    """Where the middle of somebody's head is in the painting, in the first picture of the shot."""
    film, place = shot.film, shot.place
    if "at" in row or "stands" not in row:
        return row.get("at", film.marks.get(place.name, {}).get(row["who"]))
    if "take" not in row:
        raise Wrong(f"shot {shot.name}, {row['who']}: \"stands\" is for people who come from a take. Others need \"at\": the middle of the head")
    t = takes.take(film.home, row["take"])
    q = t["people"].get(row["who"]) or next(iter(t["people"].values()))
    k = place.head / float(row.get("away", 1.)) / q["head"]
    x, y = (takes.middle(q, 0) - t["origin"]) * k
    return row["stands"][0] + (-x if row.get("mirror") else x), row["stands"][1] + y


def grip_at(film, place, row, which, f):
    """Where a hand of a take is on frame f of the shot, in points of the painting. Known before anything is laid out."""
    t = takes.take(film.home, row["take"])
    q = t["people"].get(row["who"]) or next(iter(t["people"].values()))
    k, side = place.head / float(row.get("away", 1.)) / q["head"], -1 if row.get("mirror") else 1
    grip = q["drawings"][takes.number(q["rows"], f - int(row.get("from", 0)))]["grip"]
    x, y = np.mean([np.subtract(grip[w], t["origin"]) for w in (("left", "right") if which == "both" else (which,))], 0) * k
    return row["stands"][0] + side * x, row["stands"][1] + y


def crown_at(film, place, row, f):
    """Where the top of somebody's head is on frame f of the shot, in points of the painting: there a hand takes off a hat."""
    t = takes.take(film.home, row["take"])
    q = t["people"].get(row["who"]) or next(iter(t["people"].values()))
    k, side = place.head / float(row.get("away", 1.)) / q["head"], -1 if row.get("mirror") else 1
    p = q["drawings"][takes.number(q["rows"], f - int(row.get("from", 0)))]["face"]["points"]
    x, y = (np.mean([p["crown"], p["hairline"]], 0) - t["origin"]) * k
    return row["stands"][0] + side * x, row["stands"][1] + y


def on_stage(rows, who, f):
    """The row of a person on picture f: whoever has several takes in one shot has several rows, and the last one that has begun counts."""
    mine = [p for p in rows if p["who"] == who]
    return max((p for p in mine if int(p.get("enters", 0)) <= f), key=lambda p: int(p.get("enters", 0)), default=mine[0] if mine else None)


def each_take(shot, row):
    """A thing goes on in the same hand when its holder has several takes in the shot: one row for each of them. "_on": it was in this hand a moment ago, so it keeps its place there, and its turn."""
    if "hand" not in row:
        return [row]
    a, z = int(row.get("from", 0)), min(int(row.get("until", shot.n)), shot.n)
    out, last = [row], on_stage(shot.people_rows, row["hand"], a)
    for f in range(a + 1, z):
        now = on_stage(shot.people_rows, row["hand"], f)
        if now is not last:
            out[-1], last = {**out[-1], "until": f}, now
            out.append({**row, "from": f, "_on": True})
    return out


def in_metres(place, r, where):
    """"spot": [x, y] on the floor plan: the same place in every painting, and as large as things are there. It lies on the ledge that "on" names, or "up" metres over the floor: an umbrella that hangs on a chair."""
    if "spot" not in r:
        return r
    q, on = {k: v for k, v in r.items() if k not in ("spot", "up")}, r.get("on")
    if plan.camera(place.told) is None:
        raise Wrong(f"{where}: \"spot\" needs a painting made from a floor plan (places.py). In {place.name} say \"x\" and \"y\"")
    up = float(r.get("up", place.told.get("high", {}).get(on, 0.)))
    if (at := plan.seen_at(place.told, r["spot"], up)) is None:
        raise Wrong(f"{where}: {r['spot']} lies behind the camera of {place.name}")
    q["away"] = r.get("away", round(plan.away(place.told, r["spot"]), 4))
    q["_deep"] = round(plan.deep(place.told, r["spot"]), 3)
    if on not in place.ledges:
        return {**q, "at": at, "_spot": True, "_up": up} if on is None else q      # an unknown ledge is named where a ledge is looked for
    if (top := place.told.get("tops", {}).get(on)) and not plan.inside(top, r["spot"]):
        raise Wrong(f"{where}: {r['spot']} is beside the {on}. Its corners on the floor plan: {', '.join(map(str, top))}")
    return {**q, "x": at[0], "y": at[1]}


def phases(shot, row):
    """"held": [[0, "rosa both"], [40, {"on": "counter"}], ["meet", "tobias left"]]: one thing that goes from hand to hand or is set down. One row for each place it has.
    "meet": the picture on which it and the hand are nearest to each other."""
    film, where = shot.film, f"shot {shot.name}, {row.get('name', row['thing'])}"
    place, out = film.place(shot.row["place"]), []
    if "held" not in row:
        return [in_metres(place, row, where)]
    rest = {k: v for k, v in row.items() if k not in ("held", "from", "until", "on", "x", "y", "at", "in", "hand", "which", "path", "worn", "spot", "up")}

    def spot(r, f):
        name = r.get("hand") or r.get("worn", "").rpartition(" ")[0]
        if name:
            who = on_stage(shot.people_rows, name, f)
            if who is None:
                raise Wrong(f"{where}: {name} is not in this shot")
            if "take" not in who or "stands" not in who:
                raise Wrong(f"{where}: {name} must come from a take and have \"stands\", else nobody knows where the {'hand' if 'hand' in r else 'head'} is")
            return grip_at(film, place, who, r["which"], f) if "hand" in r else crown_at(film, place, who, f)
        if "at" in r:
            return r["at"]
        if "x" in r:
            y = place.ledges.get(r.get("on"), (0, 0, (0, 0)))[2]
            return r["x"], r.get("y", sum(y) / 2) - lift         # there the hand takes hold of it
        return None
    d = recorded(film.home, "things", row["thing"], dict(row.get("state", {})))
    lift = (d.box.bottom() - d.places["grip"][1] if d.places.get("grip") is not None else d.box.height() / 2) * d.heads * place.head / max(d.box.height(), 1e-6)
    for f, to in row["held"]:
        if isinstance(to, str):
            who, _, which = to.rpartition(" ")
            if which not in ("left", "right", "both", *worn.PLACES) or not who:
                raise Wrong(f"{where}: \"held\" says {to!r}. Say who and which hand: \"rosa left\", \"rosa right\", \"rosa both\", or where it is worn: {', '.join(f'"rosa {k}"' for k in worn.PLACES)}, or {{\"on\": a ledge, \"x\": 1500}}")
            r = {**rest, "worn": to} if which in worn.PLACES else {**rest, "hand": who, "which": which}
        elif isinstance(to, dict):
            r = in_metres(place, {**rest, **to}, where)
        else:
            r = {**rest, "at": list(to)}
        if f == "meet":
            if not out:
                raise Wrong(f"{where}: the first place needs a picture, not \"meet\"")
            tries = [(math.dist(a, b), g) for g in range(out[-1]["from"] + 1, shot.n) if (a := spot(out[-1], g)) is not None and (b := spot(r, g)) is not None]
            if not tries:
                raise Wrong(f"{where}: \"meet\" needs two known places: a hand, or a ledge with \"x\"")
            f = min(tries)[1]
        if out:
            if f <= out[-1]["from"]:
                raise Wrong(f"{where}: the pictures in \"held\" must rise")
            out[-1]["until"] = f
        out.append({**r, "from": f})
    if "until" in row:
        out[-1]["until"] = row["until"]
    if "from" in row:                                          # it is not there before
        out = [{**r, "from": max(r["from"], row["from"])} for r in out if r.get("until", shot.n) > row["from"]]
        if not out:
            raise Wrong(f"{where}: \"from\" {row['from']} is after the last place in \"held\"")
    return out


class Furniture(Item):
    """What a person of a take sits on or stands at. It belongs to the take, so it has the perspective of the body."""

    def __init__(self, person, front, order, all_=()):
        self.person, self.front, self.order, self.away, self.plate = person, front, order, person.away, None
        mine, others = person.row.get("enters", 0), [q.row.get("enters", 0) for q in all_ if q is not person and q.who == person.who]
        self.stands = mine if any(x < mine for x in others) else 0, min((x for x in others if x > mine), default=10 ** 9)      # a chair is there before its person comes and stays when they go. Only the next take of the same person brings its own

    def key(self, f):
        return self.stands[0] <= f < self.stands[1]

    def paint(self, c, f):
        if not self.key(f):
            return
        p = self.person
        if self.plate is None:
            room, big = p.shot.camera.room(self.away)
            d = takes.things(p.shot.film.home, p.row["take"], self.front, bool(p.row.get("mirror")), p.size / p.told["head"] * p.shot.out)
            m = p.matrix(d)
            self.plate = lit(plate(d.ops, m, room, p.shot.out * min(big, 2.5)), m.mapRect(d.box), {**p.shot.light, **p.row.get("light", {})}) or False
        if self.plate:
            self.plate.lay(c)


class Front(Item):
    """The arms of a person that lie on the table."""

    def __init__(self, person, order):
        self.person, self.order, self.away = person, order, person.away

    def key(self, f):
        return self.person.top_key(f)

    def paint(self, c, f):
        p, table = self.person.top(f), getattr(self.person, "counter", None)
        p = self.person.tuck(f, self.person.past(f, p)) if p and isinstance(self.person, Taken) else p
        if p and table and self.person.row.get("arms_over") is None:       # the elbow of somebody who stands behind a counter stays behind it
            c.save()
            c.clipRect(sk.Rect.MakeLTRB(table[0], table[2], table[1], 1e5), sk.ClipOp.kDifference, True)
            p.lay(c)
            c.restore()
        elif p:
            p.lay(c)


class StillRound(Item):
    """Two hands on one thing while it goes from one person to the other: the fingers that let go stay before it until they open, and those that take it lie before it as soon as they have closed. The thing belongs to one of them only, and at that picture
    the other fist slipped behind the umbrella."""
    LONG, NEAR = 48, .5                                        # pictures at most, before and after; heads from the grip of the hand to the thing: as far as fingers reach

    def __init__(self, person, side, at, back, thing):
        """thing: it as long as it belongs to the other one."""
        self.person, self.side, self.order, self.away = person, side, max(thing.order, person.front) + .0004, person.away
        step, f, self.when = -1 if back else 1, at - 1 if back else at, set()
        ok = lambda f: abs(f - at) <= self.LONG and 0 <= f < person.shot.n and person.there(f)
        D = person.told["drawings"]
        knows = any(d.get("fronts") for d in D)                # an older take does not know what of a hand lies before the thing
        while ok(f) and (d := D[person.number(f)]).get("grasp", {}).get(side) in ("hold", "pinch") and (side in d.get("fronts", {}) or not knows):      # a hand that opens is closed round nothing any more
            self.when.add(f)
            f += step
        self.round = set(self.when)                            # on these pictures the thing lies in this hand: also while the hand still comes, or already goes, if its palm is behind the thing
        while self.when and ok(f) and self.palm_behind(at - 1 if back else at) and thing.off(f, *person.at_frame("grip", f, side)[0]) < self.NEAR * person.size:
            self.round.add(f)
            f += step

    def palm_behind(self, f):
        """Is most of this hand behind the thing that it holds, and only the ends of the fingers before it?"""
        p, e = self.person, self.side[0].upper()
        d, _ = p.drawing(p.now(f)[1])
        front, hand = p.before_thing(d, e), skin_of(d.ops, f"arm{e}", (p.told.get("look") or {}).get("skin"))
        if front is None or hand is None:
            return False
        r, seen = hand[0].computeTightBounds(), []
        for clip in (None, front):
            s = surface(64, 64)
            c = s.getCanvas()
            c.scale(64 / max(r.width(), 1e-6), 64 / max(r.height(), 1e-6))
            c.translate(-r.left(), -r.top())
            if clip is not None:
                c.clipPath(clip)
            c.drawPath(hand[0], sk.Paint())
            seen.append((s.toarray()[..., 3] > 127).sum())
        return seen[1] < .5 * seen[0]

    def key(self, f):
        return f in self.when and self.person.there(f) and (self.side, self.person.key(f))

    def paint(self, c, f):
        if not self.key(f):
            return
        p, e = self.person, self.side[0].upper()
        face, own = p.now(f)
        (d, reading), (room, big), m = p.drawing(own), p.shot.camera.room(p.away), p.matrix(p.drawing(own)[0])
        if (q := p.over(d, reading, face, {"_a": e, "_h": e}, m, room, p.shot.out * min(big, 2.5))) and (q := p._lit(q, m.mapRect(d.about))):
            q.lay(c)


def lit(p, box, light):
    """The light of the place on a drawing: warm on the side of the lamp, cold on the other side. The colours are multiplied, so white means no change."""
    if p is None or light["strength"] <= 0:
        return p
    a = math.radians(light["angle"])                           # 0: the lamp is on the left. 90: above. 180: on the right
    x, y, r = box.centerX(), box.centerY(), max(box.width(), 1) / 2 * abs(math.cos(a)) + box.height() / 2 * abs(math.sin(a))
    way = math.cos(a), math.sin(a)
    tone = lambda colour, k: _mix("ffffff", colour, light["strength"] * k)
    ramp = sk.GradientShader.MakeLinear([(x - way[0] * r, y - way[1] * r), (x + way[0] * r, y + way[1] * r)], [tone(light["warm"], 1), tone(light["warm"], .55), tone(light["cold"], 1)], [0, .5, 1])
    s = surface(p.image.width(), p.image.height())
    c = s.getCanvas()
    c.drawImage(p.image, 0, 0)
    c.scale(p.k, p.k)
    c.translate(-p.x, -p.y)
    c.drawPaint(sk.Paint(Shader=ramp, BlendMode=sk.BlendMode.kModulate))
    return Plate(s.makeImageSnapshot(), p.x, p.y, p.k)


def _mix(a, b, t):
    v = [round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4)]
    return 0xff000000 | v[0] << 16 | v[1] << 8 | v[2]


class Thing(Item):
    """Something that stands on a ledge, lies in a hand, or flies along a path. It gets its size from its height in heads, so it cannot be too big."""

    line = None                                                # round it no hand is closed (or the take does not say so)
    inside, free = None, 0                                     # it stands in this other thing, until this picture

    def __init__(self, shot, row, order, number):
        self.shot, self.row, self.order, self.name = shot, row, order, row.get("name", row["thing"])
        cam, place = shot.camera, shot.place
        self.drawn, self.plates, self.veils = {}, {}, {}
        self.states = [(-9, dict(row.get("state", {})))]
        for f, change in sorted(row.get("changes", ()), key=lambda q: q[0]):
            self.states.append((f, {**self.states[-1][1], **change}))
        d = self.first = self.drawing(0)
        mine = [p for p in shot.persons if p.who == row.get("hand")]
        self.holder = max((p for p in mine if int(p.row.get("enters", 0)) <= row.get("from", 0)), key=lambda p: int(p.row.get("enters", 0)), default=mine[0] if mine else None)
        self.ledge = place.ledges.get(row["on"]) if "on" in row else None
        if "on" in row and self.ledge is None:
            raise Wrong(f"shot {shot.name}, {self.name}: {place.name} has no ledge {row['on']!r}. It has: {', '.join(place.ledges) or 'none'}")
        if "hand" in row and self.holder is None:
            raise Wrong(f"shot {shot.name}, {self.name}: {row['hand']} is not in this shot")
        self.away = self.holder.away if self.holder else float(row.get("away", place.away[self.ledge[0]] if self.ledge else 1.))
        head = self.holder.size / cam.k if self.holder else place.head / self.away
        self.true = d.heads * head * cam.k                     # how high it has to be here, in points of the frame
        self.size = float(row.get("size", self.true))
        self.unit = self.size / max(d.box.height(), 1e-6)
        self.drawn = {}                                        # now the size is known: once more, with lines for this size
        d = self.first = self.drawing(0)
        self.foot = np.array((d.box.centerX(), d.box.bottom()))      # it stands on the middle of its lower edge
        self.path = [tuple(q) + ((0,) if len(q) == 3 else ()) for q in row.get("path", ())]
        self.before = shot.things[-1] if row.get("_on") else next((t for t in reversed(shot.things) if t.name == self.name and t.row.get("until") == row.get("from", 0)), None)      # the same thing, a moment ago somewhere else
        self.gap, self.line = (0., 0.), None                   # line: how the thing turns with the line of the hand that is closed round it: the way it is drawn, degrees; or "hangs"
        if self.holder:
            if row.get("which") == "both" and not isinstance(self.holder, Taken):
                raise Wrong(f"shot {shot.name}, {self.name}: only somebody from a take holds with both hands")
            hand = self._grip(0)[0] if isinstance(self.holder, Taken) else self.holder.spot("grip")
            if hand is None:
                raise Wrong(f"shot {shot.name}, {self.name}: the drawing {self.holder.name} does not say where its hand holds something: c.grip(x, y)")
            g = d.places.get("grip")
            self.foot = np.array(g if g is not None else (d.box.centerX(), d.box.centerY()))
            self.at = (hand[0] - cam.w / 2) / cam.k + cam.x, (hand[1] - cam.h / 2) / cam.k + cam.y
            if isinstance(self.holder, Taken):
                self.line = self._drawn_way(row.get("from", 0))
                self.holder.holds.append((row.get("from", 0), row.get("until", 10 ** 9), ("left", "right") if row.get("which") == "both" else (row.get("which", "right"),), bool(row.get("covers"))))
        elif self.ledge and self.before and "x" not in row and not self.path:      # it stands where the hand let it go
            x, y = self.before.base(row.get("from", 0))
            (x0, x1), (y0, y1) = self.ledge[1], self.ledge[2]
            self.at = min(max(x, x0), x1), float(row.get("y", min(max(y, y0), y1)))
        elif "at" in row:
            self.at = tuple(row["at"])
        elif self.path:
            self.at = self.path[-1][1:3]
        elif self.ledge:
            (x0, x1), (y0, y1) = self.ledge[1], self.ledge[2]
            self.at = float(row.get("x", (x0 + x1) / 2)), float(row.get("y", (y0 + y1) / 2))
        else:
            raise Wrong(f"shot {shot.name}, {self.name}: where? \"on\": a ledge and \"x\", or \"hand\": who holds it, or \"at\": [x, y], or a \"path\"")
        high = place.told.get("high", {}).get(row.get("on"))
        self.deep = None if self.holder or self.path else row.get("_deep") or (q[1] if self.ledge and high is not None and (q := plan.before(place.told, *self.at, high)) else None)      # metres before the camera, if the painting knows them
        if self.before and not self.path:
            f = row.get("from", 0)
            self.gap = tuple(self.before.stay()) if row.get("_on") else tuple(np.subtract(self.before.base(f), self.base(f)))

    def _grip(self, f):
        """Middle of the hand or hands that hold it, and the way they turn it: degrees."""
        which = self.row.get("which", "right")
        if which == "both":
            a, b = self.holder.at_frame("grip", f, "left")[0], self.holder.at_frame("grip", f, "right")[0]
            return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        g, w = self.holder.at_frame("grip", f, which)[0], self.holder.at_frame(f"{which} wrist", f)[0]
        return g, math.degrees(math.atan2(g[1] - w[1], g[0] - w[0]))

    def _way(self, f):
        """Which way the thing in the hand points on frame f, as the hand is closed round it: degrees, -90 is up. None: the take does not know it."""
        if self.row.get("which") == "both" or not (q := self.holder.at_frame("line", f, self.row.get("which", "right"))):
            return None
        (x0, y0), (x1, y1) = q
        return math.degrees(math.atan2(y1 - y0, x1 - x0))

    def _drawn_way(self, f):
        """A thing is drawn upright, or lying if it is long and lies: that way lies in the line of the hand from now on. "hangs": a bag, a bucket, a lantern. Its handle lies across, and it hangs straight down whatever the hand does."""
        a = self._way(f)
        if a is None or self.row.get("turns") is False:
            return None if a is None else "hangs"
        b = self.first.box
        if b.width() > LONG * b.height():
            return 0. if abs((a + 180) % 360 - 180) <= 90 else 180.
        up = self.holder.spots(f)["held"][self.row.get("which", "right")].get("up", 1.)
        return "hangs" if abs(up) < .5 and not self.long() and not self.row.get("turns") else -90.

    def taken(self):
        """How the hand was turned when it took the thing. From there on the thing turns with it, also into the next take."""
        return self.before.taken() if self.row.get("_on") else self._grip(self.row.get("from", 0))[1]

    def base(self, f):
        """The middle of its lower edge on frame f, in points of the painting, wherever it is held."""
        x, y, a = self.place(f)
        dx, dy = (np.array((self.first.box.centerX(), self.first.box.bottom())) - self.foot) * self.unit / self.shot.camera.k
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return x + dx * c - dy * s, y + dx * s + dy * c

    def drawing(self, f):
        own = next(s for when, s in reversed(self.states) if when <= f)
        k = json.dumps(own, sort_keys=True)
        if k not in self.drawn:
            self.drawn[k] = recorded(self.shot.film.home, "things", self.row["thing"], own, bool(self.row.get("mirror")), getattr(self, "unit", 1.) * self.shot.out)
        self.now = k
        return self.drawn[k]

    def place(self, f):
        """Where it is on this frame: x, y in the painting, and its turn. What lies in a hand that moves goes with the hand."""
        if isinstance(self.holder, Taken) and not self.path:
            cam = self.shot.camera
            (x, y), a = self._grip(f)
            if self.line is None or (way := self._way(f)) is None and self.line != "hangs":
                turn = (a - self.taken() + 180) % 360 - 180 if self.row.get("turns", self.row.get("which") == "both" or self.long()) else 0.
            elif self.line == "hangs":
                turn = 0.
            else:                                              # it lies in the closed hand, and nowhere else. What was just taken from a table comes into the line of the hand in six pictures
                turn, since = (way - self.line + 180) % 360 - 180, f - self.row.get("from", 0)
                if self.before and self.before.holder is not self.holder and since < 6:
                    was = self.before.place(self.row.get("from", 0))[2]
                    u = max(0., since / 6)
                    turn = was + ((turn - was + 180) % 360 - 180) * u * u * (3 - 2 * u)
            (dx, dy), b = self._late(f), math.radians(turn)
            dx, dy = dx * math.cos(b) - dy * math.sin(b), dx * math.sin(b) + dy * math.cos(b)      # it was taken a little beside its grip: this place on the thing stays in the hand when both turn
            return (x - cam.w / 2) / cam.k + cam.x + dx, (y - cam.h / 2) / cam.k + cam.y + dy, turn
        if not self.path:
            dx, dy = self._late(f)
            return self.at[0] + dx, self.at[1] + dy, 0.
        return along(self.path, f, self.row.get("begins", "rests"), self.row.get("ends", "rests"))

    def long(self):
        """A stick, a pen, a match, a spoon: it turns with the hand. A cup, a box, a lamp stays upright."""
        b = self.first.box
        return max(b.width(), b.height()) > LONG * max(min(b.width(), b.height()), 1e-6)

    def body(self, f):
        """What of its holder changes what one sees of this thing: the drawing of the body, and near the head the face as well. A cup under a jaw that falls is seen less and less."""
        who = self.holder
        k = who.key(f) if isinstance(who, Taken) and not self.path else None
        if not k:
            return None
        b, r = self.box(f), 1.5 * who.size * by.big(who.told)
        b.outset(r, r)
        return k if b.contains(*map(float, who.head_now(f))) else k[1]

    def hidden(self, f):
        """The part of the body that lies over the hand that holds it, there where the thing is. A thing in a hand behind the back is behind the back, and one behind the chin is behind the chin of this moment."""
        k, who = self.key(f), self.holder
        if not k or not k[4]:
            return None
        if k not in self.veils:
            while len(self.veils) > 14:
                self.veils.pop(next(iter(self.veils)))
            face, own = who.now(f)
            d, reading = who.drawing(own)
            r = self.box(f)
            r.outset(4, 4)
            arms = {"both": {"armL", "armR"}, "left": {"armL"}}.get(self.row.get("which"), {"armR"})
            self.veils[k] = over_the_hand(who.acted(d, reading, face), arms, who.matrix(d), r, self.shot.out * min(self.shot.camera.room(self.away)[1], 2.5))
        return self.veils[k]

    def _late(self, f):
        """The hand did not let go exactly where the other one takes it: six pictures make up for the little that is missing. More than half a head is a jump, and a question."""
        stay = self.stay()
        if self.jump() > .5 or f < self.row.get("from", 0):
            return 0., 0.
        u = max(0., 1 - (f - self.row.get("from", 0)) / 6)
        return tuple(s + (g - s) * u * u * (3 - 2 * u) for g, s in zip(self.gap, stay))

    def stands_in(self):
        """"in": "stand": what of it is in the other thing is not seen, also when a hand already has it, until it has been lifted over the edge."""
        name, a, z = self.row.get("in"), self.row.get("from", 0), min(self.row.get("until", self.shot.n), self.shot.n)
        self.inside = next((q for q in self.shot.things if q.name == name and q is not self), None) if name else self.before.inside if self.holder and self.before and self.before.free >= a else None
        self.free = next((f for f in range(a, z) if self.depth(f)[0] <= 0), z) if self.inside else 0

    def depth(self, f):
        """Its lower end, seen from the opening of the thing it stands in: how far under the edge, and how far beside it, in metres."""
        q, k, m = self.inside, self.shot.camera.k, self.shot.place.head / self.away / .23      # a head has 23 cm
        (x, y), (u, v) = self.base(f), q.base(f)
        return (y - v + q.first.box.height() * q.unit / k) / m, max(0., abs(x - u) - q.first.box.width() * q.unit / k / 2) / m

    def stay(self):
        """A hand holds a thing where it took it, at the side or below: the thing does not slide to the middle of the hand."""
        k = .6 * self.unit / self.shot.camera.k
        out = [float(np.clip(g, -s * k, s * k)) for g, s in zip(self.gap, (self.first.box.width(), self.first.box.height()))] if self.holder else [0., 0.]
        other = self.before and self.before.holder and self.holder and self.before.holder.who != self.holder.who      # taken out of another hand: that one has the grip, this one takes hold beside it or below
        if self.line is not None and (self.long() or not other):      # in a closed hand a stick can lie higher or lower, never beside it; anything else lies there where its drawing has its grip
            a = math.radians(self.line if self.line != "hangs" else -90. if self.first.box.height() >= self.first.box.width() else 0.)
            on = (out[0] * math.cos(a) + out[1] * math.sin(a)) * self.long()
            out = [on * math.cos(a), on * math.sin(a)]
        return out

    def jump(self):
        """How many heads it is away from the hand that is said to take it."""
        return math.dist(self.gap, self.stay()) / self.shot.place.head

    def low(self, f):
        """Held by a hand that hangs behind the counter."""
        return isinstance(self.holder, Taken) and self.holder.counter is not None and not any(self.holder.high(f, w) for w in (("left", "right") if self.row.get("which") == "both" else (self.row.get("which", "right"),)))

    def seen(self, f):
        return self.row.get("from", 0) <= f < self.row.get("until", 10 ** 9)

    def key(self, f):
        if not self.seen(f):
            return False
        if self.low(f) != getattr(self, "behind_now", False):
            return False
        x, y, a = self.place(f // 2 * 2 if self.path and self.path[-1][0] - self.path[0][0] > 16 else f)      # short, fast ways on ones, slow ones on twos
        self.drawing(f)
        return round(x, 2), round(y, 2), round(a, 2), self.now, self.body(f), f < self.free and self.inside.key(f)

    def laid(self, f):
        """The plate that was painted for this frame, or None. What covers the hand is not taken out of it."""
        return self.plates.get((self.key(f) or ())[:4])

    def matrix(self, x, y, a):
        cam = self.shot.camera
        q, m = cam.spot(x, y), sk.Matrix()
        m.setTranslate(-float(self.foot[0]), -float(self.foot[1]))
        m.postScale(self.unit, self.unit)
        m.postRotate(a)
        m.postTranslate(*q)
        return m

    def box(self, f=0):
        return self.matrix(*self.place(f)).mapRect(self.drawing(f).box)

    def off(self, f, x, y):
        """How far a point of the first picture is from this thing, in points: 0 if it lies in the box of its drawing, however the thing is turned."""
        back = sk.Matrix()
        self.matrix(*self.place(f)).invert(back)
        q, b = back.mapXY(float(x), float(y)), self.drawing(f).box
        return self.unit * math.hypot(max(b.left() - q.x(), 0, q.x() - b.right()), max(b.top() - q.y(), 0, q.y() - b.bottom()))

    def paint(self, c, f, shadow=True):
        k = self.key(f)
        if not k:
            return
        x, y, a, *_ = k
        k = k[:4]
        d = self.drawing(f)
        if shadow:
            self._shadow(c, d, x, y)
        rubber.sweep(self, c, f)
        room, big = self.shot.camera.room(self.away)
        big = self.shot.out * min(big, 2.5)
        if self.path:                                          # it travels: painted where it is, for its line stays as sharp as when it stands
            p = lit(plate(d.ops, self.matrix(x, y, a), room, big), self.matrix(x, y, a).mapRect(d.box), self.shot.light)
        else:
            if k not in self.plates:
                self.plates[k] = lit(plate(d.ops, self.matrix(x, y, a), room, big), self.matrix(x, y, a).mapRect(d.box), self.shot.light)
            p = self.plates[k]
        veil, box = self.hidden(f) if p else None, self.inside if f < self.free else None
        if p and (veil or box):
            c.saveLayer(None, sk.Paint())
            p.lay(c)
            c.saveLayer(None, sk.Paint(BlendMode=sk.BlendMode.kDstOut))
            if veil:
                veil.lay(c)
            if box:
                self.shot.other(c, f, box, self.away, shadow=False)
            c.restore()
            c.restore()
        elif p:
            p.lay(c)

    def _shadow(self, c, d, x, y):
        """The dark spot under what stands. It tells the eye that the thing touches the table. Under something that falls it grows as it comes nearer."""
        if self.holder or not self.ledge or self.row.get("shadow") is False:
            return
        cam, land = self.shot.camera, self.at[1]
        high = max(0., (land - y) * cam.k) / max(self.size, 1)
        if high > 1.6:
            return
        cx, cy = cam.spot(x, land)
        w = d.box.width() * self.unit * .5 * (1 - .45 * high)
        t = min(.13 * w, .10 * self.shot.place.head * cam.k)       # flat, with a clean edge, like every shadow in a cel. A soft halo looks like a computer
        k = paint(self.shot.light["shadow"], .42)
        k.setBlendMode(sk.BlendMode.kMultiply)
        c.drawRoundRect(sk.Rect.MakeLTRB(cx - w * .98, cy - t, cx + w * 1.0 + 1.6 * t, cy + t * .85), min(w, 2.2 * t), t * .92, k)


class Worn(Thing):
    """Something on a head (worn.py). It is a thing like the others, only the head lays it down: it goes with every nod, turns with the head, and lies under the hand that reaches for it."""

    def __init__(self, shot, row, order, number):
        who, _, self.on = str(row["worn"]).rpartition(" ")
        where = f"shot {shot.name}, {row.get('name', row['thing'])}"
        if self.on not in worn.PLACES:
            raise Wrong(f"{where}: \"worn\" says {row['worn']!r}. Say who and where: {', '.join(f'"{who or 'rosa'} {k}"' for k in worn.PLACES)}")
        self.wearers = [p for p in shot.persons if p.who == who and not p.row.get("only_things")]      # with "then" somebody has several takes in a shot, one after the other
        if not self.wearers:
            raise Wrong(f"{where}: {who} is not in this shot")
        if any(not isinstance(p, Taken) or by.is_by(p.told) for p in self.wearers):
            raise Wrong(f"{where}: only somebody from a take of the stage has a head that is known. In a drawing of your own draw it with the head, under c.part(\"hair\")")
        file = find(shot.film.home, "things", row["thing"])
        self.lies, self.solid = {}, bool(file and file.suffix == ".py" and getattr(open_code(file, shot.film.home), "SOLID", 0))
        super().__init__(shot, {**{k: v for k, v in row.items() if k != "on"}, "at": [0., 0.], "away": self.wearer.away}, order, number)
        self.true = self.first.heads * self.wearer.size
        self.size = float(row.get("size", self.true))
        self.unit, self.drawn = self.size / max(self.first.places.get("high") or self.first.box.height(), 1e-6), {}
        self.first = self.drawing(0)
        self.at = self.place(int(row.get("from", 0)))[:2]

    wearer = property(lambda self: self.wearers[0])

    def on_whom(self, f):
        return next((p for p in self.wearers if p.there(f)), self.wearers[0])

    def head(self, f):
        f = min(max(f, 0), self.shot.n - 1)
        p = self.on_whom(f)
        return p, p.told["drawings"][p.number(f)]["face"]["points"], f

    def drawing(self, f):
        if not self.solid:
            return super().drawing(f)
        _, points, f = self.head(f)
        keep, seen_ = self.states, worn.axes(points, self.on)
        self.states = [(w, {**s, "_axes": seen_}) for w, s in keep]
        try:
            return super().drawing(f)
        finally:
            self.states = keep

    def laid_on(self, f):
        """-> (the matrix that lays the drawing on this head on this frame, does one see it?)"""
        p, points, f = self.head(f)
        face = p.now(f)[0] if hasattr(p, "faces") else {"turn": 0, "nod": 0}      # while the shot is laid out nobody acts yet
        turn, nod = round(float(face["turn"]), 1), round(float(face["nod"]), 1)
        a, b = (p.at_frame("skull on neck", f, held=q) for q in (False, True))      # a body that lives takes its head along
        dx, dy = (round(a[0][0] - b[0][0], 1), round(a[0][1] - b[0][1], 1)) if a and b else (0., 0.)
        k = self.wearers.index(p), p.number(f), turn, nod, dx, dy
        if k not in self.lies:
            m, front = worn.lay(points, self.on, self.first, turn, nod, self.solid)
            if p.row.get("mirror"):
                m.postScale(-1, 1)
            m.postConcat(p.matrix(None))
            m.postTranslate(dx, dy)
            self.lies[k] = m, front, k
        return self.lies[k]

    def place(self, f):
        d = self.drawing(f)
        q, cam = self.laid_on(f)[0].mapXY(float(d.box.centerX()), float(d.box.centerY())), self.shot.camera
        return (q.x() - cam.w / 2) / cam.k + cam.x, (q.y() - cam.h / 2) / cam.k + cam.y, 0.

    def base(self, f):
        return self.place(f)[:2]

    def seen(self, f):
        return super().seen(f) and any(p.there(f) for p in self.wearers)

    def key(self, f):
        if not self.seen(f):
            return False
        self.drawing(f)
        return self.laid_on(f)[2], self.laid_on(f)[1], "", self.now

    def box(self, f=0):
        return self.laid_on(f)[0].mapRect(self.drawing(f).box)

    def paint(self, c, f):
        k = self.key(f)
        if not k or not k[1]:
            return
        if k not in self.plates:
            while len(self.plates) > 14:
                self.plates.pop(next(iter(self.plates)))
            d, m, (room, big) = self.drawing(f), self.laid_on(f)[0], self.shot.camera.room(self.away)
            self.plates[k] = lit(plate(d.ops, m, room, self.shot.out * min(big, 2.5)), m.mapRect(d.box), self.shot.light)
        if self.plates[k]:
            self.plates[k].lay(c)


def nearer(t, p, n, spare=.03):
    """On which pictures of the shot does this thing stand nearer to us than the arm that crosses it in the picture? Worked out from metres, nobody has to say it: a hat on a table, before the sleeves of whoever sits there.
    spare: metres. Where both are equally far away the arm lies on top, for then the hand is just taking it."""
    said, head = [None] * n, p.size
    for f in range(n) if t.deep is not None else ():
        if not t.seen(f) or not p.there(f):
            continue
        b, best = t.box(f), None
        for which in ("left", "right"):
            if which[0].upper() not in p.arms(f) or (deep := [p.in_room(f, which, j) for j in ("shoulder", "elbow", "hand")])[0] is None:
                continue
            flat = [p.at_frame(name, f, which)[0] for name in (f"{which} shoulder", f"{which} elbow", "grip")]
            for (a, z), (da, dz) in zip(zip(flat, flat[1:]), zip(deep, deep[1:])):
                for u in np.linspace(0, 1, 9):                 # along the arm: where does it come nearest to the thing?
                    x, y = a[0] + (z[0] - a[0]) * u, a[1] + (z[1] - a[1]) * u
                    out = math.hypot(max(b.left() - x, 0, x - b.right()), max(b.top() - y, 0, y - b.bottom())) + .001 * math.hypot(x - b.centerX(), y - b.centerY())
                    if out < .25 * head and (best is None or out < best[0]):
                        best = out, da[1] + (dz[1] - da[1]) * u
        said[f] = best and t.deep + spare < best[1]
    last = next((v for v in said if v is not None), False)
    for f, v in enumerate(said):                               # while no arm is near it, nothing changes
        last = said[f] = last if v is None else v
    return said


def by_distance(things):
    """The number of each thing in the order in which they are painted: as in the storyboard, but those whose distance is known from far to near among themselves. The cup before the hat stands before it, whoever was written down first."""
    out, known = list(range(len(things))), [i for i, t in enumerate(things) if t.deep is not None]
    for place, i in zip(known, sorted(known, key=lambda i: -things[i].deep)):
        out[i] = place
    return out


class Nearer(Item):
    """A thing that stands nearer to us than an arm that is painted over the table: there, and nowhere else, it is painted once more over the arm and over what this person holds."""

    def __init__(self, thing, arm, when, order):
        self.thing, self.arm, self.when, self.order, self.away = thing, arm, when, order, thing.away      # arm: the arms, and the things in their hands

    def key(self, f):
        a = self.when[f] and self.thing.key(f)
        b = a and [k for q in self.arm if (k := q.key(f))]
        return bool(b) and (a, *b)

    def paint(self, c, f):
        if not self.key(f):
            return
        soft = max(1., 1.5 * self.thing.shot.out)
        c.saveLayer(None, sk.Paint())
        self.thing.paint(c, f, shadow=False)
        c.saveLayer(None, sk.Paint(BlendMode=sk.BlendMode.kDstIn, ImageFilter=sk.ImageFilters.Dilate(soft, soft)))      # a little more than the arm, or its edge shines through
        for q in self.arm:
            self.thing.shot.other(c, f, q, self.away)
        c.restore()
        c.restore()


class Behind(Item):
    """A held thing while its hand is behind the counter: the same thing, painted before the counter."""

    def __init__(self, thing, order):
        self.thing, self.order, self.away = thing, order, thing.away

    def _as(self, what, *a):
        self.thing.behind_now = True
        try:
            return what(*a)
        finally:
            self.thing.behind_now = False

    def key(self, f):
        return self._as(self.thing.key, f)

    def paint(self, c, f):
        self._as(self.thing.paint, c, f)


class Feet(Item):
    """The shadow under somebody who stands on the floor."""

    def __init__(self, person, order):
        self.person, self.order, self.away = person, order, person.away

    def key(self, f):
        return self.person.there(f) and (self.person.number(f) if isinstance(self.person, Taken) else None)

    def spots(self, f):
        """Where the feet stand. While one foot stands, the other one that swings past has no dark patch of its own:
        that one would lie below both shoes in the picture, and the whole figure seems to float."""
        p = self.person
        feet, told = p.at_frame("feet", f) or (), p.told["drawings"][p.number(f)]
        floor, balls = told.get("floor") or (), [told["joints"].get(f"{s} ball of foot") for s in ("left", "right")]
        if len(feet) != 2 or None in balls:
            return feet
        stands = [q[1] - b[1] < .2 * p.told["head"] for q, b in zip(floor, balls)]      # in a shoe on the ground the ball of the foot is .15 of a head above it
        return [q for q, on in zip(feet, stands) if on] if any(stands) else feet

    def long(self, c, f):
        """Somebody before a low light (an open door at night, a fire, the evening sun): the figure itself, folded over at its feet and laid on the ground, away from the light."""
        p, low = self.person, {**self.person.shot.light, **self.person.row.get("light", {})}.get("low")
        feet = self.spots(f) if low and isinstance(p, Taken) else None
        if not feet:                                           # no such light, or in the air
            return
        x, y = sum(q[0] for q in feet) / len(feet), min(q[1] for q in feet)      # the foot that is farther away: the shadow of the other one begins under its shoe
        tall, (lx, ly) = y - p.head_now(f)[1] + 1.2 * p.size, p.shot.camera.spot(*low["at"])
        far = math.hypot(x - lx, y - ly)
        if tall < p.size or y - ly < .2 * far:                 # it lies, or the light is beside or before it: then the shadow falls where nobody sees it
            return
        go, w = low.get("long", 1.5) * tall / far, .3 * tall
        ex, ey = x + (x - lx) * go, y + (y - ly) * go
        m = sk.Matrix()
        m.setPolyToPoly([sk.Point(x - w, y), sk.Point(x + w, y), sk.Point(x + w, y - tall), sk.Point(x - w, y - tall)],
                        [sk.Point(x - w, y), sk.Point(x + w, y), sk.Point(ex + 1.25 * w, ey), sk.Point(ex - 1.25 * w, ey)])
        k = sk.Paint(Alphaf=low.get("much", .55), BlendMode=sk.BlendMode.kMultiply, ColorFilter=sk.ColorFilters.Blend(int(p.shot.light["shadow"], 16) | 0xff000000, sk.BlendMode.kSrcIn))
        c.saveLayer(None, k)
        c.concat(m)
        p.paint(c, f)
        c.restore()

    def paint(self, c, f):
        if not self.person.there(f):
            return
        self.long(c, f)
        if isinstance(self.person, Taken) and by.is_by(self.person.told):
            return by.shadow(c, self.person.told, self.spots(f), self.person.size, self.person.shot.light["shadow"])
        w = self.person.size * .42
        k = paint(self.person.shot.light["shadow"], .42)
        k.setBlendMode(sk.BlendMode.kMultiply)
        under = sk.Path()                                      # both feet in one shape: where two shadows meet it does not get darker
        for x, y in (self.person.at_frame("feet", f) if isinstance(self.person, Taken) else self.person.spot("feet")) or ():
            one = sk.Path().addOval(sk.Rect.MakeLTRB(x - w * .92, y - w * .13, x + w * 1.05, y + w * .13))
            under = sk.Op(under, one, sk.PathOp.kUnion_PathOp) or one
        c.drawPath(under, k)


class Fx(Item):
    def __init__(self, shot, row, order, away, seed, frozen=False):
        self.shot, self.order, self.away, self.frozen = shot, order, away, frozen      # frozen: smoke and flames of a place that is told to be still stay as they are on the first picture
        try:
            told = shot.place.told
            camera = (told.get("made") or {}).get("camera", {}).get("at", (0, 0, 1.5))
            if row.get("effect") == "gust":                    # it needs the camera of the painting, and what stands on the ground
                row = {"eye": shot.place.eye, "high": camera[2], "slant": (told.get("wind") or {}).get("way", 1), **row, "deep": shot.place.deep}
            if row.get("effect") == "iris" and "at" in row:    # it has to know how far away the farthest corner of the picture is
                back = sk.Matrix()
                shot.camera.paint().invert(back)
                b, (x, y) = back.mapRect(sk.Rect.MakeWH(shot.film.w, shot.film.h)), row["at"]
                row = {**row, "deep": max(math.hypot(u - x, v - y) for u in (b.left(), b.right()) for v in (b.top(), b.bottom()))}
            self.effect = Effect(row, shot.place.head / away, seed, shot.wind, shot.place.acts)
        except ValueError as e:
            raise Wrong(f"shot {shot.name}, {e}") from None
        self.goes_with, self.last = row["at"] if isinstance(row.get("at"), str) else None, None
        if self.goes_with:
            named = {str(t.get(k)) for t in shot.row.get("things", ()) for k in ("name", "thing")} | {f"{p['who']} {w}" for p in shot.people_rows for w in ("left", "right")}
            self.lost = "" if self.goes_with in named else f"{self.effect.name}: \"at\": {self.goes_with!r} is neither a hand (\"ann right\") nor a thing of this shot. There are: {', '.join(sorted(named - {'None'})) or 'none'}"      # night.py check says so. It is no reason to stop: some checks take a thing out of the picture on purpose

    def _spot(self, f):
        """Where it is when it goes with a hand ("at": "ann right") or with a thing ("at": "match": at the end farthest from the hand that holds it). "off": [x, y] beside that, in points of the painting."""
        s, cam, at = self.shot, self.shot.camera, self.goes_with
        who, _, side = at.rpartition(" ")
        t = next((t for t in s.things if at in (t.name, t.row["thing"]) and t.seen(f)), None)
        p = next((p for p in s.persons if p.who == who and side in ("left", "right") and p.there(f)), None)
        if t:
            b, m = t.drawing(f).box, t.matrix(*t.place(f))
            far = max(((b.left(), b.centerY()), (b.right(), b.centerY()), (b.centerX(), b.top()), (b.centerX(), b.bottom())), key=lambda q: math.dist(q, t.foot))
            q = m.mapXY(*map(float, far))
            q = q.x(), q.y()
        elif p:
            q = p.at_frame("grip", f, side)[0]
        else:                                                  # not there on this picture, or a check has taken the thing out: where it was, or nowhere
            return self.last
        dx, dy = self.effect.row.get("off", (0, 0))
        self.last = (q[0] - cam.w / 2) / cam.k + cam.x + dx, (q[1] - cam.h / 2) / cam.k + cam.y + dy
        return self.last

    def key(self, f):
        d = self.effect.drawing(0 if self.frozen else f)
        if not self.goes_with or d is None or d is False:
            return d
        at = self._spot(f)
        return at and (d, *(round(v, 1) for v in at))

    def paint(self, c, f):
        if self.goes_with:
            at = self.effect.drawing(f) not in (None, False) and self._spot(f)
            if not at:
                return
            self.effect.row["at"] = at
        c.save()
        c.concat(self.shot.camera.paint())
        self.effect.draw(c, 0 if self.frozen else f)
        c.restore()


def along(path, f, begins, ends):
    """A way through points [frame, x, y, turn]. It starts from rest and comes to rest, unless something is thrown or strikes:
    what strikes is fastest when it lands. A blow that brakes looks like a feather."""
    t = np.array([q[0] for q in path], float)
    v = np.array([q[1:4] for q in path], float)
    if len(path) == 1 or f <= t[0]:
        return tuple(v[0])
    if f >= t[-1]:
        return tuple(v[-1])
    i = int(np.searchsorted(t, f, side="right")) - 1
    d = np.diff(v, axis=0) / np.diff(t)[:, None]
    m = np.zeros_like(v)
    for j in range(1, len(v) - 1):                             # through the points between without a stop, and never past them
        a, b = d[j - 1], d[j]
        m[j] = np.where(a * b > 0, 2 * a * b / np.where(a + b == 0, 1, a + b), 0)
    if begins == "thrown":
        m[0] = d[0] * 1.5
    if ends == "strikes":
        m[-1] = d[-1] * 2.0
    h, u = t[i + 1] - t[i], (f - t[i]) / (t[i + 1] - t[i])
    p = v[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * h * u * (1 - u) ** 2 + v[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * h * u * u * (u - 1)
    return tuple(p)


# -------------------------------------------------------------------- one shot
class Shot:
    def __init__(self, film, row, number, start):
        self.film, self.row, self.number, self.start = film, row, number, start
        self.name = str(row.get("shot", number + 1))
        where = f"shot {self.name}"
        known(where, row, SHOT, ("place", "frames", "camera"))
        if "clip" in row:
            known(f"{where}, clip", row["clip"], CLIP, ("clip",))
        self.n, self.end = int(row["frames"]), start + int(row["frames"])
        if self.n < 1:
            raise Wrong(f"{where}: a shot needs at least one frame")
        self.people_rows, self._thing_rows = [takes.or_stand_in(film.home, q) for q in row.get("people", ())], None
        for i, q in enumerate(self.people_rows):
            known(f"{where}, person {i + 1}", q, PERSON, ("who",))
            shaped(f"{where}, person {i + 1}", q)
        for i, q in enumerate(row.get("things", ())):
            known(f"{where}, thing {i + 1}", q, THING, ("thing",))
            shaped(f"{where}, thing {i + 1}", q)
        for q in row.get("effects", ()):
            known(f"{where}, effect", q, EFFECT_FIELDS, ("effect",))
        for q in row.get("says", ()):
            known(f"{where}, line", q, LINE, ("who", "says"))
        for q in row.get("sounds", ()):
            known(f"{where}, sound", q, SOUND, ("sound",))
        self.sounds, self.music = sound.single(row.get("sounds", ())), list(row.get("music", ()))
        for q in self.music:
            known(f"{where}, music", q, MUSIC, ("music", "for"))
        self.lines, self.out, self.items = [], None, None

    @property
    def thing_rows(self):
        """One row for each place that a thing has in this shot. This opens takes and drawings, so it is done when somebody asks: whoever wants one shot does not wait for the things of all the others."""
        if self._thing_rows is None:
            self._thing_rows = [r for q in self.row.get("things", ()) for p in phases(self, q) for r in each_take(self, p)]
        return self._thing_rows

    def light_up(self):
        self.light = {**self.place.light, **self.row.get("light", {})}

    def look_through(self, spec):
        """The camera of the table as [x, y, width]. Either that, or {"on": who or [who, who], "head": share of the height, "x":, "y": where the head lies}."""
        f, place = self.film, self.place
        if isinstance(spec, (list, tuple)):
            if len(spec) != 3:
                raise Wrong(f"shot {self.name}: a camera is [x, y, width] in points of the painting, or {{\"on\": \"name\", \"head\": .3}}")
            return tuple(map(float, spec))
        known(f"shot {self.name}, camera", spec, {"on", "head", "x", "y"}, ("on",))
        spots = []
        for who in [spec["on"]] if isinstance(spec["on"], str) else spec["on"]:
            row = next((q for q in self.people_rows if q["who"] == who), {})
            at = head_at(self, row) if row else None
            if at is None:
                raise Wrong(f"shot {self.name}: the camera looks at {who}, but nobody says where {who} is: \"at\" in the shot, or \"marks\"")
            spots.append(at)
        x, y = np.mean(spots, 0)
        w = place.head * f.w / (float(spec.get("head", .22)) * f.h) * max([by.big(self._told(who)) for who in ([spec["on"]] if isinstance(spec["on"], str) else spec["on"])])
        return x + (.5 - float(spec.get("x", .5))) * w, y + (.5 - float(spec.get("y", .42))) * w * f.h / f.w, w

    def _told(self, who):
        """The person of the take that this shot begins with."""
        t = takes.take(self.film.home, q["take"])["people"] if "take" in (q := next((q for q in self.people_rows if q["who"] == who), {})) else {}
        return t.get(who) or next(iter(t.values()), {"drawings": ()})

    def head_share(self, who, first=0, stop=None):
        """How high somebody's head is, as a share of the picture's height, in the middle of these pictures of the shot. None if this person is not seen then. Nothing is laid out or painted for it."""
        f, film = (first + (self.n if stop is None else stop) - 1) // 2, self.film
        self.place = film.place(self.row["place"])
        q = next((q for q in self.people_rows if q["who"] == who and int(q.get("enters", 0)) <= f < int(q.get("leaves", 10 ** 9))), None)
        at = q and (q["head"] if "head" in q else head_at(self, q))
        if at is None:
            return None
        a = self.look_through(self.row["camera"])
        z = self.look_through(self.row["to"]) if "to" in self.row else a
        x0, z0 = self.row.get("ease", (0, self.n - 1))
        if "follow" in self.row:
            way, z = self._with_somebody(a, z if "to" in self.row else None)
            u = float(way[f]) if way is not None else 0.
            z = z or a
        else:
            u = slow((f - x0) / max(1, z0 - x0))
        push = 1 - z[2] / a[2]
        wide = a[2] * (1 - push * u)
        high = float(q["size"]) * a[2] / film.w if "size" in q else self.place.head / float(q.get("away", 1.))      # in points of the painting
        if "head" not in q:                                    # is the head in the picture?
            x, y = at
            if "take" in q:
                told = takes.take(film.home, q["take"])["people"]
                told = told.get(who) or next(iter(told.values()))
                d = (takes.middle(told, takes.number(told["rows"], f - int(q.get("from", 0)))) - takes.middle(told, 0)) * high / told["head"]
                x, y = x + (-d[0] if q.get("mirror") else d[0]), y + d[1]
            cx, cy = (a[i] + (z[i] - a[i]) * u for i in (0, 1))
            if abs(x - cx) > wide / 2 or abs(y - cy) > wide * film.h / film.w / 2 + .3 * high:
                return None
        return high / wide * film.w / film.h

    def layout(self, out):
        """Where everything lies. out: pixels for one point of the frame."""
        if self.out == out:
            return self
        self.out, film, row = out, self.film, self.row
        self.items = self.merged = None
        self.place = film.place(row["place"])
        self.light_up()
        force, still = life.words(row, self.place)             # "wind": 0 to 1 and "still": true, in the shot or in the place
        self.lives, self.wind = not still, life.Wind(f"{(self.place.told.get('made') or {}).get('place', self.place.name)} {self.name}", force)
        first = self.look_through(row["camera"])
        last = self.look_through(row["to"]) if "to" in row else None
        way = None
        if "follow" in row:
            way, last = self._with_somebody(first, last)
        self.wanted = float(row.get("depth", 1.))
        for depth in [d for d in (1., .8, .64, .5, .4, .3, .2, .1, 0.) if d <= self.wanted] or [0.]:
            self.camera = Camera(film, first, last, row.get("ease", (0, self.n - 1)), depth, way)
            if all(self._covers(a) for _, a in self.place.layers):       # a layer that would end inside the picture: less depth
                break
        self.persons = []
        for i, q in enumerate(self.people_rows):
            self.persons.append((Taken if "take" in q else Person)(self, q, 0., i))
        self.persons_by = {p.who: p for p in self.persons}
        self._counters()
        self.things = []
        for i, q in enumerate(self.thing_rows):
            self.things.append((Worn if "worn" in q else Thing)(self, q, 0., i))
        for t in self.things:
            t.stands_in()
        self.big = max([p.size for p in self.persons], default=0.) / film.h
        self._act()
        return self

    def other(self, c, f, q, away, **how):
        """Paints one more item into a picture that is moved for another distance from the camera."""
        cam, u = self.camera, self.camera.u(f)
        c.save()
        if cam.moves and away != q.away:
            back = sk.Matrix()
            cam.matrix(away, u).invert(back)
            c.concat(back)
            c.concat(cam.matrix(q.away, u))
        q.paint(c, f, **how)
        c.restore()

    def _with_somebody(self, first, last):
        """A camera that goes along with somebody: as fast as this person on every picture, so that he stays where he is in the picture. It is slow only where he is slow."""
        who = self.row["follow"]
        q = next((q for q in self.people_rows if q["who"] == who and "take" in q), None)
        if q is None:
            raise Wrong(f"shot {self.name}: the camera follows {who}, who has no take in this shot")
        t = takes.take(self.film.home, q["take"])
        p = t["people"].get(who) or next(iter(t["people"].values()))
        k, side = self.place.head / float(q.get("away", 1.)) / p["head"], -1 if q.get("mirror") else 1
        a, z = (int(v) for v in self.row.get("ease", (0, self.n - 1)))
        at = [side * k * p["drawings"][takes.number(p["rows"], f - int(q.get("from", 0)))]["joints"].get("hips middle", [0])[0] for f in range(self.n)]
        x = np.array([at[min(max(f, a), z)] for f in range(self.n)], float)
        m = min(9, self.n - 1)
        x = np.convolve(np.pad(x, m, "reflect", reflect_type="odd"), np.ones(2 * m + 1) / (2 * m + 1), "valid") if m > 0 else x      # not every nod of the hips
        x -= x[0]
        if abs(x[-1]) < 1:
            return None, last
        self.drift = (last[0] - first[0] - x[-1]) if last else 0.
        return x / x[-1], last or (first[0] + x[-1], first[1], first[2])

    def _counters(self):
        """Who stands behind a counter or a table? The nearest ledge that lies in a layer before them, at their place. One that is much nearer to us than they are is not theirs: nobody in the third row has a hand on the first."""
        place, names = self.place, [n for n, _ in self.place.layers]
        for p in self.persons:
            if not isinstance(p, Taken) or "stands" not in p.row:
                continue
            mine = names.index(p.row["in_front_of"]) if p.row.get("in_front_of") in names else place.last_far
            for name, (layer, (x0, x1), (y0, y1)) in sorted(place.ledges.items(), key=lambda q: names.index(q[1][0]) if q[1][0] in names else 99):
                if layer in names and names.index(layer) > mine and place.away[layer] > .75 * p.away and x0 - place.head < p.row["stands"][0] < x1 + place.head and y1 < p.row["stands"][1]:
                    (a, b), (c, _) = self.camera.spot(x0, y1), self.camera.spot(x1, y1)
                    p.counter, p.counter_layer, p.counter_name = (a, c, b), layer, name
                    break

    def _covers(self, away):
        b = self.camera.room(away)[0]
        back = sk.Matrix()
        self.camera.paint().invert(back)
        b = back.mapRect(b)
        first = back.mapRect(sk.Rect.MakeWH(self.film.w, self.film.h))
        return b.left() >= min(-1, first.left() - 1) and b.top() >= min(-1, first.top() - 1) and b.right() <= max(self.place.w + 1, first.right() + 1) and b.bottom() <= max(self.place.h + 1, first.bottom() + 1)

    def blur(self, away):
        """The nearer the camera is to a face, the softer is what does not stand beside it. Not where a brush has painted, unless somebody asks for it."""
        told = self.row.get("blur", self.place.blur)
        return float(told) * 5.5 * min(1., max(0., (self.big - .20) / .35)) * min(1.2, abs(1 / away - 1) / .5)

    def towards(self, p, name, f):
        """"look": "ben": to where do these eyes turn? He may be in the picture, or outside of it on his mark: the floor plan knows him there too."""
        if name in ("us", "camera"):
            return [0., 0.]
        here = p.head_now(f) if isinstance(p, Taken) else (p.x, p.y)
        q, t = next((q for q in self.persons if q.who == name and q.there(f)), None), next((t for t in self.things if t.name == name), None)
        mark, single = (self.place.told.get("marks") or {}).get(name), self.place.singles.get(name)
        if q is not None:
            there = q.head_now(f) if isinstance(q, Taken) else (q.x, q.y)
        elif t is not None:
            x, y = t.base(f)
            there = self.camera.spot(x, y - .5 * t.size / self.camera.k)
        elif mark:
            there = self.camera.spot(*mark["head"])
        elif single:
            there = self.camera.spot((single[1] + single[3]) / 2, (single[2] + single[4]) / 2)
        else:
            raise Wrong(f"shot {self.name}, {p.who}: \"look\": \"{name}\": nobody and nothing is called that here. There are: " + ", ".join(sorted({x.who for x in self.persons} | {x.name for x in self.things} | set(self.place.told.get("marks") or {}) | set(self.place.singles) | {"us"} - {p.who})))
        dx, dy = (there[0] - here[0]) / p.size, (there[1] - here[1]) / p.size
        far = max(abs(dx), abs(dy), 1e-6)
        x, y = (v / far * min(1., far / 1.5) * .9 for v in (dx, dy))
        if isinstance(p, Taken) and (up := (p.told["drawings"][p.number(f)].get("face") or {}).get("up")) is not None and abs(dy) > .2:      # up and down as an angle: how much lower than the face points. Measured against the way to the side,
            down = math.degrees(math.atan2(dy, max(abs(dx), .35))) + float(up)      # a waitress looked over the head of the guest at her table, with "look": "otto"
            y = .9 * max(-1., min(1., down / EYE)) * min(1., far / 1.5)
        return [round(x, 2), round(y, 2)]

    def _aimed(self, p):
        """The row of a person with numbers where the storyboard names somebody to look at."""
        at = lambda face, f: {**face, "look": self.towards(p, face["look"], min(max(int(f), 0), self.n - 1))} if isinstance(face, dict) and isinstance(face.get("look"), str) else face
        row = dict(p.row)
        if "face" in row:
            row["face"] = at(row["face"], 0)
        if "changes" in row:
            row["changes"] = [[c[0], at(c[1], c[0] if isinstance(c[0], (int, float)) else 0), *c[2:]] for c in row["changes"]]
        return row

    def _act(self):
        for p in self.persons:
            p.row = self._aimed(p)
            talk, hears = {}, None
            for line, start in self.film.lines_in(self):
                if line["who"] == p.who:
                    said = [(w, a + start, b + start) for w, a, b in line["words"] or ()]
                    loud = lambda f, e=line["loud_at"], s=start: float(e[int(min(max(f - s, 0), len(e) - 1))]) if len(e) else 0.
                    M = acting.mouths(line["says"], [(a + start, b + start) for a, b in line["parts"]], loud, self.n, words=said)
                    small = (self.head_share(p.who, start, min(self.n, start + max(1, len(line["loud_at"])))) or 1) < acting.NEAR
                    talk.update(acting.widest(M, loud) if small else M)
                else:
                    top = start + int(np.argmax(line["loud_at"])) if len(line["loud_at"]) else start
                    hears = max(2, min(self.n - 4, top + 5))
            try:
                p.act(acting.play(p.row, self.n, p.reading, talk, f"{self.name} {p.who}", hears))
            except ValueError as e:                            # a word that no face knows
                raise Wrong(f"shot {self.name}, {p.who}: {e}") from None
            p.talk = talk
        alive.apply(self)

    def arrange(self, out):
        """The list of what is painted, from back to front."""
        if self.layout(out).items is not None:
            return self
        place, level = self.place, {}
        items = []
        for i, (name, away) in enumerate(place.layers):
            level[name] = i * 10
            items.append(Layer(self, name, away, i * 10))
        stand = place.last_far * 10 + 5
        for i, p in enumerate(self.persons):
            front = p.row.get("in_front_of")
            if front is not None and front not in level:
                raise Wrong(f"shot {self.name}, {p.who}: {place.name} has no layer {front!r}. It has: {', '.join(level)}")
            p.order = (level[front] + 5 if front else stand) + i * .01
            table = getattr(p, "counter", None)
            p.front = p.order + (9 if not front else .005) if p.row.get("arms_over") or not isinstance(p, Taken) else level[p.counter_layer] + 4 + i * .01 if table else p.order + .005
            items += [] if p.row.get("only_things") else [p, Front(p, p.front)]
            if isinstance(p, Taken) and p.whole.get("things"):
                items += [Furniture(p, w, p.order + (.004 if w else -.004), self.persons) for w in (False, True) if any(t["front"] == w for t in p.whole["things"])]
                if p.row.get("only_things"):
                    continue
            if isinstance(p, Taken) or p.first[0].places.get("feet") is not None:
                items.append(Feet(p, p.order - .006))
        for i, t in zip(by_distance(self.things), self.things):
            where = t.row.get("in_front_of") or (t.ledge[0] if t.ledge else None)
            if isinstance(t, Worn):
                t.order = max(p.order for p in t.wearers) + .003 + i * .00001      # over the hair, under the arms
            elif t.holder:
                t.order = (t.holder.front + (.001 if t.row.get("over") else -.001) if isinstance(t.holder, Taken) else t.holder.order + .002) + i * .00001      # "over": it lies on an open palm
                if getattr(t.holder, "counter", None):
                    items.append(Behind(t, t.holder.order + .002))
            elif t.row.get("behind") in self.persons_by:
                t.order = min(p.order for p in self.persons if p.who == t.row["behind"]) - .005 + i * .0001      # who has several takes in a shot is there several times
            elif where in self.persons_by:
                t.order = self.persons_by[where].order + .006 + i * .0001
            elif where in level:
                t.order = level[where] + 2 + i * .01
            elif t.row.get("_spot"):                           # it knows how far away it is: behind everybody who stands nearer to us
                t.order = min((p.order - .02 for p in self.persons if p.away < t.away - .004), default=stand + 4) + i * .0001
            else:
                t.order = stand + 4 + i * .01
            items.append(t)
        for t in self.things:                                      # from hand to hand
            if t.before and isinstance(t.holder, Taken) and isinstance(t.before.holder, Taken) and t.before.holder is not t.holder and t.before.holder.who != t.holder.who:
                hands = lambda q: ("left", "right") if q.row.get("which") == "both" else (q.row.get("which", "right"),)
                for p, thing, back, sides in ((t.before.holder, t, False, hands(t.before)), (t.holder, t.before, True, hands(t))):
                    still = [StillRound(p, e, t.row.get("from", 0), back, thing) for e in sides]
                    if p.front > thing.order:                  # who sits at a table has the whole arm over it, and over the thing in the hand of the other one
                        items.append(Nearer(thing, [q for q in items if isinstance(q, Front) and q.person is p], [any(f in q.round for q in still) for f in range(self.n)], p.front + .0002))
                    items += still
        for i, t in zip(by_distance(self.things), self.things):
            for p in self.persons if t.deep is not None and not isinstance(t, Worn) else ():
                if isinstance(p, Taken) and t.order < p.front and any(when := nearer(t, p, self.n)):
                    items.append(Nearer(t, [q for q in items if isinstance(q, Front) and q.person is p or isinstance(q, Thing) and q.holder is p], when, p.front + .002 + i * .00001))
        for i, q in enumerate(place.alive if self.lives else ()):      # trees and grass over the ground, which lies over the back but never over them
            items.append(Alive(self, q, level["ground" if q["layer"] == "back" and "ground" in level else q["layer"]] + .5 + i * .001))
        for i, q in enumerate(place.effects):
            if q["effect"] == "birds" and not self.lives:       # no bird hangs in the sky
                continue
            items.append(Fx(self, q, level[q.get("layer", place.layers[0][0])] + 1 + i * .01, place.away[q.get("layer", place.layers[0][0])], f"{place.name} {i}", not self.lives and (q["effect"] in airs.DRAW or q["effect"] in place.acts)))
        for i, q in enumerate(self.row.get("effects", ())):
            layer = q.get("layer")
            if layer is not None and layer not in level:
                raise Wrong(f"shot {self.name}, {q['effect']}: {place.name} has no layer {layer!r}. It has: {', '.join(level)}")
            items.append(Fx(self, q, level[layer] + 6 + i * .01 if layer else 1000 + i, place.away[layer] if layer else 1., f"{self.name} {i}"))
        self.items = sorted(items, key=lambda q: q.order)
        self.merged = self._merge() if not self.camera.moves else self.items
        return self

    def _merge(self):
        """When the camera stands still, everything that does not change is painted once and laid down as one picture."""
        out, run = [], []

        def close():
            if len(run) > 1:
                s = surface(round(self.film.w * self.out), round(self.film.h * self.out))
                c = s.getCanvas()
                c.scale(self.out, self.out)
                for q in run:
                    q.paint(c, 0)
                out.append(_Still(Plate(s.makeImageSnapshot(), 0, 0, self.out)))
            else:
                out.extend(run)
            run.clear()
        for q in self.items:
            if len({q.key(f) for f in range(self.n)}) == 1:
                run.append(q)
            else:
                close()
                out.append(q)
        close()
        return out

    def key(self, f):
        return (round(self.camera.u(f), 5) if self.camera.moves else 0,) + tuple(q.key(f) for q in self.merged)

    def picture(self, f, out, only=None):
        """One frame as a skia image. only: a list of items, for the checks."""
        self.arrange(out)
        s = surface(round(self.film.w * out), round(self.film.h * out))
        c = s.getCanvas()
        if only is None:
            c.clear(0xff000000)
        c.scale(out, out)
        u = self.camera.u(f)
        for q in self.merged if only is None else only:
            c.save()
            c.concat(self.camera.matrix(q.away, u))
            q.paint(c, f)
            c.restore()
        if self.light.get("veil") and only is None:
            colour, k = self.light["veil"]
            c.drawPaint(sk.Paint(Color=_mix("ffffff", colour, float(k)), BlendMode=sk.BlendMode.kMultiply))
        return s.makeImageSnapshot() if only is not None or not self.film.paper else on_paper(s, self.film.paper)

    def forget(self):
        """Give the memory back."""
        self.items = self.merged = self.out = None
        self.persons = self.things = ()


@lru_cache(2)
def _desk(w, h, strength):
    """What on_paper needs for every picture of this size: the tooth of the sheet, how much of it each grey gets, and sheets to work on. Fresh ones for each picture cost more than the sums."""
    takes.figure()                                             # now the kit is on the path
    import pen
    much = np.interp(np.arange(256), (0, 45, 130, 205, 255), (.3, 1, 1, .5, .4)).astype("f4") * float(strength)
    return pen._sheet(w, h), much, np.empty((h, w), "f4"), np.empty((h, w), "u1"), np.empty((h, w), "u1"), np.empty((h, w, 4), "u1"), np.zeros((h, w), "u1")


def on_paper(s, strength):
    """The last step for a film that is painted on paper ("paper": 1 in about.json): the tooth of the sheet, the same in every picture. Most of it in the middle tones, as in assets/kit/pen.py.
    It is painted on the surface itself."""
    import cv2
    sheet, much, m, grey, k, four, none = _desk(s.width(), s.height(), strength)
    s.notifyContentWillChange(sk.Surface.kRetain_ContentChangeMode)      # an image that was taken from this surface before stays as it was
    a = sk.Pixmap()
    s.peekPixels(a)
    a = np.array(a, copy=False)
    cv2.LUT(cv2.cvtColor(a, cv2.COLOR_BGRA2GRAY if sk.kN32_ColorType == sk.kBGRA_8888_ColorType else cv2.COLOR_RGBA2GRAY, grey), much, m)
    for way, side in ((cv2.add, 1), (cv2.subtract, -1)):       # both stop at 0 and 255
        cv2.multiply(sheet, m, k, side, cv2.CV_8U)             # in whole steps; what is below 0 comes in the other round
        way(a, cv2.merge([k, k, k, none], four), a)
    return s.makeImageSnapshot()


class _Still(Item):
    def __init__(self, p):
        self.p = p

    def paint(self, c, f):
        self.p.lay(c)


# -------------------------------------------------------------------- the film
_places = {}


def _colours(home, files, row):
    """The look of this film (look.json), as far as these files name its colours. "wall" stands for "wall2" as well: a name may be put together by the code.
    As it is written, not as it is at the moment: the pen changes it while it draws, and the code of a film may too. That code is one of the files."""
    if str(KIT) not in sys.path:
        sys.path.append(str(KIT))
    import style
    own, look = Path(home) / "look.json", style.Look()
    look.use(os.environ.get("KIT_LOOK") or (str(own) if own.exists() else style.LOOK))
    look.name = ""                                             # it is the name of the folder
    text = [json.dumps(row), *(f.read_text(encoding="utf-8") for f in files if f.suffix in (".py", ".json") and f not in (KIT / "style.py", KIT / "selftest.py") and f.exists())]
    words = set(re.findall(r"\w+", " ".join(text)))
    return look.stamp({k for k in look.paint if k in words or any(k[:i] in words for i in range(3, len(k)))})


@lru_cache(1)
def _lean():
    """On a Mac a program keeps every large picture it has let go, unless this switch is set before it starts: 2.1 GB instead of .35 in the print of a film. The programs of the kit do it by themselves (right_python.py)."""
    if sys.platform == "darwin" and not os.environ.get("MallocLargeCache"):
        print("NOTE: this program will keep some GB of pictures it no longer needs. Start it with MallocLargeCache=0 in front", file=sys.stderr)


_late = set()                                                  # films of which this was said already


def late(home):
    """Is a storyboard newer than film.json? Then everything is measured and shown as it was before, and nothing looks wrong. So it is said once in a run. night.py print refuses such a table."""
    import board
    if str(home) in _late:
        return
    try:
        odd = board.outdated(home)
    except board.Wrong as e:                                   # somebody is writing it just now
        odd = {f"that cannot be read ({e})": ""}
    if odd:
        _late.add(str(home))
        print(f"LOOK: film.json is older than the storyboard {', '.join(odd)}. You get the film as it was before. First: board.py film {home}", file=sys.stderr)


class Film:
    """film.json and the folders beside it: people, places, things, sounds. Everything that is made lands in out."""

    def __init__(self, home, table=None):
        self.home = Path(home).resolve()
        file = self.home / "film.json"
        if table is None:
            if not file.exists():
                raise Wrong(f"there is no film.json in {self.home}")
            try:
                table = json.loads(file.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise Wrong(f"film.json cannot be read, line {e.lineno}: {e.msg}. Often it is a comma too many or too few on the line before")
            late(self.home)
        known("film.json", table, FILM, ("shots",))
        self.table = table
        self.w, self.h = table.get("frame", (1920, 1080))
        self.fps = table.get("fps", 24)
        self.title, self.voices, self.marks, self.beds = table.get("title", self.home.name), table.get("voices", {}), table.get("marks", {}), table.get("beds", ())
        self.rooms, self.loudness = table.get("rooms", {}), table.get("loudness", sound.LUFS)
        self.paper = float(table.get("paper", 0))
        by.film(self.home)
        for q in self.beds:
            known("beds", q, BED, ("sound",))
        self.shots, at = [], 0
        for i, row in enumerate(table["shots"]):
            self.shots.append(Shot(self, row, i, at))
            at = self.shots[-1].end
        self.n = at
        names = [s.name for s in self.shots]
        twice = sorted({n for n in names if names.count(n) > 1})
        if twice:
            raise Wrong(f"two shots are called {', '.join(twice)}")
        for s in self.shots:
            for q in s.row.get("says", ()):
                v, real = sound.of_line(self, q)
                e = sound.loudness(v, self.fps)
                s.lines.append({**q, "sound": v, "recorded": real, "loud_at": e, "parts": sound.stretches(e, 0), "words": sound.words_of(self, q) if real else None, "start": s.start + q.get("at", 0)})
        self.out = self.home / "out"

    def place(self, name):
        if (self.home, name) not in _places:
            _places[self.home, name] = Place(self.home, name)
        return _places[self.home, name]

    def shot(self, name):
        for s in self.shots:
            if s.name == str(name):
                return s
        raise Wrong(f"there is no shot {name}. There are: {', '.join(s.name for s in self.shots)}")

    def lines_in(self, shot):
        """The lines that are heard during a shot, also when they began before the cut. With each: the frame of this shot on which it begins."""
        for s in self.shots:
            for q in s.lines:
                a = q["start"] - shot.start
                if a < shot.n and a + len(q["loud_at"]) > 0:
                    yield q, a

    # ---------------------------------------------------------------- strips
    def files(self, shot):
        """Every file whose drawings are seen in this shot, from the film and from the kit."""
        files = set()
        for kind, name in [("places", shot.row["place"])] + [("people", q.get("drawing", q["who"])) for q in shot.people_rows if "take" not in q] + [("things", q["thing"]) for q in shot.row.get("things", ())]:
            f = find(self.home, kind, name) or next((p for p in [self.home / kind / f"{name}.json"] if p.exists()), None)
            if f:
                files |= set(files_of(self.home, f))
                if f.suffix == ".py" and "import" in f.read_text(encoding="utf-8"):
                    files |= set(KIT.glob("*.py"))
        for q in shot.people_rows:
            if "take" in q:
                files |= {takes.file_of(self.home, q["take"]), *KIT.glob("*.py")}
                t = takes.take(self.home, q["take"])["people"]
                p = t.get(q["who"]) or next(iter(t.values()))
                if by.is_by(p):
                    files |= by.sources(q["who"] if "by" in by.cast(q["who"]) else p["drawings"][0]["rig"]["who"], p["look"])
        if "clip" in shot.row:
            m = screens(self.home)
            files |= {Path(m.__file__), *(c["file"] for q in m.cues(shot.row["clip"]["clip"], home=self.home) for c in q["clips"])}
        return files

    def sources(self, shot):
        """The files of the machine that draw, and all files of this shot."""
        return sorted({f for f in Path(__file__).parent.glob("*.py") if f.stem not in SILENT} | {f for f in self.files(shot) if f.exists()})

    def called(self, file):
        """A file as somebody who works on the film would call it: things/cup.py. The folder of the film may be moved or get another name."""
        return file.name if file.parent == self.home else f"{file.parent.name}/{file.name}"

    def parts(self, shot, wide):
        """What the pictures of this shot are made of, each part with a short number: its row, its drawings, the machine, a line that runs into it. Sounds and notes are not in it, so a new noise prints nothing."""
        out = {"the size of the picture": press.short([wide, self.w, self.h, self.fps, self.paper]), **({"small boards": q} if (q := os.environ.get("DRAFT")) else {})}
        out.update({f"its row: {k}": press.short(v) for k, v in shot.row.items() if k not in UNSEEN})
        out["its marks"], out["an even or odd start"] = press.short(self.marks.get(shot.row["place"])), shot.start % 2
        files, same = self.sources(shot), {}
        for f in files:
            same.setdefault(self.called(f), []).append(press.digest(f))      # the film may have a file of the same name as the machine
        out.update({k: q[0] if len(q) == 1 else press.short(sorted(q)) for k, q in same.items()})
        if KIT / "pen.py" in files:
            out["the colours of the film"] = press.short(_colours(self.home, files, shot.row))
        for q, a in self.lines_in(shot):
            k = f"a line of {q['who']}"
            out[k] = press.short([out.get(k), q["says"], a, str(q["words"]), np.round(q["loud_at"], 3).tolist()])
        return out

    def stamp(self, shot, wide, parts=None):
        """Changes when anything changes that this shot is made of."""
        return hashlib.sha256(json.dumps(parts or self.parts(shot, wide), sort_keys=True).encode()).hexdigest()[:20]

    def size(self, wide):
        """How large the pictures are in this width."""
        w, h = round(wide), round(self.h * wide / self.w)
        if w % 2 or h % 2:
            raise Wrong(f"{w} x {h}: a film needs even numbers. Choose another width")
        return w, h

    def strip(self, shot, wide):
        return self.out / "strips" / f"{shot.name}_{wide}.mp4"

    def why(self, shot, wide, parts=None):
        """Why this shot has to be printed, in a few words. None: its strip is right."""
        file = self.strip(shot, wide)
        note = file.with_suffix(".txt")
        if not file.exists():
            return press.NEVER
        if not note.exists():
            return "its print was not finished"
        parts = parts or self.parts(shot, wide)
        try:
            then = json.loads(file.with_suffix(".json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            then = {}
        if note.read_text() != self.stamp(shot, wide, parts):
            was = then.get("parts")
            return _few([k for k in {**parts, **was} if parts.get(k) != was.get(k)]) or "its note does not fit" if was else "something has changed, and an older version of the machine did not write down what"
        if other := [k for k, v in then.get("opened", {}).items() if press.digest(self.home / k) != v]:
            return _few(other)
        if then.get("file") != _mark(file):                    # not the file that was counted after the print: is it whole?
            got = press.packed(file)
            return "it cannot be read" if got is None else f"it has {got['n']} of {shot.n} pictures" if got["n"] != shot.n else None

    def lacks(self, shot):
        """What is still a stand-in or a line test in this shot, in words. Nothing is painted for that."""
        lost = lambda kind, name: not find(self.home, kind, name) and not (self.home / kind / f"{name}.json").exists()
        out = [f"the place {shot.row['place']} is not painted"] if lost("places", shot.row["place"]) else []
        for q in shot.people_rows:
            if "wanted" in q:
                out.append(f"{q['wanted'] or 'the pose of ' + q['who']} is not drawn")
            elif "take" in q:
                out += [f"{q['take']} is a line test"] if takes.take(self.home, q["take"]).get("rough") else []
            elif lost("people", q.get("drawing", q["who"])):
                out.append(f"there is no drawing of {q.get('drawing', q['who'])}")
        out += [f"there is no drawing of the thing {q['thing']}" for q in shot.row.get("things", ()) if lost("things", q["thing"])]
        return list(dict.fromkeys(out))

    def picture(self, shot, f, out):
        """One picture of a shot, with the clip on its screen if it has one: the strip gets it only when it is printed, and until then one would see an empty television."""
        if "clip" not in shot.row:
            return shot.picture(f, out)
        try:
            rgb = screens(self.home).into(self, shot, wide=round(self.w * out), single=f, **shot.row["clip"])
        except SystemExit as e:                                # somebody still makes it. What is missing never stops a sheet
            if shot.name not in _no_clip:
                _no_clip.add(shot.name)
                print(f"LOOK shot {shot.name}: {e}. You see the painted screen", file=sys.stderr)
            return shot.picture(f, out)
        return sk.Image.fromarray(np.dstack([rgb, np.full(rgb.shape[:2], 255, "u1")]), colorType=sk.ColorType.kRGBA_8888_ColorType)

    def print_shot(self, shot, wide, again=False):
        """One shot as a strip without sound. Back: was it printed, or was the old strip still right?"""
        file, parts = self.strip(shot, wide), self.parts(shot, wide)
        if not again and self.why(shot, wide, parts) is None:
            return False
        _lean()
        file.parent.mkdir(parents=True, exist_ok=True)
        out, half, note = wide / self.w, file.with_name(file.stem + ".part.mp4"), file.with_suffix(".txt")
        w, h = self.size(wide)
        with press.listening() as opened:
            shot.arrange(out)
            with subprocess.Popen(encoder(w, h, self.fps, half), stdin=subprocess.PIPE, stderr=subprocess.PIPE) as p:
                last, data = None, b""
                try:
                    for f in range(shot.n):
                        k = shot.key(f)
                        if k != last:                          # a held drawing is not painted again
                            data, last = shot.picture(f, out).tobytes(), k
                        p.stdin.write(data)
                    p.stdin.close()
                except BrokenPipeError:
                    pass
                said = p.stderr.read().decode()
                if p.wait():
                    raise RuntimeError(f"ffmpeg failed on shot {shot.name}: {said[-400:]}")
            got = press.packed(half)
            if got is None or got["n"] != shot.n or got["size"] != (w, h):
                raise RuntimeError(f"the strip of shot {shot.name} is not whole: {got and got['n']} of {shot.n} pictures")
            note.unlink(missing_ok=True)                       # from here on until the end the shot counts as not finished
            half.replace(file)
            if "clip" in shot.row:                             # before the note: a shot whose clip failed does not count as printed
                screens(self.home).into(self, shot, wide=wide, **shot.row["clip"])
        told = dict(parts=parts, opened=self._more(opened, parts), file=_mark(file))
        file.with_suffix(".json").write_text(json.dumps(told, indent=1), encoding="utf-8")
        note.write_text(self.stamp(shot, wide, parts))
        shot.forget()
        return True

    def _more(self, opened, parts):
        """Of the files that were opened while a shot was painted those of the film which nobody has named: a photograph that a thing lays down."""
        out = {}
        for f in sorted(opened):
            f = Path(f).absolute()
            if f.is_relative_to(self.home) and f.is_file():
                k = f.relative_to(self.home)
                if len(k.parts) > 1 and k.parts[0] not in ("out", "boards", "sounds", ".venv") and self.called(f) not in parts:
                    out[k.as_posix()] = press.digest(f)
        return out

    def join(self, wide, first=None, last=None, own=None, final=False, looked=None):
        """The strips one after the other, with the sound of the whole film or with the sound file own. The pictures are copied, not packed a second time.
        The film of before stays where it is until the new one is finished and counted. final: no old strip and no stand-in may be in it. looked: {shot: {"why":, "lacks":}}, if somebody has just looked (press.through)."""
        shots = self.shots[self.shots.index(self.shot(first)) if first else 0:(self.shots.index(self.shot(last)) if last else len(self.shots) - 1) + 1]
        name = f"{self.title.lower().replace(' ', '-')}_{wide}" + (f"_{shots[0].name}-{shots[-1].name}" if first or last else "")
        lost = [s.name for s in shots if not self.strip(s, wide).exists()]
        if lost:
            raise Wrong(f"these shots are not printed in {wide}: {', '.join(lost)}. Run print first")
        bad, ways, n = {}, {}, sum(s.n for s in shots)
        for s in shots:
            got = press.packed(self.strip(s, wide))
            if got is None or got["n"] != s.n:
                bad[s.name] = "cannot be read" if got is None else f"has {got['n']} pictures and not {s.n}"
            else:
                ways.setdefault(json.dumps(got["how"], sort_keys=True), []).append(s.name)
        for names in sorted(ways.values(), key=len)[:-1]:
            bad.update({k: "is packed in another way than the others" for k in names})
        if bad:
            raise Wrong(f"{_few([f'the strip of {k} {v}' for k, v in bad.items()])}. First: night.py print {self.home} {' '.join(bad)} --wide {wide} --again")
        looked = looked or {s.name: dict(why=self.why(s, wide), lacks=self.lacks(s)) for s in shots}
        notes = [f"shot {s.name} is an old strip: {q}" for s in shots if (q := looked[s.name]["why"])] + not_final((s.name, looked[s.name]["lacks"]) for s in shots)
        if final and notes:
            raise Wrong(f"this is not the final film. {_few(notes, 8)}")
        length = n / self.fps
        if own:
            fits(own, n, self.fps)
        need = 1.05 * sum(self.strip(s, wide).stat().st_size for s in shots) + length * 250e3
        if press.free_disk(self.out) < need:
            raise Wrong(f"the film needs {need / 1e6:.0f} MB, and so much is not free on this disk")
        film, half, lst, wav = self.out / f"{name}.mp4", *(self.out / f"{name}.part{os.getpid()}{q}" for q in (".mp4", ".list", ".wav"))
        quoted = lambda p: "'" + p.as_posix().replace("'", "'\\''") + "'"
        try:
            lst.write_text("".join(f"file {quoted(self.strip(s, wide))}\n" for s in shots), encoding="utf-8")
            if not own:
                sound.write(wav, sound.mix(self, shots[0].start, shots[-1].end))
            r = subprocess.run([sound.tool("ffmpeg"), "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(own or wav), "-map", "0:v", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(half)], capture_output=True, text=True, stdin=subprocess.DEVNULL)
            if r.returncode:
                raise RuntimeError(f"ffmpeg could not join the strips: {r.stderr[-400:]}")
            got, there = press.packed(half), press.starts(half, self.fps)
            if got is None or got["n"] != n or not {s.start - shots[0].start for s in shots} <= there:
                raise RuntimeError(f"the joined film is wrong: {got and got['n']} pictures and not {n}, or a shot does not begin where the storyboard says. {film.name} is still the one of before")
            half.replace(film)
        finally:
            for q in (half, lst, wav):
                q.unlink(missing_ok=True)
        self.words(film.with_suffix(".srt"), shots)
        self.joined = dict(n=n, seconds=length, apart=(got["sound"] or 0) - length, notes=notes, shots=[(s.name, s.start - shots[0].start, s.end - shots[0].start) for s in shots])
        return film

    def words(self, file, shots):
        """The lines with their times, for subtitles and for a reader who cannot hear."""
        t = lambda f: f"{int(f / self.fps // 3600):02d}:{int(f / self.fps // 60 % 60):02d}:{int(f / self.fps % 60):02d},{int(round(f / self.fps * 1000)) % 1000:03d}"
        rows = [(q["start"] - shots[0].start, len(q["loud_at"]), q["says"]) for s in shots for q in s.lines]
        if rows:
            file.write_text("\n".join(f"{i}\n{t(a)} --> {t(a + max(n, 20))}\n{says}\n" for i, (a, n, says) in enumerate(rows, 1)), encoding="utf-8")


_no_clip = set()                                              # shots of which it was said already that their clip is not there


def _mark(file):
    return [file.stat().st_size, file.stat().st_mtime_ns]


def _few(words, most=4):
    return ", ".join(words[:most]) + (f" and {len(words) - most} more" if len(words) > most else "")


def not_final(lacks):
    """What keeps shots out of the last version of a film, in words. lacks: [(shot, [what it lacks]), ...]"""
    return [f"shot {k}: {', '.join(q)}" for k, q in lacks if q]


def fits(own, n, fps):
    """A sound that somebody brings has to be as long as the pictures, or everything in it is late."""
    lasts, length = press.lasts(own), n / fps
    if lasts is None:
        raise Wrong(f"{own} cannot be read as sound")
    if abs(lasts - length) > 1 / fps:
        raise Wrong(f"{own} lasts {lasts:.2f} s and the pictures last {length:.2f}: it is {abs(lasts - length):.2f} s too {'long' if lasts > length else 'short'}")


def usual_width(F):
    """The width of the frame, or less if the mode of the film says so (about.json, "mode": "sketch")."""
    import mode
    try:
        return mode.wide(F.home, F.w)
    except mode.Wrong as e:
        raise Wrong(e) from None


def encoder(w, h, fps, file):
    """Every strip gets the same settings, or they cannot be joined without packing them again. No B-frames, whole numbers for the time stamps. Three threads: with all of them it held 450 MB."""
    pix = "bgra" if sk.kN32_ColorType == sk.kBGRA_8888_ColorType else "rgba"
    colour = "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    return [sound.tool("ffmpeg"), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf", colour,
            "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-bf", "0", "-threads", "3", "-video_track_timescale", str(int(fps * 1000)), str(file)]
