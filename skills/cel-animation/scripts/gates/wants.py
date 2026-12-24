"""What does the voice want? Five answers, one of them stands in the storyboard: "wants" in the row of the line, one word of WANTS. A line that does not say what it wants cannot be asked about."""
import random

import _talk
import ears
from material import read, sha

WANTS = {"ask": "wants to know something", "plead": "begs for something", "order": "gives an order", "threaten": "threatens somebody", "comfort": "comforts somebody", "joke": "makes a joke", "refuse": "refuses", "warn": "warns of a danger", "boast": "is proud of itself",
         "hide": "hides something, avoids the subject", "accuse": "accuses somebody", "thank": "thanks somebody", "mourn": "is sad about a loss", "tell": "tells a fact calmly", "cheer": "is glad and lets everybody hear it"}
LIKE = [("order", "threaten", "warn", "accuse"), ("ask", "plead"), ("comfort", "thank", "tell"), ("joke", "cheer", "boast"), ("mourn", "plead", "hide"), ("refuse", "accuse", "order"), ("hide", "tell", "refuse")]      # nobody has to choose between these


def card(key, shot, file, want, seconds=1.):
    near = {x for g in LIKE if want in g for x in g} - {want}
    rest = [w for w in WANTS if w != want and w not in near]
    random.Random(sha(key, want)).shuffle(rest)
    return {"key": key, "shot": shot, "file": file, "seconds": seconds, "choices": {"want": [WANTS[want], *(WANTS[w] for w in rest[:4])]}, "right": {"want": 0}, "tell": {"want": f"In the story the voice {WANTS[want]}: ask for another take, with this in one sentence"}}


def cards(m, P, d):
    told = {(f.stem, q.get("file")): q.get("wants") for f, b in m.boards() for q in b.get("lines", ())}
    out = []
    for p in _talk.recorded(m, P):
        want = told.get((m.shot(p.shots[0])["scene"], p.about["row"].get("file")))
        if want in WANTS:
            out.append(card(p.key, p.shots[0], _talk.save(_talk.file(d, "wants", p.key), _talk.level(ears.load(p.about["file"]))), want, p.seconds))
    return out
