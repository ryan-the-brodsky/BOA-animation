#!/usr/bin/env python3
"""cardfree.py: no name card, title or miniature lies across a face. (In one film the corner of a name card lay over the cheek and the jaw of the man whom it introduced, and every other ruler had passed it.)

  cardfree.py [SHOT ...]          every shot that has a card, a title or a miniature
  cardfree.py proof               planted places: a card over the cheek must be refused, one beside the face must pass
  check(T, body.USED)             -> {'pass', 'limit', 'asked', 'found', 'near'}: asked from the table, without filming
  zones(C, t)                     where the faces are in picture t: [(who, [(x, y) ...])], points from the brows to the chin on the finished picture
  Card                            a name card that looks where the faces are and goes where it touches none (stage.card)

A face is measured, not guessed: in all portraits of this construction the brows lie 5 units below the origin and the chin 150 (21 portraits: eyes 16 to 71, chin 145 to 170), the far cheek at -86, the near one before the ear at +45 (three quarters), 62 to both sides (front), -94 to +25 (side)."""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import numpy as np
LONG, SHARE, AIR = 8, .03, 44                                     # pictures a face may be touched (a card that flies in may pass it); share of the face that counts as touched; free pixels a card keeps from a face
FACE = {'34': (-20., 66.), 'front': (0., 62.), 'side': (-34., 60.)}; MID, HIGH = 78., 74.      # middle and half width of a face in units of the kit; its middle and half height below the origin


def oval(cx, cy, rx, ry, rings=(.25, .5, .75, 1.), n=28): return [(cx, cy)] + [(cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)) for k in rings for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def value(v, t): return v(t) if callable(v) else v


def zones(C, t, before=None, posed=None):
    """The faces that picture t shows. before: only of layers below this one. posed: {(file) ...} the notes of the posed bodies (body.USED), whose heads are known only after they have been worked out."""
    F = []; z, x, y, r = C.cam(t)
    for i, L in enumerate(C.T.layers):
        if L is before: break
        if L['kind'] != 'figure' or L['view'] not in FACE or not isinstance(L['who'], str) or not L['start'] <= t < L['end'] or value(L['alpha'], t) < .3 or float(value(L['blur'], t) or 0) > 6: continue
        s = float(value(L['scale'], t))
        if s < 1.45: continue                                     # at scale 1 a figure is a whole picture with posed bodies in it: those come from their own notes
        mx, my = value(L['move'], t); q = C.matrix(z, x, y, r, L['depth']); cx, rx = FACE[L['view']]; f = -1 if L['flip'] else 1
        P = [q.mapXY(L['at'][0] + mx + f * u * s, L['at'][1] + my + v * s) for u, v in oval(cx, MID, rx, HIGH)]; F.append((L['who'], [(p.x() / C.s, p.y() / C.s) for p in P]))
    if posed:
        import facefree, json
        for f, u in posed.items():
            if not os.path.exists(f): continue
            d = json.load(open(f)); K = sorted(d['drawings'], key=float); k = [k for k in K if float(k) <= t + 1] or K[:1]; who = u['people'] if isinstance(u, dict) else u
            for w, e in d['drawings'][k[-1]]['people'].items():
                g = facefree.face(e) if w in who else None
                if g:
                    P = list(g[0].values()); m = np.mean(P, 0); q = C.matrix(z, x, y, r, 1.); F.append((w, [(lambda p: (p.x() / C.s, p.y() / C.s))(q.mapXY(float(a), float(b))) for a, b in [*P, m, *[(p + m) / 2 for p in P]]]))
    return F


def is_sheet(L): return L['kind'] == 'over' and L.get('mode', 'over') == 'over' and (isinstance(L['src'], np.ndarray) or hasattr(L['src'], 'sheet'))


def covered(C, L, t, F):
    """Which faces of F lie under sheet L in picture t, and how much of each."""
    if not L['start'] <= t < L['end'] or float(value(L['alpha'], t)) < .4: return {}
    a = L['src'](t) if callable(L['src']) else L['src']
    if a is None or a.ndim < 3 or a.shape[2] < 4: return {}
    z, x, y, r = C.cam(t); m = C.matrix(z, x, y, r, L['depth'], a.shape[0] / 1080, value(L['at'], t), L.get('size', 1.)); ok, back = (lambda w: (w is not None, w))(_inverse(m)); out = {}
    for who, P in F:
        n = 0
        for px, py in P:
            q = back.mapXY(px * C.s, py * C.s); i, j = int(q.y()), int(q.x()); n += 0 <= i < a.shape[0] and 0 <= j < a.shape[1] and a[i, j, 3] > (.45 if a.dtype != np.uint8 else 115)
        if n / len(P) > SHARE: out[who] = max(out.get(who, 0), n / len(P))
    return out


def _inverse(m):
    import skia; w = skia.Matrix(); return w if m.invert(w) else None


def check(T, used=None):
    import cut as M; C = M.Camera(T, .25); S = [L for L in T.layers if is_sheet(L)]; worst, asked = {}, 0
    for L in S:
        step = 2; pics = range(L['start'], min(L['end'], T.n), step)
        for t in pics:
            F = zones(C, t, before=L, posed=used); asked += len(F)
            for who, share in covered(C, L, t, F).items():
                w = worst.setdefault(who, dict(who=who, picture=t, pictures=0, share=0.)); w['pictures'] += step; w['share'] = max(w['share'], share)
    for w in sorted(worst.values(), key=lambda w: -w['pictures']):
        w['what'] = f"a card or title lies over {100 * w['share']:.0f} % of the face for {w['pictures']} pictures"; w['real'] = ''; w['share'] = round(w['share'], 3)
    found = [w for w in worst.values() if w['pictures'] > LONG]; return {'pass': None if not asked else not found, 'limit': LONG, 'asked': asked, 'found': found, 'near': []}


class Card:
    """A name card that finds its place. C.over(card('Name', 'line'), hold=2, at=keys(... from outside the frame ...)): when it is drawn for the first time it looks at all faces that the shot shows while it lies there, and takes the largest place that keeps AIR pixels from each of them: beside the face, below it, above it, on the left or on the right (from there it also comes in from the right). No place: the shot stops, instead of a card over a face."""
    sheet = 'card'; PLACES = ((1., 715), (.92, 742), (.92, 905), (.84, 925), (.76, 940), (.68, 955), (.84, 175), (.72, 160))      # size, height of its middle on the picture

    def __init__(s, name, line): s.name, s.line, s.T, s.img = name, line, None, None

    def bind(s, T, L): s.T, s.L = T, L

    def shape(s, size, y, right=False, air=0):
        P = [(-80, 590), (1130, 530), (1050, 860), (-80, 900)]; P = [(-80 + (u + 80) * size, y + (v - 715) * size) for u, v in P]; m = np.mean(P, 0) if air else 0
        if air: P = [(u + air * np.sign(u - m[0]), v + air * np.sign(v - m[1])) for u, v in P]
        return [(1920 - u, v) for u, v in P] if right else P

    def place(s):
        import cut as M; C = M.Camera(s.T, .25); at = s.L['at']; t0, t1 = s.L['start'], min(s.L['end'], s.T.n); pics = sorted({*range(t0, t1, max(1, (t1 - t0) // 10)), t1 - 1}); F = [p for t in pics if float(value(s.L['alpha'], t)) > .3 and abs(value(at, t)[0]) < 60 for _, P in zones(C, t, before=s.L) for p in P]
        for size, y in s.PLACES:                                    # a large card on the other side is better than a small one on this side
            for right in (False, True):
                if not any(_in(p, s.shape(size, y, right, AIR)) for p in F): return size, y, right
        raise ValueError(f'shot {s.T.id}: the card of {s.name} finds no place where it touches no face. Another picture for the card, or a smaller head')

    def __call__(s, t):
        if s.img is None:
            from stage import surface, arr, lettering, skia; size, y, right = s.where = s.place() if s.T is not None else (1., 715, False)
            if s.T is not None: at, d = s.L['at'], -1 if right else 1; s.L['at'] = lambda t: (d * value(at, t)[0], 0)      # of the way that the table gives only the sideways part counts: the height is the card's own
            S = surface(1920, 1080); c = S.getCanvas(); c.clear(0); X = (lambda u: 1920 - u) if right else (lambda u: u); turn = 2.6 if right else -2.6; Q = [(-80, 606), (1106, 548), (1032, 842), (-80, 882)]
            for P, q in ((s.shape(size, y, right), (240, 206, 120)), ([(X(-80 + (u + 80) * size), y + (v - 715) * size) for u, v in Q], (36, 58, 50))): p = skia.Path(); p.addPoly([skia.Point(float(u), float(v)) for u, v in P], True); c.drawPath(p, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*q)))
            a = arr(S)
            for text, big, font, colour, it, v in ((s.name, 92, 'big', '#fff6e2', False, 690), (s.line, 56, 'roman', '#f0ce78', True, 800)):
                b = lettering(text, big * size, font, colour, italic=it, at=(X(-80 + 600 * size), y + (v - 715) * size), turn=turn, jitter=0 if it else 2); a = a * (1 - b[..., 3:]) + b
            s.img = a
        return s.img


def _in(p, P):
    """Does point p lie in this polygon?"""
    x, y = p; ok = False
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0: ok = not ok
    return ok


def _table(sheet, at=(1240, 420), scale=2.5, view='34', flip=False, n=48):
    import cut as M; T = M.Table(dict(id='999', n=n, lines=[])); T.figure('gentlemen', view, at=at, scale=scale, flip=flip, blink=None); T.over(sheet, hold=2); return T


def proof():
    import stage as S; ok = True; J = []
    old = Card('A long name on a card', 'and what he is'); old.bind = lambda T, L: None                                      # it does not know the table, so it lies where it lay once: over his cheek
    J.append(('a card that does not look, over his cheek', check(_table(old))['pass'], False))
    J.append(('the same card, which looks for its own place', check(_table(S.card('A long name on a card', 'and what he is')))['pass'], True))
    J.append(('a person in the middle of the picture', check(_table(S.card('A name', 'a few words more'), at=(960, 440), scale=2.35))['pass'], True))
    T = _table(S.card('A name', 'a word'), at=(640, 420), flip=True); r = check(T)['pass']; J.append(('a person on the left: the card goes to the right', r and T.layers[-1]['src'].where[2], True))
    J.append(('a title across the eyes', check(_table(S.lettering('TITLE HERE', 200, at=(1180, 520))))['pass'], False)); J.append(('the same title under the chin', check(_table(S.lettering('TITLE HERE', 120, at=(960, 980))))['pass'], True))
    try: check(_table(S.card('X', 'y'), at=(1060, 100), scale=9.)); J.append(('a face that fills the picture leaves no place', 'drawn', 'stops'))
    except ValueError: J.append(('a face that fills the picture leaves no place', 'stops', 'stops'))
    for name, got, want in J: good = got == want; ok &= good; print(('  ' if good else '  WRONG ') + name + ':', {True: 'passes', False: 'refused', None: 'nothing to check'}.get(got, got))
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    where.film()
    if sys.argv[1:] == ['proof']: sys.exit(proof())
    import cut as M; M.load(); bad = 0
    for id in sys.argv[1:] or M.ORDER:
        T = M.table(id)
        if any(is_sheet(L) for L in T.layers): r = check(T); bad += r['pass'] is False; print(id, {True: 'free', False: 'OVER A FACE', None: 'no face in the picture'}[r['pass']], *[f"{w['who']}: {w['what']}" for w in r['found']])
    sys.exit(bool(bad))
