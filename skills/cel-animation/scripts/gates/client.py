"""What a person has decided on the cards of the story (story.py desk): a shot they want otherwise, or gone, is a fault like any other and goes to the planner with their words. Nobody has answered? Then there is nothing to find."""
import story


def look(M, pieces):
    out = {}
    for scene, shot, choice, note in story.wishes(M):
        q = out.setdefault(scene, {"weight": 0, "say": [], "shots": []})
        q["weight"] = max(q["weight"], 2 if choice else 1)
        q["say"].append(story.told(shot, choice, note))
        q["shots"] += [shot] if shot else [s["shot"] for s in M.shots() if s["scene"] == scene]
    return {p.key: {**out[p.key], "say": "The client has looked at the cards of the story. " + "; ".join(out[p.key]["say"]), "shots": list(dict.fromkeys(out[p.key]["shots"]))} for p in pieces if p.key in out}
