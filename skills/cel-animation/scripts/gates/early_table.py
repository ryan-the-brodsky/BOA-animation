"""Is film.json there, and was it made from the storyboards as they are now?"""
import board


def look(m, P):
    files = [f.stem for f, _ in m.boards()]
    if not files:
        return {}
    old = board.outdated(m.home) if (m.home / "film.json").exists() else {f: "film.json is not made yet" for f in files}
    if not old:
        return {}
    say = "; ".join(f"{k}: {v}" for k, v in list(old.items())[:4]) + f". Is the storyboard right? Then: board.py film {m.home.name}"
    return {p.key: {"weight": 3, "say": say, "units": [next(iter(old))], "shots": [s["shot"] for s in m.shots() if s["scene"] in old]} for p in P}
