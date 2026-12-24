"""Is every take drawn in ink, and from the chart and the person as they are now?"""


def look(m, P):
    import chart
    out = {}
    for p in P:
        there = (m.home / "charts" / f"{p.key}.json").exists()
        if not m.take_file(p.key).exists():
            out[p.key] = {"weight": 3, "say": f"{p.key} is not drawn yet. chart.py test, look, then chart.py make charts/{p.key}.json"} if there else {"open": "waits for its chart"}
        elif why := chart.stale(m.home, p.key):
            out[p.key] = {"weight": 3, "say": f"{p.key} has to be drawn anew: {why}. chart.py make charts/{p.key}.json"}
    return out
