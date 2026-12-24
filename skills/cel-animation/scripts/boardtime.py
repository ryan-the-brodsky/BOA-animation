#!/usr/bin/env python3
"""The storyboard is finished, and then the recordings come: a line is longer, a shot goes, a hand has to fall on a word. This moves everything at once, and tells those who draw.

    boardtime.py words FILE or FILM             every line, and the picture of the shot on which each of its words begins. Says what does not fit the recording
    boardtime.py fit FILE                       gives every line the length of its recording
    boardtime.py gap FILE AT N                  room for N pictures before picture AT. AT is a cut: a hole for a new shot. AT inside a shot: this shot gets longer
    boardtime.py drop FILE SHOT                 takes a shot out (1 = the first one) with all that happens in it; what stands behind it moves forward
    boardtime.py stretch FILE OLD:NEW ...       moves every picture along these pairs, evenly between them. A line keeps its length
    boardtime.py resolve SOURCE.json FILE       a storyboard with word marks (below) becomes one with numbers
    boardtime.py moves FILM ROWS.json OUT.md    the list of movements for the people who draw: shot, start, length and word times come from the boards (see moves)
  gap, drop, stretch, fit: --out OTHER.json writes somewhere else. Try it there, then board.py check. Without it the file itself is changed.

It moves shots, beats, lines, noises, music and its hits, states, camera, what lives ("alive"), and in the shots the rows of people, things and effects, which count from the
start of their shot. Numbers in the set-ups count from every shot that uses them: they stay, and it says so.

WORD MARKS. A film with recorded voices has FILM/sounds/.../words.json: {"line-7": [["Hello", 0.06, 0.41], ["you.", 0.44, 0.80]]}, seconds inside the file line-7.wav.
Then a mark can stand wherever a board wants a picture: "line-7:you" the word begins, "line-7:you!" it ends, "line-7:you#2" the second time, "line-7:you+3" three pictures later.
Keep the board with the marks as the source. When a line is recorded again, resolve it again, and every gesture falls on its word as before.

In a program: from boardtime import stretch, gap, drop, Voice, uses. They change the board (a dict) and give it back."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go(must=False)
import json, math, re, sys, wave
from pathlib import Path

from board import Wrong, load

MARK = re.compile(r"([\w-]+):([^#!+{}:]+?)(?:#(\d+))?(!)?([+-]\d+)?")
WHEN, ROWS = ("from", "until", "enters", "leaves"), ("then", "changes", "held", "path", "at")    # fields of a row that are one picture, or a list that begins with one. "at": only the movement of a place, [[54, 0], [58, 1]]; a spot [x, y] stays
KINDS = ("people", "things", "effects")


# ------------------------------------------------------------------ moving
def _moved(b, m, stop):
    """m: picture of the scene -> new picture. stop: the same for the end of a shot."""
    is_n = lambda n: isinstance(n, (int, float)) and not isinstance(n, bool)
    many = lambda v: [m(t) if is_n(t) else t for t in v] if isinstance(v, list) else m(v) if is_n(v) else v
    for s in b["shots"]:
        a, new = s["first"], m(s["first"])
        inner = lambda n: n if not is_n(n) or n < 0 or abs(n) >= 9999 else m(a + n) - new         # began before the cut, or holds for the whole shot: stays
        s["stop"], s["first"] = stop(s), new
        if "move" in s: s["move"] = many(s["move"])
        if "alive" in s: s["alive"] = [[m(t), *x] for t, *x in s["alive"]]
        if isinstance(s.get("camera"), dict): s["camera"] = {k: m(v) if k in ("first", "stop") else v for k, v in s["camera"].items()}
        for q in (q for kind in KINDS for q in s.get(kind, ())):
            for k in WHEN:
                if k in q: q[k] = inner(q[k])
            for k in ROWS:
                if isinstance(q.get(k), list): q[k] = [[inner(r[0]), *r[1:]] if isinstance(r, list) and r else r for r in q[k]]
            if isinstance(q.get("blinks"), list): q["blinks"] = [inner(n) for n in q["blinks"]]
        if isinstance(s.get("clip"), dict):                    # the real film on a drawn screen: "start", "until" and "jump-2.mp4@60" are pictures of the shot
            cue = lambda t: re.sub(r"@(\d+)(?=\+|$)", lambda r: f"@{inner(int(r[1]))}", t) if isinstance(t, str) else t
            s["clip"] = {k: inner(v) if k in ("start", "until") else [cue(t) for t in v] if k == "clip" and isinstance(v, list) else cue(v) if k == "clip" else v for k, v in s["clip"].items()}
    for q in b.get("beats", ()): q["first"] = m(q["first"])
    for q in b.get("lines", ()): n = q["stop"] - q["first"]; q["first"] = m(q["first"]); q["stop"] = q["first"] + n
    for q in b.get("sounds", ()): q["at"] = many(q["at"])
    for q in b.get("states", {}).get("changes", ()): q["at"] = m(q["at"])
    for q in b.get("music", ()):
        q["from"], q["to"] = m(q["from"]), m(q["to"])
        if "hits" in q: q["hits"] = [[*many(h[:1]), *h[1:]] if isinstance(h, list) else many(h) for h in q["hits"]]       # "touch of jump-2" finds its picture by itself
    return b


def stretch(b, pairs):
    """pairs: [(old, new), ...]. Between two of them evenly; before the first and behind the last everything moves as they do."""
    pairs = sorted((int(a), int(z)) for a, z in pairs)
    if not pairs or any(q[1] < p[1] or q[0] == p[0] for p, q in zip(pairs, pairs[1:])): raise Wrong("stretch wants pairs OLD:NEW that go forward, for example 0:0 168:150 640:622")
    def m(t):
        if t <= pairs[0][0]: return t + pairs[0][1] - pairs[0][0]
        for (a, x), (z, y) in zip(pairs, pairs[1:]):
            if t <= z: return round(x + (t - a) * (y - x) / (z - a))
        return t + pairs[-1][1] - pairs[-1][0]
    return _moved(b, m, lambda s: m(s["stop"]))


def gap(b, at, n):
    m = lambda t: t + n if t >= at else t
    b = _moved(b, m, lambda s: s["stop"] + n if s["stop"] > at else s["stop"])
    return b


def drop(b, number):
    """Shot number 1, 2, 3 ... goes, with the lines, noises, beats and states that begin in it."""
    if not 1 <= number <= len(b["shots"]): raise Wrong(f"there is no shot {number}, the scene has {len(b['shots'])}")
    s = b["shots"].pop(number - 1); a, z = s["first"], s["stop"]; within = lambda t: isinstance(t, (int, float)) and a <= t < z
    for k in ("lines", "beats"):
        if k in b: b[k] = [q for q in b[k] if not within(q["first"])]
    for q in b.get("sounds", ()):
        if isinstance(q["at"], list): q["at"] = [t for t in q["at"] if not within(t)]
    if "sounds" in b: b["sounds"] = [q for q in b["sounds"] if not within(q["at"]) and q["at"] != []]
    if "changes" in b.get("states", {}): b["states"]["changes"] = [q for q in b["states"]["changes"] if not within(q["at"])]
    for q in b.get("music", ()):
        if "hits" in q: q["hits"] = [h for h in q["hits"] if not within(h[0] if isinstance(h, list) else h)]
        q["from"], q["to"] = z if within(q["from"]) else q["from"], a if a < q["to"] < z else q["to"]
    if "music" in b: b["music"] = [q for q in b["music"] if q["to"] > q["from"]]
    if not any(q["setup"] == s["setup"] for q in b["shots"]): b["setups"].pop(s["setup"], None)
    return gap(b, z, a - z)


# ------------------------------------------------------------------ the voice
class Voice:
    """The recordings of a film: how long a line is, and on which picture its words lie. A line is known by the name of its file."""

    def __init__(self, home, fps=24):
        self.home, self.fps, self.said = Path(home), fps, {}
        for f in sorted((self.home / "sounds").rglob("words.json")):
            for k, v in load(f).items():
                if isinstance(v, list): self.said.setdefault(k, v)

    @staticmethod
    def name(line): return Path(line.get("file") or "").stem

    def long(self, line):
        """Pictures of the recording, or None if there is no wav."""
        f = self.home / "sounds" / (line.get("file") or "-")
        if not f.is_file() or f.suffix.lower() != ".wav": return None
        with wave.open(str(f)) as w: return math.ceil(w.getnframes() / w.getframerate() * self.fps - 1e-6)

    def word(self, key, word, nth=1, end=False):
        plain = lambda w: re.sub(r"[^\w']", "", str(w).lower())
        if key not in self.said: raise Wrong(f"no words.json under {self.home / 'sounds'} knows the line {key}")
        hits = [q for q in self.said[key] if plain(q[0]) == plain(word)]
        if len(hits) < nth: raise Wrong(f"{key}: no word {word!r}" + (f" number {nth}" if nth > 1 else "") + ". It says: " + " ".join(str(q[0]) for q in self.said[key]))
        return round(hits[nth - 1][2 if end else 1] * self.fps)

    def at(self, mark, first):
        """The picture of the scene for a mark. first: {line: the picture on which it begins}"""
        m = MARK.fullmatch(mark.strip())
        if not m: raise Wrong(f"{mark!r} is no word mark. For example line-7:you, line-7:you!, line-7:you#2, line-7:you+3")
        key, word, nth, end, more = m.groups()
        if key not in first: raise Wrong(f"{mark}: the storyboard has no line {key}")
        return first[key] + self.word(key, word, int(nth or 1), bool(end)) + int(more or 0)


def begins(b): return {Voice.name(q): q["first"] for q in b.get("lines", ()) if q.get("file") and isinstance(q["first"], int)}


def fit(b, voice):
    """Every line gets the length of its recording. Gives back what somebody has to look at."""
    told = []
    for q in b.get("lines", ()):
        n = voice.long(q)
        if n is None: told.append(f"no recording: {q.get('file') or q['text'][:40]}"); continue
        if n != q["stop"] - q["first"]: told.append(f"{voice.name(q)}: {q['stop'] - q['first']} pictures become {n}"); q["stop"] = q["first"] + n
    rows = sorted(b.get("lines", ()), key=lambda q: q["first"])
    told += [f"{voice.name(p)} ends on {p['stop']}, but {voice.name(q)} begins on {q['first']}" for p, q in zip(rows, rows[1:]) if p["stop"] > q["first"]]
    last = b["shots"][-1]["stop"]
    return told + [f"{voice.name(q)} ends on {q['stop']}, the scene on {last}" for q in rows if q["stop"] > last]


def resolve(b, voice):
    """Marks become numbers: pictures of the scene in the scene, pictures of the shot in the rows of a shot. The beginning of a line itself is always a number."""
    for q in b.get("lines", ()):
        if not isinstance(q["first"], int): raise Wrong(f"a line needs a number for its first picture: {q.get('text', '')[:40]}")
    first = begins(b)
    def put(v, off=0): return voice.at(v, first) - off if isinstance(v, str) and MARK.fullmatch(v.strip()) and v.split(":")[0] in first else v
    many = lambda v, off=0: [put(t, off) for t in v] if isinstance(v, list) else put(v, off)
    pair = lambda r, off=0: [put(r[0], off), *r[1:]] if isinstance(r, list) and r else put(r, off)
    for s in b["shots"]:
        s["first"], s["stop"] = put(s["first"]), put(s["stop"]); a = s["first"]
        for k in ("move",):
            if k in s: s[k] = many(s[k])
        if "alive" in s: s["alive"] = [pair(r) for r in s["alive"]]
        if isinstance(s.get("camera"), dict): s["camera"] = {k: put(v) if k in ("first", "stop") else v for k, v in s["camera"].items()}
        for q in (q for kind in KINDS for q in s.get(kind, ())):
            for k in WHEN:
                if k in q: q[k] = put(q[k], a)
            for k in ROWS:
                if isinstance(q.get(k), list): q[k] = [pair(r, a) for r in q[k]]
    for q in b.get("beats", ()): q["first"] = put(q["first"])
    for q in b.get("sounds", ()): q["at"] = many(q["at"])
    for q in b.get("states", {}).get("changes", ()): q["at"] = put(q["at"])
    for q in b.get("music", ()):
        q["from"], q["to"] = put(q["from"]), put(q["to"])
        if "hits" in q: q["hits"] = [pair(h) for h in q["hits"]]
    return b


# ------------------------------------------------------------------ the list for those who draw
def uses(b):
    """Where a board shows a take: {name: {"who", "at": its first picture in the scene, "seen": [(shot, first picture of the shot, start in the shot, end in the shot), ...]}}"""
    out = {}
    for i, s in enumerate(b["shots"], 1):
        u = b["setups"][s["setup"]]; base = {q["who"]: q for q in u.get("people", ())}; own = {}
        for q in s.get("people", ()): own.setdefault(q["who"], []).append(q)
        for who in dict.fromkeys([*base, *own]):
            for q in [{**base.get(who, {}), **o} for o in own.get(who, [{}])]:
                if q.get("out") or not q.get("take"): continue
                row = [[q.get("from", 0), q["take"]], *([a, t] for a, t, *_ in sorted(q.get("then", ()), key=lambda r: r[0]))]
                for k, (a, take) in enumerate(row):
                    if abs(a) >= 9999: continue
                    end = min(row[k + 1][0] if k + 1 < len(row) else 9999, q.get("leaves", 9999), s["stop"] - s["first"])
                    out.setdefault(take, {"who": who, "at": s["first"] + a, "seen": []})["seen"].append((i, s["first"], a, end))
    return out


def moves(home, rows, scenes=None):
    """The text of the list, and what does not fit. rows: [{"name", "kind", "looks", "poses", "hands", "read", "hits", "drawings"}, ...], what a person writes: what the movement
    is, never when. The rest comes from the boards. Marks in these texts, pictures of the TAKE:
        {12}  {12-30}      a picture, and in brackets the picture of the scene        {line-7}      the whole line with its words
        {line-7:you+3}     a word, as in a board                                      {cut:2+5}     where the second shot of this take begins"""
    files = [f for f in sorted((Path(home) / "boards").glob("*.json")) if not scenes or f.stem in scenes]
    if not files: raise Wrong(f"there are no boards in {Path(home) / 'boards'}")
    out, told, known = [], [], {}
    for f in files:
        b = load(f); voice = Voice(home, b.get("fps", 24)); first = begins(b); lines = {Voice.name(q): q for q in b.get("lines", ())}
        for name, u in uses(b).items():
            if name in known: told.append(f"{name} is in {known[name][0].stem} and in {f.stem}: the row shows the first")
            else: known[name] = f, b, voice, first, lines, u

    def fill(name, text):
        _, _, voice, first, lines, u = known[name]
        def scene(n): return next((a + s + n for _, a, s, end in u["seen"] if max(0, -s) <= n < end - s), u["at"] + n)
        def take(p): return next((p - a - s for _, a, s, end in u["seen"] if a + max(s, 0) <= p < a + end), p - u["at"])
        def one(m):
            e = m[1]
            if re.fullmatch(r"\d+", e): return f"{e} ({scene(int(e))})"
            if re.fullmatch(r"\d+-\d+", e): a, z = map(int, e.split("-")); return f"{a} to {z} ({scene(a)} to {scene(z)})"
            if c := re.fullmatch(r"cut:(\d+)([+-]\d+)?", e):
                if int(c[1]) > len(u["seen"]): raise Wrong(f"{name}: {{{e}}}, but it is seen in {len(u['seen'])} shots only")
                return str(-u["seen"][int(c[1]) - 1][2] + int(c[2] or 0))
            if e in lines:
                q = lines[e]; a = take(q["first"])
                return f'"{q["text"]}" {a} to {a + q["stop"] - q["first"]} ({q["first"]} to {q["stop"]}' + "".join(f"{'; ' if k == 0 else ', '}{str(w).strip('.,;:!?')} {a + round(x * voice.fps)}" for k, (w, x, *_) in enumerate(voice.said.get(e, ()))) + ")"
            return str(take(voice.at(e, first)))
        return re.sub(r"\{([^{}]+)\}", one, str(text or ""))

    names = [r["name"] for r in rows]; told += [f"twice in the list: {n}" for n in dict.fromkeys(names) if names.count(n) > 1]
    told += [f"no row for {n} ({known[n][0].stem}, shot {known[n][5]['seen'][0][0]})" for n in known if n not in names] + [f"no board asks for {n}" for n in names if n not in known]
    total = 0
    for f in files:
        mine = [r for r in rows if r["name"] in known and known[r["name"]][0] == f]
        if not mine: continue
        out += [f"## {known[mine[0]['name']][1].get('scene', f.stem)}", "", "| name | shot, starts | long | who, looks | kind | from which pose to which | hands | must be read | must hit | drawings |", "|" + "---|" * 10]
        for r in mine:
            u = known[r["name"]][5]; long = max(end - a for _, _, a, end in u["seen"]); total += int(r.get("drawings", 0)); texts = [fill(r["name"], r.get(k)) for k in ("poses", "hands", "read", "hits")]
            for q in known[r["name"]][4].values():             # who speaks inside a movement must read the line there
                if q["who"] == u["who"] and any(a + max(s, 0) <= q["first"] < a + end for _, a, s, end in u["seen"]) and Voice.name(q) and "{" + Voice.name(q) + "}" not in " ".join(str(v) for v in r.values()): told.append(f"{r['name']} speaks {Voice.name(q)}, its row does not say so")
            out.append(f"| `{r['name']}` | {', '.join(str(n) for n in dict.fromkeys(q[0] for q in u['seen']))}; {u['seen'][0][2]} | {long} | {u['who']}, {r.get('looks', '')} | {r.get('kind', '')} | " + " | ".join(texts) + f" | {r.get('drawings', '')} |")
        out.append("")
    head = "Shot, start, length and every word time come from the storyboards and the recordings. Numbers count from the first drawing of the take, in brackets from the start of the scene. After a line, `you 12` means: this word begins on picture 12."
    return "\n".join([head, "", *out, f"Together {len([n for n in names if n in known])} movements, about {total} drawings.", ""]), told


# ------------------------------------------------------------------ writing a board so that a person can read it
def write(b, path):
    one = lambda x: json.dumps(x, ensure_ascii=False)
    def text(x, deep, wide=230):
        if len(one(x)) + deep <= wide or not isinstance(x, (dict, list)) or not x: return one(x)
        pad = ",\n" + " " * (deep + 1)
        if isinstance(x, list): return "[" + pad.join(text(q, deep + 1) for q in x) + "]"
        rows, line = [], ""
        for k, v in x.items():                                 # small fields share a line, large ones begin a new one
            t = one(k) + ": " + text(v, deep + 1)
            if line and ("\n" in t or len(line) + len(t) + deep > wide): rows.append(line); line = ""
            line = line + ", " + t if line else t
            if "\n" in t: rows.append(line); line = ""
        return "{" + pad.join(rows + [line] * bool(line)) + "}"
    s = "{\n" + ",\n\n".join(f" {one(k)}: [\n  " + ",\n  ".join(text(q, 2) for q in v) + "]" if isinstance(v, list) and len(one(v)) > 200 else f" {one(k)}: {text(v, 1)}" for k, v in b.items()) + "\n}\n"
    if json.loads(s) != b: raise Wrong("the board was not written: it reads back differently")
    Path(path).write_text(s, encoding="utf-8")


def home_of(path):
    path = Path(path).resolve(); return path if path.is_dir() else path.parent.parent


def show_words(path):
    faults = 0
    for f in sorted((Path(path) / "boards").glob("*.json")) if Path(path).is_dir() else [Path(path)]:
        b = load(f); voice = Voice(home_of(f), b.get("fps", 24)); print(f.stem)
        for q in sorted(b.get("lines", ()), key=lambda q: q["first"]):
            i, s = next(((i, s) for i, s in enumerate(b["shots"], 1) if s["first"] <= q["first"] < s["stop"]), (0, {"first": 0})); n, key = voice.long(q), voice.name(q); wrong = n is not None and n != q["stop"] - q["first"]; faults += wrong
            print(f"  {key or '(no file)'}: shot {i} from {q['first'] - s['first']}, scene {q['first']} to {q['stop']}" + (f"   LOOK: the recording has {n} pictures, the board {q['stop'] - q['first']}" if wrong else "" if n else "   (no recording yet)"))
            print("      " + ("  ".join(f"{w} {q['first'] - s['first'] + round(x * voice.fps)}" for w, x, *_ in voice.said[key]) if key in voice.said else q["text"]))
    return 1 if faults else 0


def main(a):
    a = list(a); out = None
    if "--out" in a: i = a.index("--out"); out = "".join(a[i + 1:i + 2]) or None; del a[i:i + 2]
    if not a or a[0] not in ("words", "fit", "gap", "drop", "stretch", "resolve", "moves") or len(a) < 2: print(__doc__); return 0 if not a else 2
    what, path, more = a[0], a[1], a[2:]
    need = {"gap": "gap FILE AT N", "drop": "drop FILE SHOT", "stretch": "stretch FILE OLD:NEW ..."}.get(what)
    if need and (len(more) < len(need.split()) - 2 - (what == "stretch") or not all(re.fullmatch(r"-?\d+:-?\d+" if what == "stretch" else r"\d+", t) for t in more)): raise Wrong(f"{need}, in whole pictures")
    if what == "words": return show_words(path)
    if what == "moves":
        if len(more) != 2: raise Wrong("moves FILM ROWS.json OUT.md")
        text, told = moves(path, load(more[0])); Path(more[1]).write_text(text, encoding="utf-8")
        print("\n".join(f"  LOOK   {t}" for t in told) or "every movement has its row, and every row its movement"); return 1 if told else 0
    b, told = load(path), []
    if what == "resolve":
        if len(more) != 1: raise Wrong("resolve SOURCE.json FILE: keep the source, the marks are gone in the other")
        out = more[0]; resolve(b, Voice(home_of(out), b.get("fps", 24)))
    elif what == "fit": told = fit(b, Voice(home_of(path), b.get("fps", 24)))
    elif what == "gap": gap(b, *map(int, more))
    elif what == "drop": drop(b, int(more[0]))
    else: stretch(b, [p.split(":") for p in more])
    counted = [f"set-up {k}: {q.get('who') or q.get('thing') or q.get('effect')}" for k, u in b["setups"].items() for kind in KINDS for q in u.get(kind, ()) if any(q.get(w) for w in WHEN) or any(q.get(w) for w in ROWS if w not in ("held", "at")) or isinstance(q.get("at"), list) and any(isinstance(r, list) for r in q["at"])]
    if counted and what in ("gap", "drop", "stretch"): told.append("numbers in the set-ups were not moved, look at them: " + ", ".join(counted[:6]))
    write(b, out or path); print("\n".join(f"  LOOK   {t}" for t in told)) if told else None
    print(f"{out or path}: {len(b['shots'])} shots, {(b['shots'][-1]['stop'] - b['shots'][0]['first']) / b.get('fps', 24):.1f} s. Now: board.py check {out or path}"); return 0


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except Wrong as e: print(e); sys.exit(2)
