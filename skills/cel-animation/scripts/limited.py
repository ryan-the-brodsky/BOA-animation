#!/usr/bin/env python3
"""Limited animation: does a shot, a strip or a film MOVE like the style in which it is drawn? The stills can all be right, and the whole glides like cut-out puppets. Asked only of a film whose style has measured its own movement
("motion" in the profile.json of the style, for example kits/anime-elegant). Every other film is left alone. The rules in plain words: references/limited.md.

  limited.py check MOVIE [FILM] [FIRST LAST] [WORDS]     any strip, draft or cut: the exposure sheet of every shot, a table of every 30 seconds, what is refused and what to do. Without FILM it needs style=
  limited.py shots FILM [SHOT ...]                       the strips of these shots (FILM/out/strips), all that are there if none is named
  limited.py pass FILM MOVIE ...                         has all this passed? The answer that the hook and the film machine use: only what is refused and what is meant so
  limited.py plan FILM                                   the same rules for the charts and the storyboards, before anything is drawn
  limited.py rules FILM|STYLE                            the numbers of the style, and which of them are measured and which are guesses
  limited.py count FILE.json [style=NAME] [kind=talk]    how many shots of real work would each rule refuse? FILE: [{"name", "work", "n": pictures, "body": [pictures with a new drawing of a body], "small": [...], "camera": [...]}]

WORDS   style=anime-elegant   kind=quiet|talk|lively|action (else the storyboard says it: "moves", or it comes from "heat")   shots=201,202,... (the names, if they cannot be found by themselves)
        "strong=206:why"  the one shot of a scene that carries its strong movement   "meant=206:why"  a story reason, at least four words. "around": "feathers fall past him" in a shot of the storyboard: what moves there is no body. All are printed every time. In a film they stand in the storyboard: "strong": "why", "meant": {"motion": "why"}
        json=FILE   what was measured   brief   without the exposure sheets

HOW MUCH moves is judged over every stretch of 30 seconds and over the whole film, never on one shot: "from, to, body, at most, nothing, at least, what weighs most". HOW it moves is seen on the shot: a clock
of even twos, a long movement on ones and twos, a body that never stops. Such a shot is ASKED about and never refused by itself; the 30 seconds are, when three or more such shots fill more than half of them ("glides"). json=: "pass", "windows" [{"from", "to" (pictures), "shots", "body", "nothing", "limit": [body at most, nothing at least], "aim", "heavy": [[shot, share of the movement, how much
of its own time it moves]], "whole", "said": [[refuse | ask | look | meant | note, rule, words]]}], "shots" [{"shot", "at", "kind", "said", ...}].

In the sheet each picture is one sign: B a body is drawn anew, a what moves around it (feathers, flames, a machine; only if the film knows it), f something small (a face, a mouth), c only the camera, . nothing.
Ends with 0 = passes, 1 = refused, 2 = CANNOT RUN. A strip that belongs to a film leaves its result in FILM/out/motion; what has none is not joined, shown or sent (references/guard.md)."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import csv
import functools
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path[:0] = [p for p in (str(HERE),) if p not in sys.path]
from material import decided, read, write

KINDS = {"quiet": "quiet talk", "talk": "ordinary talk", "lively": "lively", "action": "action"}
GAP, STAY = 8, 3                                               # the ruler of stylekit/bodyshare.py: drawings at most 8 pictures apart are one movement, and it lasts until 3 pictures after its last drawing
LEAST = 12                                                     # pictures: a shorter shot says nothing about movement


class Wrong(Exception):
    pass


# -------------------------------------------------------------------- the numbers of the style
def style(where):
    """The movement a style has measured: the "motion" of its profile.json, with its "name". where: a film, a folder of a style, or its name. None: no style, or one that has not measured it. Then nothing here is asked."""
    p = Path(where)
    if (p / "about.json").is_file():
        said, f = decided(p, "style")
        near = (f.parent / said, ) if isinstance(said, str) and said.strip() else ()
    else:
        said, near = str(where), (p,)
    if not isinstance(said, str) or not said.strip():
        return None
    for d in (*near, Path(said), HERE.parent / "styles" / said, HERE.parents[2] / "kits" / said / "skills" / said):
        if (d / "profile.json").is_file():
            J = read(d / "profile.json", {}) or {}
            return {"name": J.get("name", said), **J["motion"]} if isinstance(J.get("motion"), dict) else None
    return None


def kind_of(b, R):
    """The kind of a scene: "moves" of its storyboard, else from its "heat". -> (kind, why the whole scene may move more, or "")"""
    q = b.get("moves")
    said, why = (q.get("is"), str(q.get("meant") or "")) if isinstance(q, dict) else (q, "")
    return said if said in KINDS else R["heat"].get(b.get("heat") or "talk", "talk"), why.strip()


def why_in(u, s):
    """"meant": {"motion": "why"} of a set-up or a shot. Other forms of "meant" speak of something else"""
    return next((str(q["meant"]["motion"]) for q in (s, u) if isinstance(q.get("meant"), dict) and q["meant"].get("motion")), "")


def reason(x):
    return len(str(x or "").split()) >= 4


def table(home, R):
    """Every shot of the storyboards in the order of the film: {"shot", "n", "scene", "kind", "strong": why, "meant": why, "all": why the scene may, "takes"}"""
    if not (Path(home) / "boards").is_dir():
        return pieces(Path(home), R)
    out = []
    for number, f in enumerate(sorted((Path(home) / "boards").glob("*.json")), 1):
        b = read(f, {})
        if not isinstance(b, dict) or not isinstance(b.get("shots"), list):
            continue
        kind, all_ = kind_of(b, R)
        for i, s in enumerate(b["shots"], 1):
            if not all(isinstance(s.get(k), (int, float)) for k in ("first", "stop")):
                continue
            u = (b.get("setups") or {}).get(s.get("setup")) or {}
            meant = why_in(u, s)
            if not meant and (flows := s.get("fluid")):        # the shot that flows is the treat of its scene (board.py), and flows on twos
                meant = f"it flows on purpose: {flows}"
            people = [p for p in [*(u.get("people") or ()), *(s.get("people") or ())] if isinstance(p, dict)]
            takes = {str(t) for p in people for t in [p.get("take"), *(q[1] for q in p.get("then") or () if len(q) > 1)] if t}
            out.append({"shot": f"{number}{i:02d}", "n": int(s["stop"] - s["first"]), "scene": f.stem, "kind": kind, "strong": str(s.get("strong") or ""), "meant": meant, "all": all_, "takes": takes, "around": str(s.get("around") or "")})
            if out[-1]["around"]:
                import limited_plan
                out[-1]["planned"] = sorted({j for p in people for j in limited_plan.drawn(home, p, out[-1]["n"]) or ()})
    return out


def pieces(home, R):
    """The same for a film with a machine of its own (kits/anime-elegant/film): its shots are the pieces it has filmed, and it says in meant.json what is meant: {"motion 103": "why"}, "fluid 103", "theatre 103", "walks 103", or "motion 1" for the
    whole scene. style.json: "moves": {"1": "quiet"}"""
    if not (home / "style.json").is_file():
        return []
    said, moves_, n = read(home / "meant.json", {}) or {}, (read(home / "style.json", {}) or {}).get("moves") or {}, {}
    if (home / "shots.csv").is_file():
        with open(home / "shots.csv", encoding="utf-8", newline="") as h:
            n = {r["shot"]: int(r["stop"]) - int(r["first"]) for r in csv.DictReader(h)}
    exact, lists = {}, sorted((home / "out").glob("*/list.txt"), key=lambda f: f.stat().st_mtime)
    joined = set()
    if lists:                                                  # the order in which the last film was joined
        n = {m: n.get(m, 0) for m in re.findall(r"([^/']+)\.mp4'", lists[-1].read_text(encoding="utf-8"))}
        joined = set(n)
    for d in ("proof", "cuts"):
        n.update({f.stem: pictures_in(f) for f in sorted((home / "out" / d).glob("*.mp4")) if "." not in f.stem})      # 209.123.part.mp4 is being written
    for k in n:                                                # its gate has counted the drawings of bodies that it laid down, for this very piece
        g = read(home / "out" / "gate" / f"{k}.json")
        q = ((g.get("checks") or {}).get("movement") or {}) if isinstance(g, dict) else {}
        if isinstance(q, dict) and g and g.get("filmed") and isinstance(q.get("drawn"), (int, float)):
            exact[k] = float(q["drawn"])
    why = lambda name: next((str(said[f"{k} {name}"]) if k == "motion" else f"{k}, by meant.json: {said[f'{k} {name}']}" for k in ("motion", "fluid", "theatre", "walks") if said.get(f"{k} {name}")), "")
    kind = lambda s: moves_ if isinstance(moves_, str) else moves_.get(s[0])
    return [{"shot": s, "n": k, "scene": s[0], "kind": kind(s) if kind(s) in KINDS else "talk", "strong": "", "meant": why(s), "all": str(said.get(f"motion {s[0]}") or ""), "takes": set(), "around": str(said.get(f"around {s}") or ""), "exact": exact.get(s), "joined": s in joined, "since": max([f.stat().st_mtime for d in ("proof", "cuts") if (f := home / "out" / d / f"{s}.mp4").is_file()] or [0])} for s, k in n.items()]


# -------------------------------------------------------------------- counting. Nothing here needs a picture, so plans and real work are counted alike
def moves(at):
    """[(first picture, pictures it lasts, how many drawings, [the drawings])]"""
    L = []
    for i in sorted(at):
        if L and i - L[-1][-1] <= GAP:
            L[-1].append(int(i))
        else:
            L.append([int(i)])
    return [(m[0], m[-1] - m[0] + STAY, len(m), m) for m in L]


def steps(at):
    """For how many pictures the drawings inside a movement stand"""
    at = sorted(at)
    return [b - a for a, b in zip(at, at[1:]) if b - a <= GAP]


def spans(s):
    """-> (the pictures on which a body moves, only a face, only the camera; the small drawings that count). s: {"n", "body", "small", "camera"}: the pictures on which something is new, from 0 on"""
    n, body, cam = s["n"], sorted(s["body"]), set(s.get("camera") or ())
    small = sorted(set(s.get("small") or ()) - set(body))
    at = sorted({*body, *small})
    seen = set(at)
    small = [i for i in small if not (i in cam and ({i - 1, i + 1} & seen))]      # small spots on neighbouring pictures while the camera moves are its own trembling, no drawings
    around = {i for a in s.get("around") or () for i in range(a, min(n, a + STAY))}
    on = {i for a, long, _, _ in moves(body) for i in range(a, min(n, a + long))}
    face = {i for a in small for i in range(a, min(n, a + STAY))} - on
    around -= on
    return on, face - around, {i for i in cam if i < n} - on - face - around, small, around


def own(s, t):
    """Flames, feathers, a machine, flags: large changes that are nobody's body. Pictures alone do not tell them apart reliably (references/limited.md), so the film has to know better: its storyboard names the shot ("around": "why"), and then only what the
    charts draw anew counts as a body; or the film has a machine of its own that has counted its drawings (out/gate). -> the shot with "around", the pictures of these changes, and "share", if only the share of the body is known"""
    if t.get("exact") is not None and len(spans(s)[0]) / s["n"] - t["exact"] > .15:
        return {**s, "body": [], "around": s["body"], "share": t["exact"], "why": f"by its own count bodies move for {100 * t['exact']:.0f} % here, the rest is what moves around them"}
    if reason(t.get("around")):
        return {**s, "body": sorted(t.get("planned") or ()), "around": sorted(set(s["body"]) - set(t.get("planned") or ())), "why": f"surroundings by the storyboard: {t['around']}. Of the body only the charts are counted" + ("" if t.get("planned") else ", and none says that it moves: look yourself")}
    return s


def counted(s):
    """What a shot does with its time"""
    n, body, cam, (on, face, only, small, around) = s["n"], sorted(s["body"]), set(s.get("camera") or ()), spans(s)
    M = moves(body)
    mine, every = steps(body), steps({*body, *small})
    row = lambda G: {k: sum(g == v if v < 3 else g >= 3 for g in G) for k, v in (("ones", 1), ("twos", 2), ("longer", 3))}
    return {"n": n, "on": s.get("share", len(on) / n), "around": len(around) / n, "face": len(face) / n, "camera": len(only) / n, "nothing": 1 - len(on | face | only | around) / n, "moves": M, "rests": [b[0] - a[0] - a[1] for a, b in zip(M, M[1:])],
            "body steps": row(mine), "steps": row(every), "drawings": len(body), "a second": 24 * len(body) / n, "camera with body": len(on & cam) / max(1, len(on))}


def share_long(G):
    return G["longer"] / max(1, sum(G.values()))


def judge(s, R, kind, strong="", meant=""):
    """One shot against the style -> (what was counted, [(ask|look|meant|note, rule, words)]). One shot is never refused for how it moves: it is asked about, and the 30 seconds around it refuse when such shots fill them"""
    c, out = counted(s), []
    E, step, move, one = R["kinds"].get(kind) or {}, R["steps"], R["move"], R["shot"]
    if c["n"] < LEAST:
        return c, [("note", "short", f"{c['n']} pictures are too short to say anything about movement")]
    known = "body" in E
    say = lambda hard, rule, text: out.append(("ask" if hard else "look", rule, text))
    every, own = c["steps"], c["body steps"]
    many = sum(every.values())
    if known and kind in step["asked"] and many >= step["of"] and (share_long(every) < step["longer"] or sum(own.values()) >= step["of"] and share_long(own) < step["longer"]):
        G = every if share_long(every) < step["longer"] else own
        say(False, "ones and twos", f"{100 * (1 - share_long(G)):.0f} % of {sum(G.values())} steps stand for only one or two pictures: that is full animation, and here it glides. Real work stands on threes (8 a second). Take drawings out: each one stays 3 pictures, the last one 4 or more")
    if many >= step["evenly of"] and every["twos"] >= step["evenly"] * many:
        say(known, "even twos", f"every step has the same two pictures ({every['twos']} of {many}): a clock, no gesture. Hold 6 pictures, cross the widest gap in one step, land on 2 or 3 close drawings of 3 or 4 pictures, stop dead")
    for a, long, k, at in c["moves"]:
        G = steps(at)
        if not (long > move["pictures"] or k > move["drawings"]) or len(G) < 3:
            continue
        fast = sum(g < 3 for g in G) / len(G) > 1 - step["longer"]
        where = f"the movement from picture {a} on has {k} drawings in {long} pictures (at most about {move['drawings']:g} in {move['pictures']:g}, the middle is {move['middle'][1]} in {move['middle'][0]})"
        if known and fast and kind in step["asked"]:
            say(True, "glide", f"{where}, all of it on ones and twos: it glides. Make it 4 or 5 drawings on threes: one big step, then two small ones, then nothing")
        elif known:
            say(False, "long movement", f"{where}. Is it the one that counts? Else shorten it")
        if (amount := s.get("amount")) and len(at) >= 8:
            v = [amount[str(i)] if str(i) in amount else amount.get(i, 0) for i in at]
            if sum(v) and max(v) / sum(v) * len(v) < R["snap"]["drawn"]:
                say(False, "no snap", f"the movement from picture {a} on changes about as much in every drawing (the largest step is {max(v) / sum(v) * len(v):.1f} times the middle one): no step in it is a snap")
    if known and (long := max((m[1] for m in c["moves"]), default=0)) > move["longest"]:
        say(kind in step["asked"], "no rest", f"a body moves for {long} pictures without a rest, more than {move['longest']}. Break it up: move, stand for 6 pictures or more, move")
    if known and kind in step["asked"] and c["nothing"] + c["camera"] < one["still"]:
        say(False, "never still", f"something is drawn anew all the time, only {100 * (c['nothing'] + c['camera']):.0f} % of the shot stands still. Let everything stop: before the gesture, after it, and when the line has ended")
    if s.get("why"):
        out.append(("note", "surroundings", s["why"]))
    elif (q := s.get("scattered")) and q[0] >= R["around"]["parts"] and q[1] < R["around"]["largest"]:
        say(False, "surroundings?", f"what changes falls into {q[0]:.0f} separate places: flames, feathers, a crowd, a machine? Then name it in the shot, \"around\": \"what it is, in four words\", and it does not count as a body")
    if known and c["on"] > one["body"]:
        say(False, "much movement", f"a body moves for {100 * c['on']:.0f} % of the shot; nine tenths of the time of real talk lie in shots with at most {100 * one['body']:.0f} %. Alone that is no fault: the 30 seconds around it decide")
    if c["camera with body"] > .5 and c["moves"] and sum(own.values()) >= 3:
        say(False, "camera over body", f"the camera moves on every picture while a body moves on its own drawings ({100 * c['camera with body']:.0f} % of the movement). One at a time: first the camera, then the body")
    if not known:
        out.append(("note", "not measured", f"how much {KINDS.get(kind, kind)} moves in the style {R['name']} is not measured yet: nothing is refused here, and nothing is proved. Measure such scenes with stylekit/bodyshare.py first"))
    if strong and reason(strong):
        out = [("meant", r, f"{t}. This is the strong movement of its scene: {strong}") if k == "ask" else (k, r, t) for k, r, t in out]
        out.append(("meant", "strong", f"it carries the one strong movement of the scene: {strong}"))
    if meant and reason(meant):
        out = [("meant", r, f"{t}. Meant so: {meant}") if k == "ask" else (k, r, t) for k, r, t in out]
        out.append(("meant", "meant", f"meant so: {meant}"))
    return c, out


def clock(f):
    return f"{int(f) // 1440}:{int(f) // 24 % 60:02d}"


def windows(parts, R, plan=False):
    """Every stretch of 30 seconds, one each second, and the film as a whole: here, and not in one shot, one sees too much movement. parts: the shots in their order, [{"shot", "n", "kind", "s", "free": the story reason of its scene, if it is meant so}].
    What is allowed comes from the kinds of its shots, weighted by their length. A reason of one shot lets its form pass, but its time counts here; only a reason for the whole scene ("moves": {"is": ..., "meant": "why"}) takes it out, and so does action, which is not measured. plan: only the body, a plan cannot know when nothing moves.
    -> [{"from", "to", "shots", "counted": pictures, "body", "nothing" (with the camera alone), "around": what moves and is no body, "glides": the share of shots that are asked about, "limit": [body at most, nothing at least], "aim", "heavy": [[shot, its share of the movement, how much of its time it moves], two of them], "whole", "said"}]"""
    W, rows, at, bounds = R["window"], [], 0, []
    sums = {k: [0.] for k in ("n", "body", "still", "around", "most", "least", "aim", "rest", "glide")}
    for p in parts:
        E = R["kinds"].get(p["kind"]) or {}
        on, face, only, _, around = spans(p["s"])
        share, off = p["s"].get("share"), on | face | around
        yes = "body" in E and not p.get("free")
        glide = any(k == "ask" for k, *_ in p.get("said") or ())
        bounds.append((at, at + p["n"], p, on if yes else set(), share if yes else None))
        for i in range(p["n"]):
            for k, v in (("n", 1), ("body", i in on if share is None else share), ("still", i not in off), ("around", i in around), ("glide", glide), ("most", E["body"][1] if yes else 0), ("aim", E["body"][0] if yes else 0), ("least", E["nothing"][1] if yes else 0), ("rest", E["nothing"][0] if yes else 0)):
                sums[k].append(sums[k][-1] + (v if yes else 0))
        at += p["n"]
    if not at:
        return []
    size = min(at, int(24 * W["seconds"]))
    starts = [(a, a + size, at == size) for a in sorted({*range(0, at - size + 1, 24), at - size})] + ([(0, at, True)] if at > size else [])
    for a, z, whole in starts:
        d = {k: v[z] - v[a] for k, v in sums.items()}
        inside = [(max(a, x), min(z, y), p, [i for i in on if a <= x + i < z] if share is None else range(int(share * (min(z, y) - max(a, x))))) for x, y, p, on, share in bounds if x < z and y > a]
        n, said = d["n"], []
        wider, lower = (0, 0) if z - a > size else (W["wider"], W["lower"])      # a piece of a real work differs more than the whole
        row = {"from": a, "to": z, "shots": [p["shot"] for _, _, p, _ in inside], "around": 0, "glides": 0, "counted": int(n), "whole": whole, "body": None, "nothing": None, "limit": None, "aim": None, "heavy": [], "said": said}
        rows.append(row)
        if not n:
            said.append(("note", "not measured", "nothing in it can be judged: action is not measured, or all of it is meant so"))
            continue
        row.update({"body": round(d["body"] / n, 3), "nothing": None if plan else round(d["still"] / n, 3), "around": round(d["around"] / n, 3), "glides": round(d["glide"] / n, 3), "limit": [round(d["most"] / n + wider, 3), round(d["least"] / n - lower, 3)], "aim": [round(d["aim"] / n, 3), round(d["rest"] / n, 3)]})
        much = sorted(((len(on), y - x, p["shot"]) for x, y, p, on in inside), reverse=True)
        row["heavy"] = [[shot, round(m / max(1, d["body"]), 2), round(m / k, 2)] for m, k, shot in much[:2] if m]
        enough = n >= 24 * W["least"] and (len(inside) > 1 or z - a >= 24 * W["seconds"])
        tail = "" if enough else f" (only a hint: {len(inside)} shot{'s' * (len(inside) > 1)}, {n / 24:.0f} s that count; it is refused from two shots and {W['least']} s on)"
        calm = " and ".join(f"{q[0]} (moves for {100 * q[2]:.0f} % of its time)" for q in row["heavy"])
        if row["body"] > row["limit"][0]:
            said.append(("refuse" if enough else "look", "movement", f"a body moves for {100 * row['body']:.0f} % of the time, at most {100 * row['limit'][0]:.0f}, aim at {100 * row['aim'][0]:.0f}. Calm first: {calm}. Take whole movements out, do not make them slower{tail}"))
        if not plan and row["nothing"] < row["limit"][1]:
            said.append(("refuse" if enough else "look", "stillness", f"only {100 * row['nothing']:.0f} % of the time nothing is drawn anew, at least {100 * row['limit'][1]:.0f}, aim at {100 * row['aim'][1]:.0f}. While somebody talks only the mouth moves, and after a gesture everything stands{tail}"))
        who = [p["shot"] for _, _, p, _ in inside if any(k == "ask" for k, *_ in p.get("said") or ())]
        if row["glides"] > W["glides"] and len(who) >= W["row"]:
            said.append(("refuse" if enough else "look", "gliding", f"shots that glide or never stop fill {100 * row['glides']:.0f} % of the time ({', '.join(who)}), at most {100 * W['glides']:.0f}. One may, a row of them may not: give some of them a hold, one large step on threes and a stop{tail}"))
    return rows


def excess(w):
    """How far a window is over its limits. Below 0: it is inside them"""
    return -9. if w["body"] is None else max(w["body"] - w["limit"][0], -9. if w["nothing"] is None else w["limit"][1] - w["nothing"], .5 * any(k == "refuse" and r == "gliding" for k, r, _ in w["said"]) * w["glides"])


def worst(L):
    """Of refused windows that overlap only the worst: [window]"""
    out, end = [], -1
    for w in [w for w in L if any(k == "refuse" for k, *_ in w["said"]) and not (w["whole"] and len(L) > 1)]:
        if w["from"] < end and excess(w) > excess(out[-1]):
            out[-1] = w
        elif w["from"] >= end:
            out.append(w)
        end = max(end, w["to"]) if w["from"] >= end else end
    return out + [w for w in L if w["whole"] and len(L) > 1 and any(k == "refuse" for k, *_ in w["said"])]


def name_of(w):
    return "whole film" if w["whole"] and w["to"] - w["from"] > 720 else f"{clock(w['from'])} to {clock(w['to'])}"


def window_table(L):
    """The windows for the eye: of all that begin within the same 10 seconds the worst"""
    if not L:
        return []
    out, rows = ["  from     to    body   at most  nothing  at least  around  gliding  what weighs most (its share of the movement)     shots"], {}
    for w in L:
        k = "whole" if w["whole"] else w["from"] // 240
        rows[k] = w if k not in rows or excess(w) > excess(rows[k]) else rows[k]
    number = lambda v: "   -" if v is None else f"{100 * v:3.0f}%"
    for w in rows.values():
        lim = w["limit"] or [None, None]
        heavy = ", ".join(f"{h[0]} ({100 * h[1]:.0f} %)" for h in w["heavy"]) or "nothing"
        out.append(f"  {clock(w['from']):>5}  {clock(w['to']):>5}  {number(w['body'])}    {number(lim[0])}     {number(w['nothing'])}      {number(lim[1])}    {number(w['around'])}     {number(w['glides'])}  {heavy:46.46s}  {w['shots'][0]}{' to ' + w['shots'][-1] if len(w['shots']) > 1 else ''}"
                   + ("  REFUSED" if any(k == "refuse" for k, *_ in w["said"]) else "  look" if any(k == "look" for k, *_ in w["said"]) else "") + ("  (the whole film)" if w["whole"] and w["to"] - w["from"] > 720 else ""))
    return out


# -------------------------------------------------------------------- reading a movie
PARTS, LONG, WARM = 3, 1500, 12                                # programs that read a movie at once, if it has so many pictures; and so many pictures each reads before its own, because motion.py remembers six


@functools.lru_cache(maxsize=1)
def scanned(movie, a, b):
    """motion.scan, a long movie in parts, each in a program of its own. The numbers are the same, to the last digit (selftest_limited.py)"""
    import numpy as np
    import motion
    n = min(b + 1, pictures_in(movie)) - a
    if n < LONG:
        return motion.scan(str(movie), a, b)
    step = -(-n // PARTS // 3) * 3                             # motion.py looks at a slow camera on every third picture
    with tempfile.TemporaryDirectory(prefix="limited-") as d:
        jobs = [(max(a, x - WARM), x, x + step - 1 if x + step < a + n else b, f"{d}/{k}.npz") for k, x in enumerate(range(a, a + n, step))]
        P = [subprocess.Popen([sys.executable, "-B", str(HERE / "limited.py"), "_part", str(movie), *map(str, j)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for j in jobs]
        said = [p.communicate()[0] for p in P]
        if any(p.returncode for p in P):
            raise Wrong(f"{movie} could not be read in parts: {[t for p, t in zip(P, said) if p.returncode][0][-300:]}")
        L = []
        for *_, f in jobs:
            with np.load(f) as z:
                L.append({k: z[k] for k in z.files})
    L = [q for q in L if len(q["nr"])]
    return {k: L[0][k] if k == "shape" else np.concatenate([q[k] for q in L]) for k in L[0]} if L else None


def part(movie, start, first, last, file):
    """One part: read from start on, keep first to last. One picture more is read, because a flash is told from a cut by the picture after it"""
    import numpy as np
    sys.path[:0] = [str(HERE / "stylekit")]
    import motion
    S = motion.scan(movie, int(start), int(last) + 1)
    keep_ = (S["nr"] >= int(first)) & (S["nr"] <= int(last)) if S else []
    np.savez(file, **({k: v if k == "shape" else v[keep_] for k, v in S.items()} if S else {"nr": np.zeros(0)}))
    return 0


def measured(movie, a=0, b=10 ** 9, cuts=()):
    """[{"at", "n", "body", "small", "camera", "amount"}] of the shots of a movie. cuts: how many pictures each shot has, if the table knows it: two shots that look alike have no cut that one can see"""
    sys.path[:0] = [p for p in (str(HERE / "stylekit"),) if p not in sys.path]
    import cv2
    import numpy as np
    import bodyshare
    import motion
    c = cv2.VideoCapture(str(movie))
    fps = c.get(cv2.CAP_PROP_FPS)
    c.release()
    if not 23 <= fps <= 25.5:
        raise Wrong(f"{movie} " + (f"runs at {fps:.4g} pictures a second, and every number here means 24. First: ffmpeg -i IN -vf fps=24 OUT.mp4" if fps else "cannot be read"))
    S = scanned(movie, a, b)
    if S is None:
        raise Wrong(f"{movie} cannot be read")
    parts = motion.shots(S)
    if cuts and sum(cuts) == len(S["nr"]):
        at = [sum(cuts[:i]) for i in range(len(cuts))]
        parts = [(p, p + n - 1) for p, n in zip(at, cuts)]
    out = []
    for p, q in parts:
        k = bodyshare.kinds(S, p, q)
        body = [int(i) for i in np.nonzero(k >= 2)[0]]
        out.append({"at": int(S["nr"][p]), "n": len(k), "body": body, "small": [int(i) for i in np.nonzero(k == 1)[0]], "camera": [int(i) for i in np.nonzero(motion.moving_camera(S, p, q))[0]],
                    "amount": {str(i): round(float(S["new"][p + i]) * 100, 2) for i in body}})
        apart = []
        for i in body:                                         # how many separate places change at once, and how much of it the largest is
            _, _, st, _ = cv2.connectedComponentsWithStats((S["cell"][p + i] > 20).astype(np.uint8), connectivity=8)
            apart.append((len(st) - 1, st[1:, 4].max() / st[1:, 4].sum() if len(st) > 1 else 1.))
        if len(apart) >= 4:
            out[-1]["scattered"] = [round(float(v), 2) for v in np.median(apart, 0)]
    return out


def pictures_in(movie):
    import cv2
    c = cv2.VideoCapture(str(movie))
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    c.release()
    return n


def along(T, S):
    """A cut of a film with a machine of its own, some of whose shots have been filmed again since: the shots are laid along the cuts found, and one that has another length now gets the length it had. -> the shots with the lengths of the cut, or []"""
    T = [t for t in T if t.get("joined")]
    end = S[-1]["at"] + S[-1]["n"]
    C = {s["at"] for s in S} | {end}
    near = lambda x: next((x + d for d in (0, 1, -1) if x + d in C), None)
    def fits(p, i):                                            # does shot i start at p? a cut that nobody found may lie between two
        if i >= len(T):
            return p == end
        a = near(p + T[i]["n"])
        return a is not None or i + 1 < len(T) and near(p + T[i]["n"] + T[i + 1]["n"]) is not None
    out, p, other = [], 0, 0
    for i, t in enumerate(T):
        if fits(p, i):
            q = near(p + t["n"]) or p + t["n"]
        else:
            q = next((c for c in sorted(C) if c > p and fits(c, i + 1)), None)
            other += 1
            if q is None:
                return []
        out.append({**t, "n": q - p, **({} if q - p == t["n"] else {"exact": None})})
        p = q
    return out if p == end and other <= len(T) / 5 else []


def called(movie, T):
    """The shots that the name of a movie says: 203_1920.mp4, or a pair 201-206 in it"""
    names, stem = [t["shot"] for t in T], Path(movie).stem
    if (m := re.match(r"([0-9]+[a-z]?)(?=_|$|\.)", stem)) and m[1] in names:
        return [T[names.index(m[1])]]
    return next((T[names.index(a):names.index(b) + 1] for a, b in re.findall(r"(?<!\d)(\d{3,4}[a-z]?)-(\d{3,4}[a-z]?)(?!\d)", stem) if a in names and b in names and names.index(a) <= names.index(b)), [])


def which(movie, T):
    """Which shots of the film are in this movie? By its name (203_1920.mp4, or a pair 201-206 in it), else by its length: the one row of neighbours that has exactly so many pictures. [] = nobody knows"""
    n = pictures_in(movie)
    if (L := called(movie, T)) and abs(sum(t["n"] for t in L) - n) <= 1:
        return L
    found = []
    for i in range(len(T)):
        k = 0
        for j in range(i, len(T)):
            k += T[j]["n"]
            if k >= n:
                found += [T[i:j + 1]] * (k == n and j > i)
                break
    return found[0] if len(found) == 1 else []


# -------------------------------------------------------------------- the exposure sheet
def sheet(s, c):
    sign = ["."] * s["n"]
    for key, x in (("camera", "c"), ("small", "f"), ("around", "a"), ("body", "B")):
        for i in s.get(key) or ():
            if i < s["n"]:
                sign[i] = x
    out = [f"    {i:>5}  " + " ".join("".join(sign[j:j + 12]) for j in range(i, min(i + 72, s["n"]), 12)) for i in range(0, s["n"], 72)]
    for j, (a, long, k, at) in enumerate(c["moves"]):
        rest = f", then rests {c['rests'][j]}" if j < len(c["rests"]) else f", then rests {max(0, s['n'] - a - long)} until the cut"
        out.append(f"      movement from {a}: {k} drawing{'s' * (k > 1)} in {long} pictures, standing {'-'.join(str(b - q) for q, b in zip(at, at[1:])) or 'alone'}{rest}")
    G = c["steps"]
    m = max(1, sum(G.values()))
    return out + [f"      a body {100 * c['on']:.0f} %, only a face {100 * c['face']:.0f}, only the camera {100 * c['camera']:.0f}, what is around them {100 * c['around']:.0f}, nothing {100 * c['nothing']:.0f}; {c['a second']:.1f} drawings of a body a second; steps: ones {100 * G['ones'] / m:.0f} %, twos {100 * G['twos'] / m:.0f}, threes and longer {100 * G['longer'] / m:.0f}"]


# -------------------------------------------------------------------- what has passed
def mark(movie):
    """The fingerprint of a movie by its content: its length and sixty-four samples"""
    f = Path(movie)
    n, h = f.stat().st_size, hashlib.sha256()
    h.update(str(n).encode())
    with open(f, "rb") as x:
        for k in range(64):
            x.seek(n * k // 64)
            h.update(x.read(65536))
    return h.hexdigest()[:20]


def rules_mark(R, T):
    """A result holds only for the numbers, the program and the storyboard with which it was found"""
    q = [R, sorted((str([t.get(k) for k in ("shot", "n", "kind", "strong", "meant", "all", "around", "exact", "planned")]) for t in T)), hashlib.sha256(Path(__file__).read_bytes()).hexdigest()]
    return hashlib.sha256(json.dumps(q, sort_keys=True).encode()).hexdigest()[:20]


def look(movie, home=None, R=None, a=0, b=10 ** 9, kind=None, names=(), strong={}, meant={}):
    """Everything about one movie: {"pass", "shots": [...], "windows": [...], "scenes": [what stands against a scene], "says": [lines]}"""
    R = R or style(home)
    if R is None:
        raise Wrong("this film has no style that has measured its own movement, so nothing is asked here. style=anime-elegant asks all the same")
    T = table(home, R) if home else []
    by = {t["shot"]: t for t in T}
    if odd := [n for n in names if T and n not in by]:
        raise Wrong(f"there is no shot {', '.join(odd)} in the storyboards")
    known = ([by[n] for n in names] if names and T else which(movie, T) if T and not a and b >= 10 ** 9 else [])
    says = []
    S = measured(movie, a, b, [t["n"] for t in known])
    if not known and T and not a and b >= 10 ** 9 and len(L := called(movie, T)) == len(S):      # the storyboard has got other lengths since, but the name and the number of its cuts still say what it is
        known = L
    if not known and T and not a and b >= 10 ** 9 and S and (L := along(T, S)):
        known, S = L, measured(movie, a, b, [t["n"] for t in L])
        says.append("NOTE the shots are known by the list of the last joining; some have been filmed again since then")
    for i, t in enumerate(known):                              # a piece that was filmed after this movie: its count is not the count of what is seen here
        if t.get("exact") is not None and t.get("since", 0) > Path(movie).stat().st_mtime:
            known[i] = {**t, "exact": None}
    if known and len(known) != len(S):
        known = []
    out, strongs = [], {}
    if home and not known and not kind:
        says.append("NOTE which shots these are, nobody can tell from the name or the length: they are judged as ordinary talk. Say shots=201,202 or kind=")
    for i, s in enumerate(S):
        t = known[i] if known else {"shot": names[i] if i < len(names) else f"at {s['at']}", "scene": "the strip", "kind": kind or "talk", "strong": "", "meant": "", "all": ""}
        k, st, me = kind or t["kind"], strong.get(t["shot"]) or t["strong"], meant.get(t["shot"]) or t["meant"]
        s = own(s, t)
        c, said = judge(s, R, k, st, me)
        if reason(st):
            strongs.setdefault(t["scene"], []).append(t["shot"])
        for word, why in (("strong", st), ("meant", me), ("around", t.get("around") or "")):
            if why and not reason(why):
                said.append(("refuse", word, f'"{word}" wants a story reason of at least four words, not {why!r}'))
        out.append({"shot": t["shot"], "at": s["at"], "kind": k, "said": said, "s": s, "c": c, "free": t["all"] if reason(t["all"]) else ""})
    q = {"movie": str(movie), "style": R["name"], "shots": out, "windows": windows([{**x, "n": x["c"]["n"]} for x in out], R), "scenes": one_strong(strongs), "says": says}
    return {"pass": good(q), **q}


def one_strong(strongs):
    return [{"scene": n, "said": [("refuse", "strong", f"{len(L)} shots carry \"the one strong movement\" of this scene ({', '.join(L)}). One of them does, the others are quiet")]} for n, L in strongs.items() if len(L) > 1]


def good(q):
    return not any(w == "refuse" for x in (*q["shots"], *q["windows"], *q["scenes"]) for w, *_ in x["said"])


WORD = {"refuse": "REFUSED", "ask": "ASKED  ", "look": "look   ", "meant": "MEANT  ", "note": "NOTE   "}


def tell(q, brief=False):
    for x in q["says"]:
        print(x)
    for x in q["shots"]:
        no = any(w == "refuse" for w, *_ in x["said"])
        ask = any(w == "ask" for w, *_ in x["said"])
        print(f"\n{'REFUSED' if no else 'ASKED  ' if ask else 'passes '} shot {x['shot']}, {x['c']['n']} pictures from {x['at']} on, {KINDS.get(x['kind'], x['kind'])}")
        for line in [] if brief else sheet(x["s"], x["c"]):
            print(line)
        for w, rule, text in x["said"]:
            print(f"  {WORD[w]} {rule}: {text}")
    print("\nEvery 30 seconds of it (a strip that is shorter is one window)")
    for line in window_table(q["windows"]):
        print(line)
    bad = worst(q["windows"])
    for w in bad or [w for w in q["windows"] if w["said"]][:1]:
        for k, rule, text in w["said"]:
            print(f"  {WORD[k]} {name_of(w)}, {rule}: {text}")
    for x in q["shots"]:
        if x.get("free"):
            print(f"  MEANT   {x['shot']} does not count in the windows: {x['free']}")
    for x in q["scenes"]:
        for w, rule, text in x["said"]:
            print(f"  {WORD[w]} scene {x['scene']}, {rule}: {text}")
    n = [x["shot"] for x in q["shots"] if any(w == "ask" for w, *_ in x["said"])]
    print(f"\n{'PASSES' if q['pass'] else 'REFUSED'} as {q['style']}: {len(n)} of {len(q['shots'])} shots glide or never stop{' (' + ', '.join(n) + ': look at them, one alone refuses nothing)' if n else ''}, {sum(any(k == 'refuse' for k, *_ in w['said']) for w in q['windows'])} of {len(q['windows'])} windows refused. "
          "This cannot tell whether a pose is good and whether the right thing moves: look at it at full speed")


def short(q, most=5):
    """The refusals in a few lines, for whoever only wants to know what to do"""
    L = [f"shot {x['shot']}, {rule}: {text}" for x in q["shots"] for w, rule, text in x["said"] if w == "refuse"]
    L += [f"window {name_of(x)}, {rule}: {text}" for x in worst(q["windows"]) for w, rule, text in x["said"] if w == "refuse"]
    L += [f"scene {x['scene']}, {rule}: {text}" for x in q["scenes"] for w, rule, text in x["said"] if w == "refuse"]
    return L[:most] + [f"and {len(L) - most} more"] * (len(L) > most)


def asked(q):
    """The shots that glide or never stop, each with its first reason"""
    return [f"{x['shot']}, {L[0]}" for x in q["shots"] if (L := [f"{rule}: {text}" for w, rule, text in x["said"] if w == "ask"])]


def meant_in(q):
    return list(dict.fromkeys([f"{x['shot']}: {t}" for x in q["shots"] for w, r, t in x["said"] if w == "meant" and r in ("meant", "strong")] + [f"{x['shot']}: meant so: {x['free']}" for x in q["shots"] if x.get("free") and not any(r == "meant" for _, r, _ in x["said"])]))


def passed(home, movie, R=None, measure=True):
    """Has this movie passed, as it is now, by the storyboards as they are now? What nobody has measured is measured here and kept. -> the result, or None if it was not to be measured"""
    home, R = Path(home), R or style(home)
    q = read(place(home, movie, R))
    if isinstance(q, dict) and q.get("rules") == rules_mark(R, table(home, R)):
        return q
    return keep(home, movie, R, look(movie, home, R)) if measure else None


def place(home, movie, R):
    """Where the result of a movie lies. Two shots can have the same pictures, and belong to different scenes"""
    w = which(movie, table(home, R))
    return Path(home) / "out" / "motion" / f"{mark(movie)}{'-' + w[0]['shot'] if w else ''}.json"


def keep(home, movie, R, q):
    f = place(home, movie, R)
    f.parent.mkdir(parents=True, exist_ok=True)
    write(f, {**q, "rules": rules_mark(R, table(home, R)), "when": time.strftime("%Y-%m-%d %H:%M")})
    return read(f)


def several(home, movies, R=None):
    """Strips that become one film, or movies that somebody wants to see. Shots that follow each other in the film are read as one stretch, and its windows go over the borders of strips and scenes. -> as look(), with "movies": [(file, no shot of it refused)]"""
    R = R or style(home)
    T, runs, says, files = table(home, R), [], [], []
    order, strongs, shots = {t["shot"]: i for i, t in enumerate(T)}, {}, {}
    for m in movies:
        q = passed(home, m, R)
        L = [x if x["shot"] in order else {**x, "shot": f"{Path(m).stem}, {x['shot']}"} for x in q["shots"]]
        shots.update({x["shot"]: x for x in L})
        if not all(x["shot"] in order for x in L):
            runs.append(L)
        says += [f"{Path(m).name}: {t}" for t in q["says"]]
        files.append((str(m), not any(w == "refuse" for x in q["shots"] for w, *_ in x["said"])))
    last = None
    for t in T:
        if t["shot"] in shots:
            if last != order[t["shot"]] - 1:
                runs.append([])
            runs[-1].append(shots[t["shot"]])
            last = order[t["shot"]]
            if reason(t["strong"]):
                strongs.setdefault(t["scene"], []).append(t["shot"])
    q = {"style": R["name"], "shots": list(shots.values()), "windows": [w for L in runs for w in windows([{**x, "n": x["c"]["n"]} for x in L], R)], "scenes": one_strong(strongs), "says": says, "movies": files}
    return {"pass": good(q), **q}


# -------------------------------------------------------------------- how many real shots would be refused
def count(file, R, kind):
    L = read(file)
    if not isinstance(L, list) or not L:
        raise Wrong(f"{file} is no list of shots")
    rules, work, short_ = {}, {}, 0
    for s in L:
        c, said = judge(s, R, kind)
        short_ += c["n"] < LEAST
        work.setdefault(s.get("work", "?"), []).append({"shot": s.get("name", "?"), "n": c["n"], "kind": kind, "s": s})
        for w, r in {(w, r) for w, r, _ in said if w in ("ask", "look")}:
            rules.setdefault((w, r), []).append(s.get("name", "?"))
    n = len(L) - short_
    print(f"{n} shots, judged as {KINDS[kind]}")
    for (w, r), who in sorted(rules.items(), key=lambda q: (q[0][0] != "ask", -len(q[1]))):
        print(f"  {WORD[w]} {r:18s} {len(who):3} = {100 * len(who) / n:4.1f} %   {', '.join(who[:9])}{' ...' if len(who) > 9 else ''}")
    who = {x for (w, _), q in rules.items() if w == "ask" for x in q}
    print(f"  asked about by one rule or more: {len(who)} = {100 * len(who) / n:.1f} %")
    print("  each work as one stretch, its windows of 30 seconds (none is longer than that if it says 1)")
    for name, C in work.items():
        L = windows(C, R)
        w = max(L, key=excess)
        print(f"  {name:28.28s} {sum(p['n'] for p in C) / 24:5.0f} s  {len(L)} window{'s' * (len(L) > 1)}, the worst: " + (f"body {100 * w['body']:.0f} %, nothing {100 * w['nothing']:.0f} %  " if w["body"] is not None else "") + ("; ".join(f"{WORD[k].strip()} {r_}" for k, r_, _ in w["said"]) or "passes"))
    return 0


def rules(R):
    print(f"{R['name']}: {R['about']}")
    for k, q in R["kinds"].items():
        print(f"  {KINDS[k]:14s} " + (f"a body moves: aim {q['body'][0]:.2f}, refused over {q['body'][1]:.2f}; nothing moves: aim {q['nothing'][0]:.2f}, refused under {q['nothing'][1]:.2f}. {q['basis']}" if "body" in q else q["basis"]))
    for k in ("window", "around", "move", "steps", "shot", "snap", "plan"):
        print(f"  {k}: " + ", ".join(f"{a} {b}" for a, b in R[k].items() if a != "basis") + f". {R[k]['basis']}")
    return 0


# -------------------------------------------------------------------- the words of the command
def main(A):
    if A[:1] == ["_part"]:
        return part(*A[1:])
    if len(A) < 2 or A[0] not in ("check", "shots", "pass", "plan", "rules", "count"):
        print(__doc__)
        return 2
    W, rest, strong, meant = {}, [], {}, {}
    for w in A[1:]:
        k, eq, v = w.partition("=")
        if k in ("strong", "meant") and eq:
            n, _, why = v.partition(":")
            if not reason(why):
                raise Wrong(f'"{k}=SHOT:why" wants a story reason of at least four words')
            (strong if k == "strong" else meant)[n.strip()] = why.strip()
        elif k in ("style", "kind", "shots", "json") and eq:
            W[k] = v
        elif w == "brief":
            W["brief"] = True
        else:
            rest.append(w)
    if W.get("kind", "talk") not in KINDS:
        raise Wrong(f"kind= is one of {', '.join(KINDS)}")
    known = lambda R, what: R or stop_(f"{what} has no measured movement of its own (\"motion\" in its profile.json). Nothing is asked there")

    def stop_(t):
        raise Wrong(t)
    if A[0] == "count":
        return count(rest[0], known(style(W.get("style", "anime-elegant")), W.get("style")), W.get("kind", "talk"))
    if A[0] == "rules":
        return rules(known(style(rest[0]), rest[0]))
    if A[0] == "plan":
        import limited_plan
        return limited_plan.film(rest[0], known(style(rest[0]), rest[0]))
    if A[0] == "shots":
        home = Path(rest[0]).resolve()
        R, names = known(style(home), rest[0]), rest[1:]
        F = {}
        for d in ("proof", "cuts") if not (home / "boards").is_dir() else ():
            F.update({f.stem: f for f in (home / "out" / d).glob("*.mp4")})
        for f in sorted((home / "out" / "strips").glob("*_*.mp4"), key=lambda f: f.stat().st_mtime):
            if re.fullmatch(r".+_\d+", f.stem):                # the newest strip of each shot
                F[f.stem.rpartition("_")[0]] = f
        T = [t["shot"] for t in table(home, R)]
        if lack := [n for n in names if n not in F]:
            raise Wrong(f"no strip of {', '.join(lack)} is there. First: cel night print FILM {' '.join(lack)}")
        q = several(home, [F[n] for n in (names or [n for n in T if n in F])], R)
        tell(q, W.get("brief"))
        return 0 if q["pass"] else 1
    if A[0] == "pass":
        home = Path(rest[0]).resolve()
        R = style(home)
        if R is None:                                          # no measured movement: nothing is asked
            return 0
        q = several(home, rest[1:], R)
        for t in meant_in(q):
            print(f"MEANT {t}")
        for t in asked(q):
            print(f"ASKED shot {t}")
        for t in [] if q["pass"] else short(q, 40):
            print(f"REFUSED {t}")
        for t in q["says"] if not q["pass"] else ():
            print(t)
        return 0 if q["pass"] else 1
    movie, rest = Path(rest[0]), rest[1:]
    if not movie.is_file():
        raise Wrong(f"there is no {movie}")
    a, b = (int(x) for x in rest[-2:]) if len(rest) >= 2 and all(x.isdigit() for x in rest[-2:]) else (0, 10 ** 9)
    rest = [x for x in rest if not x.isdigit()]
    home = Path(rest[0]).resolve() if rest else None
    R = known(style(W["style"]) if "style" in W else style(home) if home else None, W.get("style") or str(home or "Without FILM and style= this movie"))
    q = look(movie, home, R, a, b, W.get("kind"), [n for n in W.get("shots", "").split(",") if n], strong, meant)
    tell(q, W.get("brief"))
    plain = home and not (strong or meant or a or b < 10 ** 9 or {"style", "kind"} & set(W))
    if plain and Path(movie).resolve().is_relative_to(home) and (not W.get("shots") or [x["c"]["n"] for x in q["shots"]] == [t["n"] for n in W["shots"].split(",") for t in table(home, R) if t["shot"] == n]):
        keep(home, movie, R, q)                                # what was given by hand (a kind, a reason) counts for this look only. In the film it stands in the storyboard
    if "json" in W:
        write(W["json"], q)
    return 0 if q["pass"] else 1


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        sys.exit(main(sys.argv[1:]))
    except Wrong as e:
        print(f"CANNOT RUN: {e}")
        sys.exit(2)
