"""coats.py: a tail coat, breeches, stockings, buckled shoes. Everything in points of the frame."""
from wear import *
from pen import _area
import pen, whole, cloth as CL
from parts import new


def hangs(b, s): return 1 if (b.J[s + ' shoulder'] - b.J['spine top']) @ b.rt > 0 else -1                       # +1: this arm is on the right of the picture
def frame_of(b): l = b.J3['left hip'] - b.J3['right hip']; l = l * (1, 1, 0); l /= np.linalg.norm(l); return l, np.cross(l, (0, 0, 1.))      # the person's own left and forward


def crossing(A, B):
    """Do two rows of points cross? Creases of one bend never do."""
    side = lambda p, q, r: float((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]))
    return any(side(p, q, r) * side(p, q, t) < 0 and side(r, t, p) * side(r, t, q) < 0 for p, q in zip(A, A[1:]) for r, t in zip(B, B[1:]))


# ---- cloth as in real frames: pure cloth in five real waist shots against ours, median: shadow / light .48 (dim rooms .63 to .66), ours .29; the shadow covers 17 % of the cloth, ours 35 to 50; drawn strokes 71 per million
# points, ours 24 to 35; hue of the shadow within 4 of the light's, ours 20 away (brown went to violet black). The rooms' shade is multiplied onto a palette that is dark already. Off unless a shot asks for it: `with real_cloth():`
REAL = {'on': os.environ.get('BOA_CLOTH', '0') == '1'}
LOOK_ = int(os.environ.get('BOA_LOOK', '2'))
WOVEN = ('coat', 'collar', 'vest', 'breeches', 'dress')


@contextlib.contextmanager
def real_cloth(on=True):
    was = REAL['on']; REAL['on'] = on
    try: yield
    finally: REAL['on'] = was


def real(): return REAL['on'] or new('cloth')


def soften(P, rel=.60, deep=.44):
    """The shadow of a cloth stays that cloth: not darker than `rel` of the light, the darkest not than `deep`, and of the same colour, a little weaker (in real frames it keeps its strength; ours went grey or black)."""
    from parts import _lab, _hex
    Q = type(P).__new__(type(P)); Q.update(P); Q.__dict__.update(getattr(P, '__dict__', {}))
    for m in [k for k in P if k + '2' in P and k + '3' in P]:
        if not m.startswith(WOVEN) and m != 'linen': continue
        L, a, b = map(float, _lab(P[m]))
        for i, r, k in (('2', rel, (.94, .86)), ('3', deep, (.88, .74))) if m != 'linen' else (('2', .74, None), ('3', .56, None)):
            v = _lab(P[m + i])
            if k: Q[m + i] = _hex([max(v[0], r * L), a * k[0], b * k[1]])
            else: z = min(1., 11. / max(1e-6, math.hypot(v[1], v[2]))); Q[m + i] = _hex([max(v[0], r * L), v[1] * z, v[2] * z])
    return Q


def runs_out(K):
    """A fold of three points runs out into the cloth, it does not curl round: its bow is at most an eighth of its length (hooks; an arch)."""
    K = [np.asarray(p, float) for p in K]
    if new('whole') and len(K) == 3: v = K[2] - K[0]; l = max(1e-6, float(np.hypot(*v))); v = v / l; n = np.array([-v[1], v[0]]); K[1] = K[0] + v * l * float(np.clip((K[1] - K[0]) @ v / l, .35, .65)) + n * float(np.clip((K[1] - K[0]) @ n, -.12 * l, .12 * l))
    return K


def fold(c, K, ln, sh, w=0., side=1, a=.05, b=.75):
    """A fold as it is drawn: a line, and on one side of it a wedge of shadow, wide where the fold leaves the edge or the crease, running out into one point. (Pointed at both ends it is a leaf.) w: its width in points."""
    if new('bareline'): w = 0.
    K = runs_out(K)
    m = K[len(K) // 2]; d = unit(m - K[0]); n = np.array([-d[1], d[0]]) * side; w = min(w, .24 * float(np.hypot(*np.diff(K, axis=0).T).sum())) if new('whole') else w      # never broader than a quarter of its length: on an arm that comes towards us the wedges became dark islands
    o = 1.2 if new("whole") and a <= .05 else .5                                                                      # a fold that comes out of an edge: its broad end lies far enough behind that edge, or it is cut off square in the open cloth
    if w: area(c, [(*(K[0] - d * w * o), 1), (*K[0], 0), (*m, 0), (*K[-1], 1), (*(K[-1] * .45 + m * .55 + n * w * .34), 0), (*(m * .55 + K[0] * .45 + n * w * .78), 0), (*(K[0] - d * w * o + n * w * 1.15), 1)], sh)
    inn(c, [(*p, 0) for p in K], ln, INN, a, b)


def crossing_of(U, V):
    """Where two rows of points cross first, counted along U: (point, index in U, index in V), or None."""
    for i in range(len(U) - 1):
        for j in range(len(V) - 1):
            p, r, q, t = U[i], U[i + 1] - U[i], V[j], V[j + 1] - V[j]; k = r[0] * t[1] - r[1] * t[0]
            if abs(k) < 1e-9: continue
            a, b_ = ((q - p)[0] * t[1] - (q - p)[1] * t[0]) / k, ((q - p)[0] * r[1] - (q - p)[1] * r[0]) / k
            if 0 <= a <= 1 and 0 <= b_ <= 1: return p + r * a, i, j
    return None


WIDE = ((.2, .62), (.3, .58), (.5, .50), (.7, .47), (.9, .45), (1., .43), (1.1, .37), (1.3, .31), (1.5, .285), (1.7, .265), (1.9, .25), (2., .25))      # how wide a man's coat sleeve is drawn, in heights of his head without the hair. Two real frames with a raised arm: upper arm .46 to .50, behind the elbow .28, forearm .24 to .33, cuff .16 to .29; ours had .73, .63, .54, .41 and looked like a box
NARROW = ((.2, .58), (.3, .52), (.5, .43), (.7, .405), (.9, .385), (1., .375), (1.1, .345), (1.3, .32), (1.5, .30), (1.7, .28), (1.9, .265), (2., .265))      # four more real sleeves (rulers/limbruler.py): above the elbow .81 to .88 of E, forearm .66 to .85; nearly a tube
def slim_(): return real() and (LOOK_ <= 1 or new('sleeve'))                                                                # BOA_OLD=...,sleeve: the wide sleeves without an elbow, to compare


def drawn_width(b, kind):
    """off(t) for the rings of an arm, so that the sleeve is as wide in the picture as a real one. Somebody big may have a seventh more; what comes towards us grows by half of what the lens says."""
    T, C, Q = b.R[kind]; r = [float(np.linalg.norm(q - m, axis=1).mean()) for m, q in zip(C, Q)]; H = 236 * b.u; stout = float(np.clip(2 * np.interp(.5, T, r) * b.m1 / H / .46, .94, 1.14)); X_, Y_ = zip(*(NARROW if trial('slimmer') else WIDE))
    def off(t): m = float(b.metre(b.ring(kind, t)[1])); return float(np.interp(t, X_, Y_)) * H * stout * (m / b.m1) ** .5 / 2 / m - float(np.interp(t, T, r))
    return off


soft = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x)))


def armhole(b, side, up=8.5, down=9.5, deep=6.5, in_=1.5, n=40):
    """Where a sleeve is set into a coat, in space: an oval round the joint of the shoulder, across the line of the shoulders. up, down, deep, in_ in centimetres. -> the half that is seen, in the picture, from the top of the shoulder down to the armpit: the front one, from behind the back one."""
    l = b.J3['left shoulder'] - b.J3['right shoulder']; l = l / np.linalg.norm(l); v = b.J3['spine top'] - (b.J3['left hip'] + b.J3['right hip']) / 2; v = v - l * (v @ l); v = v / np.linalg.norm(v); f = np.cross(l, v); C = b.J3[side + ' shoulder'] - l * (1 if side == 'left' else -1) * in_ / 100; g = -float(f @ b.c['fwd']) / float(np.linalg.norm(b.c['fwd'])); g = 1 if g > -.12 else -1
    return b.at(np.array([C + v * (up if math.cos(a) > 0 else down) / 100 * math.cos(a) + f * g * deep / 100 * math.sin(a) for a in np.linspace(0, math.pi, n + 1)]))


def to_us(b, side):
    """How far the UPPER arm points at us, 1 = straight into the camera (toward() asks the forearm; sewn.py has the same measure)."""
    v = b.J3[side + ' elbow'] - b.J3[side + ' shoulder']; return -float(v @ b.c['fwd']) / max(1e-9, float(np.linalg.norm(v)) * float(np.linalg.norm(b.c['fwd'])))


def ends_below(s, L, m, z, far=.20):
    """Where the seam L runs out at the latest: far (in heads, 104 * u) below the outline of the shoulder. Of a shoulder seen from the edge the armhole is a narrow oval, and 40 % below its top the seam was already at the outline (somebody in a cape)."""
    w = hanging(s.b, s.side) if new('high') else 0.; far += (HIGH[1] - far) * w; O = np.asarray(line(s.line(), step=2.), float)[:, :2]; ok = lambda i: float(np.hypot(*(O - L[i]).T).min()) >= far * 104 * s.b.u
    if w > 0:      # from the armpit upwards, and asked is how deep a point lies UNDER the outline: beyond it a point is far from it too. From the collar the outline goes on level towards the neck: a shoulder that stands higher than its collar let the seam out into the air beside the hair, with a wedge of coat
        E, x = 104 * s.b.u, lambda P: np.stack([(P @ s.b.rt) * hangs(s.b, s.side), -(P @ s.b.up)], 1); Q, P = x(O), x(np.asarray(L, float)); Q = np.concatenate([Q[0] + np.linspace(-1.5 * E, 0, 40)[:-1, None] * (1, 0), Q]); T = np.gradient(Q, axis=0)
        def deep(p): j = int(np.hypot(*(Q - p).T).argmin()); return float(np.hypot(*(p - Q[j]))) * (1 if (p - Q[j]) @ (-T[j][1], T[j][0]) >= 0 else -1)
        top = z + int(.6 * (len(P) - 1 - z)); near_ = DEEPEST * E / w      # an armhole seen aslant has its top deeper under the outline: there the seam goes on until it is no deeper than real ones end, but never quite to the top
        return next((max(m + 1, i - 1) if deep(P[i]) < far * E else i for i in range(m + 1, top + 1) if deep(P[i]) < far * E or i >= z and deep(P[i]) <= near_), top)
    return next((i for i in range(z, m, -1) if ok(i)), m + 1)


def hanging(b, side):
    """1: the upper arm hangs (45 degrees and steeper), 0: it is lifted (27 degrees and flatter; 0 is level). In real frames only a hanging arm has the corner; one that is lifted, comes at us or leans on something has 11 to 23 degrees, a round shoulder."""
    if FIRM.get(b.who, FIRM_) is None: return 0.                                                                             # a cape lies over the shoulder: seam and corner stay as they were
    v = np.asarray(b.J3[side + ' elbow'], float) - np.asarray(b.J3[side + ' shoulder'], float); return soft((-float(v[2]) / max(1e-9, float(np.linalg.norm(v))) - .45) / .25)


def body_out(s, F):
    """For the far arm behind the back. 1: the breast comes out from under this shoulder high up and carries the outline (one_outline()), 0: the arm carries it down to the elbow. Then the corner belongs to that shared line and not to the sleeve below it: with a corner of its own the sleeve was a ball with a notch again (on the far side). F: the calm line from the collar into the arm."""
    b, o = s.b, hangs(s.b, s.side); z = 'left' if s.side == 'right' else 'right'; S, E = b.J[s.side + ' shoulder'], b.J[s.side + ' elbow']; d, l = unit(E - S), float(np.hypot(*(E - S)))
    if o > 0 or s.t1 not in (1.05, 1.88) or s.side not in getattr(b, 'backs', ()): return 0.
    G = np.array([max((np.asarray(p, float)[:2] for p in b.ends('trunk', t, .022)), key=lambda p: float(p @ b.rt) * o) for t in np.linspace(.86, .40, 12)]); h, x = G @ b.up, (G @ b.rt) * o; g = np.maximum.accumulate(h[::-1]); F = whole.even(F, .5 * s.cm); i0 = int(np.hypot(*(F - s.cap[0]).T).argmin())
    i = next((i for i in range(max(i0, 4), len(F)) if h[-1] < F[i] @ b.up < h.max() and F[i] @ b.rt * o <= float(np.interp(F[i] @ b.up, g, x[::-1]))), None); return 0. if i is None else 1 - soft((float((F[i] - S) @ d) / max(l, 1e-6) - .45) / .25)


HOLLOW = 11.5                                                                                                           # degrees within .15 E: so much the line from the collar to the shoulder may be bent upwards (real ones 0 to 12)
DEEPEST = .16                                                                                                           # and no real seam but one ends deeper than this under the outline, in heads E
HIGH = (.13, .08)          # `high`: the seam runs out at 13 % of the armhole's height below its top and .08 of a head E below the outline (real sleeves: 0 to .21, most of them .03 to .16; share of the height from armpit to top .81 to .97). It was 40 % and .20
FIRM = {}                    # `tip`, by the name of who wears it: which share of the turn lies in the corner, and at most how many degrees. (.50, 36) a padded coat, (.44, 29) an old soft one, None something that lies over the shoulders like a cape. All others:
FIRM_ = (.47, 33)


def shallow(F, w, stiff, E, much=1.):
    """Between collar and shoulder the line may be hollow, but in 19 real shoulders by 12 degrees within .15 E at the most (median 5). Where the calm lath F bends more sharply (13 on a big man) the pins there let go, just as far as is needed: 2 to 3 millimetres. A much sharper bend (from 15 degrees on) is another thing, a line that comes out from under a collar, and stays. w, stiff: how F was made."""
    def hollow(K): v = K[W_:] - K[:-W_]; a = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); t = a[W_:] - a[:-W_]; return t * s_
    n = len(F); st = float(np.hypot(*np.diff(F, axis=0).T).mean()); up = 4; K = whole.even(F, st / up); W_ = max(2, int(round(.15 * E / st * up)))
    if much <= 0 or len(K) < 3 * W_: return F
    u, z = F[n // 2] - F[0], F[-1] - F[n // 2]; s_ = -1. if u[0] * z[1] - u[1] * z[0] >= 0 else 1.; t = hollow(K); m = len(t) * 2 // 3; k = int(np.argmax(t[:m])); h = float(t[k]); most = math.radians(HOLLOW)
    if not most < h < math.radians(20): return F
    much *= 1 - soft((math.degrees(h) - 15) / 5); x = np.arange(n) - (k + W_) / up; G = whole.lath(F, w * (1 - .97 * np.exp(-(x * st / (.45 * E)) ** 2)), stiff * 4); g = float(hollow(whole.even(G, st / up))[:m].max())
    return F + (G - F) * much * min(1., (h - most) / max(1e-6, h - g))


def tipped(F, E, much=1., share=.47, most=33, before=.55, upto=.74, up=None):
    """The shoulder turns in ONE place. In 19 real shoulders the line runs nearly straight from the collar to a corner and then falls: 20 to 47 degrees, half of the whole turn, lie within .15 of a head E. The calm lath spread the same turn over a whole head (5 to 22 degrees): a ball, not a shoulder.
    Below the corner the sleeve still swells out by .11 to .25 E: so only the way from `before` heads above the middle of the turn down to where `upto` of the turn is done is drawn anew, between the same tangents; the rest of the calm line stays as the round head of the sleeve, and collar and arm stay where they are. With .66 the line stood flat for a fifth of a head behind the corner, and the pen's own tremble made a step of it (a man with steep brows); real lines turn on at once, 13 degrees within the next .15 E and 20 within .3 E; with .88 and more the sleeve is a box.
    F: the calm line, points about 1 cm apart. much: 0 leaves the line alone. share, most: how much of the whole turn lies in the corner, and the largest corner in degrees. up: which way is up, for shoulders that climb. A shoulder that turns little may have up to .80 of it in the corner until that has 23 degrees (real ones: .28 to .79, and the one that turns least, by 41 degrees, has the .79), and there the new piece reaches down to .90 of the turn. -> the line, the number of its corner (None: nothing to turn, or no room), how much of a corner it is (0 to 1)."""
    F = np.asarray(F, float); n = len(F); g = np.r_[0, np.cumsum(np.hypot(*np.diff(F, axis=0).T))]; st = g[-1] / max(1, n - 1)
    if n < 10: return F, None, 0.
    v = np.gradient(F, axis=0); a = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); a = np.convolve(np.r_[a[:1], a, a[-1:]], [.25, .5, .25], 'valid'); u, w = F[n // 2] - F[0], F[-1] - F[n // 2]; sg = 1. if u[0] * w[1] - u[1] * w[0] >= 0 else -1.; t = (a - a[0]) * sg; o = int(np.argmin(t[:n // 2])); t = np.maximum.accumulate(np.where(np.arange(n) < o, 0, t - t[o]))      # the turn counts from the flattest place: under a tall collar the line may begin steeply
    upto += .16 * (1 - float(np.clip((math.degrees(t[-1]) - 25) / 20, 0, 1))); c = int(np.searchsorted(t, t[-1] / 2)); i, j = max(1, o, int(np.searchsorted(g, g[c] - before * E))), min(n - 2, max(c + 2, int(np.searchsorted(t, t[-1] * upto)))); th = float((a[j] - a[i]) * sg)
    if c - i < 2 or j - c < 2 or not 0 < th < math.radians(150): return F, None, 0.
    A, B = F[i], F[j]; ta, tb = np.array([math.cos(a[i]), math.sin(a[i])]), np.array([math.cos(a[j]), math.sin(a[j])]); k = ta[0] * tb[1] - ta[1] * tb[0]; w = B - A; x, y = ((w[0] * tb[1] - w[1] * tb[0]) / k, (ta[0] * w[1] - ta[1] * w[0]) / k) if abs(k) > 1e-6 else (0., 0.); up_ = lambda v, lo, hi: float(np.clip((v - lo) / (hi - lo), 0, 1))
    f = much * up_(math.degrees(th), 12, 24) * up_(min(x, y) / max(x, y, 1e-6), .15, .35) * (1 if up is None else 1 - up_(math.degrees(math.asin(float(np.clip((v[:n // 2] @ up / np.maximum(1e-6, np.hypot(*v[:n // 2].T))).max(), -1, 1)))), 5, 30))      # a line that climbs from the collar is a shoulder pulled up to the ear: a round one, with a corner it was a ball with a notch; little to turn, or tangents that do not meet between the two ends: the calm line comes back by degrees, never from one drawing to the next
    if f <= 0: return F, None, 0.
    X = A + ta * x; r = np.linspace(0, 1, 121)[:, None]; z = np.linspace(.3, 0, 6)[:-1, None] * E; want = min(max(share * float(t[-1]), min(math.radians(23), .80 * float(t[-1]))), math.radians(most)); conic = lambda q: ((1 - r) ** 2 * A + 2 * q * r * (1 - r) * X + r ** 2 * B) / ((1 - r) ** 2 + 2 * q * r * (1 - r) + r ** 2)
    def sharp(q): e = whole.even(np.concatenate([A - ta * z, conic(q), B + tb * z[::-1]]), .03 * E); V = e[5:] - e[:-5]; b_ = np.unwrap(np.arctan2(V[:, 1], V[:, 0])); return float(((b_[5:] - b_[:-5]) * sg).max())
    lo, hi = 0., math.log(10)          # a conic between the two tangents; q pulls it into the corner until the wished share of the turn lies within .15 E
    for _ in range(9): q = (lo + hi) / 2; lo, hi = (lo, q) if sharp(math.exp(q)) >= want else (q, hi)
    m = max(4, int(round(float(np.hypot(*np.diff(conic(math.exp(hi)), axis=0).T).sum()) / st)) + 1); same = lambda K: (lambda h: np.stack([np.interp(np.linspace(0, h[-1], m), h, K[:, d]) for d in (0, 1)], 1))(np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))])
    C = (same(F[i:j + 1]) * (1 - f) + same(conic(math.exp(hi))) * f)[1:-1]; L = np.concatenate([F[:i + 1], C, F[j:]]); u = np.gradient(C, axis=0); u = np.unwrap(np.arctan2(u[:, 1], u[:, 0])); return L, i + 1 + int(np.argmax(np.gradient(u) * sg)), f


class Sleeve:
    """A coat sleeve from the collar over the shoulder to the wrist. N: where the shoulder line leaves the collar."""
    slope, seam, edge, whole_, alone, hush, tip, shared, lap = (), None, None, None, False, False, None, 0., None                                                                                                           # the line from the collar to the top of the seam, when it is one stroke
    def __init__(s, b, side, N, t1=1.90, off=.013, bag=.008, laid=False, plain=False, calm=False):
        """laid: the body lies over this arm and carries the seam (body_over). plain: put together as before `sewn`, with a line all round. So is a sleeve that ends in a lace."""
        s.plain = plain or abs(t1 - 1.80) < .004; s.laid_, s.calm, s.made = laid, calm, (off, bag); s.b, s.side, s.kind, s.t1, s.off = b, side, side + ' arm', t1, lambda t: off + bag * math.exp(-((t - 1) / .15) ** 2); S, E = b.J[side + ' shoulder'], b.J[side + ' elbow']; m = b.metre(b.J3[side + ' shoulder']); o = hangs(b, side); d = unit(E - S); s.n = n = np.array([d[1], -d[0]]) * o; s.cm = m / 100
        if slim_(): s.off = drawn_width(b, s.kind)
        if not plain: s.off = CL.hung(b, s.kind, s.off)                                                                    # off (`hang`): broad sleeves on half figures brought nothing here
        s.folded = t1 > 1.4 and (over_itself(b, side) or slim_() and float(unit(E - S) @ unit(b.J[side + ' wrist'] - E)) < -.74)      # under 42 degrees the two halves of the pointed sleeve no longer cross in ONE notch: its inner edge made a knot
        s.into, s.raised = n, (n @ b.rt) * o <= 0      # raised: the arm goes up beyond the shoulder
        if s.folded: s.fold_over(N, off, bag); return
        end_ = .99 if 1 < t1 < 1.1 and new('meets') and float(b.axis(s.kind, .9) @ b.axis(s.kind, t1)) < .35 else t1      # an upper arm alone, and its forearm comes straight back over it: the last ring already lies across, its inner end inside the arm, and the nearest edge to it was the wrong one. The whole edge ran back round the top of the shoulder and the arm was gone
        A, D = b.limb(s.kind, .22, end_, off=s.off, n=28); s.a_out = (A[:8].mean(0) - D[:8].mean(0)) @ n > 0; outer, inner = (A, D) if s.a_out else (D, A); st = max(3.2 * s.cm, 5); s.outer, s.inner = sparse(outer, st), sparse(inner, st); s.steps = []; s.fo, s.fi = [0] * len(s.outer), [0] * len(s.inner); slim_() and t1 > 1.4 and s.pointed(); s.round_ = new('whole') and abs(t1 - 1.05) < .004 and s.rounded()
        a = math.atan2(b.up[0] * n[1] - b.up[1] * n[0], b.up @ n); rot = lambda f, r: S + (r + off * .5) * m * np.array([b.up[0] * math.cos(a * f) - b.up[1] * math.sin(a * f), b.up[0] * math.sin(a * f) + b.up[1] * math.cos(a * f)])
        s.N = np.asarray(N, float); s.cap = [rot(.5, .036)]
        if abs(a) > .6 and not s.raised: V = np.linspace(-.35, .84, 13); Q = [rot(f, float(np.interp(f, [.08, .46, .84], [.026, .043, .054]))) for f in V]; i = min(int(np.argmax([((q - s.N) @ b.up) / max((q - s.N) @ n, 1.) for q in Q])), 9); s.cap = [Q[i], Q[(i + 12) // 2], Q[12]]       # the line from the collar touches the round of the shoulder: no step
        s.alone = s.plain or bool(s.raised and unit(s.N - s.cap[0]) @ unit(s.inner[0] - s.cap[0]) > .75)                              # raised so far towards us that it stands before the collar: there is no line from the collar into it, and its contour is right as it was
        new('sewn') and new('whole') and not s.alone and (s.one_stroke(), laid or s.sewn_in())
        s.armpit = s.inner[0]; e = unit(s.armpit - s.cap[0]); m_ = np.array([e[1], -e[0]]); m_ = m_ if m_ @ d > 0 else -m_; w_ = float(np.clip((n @ m_ - .2) / .3, 0, 1)); s.into = unit(n * w_ + m_ * (1 - w_))      # from the breast into the sleeve, across the seam. n does it for an arm that hangs; for one above the shoulder n points at the neck, and what should overlap stood apart: the room was seen between arm and body
        mid = (s.cap[0] + s.armpit) / 2 - s.into * 1.4 * s.cm if s.seam is None else s.seam[-1]
        s.hole = [(*s.cap[0], 0), (*mid, 0), (*s.armpit, 0)]; s.K = [(*s.cap[0], 1)] + [(*p, 0) for p in s.cap[1:]] + [(*p, k) for p, k in zip(s.outer[:-1], s.fo)] + ([(*s.outer[-1], 0)] if s.round_ else [(*s.outer[-1], 1), (*s.inner[-1], 1)]) + [(*p, k) for p, k in list(zip(s.inner[:-1], s.fi))[::-1]] + ([(*(s.armpit + (s.cap[0] - s.armpit) * .30 - s.into * 1.0 * s.cm), 0)] if new('whole') and s.seam is None else [(*p, 0) for p in s.seam[2:-1:3]] if s.seam is not None else []) + [(*mid, 0 if s.seam is None else 1)]; s.shape = path(R0(s.K))
        from pen import line
        T = np.asarray(line(s.line(), step=2.), float)[:, :2]; i = int(np.argmin(np.hypot(*(T - (s.cap[0] if s.seam is None else s.top)).T))); s.shape = path(R0([(*p, 1) for p in T[i:][::3]] + s.K[len(s.cap) + len(s.outer) - 1:]))      # the colour ends exactly at the drawn line, also on the hump of a raised shoulder

    def one_stroke(s, stiff=150.):
        """From the collar over the shoulder into the arm in ONE line. Before, it was put together from three pieces, a straight one from the collar, the round of the shoulder, the edge of the arm: a dent where the first two meet, a ball that sticks out below.
        In real coats the outline knows nothing of the seam. Pins: the collar, and the edge of the arm from two thirds of the way to the elbow."""
        S, E = s.b.J[s.side + ' shoulder'], s.b.J[s.side + ' elbow']; d, l = unit(E - S), float(np.hypot(*(E - S))); k = next((i for i, (p, f) in enumerate(zip(s.outer, s.fo)) if f or (p - S) @ d > .66 * l), len(s.outer) - 1); k = max(1, min(k, len(s.outer) - 1))
        Z = whole.even(line([(*s.N, 0)] + [(*p, 0) for p in s.cap] + [(*p, 0) for p in s.outer[:k + 1]], step=2.), s.cm); n = len(Z)
        if n < 8: return
        calm_ = s.t1 in (1.05, 1.88) and hangs(s.b, s.side) < 0 and s.side in getattr(s.b, 'backs', ()); stiff = 600. if calm_ else stiff      # the far arm goes back behind the body: nothing is seen that would carry a round shoulder, it stood out like a ball without an arm. A calmer line, up to 3 cm further in
        x = np.arange(n); w = (.45 if calm_ else 1.) + 40 * np.clip((x - (n - 5)) / 4, 0, 1); w[0] = 400; w[-2:] = 400; F = whole.lath(Z, w, stiff); firm = FIRM.get(s.b.who, FIRM_); h_ = hanging(s.b, s.side) if new('tip') and firm else 0.; r_ = 0. if h_ <= 0 else 1. if s.calm else body_out(s, F); s.shared, h_ = h_ * r_, h_ * (1 - r_); F = shallow(F, w, stiff, 104 * s.b.u, h_) if hangs(s.b, s.side) > 0 else F; F, tip, f_ = tipped(F, 104 * s.b.u, h_, *firm, up=s.b.up) if h_ > 0 else (F, None, 0.); s.tip = None if tip is None else (F[tip].copy(), f_); n = len(F); near_ = lambda p: int(np.hypot(*(F - p).T).argmin()); i, j = near_(s.cap[0]), near_(s.outer[0]); i = max(1, min(i, n - 4)); j = max(i + 1, min(j, n - 2)); st = 3
        some = lambda a, b: list(F[a:b:st]) if tip is None else [F[q] for q in range(a, b) if (q - a) % st == 0 or abs(q - tip) < 4]      # every point round the corner, else the pen's curve rounds it again
        s.slope = some(st, i - 1) if i > st + 1 else []; s.cap = some(i, j); q_ = some(j, n - 1); s.outer, s.fo = q_ + list(s.outer[k:]), [0] * len(q_) + list(s.fo[k:])

    def sewn_in(s, end=.40):
        """The inner edge of the arm runs up into the armhole in ONE line. The seam used to be a straight cut from the armpit to the top of the shoulder: with the edge of the arm it made a corner on the breast, and the sleeve lay on the coat like a piece of armour.
        Pins: the edge of the posed arm, and the seen half of the armhole (armhole()). An arm that hangs passes from one into the other; one that is raised keeps the corner of its armpit, there the seam begins. end: how far below the top the seam runs out, as a share of the armhole's height."""
        b = s.b; end += (HIGH[0] - end) * hanging(b, s.side) if new('high') else 0.; S, E = b.J[s.side + ' shoulder'], b.J[s.side + ' elbow']; d, l = unit(E - S), float(np.hypot(*(E - S))); old = np.asarray(s.inner[0], float); k = next((i for i, (p, f) in enumerate(zip(s.inner, s.fi)) if i and (f or (p - S) @ d > .56 * l)), len(s.inner) - 1); w = soft((float(d @ b.up) + .75) / .5)
        if k < 1: return
        ed = whole.even(line([(*p, 0) for p in s.inner[:k + 1]], step=1.5), s.cm)[::-1]; F = armhole(b, s.side); v0 = .55 + .45 * w; u = np.linspace(0, 1, len(F)); G = lambda v: np.array([np.interp(v, u, F[:, i]) for i in (0, 1)]) + (old - F[-1]) * w * v ** 1.5
        if len(ed) < 5: return
        ed = ed[:max(4, len(ed) - int(round(2 * (1 - w))))]; V = np.linspace(v0, 0, 40); rg = np.array([G(v) for v in V]); a_ = np.r_[0, np.cumsum(np.hypot(*np.diff(rg, axis=0).T))]; n = max(6, int(round(a_[-1] / s.cm)) + 1); x = np.linspace(0, a_[-1], n); rg = np.stack([np.interp(x, a_, rg[:, i]) for i in (0, 1)], 1); V = np.interp(x, a_, V)
        gap = float(np.hypot(*(ed[-1] - rg[0]))); br = whole.even([ed[-1], rg[0]], s.cm)[1:-1] if gap > 1.6 * s.cm else np.zeros((0, 2)); Z = np.concatenate([ed, br, rg]); m = len(ed) + len(br)
        W0 = np.concatenate([np.linspace(1, .15, len(ed)), np.full(len(br), .02), np.linspace(.05, .6, n)]); W0 = W0 * (1 - w) + w; W0[:2] = 60; L = whole.lath(Z, W0, 150 * (1 - w) + 3 * w); z = ends_below(s, L, m, m + max(1, int(np.argmin(np.abs(V - end * v0 / (.55 + .45 * w)))))); i = 3 + int(np.hypot(*(L[3:m + 1] - old).T).argmin()); i = min(i, z - 3)
        if i < 3: return
        s.top = F[0]; s.seam = L[i:z + 1]; s.inner, s.fi = [L[i]] + list(L[2:i - 1][::-1][::3]) + list(s.inner[k:]), [0] * (1 + len(L[2:i - 1][::3])) + list(s.fi[k:])

    def rounded(s):
        """An arm that goes behind the back ends, for us, in the round of its elbow: one line from the outer edge round to the inner one. It was a tube cut across, with two corners and without a line at the cut."""
        E, o = s.b.J[s.side + ' elbow'], unit(s.b.J[s.side + ' elbow'] - s.b.J[s.side + ' shoulder']); tip = polygon(hull_line([s.b.at(s.b.ring(s.kind, t, s.off(t))[0]) for t in (.93, .96, 1., 1.03)])); S = whole.joint(together(polygon(np.concatenate([s.outer, s.inner[::-1]])), tip), [E], s.cm / 8.9, 45, 80, 18)
        R = max(whole.rings(S, 1.5), key=len); keep = lambda K: [p for p in K if (E - p) @ o > 5.5 * s.cm]; A, D = keep(s.outer), keep(s.inner)
        if len(A) < 2 or len(D) < 2: return False
        i, j = (int(np.hypot(*(R - K[-1]).T).argmin()) for K in (A, D)); W = [np.roll(R, -i, 0)[:(j - i) % len(R) + 1], np.roll(R[::-1], -(len(R) - 1 - i), 0)[:(i - j) % len(R) + 1]]; K = max(W, key=lambda K: float(((K - E) @ o).max())); m = int(((K - E) @ o).argmax()); st = max(3.2 * s.cm, 5)
        if m < 3 or m > len(K) - 4: return False
        s.outer, s.inner = [*A[:-1], *sparse(K[:m + 1], st)], [*D[:-1], *sparse(K[m:][::-1], st)]; s.fo, s.fi = [0] * len(s.outer), [0] * len(s.inner); return True

    def pointed(s):
        """A bent sleeve has two corners in its outline: outside the elbow itself, inside the notch where the two halves meet. Between them the edges run almost straight. On the inner side the upper arm has two small steps: there the folds come out."""
        s.bent(1., 0); L = np.array(s.outer if s.turned else s.inner); d = np.diff(L, axis=0); a = np.abs((np.degrees(np.arctan2(d[1:, 1], d[1:, 0]) - np.arctan2(d[:-1, 1], d[:-1, 0])) + 180) % 360 - 180); E, w = s.b.J[s.side + ' elbow'], float(np.hypot(*(s.bent(1., 1) - s.bent(1., 0)))); u, v = unit(E - s.b.J[s.side + ' shoulder']), unit(s.b.J[s.side + ' wrist'] - E)
        if a.max() < 25 or u @ v > .90: return

        def meet(f, k):
            p, q, r, t = s.bent(.55, f), s.bent(.80, f), s.bent(1.48, f), s.bent(1.20, f); M = np.stack([q - p, r - t], 1)
            if abs(np.linalg.det(M)) < 1e-6: return s.bent(1., f)
            x = p + (q - p) * np.linalg.solve(M, r - p)[0]; e = x - E; l = float(np.hypot(*e)); return E + e * min(1., k * w / max(l, 1e-6))
        tip, notch = meet(1, .62 + (.16 * CL.half(s.b) if new('hang') and not s.plain else 0)), meet(0, .62); s.tip, s.notch = tip, notch; o = lambda t: unit(s.bent(t, 0) - s.bent(t, 1)); T1, T2 = np.linspace(.22, .76, 5), np.linspace(1.26, s.t1, 4)
        X_, H_ = zip(*((.22, 0), (.36, .1), (.47, .75), (.545, -.15), (.63, .65), (.71, -.2), (.79, .5), (.88, .3), (1., 0)))                      # the upper arm with its two steps, and the forearm: the notch is where they cross, and beyond it neither has an outline
        hi_ = float(np.clip(np.hypot(*(notch - s.bent(.22, 0))) / s.cm / 24, .25, 1.)) if new('whole') else 1.; U = [s.bent(t, 0) + o(t) * hi_ * float(np.interp(t, X_, H_)) * s.cm for t in np.linspace(.22, 1.06, 57)]; V = [s.bent(t, 0) for t in np.linspace(s.t1, .96, 57)]; hit = crossing_of(U, V); tn, tm = 1., 1.2
        if hit: s.notch = notch = hit[0]; tn = float(np.linspace(.22, 1.06, 57)[hit[1]]); tm = float(np.linspace(s.t1, .96, 57)[hit[2]]) + .05
        else: tn = next((t for t in np.linspace(1., .4, 31) if (notch - s.bent(t, 0)) @ u > 1.0 * s.cm), .4); tm = next((t for t in np.linspace(1., 1.6, 31) if (s.bent(t, 0) - notch) @ v > 1.2 * s.cm), 1.6)
        g = lambda t: .22 + (t - .22) * (tn - .22) / .64
        far_ = [(s.bent(t, 1), 0) for t in T1] + [(tip - unit(tip - s.bent(.76, 1)) * 1.5 * s.cm, 0), (tip - unit(tip - s.bent(1.26, 1)) * 1.2 * s.cm, 0)] + [(s.bent(t, 1), 0) for t in T2]; st = [(s.bent(g(t), 0) + o(g(t)) * hi_ * h * s.cm, k) for t, h, k in ((.22, 0, 0), (.36, .1, 0), (.47, .75, 0), (.545, -.15, 1), (.63, .65, 0), (.71, -.2, 1), (.785, .4, 0))]; s.steps = [st[3][0], st[5][0]]; way = unit(notch - st[0][0]); s.short = float((notch - st[0][0]) @ way) < 12.5 * s.cm
        if s.short: s.steps = []; m_ = s.bent(g(.47), 0) + o(g(.47)) * .4 * s.cm; go = float((m_ - st[0][0]) @ way) / s.cm; st = st[:1] + ([(m_, 0)] if 2 < go < float((notch - st[0][0]) @ way) / s.cm - 2 else [])      # an upper arm that comes towards us: usually 14 to 19 cm of its inner edge are seen, with less the steps lie on each other and curl up into a knot
        in__ = st + [(notch, 1)] + [(s.bent(t, 0), 0) for t in np.linspace(tm, s.t1, 4)]; O, I = (in__, far_) if s.turned else (far_, in__); s.outer, s.fo = [np.asarray(p) for p, _ in O], [k for _, k in O]; s.inner, s.fi = [np.asarray(p) for p, _ in I], [k for _, k in I]

    def fold_over(s, N, off, bag):
        """One outline round both halves is no arm any more: both edges run back on themselves and the sleeve falls away (a raised finger: a hand without an arm). So two shapes, the upper half behind, the lower half with the elbow in front."""
        s.laid = False; s.up = u = Sleeve(s.b, s.side, N, .99, off, bag, plain=s.plain); s.outer, s.inner, s.a_out, s.N, s.cap, s.armpit, s.hole, s.K, s.turned = u.outer, u.inner, u.a_out, u.N, u.cap, u.armpit, u.hole, u.K, False; s.slope, s.seam, s.tip = u.slope, u.seam, u.tip; s.top = getattr(u, 'top', None)
        s.edges = A, D = s.b.limb(s.kind, 1.0, s.t1, off=s.off, n=24); tip = polygon(hull_line([s.b.at(s.b.ring(s.kind, t, s.off(t))[0]) for t in (.95, .98, 1., 1.03, 1.06)])); s.fore = together(polygon(np.concatenate([A, D[::-1]])), tip)
        s.shape = together(u.shape, s.fore); s.round = once_round(s.fore, (A[-1] + D[-1]) / 2)      # once round the lower half, from the wrist to the wrist
        if new('whole'): s.fore = path(R0(whole.drawn([(*p, 0) for p in sparse(s.round, max(3.2 * s.cm, 5))]))); s.into_the_elbow()

    def into_the_elbow(s):
        """The upper half of a folded sleeve ends in the round of the elbow: each of its edges runs on until it touches it. Cut across it was a square corner beside the elbow."""
        u, R = s.up, max(whole.rings(s.fore, 2.), key=len); d = unit(s.b.J[s.side + ' elbow'] - s.b.J[s.side + ' shoulder']); E = s.b.J[s.side + ' elbow']; more = []
        for name, way in (('outer', 1), ('inner', -1)):
            X = [np.asarray(p, float) for p in getattr(u, name)]; o = X[-1]
            if s.fore.contains(*map(float, o)): continue
            v = R - o; go, out = v @ d, v @ (np.array([d[1], -d[0]]) * (1 if np.array([d[1], -d[0]]) @ u.n > 0 else -1) * way); k = np.flatnonzero(go > .6 * s.cm)
            if not len(k): continue
            T = R[k[int(np.arctan2(out[k], go[k]).argmax())]]
            if np.hypot(*(T - o)) < 9 * s.cm: setattr(u, name, X + [T]); f = 'fo' if name == 'outer' else 'fi'; setattr(u, f, list(getattr(u, f)) + [0]); more.append(polygon(np.array([X[-2], o, T, E])))
        for q in more: u.shape = together(u.shape, q)
        s.outer, s.inner = u.outer, u.inner; s.shape = together(u.shape, s.fore)

    def behind(s, c, P, m='coat', dark=0., t0=0., level=.10):
        """Call it BEFORE the hand is drawn: the hand of an arm that folds back stands before its own shoulder, so the upper half, with its edge and the forearm's shadow on it, has to be there first. Any other arm: nothing happens."""
        if not s.folded: return
        lit, sh, dk, ln = cloth(P, m); s.up.paint(c, P, m, dark, t0, (), False, level); s.laid = True
        with inside(c, s.up.shape): c.drawPath(moved(s.fore, 1.6 * s.cm, 1.2 * s.cm), paint(dk if dark >= 1 else sh))
        s.up.contour(c, ln)

    def paint_folded(s, c, P, m, dark, t0, folds, level):
        """The upper half, the shadow that the forearm throws on it, the forearm. Its dark side is always the one away from the light of the picture (upper left): measured on the rings it changed sides from one picture to the next."""
        lit, sh, dk, ln = cloth(P, m); s.laid or s.behind(c, P, m, dark, t0, level); c.drawPath(s.fore, paint(sh if dark >= 1 else lit))
        if dark < 1:
            A, D = (np.array([K[int(round(v * (len(K) - 1)))] for v in np.linspace(0, 1, 21)]) for K in s.edges); A, D = (A, D) if (D - A).mean(0) @ (.8, .6) > 0 else (D, A); q = lambda t, f: (lambda i: A[i] + (D[i] - A[i]) * f)(int(np.clip(round((t - 1) / (s.t1 - 1) * 20), 0, 20))); tip = -s.b.axis(s.kind, 1.4) * 18 * s.cm
            with inside(c, s.fore): area(c, [(*(q(1., -.3) + tip), 1), (*(q(1., .10) + tip * .22), 0), (*q(1.06, .48), 0), (*q(1.16, .30), 1), (*q(1.24, .55), 0), (*q(1.5, .60), 0), (*q(s.t1, .54), 1), (*q(s.t1, 1.4), 1), (*q(1.3, 1.4), 1), (*(q(1., 1.5) + tip), 1)], sh)
        if folds: [inn(c, [(*p, 0) for p in runs_out([s.at(t, f) for t, f in K])], ln, INN, .05, .8) for K in (((1.05, .06), (1.13, .30), (1.27, .50)), ((1.03, .94), (1.10, .74), (1.20, .62)))]

    def at(s, t, f): e = s.b.ends(s.kind, t, s.off(t)); o, i = (e[0], e[1]) if s.a_out else (e[1], e[0]); return i + (o - i) * f

    def bent(s, t, f):
        """As at(), but f counts from the side to which the elbow bends."""
        if not hasattr(s, 'turned'): e = unit(s.at(1., 0) - s.at(1., 1)); k = float(unit(s.b.J[s.side + ' wrist'] - s.b.J[s.side + ' elbow']) @ e); s.turned = s.t1 > 1.1 and k < -.12 and not (k > -.25 and e[1] > .35)       # an arm that is nearly straight and slants keeps its creases on the underside; else they jump from picture to picture
        return s.at(t, 1 - f if s.turned else f)

    def line(s): return [(*s.N, 0)] + [(*p, 0) for p in s.slope] + [(*p, 0) for p in s.cap] + [(*p, k) for p, k in zip(s.outer, getattr(s, 'fo', [0] * len(s.outer)))]

    def paint(s, c, P, m='coat', dark=0., t0=0., spikes=((.95, .20),), folds=True, level=.10):
        """dark: 0 = the light of the stage, 1 = the whole sleeve lies in the shadow."""
        s.folded or limb_note(s.b, s.side, 'sleeve', s.shape, t1=s.t1)
        if STARTS is not None and 1.045 < s.t1 < 1.055: STARTS.append(stops(s))
        if s.folded: return s.paint_folded(c, P, m, dark, t0, folds, level)
        lit, sh, dk, ln = cloth(P, m); c.drawPath(s.shape, paint(lit)); S = s.shape
        with inside(c, S):
            b0 = s.b.opening(); hl = np.mean([(lambda h: (h[1] > level).mean())(b0.half(s.kind, t, s.off(t))) for t in (.3, .5, .7, .9)])
            if dark >= 1: c.drawPath(S, paint(sh))
            elif real() and new('whole'):
                Q = [s.half_shadow(max(lo, .14), hi, spikes, hl, .42) if new('sewn') and not s.alone and lo < .5 else s.half_shadow(lo, hi, spikes, hl) for lo, hi in ((t0, 1.03), (.97, s.t1 + .05)) if hi > lo]      # the top of the shoulder looks at the light: the dark side grows out of a point below it (begun at the top it cut the arm off the chest)
                if len(Q) == 2 and s.t1 > 1.4 and whole.size(pen.common(pen.common(*Q), S)) < 5 * s.cm * s.cm: Q[1] = s.half_shadow(1.03, s.t1 + .05, spikes, hl, .36)      # upper arm and forearm are dark on opposite sides: the second shadow grows out of a point, it began as a blob beside the notch
                whole.one_shadow(Q, S, .9 * s.cm, sh, c, at=s.b.J[s.side + ' elbow'], cm=s.cm)
            elif real(): [hi > lo and area(c, s.b.shadow(s.kind, lo, hi, s.off, spikes=[q for q in spikes if lo <= q[0] <= hi], level=-.30 if hl > .45 else -.05, least=.13 if hl > .45 else .30, most=.42, n=7), sh) for lo, hi in ((t0, 1.03), (.97, s.t1 + .05))]
            elif hl < .45:                                                                                              # turned away from the light: only the shoulder catches it
                c.drawPath(S, paint(sh)); up = s.b.up; h = lambda a, b_, k: (*(np.array(s.hole[0][:2]) * (1 - a) + np.array(s.hole[2][:2]) * a + s.n * b_ * s.cm), k); area(c, [(*(s.cap[0] + up * 6 * s.cm - s.n * 4 * s.cm), 1), h(.30, -3, 0), h(.42, 1.0, 0), (*s.at(.40, .42), 0), (*s.at(.60, .47), 1), (*s.at(.34, .66), 0), (*s.at(.30, .80), 0), (*s.at(.44, .90), 1), (*(s.cap[-1] + s.n * 5 * s.cm), 1), (*(s.cap[-1] + s.n * 5 * s.cm + up * 14 * s.cm), 1)], lit)
            else:
                for lo, hi in ((t0, 1.03), (.97, s.t1 + .05)): hi > lo and area(c, s.b.shadow(s.kind, lo, hi, s.off, spikes=[q for q in spikes if lo <= q[0] <= hi], level=level, least=.24, n=7), sh)
            if real(): pass
            elif s.t1 > 1.1 and s.crook()[1] > 45: Q = s.crook()[0]; area(c, [(*Q, 1), (*s.bent(1.0, .10), 0), (*s.bent(1.0, .46), 1), (*s.bent(1.10, .26), 0), (*s.bent(1.22, .10), 0)], dk, .75)
            elif s.t1 > 1.1 and not calm(s.b): area(c, [(*s.bent(.86, -.1), 1), (*s.bent(.95, .30), 0), (*s.bent(.99, .58), 1), (*s.bent(1.04, .28), 0), (*s.bent(1.15, -.1), 1)], dk, .75)                              # the bend
            real() or area(c, [(*s.at(.24, -.2), 1), (*s.at(.30, .18), 0), (*s.at(.46, .10), 0), (*s.at(.60, -.1), 1)], dk, .75)                                                                    # the armpit
            if real() and folds: s.pulls(c, ln, dk if dark >= 1 else sh)
        if folds and not real(): s.folds(c, ln)

    def half_shadow(s, lo, hi, spikes, hl, tip=0.):
        """The dark side of one half of the sleeve. A half that comes towards us is as wide as it is long in the picture: a strip along it runs into a knot there, so it gets a crescent on the side away from the light."""
        a, z = max(lo, .22), min(hi, s.t1); m = (a + z) / 2; long_, wide = float(np.hypot(*(s.at(z, .5) - s.at(a, .5)))), float(np.hypot(*(s.at(m, 1) - s.at(m, 0))))
        if long_ > 1.25 * wide: return path(R0(s.b.shadow(s.kind, lo, hi, s.off, spikes=[q for q in spikes if lo <= q[0] <= hi], level=-.30 if hl > .45 else -.05, least=.13 if hl > .45 else .30, most=.42, n=9 if tip else 7, tip=tip)))
        H = polygon(hull_line([s.b.at(s.b.ring(s.kind, t, s.off(t))[0]) for t in np.linspace(a, z, 6)])); return whole.crescent(H, (.20 if hl > .45 else .38) * wide)

    def pulls(s, c, ln, sh):
        """No two folds cross: those of the elbow come first, a fold from the armpit that would run into one of them is left out."""
        if not new('whole'): return s.pulls_(c, ln, sh, fold)
        L, seen = [], []; s.pulls_(c, ln, sh, lambda c, K, *a: L.append(([np.asarray(p, float) for p in K], a)))
        for K, a in L[::-1]:
            if not any(crossing_of(*(np.array([k[0] * (1 - v) + k[-1] * v if len(k) < 3 else k[0] * (1 - v) ** 2 + k[1] * 2 * v * (1 - v) + k[2] * v * v for v in np.linspace(0, 1, 9)]) for k in (K, q))) for q in seen): seen.append(K); fold(c, K, *a)

    def pulls_(s, c, ln, sh, fold):
        """The folds of a real sleeve: they start at the crook of the elbow and at the armpit and run out into the smooth cloth, long and short in turn; the outside of the elbow has one, the cuff two."""
        cm = s.cm; q = lambda *K: [s.bent(t, f) for t, f in K]; a = lambda *K: [s.at(t, f) for t, f in K]
        fold(c, a((.27, .02), (.38, .20), (.55, .27)), ln, sh, 1.5 * cm, 1 if s.a_out else -1)
        if getattr(s, 'short', 0): K = [np.asarray(p) for p in (s.notch, s.notch * .55 + s.bent(.97, .62) * .45, s.bent(.95, .70))]; fold(c, K, ln, sh, 1.8 * cm, 1 if np.array([-(K[-1] - K[0])[1], (K[-1] - K[0])[0]]) @ unit(s.bent(.5, .5) - s.bent(1.3, .5)) > 0 else -1, .02, .7); return
        fold(c, a((.23, .36), (.33, .45), (.50, .47)), ln, sh, 0, 1, .3, .8); fold(c, a((.32, .64), (.45, .58), (.60, .60)), ln, sh, 0 if new('whole') else .7 * cm, 1, .4, .8)      # begins on open cloth: a line, a wedge would have a blunt end there
        if s.t1 < 1.1: return
        if s.steps:                                                                                                      # out of the notch one deep crease, out of the two steps a long and a short one, all of them back towards the armpit; the forearm stays almost smooth
            B_ = lambda *K: [np.asarray(p) for p in K]; e = unit(s.bent(1., 1) - s.bent(1., 0)); side_ = lambda K: 1 if np.array([-(K[-1] - K[0])[1], (K[-1] - K[0])[0]]) @ unit(s.bent(.5, .5) - s.bent(1.3, .5)) > 0 else -1
            if new('whole'):
                def go(p, e, bow, h, a=.02): p, e = np.asarray(p, float), np.asarray(e, float); v = e - p; n = np.array([-v[1], v[0]]); n = n if n @ unit(s.bent(.5, 1.) - s.bent(.5, 0.)) > 0 else -n; K = [p, p + v * .5 + n * bow, e]; fold(c, K, ln, sh, h * cm, side_(K), a, .75)
                go(s.notch, s.bent(.84, .74), .05, 1.9); go(s.steps[1], s.bent(.44, .50), .07, 1.3); go(s.steps[0], s.bent(.34, .30), .05, .8); go(s.bent(.97, .92), s.bent(.76, .79), .04, 0, .3); return
            for K, h in ((B_(s.notch, s.notch * .55 + s.bent(.97, .62) * .45 + (s.bent(.9, .5) - s.bent(1.1, .5)) * .10, s.bent(.95, .70)), 2.6), (B_(s.steps[1], s.bent(.60, .26), s.bent(.42, .44)), 2.0), (B_(s.steps[0], s.bent(.45, .16), s.bent(.33, .25)), 1.3), (B_(s.bent(.97, .92), s.bent(.88, .82), s.bent(.76, .79)), 0)): fold(c, K, ln, sh, h * cm, side_(K), .02, .7)
            return
        J = s.b.J; S_, E, W = J[s.side + ' shoulder'], J[s.side + ' elbow'], J[s.side + ' wrist']; Q, sharp = s.crook(); w = float(np.hypot(*(E - Q)))
        if sharp > 38 and w > 2.2 * cm:                                                                                  # bent: a fan out of the crook, on both halves, long and short in turn; the starts stand apart along the edge
            du, dw, bi = unit(S_ - E), unit(W - E), unit(E - Q); mix = lambda d, k: unit(d * (1 - k) + bi * k)
            for d, o, k, l, h in ((du, 1.6, .34, 1.75, 1.5), (du, 4.2, .20, 1.15, .7), (du, .3, .70, 1.25, 1.1), (dw, 1.5, .42, 1.45, 1.3), (dw, 3.8, .22, .95, 0.)):
                p = Q + d * o * cm + bi * .5 * cm; v = mix(d, k); e = p + v * l * w; m_ = (p + e) / 2 + (bi - v * (bi @ v)) * .10 * l * w; K = [p, m_, e]; n = np.array([-(e - p)[1], (e - p)[0]]); fold(c, K, ln, sh, h * cm, 1 if n @ bi > 0 else -1)
            return
        e = unit(s.bent(1.2, .5) - s.bent(.8, .5)); w = lambda K: 1 if np.array([-(K[-1] - K[0])[1], (K[-1] - K[0])[0]]) @ e > 0 else -1
        for K, h, g in ((q((.99, .05), (.90, .34), (.77, .64)), 1.5, 1), (q((.95, .03), (.82, .17), (.65, .27)), 1.0, 1), (q((1.03, .06), (1.13, .36), (1.27, .66)), 1.5, -1), (q((1.08, .04), (1.24, .19), (1.44, .28)), 1.0, -1), (q((1.01, .97), (.95, .80), (.92, .60)), 0, 1)): fold(c, K, ln, sh, h * cm, w(K) * g)
        if s.t1 > 1.75: K = q((1.70, .12), (1.61, .34), (1.55, .52)); fold(c, K, ln, sh, .7 * cm, w(K)); fold(c, q((1.72, .90), (1.63, .74), (1.58, .66)), ln, sh)

    def crook(s):
        """Where the two halves of a bent arm meet in the picture, and how sharply (degrees)."""
        if s.folded: return s.at(1., .5), 180.
        s.bent(1., 0); L = np.array(s.outer if s.turned else s.inner); d = np.diff(L, axis=0); a = np.abs((np.degrees(np.arctan2(d[1:, 1], d[1:, 0]) - np.arctan2(d[:-1, 1], d[:-1, 0])) + 180) % 360 - 180); i = int(a.argmax()); return L[i + 1], float(a[i])

    def folds(s, c, ln):
        if s.t1 > 1.1:
            Q, sharp = s.crook(); E = s.bent(1., .06); w = E - Q
            if sharp > 45 and np.hypot(*w) > 4 * s.cm:                                                                   # folded together: one deep crease, and two pulls that come out of it
                n = np.array([w[1], -w[0]]) / np.hypot(*w); n *= np.sign(n @ (s.bent(.8, .5) - E)); cr = lambda k, o=0.: Q + w * k + n * o * s.cm
                deep = [Q, cr(.5, 1.1), cr(1.0, .4), s.bent(1.0, .34)]; up = [cr(.62, 1.2), s.bent(.86, .30), s.bent(.72, .52)]; down = [cr(.86, .2), s.bent(1.14, .34), s.bent(1.30, .62)]; row = lambda q: [(*p, 0) for p in q]
                con(c, row(deep), ln, CON, .0, .75); crossing(up, deep) or inn(c, row(up), ln, INN, .05, .8); crossing(down, deep) or crossing(down, up) or inn(c, row(down), ln, INN, .05, .8)
            else:
                up, down = ([s.bent(t0, .03), s.bent(t1, f * .6), s.bent(t2, f)] for t0, t1, t2, f in ((.95, .90, .80, .62), (1.05, 1.12, 1.24, .60))); inn(c, [(*p, 0) for p in up], ln, INN, .05, .8); crossing(down, up) or inn(c, [(*p, 0) for p in down], ln, INN, .05, .8)
        inn(c, [(*s.at(.29, .04), 0), (*s.at(.36, .22), 0), (*s.at(.50, .34), 0)], ln, INN, .05, .8)

    def runs_on(s, c, K, cover):
        """The forearm goes on behind the back and is seen: one sleeve, no line across it at the elbow. -> the pieces of the line K that lie on the outline of both, with how they taper; the rest is closed in the colour of the shadow."""
        E = s.b.J[s.side + ' elbow']; o = unit(E - s.b.J[s.side + ' shoulder']); R = max(whole.rings(s.beyond, 2.), key=len); row = lambda K: np.asarray(line(K, step=1.5), float)[:, :2]
        on = lambda P: np.flatnonzero(np.array([s.beyond.contains(*map(float, p)) for p in P]) & (np.min(np.hypot(P[:, None, 0] - R[None, :, 0], P[:, None, 1] - R[None, :, 1]), 1) > .5 * s.cm) & ((P - E) @ o > -5.5 * s.cm))
        F = row([(*p, 0) for p in s.outer] + [(*p, 0) for p in s.inner[::-1]]); k = on(F); P = row(K); v = on(P)
        if not len(k) or not len(v): return [(K, .02, .17)]
        c.save(); c.clipPath(s.beyond, skia.ClipOp.kIntersect, True); q = paint(cover); q.setStyle(skia.Paint.kStroke_Style); q.setStrokeWidth(3.); c.drawPath(path([(*p, 1) for p in F[k[0]:k[-1] + 1]], False), q); c.restore()
        return [([(*p, 0) for p in x[::3]], .02, .06) for x in (P[:v[0] + 1], P[v[-1]:][::-1]) if len(x) > 9]

    def contour(s, c, ln, w=CON, cover=None):
        if s.folded: con(c, [(*p, 0) for p in sparse(s.round, max(3.2 * s.cm, 5))], ln, w, .02, .02); return               # the upper half got its edge in behind()
        if new('sewn') and new('whole') and not s.alone: s.sewn_line(c, ln, w, cover); return
        L = s.line(); k_ = getattr(s.b, 'past_collar', 0.) or (.5 if (s.cap[0] - s.N) @ s.b.up > 2.5 * s.cm and not s.raised else 0.); L[0] = (*(s.N + (s.cap[0] - s.N) * k_), 0) if k_ else L[0]      # a raised shoulder stands before the collar: the line may not run back into it
        if s.raised and unit(s.N - s.cap[0]) @ unit(s.armpit - s.cap[0]) > .75: L[0] = (*(s.cap[0] * .375 + np.asarray(s.hole[1][:2], float) * .75 - s.armpit * .125), 0)      # raised, and the stretch from the collar would run along the seam: the line begins on the seam (beside it, it was a thorn)
        I_ = [(*(s.armpit + (s.cap[0] - s.armpit) * .30 - s.into * 1.0 * s.cm), 0)] + [(*p, k) for p, k in zip(s.inner, s.fi)]
        if getattr(s, 'round_', False) and getattr(s, 'beyond', None) is not None: [con(c, k, ln, w, x, y) for k, x, y in s.runs_on(c, L + I_[::-1][1:], cover)]
        elif getattr(s, 'round_', False): con(c, L + I_[::-1][1:], ln, w, .02, .17)                                    # round the elbow in one line
        else: con(c, L, ln, w, .04, .02); con(c, I_, ln, w, .35, .02)
        inn(c, s.hole[:2] + [(*(s.hole[1][k] * .35 + s.hole[2][k] * .65 for k in (0, 1)), 0)], ln, INN, .25, .5)


SEAM = .62                                                                                                              # the pen along the seam against the pen of the outline (sewn.py has the same)


def _rim(s):
    """The outline of the sleeve from the collar down as the pen draws it."""
    L = s.line(); o = s.cap[0]; k_ = getattr(s.b, 'past_collar', 0.) or (.5 if (o - s.N) @ s.b.up > 2.5 * s.cm and not s.raised else 0.)      # a raised shoulder stands before the collar: the line may not run back into it
    if k_: a = s.N + (o - s.N) * k_; L = [(*a, 0)] + [p for p in L[1:] if (np.asarray(p[:2]) - a) @ (o - s.N) > 0]
    if s.raised and unit(s.N - o) @ unit(s.armpit - o) > .75: L = [(*(o * .375 + np.asarray(s.hole[1][:2], float) * .75 - s.armpit * .125), 0)] + L[1 + len(s.slope):]      # raised, and the stretch from the collar would run along the seam: the line begins on the seam
    return L


def _sewn_line(s, c, ln, w, cover):
    """The outline from the collar into the arm; on the other side ONE stroke up the inner edge of the arm, which goes on as the seam above the armpit, thin, and runs out before the top: the upper part of an armhole has no line. The seam is heavier only as far as the upper arm points at us and really stands before the chest."""
    L = _rim(s)
    if s.seam is not None: H = np.asarray(s.seam, float)[::-1]
    else: H = whole.even(line(s.hole, step=1.5), s.cm); H = H[int(.36 * (len(H) - 1)):]
    if s.laid_: con(c, L, ln, w, .04, .02); con(c, [(*p, k) for p, k in zip(s.inner, s.fi)], ln, w, .3, .02); return      # its seam lies on the body
    I = [(*p, 0) for p in H[:-1:2]] + [(*s.armpit, 0)] + [(*p, k) for p, k in list(zip(s.inner, s.fi))[1:]]; q = np.asarray(line(I, step=2.), float)[:, :2]; a_ = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; up = float(a_[int(np.hypot(*(q - s.armpit).T).argmin())]); thin = SEAM + (1 - SEAM) * soft((to_us(s.b, s.side) - .45) / .30)
    way = lambda x: float(np.interp(x, [0, .45 * up, up, up + 5 * s.cm, max(a_[-1], up + 5.1 * s.cm)], [.10, thin, thin, 1, 1])); s.leave(L, H[::-1], thin)
    if getattr(s, 'round_', False):
        if getattr(s, 'beyond', None) is not None: [con(c, k, ln, w, x, y) for k, x, y in s.runs_on(c, L + [(*p, k) for p, k in zip(s.inner, s.fi)][::-1][1:], cover)]; con(c, [(*p, 0) for p in H[::2]] + [(*s.armpit, 0)], ln, w * thin, .45, .02); return
        K = L + I[::-1][1:]; t = np.asarray(line(K, step=2.), float)[:, :2]; b_ = np.r_[0, np.cumsum(np.hypot(*np.diff(t, axis=0).T))]; con(c, K, ln, w, .02, .0, press=[(float(v), way(b_[-1] * (1 - v))) for v in np.linspace(0, 1, 60)]); return
    con(c, L, ln, w, .04, .02); con(c, I, ln, w, .0, .02, press=[(float(v), way(a_[-1] * v)) for v in np.linspace(0, 1, 60)])


def _leave(s, L, seam=(), pen=0., cape=False):
    """For shouldercheck.py: the outline as it is painted, from the collar down to the elbow, the seam from the armpit up, its pen against the contour. cape: the line is the edge of a cape that lies over the shoulder. lapped: the seam runs up under a lapel, its end is not seen. Only if somebody asks (sewn.NOTES is a list)."""
    import sewn
    if sewn.NOTES is None or s.hush: return
    b = s.b; K = np.asarray(line(L, step=2.), float)[:, :2]; S, E = b.J[s.side + ' shoulder'], b.J[s.side + ' elbow']; past = np.flatnonzero((K - E) @ unit(E - S) > 0); K = K[:past[0] + 1] if len(past) and past[0] > 3 else K; d = unit(E - S)
    sewn.NOTES.append(dict(kind='coat', cape=cape or FIRM.get(b.who, FIRM_) is None, lapped=s.lap is not None and any(s.lap.contains(*map(float, p[:2])) for p in np.asarray(seam, float).reshape(-1, 2)[-3:]), b=b, who=b.who, pic=b.pic, side=s.side, line=K, seam=np.asarray(seam, float).reshape(-1, 2) if len(seam) else [], pen=float(pen), hole=np.asarray(line(s.hole, step=2.), float)[:, :2], E=104 * b.u, up=b.up, rt=b.rt, toward=to_us(b, s.side), raised=soft((float(d @ b.up) + .10) / .45)))


def _body_over(s, K, end=.40):
    """Seen from behind, hands in front: the body lies over this arm, so the edge of the body carries the seam. K: that edge, points from the armpit down to the waist. It runs up into the armhole in ONE line; it used to go on over the round of the shoulder with a full contour."""
    b, cm = s.b, s.cm; end += (HIGH[0] - end) * hanging(b, s.side) if new('high') else 0.; u = s if s.tip is None or s.folded else Sleeve(b, s.side, s.N, s.t1, *s.made, laid=True, plain=s.plain, calm=True); s.whole_ = one_outline(u, [u.armpit] + [p[:2] for p in K], b)
    if s.whole_ and s.whole_['w'] > .5: u is s or (s.__dict__.update({k: getattr(u, k) for k in ('slope', 'cap', 'outer', 'fo', 'armpit', 'into', 'hole', 'K', 'shape', 'tip', 'shared')}), s.whole_.update(q=s)); return                                                                           # the body stands out beyond the arm right under the shoulder: one outline, no seam to be seen
    s.whole_ = None; F = armhole(b, s.side); K = [np.asarray(p[:2], float) for p in K]; low = [p for p in K if (F[-1] - p) @ b.up > 1.5 * cm] or K[-2:]; ed = whole.even(line([(*p, 0) for p in low], step=1.5), cm)[::-1]; u = np.linspace(0, 1, len(F)); V = np.linspace(.80, 0, 40); rg = np.stack([np.interp(V, u, F[:, i]) for i in (0, 1)], 1); a_ = np.r_[0, np.cumsum(np.hypot(*np.diff(rg, axis=0).T))]; n = max(6, int(round(a_[-1] / cm)) + 1); x = np.linspace(0, a_[-1], n); rg = np.stack([np.interp(x, a_, rg[:, i]) for i in (0, 1)], 1); V = np.interp(x, a_, V)
    br = whole.even([ed[-1], rg[0]], cm)[1:-1] if np.hypot(*(ed[-1] - rg[0])) > 1.6 * cm else np.zeros((0, 2)); W0 = np.concatenate([.15 + .85 * np.clip((len(ed) - 1 - np.arange(len(ed))) / 8, 0, 1), np.full(len(br), .02), np.linspace(.05, .6, n)]); W0[:2] = 60; L = whole.lath(np.concatenate([ed, br, rg]), W0, 150.); m = len(ed) + len(br); s.edge, s.edge_m, s.edge_z = L, m, ends_below(s, L, m, m + max(1, int(np.argmin(np.abs(V - end)))))
    lift = np.linspace(0, 1, s.edge_z - s.edge_m + 1)[:, None] * b.up * 1.4 * cm * (hanging(b, s.side) if new('high') else 0.)      # up at the higher end of the seam the two meet almost level: only sideways nothing lay over the other, and the wall shone through in a hair of light
    s.shape = together(s.shape, polygon(np.concatenate([[s.cap[0]], (s.edge[s.edge_m:s.edge_z + 1] + lift)[::-1] - b.rt * hangs(b, s.side) * 1.6 * cm, [s.inner[0]]])))      # the arm goes on under the body


def _body_side(s):
    """The points of the body's polygon on this side, from the round of the shoulder down to the waist. Above the armpit it reaches a little under the pen."""
    if s.whole_: M = s.whole_['M']; i = int(np.hypot(*(M - s.cap[0]).T).argmin()); return [(*p, 1) for p in M[i:-1][::2]]
    o = s.b.rt * hangs(s.b, s.side) * .6 * s.cm; return [(*s.cap[0], 1)] + [(*(s.edge[i] + (o if i > s.edge_m else 0)), int(i == s.edge_z)) for i in range(s.edge_z, 0, -3)] + [(*s.edge[0], 0)]


def _body_line(s, c, ln, G, w=CON):
    """The pen for it: the outline from the collar into the arm as far as the body G does not cover it, and the edge of the body, which above the armpit is a thin seam and runs out."""
    if s.whole_: one_line(c, s.whole_, ln); return
    R = whole.even(line(_rim(s), step=1.5), .4 * s.cm); i = int(np.hypot(*(R - s.cap[0]).T).argmin()); far_ = lambda p: float(np.hypot(*(s.edge - p).T).min()) > .8 * s.cm; j = next((j for j in range(i + 4, len(R)) if G.contains(*map(float, R[j])) and far_(R[j]) and float((R[j] - s.b.J[s.side + ' shoulder']) @ s.b.up) < 0), len(R)); R = [(*p, 0) for p in R[:max(j - 2, i + 4)]]
    I = s.edge[:s.edge_z + 1][::-1]; a_ = np.r_[0, np.cumsum(np.hypot(*np.diff(I, axis=0).T))]; up = float(a_[s.edge_z - s.edge_m]); way = lambda x: float(np.interp(x, [0, .45 * up, up, up + 5 * s.cm, max(a_[-1], up + 5.1 * s.cm)], [.10, SEAM, SEAM, 1, 1]))
    t = None if s.tip is None else int(np.hypot(*(np.array([p[:2] for p in R]) - s.tip[0]).T).argmin())      # every 2.4 cm a point, round the corner every .8 cm: else the pen rounds it off and the sleeve's colour looks out
    con(c, [p for n, p in enumerate(R) if n % 6 == 0 or t is not None and abs(n - t) < 9 and (n - t) % 2 == 0] + [R[-1]], ln, w, .04, .02); con(c, [(*p, 0) for p in I[::2]] + [(*I[-1], 0)], ln, w, .0, .02, press=[(float(v), way(a_[-1] * v)) for v in np.linspace(0, 1, 60)]); s.leave(R, I[:s.edge_z - s.edge_m + 1][::-1], SEAM)


Sleeve.body_over, Sleeve.body_side, Sleeve.body_line = _body_over, _body_side, _body_line
Sleeve.leave, Sleeve.outline = _leave, lambda s, c, ln, w=CON: con(c, _rim(s), ln, w, .04, .02)


Sleeve.sewn_line = _sewn_line


def one_outline(q, K, b, reach=8., stiff=150.):
    """Shoulder and body in ONE outline, where the edge of the body comes out from under the shoulder: on the far side an arm that goes back behind the breast, on the near side the back behind an arm that comes forward. They used to meet in a notch, under a shoulder like a ball.
    K: the edge of the body from the armpit down. -> a dict: M the line from the collar down to the end of K, w how much of it is one (1 = they meet high at the shoulder, 0 = near the elbow, there one really stands before the other), X where they meet, rest what of the sleeve's line comes after it, crease the edge of the body above it, which lies inside; or None."""
    if not (new('sewn') and new('whole')): return None
    cm, o = q.cm, hangs(b, q.side); S, E = b.J[q.side + ' shoulder'], b.J[q.side + ' elbow']; d, l = unit(E - S), float(np.hypot(*(E - S))); F, G = (whole.even(line(k, step=1.5), .5 * cm) for k in (q.line(), [(*p[:2], 0) for p in K])); h, x = G @ b.up, G @ b.rt * o; i0 = int(np.hypot(*(F - q.cap[0]).T).argmin())
    g = np.maximum.accumulate(h[::-1]); at_ = lambda y: float(np.interp(y, g, x[::-1])); i = next((i for i in range(max(i0, 4), len(F)) if h[-1] < F[i] @ b.up < h.max() and F[i] @ b.rt * o <= at_(F[i] @ b.up)), None)
    if i is None: return None
    X = F[i]; w = 1 - soft((float((X - S) @ d) / max(l, 1e-6) - .45) / .25); j = int(np.hypot(*(G - X).T).argmin())
    if w < .02 or j > len(G) - 4: return None
    Z = whole.even(np.concatenate([F[:i], G[j:]]), cm); n = len(Z); m = int(np.hypot(*(Z - X).T).argmin()); u = np.abs(np.arange(n) - m); W0 = .02 + np.clip((u - reach / 2) / (reach / 2), 0, 1); W0[:2] = W0[-2:] = 60; out = b.rt * o; hard = stiff * w + .01; t = None if q.tip is None else int(np.hypot(*(Z - q.tip[0]).T).argmin())
    if t is not None and 2 < t < m - 2: near_ = q.tip[1] * np.clip(2 - np.abs(np.arange(n) - t) / 3., 0, 1); W0 = np.maximum(W0, 8 * near_); hard = hard * (1 - near_[1:-1]) + .02      # the lath has a hinge at the corner of the shoulder, else it is a ball again
    else: t = None
    W = W0.copy()
    for _ in range(7): M = whole.lath(Z, W, hard); W = np.where(((Z - M) @ out > .04 * cm) & (np.arange(n) <= m), W * 4 + .2, W0)      # above the meeting cloth is only added, else the sleeve's colour looks out; below it the body itself ends at this line, and the first corner of its edge may go
    if q.shared > 0 and FIRM.get(b.who, FIRM_):                        # the body carries the outline: the corner is set in the finished line, between its own tangents. So it can only add cloth and never makes a hollow
        past = np.flatnonzero((M - S) @ d > .66 * l); k = int(past[0]) if len(past) else n - 1; old = M[m]; N_, t_, f_ = tipped(M[:k + 1], 104 * b.u, q.shared, *FIRM.get(b.who, FIRM_), up=b.up)
        if t_ is not None: M, t = np.concatenate([N_, M[k + 1:]]), t_; n = len(M); m = int(np.hypot(*(M - old).T).argmin())
    if t is not None:                                                  # three times as many points round the corner: whoever takes every second or third one keeps it
        a, e = max(1, t - 5), min(n - 2, t + 5); K = np.asarray(line([(*p, 0) for p in M[a - 1:e + 2]], step=.12 * cm), float)[:, :2]; h_ = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; at = [float(h_[int(np.hypot(*(K - p).T).argmin())]) for p in M[a:e + 1]]; x = np.concatenate([np.linspace(u_, v_, 4)[:-1] for u_, v_ in zip(at, at[1:])]); M = np.concatenate([M[:a], np.stack([np.interp(x, h_, K[:, k]) for k in (0, 1)], 1), M[e:]]); m = m + 2 * (e - a) if m >= e else a + 3 * (m - a) if m > a else m
    return dict(M=M, w=w, X=m, rest=F[i:], crease=G[int(j * w):j + 1], q=q)


def one_line(c, z, ln, near_=False):
    """The pen for one_outline(). Far side: collar to waist in one stroke, and what of the breast's edge lies inside, growing out of it. near_: the sleeve before it has its own outline; the edge of the body grows out of that."""
    M, q = z['M'], z['q']; f = lambda K, st=3: [(*p, 0) for p in K[::st]] + [(*K[-1], 0)]
    if near_: K = M[max(0, z['X'] - 5):]; con(c, f(K, 2), ln, CON, min(.5, 7. / max(len(K), 1)), .04, .10); return
    con(c, f(M), ln, CON, .04, .04); len(z['crease']) > 14 and con(c, f(z['crease']), ln, CON, .7, .02, .06); q.leave(f(M))


def bust(b, neck_=(28, 120), cut=((6, 240), (-120, 223), (198, 230))):
    """Where the collar of the bust pictures (units of the head) sits on this neck. -> U(x, y), B(x, y), place, lean."""
    tl = math.degrees(math.atan2(b.up[0], -b.up[1])) * .5 + b.tilt * .5; piv = b.H(*neck_, x0=12); a = math.radians(tl)
    U = lambda x, y: piv + b.u * np.array([(x - neck_[0]) * math.cos(a) - (y - neck_[1]) * math.sin(a), (x - neck_[0]) * math.sin(a) + (y - neck_[1]) * math.cos(a)]); return U, Chest(b, U(*cut[0]), cut, .040), piv, tl


@contextlib.contextmanager
def on_neck(c, b, neck_=(28, 120)):
    _, _, piv, tl = bust(b, neck_); c.save(); c.translate(*map(float, piv)); c.rotate(tl); c.scale(b.u, b.u); c.translate(-neck_[0], -neck_[1])
    try: yield tl
    finally: c.restore()


def far_deg(b, t):
    """At which degree of the ring (0 the front, minus: the far side) the trunk turns away from us."""
    q = b.at(b.ring('trunk', t)[0]); i = int((q @ np.array([-b.up[1], b.up[0]])).argmin()); d = (i / len(q) * 360 + 180) % 360 - 180; return -abs(d)


def beside(b, s): return (b.J[s + ' wrist'] - b.ends('trunk', .05, .03)[1 if hangs(b, s) > 0 else 0]) @ b.rt * hangs(b, s) > 0            # is a hand behind the back seen beside the body?


# ---- below the waist ----------------------------------------------------------------------------------------------------
def tail(c, b, s, P, m='coat', low=-.02, swing=0., edge=88., inside_=False, waist=None):
    """One skirt of the coat, from the side of the hip round to the back, down to the hollow of the knee. s: +1 the person's left. swing: metres, to the person's left. inside_: we look at its lining. waist: the coat is cut off there in front (t of the trunk), the skirt grows out of it at the side."""
    lit, sh, dk, ln = cloth(P, m); l, f = frame_of(b); H = b.J3['hips middle']; z0, z1 = H[2] + .09, min(b.J3['left knee'][2], b.J3['right knee'][2]) + low; cm = b.m1 / 100; v = np.linspace(0, 1, 7); th = np.radians(np.linspace(edge, 172, 12)); C = H * (1, 1, 0); r_ = max(.182, float(np.abs((b.ring('trunk', .05, .022)[0] - b.ring('trunk', .05)[1]) @ l).max())) if waist else .182
    S = [[b.at(C + (0, 0, z0 + (z1 - z0) * k) + l * (s * math.sin(t) * (r_ + .028 * k) + swing * k * k) + f * math.cos(t) * (.13 + .105 * k ** .7)) for t in th] for k in v]; S = np.array(S); x = S @ np.array([1., 0]); e0, e1 = S[np.arange(7), x.argmin(1)], S[np.arange(7), x.argmax(1)]; front, back_ = S[:, 0], S[:, -1]; up = {.05: b.ends('trunk', .05, .034), .17: b.ends('trunk', .17, .030)}
    def join(q):
        i = min((0, 1), key=lambda i: np.hypot(*(up[.05][i] - q[0]))); d = up[.05][i] - q[0]
        if waist and -d @ b.rt * (1 if i else -1) > -1.5 * cm: return np.concatenate([[b.ends('trunk', waist, .016)[i], b.ends('trunk', waist * .62 + .05, .024)[i]], q[1:]])
        return q if inside_ or np.hypot(*d) > 7 * cm else np.concatenate([[up[.17][i]], q + np.array([1, .6, .25, .1, 0, 0, 0])[:, None] * d])
    e0, e1 = join(e0), join(e1); low_ = (*((e0[-1] + e1[-1]) / 2 + (0, .6 * cm)), 0)      # the hem hangs a little: its paint as well as its line, or the room shines between the two
    K = [(*p, 0) for p in e0[:-1]] + [(*e0[-1], 1), low_, (*e1[-1], 1)] + [(*p, 0) for p in e1[:-1][::-1]]; K[0] = (*e0[0], 1); K[-1] = (*e1[0], 1); area(c, K, dk if inside_ else sh)
    with inside(c, R0(K)):
        m_ = lambda k, a: S[k][int(a * 11)]; area(c, [(*m_(0, .62), 1), (*m_(3, .55), 0), (*m_(6, .62), 1), (*(m_(6, 1.) + (m_(6, 1.) - m_(6, 0)) * .5), 1), (*(m_(0, 1.) + (m_(0, 1.) - m_(0, 0)) * .5), 1)], dk)
        if not inside_: ink(c, [(*p, 0) for p in front], 3.6 * b.u ** .5, P['gold_'], .01, .01, .95, weight=0); ink(c, [(*p, 0) for p in front], 2.2 * b.u ** .5, P['gold'], .01, .01, .95, weight=0)
    con(c, [(*p, 0) for p in e0], ln, CON, .1, .02); con(c, [(*p, 0) for p in e1], ln, CON, .1, .02); con(c, [(*e0[-1], 0), low_, (*e1[-1], 0)], ln, CON, .02, .02); inn(c, [(*m_(1, .35), 0), (*m_(3, .40), 0), (*m_(6, .33), 0)], ln)


def hips(c, b, P, m='breeches', top=.40, contour=True):
    """The seat of the breeches, from the waistcoat down to where the legs part."""
    lit, sh, dk, ln = cloth(P, m); off = lambda t: .008; T = np.linspace(top, -.18, 9); E = [b.ends('trunk', t, .008) for t in T]; K = [(*e[0], 0) for e in E] + [(*E[-1][0], 1)] + [(*b.at(b.J3['hips middle'] - np.array([0, 0, .115])), 1), (*E[-1][1], 1)] + [(*e[1], 0) for e in E[::-1]]; area(c, K, lit)
    with inside(c, R0(K)): area(c, b.shadow('trunk', top, -.18, off, least=.24, most=.32, end=.42), sh)
    for i in (0, 1): contour and con(c, [(*e[i], 0) for e in E[:7]], ln, CON, .05, .1)


def sole(b, side):
    """Where the sole lies: (point under the heel, along the foot, across it, up, length of the shoe). The joints of the stage are inside the foot: when it stands flat, the heel is .218 and the ball .116 of its length above the floor. A shoe drawn along the joints hovers 2.5 to 5.5 cm over its own shadow and tips forward (blind critics: "the shoes appear to float")."""
    h, t = b.T3[side + ' heel'][0], b.T3[side + ' toe'][0]; d = t - h; L = float(np.linalg.norm(d)); d = d / L; w = np.cross(d, (0, 0, 1.)); w /= np.linalg.norm(w); up = np.cross(w, d); up *= np.sign(up[2])
    if new('sole'): a = math.asin(.218 - .116); d, up = d * math.cos(a) + up * math.sin(a), up * math.cos(a) - d * math.sin(a); return h - up * (.218 * L - .003) + d * (L * .07 - .008), d, w, up, L * .83 + .022
    return h + d * L * .07 - up * .012 - d * .008, d, w, up, L * .83 + .022


def into_the_shoe(b, side, A, D):
    """The two edges of a leg led on over the ankle into the opening of the shoe: behind to the heel, in front over the instep. A, D: the edges of the leg down to t 1.90; at the joint itself its rings lie askew."""
    base, d, w, up, L = sole(b, side); M = np.array([b.at(base + d * f * L + w * x + up * y) for f, x, y in ((.04, 0, .046), (.12, .024, .046), (.12, -.024, .046), (.28, .028, .050), (.28, -.028, .050), (.50, 0, .050))]); n = unit(A[-1] - D[-1]); ax = b.axis(side + ' leg', 1.85)
    def on(e, m): v = m - e[-1]; k = ax * (v @ ax); return np.vstack([e, e[-1] + k * .55 + (v - k) * .30, m])
    return on(A, M[(M @ n).argmax()]), on(D, M[(M @ n).argmin()])


def down_to(S, A, D, n=11):
    """The shadow of such a leg (Body.shadow, n points of its edge, then the outer side) led on over the ankle: it keeps its share of the width."""
    e, o = (np.array(S[i][:2]) for i in (n - 1, n)); a, z = (A, D) if np.hypot(*(A[-3] - o)) < np.hypot(*(D[-3] - o)) else (D, A); v = a[-3] - z[-3]; f = float(np.clip((e - z[-3]) @ v / (v @ v + 1e-9), .2, .85)); g = lambda i: z[i] + (a[i] - z[i]) * f
    return S[:n] + [(*g(-2), 0), (*g(-1), 1), (*(a[-1] + v * .8), 1)] + S[n:]


def shoe(c, b, side, P, m='shoe', buckle=True):
    lit, sh, dk, ln = cloth(P, m); base, d, w, up, L = sole(b, side)
    S = ((0, .022, .052), (.10, .030, .064), (.30, .030, .064), (.48, .036, .054), (.66, .039, .040), (.82, .033, .030), (.94, .020, .023), (1., .007, .015)); P3 = lambda f_, x, y: base + d * f_ * L + w * x + up * y; pt = [b.at(P3(f_, x * k, y * j)) for f_, x, y in S for k, j in ((1, 0), (-1, 0), (1, .55), (-1, .55), (.55, 1), (-.55, 1))]
    K = cv2.convexHull(np.array(pt, np.float32))[:, 0]; K = smooth(np.array(line([(*p, 0) for p in K] + [(*K[0], 0)], step=1.5)), 3, True); K = [(*p, 0) for p in sparse(np.concatenate([K, K[:1]]), max(5, .028 * b.m1))[:-1]]; area(c, K, lit)
    with inside(c, R0(K)): so = [b.at(P3(f_, 0, y * .42)) for f_, _, y in S]; area(c, [(*p, 0) for p in so] + [(*(so[-1] + (40, 60)), 1), (*(so[0] + (-40, 60)), 1)], sh)
    con(c, K, ln, CON, 0, 0, closed=True); mouth_ = [b.at(P3(f_, x, y)) for f_, x, y in ((.16, .036, .052), (.34, .030, .062), (.44, 0, .066), (.34, -.030, .062), (.16, -.036, .052))]; o_ = [(*p, 0) for p in mouth_[1:4]] + [(*b.at(P3(f_, x, y)), 0) for f_, x, y in ((.20, -.030, .072), (.10, 0, .080), (.20, .030, .072))]; area(c, o_, P['stocking2']) if 'stocking' in P else None; inn(c, [(*p, 0) for p in mouth_], ln, INN, .1, .1); a, e = b.at(P3(.50, .020, .058)), b.at(P3(.50, -.020, .058)); g = b.at(P3(.60, 0, .056)) - b.at(P3(.49, 0, .062)); B_ = [(*a, 1), (*e, 1), (*(e + g), 1), (*(a + g), 1)]; buckle and (area(c, B_, P['gold']), con(c, B_, P['gold_'], INN, 0, 0, closed=True)); return K


def leg(c, b, side, P, m='breeches', stocking='stocking', knee=1.10, dark=False, flank=False):
    kind = side + ' leg'; lit, sh, dk, ln = cloth(P, m); s0, s1, s2, s3 = cloth(P, stocking); st = max(5, 4.0 * b.m1 / 100)
    A, D = (sparse(q, st) for q in b.limb(kind, knee - .06, 1.90 if new('sole') else 2.0, off=.003, n=22)); A, D = into_the_shoe(b, side, A, D) if new('sole') else (A, D); K = [(*p, 0) for p in A] + [(*A[-1], 1), (*D[-1], 1)] + [(*p, 0) for p in D[::-1]]; area(c, K, s0)
    with inside(c, R0(K)): area(c, down_to(b.shadow(kind, knee - .05, 1.90, least=.30, most=1. if dark else .75), A, D) if new('sole') else b.shadow(kind, knee - .05, 2.0, least=.30, most=1. if dark else .75), s1); area(c, [(*p, 1) for p in b.ends(kind, knee - .1)] + [(*p, 0) for p in b.ends(kind, knee + .10)][::-1], s1)
    con(c, [(*p, 0) for p in A], s3, CON, .02, .02); con(c, [(*p, 0) for p in D], s3, CON, .02, .02); shoe(c, b, side, P)
    off = lambda t: .010 + .006 * math.exp(-((t - .95) / .1) ** 2); A, D = (sparse(q, st) for q in b.limb(kind, .16 if flank else .06, knee, off=off, n=24)); p = lambda f, t: (lambda e: e[0] * (1 - f) + e[1] * f)(b.ends(kind, t, off(t))); fold_ = [p(f, t) for f, t in ((.15, .12), (.325, .165), (.5, .20), (.75, .185))]; first_ = np.hypot(*(A[0] - p(0, .16))) < np.hypot(*(A[0] - p(1, .16)))
    K = [(*A[0], 1)] + [(*p, 0) for p in A[1:]] + [(*A[-1], 1), (*D[-1], 1)] + [(*p, 0) for p in D[1:][::-1]] + [(*D[0], 1)] + ([(*q, 0) for q in (fold_[::-1] if first_ else fold_)] if flank else []); area(c, K, lit)
    e_ = sorted(b.ends(kind, .5, off(.5)), key=lambda p: p @ np.array(pen.LIGHT)); inner_dark = abs((e_[0] - b.J['hips middle']) @ b.rt) < abs((e_[1] - b.J['hips middle']) @ b.rt)      # the shadow on the inside of a thigh begins in the fork, in a point
    with inside(c, R0(K)): area(c, b.shadow(kind, .0, knee, off, least=.28, most=1. if dark else .75, spikes=((.88, .22),), tip=.42 if inner_dark else 0.), sh)
    q_ = lambda f, t: (lambda e: e[0] * (1 - f) + e[1] * f)(b.ends(kind, t, off(t)))
    with inside(c, R0(K)):
        for f0, f1, t1, w in ((.30, .44, .50, .10), (.62, .54, .64, .08))[:1 if calm(b) else 2]: area(c, [(*q_(f0 - w, 1.08), 1), (*q_(f0 - w * .2, .90), 0), (*q_(f1, t1), 1), (*q_(f0 + w * .9, .92), 0), (*q_(f0 + w, 1.08), 1)], sh)      # two long folds that rise from the knee band
    mid_ = b.J['hips middle']; inner_ = abs((A[2] - mid_) @ b.rt) < abs((D[2] - mid_) @ b.rt); n0 = max(1, int(len(A) * .20)); [con(c, [(*p, 0) for p in (K_[n0:] if first == inner_ or flank else K_)], ln, CON, .18 if first == inner_ else .05, .02) for K_, first in ((A, True), (D, False))]; e0, e1 = b.front(kind, knee - .035, .008), b.front(kind, knee - .002, .009); con(c, [(*p, 0) for p in e0[::8]] + [(*e0[-1], 0)], ln, INN, .02, .02); con(c, [(*p, 0) for p in e1[::8]] + [(*e1[-1], 0)], ln, CON, .02, .02)
    for f0, f1, t0, t1 in ((.10, .55, .93, .87), (.92, .50, .99, .95), (.15, .5, .12, .20))[1 if calm(b) else 0:2 if calm(b) else 3]:
        p = lambda f, t: (lambda e: e[0] * (1 - f) + e[1] * f)(b.ends(kind, t, off(t)))
        if np.hypot(*(p(f1, t1) - p(f0, t0))) < 11 * b.m1 / 100: inn(c, [(*p(f0, t0), 0), (*p((f0 + f1) / 2, (t0 + t1) / 2 + .01), 0), (*p(f1, t1), 0)], ln, INN, .05, .8)


def fork(c, b, P, m='breeches', deep=.13):
    """The legs part in a point, not in a square: the cloth between the thighs, two pulls that come out of it, and the flap in front with its two rows of buttons."""
    lit, sh, dk, ln = cloth(P, m); cm = b.m1 / 100; l, r = sorted(('left', 'right'), key=lambda s: b.J[s + ' hip'] @ b.rt); L = lambda t: b.ends(l + ' leg', t, .010)[0 if (b.ends(l + ' leg', t)[0] - b.ends(l + ' leg', t)[1]) @ b.rt > 0 else 1]; R = lambda t: b.ends(r + ' leg', t, .010)[0 if (b.ends(r + ' leg', t)[0] - b.ends(r + ' leg', t)[1]) @ b.rt < 0 else 1]
    t1 = .34; a, z = L(t1), R(t1); H = b.at(b.J3['hips middle']); top = b.at(b.J3['hips middle'] - np.array([0, 0, deep]))
    if (z - a) @ b.rt < .5 * cm: return
    top = np.array([(a[0] + z[0]) / 2, top[1]]); K = [(*L(.02), 1), (*R(.02), 1), (*R(.18), 0), (*z, 1), (*((z + top) / 2 - b.rt * .3 * cm + b.up * 1.0 * cm), 0), (*top, 1), (*((a + top) / 2 + b.rt * .3 * cm + b.up * 1.0 * cm), 0), (*a, 1), (*L(.18), 0)]; area(c, K, lit); light_ = [(*L(-.05), 1), (*(R(-.05) - b.rt * 2 * cm), 1), (*(top + b.up * 5 * cm + b.rt * 1 * cm), 0), (*(top - b.rt * .6 * cm), 1), (*(a - b.rt * 2 * cm), 1)]
    c.save(); c.clipPath(_area(R0(light_)), skia.ClipOp.kDifference, True); area(c, K, sh); c.restore()
    con(c, [(*top, 0), (*K[6][:2], 0), (*a, 0)], ln, CON, .08, .1); con(c, [(*top, 0), (*K[4][:2], 0), (*z, 0)], ln, CON, .08, .1)
    for dx, dy, sx in ((-9, 4.5, 1), (8, 5.5, -1), (-7, -1.5, 1)): inn(c, [(*(top + b.up * 1.2 * cm - b.rt * sx * .6 * cm), 0), (*(top + b.rt * dx * .5 * cm + b.up * (dy * .5 + .6) * cm), 0), (*(top + b.rt * dx * cm + b.up * (dy + 1.0) * cm), 0)], ln, INN, .05, .8)


def flanks(c, b, P, top, m='breeches', line_=False):
    """From the waistcoat over the hip into the thigh: one line on either side, and what lies between them."""
    lit, sh, dk, ln = cloth(P, m); M = b.J['hips middle']; out = []
    for i in (0, 1):
        s = min(('left', 'right'), key=lambda s: (b.J[s + ' hip'] @ b.rt) * (1 if i == 0 else -1)); e = lambda t: max(b.ends(s + ' leg', t, .010), key=(lambda p: (p @ b.rt) * (2 * i - 1)) if new('flank') else (lambda p: abs((p - M) @ b.rt))); out.append([b.ends('trunk', t, .008)[i] for t in np.linspace(top, .20, 4)] + [e(t) for t in (.20, .29, .38, .46)])
    if line_: [con(c, [(*p, 0) for p in q], ln, CON, .02, .3) for q in out]; return
    K = [(*p, 0) for p in out[0][:-1]] + [(*out[0][-1], 1), (*b.at(b.J3['hips middle'] - np.array([0, 0, .115])), 1), (*out[1][-1], 1)] + [(*p, 0) for p in out[1][:-1][::-1]]; area(c, K, lit)
    with inside(c, R0(K)): area(c, b.shadow('trunk', top, -.18, lambda t: .008, least=.24, most=.32, end=.42), sh)


def legs(c, b, P, coat='coat', swing=0., top=.40, waist=None, **k):
    """Hips, legs, shoes and the skirts of the coat, in their order: from the front one looks at the lining behind the legs, from the side at the cloth before them."""
    near = 1 if hangs(b, 'left') == 1 else -1; l, f = frame_of(b); H = b.J3['hips middle']; x = lambda p: float(b.at(p) @ np.array([1., 0])); turned = x(H + l * near * .03 - f * .17) > x(H + l * near * .182)
    tail(c, b, -near, P, coat, inside_=True, swing=swing, waist=waist); turned or tail(c, b, near, P, coat, inside_=True, swing=swing, waist=waist); hips(c, b, P, top=top, contour=False); flanks(c, b, P, top); k = dict(k, flank=True)
    for i, s in enumerate(sorted(('left', 'right'), key=lambda s: -b.far(b.J3[s + ' knee']))): leg(c, b, s, P, **k); i or hips(c, b, P, top=top, contour=False)      # the seat lies over the top of the far thigh, the near thigh over the seat
    flanks(c, b, P, top, line_=True); fork(c, b, P); turned and tail(c, b, near, P, coat, swing=swing, waist=waist)


def flap(c, b, P, waist=.47, m='breeches'):
    """What gives a broad pelvis its form: the shadow of the waistcoat on it, the flap with its two seams and buttons, the pulls from the hips to the fork."""
    lit, sh, dk, ln = cloth(P, m); cm = b.m1 / 100; on = lambda t, d, k=0, dy=0.: (*(np.array(b.on('trunk', t, -d if b.mirror else d, .010)) - b.up * dy * cm), k); E = [b.ends('trunk', t, .009) for t in np.linspace(waist + .06, -.10, 8)]; H = path(R0([(*e[0], 0) for e in E] + [(*b.at(b.J3['hips middle'] - np.array([0, 0, .11])), 1)] + [(*e[1], 0) for e in E[::-1]]))
    with inside(c, H):
        area(c, [on(waist + .10, -88, 1), on(waist, -80, 0, 2.6), on(waist - .02, -40, 0, 3.4), on(waist - .02, 0, 0, 3.8), on(waist - .01, 40, 0, 4.4), on(waist + .01, 84, 0, 5.4), on(waist + .10, 88, 1)], sh)
        for q in ((on(.03, 20, 1), on(.13, 42), on(.21, 74, 1), on(.16, 74, 1), on(.08, 44)), (on(.02, -16, 1), on(.10, -40), on(.15, -70, 1), on(.11, -70, 1), on(.05, -40))): area(c, q, sh)
    for d in (-27, 27): inn(c, [on(waist - .05, d), on(.22, d * .96), on(.09, d * .72)], ln, INN, .02, .5); x, y, _ = on(waist - .13, d * 1.22); r = .75 * cm; c.drawPath(oval(x, y, r, r), paint(ln)); c.drawPath(oval(x - .1 * cm, y - .1 * cm, r * .72, r * .72), paint(lit))
    for q in ((on(.02, -10), on(.10, -34), on(.17, -62)), (on(.03, 12), on(.14, 38), on(.24, 70)), (on(-.02, 14), on(.04, 40), on(.08, 66))): inn(c, q, ln, INN, .05, .8)


def coat_side(c, b, P, waist=.47, m='coat', low=-.02, off=.022):
    """A coat that is cut off at the waist in front runs on over the hip: seen from the front, the near skirt is a strip beside the thigh, its edge falls from the waistcoat back to the hollow of the knee. After the legs, before tail_coat. Without it the coat reads as a short jacket."""
    lit, sh, dk, ln = cloth(P, m); near = 'left' if hangs(b, 'left') == 1 else 'right'; sg = 1 if near == 'left' else -1; H = b.J3['hips middle']; cm = b.m1 / 100; zw, zh = b.ring('trunk', waist)[1][2], b.ring('trunk', .05)[1][2]; z1 = min(b.J3['left knee'][2], b.J3['right knee'][2]) + low; (R5, C5) = b.ring('trunk', .05, off); N = len(R5); l, f = frame_of(b); r_ = float(np.abs((R5 - C5) @ l).max()); wide = (max(.182, r_) + .028) / r_

    def pt(z, deg):
        x = (sg * deg % 360) / 360 * N; i = int(x) % N; u = x - int(x); take = lambda R: R[i] * (1 - u) + R[(i + 1) % N] * u
        if z >= zh: return take(b.ring('trunk', .05 + (waist + .015 - .05) * (z - zh) / (zw - zh), off)[0])
        q = ((zh - z) / (zh - z1)) ** .8; p = (take(R5) - C5) * (1, 1, 0); return C5 + l * (p @ l) * (1 + (wide - 1) * q) + f * (p @ f) * (1 + .40 * q) + (0, 0, z - C5[2])
    F, E = [], []
    for k in np.linspace(0, 1, 12):
        z = zw + (z1 - zw) * k; Q = b.at(np.array([pt(z, d) for d in np.linspace(float(np.interp(k, [0, .10, .30, 1], [40, 60, 76, 88])), 170, 27)])); F.append(Q[0]); E.append(Q[int((Q @ b.rt).argmax())])
    F, E = np.array(F), np.array(E); K = [(*F[0], 1)] + [(*p, 0) for p in F[1:-1]] + [(*F[-1], 1), (*E[-1], 1)] + [(*p, 0) for p in E[1:-1][::-1]] + [(*E[0], 1)]; dark = (E - F).mean(0) @ np.array(pen.LIGHT) < 0; area(c, K, sh if dark else lit)
    with inside(c, R0(K)): area(c, [(*(F[i] * .45 + E[i] * .55), 1 if i in (2, 11) else 0) for i in range(2, 12)] + [(*(E[-1] + b.rt * 9 * cm), 1), (*(E[2] + b.rt * 9 * cm), 1)], dk if dark else sh)
    con(c, [(*p, 0) for p in F], ln, CON, .02, .02); con(c, [(*p, 0) for p in E], ln, CON, .02, .02); con(c, [(*F[-1], 0), (*((F[-1] + E[-1]) / 2 - b.up * .5 * cm), 0), (*E[-1], 0)], ln, CON, .02, .02)


# ---- the tail coat -------------------------------------------------------------------------------------------------------


def toward(b, side):
    """How far this forearm points at us: 1 = straight into the camera, 0 = across the picture, -1 = away from us."""
    E, W = (np.asarray(b.J3[side + k], float) for k in (' elbow', ' wrist')); return float((b.far(E) - b.far(W)) / np.linalg.norm(W - E))


def at_us(b, side): return toward(b, side) > getattr(b, 'open_at', .50)                                                                       # 30 degrees and more out of the picture: we look into the mouth of the sleeve, and the hand comes out in front of the cuff. b.open_at: another limit for a whole shot, so that the cuff does not change its drawing in the middle of a gesture


def bent_back(b, side):
    """Is the hand bent so far at the wrist (more than 55 degrees in the picture) that its fingers come back over the cuff, on our side of it? A fist on the hip, a chin in the hand."""
    if 'hands' not in b.d or side + ' hand' not in b.d['hands']: return False
    a = math.radians(b.hand_turn(side)); h = np.array([math.sin(a), -math.cos(a)]); f = unit(b.J[side + ' wrist'] - b.J[side + ' elbow']); H = b.d['hands'][side + ' hand']; W = np.array(H['wrist'], float); return float(h @ f) < math.cos(math.radians(55)) and b.far(W + .08 * np.array(H['fingers'], float)) < b.far(W) + .03


def in_front(c, b, side, draw):
    """The hand drawn after its cuff: the piece of the wrist that is still inside the linen stays hidden."""
    P = getattr(b, 'linen_of', None)                                                                                   # the palette of the coat (shot files put their own in_front here, so its form stays)
    if P is not None and new('whole'):                                                                                  # the near lip of the linen runs across the wrist in one curve, and it has its line: without it the skin ended in a straight cut
        A, D = b.limb(side + ' arm', 1.6, 1.96, off=.012, n=10); F = np.asarray(b.front(side + ' arm', 1.985, .012), float)[:, :2]; F = F if np.hypot(*(F[0] - A[-1])) < np.hypot(*(F[0] - D[-1])) else F[::-1]
        c.save(); c.clipPath(polygon(np.concatenate([A, F, D[::-1]])), skia.ClipOp.kDifference, True); draw(side); c.restore(); inn(c, [(*p, 0) for p in F[::3]] + [(*F[-1], 0)], P['linen_'], INN, .02, .02); return
    A, D = b.limb(side + ' arm', 1.6, 1.985, off=.012, n=10); c.save(); c.clipPath(polygon(np.concatenate([A, D[::-1]])), skia.ClipOp.kDifference, True); draw(side); c.restore()


def wrist_limb(b, side, t0=None):
    """The last piece of the forearm for the hand to grow on. t0: where it begins; without it 1.86, and 1.70 where the forearm points at us and we look into the mouth of the sleeve.
    Who names t0 has a lace or a band there: a longer piece came out behind it on the sleeve, with its straight end."""
    return tuple(sparse(K, 16) for K in b.limb(side + ' arm', (1.70 if new('whole') else 1.93) if at_us(b, side) and not (t0 and new('lacecuff')) else t0 or 1.86, 1.97, thin=lambda t: .76 if slim_() else .88, n=6))


STARTS = None                                                                                                       # rulers/look.py puts a list here: every forearm that is painted over the body, and how much of its beginning lies on the body


def stops(q):
    """For the rulers: a sleeve that ends at the elbow, because its forearm is said to go behind the back. end: that end in the drawing. on: does it lie on the body (then one sees it stop there), and does the model really have the hand behind the back? Once an arm hung down in the model and stopped at the elbow in the drawing."""
    b = q.b; end = (np.asarray(q.outer[-1], float) + np.asarray(q.inner[-1], float)) / 2; L, R_ = zip(*(b.ends('trunk', t, .012) for t in np.linspace(.92, .02, 19))); T = polygon(np.concatenate([np.array(L), np.array(R_)[::-1]])); m = 1.5 * q.cm * hangs(b, q.side)
    J, H = b.J3, (b.J3['left hip'] + b.J3['right hip']) / 2; r = J['right hip'] - J['left hip']; f = np.cross(J['spine top'] - H, r); f = f / np.linalg.norm(f); w = float((J[q.side + ' wrist'] - (H + (J['spine top'] - H) * .3)) @ f)
    return dict(b=b, side=q.side, inside=0., near=hangs(b, q.side) > 0, end=end, on=bool(T.contains(*map(float, end - b.rt * m)) and T.contains(*map(float, end + b.rt * m))), back=w)


def forearm(c, b, P, q, m='coat', dark=0.):
    """The lower half of a sleeve that comes round in front of the body. q: the whole Sleeve; its upper half lies behind."""
    if STARTS is not None: STARTS.append(dict(b=b, side=q.side, inside=starts_inside(b, q) if elbow_behind(b, q) else 0.))
    lit, sh, dk, ln = cloth(P, m); A, D = b.limb(q.kind, .94, q.t1 - .10, off=q.off, n=20); A, D = (sparse(K, max(5, 3.2 * q.cm)) for K in (A, D)); S = path(R0([(*A[0], 1)] + [(*p, 0) for p in A[1:-1]] + [(*A[-1], 1), (*D[-1], 1)] + [(*p, 0) for p in D[1:-1][::-1]] + [(*D[0], 1)])); e = polygon(hull_line([b.at(b.ring(q.kind, t, q.off(t))[0]) for t in (.93, .97, 1., 1.04)])); S = together(S, e); c.drawPath(S, paint(lit))
    with inside(c, S): area(c, b.shadow(q.kind, .92, q.t1 + .05, q.off, spikes=((1.12, .22),), least=.24, n=7), sh)
    con(c, [(*p, 0) for p in A], ln, CON, .12, .02); con(c, [(*p, 0) for p in D], ln, CON, .12, .02)
    if new('whole'):                                                                                                    # one crease out of the crook towards the elbow, not two that close to the end of a tube
        I = np.array([q.bent(t, 0) for t in np.linspace(.98, 1.7, 40)]); U_ = polygon(np.concatenate([(lambda e: e[0])(b.limb(q.kind, .30, 1., off=q.off, n=14)), b.limb(q.kind, .30, 1., off=q.off, n=14)[1][::-1]])); on = [k for k, p in enumerate(I) if U_.contains(*map(float, p))]; k = min(len(I) - 1, on[-1] + 1) if on else 0; p, E = I[k], b.J[q.side + ' elbow']; w = float(np.hypot(*(q.bent(1.1, 1) - q.bent(1.1, 0)))); v = unit(E - p); e = p + v * min(.42 * w, .8 * float(np.hypot(*(E - p)))); n = np.array([-v[1], v[0]]); n = n if n @ (q.bent(1.4, .5) - q.bent(1., .5)) > 0 else -n
        with inside(c, S): fold(c, [p, (p + e) / 2 + n * .05 * w, e], ln, sh, .9 * q.cm, 1 if n @ np.array([-v[1], v[0]]) > 0 else -1, .02, .75)
        return
    [inn(c, [(*q.bent(t0, .06), 0), (*q.bent(t1, f * .6), 0), (*q.bent(t2, f), 0)], ln, INN, .05, .8) for t0, t1, t2, f in ((1.02, 1.06, 1.16, .7), (1.05, 1.18, 1.34, .5))]


def plain_cuff(c, b, P, q, t0=1.70, t1=1.90, wide=.07):
    """A turned-up cuff with two buttons, linen below it."""
    lit, sh, dk, ln = cloth(P, 'coat'); p = q.at; e = unit(p(t1, .5) - p(t0, .5)) * .8 * q.cm; L = [(*p(t1 - .02, .02), 1), (*p(t1 - .02, .98), 1), (*p(1.985, 1.06), 0), (*(p(2.0, .72) + e * .5), 1), (*p(1.99, .5), 0), (*(p(2.0, .26) + e * .5), 1), (*p(1.985, -.06), 0)]; area(c, L, P['linen'])
    with inside(c, R0(L)): area(c, b.shadow(q.kind, t1 - .1, 2., .02, least=.4), P['linen2'])
    con(c, L, P['linen_'], INN, .02, .02, closed=True); K = [(*p(t0, -wide), 1), (*p((t0 + t1) / 2, -wide * .8), 0), (*p(t1, -wide), 1), (*(p(t1, .5) + e), 0), (*p(t1, 1 + wide), 1), (*p((t0 + t1) / 2, 1 + wide * .8), 0), (*p(t0, 1 + wide), 1), (*(p(t0, .5) + e), 0)]; area(c, K, lit)
    with inside(c, R0(K)): area(c, b.shadow(q.kind, t0 - .05, t1 + .05, .03, least=.28), sh)
    con(c, K, ln, CON, 0, 0, closed=True)
    two = (t0 + .088, t1 - .046); gap = float(np.hypot(*(p(two[0], .30) - p(two[1], .30)))); two = two if getattr(b, 'buttons_', 0) == 2 or gap > 2.1 * q.cm else (t0 + .10,)      # b.buttons_ = 2: two in every picture of a shot, or one of them comes and goes with the turn of the arm
    for t in two: x, y = p(t, .30); r = min(.8 * q.cm, gap * .40) if len(two) > 1 else .8 * q.cm; c.drawPath(oval(x, y, r, r), paint(P['brass_'])); c.drawPath(oval(x - .08 * q.cm, y - .08 * q.cm, r * .74, r * .74), paint(P['brass']))


# How a tail coat sits on somebody: places of the bust picture (units of the head). seats: where the shoulder line leaves the collar, near and far; edge: upper corners of the trunk, far and near; dusk: where the shadow begins; neckcloth(c, P, B): collar, cravat and what sits on the lapel, or None;
# strain: folds of a waistcoat that is too tight; slim: the far front goes down to the waist like the near one (over a big belly it cannot). figures.gentleman gives it the neckcloth of cravat.py.
FIT = dict(bust=dict(neck_=(28, 118), cut=((-4, 236), (-112, 240), (196, 242))), seats=((126, 202), (-58, 210)), edge=((-42, 204), (98, 188)), dusk=((112, 196), (108, 250)), neckcloth=None, strain=False, brass='gold', slim=True)


def seats_(b, w_, near, far_):
    """Where the two shoulder lines begin: at the edges of the collar, if this coat has one of the new kind (units of the head), else at places of the chest."""
    U, B, *_ = bust(b, **w_['bust']); k = w_.get('collar_'); return {near: U(*k[0]), far_: U(*k[1])} if k else {near: B(*w_['seats'][0]), far_: B(*w_['seats'][1])}


def open_cuff(c, b, P, q, t0=1.70, t1=1.90):
    """The cuff of a forearm that points at us. Everything is drawn BEFORE the hand: the turned-up cloth, its dark mouth, the linen in it and the mouth of the linen."""
    lit, sh, dk, ln = cloth(P, 'coat'); R = lambda t, off: b.at(b.ring(q.kind, t, q.off(t) + off)[0]); tube = lambda *K: polygon(hull_line([R(*k) for k in K])); band = tube((t0, .010), ((t0 + t1) / 2, .012), (t1, .012)); mouth = polygon(R(t1, .012)); lin = tube((t1 - .02, .000), (1.965, .003)); end = polygon(R(1.965, .001))
    c.drawPath(band, paint(lit))
    with inside(c, band): area(c, b.shadow(q.kind, t0 - .05, t1 + .05, .03, least=.28), sh)
    c.drawPath(mouth, paint(dk)); edge = lambda p, col, w: c.drawPath(p, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, Color=paint(col).getColor(), StrokeJoin=skia.Paint.kRound_Join)); edge(mouth, ln, INN); edge(band, ln, CON)
    c.drawPath(lin, paint(P['linen']))
    with inside(c, lin): area(c, b.shadow(q.kind, t1 - .1, 2., .02, least=.4), P['linen2'])
    c.drawPath(end, paint(P['linen2'])); A, D = b.limb(q.kind, 1.5, 1.975, thin=lambda t: .88, n=14)
    if new('whole'): edge(end, P['linen_'], INN * .8); edge(lin, P['linen_'], INN); return                                  # the hand brings its own wrist (out_of_mouth)
    with inside(c, end): c.drawPath(polygon(np.concatenate([A, D[::-1]])), paint(P['skin2'])); inn(c, [(*p, 0) for p in A], P['skin_'], INN, .02, .02); inn(c, [(*p, 0) for p in D], P['skin_'], INN, .02, .02)      # the wrist has no beginning: it comes out of the dark
    edge(end, P['linen_'], INN * .8); edge(lin, P['linen_'], INN)


def out_of_mouth(c, b, P, q, hands):
    """The hand of an arm that points at us: its wrist comes out of the mouth of the linen, whose near lip lies before it, and the first bit of it lies in the shadow of the cuff: one shape with one edge, instead of a patch over the joint."""
    if not new('whole'): hands(q.side); return
    R = lambda t, off: b.at(b.ring(q.kind, t, q.off(t) + off)[0]); end = polygon(R(1.965, .001)); d = b.axis(q.kind, 1.9) * 1.5 * q.cm; A, D = b.limb(q.kind, 1.35, 1.965, off=.006, n=12); wall = pen.minus(polygon(np.concatenate([A, D[::-1]])), end)      # only the strip of the forearm: a hand that is bent over beside the cuff lies before it
    c.save(); c.clipPath(wall, skia.ClipOp.kDifference, True); hands(q.side); A, D = b.limb(q.kind, 1.86, 2.06, thin=lambda t: .80, n=8); c.clipPath(polygon(np.concatenate([A, D[::-1]])), skia.ClipOp.kIntersect, True); c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kDarken)); c.drawPath(end, paint(P['skin2'])); c.drawPath(moved(end, *map(float, d)), paint(P['skin2'])); c.restore(); c.restore()


def seam(c, b, P, side):
    """Where the drawn hand begins on the wrist, two edges lie on each other and a thin light line shines through: the last piece of the wrist once more over it, in the shadow of the cuff."""
    if new('whole'): return
    A, D = (np.asarray(K, float) for K in wrist_limb(b, side)[:2]); e = unit(D[0] - A[0]) * CON * .5; c.drawPath(polygon(np.concatenate([A + e, (D - e)[::-1]])), paint(P['skin2']))


def far_seat(b, side, N):
    """Where the line of the far shoulder begins: 3 cm behind the edge of the collar, and as high as the shoulder if that is lifted. Begun at the edge itself it stood off from the cloth like a thorn as soon as he leaned away from us (from 3 degrees on), and ran down in front of the lapel when this shoulder went up (trunk of one shot in 91 small steps). A shoulder that lies further in than the edge is hidden by collar and neck: nothing is lifted then (bent 31 degrees forward: it stood 10 cm higher than the edge and cloth without a line looked out over the collar)."""
    q = Sleeve(b, side, N, 1.04); N = np.asarray(N, float); o = hangs(b, side); in_, up = -o * float((q.cap[0] - N) @ b.rt) / q.cm, float((q.cap[0] - N) @ b.up) / q.cm; return N - b.rt * o * 3.0 * q.cm + b.up * float(np.clip((3.0 - in_) / 2.5, 0, 1) * np.clip(up + 1.0, 0, 4.5)) * q.cm


def as_drawn(K):
    """The points of a line as the pen draws it: cloth that shall end exactly at that line."""
    from pen import line; return [(*p, 1) for p in np.asarray(line(K, step=2.), float)[:, :2][::3]]


def meets(q, a=None, back=False):
    """Under a sleeve the body of a coat ends on a nearly straight line with a belly of 1.6 cm. That is enough as long as this line lies under the sleeve. When somebody bows, the armhole bulges out into the sleeve, further than that line, and the bright door shone through the coat beside the lapel: there the body follows the armhole itself, .9 cm further in under the sleeve. Which side that is the sleeve's own shape says: asked of a direction, lifted arms were cut open. a: another place for the armpit; back: an arm behind the body, nothing is sewn to it from the front."""
    a = q.armpit if a is None else np.asarray(a, float); o = q.into; m = (q.cap[0] + a) / 2; out = float((np.asarray(q.hole[1][:2], float) - m) @ o) / q.cm; old = [(*q.cap[0], 1), (*(m + o * 1.6 * q.cm), 0), (*(a + o * .8 * q.cm), 1)]
    if back or not new('meets') or abs(out) <= .7: return old
    from pen import line
    shape = path(q.shape); under = lambda P: np.array([shape.contains(*map(float, p)) for p in P]); L = np.asarray(line(old, step=1.5), float)[:, :2]; k = len(L)
    if under(L[int(k * .15):max(int(k * .85), int(k * .15) + 1)]).mean() > .9: return old                                  # the body reaches under the sleeve already
    H = whole.even(np.asarray(line(q.hole, step=1.5), float)[:, :2], q.cm); t = np.gradient(H, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1) / np.maximum(1e-6, np.hypot(*t.T))[:, None] * .9 * q.cm; n = n if under(H + n).sum() >= under(H - n).sum() else -n; i = np.arange(len(H)); return [(*q.cap[0], 1)] + [(*p, 1) for p in (H + n)[(i >= max(1, len(H) // 10)) & (i <= len(H) - 2)]] + [(*(a + o * .8 * q.cm), 1)]      # square to the curve: near the armpit it runs almost along the sleeve, and moved along the sleeve it stayed where it was


def shoulder(q):
    """The points of the drawn shoulder line from the round of the sleeve back to the collar: cloth filled up to a straight line stands out over it when an arm is raised."""
    from pen import line
    K = np.asarray(line(q.line(), step=2.), float)[:, :2]; i = int(np.argmin(np.hypot(*(K - q.cap[0]).T))); return [(*p, 1) for p in K[:i][::-1][::4]] + [(*K[0], 1)]


def arms_behind(c, b, P, back, fit=None):
    """The arms that somebody holds behind the back. Whose legs are seen calls this BEFORE the legs: else forearm and cuff lie over the hips. b.hide_far: the far one is not drawn at all."""
    w_ = fit or FIT; ln = cloth(P, 'coat')[3]; B = bust(b, **w_['bust'])[1]; near, far_ = sorted(('left', 'right'), key=lambda s: -hangs(b, s)); seat = seats_(b, w_, near, far_); b.behind_done = True
    if new('sewn') and new('whole'): seat = dict(seat, **{far_: far_seat(b, far_, seat[far_])})                                # the same seat as in the coat: the shoulder is one stroke from there on, and with another one the dark cloth of this arm looked out beyond the line
    for s in [s for s in back if not (s == far_ and getattr(b, 'hide_far', 0))]: q = Sleeve(b, s, seat[s], 1.88); q.paint(c, P, dark=1, folds=False); con(c, [(*p, 0) for p in q.outer], ln, CON, .02, .02); con(c, [(*p, 0) for p in q.inner], ln, CON, .02, .02); s == near and plain_cuff(c, b, P, q)


def seat_of(b):
    """Hips and thighs as one shape: what an arm behind the back passes behind."""
    E = [b.ends('trunk', t, .008) for t in np.linspace(.50, -.18, 9)]; S = polygon(np.array([e[0] for e in E] + [e[1] for e in E[::-1]]))
    for s in ('left', 'right'):
        try: A, D = b.limb(s + ' leg', .04, .95, off=.012, n=16); S = together(S, polygon(np.concatenate([A, D[::-1]])))
        except Exception: pass
    return S


def beyond(b, s):
    """The far arm hangs at the far side of a turned body: elbow and wrist lie further from us than the edge of the body, so the whole sleeve belongs behind the coat."""
    to = unit3_(np.asarray(b.c['at'], float) - b.J3['spine top']); m = (b.J3['spine top'] + (b.J3['left hip'] + b.J3['right hip']) / 2) / 2
    return all((b.J3[s + j] - m) @ to < -.02 for j in (' elbow', ' wrist'))


def starts_inside(b, q):
    """How much of the edge with which forearm() begins lies on the body (0 to 1)? There an arm cannot come out: it comes round the side of a body, never through it."""
    A, D = b.limb(q.kind, .94, q.t1 - .10, off=q.off, n=20); T = np.linspace(.40, .86, 24); E = [b.ends('trunk', t, .022) for t in T]; tr = polygon(np.array([e[0] for e in E] + [e[1] for e in E][::-1]))
    return float(np.mean([tr.contains(*map(float, p)) for p in np.linspace(np.asarray(A[0], float)[:2], np.asarray(D[0], float)[:2], 21)]))


def elbow_behind(b, q):
    """Does this elbow lie behind the middle of the body? Then the upper arm is covered by the body, and one sees where the forearm begins."""
    to = unit3_(np.asarray(b.c['at'], float) - b.J3['spine top']); m = (b.J3['spine top'] + (b.J3['left hip'] + b.J3['right hip']) / 2) / 2; return float((b.J3[q.side + ' elbow'] - m) @ to) < 0


def hangs_beside(b, q):
    """The far arm hangs beside the body: the elbow behind its middle, the hand hardly in front of it, and the forearm would begin on the waistcoat. Then the body is painted over the whole arm."""
    to = unit3_(np.asarray(b.c['at'], float) - b.J3['spine top']); m = (b.J3['spine top'] + (b.J3['left hip'] + b.J3['right hip']) / 2) / 2; e, w = (float((b.J3[q.side + j] - m) @ to) for j in (' elbow', ' wrist'))
    return e < 0 and w < .05 and starts_inside(b, q) > .3


def unit3_(v): return v / max(1e-9, float(np.linalg.norm(v)))


def tail_coat(c, b, P, hands=None, over=None, low=-.14, waist=.47, fit=None, back=()):
    """Open over a pale waistcoat, cut straight at the waist, the skirts behind; broad lapels; collar and neckcloth come with the fit. hands(side) draws a hand, before its cuff. over: {'left': True}: this forearm lies before the body. fit: how the coat sits on this person (FIT). back: arms that go behind the back."""
    w_ = fit or FIT; D0, D1 = w_['dusk']
    lit, sh, dk, ln = cloth(P, 'coat'); u = b.u; cm = b.m1 / 100; b.linen_of = P; U, B, *_ = bust(b, **w_['bust']); near, far_ = sorted(('left', 'right'), key=lambda s: -hangs(b, s)); on = lambda t, d, off=.024: b.on('trunk', t, -d if b.mirror else d, off); off = lambda t: .022 + max(0, .42 - t) * .03; tr = lambda t, f: (lambda e: e[0] * (1 - f) + e[1] * f)(b.ends('trunk', t, off(t)))
    seat = seats_(b, w_, near, far_); foot = seat[far_] - b.rt * hangs(b, far_) * 3 * cm; seat[far_] = far_seat(b, far_, seat[far_]); arm = {s: Sleeve(b, s, seat[s], 1.05 if s in back else 1.90) for s in (near, far_)}; NL, NR = B(*w_['edge'][0]), B(*w_['edge'][1])
    if new('whole') and back and not getattr(b, 'behind_done', 0): c.save(); c.clipPath(seat_of(b), skia.ClipOp.kDifference, True); arms_behind(c, b, P, back, fit); c.restore()      # the hips are there already, and the arm lies behind them
    else: getattr(b, 'behind_done', 0) or arms_behind(c, b, P, back, fit)
    b.behind_done = False
    out_ = far_ not in back and arm[far_].crook()[1] < 45 and ((tr(.66, 0) - b.J[far_ + ' elbow']) @ b.rt > 2 * cm); gone = far_ not in back and w_['slim'] and new('slimvest') and beyond(b, far_); by_ = not gone and not out_ and far_ not in back and new('whole') and hangs_beside(b, arm[far_]); gone = gone or by_; up_ = arm[far_] if out_ or gone else Sleeve(b, far_, seat[far_], 1.04)
    if by_: hands and hands(far_); up_.paint(c, P); [con(c, [(*p, 0) for p in K_], ln, CON, .02, .02) for K_ in (up_.outer, up_.inner)]; plain_cuff(c, b, P, up_)
    elif gone: hands and hands(far_); up_.paint(c, P, dark=1, folds=False); [con(c, [(*p, 0) for p in K_], ln, CON, .02, .02) for K_ in (up_.outer, up_.inner)]; plain_cuff(c, b, P, up_)      # hangs behind the body: in shadow, without folds, and nothing of it is drawn over the coat later. The hand comes before its cuff
    else: up_.paint(c, P)      # out_: the far arm is stretched out beside the body: one sleeve in one piece
    T = [.83, .77, .70, .63, .56, .50, waist - .02]; Lx, Rx = [tr(t, 0) for t in T], [tr(t, 1) for t in T]; under = lambda q: meets(q, None, q.side in back)
    hem = [(*on(waist - .015 - k, d), 0) for d, k in ((24, 0), (45, .004), (70, .03), (95, .085))] + [(*b.ends('trunk', waist - .10, off(waist))[1], 1)]; K = [(*NL, 1)] + under(arm[far_]) + [(*p, 0) for p in Lx] + [(*tr(.40, 0), 1), (*tr(.40, 1), 1)] + [(*p, 0) for p in Rx[::-1]] + under(arm[near])[::-1] + [(*NR, 1)]; trunk = path(R0(K)); form = [(*B(*D0), 1), (*B(*D1), 0)] + b.shadow('trunk', .86, .36, off, spikes=((.62, .13),), n=8, level=.04, most=.5, least=.22) + [(*(B(*D0) + b.rt * 70 * cm), 1)]
    if real(): form = b.shadow('trunk', .86, .36, off, spikes=((.62, .10),), n=8, level=-.30, most=.24, least=.10)
    N = [on(t, d) for t, d in ((.95, 9), (.86, 13), (.77, 15), (.68, 18), (.59, 21), (waist - .015, 25))]; F = [on(t, d) for t, d in ((.95, -12), (.86, -21), (.77, -29), (.69, -40))] + [tr(.635, .07), tr(.60, 0)]; v0, v1, v2, v3 = cloth(P, 'vest')
    slim = w_['slim']; lim = lambda t, d: on(t, max(d, far_deg(b, t) + 5)); FT = ((.95, -12), (.86, -15), (.77, -17), (.68, -19), (.59, -22), (waist - .015, -26)); F = [lim(*q) for q in FT] if slim else F
    if not slim and new('farlap'):      # below the chest the far front runs along the far side of the body, narrower and narrower, until the belly hides it. The angles alone went 3 cm back inwards there or lay outside the body, and the lapel crossed the edge: a knot beside the waistcoat
        o_ = -hangs(b, far_); E_ = np.array([tr(t, 0)[:2] for t in np.linspace(.97, .56, 42)], float); Y_, X_ = E_ @ b.up, E_ @ b.rt * o_; i_ = np.argsort(Y_); ins = lambda p: (float(np.asarray(p[:2], float) @ b.rt) * o_ - float(np.interp(np.asarray(p[:2], float) @ b.up, Y_[i_], X_[i_]))) / cm; put = lambda p, w: np.asarray(p[:2], float) + b.rt * o_ * (w - ins(p)) * cm      # how many cm inside the far side of the body
        w1 = max(4.2, ins(F[1])); w2 = float(np.clip(ins(F[2]), 2.4, w1)); w3 = float(np.clip(ins(F[3]), .66 * w2, .9 * w2)); w4 = float(np.clip(ins(F[4]), .30 * w3, .55 * w3)); F = [F[0], put(F[1], w1), put(F[2], w2), put(F[3], w3), put(F[4], w4), F[5]]
        def outer_(p): q = sorted(((float(np.asarray(f[:2], float) @ b.up), ins(f)) for f in F)); w = float(np.interp(np.asarray(p[:2], float) @ b.up, *zip(*q))); w = min(max(0., ins(p)), max(0., w - 4.)); return put(p, 0. if w < 1.4 else w)      # the outer edge of the lapel: 4 cm beside the front edge, or it is the side of the body itself
    lower_ = lambda s, K: [p for p in K if (arm[s].armpit - np.asarray(p, float)) @ b.up > 1.0 * cm] or list(K[-2:])
    def shows(s, K):      # does the straight cut of the side look out anywhere: beyond the drawn line and not covered by the sleeve? Then the cloth ends at the line. Under a sleeve that lies against the body it stays as it was, else a slit opens between the two
        q, o = arm[s], hangs(b, s); body = path(R0(under(q) + as_drawn([(*q.armpit, 0)] + [(*p, 0) for p in lower_(s, K)]) + [(*tr(.45, .5), 1), (*tr(.92, .5), 1)])); over = (up_ if s == far_ else q).shape
        return 6 * sum(not body.contains(*map(float, np.array(p[:2]) - b.rt * o * .5 * cm)) and not over.contains(float(p[0]), float(p[1])) for p in as_drawn([(*p, 0) for p in K])) > 1.5 * cm
    def lifted(s):      # the underside of the upper arm, 6 cm below the armpit, stands off the side of the body
        q, o = arm[s], hangs(b, s); I = np.array(q.inner, float); I = I[:int(np.argmin(np.hypot(*(I - b.J[s + ' elbow']).T))) + 1]; E = np.array([tr(t, 0 if o < 0 else 1) for t in np.linspace(.50, .92, 43)]); y = q.armpit @ b.up - 6 * cm; x = lambda Q: o * float(Q[int(np.argmin(abs(Q @ b.up - y)))] @ b.rt); return q.raised or x(I) - x(E) > 1.5 * cm
    trim = {far_: lifted(far_), near: lifted(near) or shows(near, Rx)}      # a far arm that hangs behind the chest leaves the edge of the chest to be seen, which has its own line
    def rim(s, K):      # the edge of the body: the points of the drawn line from the armpit down, above it (a lifted arm) not further out than the armpit
        if not trim[s]: return [(*p, 1) for p in K]
        o, low = hangs(b, s), lower_(s, K); return [(*(p - b.rt * o * max(0., float((p - arm[s].armpit) @ b.rt) * o)), 1) for p in K if not any(p is q for q in low)] + as_drawn([(*arm[s].armpit, 0)] + [(*p, 0) for p in low])
    area(c, rim(far_, Lx) + rim(near, Rx)[::-1], dk)                                                         # the inside of the coat, wherever waistcoat and coat leave a gap
    # waistcoat: round over the belly, the buttons strain
    vl = [b.ends('trunk', t, .012)[0] for t in (waist, waist - .03, waist - .06)]; ve = [(*(N[0] + b.up * 4 * cm + b.rt * 4 * cm), 1), (*(N[3] + b.rt * 8 * cm), 1), (*(on(waist - .02, 60, .014)), 1), (*on(waist - .065, 60, .014), 1), (*on(waist - .075, 30, .014), 0), (*on(waist - .09, 6, .014), 1), (*on(waist - .07, 0, .014), 1), (*on(waist - .09, -8, .014), 1), (*on(waist - .075, -34, .014), 0), (*vl[2], 1), (*vl[0], 0), (*(F[3] - b.rt * 8 * cm), 1), (*(F[0] + b.up * 4 * cm - b.rt * 4 * cm), 1)]
    if new('whole'): ve = ve[:2] + [(*b.ends('trunk', waist - .02, .012)[1], 1)] + as_drawn([(*b.ends('trunk', waist - .055, .013)[1], 0)] + [(*on(waist - .065, 60, .014), 0), (*on(waist - .075, 30, .014), 0), (*on(waist - .09, 6, .014), 1), (*on(waist - .07, 0, .014), 1), (*on(waist - .09, -8, .014), 1), (*on(waist - .075, -34, .014), 0), (*vl[2], 0)]) + as_drawn([(*p, 0) for p in (tr(.60, .01), *vl)])[::-1] + ve[-2:]      # its lower edge is the line that is drawn there
    side_ = [(*on(waist - .02, d, .012), 0) for d in (55, 75, 95)] + [(*b.ends('trunk', waist - .02, .012)[1], 1), (*b.ends('trunk', waist - .065, .012)[1], 1)] + [(*on(waist - .065, d, .012), 0) for d in (95, 75, 55)]; new('whole') or area(c, side_, v1); body_ = path(R0([(*NL, 1)] + under(arm[far_]) + [(*b.ends('trunk', t, .013)[0], 0) for t in np.linspace(.66, waist - .10, 8)] + ([(*b.ends('trunk', waist - .24, .02)[i], 1) for i in (0, 1)] if new('whole') else []) + [(*b.ends('trunk', waist - .10, .013)[1], 1), (*B(200, 230), 1), (*NR, 1)])); ve = pen.common(path(R0(ve)), body_) if new('whole') else skia.Op(path(R0(ve)), body_, skia.PathOp.kIntersect_PathOp) or path(R0(ve)); c.drawPath(ve, paint(v0))      # the limit reached only to waist - .10 and cut the waistcoat off above its own line
    with inside(c, ve):
        strip_ = [(*p, 0) for p in N] + [(*(p - b.rt * (3.0 + .3 * i) * cm), 0) for i, p in list(enumerate(N))[::-1]]; whole.shade(c, [form, strip_], v1) if new('whole') else (area(c, form, v1), area(c, strip_, v1))
        mid = lambda t: on(t, -4.5, .016)
        if new('vest'):                                                                                                   # each strained button sends out one long and one short fold, never two alike
            for t, s_, k, up_1, up_2 in ((.72, 1, .70, 2.6, .9), (.72, -1, .45, 1.8, .4), (.64, -1, .95, 1.5, -.9), (.64, 1, .62, .5, -1.5), (.56, 1, 1.0, -.4, -2.6), (.56, -1, .55, -1.2, -2.8)) if w_['strain'] else ():
                m_ = mid(t); q = lambda x, y: m_ + b.rt * s_ * x * k * cm + b.up * y * cm
                area(c, [(*q(1.1, .1), 1), (*q(4.6, up_1 * .30), 0), (*q(8.6, up_1), 1), (*q(5.0, up_1 * .30 - 1.25), 0), (*q(1.3, -.5), 1)], v1); inn(c, [(*q(1.1, .1), 0), (*q(4.6, up_1 * .30), 0), (*q(8.6, up_1), 0)], v3, INN, .04, .85); inn(c, [(*q(1.0, -.5), 0), (*q(2.6, up_2 * .4 - .3), 0), (*q(4.4, up_2), 0)], v3, INN * .85, .04, .85)
        for t, s_, k in ((.72, 1, .65), (.64, -1, 1.), (.64, 1, .8), (.56, -1, .6), (.56, 1, 1.05)) if w_['strain'] and not new('vest') else ():
            m_ = mid(t); h = np.interp(t, [.56, .64, .72], [-1.5, .5, 1.7]); q = lambda x, y: m_ + b.rt * s_ * x * k * cm + b.up * y * cm
            area(c, [(*q(1, 0), 1), (*q(5.5, h * .35 - .2), 0), (*q(10.5, h), 1), (*q(5.5, h * .35 - 1.3), 0)], v1); inn(c, [(*q(1, 0), 0), (*q(5.5, h * .35 - .3), 0), (*q(10.5, h), 0)], v3, INN, .05, .85)
        if new('vest') and (w_['strain'] or not new('slimvest')): e_ = [(.92, -2), (.80, -3.1), (.76, -.7), (.72, -3.1), (.68, -.5), (.64, -3.1), (.60, -.3), (.56, -3.1), (.52, -.7), (.48, -3.0), (waist - .08, -1.2)]; inn(c, [(*on(t, d_, .016), 0) for t, d_ in e_], v3, INN, .05, .05)      # between the buttons the edge gapes
        else: inn(c, [(*on(t, -2, .016), 0) for t in (.92, .80, .68, .56, waist - .08)], v3, INN, .05, .05)
    con(c, [(*b.ends('trunk', waist - .055, .013)[1], 0)] + [(*on(waist - .065, 60, .014), 0), (*on(waist - .075, 30, .014), 0), (*on(waist - .09, 6, .014), 1), (*on(waist - .07, 0, .014), 1), (*on(waist - .09, -8, .014), 1), (*on(waist - .075, -34, .014), 0), (*vl[2], 0)], v3, CON, .04, .04); con(c, [(*p, 0) for p in (tr(.60, .01), *vl)], v3, CON, .1, .04)
    for t in (.80, .72, .64, .56, .48): x, y = mid(t); r = .95 * cm; c.drawPath(oval(x, y, r, r), paint(v3)); c.drawPath(oval(x - .1 * cm, y - .1 * cm, r * .76, r * .76), paint(v0)); c.drawPath(oval(x + .1 * cm, y + .1 * cm, r * .4, r * .4), paint(v2))
    # the coat: two fronts
    Lc = list(Lx) if slim else [p for p, t in zip(Lx, T) if t > .60] + [tr(.60, 0)]; left = [(*NL, 1), (*foot, 1)] + shoulder(up_)[::-1] + under(arm[far_]) + (as_drawn([(*arm[far_].armpit, 0)] + [(*p, 0) for p in lower_(far_, Lc)])[1:] if trim[far_] else [(*p, 0) for p in Lc[:-1]]) + [(*Lc[-1], 1)] + ([(*((np.array(Lc[-1]) + F[-1]) / 2 - b.up * .5 * cm), 0)] if slim else []) + [(*p, 0) for p in F[::-1]]; left[len(left) - len(F)] = (*F[-1], 1); right = [(*NR, 1)] + [(*p, 0) for p in N[:-1]] + [(*N[-1], 1)] + hem[1:] + (as_drawn([(*arm[near].armpit, 0)] + [(*p, 0) for p in lower_(near, Rx)] + [(*hem[-1][:2], 0)])[::-1] if trim[near] else [(*p, 0) for p in Rx[::-1][0 if new('whole') else 1:]]) + under(arm[near])[::-1] + shoulder(arm[near]); lower = lower_      # the edge of the body begins under the armpit of a lifted arm; a point above it made a hook
    for S in (left, right):
        area(c, S, lit)
        with inside(c, R0(S)): c.drawPath(whole.looks_out(path(R0(form)), arm[near].shape, 18 * cm * cm), paint(sh)) if new('whole') else area(c, form, sh); area(c, [(*tr(.84, 1.0), 1), (*tr(.76, .88), 0), (*tr(.66, .94), 0), (*tr(.58, .86), 1), (*tr(.50, .95), 0), (*tr(.45, 1.2), 1), (*tr(.8, 1.3), 1)], dk, 0 if calm(b) or real() else .8)
    A = arm[near].armpit
    if real():                                                                                                      # the cloth of the chest is pulled from the armpit: a fan of three, long, short, middle
        with inside(c, R0(right)):
            for y, t1_, d1, w_x in (((1.6, .87, 35, .9), (-.6, .765, 40, 1.5)) if w_['slim'] and new('slimvest') else ((2.5, .845, 40, .9), (-1.5, .775, 37, 1.5), (-6.5, .70, 41, 1.1))): e = np.array(on(t1_, d1)[:2]); p = whole.under(A + b.up * y * cm + b.rt * 1.5 * cm, b.rt, cm, arm[near].shape, path(R0(right))) if new('whole') else A + b.up * y * cm + b.rt * 1.5 * cm; new('whole') and whole.free(p, e, arm[near].shape) < 5 * cm or fold(c, [p, (p + e) / 2 + b.up * 1.1 * cm, e], ln, sh, w_x * cm, 1 if b.mirror else -1)
    elif (b.J[near + ' elbow'] - b.J[near + ' shoulder']) @ b.up > -14 * cm:                                                # a raised arm pulls: one long pointed shadow from the armpit towards the lapel, and a crease
        with inside(c, R0(right)): area(c, [(*(A + b.rt * 4 * cm + b.up * 3 * cm), 1), (*((A + np.array(on(.735, 32)[:2])) / 2 + b.up * 1.2 * cm), 0), (*on(.735, 32), 1), (*((A + np.array(on(.735, 32)[:2])) / 2 - b.up * 4 * cm), 0), (*(A - b.up * 11 * cm + b.rt * 3 * cm), 1)], sh); inn(c, [(*(A - b.up * 1 * cm), 0), (*((A + np.array(on(.76, 36)[:2])) / 2 + b.up * 2.4 * cm), 0), (*on(.785, 35), 0)], ln, INN, .05, .8)
    slim and con(c, [(*Lc[-1], 0), (*((np.array(Lc[-1]) + F[-1]) / 2 - b.up * .5 * cm), 0), (*F[-1], 0)], ln, CON, .02, .02)
    con(c, [(*p, 0) for p in F[::-1]] , ln, CON, .02, .1); con(c, [(*N[-1], 0)] + hem[1:], ln, CON, .02, .02); con(c, [(*arm[far_].armpit, 0)] + [(*p, 0) for p in lower(far_, Lc)], ln, CON, .1, .02); con(c, [(*arm[near].armpit, 0)] + [(*p, 0) for p in lower(near, Rx)] + [(*hem[-1][:2], 0)], ln, CON, .1, .02)
    # lapels
    fl = [(*(F[0] + b.up * 5 * cm), 1), (*(on(.92, -30)), 1), (*on(.88, -34), 0), (*on(.82, -43), 0), (*tr(.74, .04), 0), (*tr(.68, .01), 0), (*F[4], 1), (*F[3], 0), (*F[2], 0), (*F[1], 0)]; nl = ([(*(N[0] - b.up * 2 * cm), 1), (*on(.90, 26), 1), (*on(.885, 41), 1), (*on(.80, 37), 0)] if w_.get('collar_') else [(*(N[0] + b.up * 5 * cm), 1), (*on(.95, 33), 1), (*on(.905, 29), 1), (*on(.915, 41), 1), (*on(.82, 36), 0)]) + [ (*on(.71, 31), 0), (*on(.62, 25.5), 0), (*N[4], 1), (*N[3], 0), (*N[2], 0), (*N[1], 0)]
    if not slim and new('farlap'): fl = fl[:3] + [(*outer_(p), 0) for p in fl[3:6]] + fl[6:]
    if slim: fl = [(*(F[0] + b.up * 5 * cm), 1)] + [(*lim(t, d), k) for t, d, k in ((.95, -30, 1), (.905, -27, 1), (.915, -36, 1), (.82, -34, 0), (.71, -30, 0), (.62, -26, 0))] + [(*F[4], 1), (*F[3], 0), (*F[2], 0), (*F[1], 0)]
    for S, cast_ in ((fl, -1), (nl, 1)):
        with inside(c, R0(left if cast_ < 0 else right)): c.drawPath(moved(path(R0(S)), 1.4 * cm, 1.8 * cm), paint(dk))
        area(c, S, lit)
        with inside(c, R0(S)): area(c, form, sh); cast_ > 0 and area(c, [(*(N[0] + b.up * 6 * cm - b.rt * 2 * cm), 1), (*(N[1] + b.rt * 3.2 * cm), 0), (*(N[2] + b.rt * 2.2 * cm), 0), (*(N[3] + b.rt * 2.6 * cm), 0), (*(N[4] + b.rt * .8 * cm), 1), (*(N[4] - b.rt * 5 * cm), 1), (*(N[0] - b.rt * 9 * cm), 1)], sh)
        con(c, S, ln, CON, 0, 0, closed=True)
    for t, d in ((.76, 44), (.66, 42), (.56, 38)): x, y = on(t, d); r = 1.35 * cm; c.drawPath(oval(x, y, r, r), paint(P[w_['brass'] + '_'])); c.drawPath(oval(x - .12 * cm, y - .12 * cm, r * .76, r * .76), paint(P[w_['brass']]))
    # shoulders, far arm in front, neck cloth, near arm
    low_part = path(R0(rim(far_, Lx) + [(*p, 1) for p in Rx[::-1]])); c.save(); [c.clipPath(q_, skia.ClipOp.kDifference, True) for q_ in (low_part, path(R0(fl)))]; con(c, up_.line(), ln, CON, .04, .02); gone or con(c, [(*p, 0) for p in up_.inner], ln, CON, .1, .02); c.restore(); up_.leave(up_.line())
    w_['neckcloth'] and w_['neckcloth'](c, P, B)
    if far_ not in back and not gone:
        if at_us(b, far_): out_ or forearm(c, b, P, arm[far_]); open_cuff(c, b, P, arm[far_]); hands and (out_of_mouth(c, b, P, arm[far_], hands), seam(c, b, P, far_))
        elif bent_back(b, far_): out_ or forearm(c, b, P, arm[far_]); plain_cuff(c, b, P, arm[far_]); hands and in_front(c, b, far_, hands)
        else: hands and hands(far_); out_ or forearm(c, b, P, arm[far_]); plain_cuff(c, b, P, arm[far_])
    us = near not in back and at_us(b, near); over_ = near not in back and not us and bent_back(b, near)                   # over_: the hand comes back over its own cuff
    q_ = arm[near]
    if near not in back: q_.behind(c, P); us or over_ or (hands and hands(near))
    q_.paint(c, P); q_.contour(c, ln)
    if us: open_cuff(c, b, P, arm[near]); hands and (out_of_mouth(c, b, P, arm[near], hands), seam(c, b, P, near))
    elif near not in back: plain_cuff(c, b, P, arm[near]); over_ and hands and in_front(c, b, near, hands)
    return arm
