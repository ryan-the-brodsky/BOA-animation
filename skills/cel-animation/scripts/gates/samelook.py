"""Was every take drawn with the look that the person has now? Somebody changed the hair, the build or the shirt in cast/WHO.json and drew only some takes again: then two people with one name are in the film."""
import onedrawing as D
from material import read

# No limit here: the look of a take is a copy of the file it was drawn from, so it is the same or it is not.
WORDS = {"body": "body and build", "hair": "hair", "face": "face", "skin": "skin", "eyes": "eyes", "top": "top", "bottom": "trousers or skirt", "shoes": "shoes", "coat": "coat", "beard": "beard", "glasses": "glasses", "hat": "hat"}


def look(M, pieces):
    out = {}
    for p in pieces:
        t = D.opened(p.about["file"])
        if t.get("rough"):                                     # a grey figure has no face yet
            continue
        bad = {}
        for who, q in t["people"].items():
            now = read(M.home / "cast" / f"{who}.json")
            if now is not None:
                bad[who] = [k for k in {**now, **q["look"]} if k != "note" and now.get(k) != q["look"].get(k)]
        say = [f"{who} was drawn in the take {p.key} with another look than cast/{who}.json has now: {', '.join(WORDS.get(k, k) for k in sorted(v))}. In the other shots it is another person. Draw the take again: chart.py make" for who, v in bad.items() if v]
        out[p.key] = {"weight": 2 if say else 0, "say": "; ".join(say), "numbers": {w: v for w, v in bad.items() if v}}
    return out
