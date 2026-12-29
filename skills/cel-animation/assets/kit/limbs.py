"""Whole arms. A hand always belongs to somebody, so it is only ever drawn together with its sleeve, elbow and shoulder.

You do not call this file. You tell a Person what an arm does (see people.py) and the arm is drawn exactly once:

    p.arm("R", "point", touch=(1200, 640))        # the arm on the VIEWER'S right; the fingertip lands on that point of the picture
    p.arm("L", "hold", touch=(700, 800), held=cup, aim=90, rests=True)

"L" and "R" are always the viewer's left and right. In side view (view="right" or "left") the arms are called "near" and "far"; the far one lies behind the body.
hand      open flat relaxed point fist pinch hold, and for things: tumbler stem cup pen press pressed lever receiver edge tray rest over shake knock (each explained in hands.py)
touch     where the hand touches: the fingertip of point, the tips of pinch, the middle of what hold holds, under the fingers of flat. In the coordinates in which the person stands
wrist     instead of touch: where the wrist is
elbow     leave it out: it is worked out from the length of the arm, down and away from the body. "in" takes the other solution, a point (x, y) sets it by hand.
          If it flips to the other side in the middle of a movement, let the hand travel in an arc further away from the shoulder: arc() in timing.py
palm      True: we see the palm. False: the back. Leave it out: a hand in front of its owner shows its back, an open hand away from the body its palm
aim       direction of the fingers in the picture, in degrees: 0 up, 90 right, 180 down, -90 left. Leave it out: the fingers follow the forearm
bend      instead of aim: how far the wrist is bent, in degrees
swing     instead of touch or wrist: (upper arm, forearm) as angles, 0 hanging, 90 straight forward (side view) or out to the side (front and back view)
held      a function(c) that draws the thing in the hand, upright, with (0, 0) at the middle of the grip. Only a pen turns with the hand
between   instead of held: a function(c) that draws the thing where it is in the picture, for example a sheet that both hands hold. Each hand draws its own half of it
rests     True: hand and forearm lie on something: they get a contact shadow
behind    True: the arm is on the far side of the body and is painted before it
to, t     on the way to another hand: t from 0 to 1

What can go wrong is written to LOG, and gate.py reads it: an elbow outside the picture, a hand that cannot reach, a wrist bent too far, a sleeve that is missing."""
import contextlib
import math
import numpy as np
import hands
import legs
import pen
from pen import Shape, ink, wash, shadow, tone, inside, path, at
from timing import clip

LOG = []                                                      # one line for every arm and every body of the frame that is being drawn
AFTER = [None]                                                # the gate puts a function here, to see whether an arm is painted over later
CLOTH = (51, 43, 41, 30)                                      # half the thickness of a sleeve: shoulder, elbow (upper arm), elbow (forearm), wrist
SKIN = (42, 35, 35, 25)                                       # the same for a bare arm


def _unit(a, b):
    x, y = b[0] - a[0], b[1] - a[1]
    d = math.hypot(x, y) or 1e-9
    return np.array((x / d, y / d))


def solve(S, W, up, fore, out, elbow=None, aim=None):
    """The elbow between shoulder and wrist. out is 1 for the viewer's right arm, -1 for the left. aim: where the fingers point.
    Returns elbow, wrist, and a note if the hand cannot get there."""
    S, W = np.array(S, float), np.array(W, float)
    d, note = math.hypot(*(W - S)), ""
    if elbow is not None and not isinstance(elbow, str):
        E = np.array(elbow, float)
        a, b = math.hypot(*(E - S)) / up, math.hypot(*(W - E)) / fore
        return E, W, "" if .5 < a < 1.2 and .5 < b < 1.2 else f"with the elbow you gave, the {'upper arm' if not .5 < a < 1.2 else 'forearm'} is much too {'long' if max(a, b) > 1.2 else 'short'}"
    if d > (up + fore) * 1.08:
        note = "it cannot reach that far; bring the person or the goal nearer"
        W, d = S + (W - S) * (up + fore) * 1.08 / d, (up + fore) * 1.08
    k = max(1., d / (up + fore) / .992)                       # a long reach pulls the arm out by a few per cent
    up, fore = up * k, fore * k
    d = max(d, abs(up - fore) + 8, 60)
    u = _unit(S, W)
    x = (d * d + up * up - fore * fore) / (2 * d)
    h = math.sqrt(max(0, up * up - x * x))
    a, b = (S + u * x + np.array((-u[1], u[0])) * h * s for s in (1, -1))
    bent = lambda p: 0 if aim is None else abs((aim - math.degrees(math.atan2(W[0] - p[0], p[1] - W[1])) + 180) % 360 - 180)
    ease_ = lambda p: (p[1] + .75 * out * p[0]) / 120 - max(0, bent(p) - 40) / 20       # elbows hang down and stand away from the body, and no wrist likes to bend
    e, f = (a, b) if ease_(a) > ease_(b) else (b, a)
    if elbow == "in":
        return f, W, note
    # Seen from the front, a bent arm comes towards us and looks shorter. So the elbow may sink towards the ribs, as far as the forearm allows
    a, best = math.atan2((e[0] - S[0]) * out, e[1] - S[1]), e
    if a > .35:
        for i in range(1, 41):
            t = i / 40
            z = .35 + (a - .35) * (1 - .62 * t)
            m = S + np.array((out * math.sin(z), math.cos(z))) * up * (1 - .32 * t)
            if not .70 * fore < math.hypot(*(W - m)) < 1.06 * fore or bent(m) > max(60, bent(e)):
                break
            best = m
    return best, W, note


def pose(p, side, hand="relaxed", touch=None, wrist=None, elbow=None, palm=None, aim=None, bend=0., to=None, t=1., swing=None, **_):
    """Work out one arm of a person in the person's own coordinates: shoulder, elbow, wrist, angle of the hand, which side of it we see."""
    out = 1 if side == "R" else -1
    j = p.shoulder(side)
    own, d_ = p.own(side), p.dir
    if d_:                                                    # in side view elbows lie behind the arm, on the side of the back
        out = -d_
    if elbow is not None and not isinstance(elbow, str):
        elbow = p.inward(elbow)
    goal = touch if touch is not None else wrist
    q = p.inward(goal) if goal is not None else np.array(j["S"]) + (out * 22, (p.up + p.fore) * .985)
    if goal is None and d_ and swing is None:
        swing = (-3, 9) if side == "near" else (5, 17)
    if swing is not None:                                     # upper arm and forearm by their angles
        s, (a, b) = (d_ or out), np.radians(swing)
        E0 = np.array(j["S"]) + p.up * np.array((math.sin(a) * s, math.cos(a)))
        q = E0 + p.fore * np.array((math.sin(b) * s, math.cos(b)))
    if palm is None:
        front = abs(q[0]) < 175 and -330 < q[1] < 480 and touch is not None
        palm = hand == "open" and not front
        if d_:                                                # hanging arms turn their palms to the thighs: near we see the back of the hand, far the palm
            palm = side == "far"
        elif p.view == "back":
            palm = not (hand == "open" and not front)
        palm = hands.side(to, hands.side(hand, palm)) if to else hands.side(hand, palm)
    d = hands.look_up(hand, palm)
    if to:
        d = hands.blend(d, hands.look_up(to, palm), t)
    m = hands.mirrored(own, palm)
    raise_ = clip((j["S"][1] - q[1]) / (p.up + p.fore))       # a raised arm lifts its shoulder
    S = np.array(j["S"]) + (-out * 12 * raise_, -34 * raise_)
    W, note, g = np.array(q, float), "", np.array(d["grip"]) * (m, 1) * p.hand
    for _i in range(24):                                      # the hand hangs on the forearm, the forearm on the hand: a few rounds settle it
        if swing is not None:
            E, w, note = E0, q, ""
        elif d_ and elbow is None:
            E, w, ok = legs.joint(S, W, p.up, p.fore, d_)
            note = "" if ok else "it cannot reach that far; bring the person or the goal nearer"
        else:
            E, w, note = solve(S, W, p.up, p.fore, out, elbow, aim)
        fore = math.degrees(math.atan2(w[0] - E[0], E[1] - w[1]))
        turn = bend if aim is None else (aim - fore + 180) % 360 - 180
        over, turn = abs(turn) > 80, clip(turn, -80, 80)
        if touch is None:
            break
        a = math.radians(fore + turn)
        W = W * .4 + .6 * (np.array(q) - (g[0] * math.cos(a) - g[1] * math.sin(a), g[0] * math.sin(a) + g[1] * math.cos(a)))
    if over:
        note = note or "the wrist is bent more than 80 degrees; move the elbow or change aim"
    return dict(side=side, out=out, own=own, palm=palm, d=d, S=S, E=E, W=w, angle=fore + turn, turn=turn, note=note, top=np.array(j["top"]), slope=j["slope"], pit=np.array(j["pit"]) - (0, 26 * raise_), grip=g, name=hand)


def _curve(a, b, c, d, n=16):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d


def _spin(v, deg):
    """A vector turned clockwise."""
    a = math.radians(deg)
    return np.array((v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)))


def _outline(q, r, wrist=0.):
    """The edges of an arm. A is the edge that carries on the line of the shoulder, B the one that starts in the armpit. wrist: how far a bare wrist is bent."""
    S, E, W = q["S"], q["E"], q["W"]
    r0, r1, r2, r3 = r
    u, v, z = _unit(S, E), _unit(E, W), q["out"]
    nA = np.array((u[1], -u[0])) * z
    o = u - v
    bent = math.hypot(*o)
    o = o / bent if bent > .15 else nA
    nu = np.array((-u[1], u[0]))
    nu = nu if nu @ o >= 0 else -nu
    nv = np.array((-v[1], v[0]))
    nv = nv if nv @ o >= 0 else -nv
    L, M = math.hypot(*(E - S)), math.hypot(*(W - E))
    outer = nA @ nu > 0                                       # is the shoulder's edge the outside of the elbow?
    # from the collar over the shoulder to a point on the upper arm, in one stroke
    P = S + nA * r0 * .97 + u * min(96, L * .5)
    d, top = np.array(q["slope"], float), q["top"]
    s = d @ u
    if s < -.1 and z * u[0] > -.05:                           # arm thrown up: the shoulder meets it in a corner
        k = d[0] * u[1] - d[1] * u[0]
        x = top + d * clip(((P - top)[0] * u[1] - (P - top)[1] * u[0]) / (k if abs(k) > .05 else .05), 10, 110)
        cap = _curve(top, top + (x - top) * .7, P + (x - P) * .7, P)
    else:
        m = math.hypot(*(P - top))
        cap = _curve(top, top + d * m * (.56 - .34 * s), P - u * m * (.44 - .06 * s), P)
        k = clip((-z * u[0] - .05) / .4)                      # arm across the chest: the line runs round the ball of the shoulder
        if k:
            ball = Shape([top, S + r0 * np.array((z * .30, -.98)), S + r0 * np.array((z * .86, -.52)), S + r0 * np.array((z * .99, .10)), S + nA * r0 * .98 + u * 12, P]).line(3)
            cap = cap * (1 - k) + ball * k
    lift = clip(z * u[0] if u[1] > 0 else 1.)                 # how far the arm is away from the ribs
    U = S - nA * r0 * .95 + u * (34 + 40 * lift)
    bow = lambda a, b, n, k: np.array(Shape([a, (a + b) / 2 + n * k, b]).line(12))
    out0, in0 = (P, U) if outer else (U, P)
    tip = E + o * r1 * (1 + .09 * min(1, bent))
    w = _spin(nv, wrist / 2) * r3                             # a bare arm meets its hand in a mitre, or the corner of the forearm would stick out
    half = lambda a: (a + o) / (math.hypot(*(a + o)) or 1)
    outside = np.array(Shape([out0, (out0 + E + nu * r1) / 2 + nu * 5, E + nu * r1 - u * min(20, L * .14), E + half(nu) * r1 * 1.05, tip, E + half(nv) * r2 * 1.06, E + nv * r2 + v * 20, (E + W + nv * (r2 + r3)) / 2 + nv * 5, W + w]).line(10))
    inner_u = bow(in0, E - nu * r1 * .96, -nu, -2)
    inner_f = bow(W - w, E - nv * r2 * .96, -nv, 3)
    arc = lambda n0, r: np.array([E + r * (n0 * math.cos(a) + w_ * math.sin(a)) for w_ in [np.array((-n0[1], n0[0]))] for a in np.linspace(0, 2 * math.pi, 28)[:-1]])
    split = 42                                                # the outside line reaches the tip of the elbow here
    turn_ = lambda q: q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]      # all pieces the same way round, or their overlaps become holes
    whole = lambda *q: path(*(turn_(np.asarray(v, float)) for v in q))
    core = [S + u * a + nA * r0 * b for a, b in ((26, .5), (L * .6, .6), (L * .6, -.6), (26, -.6))]          # the middle of the upper arm, so that no gap is left at the armpit
    upper = whole(core, np.vstack([outside[:split], E + nv * r2 * .6 + v * 8, inner_u[::-1]]), arc(nu, r1 * .93), np.vstack([cap, U, q["pit"], S - (z * 44, 0), top + (0, 22)]) if outer else np.vstack([cap, inner_u[2], U, q["pit"], S - (z * 44, 0), top + (0, 22)]))
    lower = whole(np.vstack([outside[split - 8:], inner_f]), arc(nv, r2 * .93))
    upper.setFillType(pen.sk.PathFillType.kWinding)
    lower.setFillType(pen.sk.PathFillType.kWinding)
    pit = Shape([q["pit"], (q["pit"] + U) / 2 + nA * 5, U + u * 30]).line(8) if lift > .12 else None      # the cloth under a lifted arm runs on into the ribs
    return dict(pit=pit, cap=cap, U=U, outside=outside, inner_u=inner_u, inner_f=inner_f, upper=upper, lower=lower, split=split, outer=outer, u=u, v=v, nu=nu, nv=nv, o=o, bent=min(1, bent), lift=lift, r=r, P=P, tip=tip)


def _inner_forearm(g, E):
    """The inner edge of the forearm, from the wrist into the crook of the elbow and a little way on, where it becomes a fold in the cloth."""
    f = g["inner_f"]
    hit = [i for i, (x, y) in enumerate(f) if g["upper"].contains(float(x), float(y))]
    if not hit or g["bent"] < .2:
        return f
    i = hit[0]
    deep = len(f) - i
    return f[:i + min(deep, 5 if deep < 14 else deep - 2)]


def _half(c, q, g, stage, color, folds):
    """Paint, shadow and line of the upper arm or of the forearm."""
    f, r = g[stage], g["r"]
    wash(c, f, color)
    dark = tone(color, -1)
    with inside(c, f):
        lx, ly = pen.to_light(c)
        a, b, n, r0, r1 = (q["S"], q["E"], g["nu"], r[0], r[1]) if stage == "upper" else (q["E"], q["W"], g["nv"], r[2], r[3])
        d = _unit(a, b)
        n = n if n @ (lx, ly) < 0 else -n                      # the side away from the light
        k = clip(.62 / pen.S.shade, .1, .7)                    # where the shadow begins: heavy shadows come nearer to the middle
        a0, b0 = a + d * (14 if stage == "upper" else -r0 * .4), b + d * r1 * (.5 if stage == "upper" else .1)
        wash(c, Shape([a0 + n * r0 * (1.02 if stage == "upper" else k + .45), a + d * 64 + n * r0 * (k + .02), (a + b) / 2 + n * r0 * (k - .12), b0 + n * r1 * (k - .25), b0 + n * r1 * 2.4, a0 + n * r0 * 2.4], [1, 0, 0, 1, 1, 1], True), dark)
        if pen.S.shine[1]:
            ink(c, [a + d * (70 if stage == "upper" else 34) - n * r0 * .66, (a + b) / 2 - n * r0 * .70, b - d * 30 - n * r1 * .62], 6.5, tone(color, 1), 4, a=.9, second=0)
        if stage == "upper" and g["lift"] < .7:                # light on the round of the shoulder
            top = q["S"] + np.array((lx, ly)) * r0 * .62
            ink(c, [top + (-q["out"] * 26, 4), top + (0, -1), top + (q["out"] * 14, 10)], 5, tone(color, 1), 8, a=.8, second=0)
    if folds:                                                 # cloth is pushed together in the crook and pulled at the point of the elbow
        crease = pen.mix(color, "ink", .55)
        if g["bent"] > .3 and stage == "lower":
            x = g["inner_f"][-1] * .5 + q["E"] * .5
            for i, (k, w) in enumerate(((.55, 20), (.25, 42))):
                ink(c, [x + g["v"] * w * .5 - g["nv"] * 8, x + g["v"] * w * .4 + g["o"] * r[2] * k, x + g["o"] * r[2] * (k + .55) + g["v"] * w * .1], 2.8, crease, 20 + i, (.2, 1), .8, second=0)
        elif stage == "upper":
            m = q["S"] * .45 + q["E"] * .55
            n = -g["nu"] if g["bent"] > .3 else np.array((-q["out"], 0))
            ink(c, [m + n * r[0] * .9 - g["u"] * 12, m + n * r[0] * .35 + g["u"] * 6, m - n * r[0] * .15 + g["u"] * 26], 2.8, crease, 24, (.2, 1), .75, second=0)


def _cuff(c, q, g, kind, color, trim, shirt):
    """The end of a sleeve, wrapped round the wrist or the forearm."""
    v, nv, r = g["v"], g["nv"], g["r"][3]
    with at(c, *q["W"], turn=math.degrees(math.atan2(v[0], -v[1]))):
        band = lambda y0, y1, w, k=0: Shape([(-w, y0), (0, y0 - 7), (w, y0), (w + 2 + k, y1), (0, y1 - 7), (-w - 2 - k, y1)], [1, 0, 1, 1, 0, 1], True)
        if kind == "coat":                                    # a coat sleeve with the shirt cuff showing
            pen.form(c, band(-13, 8, r - 2), shirt, 3, 1, 7)
            pen.form(c, band(-1, 16, r + 3), color, 3.6, 2, 9)
        elif kind == "shirt":
            pen.form(c, band(-9, 24, r + 2), trim, 3.8, 1, 10)
            pen.wash(c, pen.ell(r * .42, 6, 4.2), "ink")
        elif kind == "knit":
            pen.form(c, band(-9, 24, r + 1), trim, 3.8, 1, 10)
            for i in range(7):
                x = (i - 3) * r * .29
                ink(c, [(x, -11 + abs(i - 3) * .9), (x * 1.08, 14)], 2.1, pen.mix(trim, "ink", .5), i, (.4, .8), .8, second=0)


def _stance(p, own, m):
    """How the body stands in the picture, for elbows.py. turned: where the chest looks, 0 at us, 90 to the viewer's right. lean: clockwise. In a mirrored drawing the left arm is a right one."""
    turned = {"front": 45 * p.turn, "back": 180 - 45 * p.turn, "right": 90, "left": -90}[p.view]
    if m.getScaleX() * m.getScaleY() < m.getSkewX() * m.getSkewY():
        own, turned = "left" if own == "right" else "right", -turned
    return dict(own=own, turned=turned, lean=math.degrees(math.atan2(-m.getSkewX(), m.getScaleY())) + p.curve * .83)


def ends(c, p, side, hand="relaxed", **how):
    """The ends of the fingers of a hand that is "over" an edge. Called by Person.ends(c), after the thing has been drawn."""
    q = pose(p, side, hand, **how)
    if "ends" in q["d"]:
        with p.place(c), at(c, *q["W"], turn=q["angle"]), at(c, k=p.hand):
            hands.ends(c, q["d"], q["own"], q["palm"], p.skin)


def _told(c, q, behind=False):
    """The film machine writes down what is drawn, and whose arm it is: so the checks know it without searching. A canvas that only paints does not ask."""
    return c.arm(q["own"], *(tuple(map(float, q[k])) for k in "SEW"), lies="behind" if behind else "before") if hasattr(c, "arm") else contextlib.nullcontext()


def arm(c, p, side, hand="relaxed", held=None, between=None, rests=False, behind=False, **how):
    """Paint one whole arm of person p: contact shadow, upper sleeve, thing in the hand, hand, forearm, cuff. Called by Person, once for each arm."""
    if pen.IN_PLATE[0]:
        raise RuntimeError("people do not belong in a plate(): their arms could not be checked")
    q, field = pose(p, side, hand, **how), c.getTotalMatrix()
    w = p.wear
    sleeve = w.get("sleeve", 2.)                              # 2: down to the wrist. 1.4: rolled up over the elbow. .6: short. 0: none
    full = np.array(CLOTH) * p.arm_width
    bare = np.array(SKIN) * p.arm_width
    g = _outline(q, full) if sleeve > 0 else None
    b = _outline(q, bare, q["turn"]) if sleeve < 2 else None
    with p.place(c), _told(c, q, behind):
        if rests:
            dx, dy = 5, 13                                    # the shadow under a hand and a forearm that lie on something
            a = math.radians(q["angle"])
            with pen.layer(c, .5, pen.MULTIPLY):
                f = pen.sk.Path((g or b)["lower"])
                f.offset(dx, dy)
                c.clipPath(path(pen.ell(*(q["W"] + np.array((math.sin(a), -math.cos(a))) * 60), 215 * p.hand, 120 * p.hand, q["angle"] - 90)), True)
                mid = q["W"] + np.array((math.sin(a), -math.cos(a))) * 78 * p.hand
                for s in (f, path(pen.ell(mid[0] + dx, mid[1] + dy + 3, 92 * p.hand, 40 * p.hand, q["angle"] - 90))):
                    c.drawPath(s, pen.solid(pen.S.shadow[0]))

        def palm():
            with at(c, *q["W"], turn=q["angle"]):
                with at(c, k=p.hand):
                    thing = None
                    if held:                                  # drawn upright, as if there were no hand, but between its fingers
                        def thing(c):
                            m = hands.mirrored(q["own"], q["palm"])
                            fixed = "along" in d                  # a pen turns with the hand, a cup stays upright
                            with at(c, d["grip"][0], d["grip"][1], 1 if fixed else 1 / p.hand, turn=d["along"] if fixed else -q["angle"] * m, sx=1 if fixed else m):
                                held(c)
                    if between:
                        def thing(c):
                            c.save()
                            c.setMatrix(field)
                            between(c)
                            c.restore()
                    d = dict(q["d"])
                    if sleeve < 2:                            # the end of the hand turns with the bare forearm
                        a = -q["turn"] * hands.mirrored(q["own"], q["palm"])
                        d["P"] = [_spin((-25, 14), a), _spin((-27, 0), a / 2), *d["P"][2:-2], _spin((27, 0), a / 2), _spin((25, 14), a)]
                    hands.OWNED[0] = True
                    hands.hand(c, d, q["own"], q["palm"], p.skin, thing)

        def half(stage):
            if b:
                _half(c, q, b, stage, p.skin, False)
                ink(c, b["inner_u"][:-4] if stage == "upper" else _inner_forearm(b, q["E"]), 4.4, "ink", 31, (.3, .8))
                ink(c, b["outside"] if stage == "upper" else b["outside"][b["split"] - 12:], 4.6, "ink", 32, (.2 if stage == "upper" else .9, .2))
                if stage == "upper":
                    ink(c, b["cap"], 4.6, "ink", 33, (.2, .2))
                    if b["pit"] is not None:
                        ink(c, b["pit"], 4.6, "ink", 40, (.2, .5))
            if not g or stage == "lower" and sleeve <= 1:
                return
            c.save()
            a, e, n, r = (q["S"], q["E"], g["nu"], g["r"][0]) if stage == "upper" else (q["E"], q["W"], g["nv"], g["r"][2])
            part = sleeve if stage == "upper" else sleeve - 1
            d = _unit(a, e)
            x = a + (e - a) * part
            if part < 1:                                      # cloth only as far as the hem
                far = x + d * 700
                c.clipPath(path(np.array([x + n * r * 1.5, x + d * 9, x - n * r * 1.5, far - n * r * 3, far + n * r * 3])), pen.sk.ClipOp.kDifference, True)
            _half(c, q, g, stage, w["main"], True)
            line = g["outside"]
            if stage == "upper":
                ink(c, g["inner_u"][:-4], 4.6, "ink", 34, (.3, .8))
                edge = line if sleeve >= 2 else line[:g["split"] + 14]      # a rolled-up sleeve: its line stops at the elbow, the forearm draws its own
                ink(c, np.vstack([g["cap"][:-1], edge]) if g["outer"] else g["cap"], 5, "ink", 35, (.25, .1))
                if not g["outer"]:
                    ink(c, edge, 5, "ink", 36, (.6, .1))
                if g["pit"] is not None:
                    ink(c, g["pit"], 4.8, "ink", 40, (.2, .5))
                pit = np.array(q["pit"], float)               # folds that start at the armpit. No seam from the top of the shoulder down: it makes the arm look taped on
                room = clip((abs(pit[0] - 12 * p.turn) - 62) / 54) if p.view == "front" else 1       # on the far side of somebody who is turned there is less cloth
                for i, (x, y, k) in enumerate(((-16 * room, -74, 8), (-54 * room, -40 * room, 7))[:1 + (room > .4)]):
                    ink(c, [pit + (q["out"] * 2, -6), pit + (q["out"] * (x * .5 + k), y * .5 - 6), pit + (q["out"] * x, y)], 2.8, pen.mix(w["main"], "ink", .55), 37 + i, (.1, 1), .8, second=0)
            else:
                ink(c, _inner_forearm(g, q["E"]), 4.6, "ink", 38, (.2, 1))
                ink(c, line[g["split"] - 12:], 5, "ink", 39, (.9, .1))
            c.restore()
            if part < 1:                                      # a hem, or a rolled-up band
                r = g["r"][0] + (g["r"][1] - g["r"][0]) * part if stage == "upper" else g["r"][2] + (g["r"][3] - g["r"][2]) * part
                with at(c, *x, turn=math.degrees(math.atan2(d[0], -d[1]))):
                    pen.form(c, Shape([(-r - 2, -5), (0, -13), (r + 2, -5), (r + 4, 21), (0, 13), (-r - 4, 21)], [1, 0, 1, 1, 0, 1], True), w.get("trim", w["main"]), 4, 3, 10)

        c.save()
        c.clipPath(p.collar(), pen.sk.ClipOp.kDifference, True)
        half("upper")
        c.restore()
        k = g or b
        if k["bent"] > .8:                                    # a folded forearm throws its shadow on the upper arm
            with inside(c, k["upper"]):
                f = pen.sk.Path(k["lower"])
                f.offset(7, 12)
                c.clipPath(k["lower"], pen.sk.ClipOp.kDifference, True)
                wash(c, f, tone(w["main"] if sleeve > 1 else p.skin, -1), .8)
        palm()                                                # over the upper arm, under its own cuff
        half("lower")
        if sleeve >= 2:
            _cuff(c, q, g, w.get("cuff", "knit"), w["main"], w.get("trim", w["main"]), w.get("shirt", "shirt"))
        m = c.getTotalMatrix()
        spot = lambda v: (lambda z: (z.x(), z.y()))(m.mapXY(float(v[0]), float(v[1])))
        a = math.radians(q["angle"])
        tip = q["W"] + np.array((math.sin(a), -math.cos(a))) * 80 * p.hand
        row = dict(kind="arm", owner=p.name, id=p.id, side=side, hand=hand, S=spot(q["S"]), E=spot(q["E"]), W=spot(q["W"]), H=spot(tip), r=m.mapRadius(36), note=q["note"], behind=behind, bones=(p.up, p.fore), **_stance(p, q["own"], m))
        LOG.append(row)
    if AFTER[0]:
        AFTER[0](c, row)
    return q
