"""A head, a hand, an elbow, a knee that goes further from one drawing to the next than a person can, or that leaves its way for one drawing. Page: systems/4-movement.md"""
import numpy as np

import moving

# heads a part may go from one drawing to the next, seen from the hips. Largest in 17 different finished takes of two films, nobody walking: head .37, chest .16, hand .83, elbow .41, knee .34, foot .77
FAR = {"head": .5, "chest": .3, "hand": 1.1, "elbow": .6, "knee": .55, "foot": 1., "whole body": 1.}
# heads a drawing may lie beside the curve through its neighbours. Largest in the same takes: head .13, chest .06, hand .23, elbow .17, knee .14, foot .35, whole body .09
BESIDE = {"head": .19, "chest": .1, "hand": .32, "elbow": .27, "knee": .24, "foot": .45, "whole body": .14}
WALKS = 3.                                                    # hands, knees and feet of somebody who walks or runs (measured in one brisk walk: 1.4, 1.4 and 2.1 heads)
AFTER_REST = .5       # heads for the first step after more than four pictures without a new drawing. Largest in the same takes: .32. A movement that begins with more has lost its drawings
HARD = 1.8                                                    # a blow, a fall
HEAD_TURN = 45                                                # degrees from drawing to drawing on twos: people turn 90 degrees in 10 pictures, at the fastest 1.9 times as quick as the average (movement-table.csv)


def found(take, T, chart):
    out, K = [], moving.kinds(chart)
    hard, walks = HARD if K & set(moving.HARD) else 1., WALKS if K & {"walk", "run"} else 1.
    smear = {r.get("at") for r in chart.get("drawings", ()) if r.get("smear")}
    for n, q in T.J.items():
        kind = n.split()[-1] if n != "whole body" else n
        far, beside, s = FAR[kind] * hard, BESIDE[kind] * hard, moving.steps(q)
        if walks > 1 and kind in ("hand", "elbow", "knee", "foot"):
            far, beside = far * walks, beside * walks
        elif walks > 1 and kind == "whole body":
            far *= walks
        s = np.where(np.isin(T.rows[1:], list(smear)), 0, s)
        i = int(s.argmax())
        if s[i] > far:
            out.append((3 if s[i] > 1.6 * far else 2, s[i] / far, f"the {n} jumps {s[i]:.2f} heads between picture {T.rows[i]:.0f} and {T.rows[i + 1]:.0f} of the take, more than people do in that time ({far:.1f}). "
                        "Drawings are missing there, or the limb changes its side", {f"{n} jumps": round(float(s[i]), 2)}, i + 1, moving.PARTS.get(n, "hips middle")))
        first = np.where(np.diff(T.rows) > moving.STEP, s, 0)
        i = int(first.argmax())
        if first[i] > AFTER_REST * hard and not s[i] > far:
            out.append((2, first[i] / AFTER_REST, f"nothing new comes from picture {T.rows[i]:.0f} to {T.rows[i + 1]:.0f} of the take, and then the {n} is {first[i]:.2f} heads further at once: the drawings in between are missing",
                        {f"{n} after a rest": round(float(first[i]), 2)}, i + 1, moving.PARTS.get(n, "hips middle")))
        r = moving.off_path(q, T.rows)
        i = int(r.argmax())
        if r[i] > beside and T.rows[i] not in smear:
            out.append((2, r[i] / beside, f"on picture {T.rows[i]:.0f} of the take the {n} leaves its way for one drawing: it lies {r[i]:.2f} heads beside the curve through the drawings around it (healthy: up to {beside:.2f}). "
                        "Draw it on the way, or the turn before it slower", {f"{n} beside its way": round(float(r[i]), 2)}, i, moving.PARTS.get(n, "hips middle")))
    turn = np.unwrap(np.radians([float(d["face"].get("turn") or 0) for d in take["people"][T.who]["drawings"]])) if all("face" in d for d in take["people"][T.who]["drawings"]) else None
    if turn is not None and hard == 1 and len(turn) > 1:
        d = np.abs(np.degrees(np.diff(turn)))
        i = int(d.argmax())
        if d[i] > HEAD_TURN and T.rows[i + 1] - T.rows[i] <= moving.STEP:
            out.append((2, d[i] / HEAD_TURN, f"the head turns {d[i]:.0f} degrees between picture {T.rows[i]:.0f} and {T.rows[i + 1]:.0f} of the take: nobody turns so fast, it looks like another drawing. Give the turn more drawings",
                        {"head turns": round(float(d[i]))}, i + 1, moving.PARTS["head"]))
    return out


def look(M, pieces):
    return moving.take_gate(M, pieces, found, "jump")
