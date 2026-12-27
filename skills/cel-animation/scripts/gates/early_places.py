"""Is every place painted that a shot shows?"""


def look(m, P):
    from night.drawing import find
    room = {s["place"]: s["room"] for s in m.shots()}
    return {p.key: {"weight": 3, "say": f"The place {p.key} is not painted yet: there is neither places/{p.key}.py nor places/{p.key}.json, a grey room stands there", "units": [room.get(p.key) or p.key]}
            for p in P if not find(m.home, "places", p.key) and not (m.home / "places" / f"{p.key}.json").exists()}
