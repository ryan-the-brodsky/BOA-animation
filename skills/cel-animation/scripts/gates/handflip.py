"""The hands of people whom a file of the film draws: a palm that turns over for two pictures, a hand or an elbow that leaps for one drawing, a wrist that folds. In the film one sees it, on the strip nobody does.
toon/handcheck.py asks it, here it asks by itself after every take. People in the ink of the stage have no bones in their takes: for them body and natural ask before anything is drawn."""
import onedrawing as D
from toon import handcheck


def look(M, pieces):
    out = {}
    for p in pieces:
        t = D.opened(p.about["file"])
        if t.get("rough") or not any(handcheck.bones(q) for q in t["people"].values()):
            continue
        Q = sorted(handcheck.check(str(M.home), p.key, t), key=lambda q: (q[3], q[0]))
        say = [f"picture{'s' * (last > first)} {first}{f' to {last}' if last > first else ''} of the take {p.key}, {who}{', ' + handcheck.SIDE[side] if side else ''}: {text}{hint}" for _, who, side, first, last, _, text, hint in Q]
        out[p.key] = {"weight": 1 if say else 0, "say": "; ".join(say[:4]) + (f"; and {len(say) - 4} more: toon/handcheck.py FILM {p.key}" if len(say) > 4 else ""), "numbers": {"findings": len(say)}}
    return out
