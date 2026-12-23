"""People from the side and from the back: trunk, clothes, head. Person calls this file when view is not "front".

Everything in side view is written down once, for somebody who looks to the RIGHT, and mirrored for the other direction. (0, 0) is the pit of the neck."""
import math
import numpy as np
import legs
import limbs
import pen
import people
from pen import Shape, ink, wash, form, shadow, tone, mix, inside, path, at, ell, box
from timing import clip, lerp


def collar_shapes(p):
    """The collar, as shapes. Sleeves are cut off along it."""
    b, k = -5 * p.breath, p.n["wide"]
    knit = p.wear["top"] == "jumper"
    if p.dir:
        v = [(-50, -44), (0, -36), (40, -30), (46, 6), (0, 26), (-58, 4)] if knit else [(-54, -48), (0, -34), (44, -24), (66, 34), (14, 42), (-30, 26), (-62, 0)]
        return [Shape([(x * p.dir, y + b) for x, y in v], [1, 0, 1, 1, 0, 1] if knit else [1, 0, 1, 1, 0, 0, 1], True)]
    m = 12 * p.turn
    return [Shape([(-46 * k + m, -50 + b), (m, -42 + b), (46 * k + m, -50 + b), (66 * k + m, 0 + b), (m, 28 + b), (-66 * k + m, 0 + b)], [1, 0, 1, 1, 0, 1], True)]


def spread(p, y):
    """How far the legs reach back and forward at the height y below the hips, in side view."""
    lo, hi = 1e9, -1e9
    for own in p.legs:
        q = [v * (p.dir, 1) for v in legs.solve(p, own)[:3]]
        a, b = (q[0], q[1]) if y < q[1][1] else (q[1], q[2])
        x = a[0] + (b[0] - a[0]) * clip((y - a[1]) / max(20, b[1] - a[1]))
        lo, hi = min(lo, x), max(hi, x)
    return lo, hi


def _sits(p):
    """Is a thigh nearly level, so that cloth lies on it?"""
    return min(legs.solve(p, o)[1][1] for o in p.legs) < 170


def _hang(p, waist, y, w0, w1, room):
    """Outline of a skirt or of the lower half of a coat in side view, from the waist to y. It lies on the legs, it hangs straight down even if the body leans, and its hem comes late (p.late)."""
    h = y - legs.HIP
    knee = min((legs.solve(p, o)[1] * (p.dir, 1) for o in p.legs), key=lambda q: q[1])
    down = lambda q: tuple(legs.turned(q, -p.lean * p.dir) + (0, legs.HIP))        # from hanging coordinates to those of the body
    if _sits(p):                                         # sitting or crouching: the cloth lies on the thigh and falls from the knee
        kx, ky = knee
        return Shape([(w0, waist), (w0 - 8, legs.HIP - 10), down((w0 + 2, 66)), down((kx * .5, ky / 2 + 82)), down((kx - 34, ky + 104)), down((kx + 46, ky + 98)), down((kx + 52, ky - 12)), down((kx * .55, ky / 2 - 76)), down((w1 * .8, ky * .2 - 78)), down((w1 * .3, -78)), (w1 * .3, waist)], [1, 0, 1, 0, 1, 1, 0, 0, 0, 1, 1], True)
    lo, hi = spread(p, h)
    if p.late:
        lo, hi = min(lo + 8, lerp(lo, p.late[0], .7)), max(hi - 8, lerp(hi, p.late[1], .7))
    lo, hi = min(lo - room, w0 - 6), max(hi + room, w1 + 4)
    edge = []                                                 # the thighs push the cloth out, back and front
    for part, r in ((.28, 74), (.55, 64), (.80, 58)):
        a, b = spread(p, h * part)
        edge.append((min(a - r, lerp(w0, lo, part)), max(b + r, lerp(w1, hi, part)), h * part))
    hi = max(hi, edge[2][1] - 4)                              # below the knee it hangs straight down
    lo = min(lo, edge[2][0] + 14)
    return Shape([(w0, waist), *(down((e[0], e[2])) for e in edge), down((lo, h - 6)), down((lerp(lo, hi, .5), h + 12)), down((hi, h - 4)), *(down((e[1], e[2])) for e in edge[::-1]), (w1, waist)], [1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 1], True)


def skirt(c, p):
    """A skirt or the seat of the trousers, painted over the legs and under the top."""
    w = p.wear
    is_skirt = w.get("bottom", "trousers") == "skirt"
    color = w["skirt"] if is_skirt else w.get("low", "roof")
    if p.dir:
        if is_skirt:
            q = _hang(p, 400, legs.HIP + 330, -80, 74, 58)
            form(c, q, color, 5, 21, 30)
            if not _sits(p):
                for i, x in enumerate((.3, .62)):              # two folds
                    ink(c, [(lerp(-60, 60, x), 470), (lerp(q.p[4][0], q.p[6][0], x), 735)], 3, mix(color, "ink", .55), 22 + i, (.6, .6), .8, second=0)
        else:
            K = max((legs.solve(p, o)[1][1] for o in p.legs))
            wash(c, Shape([(-80, 392), (-88, 430), (-66, 486), (0, 500), (62, 486), (78, 430), (72, 392)], [1, 0, 0, 0, 0, 0, 1], True), color)
            ink(c, [(-82, 396), (-91, 432), (-76, 474)], 4.8, "ink", 23, (.3, .5))
        return
    w0 = 163 * p.n["wide"] * .74
    if is_skirt:
        lap = any(f.get("lap") for f in p.legs.values())
        y = 590 if lap else legs.HIP + 330
        q = Shape([(-w0, 400), (-w0 - 18, 520), (-w0 - (6 if lap else 34), y), (0, y + 16), (w0 + (6 if lap else 34), y), (w0 + 18, 520), (w0, 400)], [1, 0, 1, 0, 1, 0, 1], True)
        form(c, q, color, 5, 21, 40)
        for i, x in enumerate((-.45, .1, .5)):
            ink(c, [(w0 * x, 500), (w0 * x * 1.25, y - 20)], 3, mix(color, "ink", .55), 22 + i, (.6, .6), .8, second=0)
    else:
        wash(c, Shape([(-w0, 400), (-w0 - 4, 450), (-w0 + 12, 510), (0, 505), (w0 - 12, 510), (w0 + 4, 450), (w0, 400)], [1, 0, 1, 0, 1, 0, 1], True), color)


def trunk(c, p):
    """Neck, trunk and clothes."""
    with p.place(c):
        if p.dir:
            with at(c, sx=p.dir), pen.bent(p.spine(p.dir)):
                _side(c, p)
        else:
            with pen.bent(p.spine()):
                _back(c, p)


def _side(c, p):
    w, b = p.wear, -5 * p.breath
    main, top, belly = w["main"], w["top"], p.n.get("belly", 0)
    crease = mix(main, "ink", .55)
    # neck, leaning forward a little
    f = wash(c, Shape([(-44, -120), (26, -96), (24, -20), (40, 20), (-50, 20), (-46, -30)], [1, 1, 0, 1, 1, 0], True), p.skin)
    with inside(c, f):
        wash(c, Shape([(-10, -120), (60, -120), (60, -46), (16, -52), (-14, -80)], [1, 1, 1, 0, 1], True), tone(p.skin, -1))
    ink(c, [(25, -90), (24, -20), (34, 12)], 4.4, "ink", 3, (.2, .3))
    if p.legs and top != "coat":
        skirt(c, p)
    low = (people.HEM[top] if top != "apron" else 440) if p.legs else 900
    back = [(-48, -30 + b), (-84, 44 + b), (-95, 150), (-76, 290), (-84, 410)]
    front = [(80 + belly, 410), (86 + belly * 1.3, 320), (84 + belly * .4, 200), (68, 90 + b), (30, 0 + b)]
    if p.legs and top == "coat":
        q = _hang(p, 430, low, -90, 84 + belly, 62)
        end = -2 if _sits(p) else -1                          # sitting: the lap ends at the belly
        body = Shape([*back[:4], *q.p[1:end], *front[1:]], [1, 0, 0, 0, *q.corner[1:end - 1], 1, 0, 0, 0, 1], True)
    else:
        body = Shape([*back, (-90, low), (82 + belly, low), *front], [1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1], True)
    f = wash(c, body, main)
    shadow(c, f, tone(main, -1), 40, 3)
    with inside(c, f):
        for i, (x, y) in enumerate(((20, 236), (-6, 352))):
            ink(c, [(x, y), (x + 34, y + 12), (x + 70, y + 4)], 3, crease, 14 + i, (.6, 1), .7, second=0)
        if top == "cardigan":
            ink(c, [(46, 30), (64, 110), (76, 200), (74, 330), (72, 500)], 13, tone(main, -.35), 5, (0, 0), second=0)
            ink(c, [(37, 34), (55, 110), (67, 200), (65, 330), (62, 500)], 3, "ink", 6, (.1, .1), second=0)
            ink(c, [(-92, low - 24), (90, low - 24)], 3, crease, 7, (.2, .2), second=0)
        elif top == "coat":
            ink(c, [(64, 60), (80 + belly, 200), (78 + belly, 420), (60, low) if not p.legs or _sits(p) else (q.p[6][0] - 26, low)], 3.4, "ink", 6, (.1, .1), second=0)
            form(c, box(4, 420, 62, 18), main, 3.2, 8, 6)
            ink(c, [(-60, 520), (-60, low - 20) if not p.legs or _sits(p) else (lerp(q.p[4][0], q.p[6][0], .25), low - 20)], 3, crease, 9, (.6, .6), .8, second=0)
        elif top == "jumper":
            ink(c, [(-92, low - 26), (90, low - 26)], 3, crease, 7, (.2, .2), second=0)
    pen.outline(c, body, 5, "ink", 12)
    if top == "apron":
        x = belly
        q = Shape([(62, 96), (90 + x * .6, 200), (94 + x * 1.3, 320), (88 + x, 430), (84 + x, 620 if p.legs else 900), (16, 630 if p.legs else 900), (6, 420), (-2, 330), (40, 210)], [1, 0, 0, 0, 1, 1, 0, 1, 0], True)
        if p.legs:
            kx, ky = min((legs.solve(p, o)[1] * (p.dir, 1) for o in p.legs), key=lambda v: v[1])
            down = lambda v: tuple(legs.turned(v, -p.lean * p.dir) + (0, legs.HIP))
            if ky < 170:                                      # sitting: it lies on the lap
                q = Shape([*q.p[:3], down((kx * .6, ky / 2 - 62)), down((kx + 40, ky - 46)), down((kx + 50, ky + 60)), down((kx - 16, ky + 66)), down((kx - 60, ky - 10)), *q.p[6:]], [1, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0], True)
            else:
                hi = max(spread(p, 190)[1], spread(p, 120)[1])
                q = Shape([*q.p[:3], down((max(88 + x, spread(p, 90)[1] + 62), 90)), down((max(84 + x, hi + 52), 196)), down((max(16, hi - 50), 212)), *q.p[6:]], q.corner, True)
        ink(c, [(4, 330), (-40, 334), (-88, 322)], 13, tone(w["apron"], -.4), 5, (0, 0), second=0)         # the strings, tied at the back
        ink(c, [(4, 322), (-40, 326), (-88, 314)], 3, "ink", 6, (.1, .1), second=0)
        ink(c, [(4, 339), (-40, 343), (-88, 331)], 3, "ink", 7, (.1, .1), second=0)
        ink(c, [(58, 104), (34, 40), (8, 0)], 15, tone(w["apron"], -.4), 5, (0, 0), second=0)
        ink(c, [(66, 98), (42, 36), (16, -4)], 3, "ink", 8, (.1, .1), second=0)
        ink(c, [(50, 108), (26, 44), (0, 2)], 3, "ink", 9, (.1, .1), second=0)
        form(c, q, w["apron"], 4.6, 6, 22)


def _back(c, p):
    w, b, t = p.wear, -5 * p.breath, p.turn
    main, top, k = w["main"], w["top"], p.n["wide"]
    crease = mix(main, "ink", .55)
    L, R = p.straight("L"), p.straight("R")
    (lx, _), (rx, _), (la, ay), (ra, _) = L["S"], R["S"], L["pit"], R["pit"]
    mid = 12 * t
    form(c, Shape([(-37 * k + mid, -110), (37 * k + mid, -110), (38 * k + mid, -20), (56 * k + mid, 16), (-56 * k + mid, 16), (-38 * k + mid, -20)], [1, 1, 0, 1, 1, 0], True), p.skin, 4.4, 3, 20)
    if p.legs and top != "coat":
        skirt(c, p)
    low = (people.HEM[top] if top != "apron" else 440) if p.legs else 900
    g = lambda y: lerp(1.1, 1.2 if top == "coat" else 1.13, clip((y - 470) / 300))
    body = Shape([(-58 + mid, -10 + b), (lx * .70, 20 + b), (lx * .92, 60 + b), (la, ay), (la * 1.02 + 6, 300), (la * 1.08, 440), (la * g(low), low), (0, low + 12), (ra * g(low), low), (ra * 1.08, 440), (ra * 1.02 - 6, 300), (ra, ay), (rx * .92, 60 + b), (rx * .70, 20 + b), (58 + mid, -10 + b)],
                 [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1], True)
    f = wash(c, body, main)
    shadow(c, f, tone(main, -1), 58, 3)
    cx = lambda y: mid - t * 24 * clip(y / 200)
    with inside(c, f):
        for i, (x, y) in enumerate(((-60, 120), (40, 210), (-30, 300))):
            ink(c, [(x + mid, y), (x + 20 + mid, y + 14), (x + 54 + mid, y + 8)], 3, crease, 14 + i, (.6, 1), .7, second=0)
        ink(c, [(-96, 96), (-74, 60), (-60, 44)], 7, tone(main, 1), 20, second=0)
        if top == "coat":                                     # the seam down the middle, the slit and the half belt
            ink(c, [(cx(30), 30), (cx(200), 200), (cx(400), 540)], 3, crease, 11, (.3, .3), second=0)
            ink(c, [(cx(400), 540), (cx(400) + 5, low + 10)], 4.2, "ink", 12, (.6, .1))
            form(c, box(cx(300) - 74, 292, 148, 32), tone(main, -.3), 3.6, 13, 7)
            for s in (-1, 1):
                form(c, ell(cx(300) + s * 56, 308, 9), "brass", 2.6, 4, 4)
        elif top in ("cardigan", "jumper"):
            ink(c, [(-170, low - 24), (0, low - 13), (170, low - 24)], 3, crease, 7, (.2, .2), second=0)
    if top == "apron":                                        # straps that cross, and a bow
        a = tone(w["apron"], -.3)
        for s in (-1, 1):
            q = [(s * 62 + mid, 6), (s * 20 + cx(120), 150), (-s * 96 * k + mid, 322)]
            ink(c, q, 21, "ink", 5 + s, (0, 0), second=0)
            ink(c, q, 14 / pen.S.line ** .5, a, 5 + s, (0, 0), second=0)
        form(c, box(la * 1.03, 316, ra * 1.03 - la * 1.03, 22), a, 3.4, 8, 5)
        for s in (-1, 1):
            form(c, Shape([(cx(320), 326), (cx(320) + s * 40, 300), (cx(320) + s * 46, 344)], [1, 0, 0], True), a, 3.4, 9, 5)
            ink(c, [(cx(320), 330), (cx(320) + s * 16, 372), (cx(320) + s * 22, 408)], 8, a, 10, (0, .3), second=0)
    line = body.line()
    for s, e in ((-1, L), (1, R)):
        x, y = e["pit"]
        ink(c, [(x, y), (x * 1.02 - s * 6, 300), (x * 1.08, 440), (x * g(low), low)], 4.8, "ink", 16 + s, (.4, .1))
    if p.legs:
        ink(c, [(la * g(low), low), (0, low + 12), (ra * g(low), low)], 4.8, "ink", 18, (.1, .1))


# ------------------------------------------------------------------ heads
def head(c, p):
    """Collar and head."""
    w = p.wear
    color = w["trim"] if w["top"] in ("jumper", "coat") else w["shirt"]
    with p.place(c):
        if p.dir:
            with people._in_head(c, p):
                with at(c, sx=p.dir):
                    _side_head(c, p)
            with pen.bent(p.spine()):
                form(c, collar_shapes(p)[0], color, 4.4, 4, 11)
        else:
            with people._in_head(c, p):
                _back_head(c, p)
            with pen.bent(p.spine()):
                form(c, collar_shapes(p)[0], color, 4.4, 4, 14)


def _side_head(c, p):
    n, skin, line = p.n, p.skin, mix(p.skin, "ink", .55)
    h, nose, ch, jaw = n["hair"], n["nose"], n["chin"], n["jaw"] * 60
    open_ = {"ah": 14, "oh": 9, "ee": 6}.get(p.mouth, 0)
    bun = n["style"] == "bun"
    if bun:
        form(c, ell(-76, -132, 50, 45, 20), h, 5, 1, 14)
        for i, v in enumerate(([(-112, -140), (-84, -162), (-48, -152)], [(-116, -120), (-80, -140), (-40, -132)])):
            ink(c, v, 3, tone(h, 1), 3 + i, second=0)
    face = Shape([(-6, -141), (52, -124), (82, -84), (84, -46), (78, -30), (92 + 8 * nose, 2), (98 + 20 * nose, 25), (92 + 14 * nose, 38), (86, 41), (91, 58), (84, 67 + open_ * .2), (89, 78 + open_), (80, 90 + open_), (84 + jaw * .3, 108 + open_ + ch), (66, 130 + open_ + ch), (26, 124 + ch * .7), (-26, 92), (-50, 66), (-96, 48), (-112, -10), (-106, -70), (-70, -122)],
                 [0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0], True)
    f = wash(c, face, skin)
    with inside(c, f):
        dark = tone(skin, -1)
        lx, _ = pen.to_light(c)
        if lx > 0:                                            # the light comes from the front: the shadow lies on cheek and jaw
            wash(c, Shape([(-140, -160), (-46, -130), (-20, -30), (-6, 50), (30, 92), (70, 108 + ch), (70, 160), (-140, 160)], [1, 0, 0, 0, 0, 1, 1, 1], True), dark)
        else:                                                 # from behind: the face itself is in shadow
            wash(c, Shape([(150, -160), (62, -130), (52, -60), (44, -20), (62, 30), (52, 80), (0, 104), (0, 160), (150, 160)], [1, 1, 0, 0, 0, 0, 1, 1, 1], True), dark)
        if n["blush"]:
            wash(c, ell(38, 38 - 5 * p.smile, 24, 15, 10), "blush", n["blush"] * (.45 + .4 * p.smile))
        if n.get("beard"):
            q = Shape([(-40, -20), (-12, 22), (22, 56), (56, 50), (90, 44), (110, 60), (110, 170), (-40, 170), (-70, 70)], [1, 0, 0, 0, 0, 1, 1, 1, 1], True)
            g = wash(c, q, h)
            with inside(c, g):
                wash(c, Shape([(-60, 40), (0, 84), (60, 110 + ch), (120, 116 + ch), (120, 180), (-60, 180)], [1, 0, 0, 1, 1, 1], True), tone(h, -1))
            ink(c, q.p[1:5], 3.4, mix(h, "ink", .6), 51, (.8, .8), second=0)
            for i in range(5):
                x = -2 + i * 19
                ink(c, [(x, 88 + i * 4), (x + 4, 108 + i * 4 + ch)], 2.8, mix(h, "ink", .5), 52 + i, (.8, 1), .8, second=0)
    pts = face.line()
    i0, i1 = 5, 172
    ink(c, pts[i0:i1], 5, "ink", 11, (.3, .3))
    if not bun:
        ink(c, pts[i1 - 4:], 5, "ink", 12, (.3, .3))
    # eye: a wedge that is open to the front
    lids = clip(p.lids, -.35, 1)
    x, y, hh = 54, -8, 19 * (1 - lids)
    if lids > .86:
        ink(c, [(x - 16, y + 2), (x + 2, y + 7), (x + 19, y + 3)], 5.2, "ink", 3, (.5, .5))
    else:
        o = Shape([(x - 19, y + 3), (x - 2, y - hh * .9), (x + 17, y - hh), (x + 21, y), (x + 15, y + 10), (x - 2, y + 10)], [1, 0, 1, 0, 1, 0], True)
        g = wash(c, o, "white")
        with inside(c, g):
            ix, iy = x + 10 + clip(p.look[0] * p.dir, -1, 1) * 6, y - 3 + clip(p.look[1], -1, 1) * 8
            c.drawPath(path(ell(ix, iy, 8, 12.5)), pen.solid("iris"))
            c.drawPath(path(ell(ix + 1, iy, 4.4, 7)), pen.solid("ink"))
        q = o.line()
        ink(c, [(x - 21, y + 3), (x - 2, y - hh * .9), (x + 18, y - hh)], 6, "ink", 5, (.6, .3))
        ink(c, [(x - 16, y + 7), (x - 1, y + 11), (x + 14, y + 10)], 2.8, line, 6, (.8, .8), second=0)
    up, worry = p.brow
    ink(c, [(x - 26, y - 34 - 12 * up + 5 * worry), (x + 2, y - 47 - 13 * up), (x + 27, y - 38 - 13 * up - 12 * worry)], n["brow"] * (1.6 if pen.S.line < 1 else 1), h if h != "hair2" else mix(h, "ink", .55), 21, (.8, .15), second=.2)
    ink(c, [(80 + 12 * nose, 26), (74 + 10 * nose, 36), (84 + 10 * nose, 38)], 3.4, "ink", 34, (.7, .6), second=0)
    if n["age"]:
        ink(c, [(66, 40), (56, 54), (58, 70)], 2.8, line, 25, (1, 1), .5 + .4 * p.smile, second=0)
        ink(c, [(x - 28, y + 2), (x - 38, y - 2)], 2.4, line, 26, (1, 1), .6, second=0)
    my = 67 + open_ * .2                                      # the mouth: a line from the lips backwards
    if open_:
        o = Shape([(88, my - 3), (88, my + open_ + 5), (66, my + open_ + 3), (58, my + 2)], [1, 1, 0, 0], True)
        form(c, o, mix("lips", "ink", .72), 3.8, 41, 0)
    elif p.mouth == "smile" or p.smile > .3:
        ink(c, [(85, my), (68, my + 2), (50, my - 11)], 4.8, "ink", 41, (.3, .5))
    else:
        ink(c, [(85, my), (70, my + 1), (58, my + (5 if p.mouth == "mm" else 2))], 4.4, "ink", 41, (.3, .7))
    # hair and ear
    if bun:
        q = Shape([(54, -126), (62, -96), (30, -84), (2, -50), (-8, -14), (-24, 8), (-46, 62), (-84, 58), (-112, 20), (-120, -40), (-108, -100), (-66, -140), (0, -154)], [1, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0], True)
        g = form(c, q, h, 5, 2, 20)
        with inside(c, g):
            for i, a in enumerate(((40, -92), (6, -56), (-20, 4), (-50, 54))):
                a = np.array(a, float)
                e = np.array((-82., -112.))
                ink(c, [a, (a + e) / 2 + (-6, -16), e], 3.2, tone(h, 1) if i % 2 == 0 else mix(h, "ink", .5), 60 + i, (.6, 1), .9, second=0)
            if n["streak"]:
                wash(c, Shape([(56, -104), (10, -132), (-60, -134), (-60, -122), (8, -112), (42, -90)], [1, 0, 1, 1, 0, 1], True), n["streak"])
    else:
        form(c, Shape([(-18, -56), (4, -50), (0, 4), (-14, 12), (-34, 44), (-60, 66), (-98, 48), (-110, -10), (-106, -56)], [1, 1, 0, 1, 0, 1, 0, 0, 1], True), h, 4.6, 2, 18)
        for i, x_ in enumerate((-92, -76, -60)):
            ink(c, [(x_, 14), (x_ + 6, 44)], 2.6, mix(h, "ink", .5), 62 + i, (.8, 1), .8, second=0)
    with at(c, -26, 12, sx=-1):
        form(c, "-14,-26 10,-34 25,-20 22,8 8,30 -12,28 z", skin, 0, 5, 6)
        ink(c, "-13,-14 -8,-28 10,-34 25,-20 22,8 8,30 -8,26", 4.4, "ink", 5, (.5, .5))
        ink(c, "2,-18 14,-16 12,4 2,14", 2.8, line, 6, second=0)
    if not bun:                                               # the cap, its peak to the front
        w = p.wear["cap"]
        form(c, Shape([(-116, -50), (-118, -104), (-74, -156), (0, -170), (66, -150), (92, -104), (90, -58), (0, -62)], [1, 0, 0, 0, 0, 0, 1, 0], True), w, 5, 1, 24)
        ink(c, [(0, -168), (-6, -120), (-12, -66)], 3, mix(w, "ink", .5), 72, (1, 1), .8, second=0)
        form(c, Shape([(60, -74), (110, -70), (146, -46), (138, -36), (96, -48), (58, -50)], [1, 0, 0, 0, 0, 1], True), tone(w, -.35), 4.6, 2, 7)


def _back_head(c, p):
    n, skin, h, t = p.n, p.skin, p.n["hair"], p.t
    up = clip(-p.nod, 0, 1)                                   # looking up: the head tips back, the crown comes towards us
    for s in (-1, 1):
        with at(c, s * (94 - 10 * (s * t < 0) * abs(t)) + 8 * t, 12 - 16 * up, sx=s):
            form(c, "-14,-26 10,-34 25,-20 22,8 8,30 -12,28 z", skin, 0, 5, 6)
            ink(c, "-9,-24 10,-34 25,-20 22,8 8,30 -7,27", 4.4, "ink", 5, (.5, .5))
    q = people._skull(p, .02) * (.98, .92)
    if abs(t) > .3:                                           # a cheek and the tip of the nose behind the edge of the head
        s = 1 if t > 0 else -1
        form(c, Shape([(s * 60, -70), (s * 100, -40), (s * 104, 0), (s * (112 + 12 * n["nose"]), 26), (s * 104, 44), (s * 98, 66), (s * 60, 78)], [1, 0, 0, 0, 1, 0, 1], True), skin if not n.get("beard") else mix(skin, h, .5), 4.6, 9, 14)
    face = Shape(q, None, True)
    if n["style"] == "bun":
        hair = Shape(np.minimum(people._skull(p, .07) - (0, 8 + 6 * up), (400, 104)), None, True)
        g = form(c, hair, h, 5, 2, 30)
        by = -96 + 60 * up
        with inside(c, g):
            for i, (x, y) in enumerate(((-88, -30), (-74, 50), (-34, 92), (10, 100), (48, 84), (80, 40), (92, -40))):      # all combed up to the bun
                a, e = np.array((x, y), float), np.array((6. - 12 * t, by))
                ink(c, [a, (a + e) / 2 + (x * .10, 4), e], 3.2, tone(h, 1) if i % 2 == 0 else mix(h, "ink", .5), 60 + i, (.6, 1), .9, second=0)
            if n["streak"]:
                wash(c, Shape([(-60, -120), (-20, by - 10), (-8, by - 26), (-36, -140)], [1, 0, 1, 1], True), n["streak"])
        form(c, ell(-14 * t, by - 26, 60, 52), h, 5, 1, 16)
        for i, v in enumerate(([(-42, 6), (-6, -18), (34, 0)], [(-44, -14), (-4, -38), (36, -20)], [(-30, 24), (2, 8), (28, 20)])):
            ink(c, np.array(v) + (-14 * t, by - 26), 3, tone(h, 1), 3 + i, second=0)
        return
    face = Shape(np.minimum(q, (400, 88 - 14 * up)), None, True)               # short hair down to the nape; the neck begins under it
    f = form(c, face, h, 5, 11, 30)
    with inside(c, f):
        for i in range(8):
            x = (i - 3.5) * 22
            ink(c, [(x, 34), (x * .97, 66 - 14 * up)], 3, mix(h, "ink", .5), 52 + i, (.8, 1), .8, second=0)
    w = p.wear["cap"]
    y = 30 * up
    cap = Shape([(-108, -34 + y), (-108, -104), (-60, -158 + y * .4), (6, -168 + y * .5), (72, -154 + y * .4), (108, -100), (108, -34 + y), (56, -26 + y), (0, -24 + y), (-56, -26 + y)], [1, 0, 0, 0, 0, 0, 1, 0, 0, 0], True)
    form(c, cap, w, 5, 1, 26)
    ink(c, [(-6 * t, -166 + y * .5), (4 - 10 * t, -110 + y * .6), (-6 * t, -66 + y)], 3, mix(w, "ink", .5), 72, (1, 1), .8, second=0)
    form(c, Shape([(-34 - 8 * t, -27 + y), (-26 - 8 * t, -56 + y), (0 - 8 * t, -66 + y), (26 - 8 * t, -56 + y), (34 - 8 * t, -27 + y)], [1, 0, 0, 0, 1], True), h, 4, 3, 6)       # the opening above the strap
    form(c, ell(-6 * t, -160 + y * .75, 10, 7), tone(w, -.35), 3.4, 4, 3)
