"""shouldercheck.py: is the sleeve sewn on, or is it tacked on? Sleeves with an outline of their own look tacked on.

  shouldercheck.py FILE.py [NAME ...] [--json OUT] [-v]     every sleeve of these pictures (what FILE.py has to hold: look.py). Ends with 1 if one is refused
  shouldercheck.py proof                                    sleeves that are sewn must pass, the old egg must be refused, for coats too

The ranges stand in../outlines.json.
Every sleeve leaves a note while it is painted (sewn.NOTES). Measured is the shape that was painted, not what was meant. E = middle of the eyes to the tip of the chin.
A puffed sleeve (kind 'puff'), against nine sleeves of six real frames:
  cover   how far the sleeve reaches over its seam towards the neck, in the upper part, where the strap runs. Real sleeves: never
  dent    at the place where the line of the shoulder meets the sleeve: by how many degrees the outline turns up. Real ones up to 55 (a puff may rise), the egg 90 and more: it stood on the shoulder like a ball
  step    how high the sleeve stands above that place. Real ones up to .12
  broad   from the middle of the neck to the outer edge, for an arm that hangs. Real ones up to 2.20
A coat (kind 'coat'): one line from the collar over the shoulder into the arm, against nineteen shoulders of ten real frames whose arm hangs
  dent    the sharpest hollow corner of that line. Real ones up to 12 degrees
  corner  the sharpest turn from the shoulder into the arm, within .15 E. Real ones 20 to 46 degrees, in the middle 33 (shirts 22 to 31, the two soft old coats 20 and 34): the line runs nearly straight from the collar, turns, and only then the sleeve is round. Ours were 5 to 22 until: an egg. If the whole line turns by less than 41 degrees, the least of the real ones, the same share of it is asked (`turn`)
  swell   how far the shoulder stands above the straight line from the collar to the arm: only told, it refuses nothing (every shoulder is round)
  top     how far the seam ends below the outline of the shoulder. Real ones 0 to .21: it runs nearly up to it. One that ends at half the armhole leaves the arm without a beginning. Not asked if the seam runs up under a lapel
  pen     the seam against the outline: a full contour round the sleeve makes it a part of its own

What it does not ask: an arm that points at us or away from us (more than half of its length is lost) or reaches across the chest to the other side; of an arm that is lifted more than 45 degrees only `cover`, because in all nine real sleeves the arm hangs, and of a coat then nothing at all; the corner of an arm that does not fall as in the real frames, or of a cape (falling()), or of a shoulder that is pulled up higher than its collar (all real ones fall away from it); a shoulder outside the picture or behind somebody; heads smaller than 70 pixels; ladies in the far distance who are drawn as a whole."""
import json
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import numpy as np
LEAST = 41.          # degrees: so much turns the flattest of the real shoulders from the collar into the arm (016), and it has 33 of them in the corner
LIMIT = {(kind, k): (q['low'], q['high']) for kind, X in json.load(open(os.path.join(os.path.dirname(HERE), 'outlines.json'), encoding='utf-8'))['shoulders'].items() for k, q in X.items()}      # broad: 1.71 to 1.84 in these frames, 1.68 to 2.20 in the wider sample of the evening
SAY = dict(cover='the sleeve covers the strap by {:.2f}', open='a piece of the outline is missing, {:.2f} head heights from the nearest line', dent='the line of the shoulder breaks by {:.0f} degrees where the sleeve begins', step='the sleeve stands {:.2f} above the shoulder', broad='from the neck to the edge of the sleeve it is {:.2f}',
           swell='the shoulder swells by {:.2f} above the line from the collar', corner='from the shoulder into the arm the line turns by {:.0f} degrees at its sharpest place', top='the seam ends {:.2f} below the outline of the shoulder', pen='the seam is drawn with {:.0%} of the outline, like the edge of another thing')
slope = lambda v, o, up: float(np.degrees(np.arctan2(np.asarray(v) @ up, np.asarray(v) @ o)))
unit = lambda v: np.asarray(v, float) / max(1e-9, float(np.hypot(*v)))


def even(K, step):
    K = np.asarray(K, float)[:, :2]; s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(K, axis=0).T))]); n = max(2, int(s[-1] / step) + 1); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, K[:, i]) for i in (0, 1)], 1)


def inside(C, P):
    """Which points of P lie in the closed outline C."""
    x, y = P[:, 0][:, None], P[:, 1][:, None]; a, b = C, np.roll(C, -1, 0); hit = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide='ignore', invalid='ignore'): X = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return ((x < X) & hit).sum(1) % 2 == 1


def puffed(d):
    """d: outline (closed), shoulder (line from the neck to the seam and on), seam (from the strap down), neck, E, up, rt, right, toward, raised, hangs."""
    E, up = float(d['E']), unit(d['up']); o = unit(d['rt']) * (1 if d['right'] else -1); C = even(np.concatenate([d['outline'], d['outline'][:1]]), .02 * E)[:-1]; t = {}
    if d.get('lines'): Z = np.concatenate([even(l, .02 * E) for l in d['lines'] if len(l) > 1]); t['open'] = float(np.sqrt(((C[::2, None] - Z[None]) ** 2).sum(-1).min(1).max())) / E      # every stretch of the edge needs its line: with the arm across the chest a young lady's sleeve had none for two seconds, and nobody had asked
    if d['toward'] > .5 or d.get('across', 0) > .3: return t
    S = even(d['seam'], .02 * E); top = S[:max(2, int(len(S) * .4))]; reach = np.arange(0, 1.2, .01) * E                                   # over the seam, where the strap runs
    if not d.get('under'): t['cover'] = max(float(reach[k].max()) / E if (k := inside(C, p - o * reach[:, None])).any() else 0. for p in top[1:])
    if d['raised'] > .25 or d.get('steep', 1.) < .7 or len(d['shoulder']) < 2: return t
    L = even(np.concatenate([d['shoulder'], [np.asarray(d['shoulder'][-1]) + unit(np.subtract(d['shoulder'][-1], d['shoulder'][-2])) * .3 * E]]), .01 * E); k = np.flatnonzero(inside(C, L))
    if not len(k) or k[0] < 6: return t
    m = L[k[0]]; i = int(np.hypot(*(C - m).T).argmin()); n = len(C); w = 7; ways = [C[(i + s * np.arange(0, w + 1)) % n] for s in (1, -1)]; q = max(ways, key=lambda q: (q[-1] - q[0]) @ (up + o * .6))      # the way over the shoulder, not the one down along the seam
    t['dent'] = max(0., slope(q[-1] - q[0], o, up) - slope(m - L[max(0, k[0] - 15)], o, up)); t['step'] = max(0., float((C @ up).max() - m @ up) / E)
    if d.get('hangs'): t['broad'] = float(((C - np.asarray(d['neck'])) @ o).max()) / E
    return t


def hangs(d):
    """Outward: away from the neck, on the side where this shoulder hangs. From the ends of the line alone an arm that reaches across the chest would turn inside out, and its round shoulder would read as a hollow."""
    b, side = d.get('b'), d.get('side')
    return 0 if b is None or not hasattr(b, 'J') else 1 if (b.J[side + ' shoulder'] - b.J['spine top']) @ b.rt > 0 else -1


def way(d):
    """How steeply this arm hangs (1 straight down, 0 level) and how far it reaches across the chest to the other side (0 to 1), from the posed body."""
    b, side = d.get('b'), d.get('side')
    if b is None or not hasattr(b, 'J3'): return 1., 0.
    v = np.asarray(b.J3[side + ' elbow'], float) - np.asarray(b.J3[side + ' shoulder'], float); p = b.J[side + ' elbow'] - b.J[side + ' shoulder']; n = max(1e-9, float(np.linalg.norm(v))); return -float(v[2]) / n, max(0., -float(p @ b.rt) * hangs(d) / (n * b.m1))


def falling(d):
    """May the corner be asked? The upper arm falls in the picture as in the real frames (72 to 99 degrees from the level line outwards; asked is 65 to 106). An arm that is stretched out sideways hardly turns the line. Not of a cape: no real one was measured (somebody in a cape)."""
    b, side = d.get('b'), d.get('side')
    if b is None or not hasattr(b, 'J'): return not d.get('cape')
    v = np.asarray(b.J[side + ' elbow'], float)[:2] - np.asarray(b.J[side + ' shoulder'], float)[:2]; return not d.get('cape') and 65 <= np.degrees(np.arctan2(-float(v @ b.up), float(v @ b.rt) * hangs(d))) <= 106


def shoulder_part(d, L):
    """How many points of the line belong to the shoulder: from the collar to the middle of the upper arm. Below, the folds of a bent elbow break it ("31 degrees")."""
    b, side = d.get('b'), d.get('side')
    if b is None or not hasattr(b, 'J'): return len(L)
    S, e = (np.asarray(b.J[side + j], float)[:2] for j in (' shoulder', ' elbow')); v = e - S; t = (L - S) @ v / max(1e-9, float(v @ v)); past = np.nonzero(t > .5)[0]; return int(past[0]) if len(past) else len(L)


def unseen(d, L):
    """The far arm: how much of this line lies in front of the body's own outline, where cravat and coat are painted over it ("18 degrees", all of it under the lace)."""
    b, side = d.get('b'), d.get('side')
    if b is None or not hasattr(b, 'ends') or not len(L): return 0.
    o = 'left' if side == 'right' else 'right'
    if float(b.far(np.asarray(b.J3[side + ' shoulder'], float)) - b.far(np.asarray(b.J3[o + ' shoulder'], float))) < .06: return 0.
    n = np.asarray(b.J['spine top'], float)[:2]; out = hangs(d); edge = [(float((np.asarray(q, float)[:2] - n) @ b.up), max(float((np.asarray(p, float)[:2] - n) @ b.rt) * out for p in b.ends('trunk', t, .022))) for t in np.linspace(.30, 1., 15) for q in b.ends('trunk', t, .022)[:1]]; edge.sort()
    return float(np.mean([float((p - n) @ b.rt) * out < np.interp(float((p - n) @ b.up), [e[0] for e in edge], [e[1] for e in edge]) for p in L]))


def under_the_lace(d, L):
    """Which of these points the lace at the throat covers (d['lace'], its outline). A hollow there is seen by nobody (30 degrees, all of it under the lace)."""
    K = d.get('lace'); L = np.asarray(L, float)
    if K is None or not len(L): return np.zeros(len(L), bool)
    A = np.asarray(K, float)[:, :2]; B = np.roll(A, -1, 0); x, y = L[:, :1], L[:, 1:2]; cross = (A[:, 1] > y) != (B[:, 1] > y); at = A[:, 0] + (y - A[:, 1]) * (B[:, 0] - A[:, 0]) / np.where(B[:, 1] == A[:, 1], 1e-9, B[:, 1] - A[:, 1]); return (cross & (x < at)).sum(1) % 2 == 1


def beside_the_neck(d):
    """How far the joint of the shoulder lies beside the neck in the picture, in heads E. Of somebody who stands sideways the shoulder is seen from its end: its outline is the back, and the top of its seam lies under the collar (.12; all others that were asked have .46 and more)."""
    b, side = d.get('b'), d.get('side')
    return 9. if b is None or not hasattr(b, 'J') else abs(float((np.asarray(b.J[side + ' shoulder'], float)[:2] - np.asarray(b.J['spine top'], float)[:2]) @ np.asarray(d['rt'], float))) / float(d['E'])


def coated(d):
    """d: line (from the collar over the shoulder to the elbow), seam (from the armpit up, [] if none), pen, E, up, rt, toward, raised.
    Asked are arms that hang, as in the real frames, and only the way from the collar to the outermost point of the shoulder: below a bent or lifted arm the line runs into the elbow ("122 degrees"), and of an arm that goes behind the body it lies unseen behind the cravat."""
    E, up = float(d['E']), unit(d['up']); L = even(d['line'], .03 * E); t = {}; steep, across = way(d)
    if len(L) < 14 or abs(d['toward']) > .5 or steep < .7 or d['raised'] > .25 or beside_the_neck(d) < .35: return t
    part = shoulder_part(d, L)
    if part < 8 or unseen(d, L[:part]) > .5: return t
    o = unit(d['rt']); o = o * (hangs(d) or (1 if (L[-1] - L[0]) @ o > 0 else -1)); w = 5; v = L[w:] - L[:-w]; a = np.degrees(np.unwrap(np.arctan2(v @ up, v @ o))); turn = a[w:] - a[:-w]; out = int(np.argmax(L @ o)); cut = max(3, min(int(len(turn) * .7), part - 2 * w, out if (L[out] - L[-1]) @ o > .15 * E else len(L)))       # a turn upwards is a hollow
    t['dent'] = max(0., float(np.where(under_the_lace(d, L[w:w + len(turn)]), 0., turn)[:cut].max()))
    if across < .3 and falling(d) and float(a[:max(3, part - w)].max()) <= 5: t['corner'] = max(0., -float(turn[:max(3, part - w)].min())); t['turn'] = float((np.maximum.accumulate(a[:part]) - a[:part]).max())
    if d['raised'] < .25 and d['toward'] < .5:
        far = int(np.argmax(L @ o)); K = L[:max(4, int(far * .62))]; g = unit(K[-1] - K[0]); h = np.array([-g[1], g[0]]); h = h if h @ up > 0 else -h; t['swell'] = max(0., float(((K - K[0]) @ h).max()) / E)
    if len(d['seam']) > 1 and across < .3 and not d.get('cape'): S = np.asarray(d['seam'], float)[:, :2]; t['pen'] = float(d['pen']); t.update({} if d.get('lapped') else dict(top=float(min(np.hypot(*(L - p).T).min() for p in S)) / E))
    return t


def number(d): return coated(d) if d.get('kind') == 'coat' else puffed(d)


def blind(d):
    """number() has nothing to say: why?"""
    return 'the arm points at us or away' if abs(d['toward']) > .5 else 'the arm is lifted, and all real ones that were measured hang' if way(d)[0] < .7 or d['raised'] > .25 else 'the body is turned sideways' if beside_the_neck(d) < .35 else 'most of the shoulder lies behind the body or the lace'


def faults(t, kind='puff'):
    out = []
    for k, v in t.items():
        if (kind, k) not in LIMIT: continue                                                          # measured, but no range of real frames for it yet: it refuses nothing
        lo, hi = LIMIT[kind, k]
        if k == 'corner': lo *= min(1., t.get('turn', LEAST) / LEAST)                                   # a shoulder that slopes steeply turns less than any real one: of its smaller turn the same share is asked
        if k == 'broad' and v <= hi * 1.05: continue                                                 # the marks are read to a fiftieth of the picture; and on the far side of somebody who turns away a sleeve is narrower than in these frames
        if k == 'corner' and lo - 1 <= v <= hi + 1: continue                                         # read twice, the same corner differs by a degree
        if v < lo or v > hi: out.append((SAY[k].format(v), f'{lo:.0f} to {hi:.0f}' if k in ('dent', 'corner') else f'{lo:.2f} to {hi:.2f}', k))
    return out


NOTCH = [(30, -40), (60, -28), (96, -8), (104, 0), (116, -18), (150, -24), (182, 0), (194, 60), (196, 140)]
def planted():
    """[(what it is, the note that such a sleeve leaves, may it pass)]: shapes that are sewn, and faults that were really drawn once."""
    E = 100.; up, rt = np.array([0., -1.]), np.array([1., 0.]); base = dict(kind='puff', who='x', side='left', E=E, up=up, rt=rt, right=True, toward=0., raised=0., hangs=True, steep=1., across=0., neck=(0, 0), shoulder=np.array([(25, -25), (60, -8), (118, 8), (128, 10.)]), seam=np.array([(128, 10), (131, 40), (138, 80), (146, 110.)]))
    ring = lambda K: even(np.array(K + K[:1], float), 2.)[:-1]
    from scipy.interpolate import splprep, splev
    def round_(K): q, _ = splprep(np.array(K + K[:1], float).T, s=0, per=1); return np.stack(splev(np.linspace(0, 1, 200, endpoint=False), q), 1)
    sewn_ = ring([(128, 10), (140, 6), (158, 8), (176, 22), (190, 50), (194, 90), (186, 120), (168, 128), (146, 114), (138, 80), (131, 40)]); egg = lambda x: round_([(150 - x, 60), (158 - x / 2, 0), (182, -22), (212, 0), (226, 60), (214, 120), (180, 134), (156 - x / 2, 118)])
    J = [('a sleeve whose whole edge is drawn', {**base, 'outline': sewn_, 'lines': [np.concatenate([sewn_, sewn_[:1]])]}, True), ('a sleeve without a line on its outer edge', {**base, 'outline': sewn_, 'lines': [np.asarray(sewn_)[:max(3, len(sewn_) // 4)]]}, False)]
    J += [(n, {**base, 'outline': C}, r) for n, C, r in (('a sleeve that begins at the strap', sewn_, True), ('an egg beside the strap', egg(18), False), ('an egg over the strap', egg(70), False), ('a sleeve as broad as a wing', ring([(128, 10), (150, 2), (210, 6), (262, 40), (268, 90), (240, 124), (168, 128), (146, 114), (138, 80), (131, 40)]), False))]
    coat = dict(kind='coat', who='x', side='left', E=E, up=up, rt=rt, toward=0., raised=0., pen=.6); smooth = [(30, -40), (60, -28), (100, -12), (138, 4), (158, 22), (172, 52), (182, 94), (190, 140), (196, 200)]; high = [(140, 120), (136, 90), (133, 50), (131, 14)]
    ball = [(30 + 130 * np.sin(np.radians(g)), 90 - 130 * np.cos(np.radians(g))) for g in np.linspace(0, 88, 24)]                       # a round egg: the line turns everywhere alike
    steep_ = lambda g: np.concatenate([[(30., -40.)], (30., -40.) + np.cumsum(np.stack([np.cos(np.radians(g)), np.sin(np.radians(g))], 1) * 3., 0)]); x = np.arange(60)                       # a shoulder that slopes: from 36 to 68 degrees
    J += [(n, {**coat, 'line': steep_(g), 'seam': []}, r) for n, g, r in (('a sloping shoulder that turns little and has its corner', 36 + 32 * np.clip((x - 24) / 6, 0, 1), True), ('a sloping shoulder that turns little and has none', 36 + 32 * np.clip(x / 50, 0, 1), False))]
    return J + [(n, {**coat, **d}, r) for n, d, r in (('one line from the collar into the arm', dict(line=smooth, seam=high), True), ('a round egg without a corner', dict(line=ball, seam=[]), False), ('a ball with a notch', dict(line=NOTCH, seam=[]), False), ('the same notch under the lace of the throat', dict(line=NOTCH, seam=[], lace=[(20, -60), (135, -60), (135, 40), (20, 40)]), True), ('the same notch beside the lace', dict(line=NOTCH, seam=[], lace=[(-60, -60), (62, -60), (62, 90), (-60, 90)]), False),
                                                  ('a seam that ends at half the armhole', dict(line=smooth, seam=[(140, 120), (136, 90), (134, 62)]), False), ('a full contour round the sleeve', dict(line=smooth, seam=high, pen=1.), False))]


def proof():
    """Shapes that are sewn pass; the egg, which lay on the shoulder before, does not."""
    ok = True
    for name, d, right in planted(): f = faults(number(d), d['kind']); print(f'  {name}:', '; '.join(f'{w}, real ones {a}' for w, a, _ in f) or 'passes'); ok &= (not f) == right
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__': import look; sys.exit(look.one(('shoulders',), proof, __doc__))
