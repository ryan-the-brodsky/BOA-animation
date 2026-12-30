"""Limited animation before anything is drawn: what limited.py asks of a finished picture, asked of a timing chart and a storyboard. chart.py, bend.py and board.py call it for a film whose style has measured its own movement; for every other film nothing here is asked."""
from pathlib import Path

import limited

MEANT = ("windup", "tail", "neighbours", "holds", "drawings", "length", "trunk")      # rules of full animation that a chart may leave out with a reason ("without"). This style is the reason
AWAY = ("walk", "run", "wheel", "machine", "fall", "trip", "jump", "throw", "blow", "hit")      # these have their own time; a cycle has no rest

LARGE = ("sit_down", "stand_up", "turn_round", "get_up", "lift_heavy", "hug", "stop")


def of_take(home, name):
    """The style for one chart, or None. "free": why its movement is not asked (every shot that shows it is action, the strong one of its scene, or meant so)"""
    R = limited.style(home)
    if not R:
        return None
    T = [t for t in limited.table(home, R) if name in t["takes"]]
    why = [t["strong"] if limited.reason(t["strong"]) else t["meant"] if limited.reason(t["meant"]) else "action is not measured" if t["kind"] == "action" else "" for t in T]
    return {**R, "free": why[0] if why and all(why) else ""}


def _parts(c):
    """How far apart the parts of a chart arrive and start: {"stops": (pictures, first, last)}"""
    out = {}
    for k in ("stops", "follows"):
        v = {p: n for p, n in (c.get(k) or {}).items() if p not in ("hair", "cloth") and isinstance(n, (int, float))}
        if len(v) > 1:
            a, z = min(v, key=v.get), max(v, key=v.get)
            out[k] = v[z] - v[a], a, z
    return out


def chart(c, R):
    """-> (what is refused, what is only worth a look). For one movement; a row of several comes here one by one"""
    bad, see = [], []
    rows, why = c.get("drawings") or [], str((c.get("without") or {}).get("motion", "")).strip()
    if R.get("free") or limited.reason(why) or c.get("kind") in AWAY or "curves" in c or len(rows) < 2:
        return bad, see
    M, S, at = R["move"], R["steps"], [r["at"] for r in rows]
    for first, long, many, drawings in limited.moves(at[1:]):  # a hold of more than 8 pictures ends a movement
        G = limited.steps(drawings)
        slow = sum(g >= 3 for g in G) >= S["longer"] * max(1, len(G))
        if (long > M["pictures"] or many > M["drawings"]) and len(G) >= 3:
            text = f"from {first} on {many} new drawings in {long} pictures (the middle of ordinary talk: {M['middle'][1]} in {M['middle'][0]}, of the liveliest measured series {M['drawings']:g} in {M['pictures']:g})"
            if long > M["rare"][0] or many > M["rare"][1]:
                bad.append(f"{text}. Only one real movement in twenty has more than {M['rare'][1]} or lasts longer than {M['rare'][0]}. Cut it into a movement, a hold of 9 or more, and a movement")
            elif not slow:
                bad.append(f"{text}, on ones and twos: this glides like a puppet. Hold, one large step, two or three close drawings that stand 3 pictures each, and stop")
            else:
                see.append(f"{text}. Is it the one movement that counts here?")
        elif len(G) >= S["of"] and not slow:
            bad.append(f"from {first} on {len(G)} steps, nearly all on ones and twos. Take drawings out: each stands 3 pictures")
    keys = [i for i, r in enumerate(rows) if r.get("is") in ("start", "windup", "extreme", "contact", "over", "rest", "key")]
    for a, b in zip(keys, keys[1:]):
        s = [0.] + [r.get("share", 0) for r in rows[a + 1:b]] + [1.]
        d = [y - x for x, y in zip(s, s[1:])]
        if len(d) >= R["snap"]["of"] and max(d) < R["snap"]["share"]:
            bad.append(f"way from {at[a]} to {at[b]}: {len(d)} small steps, the largest is only {100 * max(d):.0f} % of the way. That glides. One step takes a third to two thirds of the way, the others are close to the end")
    if (far := max(_parts(c).items(), key=lambda q: q[1][0], default=None)) and far[1][0] > R["plan"]["order"]:
        k, (n, a, z) = far
        bad.append(f"{k!r}: {a} and {z} lie {n} pictures apart, at most {R['plan']['order']}. In this style the body arrives together and stops dead; only hair and cloth come later")
    if bad:
        bad[-1] += ". If the story needs the movement as it is: \"without\": {\"motion\": \"why, in four words or more\"}, or \"strong\": \"why\" in its shot, once in a scene"
    return bad, see


def drawn(home, p, n):
    """The pictures of a shot of n pictures on which this person is drawn anew, by the charts. None: no chart says it"""
    out, some = set(), False
    rows = [(int(p.get("from", 0) or 0), p.get("take"))] + [(int(q[0]), q[1]) for q in p.get("then") or () if len(q) > 1]
    for i, (a, take) in enumerate(rows):
        c = limited.read(Path(home) / "charts" / f"{take}.json") if take else None
        if not isinstance(c, dict):
            continue
        z = rows[i + 1][0] if i + 1 < len(rows) else n
        for q in [c, *(c.get("and") or ())]:
            if q.get("who") in (None, p.get("who")):
                at = [r["at"] for r in q.get("drawings") or () if isinstance(r.get("at"), (int, float))]
                some = some or len(at) > 0
                out |= {int(a + t) for t in at[1:] if 0 <= a + t < min(n, z)}
    return sorted(out) if some else None


def board(b, home, R, parts=False):
    """A storyboard against the style -> [("FAULT" or "LOOK", where, words)]. parts: also its shots, for the windows that go over the border of a scene"""
    out, L, unknown = [], [], 0
    kind, all_ = limited.kind_of(b, R)
    strong = []
    for i, s in enumerate(b["shots"], 1):
        where, n, u = f"{i} {s['setup']}", int(s["stop"] - s["first"]), b["setups"][s["setup"]]
        why, meant = str(s.get("strong") or ""), limited.why_in(u, s)
        for k, v in (("strong", why), ("meant", meant), ("around", str(s.get("around") or ""))):
            if v and not limited.reason(v):
                out.append(("FAULT", where, f'"{k}" for the movement wants a story reason of at least four words, not {v!r}'))
        if limited.reason(why):
            strong.append(where)
        people = {}
        for p in [*(u.get("people") or ()), *(s.get("people") or ())]:
            if isinstance(p, dict) and p.get("who"):
                people[p["who"]] = {**people.get(p["who"], {}), **p}
        D = {w: d for w, p in people.items() if not p.get("out") and (d := drawn(home, p, n)) is not None}
        on = {w: {j for a, long, *_ in limited.moves(d) for j in range(a, min(n, a + long))} for w, d in D.items()}
        body = sorted({j for d in D.values() for j in d})
        if not D and s.get("move"):                            # no chart yet: the storyboard says when the body moves
            a, z = max(0, int(s["move"][0] - s["first"])), min(n, int(s["move"][1] - s["first"]))
            body = list(range(a, max(a, z - limited.STAY) + 1, 3)) if z > a else []
        elif not D:
            unknown += 1
        free = all_ if limited.reason(all_) else ""
        L.append({"shot": where, "n": n, "kind": kind, "s": {"n": n, "body": [j for j in body if j < n]}, "free": free})
        if "body" in (R["kinds"].get(kind) or {}) and not any(map(limited.reason, (why, meant, all_))):
            W = list(on)
            for x in range(len(W)):
                for y in range(x + 1, len(W)):
                    if len(both := on[W[x]] & on[W[y]]) > R["plan"]["at once"]:
                        out.append(("FAULT", where, f"{W[x]} and {W[y]} move at the same time, {len(both)} pictures from {s['first'] + min(both)} on. One moves, the other stands and is looked at; then the other. Shift one of them, or \"meant\": {{\"motion\": \"why\"}} in this shot"))
            c = s.get("camera") or {}
            if c.get("kind") != "follow" and {"first", "stop"} <= set(c) and len(over := set().union(*on.values(), body) & set(range(int(c["first"] - s["first"]), int(c["stop"] - s["first"])))) > 3:
                out.append(("LOOK", where, f"the camera moves while a body moves ({len(over)} pictures). First the one, then the other"))
    if len(strong) > 1:
        out.append(("FAULT", "scene", f'{len(strong)} shots carry "strong" ({", ".join(strong)}), a scene has one strong movement. The others are quiet'))
    if all_ and not limited.reason(all_):
        out.append(("FAULT", "scene", '"moves": {"is": ..., "meant": "why"} wants a story reason of at least four words'))
    if "body" not in (R["kinds"].get(kind) or {}):
        out.append(("LOOK", "scene", f"how much {limited.KINDS[kind]} moves in the style {R['name']} is not measured: nothing is refused, and nothing is proved"))
    for w, where, text in too_much(L, R):
        out.append((w, where, text + (f". {unknown} shots have no chart and no \"move\" yet, they count as still" if unknown else "")))
    return (out, L) if parts else out


def too_much(L, R):
    W = limited.windows(L, R, plan=True)
    return [("FAULT" if k == "refuse" else "LOOK", limited.name_of(w), f"by this plan {t}") for w in limited.worst(W) or [w for w in W if any(k == "look" for k, *_ in w["said"])][:1] for k, _, t in w["said"]]


def form(c):
    """A new chart in this style: hold, one large step, two close drawings that stand three pictures each, stop"""
    rows = c.get("drawings") or []
    if c.get("kind") in (*AWAY, "bend") or "+" in str(c.get("kind")) or {"curves", "walk", "run"} & set(c) or len(rows) < 3:
        return c
    a, z = rows[0], rows[-1]
    touch = next((r for r in rows if r.get("is") == "contact"), None)
    if c.get("kind") in LARGE:                                 # a whole body needs its weight: five drawings, still one large step
        way = [{"at": 6, "is": "between", "share": .12}, {"at": 9, "is": "breakdown", "share": .55, "name": "WHAT IS AHEAD, WHAT DRAGS?"}, {"at": 12, "is": "between", "share": .84}, {"at": 15, "is": "between", "share": .95}]
        return tidy(c, [{**a, "at": 0, "hold": 5}, *way, {**z, "at": 18}])
    way = [{**a, "at": 0, "hold": 5}, {"at": 6, "is": "breakdown", "share": .6, "name": "WHAT IS AHEAD, WHAT DRAGS?"}, {"at": 9, "is": "between", "share": .88}]
    way += [{**touch, "at": 12}, {**z, "at": 15}] if touch else [{**z, "at": 12}]
    return tidy(c, way)


def tidy(c, way):
    """The chart with these drawings, and without the words that belong to full animation"""
    out = {**c, "drawings": way}
    out.pop("stops", None)
    if isinstance(c.get("follows"), dict):
        out["follows"] = {p: max(-2, min(1, n)) if p not in ("hair", "cloth") else n for p, n in c["follows"].items()}
    if "without" in out:
        out["without"] = {k: v for k, v in out["without"].items() if k not in MEANT or v}
        if not out["without"]:
            del out["without"]
    return out


def film(home, R):
    """Everything a film has planned"""
    import board as boards
    import chart as charts
    home, bad = Path(home).resolve(), 0
    for f in sorted((home / "charts").glob("*.json")):
        c = limited.read(f)
        if not isinstance(c, dict) or c.get("kind") == "bend":
            continue
        Q = of_take(home, f.stem)
        no, see = [], []
        for q in [c, *(c.get("and") or ())]:
            try:
                parts = charts.strokes(q) if "+" in str(q.get("kind", "")) else [q]
                got = [chart(x, Q) for x in parts]
            except (charts.Wrong, KeyError, TypeError) as e:
                got = [([f"cannot be read: {e}"], [])]
            no += [t for x, _ in got for t in x]
            see += [t for _, x in got for t in x]
        for w, L in (("REFUSED", no), ("look   ", see)):
            for t in dict.fromkeys(L):
                print(f"{w} chart {f.stem}: {t}")
        bad += bool(no)
    whole = []
    for f in sorted((home / "boards").glob("*.json")):
        try:
            b = boards.load(f)
            boards.shape(b, f)
        except boards.Wrong as e:
            print(f"REFUSED board {f.stem}: {e}")
            bad += 1
            continue
        said, L = board(b, home, R, True)
        whole += [{**x, "shot": f"{f.stem} {x['shot']}"} for x in L]
        for w, where, t in said:
            print(f"{'REFUSED' if w == 'FAULT' else 'look   '} board {f.stem}, {where}: {t}")
            bad += w == "FAULT"
    print("\nThe body by the plan, every 30 seconds of the film")
    for line in limited.window_table(limited.windows(whole, R, plan=True)):
        print(line)
    bad += sum(w == "FAULT" for w, *_ in too_much(whole, R))
    print(f"\n{'REFUSED' if bad else 'PASSES'} as {R['name']}, before drawing: {bad} things to change")
    return int(bool(bad))
