"""A shirt, a sleeve or the hair has no colour on one drawing and is back on the next: one looks through somebody at the stove behind. Measured is the painted area of each part and colour against the drawings beside it.
Limits from 65 takes of five films: the smallest that was in order kept 49 percent from one drawing to the next (hair, in a turn), the one real fault kept 2."""
import numpy as np
import onedrawing as D
import skia as sk
import swarm

KEEPS, SMALL, FINE = .35, .05, 60                             # so much of its area a piece keeps from one drawing to the next; smaller pieces, in heads squared, come and go behind an arm; points of a head on the small picture
NAMES = {"body": "the clothes of the body", "hair": "the hair", "face": "the face", "armL": "the left arm or its sleeve", "armR": "the right arm or its sleeve"}


def painted(d, head):
    """{(part, colour): heads squared} of one drawing: everything that is filled and not only a shade on something else."""
    out, k = {}, FINE / head
    for part, kind, clip, shape, colour, _ in d["ops"]:
        if kind != "fill" or clip is not None:
            continue
        p = swarm._sk_path(d["paths"][shape], sk)
        b = p.getBounds()
        w, h = int(b.width() * k) + 2, int(b.height() * k) + 2
        if w * h < 12:
            continue
        a = np.zeros((h, w), np.uint8)
        c = sk.Surface.MakeRasterDirect(sk.ImageInfo.MakeA8(w, h), a, w).getCanvas()
        c.scale(k, k)
        c.translate(.5 / k - b.left(), .5 / k - b.top())
        c.drawPath(p, sk.Paint(AntiAlias=True))
        out[part, colour] = out.get((part, colour), 0.) + float(a.sum()) / 255 / FINE ** 2
    return out


def gone(v):
    """[(first, last, what is left)] of the drawings, at most two in a row, on which almost nothing is left of an area that is there before and after."""
    out, i, n = [], 0, len(v)
    while i < n:
        for long in 2, 1:
            beside = [v[j] for j in (i - 1, i + long) if 0 <= j < n]
            if i + long <= n and beside and min(beside) > SMALL and max(v[i:i + long]) < KEEPS * min(beside):
                out.append((i, i + long - 1, max(v[i:i + long]) / min(beside)))
                i += long
                break
        else:
            i += 1
    return out


def look(M, pieces):
    out = {}
    for p in pieces:
        t, say, low = D.opened(p.about["file"]), [], {}
        for who, q in t["people"].items():
            if t.get("rough") or len(q["drawings"]) < 2 or "ops" not in q["drawings"][0]:
                continue
            A = [painted(d, d["head"]) for d in q["drawings"]]
            for part, colour in sorted({k for a in A for k in a}):
                for a, z, left in gone([x.get((part, colour), 0.) for x in A]):
                    low[f"{who} {part} {a + 1}"] = round(left, 3)
                    say.append(f"{who}: on drawing {a + 1}{f' and {z + 1}' if z > a else ''} of the take {p.key} only {100 * left:.0f} percent of the colour #{colour} is left on {NAMES.get(part, part)}, compared with the drawings "
                               f"beside it: one looks through. Draw the take again: chart.py make charts/{p.key}.json. If it stays, turn the person by two degrees (seen, looks) and tell who keeps the skill")
        out[p.key] = {"weight": 2 if say else 0, "say": "; ".join(say), "numbers": low}
    return out
