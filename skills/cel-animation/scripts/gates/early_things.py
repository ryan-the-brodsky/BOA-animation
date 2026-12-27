"""Is everything drawn that somebody holds, sets down or walks past, and does its drawing know the states of the storyboard? One order for all things of the film: a matchbox must be the same one in every hand."""
import json
from collections import defaultdict


SAME = .12                                                     # GUESS: a part of its height


def sizes(m):
    """HEADS is the height of the state with which a row begins, whatever that is. A door that begins open and is drawn less high than the shut one is another door after the cut."""
    from night.drawing import recorded
    high = defaultdict(dict)
    for s in m.shots():
        for q in s["row"].get("things", ()):
            k = json.dumps(q.get("state") or {}, sort_keys=True)
            if q.get("thing") and k not in high[q["thing"]]:
                try:
                    high[q["thing"]][k] = float(recorded(m.home, "things", q["thing"], q.get("state") or {}).box.height()), s["shot"]
                except Exception:                              # not drawn yet, or it does not know the state: that is said above
                    continue
    out = []
    for n, H in high.items():
        (a, x), (z, y) = min(H.values(), default=(1, "")), max(H.values(), default=(1, ""))
        if z - a > SAME * z:
            out.append(f"The {n} is drawn {a:.0f} high in the state with which shot {x} begins and {z:.0f} in shot {y}, and HEADS is the height of both: after the cut it has another size. Draw something invisible round it that is as high in every state")
    return out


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
    say += sizes(m)
    if not say:
        return {}
    shots = [x for S in (*where.values(), *dumb.values()) for x in S]
    return {p.key: {"weight": 3 if where else 2, "say": ". ".join(say), "units": ["things"], "shots": list(dict.fromkeys(shots))} for p in P}
