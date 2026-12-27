"""Cards for the question "shelf": the middle of a shot, large. Whoever sits behind a table shows a free chest; else the client sees a child on a kitchen chair. Works for any film. Page: systems/5-place-and-light.md"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exam_scenes
import pictures as Q


FREE, EDGE = 1.15, 34                                           # heads of body below the chin; points above the lower edge of the picture at which a body ends when something in the picture cuts it


def doubtful(M, shot, f):
    """Is there somebody in the picture whom a thing cuts off high on the chest? Where everybody is, who.py has read, or the film machine knows. Nobody known: everybody is asked."""
    J = M.people(shot, f)
    if not J:
        return M.made is False and not any(k.rpartition("_")[0] == shot for k in M.joints())
    for q in J.values():
        j, b = q["joints"], q.get("box")
        if not (b and j.get("chin") and j.get("hair_top")) or j.get("whole") or b[3] > 1080 - EDGE:
            continue
        head = j["chin"][1] - j["hair_top"][1]
        if head > 40 and (b[3] - j["chin"][1]) / head < FREE:
            return True
    return False


def cards(M, pieces, folder):
    shots = [(p, M.shot(p.key)) for p in pieces if doubtful(M, p.key, M.shot(p.key)["n"] // 2)]
    P = M.pictures([(s["shot"], s["n"] // 2) for _, s in shots], 1000)
    return [dict(key=p.key, piece=p.key, shot=p.key, seconds=p.seconds, file=Q.save(Path(folder) / f"shelf-{p.key}.jpg", P[s["shot"], s["n"] // 2])) for p, s in shots if (s["shot"], s["n"] // 2) in P]


def planted(folder):
    """The people of the kit behind desks, rails, a sofa and the door of a car, and two people of the example film with a board before them."""
    out = [({"key": n, "file": Q.save(Path(folder) / f"shelf-{i}.jpg", P[0])}, truth) for i, (n, truth, P, _) in enumerate(exam_scenes.scene("shelf"))]
    s = Q.Stage()
    G = s.get([("101", 60), ("104", 150)])
    for n, shot, f, who, free in (("ben behind a board", "101", 60, "ben", 1.5), ("ann behind a board", "104", 150, "ann", 1.4), ("ben low behind a board", "101", 60, "ben", .3), ("ann low behind a board", "104", 150, "ann", .35)):
        j = s.m.people(shot, f)[who]["joints"]
        head = j["chin"][1] - j["hair_top"][1]
        x, y = j["chin"][0], j["chin"][1] + free * head        # the board, and what is seen of the picture: seven heads wide
        out.append(({"key": n, "file": Q.save(Path(folder) / f"shelf-{len(out)}.jpg", Q.fit(Q.near(board(G[shot, f], y), x / 1920, (y - .9 * head) / 1920, 7 * head / 1920), 1000))}, {"free": [3]} if free < 1 else {}))
    s.close()
    return out


def board(p, y):
    """A bar of wood across the whole picture, from this height down."""
    p, y = p.copy(), int(y)
    p[y:] = (58, 84, 122)
    p[y:y + 14] = (74, 106, 150)
    p[y - 2:y + 1] = p[y + 14:y + 16] = (28, 24, 34)
    return p
