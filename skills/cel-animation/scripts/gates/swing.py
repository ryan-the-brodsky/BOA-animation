"""Somebody who walks: shoulders that swivel, arms that go with the leg of their own side, feet that slide. Somebody who stands: is his weight over his feet? Page: systems/3-body.md, systems/4-movement.md"""
import numpy as np

import moving

SWIVEL = 36           # degrees the line of the shoulders turns to and fro in two steps, seen from above. Three walks of our own machine, calm to angry: 15 to 24
WITH = -.3            # arms and legs swing against each other: -.99 in a measured walk (1 = the arm goes with the leg of its side)
SLIDE = .1            # of the way of the hips: so far a foot may slide while it carries. 0.00 in the walks of our own machine
BESIDE = .27          # metres the weight may lie beside the line between the feet. The most in 15 healthy takes of people who stand: .18


def walk(T):
    out, P = [], T.posture
    legs = P["left foot"][:, 1] - P["right foot"][:, 1] if P else None
    if legs is not None and np.ptp(legs) > .4:
        turns = [i for i in range(1, len(legs)) if legs[i - 1] < 0 <= legs[i]]      # the left foot passes the right one: one whole round lies between two of these
        rounds = list(zip(turns, turns[1:])) or [(0, len(legs) - 1)]
        if T.shoulders is not None:
            most = 0, 0
            for a, b in rounds:
                y = T.shoulders[a:b + 1]
                y = y - np.linspace(0, y[-1] - y[0], len(y))      # he may walk a bend, or past us
                most = max(most, (float(np.ptp(y)), (a + b) // 2))
            if most[0] > SWIVEL:
                out.append((2, most[0] / SWIVEL, f"while {T.who} walks the shoulders turn {most[0]:.0f} degrees to and fro in two steps (healthy up to {SWIVEL}): the trunk swivels like that of a machine. Less twist, and the arms swing from the "
                            "shoulder joints", {"shoulders": round(most[0])}, most[1], "spine top"))
        arms = P["left hand"][:, 1] - P["right hand"][:, 1]
        if np.ptp(arms) > .3 and (r := float(np.corrcoef(arms, legs)[0, 1])) > WITH:
            out.append((2, 1.5, f"while {T.who} walks the arms do not swing against the legs: the left hand has to be in front when the right foot is", {"arms with legs": round(r, 2)}, len(legs) // 2, None))
    L, R, hips = (T.world.get(k) for k in ("left ball of foot", "right ball of foot", "hips middle"))
    if L is not None and R is not None and (way := moving.steps(hips).sum()) > 1.5:
        s = np.minimum(moving.steps(L), moving.steps(R))
        if (share := float(s.sum() / way)) > SLIDE:
            i = int(s.argmax())
            out.append((2, share / SLIDE, f"the feet of {T.who} slide over the ground: {share * 100:.0f} percent of the way is made while neither foot stands still. One foot always stays where it has come down until the other one lands", {"feet slide": round(share, 2)}, i + 1,
                        "left ball of foot"))
    return out


def stands(T):
    """The weight of head, trunk, arms and legs (tables of body masses) against the line between the middles of both feet."""
    if not (P := T.posture):
        return []
    H, F = P["head"], (P["left foot"], P["right foot"])
    weight = .08 * H + .45 * .45 * H + .05 * .6 * (P["left hand"] + P["right hand"]) + .05 * 2 * .7 * H + .16 * .45 * (F[0] + F[1])
    worst = 0., 0
    for i in range(len(H)):
        if min(f[i][2] for f in F) < -.7 and abs(F[0][i][2] - F[1][i][2]) < .1:
            a, b, p = F[0][i][:2] - [0, .09], F[1][i][:2] - [0, .09], weight[i][:2]
            u = np.clip((p - a) @ (b - a) / max(1e-6, (b - a) @ (b - a)), 0, 1)
            worst = max(worst, (float(np.linalg.norm(p - a - u * (b - a))), i))
    if worst[0] <= BESIDE:
        return []
    return [(2, worst[0] / BESIDE, f"on picture {T.rows[worst[1]]:.0f} of the take the weight of {T.who} lies {worst[0] * 100:.0f} cm beside the feet: anybody would fall over. Bring the hips over the foot that carries, or let a hand lean on something",
             {"weight beside the feet": round(worst[0], 2)}, worst[1], "hips middle")]


def found(take, T, chart):
    K = moving.kinds(chart)
    if K & {"walk", "run"}:
        return walk(T) if "run" not in K else []
    if K & set(moving.HARD) or any("sit" in str(k) or k in ("lean", "get_up", "stand_up") for k in K) or chart.get("things") or take.get("things") or take.get("air") or len(take["people"]) > 1 or chart.get("contacts"):
        return []
    return stands(T)


def look(M, pieces):
    return moving.take_gate(M, pieces, found, "swing")
