#!/usr/bin/env python3
"""collars.py: does the collar sit on the neck, on EVERY head of the picture, whoever drew it? The rulers for necks ask people by their names, and a collar like a travel pillow stood on a man in a drawing of his own, whom nobody had asked.
upright.py finds every head in the finished picture and lays it upright; here the outer edge of its collar is followed on both sides, from its highest point down to the shoulder.

  collars.py ID ... | all     every head of these shots, with its numbers
  check(id, ...)              the gate's question `collars`
  collars.py proof            the gentleman of this kit in five collars, by himself and two in one drawing: the pillow, and the one that stands far off, are refused

All lengths in E, from the middle of the eyes to the tip of the chin. Read from eight real frames, a real collar is one of three:
  shut    it stands .09 to .19 off the neck
  lies    a coat collar that has been turned down: .16 to .34, and it runs down to the shoulder in one slope
  open    it stands off .50 to .87, and then always with a clear corner or a point that sticks out
Round AND far off is none of them. rim: how far the outer edge stands off the neck; bulge: how far it swells over the straight line from its highest point to the shoulder; corner: its sharpest turn outwards, in degrees; free: how long it stands before it reaches the shoulder.

A bare neck is asked, too: nothing stands off it. Over a neckline the skin gets wider under the chin (neckline), and what stands beside that neck is the shoulder of a dress and no collar: six ladies were refused for it. Not asked is a head whose neck lies outside the picture. The collar needs a name of its own in the colours of a drawing, `collar`. Without it, it is read as part of the coat, and then a collar that stands too far off cannot be told from a sleeve that lies beside it.
How wide a neck is and whether it stands under its chin, neckfit.py asks the portraits and neckcheck.py the posed bodies: they know who is a man and who is a woman. Everybody else's neck is open until somebody has looked (coverage.py).
Meant so? FILM/meant.json: {"collars 104 lady": "a ruff"}."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import cv2, numpy as np
import labels as L, neckfit as NF, upright as U
N, PX = L.N, U.PX
LARGE = 84.                                                       # points of a picture 1920 wide from the eyes to the chin: on a smaller head nobody sees how a collar sits
LIES, FAR, POINT, ROUND, FREE, BARE = .36, .95, 62., .125, .40, 1.1         # so far off a collar may be in any case; so far never; a corner is as sharp as this; it bulges from here on; and it stands at all if it is free for so long. Seven collars that a client had refused: rim .49 to .79, bulge .16 to .36, corner 28 to 53, free .54 to .76. Those that took their place: bulge up to .09, free up to .28
RULER = U.RULER + 1                                               # goes up with the finder of the heads, and by itself whenever this file refuses more than before (gate.py)
EDGE = {'34': dict(near=(.60, .95), far=(-.35, .10)), 'front': dict(near=(.34, .56), far=(-.56, -.34))}      # where the edge of a neck may be, seen from the tip of the chin: a high collar hides it


def follow(names, x0, out, top, low, named):
    """The outer edge of a collar -> [(row, column)], from its highest point against the air down to where something else begins beside it. x0: the edge of the neck; out: 1 to the right, -1 to the left.
    In every row one goes from the neck outwards, over skin, neckcloth, collar and coat, until the air begins. The edge counts where it belongs to the collar: a sleeve or a shoulder beside it ends the question"""
    P, other = [], 0
    for y in range(top, low):
        r = names[y, x0:] if out > 0 else names[y, x0::-1]; worn = np.isin(r, (N['skin'], N['neckwear'], N['collar'], N['cloth'])); edge = ends(worn)
        if named and len(c := np.flatnonzero(r == N['collar'])) and c[0] > edge: edge = int(c[0]) + ends(r[c[0]:] == N['collar'])      # a collar with a name of its own may stand free
        what, beyond = (r[int(np.clip(edge + k, 0, len(r) - 1))] for k in (-2, .035 * PX)); mine = what == N['collar'] or what == N['cloth'] and not named and (r[:edge] == N['skin']).sum() < .28 * PX or what == N['neckwear'] and bool(P) and edge < .28 * PX      # beyond a bare shoulder begins a gown or a sleeve, and no collar
        if mine and beyond in (0, 255): P.append((y, x0 + out * edge)); other = 0; continue
        other += bool(P)
        if other > .03 * PX and len(P) < .15 * PX: P, other = [], 0      # a row or two under the ear were no collar yet: it may begin lower
        elif other > .03 * PX: break
    return P


def ends(on, gap=6):
    """How far does a piece reach that begins at the first point? A thin line in it (up to 6 points) does not end it"""
    k = np.flatnonzero(on)
    if not len(k) or k[0] > gap: return 0
    j = np.flatnonzero(np.diff(k) > gap); return int(k[j[0]] if len(j) else k[-1])


def sharpest(shape, x0, out, top, low):
    """Degrees of the sharpest turn outwards in the outline of what stands beside the neck. Only its upper part counts: where the collar meets the shoulder there is a kink as well, and that is none of its corners"""
    S = np.zeros(shape.shape, np.uint8); part = slice(max(0, x0), None) if out > 0 else slice(0, max(1, x0)); S[top:low + 1, part] = shape[top:low + 1, part]
    C = max(cv2.findContours(S, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea, default=None)
    if C is None or len(C) < 24: return 0.
    way = 1. if cv2.contourArea(C, oriented=True) > 0 else -1.; C = C[:, 0].astype(float); C = np.vstack([C, C[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(C, axis=0).T))]; at = np.arange(0, d[-1], .015 * PX); C = np.stack([np.interp(at, d, C[:, i]) for i in (0, 1)], 1); best = 0.
    for j, (x, y) in enumerate(C):                                # five steps before and after a point: .075 E
        if (x - x0) * out < .18 * PX or y > top + .62 * (low - top): continue
        a, b = C[j] - C[j - 5], C[(j + 5) % len(C)] - C[j]; best = max(best, way * math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)))
    return best


def measure(names, view='34'):
    """One upright head -> ({'near': {...}, 'far': {...}, 'named': has the collar a name of its own}, None), or (None, why it cannot be read)"""
    if view not in EDGE: return None, 'from the side'
    cx, cy = U.chin(view); m = NF.plain(names); neck = NF.under_the_chin(m, cx, cy, PX)
    if neck is None: return None, 'nothing of a neck is to be seen: something stands before it'
    named = bool((m == N['collar']).sum() > 400); out = dict(named=named, near=None, far=None, dress=neckline(m, view)); low = int(cy + .78 * PX)
    for side, o, at in (('near', 1, neck['wnear']), ('far', -1, neck['wfar'])):
        x0 = int(cx + float(np.clip(at, *EDGE[view][side])) * PX); P = follow(m, x0, o, int(cy - .75 * PX), low, named); shape = (m == N['collar']) | (m == N['cloth']) & (not named) | (m == N['neckwear']) & ((np.arange(m.shape[1]) - x0) * o < .28 * PX)[None]      # a neckcloth belongs to it; what is white farther out is a sleeve
        if len(P) < .15 * PX: continue                            # nothing stands beside the neck
        y, x = np.array(P).T; top = int(y[0]); off = (x - x0) * o / PX; k, last = int(.12 * PX), len(P) - 1; slope = [(off[min(last, i + k)] - off[i]) / ((y[min(last, i + k)] - y[i]) / PX + 1e-6) for i in range(len(P))]
        end = next((i for i in range(k, last + 1) if slope[i] > 1.25), last); rim = float(off[k:end].max()) if end > k else float(off[min(k, last)])      # where the edge runs outwards more than down, the shoulder begins
        a, b = np.array([x[0], top], float), np.array([x[end], y[end]], float); v = b - a; bulge = max((v[1] * (q - a[0]) - v[0] * (p - a[1])) * o for p, q in P[:max(2, end)]) / max(1., math.hypot(*v)) / PX
        out[side] = dict(rim=rim, bulge=float(bulge), corner=sharpest(shape, x0, o, top, int(y[end])), free=float(y[end] - y[int(np.argmax(off[:max(1, end)] >= .8 * rim))]) / PX)
    return out, None


def neckline(names, view):
    """Does this neck run down into a dress that leaves the breast free? In the opening of a shirt or a coat the skin gets narrower towards the bottom, over a neckline it gets as wide as the face is high"""
    cx, cy = map(int, U.chin(view)); wide = [int((names[cy + int(d * PX), max(0, cx - int(1.3 * PX)):cx + int(1.3 * PX)] == N['skin']).sum()) for d in (.45, .55, .65, .75)]; return sorted(wide)[-2] > BARE * PX and not (names == N['collar']).any()


def faults(q):
    """What is wrong with this collar, in words"""
    F = []
    if q.get('dress'): return F
    for side in ('near', 'far'):
        s = q[side]
        if s is None or s['free'] < FREE: continue                # it does not stand, it lies on the shoulders
        if s['rim'] > FAR: q['named'] and F.append(f"the collar stands {s['rim']:.2f} off the neck on the {side} side; real ones up to .87")
        elif s['rim'] > LIES and s['bulge'] > ROUND and s['corner'] < POINT: F.append(f"the collar stands {s['rim']:.2f} off the neck on the {side} side and bulges there like a pillow ({s['bulge']:.2f}); a real one stands closer than {LIES:.2f}, or runs down in one slope, or has a clear corner")
    return F


def check(id, T=None, used=None, path=None, eyes=None):
    """The gate's question. of: whose collars were measured; unread: heads that are large enough and could not be read, with the reason"""
    noted = U.of(id)
    if noted is None: return {'pass': False, 'limit': LIES, 'asked': 0, 'found': [U.nobody('nobody could look at the collars')], 'near': []}
    worst, of, asked, unread = {}, set(), 0, {w: [p + 1, y] for w, (p, y) in noted['unread'].items()}
    for h in noted['heads']:
        if h['E'] < LARGE or not U.back(h).shows(1.2): continue      # too small, or the picture ends under the chin
        try: q, why = measure(h['names'], h['view'])
        except Exception as e: worst[h['who'], 'error'] = dict(U.nobody(f"nobody could measure this collar ({type(e).__name__}: {str(e)[:80]})"), who=h['who'], picture=h['picture'] + 1); continue      # an error is a refusal and never silence
        if q is None: unread.setdefault(h['who'], [h['picture'] + 1, why]); continue
        asked += 1; of.add(h['who'])
        for w in faults(q): k = h['who'], w.split(' off')[1][:30]; worst.setdefault(k, dict(who=h['who'], what=f"{w}. The head at {h['x']:.0f}, {h['y']:.0f}", real='', picture=h['picture'] + 1, pictures=0))['pictures'] += 1
    F = list(worst.values()); return {'pass': (not F) if asked or F else None, 'limit': LIES, 'asked': asked, 'of': sorted(of), 'unread': {w: v for w, v in unread.items() if w not in of}, 'small': noted['small'], 'found': F, 'near': []}


# ---- the gentleman in five collars ----------------------------------------------------------------------------------------------
COLLARS = dict(      # near side, far side, in the units of a head (kit/parts.py). The first two were refused in real films, the others are how it is done
    pillow=("84,204! 82,150! 84,118 100,98 126,96 146,114 152,146 146,180 124,206 104,214!", "-20,150! -34,130 -54,126 -70,144 -76,170 -68,196 -44,210 -24,204!"),
    wing=("82,150! 88,100! 190,82 208,86! 206,130 190,190! 150,208 96,214!", None),
    shut=("74,150! 80,122 86,102! 94,108 98,136 101,176 104,212! 92,226 66,214!", None),
    lies=("80,140! 92,112! 112,128 128,160 146,196! 120,226 92,232 70,214!", "-24,160! -34,150! -52,176 -70,206! -44,220 -20,214!"),
    open=("80,150! 88,96! 158,84! 148,124 134,176! 110,206 84,212!", None))


def in_collar(kind):
    """draw(c, light): the gentleman of this kit, and round his neckcloth one of these collars"""
    def draw(c, light='room', **k):
        import gentlemen as G; from parts import Pal, fill, cline, posed; P = Pal(G.GENTLEMAN, light); G.draw(c, light)
        for s in COLLARS[kind]: s and (fill(c, s, P['collar']), cline(c, s, P['collar_'], None, closed=True))
        with posed(c, 4, G.PIVOT, 2, 6): G.head(c, P)              # the head once more: it lies over the collar
    return draw


def two_at_a_table(c, light='room', left='shut', right='pillow', **k):
    """Two people in one drawing, line by line: nobody has a name, nobody is posed. One of them is turned over, one leans"""
    c.save(); c.translate(-330, -70); c.rotate(-7); c.scale(1.5, 1.5); in_collar(left)(c, light); c.restore(); c.save(); c.translate(330, -60); c.scale(-1.6, 1.6); in_collar(right)(c, light); c.restore()


def proof():
    ok = True
    def say(good, what): nonlocal ok; ok &= good; print(('  ' if good else '  WRONG ') + what)
    def names(draw):
        m, _ = L.sheet(draw, (-640, -360, 640, 360), 1.5); return m
    for kind, right in dict(pillow=False, wing=False, shut=True, lies=True, open=True).items():
        m = names(lambda c, light, **k: (c.translate(0, -60), c.scale(1.7, 1.7), in_collar(kind)(c, light))); H = U.heads(m); q, why = measure(H[0].cut(m), H[0].view) if len(H) == 1 else (None, f'{len(H)} heads'); F = faults(q) if q else [why]
        say((not F) == right, f"{kind}: {'; '.join(F) or 'passes'}   " + ('' if q is None or q['near'] is None else 'near: ' + ', '.join(f'{a} {v:.2f}' for a, v in q['near'].items())))
    for left, right in (('shut', 'pillow'), ('pillow', 'lies')):
        m = names(lambda c, light, **k: two_at_a_table(c, light, left, right)); H = sorted(U.heads(m), key=lambda h: h.x); got = [bool(faults(measure(h.cut(m), h.view)[0])) for h in H]; say(got == [left == 'pillow', right == 'pillow'] and [h.looks for h in H] == ['left', 'right'], f'two in one drawing, {left} and {right}: refused {got}, they look {[h.looks for h in H]}')
    import ladies
    def shoulder(shut):
        """The cloth of a raised shoulder lies against her neck. shut: and her dress goes up to the throat"""
        def draw(c, light='room', **k): from parts import Pal, fill; P = Pal(ladies.LADY, light); c.translate(0, -60); c.scale(1.7, 1.7); ladies.draw(c, light); shut and fill(c, "-40,196! 20,190 74,190! 260,300! 260,460! -240,460! -240,300!", P['dress']); fill(c, "52,206! 56,150! 62,116 80,96 106,94 126,112 132,146 126,180 104,206 84,214!", P['dress'])
        m = names(draw); H = U.heads(m); return measure(H[0].cut(m), H[0].view)[0]
    a, b = shoulder(False), shoulder(True); say(a['dress'] and not faults(a) and bool(faults(dict(a, dress=False))) and not b['dress'] and bool(faults(b)), f"the shoulder of a dress beside a bare neck is no collar ({(faults(dict(a, dress=False)) or ['WITHOUT THE RULE NOTHING EITHER'])[0][:60]}, it said before); beside a dress that is shut to the throat it is asked as ever: {(faults(b) or ['NOTHING'])[0][:60]}")
    m = names(lambda c, light, **k: (c.translate(0, -60), c.scale(1.7, 1.7), ladies.draw(c, light))); H = U.heads(m); q, why = measure(H[0].cut(m), H[0].view); say(q is not None and not faults(q), f'a bare neck, and nothing stands off it: {why or q}')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A == ['proof']: sys.exit(proof())
    import cut as M; M.load(); bad = 0
    for i in M.ORDER if A == ['all'] else A:
        q = check(i); bad += q['pass'] is False; print(i, {None: 'no head large enough', True: 'passes', False: 'REFUSED'}[q['pass']], f"({q['asked']} heads measured, {q.get('small', 0)} too small)", *[f"\n     {f['who']}: {f['what']} (picture {f['picture']})" for f in q['found']], *[f'\n     not read: {w}, {y} (picture {p})' for w, (p, y) in q.get('unread', {}).items()])
    sys.exit(bool(bad))
