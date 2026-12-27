"""Cards for the question "space": all people of a shot with letters. Do they stand on one floor, and has everybody the right size for the place where they stand?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cv2
import pictures as Q

SMALL = .10                                                    # height of a person as a part of the picture: smaller ones are a crowd far away


def letters(p, heads):
    """A letter over the head of everybody, from left to right. heads: the top of the hair."""
    p, k = p.copy(), p.shape[1] / 1920
    for i, b in enumerate(sorted(heads)):
        x, y = int(min(max(4, b[0] * k - 12), p.shape[1] - 34)), int(max(30, min(p.shape[0] - 8, b[1] * k - 8)))
        cv2.rectangle(p, (x - 2, y - 26), (x + 26, y + 4), (255, 255, 255), -1)
        cv2.rectangle(p, (x - 2, y - 26), (x + 26, y + 4), (30, 30, 235), 2)
        cv2.putText(p, chr(65 + i), (x + 3, y), 0, .85, (20, 20, 20), 2, cv2.LINE_AA)
    return p


def cards(m, pieces, d):
    out = []
    for p in pieces:
        s = m.shot(p.shots[0])
        f = s["n"] // 2                                        # of somebody one may see a hand only: nobody can tell by that how tall they are
        B = [top for q in m.people(s["shot"], f).values() if (top := q["joints"].get("hair_top")) and q.get("box") and min(q["box"][3], 1080) - max(q["box"][1], 0) > SMALL * 1080]
        if len(B) > 1:
            out.append(dict(key=p.key, shot=s["shot"], seconds=p.seconds, file=Q.save(d / f"space-{p.key}.jpg", letters(m.pictures([(s["shot"], f)], 720)[s["shot"], f], B[:6]))))
    return out


def planted(d):
    """Two people at the bus stop of the example. A place is a size and a height of the feet, both follow from the horizon of the painting; the faults break one of them."""
    s, out = Q.Stage(), []
    R = {r["shot"]: r for r in s.table["shots"]}
    eye, head, ground = 702., 204.9, 1905.                     # places/stop_wide.json, and where the two stand
    stand = dict(R["104"]["people"][0], **{"from": -100})
    ben = {**R["101"]["people"][1]}
    # "size" grows round the head, which is 7.1 heads over the ground: so the feet are put back where they belong
    feet = lambda z: eye + (ground - eye) * z

    def put(name, a, b):
        rows = [{**who, "stands": [x, y + 7.1 * head * (1 - z)], "size": head * z * 1920 / 3780, "away": 1.} for who, (x, y, z) in ((stand, a), (ben, b))]
        s.table["shots"].append({**{k: v for k, v in R["101"].items() if k not in ("says", "sounds")}, "shot": name, "people": rows})
    A, B = (1207, ground, 1.), (2633, ground, 1.)
    on = lambda x, z: (x, feet(z), z)                          # the pavement goes from .93 (at the wall) to beyond the lower edge
    P = {"f1": (A, (2633, ground - 330, 1.)), "f2": ((1207, ground - 260, 1.), B), "f3": (A, (2500, ground + 330, 1.)), "f4": (on(1207, 1.3), (2633, ground - 200, 1.2)),
         "z1": (A, (2633, ground, .5)), "z2": ((1307, ground, 1.45), B), "z3": (A, (2633, ground, .66)), "z4": (on(1107, 1.3), (2533, feet(1.3), .8)),
         "ok1": (A, B), "ok2": (A, on(2733, .94)), "ok3": (on(1307, 1.3), B), "ok4": (on(907, .95), on(2633, 1.25)), "ok5": ((1507, ground, 1.), (2333, ground, 1.)), "ok6": (on(1707, .93), on(2533, 1.4)),
         "ok7": (on(1007, 1.5), on(3033, .95)), "ok8": (on(2200, .95), on(3000, 1.1)), "ok9": (on(1307, 1.35), on(2333, .95)), "ok10": (on(1007, 1.1), on(1807, 1.2))}
    for n, (a, b) in P.items():
        put(n, a, b)
    import json
    (s.home / "film.json").write_text(json.dumps(s.table))
    s.m = Q.Material(s.home)
    G = s.get([(n, 100) for n in P])
    for n in P:
        J = s.m.people(n, 100)
        t = {} if n.startswith("ok") else {"fit": [1, 2]}       # too high up and too large look the same: either answer has found it
        out.append((dict(key=n, shot=n, seconds=3, file=Q.save(d / f"{n}.jpg", letters(Q.fit(G[n, 100], 720), [q["joints"]["hair_top"] for q in J.values()]))), t))
    s.close()
    return out
