"""How does a hand go on from its forearm in the PICTURE? In the body a wrist can be nearly straight and look broken all the same: a forearm that points at us is short, and a small bend of the hand turns over into a hook.
On 1,238 sound hands of four films the painted hand went at most 75 degrees away from its forearm, 99 of 100 less than 65; the one a director stopped at went 110, with a wrist that was bent by 15 degrees in the body.
The hook comes in the drawings in between, on the way from one good pose to the next, where nobody looks. chart.py asks the bones before anything is inked, and the painted hand afterwards."""
import numpy as np

FINE, NEAR, REACH = 40, .24, 1.3                               # points of a head on the small picture; heads from the bone that still belong to the arm; so far from the wrist a hand goes, in heads
ARM, HAND = .35, .2                                            # heads: a shorter forearm or hand points at us, and its direction says nothing


def painted(d, side, look):
    """The points of the painted hand (in heads from the wrist), and the forearm (from elbow to wrist). None if one does not see it."""
    import skia as sk
    import swarm
    j, h, P, skin = d.get("joints") or {}, d.get("head"), [], look.get("skin")
    if not h or not {f"{side} elbow", f"{side} wrist"} <= set(j) or not skin or "ops" not in d:
        return None
    e, w = (np.array(j[f"{side} {n}"], float) for n in ("elbow", "wrist"))
    s = np.array(j[f"{side} shoulder"], float) if f"{side} shoulder" in j else e
    for part, kind, clip, shape, colour, _ in d["ops"]:
        if part != f"arm{side[0].upper()}" or kind != "fill" or colour != skin:      # with a clip too: a hand before the body is painted through a window
            continue
        p = swarm._sk_path(d["paths"][shape], sk)
        b, k = p.getBounds(), FINE / h
        x, y = int(b.width() * k) + 2, int(b.height() * k) + 2
        if x * y < 9:
            continue
        a = np.zeros((y, x), np.uint8)
        c = sk.Surface.MakeRasterDirect(sk.ImageInfo.MakeA8(x, y), a, x).getCanvas()
        c.scale(k, k)
        c.translate(-b.left(), -b.top())
        c.drawPath(p, sk.Paint(AntiAlias=True))
        ys, xs = np.nonzero(a > 127)
        P.append(np.stack([xs / k + b.left(), ys / k + b.top()], 1))
    if not P:
        return None
    P = np.concatenate(P)

    def off(a, b, end):
        """Points that lie along this bone, up to a share `end` of it"""
        v = b - a
        u = np.clip((P - a) @ v / max(v @ v, 1e-6), 0, 1)
        return (np.linalg.norm(P - a - u[:, None] * v, axis=1) < NEAR * h) & (u < end)
    if not look.get("coat") and (look.get("top") or {}).get("sleeve", "long") != "long":      # a bare arm has the colour of the hand. In a long sleeve all skin is hand, also where it lies back over the forearm
        P = P[~off(e, w, .93) & ~off(s, e, 1.01)]
    P = P[np.linalg.norm(P - w, axis=1) < REACH * h]
    return (P - w) / h, (w - e) / h


def bend(d, side, look):
    """(degrees between the forearm and the way from the wrist to the end of the painted hand, how long one sees the forearm, how long the hand, both in heads), or None"""
    if (q := painted(d, side, look)) is None or len(q[0]) < .035 * FINE ** 2:
        return None
    P, arm = q
    far = np.linalg.norm(P, axis=1)
    c, long = P[far > .7 * np.percentile(far, 98)].mean(0), float(np.linalg.norm(arm))      # where the fingers end: the stump of the wrist in the cuff says nothing
    return float(np.degrees(np.arccos(np.clip(c @ arm / max(1e-6, np.linalg.norm(c) * long), -1, 1)))), long, float(np.linalg.norm(c))


def hooks(rows, drawings, look, most):
    """{side: [(picture, degrees)]} of the drawings in which the hand hooks back"""
    out = {}
    for t, d in zip(rows, drawings):
        for side in ("left", "right"):
            if ((d.get("hands") or {}).get(side) or [1])[0] < .5 or (q := bend(d, side, look)) is None:
                continue
            if q[0] > most and q[1] > ARM and q[2] > HAND:
                out.setdefault(side, []).append((t, q[0]))
    return out


def words(found):
    return [f"the {side} hand hooks back over its forearm on {len(L)} drawing{'s' if len(L) > 1 else ''} ({', '.join(str(q[0]) for q in L[:8])}{' ...' if len(L) > 8 else ''}), by {max(q[1] for q in L):.0f} degrees in the picture: it looks like a broken "
            "wrist, whatever the body does. The hand goes from one side to the other, and on the shortest way the forearm swings through the direction in which we look. Lead it over the top: a \"key\" of its own on the way, the "
            "forearm nearly upright, the hand a little below the shoulder and near the body, with drawings before and after it as for any key, and 12 pictures to get there (in 8 the hand still drags behind). A breakdown is not enough (the hand would jump there and back), "
            "and below the elbow it gets worse. Is it meant? \"without\": {\"hook\": \"...\"}" for side, L in found.items()]


def say(rows, drawings, look, most):
    return words(hooks(rows, drawings, look, most))
