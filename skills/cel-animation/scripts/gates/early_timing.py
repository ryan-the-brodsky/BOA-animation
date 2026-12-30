"""chart.py check, before anybody draws. Limits: scripts/chart-limits.csv and movement-table.csv say for each number whether it was measured."""
from pathlib import Path


def look(m, P):
    import bend
    import chart
    import limited_plan
    out = {}
    for p in P:
        f = Path(p.about["chart"])
        if not f.exists():
            out[p.key] = {} if m.take_file(p.key).exists() else {"open": "waits for its chart"}
            continue
        try:
            c = chart.load(f)
            if c.get("kind") == "bend":
                bad = bend.check(c)
            else:
                chart.walked(c, m.home)
                bad = [b for q in [c, *c.get("and", ())] for b in chart.check(q, style=limited_plan.of_take(m.home, p.key))]
        except chart.Wrong as e:
            bad = [str(e)]
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            bad = [f"a field is missing or has the wrong form: {type(e).__name__} {e}"]
        short = [k for q in [c, *(c.get("and") or ())] for k, v in (q.get("without") or {}).items() if 0 < len(str(v).split()) < 4] if not bad else []
        if bad or short:
            out[p.key] = {"weight": 2 if bad else 1, "say": f"The chart {p.key}: " + "; ".join(bad) if bad else f"The chart {p.key}, \"without\": {', '.join(short)} has a reason of less than four words. Is it a reason?"}
    return out
