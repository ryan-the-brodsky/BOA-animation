#!/usr/bin/env python3
"""twice.py: is a drawing the same when it is drawn a second time? The film draws every state once and shows that drawing again whenever the state comes back. If the hand that draws remembers something, the first drawing lies elsewhere than all later ones, and the person jumps whenever a state changes.
(One figure measured her own head after her first drawing had tilted it, and sprang up 93 points each time she opened her mouth. Every other question had passed her. Of 160 drawings of one film three did that.)

  twice.py ID ... | all     what it says about these shots
  check(id)                 the gate's question `twice`
  twice.py proof            a hand that remembers must be named, one that does not must pass

Every figure of a shot is drawn in its first state, then in the state that differs most from it, then in the first one again. If more than SAME of the picture has changed, it is refused.
Whoever remembers has done so after the first drawing. So this can be asked only by a program that has drawn nothing yet: coverage.py does it before anything else, in the process of its own that the gate starts for each shot.
Cure: measure before the first line, once, and never write into anything that the next drawing reads."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np, skia
SAME, RULER = .0004, 1                                            # so much of the picture may differ: the rounding of a line. The figures that jumped had .07 and .11, 42 right ones nothing at all; RULER goes up whenever this file refuses more than before (gate.py)


def differ(draw, one, *others):
    """The share of points that are different when `one` is drawn again after one of the others, the first that this drawing knows. draw(state) -> picture"""
    a = draw(one).astype(int)
    for q in others:
        try: draw(q); break
        except Exception: pass                                    # it does not know this mouth
    return float((np.abs(a - draw(one)).max(2) > 24).mean())


def look(T):
    """-> {'asked': so many drawings, 'found': [...]}. Only in a program that has drawn nothing yet"""
    import cut as M, pen, posed; asked, found = 0, []
    for L in T.layers:
        if L['kind'] != 'figure': continue
        a, z = L['start'], max(L['start'], min(L['end'], T.n) - 1); one, light, _ = T.state(L, a); other = max((T.state(L, a + (z - a) * u // 6)[0] for u in range(1, 7)), key=lambda q: sum(str(q.get(k)) != str(v) for k, v in one.items()))
        speaks = [dict(other, mouth='half' if one['mouth'] == 'open' else 'open')] if one.get('mouth') is not None and str(other.get('mouth')) == str(one['mouth']) else []      # nobody speaks in this shot, but the same drawing speaks in another one
        f, (x, y), size = M._drawer(L['who'], L['view']), L['at'], float(M._v(L['scale'], a)); name = L['who'] if isinstance(L['who'], str) else '+'.join(posed.SHOTS[one['shot']]['order']) if L['who'] is posed.draw else getattr(f, '__name__', '?')
        def draw(st):
            s = M.surface(960, 540); c = s.getCanvas(); c.clear(0); c.scale(.5, .5); c.translate(float(x), float(y)); c.scale(-size if L['flip'] else size, size); pen.BASE, pen.PAPER = .5, True
            try: M.paint_figure(c, f, light, st)
            finally: pen.PAPER = False
            return s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
        asked += 1; v = differ(draw, one, *speaks, other)
        if v > SAME: found.append(dict(who=name, what=f'is another drawing when it is drawn a second time ({100 * v:.1f} % of the picture): it remembers something, and jumps whenever a state comes back. Whatever it measures has to be measured before the first line, once', real='', picture=a + 1, pictures=T.n, share=round(v, 4)))
    return dict(asked=asked, found=found)


def check(id, T=None, used=None, path=None, eyes=None):
    import coverage; q = coverage.noted(id, 'twice', RULER)
    if q is None: q = dict(asked=0, found=[dict(who='this shot', what='nobody could draw it twice', real='', picture=1, pictures=1)])
    return {'pass': (not q['found']) if q['asked'] or q['found'] else None, 'limit': SAME, 'near': [], **q}


def proof():
    def hand(remembers):
        at = [0]
        def draw(q): p = np.zeros((100, 100, 4), np.uint8); p[30 - at[0]:60 - at[0], 20:50] = 200; p[70:74, 20:20 + 5 * q] = 90; at[0] = 9 * remembers; return p
        return draw
    V = [differ(hand(r), 1, 4) for r in (True, False)]; ok = V[0] > SAME >= V[1]; print(f'a hand that remembers: {100 * V[0]:.1f} % of the picture; one that does not: {100 * V[1]:.1f} %'); print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: sys.exit(print(__doc__) or 2)
    if A == ['proof']: sys.exit(proof())
    import coverage, cut as M; M.load(); bad = 0
    for i in M.ORDER if A == ['all'] else A: coverage.check(i); q = check(i); bad += q['pass'] is False; print(i, {None: 'nothing to ask', True: 'passes', False: 'REFUSED'}[q['pass']], f"({q['asked']} drawings)", *[f"\n     {w['who']} {w['what']}" for w in q['found']])
    sys.exit(bool(bad))
