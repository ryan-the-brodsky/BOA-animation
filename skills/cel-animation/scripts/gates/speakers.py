"""Program gate: who speaks where nobody sees them, two lines at once, a line that is longer than its place."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from material import TELLER as TELLERS
from plans import scenes, told

OVER = 6                                                       # pictures: a quarter of a second. The pause of a quick answer is shorter than that, and nobody hears it as interrupting
SHARE = .5                                                     # so much of a line may lie over somebody else's picture, whatever the reason of the cut
TELLER = TELLERS | {"radio"}                                    # never in the picture
MOUTH = .065                                                   # a head lower than this part of the picture: fewer than 50 points of a picture 960 wide change between the shut and the widest mouth. An outside viewer called mouths of 8 to 44 points frozen, one of 60 did not disturb them
LISTEN = ("REACT", "LOOK", "SEE", "ACTION", "WHERE")           # cuts away from a speaker that have a reason of their own


def look(m, pieces):
    if not m.made:
        return foreign(m, pieces)
    out = {}
    for p, c in scenes(m, pieces):
        bad, end = [], c.shots[-1]["stop"]
        for k, q in enumerate(c.lines):
            who, a, z, text = q["who"], q["first"], q["stop"], f"\"{q['text'][:50]}\""
            i = c.at(a)
            if i is None or z > end:
                bad.append((3, f"{who} says {text} until picture {z}, but the scene ends on picture {end}."))
                continue
            over = [j for j, s in enumerate(c.shots) if s["first"] < z and s["stop"] > a]
            unseen = sum(min(z, c.shots[j]["stop"]) - max(a, c.shots[j]["first"]) for j in over if who not in c.seen(j)) / max(1, z - a)
            off = q.get("off") or who.lower() in TELLER
            before = any(who in c.seen(j) for j in range(over[0]))
            if not off and unseen > .99:
                if not before:
                    bad.append((2, f"{c.name(i)}: {who} says {text}, but is not in the picture and has not been seen in this scene. Whose voice is that? Show {who}, or write \"off\": \"through the door\" into the line."))
                elif c.shots[i]["reason"] not in LISTEN:
                    bad.append((2, f"{c.name(i)}: {who} says {text}, but is not in the picture, and the cut has no reason that turns us to the listener. Show {who}, or write \"off\" with the reason into the line."))
            elif not off and unseen > SHARE and len(over) > 1 and c.shots[over[-1]]["reason"] not in LISTEN:
                bad.append((1, f"{c.name(i)}: the line of {who}, {text}, is longer than the shot: {100 * unseen:.0f} % of it lies over a picture without {who}."))
            if not off and unseen < .5 and not q.get("over"):
                share = max((size(c, j, who) for j in over if who in c.seen(j)), default=1.)
                if share < MOUTH:
                    bad.append((2, f"{c.name(i)}: {who} says {text}, and the head is {100 * share:.1f} % of the picture high. Below {100 * MOUTH:.1f} nobody sees a mouth move, however wide it opens (the film machine opens it widest by itself). Go nearer, or let somebody else be in this picture and write \"off\" into the line."))
            for r in c.lines[k + 1:]:
                if r["first"] >= z - (0 if r["who"] == who else OVER):
                    continue
                if r["who"] == who:
                    bad.append((3, f"{c.name(i)}: {who} speaks two lines at the same time: {text} and \"{r['text'][:50]}\"."))
                elif who.lower() in TELLER or r["who"].lower() in TELLER:
                    bad.append((2, f"{c.name(i)}: {who} and {r['who']} speak at the same time: {text} and \"{r['text'][:50]}\". Let one wait for the other."))
                elif not r.get("over") and not q.get("over"):
                    bad.append((1 if c.b.get("kind") == "quarrel" else 2, f"{c.name(i)}: {who} and {r['who']} speak at the same time for {(min(z, r['stop']) - r['first']) / c.fps:.1f} s: {text} and \"{r['text'][:50]}\". "
                                "Is somebody interrupted? Then write \"over\": true into the second line."))
        out[p.key] = told(bad)
    return out


def size(c, i, who):
    """How high the head of somebody is in shot i, as a part of the picture, where the camera is nearest. 1: the storyboard does not say it"""
    u, z = c.setup(i), c.shots[i].get("to")
    near = u["camera"][2] / z[2] if isinstance(u.get("camera"), list) and isinstance(z, list) and len(z) > 2 and z[2] else 1.
    return u.get("heads", {}).get(who, 1.) * max(1., near)


def foreign(m, pieces):
    """Of a film without a storyboard: whoever speaks and is not named in shots.csv as seen. Only a remark: nobody knows what was planned, and a voice that begins before its face or runs on over the next picture is
    how films are cut. On a finished film of 344 shots it named 13 scenes, and all 13 were meant."""
    out = {}
    for p in pieces:
        bad = []
        for k in p.shots:
            s = m.shot(k)
            bad += [(1, f"shot {k}: {q['who']} says \"{q['says'][:50]}\", but is not in the picture.") for q in s["says"] if s["people"] and q["who"] not in s["people"] and q["who"].lower() not in TELLER]
        out[p.key] = told(bad)
    return out
