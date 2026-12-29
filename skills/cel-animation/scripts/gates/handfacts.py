"""Cards for the question "handfacts": the same hands as "gradedhands", those that no checker of hands was shown, and what can be counted about them instead of felt: how many fingers, on which side the thumb is, whose hand it is, how it holds what it holds.
A grade says how well a hand is drawn. A beautiful hand can still have five fingers beside the thumb, be the left one on the right arm, or belong to the person next to it.
Nobody is asked "is this a left hand?": readers guess. They say which side they see, where the hand points and where the thumb is, and the program works it out (worked_out, with swarm.hand_of), against the arm of which the drawing says that it is this one."""
from pathlib import Path

import numpy as np

import gradedhands as G
import swarm


def waits(M, p):
    return G.waits(M, p)


def cards(M, pieces, folder):
    where = {}
    out = []
    for p, side, f, small, known, card in G.seen(M, pieces, folder, "handfacts"):
        name, who = p.shots[0], p.about["who"]
        if name not in where:
            where[name] = G.U.spots(M, name)
        flip = any(q[f][2].get("flip") for q in where[name].get(who, ()) if f in q)      # a drawing laid the other way round: its left arm looks like a right one
        looks = ({"left": "right", "right": "left"}[side] if flip else side) if known else ""
        out.append({**card, "side": looks, "small": bool(small)})
    return out


def worked_out(c, got):
    """got: {question: text of the answer} -> [(question, (weight, sentence))]: what follows from several answers together"""
    side = c.get("side")
    a = {k: got.get(k, "").partition(":")[0] for k in ("faces", "points", "thumb")}
    is_ = swarm.hand_of(a)
    if not side or not is_ or is_ == side:
        return []
    return [("thumb", (1 if c.get("small") else 2, f"it looks like a {is_} hand, and it sits on the {side} arm: the thumb is on the wrong side"))]


# -------------------------------------------------------------------- the exam
def planted(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    T, out = G._people(), []
    L = [(f"{n} {('woman', 'man')[i % 2]}", s, None) for i, (n, s) in enumerate(G.GOOD)]
    L += [(f"{n} {('man', 'woman')[i % 2]}", s, how) for i, ((n, s), how) in enumerate(zip(G.FREE + G.FREE[:3], ("spikes", "lump", "off", "spikes", "off", "lump", "spikes", "off")))]
    for i, (n, side, how) in enumerate(L):
        if n not in T:
            continue
        im, box, head, hand = G._one(T[n], n.split()[-1], side, how if how != "off" else None)
        if how == "off":                                       # the hand has left its arm: it lies beside it on the paper
            k = im.shape[1] / 1920
            x, y, r = int(hand[0] * k), int(hand[1] * k), int(.40 * head[1] * k)
            piece = im[max(0, y - r):y + r, max(0, x - r):x + r].copy()
            ground, paper = im[2, 2].copy(), im.copy()
            paper[max(0, y - r):y + r, max(0, x - r):x + r] = ground
            way = 1 if x > im.shape[1] / 2 else -1
            x2 = int(np.clip(x + way * 1.0 * r, r, im.shape[1] - r - 1))
            y2 = min(im.shape[0] - piece.shape[0], max(0, y - r) + int(.9 * r))
            mask = np.abs(piece.astype(int) - ground).sum(-1) > 24
            paper[y2:y2 + piece.shape[0], x2 - r:x2 - r + piece.shape[1]][mask] = piece[mask]
            im, hand = paper, [x2 / k, (y2 + r) / k]
        f = G.picture(im, box, head, hand, folder / f"handfacts-{i}.jpg")
        truth = {"spikes": {"fingers": [2]}, "lump": {"fingers": [1, 3], "whose": "either"}, "off": {"whose": [2, 3]}}.get(how, {})
        out.append((dict(key=f"{how or 'ok'} {n} {side}", shot="exam", file=f, say="the hand in the red box, large on the right", seconds=1, side="", small=False), {**{q: "either" for q in ("fingers", "holds", "whose")}, **truth} if how else {}))
    return out
