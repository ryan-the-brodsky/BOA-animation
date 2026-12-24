"""Has every person of the film a file that says what they look like, with words the programs know?"""
from material import read


def look(m, P):
    import person_words
    out, own = {}, {f.stem for f in (m.home / "people").glob("*.py")}
    for p in P:
        f = m.home / "cast" / f"{p.key}.json"
        if not any(w == p.key for s in p.shots for w, _ in m.shot(s)["every"]) and not f.exists():      # drawn by a program of the film, or not planned yet: the gate "parts" asks
            continue
        if p.key in own and not f.exists():
            continue
        q = read(f)
        bad = [f"cast/{p.key}.json is not written yet: nobody knows what {p.key} looks like"] if not f.exists() else [f"cast/{p.key}.json cannot be read"] if not isinstance(q, dict) else person_words.wrong(q, f"cast/{p.key}.json")
        if bad:
            out[p.key] = {"weight": 3, "say": "; ".join(map(str, bad)), "units": [p.key]}
    return out
