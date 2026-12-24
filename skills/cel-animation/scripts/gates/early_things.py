"""Is everything drawn that somebody holds, sets down or walks past, and does its drawing know the states of the storyboard? One order for all things of the film: a matchbox must be the same one in every hand."""
from collections import defaultdict


def look(m, P):
    from night.drawing import find
    where, dumb = defaultdict(list), defaultdict(list)
    for s in m.shots():
        for q in s["row"].get("things", ()):
            n = q.get("thing")
            f = n and (find(m.home, "things", n) or next((p for p in [m.home / "things" / f"{n}.json"] if p.exists()), None))
            if n and not f:
                where[n].append(s["shot"])
            elif n and f.suffix == ".py":
                text = f.read_text(encoding="utf-8")
                for word in {k for d in (q.get("state") or {}, *(c[1] for c in q.get("changes", ()) if isinstance(c, (list, tuple)) and len(c) > 1 and isinstance(c[1], dict))) for k in d}:
                    if f'"{word}"' not in text and f"'{word}'" not in text:
                        dumb[n, word].append(s["shot"])
    say = (["Not drawn yet: " + "; ".join(f"{n} (shots {', '.join(dict.fromkeys(S))})" for n, S in where.items()) + ". A grey box with its name stands there"] if where else []) \
        + [f"The drawing of {n} does not know the state \"{word}\" that the storyboard gives it in shot {', '.join(dict.fromkeys(S))}: it looks the same as before" for (n, word), S in dumb.items()]
    if not say:
        return {}
    shots = [x for S in (*where.values(), *dumb.values()) for x in S]
    return {p.key: {"weight": 3 if where else 2, "say": ". ".join(say), "units": ["things"], "shots": list(dict.fromkeys(shots))} for p in P}
