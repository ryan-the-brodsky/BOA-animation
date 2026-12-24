"""Is everything drawn that somebody holds, sets down or walks past? One order for all things of the film: a matchbox must be the same one in every hand."""
from collections import defaultdict


def look(m, P):
    from night.drawing import find
    where = defaultdict(list)
    for s in m.shots():
        for q in s["row"].get("things", ()):
            if (n := q.get("thing")) and not find(m.home, "things", n) and not (m.home / "things" / f"{n}.json").exists():
                where[n].append(s["shot"])
    if not where:
        return {}
    return {p.key: {"weight": 3, "say": "Not drawn yet: " + "; ".join(f"{n} (shots {', '.join(dict.fromkeys(S))})" for n, S in where.items()) + ". A grey box with its name stands there", "units": ["things"],
                    "shots": [s for s in dict.fromkeys(x for S in where.values() for x in S)]} for p in P}
