"""skirt.py: a long skirt on a posed body that stands. Nobody calls it: wear.skirt takes it for whoever stands on both feet with her front towards us, and draws all others (who walks, sinks into a curtsy, gathers her skirt, turns her back) as before.

    S = Skirt(b, band, carry='right')         b: body.Body, band: the line under the breast from left to right (b.front('trunk', .70, .012)), carry: the leg that carries (her own left or right)
    S.draw(c, P)                              paints it and returns its shape       S.at(f, z): a place on the cloth: f 0 the left edge in the picture, 1 the right one; z metres above the floor

The cloth falls from under the breast, lies on the hip that carries, hangs free beside it, is pushed by the other knee and breaks on the floor. A few folds, each begins somewhere and runs out before the hem; between them quiet cloth.
One shade on the side away from the light, its edge goes round the belly, over the free thigh, in under the knee."""
import math, numpy as np
from body import *
from wear import cloth
import pen
unit3 = lambda v: v / max(1e-9, float(np.linalg.norm(v)))
ORDER = 'left', 'right'


def carries(b):
    """Which leg carries her: the foot that is nearer to the middle of her breast"""
    m = b.J3['spine top']; return min(ORDER, key=lambda s: math.hypot(*(b.J3[s + ' ankle'] - m)[:2]))


def quiet(b):
    """Does she stand on both feet, a step apart at most, with her front towards us?"""
    a, z = (b.J3[s + ' ankle'] for s in ORDER); toes = sum((b.J3[s + ' ball of foot'] - b.J3[s + ' ankle']) * (1, 1, 0) for s in ORDER); hips = [b.J3[s + ' hip'][2] - b.J3[s + ' knee'][2] for s in ORDER]
    return max(a[2], z[2]) < .16 and math.hypot(*(a - z)[:2]) < .42 and min(hips) > .30 and float(unit3(toes) @ (b.c['fwd'] * (1, 1, 0))) < -.25


def through(Z, X, z):
    """A soft curve through (Z, X) that never overshoots (monotone cubic)."""
    Z, X, z = (np.asarray(v, float) for v in (Z, X, z)); o = np.argsort(Z); Z, X = Z[o], X[o]; h = np.diff(Z); d = np.diff(X) / h; m = np.zeros(len(Z)); m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(Z) - 1): m[i] = 0 if d[i - 1] * d[i] <= 0 else 2 / (1 / d[i - 1] + 1 / d[i])
    i = np.clip(np.searchsorted(Z, z) - 1, 0, len(h) - 1); t = np.clip((z - Z[i]) / h[i], 0, 1); return X[i] * (1 + 2 * t) * (1 - t) ** 2 + m[i] * h[i] * t * (1 - t) ** 2 + X[i + 1] * t * t * (3 - 2 * t) + m[i + 1] * h[i] * t * t * (t - 1)


class Skirt:
    def __init__(s, b, band, carry='right', full=1., train=.05, m='dress', lee=None, pen_=CON, seed=0, sway=0.):
        s.lee = (pen.LIGHT[0] < 0) if lee is None else lee; s.w, s.wi, s.small, s.seed = pen_, pen_ * INN / CON, b.m1 < 220, seed                     # lee: the shade lies on the right of the picture. small: a figure in a crowd, half of the folds
        s.b, s.m, s.carry, s.free = b, m, carry, 'left' if carry == 'right' else 'right'; J = b.J3; s.cm = b.m1 / 100; s.band = np.asarray(band, float)
        l = J['left hip'] - J['right hip']; l[2] = 0; s.l = unit3(l); s.f = np.array([s.l[1], -s.l[0], 0.]) if np.cross(s.l, [0, 0, 1.]) @ (0, -1, 0) < 0 else np.cross(s.l, [0, 0, 1.]); s.f = s.f if s.f @ (b.J3['left ball of foot'] - b.J3['left ankle']) > 0 else -s.f
        X = lambda p: float(b.at(p)[0]); Hm = J['hips middle']; s.kn = J[s.free + ' knee'] + s.f * .07; s.kc = J[carry + ' knee'] + s.f * .06
        mid = (J['left ankle'] + J['right ankle']) / 2 * (1, 1, 0) * .5 + Hm * (1, 1, 0) * .5; s.mid = mid; cm = s.cm; s.right_free = X(J[s.free + ' knee']) > X(J[carry + ' knee'])
        yz = lambda p: float(b.at(np.array([*p[:2], 0.]))[1]); s.y0 = float(b.at(mid)[1]); s.k = b.metre(mid); s.ztop = (s.y0 - float(s.band[:, 1].mean())) / s.k                       # heights are measured in the picture at the depth of the body
        hipz, knz = float(Hm[2]) - .03, float(J[s.free + ' knee'][2]); E = {t: b.ends('trunk', t, .022) for t in (-.08, .06, .30)}; Zt = lambda t: (s.y0 - float((E[t][0][1] + E[t][1][1]) / 2)) / s.k; s.hipz, s.knz = hipz, knz
        def side(i):
            o = -1 if i == 0 else 1; free = (i == 1) == s.right_free; h = float(E[-.08][i][0]); w = float(E[.30][i][0]); k = X(J[(s.free if free else carry) + ' knee']) + o * 6.5 * cm; top = float(s.band[-i][0]); out = lambda a, b_: max(a * o, b_ * o) * o
            if free: Q = [(s.ztop, top), (Zt(.30), out(w + o * 2.6 * cm, (top + h) / 2)), (Zt(-.08), h + o * 1.6 * cm), (.66, out(h + o * 2.2 * cm, k + o * 1.5 * cm)), (knz, out(k + o * 3.4 * cm, h + o * 2.8 * cm)), (.27, out(k, h) + o * 5.8 * cm * full), (.09, out(k, h) + o * 8.6 * cm * full), (0., out(k, h) + o * (11.5 + 100 * train) * cm * full)]
            else: Q = [(s.ztop, top), (Zt(.30), out(w + o * .9 * cm, (top + h) / 2 - o * 1.2 * cm)), (Zt(-.08), h + o * .5 * cm), (.70, h + o * .1 * cm), (knz, h - o * 1.2 * cm), (.27, h - o * .4 * cm), (.09, h + o * 2.0 * cm * full), (0., h + o * 5.0 * cm * full)]
            return np.array(Q)
        s.Q = [side(0), side(1)]
        for i, o in ((0, -1), (1, 1)): Q = s.Q[i]; top, over = Q[0, 1], max(0., (Q[2, 1] - Q[0, 1]) * o - 7.5 * cm); Q[2:5, 1] -= o * over * np.array([.50, .38, .15]); Q[1, 1] = top + (Q[2, 1] - top) * .66      # from the band the cloth falls straight over the hip, no waist and no bustle; where the body stands out behind, half of it is lost in the cloth
        s.sway = sway * s.k                                                                                               # how far the hem trails, in metres
        s.sag = [(s.ztop, float(s.band[len(s.band) // 2][1] - (s.band[0][1] + s.band[-1][1]) / 2)), (hipz, .012 * s.k), (knz, .022 * s.k), (0., float(b.at(mid + s.f * .23)[1]) - s.y0 - 0 * cm)]

    def X(s, i, z): return through(s.Q[i][:, 0], s.Q[i][:, 1], z)
    def at(s, f, z, dx=0., dy=0.):
        z_ = min(max(z, 0.), s.ztop); a, b = (float(s.X(i, z_)) + s.sway * (1 - z_ / s.ztop) ** 1.5 for i in (0, 1)); q = np.array(s.sag); y = s.y0 - z * s.k + float(through(q[:, 0], q[:, 1], z_)) * (1 - (2 * min(max(f, 0), 1) - 1) ** 2) ** .8; tilt = (s.band[-1][1] - s.band[0][1]) * (z_ / s.ztop) ** 2 * (f - .5); return np.array([a + (b - a) * f + dx * s.cm, y + tilt + dy * s.cm])
    def fk(s): x = float(s.b.at(s.kn)[0]); a, b = float(s.X(0, s.knz)), float(s.X(1, s.knz)); return (x - a) / (b - a)
    def hem(s):
        """Uneven, on the floor: (f, how many centimetres above it, corner)."""
        R = [(0, .3, 0), (.10, -.2, 0), (.19, 1.2, 1), (.25, 3.3, 0), (.35, 3.9, 0), (.42, .6, 1), (.50, -.9, 0), (.60, .5, 0), (.68, 2.3, 0), (.75, .9, 1), (.86, -1.0, 0), (1., .2, 0)]; return R if s.right_free else [(1 - f, h, k) for f, h, k in R[::-1]]
    def shape(s):
        Z = [s.ztop, *np.linspace(s.ztop - .06, .05, 13)]; L = [(*s.at(0, z), 0) for z in Z]; R = [(*s.at(1, z), 0) for z in Z]; H = [(*s.at(f, 0, 0, -h), k) for f, h, k in s.hem()]; H[0] = (*H[0][:2], 1); H[-1] = (*H[-1][:2], 1)
        return L[1:], R[1:], H, [(*L[0][:2], 1)] + L[1:] + H + R[1:][::-1] + [(*R[0][:2], 1)] + [(*p, 0) for p in s.band[::-6]][1:-1]

    def shoes(s, c, P, m=('#2a1c24', '#170e16', '#120a12')):
        """One toe of a black slipper under the hem of the leg that carries, a smaller one before the free leg."""
        for f, w, h in ((.31, 7.6, 5.2), (.70, 4.6, 2.6)):
            f = f if s.right_free else 1 - f; p = s.at(f, 0); o = (-1 if s.b.at(s.mid + s.f * .1)[0] < s.b.at(s.mid)[0] else 1) * s.cm; K = [(p[0] - o * w * .55, p[1] - 3.4 * s.cm, 1), (p[0] - o * w * .5, p[1] + .1 * s.cm, 0), (p[0] + o * w * .2, p[1] + h * .32 * s.cm, 0), (p[0] + o * w * .62, p[1] + .1 * s.cm, 0), (p[0] + o * w * .50, p[1] - 1.8 * s.cm, 0), (p[0] + o * .1 * w, p[1] - 3.6 * s.cm, 1)]
            area(c, K, m[0]); con(c, K, m[2], s.w * .7, 0, 0, closed=True)

    def paint(s, c, P):
        lit, sh, dk, ln = cloth(P, s.m); *_, K = s.shape(); s.path = path(R0(K)); area(c, K, lit); kz, hz, t = s.knz, s.hipz, s.ztop; lee, r = s.lee, s.right_free; fk = min(.72, max(.28, s.fk())); fk = fk if lee else 1 - fk; A = lambda f, z, k=0: (*s.at(f if 0 <= f <= 1 else f, z), k) if lee else (*s.at(1 - f, z), k)
        with inside(c, s.path):
            if lee == r: S = [A(.66, t + .02, 1), A(.70, t - .10), A(.80, hz + .12), A(.82, hz - .02), A(.84, .70), A(fk + .20, kz + .04), A(fk + .17, kz - .05), A(fk - .02, kz - .11, 1), A(fk + .05, .26), A(fk + .02, .12), A(fk + .06, -.03, 1), A(1.3, -.03, 1), A(1.3, t + .02, 1)]; V = [A(fk - .09, kz + .01, 1), A(fk - .15, kz - .10), A(fk - .20, .27), A(fk - .20, .16), A(fk - .27, .06), A(fk - .25, -.03, 1), A(fk - .09, -.03, 1), A(fk - .14, .08), A(fk - .11, .20), A(fk - .07, .33)]
            else: S = [A(.62, t + .02, 1), A(.66, t - .10), A(.60, hz + .14), A(.70, hz), A(.74, .70), A(.66, kz + .02), A(.60, .34), A(.66, .16), A(.60, -.03, 1), A(1.3, -.03, 1), A(1.3, t + .02, 1)]; V = [A(fk + .10, kz + .05, 1), A(fk + .13, .36), A(fk + .10, .2), A(fk + .06, -.03, 1), A(fk + .24, -.03, 1), A(fk + .20, .2), A(fk + .17, .38)]
            area(c, V, sh); area(c, S, sh); s.folds(c, sh, ln)

    def fold(s, c, K, wide, sh, ln, w=1., side=1, tone=True):
        """A fold: a line that begins at K[0] and runs out, with a sliver of shade beside it, broadest in the middle."""
        k = line(R0([(*p, 0) for p in K]), step=3.); d = np.gradient(k, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1); n /= np.maximum(1e-6, np.hypot(*n.T))[:, None]; n = n if n[:, 0].mean() * side > 0 else -n; u = np.linspace(0, 1, len(k)); g = np.sin(np.pi * u ** .8) ** 1.1 * wide * s.cm
        if tone and not (s.small and wide < 1.): area(c, [(*p, 0) for p in k[::5]] + [(*p, 0) for p in (k + n * g[:, None])[::-5]], sh)
        inn(c, [(*p, 0) for p in k[::5]], ln, w * s.wi, .05, .55)

    def folds(s, c, sh, ln):
        fk, kz, hz, t = min(.72, max(.28, s.fk())), s.knz, s.hipz, s.ztop; r = s.right_free; j = ((s.seed * 37) % 11 - 5) / 5 * .05; F = lambda f: (lambda v: v if r else 1 - v)(f + j * math.sin(math.pi * min(1, max(0, f)))); o = 1 if r else -1; A = lambda f, z: s.at(f, z); g = fk if r else 1 - fk                                 # g: the free knee, counted from the side of the leg that carries
        for f, e, d in ((.16, .11, .085), (.27, .25, .045), (.49, .50, .10), (.80, .83, .06))[::2 if s.small else 1]: s.fold(c, [A(F(f), t - .012), A(F((f + e) / 2 + .01), t - .012 - d * .5), A(F(e), t - .012 - d)], .8, sh, ln, .9)      # the gathers under the band
        s.fold(c, [A(F(.03), hz + .02), A(F(.12), hz - .055), A(F(.25), hz - .110), A(F(.41), hz - .125)], 1.0, sh, ln, side=-o)                      # three lie on the hip that carries and spread from there: to the free thigh,
        s.fold(c, [A(F(.015), hz - .045), A(F(.09), hz - .150), A(F(.21), hz - .285), A(F(.33), kz - .03), A(F(.40), kz - .13)], 1.9, sh, ln, side=-o)  # to the free foot, the longest,
        s.small or s.fold(c, [A(F(.01), hz - .13), A(F(.05), hz - .22), A(F(.12), hz - .30)], .8, sh, ln, .9, side=-o)                                  # and a short one down the thigh
        s.fold(c, [A(F(.13), kz + .01), A(F(.165), kz - .12), A(F(.15), .24), A(F(.09), .12)], 1.1, sh, ln, side=1)                                   # hangs down beside the leg that carries
        s.fold(c, [A(F(g - .06), kz + .015), A(F(g - .10), kz - .10), A(F(g - .15), .24), A(F(g - .13), .07)], .1, sh, ln, tone=False)               # breaks under the knee, runs down along the shin
        s.fold(c, [A(F(.30), .150), A(F(.335), .085), A(F(.42), .035)], 1.2, sh, ln, .9)                                                         # the cloth is too long and breaks on the floor
        s.fold(c, [A(F(.09), .105), A(F(.13), .055), A(F(.22), .030)], .8, sh, ln, .9)

    def lines(s, c, P, w=None):
        w = w or s.w; ln = P[s.m + '_']; L, R, H, _ = s.shape(); con(c, [(*s.band[0], 0)] + L + [(*H[0][:2], 0)], ln, w, .04, .02); con(c, [(*s.band[-1], 0)] + R + [(*H[-1][:2], 0)], ln, w, .04, .02); con(c, H, ln, w, .02, .02)
    def ribbons(s, c, P, hems, trim):
        """Ribbons above the hem, as wear.skirt has them. hems: ((from, to), ...) of the way from the band to the floor"""
        with inside(c, s.path):
            for a, b in hems:
                q = [(*s.at(f, (1 - y) * s.ztop), 0) for y, F in ((a, np.linspace(-.03, 1.03, 14)), (b, np.linspace(1.03, -.03, 14))) for f in F]; area(c, q, P[trim])
                with inside(c, R0(q)): o = (lambda f: f) if s.lee else (lambda f: 1 - f); area(c, [(*s.at(o(f), z), 1) for f, z in ((.70, .4), (.70, -.05), (1.3, -.05), (1.3, .4))], P[trim + '2'])
    def draw(s, c, P, hems=(), trim='gold', shoes=True): shoes and s.shoes(c, P); s.paint(c, P); s.ribbons(c, P, hems, trim); s.lines(c, P); return s.path
