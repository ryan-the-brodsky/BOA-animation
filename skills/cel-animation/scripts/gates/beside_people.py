"""Does the whole body live, or only an arm? Does it come to rest, or does it shimmy? living.py lays everybody in the shot beside recordings of real people. Page: references/living.md"""
import living


def look(M, pieces):
    out = {}
    for p in pieces:
        s = M.shot(p.key)
        R = living.shot(M, p.key) if s["every"] else {}
        why = {w: living.meant(M, p.key, w) for w in R}
        bad = {w: r for w, r in R.items() if r["is"] and not why[w]}
        out[p.key] = {"weight": 2 if bad else 0, "say": ". ".join(f"{w}, {living.WORDS[r['is']]}: {r['why']}. {r['do']}" for w, r in bad.items()),
                      "numbers": {w: {**r["numbers"], **({"meant": why[w]} if why[w] and r["is"] else {})} for w, r in R.items()}}
    return out
