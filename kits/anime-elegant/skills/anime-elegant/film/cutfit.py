#!/usr/bin/env python3
"""cutfit.py: the cut INTO a shot, and whoever slides through a shot as one piece. Out of the table, no picture is drawn.

jump    The same person stands before and after the cut, nearly as large, and either the wall behind is the same or the head has hardly turned. Then the picture jumps instead of cutting.
        Cure: a quarter larger or a quarter smaller, or another wall AND a turn of 30 degrees.
slide   A portrait goes up or down as one piece by more than 24 pixels, and neither head nor trunk turns with it: a bust on a lift. Cure: the head bends on its neck, or the camera moves. Somebody who rises and leans while doing so does not slide.
A cut or a slide that is MEANT so stands in FILM/meant.json with its reason: {"105>106": "the same picture a year later, only the tree has grown", "207": "she falls into his arms"}. An empty reason counts as none.

  cutfit.py            every shot of this film        cutfit.py ID ...        check(id): the gate's question `cut`        proof"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
SMALL, LARGE, TURN, SLIDE, BENDS = .75, 1.34, 30, 24, 3; ANGLE = {'side': 90, '34': 45, 'front': 0}
v = lambda x, t: x(t) if callable(x) else x


def seen(id):
    """Who stands how large and turned how far in this shot, at its first and at its last picture; which walls; who slides"""
    import cut as M, stage; W, old = [], stage._place
    def spy(mod, name, view, *a, **k): W.append(f'{name} {view}'); return old(mod, name, view, *a, **k)
    stage._place = spy
    try: T = M.table(id)
    finally: stage._place = old
    P = [L for L in T.layers if L['kind'] == 'figure' and isinstance(L['who'], str) and L['view'] in ANGLE and float(v(L['scale'], L['start'])) >= 1.45]
    def at(t, zoom): return {L['who']: (ANGLE[L['view']] * (-1 if L['flip'] else 1), float(v(L['scale'], t)) * zoom) for L in P if L['start'] <= t < L['end']}
    S = []
    for L in P:
        T_ = range(L['start'], min(L['end'], T.n)); bends = max((max(q) - min(q) for q in ([float(v(L['state'].get(k, 0) or 0, t)) for t in T_] for k in ('tilt', 'lean', 'bow')) if q), default=0)
        if bends >= BENDS: continue
        for y, k in ((lambda t: v(L['state'].get('dy', 0), t), float(v(L['scale'], 0))), (lambda t: v(L['move'], t), 1.)):
            q = [y(t) for t in range(L['start'], min(L['end'], T.n))]; q = [a[1] if isinstance(a, tuple) else a for a in q]; h = (max(q) - min(q)) * k if q else 0
            if h > SLIDE: S.append((L['who'], h))
    first, last = at(0, T.cam[0][1]), at(T.n - 1, T.cam[-1][1])
    if any(L['kind'] == 'figure' and not isinstance(L['who'], str) for L in T.layers):                                     # posed people: the figure knows how large and how far turned a head is
        import company; R = company.look(id)['rows']
        for q, r in ((first, R[0]), (last, R[-1])): q.update({w: tuple(p['head']) for w, p in r['people'].items() if w not in q and company.visible(p) and p['head'][1] >= .8})      # a head of 190 points and more
    return dict(first=first, last=last, walls=W, slides=S, n=T.n)


def meant():
    f = where.film() + '/meant.json'
    return {k: w for k, w in json.load(open(f, encoding='utf-8')).items() if str(w).strip()} if os.path.exists(f) else {}


def jumps(a, b):
    """Two shots as seen() describes them -> [(who, how much larger, how far turned, the same wall?)]"""
    out = []; same = bool(set(a['walls']) & set(b['walls']))
    for w in sorted(a['last'].keys() & b['first'].keys()):
        (ta, sa), (tb, sb) = a['last'][w], b['first'][w]; q, d = sb / sa, abs(ta - tb)
        if SMALL < q < LARGE and (same or d < TURN): out.append((w, q, d, same))
    return out


def check(id):
    import cut as M; F, OK = [], meant(); O = list(M.ORDER); i = O.index(id); b = seen(id); a = seen(O[i - 1]) if i else None
    for w, q, d, same in jumps(a, b) if a else ():
        if f'{O[i - 1]}>{id}' in OK: continue
        F.append(dict(who=w, what=f"the cut from {O[i - 1]} jumps: {w} is x{q:.2f} as large as before and turned by {d} degrees{', before the same wall' if same else ''}; a quarter larger or smaller, or another wall and a turn", picture=1, pictures=b['n'], real=''))
    for w, h in b['slides']:
        if id not in OK: F.append(dict(who=w, what=f'{w} slides {h:.0f} pixels up or down as one piece; let the head bow on its neck, or move the camera', picture=1, pictures=b['n'], real=''))
    both = sorted(a['last'].keys() & b['first'].keys()) if a else []; return {'pass': not F, 'limit': LARGE, 'asked': len(both) + len(b['first']), 'of': both, 'found': F, 'near': []}      # of: who is in both pictures and was compared


def proof():
    ok = True; f = lambda s, t, w, n='x': dict(first={n: (t, s)}, last={n: (t, s)}, walls=[w], slides=[], n=50)
    for name, a, b, want in (('from the side to three quarters before the same wall, the same size', f(2.4, 90, 'salon tea'), f(2.5, 45, 'salon tea'), 1), ('the same a third larger', f(2.4, 90, 'salon tea'), f(3.3, 45, 'salon tea'), 0),
                             ('another wall, not turned, same size', f(2.4, 45, 'salon tea'), f(2.4, 45, 'salon door'), 1), ('another wall and turned to us', f(2.4, 45, 'salon tea'), f(2.4, 0, 'salon door'), 0), ('another person', f(2.4, 45, 'salon tea'), f(2.4, 45, 'salon tea', 'y'), 0)):
        good = len(jumps(a, b)) == want; ok &= good; print(('  ' if good else '  WRONG ') + name + ':', 'refused' if jumps(a, b) else 'passes')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['proof']: sys.exit(proof())
    where.film(); import cut as M; M.load(); n = 0
    for id in sys.argv[1:] or M.ORDER:
        r = check(id); n += not r['pass']; [print(f"  {id}: {q['what']}") for q in r['found']]
    print(f'{n} shots with a jump or a slide, {len(meant())} meant so'); sys.exit(1 if n else 0)
