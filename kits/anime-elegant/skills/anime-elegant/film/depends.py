#!/usr/bin/env python3
"""depends.py: on which lines of code a drawing really stands. A shot is old only when one of them has changed.

As long as a piece of film counted as old when one letter changed in any file that its drawing imports, every improvement of one hand made sixty shots old. They were filmed again, nobody could see a difference, and everybody stood in line for it.
Now a drawing is signed with the functions and tables that can be reached from it, one by one, and with nothing else.

    depends.sign('lady.py:draw')              this function, and everything it uses, in whatever file
    depends.sign('salon.py')                  everything in this file, and what it uses in others
    depends.sign('posed.py:SHOTS[door]')      the lines of the film that say what happens in this posed shot
    depends.shot(FILE, LINE, ID, others)      the statement that puts a shot on the table, and what it uses -> (its fingerprint in the film's own files, its fingerprint in the kit)
    depends.py USE ...                        the names, readable. Why is this shot old? cel cut stale proof -v says which USE has changed
    depends.py proof                          the rules below, each with a small example that has to change the sign and one that must not

Rather too much than too little:
  - What a file does just by being loaded (own.py, which exchanges a function; a new person in people.PEOPLE) counts for everybody who loads it.
  - A module that is handed on as a whole (getattr(kit, what)) counts with everything in it, unless the same function notes what it takes: USES.add('hands.py:cup').
  - A data file counts when its name stands in a line that is used; so do the programs of the main plugin that the kit names in where.general(), and the posable figure.
Remarks, spaces and explanations count for nobody."""
import ast, hashlib, json, os, re, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
SKIP = {'where', 'depends', 'gate'}                               # these change no picture
ME = hashlib.md5(open(__file__, 'rb').read()).hexdigest()[:6]      # what was read by another version of this program is read again
OUTER = {'sys', 'os', 'warnings', 'cv2', 'np', 'numpy', 'skia', 'math', 'print'}      # what is said to these at the beginning of a file changes no drawing
NOTED = {('acting', 'act'), ('acting', 'temper'), ('speech', 'sheet'), ('speech', 'phones'), ('speech', 'lines'), ('cut', 'sign')}      # cut.py notes these itself, with what a line and a person say to them ('line A1', 'temper lady'); and how a drawing is signed is no part of it
FILLED = {'posed.SHOTS'}                                          # tables that a film fills row by row; whoever takes a row notes which one
DATA, NODATA = re.compile(r'[\w .,\-/]+\.(?:json|npy|npz|png|csv|txt|svg|py)$'), {'style.json', 'own.py'}      # style.json is asked word by word (cut.py, `manner`)
TEXTS, FILES, SIGNS, PLACES = {}, {}, {}, None                     # TEXTS: what the files said when this program started. A piece of film is signed with what drew it, not with what lies on the disk when it is finished


def places(): return PLACES or where.film() and where.FOLDERS
def ours(path): return not PLACES and os.path.dirname(path) in where.OURS      # a file of the kit, not of the film


def text(path):
    if path not in TEXTS: TEXTS[path] = open(path, encoding='utf-8').read()
    return TEXTS[path]


def forget(): FILES.clear(); SIGNS.clear()


def home(m, by=None):
    """The file of a module, as whoever imports it would find it: the drawing code knows nothing of the film machine, there `stage` is the posable figure"""
    if not m or m in SKIP: return None
    P = places(); P = P if PLACES or not by or os.path.dirname(by) != where.OURS[1] else where.OURS[1:]
    return next((f for f in (f'{p}/{m}.py' for p in P) if os.path.isfile(f)), None)


# ---- what a file says ----------------------------------------------------------------------------------------------------------------
def base(n):
    while isinstance(n, (ast.Attribute, ast.Subscript, ast.Call, ast.Starred)): n = n.func if isinstance(n, ast.Call) else n.value
    return n.id if isinstance(n, ast.Name) else None


def key(n, F):
    """posed.SHOTS['door'] -> 'posed.SHOTS[door]', by whatever name this file calls the table; None for everything else"""
    if not (isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str)): return None
    v = n.value; t = f"{F['mods'].get(v.value.id, v.value.id)}.{v.attr}" if isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name) else '.'.join(F['names'].get(v.id, ())) if isinstance(v, ast.Name) else None
    return f'{t}[{n.slice.value}]' if t in FILLED else None


def own(n):
    """The names that a function makes for itself: its arguments and whatever it assigns, not what it imports"""
    A = n.args; out = {a.arg for a in (*A.posonlyargs, *A.args, *A.kwonlyargs, *filter(None, (A.vararg, A.kwarg)))}; todo = [n.body] if isinstance(n, ast.Lambda) else list(n.body)
    while todo:
        q = todo.pop()
        if isinstance(q, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): out.add(q.name); continue
        if isinstance(q, ast.Global): return set()                 # it changes names of the file: then all of them count
        if isinstance(q, ast.Name) and isinstance(q.ctx, ast.Store): out.add(q.id)
        if isinstance(q, ast.ExceptHandler) and q.name: out.add(q.name)
        if not isinstance(q, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)): todo += ast.iter_child_nodes(q)
        else: out |= {w.target.id for w in ast.walk(q) if isinstance(w, ast.NamedExpr)}
    return out


def local(n, mine=frozenset(), out=None):
    """The places in a statement where a name is the function's own and not the file's: `body = skia.Path()` does not speak of the module body"""
    out = set() if out is None else out
    if isinstance(n, ast.Name): n.id in mine and out.add(id(n)); return out
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        [local(q, mine, out) for q in (*getattr(n, 'decorator_list', ()), *n.args.defaults, *filter(None, n.args.kw_defaults))]; m = mine | own(n); [local(q, m, out) for q in ([n.body] if isinstance(n, ast.Lambda) else n.body)]; return out
    if isinstance(n, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)): mine = mine | {w.id for g in n.generators for w in ast.walk(g.target) if isinstance(w, ast.Name)}
    for q in ast.iter_child_nodes(n): local(q, mine, out)
    return out


def refs(n, F):
    """What one statement speaks of: [name, attribute or None], data files; does it look names up by itself, and does it note what it takes?"""
    R, D, wild, inner = set(), set(), False, local(n); call = lambda f: f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ''
    notes = any(isinstance(q, ast.Call) and isinstance(q.func, ast.Attribute) and q.func.attr in ('add', 'update') and call(q.func.value) == 'USES' for q in ast.walk(n))
    for q in ast.walk(n):
        if isinstance(q, ast.Subscript) and isinstance(q.value, ast.Call) and call(q.value.func) == 'globals' and isinstance(q.slice, ast.Constant): R.add((str(q.slice.value), None)); inner.add(id(q.value)); continue      # globals()['brow']
        if isinstance(q, ast.Subscript) and (k := key(q, F)): R.add((k, None))
        if isinstance(q, ast.Attribute):
            v = q.value
            if isinstance(v, ast.Name): id(v) in inner or R.add((v.id, q.attr)); inner.add(id(v))
            elif isinstance(v, ast.Call) and base(v.func) in ('__import__', 'importlib') and v.args and isinstance(v.args[0], ast.Constant): R.add(('@' + str(v.args[0].value), q.attr)); inner.add(id(v))
        elif isinstance(q, ast.Call) and id(q) not in inner:
            name = call(q.func)
            if name in ('__import__', 'import_module') and q.args and isinstance(q.args[0], ast.Constant): R.add(('@' + str(q.args[0].value), None))
            if isinstance(q.func, ast.Name) and name in ('globals', 'eval', 'exec', 'vars', 'locals') and not (name == 'vars' and q.args): wild = True
        elif isinstance(q, ast.Constant) and isinstance(q.value, str) and len(q.value) < 90 and DATA.fullmatch(q.value) and os.path.basename(q.value) not in NODATA: D.add(q.value)
    for q in ast.walk(n):
        if isinstance(q, ast.Call) and isinstance(q.func, ast.Attribute) and isinstance(q.func.value, ast.Name) and q.func.value.id == 'where':
            if q.func.attr == 'general' and q.args and isinstance(q.args[0], ast.Constant): D.add('@' + str(q.args[0].value))
            elif q.func.attr in ('stage', 'kept', 'natural'): D.add('@')      # the posable figure
        if isinstance(q, ast.Name) and isinstance(q.ctx, ast.Load) and id(q) not in inner: R.add((q.id, None))
    return sorted(R, key=str), sorted(D), wild, notes


def bare(n):
    """A statement as it counts: without its explanations, and without the words that tell people what one sees in a shot"""
    for q in ast.walk(n):
        if isinstance(q, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            if isinstance(q.body[0], ast.Expr) and isinstance(q.body[0].value, ast.Constant) and isinstance(q.body[0].value.value, str): q.body = q.body[1:] or [ast.Pass()]
            for d in q.decorator_list:
                if isinstance(d, ast.Call) and isinstance(d.func, ast.Name) and d.func.id == 'cut' and len(d.args) > 3: d.args[3] = ast.Constant(''); d.keywords = [k for k in d.keywords if k.arg not in ('detail', 'folds')]      # address.py
    return n


def sha(n): return hashlib.md5(ast.unparse(bare(n)).encode()).hexdigest()[:16]


def parse(path):
    """{'atoms': [[names, sha of the statement, refs, data, wild, acts by being loaded, first line, last line, notes what it takes]], 'mods': {alias: module}, 'names': {alias: [module, name]}, 'stars': [module], 'top': [modules loaded with the file]}"""
    if path in FILES: return FILES[path]
    t = text(path); store = PLACES[0] if PLACES else where.kept('statements'); keep = f'{store}/{ME}-{hashlib.md5((os.path.basename(path) + t).encode()).hexdigest()}.json'
    try: FILES[path] = json.load(open(keep, encoding='utf-8')); return FILES[path]
    except (OSError, ValueError): pass
    T = ast.parse(t); F = dict(atoms=[], mods={}, names={}, stars=[], top=[]); T.body = [n for n in T.body if not (isinstance(n, ast.If) and '__main__' in ast.unparse(n.test))]
    for n in ast.walk(T):
        if isinstance(n, ast.Import):
            for a in n.names: F['mods'][a.asname or a.name.split('.')[0]] = a.name.split('.')[0]
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            for a in n.names:
                if a.name == '*': n.module in F['stars'] or F['stars'].append(n.module)
                else: F['names'][a.asname or a.name] = [n.module, a.name]
        elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) and n.value.func.attr == 'ruler' and base(n.value.func) == 'where' and isinstance(n.value.args[0], ast.Constant):
            for a in n.targets: F['mods'][a.id] = n.value.args[0].value      # HS = where.ruler('handside')
    for n in T.body:
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant): continue
        if isinstance(n, (ast.Import, ast.ImportFrom)): F['top'] += [n.module] if isinstance(n, ast.ImportFrom) else [a.name.split('.')[0] for a in n.names]; continue
        first, last = min([n.lineno, *(d.lineno for d in getattr(n, 'decorator_list', ()))]), n.end_lineno
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)): names, acts = [n.name], False
        else:
            for q in ast.walk(n):
                if isinstance(q, (ast.Import, ast.ImportFrom)): F['top'] += [q.module] if isinstance(q, ast.ImportFrom) else [a.name.split('.')[0] for a in q.names]
            B = {q.id for q in ast.walk(n) if isinstance(q, ast.Name) and isinstance(q.ctx, ast.Store)} | {q.name for q in ast.walk(n) if isinstance(q, (ast.FunctionDef, ast.ClassDef))}      # what it makes
            fills = n.targets[0] if isinstance(n, ast.Assign) else n.value.func.value if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and isinstance(n.value.func, ast.Attribute) else None; row = key(fills, F) if fills is not None else None
            M = {base(q) for q in ast.walk(n) if isinstance(q, (ast.Attribute, ast.Subscript)) and isinstance(q.ctx, ast.Store)} | {base(q.func) for q in ast.walk(n) if isinstance(q, ast.Call) and isinstance(q.func, ast.Attribute) and isinstance(n, (ast.Expr, ast.For, ast.If, ast.Try, ast.With))}      # what it changes
            M = {m for m in M if m and m not in OUTER}; acts = any(m in F['mods'] and home(F['mods'][m], path) or m in F['names'] and home(F['names'][m][0], path) for m in M) or (isinstance(n, ast.Expr) and base(n.value) not in OUTER and base(n.value) is not None and not M) or isinstance(n, ast.Expr) and base(n.value) == 'where'; names = sorted(B | M)      # where.general('cutsafe') exchanges skia's own cut
            if row: names, acts = [row], False                     # whoever takes this row says so
            if not names and not acts: continue
        R, D, wild, notes = refs(n, F); F['atoms'].append([names, sha(n), [list(r) for r in R], D, wild, bool(acts), first, last, notes])
    me = f'{keep}.{os.getpid()}'; json.dump(F, open(me, 'w', encoding='utf-8')); os.replace(me, keep); FILES[path] = json.load(open(keep, encoding='utf-8')); return FILES[path]


def index(path):
    F = parse(path)
    if 'at' not in F:
        F['at'] = {}
        for i, a in enumerate(F['atoms']):
            for x in a[0]: F['at'].setdefault(x, []).append(i)
    return F


# ---- what can be reached -------------------------------------------------------------------------------------------------------------
def give(path, name, deep=0):
    """Where a name of this file comes from: [(file, number of the statement)], or None if it is nobody's of ours"""
    F = index(path)
    if name in F['at']: return [(path, i) for i in F['at'][name]]
    if name in F['names']:
        m, x = F['names'][name]; g = home(m, path); return give(g, x, deep + 1) if g and deep < 12 else []
    if name in F['mods']: g = home(F['mods'][name], path); return whole(g) if g else []
    for m in F['stars']:
        g = home(m, path); r = give(g, name, deep + 1) if g and deep < 12 else None
        if r is not None: return r
    return None


def module(path, x, deep=0):
    """The file of the module that is called x in this file, also if it comes with `from body import *`"""
    F = index(path)
    if x in F['mods']: return F['mods'][x], home(F['mods'][x], path)
    if x in F['at'] or x in F['names'] or deep > 6: return None
    return next((r for m in F['stars'] if (g := home(m, path)) and (r := module(g, x, deep + 1))), None)


def whole(path):
    """Everything in this file, also what it only hands on: `from ladies import draw`"""
    F = index(path); return [(path, i) for i in range(len(F['atoms']))] + [k for x, (m, _) in F['names'].items() if m in F['top'] and x not in F['at'] for k in give(path, x) or ()]


def rows(k):
    """The statements of the film that fill this row of a table"""
    return [(f, i) for d in places() for f in (sorted(f'{d}/{f}' for f in os.listdir(d) if f.endswith('.py')) if not ours(d + '/x') else ()) for i in index(f)['at'].get(k, ())]


def reach(todo, load=(), without=()):
    """From these statements on -> (the statements {(file, number)}, the data files) on which they stand. load: files that are loaded in any case. without: statements that somebody else answers for"""
    todo, seen, loaded, data = list(todo), set(without), set(), set()

    def fetch(p):
        if not p or p in loaded: return
        loaded.add(p); F = index(p); todo.extend((p, i) for i, a in enumerate(F['atoms']) if a[5])
        for m in F['top']: fetch(home(m, p))
    [fetch(p) for p in (home('own'), *load)]
    while todo:
        k = todo.pop()
        if k in seen: continue
        seen.add(k); p, i = k; fetch(p); F = index(p); a = F['atoms'][i]
        if a[4]: todo += whole(p)
        for d in a[3]:
            if d.startswith('@'): data.add(d); continue
            data |= {g for g in (os.path.join(q, d.lstrip('/')) for q in places()) if os.path.isfile(g)}
        for x, y in a[2]:
            if x.startswith('@'): g = home(x[1:], p); todo += (r if y and (r := give(g, y)) is not None else whole(g)) if g else []; continue
            if x.endswith(']'): todo += rows(x); continue
            if x in F['at'] and not (y and x in F['mods']): todo += [(p, j) for j in F['at'][x]]
            if q := module(p, x):
                m, g = q
                if g and not (y is None and a[8] or (m, y) in NOTED and os.path.basename(p) in ('cut.py', 'stage.py')): r = give(g, y) if y else None; fetch(g); todo += r if r is not None else whole(g)
            elif x not in F['at']: todo += give(p, x) or []
    return seen - set(without), data


def begin(use):
    file, _, name = use.partition(':')
    if name.endswith(']'): return rows(f'{file[:-3]}.{name}')
    p = home(file[:-3]); return (give(p, name) or whole(p) if name else whole(p)) if p else None


def bits(S, D):
    """What lies on the disk of these statements and files, in one row of words"""
    of = lambda d: where.mark() if d == '@' else hashlib.md5(open(where.skill() / 'scripts' / f'{d[1:]}.py' if d.startswith('@') else d, 'rb').read()).hexdigest()[:16]
    return sorted(f'{os.path.basename(p)} {index(p)["atoms"][i][1]}' for p, i in S) + sorted(f'{os.path.basename(d)} {of(d)}' for d in D)


def mark(L): return hashlib.md5('\n'.join(L).encode()).hexdigest()[:10]


def sign(use):
    if use not in SIGNS: k = begin(use); SIGNS[use] = 'none' if k is None else mark(bits(*reach(k, [home(use.partition(':')[0][:-3])])))
    return SIGNS[use]


def statement(path, line, id):
    """The statement of this file that has put shot `id` on the table. Two on one line: the one that names it"""
    k = path, line, id
    if k not in SIGNS:
        A = parse(path)['atoms']; L = [i for i, a in enumerate(A) if a[6] <= line <= a[7]]
        if len(L) > 1: N = {sha(n) for n in ast.parse(text(path)).body if n.lineno <= line <= n.end_lineno and any(isinstance(c, ast.Constant) and c.value == id for c in ast.walk(n))}; L = [i for i in L if A[i][1] in N] or L
        SIGNS[k] = [(path, i) for i in L]
    return SIGNS[k]


def shot(id, laid):
    """laid: {shot: (file, line)} of the whole film. What stands under this shot besides its drawings -> (the fingerprint of the film's own lines, that of the kit)"""
    mine = statement(*laid[id], id); S, D = reach(mine, sorted({f for f, _ in laid.values()}), {k for i, at in laid.items() if i != id for k in statement(*at, i) if k not in mine})
    return mark(bits({k for k in S if not ours(k[0])}, {d for d in D if not d.startswith('@') and not ours(d)})), mark(bits({k for k in S if ours(k[0])}, {d for d in D if d.startswith('@') or ours(d)}))


def why(use):
    S, D = reach(begin(use) or (), [home(use.partition(':')[0][:-3])]); out = {}
    for p, i in S: out.setdefault(os.path.basename(p), set()).update(index(p)['atoms'][i][0] or ['(by being loaded)'])
    return {k: sorted(v) for k, v in sorted(out.items())}, sorted('the posable figure' if d == '@' else os.path.basename(d.strip('@')) for d in D)


# ---- proof ---------------------------------------------------------------------------------------------------------------------------
def proof():
    """Each rule on a small folder of its own: what has to change the sign, and what must not"""
    global PLACES
    import shutil; d = tempfile.mkdtemp(); PLACES = [d, d + '/cast']; os.makedirs(d + '/cast'); bad = 0
    K = {'kit.py': 'import math\nSIZE = {"a": 1}\nSIZE["b"] = 2\nTONE = 5\ndef cup(c):\n    "a cup"\n    return inner(c) + SIZE["a"]\ndef inner(c):\n    return c\ndef fist(c):\n    return TONE\nclass Hand:\n    def finger(h): return fist(1)\n',
         'more.py': 'from kit import *\ndef far(): return cup(1)\n', 'patch.py': 'import kit as HA\ndef mine(h): return 3\nHA.Hand.finger = mine\n', 'cast/table.json': '{"x": 1}', 'cast/hands_on.py': 'from kit import cup as draw, fist as other\n',
         'cast/one.py': 'import kit as HA\ndef draw(c): return HA.cup(c)\ndef side(c): return HA.fist(c)\n', 'cast/star.py': 'from more import *\ndef draw(c): return cup(c)\n', 'cast/dyn.py': 'import kit as HA\ndef draw(c, what): return getattr(HA, what)(c)\n',
         'cast/says.py': 'import kit as HA\nUSES = set()\ndef draw(c, what): USES.add("kit.py:" + what); return getattr(HA, what)(c)\n', 'cast/uses.py': 'from kit import Hand\nimport patch\ndef draw(c): return Hand()\n', 'cast/data.py': 'import json, os\ndef draw(c): return json.load(open(os.path.join("cast", "table.json")))\n',
         'cast/late.py': 'def draw(c):\n    from kit import fist\n    return fist(c)\n', 'posed.py': 'SHOTS = {}\n', 'scene1.py': 'import posed, kit\nfrom table import cut\nSTANDS = 1\nposed.SHOTS["door"] = dict(a=STANDS)\nposed.SHOTS["hall"] = dict(a=2)\n@cut("101", 2, [], "he waits")\ndef _(C): kit.cup(posed.SHOTS["door"])\n@cut("102", 2, [], "she waits")\ndef _(C): kit.fist(1)\n',
         'table.py': 'def cut(*a): return lambda f: f\n'}
    U = ['cast/one.py', 'one.py:draw', 'star.py', 'dyn.py', 'says.py', 'uses.py', 'data.py', 'late.py', 'hands_on.py:draw', 'kit.py:cup', 'kit.py:fist', 'posed.py:SHOTS[door]', 'posed.py:SHOTS[hall]']; U[0] = 'one.py'

    def signs(**new):
        for f, t in {**K, **new}.items(): open(f'{d}/{f}', 'w', encoding='utf-8').write(t)
        TEXTS.clear(); forget(); laid = {i: (d + '/scene1.py', n) for i, n in (('101', 6), ('102', 8))}; return {**{u: sign(u) for u in U}, **{f'shot {i}': str(shot(i, laid)) for i in laid}}
    try:
        a = signs(); kit, scene = K['kit.py'], K['scene1.py']
        for what, new, turns in (('nothing changed', {}, ()), ('a remark, a space, an explanation', {'kit.py': kit.replace('return c\n', 'return  c      # so\n').replace('"a cup"', '"a cup with a handle"')}, ()),
                                 ('a function that most do not use', {'kit.py': kit.replace('return TONE', 'return TONE + 1')}, ('one.py', 'dyn.py', 'uses.py', 'late.py', 'kit.py:fist', 'shot 102')),
                                 ('a function two steps away', {'kit.py': kit.replace('return c\n', 'return c * 2\n')}, ('one.py', 'one.py:draw', 'star.py', 'dyn.py', 'hands_on.py:draw', 'kit.py:cup', 'shot 101')),
                                 ('a table that is filled later', {'kit.py': kit.replace('= 2', '= 3')}, ('one.py', 'one.py:draw', 'star.py', 'dyn.py', 'hands_on.py:draw', 'kit.py:cup', 'shot 101')),
                                 ('a patch that acts by being loaded', {'patch.py': K['patch.py'].replace('return 3', 'return 4')}, ('uses.py',)), ('a data file', {'cast/table.json': '{"x": 2}'}, ('data.py',)),
                                 ('a new function that nobody uses', {'kit.py': kit + 'def new(c): return 1\n'}, ('dyn.py',)), ('the pose of one shot', {'scene1.py': scene.replace('a=STANDS', 'a=STANDS + 1')}, ('posed.py:SHOTS[door]', 'shot 101')),
                                 ('the pose of a shot that nobody films', {'scene1.py': scene.replace('a=2', 'a=3')}, ('posed.py:SHOTS[hall]',)), ('what is said about a shot', {'scene1.py': scene.replace('she waits', 'she is waiting')}, ()),
                                 ('where the drawing of a shot goes', {'scene1.py': scene.replace('"she waits"', '"she waits", detail="the eyes: they stop"')}, ()),
                                 ('one shot itself', {'scene1.py': scene.replace('kit.fist(1)', 'kit.fist(2)')}, ('shot 102',)), ('a patch for the whole film', {'own.py': 'import kit\nkit.TONE = 7\n'}, tuple(a))):
            b = signs(**new); t = tuple(u for u in a if a[u] != b[u]); ok = set(t) == set(turns); bad += not ok; print('  ok   ' if ok else '  WRONG', what, '->', ('everybody' if len(t) == len(a) else ', '.join(t)) or 'nobody', '' if ok else f'(wanted {turns})'); os.path.exists(d + '/own.py') and os.remove(d + '/own.py')
    finally: PLACES = None; TEXTS.clear(); forget(); shutil.rmtree(d)
    print('PROOF OK' if not bad else f'PROOF FAILED: {bad}'); return bad


if __name__ == '__main__':
    if sys.argv[1:2] == ['proof']: sys.exit(proof())
    if len(sys.argv) < 2: sys.exit(print(__doc__) or 2)
    for u in sys.argv[1:]: W, D = why(u); print(u, sign(u)); [print('   ', k, ' '.join(v)) for k, v in W.items()]; print('    files:', ', '.join(D) or 'none')
