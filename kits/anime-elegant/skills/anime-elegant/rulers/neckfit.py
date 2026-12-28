#!/usr/bin/env python3
"""neckfit.py: does the neck of a PORTRAIT carry its head, and does it fill its collar? neckcheck.py knows the necks of posed bodies, which say themselves where they are; a portrait says nothing, so for a while it was asked nothing. Now
labels.py reads its neck out of the palette. E = from the middle of the eyes to the tip of the chin; a portrait looks to the left, as all are drawn.

far     where the throat begins, against the tip of the chin: less than 0 = in front of it (24 real men: -.25 to +.09)
width   across the neck just below the chin, in E (24 real men, three-quarter view and front: .69 to 1.05; a slim youth .64)
front   dark cloth between chin and skin: it reads as a hole, not as a neck. In real frames a cravat there is light, or the collar is shut
axis    where the middle of the neck stands, behind the tip of the chin: ten real men in three-quarter view .18 to .44, the middle .30. More than that is a neck that points backwards
form    a bare neck that is drawn with throat.py hands over its outlines, and neckcheck.py asks them as it asks a posed body: foot, corner, slope, no hump, no vase
head    headcheck.py: hair with a blurred edge, features that do not turn with the skull, a front view like a mirror
gap     from the neck (or what is wound round it) to the edge of the collar, on the far and the near side (three real ones: .10 and .17, .12 and .10; an open standing collar with a cravat .29 and .26)

A portrait is a file with M (kit/face34.py: MAN or WOMAN, put on its axis) and draw(c, light, ...). M says whether it is a man or a woman; style.json may say more: "portraits": {"tim": "child", "guests": "several"}. A child's neck is
thin, only hole and direction are asked. A file with several heads has the measure of one of them: it is not asked here, and coverage.py wants somebody to look.

  neckfit.py [-v]                every portrait of the film in every dress it wears there: one line each, faults first      -v: all numbers
  neckfit.py proof               the neck behind the chin, as it was drawn once, must be refused; the gentleman as he is now must pass
  measure(who, view, **state)    -> the numbers, or None with a reason. who: the name of a file, or a module"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import functools, hashlib, importlib, inspect, json, numpy as np
import headcheck, labels as L
from pen import row
RULER = 2                                                         # goes up whenever this file refuses more than before (film/gate.py)
N = L.N; K = 3.; BOX = (-260, -190, 330, 420)
ACT = {'mouth', 'brow', 'look', 'open', 'blink', 'lids', 'tilt', 'dx', 'dy', 'lean', 'nod', 'wide', 'small', 'wet', 'tear', 'blush', 'grimace', 'ask', 'burn', 'sweat', 'steam', 'hope', 'curls', 'wind', 'glint', 'low'}
MEN = dict(far=(-.28, .12), width=(.66, 1.12)); WOMEN = dict(far=(-.30, .16), width=(.44, .80))      # women: neckruler.py, 17 frames
GAP = .32; AXIS = dict(man=(.12, .47), woman=(.18, .56)); SEEN_FROM = dict(man=.12, woman=.24)      # eleven real women in three-quarter view (neckruler.REAL): the middle .23 to .52, the throat begins up to .21 behind the chin


@functools.lru_cache(1)
def kin(): return json.load(open(where.film() + '/style.json', encoding='utf-8')).get('portraits', {}) if where.FOLDERS else {}


def file(who, view): return who + {'34': '', 'front': '_front', 'side': '_side', 'back': '_side'}.get(view, '_' + view)
def module(who, view): return who if inspect.ismodule(who) else importlib.import_module(file(who, view))


def head(who, view):
    """Chin, the middle of the eyes, E, in units of the kit; and is it a man? None: this drawing does not say it, or nobody has drawn it yet"""
    if isinstance(who, str) and not where.source(file(who, view)): return None
    m = module(who, view); M = getattr(m, 'M', None)
    if not isinstance(M, dict) or kin().get(who) == 'several': return None
    dx = {'34': -50, 'front': 0, 'side': -98}.get(view)
    u = lambda x, y: np.array([x * .236 + dx, y * .236 - 98])
    try:
        if view == '34': c = max(((x, y) for x, y, _ in row(M['contour'])), key=lambda p: p[1]); e = [u(*M[k]['iris'][:2]) for k in ('near', 'far')]
        elif view == 'front': c = max(((x, y) for k in ('left', 'right') for x, y, _ in row(M[k])), key=lambda p: p[1]); e = [u(*M[k]['iris'][:2]) for k in ('lefteye', 'righteye')]
        else: c = min(((x, y) for x, y, _ in row(M['low']) if y > 980), key=lambda p: p[0]); e = [u(*M['eye']['iris'][:2])]
    except (KeyError, TypeError): return None
    c, e = u(*c), np.mean(e, 0); return c, e, float(np.hypot(*(c - e))) if view != 'side' else float(c[1] - e[1]), kin().get(who, M.get('sex')) not in ('woman', 'girl')


def dark(who, view):
    """Which cloth round the neck is so dark that it reads as shadow?"""
    from parts import _lab
    B = getattr(module(who, view), 'BASE', None); v = isinstance(B, dict) and (B.get('stock') or B.get('cravat')); return bool(v) and _lab(v[0] if isinstance(v, (list, tuple)) else v)[0] < 35


VIEWS = {'34': '', 'front': '_front', 'side': '_side'}


def runs(r):
    """The pieces of one row: [(kind, from, to)]"""
    e = np.flatnonzero(np.diff(r)) + 1; b = np.r_[0, e, len(r)]; return [(int(r[a]), a, z) for a, z in zip(b, b[1:])]


def joined(R):
    """Neighbours of the same kind are one piece: only a thin line lay between them (the ribs of a fan)."""
    out = []
    for q in R:
        if out and out[-1][0] == q[0]: out[-1] = (q[0], out[-1][1], q[2])
        else: out.append(q)
    return out


def plain(m):
    """The map without lace, buttons and lines: they say nothing about cloth and are taken for what lies beside them"""
    m = np.where((m == N['metal']) | (m == N['line']), 0, m)
    for y in range(m.shape[0]):                                                                                             # fill them with their left neighbour
        r = m[y]; z = r == 0
        if z.any() and (~z).any(): i = np.where(~z, np.arange(len(r)), 0); np.maximum.accumulate(i, out=i); q = r[i]; g = np.flatnonzero(z); b = runs(z.astype(int)); [r.__setitem__(slice(a, w), q[a:w]) for k, a, w in b if k and w - a < 14]
    return m


def under_the_chin(m, cx, cy, px):
    """How wide the neck is just below the chin, and what is wound round it, in E from the tip of the chin. m: plain(); None: neither skin nor cloth of a neck is to be seen there"""
    for d in (.12, .10, .08, .06, .04):
        y = int(cy + d * px); R = joined([q for q in runs(m[y]) if q[2] - q[1] > 2]); S = [i for i, q in enumerate(R) if q[0] == N['skin'] and q[2] > cx - .5 * px and q[1] < cx + 1.2 * px]
        if not S: continue
        i = max(S, key=lambda i: R[i][2] - R[i][1]); a, z = R[i][1:]; wa, wz = a, z
        if i and R[i - 1][0] == N['other'] and R[i - 1][2] - R[i - 1][1] > .5 * px and a > cx + .3 * px: continue            # a fan, a book, a glass is held before the neck: what one sees beside it is not its width
        if i and R[i - 1][0] == N['neckwear']: wa = R[i - 1][1]
        if i + 1 < len(R) and R[i + 1][0] == N['neckwear']: wz = R[i + 1][2]
        nxt = next((q[0] for q in R if q[1] >= wz), 0); hid = nxt in (N['collar'], N['cloth'], N['hair'], N['other'])                  # a high collar or a lock of hair lies over the near side: how wide the neck is one cannot know
        if z - a > .12 * px: return dict(hidden=hid, at=d, far=(a - cx) / px, near=(z - cx) / px, width=(z - a) / px, worn=(wz - wa) / px, wfar=(wa - cx) / px, wnear=(wz - cx) / px)
    y = int(cy + .08 * px); R = [q for q in runs(m[y]) if q[0] == N['neckwear'] and q[2] > cx - .5 * px and q[1] < cx + 1.2 * px]      # no skin below the chin: what is wound round it carries the head
    if not R: return None
    a, z = min(q[1] for q in R), max(q[2] for q in R); return dict(at=.08, far=None, near=None, width=None, worn=(z - a) / px, wfar=(a - cx) / px, wnear=(z - cx) / px)


def measure(who, view='34', **st):
    h = head(who, view)
    if h is None: return None, 'this drawing does not say where its chin and eyes are'
    import throat; throat.LAST = None; c, e, E, man = h; f = module(who, view).draw; ok = inspect.signature(f).parameters; m, u = L.sheet(f, BOX, K, **{k: v for k, v in st.items() if k in ok or any(p.kind == p.VAR_KEYWORD for p in ok.values())}); cx, cy = u(*c); px = E * K; out = dict(form=(form(who) if view == '34' else []) + headcheck.faults(module(who, view), view, **{k: v for k, v in st.items() if k != 'light'}), E=E, man=man, child=kin().get(who) in ('child', 'girl'))
    m = plain(m); best = under_the_chin(m, cx, cy, px)
    if best is None: return out, 'no neck to be seen'
    out.update(best); out['dark'] = dark(who, view)
    if view == '34':                                                                                                        # the hole: does one see the front edge of the neck go down BEHIND the chin, with something else before it? A cloth that is wound round the neck cuts it off level instead
        edge = []
        for y in range(int(cy + .03 * px), int(cy + .60 * px), 2):
            S = [q for q in runs(m[y]) if q[0] == N['skin'] and q[2] - q[1] > .06 * px and q[2] > cx - .3 * px and q[1] < cx + .9 * px]
            edge.append((y, min(S, key=lambda q: q[1])[1]) if S else (y, None))
        steep = [y1 - y0 for (y0, x0), (y1, x1) in zip(edge, edge[1:]) if None not in (x0, x1) and (x0 - cx) / px > SEEN_FROM['man' if man else 'woman'] and abs(x1 - x0) <= 1.2 * (y1 - y0)]; out['hole'] = sum(steep) / px
        if best['far'] is not None and best['far'] <= SEEN_FROM['man' if man else 'woman']: out['hole'] = 0.                # the throat begins under the chin: what runs down further below is the edge of an open shirt
        if not out['dark'] and best['far'] is not None and best['far'] > best['wfar'] > -.15: out['hole'] = 0.                 # light linen that reaches from the throat just to the tip of the chin LIES on the neck; the inside of a cravat that goes on far in front of the chin stands behind it
    out['axis'] = ((best['wfar'] if out.get('hole', 0) <= .08 and best['wfar'] > -.45 else best['far'] if best['far'] is not None else best['wfar']) + (best['near'] if best['near'] is not None else best['wnear'])) / 2 if view == '34' else None
    # the collar: its highest point on either side of the neck, and how far the neck (or its cravat) is from it there
    col = (m == N['collar']); col = col if col.sum() > 400 else (m == N['cloth']); y0, y1 = int(cy - .55 * px), int(cy + .6 * px); mid = cx + (.38 * px if view == '34' else 0 if view == 'front' else .5 * px)
    for side, xs in (('far', slice(int(max(0, cx - .9 * px)), int(mid))), ('near', slice(int(mid), int(cx + 1.5 * px)))):
        w = np.argwhere(col[y0:y1, xs]); out['gap_' + side] = None
        if not len(w): continue
        y = int(w[:, 0].min()) + y0 + int(.03 * px); x = w[w[:, 0] + y0 == y][:, 1] + xs.start
        if not len(x): continue
        r = m[y]; t = np.flatnonzero((r == N['skin']) | (r == N['neckwear']) | (r == N['hair'])); t = t[(t > cx - .9 * px) & (t < cx + 1.5 * px)]
        if len(t): out['gap_' + side] = float((t.min() - x.max()) / px if side == 'far' else (x.min() - t.max()) / px)
    return out, None


def form(who):
    """A bare neck that was drawn with throat.body has handed over its outlines (throat.LAST): then the ruler for posed necks can ask them, too: foot, corner and slope, the course of both lines, no hump, no vase. -> what is wrong, in words"""
    import throat, tube, neckcheck as NC, look; L_ = throat.LAST
    if L_ is None: return []
    tube.MODEL['a portrait'] = module(who, '34').M; d = dict(who='a portrait', H=lambda x, y: np.asarray(L_['T'](x, y)[:2], float), near=L_['near'], far=L_['far']); (t, tilt), (q, roll) = NC.number(d), NC.lines(d)
    return [f'{w}; real {a}' for w, a, k in NC.faults(t, '34', tilt) if look.clear(t[k], a)] + [f'{w}; real {a}' for w, a, k in NC.course(q, '34', roll) if look.clear(q[k], a)]


def outlined(d):
    """The same numbers of a man's neck on a posed body, from the outline that is painted (throat.NOTES)"""
    C = [(x * .236 - 50, y * .236 - 98) for x, y, _ in row(d['M']['contour'])]; e = np.mean([(d['M'][k]['iris'][0] * .236 - 50, d['M'][k]['iris'][1] * .236 - 98) for k in ('near', 'far')], 0); c = max(C, key=lambda p: p[1]); E = float(np.hypot(*(np.subtract(c, e)))); cx, cy = d['T'](*c)[:2]; N = np.array([p[:2] for p in d['N']], float); X = []
    for v in (.12, .08, .04):
        y = cy + v * E; X = [a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]) for a, b in zip(N, np.roll(N, -1, 0)) if (a[1] > y) != (b[1] > y)]
        if len(X) > 1: break
    a, z = (min(X) - cx) / E, (max(X) - cx) / E; return dict(E=E, man=True, child=False, hole=0., far=a, near=z, width=z - a, worn=z - a, axis=(a + z) / 2)


def faults(q, view):
    F, R = list(q.get('form', ())), MEN if q['man'] else WOMEN
    if (q.get('hole') or 0) > .08: F.append(f"a hole under the chin: the front of the neck is seen {q['hole']:.2f} long and begins {q['far'] if q.get('far') is not None else 0:.2f} behind the chin; real {R['far'][0]:.2f} to {R['far'][1]:.2f}, and nothing to be seen before it")
    if q.get('width') is not None and view != 'side':
        w = q['width'] if (q.get('hole') or 0) > .08 else q['worn']                                                         # what is wound tightly round the neck counts as neck
        if w < R['width'][0] and not q['child'] and not q.get('hidden'): F.append(f"the neck is {w:.2f} wide; real {R['width'][0]:.2f} to {R['width'][1]:.2f}")
    lo, hi = AXIS['man' if q['man'] else 'woman']
    if q.get('axis') is not None and q['axis'] > hi and (q.get('width') or 0) < 1.1: F.append(f"the neck points backwards: its middle stands {q['axis']:.2f} behind the chin; real {lo:.2f} to {hi:.2f}")
    for s in ('far', 'near') if q.get('stands') else ():                                                                     # only for a collar that is shut: an open one may stand off as it likes
        g = q.get('gap_' + s)
        if g is not None and g > GAP: F.append(f"the collar stands {g:.2f} off the neck on the {s} side; real up to {GAP:.2f}")
    return F


def worn():
    """Every portrait of the film in every dress: {(who, view, dress): [shots]}"""
    import cut as M; M.load(); D = {}
    for id in M.ORDER:
        T = M.table(id)
        for f in T.layers:
            for who, view, st in dresses(f): D.setdefault((who, view, tuple(sorted(st.items()))), []).append(id)
    return D


def dresses(f):
    """[(who, view, what this portrait wears)] of a layer, at its beginning, middle and end; a miniature that lies on the picture is a portrait, too (medallion.py)"""
    v = lambda x, t: x(t) if callable(x) else x; out = []; who, view, state = getattr(f.get('src'), 'portrait', None) or (f.get('who'), f.get('view'), f.get('state'))
    if not isinstance(who, str) or view not in VIEWS: return out
    for t in (f['start'], (f['start'] + f['end']) // 2, f['end'] - 1):
        st = {k: round(q, 2) if isinstance(q, float) else q for k, q in ((k, v(x, t)) for k, x in state.items() if k not in ACT) if isinstance(q, (int, float, str, bool))}
        if (who, view, st) not in out: out.append((who, view, st))
    return out


def check(T):
    """The gate's question `portraits`: every portrait of this shot in every dress it wears there. A drawing that does not say where its chin and eyes are is not passed here and not refused either: it is counted as `unasked`, and coverage.py wants an answer for it. Results are kept as long as neither the drawing nor this ruler nor the labels change."""
    import throat; KEPT = where.film() + '/out/neckfit.json'; K = {}
    try: K = json.load(open(KEPT))
    except (OSError, ValueError): pass
    F, asked, unasked, new = [], 0, [], False
    for f in T.layers:
        for who, view, st in dresses(f):
            if not where.source(who + VIEWS[view]): continue
            d = json.dumps([who, view, st], sort_keys=True); s = hashlib.sha1(b''.join(open(x, 'rb').read() for x in dict.fromkeys((__file__, L.__file__, throat.__file__, module(who, view).__file__, where.source(who) or __file__)))).hexdigest()[:12]
            if K.get(d, [None])[0] != s:
                try: q, why = measure(who, view, **st); r = faults(q, view) if q and not why else None
                except Exception as e: r, why = None, f'the ruler itself failed: {type(e).__name__}: {str(e)[:120]}'
                K[d] = [s, r, why]; new = True
            r, why = K[d][1:]
            if r is None: unasked.append(f'{who} {view}: {why}'); continue
            asked += 1; F += [dict(who=who, what=w, picture=f['start'] + 1, pictures=f['end'] - f['start'], real='') for w in r]
    if new:
        try: K = {**json.load(open(KEPT)), **K}
        except (OSError, ValueError): pass
        os.makedirs(os.path.dirname(KEPT), exist_ok=True); tmp = f'{KEPT}.{os.getpid()}'; json.dump(K, open(tmp, 'w')); os.replace(tmp, KEPT)
    return {'pass': None if not asked else not F, 'asked': asked, 'unasked': sorted(set(unasked)), 'found': F, 'near': []}


def behind_the_chin(c, P, tilt, dx, dy, low=210):
    """The neck as it was drawn by hand once, too far back: an open collar shows it"""
    from pen import fill; import gentlemen as G; T = lambda x, y: G.turn((x, y), tilt, G.PIVOT, dx, dy); fill(c, [(*T(14, 122), 0), (*T(17, 142), 0), (20, 170, 0), (18, 210, 1), (78, 210, 1), (57, 168, 0), (50, 142, 0), (51, 118, 0), (*T(62, 82), 0), (*T(64, 40), 1), (*T(30, 60), 1)], P['skin'])


def vase(D):
    """The same lady, and her neck comes in on its way down"""
    import types, throat
    def draw(c, light='room', **k):
        was, throat.sides = throat.sides, lambda T, at=(0, 0), out=1.: (lambda f, n: (f, (throat.LAST.update(near=[(x - (16 if i in (1, 2) else 0), y) for i, (x, y) in enumerate(p[:2] for p in n)]), n)[1]))(*was(T, at, out))
        try: D.draw(c, light, **k)
        finally: throat.sides = was
    m = types.ModuleType('her'); m.M, m.draw = D.M, draw; return m


def proof():
    import types, gentlemen as G, ladies as D; ok, now = True, G.neck
    def open_(f):
        """The gentleman with his neckcloth taken off"""
        def draw(c, light='room', **k): P = G.Pal(G.GENTLEMAN, light); G.fill(c, "-30,196! -124,290 -132,460! 222,460! 206,284 122,208 84,160!", P['coat']); f(c, P, 6, 2, 6); G.head(c, P)
        m = types.ModuleType('him'); m.M, m.draw = G.M, draw; return m
    for name, m, want in (('a neck that stands behind the chin', open_(behind_the_chin), False), ('the same open collar with the measured neck', open_(now), True), ('the gentleman as he is drawn', G, True), ('the lady', D, True), ('the lady with a neck like a vase', vase(D), False)):
        q, why = measure(m, '34'); F = faults(q, '34') if q and not why else [why]; good = (not F) == want; ok &= good; print(('  ' if good else '  WRONG ') + name + ':', '; '.join(F) or 'passes')
    q, why = measure(types.ModuleType('chair'), '34'); good = q is None; ok &= good; print(('  ' if good else '  WRONG ') + 'a drawing without a head says so:', why)
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['proof']: sys.exit(proof())
    where.film(); n = 0; R = []
    for (who, view, st), ids in worn().items():
        try: q, why = measure(who, view, **dict(st))
        except Exception as e: q, why = None, f'{type(e).__name__}: {str(e)[:90]}'
        R.append((faults(q, view) if q and not why else [why], q, f"{who} {view} {' '.join(f'{k}={v}' for k, v in st)}", sorted(set(ids))))
    for F, q, name, ids in sorted(R, key=lambda r: (not r[0], r[2])):
        n += bool(F)
        if F or '-v' in sys.argv: print(('LOOK ' if F else '     ') + name, '|', '; '.join(F), '|', ','.join(ids[:9]), *(['|', ' '.join(f'{k} {v:.2f}' for k, v in q.items() if isinstance(v, float))] if q else []))
    print(f'{len(R)} portraits in their dresses, {n} to look at. Names of the palette that nobody knows: {L.unknown()}'); sys.exit(bool(n))
