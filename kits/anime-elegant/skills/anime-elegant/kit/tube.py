"""tube.py: the bare neck in three-quarter view as what it is, a tube that stands in the chest behind the pit and goes up into the skull. One construction for the posed bodies (wear.neck) and for the portraits (throat.py).

A neck may have every width and place right and still look wrong.
What a correct neck is (rulers/neckruler.py: real frames; E = middle of the eyes to the tip of the chin):
  the throat line leaves the jaw BEHIND the chin and goes straight down or a little back under the head; it never runs outwards. Ours ran outwards by 21 degrees in the middle of 47 necks.
  the near side leaves the head below the ear and goes down in one long easy curve that only gets wider. Ours came in by .14 E and went out again, a vase.
  the two sides are almost parallel, .6 to .8 E apart.
  on the far side the line of the shoulder comes out from BEHIND the neck, about .5 E below the chin: a corner, with the throat line running on a little below it. On the near side neck and shoulder are one line.
  one shadow with one edge, from under the chin down to the foot of the near side; no second lobe, no tooth of light.
In units of the chest: pit of the throat (20, 216), x to the near side, y down."""
import math
import numpy as np
WIDE, DEEP = .68, 205.                                                      # breadth of the neck in E; height at which the far shoulder comes out from behind it
LADY = (-23.6, 143.2, 101.0)                                                 # tip of the chin in the head's own units, and E: for a head of which nobody has said anything else
MODEL = {}                                                                   # whose head is on this body: {name in people.PEOPLE: the model of the head (a list of numbers like face34.WOMAN)}. figures.py fills it in; the neck begins behind THIS chin


def head(who):
    """(x, y of the tip of the chin, E) of the head that this person wears, in units of the head."""
    m = MODEL.get(who)
    if m is None: return LADY
    from pen import row
    u = lambda x, y: (x * .236 - 50, y * .236 - 98); c = u(*max(((x, y) for x, y, _ in row(m['contour'])), key=lambda p: p[1])); e = np.mean([u(*m[k]['iris'][:2]) for k in ('near', 'far')], 0); return (*c, float(np.hypot(*(np.array(c) - e))))


clip = lambda v, lo, hi: min(hi, max(lo, v))
soft = lambda x: (lambda t: t * t * (3 - 2 * t))(clip(x, 0., 1.))


def shape(H, I, who=None):
    """Everything about this neck in units of the chest. H: point of the head -> picture; I: picture -> units of the chest."""
    cx, cy, E = head(who); P = lambda x, y: np.asarray(I(H(x, y)), float); C = P(cx, cy); w = WIDE * E
    fx = clip(C[0] + 7, -7., 5.)                                            # foot of the throat line: under the chin, never further out than the chest allows
    d = clip(fx - 3 - C[0], 5., .30 * E); S, T = P(cx + d, cy - 6 - .55 * d), P(cx + d + w, 84)      # where the two sides disappear under the head
    nb = clip(T[0] + 2, fx + w + 1, fx + w + 7); T = np.array([min(T[0], nb - 1), T[1]])
    return dict(C=C, E=E, w=w, fx=fx, nb=nb, S=S, T=T)


def lines(q):
    """(far, near, tick, edge of the shadow): rows of (x, y, corner) in units of the chest. far: three points of the throat line, its corner (3), the shoulder from (4) on. near: the shoulder leaves the neck at (4)."""
    S, T, fx, nb, C = q['S'], q['T'], q['fx'], q['nb'], q['C']; K = np.array([fx, DEEP]); m = lambda a, b, f: a + (b - a) * f
    far = [(*S, 0), (*m(S, K, .35), 0), (*m(S, K, .7), 0), (*K, 1), (fx - 4, DEEP + .8, 0), (fx - 20, 209.8, 0), (fx - 38, 213.4, 0), (-62, 217.4 - q.get('up', 0) * .5, 0), (-80, 224 - q.get('up', 0), 0)]
    N = np.array([nb, 168.]); near = [(*T, 0), (*(m(T, N, .5) - (.6, 0)), 0), (*N, 0), (nb + 4, 183, 0), (nb + 7.2, 189.8, 0), (nb + 11, 195, 0), (nb + 23, 205, 0), (nb + 42, 213.5, 0), (128, 223, 0), (166, 234, 0)]
    A, B = np.array([p[:2] for p in far[:4]]), np.array([p[:2] for p in near]); y = lambda v: C[1] + v * (DEEP - C[1]); fa = lambda v: float(np.interp(y(v), A[:, 1], A[:, 0])); ne = lambda v: float(np.interp(y(v), B[:, 1], B[:, 0]))
    X = lambda u, v: (fa(v) + u * (ne(v) - fa(v)), y(v)); edge = [(*X(-.25, .20), 1), (*X(.02, .29), 0), (*X(.28, .43), 0), (*X(.55, .63), 0), (*X(.80, .86), 0), (nb + 18, 202, 0), (nb + 34, 211.5, 1)]
    return far, near, [(fx, DEEP - 6, 0), (fx + .4, DEEP + 1, 0), (fx + 2.2, DEEP + 9, 0)], edge


def lowest(q): return 20 + .30 * ((q['fx'] + q['nb'] + 4) / 2 - 20)


def ring(q, drop):
    """Where a string lies round the foot of this neck, from outline to outline; its lowest point at the height `drop`."""
    a, b = q['fx'], q['nb'] + 4; f = lambda t: a + (b - a) * t; return [(a + .5, 186, 0), (f(.10), 186 + (drop - 186) * .52, 0), (f(.25), 186 + (drop - 186) * .86, 0), (lowest(q), drop, 0), (f(.62), 186 + (drop - 186) * .88, 0), (f(.84), 186 + (drop - 186) * .54, 0), (b, 184, 0)]


# ---- on a posed body -----------------------------------------------------------------------------------------------------
def of(b, x0=None, tilt=None):
    """The neck of a posed body, in the picture: far, near, tick, edge as rows of (x, y, corner), at(x, y) for more points of the chest, low = how much deeper the head has to sit. Remembered on the body."""
    q = b.__dict__.get('tube_')
    if q is not None and (x0 is None or q['k'] == (x0, tilt or 0)): return q
    import wear
    x0, tilt = 10 if x0 is None else x0, tilt or 0; B = wear.Throat(wear.Chest(b)); pit = B.pit; H = lambda x, y: b.H(x, y, x0, tilt); kept = b.low; b.low = 0
    b.low = low = min(40., min(26., max(-16., (H(-24, 144) - B(64, 196)) @ b.up / b.u - 38)) + 13.)      # the outline turns into the shoulder .4 to .5 E below the chin, as in the real frames
    q = shape(H, lambda p: (20 + float((np.asarray(p) - pit) @ b.rt) / b.u, 216 - float((np.asarray(p) - pit) @ b.up) / b.u), b.who); q['up'] = getattr(b, 'far_up', 0.); b.low = kept      # far_up: this figure's far shoulder ends so much higher

    def at(x, y): f = soft((y - 172) / 26); return (pit + b.rt * (x - 20) * b.u - b.up * (y - 216) * b.u) * (1 - f) + B(x, y) * f      # near the head the units are stiff, from the shoulders on they go with the shoulders
    far, near, tick, edge = ([(*at(x, y), e) for x, y, e in K] for K in lines(q)); q.update(k=(x0, tilt), low=low, at=at, far=far, near=near, tick=tick, edge=edge); b.__dict__['tube_'] = q; return q


def string(b, drop):
    """The ring of a string in the picture. Over a raised near shoulder it goes up to where that shoulder leaves the neck (its end lay on the bare skin)."""
    q = of(b); K = [(*q['at'](x, y), e) for x, y, e in ring(q, drop)]; o = over(b, True)
    if o is not None:
        end = np.asarray(o[1][0][:2]) - b.up * .5 * b.u; old = np.asarray(K[-1][:2]); K[-1] = (*end, 0); K[-2] = (*(np.asarray(K[-2][:2]) + (end - old) * .45), 0)
    return K


def side(b, right): return next(s for s in ('left', 'right') if bool(b.J[s + ' shoulder'] @ b.rt > b.J['spine top'] @ b.rt) == right) if (b.J['left shoulder'] - b.J['spine top']) @ b.rt * ((b.J['right shoulder'] - b.J['spine top']) @ b.rt) < 0 else max(('left', 'right'), key=lambda s: (b.J[s + ' shoulder'] @ b.rt) * (1 if right else -1))


def climb(b, right):
    """The shoulder of an arm that goes up, as a dense line from the side of the neck to the upper edge of the arm; None while the arm hangs. The higher the arm, the higher up the neck it begins: the muscle fills the corner."""
    from pen import line
    s = side(b, right); d = b.J[s + ' elbow'] - b.J[s + ' shoulder']; f = soft((float(d @ b.up) / max(1e-6, float(np.hypot(*d))) + .10) / .45)
    if f <= 0: return None
    q = of(b); K = line(q['near'][:5] if right else q['far'][:4], step=1.)[:, :2]; foot = K[-1]; h = (K - foot) @ b.up; n = int(np.abs(h - (18. if right else 25.) * b.u * f).argmin()); root = K[n]; e = sorted(b.ends(s + ' arm', .16), key=lambda p: p @ b.up)[1]
    return line([(*root, 0), (*((root + e) / 2 - b.up * .6 * b.m1 / 100), 0), (*e, 0)], step=1.)[:, :2]


def over(b, right):
    """One outline for neck and raised shoulder: (row of the neck down to where the shoulder leaves it, row of the shoulder outwards) or None while the shoulder of the hanging arm is the higher one."""
    from pen import line
    L = climb(b, right)
    if L is None: return None
    q = of(b); row = q['near'] if right else q['far']; o, up = b.rt * (1 if right else -1), b.up; root = L[0]; X, Y = (lambda P: (P - root) @ o), (lambda P: (P - root) @ up)
    R = line(row[4:] if right else row[3:], step=1.)[:, :2]; xr = np.maximum.accumulate(X(R)); xl = np.maximum.accumulate(X(L)); far = float(xl[-1]); neck = [p for p in row[:4] if (np.asarray(p[:2]) - root) @ up > 4 * b.u] + [(*root, 0 if right else 1)]
    if len(neck) < 2: neck = [(*(root + up * 8 * b.u), 0)] + neck                      # the head is bowed so far that the shoulder begins under the jaw
    if far < 3 * b.u: return neck, [(*p, 0) for p in L[::max(1, len(L) // 5)]] + [(*L[-1], 0)]
    g = np.linspace(0, far, 9)[1:]; a = np.interp(g, xl, Y(L)); c = np.where(g >= xr[0], np.interp(g, xr, Y(R)), -1e9); y = np.maximum(a, c)
    if not (a > c + .6 * b.u).any(): return None
    out = [root + o * u + up * v for u, v in zip(g, y)]; out += [p for p in R[xr > far + 4 * b.u][::12]] if c[-1] > a[-1] else []; return neck, [(*root, 0 if right else 1)] + [(*p, 0) for p in out]
