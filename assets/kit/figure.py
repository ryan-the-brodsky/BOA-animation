"""Draws a dressed person from the 3D stage with the pen and the colours of the film: flat paint, one edge of shadow, ink, a face that can act.

You do not call this for a normal film. The film machine does, for everybody who has a file in cast/ (Night.md, "People from the stage").
Shapes and lines come from scripts/stage/clothes.py. Units: points of the stage picture; (0, 0) is the origin of the take on the floor."""
import math
import sys
from pathlib import Path

import numpy as np
import pen
from pen import S, ell, ink, inside, mix, path, shape, solid, tone, wash

STAGE = str(Path(__file__).resolve().parents[2] / "scripts" / "stage")
ORDER = ("skirt", "bottom", "shoe.L", "shoe.R", "top", "sleeve.L", "sleeve.R", "neck", "head", "hand.L", "hand.R", "hair")
BEHIND = ("bottom", "shoe.L", "shoe.R", "skirt")


def pairs(v):
    return np.asarray(v, float).reshape(-1, 2)


def colours(look):
    skin = look.get("skin", "e3b08a")
    c = dict(head=skin, neck=skin, hair=look.get("hair", {}).get("colour", "4a3530"), top=look.get("top", {}).get("colour", "7f9cb5"), bottom=look.get("bottom", {}).get("colour", "4a5568"))
    c["skirt"] = look["coat"].get("colour", c["top"]) if "coat" in look else c["bottom"]
    for s in (".L", ".R"):
        c["hand" + s], c["sleeve" + s], c["shoe" + s] = skin, c["top"], look.get("shoes", {}).get("colour", "2f2a2c")
    return c


GREY = {"head": "e6e3dc", "neck": "d8d5ce", "hair": "98948c", "top": "bdb9b0", "bottom": "8f8c86", "skirt": "8f8c86", "hand.L": "e6e3dc", "hand.R": "d2cfc8", "sleeve.L": "ccc8bf", "sleeve.R": "a7a39b", "shoe.L": "716e69", "shoe.R": "625f5b"}
"""The rough figure of a line test is grey on purpose: it is judged by its movement, and nobody takes it for the film. The own left arm and hand are lighter than the right ones."""


def _dark(colour, strength=1.):
    """The shadow has the hue of the paint, darker. Not grey. On skin it is warm."""
    return mix(colour, "8a3d3a", .36) if strength < 1 else mix(colour, S.shadow[0], min(1., S.shadow[1] * strength * .9))


def _area(p):
    return abs(float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)))) / 2


def _poly(ps):
    """Closed shapes as one path, with their holes."""
    import skia as sk
    out = sk.Path()
    out.setFillType(sk.PathFillType.kEvenOdd)
    for p in ps:
        q = pairs(p)
        if len(q) < 3:
            continue
        v = pen.Shape(q, None, True).line()
        out.moveTo(*v[0])
        for x in v[1:]:
            out.lineTo(*x)
        out.close()
    return out


def _fill(c, ps, colour, grow=0., a=1.):
    import skia as sk
    p = _poly(ps)
    wash(c, p, colour, a)
    if grow:                                                   # no crack between two paints
        k = solid(colour, a)
        k.setStyle(sk.Paint.kStroke_Style)
        k.setStrokeWidth(grow)
        c.drawPath(p, k)
    return p


def _curve(v):
    q = pairs(v)
    return pen.shape(q).line() if len(q) > 2 else q


def _folds(c, name, d, look, h, w, line):
    """Where cloth is bent it is pressed together: short strokes on the inner side of the joint. They come from the angle, so they are new in every drawing."""
    j, g = d["joints"], d.get("angles", {})
    for side, e in (("left", ".L"), ("right", ".R")):
        arm, leg = g.get("arm" + e, {}), g.get("leg" + e, {})
        for part, joint, up, low, bend, r in (("sleeve" + e, "elbow", "shoulder", "wrist", arm.get("elbow", 0), .20), ("bottom", "knee", "hip", "ankle", leg.get("knee", 0), .32)):
            if part != name or abs(bend) < 38 or part not in d["shapes"] or (joint == "knee" and "skirt" in d["shapes"]) or (joint == "elbow" and look.get("top", {}).get("sleeve", "long") != "long"):
                continue
            a, m, b = (np.array(j[f"{side} {q}"]) for q in (up, joint, low))
            u, v = a - m, b - m
            nu, nv = np.hypot(*u), np.hypot(*v)
            if min(nu, nv) < .35 * h:
                continue
            u, v = u / nu, v / nv
            inn = u + v
            if np.hypot(*inn) < .2:
                continue
            inn = inn / np.hypot(*inn)
            wide = (.36 if joint == "elbow" else .56) * h             # how thick the limb is
            s = m + inn * wide * .46
            for i, (t, long) in enumerate(((.10, .70), (.62, .48), (-.50, .52))):
                way = -inn * math.cos(t) + np.array([inn[1], -inn[0]]) * math.sin(t)
                q = s + way * wide * .10
                ink(c, pen.shape(np.array([q, q + way * wide * long * .5 + inn * .03 * h * (1 if i else 0), q + way * wide * long])).line(), w * .75, line, 90 + i, (.1, 1))


def face(c, d, look, col, w, h):
    """Eyes, brows, nose and mouth from the points of the turned head. Each has its part, so the face tool can move it."""
    f, line = d["face"], mix(col["head"], "ink", .62)
    P = {k: np.array(v) for k, v in f["points"].items()}
    hid, turn = set(f["hidden"]), f["turn"]
    if abs(turn) > 118:
        return
    male = look.get("face", {})
    down = P["chin"] - P["nose bridge"]
    down = down / (np.hypot(*down) or 1)
    eyes = look.get("eyes", "4b3226")
    big = _number(male.get("eyes"), 1.12)
    side = 1 if turn > 0 else -1                               # which way the nose goes in the picture
    for s in ("left", "right"):
        a, b = P[f"{s} eye outer"], P[f"{s} eye inner"]
        wide = np.hypot(*(a - b))
        far = (s == "left") == (turn > 0)
        if (far and (wide < .035 * h or abs(turn) > 62)) or (f"{s} eye outer" in hid and f"{s} eye inner" in hid):
            continue
        m, u = (a + b) / 2, (a - b) / wide
        if u[0] < 0:
            u = -u
        n = np.array([-u[1], u[0]])
        n = n if n @ down > 0 else -n
        L, up, low = max(wide, .058 * h) / 2 * big * 1.08, .040 * h * big, .026 * h * big
        at = lambda x, y: m + u * x * L + n * y
        white = np.array([at(-1, .004 * h), at(-.55, -up * .75), at(0, -up), at(.6, -up * .72), at(1, 0), at(.5, low * .85), at(0, low), at(-.5, low * .85)])
        look_x = float(np.clip(turn / 90, -.5, .5)) * L * .55
        with c.part("eye"):
            q = wash(c, pen.Shape(white, [1, 0, 0, 0, 1, 0, 0, 0], True), look.get("white", "f7f1e6"))
            with inside(c, q), c.part("iris"):
                r, x = .036 * h * big, m + u * look_x - n * .006 * h
                near = max(.55, math.cos(math.radians(min(abs(turn), 70))))
                wash(c, ell(*x, r * near, r), mix(eyes, "ink", .35))
                wash(c, ell(*x, r * .78 * near, r * .78), eyes)
                wash(c, ell(*x, r * .42 * near, r * .42), "1d1418")
                wash(c, ell(x[0] - r * .32 * near, x[1] - r * .36, r * .24 * near, r * .24), "fffaf0")
        with c.part("face"):
            ink(c, pen.shape(np.array([at(-1.08, .010 * h), at(-.55, -up * .78), at(0, -up * 1.04), at(.6, -up * .76), at(1.08, .006 * h)])).line(), w * 1.45, "ink", 3, (.7, .5))
            ink(c, pen.shape(np.array([at(-.35, low * .98), at(.05, low * 1.1), at(.5, low * .92)])).line(), w * .55, line, 5)
        with c.part("brow"):
            t = np.array([at(-1.12, -up - .040 * h), at(-.4, -up - .062 * h), at(.4, -up - .062 * h), at(1.18, -up - .034 * h)])
            if (s == "left") == (u @ (P["left eye outer"] - P["left eye inner"]) > 0):
                pass
            thick = .016 * h * _number(male.get("brow"), 1.)
            v = np.concatenate([t - n * thick / 2, (t + n * thick / 2)[::-1]])
            wash(c, pen.Shape(v, [1, 0, 0, 1, 1, 0, 0, 1], True), mix(col["hair"], "ink", .25))
    with c.part("face"):
        tip, bridge, base = P["nose tip"], P["nose bridge"], P["nose base"]
        if abs(turn) < 78:
            wing = P["left nose wing" if turn < 0 else "right nose wing"] if abs(turn) > 14 else None
            lean = np.array([side * .012 * h * min(1, abs(turn) / 25), 0])
            if abs(turn) > 12:
                ink(c, pen.shape(np.array([bridge * .55 + tip * .45 + lean * .6, tip * .92 + bridge * .08 + lean, tip + lean * .7 + down * .012 * h, base + lean * .2])).line(), w * .85, line, 15, (1, .4))
            else:
                ink(c, pen.shape(np.array([base - [.032 * h, .006 * h], base + down * .006 * h, base + [.032 * h, -.006 * h]])).line(), w * .85, line, 15)
            for q in ("left nose wing", "right nose wing"):
                if q not in hid and abs(turn) < 40:
                    x = P[q]
                    ink(c, pen.shape(np.array([x - down * .022 * h, x + np.sign(x[0] - tip[0]) * np.array([.006 * h, 0]), x + down * .012 * h])).line(), w * .6, line, 16)
    a, b, m, lo, hi = P["left mouth corner"], P["right mouth corner"], P["mouth"], P["lower lip"], P["upper lip"]
    if "left mouth corner" in hid and abs(turn) > 35:
        a = m + (m - b) * .12
    if "right mouth corner" in hid and abs(turn) > 35:
        b = m + (m - a) * .12
    if a[0] > b[0]:
        a, b = b, a
    if np.hypot(*(a - b)) > .05 * h and abs(turn) < 100:
        lip = look.get("lips", mix(col["head"], "a8433e", .38 if look.get("body", {}).get("sex", "") == "f" or "woman" in str(look.get("body", {}).get("who", "")) or "girl" in str(look.get("body", {}).get("who", "")) else .16))
        with c.part("face"):
            wash(c, pen.Shape(np.array([a, hi * .8 + a * .2, hi, hi * .8 + b * .2, b, lo * .75 + b * .25, lo, lo * .75 + a * .25]), [1, 0, 0, 0, 1, 0, 0, 0], True), lip, .75)
        with c.part("mouth"):
            ink(c, pen.shape(np.array([a, m * .6 + a * .4 + down * .003 * h, m, m * .6 + b * .4 + down * .003 * h, b])).line(), w * 1.0, "ink", 24, (.5, .5))
        with c.part("face"):
            ink(c, pen.shape(np.array([lo + (a - lo) * .3 + down * .034 * h, lo + down * .040 * h, lo + (b - lo) * .3 + down * .034 * h])).line(), w * .5, line, 25)


def _paths(d):
    """The painted shapes of a drawing, from text to paths. Once for each drawing."""
    if "_paths" not in d:
        sys.path.count(STAGE) or sys.path.append(STAGE)
        from dressed import path as read
        d["_paths"] = [read(s) for s in d["paths"]]
    return d["_paths"]


def _number(x, usual):
    """The cast file may say a word here ("eyes": "large"). Words are for the inked head; the simple one takes numbers."""
    return usual if x is None or isinstance(x, str) else float(x)


def _side(look):
    """The hand that counts. "holds" is a side, or what lies in which hand: {"left": {"kind": "cup"}}."""
    h = look.get("holds") or "right"
    return h if h in ("left", "right") else "left" if "left" in h and "right" not in h else "right"


def replay(c, d, look, front=()):
    """A finished drawing of the engine (scripts/stage/dressed.py): shape by shape, each with the name of its part, so the face can act."""
    import skia as sk
    zoom, paths, P = getattr(c, "zoom", 1.) or 1., _paths(d), d["face"]["points"]
    thin = max(1., 1.4 / zoom / (.0096 * d["head"]))           # in a wide shot a line stays as wide as the pen
    c.head(tuple(P["crown"]), tuple(P["chin"]))
    if hasattr(c, "places"):
        a, b = c._spot(P["nose bridge"]), c._spot(P["chin"])
        c.places["head"]["down"] = (b - a) / (np.hypot(*(b - a)) or 1.)

    def one(op):
        _, kind, clip, n, colour, w = op
        k = solid(colour)
        if kind == "line":
            k.setStyle(sk.Paint.kStroke_Style)
            k.setStrokeWidth(w * thin)
            k.setStrokeCap(sk.Paint.kRound_Cap)
            k.setStrokeJoin(sk.Paint.kRound_Join)
        c.save()
        if clip is not None:
            c.clipPath(paths[clip], sk.ClipOp.kIntersect, True)
        c.drawPath(paths[n], k)
        c.restore()

    ops, i = d["ops"], 0
    while i < len(ops):
        name, j = ops[i][0], i
        eye = name[3:] if name.startswith("eye") else None
        while j < len(ops) and (ops[j][0] == name or eye and ops[j][0] == "iris" + eye):
            j += 1
        over = name in ("armL", "armR") and any(x in front for x in ("hand." + name[-1], "sleeve." + name[-1]))
        part = "front" if over else "eye" if eye else "brow" if name.startswith("brow") else name if name in ("face", "mouth", "hair", "armL", "armR") else None
        with c.part(part) if part else Nothing():
            white = [q for q in ops[i:j] if not q[0].startswith("iris")]
            for q in white:
                one(q)
            if len(white) < j - i:
                with c.part("iris"):
                    for q in ops[i + len(white):j]:
                        one(q)
        i = j
    c.grip(*d["grip"][_side(look)][:2])
    if d.get("floor"):
        c.feet(*[tuple(q) for q in d["floor"]])


def draw(c, d, look, front=()):
    """One drawing. d: a drawing of a take (clothes.extract). front: classes that lie on the table before the person, for example ("sleeve.L", "hand.L")."""
    if "ops" in d:
        return replay(c, d, look, front)
    col, h = {**colours(look), **GREY}, d["head"]
    zoom = getattr(c, "zoom", 1.)
    w = max(1.5 / max(zoom, .05), .011 * h) if zoom else .011 * h       # thin, even lines in every size
    old = S.line, S.second, S.rough, S.wash
    S.line = 1.
    if not look.get("texture"):                                # a cel: even paint, one clean line. The same in every drawing, so nothing boils
        S.second, S.rough, S.wash = 0, .1, 0
    try:
        P = d["face"]["points"]
        c.head(tuple(P["crown"]), tuple(P["chin"]))
        if hasattr(c, "places"):                               # the axis of the face, also when the head is tilted
            a, b = c._spot(P["nose bridge"]), c._spot(P["chin"])
            c.places["head"]["down"] = (b - a) / (np.hypot(*(b - a)) or 1.)
        groups = [[n for n in ORDER if n in d["shapes"] and n not in front], [n for n in ORDER if n in d["shapes"] and n in front]]
        whole = _poly(d["whole"])
        for g, names in enumerate(groups):
            for n in names:
                part = "front" if g else "hair" if n == "hair" else "face" if n == "head" else "arm" + n[-1] if n[:-2] in ("sleeve", "hand") else None
                with c.part(part) if part else Nothing():
                    with inside(c, whole):                     # paint never leaves the outline
                        p = _fill(c, d["shapes"][n], col[n], 0 if n == "head" else w * .8)
                    if not g:
                        for q in (n,) if n not in ("bottom",) else ("bottom",):
                            _folds(c, q, d, look, h, w, mix(col[n], "ink", .7))
                    for i, (own, rim, v) in enumerate(d["lines"]):
                        if own != n:
                            continue
                        fine = n.startswith("hand") or n == "head"
                        ink(c, _curve(v), w * (.7 if rim == 2 else 1.2 if rim else .9 if not fine else .72), mix(col[n], "ink", .62) if rim == 2 else mix(col[n], "ink", .8) if fine and not rim else "ink", 40 + i % 17, (1, .8) if rim == 2 and n == "hair" else (.35, .35))
                if n == "head" and not g:
                    face(c, d, look, col, w, h)
        c.grip(*d["grip"][_side(look)][:2])
        if d.get("floor"):
            c.feet(*[tuple(q) for q in d["floor"]])
    finally:
        S.line, S.second, S.rough, S.wash = old


def furniture(c, things):
    """Boxes and round things of the stage, far ones first: flat paint, lighter where the light falls, one clean line."""
    zoom = getattr(c, "zoom", 1.) or 1.
    w = max(1.5 / max(zoom, .05), 1.2)
    old = S.line, S.second, S.rough, S.wash
    S.line, S.second, S.rough, S.wash = 1., 0, .1, 0
    try:
        for t in sorted(things, key=lambda q: -q["far"]):
            for face_, light in t["faces"]:
                p = pen.Shape(pairs(face_), [1] * (len(face_) // 2), True)
                wash(c, p, mix(t["colour"], "fff3d6", .20 * light) if light > 0 else mix(t["colour"], S.shadow[0], .10 - .38 * light))
                if len(t["faces"]) > 8 and len(face_) < 20:          # a round thing has no edges along its side
                    continue
                q = p.line()
                ink(c, np.concatenate([q, q[:1]]), w * .8, mix(t["colour"], "ink", .8), 7, (0, 0))
    finally:
        S.line, S.second, S.rough, S.wash = old


class Nothing:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False
