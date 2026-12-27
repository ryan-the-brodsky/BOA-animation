"""Dust, bits and what a gust drives, painted with the brush. For films whose places are painted (toon/gouache.py): there the flat shapes of effects.py and airs.py look like cut paper.

effects.py calls this by itself when FILM/look.json is like "cartoon". In a row: "brush": false for the flat shapes, true for the brush in any film.
"colour" is the side towards the lamp, "dark" the side away from it, "line" the few short ink lines (usual: a step darker than dark; "" for none). Take them from the painting:
python3 scripts/night/puffs.py FILM PLACE x,y  says which ones lie there.

A cloud is one burst of dry strokes along the surface, then lumps, each a few round pulls of the brush. At the end the brush runs dry, and what is left are hairs in the air: it never just gets smaller."""
import math

import numpy as np
import skia as sk

LAMP = -.55, -.83                                              # where the light comes from, as in the look (assets/kit/style.py)


def _toon():
    from toon import gouache
    return gouache


def ink_of(e):
    """The ink of an effect: what the row says, else a step darker than its dark side."""
    return (e.said["line"] or None) if "line" in e.said else _toon().mix(e.row["dark"], "2b1a1c", .42)


def pull(c, p, w, colour, dry=.35, seed=0, taper=(.1, .3), hairs=0., a=1.):
    """One pull of the brush through points: the stroke() of toon/gouache.py with the same bristles, but it goes round a narrow bend without corners.
    dry: 0 full of paint, 1 it scratches. taper: how much of the start and of the end gets thin. hairs: a second tone, for paint is never quite mixed."""
    G, d = _toon(), np.hypot(*np.diff(p, axis=0).T)
    s = np.r_[0, np.cumsum(d)]
    long = s[-1]
    if long < 1 or w <= 0:
        return
    n = int(min(40, max(8, long / max(.14 * w, 3))))
    u = np.linspace(0, long, n)
    x, y, t = np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1]), u / long
    tx, ty = np.gradient(x), np.gradient(y)
    r = w / 2 * (1 + .09 * np.sin(5.3 * t + 1.7 * seed) + .05 * np.sin(17. * t + .7 * seed)) / (np.hypot(tx, ty) + 1e-9)
    for k, v in zip(taper, (t, 1 - t)):
        if k:
            r = r * np.clip(v / k, .04, 1) ** .7
    side = 1 if seed % 2 else -1
    P, T = np.empty((2 * n, 2)), np.empty((2 * n, 2))
    P[0::2], P[1::2] = np.stack([x + ty * r * side, y - tx * r * side], 1), np.stack([x - ty * r * side, y + tx * r * side], 1)
    T[0::2], T[1::2] = np.stack([t * 768, 0 * t], 1), np.stack([t * 768, 0 * t + 96], 1)
    v = sk.Vertices(sk.Vertices.kTriangleStrip_VertexMode, [sk.Point(*q) for q in P.tolist()], [sk.Point(*q) for q in T.tolist()])
    for level, kind, col, k in ((round(5 * min(1., max(0., dry))), seed % 5, colour, a), (5, seed // 5 % 5, G.mix(colour, "3c2446" if seed % 3 else "fff0d0", .16), a * hairs)):
        if k > 0:
            c.drawVertices(v, sk.Paint(AntiAlias=True, Color=int(col, 16) | int(round(255 * min(1., k))) << 24, Shader=G._bristle(level, kind).makeShader(sk.TileMode.kClamp, sk.TileMode.kClamp, G.SOFT)))


def arc(x, y, r, a, b, flat=1., n=14):
    """Points of an arc from angle a to b in degrees, 0 to the right and 90 downwards."""
    t = np.radians(np.linspace(a, b, n))
    return np.stack([x + r * np.cos(t), y + r * flat * np.sin(t)], 1)


def blob(x, y, r, rng, n=9, rough=.09):
    """A round spot that no compass has drawn."""
    t = np.arange(n) / n * 2 * math.pi + rng.uniform(0, 6.28)
    d = r * (1 + rng.uniform(-rough, rough, n))
    p = np.stack([x + d * np.cos(t), y + d * np.sin(t)], 1)
    m = (p + np.roll(p, -1, 0)) / 2
    o = sk.Path().moveTo(*map(float, m[-1]))
    for u, v in zip(p, m):
        o.quadTo(*map(float, u), *map(float, v))
    o.close()
    return o


def fill(c, path, colour, a=1.):
    c.drawPath(path, sk.Paint(AntiAlias=True, Color=int(colour, 16) | int(round(255 * min(1., max(0., a)))) << 24))


def lump(c, x, y, r, wet, turn, seed, light, dark, line=None, curl=True):
    """One round lump of dust: its body, a dark pull on the side away from the lamp, light ones towards it. wet: 1 fresh paint, 0 the brush is empty and nothing is left."""
    G, rng = _toon(), np.random.default_rng(seed)
    mid, dry, to, long = G.mix(light, dark, .45), .20 + .72 * (1 - wet), math.degrees(math.atan2(LAMP[1], LAMP[0])), .45 + .55 * wet      # the drier, the shorter
    s = lambda p, w, col, d, k, t=(.10 + .25 * (1 - wet), .30 + .25 * (1 - wet)): pull(c, p, w, col, d, int(seed) % 9973 + k, t, .35)
    if wet > .62:
        fill(c, blob(x, y, r * .86, rng), mid)
    for k in range(2):                                         # the body in two pulls, so that it has hairs at its edge and not the edge of a coin
        u = to + 95 + 180 * k + rng.uniform(-20, 20) + .3 * turn
        if wet > .18 + .2 * k:
            s(arc(x, y, r * (.47 + .22 * (1 - wet)), u - 105 * long, u + 105 * long), r * (.92 - .45 * (1 - wet)), mid, dry, 10 + k, (.10 + .3 * (1 - wet), .3 + .3 * (1 - wet)))
    a, b = to + 178 + rng.uniform(-22, 22), to + rng.uniform(-20, 20) + .2 * turn
    s(arc(x, y, r * .76, a + 74 * long, a - 82 * long), r * rng.uniform(.38, .50), dark, dry, 1)
    if wet > .12:
        s(arc(x, y, r * .78, b - 78 * long, b + 70 * long), r * rng.uniform(.36, .50), light, dry * .85, 2, (.16, .42))
        if wet > .5:
            s(arc(x, y, r * .45, b - 58, b + 40), r * .34, G.mix(light, mid, .30), dry + .22, 3, (.2, .5))
    if curl and wet > .45:                                     # dust rolls
        u = 1.6 * turn + rng.uniform(0, 360)
        s(arc(x - .06 * r, y + .02 * r, r * .30, u, u + 170), r * .17, G.mix(dark, mid, .25), .35, 4)
    if line and wet > .5:
        u = to + 180 + rng.uniform(-34, 44)
        s(arc(x, y, r * .97, u - rng.uniform(28, 40), u + rng.uniform(24, 38)), max(r * .075, 1.2), line, .25, 5)


def dust(e, c, i):
    """It bursts from a surface, stands, dries up. (x, y) lies on the surface, size: how wide in heads."""
    G, q, (x, y) = _toon(), e.row, e.row["at"]
    light, dark, line, fine = q["colour"], q["dark"], ink_of(e), e.head / 115
    R, last, seed = q["size"] * e.head / 2, max(int(q["frames"]) // 2 - 1, 4), e.seed % 9973
    grown = (.55, .86, .98, 1.03)[i] if i < 4 else 1.03 + .10 * (i - 3) / last
    n = int(min(q["amount"], round(3 + q["size"])))            # a small one has few lumps, or it is a crumb
    r, late, a = np.random.default_rng(e.seed), (i - .26 * last) / (.76 * last), float(q.get("alpha", 1.))      # late, 0: it begins to dry, 1: gone
    go, ground = max(0., late), y - min(4., .05 * R)
    layer = a < 1 and c.saveLayer(None, sk.Paint(Alphaf=a))
    if i < 3:                                                  # the burst: the air goes out along the surface before there is any cloud
        far, thin = (1.12, 1.5, 1.72)[i], (0., .40, .74)[i]
        for j in range(6 + n):
            side = 1 if j % 2 else -1
            up = math.radians(r.uniform(2, 14) if j % 3 else r.uniform(18, 66))
            u, w = np.array([side * math.cos(up), -math.sin(up)]), R * r.uniform(.07, .15) * (1 - .5 * thin)
            f0, f1 = R * far * (.22 + .62 * thin), R * far * r.uniform(.66, 1.05) * (1 if j % 3 else .74)
            if f1 > f0 + w:
                p = np.array([x, ground]) + u * np.linspace(f0, f1, 10)[:, None]
                p[:, 1] += .05 * R * np.linspace(0, 1, 10) ** 2       # it bends down again
                pull(c, p, w, (light, G.mix(light, dark, .5), light, dark)[j % 4], .34 + .5 * thin, seed + j, (.12, .5), .3)
    if late < .85:                                             # the belly of the cloud, painted along the surface: it sits there, it does not stand on balls
        for v in range(4):
            side, w = 1 if v % 2 else -1, R * r.uniform(.20, .30)
            p = np.stack([x + side * R * np.linspace(-.2, r.uniform(.98, 1.22) * grown, 14), ground - w * .40 - R * .06 * (v // 2) - R * .04 * np.sin(np.linspace(0, 3.1, 14))], 1)
            pull(c, p, w, G.mix(dark, light, .10 + .12 * (v // 2)), .30 + .6 * go, seed + 80 + v, (.1, .55), .3)
    lumps = []                                                 # x and y in halves of its width, how large, how long it lives (0 to 1), whether it rolls in front
    for j in sorted(range(n), key=lambda j: -abs(j - (n - 1) / 2)):       # the crown, from the sides to the middle. No two of a size
        w = math.pi * (1.04 + .92 * (j + .5 + r.uniform(-.24, .24)) / n)
        lumps.append((math.cos(w) * r.uniform(.54, .70), .10 + math.sin(-w) * r.uniform(.30, .50), r.uniform(.27, .44) * (4.6 / n) ** .3, r.uniform(), 0))
    lumps.insert(max(1, n - 1), (r.uniform(-.16, .16), .30, r.uniform(.40, .48), .6, 0))      # and the middle of it
    for j in range(2 + (n > 4) + (n > 6)):                     # what rolls out along the surface, more of it at the ends
        side = (1 if j % 2 else -1) * r.uniform(.66, .88) if j < 2 else r.uniform(-.5, .5)
        lumps.append((side, None, r.uniform(.16, .30), r.uniform(0, .8), 1))
    for j, (px, py, k, own, front) in enumerate(lumps):
        wet = 1 - min(1., max(0., (i / last - .20 - .28 * own) / .57))      # each one begins to dry when it likes
        if wet <= .05 or i == 0 and not front and j % 2:       # in the first drawing it is not all there
            continue
        k *= R * (.55 + .45 * grown if i else .72) * (.80 + .20 * wet)
        px, py = x + R * px * (grown + .22 * go), ground - (k * .62 if py is None else max(R * py * (grown + .10 * go), k * .58)) - R * go * (.05 if front else .22) * (1.5 - .7 * own)
        lump(c, px, py, k, min(1., wet), (1 if px > x else -1) * 14. * i, e.seed % 100003 + 31 * j, light, dark, line if k > 7 * fine and j % 3 != 1 else None, j % 3 == 0 and k > 9 * fine)
    for j in range(int(5 + 2.2 * q["size"])):                  # crumbs that fly out of it and fall
        side, far, high, big = r.choice((-1, 1)), r.uniform(1.0, 1.75) * R, r.uniform(.45, 1.3) * R, r.uniform(.016, .034) * R
        t = (i + 1) / r.uniform(5, 11)
        if t < 1:
            p = np.array([(x + side * far * v ** .8, ground - high * 4 * v * (1 - v)) for v in np.maximum(0, t - (1 - np.linspace(0, .55, 9)) / 8)])
            pull(c, p, max(big * 2 * (1 - .5 * t), 1.6 * fine), dark if j % 3 == 0 else light, .3, seed + 50 + j, (.5, .2))
    if layer:
        c.restore()


def shaving(r, rng):
    """A curl from a pencil sharpener: (the outside, the inside, its coloured rim)."""
    a0, a1 = rng.uniform(150, 190), rng.uniform(330, 372)
    out, inn = arc(0, 0, r, a0, a1, .82), arc(.10 * r, .20 * r, r * rng.uniform(.52, .66), a0 + 8, a1 - 8, .80)
    mid = len(out) * 3 // 5
    return np.vstack([out, inn[::-1]]), np.vstack([out[mid:], inn[mid:][::-1]]), out


def bits(e, c, i):
    """Something small falls from "at" and stays lying on "floor". "like": "shavings" for curls of a pencil among the crumbs."""
    from .effects import METRE
    G, q, (x, y), m = _toon(), e.row, e.row["at"], e.head * METRE
    r, light, dark, line = np.random.default_rng(e.seed), q["colour"], q["dark"], ink_of(e)
    fine = e.head / 115
    ground, curls = float(q.get("floor", y + 1.2 * m)), q.get("like") == "shavings"
    done = []
    for j in range(int(q["amount"])):
        side, start, late, away, spin, tilt = r.uniform(-.5, .5), r.uniform(-.5, .5), r.uniform(0, 5), r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0, 360)
        large = curls and j % 3 == 0
        big = e.head * (r.uniform(.060, .100) if large else r.uniform(.020, .044))
        own, t = np.random.default_rng(e.seed + 71 * j), (i - late) / 12
        if t < 0:
            continue
        end = 1.7 if large else 3.                             # a curl sinks, a crumb falls
        down = end ** 2 / 9.81 * math.log(math.cosh(min(9.81 * t / end, 50))) * m
        top, low = y + start * q["size"] * e.head, ground + away * .12 * e.head
        sink = min(1., down / max(low - top, 1))
        px = x + side * q["size"] * e.head + (q["slant"] + .35 * side) * .5 * m * sink + (.05 * m * math.sin(9 * t + tilt) * (1 - sink) if large else 0)
        done.append((top + down >= low, min(top + down, low), px, big, tilt + (spin * 700 * t if top + down < low else spin * 160), large, own, j))
    for lies, py, px, big, turn, large, own, j in sorted(done, key=lambda v: (not v[0], v[1])):
        c.save()
        c.translate(px, py)
        if lies:                                               # it sits on the ground, not above it
            c.save()
            c.scale(1, .34)
            fill(c, blob(.25 * big, big * .9, big * (.95 if large else 1.15), own, 7), line or dark, .30)
            c.restore()
            c.scale(1, .62)
        c.rotate(turn)
        if large:
            whole, inside, rim = shaving(big, own)
            if not lies:
                c.scale(1, .45 + .55 * abs(math.cos(math.radians(1.7 * turn))))
            fill(c, sk.Path().addPoly([sk.Point(*map(float, v)) for v in whole], True), light)
            fill(c, sk.Path().addPoly([sk.Point(*map(float, v)) for v in inside], True), dark)
            if line:
                pull(c, rim, max(.13 * big, 1.2 * fine), line, .2, j, (.1, .2))
        else:
            n = 4 + j % 2
            t = np.arange(n) / n * 6.283 + own.uniform(-.35, .35, n)
            p = np.stack([np.cos(t) * own.uniform(.75, 1.25, n) * 1.25, np.sin(t) * own.uniform(.7, 1.1, n) * .8], 1) * big * .62
            o = sk.Path().addPoly([sk.Point(*map(float, v)) for v in p], True)
            fill(c, o, light if j % 4 else dark)
            if big * .62 > 3 * fine:                         # its shaded side
                half = p.copy()
                half[: n // 2] *= .15
                fill(c, sk.Path().addPoly([sk.Point(*map(float, v)) for v in half], True), dark)
        c.restore()


def gust(e, c, i):
    """Leaves or sheets of paper that lift, run, turn over and settle. The way they go is that of airs.py; here they are painted."""
    from .airs import LEAF, SHEET
    G, q, g = _toon(), e.row, e.ground
    X, D, H, T, V = g.at(i)
    light, dark, line, fine = q["colour"], q["dark"], ink_of(e), e.head / 115
    tones = [light, G.mix(light, dark, .22), light, G.mix(light, dark, .40)] if g.paper else [light, dark, G.mix(light, "e0b050", .5), G.mix(light, dark, .5)]
    x0, _, x1, _ = q["area"]
    outline = SHEET if g.paper else LEAF
    c.save()
    c.clipRect(sk.Rect.MakeLTRB(x0, g.eye, x1, q["area"][3] + 4 * e.head))
    for j in np.argsort(-D):
        m = g.near / D[j] / g.high                             # points for a metre there
        x, y = g.mid + X[j] * m, g.eye + g.near / D[j]
        s = g.big[j] * m * q["size"]
        if x < x0 - 3 * s or x > x1 + 3 * s or s < 1.2 * fine:
            continue
        if q.get("deep"):                                      # something on the ground stands before it
            far, one, wide = q["deep"]
            k = far.shape[1] / wide
            if far[int(min(max(y - H[j] * m, 0) * k, far.shape[0] - 1)), int(min(max(x, 0) * k, far.shape[1] - 1))] < one / m - .3:
                continue
        (a, b, k), flat, rng = T[j], min(.62, .30 + .10 / D[j]), np.random.default_rng(e.seed + 53 * int(j))
        wob = np.stack([outline[:, 0], outline[:, 1], 0 * outline[:, 0]], 1)
        wob[:, :2] += rng.uniform(-.07, .07, (len(outline), 2))      # nobody has cut it with a ruler
        P = wob
        P[:, 2] = (g.curl[j] * .62 if g.paper else .16) * outline[:, 0] ** 2 * (1 if g.paper else -.6)
        for u, (p, w) in ((k, (1, 2)), (b, (0, 2)), (a, (0, 1))):
            v = P.copy()
            v[:, p], v[:, w] = P[:, p] * math.cos(u) - P[:, w] * math.sin(u), P[:, p] * math.sin(u) + P[:, w] * math.cos(u)
            P = v
        P[:, 2] -= P[:, 2].min()
        lift, up = H[j] * m, min(1., H[j] / .06)
        w = np.stack([np.linspace(x - s * (.85 + .3 * up), x + s * (1.05 + .2 * up), 10), y + s * flat * .10 + .04 * s * np.sin(np.linspace(0, 5, 10))], 1)
        pull(c, w, s * flat * (.80 + .2 * up), q.get("shade", "1c2233"), .15 + .55 * up, int(j), (.12, .30), 0, (.34 + .10 * up) * max(.3, 1 - H[j] / .9))      # its shadow on the ground
        Q = np.stack([x + s * P[:, 0], y - lift - s * P[:, 2] * .9 + s * flat * P[:, 1]], 1)
        back = math.cos(b) * math.cos(k) < 0
        face = G.mix(tones[g.tone[j]], dark, .55) if back else tones[g.tone[j]]
        o = sk.Path()
        if g.paper:
            o.addPoly([sk.Point(*map(float, v)) for v in Q], True)
        else:
            o.moveTo(*map(float, Q[0]))
            for u in range(1, 10):
                z = Q[u] if u == 5 else (Q[u] + Q[u + 1]) / 2
                o.quadTo(*map(float, Q[u]), *map(float, z))
            o.close()
        fill(c, o, face, q["alpha"])
        c.save()
        c.clipPath(o, True)
        if g.paper:                                            # the part that bends away lies in the shade, and the brush has gone along the sheet
            mid = [(Q[1] + Q[6]) / 2, (Q[2] + Q[5]) / 2, (Q[3] + Q[4]) / 2, (Q[0] + Q[7]) / 2]
            high = np.linalg.norm(Q[2] - Q[5])
            far_ = g.curl[j] > 0
            pull(c, np.linspace(*((mid[1], mid[2]) if far_ else (mid[3], mid[0])), 10), high * 1.25, dark, .45, int(j) + 7, (.05, .05), .3, .75)
            p = np.linspace(mid[3] * .85 + mid[0] * .15, mid[1], 10) if far_ else np.linspace(mid[2] * .85 + mid[1] * .15, mid[0], 10)
            pull(c, p, high * .55, G.mix(face, "ffffff", .30), .62, int(j) + 8, (.05, .25), 0, .8)
        else:
            pull(c, np.linspace(Q[1], Q[5], 10) + (Q[8] - Q[3]) * .18, np.linalg.norm(Q[3] - Q[8]) * .45, G.mix(face, dark, .5), .45, int(j) + 7, (.1, .2), 0, .8)
        c.restore()
        if line and s > 5 * fine:                              # ink on one edge only, or along the middle of a leaf
            pull(c, np.linspace(Q[4], Q[7], 12) if g.paper else np.linspace(Q[0], Q[5], 10), max(.07 * s, 1.3 * fine), line, .3, int(j) + 9, (.1, .25))
    c.restore()


DRAW = dict(dust=dust, bits=bits, gust=gust)


# ------------------------------------------------------------------ colours from the painting
def colours(near, lamp="ffe0b0", shadow="2c2140"):
    """Two colours for dust in a painted place: (the side towards the lamp, the side away from it). near: the paint around it, rows of r, g, b.
    Dust is what lies there, in the air: so its shade is the ground itself, its light the lightest paint nearby with a little of the lamp, and it stands out from both."""
    a = np.asarray(near, float).reshape(-1, 3)
    grey = a @ [.3, .59, .11]
    some = lambda lo, hi: a[(grey >= np.percentile(grey, lo)) & (grey <= np.percentile(grey, hi))].mean(0)
    rgb = lambda v: np.array([int(v[i:i + 2], 16) for i in (0, 2, 4)], float)
    much = lambda v: float(v @ [.3, .59, .11])
    ground, light, dark = some(35, 65), some(80, 97), some(12, 45)
    light = light + (rgb(lamp) - light) * .30
    want = min(236., max(much(ground) + 80, much(light)))      # lighter than the ground, never whiter than the lamp
    for _ in range(16):
        if much(light) < want:
            light = light + (rgb(lamp) - light) * .12
    dark, want = dark + (rgb(shadow) - dark) * .10, .55 * much(light)
    if abs(want - much(ground)) < 10:                          # as dark as the ground it would be a hole in the cloud
        want = much(ground) + (12 if much(light) - much(ground) > 60 else -12)
    if much(dark) < want:                                      # its shade is thin: light comes through
        dark = dark + (light - dark) * (want - much(dark)) / max(much(light) - much(dark), 1)
    elif much(light) - much(dark) < 48:
        dark = dark * want / max(much(dark), 1)
    return tuple("%02x%02x%02x" % tuple(int(min(255, max(0, round(v)))) for v in q) for q in (light, dark))


def _from_place(home, name, at, size=3., state=None):
    from . import by, film
    by.film(home)
    p, k = film.Place(home, name), .25
    s = sk.Surface(round(p.w * k), round(p.h * k))
    c = s.getCanvas()
    c.scale(k, k)
    for n, _ in p.layers:
        c.save()
        p.draw[n](c, dict(state or {}))
        c.restore()
    a = s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)
    r = max(6, size * p.head * .6 * k)
    x, y = at[0] * k, at[1] * k
    part = a[max(0, int(y - r)): int(y + .5 * r) + 1, max(0, int(x - 1.2 * r)): int(x + 1.2 * r) + 1]
    return colours(part[part[..., 3] > 200][:, :3], p.light["warm"], p.light["shadow"])


if __name__ == "__main__":
    import json
    import sys
    from pathlib import Path
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from night import puffs
    a = sys.argv[1:]
    light, dark = puffs._from_place(Path(a[0]), a[1], [float(v) for v in a[2].split(",")], float(a[3]) if len(a) > 3 else 3., json.loads(a[4]) if len(a) > 4 else None)
    print(f'"colour": "{light}", "dark": "{dark}"')
