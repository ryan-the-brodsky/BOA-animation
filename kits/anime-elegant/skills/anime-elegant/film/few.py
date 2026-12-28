#!/usr/bin/env python3
"""few.py: rulers/fewcheck.py for a shot. The telling pictures (moments.py) are painted once more, small, and the ruler listens: rows of strokes that are alike and evenly spaced refuse the shot, everything that is only a number is a hint.

  few.py SHOT ... | all [-v]     ends with 1 if one is refused; -v: every number

It also keeps the list of the shots that stood here before this question came: FILM/simple.json {"old": [shots]}. They get hints and are never refused in retrospect, here and in address.py. The list writes itself, once: whatever a gate without this question had already answered is old.
start.py gives a new film an empty one. Whoever draws an old shot anew takes it out of the list."""
import json, os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), d) for d in ('kit', 'rulers')]; sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np
import fewcheck
from fewcheck import RULER
MOST = 6                                                                           # pictures of a shot


def old(id):
    """Did this shot stand here before anybody asked it these two questions?"""
    import cut as M, gate; p = f'{M.FILM}/simple.json'
    if not os.path.exists(p):
        L = []
        for i in M.ORDER:
            f = f'{gate.folder()}/{i}.json'
            if os.path.exists(f) and json.load(open(f, encoding='utf-8')).get('piece') and 'few' not in json.load(open(f, encoding='utf-8'))['checks']: L.append(i)
        gate.write(p, {'old': L})
    return str(id) in json.load(open(p, encoding='utf-8')).get('old', ())


def heard(T, t):
    """[what fewcheck counts in each figure layer of picture t]"""
    import cut as M; C = M.Camera(T, 1 / 8); out, was = [], M.paint_figure
    for L in T.layers:
        if L['kind'] != 'figure' or not L['start'] <= t < L['end']: continue
        W = fewcheck.Watch(); W.who = L['who'] if isinstance(L['who'], str) else getattr(L['who'], '__name__', 'somebody')
        def paint(c, *a):
            W.canvas = c
            with W: was(c, *a)
        M.paint_figure = paint
        try: r = C.figure(L, t)
        finally: M.paint_figure = was
        if W.canvas is None: continue
        at = tuple(a + b for a, b in zip(M._v(L.get('move', (0, 0)), t), C.region(L))); m = C.matrix(*C.cam(t), L['depth'], r[1][1], at, L.get('size', 1.)); g = lambda i: m.get(i) / C.s
        out.append(fewcheck.count(W, np.array([[g(0), g(1), g(2)], [g(3), g(4), g(5)], [0, 0, 1.]])))
    return out


def check(id, T=None, used=None, path=None, eyes=None):
    """The gate's question"""
    import cut as M, moments; T = T or M.table(id); found, near, of, asked, N = {}, {}, set(), 0, {}
    for t in moments.of(T, MOST) if any(L['kind'] == 'figure' for L in T.layers) else ():
        for q in map(fewcheck.verdict, heard(T, t)):
            asked += q['asked']; of |= set(q['of'])
            for who, n in q['numbers'].items(): N[who] = n if n['seen'] >= N.get(who, n)['seen'] else N[who]
            for D, k in ((found, 'found'), (near, 'near')): [D.setdefault((w['who'], w['what'].split(', at ')[0].lstrip('0123456789 ')), dict(w, picture=t + 1)) for w in q[k]]
    F, H = list(found.values()), [w for w in near.values() if not (w.get('blind') and w['who'] in of)]
    if F and old(id): H, F = [dict(w, old=True) for w in F] + H, []
    return {'pass': not F if asked else None, 'limit': fewcheck.ROW, 'asked': asked, 'of': sorted(of), 'found': F, 'near': H, 'numbers': N}


if __name__ == '__main__':
    A = [a for a in sys.argv[1:] if a != '-v']
    if not A: sys.exit(print(__doc__) or 2)
    import cut as M; M.load(); bad = 0
    for i in M.ORDER if A == ['all'] else A:
        q = check(i); bad += q['pass'] is False; print(i, {None: 'NOT ASKED', True: 'passes', False: 'REFUSED'}[q['pass']], *[f"\n     {'' if w in q['found'] else 'hint: '}{w['who']}: {w['what']} (picture {w['picture']})" for w in q['found'] + q['near']], *([f'\n     {w}: {n}' for w, n in q['numbers'].items()] if '-v' in sys.argv else []))
    sys.exit(bool(bad))
