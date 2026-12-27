"""night.py hear: does the film sound like places in which people speak and things happen? It mixes the film as the print does and measures four things.

  pauses      how far what lies between the lines is under the voices, for every scene. More than 18 dB: everybody hears "dead silence", and the voices sound like a booth
  blows       the loudest half second of every blow against the voices: 6 to 8 dB over them
  voices      a head smaller than a sixth of the picture is a step back: 2.2 dB softer for every halving. Named is who does not follow that
  movements   what one sees and does not hear: steps, a chair, a hand on a table, a sleeve, a thing that is caught or set down. No sound within two pictures of it

What is meant so: "near": true in the row of a line, "loud" in the row of a sound, "meant": {"unheard": "why"} in the shot."""
import re

import numpy as np

from . import sound, soundkit, takes
from .waves import HOP, RATE, energy, lufs

DEAD, LOUD = 18., 4.                                           # dB under the voices: a pause that is lower is dead, one that is higher is no pause
BLOW = 5.5, 9.                                                 # dB over the voices, a little wider than the aim of 6 to 8
OFF = 3.                                                       # dB a voice may lie beside its distance: people speak louder and softer
HAND, BODY = .15, .08                                          # share of the picture's height that a hand or the hips must travel
BESIDE, MANY = 2, 12                                           # pictures between a movement and its sound; lines that are printed
STRIKES = r"hit|punch|blow|kick|slam|bang|thud|crash|smash|impact|explo"

say_db = lambda v: float(-.691 + 10 * np.log10(v + 1e-14))


def half_seconds(e):
    """The loudness of the half second that begins at each step of 10 ms."""
    c = np.r_[0, np.cumsum(np.r_[e, np.zeros(50)])]
    return -.691 + 10 * np.log10(np.maximum(c[50:] - c[:-50], 0) / 50 + 1e-14)


def scenes(film):
    """Shots in one place, one after the other: [[shot, ...]]."""
    out = []
    for s in film.shots:
        root = s.row["place"].split("_")[0]
        if out and out[-1][0].row["place"].split("_")[0] == root:
            out[-1].append(s)
        else:
            out.append([s])
    return out


def pauses(film, d, e, ref):
    """[(OK or LOOK, words)] for every scene."""
    busy, out, h = np.zeros(len(e), bool), [], half_seconds(e)
    for a, b, *_ in d.says:
        busy[max(0, a // HOP - 20):b // HOP + 30] = True
    c = np.r_[0, np.cumsum(np.r_[busy, np.ones(50, bool)])]
    free = c[50:] - c[:-50] == 0                               # half seconds in which nobody speaks
    for part in scenes(film):
        a, b = d.at(part[0].start) // HOP, d.at(part[-1].end) // HOP
        name = f"{part[0].row['place'].split('_')[0]}, shots {part[0].name} to {part[-1].name}" if len(part) > 1 else f"{part[0].row['place'].split('_')[0]}, shot {part[0].name}"
        v = h[a:max(a, b - 50)][free[a:max(a, b - 50)]]
        room = sound.room_of(film, part[0].row["place"])
        if not len(v):
            out.append(("OK", f"{name}: no pause of half a second"))
            continue
        under = ref - float(np.median(v))
        if under > DEAD:
            out.append(("LOOK", f"{name}: the pauses lie {under:.0f} dB under the voices, one hears dead silence. " + ('The room is "none". Is that meant?' if room == "none" else f"The tone is \"{room}\"; aim at 12 to 16")))
        elif under < LOUD:
            out.append(("LOOK", f"{name}: the pauses lie only {under:.0f} dB under the voices: what sounds there is no background any more"))
        else:
            out.append(("OK", f"{name}: the pauses lie {under:.0f} dB under the voices ({room})"))
    return out


def blows(film, d, e, ref):
    h, out = half_seconds(e), []
    known = {id(q) for *_, q in d.hits}
    rows = [(a, s, q, True) for a, _, s, q in d.hits] + [(d.at(s.start + q.get("at", 0)), s, q, False) for s in film.shots for q in s.sounds if id(q) not in known and "hit" not in q and sound.own(film.home, q["sound"]) is not None and re.search(STRIKES, q["sound"].lower())]
    for a, s, q, sure in sorted(rows, key=lambda r: r[0]):
        i = min(len(h) - 1, max(0, a // HOP - 5))
        over = float(h[i:i + 40].max()) - ref
        where = f"shot {s.name}, picture {q.get('at', 0)}: {q['sound']} {q.get('how', '')}".strip() + f" lies {abs(over):.0f} dB {'over' if over >= 0 else 'under'} the voices"
        soft = q.get("loud", 1.) < (1 if sure else .7)        # a recording that nobody calls a blow is asked about, unless it is made clearly softer
        if BLOW[0] <= over <= BLOW[1] or soft and over < BLOW[1]:
            out.append(("OK", where + (f' ("loud": {q["loud"]} asks for less than 6 to 8)' if soft and over < BLOW[0] else "")))
        else:
            out.append(("LOOK", where + ". A blow that matters lies 6 to 8 over them" + ("" if sure else ': "hit": true in its row does that') + (". Take away what sounds in the third of a second before it" if sure and over < BLOW[0] else "")))
    return out


def voices(film, d):
    out = []
    for (a, b, want, s, q), used in zip(d.says, d.far):
        far = sound.halvings(film, s, {**q, "near": False})
        own = 20 * np.log10(max(1e-3, film.voices.get(q["who"], {}).get("loud", 1.)))
        real = lufs(d.e["voice"][a // HOP:max(a // HOP + 1, b // HOP)]) - soundkit.VOICE - own
        asked = -sound.STEP * far
        if abs(real - asked) <= OFF and not (q.get("near") and far > .3):
            continue
        why = '"near": true asks for that' if q.get("near") else f'"loud": {q["loud"]} asks for that' if "loud" in q else "the recording is so loud or so soft beside the others of this voice"
        out.append(("LOOK", f"shot {s.name}, picture {q.get('at', 0)}: {q['who']}, \"{q['says'][:30]}\", lies at {real:+.0f} dB, the size of the head asks for {asked:+.0f}: {why}"))
    if d.says and not out:
        n = sum(f > .05 for f in d.far)
        out.append(("OK", f"{len(d.says)} lines follow the distance of their speakers, {n} of them " + ("is" if n == 1 else "are") + " a step back"))
    return out


# -------------------------------------------------------------------- what one sees and does not hear
def runs(times, points, still):
    """The stretches in which a joint goes on without a rest: [(first, last)], as numbers of the drawings."""
    out, a = [], None
    for i in range(1, len(points)):
        if float(np.hypot(*(points[i] - points[i - 1]))) > still:
            a = i - 1 if a is None else a
        elif a is not None:
            out.append((a, i - 1))
            a = None
    return out + ([(a, len(points) - 1)] if a is not None else [])


def of_person(film, s, row):
    """[(size, first picture, last picture, what)] of somebody who comes from a take. Size: share of the picture's height."""
    t = takes.take(film.home, row["take"])
    told = t["people"].get(row["who"]) or next(iter(t["people"].values()))
    begin, a, z = int(row.get("from", 0)), max(0, int(row.get("enters", 0))), min(s.n, int(row.get("leaves", 10 ** 9)))
    share = s.head_share(row["who"], a, z)
    if not share or share < .06:
        return []
    k, head, out = share / told["head"], told["head"], []      # k: from points of the take to shares of the picture
    lands = [begin + f for f in (t.get("lands") or {}).get(row["who"], ()) if a <= begin + f < z]
    out += [(share, f, f, f"a step of {row['who']}") for f in lands]
    seen = [(begin + r, q) for r, q in zip(told["rows"], told["drawings"]) if a <= begin + r < z]
    if len(seen) < 2:
        return out
    times, places = [f for f, _ in seen], {"left hand": [], "right hand": [], "hips": []}
    for _, q in seen:
        hips = np.array(q["joints"].get("hips middle", (0, 0)), float)
        places["hips"].append(hips)
        for w in ("left", "right"):
            places[f"{w} hand"].append(np.array(q["grip"][w], float))
    found = []
    for name, p in places.items():
        for i, j in runs(times, p, .05 * head):
            if any(times[i] - 6 <= f <= times[j] + 6 for f in lands):      # who walks is heard by the feet
                continue
            way = p[j] - p[i]
            if name == "hips":
                if abs(way[1]) * k > BODY and abs(way[1]) > .5 * head:
                    found.append((abs(way[1]) * k, times[i], times[j], f"{row['who']} {'goes down: a chair, a knee, cloth' if way[1] > 0 else 'gets up: a chair, cloth'}"))
            elif float(np.hypot(*way)) * k > HAND and float(np.hypot(*way)) > .7 * head:
                found.append((float(np.hypot(*way)) * k, times[i], times[j], f"the {name} of {row['who']} " + ("goes up: the sleeve" if way[1] < -abs(way[0]) else "comes down: a table, a leg, cloth" if way[1] > abs(way[0]) else "goes to the side: cloth, or what it takes")))
    found.sort(key=lambda q: ("goes down" not in q[3] and "gets up" not in q[3], -q[0]))
    for q in found:                                            # one body, one movement at a time
        if not any(q[1] <= o[2] and o[1] <= q[2] for o in out):
            out.append(q)
    return out


def of_things(film, s):
    out, before = [], {}
    size = lambda row: s.head_share(row.get("hand"), 0, s.n) or HAND
    for row in s.thing_rows:
        name = row.get("name", row["thing"])
        if "path" in row and len(row["path"]) > 1:
            (f0, x0, y0, *_), (f1, x1, y1, *_) = row["path"][0], row["path"][-1]
            wide = s.look_through(s.row["camera"])[2] * film.h / film.w
            if 0 <= f1 < s.n and np.hypot(x1 - x0, y1 - y0) / wide > HAND:
                out.append((float(np.hypot(x1 - x0, y1 - y0) / wide), int(f1), int(f1), f"{name} arrives: caught, set down or fallen"))
        if name in before and 0 < row.get("from", 0) < s.n:
            out.append((size(row), int(row["from"]), int(row["from"]), f"{name} " + (f"comes into the hand of {row['hand']}" if "hand" in row else "is set down")))
        before[name] = row
    return out


def unheard(film):
    """[(size, shot, picture, what, how often)], the largest first, and how many movements were looked at."""
    sounds = [(s.start + q.get("at", 0), s.start + q.get("at", 0) + q.get("for", 0)) for s in film.shots for q in s.sounds]
    out, many = [], 0
    for s in film.shots:
        s.place = film.place(s.row["place"])
        found = [m for row in s.people_rows if "take" in row for m in of_person(film, s, row)] + of_things(film, s)
        many += len(found)
        if "unheard" in s.row.get("meant", {}):
            continue
        rows = {}
        for size, a, b, what in found:
            if not any(x <= s.start + b + BESIDE and y >= s.start + a - BESIDE for x, y in sounds):
                rows.setdefault(what, []).append((size, a))
        out += [(max(v)[0], s.name, v[0][1], what, len(v)) for what, v in rows.items()]
    return sorted(out, key=lambda q: -q[0]), many


def hear(film):
    """Everything at once. Gives back whether somebody must look."""
    y = sound.mix(film)
    d = sound.last
    e = energy(y, len(y))
    ref = soundkit.VOICE + d.told["raised"] if d.says else film.loudness        # a voice that is near
    seen, many = unheard(film)
    moves = [("LOOK", f"shot {n}, picture {f}: {what}" + (f" ({k} times)" if k > 1 else "") + f", {100 * size:.0f} % of the picture's height, and no sound within {BESIDE} pictures") for size, n, f, what, k in seen[:MANY]]
    if len(seen) > MANY:
        moves.append(("LOOK", f"and {len(seen) - MANY} smaller ones"))
    if not seen:
        moves.append(("OK", f"{many} movements, each has its sound" if many else "no movement large enough to be missed (only people from takes, and things)"))
    bad = 0
    print(f"The voices lie at {ref:.0f} LUFS." if d.says else f"Nobody speaks in this film. It is measured against voices of {ref:.0f} LUFS.")
    for title, rows in ("PAUSES", pauses(film, d, e, ref)), ("BLOWS", blows(film, d, e, ref) or [("OK", "none")]), ("VOICES", voices(film, d) or [("OK", "none")]), ("SEEN, NOT HEARD", moves):
        print(title)
        for word, text in rows:
            bad += word == "LOOK"
            print(f"  {word:4s} {text}")
    for name, f, text in d.said:
        bad += 1
        print(f"  LOOK shot {name}, picture {f}: {text}")
    print(f"{'LOOK' if bad else 'OK'} {bad} questions. This cannot tell: whether it sounds good, whether a noise is the right one. Somebody must listen, or outside.py asks a model that can")
    return int(bool(bad))
