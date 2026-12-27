"""Program gate: what somebody holds or gives away has to be seen. Three ways to lose it: it is smaller than a coin in the picture, it lies behind its own hand or behind the body, or it moves without its hand.
Limits: a guess until more films were measured; the first film of this line had a matchbox that nobody could see in five shots of seven, and every other gate had passed it."""
import re

import numpy as np

SMALL = .035                                                   # height or width, whichever is larger, against the height of the picture
LITTLE = .22                                                   # so much of it at least is not covered
MOST = .7                                                      # of the time in which it is held
OUT = .5                                                       # the pictures are painted in half size


def share(s, t, f):
    """(how much of the thing one sees on this picture, how large it is against the height of the picture)"""
    from night.checks import alpha_of
    b = t.box(f)
    keep, t.hidden = t.hidden, lambda f: None
    try:
        whole = alpha_of(s, f, [t], OUT)
    finally:
        t.hidden = keep
    if whole.sum() < 1:
        return None, 0.
    mine = alpha_of(s, f, [t], OUT)
    if t.holder is not None and mine.sum() < .05 * whole.sum():      # together with its hand behind the body: that may be meant ("she brings it out from behind her back")
        return None, max(b.width(), b.height()) / s.film.h
    from night.film import Nearer
    above, once_more = [q for q in s.items if q.order > t.order and not (isinstance(q, Nearer) and q.thing is t)], [q for q in s.items if isinstance(q, Nearer) and q.thing is t]
    over = alpha_of(s, f, above, OUT) if above else np.zeros_like(mine)
    if once_more:                                              # where it stands before an arm, the arm does not hide it
        over = over * (1 - alpha_of(s, f, once_more, OUT))
    return float((mine * (1 - over)).sum() / whole.sum()), max(b.width(), b.height()) / s.film.h


def look(m, P):
    out, large = {}, {}                                        # large: (scene, thing) -> how large it is seen at its best
    found = {}
    for p in P:
        told = m.shot(p.key)
        if not told["row"].get("things"):
            out[p.key] = {"weight": 0, "say": ""}
            continue
        s = m.machine.shot(p.key)
        s.arrange(OUT)
        for t in s.things:
            a, z = max(0, t.row.get("from", 0)), min(s.n, t.row.get("until", s.n))
            if z - a < 6 or t.holder is None and t.row["thing"] not in " ".join(str(e[1]) for e in told["alive"] if isinstance(e, (list, tuple)) and len(e) > 1):
                continue
            V = [share(s, t, f) for f in np.linspace(a + 2, z - 2, min(6, 2 + (z - a) // 12)).astype(int)]
            found.setdefault((p.key, t.name), []).append((t, a, z, V))
            seen = max((v or 0) * size for v, size in V)
            large[told["scene"], t.name] = max(large.get((told["scene"], t.name), 0), seen)
        s.forget()
        out[p.key] = {"weight": 0, "say": ""}
    for (key, name), R in found.items():
        told, say, back, worst = m.shot(key), [], None, 0
        for t, a, z, V in R:
            shown = [v for v, _ in V if v is not None]
            hidden = [v < LITTLE for v in shown] or [True]
            matters = re.search(rf"\b{re.escape(t.row['thing'])}\b", " ".join(str(e[1]) for e in told["alive"] if isinstance(e, (list, tuple)) and len(e) > 1), re.I)
            size = max(q for _, q in V)
            if t.holder is not None and np.mean(hidden) > MOST:
                say.append(f"pictures {a} to {z}: nobody sees the {name} in the {t.row.get('which', 'right')} hand of {t.row.get('hand')} (at most {100 * max(shown, default=0):.0f} % of it is not covered). Let it look out of the hand: c.grip in things/{t.row['thing']}.py nearer to its end, "
                           f"or turn the hand in the chart so that one sees what it holds (then say so in the report). Does it lie on an open palm? Then {{\"hand\": \"{t.row.get('hand')}\", \"which\": \"{t.row.get('which', 'right')}\", \"over\": true}} in \"held\"")
                back, worst = back or "place", 2
            elif matters and size < SMALL and large.get((told["scene"], name), 0) < SMALL:
                say.append(f"the {name} matters here (\"{matters.string[max(0, matters.start() - 24):matters.end() + 16].strip()}\") and is {size * 100:.1f} % of the height of the picture, {SMALL * 100:.1f} % is the least that one can read, and no other picture of the scene shows it larger. "
                           f"Show it from near once (an INSERT of the hand with it), or let the giving happen in a nearer view")
                back, worst = "plan", 2
        if say:
            out[key] = {"weight": worst, "say": "; ".join(dict.fromkeys(say))[:900], "back": back, **({"units": ["things"]} if back == "place" else {})}
    return out
