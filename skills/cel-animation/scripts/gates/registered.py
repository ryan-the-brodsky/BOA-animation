"""Program gates that read the register (register.py): what is declared has to be seen, stands in the ONE place where it stood, changes only for a reason, touches no face by chance, and says where its arms are. No picture is
searched for anything: the list comes from the storyboard, so nobody is left out because a program did not find them. None of them says how something has to look. The answer to each is one sentence of the author:
"because" in the row of a thing or an effect, an event in "alive" that names it, a change in "states", or "meant" in the shot. Counted on 1157 faults of a real film: every third one of its later versions was
something that had changed or gone between two shots without a cause.

A film with a machine of its own says in its register what that machine knows. What it does not say, nobody has asked, and that is not passed: the piece stays open, with the sentence that is missing. An empty list is an answer ("touches": []: somebody
has looked, and no edge touches this face), a field that is not there is none. Is there nothing to be asked in such a film? Switch the gate off with a reason, in line.json: then it stands in the report. (In one film the neck check had run on portraits
that had no neck by name. Nothing to ask had counted as passed, and the client had to find the necks.)"""
import re

import numpy as np

import register
from material import excused, newer, read

LITTLE = .15                                                   # less than this of something is to be seen: nobody sees it
SHOWN, HIGH = 24, .03                                          # what an event names has to be seen for a second, and so large (its longer side, against the height of the picture): the ticket that the story hung on stood there for five pictures
STEP, SHIFT = .45, .15                                         # metres: a person who shifts the weight, a cup that was laid down a little differently. More is somewhere else
CLOSE = .85                                                    # of the height of the picture: so much of it one person fills in a close picture
AWAY = 240                                                     # pictures without this person: after ten seconds somebody may have gone somewhere else, and that is only a question. Before that the audience still knows where they stood
NEAR = 36                                                      # pictures round a change in which its cause is named
SHOWS = re.compile(r"\b(read|reads|reading|shows?|showing|holds? up|held up|says|sign|title|headline)\b|[:\"“‘]", re.I)      # then one has to be able to read what is written there. A letter that is pulled out of a pocket is only a letter
WEATHER = {"rain", "snow", "leaves", "gust", "birds", "petals"}      # they need no cause
LETTERS = .022                                                 # of the height of the picture: smaller ones nobody reads on a telephone
CHEST = .45                                                    # heads: so far inside the trunk no arm begins
BARE = .25                                                     # of the way from shoulder to wrist without any paint: the sleeve is missing, whatever the drawing says about it
RATIO = .5, 2.                                                 # upper arm : forearm in a drawing. Outside of it a viewer stumbles (real arms: .9 to 1.3, foreshortened ones go further)


def _names(r):
    """A thing is named in a sentence by a word of its name: "cup 2", "red_umbrella"."""
    W = [w for w in re.split(r"[^a-z]+", str(r["id"]).lower()) if len(w) > 2]
    return re.compile(r"\b(" + "|".join(map(re.escape, W)) + r")(s|es)?\b", re.I) if W else re.compile(r"(?!)")


def _the(r):
    return r["id"] if r["kind"] == "person" else f"the {r['id']}"


def _board(M, scene):
    return next((b for f, b in M.boards() if f.stem == scene), {})


def _told(M, s, b, name, f):
    """Does anything say why this happens? An event, a line or a sound close to this picture of the shot that names it, or a change in the ledger."""
    at = s.get("begins at", 0) + f
    if any(name.search(str(a[1])) for a in s["alive"] if len(a) > 1 and abs(a[0] - f) <= NEAR):
        return True
    q = b.get("states") or {}
    if any(abs(c.get("at", -999) - at) <= NEAR and name.search(f"{c.get('who')} {c.get('what')} {c.get('from')} {c.get('to')}") for c in q.get("changes", ())) or any(name.search(str(m.get("what"))) for m in q.get("marks", ())):
        return True
    said = [q for q in b.get("lines", ()) if abs(q["first"] - at) <= NEAR and name.search(str(q.get("text")))] + [q for q in b.get("sounds", ()) if isinstance(q.get("at"), (int, float)) and abs(q["at"] - at) <= NEAR and name.search(f"{q.get('sound')} {q.get('how')}")]
    return bool(said)


def _something_changed(b, since, until):
    """Has the ledger changed what some thing "is" between these pictures of the scene? "great lamp" is "burning": then the room may be lit."""
    q, people = b.get("states") or {}, {x["who"] for u in b.get("setups", {}).values() for x in u.get("people", ())}
    return any(since <= c.get("at", -999) <= until and c.get("who") not in people for c in q.get("changes", ())) or any(m.get("because") for m in q.get("marks", ()))


def _meant(s, r, word):
    """"meant": {"unseen": "why"} for all, or {"unseen cup": "why"} for one of them"""
    m = s["row"].get("meant", {})
    return word in m or f"{word} {r['id']}" in m


def _out(found, key, shots):
    found = sorted(found, key=lambda q: -q[0])
    return {"weight": found[0][0], "say": " ".join(q[2] for q in found[:4]) + (f" And {len(found) - 4} more." if len(found) > 4 else ""), "shots": sorted({q[1] for q in found}) or shots, "numbers": {"places": len(found)}}


def _some(names, most=6):
    names = list(dict.fromkeys(map(str, names)))
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


def _open(M, P, out, unsaid):
    """unsaid(piece) -> what the register of a film with a machine of its own leaves out, or None. Then this gate had nothing to ask, and the piece stays open. The register of a film of this skill leaves nothing out."""
    for p in () if M.made else P:
        if lost := [n for n in p.shots if not (M.home / "register" / f"{n}.json").exists()]:
            why = f"nobody has said what is in shot {_some(lost)}: register/{lost[0]}.json is missing"
        else:
            why = unsaid(p)
        if why:
            out[p.key] = {**out.get(p.key, {}), "open": why}
    return out


def _without(M, field, words):
    """For a gate that reads one field of every person: who has none?"""
    return lambda p: (f"the register does not say {words} of {_some(L)} (\"{field}\": [] is an answer too)" if (L := [r["id"] for r in register.rows(M, p.key) if r["kind"] == "person" and r.get(field) is None]) else None)


# -------------------------------------------------------------------- is it to be seen?
def visible(M, P):
    out = {}
    for p in P:
        s, bad = M.shot(p.key), []
        R = register.rows(M, p.key)
        for r in R:
            if r["kind"] in ("place", "furniture") or str(r["by"]).startswith("places/") or _meant(s, r, "unseen"):
                continue
            q, held = {"by": {}, "cut": 0, "first": r["there"][0], "stop": r["there"][1], "large": 1, **r["seen"]}, bool(r.get("held"))
            if "share" not in q:                               # a film with a machine of its own that does not measure it
                continue
            if q["share"] < LITTLE and (r.get("row") or {}).get("kept"):      # it lies there because it lies there (lies.py), and this shot is not about it
                continue
            if q["share"] < LITTLE and not held:               # what a hand holds is measured by things_seen
                over = max(q["by"], key=q["by"].get, default=None)
                why = "it lies outside the picture" if q["cut"] > .6 else f"it lies under {over}" if over else "there is nothing of it in the picture"
                bad.append((2, p.key, f"Shot {p.key}: {_the(r)} stands in the storyboard, but {why}. Move it, move the camera, or take it out of the row. If nobody shall see it: \"meant\": {{\"unseen {r['id']}\": \"why\"}}."))
                continue
            for f, text in [a[:2] for a in s["alive"] if len(a) > 1]:
                if r["kind"] == "person" or not _names(r).search(str(text)):
                    continue
                if r.get("writing") and held and re.search(r"\breads?\b|\breading\b", str(text)) and not _meant(s, r, "turned"):
                    bad.append((1, p.key, f"Shot {p.key}, picture {f}: \"{text}\", but the writing of {_the(r)} is turned to us, and {r['held'][0]} sees the back of it. Turn it round (another state of its drawing), or show it large on its own."))
                if r.get("writing", 1) < LETTERS and SHOWS.search(str(text)) and not _meant(s, r, "small"):
                    bad.append((2, p.key, f"Shot {p.key}, picture {f}: \"{text}\", but the letters on {_the(r)} are {100 * r['writing']:.1f} % of the picture high, at least {100 * LETTERS:.1f}: nobody can read them. Go nearer, or write less and larger."))
                    break
                first, stop = q["first"] or 0, q["stop"]
                if stop - first < min(SHOWN, s["n"] - 1) or not first - NEAR <= f <= stop + NEAR:
                    bad.append((2, p.key, f"Shot {p.key}, picture {f}: \"{text}\", but {_the(r)} is to be seen {f'for {max(0, stop - first)} pictures only' if stop - first < SHOWN else f'from {first} to {stop}'}. Nobody takes in in less than {SHOWN} what a shot is about."))
                elif q["large"] < HIGH:
                    bad.append((2, p.key, f"Shot {p.key}, picture {f}: \"{text}\", but the longer side of {_the(r)} is {100 * q['large']:.1f} % of the height of the picture, at least {100 * HIGH:.0f}. Go nearer, or show it alone first."))
                else:
                    continue
                break                                          # one sentence for one thing in one shot
        twice = [r for r in R if r["kind"] == "person" and r["rows"] > 1 and r.get("twice")]
        bad += [(2, p.key, f"Shot {p.key}: {r['id']} is in the picture twice at the same time. A reflection, a dream or a twin says so: \"meant\": {{\"twice {r['id']}\": \"why\"}}.") for r in twice if not _meant(s, r, "twice")]
        if bad:
            out[p.key] = _out(bad, p.key, p.shots)
    return _open(M, P, out, lambda p: f"the register does not say how much one sees of {_some(L)} (\"seen\": {{\"share\"}})" if (L := [r["id"] for r in register.rows(M, p.key) if r["kind"] in ("person", "thing", "effect") and "share" not in (r.get("seen") or {})]) else None)


# -------------------------------------------------------------------- one place, however many paintings
def world(M, P):
    out = {}
    for p in P:
        b, bad, last, room = _board(M, p.key), [], {}, {}
        for name in p.shots:
            s, R = M.shot(name), register.rows(M, name)
            place = next((r["where"] for r in R if r["kind"] == "place"), {})
            old = room.get(s["room"])
            if old and place.get("hour") and old[1].get("hour") and place["hour"] != old[1]["hour"] and not _told(M, s, b, re.compile(r"\b(hour|light|lamp|sun|dawn|night|morning|evening|noon)\b", re.I), 0) and "hour" not in s["row"].get("meant", {}):
                bad.append((2, name, f"Shot {name} shows {s['room']} at the hour \"{place['hour']}\", shot {old[0]} at \"{old[1]['hour']}\". Paint it for the same hour (places.py paint), or say in \"states\" what has changed the light."))
            if place and not place.get("plan") and (M.home / "places" / f"{s['room']}.plan.json").exists():
                bad.append((1, name, f"Shot {name}: the painting {place['painting']} does not come from the floor plan of {s['room']}. No number can compare it with the other views: lay them side by side (board.py marks FILM {s['room']}) and look at doors, windows, lamps, furniture."))
            room[s["room"]] = name, place
            alone = [r for r in R if r["kind"] == "person"]    # a close picture of one person: there directors leave the neighbour out on purpose, so it is only a question
            alone = len(alone) == 1 and (alone[0].get("seen") or {}).get("large", 0) > CLOSE
            here, told = {(r["kind"], r["id"]) for r in R}, M.machine.place(place["painting"]).told if place.get("plan") and M.made else {}
            for (where, kind, who), (shot, r, end, since) in list(last.items()):      # somebody has stood there, seen from whatever side, and now one sees the spot without them
                if where != s["room"] or (kind, who) in here or not end or not end.get("at") or r.get("held") or who in s["row"].get("gone", ()) or _meant(s, r, "gone") or moved(b, r, since, s):
                    continue
                q, (x0, y0, x1, y1) = end["at"] if place.get("flat") else register.seen_at(told, end["at"], 1.4 if kind == "person" else .1), place.get("frame") or (0, 0, 0, 0)
                if q and x0 + .06 * (x1 - x0) < q[0] < x1 - .06 * (x1 - x0) and y0 < q[1] < y1 and not (_covered(R, place["frame"], q) if place.get("flat") else _hidden(R, told, q, end["at"])):
                    bad.append((1 if alone or kind == "person" and s.get("begins at", 0) - since >= AWAY else 2, name, f"{_the(r).capitalize()} stood there in shot {shot}. Shot {name} shows the spot, and it is empty. " + (f"Let a shoulder stand at the edge, or say why we do not see it: \"meant\": {{\"gone {who}\": \"we see her as he sees her\"}}." if alone else f"Put {'them' if kind == 'person' else 'it'} in, or say who went or took it: \"gone\": [\"{who}\"], and in \"states\" why.")))
                    last.pop((where, kind, who))
            for r in R:
                if r["kind"] not in ("person", "thing"):
                    continue
                k, w = (s["room"], r["kind"], r["id"]), r["where"]
                was = last.get(k)
                if r["kind"] == "thing" and was and was[1]["by"] != r["by"]:
                    bad.append((2, name, f"{_the(r).capitalize()} is drawn by {was[1]['by']}.py in shot {was[0]} and by {r['by']}.py in shot {name}. One thing is one drawing: another state of it is a word in \"state\"."))
                begin, end = r.get("spots") or [w, w]
                if was and begin and was[2] and not r.get("held") and not was[1].get("held") and not _meant(s, r, "elsewhere") and r["id"] not in s["row"].get("gone", ()):
                    far = float(np.hypot(*np.subtract(begin["at"], was[2]["at"]))) if begin.get("at") and was[2].get("at") else None
                    says_why = r["kind"] == "thing" and str((r.get("row") or {}).get("because", "")).strip()
                    if far is not None and far > (STEP if r["kind"] == "person" else SHIFT) and not says_why and not moved(b, r, was[3], s):
                        gone = s.get("begins at", 0) - was[3]
                        sure = r["kind"] == "thing" or gone < AWAY
                        bad.append((2 if sure else 1, name, f"{_the(r).capitalize()} stands {far:.1f} m away from where shot {was[0]} left {'them' if r['kind'] == 'person' else 'it'} (on the floor plan {was[2]['at']}, now {begin['at']})"
                                    + (", and nobody has moved it. " if r["kind"] == "thing" else ", and nobody has seen them go. ") + "Put it back (a thing: its spot once in \"lies\", scripts/lies.py), show the way, or say who moved it: \"because\" in the row of the thing, or a change in \"states\"."))
                last[k] = name, r, end, s.get("begins at", 0) + s["n"]
        if bad:
            out[p.key] = _out(bad, p.key, p.shots)
    return _open(M, P, out, lambda p: _nowhere(M, p))


def _nowhere(M, p):
    """Who is in several shots of one place, and nobody has said where they stand there?"""
    seen = {}
    for name in p.shots:
        for r in register.rows(M, name):
            if r["kind"] in ("person", "thing") and not r.get("held") and M.shot(name)["room"]:
                seen.setdefault((M.shot(name)["room"], r["id"]), []).append(bool(r["where"].get("at")))
    lost = [f"{who} in {room}" for (room, who), L in seen.items() if len(L) > 1 and not any(L)]
    return f"nobody has said where they stand: {_some(lost, 4)} (\"where\": {{\"at\": metres in the one place}}). So nothing was compared between these shots" if lost else None


def _hidden(R, told, q, at):
    """Does somebody who is nearer stand before this spot of the picture?"""
    for r in R:
        w, b = r["where"], (r.get("seen") or {}).get("box")
        if r["kind"] == "person" and b and w.get("at") and w.get("frame"):
            c = told["made"]["camera"]["at"][:2]
            x = [w["frame"][0] + v / 1920 * (w["frame"][2] - w["frame"][0]) for v in (b[0], b[2])]
            if x[0] < q[0] < x[1] and np.hypot(*np.subtract(w["at"], c)) < np.hypot(*np.subtract(at, c)):
                return True
    return False


def _covered(R, frame, q):
    """The same in a film without floor plans, where nobody knows who is nearer: does anybody or anything at all lie over this spot?"""
    x, y = 1920 * (q[0] - frame[0]) / (frame[2] - frame[0]), 1080 * (q[1] - frame[1]) / (frame[3] - frame[1])
    return any(b[0] < x < b[2] and b[1] < y < b[3] for r in R if r["kind"] in ("person", "thing") for b in [(r.get("seen") or {}).get("box")] if b)


def moved(b, r, since, s):
    """Does the ledger say that this one went or was moved between these pictures of the scene?"""
    return any(since - 48 <= c.get("at", -999) <= s.get("begins at", 0) + 24 and c.get("who") == r["id"] and str(c.get("what")).lower() in ("place", "at", "where", "stands", "posture", "is") for c in (b.get("states") or {}).get("changes", ()))


# -------------------------------------------------------------------- nothing happens by itself
def itself(M, P):
    out = {}
    for p in P:
        b, bad, seen, state = _board(M, p.key), [], {}, {}
        held = {str(v.get(h)) for v in ((b.get("states") or {}).get("start") or {}).values() if isinstance(v, dict) for h in ("left hand", "right hand")} | {str(c.get("to")) for c in (b.get("states") or {}).get("changes", ())}
        for name in p.shots:
            s, R = M.shot(name), register.rows(M, name)
            words = {k: v for k, v in s["row"].get("state", {}).items() if k not in ("wind", "still", "alive")}
            before, since = state.get(s["room"], (None, 0))
            for k in sorted(set(words) | set(before or {})) if before is not None else ():
                if words.get(k) != before.get(k) and not _something_changed(b, since, s.get("begins at", 0) + NEAR) and not _told(M, s, b, re.compile(rf"\b{re.escape(str(k))}", re.I), 0) and k not in s["row"].get("meant", {}):
                    bad.append((2, name, f"Shot {name}: {k} of {s['room']} is \"{words.get(k, 'as usual')}\" now and was \"{before.get(k, 'as usual')}\", and nothing says who or what did that. In \"states\", \"changes\": {{\"at\": ..., \"who\": \"{k}\", \"what\": \"is\", \"from\": ..., \"to\": ..., \"because\": ...}}, and let one see it."))
            state[s["room"]] = words, s.get("begins at", 0)
            here = {r["id"] for r in R if r["kind"] == "person"}
            for r in R:
                row, name_ = r["row"], _names(r)
                if r["kind"] == "effect" and r["id"] not in WEATHER and not str(r["by"]).startswith("places/") and not str(row.get("because", "")).strip() and not (row.get("from", 0) < 0 and r["id"] in seen.get("_effects", ())) \
                        and not any(_told(M, s, b, n_, r["there"][0]) for n_ in [name_, *([_names({"id": row["at"]})] if isinstance(row.get("at"), str) else [])]) and not _meant(s, r, "itself"):
                    bad.append((2, name, f"Shot {name}, picture {r['there'][0]}: {r['id']}, and nothing says where it comes from. One sentence in its row, \"because\": \"...\", or an event in \"alive\" that names it. Does anybody react, does it leave something behind?"))
                if r["kind"] != "thing" or str(row.get("because", "")).strip() or _meant(s, r, "itself"):
                    seen.setdefault(r["id"], name) if r["kind"] == "thing" else None
                    continue
                if r.get("held"):
                    first = seen.get(r["id"])
                    if first is None and seen.get("_people", set()) & set(r["held"]) and r["id"] not in held and not _told(M, s, b, name_, r["there"][0]):
                        bad.append((2, name, f"Shot {name}: {_the(r)} is {'on the head' if r.get('worn') else 'in the hand'} of {r['held'][0]}, whom we have seen before without it. Where does it come from? An event in \"alive\" (\"she takes a {r['id']} out of her pocket\"), or the hand in \"states\"."))
                else:
                    for f in sorted({int(q[0]) for q in [*row.get("path", ())[:1], *row.get("changes", ())]} | ({int(row["from"])} if row.get("from", 0) > 0 and not row.get("_on") else set())):
                        if not _told(M, s, b, name_, f):
                            bad.append((2, name, f"Shot {name}, picture {f}: {_the(r)} {'moves' if row.get('path') else 'changes' if row.get('changes') else 'appears'}, and nobody touches it. Who or what does that? \"because\" in its row, or an event in \"alive\" that names it."))
                            break
                seen.setdefault(r["id"], name)
            seen["_people"], seen["_effects"] = seen.get("_people", set()) | here, {r["id"] for r in R if r["kind"] == "effect"}
        if bad:
            out[p.key] = _out(bad, p.key, p.shots)
    named = M.made or any(r["kind"] in ("thing", "effect") for s in M.shots() for r in register.rows(M, s["shot"]))      # no thing and no effect in a whole film: nobody has written them down
    return _open(M, P, out, lambda p: None if named else "the register names no thing and no effect in the whole film, so nobody asks why one of them comes, moves or changes")


# -------------------------------------------------------------------- touched by chance
def chance(M, P):
    out = {}
    for p in P:
        s, bad = M.shot(p.key), []
        for r in register.rows(M, p.key):
            for q in r.get("touches", ()):
                if not _meant(s, r, "touches") and not _meant(s, {"id": q["what"]}, "touches"):
                    bad.append((q["weight"], p.key, f"Shot {p.key}, picture {q['at']}: the edge of {q['what']} lies just on the face of {r['id']} ({100 * q['share']:.1f} % of it): neither beside it nor before it. Move one of them by half a head, or let it clearly cover."))
        if bad:
            out[p.key] = _out(bad, p.key, p.shots)
    return _open(M, P, out, _without(M, "touches", "whether an edge touches the face"))


def patches(M, P):
    """Light, shade and veils that lie on somebody like a piece of foil. On a body a shadow bends, and light has a soft edge or follows a fold."""
    out = {}
    for p in P:
        s, bad = M.shot(p.key), []
        for r in register.rows(M, p.key):
            for q in r.get("patches", ()):
                if not _meant(s, {"id": q["what"]}, "patch"):
                    bad.append((2, p.key, f"Shot {p.key}, picture {q['at']}: {q['what']} lies see-through on {r['id']} and ends there in a hard edge, {q['long']} heads long. Lay it behind the people, give it a soft edge, or let the drawing of {r['id']} have this light (\"light\" in the row)."))
        if bad:
            out[p.key] = _out(bad, p.key, p.shots)
    return _open(M, P, out, _without(M, "patches", "whether something see-through with a hard edge lies on the body"))


# -------------------------------------------------------------------- where are the arms?
def limbs(M, P):
    """Of whoever is drawn by code of the film. The people of the stage have bones, there it is known. In the register of a film with a machine of its own a point that lies outside the picture may be called "outside", one behind something "covered": None says that nobody knows it."""
    out = {}
    for p in P:
        who, bad, lost = p.about["who"], [], []
        for name in p.shots:
            r = next((r for r in register.rows(M, name) if r["kind"] == "person" and r["id"] == who), None)
            if r is None or M.made and not str(r["by"]).startswith("people/") or r.get("take") or excused(M, M.shot(name), r["id"], "arms"):
                continue
            arms = {n: a for n, a in (r["parts"] or {}).items() if not n.endswith(" hand")}      # the hands are asked by handform.py
            if r["parts"] is None or not arms and len(r["parts"]):
                lost.append((name, r))
                continue
            if any(q[0] > 1 for q in bad):                     # one drawing is repaired first, the others of this person are often the same
                continue
            for n in r.get("undrawn", ()):
                bad.append((2, name, f"{r['by']} says where the {n} arm of {who} is, and draws nothing under it. The lines that draw the arm stand indented under `with c.arm(\"{n}\", ...):`. Else they belong to the trunk, and nobody can tell them apart."))
            for n, much in (r.get("bare") or {}).items():
                if much >= BARE and n.removesuffix(" arm") not in r.get("undrawn", ()):
                    bad.append((2 if newer(M, "2026-12-28") else 1, name, f"The {n} of {who}: the drawing says where it is, but on {100 * much:.0f} % of the way from the shoulder to the wrist nothing is painted: the sleeve is missing and the hand floats. Look at the finished picture, large."))
            for n, a in arms.items():
                if not a or not n.startswith(("left", "right")):
                    continue
                if none := [x for x in ("begins", "bends", "ends") if a.get(x) is None]:
                    bad.append((2, name, f"The {n} of {who}: nobody knows where it {' and '.join(none)}, so no check can follow it. A point outside the picture is \"outside\", one behind something \"covered\"."))
                    continue
                q = (r.get("trunk") or {}).get(n)
                if q is not None and q > CHEST:
                    bad.append((2, name, f"The {n} of {who} begins {q:.1f} heads inside the trunk: it grows out of the chest. Let it begin at the edge, where the shoulder is, and let the line of the collar run into it."))
                if any(isinstance(a[x], str) for x in ("begins", "bends", "ends")):
                    continue
                up, low = (float(np.hypot(*np.subtract(a[x], a[y]))) for x, y in (("bends", "begins"), ("ends", "bends")))
                if min(up, low) < 1 or not RATIO[0] < up / low < RATIO[1]:
                    bad.append((1, name, f"The {n} of {who}: the upper arm is {up / max(low, 1):.1f} times as long as the forearm. Does it point at us? Then one has to see why."))
        if lost:                                               # all shots at once: one after the other would be a round for each of them
            r = lost[0][1]
            say = (f"Nobody knows where the arms of {who} are, so no check can look at them" + (f" (shots {_some([n for n, _ in lost], 12)})" if len(lost) > 1 else "") + ". " + (f"In {r['by']}: " if M.made else "The register can say it (\"parts\"); in the drawing kit it is ")
                   + "with c.arm(\"left\", (x, y) of the shoulder, the elbow, the wrist): and then draw the arm, however you like. An arm that one does not see: c.arm(\"left\"). More than two get names: c.arm(\"third\", ...).")
            shots, places = sorted({n for n, _ in lost} | {q[1] for q in bad}), {"places": len(lost) + len(bad)}
            if M.made:
                out[p.key] = {"weight": 2, "say": " ".join([say, *(q[2] for q in bad[:2])]), "shots": shots, "numbers": places}
            else:                                              # nobody can draw that better: whoever writes the register has to say it. It stays open, and no drawer gets a page for it
                out[p.key] = {**(_out(bad, p.key, p.shots) if bad else {"weight": 0, "say": ""}), "open": say, "shots": shots, "numbers": places}
        elif bad:
            out[p.key] = _out(bad, p.key, p.shots)
    return out


def unfound(M, P):
    """Questions about people (arms, hands, necks, faces) cut their pictures out of joints.json. Whoever the register names and that file does not know is shown to nobody, and the shot passes without them."""
    out, known = {}, {}
    if M.made:
        return out
    for k, v in M.joints().items():
        known.setdefault(k.rpartition("_")[0], set()).update(w.partition("+")[0] for w, q in v.items() if q.get("box"))
    for p in P:
        lost = [r for r in register.rows(M, p.key) if r["kind"] == "person" and str(r["id"]).partition("+")[0] not in known.get(p.key, ()) and (r.get("seen") or {}).get("share", 1) >= LITTLE]
        if lost:
            arms = [r for r in lost if r["parts"] is None or any(r["parts"].values())]      # with arms that one sees nobody has passed here; a shadow, or a back far away, is a question
            out[p.key] = {"weight": 0 if arms else 1, "shots": p.shots, "numbers": {"people": len(lost)}, "open" if arms else "say": f"Shot {p.key}: {_some([r['id'] for r in lost])} {'is' if len(lost) == 1 else 'are'} in the picture, and no question about arms, hands, necks and faces can find them: "
                          "joints.json does not say where they are (\"box\", \"hair_top\", \"chin\", and the joints that are known). Nobody has looked at them."}
    return out
