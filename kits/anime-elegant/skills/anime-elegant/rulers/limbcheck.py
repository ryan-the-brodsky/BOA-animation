"""limbcheck.py: every arm that is really drawn, bare, in a glove or in a sleeve, measured with the ruler of real frames (limbruler.py).

  limbcheck.py FILE.py [NAME ...] [--json OUT] [-v]     every arm of these pictures (what FILE.py has to hold: look.py). Ends with 1 if one is refused
  limbcheck.py proof                                    it must refuse seven spoilt arms and a glove that begins in the middle of the skirt, and accept the right ones

ONE RULE FOR SLEEVES (the same words stand in kit/cloth.py). HALF FIGURES near the lens (both knees lie below the picture) have the broad sleeve of cloth.BROAD, it was read off half figures: up to a tenth over it passes. WHOLE FIGURES have slim ones, and the limits of limbruler.py.

What is taken: the shape that is filled with colour, not the bones. What it cannot see: hands, arms behind a body or a thing, legs, whether a gesture makes sense (would.py asks that).
"""
import math
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import numpy as np
import limbruler as R
LIMIT = R.ranges(); EYES = 104.                                                                      # E in units of our heads
BEGINS = .6                                                                                          # share of an arm's breadth that may begin on the gown: the faults of one shot have .70 to 1.18, what is right or hidden by the other arm at most .52
SAY = dict(upper='the upper arm is {:.2f} wide', elbow='the elbow is {:.2f} wide', fore='the forearm is {:.2f} wide', wrist='the wrist is {:.2f} wide', step='the width jumps by {:.2f} within a tenth of the arm', swell='the arm gets {:.2f} wider again on its way down', wave='an edge turns {:.0f} degrees where nothing bends', point='the elbow makes only {:.0%} of its turn at the corner')


def outline(shape):
    """The longest closed line of a painted shape, as points."""
    import skia
    if not isinstance(shape, skia.Path): return np.asarray([p[:2] for p in shape], float)
    m, best = skia.PathMeasure(shape, True), None
    while True:
        L = m.getLength()
        if L > 2 and (best is None or L > best[0]): best = (L, np.array([(q.x(), q.y()) for q in (m.getPosTan(L * i / 360)[0] for i in range(360))]))
        if not m.nextContour(): return None if best is None else best[1]


def number(d):
    """The numbers of one arm. Halves that come towards us (seen shorter than .6 of their length) are left out: there a width says nothing."""
    b, s = d['b'], d['side']; J_ = b.J; J, J3 = ([q[s + k] for k in (' shoulder', ' elbow', ' wrist')] for q in (b.J, b.J3)); P = outline(d['shape'])
    if P is None: return None
    E = EYES * b.u; full = [float(np.hypot(*(np.asarray(J[i + 1]) - J[i]))) / max(1e-6, float(np.linalg.norm(np.asarray(J3[i + 1]) - J3[i])) * b.metre((np.asarray(J3[i]) + J3[i + 1]) / 2)) for i in (0, 1)]
    near = lambda t: b.metre(np.asarray(J3[0]) + (np.asarray(J3[1]) - J3[0]) * t if t <= 1 else np.asarray(J3[1]) + (np.asarray(J3[2]) - J3[1]) * (t - 1)) / b.m1
    lo, hi = (.45 if d['what'] != 'sleeve' else .4), min(1.88, d.get('t1', 1.9) - .03)
    if full[0] < .6: lo = 1.0
    if full[1] < .6: hi = 1.0
    if hi - lo < .3: return None
    t = R.measure('x', E, *J, None, None, seen=(lo, hi), P=P, near=near); t['full'] = min(full)
    if d['what'] != 'sleeve' and t.get('wrist') and s + ' middle 1' in J_:                            # a wrist that bends: the cut 3 cm above the joint goes through the corner, there an arm is 1 / cos(half the bend) as broad (a tall lady's hand with the fan, 74 degrees); all real arms measured had a straight one
        u, v = np.asarray(J[2], float)[:2] - np.asarray(J[1], float)[:2], np.asarray(J_[s + ' middle 1'], float)[:2] - np.asarray(J[2], float)[:2]; bend = math.acos(max(-1., min(1., float(u @ v) / max(1e-6, float(np.hypot(*u) * np.hypot(*v)))))); top = LIMIT['bare', 'wrist'][1]
        if bend > math.radians(45): t['wrist'] = max(min(t['wrist'], top), t['wrist'] * math.cos(bend / 2))
    if not (lo <= .6 and hi >= 1.4): t.pop('point', None)                                         # only one half is seen: nothing can be said about the corner
    return t


def blind(d):
    """number() has nothing to say: why?"""
    return 'it points at us, there is no width to measure'


def begins(d, shapes, on=None):
    """How much of an arm's breadth begins in the middle of the gown (0 to 1 and more). d: a note of wear.beside (b, side, over = what covers the arm), shapes: the painted arm. The far arm goes behind the breast and the flank; it has to come out round the edge of the gown, never out of its middle: a glove began with a straight cut in the middle of the skirt, and so did that of a lady. No other ruler saw it, because each of them measures the arm as if all of it were there. on(points): which of these points lie on the picture; a cut below its edge is seen by nobody (a young lady, an old lady)."""
    import cv2
    b = d['b']; A = [P for P in map(outline, shapes) if P is not None]; gown = [P for P in map(outline, getattr(b, 'gown_', ())) if P is not None]; over = [P for P in map(outline, d['over']) if P is not None]
    if not A or not gown or not over: return 0.
    lo = np.min([P.min(0) for P in A], 0); k = 220 / max(1., float((np.max([P.max(0) for P in A], 0) - lo).max())); size = np.ceil((np.max([P.max(0) for P in A], 0) - lo) * k).astype(int) + 24
    def mask(L):
        M = np.zeros((size[1], size[0]), np.uint8)
        for P in L: cv2.fillPoly(M, [np.round((P - lo) * k + 12).astype(np.int32)], 255)
        return M
    ball = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)); cm = b.m1 / 100 * k; hid = mask(over); seen = cv2.bitwise_and(mask(A), cv2.bitwise_not(hid)); edge = cv2.bitwise_and(seen, cv2.dilate(hid, ball(1))); deep = cv2.erode(mask(gown), ball(max(1, round(2. * cm))))
    y, x = np.nonzero(cv2.bitwise_and(edge, deep)); D = np.stack([x, y], 1) / k - 12 / k + lo
    if on is not None and len(D): D = D[on(D)]
    J = [np.asarray(b.J[d['side'] + j], float)[:2] for j in (' shoulder', ' elbow', ' wrist')]; worst = 0.
    for p, q in zip(J[:-1], J[1:]):                                                                # across the bones: the skirt may cover an arm along its whole length, that is no beginning
        v = q - p; L2 = max(1e-6, float(v @ v)); t = (D - p) @ v / L2 if len(D) else np.zeros(0); N = D[(t > -.15) & (t < 1.15)] if len(D) else D
        if len(N) < 4: continue
        a = (N - p) @ np.array([-v[1], v[0]]) / math.sqrt(L2); along = (N - p) @ v / math.sqrt(L2); step = .5 * EYES * b.u
        for m in np.arange(along.min(), along.max() + 1e-6, step / 2):                              # a cut is short along the arm: what lies within half a breadth belongs together
            c = a[(along >= m) & (along <= m + step / 2)]
            if len(c) > 3: worst = max(worst, float(np.percentile(c, 97) - np.percentile(c, 3)) / step)
    return worst


HALF = dict(upper=.77, elbow=.64, fore=.54, wrist=.44)                                               # cloth.BROAD and a tenth, in heads (hair to chin)
def hangs(d, t, k):
    """A sleeve broader than those of whole figures, on somebody whose knees are not in the picture: as broad as half figures in real frames have it?"""
    J = d['b'].J; return d['what'] == 'sleeve' and k in HALF and LIMIT['sleeve', k][1] < (t.get(k) or 0) <= HALF[k] * 236 / EYES and all(s + ' knee' in J and float(J[s + ' knee'][1]) > 1080 for s in ('left', 'right'))


def faults(t, what):
    kind = 'sleeve' if what == 'sleeve' else 'bare'; out = []
    for k in ('upper', 'elbow', 'fore', 'wrist', 'step', 'swell', 'wave', 'point'):
        if t.get(k) is None or (kind, k) not in LIMIT: continue
        if what == 'folded' and (k in ('point', 'wave', 'step', 'swell') or t.get('bend', 0) > 140): continue      # the two halves lie on each other: a cut goes through both
        lo, hi = LIMIT[kind, k]
        if t[k] < lo or t[k] > hi: out.append((SAY[k].format(t[k]), f'at least {lo:.0%}' if k == 'point' else f'{lo:.0f} to {hi:.0f}' if k == 'wave' else f'{lo:.2f} to {hi:.2f}', k))
    return out


def proof():
    """An arm that is spoilt in one of five ways is refused, and a ribbon that is bent far; right arms pass."""
    ok = True
    S, L, W = np.array([0., 0.]), np.array([0., 100.]), np.array([70., 171.]); E = 50.; ts = np.linspace(.2, 1.95, 60)

    def arm(width, tip=True):
        A, B = [], []
        for t in ts: c, n = R.spot((S, L, W), t); w = width(t) * E / 2; A.append(c + n * w); B.append(c - n * w)
        A, B = np.array(A), np.array(B)
        if not tip:                                                                                 # a ribbon: the bend is spread over the whole arm
            for K in (A, B): K[:] = np.stack([np.convolve(np.pad(K[:, i], 14, 'reflect', reflect_type='odd'), np.ones(29) / 29, 'valid') for i in (0, 1)], 1)
        return np.concatenate([A, B[::-1]])
    good = lambda t: float(np.interp(t, (0, .55, 1, 1.4, 1.85, 2), (.72, .68, .60, .51, .34, .33)))
    J = [('a right arm', arm(good), True), ('narrows abruptly behind the sleeve', arm(lambda t: good(t) * (1 if t < .5 else .72)), False), ('thin as a stick', arm(lambda t: good(t) * .6), False), ('a swollen forearm', arm(lambda t: good(t) + .3 * np.exp(-((t - 1.5) / .12) ** 2)), False), ('an elbow like a ribbon', arm(good, False), False), ('as wide as a sleeve', arm(lambda t: good(t) * 1.5), False)]
    for deg in (80, 110):                                                                           # the corner of an elbow that is bent far: before it was asked where no cut is made
        a = np.radians(90 - deg); W = L + 100 * np.array([np.cos(a), np.sin(a)]); J += [(f'a right arm, bent {deg} degrees', arm(good), True, W), (f'an elbow like a ribbon, bent {deg} degrees', arm(good, False), False, W)]
    for name, P, right, *w_ in J: t = R.measure('x', E, S, L, w_[0] if w_ else np.array([70., 171.]), None, None, seen=(.3, 1.88), P=P); f = faults(t, 'bare'); print(f'  {name}:', '; '.join(f'{w}, real {a}' for w, a, _ in f) or 'passes'); ok &= (not f) == right
    import types; box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for name, P, over, right in (('a far arm that comes round the edge of the gown', box(-60, 0, 0, 400), box(0, 0, 300, 220), True), ('a glove that begins in the middle of the skirt', box(100, 0, 160, 400), box(0, 0, 300, 220), False)):
        x = np.mean([p[0] for p in P]); b = types.SimpleNamespace(gown_=(box(0, 0, 300, 600),), J={'left shoulder': (x, 0.), 'left elbow': (x, 200.), 'left wrist': (x, 400.)}, m1=500., u=1.15); v = begins(dict(b=b, side='left', over=[over]), [P]); print(f"  {name}: {'passes' if v <= BEGINS else 'refused'}, {v:.0%} of its breadth begins on the gown"); ok &= (v <= BEGINS) == right
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__': import look; sys.exit(look.one(('limbs',), proof, __doc__))
