#!/usr/bin/env python3
"""The studio line: every piece of the film goes through the same stations, and nobody passes a gate because somebody says so. Page: references/line.md

  line.py FILM                         where everything stands: one row for each shot, one letter for each station, and what is open
  line.py round FILM [SHOT ...] [WORDS]    one whole round: the programs measure what is new or changed, small checkers answer one narrow question each, what one of them doubts is asked again, then the orders
  line.py orders FILM [by=kind|by=drawing] [only=GATE,GATE]   one page of work for one helper each, for the first station at which a piece is stopped. Give each to a helper of its own with nothing but "Read PAGE and do exactly what it says."
  line.py back FILM NAME "WORDS"       a helper has handed in the order NAME: measures their shots, keeps their words, writes what comes next at once
  line.py gate FILM SHOT ... [station=NAME] [until=NAME] [only=GATE]    the programs alone, for these shots: for the drawer, before handing in. Costs nothing
  line.py next FILM [FILE ...] [json]  the one thing that comes next: measure, repair, let others look, print, hand over. FILE: only for what this chart, this cast file, this storyboard has to do with. The hooks ask this (guard.py)
  line.py done FILM                    may it be handed over? Refuses while a gate is open or a fault stands, and writes what was checked and by whom: FILM/out/line/report.md
  line.py missed FILM SHOT "WORDS"     the client found something that no gate had named: what did each gate say about this shot? Keeps the words, so that a gate can be made of them (references/line.md)
  line.py hints FILM                   what is only a hint and nobody has answered: a table to fill in, FILM/out/line/hints.csv. A film is not finished before each has an answer: of thirteen bad arms that a client had to find, eight had
                                       been named as hints, and nobody had looked
  line.py verdict FILM GATE KEY yes|no|small ["WHY"]    you have looked at this claim large: is it right? "yes" has it repaired, "no" takes it off the list as long as the piece does not change, "small" lets it stay, seen.
                                       KEY "*": all hints of this gate. Many at once: verdict FILM FILE.csv with the columns gate,key,verdict,why
  line.py worth FILM [FILM2 ...]       which gate was right how often, and what did it cost? Best first, several films added up. Kept in FILM/accounts.json (worth.py)
  line.py list                         every station and every gate, what it finds and who looks

WORDS   those of cards.py (tokens=300000: for the whole round, arms, questions and judges together, light, normal, full, all, model=, effort=, at_once=), only=GATE,GATE   station=NAME   until=NAME: up to this station   free: only the programs, no checkers
Letters  + passed   x fault   ? somebody has to look   o open: new or changed since it was looked at   . not made yet   - left out, with a reason
A gate that is wrong about one piece: FILM/line.json {"waive": {"GATE KEY": "why, in at least four words"}, "off": {"GATE": "why"}}. Every one of them is printed in the report.
A film with a machine of its own says there also how a repair goes: "how": {"drawing": ["first ...", "then ..."], "all": [...]}. These steps stand in the orders instead of ours; {film} {shots} {unit} {skill} are filled in.
The stations and gates are assets/stations/*.json; a program gate is gates/NAME.py: look(material, pieces), or "run": "gates/FILE.py:FUNCTION" -> {key: {"weight": 0 to 3, "say": "one sentence", "numbers": {}, "picture": file}}.
Words of a gate in the table: "looks at": ["charts/{key}.json"] files that open it again when they change; "quick": it takes no time, so it is measured whenever somebody asks; "empty": it also looks
at a film without a shot; "beside": its work need not wait for the drawings; "answered with": a program, because whoever wrote it reads the answer, so neither a verdict nor a "waive" takes it away; "only with": a file of the film without which there is no such gate; "only if": a function of its program that says whether this film has it; "decided": ["watch"] what may stand in the line.json above the film (material.decided), it opens it again too. A result may say "units": ["2-kitchen"], the pieces of work it is about, one order for each.
Ends with 0 = everything passed, 1 = something is open, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import copy
import csv
import json
import os
import re
import shlex
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import bible
import cards
import mode
import owed
import rank
import sharp
import swarm
import viewers
import wait_turn
import worth
from books import alone, write_mine
from material import Material, Piece, Wrong, allowed, decided, newer, read, sha, write

TABLES, MODES = HERE.parent / "assets" / "stations", ("sketch", "normal", "high-res")
ARMS, JUDGE, LEAST = .35, .4, .08                              # so much of a round's tokens the first look at arms, hands and necks may take; so much more their judge costs (measured: .39); with less than this left no further step begins
EARS = "waits for ears"                                        # how a gate begins its "open" when only somebody who can hear, or a program that writes down speech, can close it
UNIT = {"film": "the whole film", "person": "person", "scene": "scene", "shot": "shot", "take": "take", "place": "place", "kind": "all faults of one kind,", "drawing": "the drawing"}


# -------------------------------------------------------------------- the table
def table():
    """-> (stations in their order, {gate id: gate}). A narrow question is a gate too: its form says at which station it stands."""
    T = [read(f) for f in sorted(TABLES.glob("*.json"))]
    if not T or None in T:
        raise Wrong(f"a table in {TABLES} is missing or cannot be read")
    S, G = [s for t in T for s in t.get("stations", ())], {g["id"]: {"kind": "program", **g} for t in T for g in t.get("gates", ())}
    if twice := [n for n, k in Counter([g["id"] for t in T for g in t.get("gates", ())] + list(cards.forms())).items() if k > 1]:
        raise Wrong(f"two gates have the same name: {', '.join(twice)}")
    for n, q in cards.forms().items():
        G[n] = {"id": n, "kind": "narrow", "station": q["station"], "per": q["per"], "class": q.get("class", ""), "finds": q["finds"], "back": q.get("back", q["station"]), "from": q.get("from", "normal"), "needs": q.get("needs", []), "ear": q.get("ear", False), "ask": q["ask"], "each": q.get("each", False), **{k: q[k] for k in ("own films only", "foreign films only") if k in q}}
    order = [s["id"] for s in S]
    for g in G.values():
        for k in "station", "back":
            if g.setdefault("back", g["station"]) and g[k] not in order:
                raise Wrong(f"gate {g['id']}: there is no station {g[k]!r}")
    return S, dict(sorted(G.items(), key=lambda q: order.index(q[1]["station"])))


def words(W):
    out, rest = {"only": [], "station": None, "until": None, "free": False, "by": ""}, []
    for w in W:
        if w.startswith("only="):
            out["only"] += w[5:].split(",")
        elif w.startswith("station="):
            out["station"] = w[8:]
        elif w.startswith("until="):
            out["until"] = w[6:]
        elif w == "free":
            out["free"] = True
        elif w in ("by=kind", "by=drawing"):
            out["by"] = w[3:]
        else:
            rest.append(w)
    theirs = lambda x: "=" in x or x == "all" or x in swarm.ROUNDS      # words for the checkers
    return out, [x for x in rest if theirs(x)], [x for x in rest if not theirs(x)]


def own(M):
    """What the film itself has decided: gates that are off, pieces that are let through. Each with a reason."""
    q = read(M.home / "line.json", {}) or {}
    for k in "waive", "off":
        for n, why in q.get(k, {}).items():
            if not n.strip() or len(str(why).split()) < 4:
                raise Wrong(f'line.json, {k}, {n!r}: a reason of at least four words belongs here, for the report. {"The name is the gate and the piece, as line.py prints them" if k == "waive" else ""}')
            if k == "waive" and (w := table()[1].get(n.split()[0], {}).get("answered with")):
                raise Wrong(f"line.json, waive, {n!r}: whoever wrote this reads the answer, so it is given and not waived: {w} FILM NOTE done|meant \"WORDS\"")
    return q.get("waive", {}), q.get("off", {})


def wanted(M, G, w):
    """The gates that count for this film: its mode, and what it has switched off."""
    level, off = MODES.index(mode.of(M.home)[0]) if M.made else 1, own(M)[1]
    if unknown := (set(w["only"]) | set(off)) - set(G):
        raise Wrong(f"there is no gate {', '.join(sorted(unknown))}. line.py list")
    order = [s["id"] for s in table()[0]]
    for k in "station", "until":
        if w[k] and w[k] not in order:
            raise Wrong(f"there is no station {w[k]}. There are: {', '.join(order)}")
    near = lambda g: not w["until"] or w["until"] in (g["station"], g["back"]) or not g.get("beside") and order.index(g["station"]) < order.index(w["until"])
    return {n: g for n, g in G.items() if near(g) and (g["kind"] != "viewers" or viewers.been(M, n)) and (M.home / g.get("only with", ".")).exists() and MODES.index(g.get("from", "sketch")) <= level and n not in off and (not w["only"] or n in w["only"]) and (not w["station"] or g["station"] == w["station"])
            and fits(M, g)}


def fits(M, g):
    """Can this gate look at such a film at all? Some need storyboards and takes, some are for films of which there is only the file, and some need only what a film with a machine of its own can write itself: the register, or the places of the joints.
    And some say it themselves ("only if")."""
    if "only if" in g and not getattr(cards.program(g["id"]), g["only if"])(M):
        return False
    return not g.get("foreign films only") if M.made else not g.get("own films only") or bool(g.get("register")) and (M.home / "register").is_dir() or bool(g.get("joints")) and M.limbs_known()


def fitting(M):
    return {n: g for n, g in table()[1].items() if fits(M, g)}


def pieces(M, g, shots=()):
    """The pieces of a gate, each with the fingerprint of everything this gate looks at."""
    if g["kind"] == "viewers":                                 # every claim is a piece of its own: one shot may have three, and one of them may be wrong
        return [p for p in viewers.pieces(M, g["id"]) if not shots or set(shots) & set(p.shots)]
    P = M.pieces(g["per"], shots)
    if not P and g["per"] == "film" and g.get("empty"):
        P = [Piece("film", [], "no shot yet")]
    more = above(M, g)
    for p in P if g.get("looks at") or more else ():
        files = {f for k in g.get("looks at", ()) for f in M.home.glob(k.replace("{key}", p.key).replace("{who}", p.about.get("who", "-")))}
        p.print = sha(p.print, [[f.name, M._content(f)] for f in sorted(files)], *more)
    return P


def above(M, g):
    """What a gate looks at that stands outside the film: an answer that was given once for the whole series, in the line.json above it, the first page of the bible, the numbers of the style."""
    out = []
    for k in g.get("decided", ()):
        v, f = decided(M.home, k)
        out += [v] if f and f.name == "line.json" else []
        out += [M._content(page)] if k == "bible" and (page := bible.first_page(M.home)) else []
        out += [M._content(q) for q in map(M.style_file, ("profile.json", "hands.json")) if q] if k == "style" else []
    return [out] if out else []


def there(M, g, p):
    """Is everything there that this gate has to look at?"""
    for k in g.get("needs", ()):
        if k == "places" and M.made and not all(any((M.home / "places" / f"{M.shot(s)['place']}{e}").exists() for e in (".py", ".json", ".png")) for s in p.shots if M.shot(s)["place"]):
            return False
        if k == "takes" and not all(M.take_file(t).exists() for s in p.shots for _, t in M.shot(s)["every"]) or k == "table" and M.made and not (M.home / "film.json").exists() \
                or k == "print" and not (printed(M) and all(shown(M, s) for s in p.shots)):
            return False
    return True


def printed(M):
    """The finished film, if there is one: the newest file that has as many pictures as the table. A clip of two shots is not the film."""
    if "_print" not in M.__dict__:
        import filmcheck
        F = [M.movie] if not M.made else sorted((f for f in (M.home / "out").glob("*.mp4") if not f.name.startswith(("preview", "sketch"))), key=lambda f: -f.stat().st_mtime)
        n = sum(s["n"] for s in M.shots()) if M.made and F else 0
        M._print = next((f for f in F if f.exists() and (not n or abs(filmcheck.Source(f).count - n) <= 1)), None)
    return M._print


def shown(M, s):
    """Does the printed film show this shot as it is now? If the strip has the stamp of today, yes. Otherwise (another version of the skill, a film from somewhere else) six pictures are drawn and laid beside the print."""
    if not M.made:
        return True
    f, known = printed(M), M.__dict__.setdefault("_shown", read(M.out / "shown.json") or {})
    k = sha(M._shot_print(M.shot(s)), file_mark(M, f))
    if known.get(s, [""])[0] != k:
        T = sorted((M.home / "out" / "strips").glob(f"{s}_*.txt"), key=lambda t: t.stat().st_mtime)
        same = bool(T) and T[-1].stat().st_mtime <= f.stat().st_mtime + 2 and T[-1].read_text() == M.machine.stamp(M.machine.shot(s), int(T[-1].stem.rpartition("_")[2]))
        known[s] = [k, same or _alike(M, s, f)]
        write_mine(M.out / "shown.json", {k: r for k, r in known.items() if k != s}, known)
    return known[s][1]


def _alike(M, s, f):
    import cv2
    import filmcheck
    import numpy as np
    q = M.shot(s)
    F = sorted({round((q["n"] - 1) * i / 5) for i in range(6)})
    now, then = M.pictures([(s, x) for x in F], 480), filmcheck.Source(f).grab([q["first"] + x for x in F], 480)
    for x in F:
        a, b = now[s, x], then.get(q["first"] + x)
        if b is None or (np.abs(cv2.blur(a, (5, 5)).astype(np.int16) - cv2.blur(b, (5, 5))).max(2) > 24).mean() > .001:
            return False
    return True


def mark(M, g, p):
    """What a program's result holds for. A gate that measures the print: for this file too. A gate with "with": "film" looks at the other shots as well."""
    more = []
    if g["kind"] == "program" and "print" in g.get("needs", ()) and (f := printed(M)):
        more.append(file_mark(M, f))
    if g["kind"] == "program" and (p_ := HERE / "gates" / Path(g.get("run", g["id"]).partition(":")[0].removesuffix(".py")).with_suffix(".py").name).exists():
        more.append(M.__dict__.setdefault("_gates", {}).setdefault(p_.name, sha(p_.read_bytes())))      # a gate that was improved looks again
    if g["kind"] == "program" and M.made and set(g.get("needs", ())) & {"takes", "table", "places", "print"}:      # what the film machine makes of the table: a machine that was repaired is measured anew, and so is a room that got another sound
        more.append(M.__dict__.setdefault("_engine", sha([f.read_bytes() for f in [HERE / "register.py", *sorted((HERE / "night").glob("*.py"))] if "test" not in f.name], [M.about.get(k) for k in ("rooms", "beds", "music")])))
    if g["kind"] == "program" and g.get("tools"):              # what it measures with lies in other files: a ruler that was repaired there measures anew too
        more.append(M.__dict__.setdefault("_tools", {}).setdefault(g["id"], sha([(HERE / f).read_bytes() for f in g["tools"]])))
    if g.get("drawn") and M.made:                              # the drawings themselves, and what the shot excuses: the print of a "cast" is its file in cast/ and nothing else, so a person drawn anew in people/ had kept the old result
        more.append([[s, M._own_drawings(M.shot(s), p.about.get("who")), M.shot(s)["row"].get("meant")] for s in p.shots])
    if g.get("register") and not M.made:
        more.append([M._content(M.home / "register" / f"{s}.json") for s in p.shots])
    if g.get("hears"):                                         # what others were asked about this shot, and whether they have been there
        A = asked_in(M)
        more.append([A["any"], [[s in A["shots"], sorted(A["been"] & {q.key for q in M.pieces("person", [s])})] for s in p.shots]])
    if g["kind"] == "program" and g.get("with") == "film":
        more.append(M.__dict__.setdefault("_whole", [q.print for q in M.pieces("shot")]))
    return sha(p.print, more) if more else p.print


def file_mark(M, f):
    """The fingerprint of a movie by its content, quickly: its length and sixty-four samples."""
    known = M.__dict__.setdefault("_marks", {})
    if f not in known:
        n = f.stat().st_size
        with open(f, "rb") as h:
            known[f] = sha(n, [h.read(65536) for k in range(64) if h.seek(n * k // 64) is not None])
    return known[f]


# -------------------------------------------------------------------- looking
def results(M, n):
    if n in M.__dict__.get("fresh", {}):
        return M.fresh[n]
    return read(M.out / "gates" / f"{n}.json") or {}


def heard(M, n, g):
    """The results of a gate after somebody has looked at them (verdict): a "no" is no fault any more, a "small" only a remark. For this piece as it was then. What the checkers say must be the same too: a second claim about the same piece has not
    been looked at by anybody. A program may say its sentence with another number because another shot has changed. What viewers without a list say is only a remark, and a "yes" makes a fault of it."""
    R, V = results(M, n), {v["key"]: v for v in cards.verdicts(M.home) if v["gate"] == n}      # the last word about a piece counts
    now = {p.key: p.print for p in pieces(M, g)} if V else {}
    for k, v in V.items():
        if v["verdict"] != "yes" and (r := R.get(k)) and now.get(k) == v["print"] and (g["kind"] == "program" or r["say"] == v["claim"]):
            R = {**R, k: {**r, "weight": 0 if v["verdict"] == "no" else min(1, r["weight"]), "answered": v["why"] or v["verdict"]}}
        elif v["verdict"] == "yes" and (r := R.get(k)) and r["weight"] == 1 and now.get(k) == v["print"] and (g["kind"] == "program" or r["say"] == v["claim"]):      # a hint that is right is a fault
            R = {**R, k: {**r, "weight": 2, "answered": v["why"] or "yes"}}
    if V:
        R = {k: _parts(r, V) if r.get("parts") and now.get(k) == r.get("print") else r for k, r in R.items()}
    return R


def _parts(r, V):
    """A piece with an answer for each of its parts (the hands of one person): it is answered when all of them are"""
    Q = {}
    for k, q in r["parts"].items():
        v = V.get(k)
        if v and v["print"] == r["print"] and v["claim"] == q["say"] and q["weight"] == 1:
            q = {**q, "weight": {"yes": 2, "small": 1, "no": 0}[v["verdict"]], "answered": v["why"] or v["verdict"]}
        Q[k] = q
    if not (some := [q for q in Q.values() if "answered" in q]):
        return r
    left = [q for q in Q.values() if q["weight"] == 1 and "answered" not in q]
    worst = max(q["weight"] for q in Q.values())
    say = "; ".join(dict.fromkeys(q["say"] for q in (Q.values() if worst < 1 else [q for q in Q.values() if q["weight"] == worst and (worst > 1 or not left or q in left)])))[:600]
    return {**{x: y for x, y in r.items() if x != "answered"}, "parts": Q, "weight": worst, "say": say, **({} if left else {"answered": "; ".join(q["answered"] for q in some)})}


def asks_arms(M):
    """Do the checkers of arms, hands and necks look at this film at all?"""
    return "swarm" in wanted(M, table()[1], words([])[0]) and bool(swarm.ROUNDS[swarm.settings(M.home, [])[0]["level"]])


def asked_in(M):
    """About whom has somebody been asked? {"been": people whom the swarm has gone through, "asked": those of them about whom a checker has answered, "shots": shots with one question at least about whoever is in them, "any": has any narrow question been answered in this film}"""
    F = sorted((M.out / "gates").glob("*.json"))
    stamp = [(f.name, f.stat().st_mtime_ns) for f in F]
    if M.__dict__.get("_asked_in", (None,))[0] != stamp:
        G, P = table()[1], {p.key: p for p in M.pieces("person")}
        R = {k: r for k, r in results(M, "swarm").items() if k in P and r.get("print") == P[k].print and not r.get("open")}
        by = lambda r: "checker" in str(r.get("by"))
        asked, any_, shots = {k for k, r in R.items() if by(r)}, False, set()
        shots |= {P[k].shots[0] for k in asked}
        for n, g in G.items():
            if g["kind"] != "narrow" or n + ".json" not in {f.name for f in F}:
                continue
            for k, r in results(M, n).items():
                if not by(r):
                    continue
                any_ = True
                if g["per"] in ("person", "shot", "take"):     # a question about a cut, a line or a scene is none about the people of a shot
                    shots |= set(r.get("shots", ()))
                if g["per"] == "person" and k in P:
                    asked.add(k)
        M.__dict__["_asked_in"] = stamp, {"been": set(R), "asked": asked, "shots": shots, "any": any_}
    return M.__dict__["_asked_in"][1]


def three(M, G):
    """The three numbers that belong together, in one sentence (sharp.py): confirmed faults per 100, planted faults found, people nobody was asked about"""
    A, Q = worth.account(M, {n: g for n, g in G.items() if g["kind"] in ("narrow", "swarm")}, lambda n: results(M, n)), asked_in(M)
    P = M.pieces("person")
    silent = [s for s in dict.fromkeys(p.shots[0] for p in P) if s not in Q["shots"]]
    return sharp.sentence(sum(q["looked"] for q in A.values()), sum(q["kept"] for q in A.values()), sharp.sums([M.home / "out" / "swarm", cards.folder(M.home), M.out / "rank"]), sum(p.key not in Q["asked"] for p in P), len(P), silent)


def last_look(M):
    """Before a film goes out: three pictures of every scene at full size, and the worst fault in them is named in words. "Nothing" needs a reason. -> [scenes nobody has looked at since they changed], the table, [what was said]"""
    import cv2
    import filmcheck
    film, d = printed(M), M.out / "last-look"
    if film is None:
        return [], None, []
    d.mkdir(parents=True, exist_ok=True)
    f, S = d / "worst.csv", {p.key: p for p in M.pieces("scene")}
    try:
        with open(f, encoding="utf-8-sig", newline="") as h:
            said = {r["scene"]: r for r in csv.DictReader(h) if r.get("scene")}
    except (OSError, UnicodeDecodeError):
        said = {}
    weak, rows, left = [q[0] for q in rank.book(M).get("order", ())], [], []
    for n, p in S.items():
        r = said.get(n)
        if not r or r.get("print") != p.print:                 # the three weakest of the ranking if there is one, else the ones that stand longest
            mine = sorted((M.shot(s) for s in p.shots), key=lambda s: (weak.index(s["shot"]) if s["shot"] in weak else 9999, -s["n"]))
            at = [(s["shot"], s["first"] + s["n"] // 2) for s in mine[:3]]
            for k in range(3 - len(at)):                       # a scene of one or two shots: further moments of the longest
                at.append((mine[0]["shot"], mine[0]["first"] + mine[0]["n"] * (k + 1) // 4))
            got = filmcheck.Source(film).grab(sorted({a for _, a in at}), 1920)
            files = [cv2.imwrite(str(g), got[a], [cv2.IMWRITE_JPEG_QUALITY, 93]) and str(g) for s, a in at if got.get(a) is not None for g in [d / f"{n}-{s}-{a}.jpg"]]
            r = {"scene": n, "pictures": " ".join(Path(x).name for x in files if x), "worst fault": "", "print": p.print}
        rows.append(r)
        if len(str(r.get("worst fault") or "").split()) < 3:
            left.append(n)
    with open(f, "w", encoding="utf-8", newline="") as h:
        c = csv.DictWriter(h, ["scene", "pictures", "worst fault", "print"], extrasaction="ignore")
        c.writeheader()
        c.writerows(rows)
    return left, f, [f"Scene \"{r['scene']}\": {r['worst fault'].strip()}" for r in rows if r["scene"] not in left]


def unanswered(faults):
    """Hints about which nobody has said yes, no or small."""
    return [q for q in faults if q[0] == 1 and not q[3].get("answered")]


def named_before(old, new):
    """How often this piece was named and then changed. Without it a gate whose faults were all repaired would look as if it had never found one (worth.py)."""
    n = old.get("was", 0) + (old.get("weight", 0) > 0 and old.get("say") != new.get("say"))
    return {"was": n} if n else {}


def one(home, name, shots):
    """One program gate, in a process of its own: what has changed since it looked is measured again."""
    M = Material(home)
    g = table()[1][name]
    was = read(M.out / "gates" / f"{name}.json") or {}
    todo, R = look(M, name, g, shots)
    keep = {p.key for p in pieces(M, g)}
    write_mine(M.out / "gates" / f"{name}.json", was, {k: r for k, r in R.items() if k in keep}, indent=0)
    return len(todo)


def look(M, name, g, shots=()):
    P, R = pieces(M, g, shots), results(M, name)
    todo = [p for p in P if (R.get(p.key, {}).get("print") != mark(M, g, p) or R[p.key].get("open")) and there(M, g, p)]      # an open one waits for something that may have come
    if todo:
        file, _, what = g.get("run", name).partition(":")      # "gates/printed.py:stands" is the function stands of that file
        got = getattr(cards.program(file.removesuffix(".py").split("/")[-1]), what or "look")(M, todo)
        for p in todo:
            q = got.get(p.key) or {}
            R[p.key] = {**named_before(R.get(p.key, {}), q), "weight": int(q.get("weight", 0)), "say": q.get("say", ""), "numbers": q.get("numbers", {}), "picture": str(q.get("picture") or ""), "back": q.get("back", g["back"]), "print": mark(M, g, p),
                        "shots": q.get("shots", p.shots), "by": "program", **{x: q[x] for x in ("units", "open") if x in q}}
    return todo, R


def saved(home):
    """What the client has saved as a file on the screening page comes in before anything is judged. Nobody has to know that it lies in the folder for downloads."""
    out = Path(home) / "out" / "screening"
    if (out / "made.json").is_file():
        import screening
        for said in screening.gather(out):
            print(f"   {said}")


def refresh(M, G):
    """The quick gates, measured now and kept in the memory: where a film stands is true without a round, and asking leaves no result in its folder."""
    for n, g in G.items():
        if g.get("quick"):
            M.__dict__.setdefault("fresh", {})[n] = look(M, n, g)[1]


def programs(M, G, shots, at_once=0):
    """All program gates, a few at a time, each in its own process: one that breaks stops nobody else."""
    names = [n for n, g in G.items() if g["kind"] == "program"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    def go(n):
        r = subprocess.run([sys.executable, "-B", str(HERE / "line.py"), "_one", str(M.home), n, *shots], capture_output=True, text=True, env=env)
        return n, r.returncode, (r.stdout.strip().splitlines() or [""])[-1], r.stderr.strip()[-400:]
    broken = []
    with ThreadPoolExecutor(at_once or wait_turn.crew(4)) as pool:
        for n, code, said, err in pool.map(go, names):
            if code:
                broken.append(n)
                print(f"   gate {n} CANNOT RUN: {said or err}")
    return broken


def stops(M):
    """Shots that are drawn or planned again anyway: nobody looks at them now. A voice that is missing stops no question about a drawing."""
    S, G = table()
    last = max([i for i, s in enumerate(S) if s.get("unit") == "take"], default=len(S))
    early = {s["id"] for s in S[:last + 1]}
    return {s for n, g in G.items() for r in heard(M, n, g).values() if r["weight"] > 2 and r["say"] and (r.get("back") or g["back"]) in early for s in r.get("shots", ())}


class Purse:
    """What one round may spend, everybody together: arms, narrow questions, second lookers and judges. Every folder with pages keeps in spent.json what it has really cost.
    Counted step by step, a round with 250,000 allowed used 331,000 for the arms alone, and the narrow questions were never asked."""

    def __init__(s, M, W):
        s.M, s.most = M, int(swarm.settings(M.home, W)[0]["tokens"])
        s.began = s.paid()

    def paid(s):
        import who
        return sum(q.get("tokens", 0) for d in (s.M.home / "out" / "swarm", cards.folder(s.M.home), who.folder(s.M), s.M.out / "rank") for q in (read(d / "spent.json") or {}).values())

    def used(s):
        return s.paid() - s.began

    def left(s):
        return max(0, s.most - s.used())


def checkers(M, G, shots, W, purse=None):
    """One round after the other: the swarm has one folder for each film, and two rounds in it at once would take each other's pictures and answers away."""
    if "swarm" not in G:
        return
    f = M.out / "swarm.lock"
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        with alone(f, wait=False):
            return _checkers(M, G, shots, W, purse)
    except BlockingIOError:
        print("   another round is looking at arms, hands and necks of this film: this one waits for it", flush=True)
    with alone(f):
        return _checkers(M, G, shots, W, purse)


def _checkers(M, G, shots, W, purse=None):
    """The swarm: arms, hands and necks of everybody whose drawings nobody has looked at yet. Its faults.csv becomes the results of the gate "swarm"."""
    purse = purse or Purse(M, W)
    if "swarm" not in G:
        return
    s, rest = swarm.settings(M.home, W)
    if not swarm.ROUNDS[s["level"]]:
        return print("   the checkers are off in this film: nobody looks at arms, hands and necks")
    g, R, stopped = G["swarm"], results(M, "swarm"), stops(M)
    P = [p for p in pieces(M, g, shots) if there(M, g, p) and not stopped & set(p.shots)]
    todo = [p for p in P if R.get(p.key, {}).get("print") != p.print or R[p.key].get("open")]
    if not todo:
        return
    d, names = M.home / "out" / "swarm", sorted({x for p in todo for x in p.shots})
    if (d / "people.csv").exists():                            # a shot whose pictures are there and whose drawings have not changed need not be painted once more
        names = sorted({x for p in todo for x in p.shots if R.get(p.key, {}).get("print") != p.print})
    if names or not (d / "people.csv").exists():
        if M.made:
            swarm.film(d, M.home, names)
        else:                                                  # the film has a machine of its own, and that has written down where the joints are
            import who
            who.to_swarm(M, names)
    was = dict(R)
    if not swarm.read(d / "joints.json") and M.made:           # everybody here is drawn flat: there is nothing to cut out. They are asked about whole (gate unmeasured), and the round goes on
        R.update(swarm.told(d, todo, g["back"]))
        keep = {p.key for p in pieces(M, g)}
        return write_mine(M.out / "gates" / "swarm.json", was, {k: r for k, r in R.items() if k in keep}, indent=0)
    swarm.make(d, {**s, "tokens": int(purse.left() * (ARMS if any(g["kind"] == "narrow" for g in G.values()) else 1 / (1 + JUDGE)))})
    if any(read(d / "answers" / f"{f.stem}.json") is None for f in (d / "tasks").glob("*.md")):
        swarm.run(d, s)
    if (d / "asked.json").exists() and read(d / "asked.json"):
        swarm.judge(d)
        if any(read(d / "answers" / f"{f.stem}.json") is None for f in (d / "tasks").glob("claims-*.md")):      # what they named goes to the stronger reader first
            swarm.run(d, s)
            swarm.judge(d)
    R.update(swarm.told(d, todo, g["back"]))
    keep = {p.key for p in pieces(M, g)}
    write_mine(M.out / "gates" / "swarm.json", was, {k: r for k, r in R.items() if k in keep}, indent=0)


def questions(M, G, shots, W, purse=None):
    """The narrow questions: make, run, judge, and once more for what only one checker named."""
    purse = purse or Purse(M, W)
    mine = [n for n, g in G.items() if g["kind"] == "narrow"]
    if not mine:
        return
    stopped = stops(M)
    ready = [s["shot"] for s in M.shots() if s["shot"] not in stopped and (not shots or s["shot"] in shots)]
    if not ready:
        return print("   no question to the checkers yet: every shot is stopped at a program")
    if not M.made and any(G[n]["per"] == "person" or n in ("space", "doing") for n in mine):      # who is where? Only a film of this skill knows it by itself
        import who
        s, _, at = who.words(M.home, W)
        if swarm.ROUNDS[s["level"]] and who.make(M, ready, at, purse.left()) == 0 and swarm.run(who.folder(M), s) < 2:
            who.take(M)
            M = Material(M.home)
    before = None
    for turn in range(4):                                      # one checker, a second one for what he names, the judge for what both name
        if purse.left() < LEAST * purse.most:
            print(f"   {purse.used():,} of the {purse.most:,} tokens of this round are used. What nobody has looked at yet comes with the next round")
            break
        cards.make(M.home, [f"only={','.join(mine)}", *W, f"tokens={purse.left()}", *ready], M)
        ears = [x for x, _ in cards.ears(M.home)]
        if not any(read(cards.folder(M.home) / "answers" / f"{f.stem}.json") is None for f in (cards.folder(M.home) / "tasks").glob("*.md")) and ears in ([], before):
            break
        before = ears
        if cards.run(M.home, W) == 2:
            break
        cards.judge(M.home, quiet=True)
    enter(M, G, mine, ready)


def kept(M, G, shots):
    """What the checkers have answered already, also if somebody has started them by hand (cards.py run, swarm.py run) and no round has listened. It costs nothing, so every round does it, a free one too."""
    book, d = read(cards.folder(M.home) / "book.json") or {}, M.home / "out" / "swarm"
    if mine := [n for n, g in G.items() if g["kind"] == "narrow" and any(c["seen"] or c.get("pages") for c in book.get(n, {}).values())]:
        enter(M, G, mine, [s["shot"] for s in M.shots() if not shots or s["shot"] in shots])
    if "swarm" in G and read(d / "asked.json") and (d / "faults.csv").exists():
        R, P, f = results(M, "swarm"), [p for p in pieces(M, G["swarm"]) if there(M, G["swarm"], p)], d / "prints.json"
        told = {k: r for k, r in swarm.told(d, P, G["swarm"]["back"]).items() if not r["by"].startswith("nobody")}      # whom nobody was asked about stays open
        before, last = read(f) or {}, max([a.stat().st_mtime for a in (d / "answers").glob("*.json")] or [0])
        then = dict(before)
        if not f.exists() or f.stat().st_mtime < last:         # new answers hold for the pictures that lie there now. What is drawn anew afterwards is open again, whatever was said about it before
            here = {r["picture"] for r in swarm.rows(d)}
            now = {(n.rpartition("_")[0], b["person"]) for b in read(d / "asked.json") if b["picture"] in here for n in (b["picture"], *b["also"])}
            then.update({p.key: p.print for p in P if p.key in told and (p.key not in then or (p.shots[0], p.about["who"]) in now)})
            write_mine(f, before, then)
        was = dict(R)
        R.update({p.key: told[p.key] for p in P if p.key in told and then.get(p.key) == p.print and R.get(p.key, {}).get("print") != p.print and (not shots or p.shots[0] in shots)})
        write_mine(M.out / "gates" / "swarm.json", was, R, indent=0)


def enter(M, G, mine, ready):
    """What the checkers have answered so far becomes the results of these gates."""
    found = cards.judge(M.home, quiet=True)
    prints = {n: {p.key: p for p in M.pieces(G[n]["per"])} for n in mine}
    book, none, rest = read(cards.folder(M.home) / "book.json") or {}, read(cards.folder(M.home) / "none.json") or {}, cards.resting(M)
    for n in mine:
        R = defaultdict(lambda: {"weight": 0, "say": "", "picture": "", "numbers": {}, "cards": 0, "open": 0})
        for k, r in found.get(n, {}).items():
            p = prints[n].get(r["piece"])
            if p is None or r["print"] != p.print:
                continue
            q = R[r["piece"]]
            q.update(print=p.print, shots=p.shots, back=G[n]["back"], by=r["by"])
            q["cards"] += 1
            q["open"] += r["ok"] is None
            if r["weight"] and G[n].get("each") and any(a.get("grade") for a in G[n]["ask"]):      # two hands are two answers
                q.setdefault("parts", {})[k] = {x: r[x] for x in ("weight", "say", "picture")}
            if r["weight"] >= max(1, q["weight"]):
                q.update(weight=r["weight"], picture=r["picture"], say=r["say"] if r["weight"] > q["weight"] else f"{q['say']}; {r['say']}"[:600])
        for c in book.get(n, {}).values() if n not in rest else ():      # some cards of this piece were answered and others not, they did not fit into the tokens or their answer was missing: it has not passed yet
            if not c["seen"] and c["piece"] in R and c["print"] == R[c["piece"]].get("print") and not R[c["piece"]]["open"]:
                R[c["piece"]]["open"] = f"{EARS}: {cards.folder(M.home) / 'listen.html'}" if G[n].get("ear") else "not all of its cards have been looked at yet"
        asked = {c["piece"] for c in book.get(n, {}).values()}
        for p in M.pieces(G[n]["per"], ready) if n in book else ():      # its program has looked at this piece as it is now and found nothing that one could ask about: that is an answer. A piece that nobody has given to the program stays open
            if p.key not in asked and none.get(n, {}).get(p.key) == p.print and there(M, G[n], p):
                R[p.key].update(print=p.print, shots=p.shots, back=G[n]["back"], by="nothing to ask")
            elif G[n].get("ear") and p.key not in R and p.key in asked:
                R[p.key].update(print=p.print, shots=p.shots, back=G[n]["back"], by="nobody", open=f"{EARS}: {cards.folder(M.home) / 'listen.html'}")
        was = read(M.out / "gates" / f"{n}.json") or {}
        write_mine(M.out / "gates" / f"{n}.json", was, {**{k: v for k, v in was.items() if k in prints[n]}, **R}, indent=0)


# -------------------------------------------------------------------- where everything stands
def standing(M, S, G):
    """-> {shot: {station: letter}}, [(weight, gate, key, result)] of what stands, [(gate, key, why)] of what is open"""
    waive, rows, faults, open_ = own(M)[0], {s["shot"]: {x["id"]: " " for x in S} for s in M.shots()}, [], []
    rank, used, rest = " -+.o?x", set(), cards.resting(M)
    for n, g in G.items():
        R = heard(M, n, g)
        for p in pieces(M, g):
            r, name, now = R.get(p.key), f"{n} {p.key}", mark(M, g, p)
            if name in waive:
                used.add(name)
                c = "-"
            elif not there(M, g, p):
                c = "."
                open_.append((n, p.key, "waits for the print, or the print is older than the drawings (night.py print)" if "print" in g.get("needs", ()) else "waits for what is not made yet"))
            elif n in rest and p.key not in rest[n][1] and (r is None or r.get("print") != now or str(r.get("open")).startswith(EARS)):
                c = "-"                                        # the question rests: its sample found next to nothing (cards.earns)
            elif r is None or r.get("print") != now or r.get("open"):
                c = "o"
                open_.append((n, p.key, "new or changed" if not r or r.get("print") != now else r["open"] if isinstance(r["open"], str) else "nobody has looked everywhere yet" if n == "swarm" else "one checker doubts it"))
            else:
                c = "+?xx"[r["weight"]]
            if c not in "-." and r and r.get("print") == now and r["weight"]:      # what was found stands, also while somebody still looks at the rest
                faults.append((r["weight"], n, p.key, r))
                c = "o" if c == "o" and r["weight"] < 2 else "+?xx"[r["weight"]]
            for s in p.shots:
                if g["per"] not in ("film", "mix") and rank.index(c) > rank.index(rows[s][g["station"]]):
                    rows[s][g["station"]] = c
    if lost := set(waive) - used:
        print(f"   line.json lets through what does not exist: {', '.join(sorted(lost)[:6])}")
    return rows, sorted(faults, key=lambda q: (-q[0], list(G).index(q[1]))), open_


def lent(M):
    """Who outside may have this film, who has allowed it, and where that stands."""
    by = defaultdict(list)
    for k, may in ("watch", "watch it"), ("ears", "hear its voices"):
        who, said, f = allowed(M.home, k)
        if f:
            by[who, said, f].append(may)
    return [f"{who or 'nobody outside'} may {' and '.join(may)}: \"{said}\" ({'about.json of this film' if f == M.home / 'about.json' else f'{f}, for every film below it'})" for (who, said, f), may in by.items()]


def show(M, S, G, most=14):
    refresh(M, G)
    rows, faults, open_ = standing(M, S, G)
    print(f"{M.about.get('title', M.home.name)}: {len(rows)} shots, mode {mode.of(M.home)[0] if M.made else 'a foreign film'}" + "".join(f"\n  {x}" for x in lent(M)))
    print("shot    " + "  ".join(s["id"][:7].ljust(7) for s in S))
    for k, r in rows.items():
        if any(c not in " +-" for c in r.values()) or len(rows) < 30:
            print(f"{k[:7]:8}" + "  ".join(r[s["id"]].center(7) for s in S))
    good = sum(all(c in " +-" for c in r.values()) for r in rows.values())
    print(f"{good} of {len(rows)} shots have passed everything. {sum(w > 1 for w, *_ in faults)} faults, {sum(w == 1 for w, *_ in faults)} to look at, {len(open_)} open")
    for w, n, k, r in faults[:most]:
        print(f"  {'FAULT' if w > 1 else 'look '} {G[n]['station']}/{n} {k}: {r['say'][:230]}" + (f"   {r['picture']}" if r.get("picture") else ""))
    if len(faults) > most:
        print(f"  ... {len(faults) - most} more: line.py orders {M.home.name}")
    for n, q in Counter((n, why) for n, _, why in open_).most_common(8):
        print(f"  open {n[0]}: {q} pieces, {n[1]}")
    for n, (say, _) in cards.resting(M).items():
        if n in G:
            print(f"  {say}")
    return rows, faults, open_


# -------------------------------------------------------------------- the order of the work
STEPS = {"measure": "the programs have not measured it since it changed", "repair": "faults stand", "look": "nobody who did not draw it has looked at it since it changed", "answer": "hints stand to which nobody has said yes, no or small", "print": "everything has passed, it can be printed",
         "judge the print": "the print has not been looked at", "hand over": "everything has passed"}


def touched(M, files):
    """The shots a file belongs to: a chart or a take by the movement, a cast file by the person, a place by the room, a storyboard by its scene. A file that belongs to nothing one can name: all shots."""
    out = set()
    for f in files:
        kind, _, rest = str(f).partition("/")
        name = Path(rest).name.partition(".")[0]
        mine = [s["shot"] for s in M.shots() if kind in ("charts", "takes") and name in [t for _, t in s["every"]] or kind in ("cast", "people") and name in s["people"] or kind == "places" and name in (s["place"], s["room"])]
        if kind == "boards":                                   # shot 203 is the third one of the second storyboard
            mine = [s["shot"] for n, (g, _) in enumerate(M.boards(), 1) if Path(g).name == Path(rest).name for s in M.shots() if s["shot"][:-2] == str(n)]
        out |= set(mine or [s["shot"] for s in M.shots()])
    return out


def glance(home, files=()):
    """Where the film stands and the ONE step that comes next. Always in this order: what is new is measured, faults are repaired, others look, what they name is repaired, and round again; then it is printed, and the print is
    looked at the same way. files: only what they have to do with. Asks nobody and costs nothing. -> {"step": .., "why": .., "do": a command, "shots": the shots it is about, "faults": [..], "measure": [..], "look": [..], "of": shots, "passed": shots}"""
    M = Material(home)
    S, G = table()
    G = wanted(M, G, words([])[0])
    refresh(M, G)
    rows, faults, open_ = standing(M, S, G)
    where = {(n, p.key): list(p.shots) for n, g in G.items() for p in pieces(M, g)} if open_ else {}
    if files:                                                  # a piece that is about the whole film is nobody's in particular
        mine = touched(M, files)
        own_ = lambda S_: S_ and set(S_) & mine and (len(S_) <= 2 or len(S_) < len(rows))
        faults, open_, rows = [q for q in faults if own_(q[3]["shots"])], [q for q in open_ if own_(where.get(q[:2]))], {s: r for s, r in rows.items() if s in mine}
    later = lambda why: why.startswith("waits for the print")
    kind = lambda n: "measure" if G[n]["kind"] == "program" else "look"
    never = lambda n, why: why.startswith((EARS, "waits for what is not made yet")) or kind(n) == "measure" and why != "new or changed"      # measured, and it waits for another repair
    q = {"of": len(rows), "passed": sum(all(c in " +-" for c in r.values()) for r in rows.values()), "faults": [{"gate": n, "key": k, "say": r["say"], "shots": r["shots"], "picture": r.get("picture", ""), "station": r.get("back") or G[n]["back"], "answered with": G[n].get("answered with", "")}
         for w, n, k, r in faults if w > 1], "measure": [], "look": [], "after the print": [], "waits": [f"{n} {k}: {why}" for n, k, why in open_ if never(n, why) and not later(why)],
         "hints": [{"gate": n, "key": k, "say": r["say"], "shots": r["shots"], "picture": r.get("picture", "")} for w, n, k, r in unanswered(faults)]}
    for n, k, why in open_:
        if later(why) or not never(n, why):
            q["after the print" if later(why) else kind(n)].append([n, k, where.get((n, k), [])])
    printed_ = [n for n, g in G.items() if "print" in g.get("needs", ())]
    of = lambda L: [s for s in rows if any(s in x[2] for x in L)]
    first = [x for x in q["measure"] + q["look"] if x[0] not in printed_]
    step = ("measure" if any(x in q["measure"] for x in first) else "repair" if q["faults"] else "look" if first else "answer" if q["hints"] else "print" if q["after the print"] else "judge the print" if q["measure"] or q["look"] else "hand over") if rows else "repair"
    L = {"measure": [x for x in first if x in q["measure"]], "look": first, "print": q["after the print"], "judge the print": q["measure"] + q["look"]}.get(step, [])
    f = shlex.quote(str(M.home))
    cel = f"{shlex.quote(str(M.home / 'cel'))} " if (M.home / "cel").exists() else f"python3 {shlex.quote(str(HERE))}/"
    prog = lambda name: cel + name if cel.endswith(" ") else f"{cel}{name}.py"
    shots = of(L) if step not in ("repair", "answer") else [s for s in rows if any(s in x["shots"] for x in q["faults" if step == "repair" else "hints"])]
    some = " ".join(shots) if len(shots) < len(rows) else ""
    q.update(step=step, first=len(first), why=STEPS[step] if rows else "there is no shot yet", shots=shots, do={"measure": f"{prog('line')} gate {f} {some}", "repair": f"{prog('line')} orders {f}", "look": f"{prog('line')} round {f} {some}", "answer": f"{prog('line')} hints {f}",
             "print": f"{prog('night')} print {f}" if M.made else "print the film anew", "judge the print": f"{prog('line')} round {f} {some}", "hand over": f"{prog('line')} done {f}"}[step].strip())
    return q


def next_(home, as_json=False, files=()):
    q = glance(home, files)
    if as_json:
        print(json.dumps(q, ensure_ascii=False))
        return 0
    print(f"{q['passed']} of {q['of']} shots have passed everything. {len(q['faults'])} faults, {len(q['measure'])} pieces to measure, {len(q['look'])} that nobody has looked at, {len(q['hints'])} hints without an answer")
    for x in q["faults"][:8]:
        print(f"  FAULT {x['gate']} {x['key']}: {x['say'][:200]}")
    print(f"next: {q['step']}, because {q['why']}" + (f" ({', '.join(q['shots'][:12])}{' ...' if len(q['shots']) > 12 else ''})" if q["shots"] and len(q["shots"]) < q["of"] else "") + f"\n  {q['do']}")
    return int(q["step"] != "hand over")


# -------------------------------------------------------------------- the work
KIND = 8                                                       # faults of one kind on one page
WHOLE = ("film", "mix")                                        # gates that look at the film as a whole. A fault of theirs that names no place ("units", or fewer shots) is one order
GRACE = 15                                                     # minutes after its time in which an order still counts as out: then it is written anew for somebody else


def out_now(M):
    """{name: order} of what somebody is working on: written, not handed in, and not much older than its time."""
    d = M.out / "orders"
    return {n: o for n, o in (read(d / "given.json") or {}).items() if not o.get("back") and (d / f"{n}.md").exists() and time.time() - o["since"] < (o["minutes"] + GRACE) * 60}


def orders(M, S, G, by="", instead=False):
    """One page for each piece of work. by="kind": for a film that is finished, one page for all faults of one kind instead of one for every shot: sixty faults are eight jobs, because the second mouth goes four times as fast as the first. A piece goes back to the first station that has to do with its faults: what is drawn again there passes all later gates anew by itself.
    What somebody is working on stays with them until they hand in (line.py back), and no fault stands on two pages. instead: somebody asks for pages by kind (line.py orders FILM by=kind), so they take the place of those for single shots."""
    refresh(M, G)                                              # what the client has written since the last round is on a page too
    _, faults, _ = standing(M, S, G)
    d = M.out / "orders"
    d.mkdir(parents=True, exist_ok=True)
    given, busy = read(d / "given.json") or {}, out_now(M)
    was_given = copy.deepcopy(given)
    if instead and (gone := [n for n, o in busy.items() if not o.get("kind") or o.get("whole")]):
        print(f"   {len(gone)} orders for single pieces are gone, their faults stand on the pages by kind now. Has a helper got one already? Call them back: {', '.join(gone)}")
        busy = {n: o for n, o in busy.items() if n not in gone}
    for f in d.glob("*.md"):
        if f.stem not in busy:
            f.unlink()
    st, first = {s["id"]: i for i, s in enumerate(S)}, {}
    for w, n, k, r in faults:
        if w > 1 and not G[n].get("beside"):
            for s in r["shots"]:
                first[s] = min(first.get(s, 99), st[r.get("back") or G[n]["back"]])
    work = defaultdict(list)
    for w, n, k, r in faults:
        i = st[r.get("back") or G[n]["back"]]
        beside = G[n].get("beside")                            # waits only for the storyboard, and work beside the drawings goes on beside them
        mine = [s for s in r["shots"] if (first.get(s) != 0 if beside and w > 1 else first.get(s) == i)]
        unit = S[i].get("unit", "shot")
        if "units" in r and w > 1 and (mine or not r["shots"]):
            for u in r["units"]:
                work[i, unit, u].append((w, n, k, r))
            continue
        if not mine and G[n]["per"] != "film":
            continue
        if G[n]["per"] == "take" and unit == "shot":           # a take that several shots use is drawn once, by the one who draws the first of them
            mine = [s for s in r["shots"] if s in mine][:1]
        U = dict.fromkeys(units(M, unit, s, r, k) for s in (mine if unit != "film" else mine[:1] or [None]))
        if len(U) > 1 and G[n]["per"] in WHOLE and len(r["shots"]) == len(M.shots()):      # too loud, one ear only: the film as a whole is wrong. One page, not the same one for every scene
            unit, U = "film", ["film"]
        for u in U:
            work[i, unit, u].append((w, n, k, r))
    called = lambda i, u: f"{S[i]['id']}-{str(u).replace('/', '-').replace(' ', '-')}"
    taken = {tuple(k) for o in busy.values() for k in o.get("kind", ())}
    for k, F in list(work.items()) if taken else ():           # what stands on a page by kind that is out
        work[k] = [q for q in F if (q[1], q[2]) not in taken]
        if len(work[k]) < len(F) and not any(q[0] > 1 for q in work[k]):
            del work[k]
    if by == "kind":
        kinds = defaultdict(dict)
        for (i, _, u), F in work.items():
            for q in F if called(i, u) not in busy else ():    # somebody has this piece already
                kinds[i, q[1]][q[1], q[2]] = q
        work = {(i, "kind", g + (f"-{k // KIND + 1}" if len(F) > KIND else "")): list(F.values())[k:k + KIND] for (i, g), F in kinds.items() for k in range(0, len(F), KIND)}
    if by == "drawing":                                        # the cause and not the place: one drawing that stands in five shots is one job, and five hands would repair it five times
        causes = defaultdict(dict)
        for (i, unit, u), F in work.items():
            for q in F if called(i, u) not in busy else ():
                for c in [("drawing", x) for x in made_by(M, q[2], q[3])] if unit in ("shot", "take", "person") else [] or [(unit, u)]:
                    causes[(i, *c)][q[1], q[2]] = q
        work = {k: list(F.values()) for k, F in causes.items() if any(q[0] > 1 for q in F.values())}
    held = {s for o in busy.values() if not o.get("whole") and next(q for q in S if q["id"] == o["station"]).get("unit") == "shot" for s in o["shots"]}
    helpers = mode.of(M.home)[1]["helpers"] if M.made else {}
    made = []
    for (i, unit, u), F in sorted(work.items(), key=lambda q: (q[0][0], str(q[0][2]))):
        name = called(i, u)
        if name in busy or unit == "shot" and u in held:       # a shot that somebody is drawing is not given to a second one
            continue
        text, minutes = order(M, S, G, S[i], unit, u, F, helpers)
        (d / f"{name}.md").write_text(text, encoding="utf-8")
        shots = [s["shot"] for s in M.shots() if any(s["shot"] in r["shots"] for *_, r in F)]
        given[name] = {"since": time.time(), "minutes": minutes, "who": S[i]["who"], "station": S[i]["id"], "shots": shots, "faults": len(F), "times": given.get(name, {}).get("times", 0) + 1, **({"kind": [[g, k] for _, g, k, _ in F]} if unit in ("kind", "film", "drawing") else {}), **({"whole": True} if unit == "film" else {})}
        made.append((d / f"{name}.md", S[i]["who"], u, len(F)))
    write_mine(d / "given.json", was_given, given, indent=0)
    for n, o in busy.items():
        print(f"  in work: {n}, since {(time.time() - o['since']) / 60:.0f} of {o['minutes']} minutes")
    if made:
        print(f"{len(made)} new orders in {d}. " + ", ".join(f"{n} for the {who}" for who, n in Counter(q[1] for q in made).items()) + '. Each to a helper of its own, with nothing but: "Read PAGE and do exactly what it says."')
        for f, who, u, n in made[:20]:
            again = given[f.stem]["times"]
            print(f"  {f.name:34} {who}, {n} {'fault' if n == 1 else 'faults'}" + (f", for the {again}{'nd' if again == 2 else 'rd' if again == 3 else 'th'} time: another way, or another staging" if again > 2 else ""))
        if pages := sum(who == "drawer" for _, who, *_ in made):
            print(may_start(M, pages))
        print(f'Whoever hands in: line.py back {M.home.name} NAME "what they said"')
    return made


def may_start(M, pages):
    """How many drawers at once: one for each place of the drawing queue, less those who are at work (their programs in the queue, or their pages, as far as the hooks have seen somebody open one). More of them make nothing faster: with nine on five
    places 225 of 343 pieces stood in the line, and half of the helpers' time was waiting."""
    n, taken, waiting, full = wait_turn.room()
    opened = set(((read(M.out / "guard.json") or {}).get("pages") or {}).values())
    work = sum(o["who"] == "drawer" and k in opened for k, o in out_now(M).items())
    free = max(0, n - max(taken + waiting, work))
    said = [f"{work} {'is' if work == 1 else 'are'} at work"] * bool(work) + [f"{taken} {'place is' if taken == 1 else 'places are'} taken"] * bool(taken) + [f"{waiting} {'program waits' if waiting == 1 else 'programs wait'}"] * bool(waiting)
    return (f"At most {n} drawers at once, one for each place for drawing on this computer" + (f"; {', '.join(said)}" if said else "") + ". "
            + ("Start nobody now" if not free else f"Start {free} of these {pages} now" if free < pages else "Start it now" if pages == 1 else f"Start all {pages} now") + (", and one more whenever somebody has handed in" if free < pages else "")
            + (". Other work fills this computer already, so fewer are faster" if full else "") + ". Planners and sound makers come on top")


def back(home, name, said=""):
    """A helper has handed in: their shots are measured, their words are kept, and what comes next is written at once. Nobody waits for the others."""
    M = Material(home)
    f = M.out / "orders" / "given.json"
    given = read(f) or {}
    name = name.removesuffix(".md")
    if name not in given:
        raise Wrong(f"there is no order {name}. Out now: {', '.join(out_now(M)) or 'none'}")
    o = given[name]
    was = {**given, name: dict(o)}
    o["back"] = time.time()
    write_mine(f, was, given, indent=0)
    t, new = M.out / "hands.csv", not (M.out / "hands.csv").exists()
    with open(t, "a", encoding="utf-8", newline="") as h:
        c = csv.writer(h)
        if new:
            c.writerow(["when", "order", "who", "minutes", "faults it had", "said"])
        c.writerow([time.strftime("%Y-%m-%d %H:%M"), name, o["who"], round((time.time() - o["since"]) / 60), o["faults"], said])
    S, G = table()
    G = wanted(M, G, words([])[0])
    P = {n: g for n, g in G.items() if g["kind"] == "program"}
    programs(M, P, [s for s in o["shots"] if any(s == x["shot"] for x in M.shots())])
    M = Material(home)
    refresh(M, G)
    _, faults, open_ = standing(M, S, G)
    mine = [q for q in faults if ([q[1], q[2]] in o["kind"] if o.get("whole") else set(o["shots"]) & set(q[3]["shots"]) or not o["shots"])]
    print(f"{name}, {(o['back'] - o['since']) / 60:.0f} minutes. {'What stood on their page' if o.get('whole') else 'Their shots'} now: {sum(q[0] > 1 for q in mine)} faults, {sum(q[0] == 1 for q in mine)} to look at")
    for w, n, k, r in mine[:8]:
        print(f"  {'FAULT' if w > 1 else 'look '} {G[n]['station']}/{n} {k}: {r['say'][:200]}")
    orders(M, S, G)
    return 0


def drawn(M, shot):
    """Who is in this shot, and which drawing shows them: [(who, name of the drawing)], out of the register. People of whom no arm is in the picture stand last."""
    R = [r for r in read(M.home / "register" / f"{shot}.json") or () if isinstance(r, dict) and r.get("kind") == "person" and r.get("by")]
    return [(str(r["id"]), str(r["by"]), r.get("parts") != {}) for r in sorted(R, key=lambda r: r.get("parts") == {})]


def made_by(M, key, r):
    """The drawings that a fault is about. Its key names somebody: theirs. Else the one drawing of the shot that shows arms, if there is only one: what a stranger calls "the man in the brown coat" no program can look up."""
    out = []
    for s in r["shots"]:
        D = drawn(M, s)
        mine = {b for w, b, _ in D if key in (f"{s}-{w}", w)} or {b for _, b, arms in D if arms}
        out += mine if len(mine) == 1 else [f"shot {s}"]
    return list(dict.fromkeys(out))


def units(M, unit, s, r, key):
    if unit == "scene":
        return M.shot(s)["scene"]
    if unit == "take":
        T = M.shot(s)["every"]
        named = [t for w, t in T if key == t] or [t for w, t in T if key.split("-")[1:2] == [w]]
        return (named or [t for _, t in T] or [f"shot {s}"])[0]
    if unit == "person":
        return key if key in M.shot(s)["people"] else (M.shot(s)["people"] or [s])[0]
    if unit == "place":                                        # the room, not one painted side of it: four hands would paint four rooms
        return M.shot(s)["room"] or s
    return s if unit == "shot" else "film"


def told(M, st, mine):
    """What the film's own folder says: the client's words for the planner, the people, the place and the light for everybody who draws. In the order itself, because nobody looks for a page that is not named."""
    b, page = M.home / "bible", bible.first_page(M.home)
    b = page.parent if page and (page.parent / "film.md").exists() and not (b / "film.md").exists() else b      # a series keeps its people and places in one folder above its films
    if not (b / "film.md").exists():
        return [f"The film is called \"{M.about.get('title', M.home.name)}\". What the client wants is not written down: ask whoever gave you this page, or write it into {b / 'film.md'} (bible.py new)."] if st["id"] == "plan" and not (page and page.is_file()) else []
    if st["id"] in ("plan", "scene", "sound"):
        L = [x.strip() for x in (b / "film.md").read_text(encoding="utf-8").splitlines() if x.strip() and "(" != x.partition(":")[2].strip()[:1]]
        cards_ = [f.read_text(encoding="utf-8").splitlines()[0].lstrip("# ") for f in sorted((b / "characters").glob("*/card.md"))]
        return ["What the client wants, word for word where it says client:"] + [f"  {x.lstrip('# ')}" for x in L] + (["The people: " + "; ".join(cards_)] if cards_ else [])
    who, where = list(dict.fromkeys(w for s in mine for w in s["people"])), next((s["place"] for s in mine if s["place"]), "") or ""
    ask = lambda place: subprocess.run([sys.executable, "-B", str(HERE / "bible.py"), "shot", f"{', '.join(who)}; {place}; ; ", "--bible", str(b)], capture_output=True, text=True) if who else None
    r = ask(where)
    r = ask("") if r and r.returncode == 2 else r              # the place has no card of its own: then the people alone
    return ["What the bible of the film says about them:"] + [f"  {x}" for x in r.stdout.splitlines() if x.strip()][:60] if r and r.returncode < 2 and r.stdout.strip() else []


def begins_with(M, st, mine, unit, u):
    """The order of a planner and of a drawer begins with the bible of the film, if it has one: nobody reads a page because it would be good to. Then what the plan has taken out of it for these scenes."""
    page = bible.first_page(M.home)
    if st["who"] not in ("planner", "drawer") or page is None or not page.is_file():
        return []
    said = bible.parts(M) if M.made or M.about.get("plan") else {}
    T = ["## First of all: the bible of this film", f"Read {page} from beginning to end, before anything else: why this film exists, which tones it has, what drawing does in each of them. Every scene is measured against it."]
    T += [f"- Scene \"{c}\", {q['tone']}: {str(q.get('drawing') or '').rstrip('.')}." + (f" Unlike the scene before: {str(q['unlike']).rstrip('.')}." if q.get("unlike") else "") for c in dict.fromkeys(s["scene"] for s in mine) if (q := said.get(c, {})).get("tone")]
    return T + ([f"Say it in the plan before anything else, short, {bible.where(M, u if unit == 'scene' else 'SCENE')}. A plan without it is refused."] if st["id"] == "plan" else []) + [""]


def order(M, S, G, st, unit, u, F, helpers):
    shots = [s for s in M.shots() if any(s["shot"] in r["shots"] for *_, r in F)] or M.shots()
    mine = [s for s in shots if unit == "film" or unit == "scene" and s["scene"] == u or unit == "take" and u in [*(t for _, t in s["every"]), f"shot {s['shot']}"] or unit == "person" and u in s["people"] or unit == "place" and (s["room"] == u or u == "things") or unit in ("kind", "drawing") or s["shot"] == u]
    if not mine and not any(r.get("units") for *_, r in F):
        mine = shots
    takes = list(dict.fromkeys(q["wanted"] if "wanted" in q else q.get("take") for s in mine for q in s["row"].get("people", ()) if q.get("take") or q.get("wanted"))) if unit in ("shot", "take") else []
    minutes = st.get("minutes", 45) + 12 * max(0, len({k for _, g, k, _ in F if G[g]["per"] == "take"}) - 3)      # one shot, one drawer; with many takes a little longer
    minutes += 10 * (len(mine) - 1) if unit == "drawing" else 0
    minutes = min(minutes, max((G[g].get("minutes", 99) for _, g, _, _ in F), default=99))      # a gate whose faults are small repairs says so: "minutes" in its line of the table
    sides = list(dict.fromkeys(s["place"] for s in mine if s["place"])) if unit == "place" and u != "things" else []
    names, sh = " ".join(s["shot"] for s in mine), lambda f: shlex.quote(str(f))      # a folder with a space in its name: the commands have to run as they stand there
    at = lambda q: next((f for f in (HERE / x / f"{q[1]}.py" for x in ("", "night", "stage", "places", "soft", "toon")) if f.exists()), HERE / f"{q[1]}.py")      # as the program cel of the film finds them
    cel = (lambda q: f"{sh(M.home / 'cel')} {q[1]}") if (M.home / "cel").exists() else lambda q: f"python3 {sh(at(q))}"
    fill = lambda t: re.sub(r"\{cel\} (\w+)", cel, t).replace("{film}", sh(M.home)).replace("{unit}", "SCENE" if unit == "film" else st.get("unit", "shot").upper() if unit == "kind" else str(u)).replace("{sides}", ", ".join(sides) or "none").replace("{charts}", ", ".join(takes) or "none yet").replace("{shots}", "SHOT" if unit == "film" else names).replace("{skill}", sh(HERE.parent))
    T = [f"# {st['title']}: {UNIT.get(unit, unit) + ' ' if u != 'things' else ''}{u}" if unit != "film" else f"# {st['title']}: the whole film", "", f"You are the {st['who']}. Film: {M.home}. {st['does']}", "", *begins_with(M, st, mine, unit, u), "## What has to be put right"]
    for n, (w, g, k, r) in enumerate(sorted(F, key=lambda q: -q[0]), 1):
        T.append(f"{n}. {'' if w > 1 else '(only a remark) '}{r['say'] or G[g]['finds']}  [{g} {k}]" + (f"\n   Look at it: {r['picture']}" if r.get("picture") else ""))
    T += ["", "## What the film wants here"] + ([] if mine or (M.home / "bible" / "film.md").exists() else [f"Nothing is written about it yet. The film is called \"{M.about.get('title', M.home.name)}\". Its scenes so far: {', '.join(dict.fromkeys(s['scene'] for s in M.shots())) or 'none'}. "
                                                               f"What the client wants stands in {M.home}: about.json, and the folder bible if there is one."])
    if unit == "place":
        T.append("The rooms are painted by others at the same time: touch nothing in places." if u == "things" else "Touch nothing in things: what people hold, set down or walk past is drawn by somebody else at the same time. Paint what belongs to the room.")
    if len(sides) > 1:
        T.append(f"One room with {len(sides)} painted sides: {', '.join(sides)}. Build it once and look at it from each side: the same walls, windows, things and light in all of them.")
    if unit == "drawing" and not u.startswith("shot "):
        also = [s["shot"] for s in M.shots() if any(b == u for _, b, _ in drawn(M, s["shot"]))]
        T += [f"One drawing, {u}, stands in {len(also)} {'shot' if len(also) == 1 else 'shots'}: {', '.join(also)}. Repair it once, where it is drawn, and then look at it in every one of them. If the cause lies deeper, in something that other drawings use too, say so in your report and change it there only if you have looked at all of them."]
    if unit == "kind":
        T += ["One kind of fault in several shots. Repair one completely, look at it, then the others the same way: the second goes faster. Somebody else may work on another fault in the same shot: change only what belongs to yours, and print your shots once more at the end."]
    if unit == "film":
        T += ["This belongs to the whole film: no single shot is to blame. Repair it in the one place that all of them go through, and touch no shot for it."]
        T += [f"- Scene \"{c}\", {sum(s['n'] for s in Q) / M.fps:.0f} s: shots {Q[0]['shot']} to {Q[-1]['shot']}" for c in dict.fromkeys(s["scene"] for s in mine) for Q in [[s for s in mine if s["scene"] == c]]]
    for s in () if unit == "film" else mine[:12 if unit != "kind" else 99]:
        i = M.shots().index(s)
        before, after = M.shots()[i - 1] if i else None, M.shots()[i + 1] if i + 1 < len(M.shots()) else None
        T.append(f"- Shot {s['shot']}, {s['n'] / M.fps:.1f} s, scene \"{s['scene']}\"" + (f" ({s['sentence']})" if s["sentence"] else "") + "".join(f". {x}" for x in dict.fromkeys((s["what"].rstrip("."), s["because"].rstrip("."), f"Seen: {', '.join(s['people'])}" if s["people"] else "")) if x))
        if unit == "kind":
            continue
        T += [f"  {q['who']} says on picture {q['at']}: \"{q['says']}\"" for q in s["says"]]
        T += [f"  Picture {a[0]}: {a[1]}" for a in s["alive"] if isinstance(a, (list, tuple)) and len(a) > 1]
        for who, q in s["begins"].items():
            if who in s["people"] and q:
                T.append(f"  {who} {q}" + (f", and {s['ends'][who]} at the end" if s["ends"].get(who) not in (None, q) else ""))
        T += [f"  {word} it: shot {q['shot']}" + (f", {q['what'] or q['because']}" if q["what"] or q["because"] else "") for word, q in (("Before", before), ("After", after)) if q]
    T += told(M, st, mine)
    T += owed.lines(M, st, unit, u, mine) if u != "things" else []
    how = (read(M.home / "line.json", {}) or {}).get("how", {})
    do = how.get(st["id"]) or how.get("all") or (st["do"] if M.made else [f"This film was not made with this skill, so no program knows where its drawings come from. Find the source of the shot and repair it there, never in the finished picture. "
                                                                          f"Write down once how that goes, for the next one: {M.home / 'line.json'}, \"how\": {{\"{st['id']}\": [\"first ...\", \"then ...\"]}}", "Read {skill}/references/remake.md."])
    T += ["", "## How"] + [f"{n}. {fill(x)}" for n, x in enumerate(do, 1)]
    if not M.made:
        T += ["", "## The gate", "You are finished when the fault is gone in a picture of the shot at full size and in its neighbours. The next round looks at it again as soon as the film is printed anew. Change nothing else in the film.",
              f"You have {minutes} minutes. Then hand in the best you have.", "", "## Hand in", fill(st["hand in"])]
        return "\n".join(T) + "\n", minutes
    T += ["", "## The gate", f"You are finished when this says that {'the storyboards' if st['id'] == 'plan' else 'these shots'} have passed: `{fill('{cel} line gate {film} station=plan' if st['id'] == 'plan' else '{cel} line gate {film} ' + ('' if unit == 'film' else '{shots} ') + 'until=' + st['id'])}`. It costs nothing, call it as often as you like. After you, others look who do not know what you intended.",
          "Repair the cause, never the gate: no limits, no line.json, no verdict, no words in \"meant\". Change nothing else in the film. If a fault is wrong or cannot be repaired from here, say so in your report and why.",
          f"You have {minutes} minutes. Then hand in the best you have.", "", "## Hand in", fill(st["hand in"])]
    if helpers:
        T += ["", "<!-- for whoever hands this out: " + "; ".join(f"{k}: {v['model']}, effort {v['effort']}" for k, v in helpers.items() if v.get("model")) + " -->"]
    return "\n".join(T) + "\n", minutes


# -------------------------------------------------------------------- one round, and the end
def round_(home, W):
    w, rest, shots = words(W)
    M, began = Material(home), time.time()
    S, G = table()
    G = wanted(M, G, w)
    for s in shots:
        M.shot(s)
    broken = programs(M, G, shots)
    if not w["free"] and M.shots():
        purse = Purse(M, rest)
        checkers(M, G, shots, rest, purse)
        questions(M, G, shots, rest, purse)
        if after := {n: g for n, g in G.items() if g.get("hears") and not g.get("quick")}:      # they speak only when the checkers have been there
            broken += [n for n in programs(M, after, shots) if n not in broken]
        if not (shots or w["only"] or w["station"] or w["until"]) and rank.in_a_round(M, rest, purse.left()):      # the first print, or a third of it is new: which shots are the weakest? Before the orders are written
            M, G = Material(home), wanted(M, table()[1], w)
        if purse.used():
            print(f"   this round has used {purse.used():,} tokens of {purse.most:,}")
    elif M.shots():
        kept(M, G, shots)
    rows, faults, open_ = show(M, S, G)
    if not w["free"] and M.shots():
        print(three(M, G))
    made = orders(M, S, G, w["by"])
    f, new = M.out / "rounds.csv", not (M.out / "rounds.csv").exists()
    with open(f, "a", encoding="utf-8", newline="") as h:
        c = csv.writer(h)
        if new:
            c.writerow(["round", "when", "shots", "faults", "looks", "open", "orders", "seconds", "gates that could not run"])
        c.writerow([sum(1 for _ in open(f, encoding="utf-8")) or 1, time.strftime("%Y-%m-%d %H:%M"), " ".join(shots) or "all", sum(q[0] > 1 for q in faults), sum(q[0] == 1 for q in faults), len(open_), len(made),
                    round(time.time() - began), " ".join(broken)])
    return int(bool(faults or open_ or broken))


def gate(home, W):
    w, _, shots = words(W)
    M = Material(home)
    S, G = table()
    G = {n: g for n, g in wanted(M, G, w).items() if g["kind"] == "program"}
    broken = programs(M, G, shots)
    _, faults, open_ = standing(M, S, G)
    mine = [q for q in faults if not shots or set(shots) & set(q[3]["shots"])]
    for x, n, k, r in mine:
        print(f"{'FAULT' if x > 1 else 'look '} {n} {k}: {r['say']}" + (f"   {r['picture']}" if r.get("picture") else ""))
    keys = {(n, p.key) for n, g in G.items() for p in pieces(M, g, shots)}
    left = [q for q in open_ if q[:2] in keys]
    for n, k, why in left[:12]:
        print(f"open  {n} {k}: {why}")
    bad = sum(q[0] > 1 for q in mine)
    print(f"{'OK, passed' if not bad and not broken and all(q[2].startswith(EARS) for q in left) else 'LOOK'}: {len(keys)} pieces at {len(G)} program gates, {bad} faults, {len(mine) - bad} to look at, {len(left)} open. The narrow questions come with line.py round")
    return int(bool(bad or broken or not all(q[2].startswith(EARS) for q in left)))      # what waits for somebody with ears does not hold up the one who hands in


def done(home):
    M = Material(home)
    S, G = table()
    G = wanted(M, G, words([])[0])
    rows, faults, open_ = show(M, S, G)
    waive, off = own(M)
    T = [f"# What was checked: {M.about.get('title', M.home.name)}", "", f"{len(rows)} shots. {'Everything has passed' + (f', {len(faults)} remarks are left, each seen and answered.' if faults else '.') if not open_ and not unanswered(faults) and all(q[0] < 2 for q in faults) else 'NOT finished: ' + str(sum(q[0] > 1 for q in faults)) + ' faults, ' + str(len(open_)) + ' pieces open.'}", "",
         "| Station | Gate | What it finds | Who looked | Pieces | Faults now |", "|---|---|---|---|---|---|"]
    for n, g in G.items():
        R = heard(M, n, g)
        T.append(f"| {g['station']} | {n} | {g['finds']} | {next((r['by'] for r in R.values()), 'nobody')} | {len(R)} | {sum(r['weight'] > 1 for r in R.values())} |")
    T += ["", "## Somebody with fresh eyes, who had no list"] + [f"- {x}" for x in viewers.state(M) + (lent(M) or ["Nobody has decided whether a model of another maker may see or hear the film."]) + rank.state(M)]
    T += ["", "## How much was asked, and how sharp the eyes were", f"- {three(M, G)}"]
    late, table_, worst = last_look(M)
    T += ["", "## The last look: three full pictures of each scene, and the worst fault in them"] + ([f"- {x}" for x in worst] + ([f"- NOBODY HAS LOOKED YET: {', '.join(late)}"] if late else []) or ["- there is no print yet"])
    T += ["", "## Let through by hand"] + ([f"- {k}: {v}" for k, v in {**waive, **off}.items()] or ["- nothing"])
    T += ["", "## Turned down by whoever looked at them large"] + ([f"- {v['gate']} {v['key']}: {v['claim'][:200]}" + (f". {v['why']}" if v["why"] else "") for v in {(v["gate"], v["key"]): v for v in cards.verdicts(M.home)}.values() if v["verdict"] == "no"] or ["- nothing"])
    T += ["", "## Questions that rest"] + ([f"- {say}" for n, (say, _) in cards.resting(M).items() if n in G] or ["- none"])
    if N := read(M.home / "out" / "screening" / "notes.json"):
        T += ["", "## What the client wrote on the screening page"] + [f"- Shot {n['shot']} at {n['t']:.2f} s: \"{n['text']}\". " + ({"done": "Done: ", "meant": "It stays: "}[n["state"]] + n["reply"] if n["state"] in ("done", "meant") else "NO ANSWER YET") for n in N]
    T += ["", "## Still standing"] + ([f"- {n} {k}: {r['say']}" + (f" (seen: {r['answered']})" if r.get("answered") else "") for w, n, k, r in faults] or ["- nothing"])
    if (M.home / "missed.csv").exists():
        with open(M.home / "missed.csv", encoding="utf-8", newline="") as h:
            T += ["", "## What the client had to find"] + [f"- {r['shot']}: \"{r['said']}\". " + (f"Now found by: {r['which gate finds it now']}" if r["which gate finds it now"].strip() else "NO GATE FINDS IT YET") for r in csv.DictReader(h)]
    if (M.out / "anyway.txt").exists():
        T += ["", "## Printed anyway", *(f"- {x}" for x in (M.out / "anyway.txt").read_text(encoding="utf-8").splitlines())]
    if (M.out / "rounds.csv").exists():
        T += ["", "## The rounds", "", *(f"    {x}" for x in (M.out / "rounds.csv").read_text(encoding="utf-8").splitlines())]
    M.out.mkdir(parents=True, exist_ok=True)
    (M.out / "report.md").write_text("\n".join(T) + "\n", encoding="utf-8")
    accounts(M)
    left = unanswered(faults)
    stop = bool(open_) or bool(left) or any(q[0] > 1 for q in faults)
    print(three(M, G))
    if late:                                                   # a film from before this question is only told
        print(f"LOOK {len(late)} scene{'s' * (len(late) > 1)} without a last look ({', '.join(late[:6])}{' ...' if len(late) > 6 else ''}): open the three pictures of each at full size, name the worst fault in the column \"worst fault\" of {table_}, in three words at least")
        stop |= newer(M, "2026-12-28")
    print(f"{'LOOK: not finished' if stop else 'OK: every gate has passed'}{f', {len(left)} hints wait for a yes, no or small: line.py hints {M.home.name}' if left else ''}. {M.out / 'report.md'}" + ("" if stop or viewers.been(M) else f". Nobody has watched it without a list of questions yet: viewers.py make {M.home.name}"))
    return int(stop)


# -------------------------------------------------------------------- was the check right, and what is it worth?
def hints(home):
    """Everything that is only a hint and still waits for an answer, as a table. The sentence of the author is enough: "small", "she is thinking"."""
    M = Material(home)
    S, G = table()
    G = wanted(M, G, words([])[0])
    refresh(M, G)
    left, f = unanswered(standing(M, S, G)[1]), M.out / "hints.csv"
    if own := [q for q in left if G[q[1]].get("answered with")]:      # words of the client: no row of a table answers them
        print("\n".join(f"LOOK {n} {k}: {r['say']}" for _, n, k, r in own))
        left = [q for q in left if q not in own]
    if not left:
        return print("OK no hint waits for an answer") or 0 if not own else 1
    f.parent.mkdir(parents=True, exist_ok=True)
    rows = [x for _, n, k, r in left for x in ([(n, part, q) for part, q in r["parts"].items() if q["weight"] == 1 and "answered" not in q] if r.get("parts") else [(n, k, r)])]
    with open(f, "w", encoding="utf-8", newline="") as h:
        c = csv.writer(h)
        c.writerows([["gate", "key", "verdict", "why", "claim", "picture"], *([n, k, "", "", r["say"], r.get("picture", "")] for n, k, r in rows)])
    single = sorted({n for _, n, _, _ in left if G[n].get("each")})
    print(f"LOOK {len(left)} hints wait for an answer: " + ", ".join(f"{n} {x}" for n, x in Counter(n for _, n, _, _ in left).most_common()) + f"\n  {f}\n  Look at each one large. In the column \"verdict\": yes (it is right, repair it), small (seen, it may stay), no (it is "
          f"not so), and one sentence in \"why\". Then: line.py verdict {M.home.name} {f}\n  All of one gate at once: line.py verdict {M.home.name} GATE \"*\" small \"WHY\""
          + (f". Not {', '.join(single)}: there every person gets an answer of their own, and every hand" if single else ""))
    for n in single:
        if files := sheets(M, n, [(k, r) for g, k, r in rows if g == n]):
            print(f"  {n}, all beside each other, with the names of the rows: {' '.join(files)}")
    return 1


def sheets(M, name, rows, across=2, down=4):
    """What waits for a sentence, all beside each other, each with the name of its row: a minute for a film instead of a picture after the other. -> the files"""
    import cv2
    import numpy as np
    d, out, wide, high = M.out / "sheets", [], 940, 470
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob(f"{name}-*.jpg"):
        f.unlink()
    rows = [(k, r, p) for k, r in rows if r.get("picture") and (p := cv2.imread(r["picture"])) is not None]
    for a in range(0, len(rows), across * down):
        cells = []
        for k, r, p in rows[a:a + across * down]:
            z = min(wide / p.shape[1], high / p.shape[0])
            p = cv2.resize(p, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
            p = cv2.copyMakeBorder(p, 34, high - p.shape[0] + 8, 4, wide - p.shape[1] + 8, cv2.BORDER_CONSTANT, value=(255, 255, 255))
            cv2.putText(p, k + (f"   {m[1]} of 10" if (m := re.search(r"hand, (\d+) of 10", r["say"])) else ""), (6, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (30, 30, 230), 2, cv2.LINE_AA)
            cells.append(p)
        cells += [np.full_like(cells[0], 255)] * (-len(cells) % across)
        file = d / f"{name}-{a // (across * down) + 1}.jpg"
        cv2.imwrite(str(file), np.vstack([np.hstack(cells[i:i + across]) for i in range(0, len(cells), across)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
        out.append(str(file))
    return out


def verdict(home, W):
    """Somebody has looked at a claim large. All rows of a file are read before the first one counts, so that a slip of the pen leaves nothing half done."""
    M = Material(home)
    G, rows = table()[1], [dict(zip(("gate", "key", "verdict", "why"), W))]
    if len(W) == 1:
        try:
            with open(W[0], encoding="utf-8-sig", newline="") as h:
                rows = list(csv.DictReader(h))
        except (OSError, UnicodeDecodeError) as e:
            raise Wrong(f"{W[0]} cannot be read as a table in UTF-8: {e}") from None
        if not rows or not {"gate", "key", "verdict"} <= set(rows[0]):
            raise Wrong(f"{W[0]} needs the columns gate,key,verdict,why and at least one row")
        rows = [q for q in rows if str(q["verdict"] or "").strip()]      # a row of hints.csv that nobody has filled in yet
    each = {n for n, g in G.items() if g.get("each")}
    if bulk := sorted({n for q in rows if q["key"] == "*" and (n := q["gate"].rpartition("/")[2]) in each}):
        raise Wrong(f"{', '.join(bulk)}: here is no answer for all at once. These are people whom no program could measure, so somebody looks at every single one: line.py verdict FILM {bulk[0]} KEY small|no \"what you have seen\"")
    if any(q["key"] == "*" for q in rows):
        S = table()[0]
        refresh(M, G)
        left = unanswered(standing(M, S, wanted(M, G, words([])[0]))[1])
        rows = [x for q in rows for x in ([{**q, "key": k} for _, n, k, _ in left if n == q["gate"].rpartition("/")[2]] if q["key"] == "*" else [q])]
    if not rows:
        raise Wrong("no hint waits there for an answer" if len(W) > 1 else f"nobody has filled in the column verdict of {W[0]} yet")
    new, before = [], cards.verdicts(M.home)
    for q in rows:
        n, k, said = (str(q[x] or "").strip() for x in ("gate", "key", "verdict"))
        n = n.rpartition("/")[2]                               # as the list prints it: motion/pops
        if n not in G:
            raise Wrong(f"there is no gate {n!r}. line.py list")
        if said not in ("yes", "no", "small"):
            raise Wrong(f"{n} {k}: the verdict is yes, no or small, not {said!r}")
        if n in each and said != "yes":
            why = " ".join(str(q.get("why") or "").split()).lower()
            if len(why.split()) < 3:
                raise Wrong(f"{n} {k}: with words of its own, at least three: what do you see there?")
            if other := next((x[2] for x in new if x[1] == n and x[4] != "yes" and " ".join(x[5].split()).lower() == why), None) or next((v["key"] for v in before if v["gate"] == n and v["key"] != k and v["verdict"] != "yes" and " ".join(v["why"].split()).lower() == why), None):
                raise Wrong(f"{n} {k}: the same words as for {other}. One answer for each person, after a look at each")
        if G[n].get("answered with"):
            raise Wrong(f"{n} {k}: whoever wrote this reads the answer, so there is no verdict about it: {G[n]['answered with']} FILM NOTE done|meant \"WORDS\"")
        if G[n].get("quick") and n not in M.__dict__.get("fresh", {}):
            refresh(M, {n: G[n]})
        piece = next((x for x, r in results(M, n).items() if k in r.get("parts", ())), k)
        p, r = next((p for p in pieces(M, G[n]) if p.key == piece), None), results(M, n).get(piece)
        if p is not None and r and r.get("parts") and r.get("print") == mark(M, G[n], p):
            if piece == k and len(r["parts"]) > 1:
                raise Wrong(f"{n} {k}: one sentence for each hand, and there are {len(r['parts'])}: {', '.join(r['parts'])}. All beside each other: line.py hints {M.home.name}")
            k = next(iter(r["parts"])) if piece == k else k
            r = {**r, **r["parts"][k]}
        if p is None or r is None or r.get("print") != mark(M, G[n], p) or not r["weight"]:
            raise Wrong(f"{n} claims nothing about {k!r}" + (" as it is now" if r else "") + f". What stands, with its names: line.py {M.home.name}")
        if n in each and said != "yes" and r["weight"] > 1 and any(q.get("grade") for q in G[n].get("ask", ())):
            raise Wrong(f"{n} {k}: {r['say'][:200]}. So low a grade is drawn anew. An answer in words is for the ones between")
        new.append([time.strftime("%Y-%m-%d %H:%M"), n, k, p.print, said, str(q.get("why") or "").strip(), r["weight"], r["say"]])
    f = M.out / "verdicts.csv"
    with alone(f.with_suffix(".lock")), open(f, "a", encoding="utf-8", newline="") as h:
        first = not f.stat().st_size
        c = csv.writer(h)
        c.writerows(([["when", "gate", "key", "print", "verdict", "why", "weight", "claim"]] if first else []) + new)
    print(f"OK {len(new)} kept: " + ", ".join(f"{x} {w}" for w, x in Counter(r[4] for r in new).items()) + f". {f}")
    for _, n, k, _, said, *_ in new:
        if said != "yes":
            strike(M, n, k, said == "small")
    print(f"What is still to do: line.py orders {M.home.name}")
    return 0


def strike(M, n, k, small):
    """The orders are written before anybody has looked, so a claim that was turned down comes off the page again. A page without a fault on it is thrown away."""
    for f in sorted((M.out / "orders").glob("*.md")):          # every page that lies there, also one that has waited for hours: whoever looks at sixty claims first hands it out afterwards
        name = f.stem
        head, mid, tail = f.read_text(encoding="utf-8").partition("## What the film wants here")
        less, found = re.subn(rf"^(\d+\. )(?:\(only a remark\) )?(.*  \[{re.escape(f'{n} {k}')}\]\n(?:   Look at it: .*\n)?)", (lambda m: f"{m[1]}(only a remark) {m[2]}") if small else "", head, flags=re.M)
        if not found:
            continue
        if re.search(r"^\d+\. (?!\(only a remark\))", less, re.M):
            f.write_text(less + mid + tail, encoding="utf-8")
            print(f"   {n} {k} is {'only a remark now' if small else 'taken'} {'on' if small else 'off'} the order {name}")
        else:
            f.unlink()
            print(f"   the order {name} is gone: no fault is left on it. Has a helper got it already? Call them back")


def accounts(M):
    G = fitting(M)                                             # what never runs on such a film has no worth there
    A, f, old = worth.account(M, G, lambda n: results(M, n)), M.out / "accounts-of.json", read(M.home / "accounts.json") or {}
    if not (here := read(f)):
        write(f, here := str(time.time_ns()))
    before = old.get("before") if old.get("of", here) == here else old["gates"]      # the folder out was put away since: what was counted there is kept, and the new sums are added to it
    A = worth.add([before, A]) if before else A
    write(M.home / "accounts.json", {"title": M.about.get("title", M.home.name), "when": time.strftime("%Y-%m-%d %H:%M"), "of": here, "gates": A, **({"before": before} if before else {})}, indent=1)
    return A


def worth_(films):
    A = []
    for home in map(Path, films):
        if (home / "out" / "line").exists():
            M = Material(home)
            refresh(M, fitting(M))
            A.append(accounts(M))
        elif old := read(home / "accounts.json"):              # a film that was put away: its sums are enough
            A.append(old["gates"])
        else:
            raise Wrong(f"nothing was checked in {home} yet, and there is no accounts.json")
    print("\n".join(worth.table(worth.add(A))))
    print("pieces: as often as they were looked at. first, second, judge: how many of them one checker named, a second one too, and the judge kept. yes, small, no: line.py verdict. each: tokens for one fault that turned out right")
    return 0


def missed(home, shot, said):
    """A remark of the client is a hole in the line. What had looked at this shot, and at which cards?"""
    M = Material(home)
    s, (S, G) = M.shot(shot), table()
    print(f'Shot {shot} ({s["what"] or s["because"] or s["scene"]}). The client: "{said}"\nWhat the line had said about it:')
    looked = 0
    for n, g in wanted(M, G, words([])[0]).items():
        for k, r in results(M, n).items():
            if shot in r.get("shots", ()):
                looked += 1
                print(f"  {'+?xx'[r['weight']]} {g['station']}/{n} {k}: {r['say'] or 'nothing'}" + (f"   {r['picture']}" if r.get("picture") else ""))
        for c in (read(M.out / "ask" / "book.json", {}).get(n, {}) if g["kind"] == "narrow" else {}).values():
            if c["shot"] == shot and c["seen"]:
                print(f"      a checker saw \"{c['seen'][0]['sees']}\" on {c['file']}")
    f = M.home / "missed.csv"
    new = not f.exists()
    with open(f, "a", encoding="utf-8", newline="") as h:
        c = csv.writer(h)
        if new:
            c.writerow(["when", "shot", "said", "print of the shot", "gates that had looked", "which gate finds it now"])
        c.writerow([time.strftime("%Y-%m-%d %H:%M"), shot, said, next(p.print for p in M.pieces("shot", [shot])), looked, ""])
    if more := sorted(q.name for q in M.home.parent.iterdir() if q.is_dir() and q != M.home and (q / "about.json").exists() and not str((read(q / "about.json") or {}).get("out", "")).strip()):
        print(f"A new rule goes to the work in hand AND to what was made earlier and is not out yet: {', '.join(more[:8])}{' ...' if len(more) > 8 else ''}. Let the new gate run there too. A film that is out says so in its about.json, \"out\": the day")
    print(f"Kept in {f}. Repair the shot. Then close the hole: references/line.md, \"When the client finds something\". The last column says which gate finds it now; an empty one is work")
    return 0


def names():
    S, G = table()
    for s in S:
        print(f"\n{s['id'].upper()}  the {s['who']}. {s['does']}")
        for n, g in G.items():
            if g["station"] == s["id"]:
                print(f"   {n:14}{'program ' if g['kind'] == 'program' else 'viewers ' if g['kind'] == 'viewers' else 'checkers'}  {g['finds']}  (each {g['per']}{', from ' + g['from'] if g.get('from', 'sketch') != 'sketch' else ''}{', ' + cards.where(g) if cards.where(g) else ''})")
    return 0


def main(W):
    if W[:1] == ["_one"]:
        try:
            print(one(W[1], W[2], W[3:]))
            return 0
        except Exception as e:                                 # the reason in one line, for the one who called
            traceback.print_exc()
            print(f"{type(e).__name__}: {e}")
            return 2
    if W == ["list"]:
        return names()
    if not W or W[0].startswith("-") or W[0] in ("help",):
        print(__doc__)
        return 2
    if W[0] in ("round", "orders", "done") and len(W) > 1:
        saved(W[1])
    if W[0] == "round" and len(W) > 1:
        return round_(W[1], W[2:])
    if W[0] == "gate" and len(W) > 1:
        return gate(W[1], W[2:])
    if W[0] == "next" and len(W) > 1:
        return next_(W[1], "json" in W[2:], [w for w in W[2:] if w != "json"])
    if W[0] == "done" and len(W) == 2:
        return done(W[1])
    if W[0] == "hints" and len(W) == 2:
        return hints(W[1])
    if W[0] == "back" and len(W) in (3, 4):
        return back(*W[1:])
    if W[0] == "verdict" and len(W) in (3, 5, 6):
        return verdict(W[1], W[2:])
    if W[0] == "worth" and len(W) > 1:
        return worth_(W[1:])
    if W[0] == "missed" and len(W) == 4:
        return missed(*W[1:])
    S, G = table()
    if W[0] == "orders" and len(W) > 1:
        M = Material(W[1])
        w = words(W[2:])[0]                                    # only=GATE,GATE: the pages for these faults alone
        return int(bool(orders(M, S, wanted(M, G, w), w["by"], instead=bool(w["by"]))))
    if len(W) == 1:
        M = Material(W[0])
        _, faults, open_ = show(M, S, wanted(M, G, words([])[0]))
        i = min([S.index(s) for w, n, _, r in faults if w > 1 for s in S if s["id"] == (r.get("back") or G[n]["back"])], default=None)
        print("next: " + (f"{S[i]['title']}. line.py round {W[0]} writes the pages of work" if i is not None else f"line.py round {W[0]}: somebody has to look" if open_ else f"line.py done {W[0]}"))
        return int(bool(faults or open_))
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Wrong, swarm.Wrong, mode.Wrong) as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
