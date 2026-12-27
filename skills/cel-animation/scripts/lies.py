"""What lies somewhere stays there, seen from every side and in every shot, until somebody takes it. The storyboard says it once, at the top:

    "lies": [{"thing": "cup", "on": "table", "spot": [2.6, 1.75]},                       metres on the floor plan, on a table, a shelf or the ground
             {"thing": "umbrella", "spot": [2.0, 2.85], "up": 0.45},                     or so many metres over the floor: it hangs on a chair
             {"thing": "umbrella", "in": "stand"},                                       or in another thing that lies here: its lower part is not seen, and it comes out over the edge, never through the side
             {"thing": "hat", "held": [[0, "otto head"]]}]                               or somebody has it from the beginning ("otto left", "otto both", "otto head")

Then every shot has a row for it wherever its painting shows this spot, or the one who has it, in the right place and size. A shot says only what CHANGES: {"thing": "cup", "held": [["meet", "mira left"]]} begins where the
cup was, {"thing": "cup", "state": {"empty": true}} leaves it there. What a shot leaves behind holds for all that follow. {"thing": "cup", "out": true}: not in this shot. "lies": ["1-kitchen", ...] begins with what lay there at the
end of that storyboard. Before this, each shot had its own x and y for everything, and what somebody forgot was gone after the cut: in a film of 22 minutes every third fault was something that had moved or gone between two shots.

board.load fills the rows in ("kept": true); nobody writes them down."""
import json
import re
from pathlib import Path

PLACE = {"on", "x", "y", "spot", "up", "at", "in", "hand", "which", "held", "path", "worn", "from", "until", "ends", "begins"}
HERE = PLACE | {"kept", "changes", "because", "size", "away", "mirror", "behind", "in_front_of", "shadow", "out"}      # belongs to one shot or to one painting
IN_HAND = {"covers", "over", "turns"}
called = lambda q: q.get("name", q["thing"])


class Wrong(Exception):
    pass


def inside(q, now):
    """What stands in another thing is where that one is, a finger above its floor. In a pocket or a hand there is no spot: say who holds it."""
    if "in" not in q or "spot" in q:
        return q
    box = now.get(q["in"])
    if not box or "spot" not in box:
        raise Wrong(f"\"in\": \"{q['in']}\": no thing of that name lies in this scene with a \"spot\". Write it into \"lies\" before what is in it. There are: {', '.join(n for n, r in now.items() if r and 'spot' in r) or 'none'}")
    return {**q, **{k: box[k] for k in ("spot", "on") if k in box}, **({} if "on" in box else {"up": round(float(box.get("up", 0)) + .02, 3)})}


def left(r, painting):
    """The same thing when the shot is over: where it is then and how it looks. None if the storyboard does not say where."""
    q = {k: v for k, v in r.items() if k not in HERE | IN_HAND}
    for _, more in sorted(r.get("changes", ()), key=lambda c: c[0]):
        q["state"] = {**q.get("state", {}), **more}
    to = r["held"][-1][1] if r.get("held") else f"{r['hand']} {r.get('which', 'right')}" if "hand" in r else r.get("worn")
    if isinstance(to, str):
        return None if "until" in r else {**q, **{k: r[k] for k in IN_HAND if k in r}, "held": [[0, to]]}
    to = to if isinstance(to, dict) else {k: r[k] for k in ("on", "x", "y", "spot", "up", "at", "in") if k in r}
    if "until" in r or "path" in r and "spot" not in to or not to:
        return None
    return {**q, **to, **({} if "spot" in to else {"_in": painting})}


def tall(home, thing):
    """How high a thing is, in metres, as its file says it (HEADS: 1 is the head of a grown-up, 23 cm). 0: it does not say."""
    f = Path(home) / "things" / f"{thing}.py"
    m = re.search(r"^HEADS\s*=\s*([\d.]+)", f.read_text(encoding="utf-8"), re.M) if f.is_file() else None
    return .23 * float(m[1]) if m else 0.


def shows(told, painting, q, people, high=0.):
    """Is any of it in the painting, or is the one who has it in the shot? high: how high it is. Asked for its foot alone, an umbrella on the back of a chair was missing in the medium shot: its tip hangs below the picture, its handle in the middle of it."""
    if "held" in q:
        return q["held"][0][1].rpartition(" ")[0] in people
    if "spot" not in q:
        return q.get("_in") == painting
    if told is None:                                           # nobody has painted it yet
        return True
    from night import plan
    if q.get("on") and q["on"] not in told.get("ledges", {}):
        return False
    up, (w, h) = float(q.get("up", told.get("high", {}).get(q.get("on"), 0.))), told.get("size", (3840, 2160))
    at, top = plan.seen_at(told, q["spot"], up), plan.seen_at(told, q["spot"], up + high)
    return at is not None and 0 <= at[0] <= w and at[1] >= 0 and (at[1] <= h + 60 or top[1] <= h - .02 * h)


def carry(b, home, name="", end=False):
    """The storyboard with a row for everything that lies there. end: what lies where when it is over."""
    import board
    now, home = {}, Path(home)
    for q in [b["lies"]] if isinstance(b["lies"], str) else b["lies"]:
        if isinstance(q, str):
            if q == name or not (f := home / "boards" / f"{q}.json").is_file():
                raise Wrong(f"\"lies\": there is no other storyboard {q}")
            before = json.loads(f.read_text(encoding="utf-8"))
            now.update(carry(before, home, q, True) if before.get("lies") else {})
        elif not isinstance(q, dict) or "thing" not in q or not {"spot", "in", "held", "worn", "hand"} & set(q):
            raise Wrong(f"\"lies\": {json.dumps(q, ensure_ascii=False)} needs \"thing\" and its \"spot\": [x, y] in metres on the floor plan, or \"held\": [[0, \"ann left\"]]")
        else:
            now[called(q)] = left(q, "") if {"held", "worn", "hand"} & set(q) else inside(q, now)
    shots, gone = [], {m["what"]: m["from"] for m in (b.get("states") or {}).get("marks", ()) if isinstance(m, dict) and m.get("is") == "gone" and isinstance(m.get("from"), int)}
    for i, s in enumerate(b.get("shots", ()), 1):
        u = b["setups"].get(s.get("setup")) or {}
        painting, mine = u.get("painting") or u.get("place"), board.rows_of(u, s, "things", "thing")
        f = home / "places" / f"{painting}.json"
        told = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None
        people, rows = {q["who"] for q in board.rows_of(u, s, "people", "who") if not q.get("out")}, [{**inside(r, now), **({"held": [[f, inside(to, now) if isinstance(to, dict) else to] for f, to in r["held"]]} if r.get("held") else {})} for r in s.get("things", ())]
        now = {n: None if i >= gone.get(n, 10 ** 9) or n in s.get("gone", ()) else q for n, q in now.items()}
        for n, q in now.items():
            if q is None or any(called(r) == n and r.get("out") for r in rows):
                continue
            own, q = next((r for r in mine if called(r) == n), None), {k: v for k, v in q.items() if k != "_in"}
            if own is None:
                rows += [{**q, "kept": True}] if shows(told, painting, now[n], people, tall(home, now[n]["thing"])) else []
                continue
            here = q["held"][0][1] if "held" in q else {k: q[k] for k in PLACE if k in q}
            more = {"held": [[0, here], *own["held"]]} if own.get("held") and own["held"][0][0] != 0 else {k: q[k] for k in PLACE if k in q} if not PLACE & set(own) else {}
            more = {**more, **({"state": {**q["state"], **own.get("state", {})}} if q.get("state") else {})}
            row = next((r for r in rows if called(r) == n), None)
            if row is not None:
                row.update(more)
            elif more:
                rows.append({"thing": own["thing"], **({"name": own["name"]} if "name" in own else {}), **more})
        s = {**s, **({"things": rows} if rows else {})}
        for r in board.rows_of(u, s, "things", "thing"):
            if called(r) in now and not r.get("kept"):
                now[called(r)] = left(r, painting)
        shots.append(s)
    return now if end else {**b, "shots": shots}
