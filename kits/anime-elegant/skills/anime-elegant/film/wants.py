#!/usr/bin/env python3
"""wants.py [NAME ...]          what the film asks of a person, a wide picture, a place or a painted world.
For each shot: length, place and size in the frame, light, the sentence of the shot, and every state with the values it runs through. Without names: everything the film uses, with its shots.
A draughtsman needs nothing else from the scene files, and nothing can be forgotten in an order."""
import sys, os, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
where.film()
import numpy as np, cut as M, stage as S
PLACES = []
S._place = lambda module, fn, view, colours, **k: PLACES.append((fn, view, {a: b for a, b in k.items() if b or a != 'blur'})) or np.zeros((8, 8, 3), np.uint8)


def short(x):
    if isinstance(x, float): return f'{x:.2f}'.rstrip('0').rstrip('.') if x else '0'
    if isinstance(x, (tuple, list)): return '(' + ', '.join(short(v) for v in x) + ')'
    return str(x)


def path(v, a, b):
    """The values a state runs through, in few words."""
    if not callable(v): return short(v)
    L = []
    for t in range(a, max(a + 1, b)):
        try: x = v(t)
        except Exception as e: return f'? ({str(e)[:40]})'
        x = float(x) if isinstance(x, (int, float, np.floating)) and not isinstance(x, bool) else x
        if not L or L[-1][1] != x: L.append((t, x))
    X = [x for _, x in L]
    if all(isinstance(x, str) for x in X): return ' '.join(dict.fromkeys(X))
    if all(isinstance(x, float) for x in X): return short(X[0]) if len(X) == 1 else f'{short(X[0])} to {short(X[-1])}' + ('' if {min(X), max(X)} <= {X[0], X[-1]} else f', between {short(min(X))} and {short(max(X))}') + f' (pictures {L[0][0]} to {L[-1][0]})'
    return short(X[0]) if len(X) == 1 else f'{short(X[0])} to {short(X[-1])}'


def cell(f, n): return dict(zip(f.__code__.co_freevars, [c.cell_contents for c in (f.__closure__ or ())])).get(n)


def collect():
    M.load(); R = collections.OrderedDict()
    def add(kind, name, id, text): R.setdefault((kind, name), []).append((id, text))
    for id in M.ORDER:
        PLACES.clear()
        try: T = M.table(id)
        except Exception as e: print(f'{id}: {type(e).__name__}: {e}'); continue
        for L in T.layers:
            a, b = L['start'], L['end']
            if L['kind'] == 'figure':
                w = L['who'] if isinstance(L['who'], str) else 'a function: ' + getattr(L['who'], '__qualname__', '?'); st = {k: path(v, a, b) for k, v in L['state'].items()}
                li = L['light'] if not callable(L['light']) else L['light'](a)
                add('person', w + ('' if L['view'] == '34' else ':' + L['view']), id, f"{(b - a) / 24:.1f} s, at {short(L['at'])}, scale {path(L['scale'], a, b)}{', mirrored' if L['flip'] else ''}{', blurred' if L['blur'] else ''}, light {li}" + ''.join(f'\n        {k}: {v}' for k, v in st.items()))
            else:
                f = L['src']; own = getattr(f, '__qualname__', type(f).__name__)                                              # a name card is no function, but it can be called
                if callable(f) and own.startswith('V.'): add('world', cell(f, 'name'), id, f"{(b - a) / 24:.1f} s, {'ground' if L['kind'] == 'ground' else 'on top (transparent)'}, one picture for {L['hold']}" + ''.join(f'\n        {k}: {path(v, a, b)}' for k, v in cell(f, 'k').items()))
                elif callable(f) and not own.startswith(('G.', 'Card')):
                    for t in (a, (a + b) // 2, b - 1):
                        try: f(t)
                        except Exception: pass
        for fn, v, k in dict.fromkeys((fn, v, tuple(sorted((a, str(b)) for a, b in k.items()))) for fn, v, k in PLACES): add('place', f"{fn}('{v}')", id, f"{T.n / 24:.1f} s" + ''.join(f', {a} {b}' for a, b in k))
    return R


if __name__ == '__main__':
    R = collect(); names = sys.argv[1:]; seen = {id: ' '.join(M.CUTS[id]['say'].split()) if 'say' in M.CUTS[id] else M.CUTS[id].get('words', '') for id in M.ORDER}
    if not names:
        for kind in ('person', 'place', 'world'): print(f'\n{kind}s: ' + '; '.join(f'{n} ({", ".join(dict.fromkeys(i for i, _ in v))})' for (k, n), v in R.items() if k == kind))
    for n in names:
        hit = [(k, v) for k, v in R.items() if k[1] == n or k[1].split(':')[0] == n or k[1].startswith(n + '(')]
        if not hit: print(f'{n}: not asked for')
        for (k, m), v in hit:
            print(f'\n{m} ({k})')
            for id, text in v: print(f'    {id}: {seen[id]}\n        {text}')
