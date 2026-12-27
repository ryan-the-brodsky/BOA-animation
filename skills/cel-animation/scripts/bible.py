#!/usr/bin/env python3
"""bible: who is in THIS film, how they are built and painted, where it plays. The film's own project keeps it in one folder `bible/`; the skill keeps nothing of it.
  bible.py who                                 one line for each person;  who NAME: the card, the numbers, the one or two pictures to open
  bible.py shot "Ann, Bo; kitchen; night; she pours tea"    all a fresh artist needs for one shot: people; place; light; what happens. The last three may be empty
  bible.py add NAME good|bad PICTURE "what it teaches, or the client's words" [--by client|director] [--name short-file-name] [--box x,y,w,h]
  bible.py add PLACE LIGHT PICTURE "what it teaches"         one picture of a place for each light; a second view: day-window
  bible.py check PICTURE NAME [--light day] [--place ballroom] [--box x,y,w,h] [--full 1920] [--pose POSE.json]
                                               a drawing measured against the numbers of this person. --place chooses the clothes; --full: how wide the whole picture was, if this is a piece of it
  bible.py lineup OUT.jpg [NAME ...]           all bodies in one scale, front and side (needs the 3D stage: --stage FOLDER)
  bible.py lint                                what is missing, typed twice, too many or without a reason
  bible.py new FOLDER                          an empty bible;  new-person NAME, new-place NAME: one more card to fill in
The folder is found by itself, from here upwards. Another one: --bible FOLDER. Left and right are always the person's own."""
import ast
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from faults import alone, eyes, say, short, stop
from material import decided

SKILL = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL / "assets" / "bible-template"
EXAMPLE = "mira"                                                # the one invented person in the template: shown, never copied
GOOD, BAD, WIDE, HIGH = 8, 5, 1400, 300_000                     # pictures allowed, their width, their bytes
CARD, WHO, SHOT = 25, 30, 60                                    # lines: of a card, of one person, of one shot
BODY = ("sex", "age", "height", "kg", "muscle", "weight", "build", "origin", "heads", "film_head", "film_hand", "drawn_from", "like")
NOTES = ["file", "what it teaches or the client's words", "approved by", "date"]
WANTED = ("who", "stands", "never", "wears")                    # a card without these does not help anybody
ORDER = ("title", "body", "wears", "sides", "stands", "moves", "face", "hands", "never", "paint", "draw", "open", "bad", "client", "who", "wants", "voice")
RANK = ("title", "wears", "body", "paint", "open", "never", "stands", "sides", "draw", "moves", "face", "bad", "hands", "client", "wants", "who", "voice")


# ------------------------------------------------------------------ find and read
def plain(name):
    """Upper case, accents, apostrophes and 'the' do not matter in a name."""
    t = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"^\s*the\s+|['’`.]", "", t)).strip("-")


def options(args, known):
    pos, opt, i = [], {}, 0
    while i < len(args):
        m = re.fullmatch(r"--([a-z]+)(?:=(.*))?", args[i], re.S)
        if not m:
            pos.append(args[i])
        elif m[1] not in known + ("bible",):
            stop(f"there is no option '--{m[1]}' here. Options: {', '.join('--' + k for k in known + ('bible',))}.")
        elif m[2] is not None:
            opt[m[1]] = m[2]
        else:
            i += 1
            opt[m[1]] = args[i] if i < len(args) else stop(f"--{m[1]} needs a word behind it.")
        i += 1
    return pos, opt


def find(start=None):
    """The nearest bible/ from this file or folder upwards: in the folder itself, or up to two folders deeper. None if there is none."""
    p = Path(start or Path.cwd()).resolve()
    for f in (p, *p.parents):
        if f in (Path.home(), Path(f.anchor)):
            return None
        got = [f] if f.name == "bible" and (f / "film.md").is_file() else [q.parent for pat in ("bible", "*/bible", "*/*/bible") for q in sorted(f.glob(pat + "/film.md"))]
        if len(got) > 1:
            stop("there is more than one bible here: " + ", ".join(map(str, got)) + ". Say which: --bible FOLDER.")
        if got:
            return got[0]
    return None


def book(opt, near=None):
    if opt.get("bible"):
        b = Path(opt["bible"]).resolve()
        return b if (b / "film.md").is_file() else stop(f"there is no film.md in '{b}', so this is not a bible. An empty one: bible.py new FOLDER")
    return (near and find(near)) or find() or stop("there is no folder bible/ from here upwards. Say where it is with --bible FOLDER, or begin one: bible.py new FOLDER")


def card(path):
    """'# NAME | in one sentence', then lines 'key: text'. Indented lines go on. Text in (brackets) is a hint of the template and counts as empty."""
    c = dict(name=path.parent.name if path.name == "card.md" else path.stem, title="", rows=[], loose=[], lines=0)
    if not path.is_file():
        return None
    for t in path.read_text(encoding="utf-8").splitlines():
        c["lines"] += bool(t.strip())
        m = re.match(r"# *([^|]+?) *(?:\| *(.*))?$", t)
        k = re.match(r"(wears in [^:]{1,200}|[A-Za-z][^:]{0,40}): *(.*)$", t)
        if m and not c["title"]:
            c["name"], c["title"] = m[1], m[2] or ""
        elif k:
            c["rows"].append([k[1].lower(), k[2]])
        elif t[:1].isspace() and t.strip() and c["rows"]:
            c["rows"][-1][1] += " " + t.strip()
        elif t.strip():
            c["loose"].append(t.strip())
    empty = lambda t: not t.strip() or re.fullmatch(r"\(.*\)", t.strip(), re.S)
    c["hints"] = [k for k, t in c["rows"] if empty(t)]
    c["rows"] = [(k, t) for k, t in c["rows"] if not empty(t)]
    c["title"] = "" if empty(c["title"]) else c["title"]
    return c


def of(c, key):
    return [t for k, t in c["rows"] if k == key] if c else []


def numbers(path):
    """A json file without its hints (keys that begin with _). {} if there is none."""
    if not path.is_file():
        return {}
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        stop(f"'{path}' cannot be read: {e}")
    clean = lambda v: {k: clean(x) for k, x in v.items() if not k.startswith("_")} if isinstance(v, dict) else v
    return clean(d)


def table(path):
    if not path.is_file():
        return []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [{k: (v or "").strip() for k, v in r.items() if isinstance(k, str)} for r in csv.DictReader(fh)]


def cards(b, kind):
    """folder name -> card. kind: characters, places (a folder each), things, gestures (a file each)."""
    if kind in ("characters", "places"):
        return {p.name: card(p / "card.md") for p in sorted((b / kind).glob("*")) if p.is_dir() and p.name != "NAME" and not p.name.startswith((".", "_"))}
    return {p.stem: card(p) for p in sorted((b / kind).glob("*.md")) if not p.name.startswith(("_", "README"))}


def also(c):
    return [plain(x) for t in of(c, "also") for x in t.split(",")]


def named(b, name, kind):
    """The folder with this name, or None. Never the nearest one."""
    n = plain(name)
    for k, c in cards(b, kind).items():
        if n in (plain(k), plain(c["name"]) if c else "", *also(c)):
            return k
    return None


def missing(b, name, kind):
    word, new = ("person", "new-person") if kind == "characters" else ("place", "new-place")
    return f"no card for the {word} '{name}': bible.py {new} {plain(name).replace('-', ' ')!r}. There are: {', '.join(cards(b, kind)) or 'none yet'}."


# ------------------------------------------------------------------ its first page
PART, LEAST, LONGEST = "from the bible", 4, 40                  # its short part in every plan; so many words an answer has at least, and at most, or nobody reads it
ASKS = {"tone": "the tone of the scene, by the name the bible has for it", "drawing": "what drawing does here that a camera could not", "unlike": "what looks different in the picture from the scene before"}
QUESTIONS = ("Why is this told at all, and why is it drawn? In the words of whoever wants it", "Which tones does it have, each with a name, and what does one see change when the tone does?",
             "What can drawing do in each of them that a camera could not?", "What stays the same in every scene, and what does it never do?")


def first_page(home):
    """The page that says why this film exists, which tones it has and what drawing does in them. Its about.json names it, or once for a series the line.json above it: "bible": "BIBLE.md", as seen from that file. Of a folder like the one of `new` it is
    film.md. -> its path, or None: there is none, or "no, and why". A path that leads nowhere comes back too: whoever asks has to say so."""
    said, f = decided(home, "bible")
    if not isinstance(said, str) or not said.strip():
        return None
    p = f.parent / Path(said.strip()).expanduser()
    if os.path.isdir(p):
        p = next((q for q in (p / "BIBLE.md", p / "film.md") if q.is_file()), p / "film.md")
    return None if re.match(r"\s*no\b", said, re.I) and not os.path.isfile(p) else p


def parts(M):
    """{scene: {"tone", "drawing", "unlike"}} out of the plan, in the order of the film; {} for a scene that says nothing. A storyboard says it at its top, "from the bible". A film with a machine of its own names the page of its plan in about.json,
    "plan": "script.md", and there it is a table, ## From the bible, with the columns Scene, Tone, What drawing does here, Unlike the scene before. A scene is called there by its name or by its number."""
    if M.made:
        return {f.stem: q if isinstance(q := b.get(PART) if isinstance(b, dict) else None, dict) else {} for f, b in M.boards()}
    f = M.home / str(M.about.get("plan") or "script.md")
    m = re.search(rf"^#+ *{PART}[^\n]*\n(.*?)(?=^#|\Z)", f.read_text(encoding="utf-8"), re.M | re.S | re.I) if os.path.isfile(f) else None
    rows = [[c.strip() for c in x.strip().strip("|").split("|")] for x in (m[1] if m else "").splitlines() if x.strip().startswith("|")]
    number, said = lambda t, i="": (re.match(r"\d+", t) or [str(i)])[0], {}
    for r in rows:
        if len(r) > 1:
            said.update({k: dict(zip(ASKS, r[1:])) for k in (plain(r[0]), number(plain(r[0]).removeprefix("scene-"))) if k and k not in said})
    return {s: next((said[k] for k in (plain(s), number(plain(s), i)) if k in said), {}) for i, s in enumerate(dict.fromkeys(s["scene"] for s in M.shots()), 1)}


def where(M, scene):
    """Where a plan says it, and in which form."""
    return f"at the top of {M.home / 'boards' / f'{scene}.json'}: \"{PART}\": {json.dumps(ASKS)}" if M.made else f"in {M.home / str(M.about.get('plan') or 'script.md')}, under \"## From the bible\", a table with a row for each scene: | Scene | Tone | What drawing does here that a camera could not | Unlike the scene before |"


def by_the_bible(page, said):
    """What is wrong with these parts of a plan. page: the text of the bible, or None if a program cannot read it; said: parts() -> {scene: [sentences]}"""
    text, out, before = f"-{plain(page)}-" if page else "", {}, None
    words = lambda t: len(re.findall(r"[^\W_]+", t))
    for scene, q in said.items():
        a, bad = {k: str(q.get(k) or "").strip() for k in ASKS}, []
        if not any(a.values()):
            bad.append(f"the part \"{PART}\" is missing")
        else:
            if not a["tone"] or page and f"-{plain(a['tone'])}-" not in text and a["tone"].lower() not in page.lower():
                bad.append(f"the bible knows no tone \"{a['tone']}\". Take one of its own by its name, or let whoever decides write the new one into the bible first" if a["tone"] else "it has no tone")
            twin = next((s for s, r in said.items() if s != scene and plain(str(r.get("drawing"))) == plain(a["drawing"])), None)
            if words(a["drawing"]) < LEAST:
                bad.append(f"what does drawing do here that a camera could not? \"{a['drawing']}\" is no answer. If it is nothing, say why that is right here")
            elif twin:
                bad.append(f"what drawing does here is word for word what it does in {twin}. What is it in this scene?")
            if before and plain(before[1]) != plain(a["tone"]) and words(a["unlike"]) < LEAST:
                bad.append(f"its tone is another one than that of {before[0]} ({before[1] or 'none'}), and nobody says what looks different in the picture")
            bad += [f"\"{k}\" has {words(v)} words, at most {LONGEST}, or nobody reads it" for k, v in a.items() if words(v) > LONGEST]
        if bad:
            out[scene] = bad
        before = scene, a["tone"]
    return out


# ------------------------------------------------------------------ bodies, light, paint
def body(b, who, seen=()):
    """The locked body. {'same as': 'ann'} takes the one of ann, so that nothing is typed twice."""
    d = numbers(b / "characters" / who / "body.json")
    if d.get("same as"):
        n = named(b, d["same as"], "characters")
        if not n or n in seen + (who,):
            stop(f"body.json of '{who}' says 'same as {d['same as']}', and that leads nowhere.")
        d = dict(body(b, n, seen + (who,)), **{k: v for k, v in d.items() if k != "same as"})
    return d


def bodies(b):
    """What the 3D stage wants: name -> its numbers, without what is only measured in the drawing."""
    return {k: {q: v for q, v in body(b, k).items() if q != "drawn"} for k in cards(b, "characters") if body(b, k)}


def stage_folder(b, opt=()):
    """The 3D stage: --stage, the variable STAGE, film.md ('stage: PATH'), the skill itself, or the project."""
    said = [Path(opt["stage"])] if "stage" in opt else [Path(os.environ["STAGE"])] if os.environ.get("STAGE") else [(b / Path(t).expanduser()) for t in of(card(b / "film.md"), "stage")[:1]]
    near = [SKILL / "scripts" / "stage", SKILL / "assets" / "stage", *(q for f in list(b.parents)[:3] for p in ("scripts/stage", "scripts/*/stage") for q in sorted(f.glob(p)))]
    return next((p.resolve() for p in said + near if (p / "stage.py").is_file() and (p / "bodies.py").is_file()), None)


def usual(b, d, opt=()):
    """The true lengths in metres that follow from these numbers, from the stage's own table. {} without the stage."""
    s = stage_folder(b, opt)
    if not s or not d:
        return {}
    try:
        sys.path.insert(0, str(s))
        import bodies as B
        return {k: float(v) for k, v in B.normal(**B.person("this person", {k: v for k, v in d.items() if k != "drawn"})).items()}
    except (ImportError, ValueError, KeyError) as e:
        return {"wrong": str(e)}
    finally:
        sys.path.remove(str(s))


def build(d):
    """Numbers in words."""
    n, m, w = d.get("build", 0), d.get("muscle", 0), d.get("weight", 0)
    return [t for t in ("very slight shoulders and arms" if n <= -1 else "slight" if n <= -.4 else "very broad" if n >= 1 else "broad" if n >= .4 else "",
                        "strong" if m >= .5 else "", "heavy" if w >= .6 else "a soft belly" if w >= .3 else "") if t]


def body_line(b, who, opt=()):
    d = body(b, who)
    if not d:
        return ""
    u, big = usual(b, d, opt), d.get("film_head", 1)
    t = [({"m": "boy", "f": "girl"} if d.get("age", 40) < 16 else {"m": "man", "f": "woman"}).get(str(d.get("sex", ""))[:1], ""), f"{d['height']:.2f} m" if "height" in d else "", f"{d['kg']:g} kg" if "kg" in d else "", *build(d)]
    if u.get("head"):
        t.append(f"{d['height'] / u['head'] / big:.1f} heads tall as drawn")
    if big > 1.02:
        t.append(f"the drawn head is {big:g} times the true one")
    t += [f"{k} {v:g}" if isinstance(v, (int, float)) else f"{k}: {v}" for k, v in d.get("drawn", {}).items()]
    return ", ".join(x for x in t if x) + ". Pose it with who='" + who + "', never type lengths"


def rgb(h):
    return tuple(int(h.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))


def hexa(c):
    return "%02x%02x%02x" % tuple(int(round(min(max(v, 0), 255))) for v in c)


def times(a, b):
    return tuple(x * y / 255 for x, y in zip(a, b))


def lights(b):
    return numbers(b / "look.json").get("light", {})


def paints(b, who, light=None):
    """material -> (light, shadow) as hex. A single colour gets its shadow from the film's rule; an hour with 'all times' changes both."""
    P, L = numbers(b / "characters" / who / "look.json").get("paint", {}), lights(b)
    hour = L.get(light, {}) if light else {}
    first = next(iter(L.values()), {})
    out = {}
    for k, v in P.items():
        v = v.get(light) or v.get(next(iter(v))) if isinstance(v, dict) else v
        a, d = (v, None) if isinstance(v, str) else (v[0], v[1] if len(v) > 1 else None)
        rule = hour.get("shadow times") or first.get("shadow times")
        lit = times(rgb(a), rgb(hour["all times"])) if hour.get("all times") else rgb(a)
        dark = times(lit, rgb(rule)) if rule and (d is None or hour.get("all times")) else times(rgb(d), rgb(hour["all times"])) if d and hour.get("all times") else rgb(d) if d else None
        out[k] = hexa(lit), hexa(dark) if dark else None
    return out


def worn(P, c, on):
    """The paints without those that belong only to clothes that are not worn here."""
    if not c:
        return P
    has = lambda t, k: set(plain(k).split("-")) <= set(plain(t).split("-"))
    every = [t for k, t in c["rows"] if k.startswith("wears")]
    here = [t for t in every if any(o.startswith(t) for o in on)]
    own = re.compile(r"skin|hair|eye|beard|lens|lip|cheek|temple|nail|glass", re.I)
    return {k: v for k, v in P.items() if own.search(k) or any(has(t, k) for t in here) or not any(has(t, k) for t in every)}


def paint_line(b, who, light=None, c=None, on=()):
    P, n = worn(paints(b, who, light), c, on), numbers(b / "characters" / who / "look.json").get("lines in the face")
    t = "; ".join(f"{k} {a}" + (f" > {d}" if d else "") for k, (a, d) in P.items())
    return t + (f". Lines in the face: {n}" if n else "")


# ------------------------------------------------------------------ pictures
def pictures(b, who, kind):
    """Rows of notes.csv whose picture exists. First what the client has said yes to, then the director."""
    rank = lambda r: 0 if r["approved by"].lower().startswith("client") else 1 if r["approved by"].lower().startswith("director") else 2
    folder = b / "characters" / who / kind
    return sorted((r for r in table(folder / "notes.csv") if r.get("file") and (folder / r["file"]).is_file()), key=rank)


def best(rows, words):
    """The first row, or one of the same standing that speaks of this place, light or action."""
    hits = lambda r: len(set(plain(Path(r["file"]).stem + " " + r[NOTES[1]]).split("-")) & words)
    same = [r for r in rows if r["approved by"].lower()[:6] == rows[0]["approved by"].lower()[:6]]
    return max(same, key=hits)


def seen(b, who, words=frozenset(), clothes=frozenset()):
    """The pictures to open: (what to print for the good ones, for the bad one). First the one with the best yes; then one that shows these clothes or this place better, if there is one."""
    g, d = pictures(b, who, "good"), pictures(b, who, "bad")
    line = lambda r, kind: f"{b / 'characters' / who / kind / r['file']}  {short(r[NOTES[1]], 150)}"
    ok = lambda r: "" if r["approved by"].lower().startswith("client") else f"  [{'yes from the director, not yet from the client' if r['approved by'].lower().startswith('director') else 'nobody has approved it yet'}]"
    if not g:
        good = ["no good picture yet"]
    else:
        fits = lambda r: len(set(plain(Path(r["file"]).stem).split("-")) & (words | clothes))
        one = best(g, words | clothes)
        two = max(g, key=fits)
        good = [line(r, "good") + ok(r) for r in ([one, two] if fits(two) > fits(one) else [one])]
    return good, line(best(d, words), "bad") if d else ""


def chosen(c, words):
    """The clothes for this scene: 'wears in gala, garden night: ...' if the shot says gala, or garden and night; else 'wears'. The other places are named."""
    own = [(k[9:], t) for k, t in c["rows"] if k.startswith("wears in ")]
    fits = [(k, t) for k, t in own if any(set(plain(x).split("-")) <= words for x in k.split(","))]
    left = [k for k, t in own if (k, t) not in fits]
    base = [] if fits else of(c, "wears")
    return base + [f"{t} ({k})" for k, t in fits], left


def facts(b, who, words=frozenset(), light=None, opt=()):
    """Everything about one person as (kind, line)."""
    c = cards(b, "characters")[who] or dict(name=who, title="", rows=[])
    on, left = chosen(c, words)
    good, bad = seen(b, who, words, frozenset(w for t in on for w in plain(t).split("-") if len(w) > 3) if words else frozenset())
    out = dict(title=[f"{c['name'].upper()}: {c['title'] or 'no card yet'}"], body=[body_line(b, who, opt)], wears=on + ([f"other clothes in: {', '.join(left)}"] if left else []), paint=[paint_line(b, who, light, c if words else None, on)],
               draw=[" ".join(t.split()) for p in [b / "characters" / who / "draw.txt"] if p.is_file() for t in p.read_text(encoding="utf-8").splitlines() if t.strip() and not re.fullmatch(r"\s*\(.*\)\s*", t)][:3],
               open=good, bad=[bad], voice=[r.get("voice", "") for r in table(b / "voices.csv") if plain(r.get("who", "")) in (who, *also(c))][:1])
    for k in ("sides", "stands", "moves", "face", "hands", "never", "client", "who", "wants"):
        out[k] = of(c, k)
    return [(k, t) for k in ORDER for t in out[k] if t]


LABEL = dict(open="OPEN THIS", bad="NOT LIKE THIS", client="the client", draw="drawn by")


def printed(rows, most):
    """At most so many lines: the least important ones go first, and it says so."""
    rows = list(rows)
    out = [r for r in rows]
    while len(out) > most:
        worst = max(out, key=lambda r: RANK.index(r[0]))
        out.pop(len(out) - 1 - out[::-1].index(worst))
    return [t if k == "title" else f"  {LABEL.get(k, k)}: {short(t, 330) if k not in ('open', 'bad') else t}" for k, t in out], len(rows) - len(out)


# ------------------------------------------------------------------ the commands that answer
def who(args):
    pos, opt = options(args, ("stage", "light"))
    b = book(opt)
    C = cards(b, "characters")
    if not pos:
        f = card(b / "film.md")
        rows = [f"{f['name']}: {f['title']}"]
        for k, c in C.items():
            g, d = pictures(b, k, "good"), pictures(b, k, "bad")
            yes = "yes from the client" if g and g[0]["approved by"].lower().startswith("client") else "no yes from the client yet"
            rows.append(f"  {k}: {short(c['title'], 110) if c and c['title'] else 'NO CARD YET'} ({len(g)} good, {len(d)} bad, {yes}{'' if body(b, k) else ', no body'})")
        rows.append("places: " + (", ".join(cards(b, "places")) or "none yet") + ". light: " + (", ".join(lights(b)) or "not written yet") + ".")
        for k in ("things", "gestures"):
            if cards(b, k):
                rows.append(f"{k}: {', '.join(cards(b, k))}.")
        return say(rows, f'One person: bible.py who {next(iter(C), "NAME")}. For a drawing: bible.py shot "PEOPLE; PLACE; LIGHT; what happens". The film itself: {b / "film.md"}')
    k = named(b, " ".join(pos), "characters")
    if not k:
        stop(missing(b, " ".join(pos), "characters"))
    c = C[k]
    rows = facts(b, k, light=opt.get("light"), opt=opt)
    rows = [r for r in rows if r[0] != "wears" or not r[1].startswith("other clothes")]
    at = max([i for i, r in enumerate(rows) if r[0] in ("wears", "body", "title")]) + 1
    rows[at:at] = [("wears", f"{t} ({q[6:]})") for q, t in (c["rows"] if c else []) if q.startswith("wears in ")]
    out, cut = printed(rows, WHO - 1)
    return say(out, f"{cut} lines more in {b / 'characters' / k / 'card.md'}. " * bool(cut) + "Open the picture before you draw. " + f'For one shot: bible.py shot "{k}; PLACE; LIGHT"')


def shot(args):
    pos, opt = options(args, ("stage",))
    b = book(opt)
    part = [x.strip() for x in " ".join(pos).split(";")] + [""] * 4
    if not part[0]:
        stop('say who, where, in which light and what happens: bible.py shot "Ann, Bo; kitchen; night; she pours tea". The last three may be empty.')
    asked = [x.strip() for x in re.split(r",| and | & ", part[0]) if x.strip()]
    ks = [named(b, x, "characters") for x in asked]
    place = named(b, part[1], "places") if part[1] else None
    light, L = plain(part[2]).replace("-", " "), lights(b)
    wrong = [missing(b, x, "characters") for x, k in zip(asked, ks) if not k] + ([missing(b, part[1], "places")] if part[1] and not place else [])
    here = [plain(p.stem).replace("-", " ") for p in (b / "places" / place).glob("*.jpg")] if place else []
    if light and light not in L and light not in here:
        wrong.append(f"no light is called '{part[2]}'. There are: {', '.join(dict.fromkeys([*L, *here])) or 'none yet, write them into look.json'}.")
    if wrong:
        stop("\n  ".join(wrong))
    ks = list(dict.fromkeys(ks))
    F, P = card(b / "film.md"), cards(b, "places").get(place)
    words = set(plain(" ".join(part[1:4]) + " " + (place or "") + " " + " ".join(also(P))).split("-")) - {""}
    rows = [f"{F['name']}: {F['title']}"] + [f"  {k}: {short(t, 330)}" for k, t in F["rows"] if k in ("frame", "look", "always")]
    if light in L:
        l = L[light]
        rows.append(f"LIGHT, {light}: " + ". ".join(x for x in (l.get("says", ""), f"every paint times {l['all times']}" if l.get("all times") else "", f"shadow = paint times {l['shadow times']}" if l.get("shadow times") else "") if x) + (". The colours of the people below have it already" if l.get("all times") else ""))
    if P:
        rows.append(f"PLACE, {P['name']}: {P['title']}")
        rows += [f"  {k}: {short(t, 330)}" for k, t in P["rows"] if k != "also" and (not k.startswith("in ") or k[3:] == light)]
        m = numbers(b / "places" / place / "measures.json")
        rows += ["  measures: " + "; ".join(f"{k} {v}" for k, v in m.items())] if m else []
        pic = next((p for n in (light, "day") for p in [b / "places" / place / (n.replace(" ", "-") + ".jpg")] if n and p.is_file()), None) or next(iter(sorted((b / "places" / place).glob("*.jpg"))), None)
        note = {r["file"]: r[NOTES[1]] for r in table(b / "places" / place / "notes.csv")}.get(pic.name, "") if pic else ""
        rows.append(f"  OPEN THIS: {pic}  {short(note, 150)}" + (f"  [no picture for '{light}' yet]" if light and pic.stem != light.replace(" ", "-") else "") if pic else "  no picture yet")
        more = [p.stem for p in sorted((b / "places" / place).glob("*.jpg")) if pic and p != pic]
        rows += [f"  other views in the same folder: {', '.join(more)}"] if more else []
    extra = []
    for kind in ("gestures", "things"):
        for k, c in cards(b, kind).items():
            names = [k, *also(c)]
            if any(set(n.split("-")) <= words for n in map(plain, names)) or plain(k) in [plain(x) for t in of(P, "things") for x in t.split(",")]:
                pic = next((p for p in (b / kind).glob(k + ".jpg")), None)
                extra += [f"{kind[:-1].upper()}, {c['name']}: {c['title']}"] + [f"  {q}: {short(t, 330)}" for q, t in c["rows"] if q != "also"][:5] + ([f"  OPEN THIS: {pic}"] if pic else [])
    extra, more = extra[:14], ""
    room = max(5, (SHOT - 2 - len(rows) - len(extra)) // len(ks))
    for k in ks:
        got, cut = printed([r for r in facts(b, k, words, light if light in L else None, opt)], min(room, 24))
        rows += got
        more += f" {k}" * bool(cut)
    rows = (rows + extra)[:SHOT - 1]
    lib = b / "faults"
    what = part[3] or "what happens in it"
    return say(rows, (f"Left out for space: bible.py who NAME for{more}. " if more else "") + f'Before you draw: faults.py before "{what}"' + (f" lib={lib}" if (lib / "cases.csv").is_file() else ""))


# ------------------------------------------------------------------ the commands that write
def small(src, box=None):
    """The picture as bytes: 1400 wide at most, under 300 KB."""
    cv2, np = eyes()
    im = cv2.imread(str(src))
    if im is None:
        stop(f"'{src}' is no picture that can be opened.")
    if box:
        x, y, w, h = area(box)
        im = im[y:y + h, x:x + w]
        if not im.size:
            stop("the box lies outside the picture.")
    k = min(1, WIDE / im.shape[1])
    while True:
        a = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
        for q in (88, 80, 70, 60):
            data = cv2.imencode(".jpg", a, [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()
            if len(data) < HIGH:
                return data, a.shape[1], a.shape[0]
        k *= .85


def area(text):
    try:
        x, y, w, h = [int(float(v)) for v in text.split(",")]
        if min(x, y) < 0 or min(w, h) < 1:
            raise ValueError
        return x, y, w, h
    except ValueError:
        stop("--box needs four numbers: x,y,width,height")


def write_row(path, head, row):
    new = not path.is_file() or not path.read_text(encoding="utf-8").strip()
    end = "" if new or path.read_bytes().endswith(b"\n") else "\n"
    with open(path, "a", newline="", encoding="utf-8") as fh:
        fh.write(end)
        w = csv.DictWriter(fh, head, extrasaction="ignore", lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow(row)


def add(args):
    pos, opt = options(args, ("by", "name", "box", "date"))
    if len(pos) != 4:
        stop('add needs four things: bible.py add NAME good|bad PICTURE "what it teaches, or the client\'s words" [--by client|director]')
    name, kind, src, text = pos
    b, by = book(opt), opt.get("by", "nobody yet")
    if by not in ("client", "director", "nobody yet"):
        stop(f"--by is client or director, not '{by}'. Without it the note says: nobody yet.")
    if len(text.split()) < 2 or re.fullmatch(r"\(.*\)", text.strip()):
        stop("a picture without a reason teaches nothing. Say in one sentence what to look at, or copy the client's words.")
    person, light = named(b, name, "characters"), plain(kind)
    if kind in ("good", "bad"):
        if not person:
            stop(missing(b, name, "characters"))
        folder, most = b / "characters" / person / kind, GOOD if kind == "good" else BAD
    else:
        place = named(b, name, "places")
        if not place:
            stop(f"'{kind}' is not good or bad, and {missing(b, name, 'places')}")
        if light not in lights(b) and light.split("-")[0] not in lights(b):
            stop(f"no light is called '{kind}'. There are: {', '.join(lights(b)) or 'none yet, write them into look.json'}. A second view of the same light: {next(iter(lights(b)), 'day')}-window.")
        folder, most = b / "places" / place, 99
    data, w, h = small(src, opt.get("box"))
    folder.mkdir(parents=True, exist_ok=True)
    with alone(folder):
        rows = table(folder / "notes.csv")
        there = sorted(p.name for p in folder.glob("*.jpg"))
        if len(there) >= most:
            stop(f"{name} has {len(there)} {kind} pictures already, and {most} is the most. Which one teaches less? Take it and its line in notes.csv out first: {', '.join(there)}")
        twice = next((p for p in there if (folder / p).read_bytes() == data), None)
        if twice:
            stop(f"this picture is there already: {folder / twice}. Another reason for it? Change its line in notes.csv.")
        slug = "-".join(plain(opt.get("name") or text).split("-")[:7])
        n = max([int(m[1]) for p in there for m in [re.match(r"(\d+)-", p)] if m] or [0]) + 1
        file = f"{n:02d}-{slug}.jpg" if most != 99 else f"{light}.jpg"
        if most == 99 and file in there:
            stop(f"there is a picture for '{light}' already: {folder / file}. One for each light. Take it and its line in notes.csv out first.")
        (folder / file).write_bytes(data)
        write_row(folder / "notes.csv", NOTES, {NOTES[0]: file, NOTES[1]: text, NOTES[2]: by, NOTES[3]: opt.get("date") or datetime.date.today().isoformat()})
    return say([f"{folder / file}: {w} x {h}, {len(data) // 1000} KB, approved by: {by}."], f"See the person: bible.py who {person}" if most != 99 else f'See the place: bible.py shot "NAME; {name}; {light}"')


def new(args):
    pos, opt = options(args, ())
    if len(pos) != 1:
        stop("new needs one folder: bible.py new PROJECT/bible")
    b = Path(pos[0]).resolve()
    b = b if b.name == "bible" else b / "bible"
    if (b / "film.md").exists():
        stop(f"there is a bible in '{b}' already.")
    shutil.copytree(TEMPLATE, b, dirs_exist_ok=True, ignore=lambda d, names: [n for n in names if n in (EXAMPLE, "NAME", ".DS_Store")])
    return say([f"An empty bible is in {b}. Each file says in one line what belongs there; brackets are hints and count as empty.",
                "1. film.md: what it is, for whom, the look, the client's wishes word for word.", "2. look.json: pen, black, shadow, light by the hour (references/look-study.md).",
                "3. bible.py new-person NAME for everybody who has a line or a close-up.", "4. bible.py lint says what is still missing."],
               f"A filled card to look at: bible.py who {EXAMPLE} --bible {TEMPLATE}")


def new_card(args, kind):
    pos, opt = options(args, ())
    name = plain(" ".join(pos))
    if not name:
        stop(f"say the name: bible.py {'new-person' if kind == 'characters' else 'new-place'} NAME")
    b = book(opt)
    old = named(b, name, kind)
    if old:
        stop(f"there is a card already: {b / kind / old / 'card.md'}")
    d = b / kind / name
    shutil.copytree(TEMPLATE / kind / "NAME", d, dirs_exist_ok=True)
    p = d / "card.md"
    p.write_text(p.read_text(encoding="utf-8").replace("# NAME", "# " + " ".join(pos), 1), encoding="utf-8")
    return say([f"{d}: fill in card.md. What you do not know stays in its brackets or goes out."], "What is still missing: bible.py lint")


# ------------------------------------------------------------------ measure
def lineup(args):
    pos, opt = options(args, ("stage",))
    if not pos or not pos[0].lower().endswith((".jpg", ".png")):
        stop("say where the picture goes: bible.py lineup OUT.jpg [NAME ...]")
    cv2, np = eyes()
    b = book(opt)
    s = stage_folder(b, opt) or stop("the 3D stage is not found. Say where it is: --stage FOLDER (the one with stage.py and bodies.py), or a line 'stage: PATH' in film.md.")
    P = bodies(b)
    want = [named(b, x, "characters") or stop(missing(b, x, "characters")) for x in pos[1:]] or [k for k in P if not numbers(b / "characters" / k / "body.json").get("same as")]
    lack = [k for k in want if k not in P]
    if lack:
        stop(f"no body.json for: {', '.join(lack)}")
    if not want:
        stop("nobody has a body.json yet.")
    # two rows of figures, front and side, each scene as wide as six people; far away, so that nobody is larger than he is
    gap, high, W, H, far, tiles = .82, 2.12, 1600, 660, 60., []
    groups = [want[i:i + 6] for i in range(0, len(want), 6)]
    ppm, scenes = H / high, {}
    for i, g in enumerate(groups):
        for face, n in ((0, "front"), (90, "side")):
            people = [dict(who=k, name=k, pose="stand", at=((j - (len(g) - 1) / 2) * gap, 0), face=face, **{f"{q} arm": dict(front=2, out=9, bend=10, palm=0) for q in ("left", "right")}) for j, k in enumerate(g)]
            wide = W / ppm
            scenes[f"{n}{i}"] = dict(people=people, size=(W, H), camera=dict(at=(0, -far, high / 2 - .06), to=(0, 0, high / 2 - .06), view=float(np.degrees(2 * np.arctan(wide / 2 / far)))), light=dict(sun="left front", height=48))
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "people.py").write_text("PEOPLE = " + repr(P) + "\n")
        (d / "row.py").write_text("scenes = " + repr(scenes) + "\n")
        r = subprocess.run([sys.executable, "-B", str(s / "stage.py"), str(d / "row.py"), "--people", str(d / "people.py"), "--out", str(d), "--quick"], capture_output=True, text=True)
        for i, g in enumerate(groups):
            for n in ("front", "side"):
                p = d / f"row-{n}{i}-view.png"
                if not p.is_file():
                    stop("the stage made no picture: " + (r.stderr or r.stdout).strip()[-600:])
                im, j = cv2.imread(str(p)), json.loads((d / f"row-{n}{i}.json").read_text())
                floor = H / 2 + (high / 2 - .06) * ppm
                for k in range(0, 21):                                   # a ruler: every 10 centimetres, every half metre darker
                    y = int(round(floor - k * .1 * ppm))
                    line = im[y:y + 1]
                    line[(line.min(2) > 215)] = (150, 150, 200) if k % 5 == 0 else (222, 222, 232)
                    if k % 5 == 0 and k:
                        cv2.putText(im, f"{k / 10:.1f} m", (4, y - 4), 0, .42, (110, 110, 170), 1, cv2.LINE_AA)
                for q, who_ in enumerate(g):
                    for ring in (j["people"][who_].get("film_head") or {}).get("outline", [])[:1]:
                        cv2.polylines(im, [np.int32(np.round(ring))], True, (30, 130, 250), 2, cv2.LINE_AA)
                    x = int(W / 2 + (q - (len(g) - 1) / 2) * gap * ppm)
                    label = f"{who_}, {P[who_]['height']:.2f} m" if n == "front" else who_
                    cv2.putText(im, label, (x - 4 * len(label), H - 6), 0, .5, (30, 30, 30), 1, cv2.LINE_AA)
                tiles.append(im)
    out = np.vstack(tiles)
    k = min(1, WIDE / out.shape[1])
    Path(pos[0]).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(pos[0], cv2.resize(out, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 86])
    rows = [f"{pos[0]}: {len(want)} bodies, front above side, one scale. Orange line: the head as the film draws it."]
    M = {k: usual(b, P[k], opt) for k in want}
    for k in want:
        rows.append(f"  {k}: {P[k]['height']:.2f} m, {P[k].get('kg', '?')} kg, shoulders {100 * M[k].get('shoulders', 0):.0f} cm, {P[k]['height'] / M[k]['head'] / P[k].get('film_head', 1):.1f} heads tall as drawn" if M[k].get("head") else f"  {k}: {M[k].get('wrong', '')}")
    def apart(a, c):
        """How different are two outlines? 1 = clearly: 6 cm, 12 kg for each square metre, 3 cm of shoulder."""
        x, y = P[a], P[c]
        slim = lambda q: q.get("kg", 0) / q["height"] ** 2
        return max(abs(x["height"] - y["height"]) / .06, abs(slim(x) - slim(y)) / 3, abs(M[a].get("shoulders", 0) - M[c].get("shoulders", 0)) / .03) + (x["sex"][0] != y["sex"][0])
    near = sorted((apart(a, c), a, c) for i, a in enumerate(want) for c in want[i + 1:])
    alike = [f"{a} and {c}" for v, a, c in near if v < .8]
    if alike:
        rows.append("Hardly to be told apart by the outline alone: " + ", ".join(alike[:6]) + ". Meant? Else change height, kg or build of one.")
    return say(rows, "Open the picture: are they different enough, and is the tallest the tallest?", code=int(bool(alike)))


def differs(cv2, np, a, z):
    """Distance of two colours for the eye (Lab, about 2 = just seen) and the difference in words."""
    lab = lambda c: cv2.cvtColor(np.float32([[c[::-1]]]) / 255, cv2.COLOR_BGR2LAB)[0, 0]
    A, Z = lab(a), lab(z)
    lum = lambda c: .3 * c[0] + .59 * c[1] + .11 * c[2]
    k, t = lum(z) / max(lum(a), 1), []
    if abs(k - 1) > .05:
        t.append(f"{abs(k - 1) * 100:.0f} % too {'light' if k > 1 else 'dark'}")
    for i, (up, down) in ((1, ("red", "green")), (2, ("yellow", "blue"))):
        if abs(Z[i] - A[i]) > 4:
            t.append(f"too {up if Z[i] > A[i] else down}")
    return float(np.linalg.norm(A - Z)), ", ".join(t) or "a little off"


def check(args):
    pos, opt = options(args, ("light", "place", "box", "full", "pose", "person", "stage"))
    if len(pos) != 2:
        stop("check needs a picture and a person: bible.py check PICTURE NAME [--light day] [--box x,y,w,h] [--pose POSE.json]")
    pic, name = pos
    b = book(opt, near=pic if Path(pic).exists() and "bible" not in opt else None)
    k = named(b, name, "characters") or stop(missing(b, name, "characters"))
    cv2, np = eyes()
    import lookcheck as lc
    look, L = numbers(b / "look.json"), lights(b)
    light = opt.get("light") or next(iter(L), None)
    if light and light not in L:
        stop(f"no light is called '{light}'. There are: {', '.join(L) or 'none yet'}.")
    if not Path(pic).is_file():
        stop(f"there is no picture '{pic}'.")
    full = int(opt["full"]) if opt.get("full", "").isdigit() else None
    src, raw = pic, cv2.imread(pic, cv2.IMREAD_UNCHANGED)
    with tempfile.TemporaryDirectory() as d:
        if raw is not None and raw.ndim == 3 and raw.shape[2] == 4 and raw[..., 3].min() < 250:      # a cel: what is transparent is not black
            see = raw[..., 3:].astype(np.float32) / 255
            src = str(Path(d) / "cel.png")
            cv2.imwrite(src, np.uint8(raw[..., :3] * see + 229 * (1 - see)))
        whole = lc.load(src, None, full)
        a = lc.load(src, area(opt["box"]), full) if "box" in opt else whole
    rows, off, blind = [f"{Path(pic).name} against {k}" + (f", light: {light}" if light else "")], [], []
    # colours: every pixel goes to the paint of this person it is nearest to; the middle of what a paint got is its colour in the picture
    near = float(look.get("colour may be off by", 7))
    c = cards(b, "characters")[k]
    on, left = chosen(c, set(plain(opt.get("place", "")).split("-")) - {""}) if c else ([], [])
    P = worn(paints(b, k, light), c, on)
    if not P:
        rows.append("  paint: no colours in look.json of this person")
    want = [(m, part, rgb(h)) for m, v in P.items() for part, h in zip(("light", "shadow"), v) if h]
    flat = cv2.resize(cv2.medianBlur(a, 9), None, fx=1 / 3, fy=1 / 3, interpolation=cv2.INTER_AREA)
    lab = lambda bgr: cv2.cvtColor(np.float32(bgr) / 255, cv2.COLOR_BGR2LAB)
    got = {}
    if want:
        D = np.stack([np.linalg.norm(lab(flat) - lab([[h[::-1]]])[0, 0], axis=2) for _, _, h in want])
        mine, far = D.argmin(0), D.min(0)
        for i, (m, part, h) in enumerate(want):
            q = flat[(mine == i) & (far < 2.2 * near)]
            if len(q) > .0012 * far.size:
                got[m, part] = tuple(float(v) for v in np.median(q, axis=0)[::-1])
    for m, (lit, dark) in P.items():
        if not {(m, "light"), (m, "shadow")} & set(got):
            blind.append(m)
            continue
        words = []
        for part, h in (("light", lit), ("shadow", dark)):
            if not h:
                continue
            z = got.get((m, part))
            if not z:
                words.append(f"no {part} near {h}")
                continue
            d, say_it = differs(cv2, np, rgb(h), z)
            words.append(f"{part} {hexa(z)} fits" if d <= near else f"{part} is {hexa(z)}, should be {h}: {say_it}")
            if d > near:
                off.append(f"{m} in the {part}")
        if (m, "light") in got and (m, "shadow") in got:
            grey = lambda e: .3 * e[0] + .59 * e[1] + .11 * e[2]
            words.append(f"step to the shadow {100 * grey(got[m, 'shadow']) / max(grey(got[m, 'light']), 1):.0f} (should be {100 * grey(rgb(dark)) / max(grey(rgb(lit)), 1):.0f})")
        rows.append(f"  {m}: " + "; ".join(words))
    if left:
        rows.append(f"  measured in the clothes for {opt['place'] if opt.get('place') else 'every day'}. Other clothes, for {', '.join(left)}: --place NAME")
    if blind:
        rows.append(f"  not found: {', '.join(blind)}. Out of the picture, too small, or quite another colour: look, or take a tighter --box")
    # pen and black
    pen, r = look.get("pen", {}), lc.lines(a)
    if pen and r:
        lo, hi = pen["width at 1920"]
        bad = not lo - .2 <= r["mid"] <= hi + .2
        soft = r["soft"] == r["soft"] and r["soft"] > 2.2
        rows.append(f"  pen: {r['mid']:.1f} px, should be {lo:g} to {hi:g}" + (": too " + ("thick" if r["mid"] > hi else "thin") if bad else "") + (" (soft or enlarged picture: reads too thick)" if soft else ""))
        if bad and not soft:
            off.append("the pen")
        if pen.get("widest tenth at most") and r["hi"] > pen["widest tenth at most"] + .3:
            rows.append(f"  pen: the widest tenth is over {r['hi']:.1f} px, at most {pen['widest tenth at most']:g}")
            off.append("the widest lines")
    most = look.get("black at most", {})
    most = most.get(light) if isinstance(most, dict) else most
    if most is not None:
        n = lc.black(whole)[0]
        rows.append(f"  nearly black: {n:.1f} % of the picture, at most {most:g} %" + (": too much" if n > most + .5 else ""))
        if n > most + .5:
            off.append("black")
    if "pose" in opt:
        more, wrong = pose_check(b, k, opt, whole, P, cv2, np)
        rows += more
        off += wrong
    rows.append("This cannot tell: whether it is a good drawing, and whether a colour that fits belongs to this person. Look at the picture beside a good one.")
    good = seen(b, k)[0][0]
    rows.insert(0, f"LOOK: {len(off)} thing{'s' * (len(off) != 1)} off: {', '.join(dict.fromkeys(off))}." if off else "OK: nothing that these numbers can see." if P and len(blind) < len(P) else "LOOK: none of this person's colours was found.")
    return say(rows, f"Now compare with {good}", code=int(rows[0].startswith("LOOK")))


LIMBS = {"upper arm": ("shoulder", "elbow"), "forearm": ("elbow", "wrist"), "thigh": ("hip", "knee"), "shin": ("knee", "ankle")}


def pose_check(b, k, opt, pic, P, cv2, np):
    """Is the pose this person's body, and does the drawing fill it?"""
    p = Path(opt["pose"])
    if not p.is_file():
        stop(f"there is no pose file '{p}'.")
    j = json.loads(p.read_text())
    if "people" not in j or "size" not in j:
        stop(f"'{p}' is no pose of the 3D stage: it has no people.")
    C = cards(b, "characters")[k]
    names = [n for n, q in j["people"].items() if plain(opt.get("person", "")) == plain(n) or "person" not in opt and {plain(n), plain(q.get("who") or "")} & {k, *also(C)}]
    if len(names) != 1:
        stop(f"who in the pose is {k}? Say it with --person. There: {', '.join(j['people'])}.")
    q, rows, off = j["people"][names[0]], [], []
    if q.get("who") and plain(q["who"]) != k and plain(q["who"]) not in also(C) and plain(q["who"]) != plain(numbers(b / "characters" / k / "body.json").get("same as", "")):
        rows.append(f"  body: the pose stands on the body '{q['who']}', not on '{k}'. Take who='{k}' and pose it again")
        off.append("the body in the pose")
    u, J = usual(b, body(b, k), opt), q.get("joints in the room", {})
    if u.get("upper arm") and J:
        L = {n: np.mean([np.linalg.norm(np.subtract(J[f"{s} {x}"], J[f"{s} {y}"])) for s in ("left", "right") if f"{s} {x}" in J and f"{s} {y}" in J]) for n, (x, y) in LIMBS.items() if f"left {x}" in J or f"right {x}" in J}
        bad = [f"{n} {100 * v:.1f} cm, should be {100 * u[n]:.1f}" for n, v in L.items() if abs(v / u[n] - 1) > .03]
        rows.append("  lengths in the pose: " + ("; ".join(bad) if bad else "all as body.json says"))
        off += ["lengths in the pose"] * bool(bad)
    # how much of each part of the posed body has a paint or a line of this person on it
    s, near = pic.shape[1] / j["size"][0], 26
    a = pic.astype(np.int16)
    own = np.zeros(pic.shape[:2], bool)
    for c in [h for v in P.values() for h in v if h]:
        own |= np.abs(a - np.int16(rgb(c)[::-1])).max(2) <= near
    own |= a.max(2) < 70
    own = cv2.morphologyEx(own.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    thin = []
    for n, part in q.get("parts", {}).items():
        if not re.search(r"torso|arm|thigh|shin|leg|calf", n):
            continue
        m = np.zeros(own.shape, np.uint8)
        for ring in part.get("outline", []):
            cv2.fillPoly(m, [np.int32(np.round(np.float32(ring) * s))], 1)
        if m.sum() > 400 and own[m > 0].mean() < .55:
            thin.append(f"{n} {100 * own[m > 0].mean():.0f} %")
    rows.append("  drawing on the pose: " + (f"these parts of the posed body have little of {k}'s paint on them: {', '.join(thin)}. Covered by something, or the drawing left the pose" if thin else "every part of the posed body that is seen has this person's paint on it"))
    off += ["the drawing left the pose"] * bool(thin)
    return rows, off


# ------------------------------------------------------------------ lint
def typed(path):
    """PEOPLE = {...} or dict(...) with numbers in it, from a file of the project, read without running it."""
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
    except (SyntaxError, OSError):
        return {}
    val = lambda v: ast.literal_eval(v)
    def entry(v):
        if isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "dict":
            return {x.arg: val(x.value) for x in v.keywords if x.arg}
        return {val(x): val(y) for x, y in zip(v.keys, v.values)} if isinstance(v, ast.Dict) else {}
    for n in tree.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "PEOPLE" for t in n.targets):
            try:
                v = n.value
                pairs = [(x.arg, x.value) for x in v.keywords] if isinstance(v, ast.Call) else [(val(x), y) for x, y in zip(v.keys, v.values)] if isinstance(v, ast.Dict) else []
                return {k: e for k, e in ((k, entry(y)) for k, y in pairs) if "height" in e}
            except (ValueError, TypeError):
                return {}
    return {}


SECRET = re.compile(r"\b(sk|pk|phc|xi|key|ghp)[-_][A-Za-z0-9]{12,}|\b(?=[A-Za-z]*\d)(?=\d*[A-Za-z])(?=[A-Za-z0-9]*[A-Z])(?=[A-Za-z0-9]*[a-z])[A-Za-z0-9]{18,}\b|[\w.]+@[\w-]+\.\w+")
LENGTH = re.compile(r"\b\d[.,]\d\d ?m\b|\b1\d\d ?cm\b|\b\d{2,3} ?kg\b|\bheads? tall\b", re.I)


def lint(args):
    pos, opt = options(args, ("stage",))
    b, bad, open_ = book(opt), [], []
    say_ = lambda where, text: bad.append(f"{where}: {text}")
    F = card(b / "film.md")
    if not F["title"]:
        say_("film.md", "the first line has no sentence for the look")
    for k in ("what", "frame", "look", "client", "decides"):
        if not of(F, k):
            say_("film.md", f"'{k}:' is missing")
    C, look = cards(b, "characters"), numbers(b / "look.json")
    for k in ("pen", "light"):
        if not look.get(k):
            say_("look.json", f"no {k}")
    if not C:
        say_("characters", "nobody yet: bible.py new-person NAME")
    bodies_, taken = {}, {}
    for k, c in C.items():
        d, w = b / "characters" / k, "characters/" + k
        if not c:
            say_(w, "no card.md")
            continue
        lack = (["the sentence behind the name"] if not c["title"] else []) + (["who"] if not of(c, "who") else [])
        if lack:
            say_(w, "the card does not say: " + ", ".join(lack))
        lack = [x for x in WANTED[1:] if not of(c, x)]
        if lack:
            open_.append(f"{k}: nothing about {', '.join(lack)}")
        if c["lines"] > CARD:
            say_(w, f"the card has {c['lines']} lines, at most {CARD}")
        if c["loose"]:
            say_(w, f"a line without a key is not read: '{c['loose'][0][:60]}'. Begin it with 'key:' or indent it")
        long = [q for q, t in c["rows"] if len(t) > 330]
        if long:
            say_(w, f"too long to be printed whole: {', '.join(long)}. At most 330 characters")
        for q, t in [("title", c["title"]), *c["rows"]]:
            if LENGTH.search(t):
                say_(w, f"'{LENGTH.search(t)[0]}' stands in the card ({q}). Lengths and weight belong into body.json and nowhere else")
        for n in {plain(k), *also(c)}:
            if n in taken:
                say_(w, f"the name '{n}' also belongs to {taken[n]}")
            taken[n] = k
        raw = numbers(d / "body.json")
        if not raw:
            open_.append(f"{k}: no body")
        else:
            wrong = [x for x in raw if x not in BODY + ("drawn", "same as")]
            if wrong:
                say_(w, f"body.json: {', '.join(wrong)} cannot be chosen. Lengths follow from sex, age, height and kg")
            full = {x: v for x, v in body(b, k).items() if x != "drawn"}
            u = usual(b, full, opt)
            if u.get("wrong"):
                say_(w, "body.json: " + u["wrong"])
            twin = next((o for o, v in bodies_.items() if v == full), None)
            if twin and not raw.get("same as"):
                say_(w, f'the same body is typed twice, here and in {twin}. Write {{"same as": "{twin}"}}')
            bodies_[k] = full
            ages = [int(x) for x in re.findall(r"\b(?:is|about|around|,)? ?(\d\d)\b(?= years|,|\.| and)", (of(c, "who") or [""])[0])[:1]]
            if ages and full.get("age") and abs(ages[0] - full["age"]) > 2:
                say_(w, f"the card says {ages[0]} years, body.json {full['age']}. Which one is true?")
        lk = numbers(d / "look.json").get("paint", {})
        if not lk:
            open_.append(f"{k}: no colours")
        for m, v in lk.items():
            if not all(re.fullmatch(r"#?[0-9a-fA-F]{6}", x) for y in (v.values() if isinstance(v, dict) else [v]) for x in ([y] if isinstance(y, str) else y)):
                say_(w, f"look.json: '{m}' is no colour like 7c553c")
        t = (d / "draw.txt").read_text(encoding="utf-8").strip() if (d / "draw.txt").is_file() else ""
        if not t or re.fullmatch(r"\(.*\)", t, re.S):
            open_.append(f"{k}: draw.txt is empty")
        for kind, most in (("good", GOOD), ("bad", BAD)):
            pictures_of(d / kind, most, f"{w}/{kind}", say_)
        if not pictures(b, k, "good"):
            open_.append(f"{k}: no good picture")
        elif not pictures(b, k, "good")[0]["approved by"].lower().startswith("client"):
            open_.append(f"{k}: no yes from the client")
    for k, c in cards(b, "places").items():
        if not c or not c["title"]:
            say_("places/" + k, "no card, or no sentence behind the name")
        if not numbers(b / "places" / k / "measures.json"):
            open_.append(f"{k}: no measures")
        pictures_of(b / "places" / k, 12, "places/" + k, say_)
        if not list((b / "places" / k).glob("*.jpg")):
            open_.append(f"{k}: no picture")
    for r in table(b / "voices.csv"):
        if r.get("who") and not named(b, r["who"], "characters"):
            say_("voices.csv", f"'{r['who']}' has a voice and no card")
    for p in sorted(b.rglob("*")):
        if p.is_file() and p.suffix in (".md", ".json", ".txt", ".csv") and "faults" not in p.relative_to(b).parts:
            m = SECRET.search(p.read_text(encoding="utf-8", errors="ignore"))
            if m:
                say_(str(p.relative_to(b)), f"'{m[0][:5]}...' looks like a key, a private number or an address. It does not belong here")
    near = {q.resolve() for f in list(b.parents)[:3] if f != Path.home() for pat in ("people.py", "scripts/people.py", "scripts/*/people.py", "scripts/*/*/people.py") for q in f.glob(pat)}
    for q in sorted(near):
        T = typed(q)
        diff = [f"{k}: {x} {v.get(x)} there, {bodies_.get(k, {}).get(x)} here" for k, v in T.items() if k in bodies_ for x in dict.fromkeys([*v, *bodies_[k]]) if v.get(x) != bodies_[k].get(x)]
        if T:
            say_(str(q), f"types {len(T)} bodies a second time" + ("; they differ: " + "; ".join(diff[:4]) if diff else "") + ". Let it read characters/*/body.json (references/project-folder.md)")
    rows = [f"LOOK: {len(bad)} thing{'s' * (len(bad) != 1)} to put right."] + ["  " + x for x in bad[:40]] if bad else [f"OK: {len(C)} people, {len(cards(b, 'places'))} places, nothing typed twice, every picture has a reason."]
    if open_:
        rows.append(f"Still open ({len(open_)}), no fault: " + "; ".join(open_[:30]) + (f"; and {len(open_) - 30} more" if len(open_) > 30 else "") + ".")
    return say(rows, "What nobody knows yet stays out of the cards. Ask the client or the artist who drew the person.", code=int(bool(bad)))


def pictures_of(folder, most, where, say_):
    there = {p.name for p in folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")} if folder.is_dir() else set()
    rows = table(folder / "notes.csv")
    if len(there) > most:
        say_(where, f"{len(there)} pictures, at most {most}. Which ones teach the least?")
    note = {r.get("file"): r.get(NOTES[1], "") for r in rows}
    for p in sorted(there):
        if len(note.get(p, "").split()) < 2:
            say_(where, f"{p} has no reason in notes.csv")
        if (folder / p).stat().st_size > HIGH:
            say_(where, f"{p} has {(folder / p).stat().st_size // 1000} KB, at most {HIGH // 1000}. bible.py add makes it small")
    for r in rows:
        if r.get("file") and r["file"] not in there:
            say_(where, f"notes.csv names {r['file']}, which is not there")
        if r.get("approved by") not in ("client", "director", "nobody yet"):
            say_(where, f"{r.get('file')}: approved by '{r.get('approved by')}'. It is client, director or nobody yet")


COMMANDS = {"who": who, "shot": shot, "add": add, "check": check, "lineup": lineup, "lint": lint, "new": new, "new-person": lambda a: new_card(a, "characters"), "new-place": lambda a: new_card(a, "places")}


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        return say([__doc__], "Start with who.")
    if argv[0] not in COMMANDS:
        stop(f"there is no command '{argv[0]}'. There are: {', '.join(COMMANDS)}.")
    return COMMANDS[argv[0]](argv[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
