#!/usr/bin/env python3
"""The timing chart: ONE file for a movement. The animator fills it in, the 3D stage draws from it, the film machine plays it, movement.py measures against it.

    chart.py new KIND NAME WHO [FILM]   a chart with the usual drawings, spacing and order of parts for this kind of movement: FILM/charts/NAME.json. KIND pose = one held drawing
                                        KIND set_down+24+reach_take = several movements in a row, 24 pictures of rest between them
    chart.py kinds                      the kinds, their lengths and their poses in words
    chart.py check FILE ...             before anybody draws: OK, or what is missing (exit 0 / 1)
    chart.py sheet FILE                 the exposure sheet: every picture, every part, what moves and what rests
    chart.py test FILE ...              the line test: a rough strip and a clip in true speed, in seconds. Correct the movement HERE
    chart.py large FILE [PICTURE ...]   a drawing as on a desk: the person, the head, both hands. Look at it before you say that it is good: takes/NAME-large.jpg
    chart.py make FILE ...              the real drawings: dressed and in ink, for the film machine. takes/NAME.json.gz, .jpg (all drawings) and .mp4 (true speed)
                                        test, make and take first write into the chart what a fast stretch still needs (proof.py, settle)
    chart.py take FILE ...              the same take without strip and clip. Whoever is drawn by your own code ("by") is not painted for it: seconds for a whole movement. The strip is for looking, the film needs only the bones

test and make need poses in the chart and FILM/cast/WHO.json. The fields are explained in systems/4-movement.md."""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys, right_python; right_python.go(must=sys.argv[1:2] not in (["new"], ["kinds"], []))
import csv, gzip, hashlib, json, math, os, subprocess, sys, threading, time
from pathlib import Path

import scoop as scoop_

HERE = Path(__file__).resolve().parent
KEYS = ("start", "windup", "extreme", "contact", "over", "rest", "key")
WAYS = ("breakdown", "between")
PARTS = ("eyes", "head", "chest", "hips", "arm", "hand", "foot", "hair", "cloth", "thing")
FIELDS = {"who", "kind", "because", "leaves", "leads", "follows", "stops", "without", "contacts", "drawings", "seen", "always", "things", "air", "and", "note", "curves", "walk", "run", "begins", "spots", "stands", "place", "rubber", "smear"}
ROW = {"at", "is", "share", "name", "drawing", "hold", "points", "move", "smear", "pose"}
SEEN = {"looks": 40, "high": 1.4, "away": 6., "at": (0, 0, 0), "light": None, "tall": .9}
EVEN = ("walk", "run", "wheel", "machine")
NO_WINDUP = ("trip", "hit", "startled", "blink", "look", "walk", "run", "stop", "pose")
STRIKES = ("fall", "throw", "blow", "hit")
HEIGHT = ("fall", "trip", "jump")
TRUNK = ("gesture", "point", "reach_take", "walk", "run", "stop", "set_down", "sit_down", "stand_up", "turn_round", "lean", "throw", "blow", "hit", "trip", "fall", "get_up", "lift_heavy", "hug", "take", "jump")


class Wrong(Exception):
    pass


def table():
    with open(HERE / "movement-table.csv", newline="", encoding="utf-8") as f:
        return {r["kind"]: r for r in csv.DictReader(f)}


def limits_():
    """Every number a chart is judged by, in one table: chart-limits.csv. It says for each one whether it was measured, comes from the trade or is ours."""
    with open(HERE / "chart-limits.csv", newline="", encoding="utf-8") as f:
        return {r["name"]: float(r["value"]) for r in csv.DictReader(f)}


def parts_of(text):
    out = {}
    for w in (text or "").split():
        i = max(w.rfind("+"), w.rfind("-"))
        out[w[:i]] = int(w[i:])
    return out


def rested(pose, where):
    """A resting pose by its name from scripts/stage/rests.json: "pose": "sits, hands in the lap", alone or with changes of your own."""
    pose = {"pose": pose} if isinstance(pose, str) else pose
    name = pose.get("pose")
    if not isinstance(name, str) or "," not in name:
        return pose
    rests = json.loads((HERE / "stage" / "rests.json").read_text(encoding="utf-8"))
    if name not in rests:
        raise Wrong(f"{where}: no resting pose is called {name!r}. There are: {'; '.join(rests)}")
    rest = rests[name]
    if rest["pose"] == "sit" and "on" in pose:                 # another seat: the hands go up and down with it
        up = pose["on"] - rest["on"]
        rest = {k: {**v, "to": [*v["to"][:-1], round(v["to"][-1] + up, 3)]} if isinstance(v, dict) and "hand" in k and isinstance(v.get("to"), list) else v for k, v in rest.items()}
    return {**rest, **{k: v for k, v in pose.items() if k != "pose"}}


def _runs(q, file):
    """A run is one line of a chart, like a walk: "run": {"for": 72, "on": 1} (scripts/stage/runs.py). It becomes curves and drawings."""
    r = q["run"] if isinstance(q["run"], dict) else {}
    if set(r) - {"for", "on", "phase", "start", "round"} or not isinstance(r.get("for"), int) or r["for"] < 4 or r.get("on", 2) not in (1, 2):
        raise Wrong(f"{file}: \"run\" is {{\"for\": 72, \"on\": 1}}: so many pictures, a new drawing on every picture (1) or every second (2). It also knows phase, start, round (scripts/stage/runs.py)")
    q["curves"] = {**q.get("curves", {}), "run": r}
    q["drawings"] = [{"at": 0, "is": "start", "name": "runs already"}] + [{"at": t, "is": "between"} for t in range(r.get("on", 2), r["for"], r.get("on", 2))] + [{"at": r["for"], "is": "rest", "name": "still runs"}]
    q["without"] = {**{k: "a run that begins before the shot and goes on after it" for k in ("windup", "tail", "length", "breakdown", "spacing")}, **(q.get("without") or {})}


def load(file):
    try:
        c = json.loads(Path(file).read_text(encoding="utf-8"))
        for q in [c, *(c.get("and") or ())] if isinstance(c, dict) else ():
            if "run" in q and not q.get("drawings"):
                _runs(q, Path(file).name)
            for r in q.get("drawings", ()):
                if r.get("pose"):
                    r["pose"] = rested(r["pose"], Path(file).name)
            rows = q.get("drawings") or ()
            if len(rows) > 1 and rows[0].get("hold") and q.get("kind") != "bend":      # she waits before she begins: the way to the next key starts when the hold is over
                wait = rows[0].pop("hold")
                if rows[1].get("at", 0) <= rows[0].get("at", 0) + wait:
                    raise Wrong(f"{Path(file).name}: the first drawing stays until picture {rows[0].get('at', 0) + wait} (\"hold\": {wait}), but the second comes on {rows[1].get('at', 0)}. All pictures count from the start of the take")
                rows[0]["at"] = rows[0].get("at", 0) + wait
        return c
    except FileNotFoundError:
        raise Wrong(f"there is no {file}")
    except json.JSONDecodeError as e:
        raise Wrong(f"{file}, line {e.lineno}: {e.msg}. Often it is a comma too many or too few on the line before")


# ---------------------------------------------------------------- the check
def is_pose(c):
    """One drawing that is held: a pose, not a movement."""
    return len(c.get("drawings", ())) == 1


def arrival(rows):
    for word in ("contact", "over", "extreme"):
        for r in rows:
            if r["is"] == word:
                return r["at"]
    return rows[-1]["at"]


def strokes(c):
    """A chart of several movements in a row ("set_down+24+reach_take") as charts of one movement each. Every "rest" ends one, its "hold" is the pause."""
    kinds = [k for k in str(c["kind"]).split("+") if not k.strip().isdigit()]
    rows, out, first = c["drawings"], [], 0
    ends = [i for i, r in enumerate(rows) if r.get("is") == "rest"]
    if len(ends) != len(kinds):
        raise Wrong(f"\"kind\" {c['kind']!r} names {len(kinds)} movements, but {len(ends)} drawings are \"rest\". Each movement ends with one")
    for k, i in zip(kinds, ends):
        part = [dict(r) for r in rows[first:i + 1]]
        if first:
            part[0] = {**{x: v for x, v in part[0].items() if x != "hold"}, "is": "start", "at": part[0]["at"] + part[0].get("hold", 0)}
        a, z = part[0]["at"], part[-1]["at"]
        out.append({**{x: v for x, v in c.items() if x != "contacts"}, "kind": k.strip(), "drawings": part,
                    "contacts": [{**x, "at": max(x["at"], a), "until": min(x.get("until", x["at"]), z)} for x in c.get("contacts", ()) if x["at"] <= z and x.get("until", x["at"]) >= a]})
        first = i
    return out


def winged(found):
    """The elbows of _wing in words, one sentence for each side."""
    out = []
    for side in ("left", "right"):
        if not (L := [q for q in found if q[1] == side]):
            continue
        _, _, much, most, here, people = max(L, key=lambda q: q[2] - q[3])
        out.append(f"the {side} elbow points {here} on {len(L)} drawing{'s' if len(L) > 1 else ''} ({', '.join(str(q[0]) for q in L[:8])}{' ...' if len(L) > 8 else ''}), {much:.0f} degrees away from where people carry it when the hand is there: "
                   f"{people}. Of 100 recorded people 98 stay within {most:.0f}. Every joint allows it, and nobody does it. Leave \"elbow\" out of these poses, then it finds its place. If it still points out on the way: \"elbow\": \"down\". Is it meant (a chicken, a boxer, a crowded bench)? \"without\": {{\"elbow\": \"...\"}}")
    return out


def check(c, made=None, style=None):
    """What is wrong with a chart, in words. made: points of the finished take, to test path, weight and slipping. style: limited animation (limited_plan.of_take). Then the rules of full animation are not asked, and those of the style are."""
    if "rubber" in c or "smear" in c:
        from night import rubber
        return rubber.wrong(c) + check({k: v for k, v in c.items() if k not in ("rubber", "smear")}, made, style)
    if "+" in str(c.get("kind", "")) and c.get("drawings") and all(isinstance(r.get("at"), (int, float)) for r in c["drawings"]):
        try:
            parts = strokes(c)
        except Wrong as e:
            return [str(e)]
        if made and "still" in made and any(0 <= q["drawings"][-1]["at"] - made["still"][0] <= 16 for q in parts[:-1]):
            made = {k: v for k, v in made.items() if k not in ("still", "after")}      # the pause after it is meant
        only = {k: v for k, v in (made or {}).items() if k not in ("still", "after", "largest", "trunk", "card", "hang", "hop", "sunk", "pierced")} or None      # these are measured once, over the whole
        return list(dict.fromkeys(b if b.startswith(("'because'", "'leaves'", "no field", "\"seen\"")) else f"{q['kind']}: {b}" for i, q in enumerate(parts) for b in check(q, only if i else made, style)))
    bad = []
    say = bad.append
    for k in sorted(set(c) - FIELDS):
        say(f"no field is called {k!r}. There are: {', '.join(sorted(FIELDS))}")
    for k in sorted(set(c.get("seen") or {}) - set(SEEN)):
        say(f"\"seen\" knows no {k!r}. It knows: {', '.join(SEEN)}")
    rows = c.get("drawings") or []
    if ("walk" in c or "run" in c) and not rows:
        return bad + [f"{k} is empty" for k in ("because", "leaves") if not c.get(k)]
    if not rows or "who" not in c:
        return bad + ["a chart needs \"who\" and \"drawings\""]
    for i, r in enumerate(rows):
        for k in sorted(set(r) - ROW):
            say(f"drawing {i + 1}: no field is called {k!r}. There are: {', '.join(sorted(ROW))}")
        if r.get("is") not in KEYS + WAYS:
            say(f"drawing {i + 1}: \"is\" must be one of {', '.join(KEYS + WAYS)}")
        if not isinstance(r.get("at"), (int, float)):
            say(f"drawing {i + 1}: \"at\" (the picture on which it appears) is missing")
        if r.get("is") in WAYS and "share" not in r and "curves" not in c:
            say(f"drawing {i + 1} at {r.get('at')}: \"share\" is missing: how much of the way to the next key is done, 0 to 1")
        if str(r.get("name", "")).isupper():
            say(f"drawing {i + 1} at {r.get('at')}: answer the question in \"name\"")
    if bad:
        return bad
    at = [r["at"] for r in rows]
    if any(b <= a for a, b in zip(at, at[1:])):
        return ["the pictures in \"at\" must rise from drawing to drawing"]
    for side in ("left", "right"):
        deep = [q for q in (made or {}).get("sunk", ()) if q[1] == side]
        if deep and not str((c.get("without") or {}).get("sunk", "")).strip():
            t, _, share = max(deep, key=lambda q: q[2])
            say(f"the {side} hand is inside the body on {len(deep)} drawings, on picture {t} {share * 100:.0f} percent of it. Bring it further out: \"off\": [side, forward, up] in metres")
        deep = [q for q in (made or {}).get("pierced", ()) if q[1] == side]
        if deep and not str((c.get("without") or {}).get("sunk", "")).strip():
            t, _, far = max(deep, key=lambda q: q[2])
            say(f"the {side} forearm goes through the body on {len(deep)} drawings ({', '.join(str(q[0]) for q in deep[:8])}{' ...' if len(deep) > 8 else ''}), on picture {t} {far * 100:.0f} cm beside the edge: the elbow is behind the back and the hand in front. "
                "Take \"back\" out of \"elbow\" in the poses before and after it, bring the hand nearer to its own side, or turn the trunk along with it (\"twist\")")
        scoop = (made or {}).get("scoop", {}).get(side, 0)
        if scoop > scoop_.SCOOP["pictures"] and not str((c.get("without") or {}).get("scoop", "")).strip():
            say(f"the {side} arm, {scoop} pictures long: {scoop_.OUT}. Is it meant (coins are counted into it)? \"without\": {{\"scoop\": \"...\"}}")
        short = [q for q in (made or {}).get("short", ()) if q[1] == side]
        if short and not str((c.get("without") or {}).get("short", "")).strip():
            t, _, share = min(short, key=lambda q: q[2])
            say(f"the {side} forearm points at us on {len(short)} drawing{'s' if len(short) > 1 else ''}, on picture {t} one sees only {share:.2f} of the upper arm's length of it: the hand will seem to sit on the elbow. "
                "Turn the person a little to the side, or bring the hand further across or out. Not the elbow: it would stand out like a wing. Is it meant (a fist into the camera)? \"without\": {\"short\": \"...\"}")
    if not str((c.get("without") or {}).get("elbow", "")).strip():
        bad += winged((made or {}).get("elbow", ()))
    if (made or {}).get("hook") and not str((c.get("without") or {}).get("hook", "")).strip():
        import hooked
        bad += hooked.words(made["hook"])
    if is_pose(c):
        return bad
    for k in ("because", "leaves"):
        if not str(c.get(k, "")).strip():
            say(f"{k!r} is empty. " + ("What makes the person move? A cause the viewer can see or hear" if k == "because" else "What is different afterwards? The next shot begins with it"))
    kind, known, without, lim = c.get("kind"), table(), c.get("without") or {}, limits_()
    meant = lambda k: str(without.get(k, "")).strip()
    if style:
        import limited_plan
        bad += limited_plan.chart(c, style)[0]
        without = {**{k: f"limited animation, {style['name']}" for k in limited_plan.MEANT}, **{k: v for k, v in without.items() if str(v).strip()}}
    if kind not in known and kind not in ("wheel", "machine", "other"):
        say(f"\"kind\" {kind!r} is not in the table. There are: {', '.join(known)}, or wheel, machine, other")
    words = set(c.get("follows") or {}) | set(c.get("stops") or {}) | {c.get("leads")}
    for k in sorted(str(w) for w in words - set(PARTS) - {None}):
        say(f"no part is called {k!r}. There are: {', '.join(PARTS)}")
    if not c.get("leads") and kind not in EVEN:
        say("\"leads\" is missing: which part goes first?")
    keys = [i for i, r in enumerate(rows) if r["is"] in KEYS]
    if not keys or keys[0] != 0 or keys[-1] != len(rows) - 1:
        return bad + ["the first and the last drawing must be keys (start ... rest)"]
    steps_seen = []
    for a, b in zip(keys, keys[1:]):
        way, first, last = rows[a + 1:b], rows[a], rows[b]
        where, long = f"way from {first['at']} to {last['at']}", last["at"] - first["at"]
        downs = [r for r in way if r["is"] == "breakdown"]
        if long > (lim["breakdown_settle"] if first["is"] in ("over", "extreme", "contact") and last["is"] == "rest" else lim["breakdown"]) and not downs and not style and kind not in EVEN and "curves" not in c:
            say(f"{where}: {long} pictures and no breakdown. Add the drawing that says what is ahead and what drags")
        for r in downs:
            if .45 <= r.get("share", 0) <= .55 and "pose" not in r and not str(r.get("name", "")).strip():
                say(f"{where}: the breakdown lies exactly in the middle and says nothing in \"name\". A breakdown is not the middle of two keys")
        if "curves" in c:
            continue
        s = [0.] + [r["share"] for r in way] + [1.]
        if any(y <= x for x, y in zip(s, s[1:])):
            say(f"{where}: the shares do not rise: {s[1:-1]}")
            continue
        d = [y - x for x, y in zip(s, s[1:])]
        if len(d) > 2 and max(d) - min(d) < .03 and kind not in EVEN:
            say(f"{where}: all steps are equal ({d[0]:.2f}). Bodies start and stop, only machines go evenly")
        if len(d) > 2:
            steps_seen.append(tuple(round(x, 2) for x in d))
        if len(d) > 2 and kind not in STRIKES + HEIGHT + EVEN and not meant("neighbours"):
            i = max(range(len(d)), key=lambda j: d[j])
            near = [d[j] / d[i] for j in (i - 1, i + 1) if 0 <= j < len(d)]
            if max(near) < lim["neighbours"]:
                say(f"{where}: one big step ({d[i]:.2f} of the way) between small ones. The drawings before and after the fastest one move nearly as far: share it out")
        if kind in STRIKES and last["is"] == "contact" and len(d) > 1:
            t = [r["at"] for r in [first] + way + [last]]
            speed = [x / (q - p) for x, p, q in zip(d, t, t[1:])]
            if speed[-1] < max(speed) - 1e-6:
                say(f"{where}: a {kind} is fastest when it arrives, here the last step is not the fastest. What brakes looks like a feather")
    if len(steps_seen) > 2 and len(set(steps_seen)) == 1 and kind not in EVEN:
        say("every way has the same steps. A blow, a slow reach and a settling do not have the same spacing")
    for k in ("follows", "stops"):
        v = c.get(k) or {}
        if style:
            continue
        if k == "follows" and len(v) < 2 and kind in known and len(parts_of(known[kind]["follows"])) > 1:
            say("\"follows\" is missing or too short: which parts come later, and how many pictures?")
        elif len(v) >= 3 and len(set(v.values())) < 3 and kind not in EVEN:
            say(f"{k!r}: less than three different numbers. Not everything {'starts' if k == 'follows' else 'stops'} at the same time")
    names = [r["is"] for r in rows]
    if "windup" not in names and not str(without.get("windup", "")).strip() and kind not in NO_WINDUP:
        say("no windup, and \"without\" does not say why. Before a movement the body goes a little the other way")
    if kind in known:
        wind, tail = float(known[kind]["windup_pictures"] or 0), float(known[kind]["settle_pictures"] or 0)
        up = next((i for i, r in enumerate(rows) if r["is"] == "windup"), None)
        if up and rows[up]["at"] - at[0] < lim["windup"] * wind and not meant("windup"):
            say(f"the preparation lasts {rows[up]['at'] - at[0]} pictures, usual are {wind:.0f} for a {kind}. Give the body time to go the other way, or say why not: \"without\": {{\"windup\": \"...\"}}")
        if tail and rows[-1]["at"] - arrival(rows) < lim["tail"] * tail and not meant("tail"):
            say(f"dead stop: {rows[-1]['at'] - arrival(rows)} pictures between the arrival and the rest, usual are {tail:.0f} for a {kind}. Go a little too far (\"over\"), then come back in three to five drawings. Or say why not: \"without\": {{\"tail\": \"...\"}}")
    steps = [b - a for a, b, r in zip(at, at[1:], rows) if not r.get("hold")]
    odd = sum(1 for i, x in enumerate(steps) if 0 < i < len(steps) - 1 and x != steps[i - 1] and x != steps[i + 1])
    if odd > lim["odd_holds"] and not meant("holds"):
        say(f"drawings on ones, twos and threes in disorder ({odd} times). Twos means twos; ones only for a whole fast stretch")
    if made and made.get("still", (0, 0))[1] > lim["still"] and kind in TRUNK and kind not in EVEN and not meant("tail"):
        say(f"dead stop: in the 16 pictures after the largest step (it ends on {made['still'][0]}) nothing new comes for {made['still'][1]} pictures. Professionals: 1 or 2. Go too far, come back, and let head, other arm, hands and hair arrive later, smaller and smaller")
    if made and made.get("after", 9) < lim["after"] and kind in TRUNK and kind not in STRIKES + HEIGHT + EVEN + ("startled",) and not meant("tail"):
        say(f"it arrives and is dead: after the largest step only {made['after']:.1f} times as much changes as in that step. Let the fast part come early and the rest arrive in many smaller and smaller steps. Do not add a wobble at the end")
    if made and made.get("largest", 0) > lim["largest"] and kind in TRUNK and kind not in STRIKES + HEIGHT + EVEN and not meant("neighbours"):
        say(f"one jump: a single step makes {made['largest'] * 100:.0f} percent of the whole change (professionals 13)" + (f": the one to picture {made['still'][0]}" if made.get("still") else "") + ". Share it out over its neighbours")
    if made and kind in TRUNK and made.get("trunk", 99) < lim["trunk"] and not meant("trunk"):
        say(f"the trunk stands still: hips, chest and shoulders turn at most {made['trunk']:.1f} degrees in the whole movement. Give the poses \"spine\" (bend, twist, lean) and \"hips\"")
    for a, b, far in (made or {}).get("card", ()):
        if not meant("card"):
            say(f"picture {a} to {b}: the whole person travels {far:.2f} heads and nothing in the body changes. That is a paper figure that is pushed")
    if (made or {}).get("hang") and not c.get("things") and "air" not in c and kind not in HEIGHT + ("run", "jump") and not meant("hang"):
        t, z = max(made["hang"], key=lambda q: q[1])
        say(f"nobody stands: on {len(made['hang'])} drawings, for example picture {t}, the lowest point of the body is {z * 100:.0f} cm over the ground. A foot that carries has \"to\" on the floor, or let the hips come down")
    if kind in ("sit_down", "stand_up") and (hop := (made or {}).get("hop")) and not meant("hop"):
        a, b, far, first, last = hop
        way = f"the first pose \"at\": {first}" if kind == "sit_down" and not c.get("begins") else f"the last pose \"at\": {last}"
        say(f"picture {a} to {b}: both feet go {far:.2f} m over the floor together. That is a hop. Who sits down or gets up keeps the feet where they are, and the hips go back or forward: give {way}")
    if kind in HEIGHT or any(x.get("part") == "body" for x in c.get("contacts", ())):
        hit = [r["at"] for r in rows if r["is"] == "contact"]
        if not hit and not meant("contact"):
            say(f"a {kind} needs a drawing that is \"contact\"")
        if hit and not any(r["is"] in ("over", "extreme") and 1 <= r["at"] - hit[0] <= 8 for r in rows) and not meant("over"):
            say(f"after the contact at {hit[0]} nothing gives way. Add \"over\" 2 to 6 pictures later: knees, elbows, back or the ground must take the weight")
    last = rows[-1]
    if last["is"] != "rest":
        say("the last drawing must be \"rest\"")
    elif last.get("hold", 0) < lim["hold"] and not meant("rest") and kind not in EVEN:
        say("\"rest\" needs \"hold\" of at least 12 pictures, or the eye cannot read where the movement ended")
    body = [v for k, v in (c.get("stops") or {}).items() if k not in ("hair", "cloth")]
    if body and last["at"] < arrival(rows) + max(body):
        say(f"\"rest\" at {last['at']} comes before the last part stops: arrival {arrival(rows)} + {max(body)}")
    if kind in known:
        lo, hi = int(known[kind]["pictures_min"]), int(known[kind]["pictures_max"])
        if not lo <= last["at"] - at[0] <= hi and not meant("length") and kind not in EVEN:
            say(f"{last['at'] - at[0]} pictures from start to rest. A {kind} takes {lo} to {hi} (movement-table.csv). If this is meant, say why: \"without\": {{\"length\": \"...\"}}")
        slow = [(r["at"], q["at"]) for r, q in zip(rows, rows[1:]) if q["at"] - r["at"] > 2 and not r.get("hold")]
        if slow and not meant("drawings"):
            say(f"no new drawing for more than 2 pictures inside the movement: {', '.join(f'{p} to {q}' for p, q in slow[:4])}. If it is a rest on purpose, give the drawing a \"hold\"")
    points = [(r["at"], r.get("points") or (made or {}).get(str(r["at"])), r) for r in rows]
    points = [q for q in points if q[1]]
    for (t0, p, _), (t1, q, r) in zip(points, points[1:]):
        for part in ("head", "chest", "hips"):
            if part in p and part in q and math.dist(p[part], q[part]) > lim["jump"] * (1.3 if t1 - t0 == 1 else 1) and not r.get("smear"):
                say(f"picture {t0} to {t1}: the {part} jumps {math.dist(p[part], q[part]):.1f} heads in one step. Add drawings between, or \"smear\": true if it is stretched on purpose")
    for x in c.get("contacts", ()):
        until = x.get("until", x["at"])
        on = [(t, q[x["part"]]) for t, q, _ in points if x["at"] <= t <= until and x.get("part") in q]
        gone = max((math.dist(on[0][1], v) for _, v in on), default=0)
        if gone > lim["slip"] and not x.get("slides"):
            say(f"the {x['part']} is on the {x.get('on', 'ground')} from {x['at']} to {until}, but moves {gone:.2f} heads in that time. If it slides on purpose: \"slides\": true")
    air = (made or {}).get("air")
    if air and air["down"] and air["push"] > lim["thrown"]:
        say(f"in the air from {c['air'][0]} to {c['air'][1]}: from this height a body needs about {air['needs']} pictures. Now it looks thrown down")
    return bad


# ---------------------------------------------------------------- a new chart
LENGTHS = ("s", "c", "z", "hsL", "hcL", "hzL", "hsR", "hcR", "hzR", "fsL", "fcL", "fzL", "fsR", "fcR", "fzR")


def shelf(name=None):
    """Finished movements, scripts/stage/movements: a table of joint curves that fits every body. A part of one that can stand alone has a name too. (movement, first, last picture)"""
    all_ = {}
    for f in sorted((HERE / "stage" / "movements").glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        all_[m["name"]] = m, m["first"], m["draw"][-1]
        all_.update({k: (m, *v) for k, v in m.get("alone", {}).items()})
    if name is None:
        return all_
    if name not in all_:
        raise Wrong(f"no finished movement is called {name!r}. There are: {'; '.join(all_)}")
    return all_[name]


def _finished(name, who, height):
    """A chart from the shelf. Lengths grow with the leg, and the time with its square root: a tall person falls longer."""
    m, a, z = shelf(name)
    slower = round(math.sqrt(max(.5, height * (.547 if height > 1.5 else .5) / m["leg"])), 2)
    draw, rows, at, end = m["draw"], [], 0, round((z - a) * slower)
    while at < end:                                            # ones where the movement is on ones, twos where it settles, also when it takes longer
        rows.append({"at": at, "is": "between"})
        t = a + at / slower
        k = min(range(len(draw) - 1), key=lambda i: abs(draw[i] - t))
        at += min(2, draw[k + 1] - draw[k])
    rows.append({"at": end, "is": "between"})
    for name_, t in m["marks"].items():
        if a <= t <= z:
            min(rows, key=lambda r: abs(r["at"] - (t - a) * slower)).setdefault("name", name_)
    rows[0]["is"], rows[-1]["is"], rows[-1]["hold"] = "start", "rest", 24
    lands = [r for r in rows if "land" in r.get("name", "")]
    if len(lands) > 1:                                         # the first thing that lands is the contact, with the last one the body has given way
        lands[0]["is"], lands[-1]["is"] = "contact", "over"
    return dict(who=who, kind=m.get("kind", "trip") if len(lands) > 1 else "lean", because="", leaves="", leads=m.get("leads", "foot"), follows=m.get("follows", {"hips": 1, "chest": 2, "hand": 3}), curves={"movement": m["name"], "from": a, "slower": slower},
                seen={"looks": m.get("looks", 80), "high": 1.0}, without={k: "a finished movement from the shelf, tested as a whole" for k in ("windup", "tail", "length", "breakdown")}, drawings=rows)


def new(kind, who, height=1.7):
    """Drawings, spacing and order of parts as the table has them. The animator changes what this moment needs."""
    if kind == "bend":
        import bend
        return bend.form(who)
    if "+" in kind and kind not in shelf():
        return _row(kind, who, height)
    if kind == "pose":
        return dict(who=who, kind="pose", seen={"looks": 40, "high": 1.4}, drawings=[{"at": 0, "is": "rest", "name": "", "pose": {"pose": "stand"}}])
    if kind in shelf():
        return _finished(kind, who, height)
    if kind == "walk":
        return dict(who=who, kind="walk", because="", leaves="", seen={"looks": 80, "high": 1.4}, walk={"mood": "calm", "way": [[0, 0], [0, -4]], "stop": True})
    if kind == "run":
        return dict(who=who, kind="run", because="", leaves="", leads="hips", follows={"hips": 1, "chest": 2, "hand": 3}, seen={"looks": 80, "high": 1.4}, run={"for": 72, "on": 2, "phase": 0})
    k = table().get({"walk from standing": "walk"}.get(kind, kind))
    if not k:
        raise Wrong(f"no kind is called {kind!r}. There are: pose, {', '.join(table())}. Finished movements: {'; '.join(shelf())}")
    if kind == "walk from standing":
        return _walk(who, k)
    n = lambda q: int(float(k[q] or 0))
    wind, act, settle, over = n("windup_pictures"), n("action_pictures"), n("settle_pictures"), float(k["over"] or 0)
    shares = [float(x) for x in k["shares"].split()]
    words = [w.strip() for w in (k.get("keys") or "").split("/")]
    follows = parts_of(k["follows"])
    c = dict(who=who, kind=kind, because="", leaves="", leads=k["leads"], follows=follows)
    rows, t, free = [{"at": 0, "is": "start", "name": words[0] if words else "", "pose": {"pose": "stand"}}], 0, kind in EVEN
    if wind:
        for q in range(2, wind, 2):
            rows.append({"at": q, "is": "between", "share": round(.5 - .5 * math.cos(math.pi * q / wind), 2)})
        if wind > 6:
            rows[1 + (len(rows) - 1) // 2].update({"is": "breakdown", "name": "WHAT GOES BACK FIRST?"})
        t = wind
        rows.append({"at": t, "is": "windup", "share": -.12, "name": words[1] if len(words) > 1 else "a little the other way"})
    m = len(shares) + 1
    middle = min(range(len(shares)), key=lambda i: abs(shares[i] - .36)) if shares and not free else -1
    even_ = lambda x: 2 * round(x / 2) if str(k["on"]).strip() == "2" else round(x)      # on twos means on twos
    for i, s in enumerate(shares):
        r = {"at": t + even_(act * (i + 1) / m), "is": "between", "share": s}
        if i == middle:
            r.update({"is": "breakdown", "name": "WHAT IS AHEAD, WHAT DRAGS?"})
        rows.append(r)
    t += act
    land = t
    if kind in STRIKES + HEIGHT:
        rows += [{"at": t, "is": "contact", "name": "", "pose": {}}, {"at": t + 2, "is": "between", "share": .65}, {"at": t + 4, "is": "over", "name": "what gives way?", "pose": {}}]
        t, settle = t + 4, max(6, settle - 4)
    elif kind in ("reach_take", "set_down"):
        rows.append({"at": t, "is": "contact", "name": "the hand is on the thing, the fingers close" if kind == "reach_take" else "the thing stands, the fingers open", "pose": {}})
    elif over and settle:
        rows.append({"at": t, "is": "over", "share": round(1 + over, 2), "name": "a little too far"})
    way = []
    for q in range(2, settle, 2):
        way.append({"at": t + q, "is": "between", "share": round(1 - (1 - q / settle) ** 1.8, 2)})
    if settle > 10 and way:
        way[len(way) // 3].update({"is": "breakdown", "name": "WHAT IS STILL ON ITS WAY?"})
    rows += way
    t += settle
    rows.append({"at": t, "is": "rest", "name": words[-1] if words else "", "hold": max(12, n("rest_after")), "pose": {}})
    if kind in ("sit_down", "stand_up"):                       # the feet stay where they are, the hips go: .44 metres for somebody of 1.80
        stands, sits = {"pose": "stand", "at": [0, round(-.44 * height / 1.8, 2)]}, {"pose": "sits, hands on the thighs", "on": .45 if height >= 1.5 else round(.25 * height, 2), "at": [0, 0]}
        rows[0]["pose"], rows[-1]["pose"] = (stands, sits) if kind == "sit_down" else (sits, stands)
    if len(set(follows.values())) > 1:
        c["stops"] = {p: min(max(0, v), t - land) if p not in ("hair", "cloth") else max(0, v) for p, v in follows.items()}
        if "chest" in follows and kind in _Swing.MEANT:        # it goes on when the hand is there
            c["stops"]["chest"] = t - land
    if not wind and kind not in NO_WINDUP:
        c["without"] = {"windup": ""}
    c["seen"] = {"looks": 40, "high": 1.4}
    seen, c["drawings"] = set(), []
    for r in rows:                                             # never two on the same picture; a key wins
        if r["at"] in seen:
            i = [x["at"] for x in c["drawings"]].index(r["at"])
            c["drawings"][i] = r if r["is"] in KEYS else c["drawings"][i]
        else:
            c["drawings"].append(r)
            seen.add(r["at"])
    return c


def _row(kinds, who, height):
    """Several movements in a row, in one chart: the rest of one is the start of the next. A number between them is the pause in pictures."""
    c, pause, names = None, None, []
    for k in (x.strip() for x in kinds.split("+")):
        if k.isdigit():
            pause = int(k)
            continue
        q = new(k, who, height)
        if len(q.get("drawings") or []) < 2 or "curves" in q:
            raise Wrong(f"{k!r} cannot stand in a row of movements: a walk, a held pose or a finished movement is a take of its own. Let the next take begin with the pose in which this one ends")
        names.append(k)
        if c is None:
            c = q
            full = 0
            continue
        end = c["drawings"][-1]
        end["hold"] = max(12, 2 * round(pause / 2)) if pause is not None else end.get("hold", 12)
        begin, pause = end["at"] + end["hold"], None
        if begin - full < 72 and k not in STRIKES + HEIGHT:    # wind-up, overshoot and settling are three changes of direction, and people make two in three seconds (living.py, budget)
            q = _tight(q)
        else:
            full = begin
        c["drawings"] += [{**r, "at": r["at"] + begin} for r in q["drawings"][1:]]
        if "stops" in c:                                       # one order of parts for all: nothing comes to rest later than the shortest of them allows
            c["stops"] = {p: min(v, q.get("stops", {}).get(p, v)) for p, v in c["stops"].items()}
        c["without"] = {**c.get("without", {}), **q.get("without", {})}
        if not c["without"]:
            del c["without"]
    c["kind"] = "+".join(x.strip() for x in kinds.split("+"))
    return c


def _tight(c):
    """The same movement without a wind-up, and only a hair too far: for whoever moves already."""
    rows = c["drawings"]
    up = next((r["at"] for r in rows if r["is"] == "windup"), 0)
    rows = [rows[0]] + [{**r, "at": r["at"] - up} for r in rows[1:] if r["at"] > up]
    rows = [{**r, "share": 1.02, "name": "there"} if r["is"] == "over" and "share" in r else r for r in rows]
    return {**c, "drawings": rows, "without": {**c.get("without", {}), **({"windup": "the body moves already, one wind-up in three seconds is enough"} if up else {})}}


def _walk(who, k, rounds=2, step=12):
    """From standing, some rounds of two steps, and to a stop. The way over the ground comes by itself: the foot that carries does not slide."""
    def way(a, b):
        return [{"at": t, "is": "between", "share": round((t - a) / (b - a), 3)} for t in range(a + 2, b, 2)]
    first, last = 14, 14 + 2 * step * rounds
    follows = parts_of(k["follows"])
    return dict(who=who, kind="walk", because="", leaves="", leads="hips", follows=follows, stops={p: v if p in ("hair", "cloth") else 0 for p, v in follows.items()}, seen={"looks": 80, "high": 1.4},
                note=f"phase 0: the left heel lands, .5: the right one. One round (phase 1) is two steps, {2 * step} pictures. For a longer way: a larger phase and later pictures",
                drawings=[{"at": 0, "is": "start", "name": "stands, the weight goes forward", "pose": {"pose": "stand"}}] + way(0, first)
                + [{"at": first, "is": "contact", "name": "the first heel lands", "pose": {"pose": "walk", "phase": 0}}] + way(first, last)
                + [{"at": last, "is": "contact", "name": "the last heel lands", "pose": {"pose": "walk", "phase": rounds}}] + way(last, last + 12)
                + [{"at": last + 12, "is": "rest", "name": "the other foot comes beside it", "hold": 12, "pose": {"pose": "stand", "stays": "left foot"}}])


def text(c):
    """JSON with one line for each drawing, so that a person can read and change it."""
    one = lambda v: json.dumps(v, ensure_ascii=False)
    return "{" + ",\n ".join(f'"{k}": {one(v)}' for k, v in c.items() if k != "drawings") + (',\n "drawings": [\n  ' + ",\n  ".join(one(r) for r in c["drawings"]) + "]}\n" if "drawings" in c else "}\n")


# ---------------------------------------------------------------- the exposure sheet
def sheet(c):
    rows, stops = c["drawings"], c.get("stops") or {}
    parts = [p for p in [c.get("leads")] + [p for p in PARTS if p in (c.get("follows") or {}) and p != c.get("leads")] if p]
    go = {p: rows[0]["at"] + (c.get("follows") or {}).get(p, 0) for p in parts}
    end = {p: arrival(rows) + stops.get(p, 0) for p in parts}
    out = ["picture  drawing  way      " + "".join(f"{p:<6}" for p in parts) + "what"]
    for f in range(int(rows[0]["at"]), int(max(rows[-1]["at"], *end.values(), 0)) + 3):
        i = max(j for j, r in enumerate(rows) if r["at"] <= f)
        r, here = rows[i], rows[i]["at"] == f
        share = "" if not here else r["is"] if r["is"] in KEYS else f"{r.get('share', 0):.2f}" + (" B" if r["is"] == "breakdown" else "")
        out.append(f"{f:>5}    {i + 1 if here else '|':>4}    {share:<9}" + "".join(f"{'|' if go[p] <= f <= end[p] else '.':<6}" for p in parts) + (r.get("name", "") if here else ""))
    return "\n".join(q.rstrip() for q in out)


# ---------------------------------------------------------------- the machine draws
def stage():
    sys.path[:0] = [p for p in (str(HERE / "stage"), str(HERE.parent / "assets" / "kit")) if p not in sys.path]
    import turn
    turn.take()
    import stage as G, clothes, body, move
    G.SOLID = True                                             # the larger head of a cast file ("film_head") belongs to the body that is drawn
    if not hasattr(G.Scene, "first_body"):                     # every body learns first how its own hand rests and how thick its cloth is: then grey test, walk and ink have the same hands
        import wardrobe
        G.Scene.first_body = G.Scene.body

        def with_hands(self, *a, **k):
            b = self.first_body(*a, **k)
            wardrobe.at_rest(b)
            b.cloth = .013
            return b
        G.Scene.body = with_hands
    return G, clothes, body, move


WALK = {"mood", "way", "at", "on", "until", "stop", "first", "changes", "steps", "gap", "more", "holds"}


def walked(c, home):
    """A walk is one line of a chart: a mood and a way over the floor. Steps, weight, arms, drawings and contacts follow from it (scripts/stage/walks.py). {who: the walk}"""
    out = {}
    for q in [c] + list(c.get("and", ())):
        if "walk" not in q:
            continue
        G, _, _, _ = stage()
        import walks
        w, whole = dict(q["walk"]), load(home / "cast" / f"{q['who']}.json")
        look = whole.get("body", {})
        if set(w) - WALK:
            raise Wrong(f"a walk knows no {', '.join(sorted(set(w) - WALK))}. It knows: {', '.join(sorted(WALK))}")
        spec = {**q.get("always", {}), **_who(q["who"], look), "name": q["who"], "pose": "stand"}
        body = G.Scene(dict(people=[spec]), _measured({q["who"]: whole}, home)).body(spec)
        on, stop, until, changes = w.pop("on", 2), w.pop("stop", False), w.pop("until", None), [tuple(x) for x in w.pop("changes", ())]
        for side, thick in (w.pop("holds", None) or {}).items():
            if side not in ("left", "right") or not isinstance(thick, (int, float)) or not .002 <= thick <= .13:
                raise Wrong('"holds" in a walk says which hand is closed round something, and how many metres it is thick there: {"left": 0.035}')
            w["more"] = {**(w.get("more") or {}), f"hold{side[0].upper()}": [[0, thick], [600, thick]]}
        w = {"at": 4, **w, "way": [tuple(x) for x in w.get("way", ((0, 0), (0, -4)))]}
        long = sum(math.dist(a, b) for a, b in zip(w["way"], w["way"][1:]))
        go = lambda more=(), end=600, **own: walks.Walk(body, until=end, changes=changes + list(more), **{**w, **own})
        try:
            if stop is True:                                   # arrives exactly at the end of the way: the first step begins a little behind its start
                free = go(end=int(24 * (long / .5 + 3)))
                near = min(free.steps, key=lambda x: abs(x["far"] - long + .3))
                stop = near["lands"]
                far = go([(stop, "stop")], stop + 60).steps[-1]["far"]
                w["gap"] = w.get("gap", 0) + far - long
            more = [(int(stop), "stop")] if stop else []
            if until is None:
                until = go(more, int(stop) + 60).steps[-1]["lands"] + 14 if stop else 72
            it = go(more, int(until) + int(until) % 2)
        except SystemExit as e:
            raise Wrong(str(e))
        made = it.chart(q["who"], on=on)
        for k in ("drawings", "contacts", "leads", "follows", "stops"):
            q.setdefault(k, made[k])
        out[q["who"]] = it
    return out


NOTES = {"sunk": "hand is inside the body", "covered": "sinks into the clothes", "apart": "the person falls apart", "lone": "hand comes from nowhere", "bitten": "is painted over by the clothes", "pierced": "forearm goes through the body", "short": "forearm points at us", "elbow": "away from where people carry it", "hook": "hooks back over its forearm", "flesh": "beside its bone", "scoop": "scoops before the belly", "still": "dead stop: in the 16", "after": "arrives and is dead", "largest": "one jump:", "trunk": "the trunk stands still",
         "card": "a paper figure that is pushed", "hang": "nobody stands", "jump": " jumps ", "slip": " but moves ", "hop": "That is a hop", "thrown": "thrown down", "joint": "Nobody can do that"}      # what is measured on the drawn body, by words of its message


def note_of(text):
    return next((k for k, w in NOTES.items() if w in text), "chart")


def stamp(file, seen=()):
    """Fingerprint of a chart, the furniture it names and the movement it goes on from: what its drawings were made from. A new clock on the file, other blanks or another note change nothing."""
    try:
        c = json.loads(Path(file).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    room = Path(file).resolve().parent.parent / "stage" / f"{c.get('things')}.json" if isinstance(c, dict) and isinstance(c.get("things"), str) else None
    before = [stamp(Path(file).with_name(f"{c[k]}.json"), (*seen, Path(file).stem)) for k in ("of", "begins") if isinstance(c, dict) and isinstance(c.get(k), str) and c[k] and c[k] not in (*seen, Path(file).stem)]
    return hashlib.sha1(json.dumps([{k: v for k, v in c.items() if k != "note"} if isinstance(c, dict) else c, json.loads(room.read_text(encoding="utf-8")) if room and room.exists() else None, *before], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def stale(home, name):
    """Why the take NAME is not what its chart and the cast say now, in words, or nothing. A take from before there were fingerprints is judged by the clock of the files, with a minute to spare."""
    f, t = Path(home) / "charts" / f"{name}.json", Path(home) / "takes" / f"{name}.json.gz"
    take = json.loads(gzip.decompress(t.read_bytes()))
    if take.get("rough"):
        return "it is only the grey line test (chart.py test), the real drawings are not made"
    if f.exists() and (take["chart"] != stamp(f) if "chart" in take else f.stat().st_mtime > t.stat().st_mtime + 60):
        return "its chart has changed since it was drawn"
    if take.get("bent") and f.exists() and (of := t.with_name(f"{load(f).get('of')}.json.gz")).exists():
        import bend
        if bend.mark(json.loads(gzip.decompress(of.read_bytes())), load(f)) != take["bent"]:
            return f"{of.name[:-8]}, the take it is bent out of, has been drawn anew since"
    for w, p in take["people"].items():
        q = Path(home) / "cast" / f"{w}.json"
        if q.exists() and load(q) != p["look"]:
            return f"cast/{w}.json has changed since it was drawn"
    return ""


def measured(file):
    """What chart.py make says about the movement, without drawing it: {"said": {who: [messages]}, "poses": {who: {picture: joints in metres}}}. A few seconds. A bend has no body of its own."""
    return {"said": {}, "poses": {}} if load(file).get("kind") == "bend" else make(file, quick=True, only=True)


def _joints_3d(p):
    """One posed body as natural.py reads it."""
    G, r = sys.modules["stage"], lambda v: [round(float(x), 4) for x in v]
    hand = lambda x: {"palm": r(p.G["wrist." + x] @ p.b.arm[x]["n"]), "fingers": r(p.G["wrist." + x] @ p.b.arm[x]["g"])}
    how = lambda x: (getattr(p, "s", None) or {}).get("hand." + x, {})
    return {"joints in the room": {j: r(p.P[b]) for j, b in G.JOINTS.items() if b in p.P}, "look": r(-p.G["head"][:3, 1]),
            "hands in the room": {s + " hand": {**hand(x), "shape": "hold" if how(x).get("hold") else how(x).get("shape", "relaxed")} for s, x in (("left", "L"), ("right", "R"))}}


def make(file, quick=False, bones=False, only=False, whole_way=None):
    """quick: the line test. bones: no strip and no clip, and nobody is painted whom the film paints by itself. only: measure the bodies and draw nothing.
    whole_way: a function that gets the bodies themselves, which know their pose on every picture and not only on the drawings (proof.py)."""
    import numpy as np
    import limited_plan
    limited_ = limited_plan.of_take(Path(file).resolve().parent.parent, Path(file).stem)
    if not only and not whole_way and not limited_:            # studio quality is no extra: what a fast stretch still needs is put in before anything is drawn
        import proof
        try:
            proof.settle(file)
        except Wrong:                                          # the chart is not finished. The lines below say what is missing
            pass
    c, file = load(file), Path(file).resolve()
    home, name = file.parent.parent, file.stem
    all_, ways = [c] + list(c.get("and", ())), walked(c, home)
    bad = [b for q in all_ for b in check(q, style=limited_)]
    if bad and only:
        raise Wrong("; ".join(bad))
    if bad and not whole_way:                                  # a proof shows a bad plan too: that is what it is for
        print(f"LOOK {file.name}: not drawn yet")
        for b in bad:
            print("  -", b)
        return 1
    G, D, B, M = stage()
    import spots
    looks = {}
    for q in all_:
        p = home / "cast" / f"{q['who']}.json"
        if not p.exists():
            raise Wrong(f"{p} is missing: what {q['who']} looks like (systems/3-body.md)")
        looks[q["who"]] = load(p)
    import person_words
    if (bad := [x for w, look in looks.items() for x in person_words.wrong(look, f"cast/{w}.json")]):
        raise Wrong("\n  ".join(bad))
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    from night import by, rubber                               # people whom a file of the film draws ("by" in the cast file)
    by.film(home)
    own = {w for w, look in looks.items() if "by" in look}
    who = [q["who"] for q in all_]
    v = {**SEEN, **(c.get("seen") or {})}
    a, mid = math.radians(-float(v["looks"])), np.array(v["at"], float)
    aim = mid + np.array([0, 0, float(v["tall"])])
    eye = mid + np.array([math.sin(a) * v["away"], -math.cos(a) * v["away"], v["high"]])
    things = c.get("things", [])
    if isinstance(things, str):                                # furniture that several takes share
        things = load(home / "stage" / f"{things}.json")
    named = spots.Spots(c, name, home, eye, aim, mid, G.R.camera(tuple(eye), tuple(aim), (1000, 1000), wide=2.), things)
    try:
        for q in all_:                                         # "to": "thing:tray" becomes a point of the room
            q["always"] = named.fill(q.get("always", {}))
            for r in q["drawings"]:
                if r.get("pose"):
                    r["pose"] = named.fill(r["pose"], r["at"])
            if q["who"] in own:
                q["always"] = squared(q["always"])
                for r in q["drawings"]:
                    if r.get("pose"):
                        r["pose"] = squared(r["pose"])
    except spots.NoSpot as e:
        raise Wrong(f"{file.name}: {e}")
    room = dict(things=[{k: x for k, x in q.items() if k not in ("colour", "front")} for q in things], camera=dict(at=tuple(eye), to=tuple(aim)), light=v["light"] or dict(sun="left front", height=50))
    if quick:
        looks = {w: x if w in own else _simple(x) for w, x in looks.items()}
    specs, cast = [{**q.get("always", {}), **_who(w, looks[w].get("body", {})), "name": w} for w, q in zip(who, all_)], _measured(looks, home)
    first = [{**s, **next((r["pose"] for r in q["drawings"] if r.get("pose")), {"pose": "stand"})} for s, q in zip(specs, all_)]
    base = G.Scene(dict(room, people=first), cast)
    base.build(first)
    if base.words:
        raise Wrong("; ".join(str(w) for w in base.words))
    names, people, never, small = list(base.names), {}, [], []

    def joints(q, n, p, at):
        """Said for a little too far, refused for what nobody can do."""
        for x in G.limits.broken(p, 1.5):
            if x[4] <= limits_()["joint"] or str((q.get("without") or {}).get("joints", "")).strip():
                small.append((x[4], f"{n}, picture {at:.0f}: {x[5]}"))
            else:
                never.append(f"{n}, picture {at:.0f}: {x[5]}. Nobody can do that. {'Leave out \"palm\" or \"fingers\": then the hand turns as it is comfortable. Or bring' if x[1] in ('bend', 'side', 'forearm', 'turn') else 'Bring'} the goal nearer, let the trunk help, or choose another pose")
    for n, q, s in zip(names, all_, specs):
        if "curves" in q or "walk" in q:
            people[n] = _Curved(base.people[n], q["curves"], np) if "curves" in q else _Walked(base.people[n], ways[q["who"]], np, q.get("begins") and _ended(q, c, home))
            continue
        poses = [r for r in q["drawings"] if r.get("pose")]
        if len(poses) < 2:
            if len(q["drawings"]) > 1:
                raise Wrong(f"{file.name}: a movement needs a \"pose\" in at least two drawings (or \"curves\")")
            people[n] = base.people[n]
            if hasattr(people[n].b, "goal"):
                joints(q, n, people[n], q["drawings"][0]["at"])
            continue
        lag = [abs(x) for p, x in (q.get("follows") or {}).items() if p in ("head", "chest", "hips", "arm", "hand")]
        lead = {"hips": "hips", "foot": "hips", "chest": "chest", "arm": "chest", "hand": "chest", "head": "head", "eyes": "head"}.get(q.get("leads"), "hips")
        moves, before = [], {}
        for r in poses:
            p = {**before, **r["pose"]} if "pose" not in r["pose"] else dict(r["pose"])      # what is not named stays as it was
            before = {k: x for k, x in p.items() if k not in ("stays", "hold", "stop", "late", "overlap", "first")}
            moves.append({"first": lead, **({"overlap": min(8, max(lag))} if lag else {}), **({"stop": True} if r["is"] in ("start", "rest") or r.get("hold") else {}), **p, "frame": r["at"]})
        m = M.Move(base.body(s), {**s, "moves": moves}, camera=eye, others={k: x for k, x in base.people.items() if k != n})
        tops = named.tops()                                    # tables and counters of the place in which the storyboard has this take; None: nobody knows
        m.things, m.knows = [(P.min(0), P.max(0)) for t in room["things"] for P in [np.asarray(G.thing(t)["P"], float)]] + (tops or []), tops is not None
        if q.get("begins"):
            _begins(m, q, home, base.people[n], M, np)
        for k in m.keys[1 if q.get("begins") else 0:]:
            if hasattr(m.b, "goal") and not k["dense"]:
                joints(q, n, k["p"], k["frame"])
        m.free_feet = bool(c.get("air")) or any(k in HEIGHT + ("run", "jump", "trip", "hit", "get_up") for k in q["kind"].split("+"))
        _beyond(m, q["drawings"], M, np)
        people[n] = m
    if never and not quick:
        print(f"LOOK {name}: not drawn")
        for b in never:
            print("  -", b)
        return 1
    union = sorted({r["at"] for q in all_ for r in q["drawings"]})
    late = list(range(union[-1] + 2, union[-1] + _Swing.LONG + 1, 2)) if len(union) > 1 and not limited_ else []      # limited animation stops dead
    pauses = [] if limited_ else [[t for t in range(r["at"] + 2, min(r["at"] + _Swing.LONG, z["at"] - 2) + 1, 2) if t not in union] for q in all_ if not {"curves", "walk"} & set(q) for r, z in zip(q["drawings"], q["drawings"][1:]) if r.get("hold")]      # a rest inside the chart
    got = {}
    for n, q in zip(names, all_):
        m = people[n]
        when = _times(m, q["drawings"], np) if isinstance(m, M.Move) else {t: t for t in union}
        for r, z in zip(q["drawings"], q["drawings"][1:]) if isinstance(m, M.Move) else ():
            if r.get("hold") and r["at"] < (end := min(r["at"] + r["hold"], z["at"] - 1)):
                when[end] = when[r["at"]]                      # so long it really rests
        ts = sorted(when)
        if isinstance(m, M.Move):
            m = people[n] = _Swing(m, when, q, B, np) if q["kind"] not in EVEN and not q.get("air") and not limited_ else _Still(m, when, np)
        got[n] = {t: m.at(t) if callable(getattr(m, "at", None)) else m for t in sorted({*union, *late, *(t for p in pauses for t in p)})}
    about = _fly(c, got[names[0]], np)
    hang = {n: _hanging(got[n], np) for n in names}
    loose = lambda n: {k for k, x in (("hair", looks[who[names.index(n)]].get("hair", {}).get("style") in ("bob", "long", "tail")), ("skirt", (looks[who[names.index(n)]].get("bottom") or {}).get("kind") == "skirt" or (looks[who[names.index(n)]].get("top") or {}).get("kind") == "dress" or "coat" in looks[who[names.index(n)]])) if x}
    went = lambda a, b: max(float(np.mean([np.linalg.norm(got[n][a].P[k] - got[n][b].P[k]) for k in ("head", "spine01", "lowerarm01.L", "lowerarm01.R", "wrist.L", "wrist.R")])) for n in names) / .23
    tail = [t for t in late if went(t - 2, t) > limits_()["visible"] or any(np.linalg.norm(hang[n](t)[k]) > .003 for n in names for k in loose(n))]
    tail = [t for t in late if tail and t <= tail[-1]]        # what comes after the arrival without anybody asking: arms, hands and head swing out, the chest goes on, hair and cloth fall
    swings = {t for p in pauses for i, t in enumerate(p) if any(went(u - 2, u) > limits_()["visible"] for u in p[i:])}
    union = sorted({*union, *swings})
    every = union + tail
    f0 = got[names[0]][union[0]]
    cam = _camera(G, eye, aim, mid, [got[n][t] for n in names for t in every], f0, np)
    area = cam["W"] * cam["H"]
    scale = 1. if quick or area > 4e6 else 1.5 if area > 2.2e6 else 2.
    big = dict(cam, W=int(cam["W"] * scale), H=int(cam["H"] * scale), f=cam["f"] * scale)
    here = lambda P: G.R.project(cam, np.atleast_2d(P))[0]
    o = here(mid)
    tall = lambda p: float(np.linalg.norm(p.mesh()[p.b.marks["crown"]] - p.mesh()[p.b.marks["chin"]]))
    size = {n: tall(got[n][union[0]]) * cam["f"] / float((mid - eye) @ np.array(cam["fwd"])) for n in names}
    scale23 = round(.23 * cam["f"] / float((mid - eye) @ np.array(cam["fwd"])), 2)        # "head" in a take: 23 cm, the head of a grown-up. A child's head is smaller, and so the child is not too tall
    out = dict(origin=[round(float(x), 1) for x in o[:2]], size=[cam["W"], cam["H"]], rough=bool(quick and (never or set(who) - own)), people={w: dict(look=looks[w], head=scale23, tall=round(_height(looks[w]) / (by.stands(looks[w])[1] if w in own else 1), 3), rows=[], drawings=[]) for n, w in zip(names, who)})
    for q in all_:
        out["people"][q["who"]].update({k: q[k] for k in ("rubber", "smear", "contacts") if k in q})
    sc = G.Scene(dict(room, people=first, things=[]), cast)
    sc.build(first)
    sc.look()
    times = lambda q: sorted({r["at"] for r in q["drawings"]} | set(tail) | swings)
    out["points"] = {w: {str(t): _points(got[n][t], here, o, size[n]) for t in every} for n, w in zip(names, who)}
    said = {q["who"]: check(q, {**out["points"][q["who"]], "air": about, **_alive([got[n][t] for t in times(q)], times(q), tail, size[n], here, np, eye, [r["at"] for r in q["drawings"] if "pose" in r])}, limited_) for n, q in zip(names, all_)}
    keys = {q["who"]: [r["at"] for r in q["drawings"] if r["is"] in KEYS] for q in all_}
    behind = lambda m, T: {s: L for s in ("left", "right") if (L := [[t, round(x, 3)] for t in T if (x := m.left(t)[s]) > .025])} if isinstance(m, _Swing) else {}
    out["notes"] = {"seen": 2, **({"behind": {w: behind(people[n], times(q)) for n, w, q in zip(names, who, all_)}} if only else {}), "said": said, "never": never, "poses": {w: {str(t): _joints_3d(got[n][t]) for t in keys[w]} for n, w in zip(names, who)}}
    out["chart"] = stamp(file)
    if only:
        return out["notes"]
    if whole_way:
        return whole_way(dict(c=c, name=name, names=names, who=who, charts=all_, people=people, looks=looks, union=union, tail=tail, got=got, cam=cam, eye=eye, mid=mid, sc=sc, G=G, D=D, out=out, bad=bad, never=never, things=things, tall=tall))
    wear, inked = {}, [(n, w) for n, w in zip(names, who) if w in own or not quick]
    if inked:                                                  # the real drawing: cloth and hair with their own weight. Or the bones for a file of the film: that is quick, also in a line test
        import dressed
        import holds
        for n, w in inked:
            side = "right" if "right" in str((v["light"] or {}).get("sun", "")) else "left"
            try:
                wear[n] = by.Wearer(w, looks[w], got[n][union[0]].b, *_clock(people[n], got[n], every, np), cam, side=side, bones=bones) if w in own else \
                    dressed.Wearer(looks[w], got[n][union[0]].b, *_clock(people[n], got[n], every, np), cam, side=side)
            except (dressed.Missing, by.Wrong) as e:
                raise Wrong(f"cast/{w}.json: {e}")
            wear[n].things = lambda t, n=n: {**holds.pinched(got[n][t]), **holds.held(got[n][t])}
        ink = _drawn(dressed, wear, every, home / "takes" / "kept", name, G.turn.next_please)
        for t in every:
            for n, w in inked:
                p = got[n][t]
                q, down = {**ink[n, t], **D.places(p, p.mesh(), cam)}, _down(p)
                q["head"], q["floor"] = scale23, [[round(float(z), 1) for z in here(np.array(x) * [1, 1, 0])[:2]] for x, on in down if on]
                out["people"][w]["rows"].append(t)
                out["people"][w]["drawings"].append(by.places(q, looks[w]) if w in own else q)
        import hooked
        for w, q, c_ in zip(who, out["people"].values(), all_):
            said[w] += covered(q["rows"], q["drawings"], c_) + not_closed(q["rows"], q["drawings"], c_)
            if not str((c_.get("without") or {}).get("hook", "")).strip() and not any(note_of(m) == "hook" for m in said[w]):
                said[w] += hooked.say(q["rows"], q["drawings"], looks[w], limits_()["hook"])
        import freehand
        for w, q in out["people"].items():                     # no piece of shade comes for a moment and goes again
            if w not in own and not quick and looks[w].get("drawn", 1) and len(every) > 2:
                freehand.quiet(q["drawings"])
    rough = [(n, w) for n, w in zip(names, who) if n not in wear]
    for t in every if rough else ():
        now = {n: got[n][t] for n, _ in rough}
        sc.people, sc.things = now, []
        geo = D.geometry(sc, {n: looks[w] for n, w in rough}, {n: hang[n](t) for n, _ in rough})
        buf, = G.shoot([big], sc.light, geo)
        res = D.extract(sc, cam, buf, scale, size[names[0]], {n: looks[w] for n, w in rough})
        for n, w in rough:
            q, down = res[n], _down(now[n])
            q["head"], q["floor"] = scale23, [[round(float(z), 1) for z in here(np.array(p) * [1, 1, 0])[:2]] for p, on in down if on]
            out["people"][w]["rows"].append(t)
            out["people"][w]["drawings"].append(q)
        G.turn.next_please()
    out["things"] = [_thing(G, q, cam, eye, got[names[0]][union[0]].P["root"], sc.light, np) for q in things if "colour" in q]
    out["lands"] = {w: _landings(people[n], union[-1], np) for n, w, q in zip(names, who, all_) if "walk" in q or "run" in q}
    out["touch"] = {w: {str(t): _touch(got[n][t], here, o, scale23, eye, np) for t in every} for n, w in zip(names, who) if hasattr(got[n][every[0]], "touch")}
    out["posture"] = {w: {str(t): _posture(got[n][t], np) for t in every} for n, w in zip(names, who)}
    out["room"] = {w: {str(t): _room(got[n][t], mid, eye, np) for t in every} for n, w in zip(names, who)}
    out["eye"] = round(float(eye[2]), 3)
    out["holds"] = 1                                           # its hands say round what they are closed (stage/holds.py)
    out["air"], out["rest"], out["length"] = about, union[-1], max(every[-1] + 2, union[-1] + int(c["drawings"][-1].get("hold", 0)))
    folder = home / "takes"
    folder.mkdir(exist_ok=True)
    whole(folder / f"{name}.json.gz", out)
    B.keep(G.BODIES.values())
    out = rubber.on(out, home)                                 # longer, pressed together, smeared: as the film will show it
    if bones:                                                  # strip and clip of the take before would show another movement
        for x in (".jpg", ".mp4"):
            (folder / f"{name}{x}").unlink(missing_ok=True)
    else:
        picture(out, folder / f"{name}.jpg")
        if len(union) > 1:
            clip(out, folder / f"{name}.mp4")
    gone = {w: (np.subtract(out["points"][w][str(union[-1])]["hips"], out["points"][w][str(union[0])]["hips"]) * size[n] / scale23 * .23)[0] for n, w in zip(names, who)}
    far = "".join(f". {w} goes {abs(x):.1f} m to the {'right' if x > 0 else 'left'}: {abs(x) * 1000:.0f} points in a place with HEAD 230" for w, x in gone.items() if abs(x) > .4)
    bad = never + [b for q in all_ for b in said[q["who"]]]
    for w, q in zip(who, all_):                                # the stage knows only the smaller head of the body: does an arm run through the drawn one?
        if w in own and not str((q.get("without") or {}).get("head", "")).strip():
            from toon import one_piece
            bad += [f"{w}: {b}" if len(all_) > 1 else b for b in one_piece.arms(out["people"][w])]
    print(f"{'LOOK' if bad else 'OK'} {name}: {len(union) + len(tail)} drawings" + (f", the last {len(tail)} while arms, hair and cloth come to rest" if tail else "") + (" (ROUGH, run make before the film)" if out["rough"] else "") + far + (f". {folder / name}.json.gz is ready for the film. No strip: chart.py test" if bones else f". Look at {folder / name}.jpg" + (" and .mp4" if len(union) > 1 else "")))
    for b in bad:
        print("  -", b)
    if quick and len(union) > 1:                               # beside recordings of real people
        import living
        for w, q in zip(who, all_):
            if not living.kinds(q) & {*living.NOT, "curves"}:
                r = living.judge([(0, *living.of_take(out, w))], str, living.lifts(out, w), True)
                print("  " + living.line(w, r).splitlines()[0] + (f". {r['do']}" if r["is"] else ""))
    for w, at in out["lands"].items():
        print(f"  (feet of {w} land on {', '.join(map(str, at))}. In the storyboard: {{\"sound\": \"step\", \"at\": \"feet of {w}\"}}, and every step sounds)")
    if any("walk" in q or "curves" in q for q in all_) and union[-1] > 0:
        print(f'  (what this person does next: \"begins\": \"{name}\" in that chart, and the first drawing is the body as it is now)')
    if small:                                                  # a few degrees past what most people can: no fault, but the place to look first
        print(f"  (at the edge of what a body can, {len(small)} times, most of all {max(small)[1]}. Look at it large; if it looks comfortable, leave it)")
    return int(bool(bad))


def _drawn(dressed, wear, every, folder, name, turn):
    """All drawings of a take. What was drawn before, by this run, a stopped one or another one that works beside it, is taken from the folder."""
    store, out, others, begun, new, said, slow = dressed.Kept(folder), {}, [], time.time(), 0, time.time(), 0.
    todo = len(every) * len(wear)
    for w in wear.values():                                    # one look at the whole movement first: the shade stays on the cloth (stage/steady.py)
        if hasattr(w, "ahead"):
            w.ahead(every)

    def tell(last=False):
        nonlocal said
        if (last or time.time() - said > 12) and (new or others):
            left = (todo - len(out)) * (time.time() - begun) / max(new, 1)
            print(f"  {len(out)} of {todo} drawings" + (f", about {left:.0f} s left" if not last else f", {new} of them new, {time.time() - begun:.0f} s")
                  + (f". The last one took {slow:.0f} s: the computer is full. Put scripts/wait_turn.py in front, or stop something" if slow > 20 and not last else ""), flush=True)
            said = time.time()
    over = threading.Event()

    def alive():                                               # one drawing can take minutes on a full computer: nobody should wonder whether this still runs
        while not over.wait(20):
            if time.time() - said > 40:
                print(f"  still at drawing {len(out) + 1} of {todo}, {time.time() - said:.0f} s without a new one: the computer is busy with something else", flush=True)
    threading.Thread(target=alive, daemon=True).start()
    for t in every:
        for n, w in wear.items():
            key, draw = w.ask(t)
            if key is None:                                    # only the bones: worked out sooner than looked up
                out[n, t] = draw()
                continue
            d = store.get(key)
            if d is None and store.mine(key):
                at = time.time()
                d, new = draw(), new + 1
                store.put(key, d)
                slow = time.time() - at
            if d is None:
                others.append((n, t, key, draw))
            else:
                out[n, t] = d
            tell()
        turn()
    for n, t, key, draw in others:                             # somebody else has begun these
        while (d := store.get(key)) is None:
            if store.mine(key):
                d, new = draw(), new + 1
                store.put(key, d)
                break
            time.sleep(.5)
            tell()
        out[n, t] = d
    over.set()
    store.tidy()
    if not new and key:
        print(f"  all {todo} drawings were there already")
    tell(new > 0)
    if new > 2:                                                # what a drawing costs on this computer: board.py counts with it
        speed = Path(folder) / "speed.json"
        before = json.loads(speed.read_text())["seconds"] if speed.exists() else None
        one = (time.time() - begun) / new
        speed.write_text(json.dumps({"seconds": round(one if before is None else (one + before) / 2, 1)}))
    from night import by
    return {(n, t): (by if "rig" in d else dressed).moved(d, *wear[n].middle) for (n, t), d in out.items()}


def _clock(m, got, union, np):
    """The movement as two functions of the picture: bones, and corners of the skin. Between two drawings the body goes on evenly, as the cloth feels it."""
    from move import Move
    if not callable(getattr(m, "at", None)):
        V = got[union[0]].mesh()
        return (lambda t: (got[union[0]].G, got[union[0]].P)), (lambda t: V)
    kept, ts = {}, sorted(got)
    off = np.array([got[t].P["root"] - m.at(t).P["root"] for t in ts])      # what _fly has moved. The bones that are painted go the same way through the air as the hands and feet that the film is told

    def person(t):
        t = round(min(max(float(t), union[0]), union[-1]), 3)
        if t not in kept:
            p = kept[t] = m.at(t)
            if np.abs(off).max() > 1e-6:
                p.P, p._mesh = (lambda d: {k: q + d for k, q in p.P.items()})(np.array([np.interp(t, ts, off[:, i]) for i in range(3)])), None
            if len(kept) > 40:
                kept.pop(next(iter(kept)))
        return kept[t]
    return (lambda t: (person(t).G, person(t).P)), (lambda t: person(t).mesh())


def _begins(m, q, home, base, M, np):
    """"begins": "ann-walks": the first drawing is the body in which that walk, run or finished movement has ended, bone by bone. Nobody can copy that by eye."""
    f = home / "charts" / f"{q['begins']}.json"
    c = load(f)
    old = next((x for x in [c, *c.get("and", ())] if x.get("who") == q["who"]), None)
    if old is None:
        raise Wrong(f"\"begins\": {f.name} is not about {q['who']}")
    if "walk" in old:
        w = walked(c, home)[q["who"]]
        G, P = w.bones(old["drawings"][-1]["at"])
    elif "curves" in old:
        G, P = _Curved(base, old["curves"], np).at(old["drawings"][-1]["at"]).bones
    else:
        raise Wrong(f"\"begins\": {f.name} is made of poses. Copy its last \"pose\" into your first drawing")
    k = m.keys[0]
    g, p = k["p"].bones
    way = np.array([*(p["root"] - P["root"])[:2], 0.])         # the body stands where the first drawing says, as it has ended
    P = {n: x + way for n, x in P.items()}
    turned, was = lambda a: np.degrees(np.arctan2(a[0], -a[1])), dict(k["feet"])
    for one in {id(x["p"]): x["p"] for x in m.keys if x["p"] is k["p"]}.values():
        one.bones, one._mesh = (G, P), None
    for key in (x for x in m.keys if x["p"] is k["p"]):
        key["L"], key["root"] = M.locals_of(G), np.array(P["root"], float)
        for x in "LR":
            st = key["feet"][x]
            if st is None:
                raise Wrong("\"begins\": the first pose stands on both feet, for example {\"pose\": \"stand\"}")
            yaw = st["yaw"] + (turned(G["foot." + x] @ np.array([0, -1., 0])) - turned(g["foot." + x] @ np.array([0, -1., 0])) + 180) % 360 - 180
            off, a = st["to"] - p["foot." + x], math.radians(yaw - st["yaw"])
            to = P["foot." + x] + np.array([off[0] * math.cos(a) - off[1] * math.sin(a), off[0] * math.sin(a) + off[1] * math.cos(a), off[2]])
            key["feet"] = {**key["feet"], x: {**st, "to": np.array([to[0], to[1], st["to"][2]]), "yaw": float(yaw), "heel": 0., "roll": 0.}}
        key["hands"] = {x: None for x in "LR"}
    for x in "LR":                                             # a foot that the next poses do not lift stays where the walk has set it
        for key in m.keys[1:]:
            st = key["feet"][x]
            if st is None or np.linalg.norm(st["to"] - was[x]["to"]) > .015 or abs((st["yaw"] - was[x]["yaw"] + 180) % 360 - 180) > 5:
                if st is not k["feet"][x]:
                    break
            key["feet"] = {**key["feet"], x: {**st, **{a: k["feet"][x][a] for a in ("to", "yaw")}}}


class _Curved:
    """A person whose every joint has its own curve (scripts/stage/doll.py): for falls, throws, runs and everything that is copied from a recording."""

    def __init__(self, p, curves, np):
        import doll
        self.first, self.slower = 0., 1.
        if "run" in curves:                                    # a run of any length (scripts/stage/runs.py)
            import runs
            curves = {**runs.curves(shelf("runs, trips and falls")[0], float(p.b.J["root"][2]), curves["run"]), **{k: v for k, v in curves.items() if k != "run"}}
        if "movement" in curves:
            m = shelf(curves["movement"])[0]
            self.first, self.slower, big = float(curves.get("from", m["first"])), float(curves.get("slower", 1)), float(p.b.J["root"][2]) / m["leg"]
            way = np.interp(self.first, range(m["first"], m["first"] + len(m["curves"]["s"])), m["curves"]["s"])
            own = {k: v for k, v in curves.items() if k not in ("movement", "from", "slower")}
            curves = {k: [(m["first"] + i, round((x - way * (k == "s" or k[:2] in ("hs", "fs"))) * (big if k in LENGTHS else 1), 4)) for i, x in enumerate(v)] if isinstance(v, list) else v * (big if k in LENGTHS else 1) for k, v in m["curves"].items()}
            curves.update(own)                                 # what this moment needs otherwise: the head looks elsewhere, one arm holds a bag. Pictures as in the movement
        bad = set(curves) - set(doll.REST)
        if bad:
            raise Wrong(f"no joint is called {', '.join(sorted(bad))}. There are: {', '.join(doll.REST)}")
        self.p, self.doll, self.curves, self.np = p, doll.Doll(p.b), doll.Curves({k: [tuple(q) for q in v] if isinstance(v, list) else v for k, v in curves.items()}), np

    def at(self, t):
        import copy
        np, v = self.np, self.curves.at(self.first + t / self.slower)
        p = copy.copy(self.p)
        p.set_bones(*self.doll.bones(v))
        p.notes, p.root = [], p.P["root"]
        g = lambda k: float(v.get(k, 0))
        p.fingers_of, p.grasp = dict(getattr(self.doll, "holding", {})), {{"L": "left", "R": "right"}[x]: "hold" for x in getattr(self.doll, "holding", {})}
        p.angles = {"arm.L": dict(elbow=abs(g("faL") - g("uaL"))), "arm.R": dict(elbow=abs(g("faR") - g("uaR"))), "leg.L": dict(knee=g("bnL")), "leg.R": dict(knee=g("bnR"))}
        return p


def _ended(q, c, home):
    """The turns of all bones in which the movement that a walk "begins" with has ended, whatever it is made of, in the room of the walk."""
    f = home / "charts" / f"{q['begins']}.json"
    old = load(f)
    if not any(x.get("who") == q["who"] for x in (old, *old.get("and", ()))):
        raise Wrong(f"\"begins\": {f.name} is not about {q['who']}")
    x = make(f, quick=True, whole_way=lambda x: x)
    if not isinstance(x, dict):
        raise Wrong(f"\"begins\": {f.name} cannot be drawn as it is. First finish that one")
    i = x["who"].index(q["who"])
    end = x["people"][x["names"][i]].at(x["charts"][i]["drawings"][-1]["at"]).bones[0]
    import body as B
    turn = B.Z(float({**SEEN, **(old.get("seen") or {})}["looks"]) - float({**SEEN, **(c.get("seen") or {})}["looks"]))      # each chart has its own room: what counts is where somebody looks in the picture
    return {n: turn @ g for n, g in end.items()}


class _Walked:
    """Somebody who walks (scripts/stage/walks.py), as a person of the stage. after: how the bones lay when the movement before ended. Trunk, head and arms go over from there into the walk, the legs walk at once."""
    LONG = 12                                                  # pictures for that

    def __init__(self, p, walk, np, after=None):
        self.p, self.walk, self.np, self.off = p, walk, np, {}
        if after:
            import body as B
            up = lambda n: n != "root" and (n == "spine05" or up(B.PARENT[n]))
            self.off = {n: after[n] @ g.T for n, g in walk.bones(0)[0].items() if n in after and up(n)}

    def bones(self, t):
        G, P = self.walk.bones(t)
        u = max(0., t / self.LONG)
        if not self.off or u >= 1:
            return G, P
        import body as B
        return B.forward(self.p.b, B.locals_of({n: B.part_way(self.off[n], 1 - u * u * (3 - 2 * u)) @ g if n in self.off else g for n, g in G.items()}), P["root"])

    def at(self, t):
        import copy
        p, v = copy.copy(self.p), self.walk.values(t)[0]
        p.set_bones(*self.bones(t))
        p.notes, p.root = [], p.P["root"]
        p.fingers_of, p.grasp = dict(getattr(self.walk.doll, "holding", {})), {{"L": "left", "R": "right"}[x]: "hold" for x in getattr(self.walk.doll, "holding", {})}
        bend = lambda a, b, c: float(self.np.degrees(self.np.arccos(self.np.clip((a - b) @ (c - b) / self.np.linalg.norm(a - b) / self.np.linalg.norm(c - b), -1, 1))))
        p.angles = {**{f"arm.{x}": dict(elbow=abs(float(v["fa" + x] - v["ua" + x]))) for x in "LR"}, **{f"leg.{x}": dict(knee=180 - bend(p.P["upperleg01." + x], p.P["lowerleg01." + x], p.P["foot." + x])) for x in "LR"}}
        return p


class _Still:
    """A movement in the time of its chart, as it was posed."""

    def __init__(self, m, when, np):
        self.m, self.ts, self.when, self.np = m, sorted(when), when, np

    def at(self, t):
        return self.m.at(float(self.np.interp(t, self.ts, [self.when[k] for k in self.ts])))


class _Swing(_Still):
    """What hangs free goes on when the body stops: arms that hold nothing, the head, the trunk. Each is a weight on a spring, driven by the joint it hangs on, so a movement has a tail without anybody drawing it. A hand that lies somewhere stays there. At the rest everything is exactly in its pose."""
    PARTS = (("trunk", "spine03", .62, .32, .45, 1.1, 6.), ("head", "head", .45, .35, .22, .7, 6.),
             ("L", "upperarm02.L", .75, .22, .33, 1., 11.), ("R", "upperarm02.R", .70, .22, .33, 1., 11.),
             ("foreL", "lowerarm01.L", .60, .22, .28, 1., 12.), ("foreR", "lowerarm01.R", .56, .22, .28, 1., 12.),
             ("handL", "wrist.L", .42, .26, .12, .6, 10.), ("handR", "wrist.R", .40, .26, .12, .6, 10.))
    """name, joint, seconds of one swing, how fast it calms down, length in metres, how much of it we want, at most so many degrees"""
    LONG = 10                                                  # so many pictures after the last drawing of the chart everything is still
    MEANT = ("gesture", "point", "talk_accent", "reach_take", "set_down", "lean", "take", "nod", "head_turn", "other")      # what somebody does because they mean it. In a fall, a blow, a run weight decides when the trunk arrives

    def __init__(self, m, when, c, B, np):
        super().__init__(m, when, np)
        a, z = self.ts[0], self.ts[-1]
        t = np.arange(a, z + 1 + self.LONG)
        self.kids = kids = {}
        for n in m.at(m.keys[0]["frame"]).bones[0]:
            q = n
            while q in B.PARENT:
                kids.setdefault(q, []).append(n)
                q = B.PARENT[q]
            kids.setdefault(q, []).append(n)
        self.over = B.PARENT
        late = lambda part, other, least: max(least, (c.get("follows") or {}).get(part, 0) - (c.get("follows") or {}).get(other, 0))
        held = {side: any(q.get("part") == side + " hand" for q in c.get("contacts", ())) for side in ("left", "right")}
        way = {side: sum(np.linalg.norm(q["p"].P["wrist." + side[0].upper()] - q["p"].P["spine01"] - w["p"].P["wrist." + side[0].upper()] + w["p"].P["spine01"]) for w, q in zip(m.keys, m.keys[1:])) for side in held}
        self.lags = {}                                         # the arm that acts comes a little later than the trunk, the other one later still, every hand after its arm
        for side in held:
            if not held[side]:
                air = np.interp(t, [np.interp(k["frame"], [self.when[x] for x in self.ts], self.ts) for k in m.keys], [float(self.free(k["s"], side) > 0) for k in m.keys])
                arm = late("arm", "chest", 2) + (0 if way[side] >= max(way.values()) else 2)
                self.lags[side[0].upper()] = t, air * min(arm, 6), air * min(arm + late("hand", "arm", 2), 9)
        self.known = {}
        go = [self.base(x) for x in t]
        kept = lambda i, side: np.interp(t, [k["frame"] for k in m.keys], [self.free(k["s"], side) for k in m.keys]) * np.array([not any(q.get("part") == side + " hand" and q["at"] <= x <= q.get("until", z + self.LONG) for q in c.get("contacts", ())) for x in t])
        free = {"L": kept(0, "left"), "R": kept(0, "right")}
        both = np.minimum(free["L"], free["R"])
        self.turns = self.chest(m, c, go, t, z, np)
        for name, joint, T, calm, long_, much, most in self.PARTS:
            x = np.array([p.P[joint] for p in go])
            x = np.stack([np.convolve(np.r_[x[0, i], x[:, i], x[-1, i]], [.25, .5, .25], "valid") for i in range(3)], 1)
            acc = np.gradient(np.gradient(x, axis=0), axis=0) * 576 if len(t) > 2 else x * 0
            way = {"trunk": lambda p: p.P["neck01"] - p.P[joint], "head": lambda p: p.G["head"] @ np.array([0, 0, 1.])}.get(name, lambda p, k="lowerarm01." if len(name) == 1 else "wrist." if name[0] == "f" else "finger3-1.": p.P[k + name[-1]] - p.P[joint])
            d = np.array([way(p) / (np.linalg.norm(way(p)) or 1) for p in go])
            k, q, v, out = (2 * np.pi / T) ** 2, np.zeros(3), np.zeros(3), []
            for i in range(len(t)):
                push = -np.cross(d[i], acc[i]) / long_ * much
                for _ in range(4):
                    v = v + (push - k * q - 2 * calm * k ** .5 * v) / 96
                    q = q + v / 96
                size = np.degrees(np.linalg.norm(q))
                out.append(q * (most * np.tanh(size / most) / size if size > 1e-6 else 0))
            hold = both if name == "trunk" else np.ones(len(t)) if name == "head" else free[name[-1]]
            self.turns[name] = (joint, np.array(out) * (hold * np.clip((z + self.LONG - t) / 6., 0, 1))[:, None])
        self.t = t

    LATE = 3., 12.                                             # pictures the chest waits at the end of its way, and those of its spring. In recordings 0 and 9 (6 to 14.5), but their hands stop harder than ours: with these it begins with the hand and is furthest 8 to 12 pictures after the drawing on which the hand arrives

    def chest(self, m, c, go, t, z, np):
        """The chest begins with the hand and goes on when the hand is there: it follows its poses as if it hung on a spring (living.py). In recordings of people it is furthest 5 to 14 pictures after the hand has stopped. Without this ours stood
        still sooner than the hand, and everything stopped in one picture. A hand that lies on a thing or on a knee holds it: there it stays with its poses."""
        import cv2
        import living
        from move import group
        if not {k for k in str(c.get("kind")).split("+") if not k.strip().isdigit()} <= set(self.MEANT):
            return {}
        turn, vec = lambda v: cv2.Rodrigues(np.asarray(v, float))[0], lambda R: cv2.Rodrigues(R)[0].ravel()
        goes = lambda k, x: 1. if (h := k["hands"][x]) is None else float(self.free(k["s"], {"L": "left", "R": "right"}[x]) > 0) if h["bone"] is None else float(group(h["bone"]) != "hips")
        held = np.array([any("hand" in str(q.get("part")) and q["at"] <= x <= q.get("until", z + self.LONG) for q in c.get("contacts", ())) for x in t])
        free = np.minimum(*(np.interp(t, [k["frame"] for k in m.keys], [goes(k, x) for k in m.keys]) for x in "LR")) * ~held
        bent = [p.G["root"].T @ p.G["spine01"] for p in go]
        v = np.array([vec(bent[0].T @ r) for r in bent])
        done = lambda x: (lambda w: w / w[-1] if w[-1] > 1e-3 else w * 0.)(np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))])      # share of its way
        hand = max((np.array([p.P["wrist." + x] - p.P["spine01"] for p in go]) for x in "LR"), key=lambda w: np.linalg.norm(np.diff(w, axis=0), axis=1).sum())
        when, begins = t.astype(float), [t[0], *(r["at"] + r["hold"] for r in c["drawings"][:-1] if r.get("hold")), t[-1] + 1]
        for lo, hi in zip(begins, begins[1:]):                 # from rest to rest. The poses let the chest go ahead of the hand, and that is right when it starts. It arrives after the hand
            i = (t >= lo) & (t < hi)
            if i.sum() > 3:
                chest = done(v[i])
                when[i] += chest * (np.clip(np.interp(chest, done(hand[i]) + np.arange(i.sum()) * 1e-6, t[i]) - t[i], 0, 8) + self.LATE[0])
        when = np.maximum.accumulate(when)
        late = living.spring(np.stack([np.interp(t, when, v[:, i]) for i in range(3)], 1), share=1., reach=self.LATE[1])
        q = np.array([vec(p.G["root"] @ bent[0] @ turn(v) @ r.T @ p.G["root"].T) for p, r, v in zip(go, bent, late)])
        size = np.degrees(np.linalg.norm(q, axis=1))
        q = q * (10 * np.tanh(size / 10) / np.maximum(size, 1e-6))[:, None]
        return {"chest": ("spine03", q * (free * np.clip((z + self.LONG - t) / 6., 0, 1))[:, None])}

    def left(self, t):
        """So far (metres) the flesh of a forearm lay beside its bone in takes from before 26 December 2026: the bones that help stayed where the arm is without its delay (gates/bodies_of.py asks for old takes)."""
        now, was = self.at(t).P, _Still.at(self, t).P
        return {s: float(self.np.linalg.norm(now[b] - was[b])) for s, b in (("left", "lowerarm02.L"), ("right", "lowerarm02.R"))}

    @staticmethod
    def back(R, most):
        """As much of the turn R as is needed so that no more than so many degrees are left of it."""
        import cv2
        import numpy as np
        v = cv2.Rodrigues(np.asarray(R, float))[0]
        a = float(np.degrees(np.linalg.norm(v)))
        return np.eye(3) if a <= most else cv2.Rodrigues(v * (1 - most / a))[0]

    @staticmethod
    def free(s, side):
        """1 the arm hangs or gestures in the air, 0 the hand lies on something or holds on to something."""
        to = (s.get(side + " hand") or {}).get("to") if isinstance(s.get(side + " hand"), dict) else None
        return 1. if to is None else .5 if isinstance(to, (list, tuple)) and to and to[0] == "own" else 0.

    def base(self, t):
        """The pose, every part in its own time: an arm hangs on the shoulder of now, but it points in space where it pointed some pictures ago. A trunk that straightens does not lift it."""
        t = round(float(t), 3)
        if t not in self.known:
            np, p = self.np, _Still.at(self, t)
            G, P = map(dict, p.bones)
            for side, (ts, arm, hand) in self.lags.items():
                for joint, by, most in (("upperarm02." + side, arm, 50.), ("wrist." + side, hand, 20.)):
                    d = float(np.interp(t, ts, by))
                    if d > .05:
                        (g, q), at = _Still.at(self, max(self.ts[0], t - d)).bones, P[joint].copy()
                        R = self.back(G[joint] @ g[joint].T, most)
                        for n in self.kids[joint]:
                            G[n], P[n] = R @ g[n], at + R @ (q[n] - q[joint])
            p.set_bones(G, P)
            self.known[t] = p
        return self.known[t]

    def at(self, t):
        import copy
        np, p = self.np, copy.copy(self.base(t))
        G, P = map(dict, p.bones)
        for name, (joint, all_) in self.turns.items():
            q = np.array([np.interp(t, self.t, all_[:, i]) for i in range(3)])
            a = np.linalg.norm(q)
            if a < 1e-4:
                continue
            x, y, z = q / a
            K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
            R, at = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K, P[joint].copy()
            for n in self.kids.get(joint, ()):
                G[n], P[n] = R @ G[n], at + R @ (P[n] - at)
        p.set_bones(G, P)
        return p


def _thing(G, t, cam, eye, root, light, np):
    """A box or a round thing of the scene as flat faces: furniture in the right perspective, under the people or in front of them."""
    q = G.thing({k: x for k, x in t.items() if k not in ("colour", "front")})
    P, fwd, faces = np.asarray(q["P"], float), np.array(cam["fwd"]), []
    middle = P.mean(0)
    for f in q["F"]:
        v = P[np.asarray(f)]
        n = np.cross(v[1] - v[0], v[2] - v[0])
        n = n / (np.linalg.norm(n) or 1)
        n = n if n @ (v.mean(0) - middle) > 0 else -n
        if n @ (eye - v.mean(0)) > 0:
            faces.append((float((v.mean(0) - eye) @ fwd), [round(float(x), 1) for p in G.R.project(cam, v) for x in p[:2]], round(float(np.clip(n @ np.array([-.45, -.45, .77]), -1, 1)), 2)))
    faces.sort(key=lambda x: -x[0])
    return dict(name=t.get("name", "thing"), colour=t["colour"], front=bool(t.get("front", (middle - eye) @ fwd < (root - eye) @ fwd - .12)), far=round(float((middle - eye) @ fwd), 3), faces=[x[1:] for x in faces])


def _down(p):
    """Both feet: the middle of the sole, and is it near the ground?"""
    return [((p.P["foot" + e] + p.P["toes" + e]) / 2, min(p.P["foot" + e][2] - .075, p.P["toes" + e][2] - .02) < .06) for e in (".L", ".R")]


def _camera(G, eye, to, mid, people, first, np):
    """A head is 110 points high over the origin, and the picture is as wide as the whole way needs. So all takes that are seen in the same way fit each other."""
    cam = G.R.camera(tuple(eye), tuple(to), (1000, 1000), wide=2.)
    V = first.mesh()
    head = np.linalg.norm(V[first.b.marks["crown"]] - V[first.b.marks["chin"]])
    cam = dict(cam, f=float(110. * ((mid - eye) @ np.array(cam["fwd"])) / head), ortho=False)
    q = G.R.project(cam, np.concatenate([np.array(list(p.P.values())) for p in people] + [mid[None]]))[:, :2] - 500
    cam["W"], cam["H"] = (int(2 * (np.abs(q[:, i]).max() + 110)) // 4 * 4 for i in (0, 1))
    if cam["W"] * cam["H"] > 1.6e7:
        raise Wrong("the way of this take is too long for one camera. Cut it in two takes, or let \"seen\" stand further \"away\"")
    return cam


def _beyond(m, rows, M, np):
    """windup and over without a pose of their own: a little beyond the neighbour, away from where it goes, or on in the same direction."""
    import copy
    for r in rows:
        if r["is"] not in ("windup", "over") or r.get("pose") or "share" not in r:
            continue
        before, after = [k for k in m.keys if k["frame"] < r["at"]], [k for k in m.keys if k["frame"] > r["at"]]
        if not before or not after:
            continue
        a, z, s = before[-1], after[0], float(r["share"])
        near, s = (z, s - 1) if r["is"] == "over" else (a, s)
        L = {n: near["L"][n] @ M.exp(M.log(a["L"][n].T @ z["L"][n]) * s) for n in a["L"]}
        root = near["root"] + (z["root"] - a["root"]) * s
        p = copy.copy(near["p"])
        g0, g1 = a["p"].bones[0]["head"], z["p"].bones[0]["head"]
        turned, places = M.forward(m.b, L, root)
        p.bones = dict(turned, head=near["p"].bones[0]["head"] @ M.exp(M.log(g0.T @ g1) * s)), places
        i = next(i for i, k in enumerate(m.keys) if k is z)
        m.keys.insert(i, dict(near, frame=float(r["at"]), L=L, root=root, p=p, stop=False, dense=False))


def _times(m, rows, np):
    """For every drawing the moment of the smooth movement at which its share of the way is done. The parts still lead and drag."""
    have = {k["frame"] for k in m.keys}
    keys = [i for i, r in enumerate(rows) if float(r["at"]) in have]
    out = {rows[i]["at"]: float(rows[i]["at"]) for i in keys}
    names = ("head", "root", "wrist.L", "wrist.R", "lowerarm01.L", "lowerarm01.R", "lowerleg01.L", "lowerleg01.R", "foot.L", "foot.R")
    for a, b in zip(keys, keys[1:]):
        way = [r for r in rows[a + 1:b] if "share" in r]
        t = np.linspace(rows[a]["at"], rows[b]["at"], 13)
        if not way:
            continue
        q = np.array([[P[n] for n in names] for P in [m.at(x).P for x in t]])      # the whole body once for each moment, not once for each of its ten points
        go, rest = np.linalg.norm(q - q[0], axis=2).sum(1), np.linalg.norm(q - q[-1], axis=2).sum(1)
        g = np.maximum.accumulate(go / np.maximum(go + rest, 1e-9)) + np.arange(13) * 1e-6
        for r in way:
            out[r["at"]] = float(np.interp(r["share"], g, t))
    return out


def _fly(c, got, np):
    """In the air only weight works: the hips follow the curve of a thrown body. Both ends stay where the poses put them."""
    if not c.get("air"):
        return None
    a, b = c["air"]
    if a not in got or b not in got:
        raise Wrong("\"air\": [from, to] must name two pictures that have a drawing")
    T, r0, r1 = (b - a) / 24., got[a].P["root"], got[b].P["root"]
    v = (r1[2] - r0[2] + 4.905 * T * T) / T
    for t, p in got.items():
        if a < t < b and "curves" not in c:
            s = (t - a) / 24.
            d = r0 + (r1 - r0) * s / T
            d = np.array([d[0], d[1], r0[2] + v * s - 4.905 * s * s]) - p.P["root"]
            p.P, p._mesh = {k: q + d for k, q in p.P.items()}, None
    return dict(push=round(float(-v), 2), needs=int(math.ceil(math.sqrt(max(0., 2 * (r0[2] - r1[2]) / 9.81)) * 24)), down=bool(r1[2] < r0[2] - .15))


def _hanging(people, np):
    """Hair and cloth hang on the body like a weight on a spring: they stay behind when it starts and swing on when it stops."""
    ts = sorted(people)
    none = dict(hair=np.zeros(3), skirt=np.zeros(3))
    if len(ts) < 2:
        return lambda t: none
    f, out = np.arange(int(ts[0]), int(ts[-1]) + 15), {}
    for name, bone, pull, brake, most in (("hair", "head", .10, .30, .12), ("skirt", "root", .12, .34, .15)):
        x = np.array([people[t].P[bone] for t in ts])
        way = np.stack([np.interp(f, ts, x[:, i]) for i in range(3)], 1)
        way = np.stack([np.convolve(np.r_[way[0, i], way[:, i], way[-1, i]], [.25, .5, .25], "valid") for i in range(3)], 1)
        hangs, v, all_ = way[0].copy(), np.zeros(3), []
        for w in way:
            v = v * (1 - brake) + (w - hangs) * pull * 2
            hangs = hangs + v
            d = hangs - w
            d = d * min(1., most / max(np.linalg.norm(d), 1e-9))
            hangs = w + d
            all_.append(d * [1, 1, .6])
        out[name] = dict(zip(f.tolist(), all_))
    return lambda t: {k: out[k].get(int(t), none[k]) for k in out}


def _simple(look):
    """The look for the grey figure, which knows only a top and something below it: a dress is a top with a skirt of the same colour."""
    look = {k: x for k, x in look.items() if x is not None}
    top = look.get("top") or {}
    if top.get("kind") == "dress" and not look.get("bottom"):
        look["bottom"] = {"kind": "skirt", "colour": top.get("colour", "808080"), "length": top.get("length", .5)}
    for part in ("hair", "top", "bottom", "coat"):             # and it reads lengths and widths as numbers; the words of the wardrobe ("loose": "wide") mean nothing to it
        if isinstance(look.get(part), dict):
            look[part] = {k: x for k, x in look[part].items() if x is not None and not (isinstance(x, str) and k in ("thick", "low", "parting", "length", "loose", "high"))}
    return look


def _sunk(p, np):
    """Hands that are inside the own body: side, share of the hand that is more than 8 mm deep. A hand that lies on the hip is not."""
    from body import PARTS
    from pose import closest
    b, V, out = p.b, p.mesh(), []
    if "_lower" not in b.__dict__:                             # (the last of the three: a body kept from an older version may have the others)
        solid = [PARTS.index(k) for k in ("torso", "hips", "head", "neck", "thigh.L", "thigh.R", "shin.L", "shin.R")]
        b._trunk = b.faces[np.isin(b.face_part, solid)]
        b._hands = [(k, np.unique(b.faces[np.isin(b.face_part, [PARTS.index(q + e) for q in ("hand", "thumb", "index", "middle", "ring", "little")])])[::3]) for k, e in (("left", ".L"), ("right", ".R"))]
        b._lower = [(k, np.unique(b.faces[b.face_part == PARTS.index("forearm" + e)])[::4]) for k, e in (("left", ".L"), ("right", ".R"))]
    C = V[b._trunk]
    mid, n = C.mean(1), np.cross(C[:, 2] - C[:, 0], C[:, 3] - C[:, 1])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    for side, ix in b._hands:
        y = V[ix]
        j = closest(mid, y)
        off = mid[j] - y
        deep = (off * n[j]).sum(1) - .008
        deep[np.linalg.norm(off, axis=1) > .14] = 0
        share = float((deep > 0).mean())
        if share > limits_()["sunk"]:
            out.append((side, share))
    return out


def _pierced(p, np):
    """Forearms that go through the trunk: (side, how many centimetres beside the edge of the body they come through). The elbow stands behind the back and the hand before the belly, and the line between them passes the middle of the body
    where the body is. In the drawing a hand without an arm comes out of the chest."""
    P, V, out = p.P, p.mesh(), []
    trunk = V[np.unique(p.b._trunk)]
    side = np.array(P["upperarm01.L"], float) - P["upperarm01.R"]
    side /= np.linalg.norm(side) + 1e-9
    spine = [np.array(P[k], float) for k in ("spine05", "spine04", "spine03", "spine02", "spine01") if k in P]
    up = spine[-1] - spine[0]
    up /= np.linalg.norm(up) + 1e-9
    front = np.cross(up, side)
    front = front * (1 if front @ (trunk.mean(0) - spine[len(spine) // 2]) > 0 else -1)      # a spine runs behind the middle of the trunk
    for x, which in ((".L", "left"), (".R", "right")):
        E, W = np.array(P["lowerarm01" + x], float), np.array(P["wrist" + x], float)
        S = min(spine, key=lambda q: abs((q - (E + W) / 2) @ up)) + .03 * front
        e, w = (E - S) @ front, (W - S) @ front
        if e > -.01 or w < .03:
            continue
        C = E + (W - E) * (e / (e - w))
        here = trunk[np.abs((trunk - C) @ up) < .03]
        if len(here) < 6:
            continue
        c = (C - S) @ side
        lo, hi = np.percentile((here - S) @ side, (4, 96))
        inside = float(min(c - lo, hi - c))
        if inside > limits_()["pierced"]:
            out.append((which, inside))
    return out


CLOTH = ("top", "low", "coat", "skirt", "apron", "collar", "belt", "head", "neck", "cap")


def squared(pose):
    """A pose for somebody whom a file of the film draws: their drawn fingers go square round a thing, so it lies square in the hand of the body too (stage/pose.py, square)."""
    return {k: {**v, "slant": "square"} if isinstance(v, dict) and v.get("hold") and str(k).startswith(("left hand", "right hand", "hand.")) else v for k, v in pose.items()} if isinstance(pose, dict) else pose


def not_closed(rows, drawings, c):
    """A hand that holds something and does not touch it. In life the tips of the thumb and of at least two fingers lie against it (stage/holds.py: 459 grips of 28 people, 1 to 10 mm from the bone of the finger to the thing)."""
    out = []
    for side in ("left", "right") if not str((c.get("without") or {}).get("grasp", "")).strip() else ():
        L = [(t, d["held"][side]) for t, d in zip(rows, drawings) if "touch" in d.get("held", {}).get(side, {})]
        if bad := [t for t, h in L if h["touch"][0] > limits_()["touch"] or sum(v <= limits_()["touch"] for v in h["touch"][1:]) < 2]:
            out.append(f"the {side} hand does not close round what it holds on {len(bad)} drawings ({', '.join(map(str, bad[:8]))}): {L[0][1]['mm']} mm thick is too thick or too thin for this hand. \"hold\" is how thick the thing is there where the hand is, in metres; or the name of a thing people were measured with")
    return out


def covered(rows, drawings, c):
    """Hands that are held in front of the body, and the clothes swallow them: the 3D hand is free of the skin, but not of the pullover that hangs before the belly. Known only once it is drawn."""
    names = {"arm": "hand", "sleeve": "sleeve", "shoe": "shoe", "leg": "leg", "low": "trouser leg", "sock": "foot"}
    lone = {t: d["apart"] for t, d in zip(rows, drawings) if d.get("apart")}
    out = [f"the person falls apart on {len(lone)} drawings ({', '.join(map(str, list(lone)[:8]))}{' ...' if len(lone) > 8 else ''}): " + ", ".join(sorted({({"L": "left ", "R": "right "}.get(n[-1], "") + next((v for k, v in names.items() if n.startswith(k)), n)) for q in lone.values() for n in q}))
           + " with nothing between it and the body. Look at it large; no chart can cure that, so say it to the conductor"] if lone else []
    if str((c.get("without") or {}).get("sunk", "")).strip():
        return out
    for side in ("left", "right"):
        bad = [(t, d["hands"][side][6]) for t, d in zip(rows, drawings) if len(d.get("hands", {}).get(side, ())) > 6 and d["hands"][side][6] > limits_()["bitten"]]
        if bad:
            out.append(f"the {side} hand is painted over by the clothes on {len(bad)} drawings ({', '.join(str(q[0]) for q in bad[:8])}{' ...' if len(bad) > 8 else ''}), {max(q[1] for q in bad) * 100:.0f} percent of it. That is a fault of the figure program, no chart can cure it: say it to the conductor, with this sentence")
    alone = str((c.get("without") or {}).get("lone", "")).strip()
    for side in () if alone else ("left", "right"):
        bad = [(t, d["hands"][side][5]) for t, d in zip(rows, drawings) if len(d.get("hands", {}).get(side, ())) > 5 and d["hands"][side][0] >= .5 and d["hands"][side][5] < limits_()["lone"]]
        if len(bad) > 1 or bad and len(rows) < 4:
            t, share = min(bad, key=lambda q: q[1])
            out.append(f"the {side} hand comes from nowhere on {len(bad)} drawings ({', '.join(str(q[0]) for q in bad[:8])}{' ...' if len(bad) > 8 else ''}): one sees the hand, but on picture {t} only {share * 100:.0f} percent of the length of its forearm, the body hides the rest. "
                       "Let the hand on our side do it, turn the person a little, or hold the hand further from the body, in the poses before and after it. Not the elbow: standing out like a wing it is seen, and nobody carries it so. Is it meant (somebody hides an arm behind the back)? \"without\": {\"lone\": \"...\"}")
    for side in ("left", "right"):
        bad = [(t, *d["hands"][side]) for t, d in zip(rows, drawings) if side in d.get("hands", {}) and d["hands"][side][0] < limits_()["covered"] and d["hands"][side][1].startswith(CLOTH) and d["hands"][side][4]]
        if bad:
            t, share, by, back, *_ = min(bad, key=lambda q: q[1])
            out.append(f"the {side} hand is held in front of the body, but it sinks into the clothes ({by}) on {len(bad)} drawings ({', '.join(str(q[0]) for q in bad[:8])}{' ...' if len(bad) > 8 else ''}), on picture {t} one sees {share * 100:.0f} percent of it. "
                       f"Bring its goal {max(q[3] for q in bad) * 100 + 5:.0f} cm nearer to us (the third number of a spot, or \"off\"), in the poses before and after it. A hand in a pocket? \"without\": {{\"sunk\": \"...\"}}")
    return out


def _short(p, here, eye, np):
    """Forearms that point at the camera: (side, length one sees, in lengths of the upper arm). In a line drawing nobody can read them: the hand seems to grow out of the elbow."""
    out = []
    for x, side in ((".L", "left"), (".R", "right")):
        S, E, W = (np.array(p.P[k + x], float) for k in ("upperarm01", "lowerarm01", "wrist"))
        across = np.cross(eye - E, (0, 0, 1.))
        across *= .1 / np.linalg.norm(across)
        q = lambda P: np.array(here(P)[:2], float)
        metre = np.linalg.norm(q(E + across) - q(E)) / .1
        share = float(np.linalg.norm(q(W) - q(E)) / (metre * np.linalg.norm(E - S)))
        if share < limits_()["short"] and np.linalg.norm(W - eye) < np.linalg.norm(E - eye) - .5 * np.linalg.norm(W - E):
            out.append((side, share))
    return out


def _wing(at, people):
    """Elbows that point where nobody carries them (stage/carried.py): (picture, side, degrees off, how many 98 of 100 people allow themselves, where it points, where theirs do). Only what is seen for some pictures: on the way of a
    quick hand an elbow may go anywhere."""
    import carried
    J, more, out = sys.modules["stage"].JOINTS, limits_()["elbow"], []
    for side in ("left", "right"):
        run = []
        for t, p, end in [*zip(at, people, [*at[1:], at[-1] + (24 if len(at) < 2 else 12)]), (None, None, None)]:
            q = p and carried.ask({k: p.P[b] for k, b in J.items() if b in p.P}, side)
            if q and q["off"] > max(q["most"] + more, limits_()["elbow_least"]):
                run.append(((t, side, q["off"], q["most"], q["here"], q["people"]), end))
                continue
            if run and run[-1][1] - run[0][0][0] >= limits_()["elbow_long"]:
                out += [r for r, _ in run]
            run = []
    return out


def _hooks(people, at, here, head, np):
    """{side: [(picture, degrees)]}: the hand hooks back over its forearm in the picture, measured on the bones (hooked.py measures it once more on the painted hand). So the grey line test says it, and nothing is inked for nothing."""
    import hooked
    out, most = {}, limits_()["hook"]
    for t, p in zip(at, people):
        for side, x in (("left", ".L"), ("right", ".R")):
            e, w, *f = (here(p.P[k])[:2] for k in ("lowerarm01" + x, "wrist" + x, *(f"finger{i}-3{x}" for i in (2, 3, 4, 5))))
            arm, hand = (w - e) / head, (np.mean(f, 0) - w) / head
            long, far = np.linalg.norm(arm), np.linalg.norm(hand)
            if long > hooked.ARM and far > hooked.HAND and (d := float(np.degrees(np.arccos(np.clip(arm @ hand / (long * far), -1, 1))))) > most:
                out.setdefault(side, []).append((t, d))
    return out


def _hop(people, at, np, sits=()):
    """Do both feet go over the floor in the same drawings? (from, to, metres, where the first pose has to stand so that they stay, and where the last one), or None. sits: the stretches (from, to) between two poses that both sit.
    There the weight is on the seat, and everybody pulls both feet under the body before getting up."""
    feet = np.array([[(np.array(p.P["foot" + e]) + p.P["toes" + e])[:2] / 2 for e in (".L", ".R")] for p in people])
    way = np.linalg.norm(np.diff(feet, axis=0), axis=2).min(1)      # of the foot that goes less far: in a step it stands
    way = way * np.array([not any(a <= t and u <= z for a, z in sits) for t, u in zip(at, at[1:])], float)
    n = np.nonzero(way > .005)[0]
    if not len(n) or way.sum() < limits_()["hop"]:
        return None
    off, stands = (feet[-1] - feet[0]).mean(0), lambda p: np.array(p.s.get("at", (0, 0)), float)[:2]      # as the chart says it. p.at of a movement is the joint of the hips, 2 cm behind
    return (at[n[0]], at[n[-1] + 1], float(way.sum()), *([round(float(v), 2) + 0. for v in q] for q in (stands(people[0]) + off, stands(people[-1]) - off)))


def _scoop(at, people):
    """{side: pictures}: how long an empty hand scoops before the belly without a stop. A held pose stands long."""
    out, since = {"left": 0, "right": 0}, {}
    for t, p, end in zip(at, people, [*at[1:], at[-1] + (24 if len(at) < 2 else 12)]):
        J = {f"{n} {k}": p.P[b + x] for x, n in ((".L", "left"), (".R", "right")) for k, b in (("shoulder", "upperarm01"), ("elbow", "lowerarm01"), ("wrist", "wrist"), ("hip", "upperleg02"))}
        now = scoop_.scooping(J, {n: p.G["wrist" + x] @ p.b.arm[x[1]]["n"] for x, n in ((".L", "left"), (".R", "right"))})
        for x, n in ((".L", "left"), (".R", "right")):
            if n in now and not (getattr(p, "s", None) or {}).get("hand" + x, {}).get("hold"):
                since.setdefault(n, t)
                out[n] = max(out[n], round(end - since[n]))
            else:
                since.pop(n, None)
    return out


def _alive(people, at, late, head, here, np, eye, poses=()):
    """Does the trunk take part, is there a step in which the person is only pushed, how large is the largest step, and what comes after it? late: drawings in which only hair and cloth move."""
    turn = lambda a, b: float(np.degrees(np.arccos(np.clip((np.trace(a.T @ b) - 1) / 2, -1, 1))))
    trunk = max((turn(p.G[k], people[0].G[k]) for p in people for k in ("root", "spine01")), default=0)
    names = [k + e for k in ("upperarm01", "lowerarm01", "wrist", "lowerleg01", "foot") for e in (".L", ".R")] + ["spine01", "head"]
    seen = [np.array([here(p.P[k])[:2] for k in names]) / head for p in people]
    card, lim = [], limits_()["one_piece"]
    for a, b, t, u in zip(seen, seen[1:], at, at[1:]):
        way = b - a
        far = float(np.linalg.norm(way[-1]))
        if far > .2 and np.abs(way - way.mean(0)).max() < lim:
            card.append((t, u, far))
    low = [(t, float(p.mesh()[:, 2].min())) for t, p in zip(at, people)]
    out = dict(trunk=trunk, card=card, hang=[(t, z) for t, z in low if z > limits_()["hang"]], sunk=[(t, *q) for t, p in zip(at, people) for q in _sunk(p, np)], pierced=[(t, *q) for t, p in zip(at, people) for q in _pierced(p, np)], hop=_hop(people, at, np, [(a, z) for a, z in zip(poses, poses[1:]) if all((getattr(people[at.index(t)], "s", None) or {}).get("seat") for t in (a, z))]),
               short=[(t, *q) for t, p in zip(at, people) for q in _short(p, here, eye, np)], scoop=_scoop(at, people), elbow=_wing(at, people), hook=_hooks(people, at, here, head, np))
    if len(people) > 4:                                        # the same two numbers as in movement.py, from the joints and not from the picture
        go = np.array([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(seen, seen[1:])])
        i, end = int(go.argmax()), np.array(at[1:])
        near = np.abs(end - end[i]) <= 12
        t = int(end[i])
        new = {int(e) for e, g in zip(end, go) if g > limits_()["visible"]}      # a drawing in which nothing can be seen to move is not a new one
        all_ = [t] + [x for x in [*at, *late] if t < x < t + 16 and (x in new or x in late)] + [t + 16]
        out["largest"], out["still"] = float(go[i] / go[near].sum()), (t, max(b - a for a, b in zip(all_, all_[1:])))
        out["after"] = float(go[(end >= t + 4) & (end <= t + 16)].sum() / go[i])
        if os.environ.get("CHART_STEPS"):
            print("   steps:", " ".join(f"{e}:{g:.3f}" for e, g in zip(end, go)), f"| largest {out['largest']:.2f}, after it {out['after']:.2f} times as much, still {out['still'][1]}")
    return out


MEASURES = ("sex", "age", "height", "kg", "muscle", "weight", "build", "origin", "heads", "film_head", "film_hand", "drawn_from")


def _who(name, body):
    """The body of a cast file for the stage: one of the finished ones, or a person with own measures."""
    return {"who": name if set(body) & set(MEASURES) else body.get("who", "woman"), **{k: x for k, x in body.items() if k != "who" and k not in MEASURES}}


BUILDS = {"very slight": (-1.3, 18), "slight": (-1., 19.5), "thin": (-.9, 18.5), "slim": (-.6, 20.5), "normal": (0., None), "average": (0., None), "strong": (.7, 26), "broad": (1., 26),
          "stout": (.6, 32), "heavy": (.6, 32), "fat": (.6, 35), "very heavy": (.8, 37), "very broad": (1.4, 28)}      # width of the shoulders, and kg by height x height


def _measured(looks, home=None):
    """People with own measures: what is not said comes from the finished body that is named, else a grown-up of 30 of usual height."""
    import bodies
    out = {}
    for w, look in looks.items():
        b = look.get("body", {})
        if set(b) & set(MEASURES) or "by" in look:
            if b.get("who") and b["who"] not in bodies.TYPES:
                raise Wrong(f"cast/{w}.json: nobody is called {b['who']!r}. There are: {', '.join(bodies.TYPES)}")
            like = {k: v for k, v in bodies.TYPES.get(b.get("who"), {}).items() if k != "kg" or not {"height", "age", "sex"} & set(b)}
            e = {**like, **{k: b[k] for k in MEASURES if k in b}}
            e["sex"] = str(e.get("sex", "f"))[0].replace("w", "f")
            e.setdefault("age", 30)
            e.setdefault("height", 1.80 if e["sex"] == "m" else 1.68)
            if isinstance(e.get("build"), str):
                if e["build"].lower() not in BUILDS:
                    raise Wrong(f"cast/{w}.json: \"build\" is a number from -1.5 (very slight) to 1.5 (very broad), or one of {', '.join(BUILDS)}")
                e["build"], mass = BUILDS[e["build"].lower()]
                if mass and "kg" not in b:
                    tall = float(e["height"])
                    e["kg"] = mass * (tall / 100 if tall > 3 else tall) ** 2
            try:
                e = {k: float(x) if k in ("age", "height", "kg", "build", "drawn_from") else x for k, x in e.items()}
                e["height"] = e["height"] / 100 if e["height"] > 3 else e["height"]      # somebody wrote centimetres
                if "by" in look:                               # a file of the film draws this person, often with a large head: "height" is the height one sees
                    from night import by
                    if home:
                        by.film(home)
                    e = by.measures(look, e)
                bodies.person(w, e)
            except ValueError as x:
                raise Wrong(f"cast/{w}.json: {x}")
            out[w] = e
    return out


def _height(look):
    """In metres, standing."""
    import bodies
    b = look.get("body", {})
    return float({**bodies.TYPES.get(b.get("who", "woman"), {}), **b}.get("height") or 1.7)


def _points(p, here, o, head):
    q = lambda P: [round(float(x), 3) for x in (here(P)[:2] - o[:2]) / head]
    V, m = p.mesh(), p.b.marks
    return {"head": q((V[m["crown"]] + V[m["chin"]]) / 2), "chest": q(p.P["spine01"]), "hips": q(p.P["root"]), "left hand": q(p.P["wrist.L"]), "right hand": q(p.P["wrist.R"]),
            "left foot": q(p.P["toes.L"]), "right foot": q(p.P["toes.R"]), "left knee": q(p.P["lowerleg01.L"]), "right knee": q(p.P["lowerleg01.R"])}


def whole(file, take):
    """Written beside it and then renamed: whoever prints the film at this moment sees the old take or the new one, never half of one."""
    beside = file.with_name(f".{file.name}.{os.getpid()}")
    with gzip.open(beside, "wt", encoding="utf-8", compresslevel=6) as f:
        json.dump(take, f, separators=(",", ":"))
    os.replace(beside, file)


def _landings(m, last, np):
    """The pictures on which a foot of somebody who walks or runs comes to the ground: for the sound of the steps."""
    out = []
    for x in "LR":
        low = np.array([min(p.P["toes." + x][2] - p.b.J["toes." + x][2], p.P["foot." + x][2] - p.b.J["foot." + x][2]) for p in map(m.at, range(last + 1))])
        out += [t for t in range(1, last + 1) if low[t] < .015 <= low[t - 1] and low[max(0, t - 6):t].max() > .03]
    return sorted(out)


TOUCH = [f"{s} {k}" for k in ("shoulder", "upper arm", "forearm", "knee", "cheek") for s in ("left", "right")] + ["back"]


def _touch(p, here, o, head, eye, np):
    """Where somebody in another take can lay a hand: right and down in heads of 23 cm, and metres nearer to the camera than the body stands. The place lies a palm's thickness over the skin."""
    out, far = {}, lambda P: float(np.linalg.norm((np.asarray(P) - eye)[:2]))
    for k in TOUCH:
        q, n = p.touch(k)
        q = q + .025 * n
        out[k] = [*[round(float(x), 3) for x in (here(q)[:2] - o[:2]) / head], round(far(p.P["root"]) - far(q), 3)]
    return out


def _room(p, mid, eye, np):
    """Where the arms are in the room as the camera sees it, from the point of the ground on which the body stands: metres to the right, nearer to us, up. The film works out from it what an arm covers and what covers the arm."""
    away = (np.asarray(mid, float) - eye) * [1, 1, 0]
    away = away / max(1e-6, float(np.linalg.norm(away)))
    axes = np.array([[away[1], -away[0], 0.], -away, [0., 0., 1.]])
    return {f"{long} {name}": [round(float(v), 3) for v in axes @ (np.asarray(p.P[f"{bone}.{long[0].upper()}"], float) - mid)] for long in ("left", "right") for name, bone in (("shoulder", "upperarm01"), ("elbow", "lowerarm01"), ("hand", "wrist"))}


def _posture(p, np):
    """Where head, hands and feet are, seen from the hips: metres to the side, to the front, up. The same from every camera, so two shots can be compared."""
    P, up = p.P, np.array([0, 0, 1.])
    side = np.array(P["upperleg01.L"]) - P["upperleg01.R"]
    side = side * [1, 1, 0] / max(1e-6, float(np.linalg.norm(side * [1, 1, 0])))
    V, m = p.mesh(), p.b.marks
    spots = {"head": (V[m["crown"]] + V[m["chin"]]) / 2, "left hand": P["wrist.L"], "right hand": P["wrist.R"], "left foot": P["toes.L"], "right foot": P["toes.R"]}
    return {k: [round(float((v - P["root"]) @ a), 2) for a in (side, np.cross(up, side), up)] for k, v in spots.items()}


# ---------------------------------------------------------------- to look at
def _paint(take, k, box, i):
    """Drawing i of everybody in a take, on paper, k times as large."""
    import skia as sk
    sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
    from night import takes
    s = sk.Surface(max(2, round((box[2] - box[0]) * k)) // 2 * 2, max(2, round((box[3] - box[1]) * k)) // 2 * 2)
    c = s.getCanvas()
    c.clear(0xffe6e1d6)
    c.scale(k, k)
    c.translate(-box[0], -box[1])
    y = take["origin"][1]
    c.drawLine(box[0], y, box[2], y, sk.Paint(Color=0xffc9c2b2, StrokeWidth=1 / k))
    takes.furniture(c, take, False, k)
    for q in take["people"].values():
        takes.play_one(c, q, min(i, len(q["rows"]) - 1), k)
    takes.furniture(c, take, True, k)
    return s.makeImageSnapshot()


def _box(take, room=26):
    sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
    from night import takes
    x0, y0, x1, y1 = takes.box(take)
    return x0 - room, y0 - room, x1 + room, max(y1, take["origin"][1]) + room


def picture(take, file, tall=300):
    """All drawings side by side with their picture numbers."""
    import skia as sk
    rows, box = next(iter(take["people"].values()))["rows"], _box(take)
    k = min((640 if len(rows) == 1 else tall) / (box[3] - box[1]), 700 / (box[2] - box[0]))
    ims = [_paint(take, k, box, i) for i in range(len(rows))]
    w, h = ims[0].width(), ims[0].height()
    cols = max(1, min(len(rows), 2200 // w))
    s = sk.Surface(cols * w, -(-len(rows) // cols) * h)
    c = s.getCanvas()
    c.clear(0xffe6e1d6)
    from night.drawing import font
    for i, im in enumerate(ims):
        c.drawImage(im, i % cols * w, i // cols * h)
        c.drawString(str(rows[i]), i % cols * w + 6, i // cols * h + 17, font(15), sk.Paint(Color=0xff333333))
    s.makeImageSnapshot().save(str(file), sk.kJPEG, 88)


def large(take, file, pictures=None):
    """Whole person, head and both hands of some drawings, as large as one looks at a drawing on a desk."""
    import skia as sk
    from night import by
    from night.drawing import font
    first = next(iter(take["people"].values()))
    wanted = [i for i, t in enumerate(first["rows"]) if pictures is None or t in pictures]
    if not wanted:
        raise Wrong(f"no drawing lies on this picture. There are: {', '.join(map(str, first['rows']))}")
    wanted = wanted if pictures is not None or len(wanted) < 5 else [wanted[round(j * (len(wanted) - 1) / 3)] for j in range(4)]
    box, rows = _box(take), []
    k = min(720 / (box[3] - box[1]), 620 / (box[2] - box[0]))
    for i in wanted:
        for who, q in take["people"].items():
            d, h = q["drawings"][min(i, len(q["rows"]) - 1)], q["head"] * by.big(q)
            f = d["face"]["points"]
            x, y = ((a + b) / 2 for a, b in zip(f["crown"], f["chin"]))
            spots = [("head", x, y, .85 * h)] + [(side + " hand", d["grip"][side][0], d["grip"][side][1], .55 * h) for side in ("left", "right")]
            rows.append((f"{who}, picture {first['rows'][i]}", [_paint(take, k, box, i)] + [_paint(take, 360 / r, (a - r, b - r, a + r, b + r), i) for _, a, b, r in spots], ["", *(s[0] for s in spots)]))
    w = max(r[1][0].width() for r in rows)
    s = sk.Surface(w + 3 * 720, 730 * len(rows))
    c = s.getCanvas()
    c.clear(0xffe6e1d6)
    ink = sk.Paint(Color=0xff333333)
    for n, (name, ims, words) in enumerate(rows):
        for j, im in enumerate(ims):
            at = 0 if not j else w + (j - 1) * 720
            c.drawImage(im, at, 730 * n)
            c.drawString(words[j] or name, at + 10, 730 * n + 26, font(20), ink)
    s.makeImageSnapshot().save(str(file), sk.kJPEG, 88)


def clip(take, file, tall=420):
    """The take in true speed, twice, with the hold at its end."""
    import skia as sk
    rows, box = next(iter(take["people"].values()))["rows"], _box(take)
    from night import rubber, sound, takes
    k = min(tall / (box[3] - box[1]), 1280 / (box[2] - box[0]))
    first = _paint(take, k, box, 0)
    ims = [_paint(take, k, box, i).tobytes() for i in range(len(rows))]
    calm = {**take, "people": {w: {**q, "drawings": [rubber.calm(d) for d in q["drawings"]]} for w, q in take["people"].items()}}      # a smear lies on one picture only
    late = lambda f: any(rubber.later(q, f) for q in take["people"].values())
    after = {i: _paint(calm, k, box, i).tobytes() for i in {takes.number(rows, f) for f in range(rows[-1] + 1) if late(f)}}
    n = max(rows[-1] + 10, min(take["length"], rows[-1] + 24))
    pix = "bgra" if sk.kN32_ColorType == sk.kBGRA_8888_ColorType else "rgba"
    p = subprocess.Popen([sound.tool("ffmpeg"), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{first.width()}x{first.height()}", "-r", "24", "-i", "-", "-pix_fmt", "yuv420p", "-crf", "20", str(file)], stdin=subprocess.PIPE)
    for f in list(range(-8, n)) * 2:
        p.stdin.write((after if late(f) else ims)[takes.number(rows, f)])
    p.stdin.close()
    p.wait()


# ---------------------------------------------------------------- from the shell
def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    word, rest = a[0], [x for x in a[1:] if not x.startswith("--")]
    if word == "kinds":
        print("pose          one held drawing\nbend          a small movement out of a finished drawing: breathe, nod, lean in, shrug. In a second (scripts/bend.py)")
        for k, r in table().items():
            print(f"{k:<12} {r['pictures_min']:>3} to {r['pictures_max']:>3} pictures, {r['drawings_min']} to {r['drawings_max']} drawings, {r['leads']} leads: {r.get('keys', '')}")
        print("\nfinished movements, for every body (scripts/stage/movements):")
        for k, (m, a, z) in shelf().items():
            print(f"{k:<40} {z - a:>3} pictures" + (f": {m['what']}. {m['note']}" if k == m["name"] else ""))
        return 0
    if word == "new":
        if len(rest) < 3:
            raise Wrong("chart.py new KIND NAME WHO [FILM]")
        file = Path(rest[3] if len(rest) > 3 else ".") / "charts" / f"{rest[1]}.json"
        if file.exists():
            raise Wrong(f"{file} is there already")
        cast, height = file.parent.parent / "cast" / f"{rest[2]}.json", 1.7
        if cast.exists() and (rest[0] in shelf() or {"sit_down", "stand_up"} & set(rest[0].split("+"))):
            sys.path.append(str(HERE / "stage"))
            from night import by
            by.film(cast.parent.parent)
            look = json.loads(cast.read_text(encoding="utf-8"))
            height = _height(look) / (by.stands(look)[1] if "by" in look else 1)      # of the body: a drawn head stands higher
        c = new(rest[0], rest[2], height)
        import limited
        if limited.style(file.parent.parent):
            import limited_plan
            c = limited_plan.form(c)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text(c), encoding="utf-8")
        print(f"{file}\nNow fill in " + ("the pose" if is_pose(c) else "because and leaves. The drawings are finished" if {"curves", "walk", "run"} & set(c) else "because, leaves, every \"pose\" that is {} and every \"name\"") + ". Then: chart.py test FILE")
        return 0
    if word not in ("sheet", "make", "test", "take", "check", "large"):
        raise Wrong(f"{word}? There are: new, kinds, check, sheet, test, make, take, large")
    if not rest:
        raise Wrong(f"chart.py {word} FILE")
    if word == "sheet":
        print(sheet(load(rest[0])))
        return 0
    if word == "large":
        f = Path(rest[0]).resolve()
        t = f.parent.parent / "takes" / (f.stem + ".json.gz")
        if not t.exists():
            raise Wrong(f"{t} is missing. First chart.py make (or test) {rest[0]}")
        take = json.loads(gzip.decompress(t.read_bytes()))
        sys.path[:0] = [p for p in [str(HERE)] if p not in sys.path]
        from night import by, rubber
        by.film(f.parent.parent)
        large(rubber.on(take, f.parent.parent, f.stem), t.with_name(f.stem + "-large.jpg"), [int(x) for x in rest[1:]] or None)
        print(f"Look at {t.with_name(f.stem + '-large.jpg')}")
        import traced
        for line in traced.tell(take):
            print("  " + line)
        return 0
    if word in ("make", "test", "take"):
        def one(f):
            if load(f).get("kind") == "bend":
                import bend
                return bend.make(f)
            return make(f, word == "test", word == "take")
        return max(one(f) for f in rest)
    worst = 0
    for f in rest:
        c, t = load(f), Path(f).resolve().parent.parent / "takes" / (Path(f).stem + ".json.gz")
        if c.get("kind") == "bend":
            import bend
            bad = bend.check(c)
            print("\n  - ".join([f"{'LOOK' if bad else 'OK'} {Path(f).name}", *bad]))
            worst = max(worst, int(bool(bad)))
            continue
        walked(c, t.parent.parent)
        fresh = t.exists() and t.stat().st_mtime >= Path(f).stat().st_mtime
        old = json.loads(gzip.decompress(t.read_bytes())) if fresh else {}
        if t.exists() and not fresh:
            print(f"  ({Path(f).name} has changed since it was drawn: only the chart is judged. The movement itself: chart.py test {f})")
        import limited_plan
        style = limited_plan.of_take(t.parent.parent, t.name.split(".")[0])
        for q in [c] + list(c.get("and", ())):
            bad = check(q, {**old.get("points", {}).get(q.get("who"), {}), "air": old.get("air")}, style)
            see = [t for x in ([q] if "+" not in str(q.get("kind", "")) else strokes(q) if not bad else []) for t in limited_plan.chart(x, style)[1]] if style and q.get("drawings") and not bad else []
            print(f"{'LOOK' if bad else 'OK'} {Path(f).name}" + (f" ({q['who']})" if c.get("and") else ""))
            for b in bad:
                print("  -", b)
            for b in see:
                print("  look:", b)
            worst = max(worst, int(bool(bad)))
    return worst


if __name__ == "__main__":
    sys.modules["chart"] = sys.modules["__main__"]             # bend.py and spots.py import chart: they must get this one, or their "Wrong" is not ours and ends in a traceback
    sys.dont_write_bytecode = True
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:
        if type(e).__name__ != "Wrong":                        # the film machine has a Wrong of its own, and is loaded only when it is needed
            raise
        print(f"CANNOT RUN: {e}")
        sys.exit(2)
