"""board.py check for every scene, and what one scene hands over to the next. Limits: systems/1-cut.md and scripts/heat.py."""
import os

import board


def look(m, P):
    os.environ.setdefault("TOON_NOW", "1")                     # like board.py check: it reads what people look like and paints nothing, so it waits for nobody (toon/_kit.py)
    out, before, S = {}, None, {}
    for f, b in m.boards():
        try:
            bad, at = board.ledger(b, before)
            S[f.stem] = [x for x in bad if "scene before" in x] if before else []
            before = at(1e9)
        except (KeyError, TypeError, AttributeError):          # that board is named by its own check
            S[f.stem], before = [], None
    for p in P:
        f = m.home / "boards" / f"{p.key}.json"
        if not f.exists():
            continue                                           # a table that was written by hand
        try:
            rows = board.found(f)[2]
        except board.Wrong as e:
            rows = [("FAULT", "form", str(e).replace("\n", "; "))]
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as e:
            rows = [("FAULT", "form", f"a field is missing or has the wrong form: {type(e).__name__} {e}")]
        rows += [("FAULT", "states", x) for x in S.get(p.key, ())]
        bad, ask = [[f"{w}: {t}" for l, w, t in rows if l == level] for level in ("FAULT", "LOOK")]
        out[p.key] = {"weight": 3 if bad else 1 if ask else 0, "say": f"{len(bad) or len(ask)} {'faults' if bad else 'questions'} in the storyboard. " + "; ".join(bad or ask) if bad or ask else "",
                      "numbers": {"faults": len(bad), "questions": len(ask), "meant": sum(r[0] == "MEANT" for r in rows)}}
    return out
