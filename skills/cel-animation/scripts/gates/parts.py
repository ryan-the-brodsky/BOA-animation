"""Somebody stands in a shot, and nobody has decided what this person does there: no take in the storyboard, so the film machine would put a grey figure there."""


def look(m, P):
    import board
    U = {f.stem: b for f, b in m.boards()}
    out = {}
    for p in P:
        s, who = m.shot(p.shots[0]), p.about["who"]
        rows = s["row"].get("people")
        if rows is None:
            b = U.get(s["scene"])
            rows = board.rows_of(b["setups"].get(s["setup"], {}), b["shots"][int(s["shot"][-2:]) - 1], "people", "who") if b else []      # only our own shots end with their number; others may be called 17b
        mine = [q for q in rows if q.get("who") == who and not q.get("out")]
        if any("take" not in q and "stands" in q and "at" not in q and "drawing" not in q for q in mine):
            out[p.key] = {"weight": 3, "say": f"{who} stands in shot {s['shot']}, but the storyboard names no \"take\": what does {who} do there?"}
    return out
