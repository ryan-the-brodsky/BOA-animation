"""Program gate, before anything is drawn: the storyboard says "he beams", and nobody has set a face. A chart moves the body, the face stands in the storyboard: "changes" in the row of the person (systems/6)."""
import re

WORDS = {"a smile": r"smil|beam|grin|laugh|chuckl|delight|glad|happy|pleased|proud", "worry or sadness": r"worr|afraid|scared|anxious|sad\b|cries|crying|tears|ashamed|sorry", "anger": r"frown|angry|furious|scowl|glares?",
         "wide eyes": r"eyes? wide|wide eyes|wide.eyed|startl|surpris|astonish|amazed|stares?\b", "an open mouth": r"mouth open|open mouth|open.mouthed|gasps?|jaw drops", "a blink": r"\bblinks?\b"}
DOES = {"a smile": lambda c: c.get("smile", 0) > 0 or re.search("smile|laugh|grin", str(c.get("mouth", ""))), "worry or sadness": lambda c: c.get("smile", 0) < 0 or {"brow", "mouth"} & set(c), "anger": lambda c: {"brow", "lids", "mouth"} & set(c),
        "wide eyes": lambda c: c.get("lids", 0) < 0 or "brow" in c, "an open mouth": lambda c: "mouth" in c or c.get("brow") in ("surprised", "up"), "a blink": lambda c: c.get("lids", 0) > .8}      # which change of a face shows it
NEAR = (12, 24)                                                # pictures before and after the event in which the face may change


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
        if lack:
            out[p.key] = {"weight": 2, "say": "; ".join(lack) + ". Write it into the row of the person: \"changes\": [[PICTURE OF THE SHOT, {\"smile\": 0.7, \"brow\": \"up\"}]], a blink as \"blinks\": [PICTURE]. The words of a face: systems/6-acting-and-voice.md",
                          "shots": [x for x in p.shots if any(f"shot {x}," in t for t in lack)]}
    return out
