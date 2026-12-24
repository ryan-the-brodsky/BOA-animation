"""The sound of places: a quiet bed that never ends, small things that happen in it, and how its walls answer.

A room is a bed (noise with a fixed colour, whose end fits to its beginning) and a second layer with single sounds (a plate far away, a bird, a car behind the houses),
also in a circle but of another length, so the ear finds no repetition. Its loudest half second lies 14.5 dB under the voices, outdoors and near a fire 8:
rooms 20 to 25 dB under the voices were heard as "dead silence", and the voices over them as "recorded in a booth"."""
import re

import numpy as np

from .noises import NOISES, Words, babble, motor, u
from .waves import RATE, TAU, band, chance, circle, coloured, db, echo, energy, lay, lufs, one, pan, ring, size, stereo, strong, thump, tick

# how each frequency falls off: a room with walls, air through a pipe, a city far away, leaves, rain, what comes through a wall, snow
CALM = [(30, -2), (63, 0), (125, -5), (250, -10), (500, -15), (1000, -21), (2000, -28), (4000, -36), (8000, -46)]
AIR = [(40, -6), (100, 0), (250, -3), (500, -7), (1000, -13), (2000, -20), (4000, -29), (8000, -40)]
CITY = [(30, -4), (60, 0), (125, -2), (250, -6), (500, -9), (1000, -12), (2000, -20), (4000, -31), (8000, -45)]
LEAVES = [(60, -24), (200, -18), (500, -12), (1000, -6), (2500, 0), (5000, -2), (9000, -9), (14000, -20)]
RAIN = [(60, -20), (200, -14), (500, -8), (1000, -3), (2500, 0), (5000, -1), (9000, -5), (15000, -14)]
WALL = [(40, -8), (100, 0), (250, -2), (500, -6), (1000, -14), (2000, -24), (4000, -36), (8000, -50)]
SNOW = [(40, -10), (100, -4), (250, 0), (500, -5), (1000, -14), (2000, -26), (4000, -40), (8000, -55)]

# name: (bed, how much it swells in dB, LUFS of the bed, echo (seconds, strength, dark over Hz), what hums, single sounds)
# a single sound: (how many in a minute, name, words, LUFS of its loudest moment, how far: not over Hz)
ROOMS = {
    "room": (CALM, 1.5, -45, (.35, .10, 3500), None, [(1.5, "beam", "creak", -47, 1800), (3, "car", "pass, slow", -47, 500)]),
    "kitchen": (CALM, 1.5, -43, (.42, .15, 5000), "fridge", [(2, "drip", "sink", -43, 5000), (2, "cup", "down", -46, 2500), (2, "car", "pass, slow", -46, 500)]),
    "shop": (CALM, 2, -42, (.6, .16, 4500), "fridge", [(6, "paper", "sheet", -43, 4000), (4, "cup", "down", -43, 3500), (3, "step", "tile", -42, 3000), (4, "car", "pass, slow", -44, 700)]),
    "cafe": (CALM, 2, -44, (.6, .18, 4500), "people 12", [(14, "cup", "saucer", -39, 5000), (6, "cutlery", "down", -41, 5000), (4, "chair", "scrape", -42, 2500), (2, "kettle", "boil", -44, 5000)]),
    "office": (AIR, 1, -42, (.45, .10, 4000), "people 2", [(5, "typing", "keys", -42, 4000), (2, "paper", "sheet", -43, 4500), (.8, "phone", "ring", -44, 2200), (2, "chair", "creak", -45, 2500)]),
    "hall": (AIR, 2, -43, (1.9, .30, 3500), "people 16", [(5, "step", "stone", -40, 3500), (1.5, "door", "shut", -41, 1800)]),
    "corridor": (AIR, 1, -43, (1.2, .26, 3200), "lamp", [(2, "door", "shut", -41, 1400), (3, "step", "tile", -43, 2500)]),
    "cellar": (WALL, 2, -43, (1.5, .30, 2600), None, [(9, "drip", "stone", -40, 7000), (4, "drip", "water", -43, 2500), (2, "beam", "creak", -44, 1500)]),
    "street day": (CITY, 3, -41, (.7, .08, 4000), "people 4", [(5, "car", "pass", -36, 5000), (4, "car", "pass, slow", -40, 1200), (5, "bird", "sparrow", -40, 9000), (5, "step", "street", -41, 5000), (.8, "car", "horn", -43, 1400), (1, "bus", "pass", -39, 2500)]),
    "street night": (CITY, 2.5, -43, (.9, .10, 3500), None, [(2, "car", "pass, slow", -40, 1000), (1, "dog", "bark", -44, 1500), (.7, "train", "far", -44, 900), (.5, "siren", "police", -47, 1100)]),
    "park": (LEAVES, 4, -42, (.5, .04, 5000), "city", [(9, "bird", "sparrow", -39, 9000), (4, "bird", "blackbird", -39, 8000), (2, "dog", "bark", -45, 1800), (2, "bicycle", "bell", -46, 3500), (1, "bird", "dove", -42, 3000)]),
    "forest": (LEAVES, 5, -41, (.9, .07, 4000), None, [(6, "bird", "blackbird", -39, 7000), (4, "bird", "sparrow", -40, 8000), (1.5, "bird", "crow", -43, 2500), (2, "beam", "creak", -44, 2500)]),
    "country night": (CITY, 2, -48, (.6, .04, 4000), "crickets", [(1, "bird", "owl", -42, 3000), (.7, "dog", "bark", -47, 1200), (.6, "train", "far", -47, 700)]),
    "sea": (RAIN, 2, -50, (.4, .02, 6000), "waves", [(2, "bird", "gull", -41, 5000)]),
    "rain outside": (RAIN, 2, -41, (.5, .05, 5000), "drops street", [(3, "car", "pass, slow", -42, 1500), (6, "drip", "stone", -41, 7000)]),
    "rain inside": (WALL, 2, -44, (.35, .10, 3500), "drops window", [(3, "drip", "sink", -44, 3500), (1, "thunder", "far", -43, 500)]),
    "snow": (SNOW, 5, -45, (.3, .02, 2500), None, [(1, "car", "pass, slow", -48, 500), (1, "bird", "crow", -47, 1500)]),
    "wind": (SNOW, 7, -42, (.4, .04, 3000), "gusts", []),
    "train": (WALL, 2, -41, (.3, .10, 3000), "rails", [(4, "beam", "creak", -42, 2500), (1, "cutlery", "down", -44, 3500)]),
    "car": (WALL, 1.5, -41, (.15, .08, 2500), "motor", []),
    "ship": (AIR, 1, -42, (1.1, .22, 3500), "ship", [(3, "beep", "one", -45, 2500), (1.5, "lift", "doors", -45, 1200), (2, "switch", "button", -45, 4000)]),
    "hospital": (AIR, 1, -43, (.9, .20, 4500), "lamp", [(3, "beep", "one", -44, 2500), (3, "step", "tile, trainers", -42, 3000), (1, "lift", "doors", -44, 1500)]),
    "studio": (AIR, 1.5, -44, (1.9, .28, 3200), "people 14", [(8, "workshop", "hammer", -39, 2600), (3, "workshop", "saw", -41, 2600), (5, "paper", "sheet", -43, 4000), (5, "pencil", "stroke", -43, 4500), (3, "step", "stone", -42, 3000), (1.5, "spotlight", "off", -43, 1500), (2, "mannequin", "clack", -44, 3000)]),
    "screening": (WALL, 1, -44, (.5, .12, 2600), "projector", [(2, "chair", "creak", -45, 2500), (1, "beam", "creak", -47, 1800)]),
    "fireside": (CALM, 1.5, -46, (.4, .12, 4000), "fire", [(2, "beam", "creak", -46, 1800), (1, "chair", "creak", -47, 2500)]),
    "campfire": (LEAVES, 3, -47, (.5, .03, 4000), "fire", [(1, "bird", "owl", -44, 3000), (2, "beam", "creak", -46, 2500)]),
    "none": (None, 0, -99, None, None, []),
}
# LUFS of the loudest half second of a room, beside voices of -20
INSIDE, OUTSIDE = -34.5, -28.
OPEN = {"street day", "street night", "park", "forest", "country night", "sea", "rain outside", "snow", "wind", "fireside", "campfire"}
SAME = {"quiet room": "room", "quiet": "room", "bedroom": "room", "living room": "room", "flat": "room", "bakery": "shop", "restaurant": "cafe", "bar": "cafe", "church": "hall", "station": "hall", "museum": "hall", "tunnel": "corridor", "stairs": "corridor",
        "stairwell": "corridor", "basement": "cellar", "cave": "cellar", "street": "street day", "city": "street day", "town": "street day", "square": "street day", "city night": "street night", "night": "street night", "street evening": "street night",
        "garden": "park", "meadow": "park", "wood": "forest", "beach": "sea", "rain": "rain outside", "space ship": "ship", "spaceship": "ship", "space station": "ship", "laboratory": "ship", "train carriage": "train", "carriage": "train", "bus": "car",
        "winter": "snow", "ward": "hospital", "film studio": "studio", "stage": "studio", "workshop": "studio", "cinema": "screening", "screening room": "screening", "country": "country night", "silence": "none", "nothing": "none", "camp fire": "campfire", "fireplace": "fireside", "hearth": "fireside"}
# more words for a place, as they stand in the names of paintings. Only for the tone that a place gets by itself
PLACES = {q: r for r, words in {
    "room": "living classroom class attic bath bathroom hotel house home hut cabin studio library study workshop dining waiting", "cellar": "garage cell prison", "shop": "store baker", "cafe": "pub canteen diner",
    "hall": "theatre theater stage court gym airport factory", "corridor": "school staircase lobby lift", "street day": "market stop road alley yard roof rooftop balcony bridge", "park": "village field lawn farm hill lake river pond",
    "forest": "woods jungle", "sea": "harbour harbor coast shore island boat", "wind": "desert mountain mountains cliff", "snow": "ice", "car": "taxi", "ship": "cockpit lab", "hospital": "clinic surgery", "campfire": "camp", "fireside": "fire"}.items() for q in words.split()}
PAIRS = {"bus stop": "street day", "train station": "hall", "bus station": "hall", "fire station": "hall", "car park": "street day", "engine room": "ship"}
NIGHT = {"street day": "street night", "park": "country night", "forest": "country night"}


ASKED = {"studio", "screening"}      # rooms in which people are at work: only for a film that names them. A painting called "studio" may be the flat of a painter


def find(words):
    """The room that is meant by a few words, or None."""
    w = re.findall(r"[a-z]+", str(words).lower())
    for q in (" ".join(w), " ".join(w[:2]), " ".join(w[:2][::-1]), w[0] if w else "", w[-1] if w else ""):
        q = q if q in ROOMS else SAME.get(q)
        if q:
            return q


def guess(name, hour=""):
    """The tone of a place from the words of its name ("old_kitchen_wide") and the hour of its painting: (room, is it sure?). The plainest word wins, and "room" comes last: "hospital_room" is a hospital."""
    words = re.findall(r"[a-z]+", str(name).lower())
    now = {*words, *re.findall(r"[a-z]+", str(hour).lower())}
    late, wet = bool(now & {"night", "evening", "dusk", "midnight"}), "rain" in now
    two = [" ".join(words[i:i + 2]) for i in range(len(words) - 1)]
    one_ = [q for q in words if q not in ("night", "rain", "room", "none", "nothing", "silence", "quiet")]
    named = {q: r for q in two + words for r in [q if q in ROOMS else SAME.get(q)] if r and r not in ASKED}
    for q in two + one_ + words:
        r = PAIRS.get(q) or named.get(q)
        if r is None and q in one_ and not any(p in named for p in one_):
            r = PLACES.get(q)
        if r:
            r = "rain outside" if wet and r in OPEN - {"fireside", "campfire"} else "rain inside" if wet and r == "room" else r
            return NIGHT.get(r, r) if late else r, True
    return "room", False


def outside(name):
    return name in OPEN


def as_loud(loops, outdoors, own=False):
    """The whole tone of a place at its level: the loudest half second of a minute. own: a recording, one circle."""
    n = 60 * RATE
    loud = strong(sum(np.take(v, np.arange(n), axis=0, mode="wrap") for v in loops), .5)
    return [(v * db((OUTSIDE if outdoors else INSIDE) - loud)).astype("f4") for v in loops] if loud > -90 else loops


def _hum(r, n, what):
    """What sounds all the time in a room, in a circle of n samples. The bed has the strength 1."""
    t = np.arange(n) / RATE
    even = lambda f: round(f * n / RATE) * RATE / n              # a tone that fits into the circle
    tones = lambda *fa: sum(a * np.sin(TAU * even(f) * t + 6 * r.random()) for f, a in fa)
    level = lambda y: y / (np.sqrt(np.mean(y ** 2)) + 1e-9)
    kind, _, more = what.partition(" ")
    if kind == "fridge":
        return .5 * level(tones((120, .8), (240, .7), (360, .35), (480, .25), (600, .12), (720, .08))) * (1 + .12 * np.sin(TAU * even(.7) * t))
    if kind == "lamp":
        return .35 * level(tones((120, .4), (240, .6), (360, .3), (600, .2), (840, .12), (1080, .06)))
    if kind == "people":
        return .8 * level(babble_far(r, n, int(more)))
    if kind == "city":
        return .7 * coloured(r, n, CITY, 2)
    if kind == "crickets":
        y = 0
        for f, gap in ((4150, .62), (4420, .71), (3900, .83)):
            p = (t * round(n / RATE / gap) * RATE / n + r.random()) % 1            # three strokes, then a rest
            y = y + r.uniform(.5, 1) * np.sin(TAU * even(f) * t) * np.sin(np.pi * np.clip(p / .33, 0, 1) * 3) ** 2
        return .9 * level(y)
    if kind == "waves":
        p = (t * round(n / RATE / 7.5) * RATE / n + .1 * circle(r, n)) % 1
        surge = np.interp(p, [0, .28, .36, .7, 1], [.06, .35, 1, .2, .06])
        return 9 * (coloured(r, n, RAIN) * surge + .8 * coloured(r, n, CITY) * np.interp(p, [0, .3, .5, 1], [.2, 1, .3, .2]))
    if kind == "gusts":
        g = np.clip(circle(r, n, 9), -.4, 1) + .5
        return .8 * coloured(r, n, [(100, -20), (300, -6), (600, 0), (900, -6), (2000, -24)]) * g ** 1.5 + .25 * coloured(r, n, LEAVES) * g ** 2
    if kind == "drops":
        y = NOISES["rain"]["make"](r, Words(NOISES["rain"]["groups"], [more], n / RATE + 2.))[0][RATE:]
        return level(circular(band(y, 0, 2600 if more == "window" else 0) if more == "window" else y, n, size(.6))) * (1.6 if more == "window" else .9)
    if kind == "rails":
        joints, y = round(n / RATE / .66), np.zeros(n + RATE)
        for i in range(joints):
            for dq, k in ((0, 1), (.11, .8), (.31, .45), (.42, .4)):
                a = int((i / joints * n / RATE + dq + u(r, 0, .012)) * RATE)
                b = k * u(r, .75, 1.1) * lay(thump(.22, 120, 75, .012, .05), .7 * ring(.2, [190, 340, 610, 1150], .09), .3 * tick(r, .1, 400, 3000, .008))
                y[a:a + len(b)] += b
        y[:RATE] += y[n:]
        return 1.4 * level(y[:n]) + .8 * coloured(r, n, CITY, 3)
    if kind == "projector":                                    # behind a wall with a small window
        y = NOISES["projector"]["make"](r, Words(NOISES["projector"]["groups"], ["run"], n / RATE + 1.))[0]
        return 1.3 * level(circular(band(y, 90, 1500), n, size(.6)))
    if kind == "fire":
        return 1.6 * level(circular(one(NOISES["fire"]["make"](r, Words(NOISES["fire"]["groups"], ["small"], n / RATE + 1.))[0]), n, size(.6)))
    if kind == "motor":
        return 1.6 * level(circular(motor(r, n / RATE + 1., 24, .04), n, size(.9)))
    if kind == "ship":
        return .8 * level(tones((55, .5), (110.3, .8), (165.2, .5), (220.9, .55), (331, .3), (441, .16), (662, .07))) * (1 + .25 * np.sin(TAU * even(.11) * t)) + .35 * coloured(r, n, [(300, -12), (700, 0), (1100, -10), (3000, -30)], 3)
    raise KeyError(what)


def babble_far(r, n, people):
    y = babble(r, n / RATE, people, loop=True)
    return band(np.r_[y[-RATE:], y], 200, 2300)[RATE:]


def circular(y, n, over):
    """A sound a little longer than n becomes a circle of n samples: what comes after n is laid over the beginning."""
    ramp = np.sin(np.linspace(0, np.pi / 2, over))
    ramp = ramp[:, None] if y.ndim == 2 else ramp
    out = np.array(y[:n])
    out[:over] = out[:over] * ramp + y[n:n + over] * ramp[::-1]
    return out


_rooms = {}


def room(words, number=0):
    """A place as circles of sound, arrays with two columns that can be repeated without end. An empty list for "none"."""
    name = find(words)
    if (name, number) not in _rooms:
        bed, slow, level, hall, hum, things = ROOMS[name]
        out = []
        if bed:
            r, n = chance("room", name, number), 24 * RATE
            mid, side = coloured(r, n, bed, slow), coloured(r, n, bed, slow)
            y = np.stack([mid + .5 * side, mid - .5 * side], 1)
            if hum:
                y = y + stereo(_hum(r, n, hum)) * np.array([1, .92])
            out.append((y * db(level - lufs(energy(y, n)))).astype("f4"))
        if things:
            out.append(_things(chance("things", name, number), things, hall))
        _rooms[name, number] = as_loud(out, name in OPEN) if out else out
    return _rooms[name, number]


def _things(r, things, hall):
    """The single sounds of a place, in a circle of 53 seconds."""
    from .soundkit import make
    n = 53 * RATE
    y = np.zeros((n, 2), "f4")
    for many, name, how, level, dull in things:
        k = many * 53 / 60
        k = int(k) + (r.random() < k % 1)
        for i in range(k):
            v = make(name, how, f"room {r.integers(1000000)}", {"typing": 2.2, "kettle": 3.}.get(name))[0]
            if name == "step":                                 # somebody walks past, not one foot
                gap, count = u(r, .5, .6), int(r.integers(4, 9))
                feet = [make(name, how, f"room {r.integers(1000000)}")[0] for _ in range(4)]
                v = np.zeros((size(gap * count + 1), 2))
                for j in range(count):
                    a, f = size(j * gap + u(r, .03, .07)), feet[j % 4]
                    v[a:a + len(f)] += f * (.4 + .6 * np.sin(np.pi * (j + .5) / count))
            v = band(v, 120, dull)
            v = v if name in ("car", "bus") else pan(v.mean(1), u(r, -.7, .7))
            v = echo(v, max(hall[0], .4), min(.6, hall[1] * 2.2), hall[2])[:n]
            v = v * db(level + u(r, -4, 0) - strong(v))
            a = int((i + .9 * r.random()) / k * n)
            m = min(len(v), n - a)
            y[a:a + m] += v[:m]
            y[:len(v) - m] += v[m:]
    return y


def walls(words):
    """How the walls answer a noise in this place: (seconds, strength, dark over Hz), or None."""
    name = find(words)
    return ROOMS[name][3] if name else None
