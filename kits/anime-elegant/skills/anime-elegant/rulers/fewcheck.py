#!/usr/bin/env python3
"""fewcheck.py: is a person drawn with few, clear and uneven strokes? It looks over the pen's shoulder and counts for every person: shapes of shade, folds, strokes and lights in the hair, colours of the line, folds that carry a shade of their own, folds that start at no joint, brows and locks that are one drawing turned over. And it finds ROWS: neighbouring strokes alike in length, bend and direction, at even distances.

  fewcheck.py FILE.py [NAME ...] [--json OUT.json] [-v]     like look.py, only this question
  fewcheck.py proof                                         planted rows are refused, uneven, gathered and named ones pass, the people of this kit pass

Refused is only the row: ROW strokes and more. The largest bundles in ten real pictures had 5 or 6 strokes, and those were uneven. A row of 4 to 6 is a hint.
Every NUMBER is a hint and refuses nothing. Hair that was drawn with 8 strokes instead of 37 lost: it had become flat and spiky. Fifty folds won over 29: what counts is where they start.
What really is a row says so, and passes:  with pen.repeats('pleats'): ...   (KNOWN, or another word and a reason of four words). Gathered cloth names what pulls it:  with pen.gathered('the band of the cuff'): ...   It also passes unnamed when its folds are uneven. Neither word excuses strokes in hair; only a plait, a braid or a comb does.
A drawing with an ink of its own leaves no notes: NOT ASKED, never "fine". lines({group: [strokes]}) asks such a program about its rows."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import cv2, numpy as np, skia
import labels, pen
HEAD = 236.
HEADS = {'face34.py', 'facefront.py', 'faceside.py', 'small.py', 'skull.py'}      # whoever is drawn by these has a head of 236 units
CLOTH = ('cloth', 'collar', 'neckwear')
RULER = 1
ROW, NOTED = 7, 4                                                                  # strokes in a row: refused, noted
EVEN, ALIKE = .25, .20                                                             # how much distances and lengths of a row differ (spread by mean). Above it the row is uneven, as a hand draws it
KNOWN = 'fringe tassel baluster railing button pleat ruffle lace bead pearl stripe rib lacing embroidery fan comb rain crowd'.split()
IN_HAIR = 'plait braid comb'.split()                                               # only these are rows in hair
NEVER = 'strand lock hair fold wrinkle crease shade shadow shine'.split()          # the fault itself is no reason for it
MOST = dict(strands=(16, 16), folds=(28, 12), shades=(9, 9), lights=(7, 7), colours=(3, 3))      # the largest number in ten real pictures, counted by hand: a head of NEAR points and more, a smaller one. A hint comes a quarter above it
NEAR = 230
CALLED = dict(strands='strokes in the hair', folds='folds', shades='shapes of shade', lights='lights in the hair', colours='colours of the line')


def rgb(c):
    if isinstance(c, str): c = c.lstrip('#'); return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c[:3])


class Watch:
    """with Watch() as W: draw one picture. W.count() -> {who: numbers}"""
    who = None                                                       # whose layer is drawn (film/gate.py)
    def __init__(s): s.S, s.F, s.clips, s.heads, s.canvas, s.mine = [], [], [], {}, None, False

    def __enter__(s):
        C = skia.Canvas; s.real = {n: getattr(C, n) for n in ('drawPath', 'clipPath', 'restore', 'restoreToCount')}; R = s.real; s.was, pen.NOTES = pen.NOTES, s.stroke
        def drawPath(c, p, q):
            if c is s.canvas: s.mine = False if s.mine else s.fill(c, p, q)      # the shape of a stroke is no paint
            return R['drawPath'](c, p, q)
        def clipPath(c, p, *a, **k): c is s.canvas and s.clip(c, p, *a, **k); return R['clipPath'](c, p, *a, **k)
        def restore(c): r = R['restore'](c); c is s.canvas and s.leave(c); return r
        def restoreToCount(c, n): r = R['restoreToCount'](c, n); c is s.canvas and s.leave(c); return r
        C.drawPath, C.clipPath, C.restore, C.restoreToCount = drawPath, clipPath, restore, restoreToCount; return s

    def __exit__(s, *a):
        pen.NOTES = s.was
        for n, f in s.real.items(): setattr(skia.Canvas, n, f)

    def leave(s, c): n = c.getSaveCount(); s.clips = [q for q in s.clips if q[0] <= n]
    def clip(s, c, p, *a, **k): op = next((x for x in (*a, *k.values()) if isinstance(x, skia.ClipOp)), skia.ClipOp.kIntersect); q = skia.Path(); p.transform(c.getTotalMatrix(), q); s.clips = s.clips + [(c.getSaveCount(), op, q)]

    def around(s):
        """Who is being drawn, with which colours? The nearest palette and the nearest posed body on the way up"""
        f, P, b, head = sys._getframe(3), None, None, False
        for _ in range(40):
            if f is None: break
            L = f.f_locals; head |= os.path.basename(f.f_code.co_filename) in HEADS
            if P is None and hasattr(v := L.get('P'), 'keys') and 'skin' in v: P = v
            if b is None:
                for n in ('b', 's', 'q', 'self'):
                    o = L.get(n)
                    if o is not None and not isinstance(o, (str, float, int, np.ndarray)):
                        if hasattr(o, 'J') and hasattr(o, 'm1'): b = o; break
                        if hasattr(getattr(o, 'b', None), 'J'): b = o.b; break
            if P is not None and b is not None: break
            f = f.f_back
        if type(P).__name__ == 'Named': return None
        return P, str(getattr(b, 'who', None) or s.who or 'somebody'), b, head

    def scale(s, c): m = c.getTotalMatrix(); return m, abs(m.getScaleX() * m.getScaleY() - m.getSkewX() * m.getSkewY()) ** .5

    def fill(s, c, p, q):
        if q.getStyle() != skia.Paint.kFill_Style or q.getAlpha() < 200 or q.getBlendMode() != skia.BlendMode.kSrcOver: return
        a = s.around()
        if a is None: return
        P, who, b, head = a; m, z = s.scale(c); r = skia.Path(); p.transform(m, r); col = q.getColor(); s.F.append(dict(ours=OURS_(sys._getframe(2)), path=r, rgb=(col >> 16 & 255, col >> 8 & 255, col & 255), P=P, who=who, clips=s.clips, n=len(s.S), again=pen.AGAIN[-1] if pen.AGAIN else None))
        if head: s.heads[who] = max(s.heads.get(who, 0), z * HEAD)
        elif b is not None: s.heads.setdefault(who, 0)
        if b is not None: s.heads[who] = max(s.heads[who], b.u * HEAD * z)

    def stroke(s, c, q, w, colour):
        if c is not s.canvas: return
        s.mine = True; a = s.around() if w < 6 else None
        if a is None: return
        P, who, b, head = a; m, z = s.scale(c); M = np.array([[m.getScaleX(), m.getSkewX(), m.getTranslateX()], [m.getSkewY(), m.getScaleY(), m.getTranslateY()]]); s.S.append(dict(clips=s.clips, b=b, m=M, q=np.asarray(q, float)[:, :2] @ M[:, :2].T + M[:, 2], w=w * z, ours=OURS_(sys._getframe(2)), rgb=rgb(colour), who=who, P=P, n=len(s.F) , by=sys._getframe(2).f_code.co_name + ':%d' % sys._getframe(2).f_lineno, again=pen.AGAIN[-1] if pen.AGAIN else None))


def named(col, P, memo):
    """A colour -> (name of the material, 'lit', 'shade', 'light' or '')"""
    if P is None: return None, ''
    T = memo.setdefault(id(P), {})
    if not T:
        T['all'] = [(k, rgb(v)) for k, v in P.items() if isinstance(v, str) and v.startswith('#')]
        for k, v in T['all']: T.setdefault(v, k)
    if col in T: k = T[col]
    else:
        D = [(max(abs(a - b) for a, b in zip(v, col)), k) for k, v in T['all']]; d, k = min(D)
        if 'hair' in P and 'shine' in P:
            a, z, v = (np.array(x, float) for x in (rgb(P['hair']), rgb(P['shine']), col)); t = float((v - a) @ (z - a) / max(1., (z - a) @ (z - a)))
            if .1 < t < 1.1 and np.abs(a + t * (z - a) - v).max() < 6: return 'hair', 'light'
        if d > 24: return k, ''
    b = k.rstrip('23_+'); return b, 'light' if b == 'shine' else 'line' if k.endswith('_') else 'shade' if k[-1] in '23' else 'lit'


def way(q, n=24):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; u = np.linspace(0, d[-1], n); return np.stack([np.interp(u, d, q[:, i]) for i in (0, 1)], 1), float(d[-1])


def turn_of(q): a, b = q[5] - q[0], q[-1] - q[-6]; return math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], a @ b))


KITS = os.path.dirname(HERE)
def OURS_(f):
    while f is not None and os.path.basename(f.f_code.co_filename) in ('pen.py', 'parts.py', 'body.py'): f = f.f_back
    return f is not None and os.path.abspath(f.f_code.co_filename).startswith(os.path.join(KITS, 'kit'))


def outline(p, M, n=48):
    m = skia.PathMeasure(p, True); l = m.getLength()
    if l < 1: return None
    Q = np.array([(q.x(), q.y(), 1.) for q in (m.getPosTan(l * k / n)[0] for k in range(n))]); return Q @ M[:2].T


def axis(f, i, A, M, h):
    """A long narrow patch of shade or light as a stroke, None if it is no such thing"""
    q = outline(f['path'], M)
    if q is None: return None
    c = q.mean(0); u, v, w = np.linalg.svd(q - c, full_matrices=False); t, n = (q - c) @ w[0], (q - c) @ w[1]; l, b = np.ptp(t), np.ptp(n)
    if l < max(10., .05 * h) or b > .34 * l or A[i] < .25 * l * b * .5: return None
    k = np.linspace(t.min(), t.max(), 24); lo = t < np.median(t); mid = np.array([[x, n[np.argsort(abs(t - x))[:6]].mean()] for x in k]); return dict(p=c + mid @ w[:2], l=float(l), b=float(b), i=i, kind=f['kind'], name=f['name'], bend=0. if b < .12 * l else turn_of(c + mid @ w[:2]), again=f['again'], patch=True, by=f['tone'], ours=f['ours'], w=2)


def excused(again, kind):
    """Is this a row because it IS one? again: (what, why) of pen.repeats, pen.gathered"""
    if not again: return False
    what, why = (str(x).lower() for x in again); has = lambda W: any(w in what for w in W)
    if kind == 'hair': return has(IN_HAIR)
    if what == 'gathered': return kind in CLOTH and len(why) > 2
    return not has(NEVER) and (has(KNOWN) or len(why.split()) > 3)


def rows(L, least=NOTED):
    """Neighbours that are alike in length, bend and direction and stand at even distances -> [[strokes]], the longest first"""
    L = [q for q in L if not excused(q['again'], q['kind'])]; out = []
    if len(L) < least: return out
    m = np.array([q['p'][12] for q in L]); l = np.array([q['l'] for q in L]); b = np.array([abs(q['bend']) for q in L]); t = np.array([math.degrees(math.atan2(*(q['p'][-1] - q['p'][0])[::-1])) for q in L]); u = np.stack([np.cos(np.radians(t)), np.sin(np.radians(t))], 1); k = np.array([q['kind'] + str(bool(q.get('patch'))) for q in L])
    v = m[None] - m[:, None]; al = np.abs((v * u[:, None]).sum(2)); dist = np.hypot(v[..., 0], v[..., 1]); turn = np.abs((t[None] - t[:, None] + 90) % 180 - 90); r = l[None] / l[:, None]
    ok = (k[None] == k[:, None]) & (turn < 14) & (r > .7) & (r < 1.43) & (np.abs(b[None] - b[:, None]) < 18) & (al < .6 * l[:, None]) & (dist > 2.5) & (dist < 1.2 * l[:, None]) & (dist > 1.3 * al)
    done = set()
    for i in range(len(L)):
        for j in np.flatnonzero(ok[i]):
            c = [i, int(j)]; g = v[i, j]
            while True:
                e = np.hypot(*(v[c[-1]] - g).T); e[~ok[c[-1]]] = 1e9; e[c] = 1e9; n = int(e.argmin())
                if e[n] > .28 * np.hypot(*g): break
                g = v[c[-1], n]; c.append(n)
            if len(c) >= least: out.append(c)
    out.sort(key=len, reverse=True); R = []
    for c in out:
        if done & set(c): continue
        done |= set(c); g = np.hypot(*np.diff(m[c], axis=0).T); R.append(dict(n=len(c), even=round(float(g.std() / g.mean()), 2), like=round(float(l[c].std() / l[c].mean()), 2), turn=round(float(np.ptp(np.unwrap(np.radians(t[c] * 2))) * 90 / math.pi), 1), what=L[c[0]]['kind'], L=[L[x] for x in c]))
    return R


def mirrors(W, w, A, M, h):
    """Brows, eyes and locks that are one drawing turned over"""
    Q = []
    for i, f in enumerate(W.F):
        if f['who'] == w and A[i + 1] > 30 and f['kind'] in ('hair', 'eye') and (q := outline(f['path'], M, 60)) is not None and .10 * h < np.ptp(q, axis=0).max() < .6 * h: Q.append((f, q - q.mean(0), q.mean(0)))
    out = []
    fit = lambda a, b: min(float(np.sqrt(((a - np.roll(b, k, 0) @ rot(a, np.roll(b, k, 0))) ** 2).sum(1).mean())) for k in range(0, 60, 1))
    def rot(a, b): u, _, v = np.linalg.svd(b.T @ a); d = np.sign(np.linalg.det(u @ v)); return u @ np.diag([1, d]) @ v
    for i in range(len(Q)):
        for j in range(i + 1, len(Q)):
            (f, a, x), (g, b, y) = Q[i], Q[j]; s, r = (float(np.sqrt((q ** 2).sum(1).mean())) for q in (a, b))
            if f['rgb'] != g['rgb'] or abs(s / r - 1) > .03 or np.hypot(*(x - y)) < s: continue
            over = fit(a, (b * [-1, 1])[::-1]) / s
            if over < .025 and fit(a, b) / s > .06: out.append((f['name'], round(over, 3)))
    return out


def adrift(L, h):
    """(folds of a posed body that start at no joint, folds that were asked)"""
    n = of = 0
    for q in L:
        J = getattr(q['b'], 'J', None)
        if not J: continue
        P = np.array([np.asarray(v, float)[:2] for v in J.values()]) @ q['m'].T + q['o']; of += 1; n += min(np.hypot(*(P - q['p'][i]).T).min() for i in (0, -1)) > .45 * h
    return int(n), of


def inside(clips, p, IM):
    """Which of these points do the clips leave?"""
    ok = np.ones(len(p), bool); u = np.c_[p, np.ones(len(p))] @ IM[:2].T if clips else p
    for _, op, k in clips: ok &= np.array([k.contains(float(x), float(y)) for x, y in u]) == (op == skia.ClipOp.kIntersect)
    return ok


def count(W, M=None, size=(1920, 1080)):
    """M: points of the canvas -> points of the picture (3 x 3)"""
    M = np.eye(3) if M is None else M; IM = np.linalg.inv(M); R = W.real; memo = {}; sf = skia.Surface(*size); c = sf.getCanvas(); c.clear(skia.ColorBLACK); T = skia.Matrix.MakeAll(*map(float, M.ravel())); z = abs(np.linalg.det(M[:2, :2])) ** .5
    who = sorted({q['who'] for q in W.F}); K = [(0, '', '', '')]
    for i, f in enumerate(W.F):
        m, tone = named(f['rgb'], f['P'], memo); K.append((who.index(f['who']) + 1, labels.kind(m) if m else '', tone, m or '')); f['kind'], f['tone'] = K[-1][1:3]; f['name'] = m
        c.save(); c.setMatrix(T)
        for _, op, p in f['clips']: R['clipPath'](c, p, op, False)
        R['drawPath'](c, f['path'], skia.Paint(AntiAlias=False, Color=0xff000000 | i + 1)); R['restore'](c)
    a = sf.toarray(colorType=skia.kBGRA_8888_ColorType).astype(np.int32); I = a[..., 0] | a[..., 1] << 8 | a[..., 2] << 16; I[I > len(W.F)] = 0
    WHO, KIND, TONE, NAME = (np.array([k[j] for k in K], object if j else int) for j in range(4)); out = {}
    at = lambda q: I[np.clip(q[:, 1].round().astype(int), 0, size[1] - 1), np.clip(q[:, 0].round().astype(int), 0, size[0] - 1)]
    for q in W.S:                                                    # a stroke belongs to whoever is painted under it: a drawing may add folds to a posed body without saying whose they are
        q['p'], q['l'] = way(np.c_[q['q'], np.ones(len(q['q']))] @ M[:2].T); u = WHO[at(q['p'])]; own = who.index(q['who']) + 1 if q['who'] in who else 0; q['on'] = next((k for k in range(1, len(who) + 1) if (u == k).mean() > .7), own)
    for n, w in enumerate(who, 1):
        mine = WHO[I] == n; head = W.heads.get(w, 0) * z; o = out[w] = dict(head=round(head), seen=int(mine.sum())); h = head or 300.
        for name, tone in (('shades', 'shade'), ('lights', 'light')):
            ok = np.array([k[0] == n and k[2] == tone and (k[1] in ('hair',) if tone == 'light' else k[1] in ('skin', 'hair', *CLOTH)) for k in K]); g, _, st, _ = cv2.connectedComponentsWithStats(ok[I].astype(np.uint8), connectivity=8); A = st[1:, 4]; o[name] = int((A > max(30, ((.07 if tone == 'shade' else .02) * h) ** 2)).sum())
        L = []
        for q in W.S:
            if q['on'] != n: continue
            p, l = q['p'], q['l']; l0 = max(8., .05 * h)
            if l < l0: continue
            d = np.gradient(p, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1) * (q['w'] * z / 2 + 3); inn = (p > 1).all(1) & (p[:, 0] < size[0] - 1) & (p[:, 1] < size[1] - 1); x, y, m = at(p + N), at(p - N), at(p); see = inn & (m <= q['n']) & inside(q['clips'], p, IM)
            if see.sum() / 24 * l < l0: continue
            same = see & (WHO[x] == n) & (WHO[y] == n) & (NAME[x] == NAME[y]) & (x > 0); inner = same.sum() >= .7 * see.sum(); k = KIND[x[same]][same.sum() // 2] if inner else ''
            L.append(dict(b=q['b'], m=M[:2, :2] @ q['m'][:, :2], o=M[:2, :2] @ q['m'][:, 2] + M[:2, 2], side=np.r_[x[see], y[see]], ours=q['ours'], p=p, l=l, kind=k, inner=inner, rgb=q['rgb'], w=q['w'] * z, by=q['by'], again=q['again'], bend=turn_of(p)))
        o['folds'] = sum(q['kind'] in CLOTH and not excused(q['again'], q['kind']) for q in L); o['strands'] = sum(q['kind'] == 'hair' for q in L); C = []
        for q in L: any(max(abs(a - b) for a, b in zip(q['rgb'], v)) < 14 for v in C) or C.append(q['rgb'])
        o['adrift'], o['posed'] = adrift([q for q in L if q['kind'] in CLOTH], h); o['excused'] = sorted({': '.join(x for x in q['again'] if x) for q in L if q['again'] and excused(q['again'], q['kind'])})
        o['colours'] = len(C); o['L'] = L; A = np.bincount(I.ravel(), minlength=len(K)); F = [axis(f, i + 1, A, M, h) for i, f in enumerate(W.F) if f['who'] == w and A[i + 1] > 12 and f['tone'] in ('shade', 'light') and f['kind'] in ('hair', *CLOTH)]; F = [f for f in F if f]
        o['bands'] = [q for q in L if q['inner'] and q['kind'] in CLOTH and any((q['side'] == f['i']).sum() > .25 * len(q['side']) and .5 < f['l'] / q['l'] < 1.6 for f in F)]
        o['rows'] = rows([q for q in L if q['inner'] and q['kind']] + F); o['mirrors'] = mirrors(W, w, A, M, h)
    out[''] = I; return out


def lines(groups, pulled=()):
    """For a program with an ink of its own. {group: [strokes as points]} -> the rows in it. pulled: groups that have named what pulls them"""
    L = []
    for g, Q in groups.items():
        for q in Q: p, l = way(np.asarray(q, float)[:, :2]); L.append(dict(p=p, l=l, bend=turn_of(p), kind=str(g), again=None))
    return [r for r in rows(L) if r['what'] not in pulled]


def verdict(N):
    """What count() has found -> an answer like those of look.py; `numbers` holds everything that was counted"""
    found, near, of, asked, T = [], [], [], 0, {}
    for who, o in N.items():
        if not who: continue
        seen = [q for q in o['L'] if q['kind']]; add = lambda L, what, real='': L.append(dict(who=who, what=what, real=real)); T[who] = {k: v for k, v in o.items() if k not in ('L', 'rows', 'bands', 'mirrors')}; T[who].update(bands=len(o['bands']), mirrors=len(o['mirrors']), rows=[{k: r[k] for k in ('n', 'even', 'like', 'turn', 'what')} for r in o['rows']])
        if not seen: near.append(dict(who=who, what='painted, and this question could not measure it: no stroke of it was heard', real='', blind=True)); continue
        asked += len(seen); of.append(who)
        for r in o['rows']:
            x, y = np.mean([q['p'][12] for q in r['L']], 0); even = r['even'] <= EVEN and r['like'] <= ALIKE; add(found if r['n'] >= ROW and even else near, f"{r['n']} strokes in a row in {'the hair' if r['what'] == 'hair' else r['what']}, alike and evenly spaced, at {x:.0f}, {y:.0f}", f'bundles of 5 or 6, uneven')
        for k, m in MOST.items():
            top = m[bool(o['head']) and o['head'] < NEAR]
            if o[k] > 1.25 * top: add(near, f'{o[k]} {CALLED[k]}', f'up to {top}')
        if o['bands']: add(near, f"{len(o['bands'])} folds carry a shade of their own", 'none: a fold is a line')
        if o['adrift'] > max(4, .5 * o['posed']): add(near, f"{o['adrift']} of {o['posed']} folds start at no joint")
        for n, _ in o['mirrors']: add(near, f'two shapes of {n} are one drawing turned over')
    return {'pass': not found if asked else None, 'asked': asked, 'found': found, 'near': near, 'of': sorted(of), 'numbers': T}


def still(paint):
    """One picture as look.py paints it -> verdict"""
    s = skia.Surface(1920, 1080); c = s.getCanvas(); c.clear(0); was, pen.PAPER = pen.PAPER, True
    try:
        with Watch() as W: W.canvas = c; paint(c)
    finally: pen.PAPER = was
    return verdict(count(W))


def planted(kind='hair', n=9, uneven=0., word=None):
    """The lady of this kit, and n strokes side by side in her hair or on her skirt. uneven: how much their distances, lengths and directions differ"""
    import contextlib, random
    def f(c):
        import demo_people, ladies; P = ladies.Pal(ladies.LADY, 'room'); R = random.Random(4); r = lambda: R.uniform(-uneven, uneven); hair = kind == 'hair'; k = 2.7 if hair else 1.; c.save()
        if hair: c.translate(960, 440); c.scale(k, k); ladies.draw(c, 'room')
        else: demo_people.PICTURES['lady, three-quarter view'](c)
        x, y, step, l0 = (-42, -70, 7, 22) if hair else (892, 545, 9, 46); step *= min(1., 9 / n)
        with word() if word else contextlib.nullcontext():
            for i in range(n): x += step * (1 + 1.2 * r()); l = l0 * (1 + r()); pen.ink(c, [(x, y, 0), (x + l * (.05 + .2 * r()), y + l / 2, 0), (x + l * .7 * r(), y + l, 0)], 2.2 / k, P['hair_' if hair else 'dress_'])
        c.restore()
    return f


def proof():
    ok = True; R = lambda what, why='': lambda: pen.repeats(what, why); G = lambda at: lambda: pen.gathered(at)
    def say(good, what): nonlocal ok; ok &= bool(good); print(('  ' if good else '  WRONG ') + what, flush=True)
    for what, f, want in (('nine even strokes in the hair', planted(), False), ('nine uneven ones', planted(uneven=.8), True), ('nine even folds', planted('cloth'), False), ('nine uneven folds, and nobody says what pulls them', planted('cloth', uneven=.8), True), ('nine even folds that name what pulls them', planted('cloth', word=G('the band under the breast')), True), ('nine pleats that say so', planted('cloth', word=R('pleats')), True),
                          ('folds that call themselves folds', planted('cloth', word=R('folds', 'there are many of them here')), False), ('strokes in the hair that call themselves gathered', planted(word=G('the parting')), False), ('a word nobody knows, without a reason', planted('cloth', word=R('things')), False), ('five even strokes: a hint', planted(n=5), True)):
        r = still(f); say(r['pass'] is want, f"{what}: {r['found'][0]['what'] if r['found'] else 'passes'}")
    r = still(planted(n=5)); say(any('in a row' in w['what'] for w in r['near']), 'the hint is written down')
    r = still(planted(n=40, uneven=.9)); say(r['pass'] and any('strokes in the hair' in w['what'] for w in r['near']), 'forty uneven strokes in the hair: a number refuses nothing, it is a hint')
    def own_ink(c): P = {'skin': '#eeccaa', 'hair': '#332211', 'hair_': '#110000'}; c.drawPath(skia.Path().addCircle(900, 500, 200), pen.paint(P['hair'])); [c.drawPath(skia.Path().addRect(800 + 9 * i, 400, 802 + 9 * i, 480), pen.paint(P['hair_'])) for i in range(9)]
    r = still(own_ink); say(r['pass'] is None, f"a drawing with an ink of its own is not asked: {r['pass']}"); comb = [[(9 * i, 0), (9 * i + 1, 30), (9 * i, 60)] for i in range(8)]; say([q['n'] for q in lines({'hair': comb})] == [8] and not lines({'cuff': comb}, ['cuff']), 'its strokes can be asked as points')
    import demo_people as D
    for n, f in D.PICTURES.items(): r = still(f); say(r['pass'], f"{n}: {'; '.join(w['what'] for w in r['found']) or 'passes'}")
    import gentlemen, parts; was = parts.OLD; tones = lambda: (lambda P: len({P['coat2'], P['coat3']}))(parts.Pal(gentlemen.GENTLEMAN, 'room')); n = lambda: (sum(q['bands'] for f in D.PICTURES.values() for q in still(f)['numbers'].values()), tones()); a = n()
    try: parts.OLD = was - {'bareline', 'oneshade'}; b = n()
    finally: parts.OLD = was
    say({'bareline', 'oneshade'} <= was and b[0] < a[0] and (a[1], b[1]) == (2, 1), f'the two switches that wait for their test are off; switched on, folds with a shade of their own go from {a[0]} to {b[0]}, tones of shade from {a[1]} to {b[1]}')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__': import fewcheck, look; sys.exit(look.one(('few',), fewcheck.proof, __doc__))
