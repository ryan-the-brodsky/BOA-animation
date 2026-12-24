#!/usr/bin/env python3
"""The studio line: every piece of the film goes through the same stations, and nobody passes a gate because somebody says so. Page: references/line.md

  line.py FILM                         where everything stands: one row for each shot, one letter for each station, and what is open
  line.py round FILM [SHOT ...] [WORDS]    one whole round: the programs measure what is new or changed, small checkers answer one narrow question each, what one of them doubts is asked again, then the orders
  line.py orders FILM                  one page of work for one helper each, for the first station at which a piece is stopped. Give each to a helper of its own with nothing but "Read PAGE and do exactly what it says."
  line.py gate FILM SHOT ... [station=NAME] [only=GATE]    the programs alone, for these shots: for the drawer, before handing in. Costs nothing
  line.py done FILM                    may it be handed over? Refuses while a gate is open or a fault stands, and writes what was checked and by whom: FILM/out/line/report.md
  line.py missed FILM SHOT "WORDS"     the client found something that no gate had named: what did each gate say about this shot? Keeps the words, so that a gate can be made of them (references/line.md)
  line.py list                         every station and every gate, what it finds and who looks

WORDS   those of cards.py (tokens=300000, light, normal, full, model=, effort=, at_once=), only=GATE,GATE   station=NAME   free: only the programs, no checkers
Letters  + passed   x fault   ? somebody has to look   o open: new or changed since it was looked at   . not made yet   - left out, with a reason
A gate that is wrong about one piece: FILM/line.json {"waive": {"GATE KEY": "why, in at least four words"}, "off": {"GATE": "why"}}. Every one of them is printed in the report.
The stations and gates are assets/stations/*.json; a program gate is gates/NAME.py: look(material, pieces), or "run": "gates/FILE.py:FUNCTION" -> {key: {"weight": 0 to 3, "say": "one sentence", "numbers": {}, "picture": file}}.
Ends with 0 = everything passed, 1 = something is open, 2 = CANNOT RUN."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import importlib
import json
import os
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE / "gates"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import cards
import mode
import swarm
from material import Material, Wrong, read, sha, write

TABLES, MODES = HERE.parent / "assets" / "stations", ("sketch", "normal", "high-res")
UNIT = {"film": "the whole film", "scene": "scene", "shot": "shot", "take": "take", "place": "place"}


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
        G[n] = {"id": n, "kind": "narrow", "station": q["station"], "per": q["per"], "class": q.get("class", ""), "finds": q["finds"], "back": q.get("back", q["station"]), "from": q.get("from", "normal"), "needs": q.get("needs", [])}
    order = [s["id"] for s in S]
    for g in G.values():
        for k in "station", "back":
            if g.setdefault("back", g["station"]) and g[k] not in order:
                raise Wrong(f"gate {g['id']}: there is no station {g[k]!r}")
    return S, dict(sorted(G.items(), key=lambda q: order.index(q[1]["station"])))


def words(W):
    out, rest = {"only": [], "station": None, "free": False}, []
    for w in W:
        if w.startswith("only="):
            out["only"] += w[5:].split(",")
        elif w.startswith("station="):
            out["station"] = w[8:]
        elif w == "free":
            out["free"] = True
        else:
            rest.append(w)
    return out, [w for w in rest if "=" in w or w in swarm.ROUNDS], [w for w in rest if "=" not in w and w not in swarm.ROUNDS]


def own(M):
    """What the film itself has decided: gates that are off, pieces that are let through. Each with a reason."""
    q = read(M.home / "line.json", {}) or {}
    for k in "waive", "off":
        for n, why in q.get(k, {}).items():
            if not n.strip() or len(str(why).split()) < 4:
                raise Wrong(f'line.json, {k}, {n!r}: a reason of at least four words belongs here, for the report. {"The name is the gate and the piece, as line.py prints them" if k == "waive" else ""}')
    return q.get("waive", {}), q.get("off", {})


def wanted(M, G, w):
    """The gates that count for this film: its mode, and what it has switched off."""
    level, off = MODES.index(mode.of(M.home)[0]) if M.made else 1, own(M)[1]
    if unknown := (set(w["only"]) | set(off)) - set(G):
        raise Wrong(f"there is no gate {', '.join(sorted(unknown))}. line.py list")
    return {n: g for n, g in G.items() if MODES.index(g.get("from", "sketch")) <= level and n not in off and (not w["only"] or n in w["only"]) and (not w["station"] or g["station"] == w["station"])
            and (M.made or not g.get("own films only"))}


def there(M, g, p):
    """Is everything there that this gate has to look at?"""
    for k in g.get("needs", ()):
        if k == "takes" and not all(M.take_file(t).exists() for s in p.shots for _, t in M.shot(s)["all_takes"]) or k == "table" and M.made and not (M.home / "film.json").exists() \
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
        write(M.out / "shown.json", known)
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
    return read(M.out / "gates" / f"{n}.json") or {}


def one(home, name, shots):
    """One program gate, in a process of its own: what has changed since it looked is measured again."""
    M = Material(home)
    g = table()[1][name]
    P, R = M.pieces(g["per"], shots), results(M, name)
    todo = [p for p in P if R.get(p.key, {}).get("print") != mark(M, g, p) and there(M, g, p)]
    if todo:
        file, _, what = g.get("run", name).partition(":")      # "gates/printed.py:stands" is the function stands of that file
        got = getattr(importlib.import_module(file.removesuffix(".py").split("/")[-1]), what or "look")(M, todo)
        for p in todo:
            q = got.get(p.key) or {}
            R[p.key] = {"weight": int(q.get("weight", 0)), "say": q.get("say", ""), "numbers": q.get("numbers", {}), "picture": str(q.get("picture") or ""), "back": q.get("back", g["back"]), "print": mark(M, g, p),
                        "shots": p.shots, "by": "program"}
    keep = {p.key for p in M.pieces(g["per"])}
    write(M.out / "gates" / f"{name}.json", {k: r for k, r in R.items() if k in keep}, indent=0)
    return len(todo)


def programs(M, G, shots, at_once=0):
    """All program gates, a few at a time, each in its own process: one that breaks stops nobody else."""
    names = [n for n, g in G.items() if g["kind"] == "program"]
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}

    def go(n):
        r = subprocess.run([sys.executable, "-B", str(HERE / "line.py"), "_one", str(M.home), n, *shots], capture_output=True, text=True, env=env)
        return n, r.returncode, (r.stdout.strip().splitlines() or [""])[-1], r.stderr.strip()[-400:]
    broken = []
    with ThreadPoolExecutor(at_once or max(1, min(4, (os.cpu_count() or 4) // 2))) as pool:
        for n, code, said, err in pool.map(go, names):
            if code:
                broken.append(n)
                print(f"   gate {n} CANNOT RUN: {said or err}")
    return broken


def questions(M, G, shots, W):
    """The narrow questions: make, run, judge, and once more for what only one checker named."""
    mine = [n for n, g in G.items() if g["kind"] == "narrow"]
    if not mine:
        return
    stopped = {s for n, g in table()[1].items() for r in results(M, n).values() if r["weight"] > 2 and r["say"] for s in r.get("shots", ())}      # these are drawn again anyway: nobody looks at them now
    ready = [s["shot"] for s in M.shots() if s["shot"] not in stopped and (not shots or s["shot"] in shots)]
    if not ready:
        return print("   no question to the checkers yet: every shot is stopped at a program")
    for turn in range(3):
        cards.make(M.home, [f"only={','.join(mine)}", *W, *ready], M)
        if not any(read(cards.folder(M.home) / "answers" / f"{f.stem}.json") is None for f in (cards.folder(M.home) / "tasks").glob("*.md")):
            break
        if cards.run(M.home, W) == 2:
            break
        cards.judge(M.home, quiet=True)
    found = cards.judge(M.home, quiet=True)
    prints = {n: {p.key: p for p in M.pieces(G[n]["per"])} for n in mine}
    book = read(cards.folder(M.home) / "book.json") or {}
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
            if r["weight"] >= max(1, q["weight"]):
                q.update(weight=r["weight"], picture=r["picture"], say=r["say"] if r["weight"] > q["weight"] else f"{q['say']}; {r['say']}"[:600])
        asked = {c["piece"] for c in book.get(n, {}).values()}
        for p in M.pieces(G[n]["per"], ready) if n in book else ():      # its program found nothing in this piece that one could ask about: that is an answer, not an open question
            if p.key not in asked and there(M, G[n], p):
                R[p.key].update(print=p.print, shots=p.shots, back=G[n]["back"], by="nothing to ask")
        write(M.out / "gates" / f"{n}.json", {**{k: v for k, v in results(M, n).items() if k in prints[n]}, **R}, indent=0)


# -------------------------------------------------------------------- where everything stands
def standing(M, S, G):
    """-> {shot: {station: letter}}, [(weight, gate, key, result)] of what stands, [(gate, key, why)] of what is open"""
    waive, rows, faults, open_ = own(M)[0], {s["shot"]: {x["id"]: " " for x in S} for s in M.shots()}, [], []
    rank, used = " -+.o?x", set()
    for n, g in G.items():
        R = results(M, n)
        for p in M.pieces(g["per"]):
            r, name = R.get(p.key), f"{n} {p.key}"
            if name in waive:
                used.add(name)
                c = "-"
            elif not there(M, g, p):
                c = "."
                open_.append((n, p.key, "not made yet, or the print is older than the drawings (night.py print)" if "print" in g.get("needs", ()) else "not made yet"))
            elif r is None or r.get("print") != mark(M, g, p) or r.get("open"):
                c = "o"
                open_.append((n, p.key, "new or changed" if not r or not r.get("open") else "one checker doubts it"))
            else:
                c = "+?xx"[r["weight"]]
                if r["weight"]:
                    faults.append((r["weight"], n, p.key, r))
            for s in p.shots:
                if g["per"] != "film" and rank.index(c) > rank.index(rows[s][g["station"]]):
                    rows[s][g["station"]] = c
    if lost := set(waive) - used:
        print(f"   line.json lets through what does not exist: {', '.join(sorted(lost)[:6])}")
    return rows, sorted(faults, key=lambda q: (-q[0], list(G).index(q[1]))), open_


def show(M, S, G, most=14):
    rows, faults, open_ = standing(M, S, G)
    print(f"{M.about.get('title', M.home.name)}: {len(rows)} shots, mode {mode.of(M.home)[0] if M.made else 'a foreign film'}")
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
    return rows, faults, open_


# -------------------------------------------------------------------- the work
def orders(M, S, G):
    """One page for each piece of work. A piece goes back to the first station that has to do with its faults: what is drawn again there passes all later gates anew by itself."""
    _, faults, _ = standing(M, S, G)
    d = M.out / "orders"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.md"):
        f.unlink()
    st, first = {s["id"]: i for i, s in enumerate(S)}, {}
    for w, n, k, r in faults:
        if w > 1:
            for s in r["shots"] or [None]:
                first[s] = min(first.get(s, 99), st[r.get("back") or G[n]["back"]])
    work = defaultdict(list)
    for w, n, k, r in faults:
        i = st[r.get("back") or G[n]["back"]]
        mine = [s for s in r["shots"] if first.get(s) == i] if w > 1 else [s for s in r["shots"] if s in first and first[s] == i]
        if not mine and G[n]["per"] != "film":
            continue
        unit = S[i].get("unit", "shot")
        for u in dict.fromkeys(units(M, unit, s, r, k) for s in (mine if unit != "film" else mine[:1] or [None])):
            work[i, unit, u].append((w, n, k, r))
    helpers = mode.of(M.home)[1]["helpers"] if M.made else {}
    made = []
    for number, ((i, unit, u), F) in enumerate(sorted(work.items(), key=lambda q: (q[0][0], str(q[0][2]))), 1):
        f = d / f"{number:03d}-{S[i]['id']}-{str(u).replace('/', '-')}.md"
        f.write_text(order(M, S, G, S[i], unit, u, F, helpers), encoding="utf-8")
        made.append((f, S[i]["who"], u, len(F)))
    if made:
        print(f"{len(made)} orders in {d}. " + ", ".join(f"{n} for the {who}" for who, n in Counter(q[1] for q in made).items()) + '. Each to a helper of its own, with nothing but: "Read PAGE and do exactly what it says."')
        for f, who, u, n in made[:20]:
            print(f"  {f.name:44} {who}, {n} {'fault' if n == 1 else 'faults'}")
    return made


def units(M, unit, s, r, key):
    if unit == "scene":
        return M.shot(s)["scene"]
    if unit == "take":
        T = M.shot(s)["all_takes"]
        named = [t for _, t in T if key == t] or [t for w, t in T if key.split("-")[1:2] == [w]]
        return (named or [t for _, t in T] or [f"shot {s}"])[0]
    if unit == "place":
        return M.shot(s)["place"] or s
    return s if unit == "shot" else "film"


def order(M, S, G, st, unit, u, F, helpers):
    shots = [s for s in M.shots() if any(s["shot"] in r["shots"] for *_, r in F)] or M.shots()
    mine = [s for s in shots if unit == "film" or unit == "scene" and s["scene"] == u or unit == "take" and u in [*(t for _, t in s["all_takes"]), f"shot {s['shot']}"] or unit == "place" and s["place"] == u or s["shot"] == u] or shots
    names, cel = " ".join(s["shot"] for s in mine), f"{M.home / 'cel'}" if (M.home / "cel").exists() else f"python3 {HERE}/PROGRAM.py"
    fill = lambda t: t.replace("{film}", str(M.home)).replace("{cel}", cel).replace("{unit}", str(u)).replace("{shots}", names).replace("{skill}", str(HERE.parent))
    T = [f"# {st['title']}: {UNIT.get(unit, unit)} {u}" if unit != "film" else f"# {st['title']}: the whole film", "", f"You are the {st['who']}. Film: {M.home}. {st['does']}", "", "## What has to be put right"]
    for n, (w, g, k, r) in enumerate(sorted(F, key=lambda q: -q[0]), 1):
        T.append(f"{n}. {'' if w > 1 else '(only a remark) '}{r['say'] or G[g]['finds']}  [{g} {k}]" + (f"\n   Look at it: {r['picture']}" if r.get("picture") else ""))
    T += ["", "## What the film wants here"]
    for s in mine[:12]:
        i = M.shots().index(s)
        before, after = M.shots()[i - 1] if i else None, M.shots()[i + 1] if i + 1 < len(M.shots()) else None
        T.append(f"- Shot {s['shot']}, {s['n'] / M.fps:.1f} s, scene \"{s['scene']}\"" + (f" ({s['sentence']})" if s["sentence"] else "") + f". {s['what']}. {s['because']}" + (f". Seen: {', '.join(s['people'])}" if s["people"] else ""))
        T += [f"  {q['who']} says on picture {q['at']}: \"{q['says']}\"" for q in s["says"]]
        T += [f"  Picture {a[0]}: {a[1]}" for a in s["alive"] if isinstance(a, (list, tuple)) and len(a) > 1]
        for who, q in s["begins"].items():
            if who in s["people"] and q:
                T.append(f"  {who} {q}" + (f", and {s['ends'][who]} at the end" if s["ends"].get(who) not in (None, q) else ""))
        T += [f"  Before it: shot {before['shot']}, {before['what'] or before['because']}" for _ in [0] if before] + [f"  After it: shot {after['shot']}, {after['what'] or after['because']}" for _ in [0] if after]
    T += ["", "## How"] + [f"{n}. {fill(x)}" for n, x in enumerate(st["do"], 1)]
    T += ["", "## The gate", f"You are finished when this says that these shots have passed: `{fill('{cel} line gate {film} {shots}')}`. It costs nothing, call it as often as you like. After you, others look who do not know what you intended.",
          "Repair the cause, never the gate: no limits, no line.json, no words in \"meant\". Change nothing else in the film. If a fault is wrong or cannot be repaired from here, say so in your report and why.",
          f"You have {st.get('minutes', 45)} minutes. Then hand in the best you have.", "", "## Hand in", fill(st["hand in"])]
    if helpers:
        T += ["", "<!-- for whoever hands this out: " + "; ".join(f"{k}: {v['model']}, effort {v['effort']}" for k, v in helpers.items() if v.get("model")) + " -->"]
    return "\n".join(T) + "\n"


# -------------------------------------------------------------------- one round, and the end
def round_(home, W):
    w, rest, shots = words(W)
    M, began = Material(home), time.time()
    S, G = table()
    G = wanted(M, G, w)
    for s in shots:
        M.shot(s)
    if not M.shots():
        print("There is no storyboard yet: the first order is for the planner.")
    broken = programs(M, G, shots)
    if not w["free"] and M.shots():
        questions(M, G, shots, rest)
    rows, faults, open_ = show(M, S, G)
    made = orders(M, S, G)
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
    keys = {(n, p.key) for n, g in G.items() for p in M.pieces(g["per"], shots)}
    left = [q for q in open_ if q[:2] in keys]
    for n, k, why in left[:12]:
        print(f"open  {n} {k}: {why}")
    bad = sum(q[0] > 1 for q in mine)
    print(f"{'OK, passed' if not bad and not left and not broken else 'LOOK'}: {len(keys)} pieces at {len(G)} program gates, {bad} faults, {len(mine) - bad} to look at, {len(left)} open. The narrow questions come with line.py round")
    return int(bool(bad or left or broken))


def done(home):
    M = Material(home)
    S, G = table()
    G = wanted(M, G, words([])[0])
    rows, faults, open_ = show(M, S, G)
    waive, off = own(M)
    T = [f"# What was checked: {M.about.get('title', M.home.name)}", "", f"{len(rows)} shots. {'Everything has passed.' if not faults and not open_ else 'NOT finished: ' + str(sum(q[0] > 1 for q in faults)) + ' faults, ' + str(len(open_)) + ' pieces open.'}", "",
         "| Station | Gate | What it finds | Who looked | Pieces | Faults now |", "|---|---|---|---|---|---|"]
    for n, g in G.items():
        R = results(M, n)
        T.append(f"| {g['station']} | {n} | {g['finds']} | {next((r['by'] for r in R.values()), 'nobody')} | {len(R)} | {sum(r['weight'] > 1 for r in R.values())} |")
    T += ["", "## Let through by hand"] + ([f"- {k}: {v}" for k, v in {**waive, **off}.items()] or ["- nothing"])
    T += ["", "## Still standing"] + ([f"- {n} {k}: {r['say']}" for w, n, k, r in faults] or ["- nothing"])
    if (M.home / "missed.csv").exists():
        with open(M.home / "missed.csv", encoding="utf-8", newline="") as h:
            T += ["", "## What the client had to find"] + [f"- {r['shot']}: \"{r['said']}\". " + (f"Now found by: {r['which gate finds it now']}" if r["which gate finds it now"].strip() else "NO GATE FINDS IT YET") for r in csv.DictReader(h)]
    if (M.out / "rounds.csv").exists():
        T += ["", "## The rounds", "", *(f"    {x}" for x in (M.out / "rounds.csv").read_text(encoding="utf-8").splitlines())]
    (M.out / "report.md").write_text("\n".join(T) + "\n", encoding="utf-8")
    stop = bool(open_) or any(q[0] > 1 for q in faults)
    print(f"{'LOOK: not finished' if stop else 'OK: every gate has passed'}. {M.out / 'report.md'}")
    return int(stop)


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
    print(f"Kept in {f}. Repair the shot. Then close the hole: references/line.md, \"When the client finds something\". The last column says which gate finds it now; an empty one is work")
    return 0


def names():
    S, G = table()
    for s in S:
        print(f"\n{s['id'].upper()}  the {s['who']}. {s['does']}")
        for n, g in G.items():
            if g["station"] == s["id"]:
                print(f"   {n:14}{'program ' if g['kind'] == 'program' else 'checkers'}  {g['finds']}  (each {g['per']}{', from ' + g['from'] if g.get('from', 'sketch') != 'sketch' else ''})")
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
    if W[0] == "round" and len(W) > 1:
        return round_(W[1], W[2:])
    if W[0] == "gate" and len(W) > 1:
        return gate(W[1], W[2:])
    if W[0] == "done" and len(W) == 2:
        return done(W[1])
    if W[0] == "missed" and len(W) == 4:
        return missed(*W[1:])
    S, G = table()
    if W[0] == "orders" and len(W) == 2:
        M = Material(W[1])
        return int(bool(orders(M, S, wanted(M, G, words([])[0]))))
    if len(W) == 1:
        M = Material(W[0])
        _, faults, open_ = show(M, S, wanted(M, G, words([])[0]))
        return int(bool(faults or open_))
    print(__doc__)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Wrong, swarm.Wrong, mode.Wrong) as e:
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
