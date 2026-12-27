"""Movement like a machine: the same speed from the first step to the last, everything starts and stops together, a hand on a ruler, trembling. Page: systems/4-movement.md"""
import numpy as np

import moving

EVEN = .62            # the smallest step of a movement through its largest. The most even healthy movement in 17 finished takes of two films: .53, the usual one .15
STRAIGHT = .025       # how far a hand's way bends, through its length. The straightest healthy way: .06
TOGETHER = .07        # largest difference between the parts of a body in the share of their way that is done. The smallest in 16 healthy movements: .11, the usual one .36
TURNS = 4             # turns back in seven steps. The most in healthy takes: 3
LONG = dict(hand=.6, head=.45, body=.45)


def found(take, T, chart):
    out, K = [], moving.kinds(chart)
    if K & {"walk", "run", "wheel", "machine"}:
        return trembles(T)
    for n in ("left hand", "right hand", "head", "whole body"):
        q = T.J.get(n)
        for a, b in moving.strokes(q, T.rows, short=5) if q is not None else ():
            s = moving.steps(q[a:b + 1])
            long, way = float(s.sum()), q[b] - q[a]
            if long < LONG[n.split()[-1]]:
                continue
            even, straight = float(s.min() / s.max()), np.linalg.norm(way)
            bend = max(abs(way[0] * v[1] - way[1] * v[0]) for v in q[a:b + 1] - q[a]) / max(straight, .01) / long
            when = f"from picture {T.rows[a]:.0f} to {T.rows[b]:.0f} of the take"
            ruler = "hand" in n and bend < STRAIGHT and long > .9
            if even > EVEN:
                out.append((2, even / EVEN, f"{when} the {n} slides at one speed" + (" along a straight line" if ruler else "") + f": every step is as long as the others ({even:.2f}, healthy up to .53). A body starts slowly, is fastest in the "
                            "middle and comes to rest in small steps", {f"{n} even": round(even, 2)}, (a + b) // 2, moving.PARTS.get(n, "hips middle")))
            elif ruler:
                out.append((1, 1., f"{when} the {n} travels along a ruler ({long:.1f} heads, bent by {bend * 100:.0f} percent). An arm swings round its shoulder: let the way bend", {f"{n} bend": round(bend, 3)}, (a + b) // 2, moving.PARTS[n]))
    return out + together(take, T) + trembles(T)


def together(take, T):
    """Does anything lead, does anything follow? Each part is seen from the one that carries it."""
    W, D = T.world, take["people"][T.who]["drawings"]
    if not {"neck", "left shoulder", "right shoulder", "left wrist", "right wrist"} <= set(W) or not all("nose tip" in d.get("face", {}).get("points", {}) for d in D):
        return []
    nose = np.array([d["face"]["points"]["nose tip"] for d in D]) / take["people"][T.who]["head"]
    V = {"trunk": W["neck"] - W["hips middle"], "head": nose - W["neck"], "left hand": W["left wrist"] - W["left shoulder"], "right hand": W["right wrist"] - W["right shoulder"], "hips": W["hips middle"]}
    S = {k: moving.steps(v) for k, v in V.items()}
    out, going, i = [], (sum(S.values()) > .03) & (np.diff(T.rows) <= moving.STEP), 0
    while i < len(going):
        j = i
        while j < len(going) and going[j]:
            j += 1
        G = {k: np.cumsum(s[i:j]) / s[i:j].sum() for k, s in S.items() if j - i >= 4 and s[i:j].sum() > (.3 if "hand" in k else .12)}
        if len(G) > 1 and (gap := max(np.abs(a - b).max() for a in G.values() for b in G.values())) < TOGETHER:
            out.append((2, TOGETHER / max(gap, .01), f"from picture {T.rows[i]:.0f} to {T.rows[j]:.0f} of the take {' and '.join(', '.join(G).rsplit(', ', 1))} start, run and stop together like one stiff piece. Something has to lead (eyes, head or "
                        "chest) and something has to come late (hand, hair, cloth)", {"together": round(float(gap), 3)}, (i + j) // 2, None))
        i = max(j, i + 1)
    return out


def trembles(T):
    out = []
    for n, q in T.J.items():
        turns, i, big = moving.turning(q, T.rows)
        if turns >= TURNS and big < .4:
            out.append((2, turns / TURNS, f"the {n} trembles: from picture {T.rows[i]:.0f} of the take it turns back {turns} times in seven drawings, by up to {big:.2f} heads. Hold it still, or let it go one way", {f"{n} turns back": turns}, i + 3,
                        moving.PARTS.get(n, "hips middle")))
    return out


def look(M, pieces):
    return moving.take_gate(M, pieces, found, "path")
