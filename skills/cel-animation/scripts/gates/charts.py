"""Is there a timing chart for every movement that the storyboard names?"""


def look(m, P):
    return {p.key: {"weight": 3, "say": f"There is no chart {p.key} yet: what does {p.about['who']} do in shot {' and '.join(p.shots)}, on which picture? chart.py new KIND {p.key} {p.about['who']} {m.home.name}"}
            for p in P if not (m.home / "charts" / f"{p.key}.json").exists() and not m.take_file(p.key).exists()}
