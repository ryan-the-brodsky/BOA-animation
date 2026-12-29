"""Program gate: people are in the shot, and nobody was asked a single question about them. Too small, cut off, turned away, unknown to a finder: each reason may be good, but the silence is not a pass. A shot with people and without one question
is never silent: it is a hint, and somebody who has looked at it large says yes, no or small (cel line hints FILM). It speaks only when the checkers of arms, hands and necks have been there: before that the gate "swarm" is open and says so."""
from collections import defaultdict


def look(M, P):
    import line
    known, swarm_, people = line.asked_in(M), line.asks_arms(M), defaultdict(list)
    for q in M.pieces("person", [s for p in P for s in p.shots]):
        people[q.shots[0]].append(q)
    out = {}
    for p in P:
        mine = people.get(p.key, [])
        if not mine or p.key in known["shots"] or (any(q.key not in known["been"] for q in mine) if swarm_ else not known["any"]):
            continue
        names = ", ".join(dict.fromkeys(q.about["who"] for q in mine))
        out[p.key] = {"weight": 1, "say": f"Shot {p.key}: {names} in the picture, and not one question was asked about {'them' if len(mine) > 1 else 'this person'}: neither arm, hand nor neck was found to be seen. That is not a pass. Look at the shot yourself, large", "numbers": {"people": len(mine)}}
    return out
