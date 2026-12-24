"""Has every line a recording? Without one the film machine mumbles it."""


def look(m, P):
    from night import sound
    out = {}
    for p in P:
        s = m.shot(p.shots[0])
        files = {(q["who"], q["says"]): q.get("file") for q in s["row"].get("says", ())}
        lost = [q for q in s["says"] if not (f := files.get((q["who"], q["says"]))) or sound.own(m.home, f) is None]
        if lost:
            out[p.key] = {"weight": 3, "say": "No recording yet of " + "; ".join(f"{q['who']}: \"{q['says']}\"" for q in lost), "units": [s["scene"]]}
    return out
