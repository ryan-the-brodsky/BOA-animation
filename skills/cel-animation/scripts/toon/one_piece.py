#!/usr/bin/env python3
"""Is a person whom your code draws ("by" in the cast file, Toon.md) in one piece, and does no arm run through the large head? Asked of every drawing of every take, with flat areas
instead of paint. About half a second for a drawing. The people in the ink of the stage are asked by chart.py itself (apart() in stage/dressed.py).

    python3 scripts/toon/one_piece.py FILM ann                      every take in which ann is seen, each pose once
    python3 scripts/toon/one_piece.py FILM ann take-1 take-7        only these takes
    ... --show OUT.png                                              the worst ones on one sheet, in flat colours, and in red what is wrong
    ... --open 9                                                    how long a gap in the outline may be, in head units (100 = the head). 0: do not ask
    ... --bones                                                     only the arms and the head. It asks the bones and paints nothing: a thousand drawings in forty seconds. For a new chart
                                                                    chart.py test asks this by itself

    torn     is the person, without the head, one connected piece?
    hole     is there paint wherever the backbone, the shoulders and the hips are?
    open     does the outline run on, without a longer gap?
    stray    is there a line in the air, away from everything painted?
    left forearm in the head ...    does an arm run through the drawn head, and how deep, in head units? The stage knows only the smaller head of the body, so it leads an arm close past
             it, and in the drawing the sleeve lies across the eyes. Move the elbow or the hand out by that much. A hand may touch: up to 4 units are not named
    left arm behind the head, painted over it ...    nothing touches in space, but parts() has put the arm in the wrong place of its list, and the sleeve grows out of the cheek. The cure
             is in the person's own code, not in the pose: only what covers the face says whether an arm lies before it, not the hand beside it

A garment that comes apart in one pose of two hundred is not seen on a sheet of small pictures. It does not know what is beautiful, nor what a garment should look like, and
a tear behind an arm stays hidden from it as from us. Its limits are the judgement of the people who made one film, nobody has measured them: there a real hole of 5 units beside
a collar passed, and was only seen in paint. --open 5 asks more strictly, and names more that is no fault. Ends with 0 if all is well, 1 if something is wrong, 2 if it cannot run.

    from toon import one_piece                                      for a person without a film: parts as in Toon.md, a rig from rig.load()
    bad, picture, red = one_piece.ask(parts, rig)                   bad: {"torn": 210} in square units, {"hole": 12, "open": 31} in units, or {}
    one_piece.crossing(rig, neck)                                   only the arms and the head: {"left forearm in the head": 38}, or {}. neck: where the head sits, as in people/NAME.py
    one_piece.order(parts, rig, neck)                               {"left arm behind the head, painted over it": 45}, or {}"""
if __name__ == "__main__":                                     # the Python that has the packages
    import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import right_python; right_python.go()
    del sys.path[1]                                            # this folder itself: its files are toon.rig, toon.pen ... and never plain names
import gzip
import json
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import skia as sk

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
from night.drawing import Canvas, Op, Wrong, play  # noqa: E402

Z = 2.                                                         # points of the small picture for one head unit
OPEN = 9.                                                      # brush lines let go for a moment, that is their charm. A longer gap is a fault
TRUNK = ["spine05", "spine04", "spine03", "spine02", "spine01", "neck01"]
WEIGHT = dict(stops=9999, torn=50, hole=20, open=3, stray=3)      # an arm in the head: 5
SKULL = np.array([41., 50., 46.])                              # half of the drawn head, in head units: across, from crown to chin, from front to back
TOUCH = 4.                                                     # a hand on the cheek lies a little inside the round head
SHOWS = 8.                                                     # so many head units of an arm in the wrong order are seen


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(r * Z) + 1,) * 2)


def flat(ops, k):
    """What is painted, as areas: (where paint is, where a line is, where it is as dark as ink, the picture, picture point of a place of the rig)."""
    from toon import style
    ink = [int(style.S.ink[i:i + 2], 16) for i in (0, 2, 4)]
    ops = [o for o in ops if o.path is not None and o.paint.getAlphaf() > .5 and not o.path.isEmpty()]
    if not ops:
        ops = [Op("fill", "body", 0, (), sk.Paint(), sk.Path().addRect(sk.Rect.MakeWH(1, 1)))]
    box = np.array([(b.left(), b.top(), b.right(), b.bottom()) for b in (o.path.getBounds() for o in ops)])
    low, high, z = box[:, :2].min(0) - 6 * k, box[:, 2:].max(0) + 6 * k, Z / k
    w, h = (int(v) for v in np.clip(np.ceil((high - low) * z), 8, 4000))
    areas, colours = [], []
    for o in ops:
        q = o.paint.getColor()
        rgb = q >> 16 & 255, q >> 8 & 255, q & 255
        dark = o.kind == "fill" and max(abs(a - b) for a, b in zip(rgb, ink)) < 26      # a line over what is there. What is painted later covers it
        areas.append(Op("fill", o.part, o.block, o.clips, sk.Paint(Color=sk.ColorSetRGB(0, 0, 255), BlendMode=sk.BlendMode.kPlus) if dark else sk.Paint(Color=sk.ColorSetRGB(255, 0, 0)), o.path))
        colours.append(Op("fill", o.part, o.block, o.clips, sk.Paint(Color=sk.ColorSetRGB(*rgb), AntiAlias=True), o.path))

    def shown(steps, ground):
        s = sk.Surface.MakeRasterN32Premul(w, h)
        c = s.getCanvas()
        c.clear(ground)
        c.scale(z, z)
        c.translate(-float(low[0]), -float(low[1]))
        play(c, steps)
        return s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3]
    a = shown(areas, 0xff000000)
    paint, dark = a[..., 0] > 100, a[..., 2] > 100
    thick = cv2.morphologyEx(dark.astype(np.uint8), cv2.MORPH_OPEN, disc(5.)) > 0      # black shoes are no line
    return paint | thick, dark & ~thick, dark, shown(colours, 0xff96b0a0), lambda p: np.clip(np.round((np.atleast_2d(p) - low) * z).astype(int), 0, (w - 1, h - 1))


def _long(m):
    """How long the longest piece of a mask is, in head units."""
    n, _, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)), connectivity=8)
    return max((float(np.hypot(st[i, 2] - 2, st[i, 3] - 2)) / Z for i in range(1, n)), default=0.)


def crossing(rig, neck=None):
    """Arms that run through the drawn head: {"left forearm in the head": how deep the bone lies in it, in head units}. No order of painting is right for them."""
    from night import by
    neck, V = neck or by.neck(rig), rig.turn("head")
    room = lambda X: (np.atleast_2d(X) - rig.eye) @ rig.C.T    # right, down, towards us, in metres
    near, out = room(rig.P["head"])[0, 2] / rig.unit + (V @ [0, -25., 3.])[2], {}      # how near the middle of the head is
    for side, e in (("left", ".L"), ("right", ".R")):
        joints = [rig.P["upperarm01" + e], rig.P["lowerarm01" + e], rig.P["wrist" + e], rig.tip("finger3-3" + e)]
        for name, a, b in zip(("upper arm", "forearm", "hand"), joints, joints[1:]):
            X = a + (b - a) * np.linspace(0, 1, 25)[:, None]
            d = np.column_stack([(rig.see(X) - np.array(neck["at"])) / neck["k"], room(X)[:, 2] / rig.unit - near]) @ V      # seen from the middle of the head, in its own directions
            r = np.linalg.norm(d / SKULL, axis=1)
            i = int(r.argmin())
            deep = float(np.linalg.norm(d[i])) * (1 / max(float(r[i]), .05) - 1)
            if deep > TOUCH:
                out[f"{side} {name} in the head"] = round(deep)
    return out


def order(parts, rig, neck=None):
    """An arm that runs past behind the head and is painted over it: {"left arm behind the head, painted over it": over so many head units}. parts: the list, or a function that makes it.
    It is only made when an arm lies behind the head at all. The other way round is not asked: a hand before the chin may be painted under the head and look right."""
    from night import by
    neck, V, found = neck or by.neck(rig), rig.turn("head"), {}
    A = V @ np.diag(1 / SKULL ** 2) @ V.T                      # the round head, in the directions of the picture: right, down, towards us
    near = -rig.far(rig.P["head"])[0] / rig.unit + (V @ [0, -25., 3.])[2]
    for e in "LR":
        joints = [rig.P["upperarm01." + e], rig.P["lowerarm01." + e], rig.P["wrist." + e], rig.tip("finger3-3." + e)]
        for whole in (True, False):                            # painted in one piece, or the upper arm under the head and the rest over it
            J = joints if whole else joints[1:]
            X = np.vstack([a + (b - a) * np.linspace(0, 1, 25)[:, None] for a, b in zip(J, J[1:])])
            p, z = (rig.see(X) - np.array(neck["at"])) / neck["k"], -rig.far(X) / rig.unit - near
            middle = -p @ A[:2, 2] / A[2, 2]                   # half way through the head at this place
            covers = middle ** 2 > (np.einsum("ni,ij,nj->n", p, A[:2, :2], p) - 1) / A[2, 2]
            if covers.any() and (z < middle)[covers].all():
                found[e, whole] = float(np.r_[0, np.hypot(*np.diff(p, axis=0).T)][covers].sum())
    if not any(v > SHOWS for v in found.values()):
        return {}
    names = [name for name, _ in (parts() if callable(parts) else parts)]
    if "head" not in names:
        return {}
    h, out = names.index("head"), {}
    for side, e in (("left", "L"), ("right", "R")):
        if f"arm{e}" in names[h + 1:]:
            far = found.get((e, f"arm{e}" not in names[:h]), 0.)
            if far > SHOWS:
                out[f"{side} arm behind the head, painted over it"] = round(far)
    return out


def arms(person):
    """The same for all drawings of a take, one sentence for each arm. person: take["people"]["ann"]. chart.py test and make say it by themselves."""
    from night import by
    me, deep, out = None, {}, []
    for picture, d in zip(person["rows"], person["drawings"]):
        if "rig" in d:
            me = me or by.Somebody(d["rig"]["who"])
            rig = by.unpack(d["rig"], me)
            for k, v in crossing(rig, me.neck(rig)).items():
                deep.setdefault(k.split()[0], []).append((v, picture, k.replace(" in the head", "")))
    for side, q in deep.items():
        v, picture, limb = max(q)
        also = ", ".join(str(t) for t in sorted({t for _, t, _ in q} - {picture}))
        out.append(f"picture {picture}: {limb} {v} deep in the drawn head (100 = the height of the head)" + (f". The {side} arm lies in it on {also} too" if also else "")
                   + ". Lead the elbow or the hand out by that much. Is it meant (a hand before the eyes)? \"without\": {\"head\": \"...\"}")
    return out


def ask(parts, rig, gap=OPEN, neck=None):
    """-> ({what: how bad}, the drawing in flat colours, the mask of what is wrong)."""
    c = Canvas()
    for name, draw in parts:
        if name != "head":
            c.save()
            draw(c)
            c.restore()
    paint, line, dark, picture, at = flat(c.ops, rig.k)
    bad, full, red = {**crossing(rig, neck), **order(parts, rig, neck)}, paint | line, np.zeros(paint.shape, bool)
    n, lab, st, _ = cv2.connectedComponentsWithStats(full.astype(np.uint8), connectivity=8)
    big = sorted((i for i in range(1, n) if st[i, 4] > 12 * Z * Z and (paint & (lab == i)).any()), key=lambda i: -st[i, 4])
    if len(big) > 1:
        bad["torn"] = round(sum(int(st[i, 4]) for i in big[1:]) / Z / Z)
        red |= np.isin(lab, big[1:])
    see = lambda *names: rig.see(np.array([rig.P[q] for q in names]))
    bones = [see(*(q for q in TRUNK if q in rig.P))]
    for joint in ("upperarm01", "upperleg01"):                 # the drawing may push shoulders and hips a little aside: their ends are not asked
        a, b = see(joint + ".L", joint + ".R")
        bones.append(np.array([a + (b - a) * .18, a + (b - a) * .82]))
    lost = 0.
    for p in bones:
        t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        u = np.linspace(0, t[-1], max(2, int(t[-1] / rig.k) + 1))      # a step of one unit
        q = at(np.stack([np.interp(u, t, p[:, i]) for i in (0, 1)], 1))
        off = ~full[q[:, 1], q[:, 0]]
        lost += off.sum()
        for x, y in q[off]:
            red[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4] = True
    if lost > 3:
        bad["hole"] = round(float(lost))
    if gap:
        edge = paint & ~dark & (cv2.dilate((~full).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
        long = _long(edge)
        if long > gap:
            bad["open"] = round(long)
            red |= cv2.dilate(edge.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    away = line & (cv2.dilate(paint.astype(np.uint8), disc(3.)) == 0)
    if away.sum() > 3 * Z * Z:
        bad["stray"] = round(float(away.sum()) / Z / Z)
        red |= away
    return bad, picture, red


def drawings(film, who, names=()):
    """Every drawing of this person in the takes of a film, each pose once: (take and picture, somebody, rig)."""
    from night import by
    by.film(film)
    me, seen = by.Somebody(who), set()
    for f in sorted((film / "takes").glob("*.json.gz")):
        name = f.name[:-8]
        if names and name not in names:
            continue
        for p in json.loads(gzip.decompress(f.read_bytes())).get("people", {}).values():
            for i, d in enumerate(p["drawings"]):
                if d.get("rig", {}).get("who") != who:
                    continue
                key = json.dumps([d["rig"][q] for q in ("turns", "places", "eye", "axes", "f")])
                if key not in seen:
                    seen.add(key)
                    yield f"{name} {p['rows'][i] if i < len(p.get('rows', ())) else i}", me, by.unpack(d["rig"], me)


def sheet(out, wrong, cell=(360, 420), cols=6):
    """The worst ones, large areas and red marks."""
    cells = []
    for bad, name, a, red in wrong[:36]:
        a = a.copy()
        a[cv2.dilate(red.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0] = (235, 30, 40)
        z = min(cell[0] / a.shape[1], (cell[1] - 50) / a.shape[0])
        a = cv2.resize(a, None, fx=z, fy=z, interpolation=cv2.INTER_AREA)
        q = np.full((cell[1], cell[0], 3), (150, 176, 160), np.uint8)
        y, x = 26, (cell[0] - a.shape[1]) // 2
        q[y:y + a.shape[0], x:x + a.shape[1]] = a[:cell[1] - y]
        cv2.putText(q, name[-34:], (8, 18), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 0, 0), 1, cv2.LINE_AA)
        cv2.putText(q, "  ".join(f"{k} {v}" for k, v in bad.items()), (8, cell[1] - 8), cv2.FONT_HERSHEY_SIMPLEX, .5, (160, 0, 0), 1, cv2.LINE_AA)
        cells.append(q)
    cells += [np.full((cell[1], cell[0], 3), 255, np.uint8)] * (-len(cells) % cols)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)])[..., ::-1])


def main(a):
    show, gap, bones = None, OPEN, "--bones" in a
    a = [q for q in a if q != "--bones"]
    for flag in ("--show", "--open"):
        if flag in a[:-1]:
            i = a.index(flag)
            show, gap = (a[i + 1], gap) if flag == "--show" else (show, float(a[i + 1]))
            a = a[:i] + a[i + 2:]
    if len(a) < 2 or any(q.startswith("-") for q in a) or not (Path(a[0]) / "people").is_dir():
        print(__doc__)
        return 2
    film, who = Path(a[0]).resolve(), a[1]
    if (film / "look.json").exists():
        os.environ.setdefault("KIT_LOOK", str(film / "look.json"))
    if bones:                                                  # it paints nothing, so it need not wait for a place on the computer
        os.environ["TOON_NOW"] = "1"
    os.environ.setdefault("DRAFT", ".25")                      # painted pieces that somebody wears or holds: small ones under a name of their own. With the even paint below the good ones would be painted anew and lost
    sys.path.append(str(film))                                 # before anything of toon is loaded: a film may have a folder toon of its own
    from night import by
    from toon import style
    style.S.wash = 0                                           # even paint: then a shape knows its colour, and nothing is computed for clouds
    wrong, n = [], 0
    for name, me, rig in drawings(film, who, a[2:]):
        n += 1
        try:
            if bones:
                bad, picture, red = {**crossing(rig, me.neck(rig)), **order(lambda: me.ask("parts", rig, s=by.numbers({}), mirror=False), rig, me.neck(rig))}, None, None
            else:
                bad, picture, red = ask(me.ask("parts", rig, s=by.numbers({}), mirror=False), rig, gap, me.neck(rig))
        except Exception as e:                                 # a drawing that cannot be drawn is the worst of all
            bad, picture = {"stops": f"{type(e).__name__}: {e}"}, np.zeros((400, 340, 3), np.uint8)
            red = np.zeros((400, 340), bool)
        if bad:
            wrong.append((bad, name, picture, red))
    if not n:
        print(f"CANNOT RUN: no take of {film} has a drawing of {who} by your code" + (f" under the names {', '.join(a[2:])}" if a[2:] else ""))
        return 2
    if not bones:                                              # the worst ones first. The bones are told in the order of the pictures
        wrong.sort(key=lambda q: -sum(WEIGHT.get(k, 5) * (v if isinstance(v, (int, float)) else 1) for k, v in q[0].items()))
    for bad, name, *_ in wrong:
        print(f"{name:40s}", "  ".join(f"{k} {v}" for k, v in bad.items()))
    count = {**{k: sum(k in q[0] for q in wrong) for k in WEIGHT}, "an arm in the head": sum(any("in the head" in k for k in q[0]) for q in wrong), "an arm painted over the head and behind it": sum(any("painted over" in k for k in q[0]) for q in wrong)}
    print(f"{'LOOK' if wrong else 'OK'} {n} drawings of {who}, {len(wrong)} with something wrong" + (": " + ", ".join(f"{k} {v}" for k, v in count.items() if v) if wrong else ""))
    if show and wrong and not bones:
        sheet(show, wrong)
        print(f"   the worst ones: {show}")
    return bool(wrong)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Wrong as e:                                         # said in plain words by the film machine
        sys.exit(print(f"CANNOT RUN: {e}") or 2)
