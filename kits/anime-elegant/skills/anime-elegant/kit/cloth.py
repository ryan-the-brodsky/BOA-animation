"""cloth.py: how clothes hang on a body, for drawings in which nobody is posed: a sleeve, a fold, a skirt over a few points of the sheet. The coats of posed bodies (coats.py) have folds and seams of their own.

    hung(b, kind, off)                           the air between a posed arm and its sleeve, as broad as in real half figures (the knees are not in the picture; whole figures have slim ones, and rulers/limbcheck.py knows the same rule). OFF: on the coat of this kit it brought nothing in two blind rounds,
                                                 -0.3 / +0.2 and -1.3 / -0.2, 32 pairs each: "balloon, boneless bag". BOA_TRY=hang shows it
    fold(c, P, m, "x,y x,y", foot=(x, y))        one pinch of cloth: a thorn of shade with one drawn edge, broad on the outline or seam where it begins, ending in a point. Nothing begins in the open cloth
    ledge(c, P, m, row)                          a contour; every piece ends where a fold begins, and runs on into it
    hewn(shape)                                  an outline of straight pieces with corners instead of a curve like bent wire
    pulls(c, P, m, pit, tips)                    what the arm pulls out of the trunk at the pit
    Drawn(S, E, W, head, kind='coat')            a sleeve over shoulder, elbow and wrist (points of the sheet) where no posed body lies under the drawing. kind 'dress': close and thin
        round=True: the shoulder is rounded off on the side of the elbow (an arm that hangs or bends before the body); round='in': on the side of the crook (a raised arm)
        .cuff(c, P, m='linen') first, then .paint(c, P, m, neck=(x, y)): cloth, one shade, folds out of the crook and the pit, contour; .seam(c, P, m, row): the armhole, thin, running out at the top, never a closed ring
    with pulled(a, b, d):                        a hand moves by d and its elbow (a) stays: everything drawn inside bends along

Sleeves drawn as thick as the arm in them were half as broad as real ones: that was the one cause behind "tube", "rubber", "no elbow" in drawings by hand. Four such pictures drawn anew with this: +2.9 / +3.4 (32 pairs)."""
from parts import *
import copy
import pen

LW = 1.95                                                                      # the line of a half figure in points of a frame of 1920; smaller figures: .8 of it and less
BROAD = dict(coat=(.76, .70, .58, .49, .40), dress=(.50, .46, .40, .33, .27))        # breadth of a sleeve in heads (hair to chin) at shoulder, middle of the upper arm, elbow, forearm, cuff: read off half figures in real frames. A whole figure has .34 to .52 at the upper arm, and .87, .76, .68 of that further down
DARK = (.55, .84)                                                              # away from the light: the lamp stands up left
V = lambda p: np.array(p[:2], float)
unit = lambda v: np.asarray(v, float) / (np.hypot(*v) or 1e-6)
rot = lambda v: np.array([-v[1], v[0]])
soft_ = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x)))


def half(b):
    """1: a half figure, both knees lie well below the picture. 0: a whole figure. Asked once for a shot, or the sleeves would grow while somebody walks"""
    o = b.opening() if hasattr(b, 'opening') else b; return soft_((min(float(o.J[s + ' knee'][1]) for s in ('left', 'right')) - 1080) / (.6 * 236 * o.u))


def hung(b, kind, off, m='coat'):
    """off(t), how far the cloth stands off the arm (metres), for the rings of body.py: as the garment is cut on a whole figure, as broad as in real frames on a half figure. Somebody stout may have a seventh more"""
    k = half(b) if new('hang') else 0.
    if not k: return off
    T, C, Q = b.R[kind]; r = [float(np.linalg.norm(q_ - m_, axis=1).mean()) for m_, q_ in zip(C, Q)]; H = min(236 * b.u, .248 * b.m1); stout = float(np.clip(2 * np.interp(.5, T, r) * b.m1 / H / .33, .94, 1.14))      # measured on the BODY: many heads are drawn larger than the body's own, and with them the sleeve became a balloon
    S, E, W_ = (np.asarray(b.J3[f'{kind.split()[0]} {j}'], float) for j in ('shoulder', 'elbow', 'wrist')); us = max(0., -float((W_ - E) @ b.c['fwd']) / max(1e-6, float(np.linalg.norm(W_ - E))))
    def much(t): return k * soft_((t - .24) / .28) * (1 - .55 * soft_((us - .35) / .35) * soft_((t - 1.05) / .4))      # the armhole stays as high as it is cut: only below it the cloth stands off. And the mouth of a cuff that points at us is no bucket
    def broad(t): z = float(b.metre(b.ring(kind, t)[1])); return max(off(t), off(t) + much(t) * (float(np.interp(t, (0, .5, 1, 1.5, 2), BROAD[m])) * float(np.interp(t, (.5, 1, 1.6), (1, .95, .86))) * H * stout * (z / b.m1) ** .5 / 2 / z - float(np.interp(t, T, r)) - off(t)))
    return broad


def tones(P, m='coat', u=.22):
    """The shade nearer to the lit cloth, so that the lines stay readable in it (real dark cloth: .70 to .78 of the light)."""
    P = copy.copy(P); P[m + '2'] = blend(P[m + '2'], P[m], u); return P


def fold(c, P, m, pts, foot=None, w=24, side=1, lw=.85, ink_=True, hollow=.36, scale=1., tone='2'):
    """pts: root, (middle), tip. foot: where the other edge of the shade begins, on the same outline (else w wide on the side `side`, 1 = right of the way from root to tip)."""
    pts = [p[:2] for p in pen.row(pts)]; q = line([(*V(p), 0) for p in pts]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); s /= s[-1]
    at = lambda u: np.array([np.interp(u, s, q[:, 0]), np.interp(u, s, q[:, 1])]); d = unit(V(pts[-1]) - V(pts[0])); n = rot(d) * side; F = V(foot) if foot is not None else at(0) + n * w
    if foot is not None and (F - at(0)) @ n < 0: n = -n
    h = abs((F - at(0)) @ n); E = [(*at(0), 1), *[(*at(u), 0) for u in (.25, .5, .75)], (*at(1), 1), (*(at(.66) + n * h * hollow * .72), 0), (*(at(.30) + n * h * (hollow + .36)), 0), (*F, 1)]
    if foot is not None or w: fill(c, E, P[m + tone])
    if ink_: ink(c, [(*V(p), 0) for p in pts], LW * lw * scale, P[m + '_'], .02, .8, .08)


def ledge(c, P, m, r, w=1.05, a=.04, b=.04, scale=1.): ink(c, r, LW * w * scale, P[m + '_'], a, b, .3)


class pulled:
    """with pulled(a, b, d): what is drawn bends: at a and before it nothing moves, from b on everything goes d further (the hand moves, the elbow stays). Only within reach of the line a to b."""
    def __init__(s, a, b, d, reach=(150, 300)): s.a, s.b, s.d, s.r = V(a), V(b), np.asarray(d, float), reach
    def at(s, q):
        q = np.asarray(q, float)[..., :2]; l = s.b - s.a; z = q - s.a; u = np.clip(z @ l / (l @ l), 0, 1); off = np.abs(z[..., 0] * l[1] - z[..., 1] * l[0]) / np.hypot(*l); v = np.clip((s.r[1] - off) / (s.r[1] - s.r[0]), 0, 1)
        return q + (u * u * (3 - 2 * u) * v * v * (3 - 2 * v))[..., None] * s.d
    def __enter__(s): s.keep = pen.WARP; pen.WARP = s.at if np.hypot(*s.d) > .3 else s.keep; return s
    def __exit__(s, *a): pen.WARP = s.keep


def pulls(c, P, m, pit, tips, foot=.9, scale=1.):
    """Out of the pit of the arm: tips in the order of the clock, each begins a little further down the seam than the one before. pit: the pit and the direction in which the seam goes on."""
    A, d = V(pit[0]), unit(V(pit[1])); z = 30 * scale
    for i, t in enumerate(tips): r = A + d * z * i; k = V(t) - r; mid = r + k * .52 + rot(unit(k)) * np.hypot(*k) * (.05 if i % 2 else -.05); fold(c, P, m, [r, mid, t], foot=r + d * z * foot, scale=scale, hollow=.3 + .1 * (i % 2))


class Drawn:
    """One sleeve that bends once, over three points of a drawing. at(t, e): t 0 shoulder, 1 elbow, 2 cuff; e -1 the side where the elbow points, 1 the side of the crook."""
    def __init__(s, S, E, W, head, kind='coat', widths=None, outer=None, sag=1., cut=0., round=False):
        s.round = round
        s.S, s.E, s.W, s.head = V(S), V(E), V(W), head; s.w = np.array(widths or BROAD[kind]) * head / 2; s.a, s.d = unit(s.E - s.S), unit(s.W - s.E); s.W = s.W - s.d * cut; s.la, s.ld = np.hypot(*(s.E - s.S)), np.hypot(*(s.W - s.E))
        o = s.a - s.d if outer is None else np.asarray(outer, float); s.na, s.nd = (rot(v) if rot(v) @ o < 0 else -rot(v) for v in (s.a, s.d)); s.m = unit(s.na + s.nd); s.o = -s.m; s.bend = math.degrees(math.acos(np.clip(-s.a @ s.d, -1, 1)))        # 180 straight, 40 sharply bent
        half = math.radians(s.bend) / 2; s.X = s.E + s.m * s.w[2] * min(2.3, .97 / max(.3, math.sin(half))); s.ta = min(1., (s.X - s.S) @ s.a / s.la); s.td = 1 + max(0., (s.X - s.E) @ s.d / s.ld); s.sagging = sag                                        # where the crook lies on both halves
    def h(s, t): return float(np.interp(t, (0, .5, 1, 1.5, 2), s.w))
    def drop(s, t, e):
        """The lower line hangs: deepest between armpit and elbow, and again under the forearm; the upper one is taut."""
        n = s.na if t < 1 else s.nd; down = e * n[1]; l = s.la * abs(s.a[0]) if t < 1 else s.ld * abs(s.d[0]); u = t if t < 1 else t - 1; return .07 * s.sagging * l * max(0., down) * math.sin(math.pi * min(1, max(0, u)) ** (1.25 if t < 1 else .8))
    def at(s, t, e, k=0):
        p = s.S + (s.E - s.S) * t if t <= 1 else s.E + (s.W - s.E) * (t - 1); u = np.clip((t - .82) / .36, 0, 1); n = unit(s.na * (1 - u) + s.nd * u) if s.bend < 150 or True else s.na; return (*(p + n * s.h(t) * e + np.array([0, s.drop(t, e)])), k)
    def outside(s, t0=0.):
        z = s.w[2]; E1, E2 = s.E - s.a * z * .30 - s.na * z * 1.02, s.E + s.d * z * .42 - s.nd * z * 1.0; tip = s.E + s.o * z * (1.16 if s.bend < 120 else 1.02); T = [t for t in (0., .3, .62) if t > t0 + .08]
        if s.round == 'in' and t0 <= 0: t0 = .22                                  # raised or reaching: the crook side is the outer one, this side begins at the pit of the arm
        elif s.round and t0 <= 0: up = -s.a; w = s.w[0]; N = s.S + up * w * .36 - s.na * w * .42; return [(*N, 0), s.at(.14, -.90), s.at(.36, -1)] + ([s.at(.62, -1)] if s.bend > 60 else []) + [(*E1, 0), (*tip, 1 if s.bend < 125 else 0), (*E2, 0)] + [s.at(t, -1) for t in (1.42, 1.72)] + [s.at(2, -1, 1)]      # the shoulder: a corner that has been rounded off, then straight down
        return [s.at(t0, -1)] + [s.at(t, -1) for t in T] + [(*E1, 0), (*tip, 1 if s.bend < 125 else 0), (*E2, 0)] + [s.at(t, -1) for t in (1.42, 1.72)] + [s.at(2, -1, 1)]
    def inside_(s, t0=0.):
        """From the pit of the arm to the crook in two pieces with a step between them, then the taut upper line of the forearm."""
        if s.bend > 140: return [s.at(t0, 1)] + [s.at(t, 1) for t in (.35, .7) if t > t0 + .08], [s.at(.7, 1), s.at(1, 1.0), s.at(1.4, 1), s.at(2, 1, 1)], None
        k = t0 + (s.ta - t0) * .62; z = s.w[2]; st = V(s.at(k, 1.)); w = s.w[0]; A = ([(*(s.S - s.a * w * .42 + s.na * w * .40), 0), s.at(.13, .90)] if s.round == 'in' and t0 <= 0 else [s.at(t0, 1), s.at((t0 + k) / 2, 1.03)]) + [(*(st + s.na * z * .05), 1)]; st2 = st + s.a * z * .02 - s.na * z * .03
        B = [(*st2, 1), (*((st2 + s.X) / 2 + s.na * z * .05), 0), (*s.X, 1)]; U = [t for t in (1.35, 1.62) if t > s.td + .1]; C = [(*s.X, 1)] + [s.at(t, .99) for t in U] + [s.at(2, 1, 1)]; return A, B, C
    def cuff(s, c, P, m='linen', long=.10, k=.80, scale=1.):
        z, n, d, W = long * s.head, s.nd, s.d, s.W; h = s.w[4] * k; K = [(*(W + n * h - d * z * .4), 1), (*(W + n * h * .98 + d * z), 1), (*(W + d * (z + h * .14)), 0), (*(W - n * h * .98 + d * z), 1), (*(W - n * h - d * z * .4), 1)]; fill(c, K, P[m]); g = n if n @ np.array(DARK) > 0 else -n
        with inside(c, K): fill(c, [(*(W + g * h * .12 - d * z), 1), (*(W + g * h * .02 + d * z * 2), 1), (*(W + g * h * 3 + d * z * 2), 1), (*(W + g * h * 3 - d * z), 1)], P[m + '2'])
        ink(c, K, LW * .9 * scale, P[m + '_'], .02, .02, .5, closed=True)
    def shape(s, t0=0., cap=()):
        A, B, C = s.inside_(t0); I = A + B[1:] + (C[1:] if C else []); O = s.outside(t0); O[0], I[0] = (*O[0][:2], 1), (*I[0][:2], 1); return O + [(*(s.W + s.d * s.w[4] * .10), 0)] + I[::-1] + [(*V(p), p[2] if len(p) > 2 else 0) for p in cap]
    def shade(s, dark=DARK, depth=.42, teeth=(.80, 1.48)):
        """One area along the side away from the light, from the shoulder to the cuff; its edge has a tooth where a fold crosses it."""
        g = np.asarray(dark, float); ea = -1 if -s.na @ g > 0 else 1; ed = -1 if -s.nd @ g > 0 else 1; e_ = lambda t: ea if t < 1 else ed; b = 1 - 2 * depth; R = []
        t1, t2 = teeth; prof = [(-.15, .95, 1), (.14, b + .34, 0), (t1 - .34, b + .14, 0), (t1, b - .20, 1), (t1 - .15, b + .07, 1), (t1 + .06, b + .16, 0), (1.12, b + .10, 0), (t2 - .16, b + .02, 0), (t2, b - .22, 1), (t2 - .13, b + .05, 1), (t2 + .16, b + .16, 0), (2.06, b + .06, 1)]
        if ea == ed: return [[(*s.at(t, e_(t) * v)[:2], k) for t, v, k in prof] + [(*s.at(t, e_(t) * 4)[:2], 1) for t in (2.06, 1.5)] + [(*(s.E + (s.o if ea < 0 else s.m) * s.w[2] * 5), 1)] + [(*s.at(t, e_(t) * 4)[:2], 1) for t in (.5, -.15)]]
        return [[(*s.at(t, e * v)[:2], k) for t, v, k in q] + [(*s.at(t, e * 4)[:2], 1) for t in (q[-1][0], q[0][0])] for e, q in ((ea, [(-.15, .95, 1), (.14, b + .32, 0), (.44, b + .10, 0), (.72, b + .20, 0), (.98, 1., 1)]), (ed, [(1.0, .98, 1), (1.18, b + .34, 0), (t2 - .1, b, 0), (t2, b - .22, 1), (t2 - .13, b + .05, 1), (t2 + .16, b + .16, 0), (2.06, b + .06, 1)]))]
    def folds(s, t0=0., vary=0):
        """The folds by name: root, middle, tip, foot. vary: another number, other lengths (the left and the right sleeve of one coat)."""
        r = np.random.RandomState(17 + vary); j = lambda v, z=.14: v * (1 + r.uniform(-z, z)); p = lambda t, e: V(s.at(t, e)); X = s.X; z = s.w[2]
        if s.bend > 140: return dict(step=(p(.62, 1.), p(.58, j(.5)), p(.50, j(-.05)), p(.72, 1.)), crook=(p(1.0, 1.), p(.96, .5), p(1.02, j(.0)), p(1.10, 1.)), wrist=(p(1.84, -1.), p(1.74, -.55), p(1.62, -.25), p(1.92, -1.)))
        k = t0 + (s.ta - t0) * .62; st = V(s.at(k, 1.)) + s.a * z * .02 - s.na * z * .03; R = s.E + s.o * z - X; l = np.hypot(*R); u = unit(R); q = lambda f, g: X + u * l * f + rot(u) * l * g * (1 if rot(u) @ s.a > 0 else -1)
        F = dict(step=(st, st + (-s.na * .8 - s.a * .16) * z * j(.62), st + (-s.na * 1.5 - s.a * .42) * z * j(.70), st + (X - st) * (.70 if s.round != 'in' else .42) - s.na * z * .02),
                 crook=(X, q(.22, -.10), q(j(.42), -.14), X + (st - X) * .22),
                 under=(X, q(.36, .16), q(j(.74), .22), X + s.d * z * .20 - s.nd * z * .02))
        if s.td < 1.62: F['over'] = (X + s.d * z * .42 - s.nd * z * .02, X + s.d * z * .50 - s.nd * z * .32, X + s.d * z * .44 - s.nd * z * j(.62), None)
        if s.ta > .50: F['pit'] = (p(t0 + .10, 1.0), p(t0 + .17, .60), p(t0 + .26, j(.18)), p(t0 + .20, 1.0))
        F['wrist'] = (p(1.97, -.10), p(1.86, -.02), p(1.72, j(-.10)), p(1.98, -.28)); return F
    def paint(s, c, P, m='coat', dark=DARK, t0=0., cap=(), without=(), more=(), vary=0, depth=.42, scale=1., ink_from=(0, 0), shades=None, edge=True, neck=None):
        """cap: points over the shoulder, from the crook side to the elbow side, where the sleeve grows out of the coat (no line there). ink_from: how much of the beginning of the outer and the inner line is left out (points of the row). more: rows for fold(): (pts, foot)."""
        top = []
        if neck is not None:                                                    # from the collar to the shoulder: one slope, the same points for paint and ink
            N = V((s.inside_(t0)[0] if s.round == 'in' else s.outside(t0))[0]); k = V(neck); d = N - k; n = rot(unit(d)); n = n if n[1] < 0 else -n; top = [(*k, 1), (*(k + d * .55 - n * np.hypot(*d) * .05), 0), (*N, 1)]; cap = [*top[::-1][1:], *cap] if s.round == 'in' else [*cap, *top[:-1]]
        K = s.shape(t0, cap); fill(c, K, P[m]); D = np.asarray(dark)
        with inside(c, K):
            for q in (shades if shades is not None else s.shade(dark, depth)): fill(c, q, P[m + '2'])
            for n, (r, mid, t, foot) in s.folds(t0, vary).items():
                if n not in without: fold(c, P, m, [r, mid, t], foot=foot, w=0, scale=scale, lw=.85 if n != 'over' else .75, hollow=dict(step=.42, crook=.6, under=.3).get(n, .36), ink_=n != 'wrist')
            for q in more: fold(c, P, m, q[0], foot=q[1] if len(q) > 1 else None, w=0 if len(q) < 2 else 24, scale=scale)
        A, B, C = s.inside_(t0); O = s.outside(t0)[ink_from[0]:]
        if top: ledge(c, P, m, top, scale=scale, a=.12, b=.01, w=1.)
        if edge:
            ledge(c, P, m, O, scale=scale, a=.05); ledge(c, P, m, [O[-1], (*(s.W + s.d * s.w[4] * .10), 0), s.at(2, 1, 1)], scale=scale, w=1.)
            for q in (A[ink_from[1]:], B, C): q and len(q) > 1 and ledge(c, P, m, q, scale=scale, a=.03, b=.03)
        s.K = K; return s
    def cast(s, c, P, m, on, shift=(.05, .16), t0=0., cap=(), tone='2'):
        """What the arm throws on the body (on: the shape of the body): its own shape, a hand's breadth further down. Before the sleeve is painted."""
        K = pen.moved(path(s.shape(t0, cap)), shift[0] * s.head, shift[1] * s.head); c.save(); c.clipPath(path(pen.row(on)) if not isinstance(on, skia.Path) else on, True); c.drawPath(K, paint(P[m + tone])); c.restore()
    def seam(s, c, P, m, r, w=.8, scale=1., a=.45, b=.02): ink(c, r, LW * w * scale, P[m + '_'], a, b, .06)


def hewn(shape, tol=9., soft_=.22, corner=62):
    """An outline as a hand draws it: straight pieces with corners instead of a curve like bent wire. shape: a path or a row of points; tol: how far the straight piece may leave the curve (points of the sheet); soft_: how much of every corner is rounded; a turn of more than `corner` degrees stays sharp. Gives a row for fill() and ledge(). Of several pieces the largest."""
    import cv2
    q = max(_rings(shape), key=lambda z: abs(cv2.contourArea(z.astype(np.float32)))) if isinstance(shape, skia.Path) else pen.line(shape, True); a = cv2.approxPolyDP(q.astype(np.float32).reshape(-1, 1, 2), float(tol), True).reshape(-1, 2).astype(float); n = len(a); R = []
    for i in range(n):
        p, u, v = a[i], a[i - 1], a[(i + 1) % n]; lu, lv = np.hypot(*(u - p)), np.hypot(*(v - p)); turn_ = abs(math.degrees(math.acos(np.clip(unit(p - u) @ unit(v - p), -1, 1))))
        if turn_ > corner: R.append((*p, 1)); continue
        k = min(lu, lv) * soft_; R += [(*(p + unit(u - p) * k), 0), (*(p + unit(v - p) * k), 0)]
    return R


def _rings(p):
    out, now = [], []
    for verb, pts in p:
        if verb == skia.Path.kMove_Verb: now and out.append(np.array(now)); now = [(pts[0].x(), pts[0].y())]
        elif verb == skia.Path.kLine_Verb: now.append((pts[1].x(), pts[1].y()))
        elif verb in (skia.Path.kQuad_Verb, skia.Path.kConic_Verb): a, b, c_ = [np.array((z.x(), z.y())) for z in pts[:3]]; now += [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c_) for t in np.linspace(0, 1, 7)[1:]]
        elif verb == skia.Path.kCubic_Verb: a, b, c_, d = [np.array((z.x(), z.y())) for z in pts[:4]]; now += [tuple((1 - t) ** 3 * a + 3 * t * (1 - t) ** 2 * b + 3 * t * t * (1 - t) * c_ + t ** 3 * d) for t in np.linspace(0, 1, 9)[1:]]
    now and out.append(np.array(now)); return [z for z in out if len(z) > 3]
