"""hands.py: hands and the things they hold, drawn once and used everywhere. (For the hand of a posed body see give.py first: it chooses between this file, handwork.py, grasp.py and inked.py.)

    NAME(c, P, at=(x, y), size=1.0, turn=0, flip=False, glove=None, sleeve=None, **state)

Units of parts.py: a man's open hand is 158 long, a woman's 142 (a face without its hair 150). P is a palette Pal(BASE, light).
at     where the origin of the hand falls in the picture: the wrist, or the thing that is held. WHERE names the points of every hand, on() finds the `at` that brings one of them to a place.
turn   degrees, clockwise. flip mirrors, so right and left hands are the same drawing. The light stays in the upper left of the picture, however the hand is turned.
glove  None, 'white', a material of P or of THINGS, or four colours. sleeve the same: 'coat' gives a coat sleeve with a shirt cuff; None leaves the bare forearm, `arm` long.
How a hand is built (from the lessons): back or palm first, the thumb, the four fingers as one group on an arc, the gaps last. A finger is straight along the bones, has a corner at the
joints on its back and swells between them on the inside. One shadow with a hard edge on the side away from the light. Nails on one or two fingers at most.
Lessons: animeoutline.com (hands holding something, handshake, hands), clipstudio.net/oekaki/archives/149736, 151412 and 156489, easydrawingguides.com, design.tutsplus.com cms-31925."""
from parts import *

THINGS = dict(nail=['#ffdcd4', '#d29a92', '#9c665f', '#54302e'], glove=['#f5f2f0', '#b9b1c8', '#8b84a4', '#3c3650'], linen=['#f0edf0', '#a7a3c0', '#7c7898', '#3b3650'],
              ivory=['#f4ead2', '#cbb492', '#957a5c', '#4b3426'], ribbon=['#b8324a', '#701a36', '#470f24', '#270812'], gilt=['#e8c072', '#a26d35', '#6b4322', '#3a2112'],
              brass=['#e6c06c', '#9c6c32', '#654222', '#352010'], china=['#f8f5f0', '#bfb6c8', '#8d86a2', '#46405a'], tea=['#a8562c', '#743220', '#4a1f16', '#2a100c'],
              silver=['#e4e8ed', '#959db1', '#59607a', '#262a3e'])


def things(P):
    if not hasattr(P, 'things'): P.things = Pal(THINGS, P.light)
    return P.things


def tones(P, m):
    """Lit, shadow, darkest and line of a material: a name in P or THINGS, or four colours."""
    if m is True or m == 'white': m = 'glove'
    if isinstance(m, (list, tuple)): Q = Pal({'m': list(m)}, P.light); m = 'm'
    else: Q = P if m in P else things(P)
    return Q[m], Q[m + '2'], Q[m + '3'], Q[m + '_']


# ---- rows and curves -------------------------------------------------------------------------------------------------
def unit(v): l = math.hypot(v[0], v[1]) or 1e-6; return np.array([v[0] / l, v[1] / l])
def pts(J): return np.array([(x, y) for x, y, _ in row(J)], float) if not isinstance(J, np.ndarray) else J.astype(float)
def mix(a, b, t): return [(x + (u - x) * t, y + (v - y) * t, k) for (x, y, k), (u, v, _) in zip(row(a), row(b))]


def keys(t, *K):
    """Drawings at equal steps between 0 and 1, and what lies between them."""
    t = max(0, min(1, t)) * (len(K) - 1); i = min(int(t), len(K) - 2); return mix(K[i], K[i + 1], t - i)


def trace(P, closed=False, step=.6):
    """The curve through the points, close together, and where each point lies on it."""
    from pen import segments
    out, at_ = [], [0]; S = segments(P, closed)
    for a, c1, c2, b in S:
        n = max(3, int((math.dist(a, c1) + math.dist(c1, c2) + math.dist(c2, b)) / step)); t = np.arange(n) / n; u = 1 - t
        out.append(np.outer(u**3, a) + np.outer(3 * u * u * t, c1) + np.outer(3 * u * t * t, c2) + np.outer(t**3, b)); at_.append(at_[-1] + n)
    out.append(np.array([S[-1][3]])); return np.concatenate(out), at_


def tidy(J, w):
    """A finger that points at us loses the joints that fall together."""
    J, w = list(J), list(w); i = 1
    while i < len(J) - 1:
        if math.dist(J[i], J[i - 1]) < w[i] * .36 or math.dist(J[i], J[i + 1]) < w[i] * .30: del J[i], w[i]
        else: i += 1
    if math.dist(J[-1], J[-2]) < w[-1] * .5: J[-1] = J[-2] + unit(J[-1] - J[-2]) * w[-1] * .5
    return np.array(J), w


def contour(J, w, back=1, cap=False, boxy=.55):
    """A finger from the root to the tip as a row, and the number of the tip in it. back 1: its back lies to the left of the way from root to tip."""
    n = len(J); d = [unit(J[i + 1] - J[i]) for i in range(n - 1)]; N = [back * np.array([v[1], -v[0]]) for v in d]; L = [math.dist(J[i], J[i + 1]) for i in range(n - 1)]; A, B = [], []
    put = lambda Q, p, k=0: Q.append((float(p[0]), float(p[1]), k)); put(A, J[0] + N[0] * w[0] / 2); put(B, J[0] - N[0] * w[0] / 2)
    for i in range(n - 2):
        m = J[i] + d[i] * L[i] * .5; wm = (w[i] + w[i + 1]) / 2; W1 = w[i + 1]
        if L[i] > wm * 1.1: put(A, m + N[i] * wm * .485); put(B, m - N[i] * wm * .515)
        co = float(np.clip(np.dot(d[i], d[i + 1]), -1, 1)); phi = math.degrees(math.atan2(-float(np.dot(d[i + 1], N[i])), co)); bis = unit(N[i] + N[i + 1]); k = 1 / max(.55, math.cos(math.radians(abs(phi) / 2)))
        out, inn, s = (A, B, 1) if phi >= 0 else (B, A, -1); j = J[i + 1]
        if abs(phi) < 13: put(out, j + s * bis * W1 * .51)
        else:
            e = min(L[i] * .34, L[i + 1] * .34, W1 * .5); put(out, j - d[i] * e + s * N[i] * W1 * .5); put(out, j + s * bis * W1 * .5 * (1 + (k - 1) * boxy)); put(out, j + d[i + 1] * e + s * N[i + 1] * W1 * .5)
        put(inn, j - s * bis * W1 * .485 * min(k, 1.3), abs(phi) > 50)
    dl, Nl, E, wt, wd, l = d[-1], N[-1], J[-1], w[-1], w[-2], L[-1]
    if l > wt * 1.5: put(A, J[-2] + dl * l * .45 + Nl * (wd * .55 + wt * .45) * .49); put(B, J[-2] + dl * l * .5 - Nl * (wd * .5 + wt * .5) * .52)
    put(A, E - dl * wt * .40 + Nl * wt * .44); T = (*(E + Nl * wt * .04), 0); put(B, E - dl * wt * .42 - Nl * wt * .46)
    R = ([(*(J[0] - d[0] * w[0] * .5), 0), (*(J[0] - d[0] * w[0] * .38 + N[0] * w[0] * .36), 0)] if cap else []) + A
    return R + [T] + B[::-1] + ([(*(J[0] - d[0] * w[0] * .38 - N[0] * w[0] * .36), 0)] if cap else []), len(R)


def straight(J, w, back=1, tip=.5):
    """A finger as it is drawn in television anime (read off fourteen real hands under a grid): straight segments, a corner on the knuckle, a notch on the inside of the bend, the back flat to the nail, the pad round, the end narrow. Same answer as contour()."""
    n = len(J); d = [unit(J[i + 1] - J[i]) for i in range(n - 1)]; N = [back * np.array([v[1], -v[0]]) for v in d]; L = [math.dist(J[i], J[i + 1]) for i in range(n - 1)]; A, B = [], []
    put = lambda Q, p, k=0: Q.append((float(p[0]), float(p[1]), k)); put(A, J[0] + N[0] * w[0] / 2, 1); put(B, J[0] - N[0] * w[0] / 2, 1)
    for i in range(n - 2):
        W1 = w[i + 1]; j = J[i + 1]; co = float(np.clip(np.dot(d[i], d[i + 1]), -1, 1)); phi = math.degrees(math.atan2(-float(np.dot(d[i + 1], N[i])), co)); bis = unit(N[i] + N[i + 1]); k = min(1.6, 1 / max(.55, math.cos(math.radians(abs(phi) / 2)))); out, inn, s = (A, B, 1) if phi >= 0 else (B, A, -1)
        if i == 0 and L[0] > W1 * 1.4: m = J[0] + d[0] * L[0] * .52; put(B if s > 0 else A, m - s * N[0] * (w[0] + W1) / 2 * .54)                       # the flesh of the first bone, on the inside
        put(out, j + s * bis * W1 * .5 * (1 + (k - 1) * .92), int(abs(phi) > 9)); put(inn, j - s * bis * W1 * .455 * min(k, 1.25), int(abs(phi) > 22))
    dl, Nl, E, wt, wd, l = d[-1], N[-1], J[-1], w[-1], w[-2], L[-1]
    put(A, J[-2] + dl * l * .50 + Nl * (wd * .60 + wt * .40) * .49); put(A, E - dl * min(wt * .70, l * .34) + Nl * wt * .47); put(B, J[-2] + dl * l * .52 - Nl * (wd * .62 + wt * .38) * .54); put(B, E - dl * min(wt * .62, l * .31) - Nl * wt * .46); return A + [(*(E - Nl * wt * .05), 0)] + B[::-1], len(A)


def fold(J, limit=100):
    """Where a finger folds back over itself: there it becomes two pieces."""
    for i in range(1, len(J) - 1):
        a, b = unit(J[i] - J[i - 1]), unit(J[i + 1] - J[i])
        if math.dist(J[i], J[i - 1]) > 2 and math.dist(J[i], J[-1]) > 3 and math.degrees(math.acos(np.clip(np.dot(a, b), -1, 1))) > limit: return i


# ---- one hand --------------------------------------------------------------------------------------------------------
class Hand:
    """with Hand(...) as h: h.finger, h.thumb, h.body, h.sleeve, h.line, h.dark. Drawn from the back to the front. k: women's hands are the same drawing, smaller, with thinner fingers."""
    KIND = dict(woman=(.90, 13.2, 12.2, 10.6, 7.6), small=(.86, 12.8, 12.0, 10.6, 8.2), man=(1.0, 16.6, 15.6, 14.0, 11.4), big=(1.0, 20.6, 19.8, 18.2, 15.2))

    def __init__(h, c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, kind='man', angle=0, origin=(0, 0)):
        k, *w = h.KIND[kind]; h.c, h.P, h.T, h.kind, h.glove, h.k = c, P, things(P), kind, glove, k; h.set = (at, size * k, turn, flip, angle, origin); h.w = W / k
        h.W = [v / k * (1.08 if glove else 1) for v in w]; h.W[3] *= 1.25 if glove else 1; h.lit, h.sh, h.dk, h.ln = tones(P, glove or 'skin'); h.nailc = blend(h.lit, h.T['nail'], .55); h.all = skia.Path()
        r = lambda v, a: (v[0] * math.cos(a) + v[1] * math.sin(a), -v[0] * math.sin(a) + v[1] * math.cos(a)); v = r((-.55, -.84), math.radians(turn)); v = (-v[0], v[1]) if flip else v; h.L = np.array(r(v, math.radians(angle)))

    def __enter__(h):
        (x, y), s, t, f, a, o = h.set; c = h.c; c.save(); c.translate(x, y); c.rotate(t); c.scale(-s if f else s, s); c.rotate(a); c.translate(-o[0], -o[1]); return h

    def __exit__(h, *_): h.c.restore()

    def level(h, at=None):
        """A place for a thing that does not lean with the hand: with h.level(): origin at the point that is held, upright, in full units."""
        class L_:
            def __enter__(s): o = at or h.set[5]; h.c.save(); h.c.translate(*o); h.c.rotate(-h.set[4]); h.c.scale(1 / h.k, 1 / h.k)
            def __exit__(s, *_): h.c.restore()
        return L_()

    def ink(h, D, w=1.0, a=7, b=9, thin=.3, colour=None):
        l = float(np.hypot(*np.diff(D, axis=0).T).sum()) or 1; ink(h.c, D, h.w * w, colour or h.ln, min(.45, a / l), min(.45, b / l), thin)

    def line(h, R, w=.70, a=.4, b=.55): ink(h.c, trace(R)[0], h.w * w, h.ln, a, b, .06)

    def add(h, S): h.all = skia.Op(h.all, S, skia.PathOp.kUnion_PathOp) or h.all

    def shape(h, draw):
        """The outline of what draw() would draw, without drawing it: for the shadow a hand throws on the thing it holds."""
        c, a = h.c, h.all; h.all = skia.Path(); r = skia.PictureRecorder(); h.c = r.beginRecording(skia.Rect.MakeWH(9, 9)); draw(); S = h.all; h.c, h.all = c, a; return S

    def dark(h, R, colour=None):
        """A shadow that falls on everything drawn so far."""
        with inside(h.c, h.all): h.c.drawPath(poly(trace(R, True)[0]), paint(colour or h.sh))

    def finger(h, J, f=1.0, back=1, trim=(0, 0), nail=None, ticks='', shade=.38, dim=False, w=None, over=True, side=None, boxy=.55, wait=False, root=1):
        """J: knuckle, two joints, tip. f: how thick. trim: how much of each side is left without a line at the root. nail: None, or -1..1 how far it is turned to a side. ticks: '1a 2b 1m' creases at the joints.
        dim: lies in the shadow. over: when the finger is folded, its end lies in front (palm side). wait: draws only the root and returns a function for the end. root 0: the shadow begins softly, because the root lies on the hand."""
        J = pts(J); w = [v * f for v in (w or h.W[:len(J)])]; i = fold(J); kw = dict(back=back, shade=shade, dim=dim, side=side, boxy=boxy); r_ = root
        if i is None: h._piece(J, w, trim=trim, nail=nail, ticks=ticks, root=r_, **kw); return (lambda: None) if wait else None
        root = lambda: h._piece(np.array([*J[:i], J[i] + unit(J[i] - J[i - 1]) * w[i] * .5]), [*w[:i], w[i]], trim=trim, root=r_, **kw); end = lambda: h._piece(J[i:], w[i:], cap=True, nail=nail, ticks=' '.join(f'{int(t[0]) - i}{t[1]}' for t in ticks.split() if int(t[0]) > i), **kw)
        if wait: root(); return end
        (root(), end()) if over else (end(), root())

    def thumb(h, J, f=1.0, root=0, **k): w = h.W[0]; return h.finger(J, f, w=[w * 1.12, w * 1.20, w * 1.10, w * .84][-len(pts(J)):], root=root, **k)

    def end(h, J, f=1.0, **k):
        """Only the last bones of a finger that comes from behind a thing: both ends are round."""
        J = pts(J); h._piece(J, [v * f for v in h.W[4 - len(J):]], cap=True, **k)

    def _piece(h, J, w, back=1, cap=False, trim=(0, 0), nail=None, ticks='', shade=.38, dim=False, side=None, boxy=.55, root=1):
        c = h.c; J, w = tidy(J, w); R, k = contour(J, w, back, cap, boxy); D, at_ = trace(R, cap); it = at_[k]; S = poly(D); h.add(S); c.drawPath(S, paint(h.sh if dim else h.lit))
        a, b = _even(D[:it + 1], 60), _even(D[it:][::-1], 60)
        if shade and not dim:
            s = side or ('a' if np.dot((a - b).mean(0), h.L) < 0 else 'b'); p, o = (a, b) if s == 'a' else (b, a); g = np.interp(np.linspace(0, 1, 60), [0, .14, .40, .56, .80, .94, 1], [1.12 if root else 0, .98 if root else .10, 1.06, .90, 1.0, .62, 0]); g = np.convolve(np.pad(g, 4, 'edge'), np.ones(9) / 9, 'valid')[:, None] * shade
            with inside(c, S): c.drawPath(poly(p + (p - o) * .2, (p + (o - p) * g)[::-1]), paint(h.sh))
        if nail is not None and not h.glove:
            d = unit(J[-1] - J[-2]); N = np.array([d[1], -d[0]]); E, v = J[-1] + N * nail * w[-1] * .30, w[-1]; q = v * .31 * (1 - .42 * abs(nail)); e = lambda x, y: (*(E - d * v * x + N * y), 0)
            K = [e(1.02, q * .86), e(.62, q * 1.04), e(.22, q * .82), e(.09, 0), e(.22, -q * .82), e(.62, -q * 1.04), e(1.02, -q * .86)]; Q = trace(K)[0]; c.drawPath(poly(Q), paint(blend(h.sh, h.T['nail'], .2) if dim else h.nailc)); h.ink(Q, .55, 3, 3, .2)
        h.ink(D[int(trim[0] * it):len(D) - int(trim[1] * (len(D) - it))], 1.0, 5, 5, .4)
        for t in ticks.split():
            i, s = int(t[0]), t[1]
            if not 0 < i < len(J) - 1: continue
            d0, d1 = unit(J[i] - J[i - 1]), unit(J[i + 1] - J[i]); N = unit(back * np.array([d0[1] + d1[1], -d0[0] - d1[0]])); u = unit(d0 + d1); v = w[i]
            if s == 'm': h.line([(*(J[i] - N * v * .24), 0), (*(J[i] + u * v * .07), 0), (*(J[i] + N * v * .22), 0)], .5, .5, .5)
            else: s = 1 if s == 'a' else -1; ink(c, trace([(*(J[i] + N * s * v * .50), 0), (*(J[i] + N * s * v * .32 + u * v * .05), 0), (*(J[i] + N * s * v * .12), 0)])[0], h.w * .62, h.ln, .02, .8, .1)

    def body(h, R, arm=None, skip=(), dark=(), edge=0, dim=False):
        """Back or palm: a row from one side of the wrist round the hand to the other. arm: (direction of the elbow in degrees, length, width there) lengthens it to a forearm.
        skip: pairs of point numbers between which there is no line, because fingers grow there. edge: width of the shadow along the side away from the light."""
        c, R, o = h.c, row(R), 0
        if arm:
            h.arm = max(getattr(h, 'arm', 0), arm[1]); a, l, we = arm; a = math.radians(a); d = np.array([math.cos(a), math.sin(a)]); n = np.array([-d[1], d[0]]); p, q_ = np.array(R[0][:2]), np.array(R[-1][:2]); m = (p + q_) / 2; ww = math.dist(p, q_); s = 1 if np.dot(p - m, n) > 0 else -1
            e = lambda s, t, v: (*(m + d * l * t + n * s * v / 2), 0); near = min(.30, 26 / l)          # the wrist bends in a short stretch; behind it the forearm is straight, thinnest above the hand, widest two thirds up to the elbow
            side_ = lambda s: [e(s, 1, we * .97), e(s, .72, we), e(s, (near + .72) / 2, ww * .38 + we * .60), e(s, near, ww * .90)]; R = side_(s) + R + side_(-s)[::-1]; o = 4
        D, at_ = trace(R); S = poly(D); h.add(S); c.drawPath(S, paint(h.sh if dim else h.lit))
        with inside(c, S):
            if edge and not dim: c.drawPath(minus(S, moved(S, *(h.L * edge))), paint(h.sh))
            for q_ in dark: c.drawPath(poly(trace(q_, True)[0]), paint(h.sh))
        a = 0
        for i, j in [*skip, (None, None)]:
            b = len(R) - 1 if i is None else i + o; Q = D[at_[a]:at_[b] + 1]
            if len(Q) > 4: h.ink(Q, 1.0, 4, 4, .5)
            a = 0 if j is None else j + o

    def sleeve(h, m, wrist, angle, w, shirt='linen', length=None, grow=1.5, gap=0):
        """A coat sleeve and the edge of a shirt cuff over the forearm."""
        length = length or max(170, getattr(h, 'arm', 0) + 50); lit, sh, dk, ln = tones(h.P, m); c = h.c; c.save(); c.translate(*wrist); c.rotate(angle); c.translate(gap, 0); t = math.radians(angle); s = 1 if -h.L[0] * math.sin(t) + h.L[1] * math.cos(t) < 0 else -1; a, b = w * .64, w * .80; e = b * grow; q_ = h.w
        if shirt:
            l_, s_, _, n_ = tones(h.P, shirt); S = f"5,{-a} 0,{-a * .5} -1.5,0 0,{a * .5} 5,{a}! 30,{a * 1.1}! 30,{-a * 1.1}!"; fill(c, S, l_); shade(c, S, f"-6,{s * a * .30}! 8,{s * a * .20} 34,{s * a * .16}! 34,{s * a * 2}! -6,{s * a * 2}!", s_); cline(c, f"5,{-a} 0,{-a * .5} -1.5,0 0,{a * .5} 5,{a}", n_, q_ * .9); cline(c, f"5,{-a} 30,{-a * 1.1}", n_, q_ * .9); cline(c, f"5,{a} 30,{a * 1.1}", n_, q_ * .9)
        m_ = min(length, 230)
        top, low = f"17,{-b} {length * .45},{-b * 1.16} {length},{-e}", f"17,{b} {length * .45},{b * 1.16} {length},{e}"; mouth = f"17,{-b} 11.5,{-b * .52} 10,0 11.5,{b * .52} 17,{b}"
        S = [(17, -b, 1)] + row(mouth)[1:-1] + [(17, b, 1)] + row(low)[1:-1] + [(length, e, 1), (length, -e, 1)] + row(top)[1:-1][::-1]; fill(c, S, lit)
        with inside(c, S):
            if new('fold'):                                                                                   # the shadow is a wedge that runs out along the arm, with two short folds at the cuff: no level black strip
                fill(c, f"6,{s * b * .30}! 34,{s * b * .22} {m_ * .36},{s * b * .42} {m_ * .70},{s * b * .80} {m_ * 1.12},{s * b * 1.34}! {m_ * 1.12},{s * e * 2}! 6,{s * e * 2}!", sh)
                fill(c, f"23,{s * b * .34}! 40,{s * b * .02} 62,{-s * b * .20}! 56,{s * b * .10} 44,{s * b * .44}!", sh); fill(c, f"58,{s * b * .52}! 80,{s * b * .20} 108,{s * b * .02}! 98,{s * b * .30} 84,{s * b * .62}!", sh)
            else: fill(c, f"6,{s * b * .34}! 40,{s * b * .20} {m_ * .4},{s * b * .44} {m_ * .72},{s * e * .18} {length + 9},{s * e * .30}! {length + 9},{s * e * 2}! 6,{s * e * 2}!", sh)
            fill(c, f"{m_ * .52},{-s * b * .3}! {m_ * .66},{-s * b * .1} {m_ * .8},{s * b * .4}! {m_ * .70},{s * b * .16}!", sh)
        edge_ = (lambda r: [(*row(r)[0][:2], 1)] + row(r)[1:-1] + [(*row(r)[-1][:2], 1)]) if new('hem') else (lambda r: r); cline(c, mouth, ln, q_); cline(c, edge_(top), ln, q_, .02, .02); cline(c, edge_(low), ln, q_, .02, .02); inner(c, f"26,{-b * .97} 21.5,{-b * .5} 20.5,0 21.5,{b * .5} 26,{b * .98}", ln, q_ * .7, .1, .1); inner(c, f"{m_ * .42},{s * b * 1.1} {m_ * .55},{s * b * .55} {m_ * .70},{s * b * .25}", ln, q_ * .75); inner(c, f"{m_ * .60},{-s * b * 1.2} {m_ * .70},{-s * b * .7} {m_ * .84},{-s * b * .4}", ln, q_ * .7); c.restore()


from parts import _even


# ---- the hands -------------------------------------------------------------------------------------------------------
def palm(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, roll=1.0, kind='man', arm=120):
    """An open hand, for telling a story. roll 0: from the side, at rest; 1: the wrist has turned, the fingers open like a fan. Upright, the thumb on the left."""
    k = lambda *K: keys(roll, *K)
    with Hand(c, P, at, size, turn, flip, glove, kind) as h:
        h.finger(k("12,-58 -10,-86 -30,-96 -46,-94", "24,-54 29,-84 29,-102 24,-118", "27,-62 42,-91 50,-108 54,-125"), .86, -1)
        h.finger(k("13,-64 -8,-101 -30,-114 -48,-113", "14,-65 13,-106 7,-128 -2,-145", "14,-70 18,-112 18,-138 16,-159"), 1.02, -1)
        h.finger(k("11,-68 -5,-112 -26,-129 -45,-133", "4,-71 -5,-116 -15,-140 -24,-156", "-3,-74 -7,-119 -8,-146 -6,-168"), 1.06, -1)
        h.finger(k("6,-68 -4,-110 -20,-132 -36,-145", "-8,-70 -21,-109 -34,-131 -45,-147", "-20,-70 -33,-108 -41,-130 -46,-149"), 1.04, -1)
        h.body(k("-15,0 -18,-16 -22,-36 -18,-58 -9,-82 4,-88 17,-80 23,-66 25,-46 20,-20 16,0", "-17,0 -22,-15 -31,-38 -25,-60 -20,-84 -1,-91 17,-86 33,-60 33,-46 27,-21 17,0", "-18,0 -26,-15 -40,-40 -32,-62 -30,-86 -5,-94 19,-90 35,-76 37,-54 31,-22 18,0"), (86, arm, 42), [(4, 7)], edge=5 + 2 * roll,
               dark=[k("-14,-57! -4,-48 1,-38 0,-26! -3,-37 -7,-47!", "-21,-62! -7,-52 1,-38 -2,-18! -4,-36 -10,-50!", "-29,-68! -10,-57 0,-38 -6,-9! -6,-34 -14,-54!")])
        h.line(k("-14,-56 -7,-49 -3,-41 -1,-31", "-20,-61 -10,-52 -4,-39 -4,-22", "-27,-66 -13,-56 -5,-38 -7,-13"))
        if roll > .6: h.line("-24,-70 -6,-66 16,-72", .55); h.line("33,-58 18,-54 2,-59", .55)
        h.thumb(k("-3,-16 -20,-41 -33,-62 -42,-82", "-6,-18 -30,-42 -47,-62 -58,-83", "-9,-20 -40,-43 -61,-61 -75,-83"), back=1, trim=(.22, .52), nail=None, ticks='2b')
        if sleeve: h.sleeve(sleeve, (0, 4), 86, 38)


def fist(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, open=0.0, kind='big', arm=120):
    """A big fist raised in argument, palm to us. Four drawings: open 0 clenched, .33 a claw, .67 half open, 1 the open palm. Upright, the thumb on the left."""
    if 1 / 3 < open < 2 / 3: open = 1 / 3 if open < .5 else 2 / 3                                  # here the fingers point straight at us: between these two drawings there is none
    k = lambda *K: keys(open, *K)
    with Hand(c, P, at, size, turn, flip, glove, kind) as h:
        F = [h.finger(k("30,-46 32,-62 31,-49 27,-36", "30,-60 38,-79 38,-64 34,-50", "31,-69 43,-99 49,-114 51,-124", "32,-72 47,-105 55,-125 60,-144"), .90, -1, wait=True),
             h.finger(k("11,-52 12,-72 11,-55 10,-40", "11,-70 14,-94 14,-77 11,-59", "12,-80 18,-120 21,-140 21,-152", "13,-84 21,-128 25,-155 27,-178"), .98, -1, wait=True),
             h.finger(k("-9,-54 -10,-75 -10,-57 -9,-41", "-9,-72 -11,-99 -11,-81 -9,-62", "-9,-82 -11,-126 -11,-147 -10,-160", "-8,-87 -10,-135 -9,-164 -7,-188"), 1.0, -1, wait=True),
             h.finger(k("-29,-52 -31,-69 -31,-54 -28,-40", "-30,-66 -34,-91 -34,-74 -31,-57", "-29,-76 -37,-113 -41,-132 -42,-144", "-28,-80 -38,-123 -43,-149 -46,-172"), .98, -1, wait=True)]
        h.body(k("-23,0 -33,-12 -44,-28 -42,-46 -36,-58 -10,-62 14,-60 38,-52 42,-38 38,-18 23,0", "-23,0 -33,-14 -46,-34 -40,-56 -38,-76 -9,-84 16,-82 39,-68 43,-48 39,-25 23,0", "-23,0 -32,-15 -47,-40 -38,-64 -37,-87 -8,-96 18,-93 41,-77 44,-56 39,-27 23,0", "-23,0 -32,-16 -48,-44 -38,-70 -37,-94 -8,-104 19,-101 42,-84 45,-60 39,-28 23,0"), (88, arm, 58), [(4, 7)], edge=7,
               dark=[mix("-34,-42! -6,-33 30,-34 42,-40! 38,-26 26,-28 0,-28 -20,-32!", "-38,-54! -10,-54 14,-52 41,-46! 36,-34 22,-36 4,-40 -18,-44!", open * 3) if open < .5 else mix("-34,-68! -12,-56 0,-37 -6,-10! -6,-37 -16,-54!", "-34,-75! -11,-62 1,-40 -7,-10! -6,-40 -17,-60!", open * 3 - 2)])
        for q_ in F: q_()
        if open < .2: h.line("34,-28 16,-22 0,-10 -4,-3")
        if open < .1: h.dark("-46,-40! -20,-38 6,-39 10,-46! 6,-34 -10,-30 -44,-30!")
        if open > .6: h.line(k("-32,-60 -14,-50 -4,-36 -6,-14", "-32,-60 -14,-50 -4,-36 -6,-14", "-33,-67 -14,-57 -4,-39 -7,-14", "-33,-74 -15,-62 -5,-42 -8,-14")); z = 1 - open; h.line([(-30, -78 + 22 * z, 0), (-8, -74 + 22 * z, 0), (18, -81 + 22 * z, 0)], .55); h.line([(40, -64 + 14 * z, 0), (22, -60 + 14 * z, 0), (2, -66 + 14 * z, 0)], .55)
        h.thumb(k("-12,-14 -40,-27 -32,-46 1,-48", "-12,-19 -46,-34 -50,-56 -25,-66", "-11,-21 -49,-44 -70,-68 -78,-94", "-10,-22 -50,-47 -77,-69 -94,-97"), back=1, trim=(.22, .32 + .2 * open), nail=.15 if open < .25 else None, ticks='2b')
        if sleeve: h.sleeve(sleeve, (0, 4), 88, 50)


def point(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='man', arm=120):
    """A gentleman points to the left: the index is long and bends back a little, the thumb rests on the middle finger."""
    with Hand(c, P, at, size, turn, flip, glove, kind) as h:
        h.finger("-46,10 -75,28 -66,43 -38,24", .84, -1, dim=True)
        h.finger("-54,6 -88,19 -80,38 -52,22", .96, -1, shade=.5)
        h.finger("-60,0 -99,8 -91,28 -70,31", 1.0, -1, ticks='1a')
        h.finger("-58,-13 -101,-20 -128,-18 -151,-12", 1.0, -1, trim=(.08, .10), nail=.62)
        h.body("0,-17 -18,-20 -42,-26 -63,-24 -73,-12 -70,8 -60,26 -40,32 -18,26 0,17", (6, arm, 42), [(3, 6)], edge=6, dark=["-74,-4! -58,-4 -40,8 -20,14! -34,22 -60,16!"])
        h.line("-46,-14 -56,-9 -64,-9", .6)
        h.thumb("-17,7 -46,16 -70,16 -92,10", back=-1, trim=(.42, .10), nail=.35, ticks='2a')
        if sleeve: h.sleeve(sleeve, (4, 0), 6, 36)


# Held between thumb and index. Upright, the forearm below; the index arches over from the right, the thumb comes up on the left, they meet at PINCH.
PINCH = (-14, -90); PBODY = "-16,0 -19,-16 -21,-36 -12,-52 2,-58 18,-62 34,-62 45,-46 38,-23 17,0"


def _pinch(h, c, F, thing=None, index="35,-44 27,-81 5,-94 -13,-91", thumb="-5,-14 -14,-44 -19,-68 -14,-91", front=None, nail=(None, None), arm=(88, 120, 40), sleeve=None):
    """F: middle, ring and little finger as rows. thing: drawn between them and the index; front: after the index, under the thumb."""
    for J, f, dim in ((F[2], .84, len(F) > 3 and F[3]), (F[1], .95, False), (F[0], 1.0, False)): h.finger(J, f, -1, dim=dim)
    if thing: thing()
    h.body(PBODY, arm, skip=[(5, 7)], edge=6, dark=["-14,-56! 4,-60 24,-66 48,-62! 38,-53 20,-49 3,-41 -9,-25! -8,-38 -10,-48!"])
    h.finger(index, 1.0, -1, trim=(.05, .30), nail=nail[0], root=0)
    if front: front()
    h.thumb(thumb, back=1, trim=(.12, .30), nail=nail[1], ticks='2b')
    if sleeve: h.sleeve(sleeve, (0, 5), arm[0], 36)


def _stroke(c, K, w, lit, ln, edge=1.7): ink(c, K, w + edge, ln, .01, .01, .95, weight=0, wob=.02); ink(c, K, w, lit, .01, .01, .95, weight=0, wob=.02)


def tones_(T, m): return T[m], T[m + '2'], T[m + '3'], T[m + '_']


def teacup(c, P, at=(0, 0), size=1.0, turn=0, flip=False, tea=True, steam=0.0):
    """A footed cup with a high loop handle and a gilt rim. Origin: under the foot. 66 wide, 54 high; the handle on the right, its hold at (53, -45)."""
    T = things(P); L_, S_, D_, N_ = tones_(T, 'china'); c.save(); c.translate(*at); c.rotate(turn); c.scale(-size if flip else size, size)
    if steam:
        for x, l in ((-12, 1), (8, .72)): ink(c, [(x, -60, 0), (x + 6, -60 - 18 * l, 0), (x - 3, -60 - 38 * l, 0), (x + 5, -60 - 62 * l, 0)], 3.2, '#ffffff%02x' % int(120 * steam), .5, .6, .05, weight=0)
    _stroke(c, "28,-46 40,-60 53,-57 55,-42 44,-28 24,-21", 5.4, L_, N_); ink(c, "31,-48 41,-58 51,-55 52,-42 42,-29 26,-22", 1.4, T['gilt'], .1, .1, .5, weight=0)
    S = "-33,-52! -32,-36 -25,-20 -13,-11! -12,-7 -17,-1! 0,2 17,-1! 12,-7 13,-11! 25,-20 32,-36 33,-52!"; fill(c, S, L_); shade(c, S, "9,-46! 16,-30 8,-14 2,4! 30,6! 40,-50!", S_)
    for y_, k in ((-43, 32.4), (-39.6, 32.0)): inner(c, [(-k, y_, 0), (-k * .5, y_ + 6.2, 0), (0, y_ + 7.8, 0), (k * .5, y_ + 6.2, 0), (k, y_, 0)], T['gilt2'], 1.1 if y_ < -42 else .7, .02, .02, .8)
    cline(c, S, N_, .95, closed=False); R_ = oval(0, -52, 33, 7.6); c.drawPath(R_, paint(S_))
    if tea:
        with inside(c, R_): c.drawPath(oval(0, -48.5, 30, 6.4), paint(T['tea2'])); c.drawPath(oval(-6, -48, 20, 4.0), paint(T['tea'])); fill(c, "-20,-49! -8,-51 2,-50! -8,-49!", '#ffffff', .55)
    e = np.array([[33 * math.cos(t), -52 + 7.6 * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 90)]); ink(c, e, 2.7, T['gilt_'], 0, 0, 1, weight=0, wob=0); ink(c, e, 1.7, T['gilt'], 0, 0, 1, weight=0, wob=0); c.restore()


def saucer(c, P, at=(0, 0), size=1.0, turn=0, flip=False):
    """A deep saucer with a gilt rim. Origin: the middle of its top; 118 wide. The cup stands on (0, 4)."""
    T = things(P); L_, S_, D_, N_ = tones_(T, 'china'); c.save(); c.translate(*at); c.rotate(turn); c.scale(-size if flip else size, size)
    U = "-59,0! -48,10 -26,18 -20,22! 0,24 20,22! 26,18 48,10 59,0! 0,-2"; fill(c, U, S_); cline(c, "-59,0 -48,10 -26,18 -20,22! 0,24 20,22! 26,18 48,10 59,0", N_, .95, .05, .05); fill(c, "-18,19 0,21 18,19 10,23 -10,23", D_)
    c.drawPath(oval(0, 0, 59, 14.5), paint(L_)); c.save(); c.clipPath(oval(0, 0, 59, 14.5), skia.ClipOp.kIntersect, True); fill(c, "8,15! 24,6 44,2 60,-6! 66,16!", S_); c.drawPath(oval(0, 2.5, 30, 7.2), paint(S_)); c.drawPath(oval(-2, 4, 27, 5.8), paint(L_)); c.restore()
    for r_, w_ in ((1, 2.6), (.90, 0)):
        e = np.array([[59 * r_ * math.cos(t), 14.5 * r_ * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 110)])
        if w_: ink(c, e, w_, T['gilt_'], 0, 0, 1, weight=0, wob=0)
        ink(c, e, 1.6 if w_ else .8, T['gilt'] if w_ else T['gilt2'], 0, 0, 1, weight=0, wob=0)
    c.restore()


def cup(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='man', arm=120, lift=0.0, steam=0.0, only=None):
    """One hand holds the saucer from below, the other the cup by its handle. Origin: the middle of the saucer. lift 0: the cup stands, 1: it is raised to the mouth and leans to the left. only 'cup' or 'saucer': one of the two, for a figure in layers."""
    s = -size if flip else size
    if only != 'cup':
        with Hand(c, P, at, size, turn, flip, glove, kind) as h:
            h.finger("-24,34 14,45 34,41 49,33", .88, 1, dim=True); h.finger("-28,30 12,39 34,34 51,24", .96, 1); h.finger("-32,22 6,29 28,26 44,15", 1.0, 1)
            h.body("-88,42 -72,24 -54,8 -30,4 -4,16 -14,42 -34,52 -52,60 -64,74", (128, arm, 44), [(3, 5)], edge=6)
        saucer(c, P, at, size, turn, flip)
        with Hand(c, P, at, size, turn, flip, glove, kind) as h: h.thumb("-66,36 -61,9 -46,-7 -25,-7", back=1, trim=(.22, .34), nail=.2, ticks=''); sleeve and h.sleeve(sleeve, (-77, 60), 128, 36, length=max(170, arm + 50))
    if only != 'saucer':
        t = math.radians(turn); q_ = -math.radians(9 * lift); dx, dy = -26 * lift, 3 - 66 * lift; X = lambda u, v: (at[0] + s * u * math.cos(t) - size * v * math.sin(t), at[1] + s * u * math.sin(t) + size * v * math.cos(t)); sg = -1 if flip else 1
        teacup(c, P, X(dx, dy), size, turn - 9 * lift * sg, flip, steam=steam); hx, hy = 55, -47
        with Hand(c, P, X(dx + hx * math.cos(q_) - hy * math.sin(q_), dy + hx * math.sin(q_) + hy * math.cos(q_)), size, turn, flip, glove, kind, origin=PINCH, angle=-46 - 8 * lift) as h:
            _pinch(h, c, ("33,-44 10,-82 -16,-86 -36,-75", "33,-40 4,-70 -20,-72 -39,-60", "30,-34 0,-56 -20,-57 -36,-45"), nail=(None, .2), arm=(92 + 4 * lift, arm, 42), sleeve=sleeve)


# ---- the fan ----------------------------------------------------------------------------------------------------------
def _blade(c, T, ang, R=150, w0=3.2, w1=13.5, guard=False, band=True):
    """One pierced ivory blade, pointing up from the rivet and turned by ang."""
    L_, S_, D_, N_ = tones_(T, 'ivory'); c.save(); c.rotate(ang)
    S = f"{-w0},10! {-w0},-12 {-w1 * .62},{-R * .55} {-w1 * .96},{-R * .86} {-w1 * .80},{-R * .965} 0,{-R} {w1 * .80},{-R * .965} {w1 * .96},{-R * .86} {w1 * .62},{-R * .55} {w0},-12 {w0},10!"
    fill(c, S, L_); shade(c, S, f"{w0 * .3},12! {w1 * .22},{-R * .55} {w1 * .42},{-R * .88} {w1 * .1},{-R * 1.02}! {w1 * 1.6},{-R * 1.02}! {w1 * 1.6},12!", S_)
    for r_, a, b in ((.905, 3.0, 4.6), (.70, 1.5, 4.8), (.62, 2.2, 2.2), (.54, 1.2, 4.8), (.42, .9, 4.2)): c.drawPath(oval(0, -R * r_, a * w1 / 13.5, b), paint(D_))
    if band: y0, y1 = -R * .80, -R * .765; k = w1 * .93; fill(c, [(-k, y0, 1), (k, y0, 1), (k, y1, 1), (-k, y1, 1)], T['ribbon']); fill(c, [(k * .3, y0, 1), (k, y0, 1), (k, y1, 1), (k * .3, y1, 1)], T['ribbon2'])
    cline(c, S, N_, .95 if guard else .8, .02, .02, .6); c.restore()


def _fan(c, T, spread, n=17, lean=0, R=150, wide=146):
    """A brise fan round the rivet at the origin. spread 0: closed, 1: a half circle."""
    A = 5 + (wide - 5) * spread; first = -A / 2 + lean; n = 5 if spread < .12 else n                      # closed, only a few edges show: seventeen lines would be a black block
    for i in range(n): _blade(c, T, first + A * i / (n - 1), R - (0 if spread > .1 else i * .25), guard=i in (0, n - 1), band=spread > .02 or i == n - 1)
    c.drawPath(oval(0, 0, 4.6, 4.6), paint(T['gilt_'])); c.drawPath(oval(0, 0, 3.6, 3.6), paint(T['gilt'])); c.drawPath(oval(.8, .9, 1.9, 1.9), paint(T['gilt2']))


def _tassel(c, x, y, T, m='ribbon', l=34, sway=0):
    K = [(x, y, 0), (x + sway * .3 - 2, y + l * .35, 0), (x + sway * .8, y + l * .7, 0)]; _stroke(c, K, 1.6, T[m], T[m + '_'], 1.0); u, v = K[-1][:2]
    S = [(u - 2.4, v, 1), (u + 2.4, v, 1), (u + 5.5 + sway * .2, v + l * .55, 1), (u + sway * .2, v + l * .60, 0), (u - 5.0 + sway * .2, v + l * .55, 1)]; fill(c, S, T[m]); shade(c, S, [(u + 1, v, 1), (u + 8, v, 1), (u + 8, v + l, 1), (u + 1.5, v + l, 1)], T[m + '2']); cline(c, S, T[m + '_'], .75, closed=True); c.drawPath(oval(u, v, 3.0, 2.6), paint(T['gilt_'])); c.drawPath(oval(u, v, 2.2, 1.9), paint(T['gilt']))


def fan_open(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='woman', arm=120, spread=1.0, lean=-4):
    """An open brise fan before the mouth: four fingers lie along the blades, the thumb is behind. Origin: the rivet; the half circle stands above it, 150 high. spread 0..1, five drawings."""
    k = lambda a, b: mix(a, b, spread)
    with Hand(c, P, at, size, turn, flip, glove, kind) as h:
        h.thumb(k("2,48 -28,24 -30,-4 -20,-26", "2,48 -32,26 -44,2 -44,-20"), back=1, dim=True)
        with h.level(): _fan(c, h.T, spread, lean=lean * spread + 3 * (1 - spread))
        def fingers():
            h.body("6,84 -4,64 -20,42 -30,20 -30,4 -8,-8 16,-10 33,-2 39,20 38,46 35,66 40,84", (70, arm, 42), edge=6)
            h.finger(k("27,14 27,-15 21,-29 13,-36", "26,14 38,-20 45,-39 50,-56"), .88, 1, trim=(.42, .10), root=0)
            h.finger(k("12,6 13,-31 9,-46 2,-54", "12,6 15,-38 17,-64 19,-85"), .97, 1, trim=(.36, .42), root=0)
            h.finger(k("-4,5 -5,-39 -4,-58 0,-70", "-4,5 -9,-43 -10,-71 -8,-93"), 1.0, 1, trim=(.36, .36), root=0)
            h.finger(k("-19,12 -19,-32 -13,-56 -7,-76", "-20,12 -31,-30 -35,-54 -35,-74"), .97, 1, trim=(.06, .38), root=0, nail=.1)
        S = h.shape(fingers); d = -h.L * 7; A = (5 + 141 * spread) / 2; m = -90 + lean * spread + 3 * (1 - spread); w = skia.Path(); r_ = 150 / h.k; w.moveTo(0, 0); w.arcTo(skia.Rect.MakeLTRB(-r_, -r_, r_, r_), m - A, 2 * A, False); w.close()
        with inside(c, w): c.drawPath(moved(S, *d), paint(h.T['ivory3'], .62))
        fingers()
        if sleeve: h.sleeve(sleeve, (24, 88), 70, 36)


def fan_point(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='woman', arm=120, out=0.0, tassel=True):
    """A closed ivory fan pointed like a sword. out 0: drawn back, the fan in profile; 1: thrust forward, its end comes towards us at the left. Origin: the wrist."""
    k = lambda a, b: mix(a, b, out); m = lambda a, b: a + (b - a) * out
    with Hand(c, P, at, size * m(1, 1.16), turn, flip, glove, kind) as h:
        T = h.T; L_, S_, D_, N_ = tones_(T, 'ivory')
        h.finger(k("-46,13 -75,29 -66,44 -38,26", "-42,16 -65,38 -54,54 -26,28"), .86, -1, dim=True); h.finger(k("-54,8 -88,20 -80,39 -52,25", "-50,10 -79,31 -70,50 -40,30"), .96, -1, shade=.5); h.finger(k("-60,1 -98,9 -91,29 -70,32", "-57,2 -90,20 -83,42 -62,43"), 1.0, -1)
        h.finger(k("-56,-12 -99,-15 -125,-21 -148,-26", "-54,-12 -92,-9 -116,3 -135,17"), 1.0, -1, trim=(.10, .1), nail=.7)
        A, B = np.array([m(-20, -22), m(22, 12)]), np.array([m(-248, -196), m(-36, 66)]); a, b = m(5.5, 5.5), m(10.5, 27); u = unit(B - A); n = np.array([-u[1], u[0]])          # n: up
        at_ = lambda s, t: A + (B - A) * s + n * t * (a + (b - a) * max(0, s)); X = lambda s, t, k=0: (*at_(s, t), k)
        S = [X(-.03, 1, 1), X(.5, 1), X(.97, 1.0), (*(B + u * b * .34 + n * b * .72), 0), (*(B + u * b * .52), 0), (*(B + u * b * .34 - n * b * .72), 0), X(.97, -1.0), X(.5, -1), X(-.03, -1, 1)]
        fill(c, S, L_)
        with inside(c, S):
            fill(c, [X(-.1, -.10, 1), X(.5, -.12), X(1.0, -.16), X(1.4, -.2, 1), X(1.4, -2, 1), X(-.1, -2, 1)], S_)
            for t in (-.30, -.52, -.74): inner(c, [X(.02, t), X(.5, t * 1.02), X(1.0 + .2 * out, t * 1.04)], N_, .55, .1, .1)
            for s in (.93, .80, .70, .60, .52): q_ = at_(s, .45); v = (a + (b - a) * s) * .22; c.drawPath(oval(q_[0], q_[1], v * (1.9 if s != .70 else 1), v, math.degrees(math.atan2(u[1], u[0]))), paint(D_))
            fill(c, [X(.845, 1.3, 1), X(.875, 1.3, 1), X(.875, -1.3, 1), X(.845, -1.3, 1)], T['ribbon']); fill(c, [X(.845, -.12, 1), X(.875, -.12, 1), X(.875, -1.3, 1), X(.845, -1.3, 1)], T['ribbon2'])
        cline(c, S, N_, h.w * 1.05, .02, .02, .7); inner(c, [X(.0, -.10), X(.5, -.12), (*(B + u * b * .50 - n * b * .14), 0)], N_, .7, .05, .05)
        if tassel: _tassel(c, *A, T, l=40, sway=m(6, -8))
        c.drawPath(oval(*at_(.0, 0), 4.6, 4.6), paint(T['gilt_'])); c.drawPath(oval(*at_(.0, 0), 3.4, 3.4), paint(T['gilt']))
        h.body(k("0,-17 -18,-20 -42,-25 -62,-22 -71,-10 -69,8 -60,24 -40,31 -18,25 0,17", "2,-18 -18,-22 -42,-26 -60,-22 -69,-8 -68,12 -58,32 -38,38 -16,29 2,18"), (m(24, -8), arm, m(42, 30)), [(3, 6)], edge=6, dark=["-73,-3! -58,-3 -40,8 -20,13! -34,21 -60,15!"])
        h.thumb(k("-16,9 -44,18 -67,13 -87,5", "-16,11 -43,24 -66,27 -86,28"), back=-1, trim=(.36, .06), nail=.3)
        if sleeve: h.sleeve(sleeve, (4, 0), m(24, -8), 36)


def clasp(c, P, at=(0, 0), size=1.0, turn=0, flip=False, glove=None, sleeve=None, kind='woman', arm=120):
    """A woman's two hands folded before the breast: the fingers of the front hand lie over the back of the other. Origin: the middle of both."""
    with Hand(c, P, at, size, turn, flip, glove, kind) as h:
        h.end("-30,20 -40,22 -46,30", .92, back=1); h.end("-26,30 -36,33 -41,41", .88, back=1)
        h.body("56,22 42,2 26,-12 8,-16 -8,-12 -14,4 -6,28 12,46 30,60", (54, arm, 40), edge=6); h.thumb("50,14 40,-17 16,-33 -9,-35", back=1, trim=(.2, .1))
        def front():
            h.body("-66,28 -52,8 -34,-10 -14,-21 2,-20 12,-10 15,6 12,24 -2,42 -18,54 -36,66", (126, arm, 40), [(3, 7)], edge=6)
            h.finger("-2,20 27,25 41,34 47,46", .86, 1, trim=(.42, .16), root=0); h.finger("2,8 37,9 52,21 58,36", .96, 1, trim=(.36, .36), root=0); h.finger("0,-3 39,-7 55,5 62,21", 1.0, 1, trim=(.36, .36), root=0); h.finger("-8,-12 32,-22 49,-13 58,1", .97, 1, trim=(.04, .36), root=0, nail=.4)
        R_ = h.all; S = h.shape(front)
        with inside(c, R_): c.drawPath(moved(S, *(h.L * -9)), paint(h.sh))
        front()
        if sleeve: h.sleeve(sleeve, (-54, 50), 126, 36); h.sleeve(sleeve, (46, 45), 54, 36)


# ---- things without hands ---------------------------------------------------------------------------------------------


# ---- places ------------------------------------------------------------------------------------------------------------
def _at(k, a, o, p): t = math.radians(a); u, v = k * (p[0] - o[0]), k * (p[1] - o[1]); return (u * math.cos(t) - v * math.sin(t), u * math.sin(t) + v * math.cos(t))


WHERE = dict(palm=dict(wrist=(0, 0), palm=(0, -50), tip=(-6, -168)), fist=dict(wrist=(0, 0), knuckles=(0, -80), tip=(-7, -188)), point=dict(wrist=(0, 0), tip=(-151, -12)),
             cup=dict(saucer=(0, 0), lip0=(-33, -49), lip1=(-67, -109), wrist0=tuple(np.add((55, -44), _at(1, -46, PINCH, (0, 0)))), wrist1=tuple(np.add((21, -118), _at(1, -54, PINCH, (0, 0)))), other=(-77, 60)),
             fan_open=dict(rivet=(0, 0), middle=(-6, -95), top=(-10, -150), wrist=(21, 79)), fan_point=dict(wrist=(0, 0), end0=(-230, -36), end1=(-222, 78)), clasp=dict(middle=(0, 0), left=(-49, 45), right=(41, 40)))


def on(name, point, to, size=1.0, turn=0, flip=False):
    """The `at` that brings one point of a hand to a place in the picture: at=on('cup', 'lip0', mouth, size=.8)."""
    u, v = WHERE[name][point]; u *= -1 if flip else 1; t = math.radians(turn); return (to[0] - size * (u * math.cos(t) - v * math.sin(t)), to[1] - size * (u * math.sin(t) + v * math.cos(t)))
