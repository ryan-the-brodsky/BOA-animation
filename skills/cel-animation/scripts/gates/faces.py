"""Program gate, before anything is drawn. 1. The storyboard says "he beams", and nobody has set a face. 2. Somebody is seen large, and the face is blank: no mood at the start, no change while things
happen. In a scene of 33 seconds both people looked neutral for the first 24, and no reader named it. A chart moves the body, the face stands in the storyboard: "face" and "changes" in the row of the person (systems/6)."""
import re

WORDS = {"a smile": r"smil|beam|grin|laugh|chuckl|delight|glad|happy|pleased|proud", "worry or sadness": r"worr|afraid|scared|anxious|sad\b|cries|crying|tears|ashamed|sorry", "anger": r"frown|angry|furious|scowl|glares?",
         "wide eyes": r"eyes? wide|wide eyes|wide.eyed|startl|surpris|astonish|amazed|stares?\b", "an open mouth": r"mouth open|open mouth|open.mouthed|gasps?|jaw drops", "a blink": r"\bblinks?\b"}
DOES = {"a smile": lambda c: c.get("smile", 0) > 0 or re.search("smile|laugh|grin", str(c.get("mouth", ""))), "worry or sadness": lambda c: c.get("smile", 0) < 0 or {"brow", "mouth"} & set(c), "anger": lambda c: {"brow", "lids", "mouth"} & set(c),
        "wide eyes": lambda c: c.get("lids", 0) < 0 or "brow" in c, "an open mouth": lambda c: "mouth" in c or c.get("brow") in ("surprised", "up"), "a blink": lambda c: c.get("lids", 0) > .8}      # which change of a face shows it
NEAR = (12, 24)                                                # pictures before and after the event in which the face may change
LARGE = .15                                                    # a head this high, as a share of the picture, has a face that one reads
BLANK = 96, 72                                                 # so many pictures in a row without any mood: a fault, something to look at


def cameras(row):
    """The camera of a shot, or its stations if it moves: {"on": .., "head": ..} or [x, y, width] in the points of the place."""
    c = row.get("camera")
    if isinstance(c, dict) or isinstance(c, (list, tuple)) and c and isinstance(c[0], (int, float)):
        return [c]
    return [x for e in c or () for x in (e if isinstance(e, (list, tuple)) else [e]) if isinstance(x, (dict, list, tuple))]


def height(m, row):
    """How high a head is in this shot, as a share of the picture, where the camera is nearest."""
    f = m.home / "places" / f"{row.get('place')}.py"
    tall = re.search(r"^SIZE, HEAD, EYE = \(.*?\), ([\d.]+)|^HEAD = ([\d.]+)", f.read_text(encoding="utf-8"), re.M) if f.exists() else None
    tall = float(next(g for g in tall.groups() if g)) if tall else 230.
    return max([float(c["head"]) for c in cameras(row) if isinstance(c, dict) and isinstance(c.get("head"), (int, float))]
               + [tall / (c[2] * 9 / 16) for c in cameras(row) if not isinstance(c, dict) and len(c) > 2 and c[2]], default=0.)


def blank(m, s):
    """(who, pictures without a mood) for everybody who is seen large in this shot and whom it is about."""
    row, out = s["row"], {}
    if height(m, row) < LARGE:
        return []
    on = {w for c in cameras(row) if isinstance(c, dict) for w in (c["on"] if isinstance(c.get("on"), list) else [c["on"]] if c.get("on") else [])}
    for q in row.get("people", ()):
        if on and q.get("who") not in on:
            continue
        a, z = int(q.get("enters") or 0), int(q.get("leaves") or row.get("frames") or 0)
        first = min([c[0] for c in q.get("changes") or [] if isinstance(c, (list, tuple)) and len(c) > 1 and isinstance(c[0], (int, float)) and isinstance(c[1], dict) and set(c[1]) - {"look", "listen", "turn", "nod"}], default=z)
        out[q["who"]] = out.get(q["who"], 0) + (0 if q.get("face") else max(0, min(first, z) - a))
    return [(w, n) for w, n in out.items() if n >= BLANK[1]]


def look(m, pieces):
    out = {}
    for p in pieces:
        lack = []
        for s in (m.shot(x) for x in p.shots):
            rows, people = s["row"].get("people", ()), s["people"]
            for e in s["alive"]:
                if not isinstance(e, (list, tuple)) or len(e) < 2:
                    continue
                a, text = int(e[0]), str(e[1])
                named = [w for w in people if re.search(rf"\b{re.escape(w)}\b", text, re.I)] or (people if len(people) == 1 else [])
                for kind in (k for k, r in WORDS.items() if re.search(r, text, re.I)):
                    for who in named[:1]:                      # "Marta sees it and smiles": the first one named is the one who does it
                        mine = [q for q in rows if q.get("who") == who]
                        faces = [c for q in mine for c in (q.get("changes") or []) if isinstance(c, (list, tuple)) and len(c) > 1 and isinstance(c[1], dict) and DOES[kind](c[1])]
                        blinks = [b for q in mine for b in (q["blinks"] if isinstance(q.get("blinks"), list) else [])]
                        if any(not isinstance(c[0], (int, float)) or a - NEAR[0] <= c[0] <= a + NEAR[1] for c in faces) or kind == "a blink" and any(abs(b - a) <= NEAR[0] for b in blinks):
                            continue
                        lack.append(f"shot {s['shot']}, picture {a}: \"{text}\" needs {kind}, and {who}'s face does not change there")
        empty = [(s["shot"], w, n) for s in (m.shot(x) for x in p.shots) for w, n in blank(m, s)]
        if empty and not lack:
            out[p.key] = {"weight": 2 if any(n >= BLANK[0] for *_, n in empty) else 1, "say": "; ".join(f"shot {x}: {w} is seen large, and for {n / 24:.1f} seconds the face is blank" for x, w, n in empty)
                          + ". Say what this person feels when the shot begins, \"face\": {\"brow\": \"worried\"}, and what changes in the face when something happens, a little before the body does it: \"changes\": [[30, {\"lids\": 0.3}], "
                            "[96, {\"smile\": 0.8, \"squint\": 0.4}]]. The words of a face: Night.md, \"A face\"", "shots": sorted({x for x, *_ in empty})}
        if lack:
            out[p.key] = {"weight": 2, "say": "; ".join(lack) + ". Write it into the row of the person: \"changes\": [[PICTURE OF THE SHOT, {\"smile\": 0.7, \"brow\": \"up\"}]], a blink as \"blinks\": [PICTURE]. The words of a face: systems/6-acting-and-voice.md",
                          "shots": [x for x in p.shots if any(f"shot {x}," in t for t in lack)]}
    return out
