#!/usr/bin/env python3
"""The faces of a whole film, written down once: a vocabulary for each person, and for every shot which face comes on which word. This puts them into the storyboards.

    expressions.py check FILM [2 3.5 ...]     only looks: every face, word mark, picture and row, and what no eye could follow. With numbers only these scenes and shots
    expressions.py put   FILM [2 3.5 ...]     writes "face", "changes", "blinks" and "state" of these rows into FILM/boards. Every other letter of a board stays as it is
    expressions.py line  FILM [2 3.5 ...]     each shot as one line of time: words, faces, blinks
    expressions.py words FILM                 the vocabulary, and in which shots each face is used
    expressions.py lips  FILM [2 3.5 ...]     do the lips lie on the words? Every recorded line, held against the recording itself: shut for m, b and p, open where a word is loudest, still in the pauses.
                                        And every mouth of a face that nobody ever sees, because the person speaks at that moment. Draws nothing

Why not write them into the boards at once: a board is built anew, a line is recorded again, a face turns out too sad in all its forty places. Change it here, run put, done.

FILM/faces/words.json is the vocabulary. A word names what is not at rest. All the rest is at rest, so that a new face never keeps a piece of the old one. Only "look" stays when a word does not name it.
    {"ann": {"words":   {"home": {}, "lazy": {"lids": 0.48, "brow": ["doubt", 0.5], "smile": "corner"}, "horror": {"lids": -0.25, "mouth": ["yell", 0.95]}},
             "rest":    {"smile": -0.38},                     what "at rest" is for this drawing, if it is not 0
             "numbers": {"straight": -0.38, "corner": -0.14}, names that may stand in place of a number
             "speaks":  [0.8, 0],                             while the person speaks, a "smile" below 0 becomes 0.8 * smile + 0
             "pulls":   [0.13, 0.05],                         one raised brow (doubt) pulls this mouth crooked and its far corner down: a "smile" below 0 rises by 0.13 for a doubt of 1, by 0.05 while the person speaks
             "opens":   {"up": 0.16, "one brow": 0.1}}}       this eye opens with a look upwards and under one raised brow: the lids come down by as much. Lids below 0, a fright, stay wide
  Only "words" is needed. The others take back what a drawing does by itself. Measure them on a sheet of faces, with shut mouths AND with open ones, straight and with one raised brow: is an eye larger than it shall be?
  A shut mouth is neutral when its corners are level with its middle. An open one is neutral when they lie a third to a half of the way down the opening. Level with the upper lip they make a smile of every word.

FILM/faces/*.json, with any other name, are lists of rows, one for each person in each shot:
    {"shot": "2.5", "who": "ann", "face": F, "changes": [[WHEN, F], ...], "blinks": [WHEN, ...], "state": {...}, "note": "why"}
    shot     scene.shot: the number with which the name of the board begins, and the shot in it, from 1
    lower    0.13, or [[0, 0.13], [WHEN, 0]]: a mouth is seldom drawn the same from both sides. Here every "smile" below 0 lies lower by this, so that straight is straight from this side, too
    row      only if a person has several rows in one shot: which entry of its "people", from 0. If only the set-up has the person, the shot gets a row that completes it
    F        "lazy", or ["lazy", {"look": [1, 0]}] with what is different here, or {"brow": "rest"}: what is not named stays. The words are those of night/face.py; own states of a drawing may stand beside them
    WHEN     a picture of the shot, or a word: "line-7:first-4", four pictures before the word begins (all marks: boardtime.py help). A brow and a lid move about four pictures before their word
    blinks   the machine draws every second picture, so they begin on even ones. [] is none. Without this field the machine blinks by itself
  What a row names takes the place of the whole field in the board. The boards as they were lie afterwards in FILM/faces/replaced/.

The first word of the answer: OK. LOOK: somebody should look at the places named (ends with 1). CANNOT RUN: nothing was written (ends with 2)."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import json, os, re, sys, time
from pathlib import Path

from board import Wrong, load
from boardtime import MARK, Voice, begins
from night.face import CHANGES, numbers

FACE = {*CHANGES, "listen"}
OWN = ("face", "state", "changes", "blinks")                   # what this program writes
SHORT, NEAR, LONG = 5, 18, 130                                 # pictures: a face that lives less is hardly seen, blinks that are closer flutter, eyes that stay open longer stare
PAUSE = 10                                                     # pictures: in a pause as long as this the mouth is really shut, and its corners are those of a shut mouth


# ------------------------------------------------------------------ the vocabulary
class Words:
    def __init__(self, home):
        f = Path(home) / "faces" / "words.json"
        self.all = load(f) if f.is_file() else {}
        for who, q in self.all.items():
            bad = set(q) - {"words", "rest", "numbers", "speaks", "pulls", "opens", "note"}
            if bad: raise Wrong(f"faces/words.json, {who}: unknown {', '.join(sorted(bad))}. There are words, rest, numbers, speaks, pulls, opens")

    def of(self, who, what, usual): return self.all.get(who, {}).get(what, usual)

    def face(self, who, f):
        """A word, a word with something different, or a dictionary: as the machine wants it."""
        name, more = (f, {}) if isinstance(f, str) else (f[0], f[1] if len(f) > 1 else {}) if isinstance(f, list) and f else (None, f)
        known = self.of(who, "words", {})
        if name is not None and name not in known: raise Wrong(f"no face of {who} is called {name!r}. faces/words.json has: {', '.join(known) or 'none'}")
        if not isinstance(more, dict): raise Wrong(f"{f!r} is no face")
        rest = {k: v for k, v in CHANGES.items() if k != "look"} if name else {}
        out = {**rest, **(self.of(who, "rest", {}) if name else {}), **known.get(name, {}), **more}
        for k, v in out.items():
            if isinstance(v, str) and k in ("smile", "lids", "squint", "turn", "nod"):
                if v not in self.of(who, "numbers", {}): raise Wrong(f"{k}: {v!r} is no number, and faces/words.json has none of this name for {who}")
                out[k] = self.of(who, "numbers", {})[v]
        try: numbers({k: v for k, v in out.items() if k in FACE})                  # refuses what no face knows
        except (ValueError, TypeError, KeyError) as e:
            if "listen" not in out: raise Wrong(str(e)) from None
        return out


def speaks(b, s, who, voice):
    """The pictures of this shot on which somebody speaks, two more on each side. A long pause inside a line is no speaking."""
    out = []
    for q in b.get("lines", ()):
        if q.get("who") != who: continue
        parts = []
        for _, a, z in voice.said.get(Voice.name(q)) or [("", 0, (q["stop"] - q["first"]) / voice.fps)]:
            a, z = q["first"] + round(voice.fps * a), q["first"] + round(voice.fps * z)
            if parts and a - parts[-1][1] < PAUSE: parts[-1][1] = z
            else: parts.append([a, z])
        out += [(max(0, a - s["first"] - 2), z - s["first"] + 2) for a, z in parts if z >= s["first"] and a < s["stop"]]
    return out


def settle(face, changes, talk, n, speaks, pulls, opens, lower=()):
    """The same face, without what this drawing does by itself: a mouth that is crooked from one side, its corners while it speaks, the pull of one raised brow, eyes that open with a look upwards.
    The corners change two pictures before a line and go back two pictures after it."""
    base = {"smile": 0., "lids": 0., "look": (0, 0), "brow": "rest"}
    def now(t):
        name, k = base["brow"] if isinstance(base["brow"], (list, tuple)) else (base["brow"], 1.)
        k *= name == "doubt"; talking = any(a <= t < z for a, z in talk); smile, lids = base["smile"], base["lids"]
        if smile < 0:
            smile -= next((v for a, v in reversed(lower) if a <= t), 0.)
            smile = min(0., (smile * speaks[0] + speaks[1] if talking and speaks else smile) + pulls[talking] * min(k, 1.4))
        if 0 <= lids < .9 and opens:
            up = opens.get("up", 0.) * max(0., -base["look"][1]); lids = (max(lids, opens.get("one brow", 0.) * k) + up) / (1 + up)
        return {"smile": round(smile, 3), "lids": round(lids, 3)}
    base.update({k: v for k, v in face.items() if k in base}); last = now(0); first, told, out = {**face, **last}, dict((t, f) for t, f in changes), []
    for t in sorted({*told, *(t for q in talk for t in q if 0 < t < n), *(t for t, _ in lower if 0 < t < n)}):
        f = dict(told.get(t, {})); base.update({k: v for k, v in f.items() if k in base}); v = now(t)
        f.update({k: v[k] for k in v if k in f or v[k] != last[k]}); last = v
        if f: out.append([t, f])
    return first, out


# ------------------------------------------------------------------ the text of a board: only what is new changes
JSON = json.JSONDecoder()
one = lambda x: json.dumps(x, ensure_ascii=False)


def _skip(text, i):
    while text[i] in " \t\r\n,:": i += 1
    return i


def fields(text, i):
    """Where the values of the dictionary or list lie that begins at i: {key: (first, stop)}, and where it is closed."""
    out, k, closes, i = {}, 0, {"{": "}", "[": "]"}[text[i]], i + 1
    while True:
        i = _skip(text, i)
        if text[i] == closes: return out, i
        if closes == "}": key, i = JSON.raw_decode(text, i); i = _skip(text, i)
        else: key, k = k, k + 1
        _, stop = JSON.raw_decode(text, i)
        out[key], i = (i, stop), stop


def lay(v):
    """One value on one line; a long list in lines of some entries each."""
    if not isinstance(v, list) or len(one(v)) < 200: return one(v)
    lines = [""]
    for t in map(one, v):
        if lines[-1] and len(lines[-1]) + len(t) > 190: lines.append("")
        lines[-1] += (", " if lines[-1] else "") + t
    return "[" + (",\n" + " " * 9).join(lines) + "]"


def _shot(text, i):
    top, _ = fields(text, _skip(text, 0)); shots, _ = fields(text, top["shots"][0])
    return fields(text, shots[i][0])


def with_row(text, i, row):
    """A new row at the end of the people of shot i."""
    had, end = _shot(text, i)
    if "people" not in had: return text[:end].rstrip() + f',\n   "people": [{one(row)}]' + text[end:]
    rows, end = fields(text, had["people"][0])
    return text[:end].rstrip() + (", " if rows else "") + one(row) + text[end:]


def with_fields(text, i, row, new):
    """The same text, with these fields of one row of people in shot i."""
    for k, v in new.items():
        people, _ = fields(text, _shot(text, i)[0]["people"][0])
        had, end = fields(text, people[row][0])
        text = text[:had[k][0]] + lay(v) + text[had[k][1]:] if k in had else text[:end].rstrip() + f', "{k}": {lay(v)}' + text[end:]
    return text


# ------------------------------------------------------------------ one board, one row
class Board:
    def __init__(self, home, scene, voice):
        found = [f for f in sorted((Path(home) / "boards").glob("*.json")) if f.stem == scene or f.stem.startswith(scene + "-")]
        if len(found) != 1: raise Wrong(f"scene {scene}: there are {len(found)} boards in {Path(home) / 'boards'} whose name begins with {scene}-")
        self.path, self.voice = found[0], voice
        self.text = self.path.read_text(encoding="utf-8"); self.b, self.new = load(self.path), self.text
        self.first = begins(self.b)

    def when(self, s, w):
        """A picture of the shot, from a number or a word mark. A line that is played in another version (line-7-phone.wav) is found as line-7, too."""
        if not isinstance(w, str) or w == "hears": return w
        m = MARK.fullmatch(w.strip())
        if not m: raise Wrong(f"{w!r} is neither a picture nor a word mark such as line-7:you-4")
        key = m[1]; near = [k for k in self.first if k.startswith(key + "-")]
        if key not in self.first and len(near) == 1: w = near[0] + w.strip()[len(key):]
        return self.voice.at(w, self.first) - s["first"]

    def row(self, s, who, told):
        """Which entry of people is meant. None: only the set-up has this person."""
        mine = [i for i, p in enumerate(s.get("people", ())) if p["who"] == who]
        if isinstance(told, int):
            if told not in mine: raise Wrong(f"entry {told} of its people is not {who}" + (f". {who} is {', '.join(map(str, mine))}" if mine else ""))
            return told
        if len(mine) > 1: raise Wrong(f'{who} has {len(mine)} rows in this shot, the entries {", ".join(map(str, mine))} of its people: say which one with "row"')
        if mine: return mine[0]
        if any(p["who"] == who for p in self.b["setups"][s["setup"]].get("people", ())): return None
        raise Wrong(f"nobody called {who} is in this shot")


def ready(q, B, s, words, voice):
    """What a row means for the board: the new fields, and what somebody should look at."""
    bad = set(q) - {"shot", "who", "row", "lower", "note", *OWN}
    if bad: raise Wrong(f"unknown: {', '.join(sorted(bad))}. A row has shot, who, row, lower, {', '.join(OWN)}, note")
    who, n, new, look = q["who"], s["stop"] - s["first"], {}, []
    if "face" in q: new["face"] = words.face(who, q["face"])
    if "state" in q: new["state"] = q["state"]
    if "changes" in q:
        ch = sorted(([B.when(s, w), words.face(who, f)] for w, f in q["changes"]), key=lambda c: -1 if c[0] == "hears" else c[0])
        t = [c[0] for c in ch if c[0] != "hears"]
        for a in t:
            if not 0 <= a < n: raise Wrong(f"picture {a} does not lie in this shot, which has 0 to {n - 1}")
        for (a, f), z in zip([c for c in ch if c[0] != "hears"], t[1:]):
            if z - a < 2: look.append(f"changes on {a} and {z}: a face is drawn on every second picture, only one of them is seen")
            elif z - a < SHORT and "brow" in f and "mouth" in f: look.append(f"the face of {a} lives only {z - a} pictures")      # a whole new face. Eyes may jump, and a corner of the mouth may follow the other
        own = [words.of(who, k, None) for k in ("speaks", "pulls", "opens")]
        lower = q.get("lower", 0); lower = sorted([B.when(s, w), v] for w, v in lower) if isinstance(lower, list) else [[0, lower]] if lower else []
        if (any(own) or lower) and len(t) == len(ch) and {"smile", "lids"} <= set(new.get("face", {})):
            new["face"], ch = settle(new["face"], ch, speaks(B.b, s, who, voice), n, own[0], own[1] or (0., 0.), own[2], lower)
        new["changes"] = ch
    if isinstance(q.get("blinks"), list):
        z = new["blinks"] = sorted(int(B.when(s, w)) // 2 * 2 for w in q["blinks"]); gaps = [b - a for a, b in zip(z, z[1:])]
        for a in z:
            if not 0 <= a < n - 4: raise Wrong(f"the blink on {a} does not fit into the shot, which has 0 to {n - 1}")
        if len(set(gaps)) < len(gaps): look.append(f"two blinks at the same distance: {', '.join(map(str, z))}")
        look += [f"blinks on {a} and {b} are close" for a, b in zip(z, z[1:]) if b - a < NEAR]
        look += [f"no blink between {a} and {b}" for a, b in stares(new.get("face", {}), new.get("changes", ()), z, n)]
    elif "blinks" in q: new["blinks"] = q["blinks"]
    return new, look


def stares(face, changes, blinks, n):
    """From where to where eyes stay open for too long. Eyes that are shut for a while (lids 1) are no stare."""
    lids = [(0, face.get("lids", 0)), *((t, f["lids"]) for t, f in changes if t != "hears" and "lids" in f), (n, 1.)]
    shut = sorted([(a, a + 4) for a in blinks] + [(a, z) for (a, v), (z, _) in zip(lids, lids[1:]) if v >= .9] + [(n, n)])
    out, since = [], 0
    for a, z in shut:
        if a - since > LONG: out.append((since, a))
        since = max(since, z)
    return out


def rows(home, only=()):
    """Every row of FILM/faces, with the file it comes from."""
    folder = Path(home) / "faces"
    files = [f for f in sorted(folder.glob("*.json")) if f.name != "words.json"]
    if not files: raise Wrong(f"there are no rows in {folder}. The help of this program shows how they look")
    for f in files:
        for q in load(f):
            if not isinstance(q, dict) or not {"shot", "who"} <= set(q): raise Wrong(f"{f.name}: a row needs shot and who: {str(q)[:80]}")
            if not only or str(q["shot"]) in only or str(q["shot"]).rpartition(".")[0] in only: yield f, q


def go(home, only, write):
    voice, words, boards, told, look, wrong, count = Voice(home), Words(home), {}, [], [], [], 0
    for file, q in rows(home, only):
        name = f"{q['shot']} {q['who']}"
        try:
            scene, _, shot = str(q["shot"]).rpartition(".")
            if scene not in boards: boards[scene] = Board(home, scene, voice)
            B = boards[scene]
            if not shot.isdigit() or not 0 < int(shot) <= len(B.b["shots"]): raise Wrong(f"{B.path.name} has the shots 1 to {len(B.b['shots'])}")
            i = int(shot) - 1; s = B.b["shots"][i]
            row = B.row(s, q["who"], q.get("row")); new, places = ready(q, B, s, words, voice); count += 1
            look += [f"{name}: {x}" for x in places]
            if row is None:
                B.new = with_row(B.new, i, {"who": q["who"]}); s.setdefault("people", []).append({"who": q["who"]}); row = len(s["people"]) - 1
            p = s["people"][row]; new = {k: v for k, v in new.items() if p.get(k) != v}
            own = lambda ch: {k for c in ch for k in c[1] if k not in FACE}
            if "changes" in new and (lost := own(p.get("changes", ())) - own(new["changes"])): look.append(f"{name}: the board changed {', '.join(sorted(lost))} here, the new row does not")
            if new:
                size = lambda k, v: f"{len(p[k])} -> {len(v)}" if isinstance(v, list) and isinstance(p.get(k), list) else "new" if k not in p else "another"
                told.append(f"  {name}: " + ", ".join(f"{k} {size(k, v)}" for k, v in new.items()))
                p.update(new); B.new = with_fields(B.new, i, row, new)
        except Wrong as e: wrong.append(f"  {file.name}, {name}: {e}")
    if wrong: raise Wrong("nothing was written, for these rows are wrong:\n" + "\n".join(wrong))
    changed = [B for B in boards.values() if B.new != B.text]
    if write and changed:
        for B in changed:
            if json.loads(B.new) != B.b: raise Wrong(f"nothing was written: the new {B.path.name} reads back differently")
            if B.path.read_text(encoding="utf-8") != B.text: raise Wrong(f"nothing was written: somebody has changed {B.path.name} in this moment. Run it again")
        keep = Path(home) / "faces" / "replaced" / time.strftime("%m%d-%H%M%S"); keep.mkdir(parents=True, exist_ok=True)
        for B in changed:
            (keep / B.path.name).write_text(B.text, encoding="utf-8")
            new = B.path.with_name(f".{B.path.name}.new"); new.write_text(B.new, encoding="utf-8"); os.replace(new, B.path)
        told.append(f"  the boards as they were: {keep}")
    print("\n".join(told + ["  LOOK  " + x for x in look] + ["LOOK" if look else "OK"]) + f"  {count} rows, " + (f"{len(changed)} boards " + ("written" if write else "would change") if changed else "nothing to change"))
    return int(bool(look))


def line(home, only):
    voice, words, boards = Voice(home), Words(home), {}
    for _, q in rows(home, only):
        scene, _, shot = str(q["shot"]).rpartition(".")
        if scene not in boards: boards[scene] = Board(home, scene, voice)
        B = boards[scene]; s = B.b["shots"][int(shot) - 1]; n = s["stop"] - s["first"]
        called = lambda f: f if isinstance(f, str) else " ".join([f[0], *f[1]]) if isinstance(f, list) and len(f) > 1 else f[0] if isinstance(f, list) else " ".join(f)
        ev = [(0, 1, f"[{called(q['face'])}]")] if "face" in q else []
        ev += [(B.when(s, w), 1, f"[{called(f)}]") for w, f in q.get("changes", ()) if w != "hears"] + [(int(B.when(s, w)) // 2 * 2, 2, "*blink*") for w in (q.get("blinks") if isinstance(q.get("blinks"), list) else ())]
        for x in B.b.get("lines", ()):
            ev += [(t, 0, w) for w, a, _ in voice.said.get(Voice.name(x), ()) if 0 <= (t := x["first"] - s["first"] + round(voice.fps * a)) < n]
        print(f"{q['shot']} {q['who']}, {n} pictures: " + "  ".join(f"{t} {x}" for t, _, x in sorted(ev)))
    return 0


def lips(home, only):
    """What the film machine will do with the mouths in each shot, and what is heard at the same time."""
    from types import SimpleNamespace
    import numpy as np
    from night import acting, sound
    voice = Voice(home); film = SimpleNamespace(home=Path(home), fps=voice.fps, voices={})
    look, shut, loudest, still, heard = [], [], [], [], {}
    for f in sorted((Path(home) / "boards").glob("*.json")):
        b, scene = load(f), f.stem.partition("-")[0]
        for i, s in enumerate(b["shots"], 1):
            if only and not {scene, f"{scene}.{i}"} & set(only): continue
            n, talk = s["stop"] - s["first"], {}
            for q in b.get("lines", ()):
                first, name = q["first"] - s["first"], Voice.name(q)
                if not q.get("file") or first >= n or q["stop"] <= s["first"]: continue
                if name not in heard:
                    (v, real), said = sound.of_line(film, {**q, "says": q["text"]}), sound.words_of(film, q); heard[name] = sound.loudness(v, film.fps), said if real else None
                    if not real or not said: look.append(f"{name}: " + ("there is no recording" if not real else "nobody has measured its words, so its letters are spread over the line (recordings.py does it)"))
                e, said = heard[name]; said = [(w, a + first, z + first) for w, a, z in said or ()]
                m = acting.mouths(q["text"], sound.stretches(e, first), lambda t: float(e[int(min(max(t - first, 0), len(e) - 1))]), n, words=said or None)
                talk.setdefault(q["who"], set()).update(m); at = lambda t: m.get(int(t) // 2 * 2, ("rest", 1.))[0]; seals = [t for t in m if m[t][0] == "seal"]
                for j, (word, a, z) in enumerate(said):
                    if 1 <= a < n - 2:
                        if re.match("[mbp](?!h)", word.lower().strip("\"'")):
                            shut.append(min((abs(t + 1 - a) for t in seals), default=99))
                            if shut[-1] > 2: look.append(f"{scene}.{i} {name}: {word!r} begins on picture {a:.0f}, and no lips are shut there")
                        k = int(a) - first; t = first + k + int(np.argmax(e[k:max(int(z) - first, k + 1)])) if k < len(e) else int(a)
                        loudest.append(any(at(x) not in ("seal", "rest", "fv", "teeth", "tongue") for x in (t - 1, t, t + 1)))
                    until = said[j + 1][1] if j + 1 < len(said) else z + 12
                    gap = [at(t) in ("rest", "seal") for t in range(int(np.ceil(z)) + 1, int(until) - 2) if t % 2 == 0 and 0 <= t < n]; still += gap
                    if not all(gap): look.append(f"{scene}.{i} {name}: the mouth moves in the pause at picture {z:.0f}")
            for p in s.get("people", ()):
                told = [(t, c["mouth"]) for t, c in [(0, p.get("face", {})), *(c for c in p.get("changes", ()) if c[0] != "hears")] if "mouth" in c]
                for (t, mouth), (z, _) in zip(told, [*told[1:], (n, 0)]):
                    drawn = range(int(t + 1) // 2 * 2, int(z), 2)
                    if mouth != "rest" and drawn and set(drawn) <= talk.get(p["who"], set()):
                        look.append(f"{scene}.{i} {p['who']}: nobody sees the mouth {one(mouth)} of picture {t}, the lips of the line have these drawings")
    print("\n".join(["  LOOK  " + x for x in look] + ["LOOK" if look else "OK"]) + f"  {len(heard)} lines. Shut for m, b, p: {sum(x <= 2 for x in shut)} of {len(shut)}. Open where a word is loudest: {sum(loudest)} of {len(loudest)}"
          f" (nine of ten is usual, some words are loudest on an s or ch). Still in the pauses: {sum(still)} of {len(still)} drawings")
    return int(bool(look))


def show_words(home):
    words, used = Words(home), {}
    try: every = list(rows(home))
    except Wrong: every = []
    for _, q in every:
        for f in [q.get("face"), *(c[1] for c in q.get("changes", ()))]:
            name = f if isinstance(f, str) else f[0] if isinstance(f, list) else None
            if name and q["shot"] not in used.setdefault((q["who"], name), []): used[q["who"], name].append(q["shot"])
    for who, q in words.all.items():
        print(who)
        for name in q.get("words", {}):
            f = words.face(who, name); at = used.get((who, name), [])
            print(f"  {name:12} " + (", ".join(f"{k} {one(v)}" for k, v in f.items() if v != CHANGES.get(k)) or "at rest") + "   " + (", ".join(at) if at else "not used"))
    return 0


def main(a):
    if len(a) < 2 or a[0] not in ("check", "put", "line", "words", "lips"): print(__doc__); return 0 if a and a[0] in ("help", "-h", "--help") else 2
    home, only = Path(a[1]), a[2:]
    if a[0] == "words": return show_words(home)
    if a[0] == "lips": return lips(home, only)
    return line(home, only) if a[0] == "line" else go(home, only, a[0] == "put")


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except Wrong as e: print(f"CANNOT RUN  {e}"); sys.exit(2)
