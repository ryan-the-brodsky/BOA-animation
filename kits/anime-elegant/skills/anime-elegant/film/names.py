#!/usr/bin/env python3
"""names.py: words that a program uses and nobody defines. Python says so only at the moment when it comes to that line, and in a film that is when the shot is drawn, an hour later in the queue, at the end of a log that nobody reads.
(A remark had been written into the middle of a line and took the rest of it away. For three hours two people of that film could not be drawn, and nobody knew.)

  names.py             every program of this film: its scenes, its people and places, own.py, the folders it shares. Nothing to say: ends with 0
  names.py proof       a remark in the middle of a line, a word that was renamed in one place only, a line that is none: each is named; seven things that only look like it are not

Nobody has to start it. cut.py asks before it draws anything: a shot that stands on such a line is not put into the queue, all others go on. gate.py film and line_state.py ask as well, and selftest.py asks the programs of the kit itself. Two tenths of a second for a film."""
import ast, builtins, importlib, os, re, symtable, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
KNOWN = {}                                                        # {file: (what it said, its names)}


def fills(tree):
    """Names that a file writes into itself while it runs: globals()['brow'] = ... None: it makes some that nobody can know, and cannot be asked"""
    of_all = lambda q: isinstance(q, ast.Call) and isinstance(q.func, ast.Name) and q.func.id == 'globals'; N = set()
    for q in ast.walk(tree):
        if isinstance(q, ast.Call) and (isinstance(q.func, ast.Name) and q.func.id == 'exec' or isinstance(q.func, ast.Attribute) and q.func.attr == 'update' and of_all(q.func.value)): return None
        if isinstance(q, ast.Subscript) and isinstance(q.ctx, ast.Store) and of_all(q.value):
            if not isinstance(q.slice, ast.Constant): return None
            N.add(q.slice.value)
    return N


def made(table): return {s.get_name() for s in table.get_symbols() if s.is_assigned() or s.is_imported() or s.is_namespace()}


def inner(table):
    """Every function and class of a file, also those inside others"""
    for t in table.get_children(): yield t; yield from inner(t)


def offered(path, places, deep=0):
    """All names at the top of a file, with those that come by `from x import *`. None: it makes some while it runs, or takes them from a program that nobody finds"""
    said = open(path, encoding='utf-8').read()
    if path in KNOWN and KNOWN[path][0] == said: return KNOWN[path][1]
    tree = ast.parse(said); own = fills(tree)
    if own is None: return None
    top = symtable.symtable(said, path, 'exec'); N = own | made(top) | {s.get_name() for t in inner(top) for s in t.get_symbols() if s.is_declared_global() and s.is_assigned()}
    for n in ast.walk(tree):
        if not isinstance(n, ast.ImportFrom) or n.names[0].name != '*': continue
        f = next((f for f in (f'{d}/{n.module}.py' for d in (os.path.dirname(path), *places)) if os.path.isfile(f)), None)
        if f: more = offered(f, places, deep + 1) if deep < 12 else None
        else:
            try: more = set(dir(importlib.import_module(n.module)))      # numpy, math
            except ImportError: more = None
        if more is None: return None
        N |= {w for w in more if w[0] != '_'}
    KNOWN[path] = said, N; return N


def lost(path, places=()):
    """[(line, in which function, the name)] of one program. A program that cannot even be read: [(line, '', what is wrong)]"""
    said = open(path, encoding='utf-8').read()
    try: tree = ast.parse(said); N = offered(path, places)
    except SyntaxError as e: return [(e.lineno or 1, '', f'cannot be read: {e.msg}')]
    if N is None: return []
    top = symtable.symtable(said, path, 'exec'); out = set()
    for t in (top, *inner(top)):
        for s in t.get_symbols():
            n = s.get_name()
            if s.is_referenced() and (s.is_global() or t is top) and n not in N and not hasattr(builtins, n) and n[:2] != '__':
                line = next((q.lineno for q in ast.walk(tree) if isinstance(q, ast.Name) and q.id == n and q.lineno >= t.get_lineno()), t.get_lineno()); out.add((line, '' if t is top else t.get_name(), n))
    return sorted({(l, n): (l, f, n) for l, f, n in sorted(out)}.values())


def say(path, row): line, f, n = row; return f"{os.path.basename(path)}:{line} " + (n if n.startswith('cannot be read') else f"{f + ' ' if f and f not in ('lambda', 'genexpr', 'listcomp') else ''}uses \"{n}\", and nobody defines it")


def film():
    """{file: [rows]} of the programs of this film"""
    where.film(); D = [d for d in where.FOLDERS if d not in where.OURS]; F = [f'{d}/{f}' for d in D for f in sorted(os.listdir(d)) if f.endswith('.py')]; return {f: L for f in F if (L := lost(f, where.FOLDERS))}


def stands_on(id, broken):
    """The first of these lines on which this shot stands: its own statement, whatever that uses, and everybody whom it calls by a name ('lady')"""
    import cut as M, depends as D; at = M.CUTS[id]['at']; mine = D.statement(*at, id); here = ast.parse(D.text(at[0])); no = {p: r for p, L in broken.items() for r in L if r[2].startswith('cannot be read')}
    called = {q.value for n in here.body for p, i in mine if D.index(p)['atoms'][i][6] <= n.lineno <= D.index(p)['atoms'][i][7] for q in ast.walk(n) if isinstance(q, ast.Constant) and isinstance(q.value, str)}
    called = [f for w in sorted(called) if w.isidentifier() for v in (w, w + '_front', w + '_side') if (f := D.home(v)) and not D.ours(f)]; f = next((f for f in called if f in no), None)
    if f: return say(f, no[f])
    try: S, _ = D.reach(list(mine) + [k for f in called for k in D.whole(f)])
    except SyntaxError as e: return f'{os.path.basename(e.filename or "a program on which it stands")}: cannot be read, line {e.lineno}'
    return next((say(p, r) for p, i in S for r in broken.get(p, ()) if D.index(p)['atoms'][i][6] <= r[0] <= D.index(p)['atoms'][i][7]), None)


def proof():
    ok = True
    with tempfile.TemporaryDirectory() as d:
        open(d + '/other.py', 'w').write('import math\nBLUE = 1\n_own = 2\ndef pen(): return BLUE\n')
        for what, said, want in (('a remark in the middle of a line', 'def draw(c):\n    P = 3; Q = 4      # the cheek; R = 5\n    return P + Q + R\n', [(3, 'draw', 'R')]), ('renamed in one place only', 'WIDE = 3\ndef f(): return [WIDTH * x for x in (1, 2)]\n', [(2, None, 'WIDTH')]), ('a line that is none', 'def f(:\n    pass\n', [(1, '', None)]), ('a private name does not come with a star', 'from other import *\ndef f(): return _own\n', [(2, 'f', '_own')]),
                                 ('names out of another program', 'from other import *\ndef f(): return pen() + BLUE + math.pi\n', []), ('a function inside a function', 'def f(a):\n    b = 2\n    def g(): return a + b + len("x")\n    return g\n', []), ('a class and its words', 'class A:\n    n = 3\n    def f(self): return self.n\n    m = n + 1\n', []), ('made by another function', 'def f():\n    global seen\n    seen = 1\ndef g(): return seen\n', []),
                                 ('an error that is caught', 'def f():\n    try: pass\n    except OSError as e: return e\n', []), ('all of numpy', 'from math import *\ndef f(): return sqrt(pi)\n', []), ('names that are made while it runs', 'for k in "ab": globals()[k] = 1\ndef f(): return a + b\n', [])):
            f = d + '/one.py'; open(f, 'w').write(said); L = lost(f, [d]); good = len(L) == len(want) and all(l == a and (g is None or g == b) and (n is None or n == c) for (l, g, n), (a, b, c) in zip(want, L)); ok &= good; print(('  ' if good else '  WRONG ') + what + ':', '; '.join(say(f, r) for r in L) or 'nothing')
    print('PROOF OK' if ok else 'PROOF FAILED'); return 0 if ok else 1


if __name__ == '__main__':
    if sys.argv[1:] == ['proof']: sys.exit(proof())
    B = film(); [print(say(f, r)) for f, L in B.items() for r in L]; print(f'{sum(map(len, B.values()))} words that nobody defines'); sys.exit(bool(B))
