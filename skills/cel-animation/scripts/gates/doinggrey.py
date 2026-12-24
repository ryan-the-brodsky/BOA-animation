"""The same question as `doing`, one station earlier: the grey figure of `chart.py test`. A pose that nobody can read is changed here in seconds."""
import doing
import onedrawing as D


def cards(M, pieces, folder):
    out = []
    for p in pieces:
        if not p.about or not M.take_file(p.key).exists():
            continue
        t, s = D.opened(p.about["file"]), M.shot(p.shots[0])
        if not t.get("rough"):                                 # it is drawn in ink already: `doing` asks about it in the shot
            continue
        start = int(next((x.get("from", 0) for x in s["row"].get("people", ()) if x.get("take") == p.key), 0))
        for who in t["people"]:
            for i, f in D.chosen(t, who, doing.MOST):
                q = dict(shot=s["shot"], who=who, name=p.key, i=i, f=max(0, min(s["n"] - 1, f + start)), at=t["people"][who]["rows"][i], take=t)
                Z = doing.measured(q)
                text, name, _ = doing.meant(M, q, Z)
                key = f"{p.key}-{who}-{q['at']:03d}"
                out.append({**doing.make(key, s["shot"], folder / f"grey-{key}.jpg", D.whole(t, who, i), "" if len(t["people"]) < 2 else f"{who}", text, name, Z, p.seconds), "piece": p.key})
    return out


def planted(folder):
    return doing.planted(folder, grey=True)
