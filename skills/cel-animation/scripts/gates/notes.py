"""Program gate, measured whenever somebody asks: what the client has written on the screening page (screening.py) is a fault like any other until it has an answer that they can read: "done" or "meant", with a sentence. No page, or no notes?
Then there is no such gate. The word for one tap ("Hand", "Sound") says at which station the repair begins; without one the planner looks for it. Was the shot changed since, it waits for the print; is it printed, somebody has to look and answer."""
BACK = {**dict.fromkeys(("hand", "arm", "face", "neck", "clothes", "hair", "holding"), "drawing"), "movement": "motion", **dict.fromkeys(("shadow", "room"), "place"), **dict.fromkeys(("words", "sound"), "sound"), **dict.fromkeys(("cut", "story"), "plan")}
WAY = ("plan", "people", "pose", "drawing", "motion", "place", "shot", "sound", "scene")


def look(M, pieces):
    folder = M.home / "out" / "screening"
    if not (folder / "notes.json").is_file():
        return {}
    import screening
    made, names, by = screening.read(folder / "made.json"), [s["shot"] for s in M.shots()], {}
    for n in screening.waiting(folder) if made and names else ():
        s = screening.placed(n, made)[0]
        name = s["name"] if s and s["name"] in names else names[0]      # its shot is not in the film any more: the note is lost to nobody, it stands at the first one
        by.setdefault(name, {}).setdefault(screening.stage(n, made, screening.made_of(M, M.shot(name))), []).append(n)
    out = {}
    for p in pieces:
        if not (Q := by.get(p.key)):
            continue
        way = next(k for k in ("repair", "print", "look") if k in Q)
        N, tell = Q[way], screening.command(folder, "answer")
        S = [screening.still(folder, made, n) for n in N]
        said = "; ".join(f"\"{n['text']}\" ({screening.clock(n['t'], True)}, picture {int(n['into'] * made['fps'] + screening.NEAR)} of shot {n['shot']}{' of an earlier version' if n['film'] != made['version'] else ''}, note {n['id']}{f', {f}' if f and k else ''})" for k, (n, f) in enumerate(zip(N, S)))
        if way == "print":
            out[p.key] = {"weight": 0, "say": "", "open": f"waits for the print{'' if M.made else ' (' + screening.command(folder, 'film') + ')'}: the shot was changed, and then the client gets an answer to {', '.join(n['id'] for n in N)}"}
            continue
        end = f"It stands until they have an answer. Whoever has looked at the repair gives it: {tell} NOTE done \"what is different now\", or meant \"why it stays\"" if way == "repair" else f"The shot was made anew and printed since. Is it right now? Then tell them: {tell} NOTE done \"what is different now\""
        out[p.key] = {"weight": 2 if way == "repair" else 1, "say": f"The client wrote on the screening page: {said}. {end}", "picture": S[0] or "", "back": min((BACK.get(n["kind"], "scene") for n in N), key=WAY.index), "numbers": {"notes": [n["id"] for n in N]}}
    return out
