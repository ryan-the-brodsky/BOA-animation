"""Program gate: a neck that no ruler has measured. It waits for a sentence of whoever leads the film, for each person in each shot, whatever a checker has said. A checker mostly calls a wrong neck fine, so that lets none pass. The sentence belongs to this drawing: drawn anew, the neck waits again.
Measured is a neck of which the ruler (swarm.neck_size) had both the length and the width, on every picture that the checkers were shown. From behind, under cloth, hair or a hand, or drawn flat by a file of the film, it has neither."""
from pathlib import Path

import cv2
import numpy as np

import armsseen
import swarm
import unmeasured as U

STRIP = .15                                                    # heads: a shorter strip of skin between hair and collar says nothing about the length of a neck
MOST, HIGH, WIDE = 4, 460, 420                                 # different drawings of one person on the picture; the size of one of them


def ruled(M, p):
    """Has a ruler measured this neck wherever it was cut out?"""
    d, who, shot = M.home / "out" / "swarm", p.about["who"], p.shots[0]
    if M.made and (own := _own(M, p)) is not None:
        return own
    try:
        R = [r for r in swarm.rows(d) if r["picture"].rpartition("_")[0] == shot and r["person"].partition("+")[0] == who]
    except swarm.Wrong:
        return False
    J = swarm.read(d / "joints.json") or {}
    A = [(J.get(r["picture"]) or {}).get(r["person"]) or {} for r in R]
    A = [a for a in A if "neck" not in (a.get("same") or {}) and not ("neck" in a and a["neck"] is None)]      # the same neck as on another picture, or not in the picture
    return bool(A) and all(map(swarm.neck_ruled, A))


def _own(M, p):
    """Somebody whom a file of the film draws: has every one of these drawings a neck that is named (c.neck) and was measured there (ownlimbs.neck)? None: the stage draws this person"""
    import ownlimbs
    D = ownlimbs.drawings(M, p.shots[0], p.about["who"])
    if not D or "neck" not in D[0][1].places:
        return None
    return all((q := ownlimbs.neck(d)) and q.get("long", 0) >= STRIP for _, d in D)


def _seen(box, head, tall):
    """Is there a neck in the picture, between the head and the shoulders?"""
    (x, y), high = head
    return U._in(box, head, tall) and -.3 * high < x < 1920 + .3 * high and -.9 * high < y and y + 1.05 * high < tall


def look(M, P):
    out, by = {}, {}
    for p in P:
        if M.made and _own(M, p):                              # a ruler of its own has measured it, and does not need the checkers of arms
            continue
        if U.waits(M, p):
            out[p.key] = {"open": "the checkers of arms, hands and necks have not been there yet"}
        elif not ruled(M, p):
            by.setdefault(p.shots[0], []).append(p)
    folder = M.out / "necks"
    folder.mkdir(parents=True, exist_ok=True)
    for name, Q in by.items():
        where, tall = U.spots(M, name), U._tall(M)
        want = [(p, i, {f: q for f, q in mine.items() if _seen(*q[:2], tall)}) for p in Q for i, mine in enumerate(where.get(p.about["who"], ()))]
        F = {(name, f) for *_, mine in want for f in mine}
        T = M.pictures(sorted(F), 1920) if F else {}
        for p in Q:
            cells, lost = [], not M.made and not where.get(p.about["who"])
            for i, mine in ((i, mine) for q, i, mine in want if q is p):
                have = sorted(f for f in mine if (name, f) in T)
                lost |= bool(mine) and not have
                for f in (have[j] for j in armsseen.choose([U._small(T[name, f], mine[f][0]) for f in have], MOST)) if have else ():
                    cells.append(_cell(T[name, f], *mine[f][1], f))
            if lost and not cells:                             # the table names somebody, and there is no place or no picture to look at: that is no pass
                out[p.key] = {"open": f"{p.about['who']} is in the table of shot {name}, and there was no picture on which one could look for the neck"}
                continue
            if not cells:                                      # the head is too small, or no neck lies in the picture
                continue
            file = folder / f"{p.key}.jpg"
            cv2.imwrite(str(file), np.hstack(cells), [cv2.IMWRITE_JPEG_QUALITY, 92])
            out[p.key] = {"weight": 1, "say": f"No ruler has measured the neck of {p.about['who']} in shot {name}, and a checker's \"fine\" is no proof there. Look at it large: how long, how thick, does it stand in the middle under the head, does the collar go round it? "
                                             "Then a sentence of your own about what you see", "picture": str(file), "numbers": {"drawings": len(cells)}}
    return out


def _cell(p, top, high, f):
    k, (h, w) = p.shape[1] / 1920, p.shape[:2]
    x, y = top
    x0, x1, y0, y1 = (int(k * v) for v in (x - 1.2 * high, x + 1.2 * high, y - .2 * high, y + 2.4 * high))
    c = p[max(0, y0):max(1, min(h, y1)), max(0, x0):max(1, min(w, x1))]
    z = min(HIGH / c.shape[0], WIDE / c.shape[1])
    c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC)
    c = cv2.copyMakeBorder(c, 0, HIGH - c.shape[0], 0, WIDE - c.shape[1] + 8, cv2.BORDER_CONSTANT, value=(255, 255, 255))
    cv2.putText(c, f"picture {f}", (8, HIGH - 8), cv2.FONT_HERSHEY_SIMPLEX, .5, (30, 30, 230), 1, cv2.LINE_AA)
    return c
