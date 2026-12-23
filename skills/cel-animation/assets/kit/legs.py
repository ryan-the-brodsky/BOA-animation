"""Whole legs: hip, thigh, knee, shin, ankle and shoe in one piece. You never say where a knee is.

    p.stand(ground=930)                      on both feet.   weight="L" or "R" (front and back view): the weight on that leg
    p.sit(ground=930)                        on a chair; p.seat is the height of the seat, draw the chair there before the person
    p.rise(ground=930, t=.5)                 on the way from the chair to standing, side view. t = 0 sits, 1 stands
    p.crouch(ground=930)                     p.step_up(ground=930, up=70): one foot on a step
    p.hip(700, 640).feet(930, 650, 780)      anything else: first the hips, then each foot by hand
    walk.Walk(...)                           walking, starting, stopping, turning round: walk.py

These set the height of the person, so y may be None:   Person("teo", 700, None, .5, view="right").stand(ground=930)
A foot on the ground has a place in the world (x, ground). The leg is worked out from there: thigh and shin keep their length, the knee bends to the front.
A foot that the leg cannot reach leaves the ground, and gate.py says so."""
import math
import numpy as np
import limbs
import pen
from pen import Shape, ink, wash, form, shadow, tone, mix, inside, path, at, ell
from scipy.interpolate import PchipInterpolator
from timing import clip, lerp

HIP = 420                                                     # the hip joints lie this far below the pit of the neck
THIGH, SHIN = 310, 300
SOLE = 46                                                     # from the ankle down to the ground
HEEL, BALL, TOE = -34, 52, 96                                 # along the shoe, seen from the ankle
STAND = SOLE + 604                                            # height of the hip when somebody stands


def joint(S, W, a, b, way):
    """Elbow or knee between S and W with exact lengths a and b. way: 1 or -1, on which side of the line it lies. Returns joint, end, can it reach?"""
    S, W = np.array(S, float), np.array(W, float)
    d = math.hypot(*(W - S))
    u = (W - S) / d if d > 1e-6 else np.array((0., 1.))
    e = min(max(d, abs(a - b) + 20), (a + b) * .9995)
    x = (e * e + a * a - b * b) / (2 * e)
    return S + u * x + np.array((-u[1], u[0])) * math.sqrt(max(0, a * a - x * x)) * way, S + u * e, d <= (a + b) * 1.004


def turned(v, deg):
    """A vector turned clockwise."""
    a = math.radians(deg)
    return np.array((v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a)))


def foot(x, ground, k, face="right", roll=0.):
    """A foot on the ground. x: where the ankle stands when the foot is flat. roll > 0: on the ball of the foot, heel up; roll < 0: on the heel, toes up."""
    d = {"right": 1, "left": -1}.get(face, 0)
    if not d or not roll:
        a, on = np.array((0., -SOLE)), "flat"
    else:
        p, on = (BALL, "ball") if roll > 0 else (HEEL, "heel")
        a = np.array((p, 0.)) + turned((-p, -SOLE), roll)
    return dict(A=(x + a[0] * (d or 1) * k, ground + a[1] * k), roll=roll if d else 0., on=on, ground=ground, face=face)


def lowest(roll):
    """How far the lowest point of a turned shoe lies below the ankle."""
    return max(turned((x, SOLE), roll)[1] for x in (HEEL, TOE - 8))


def solve(p, own):
    """Hip, knee and ankle of one leg, in the person's size, seen from the middle of the hips."""
    f, d = p.legs[own], p.dir
    near = own == p.own("near") if d else 0
    H = np.array((p.swing[1] * (1 if near else -1) * d, 0.)) if d else np.array((58. * (1 if own == p.own("R") else -1) * (1 - .3 * abs(p.turn)) * p.hips, 0.))
    A = (np.array(f["A"]) - (p.x, p.y + HIP * p.k)) / p.k
    if d:
        K, A2, ok = joint(H, A, THIGH, SHIN, -d)
    else:                                                     # seen from the front or the back the knee comes towards us, and the leg looks shorter
        full = THIGH + SHIN
        v = A - H
        ok = math.hypot(*v) <= full
        A2 = H + v * min(1, full / max(1, math.hypot(*v)))
        bent = clip(1 - math.hypot(*(A2 - H)) / full, 0, .6)
        K = H + (A2 - H) * f.get("knee", .5) + np.array((1 if H[0] > 0 else -1, 0)) * (3 + 90 * bent)
        if f.get("lap"):                                      # sitting, seen from the front
            K = H + np.array((14 * (1 if H[0] > 0 else -1), 62))
    return H, K, A2, ok


def _limb(H, K, A, r, d):
    """Both edges of a leg. d: 1 or -1 the way it faces, 0 for front and back. Returns front edge, back of the thigh, back of the shin, two shapes."""
    u, v = limbs._unit(H, K), limbs._unit(K, A)
    s = d or 1
    nu, nv = np.array((u[1], -u[0])) * s, np.array((v[1], -v[0])) * s
    o = nu + nv
    o = o / (math.hypot(*o) or 1)
    r0, r1, r2, r3 = r
    bent = clip(math.hypot(*(u - v)))
    front = np.array(Shape([H + nu * r0, H + (K - H) * .5 + nu * (r0 * .52 + r1 * .56), K + nu * r1 * 1.01 - u * 24, K + o * r1 * (1.02 + .06 * bent), K + nv * r2 * 1.01 + v * 26, K + (A - K) * .55 + nv * (r2 * .5 + r3 * .47), A + nv * r3]).line(10))
    thigh = np.array(Shape([H - nu * r0, H + (K - H) * .5 - nu * (r0 * .55 + r1 * .5), K - nu * r1 * .97]).line(12))
    shin = np.array(Shape([A - nv * r3, K + (A - K) * .5 - nv * (r2 * .72 + r3 * .4), K + (A - K) * .24 - nv * r2 * 1.1, K - nv * r2 * .97]).line(12))
    same = lambda q: q if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) > 0 else q[::-1]
    ring = lambda q, x: np.array([q + x * np.array((math.cos(a), math.sin(a))) for a in np.linspace(0, 2 * math.pi, 26)[:-1]])
    up = path(same(np.vstack([front[:31], K, thigh[::-1]])), same(ring(K, r1 * .95)))
    low = path(same(np.vstack([front[26:], shin, K])), same(ring(K, r2 * .93)))
    for q in (up, low):
        q.setFillType(pen.sk.PathFillType.kWinding)
    return front, thigh, shin, up, low


def _cloth(p):
    """Colour, half thickness (hip, knee, knee, hem), hem as a part of the shin, socks: what is on the legs."""
    w = p.wear
    m = p.arm_width
    if w.get("bottom", "trousers") == "trousers":
        return w.get("low", "roof"), np.array((74, 52, 50, 41)) * m, 1.
    return w.get("leg", p.skin), np.array((62, 43, 42, 27)) * m, 0.


def leg(c, p, own, far=False):
    """Paint one leg with its shoe. Called by Person, once for each leg."""
    f, d = p.legs[own], p.dir
    H, K, A, ok = solve(p, own)
    color, r, part = _cloth(p)
    back = -.42 if far else 0
    paint = tone(color, back)
    with at(c, p.x, p.y + HIP * p.k, p.k):
        with at(c, A[0], A[1]):
            _shoe(c, p, f, d, back, own)
        front, thigh, shin, up, low = _limb(H, K, A, r, d)
        s = 1 if d else 0
        for q, e0, e1 in ((up, H, K), (low, K, A)):
            wash(c, q, paint)
            with inside(c, q):
                n = np.array(limbs._unit(e0, e1))
                n = np.array((n[1], -n[0]))
                lx, ly = pen.to_light(c)
                n = n if n @ (lx, ly) < 0 else -n
                w0, w1 = (r[0], r[1]) if q is up else (r[2], r[3])
                e0, e1 = e0 - (e1 - e0) * .1, e1 + (e1 - e0) * .12
                wash(c, Shape([e0 + n * w0 * .4, (e0 + e1) / 2 + n * w0 * .22, e1 + n * w1 * .12, e1 + n * w1 * 2, e0 + n * w0 * 2], [1, 0, 1, 1, 1], True), tone(paint, -1))
        if part == 0:                                         # a sock, up to the middle of the shin
            with inside(c, low):
                m, v = K + (A - K) * .52, limbs._unit(K, A)
                n = np.array((v[1], -v[0]))
                form(c, Shape([m + n * 60, m + v * 6, m - n * 60, A - n * 70 + v * 40, A + n * 70 + v * 40], [1, 0, 1, 1, 1], True), tone(p.wear.get("sock", "check"), back), 3.6, 3, 12)
        hit = [i for i, (x, y) in enumerate(shin) if up.contains(float(x), float(y))]
        shin_ = shin[:hit[0] + 4] if hit else shin
        ink(c, thigh[:-3], 4.6, "ink", 34, (.2, .7))
        ink(c, shin_, 4.6, "ink", 38, (.2, .8))
        ink(c, front, 5, "ink", 35, (.1, .1))
        if part and math.hypot(*(limbs._unit(H, K) - limbs._unit(K, A))) > .35:        # folds behind the knee
            v, n = limbs._unit(K, A), limbs._unit(H, K)
            b = K - (np.array((n[1], -n[0])) * (d or 1)) * r[1] * .7
            for i, q in enumerate((.35, .75)):
                ink(c, [b + v * 14 * i, b + (K - b) * q + v * (10 + 18 * i)], 3, mix(paint, "ink", .55), 50 + i, (.2, 1), .8, second=0)
        if part:                                              # the hem of the trousers falls over the shoe
            v = limbs._unit(K, A)
            n = np.array((v[1], -v[0]))
            form(c, Shape([A + n * (r[3] + 1) - v * 24, A - v * 20, A - n * (r[3] + 1) - v * 24, A - n * (r[3] + 4) + v * 8, A + v * 13, A + n * (r[3] + 4) + v * 8], [1, 0, 1, 1, 0, 1], True), paint, 4.4, 41, 9)
        # what the gate reads: measured on the drawing, not taken from the plan
        m = c.getTotalMatrix()
        world = pen.sk.Matrix()
        pen.CAMERA[0].invert(world)                           # places in the world: what the camera does is taken out again
        world = pen.sk.Matrix.Concat(world, m)
        spot = lambda q: (lambda z: (z.x(), z.y()))(world.mapXY(float(q[0]), float(q[1])))
        g = (d or 1)
        end = lambda x: A + turned((x, SOLE), f["roll"]) * (g, 1) if d else A + (0, SOLE)
        limbs.LOG.append(dict(kind="leg", owner=p.name, id=p.id, own=own, far=far, view=p.view, way=d, H=spot(H), K=spot(K), A=spot(A), heel=spot(end(HEEL)), ball=spot(end(BALL)), toe=spot(end(TOE - 8)),
                              on=f["on"], ground=f["ground"], x=p.x, k=p.k, unit=world.mapRadius(1), reach=ok, face=f["face"], at=(m.mapXY(0, HIP).x(), m.mapXY(0, HIP).y(), m.mapRadius(1))))


def _shoe(c, p, f, d, back, own):
    """The shoe, with the ankle at (0, 0)."""
    color = tone(p.wear.get("shoe", "soil"), back)
    sole = mix(color, "ink", .5)
    face = {"right": 1, "left": -1}.get(f["face"], 0)
    if face:
        roll = f["roll"]
        with at(c, sx=face):
            toe = lambda x, y: (np.array((BALL, SOLE)) + turned((x - BALL, y - SOLE), clip(roll, 0, 90)) * 0 + turned((x - BALL, y - SOLE), -roll)) if f["on"] == "ball" else np.array((x, y))
            c.save()
            c.rotate(roll)
            v = [(-25, -40), (-29, 4), (-39, 24), (-38, SOLE), (BALL, SOLE), toe(TOE - 4, SOLE), toe(TOE + 3, 28), toe(82, 12), toe(BALL + 6, 3), (28, -10), (24, -40)]
            q = Shape(v, [1, 0, 0, 1, 0, 1, 0, 0, 0, 0, 1], True)
            form(c, q, color, 4.8, 5, 12)
            with inside(c, q):
                ink(c, [(-46, SOLE - 3), (0, SOLE - 4), (BALL, SOLE - 3), toe(TOE + 8, SOLE - 4)], 11, sole, 6, (0, 0), second=0)
            pen.outline(c, q, 4.4, "ink", 5)
            ink(c, [(20, 6), (34, 16)], 3, sole, 7, second=0)
            ink(c, [(30, -2), (46, 9)], 3, sole, 8, second=0)
            c.restore()
        return
    s = 1 if own == p.own("R") else -1
    if f["face"] == "front":
        with at(c, turn=-7 * s):
            q = form(c, Shape([(-25, -40), (-27, 6), (-38, 34), (-33, 58), (0, 65), (34, 58), (39, 34), (27, 6), (25, -40)], [1, 0, 0, 0, 0, 0, 0, 0, 1], True), color, 4.8, 5, 14)
            with inside(c, q):
                ink(c, [(-44, 52), (0, 62), (44, 52)], 11, sole, 6, (0, 0), second=0)
            ink(c, [(-20, 20), (0, 25), (20, 20)], 3, sole, 7, second=0)
            ink(c, [(-24, 32), (0, 38), (24, 32)], 3, sole, 8, second=0)
    else:
        form(c, Shape([(s * 10, 10), (s * 44, 24), (s * 47, 40), (s * 10, 42)], [1, 0, 0, 1], True), color, 4.2, 6, 8)      # the toes, turned out a little
        q = form(c, Shape([(-25, -40), (-27, 8), (-32, 34), (-31, SOLE + 2), (31, SOLE + 2), (32, 34), (27, 8), (25, -40)], [1, 0, 0, 1, 1, 0, 0, 1], True), color, 4.8, 5, 14)
        with inside(c, q):
            ink(c, [(-44, SOLE - 3), (44, SOLE - 3)], 12, sole, 6, (0, 0), second=0)


def shadows(c, p):
    """The shadow of each foot on the ground: dark where it stands, faint and small where it is lifted."""
    for own, f in p.legs.items():
        H, K, A, ok = solve(p, own)
        x, y = p.x + A[0] * p.k, p.y + (HIP + A[1]) * p.k
        up = clip((f["ground"] - y) / p.k / SOLE - 1, 0, 3) / 3
        d = {"right": 1, "left": -1}.get(f["face"], 0)
        c.drawPath(path(ell(x + (d * 30 + 14) * p.k, f["ground"] + 3 * p.k, (92 if d else 66) * p.k * (1 - .3 * up), 15 * p.k * (1 - .3 * up))), pen.solid(pen.S.shadow[0], .5 * (1 - .75 * up)))


# ------------------------------------------------------------------ poses, used by Person
def stand(p, ground, weight=None):
    k = p.k
    p.y = ground - (HIP + STAND - (12 if weight else 0)) * k
    if p.dir:
        p.legs = {p.own("near"): foot(p.x + 10 * k * p.dir, ground, k, p.view), p.own("far"): foot(p.x - 26 * k * p.dir, ground - 10 * k, k, p.view)}
        return
    for side, s in (("L", -1), ("R", 1)):
        rest = weight in ("L", "R") and weight != side
        x = p.x + s * k * ((38 if weight == side else 96) if weight else 64)
        p.legs[p.own(side)] = dict(foot(x, ground + (10 * k if rest else 0), k, p.view))
    if weight:                                                # the hip goes over the standing leg, the shoulders lean back a little
        p.lean += 2.5 * (1 if weight == "R" else -1) * -1
        p.x += 10 * k * (1 if weight == "R" else -1)


def sit(p, ground, seat=None):
    k, d = p.k, p.dir
    if p.view == "back":
        raise ValueError("sitting is drawn from the front and from the side, not from the back")
    p.seat = ground - 300 * k if seat is None else seat
    p.y = p.seat - (HIP + 58) * k
    if d:
        p.legs = {p.own("near"): foot(p.x + 292 * k * d, ground, k, p.view), p.own("far"): foot(p.x + 222 * k * d, ground - 10 * k, k, p.view)}
        p.arm("far", "flat", touch=(p.x + 262 * k * d, p.seat - 116 * k))                    # the hands lie on the lap, until p.arm() says something else
        p.arm("near", "flat", touch=(p.x + 226 * k * d, p.seat - 112 * k))
    else:
        for s in (-1, 1):
            p.arm("R" if s > 0 else "L", "flat", touch=(p.x + 62 * s * k, p.seat - 18 * k))
        for s in "LR":
            p.legs[p.own(s)] = dict(foot(p.x + (74 if s == "R" else -74) * k, ground, k, p.view), lap=True, knee=.2)


# Getting up: t, hips (forward from where they sat, up from there), lean, curve, tilt. Checked with a posed 3D body.
RISE = np.array([(0, 0, 0, 0, 6, 0), (.16, 2, 0, 12, 16, -8), (.32, 6, 0, 29, 28, -28), (.5, 62, 96, 38, 30, -34), (.64, 118, 190, 28, 29, -24), (.8, 168, 262, 11, 20, -8), (1, 182, 292, 0, 0, 0)], float)


def rise(p, ground, t, seat=None):
    """The feet come back one after the other, chest and head go forward over them, then the hips leave the seat; the back unrolls and the head comes up last."""
    k, d, t = p.k, p.dir, clip(t)
    if not d:
        raise ValueError("getting up is drawn in side view only: view='right' or view='left'")
    dx, dy, lean, curve, tilt = PchipInterpolator(RISE[:, 0], RISE[:, 1:])(t)
    p.seat = ground - 300 * k if seat is None else seat
    x0, low = p.x, p.seat - 58 * k
    p.hip(x0 + dx * k * d, low - dy / RISE[-1, 2] * (low - (ground - STAND * k)))                 # a low sofa: a longer way up
    p.lean, p.curve, p.tilt = p.lean + lean * d, p.curve + curve * d, p.tilt + tilt * d
    feet = []
    for t0, x1, x2 in ((.02, 292, 192), (.12, 222, 156)):     # near foot, far foot
        u = clip((t - t0) / .2)
        feet.append((x0 + lerp(x1, x2, u * u * (3 - 2 * u)) * k * d, 0, 24 * k * math.sin(math.pi * u)))
    p.feet(ground, *feet)
    for side in ("far", "near"):                              # from the lap to the knees, they push, then they hang
        p.arm(side, "relaxed", swing=((5, 17) if side == "far" else (-6, 8)))
        go = clip((t - .52) / .36)
        if go == 1:
            continue
        hang, S = np.array(p.grip(side)), np.array(p.outward(p.shoulder(side)["S"]))
        x, y = p.knee(side)
        on = np.array((x + (-60 + 44 * clip(t / .3)) * k * d, y - 66 * k))
        v = on + (hang - on) * go * go * (3 - 2 * go) - S
        for near in np.arange(1, .8, -.02):                       # on the way up the hands let go of the knees as soon as the arms are long
            p.arm(side, "flat", to="relaxed", t=go, touch=tuple(S + v * near))
            if not limbs.pose(p, side, **p.does[side])["note"]:
                break


def crouch(p, ground):
    k, d = p.k, p.dir
    if not d:
        raise ValueError("crouching is drawn in side view only: view='right' or view='left'")
    p.y = ground - (HIP + 285) * k
    p.lean += 20 * d
    p.legs = {p.own("near"): foot(p.x + 120 * k * d, ground, k, p.view), p.own("far"): foot(p.x - 60 * k * d, ground - 10 * k, k, p.view, 38)}
    K = solve(p, p.own("near"))[1]
    p.arm("far", "flat", touch=(p.x + (K[0] - 10 * d) * k, p.y + (HIP + K[1] - 66) * k))        # one hand on the knee


def step_up(p, ground, up, ahead=230):
    k, d = p.k, p.dir
    if not d:
        raise ValueError("a foot on a step is drawn in side view only: view='right' or view='left'")
    p.y = ground - (HIP + STAND - 8) * k
    p.legs = {p.own("near"): foot(p.x + ahead * k * d, ground - up, k, p.view), p.own("far"): foot(p.x - 30 * k * d, ground - 10 * k, k, p.view)}
