"""Would a real person stand like this? Every key pose of a chart beside 55,000 recorded moments (natural.py). Named is what 98 of 100 recorded moments are less strange than; from 90 on it is only kept as a number, because
one real pose in ten lies there."""
import bodies_of


def look(m, P):
    import natural
    natural.need()
    out = {}
    for p in P:
        got = bodies_of.of(m, p)
        if isinstance(got, str):
            out[p.key] = {} if m.take_file(p.key).exists() and not (m.home / "charts" / f"{p.key}.json").exists() else {"open": got}
            continue
        bad, most = [], {}
        for who, Q in got["poses"].items():
            for at, e in Q.items():
                r = natural.check({"people": {who: e}})[who]
                most[f"{who} {at}"] = r["worst"]
                if r["worst"] >= natural.NOBODY:
                    q = r["parts"][r["part"]]
                    bad.append((r["worst"], f"{who} on picture {at}: {q['cause']} is {q['degrees']:.0f} degrees away from the nearest recorded person ({q['said'][:50]})"))
        if bad:
            out[p.key] = {"weight": 2, "say": f"Hardly anybody stands like this in {p.key}. " + "; ".join(t for _, t in sorted(bad, reverse=True)[:4]) + ". natural.py find \"what the person does\" shows how people do it", "numbers": most}
        else:
            out[p.key] = {"numbers": most}
    return out
