#!/usr/bin/env python3
"""detail.py: where does the drawing of a shot go, before anybody draws it? One place gets the lines, everything else stays empty, and every group of folds has something that pulls it. The one place that defines this: the storyboard asks it
(owed.py, gate "address"), the order of whoever draws prints it, and the kit anime-elegant asks its own shots with the same words (film/address.py).

  detail   ONE place, a colon, and why there                        "the hand: the letter shakes in it"
  folds    what pulls, one of PULLS, and why; or "none: " and why   {"elbow": "the arm is bent and holds the letter up"}
  bare     what stays empty on purpose (the storyboard only)        "his coat, her skirt and the wall"

  detail.py proof     the faults that are refused, and the right plans that pass"""
import re
import sys

PULLS = "elbow armpit shoulder waist breast neckline cuff wrist hand hip knee seat hem lean belt button".split()      # what pulls cloth: a joint that bends, a band that gathers, a body that leans or sits, a hand that holds
FORM = "detail='the hand: the letter shakes in it', folds={'elbow': 'the arm is bent and holds it up'} or folds='none: one sees only the head'"
RULE = ("Few, clear, uneven. Decide it before the first stroke. The one place gets the drawing, all the rest stays quiet. Hair is a few large blades of unequal width, no loops of strands. A wrinkle is a line and starts where something pulls. "
        "Neighbours differ in length, bend and distance. What really is a row (pleats, a fringe, buttons) says so; in the kit anime-elegant: with pen.repeats('pleats').")
many = lambda t: len(re.findall(r"[^\W_]+", str(t or "")))


def faults(d, bare=False):
    """What is missing in the plan of one shot, in words. d: its row, with detail and folds. bare: it has to say what stays empty, too"""
    F, D, C, B = [], d.get("detail"), d.get("folds"), d.get("bare")
    if not D:
        F.append("which one place gets the drawing? It does not say")
    else:
        place, _, why = str(D).partition(":")
        if not isinstance(D, str) or many(why) < 3:
            F.append(f'"{str(D)[:50]}" names no reason: a place, a colon, and why there')
        elif re.search(r",|;|/|&|\band\b|\beverything\b|\bwhole\b|\ball\b", place, re.I) or not 0 < many(place) < 6:
            F.append(f'"{place[:50]}" is not one place')
    if not C:
        F.append("what pulls the cloth into folds? It does not say")
    elif isinstance(C, str):
        if not re.match(r"\s*none\s*:", C, re.I) or many(C) < 4:
            F.append(f'"{C[:50]}" is no reason for folds, nor for none')
    elif not isinstance(C, dict):
        F.append("folds are {what pulls: why}")
    else:
        for k, why in C.items():
            if not any(p in str(k).lower() for p in PULLS):
                F.append(f'folds at "{str(k)[:30]}": nothing pulls there. What does: {", ".join(PULLS)}')
            elif many(why) < 3:
                F.append(f"folds at the {k}: nobody has said why")
    if bare and (not isinstance(B, str) or many(B) < 2 or re.match(r"\s*(nothing|none|no)\b", B, re.I)):
        F.append("what stays empty on purpose? It does not say")
    return F


def lines(d):
    """The same as sentences for whoever draws. Nothing if the plan says nothing."""
    out, D, C, B = [], d.get("detail"), d.get("folds"), d.get("bare")
    if isinstance(D, str) and D.strip():
        out.append(f"The drawing goes to ONE place, {D.strip().rstrip('.')}")
    if isinstance(C, dict) and C:
        out.append("Folds only here: " + "; ".join(f"{k} ({str(w).strip().rstrip('.')})" for k, w in C.items()))
    elif isinstance(C, str) and C.strip():
        out.append(f"Folds: {C.strip().rstrip('.')}")
    if isinstance(B, str) and B.strip():
        out.append(f"Empty on purpose: {B.strip().rstrip('.')}")
    return out


def proof():
    ok = True
    eyes, cloth = "the eyes: they stop at one word", {"elbow": "the arm is bent and holds the letter"}
    for d, right in ((dict(detail=eyes, folds=cloth), 1), (dict(detail=eyes, folds="none: one sees only her head"), 1), ({}, 0), (dict(detail=eyes), 0), (dict(folds=cloth), 0), (dict(detail="the eyes and the hands: both matter very much", folds=cloth), 0), (dict(detail="the eyes", folds=cloth), 0),
                     (dict(detail=eyes, folds={"sleeve": "it looks richer with more folds"}), 0), (dict(detail=eyes, folds={"elbow": "yes"}), 0), (dict(detail=eyes, folds="none"), 0)):
        F = faults(d)
        good = bool(right) == (not F)
        ok &= good
        print(("  " if good else "  WRONG ") + f"{d}: {'; '.join(F) or 'passes'}")
    for b, right in ("the sleeves and the wall", 1), ("", 0), ("nothing at all", 0):
        good = bool(right) == (not faults(dict(detail=eyes, folds=cloth, bare=b), True))
        ok &= good
        print(("  " if good else "  WRONG ") + f"bare {b!r}: {'passes' if right else 'refused'}")
    print("PROOF OK" if ok else "PROOF FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(proof() if sys.argv[1:] == ["proof"] else print(__doc__) or 2)
