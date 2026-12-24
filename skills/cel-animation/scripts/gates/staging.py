"""Cards for the question "staging": one person of a shot, marked, at three moments. What is this person busy with?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pictures as Q
from material import card

LARGE = .33                                                    # height of the person as a part of the picture: whoever is smaller is part of the place
WHEN = (.04, .5, .92)


def one(file, P, boxes):
    return str(card(file, [Q.fit(Q.corners(p, b) if b else p, 480) for p, b in zip(P, boxes)], letters=["1", "2", "3"]))


def said(s, who, made=True):
    if s["says"] and not made:                                 # nobody knows which of the people in the picture says it
        return "words in this shot: " + ", ".join(f"\"{q['says'][:70]}\"" for q in s["says"])
    L = [f"\"{q['says'][:70]}\" (said by {'the marked person' if q['who'] == who else 'somebody else'})" for q in s["says"]]
    return "words in this shot: " + ", ".join(L) if L else "nobody speaks in this shot"


def cards(m, pieces, d):
    out, by = [], {}
    for p in pieces:
        by.setdefault(p.shots[0], []).append(p)
    for shot, mine in by.items():
        s = m.shot(shot)
        F = [round((s["n"] - 1) * k) for k in WHEN]
        J = {f: m.people(shot, f) for f in F}
        G = None
        for p in mine:
            who = p.about["who"]
            B = [(J[f].get(who) or {}).get("box") for f in F]
            seen = [b for b in B if b]
            if not seen or max(min(b[3], 1080) - max(b[1], 0) for b in seen) < LARGE * 1080:
                continue
            G = G or m.pictures([(shot, f) for f in F], 960)
            out.append(dict(key=p.key, shot=shot, seconds=p.seconds, file=one(d / f"staging-{p.key}.jpg", [G[shot, f] for f in F], B), say=said(s, who, m.made)))
    return out


def planted(d):
    s, out = Q.Stage(), []
    M = {"101": (20, 100, 160), "102": (10, 60, 140), "103": (5, 60, 140), "104": (3, 30, 178), "away": (20, 100, 160), "away2": (3, 30, 178), "watch": (5, 40, 70), "lonely": (5, 50, 70)}
    P = s.get([(k, f) for k, F in M.items() for f in F])
    talk, bad = "\"Was that the last bus?\"", {"idle": [5]}

    def add(name, shot, who, words, w=None, F=None, **t):
        F = F or M[shot]
        I, B = [], []
        for f in F:
            p, b = P[shot, f], s.m.people(shot, f)[who]["box"]
            if w:                                              # nearer: the same piece of the large picture at all three moments
                x, y, k = w
                x0, y0 = min(max(0, x * 1920 - k * 960), 1920 * (1 - k)), min(max(0, y * 1920 - k * 540), 1080 * (1 - k))
                p, b = Q.near(p, x, y, k), [(b[0] - x0) / k, (b[1] - y0) / k, (b[2] - x0) / k, (b[3] - y0) / k]
            I.append(p), B.append(b)
        out.append((dict(key=name, shot=name, seconds=5, file=one(d / f"{name}.jpg", I, B), say="words in this shot: " + words if words else "nobody speaks in this shot"), t))
    other, own = talk + " (said by somebody else)", talk + " (said by the marked person)"
    near = (.5, .3, .75)
    add("s01", "away", "ben", other, busy=bad["idle"])
    add("s02", "away", "ben", other, near, busy=bad["idle"])
    add("s03", "away2", "ben", "", busy=bad["idle"])
    add("s04", "away2", "ben", "", near, busy=bad["idle"])
    add("s05", "away2", "ben", "", F=(30, 178, 178), busy=bad["idle"])
    add("s06", "lonely", "ann", "", busy=bad["idle"])
    add("s07", "lonely", "ann", "", near, busy=bad["idle"])
    add("s08", "away", "ben", other, (.68, .24, .6), busy=bad["idle"])
    add("s11", "101", "ann", own)                              # from here on everybody is busy
    add("s12", "101", "ann", own, near)
    add("s13", "101", "ben", other)
    add("s14", "102", "ben", "\"The last bus was yesterday.\" (said by the marked person)")
    add("s15", "103", "ann", "\"Then I walk.\" (said by the marked person)")
    add("s16", "104", "ann", "")
    add("s17", "104", "ann", "", near)
    add("s18", "104", "ben", "")
    add("s19", "watch", "ben", "")
    add("s20", "watch", "ben", "", near)
    add("s21", "101", "ben", other, near)
    add("s22", "away", "ann", own)
    s.close()
    return out
