#!/usr/bin/env python3
"""traced: does a figure look drawn, or traced from the 3D model that lies under it?

  python3 traced.py takes/NAME.json.gz [PICTURE ...]      (chart.py large says it too)

Three things give a traced figure away, and all three can be measured in a take:
shade    how much of the person is painted in the shade colour. A computer lights a ball: a sliver along the edge. Somebody who draws puts a third of the figure into a few large shapes
sleeve   how wide a short sleeve is at its end, against the arm that comes out of it. Traced cloth fits like a skin
forearm  how much wider the arm is below the elbow than a straight tube from the elbow to the wrist. An arm has a muscle there
What cannot be seen (a long sleeve, an arm that points at the lens) is left out. Two of the three too low, or hardly any shade, and it looks traced.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AIM = dict(shade=.27, sleeve=1.95, forearm=1.33)               # less is what the bare model gives (11 figures: .12 to .29, 1.6 to 1.9, 1.05 to 1.3), more what the stage draws (.32 to .60, 2.0 to 2.4, 1.2 to 1.6). A good hand-drawn figure had .29 to .35 in shade
WORDS = dict(shade="lies in shade", sleeve="as wide as the arm in it", forearm="as wide as a straight tube, below the elbow")


def _stage():
    sys.path[:0] = [p for p in (str(HERE / "stage"), str(HERE)) if p not in sys.path]
    import dressed
    import wardrobe
    return dressed, wardrobe


def _across(mask, a, b, t, reach):
    """How wide the mask is across the line from a to b, at the part t of the way: the run of points that holds the line."""
    import numpy as np
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    s = np.arange(-reach, reach + .1, .5)
    p = (a + (b - a) * t)[None] + s[:, None] * np.array([-d[1], d[0]])
    x, y = p[:, 0].round().astype(int), p[:, 1].round().astype(int)
    on = (x >= 0) & (y >= 0) & (x < mask.shape[1]) & (y < mask.shape[0])
    on[on] = mask[y[on], x[on]]
    if not on.any():
        return 0.
    i = int(np.abs(np.where(on, s, 1e9)).argmin())
    lo = hi = i
    while lo and on[lo - 1]:
        lo -= 1
    while hi + 1 < len(on) and on[hi + 1]:
        hi += 1
    return float(s[hi] - s[lo]) if abs(s[i]) < reach * .5 else 0.


def measure(q, i, k=2.):
    """The three numbers of drawing i of one person in a take. None: cannot be seen."""
    import numpy as np
    import skia as sk
    dressed, W = _stage()
    d, look, h = q["drawings"][i], q["look"], q["head"]
    x0, y0, x1, y1 = d["box"]
    w, t = int((x1 - x0) * k) + 2, int((y1 - y0) * k) + 2

    def paint(ops):
        s = sk.Surface(w, t)
        c = s.getCanvas()
        c.clear(0)
        c.scale(k, k)
        c.translate(-x0, -y0)
        for o in ops:
            c.save()
            if o[2] is not None:
                c.clipPath(dressed.path(d["paths"][o[2]]), sk.ClipOp.kIntersect, False)
            c.drawPath(dressed.path(d["paths"][o[3]]), sk.Paint(Color=0xff000000 | int(o[4], 16), AntiAlias=False))
            c.restore()
        a = s.toarray(colorType=sk.kRGBA_8888_ColorType).astype(int)
        return (a[:, :, 0] << 16 | a[:, :, 1] << 8 | a[:, :, 2]), a[:, :, 3] > 0

    fills = [o for o in d["ops"] if o[1] == "fill" and o[0] in ("body", "face", "hair", "armL", "armR")]
    plain = {v["colour"] for v in look.values() if isinstance(v, dict) and v.get("colour")} | {look["skin"]} | {o[4] for o in fills if o[2] is None}
    dark = {W.shade(c) for c in plain}
    rgb, on = paint(fills)
    n = {c: int((rgb[on] == int(c, 16)).sum()) for c in plain | dark}
    lit, shaded = sum(v for c, v in n.items() if c not in dark), sum(v for c, v in n.items() if c in dark)
    out = dict(shade=shaded / max(1, lit + shaded), sleeve=None, forearm=None)
    skin, cloth = {look["skin"], W.shade(look["skin"])}, {(look.get("top") or {}).get("colour", "")}
    cloth |= {W.shade(c) for c in cloth if c}
    J = {a: (np.array(b, float) - [x0, y0]) * k for a, b in d["joints"].items()}
    true = {"up": .165 * q["tall"] / .23 * h * k, "low": .145 * q["tall"] / .23 * h * k}      # the length of the upper arm and the forearm, if nothing points at the lens
    for side, S in (("left", "L"), ("right", "R")):
        mine = [o for o in fills if o[0] == "arm" + S and o[2] is None]
        arm, coat = ([o for o in mine if o[4] in x] for x in (skin, cloth))
        if not arm:
            continue
        a = paint(arm)[1]
        s, e, r = (J[f"{side} {x}"] for x in ("shoulder", "elbow", "wrist"))
        if np.linalg.norm(r - e) > .72 * true["low"]:
            at = {t_: _across(a, e, r, t_, .3 * h * k) for t_ in (0., .15, .2, .25, .3, .95)}
            if min(at.values()) > 0:                           # a straight tube from the elbow to the wrist has 1.0
                out["forearm"] = max(out["forearm"] or 0, max(at[t_] / (at[0.] + (at[.95] - at[0.]) * t_ / .95) for t_ in (.15, .2, .25, .3)))
        if coat and np.linalg.norm(e - s) > .72 * true["up"]:
            c = paint(coat)[1]
            at = [t_ for t_ in np.arange(.3, 1., .02) if _across(c, s, e, t_, .5 * h * k) > 0]
            if at and at[-1] < .94:
                one, two = _across(c, s, e, at[-1] - .06, .6 * h * k), _across(a, s, e, min(1., at[-1] + .06), .3 * h * k)
                if one and two:
                    out["sleeve"] = max(out["sleeve"] or 0, one / two)
    return out


def judge(q, wanted=None):
    """(does it look traced, the numbers in the middle of these drawings) for one person."""
    import numpy as np
    n = len(q["drawings"])
    wanted = list(wanted) if wanted else sorted({round(j * (n - 1) / 4) for j in range(5)})
    rows = [measure(q, i) for i in wanted]
    mid = {a: (float(np.median(v)) if (v := [r[a] for r in rows if r[a] is not None]) else None) for a in AIM}
    low = [a for a, v in mid.items() if v is not None and v < AIM[a]]
    return len(low) > 1 or mid["shade"] < .5 * AIM["shade"], mid, low


def tell(take, wanted=None):
    """One line for each person."""
    out = []
    for who, q in take["people"].items():
        if take.get("rough"):
            return []
        if "rig" in q["drawings"][0]:                          # a file of the film draws this person: these numbers are for the ink of the plugin
            continue
        bad, mid, low = judge(q, wanted)
        say = ", ".join((f"{v:.0%} " if a == "shade" else f"{'sleeve ' if a == 'sleeve' else 'arm '}{v:.2f} times ") + WORDS[a] + (" (LOW)" if a in low else "") for a, v in mid.items() if v is not None)
        out.append(f"{'LOOKS TRACED' if bad else 'drawn'} {who}: {say}." + (' See "Drawn, not traced" in systems/3-body.md' if bad else ""))
    return out


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    take = json.loads(gzip.decompress(Path(a[0]).read_bytes()))
    rows = next(iter(take["people"].values()))["rows"]
    lines = tell(take, [i for i, t in enumerate(rows) if str(t) in a[1:]] or None)
    print("\n".join(lines) or "a rough take is a model on purpose: run chart.py make first")
    return int(any(x.startswith("LOOKS") for x in lines))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
