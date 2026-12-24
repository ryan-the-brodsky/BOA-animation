"""How much is new in every shot, before anything is printed (night.py alive), and does what the storyboard promises in "alive" really happen in the drawings? Limits: scripts/heat.py and OWN in night.py, both measured on
professional films and on our own."""


def look(m, P):
    from night import night
    out = {}
    for p in P:
        s = m.machine.shot(p.key)
        r = night.life(m.machine, s)
        bad = night.dull(m.machine, r)
        bad += [f"picture {a}: \"{what}\" stands in the storyboard, but {why}" for a, what, why in night.kept(s, m.shot(p.key), r)]
        only = bool(r["dead"]) and len(bad) == len(r["dead"])       # nothing but people who stand there like a cut-out: one word in the storyboard helps, no drawing
        if r["dead"]:
            bad.append(f"(it stands in the storyboard: the word \"lives\" in boards/{m.shot(p.key)['scene']}.json may be changed for this, then board.py film)")
        out[p.key] = {**({"back": "plan"} if only else {}), "weight": 2 if bad else 0, "say": f"Shot {p.key}: " + "; ".join(bad) if bad else "", "numbers": {"new a second": round(sum(r["new"]) / s.n * m.fps, 1), "nothing moves": round(sum(r["still"]) / s.n, 2), "longest stop": round(r["longest"] / m.fps, 1)}}
    return out
