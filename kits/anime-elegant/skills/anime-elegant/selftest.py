#!/usr/bin/env python3
"""selftest.py : is this kit whole on this computer?

  python3 selftest.py            one to two minutes; more the first time, because the figures have to be posed
  python3 selftest.py --quick    without the slowest proofs and the ways to draw a hand; half a minute

1. the main plugin is found, its version is said, and how to install it if it is not there
2. every file of the kit can be read, holds no private path, and finds what it imports; no program lies here that nobody starts
3. every ruler refuses its planted faults and accepts the right drawings; four faults that were really drawn once, drawn again with the code of that day, are refused
4. somebody new out of three lines has a whole head, a neck and a body; every way to draw a hand draws, with only the drawing code loaded, and a closed fan held from the back has a whole outline
   and the step that lays one shadow over a whole head is there, and off
5. cloth: a ribbon behind somebody who runs keeps its length, arrives last and turns over; the line of a coat from behind lies on the edge of its paint
6. the time sheet gives a gesture few drawings and then rest
7. the demo sheets are drawn in a small size, the pictures are no blanks, and the rulers say OK to every figure on them
Ends with 1 if one of these is not true."""
import ast, contextlib, io, json, os, re, subprocess, sys, tempfile, time
from pathlib import Path
KIT = Path(__file__).resolve().parent; sys.path[:0] = [str(KIT / 'rulers'), str(KIT / 'kit')]; sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
bad = []


def say(ok, what, more=''):
    print(('  ok   ' if ok else '  BAD  ') + what, flush=True); ok or bad.append(what)
    if not ok and more: print('       ' + str(more).strip().replace('\n', '\n       ')[-1500:])


def run(*a): p = subprocess.run([sys.executable, '-B', *map(str, a)], capture_output=True, text=True, errors='replace'); return p.returncode, (p.stdout + p.stderr).strip()


def quiet(f, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: r = f(*a)
        except SystemExit as e: r = e.code or 0
        except Exception as e: r = repr(e); print(r)
    return r, out.getvalue()


def strangers():
    """Imports that lead nowhere, also those inside functions. The drawing code may ask a ruler only through where.ruler(): whoever draws has not loaded the rulers."""
    names = lambda d: {p.stem for p in (KIT / d).glob('*.py')}; packages = set(sys.stdlib_module_names) | {'numpy', 'skia', 'cv2', 'scipy'}; figure = {p.stem for p in Path(where.stage()).glob('*.py')}; out = []
    every = names('kit') | names('rulers') | names('film')
    for d, own in (('kit', names('kit')), ('rulers', every), ('film', every), ('film/example', every), ('film/example/cast', every), ('film/example/places', every)):      # rulers/neckfit.py goes through a film, too
        for p in (KIT / d).glob('*.py'):
            for n in ast.walk(ast.parse(p.read_text(encoding='utf-8'))):
                M = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
                out += [f'{p.name}:{n.lineno} {m}' for m in M if m.split('.')[0] not in packages | own | (figure if p.stem in ('stand', 'human') else {'right_python', 'night'} if p.stem == 'where' else {'own'} if p.stem == 'test_film' else set())]
    return out


def orphans():
    """Programs that no other program imports and that no page tells anybody to start."""
    T = {p: p.read_text(encoding='utf-8') for p in KIT.rglob('*') if p.is_file() and p.suffix in ('.py', '.md')}; pages = ' '.join(t for p, t in T.items() if p.suffix == '.md'); out = []
    for p in T:
        if p.suffix != '.py' or p.name == 'selftest.py' or 'example' in p.parts: continue                       # a film names its people and places itself
        by = re.compile(rf"\b(import|from)\b[^#\n]*\b{p.stem}\b|ruler\('{p.stem}'\)|\('{p.stem}', \*STYLE"); out += [p.name] if not any(by.search(t) for q, t in T.items() if q != p and q.suffix == '.py') and not re.search(rf'python3 [^`\n]*{p.stem}\.py|cel {p.stem}\b|from {p.stem} import', pages) and p.name != 'stand.py' else []
    return out      # stand.py is started by body.poses in the Python process of the figure


def files():
    print('files')
    say((where.skill() / 'scripts/stage/stage.py').is_file(), 'the main plugin is there, ' + where.version().split(': ')[0])
    env = {**os.environ, 'BOA_SKILL': '/nowhere'}; p = subprocess.run([sys.executable, '-B', str(KIT / 'kit/where.py')], capture_output=True, text=True, env=env); say(p.returncode != 0 and 'BOA_SKILL says /nowhere' in p.stderr, 'a wrong BOA_SKILL is said, not guessed around', p.stderr)
    say('claude plugin install boa-animation@boa-animation' in where.MISSING, 'who has no main plugin is told what to install')
    P = [f for f in KIT.rglob('*') if f.is_file() and f.suffix in ('.py', '.md', '.json') and '__pycache__' not in f.parts]; wrong = []
    for f in P:
        t = f.read_text(encoding='utf-8')
        if f.suffix == '.py': compile(t, str(f), 'exec')
        if f.suffix == '.json': json.loads(t)
        if re.search(r'/(Users|private|home)/[a-z]', t): wrong.append(f.name)
    say(not wrong, f'{len(P)} files can be read, none holds a path of one computer', wrong)
    lost = strangers(); say(not lost, 'every import leads somewhere', lost); sys.path.append(str(KIT / 'film')); import names; ours = [str(KIT / d) for d in ('film', 'kit', 'rulers')]; F = [str(f) for f in P if f.suffix == '.py']; lost = [names.say(f, r) for f in F for r in names.lost(f, ours)]; r, text = quiet(names.proof); say(not lost and not r, f'every word in {len(F)} programs is defined', lost or text)
    others = [f.name for f in KIT.rglob('*') if f.is_file() and f.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp', '.gif', '.mp4', '.mov', '.wav', '.mp3', '.npz')]; say(not others, 'no picture, clip or sound of anybody', others)
    alone = orphans(); say(not alone, 'every program is started by another one or by a page', alone)
    lies = [f'{p.name}: {m}' for p in KIT.rglob('*.md') for m in re.findall(r'\]\((?!http|#)([^)#]+)', p.read_text(encoding='utf-8')) if not (p.parent / m).exists()]; say(not lies, 'every link in the pages leads somewhere', lies)


def rulers():
    print('rulers')
    import look, neckcheck, limbcheck, shouldercheck, handside, would, facefree, seamcheck
    for m in (neckcheck, limbcheck, shouldercheck, handside, would, facefree): r, text = quiet(m.proof); say(r == 0 and 'PROOF OK' in text, f'{m.__name__}: planted faults are refused, right ones pass', text)
    r, text = quiet(neckcheck.men, False); say(r == 0, 'the neck of the gentleman stands under his ear', text)
    r, text = quiet(look.bent); say(r == 0, 'joints: 84 degrees too far is refused, 2 degrees are not', text)
    if '--quick' in sys.argv: print('  --   not asked with --quick: seamcheck, and the faults that were really drawn once'); return
    r, text = quiet(seamcheck.proof); say(r == 0 and 'PROOF OK' in text, 'seamcheck: six faults put into clean drawings are found, the clean ones pass', text)
    r, text = quiet(look.known); say(r == 0, 'the vase of a neck, the egg of a sleeve, the wrist in two parts, the bitten line: drawn again and refused; as they are drawn now: right', text)


HANDS = '''import sys; sys.dont_write_bytecode = True; sys.path.insert(0, sys.argv[1])
import functools, json, math, skia, demo_people as D, handwork as HW, pen
from figures import lady
bad = []; W = ['inked', 'grown', 'palm', 'fan', 'fan_open', 'fan_point', 'baton', 'fist', 'point', 'cup', 'clasp', *HW.POSES, *HW.BLOCKS]
def one(n, what, at): D.POSES[n] = ('lady', {**D.STAND, 'right hand': at, **D.hangs_('left', .22, .84)}, functools.partial(lady, gloves=True, hands=dict(right=dict(what=what)))); D.draw(n, skia.Surface(1920, 1080).getCanvas())
held = dict(to=('own', -.26, .22, 1.14), hold=.03, along=(.35, -.10, .93), palm=(.10, -.98, .12), elbow='down back')
for w in W:
    try: one(w, w, held)
    except Exception as e: bad.append(f'{w}: {e!r}')
a = math.radians(120)
try: one('from the back', 'fan_point', dict(to=('own', -.24, .24, 1.20), at='wrist', shape='fist', palm=(math.sin(a), -math.cos(a), .05), fingers=(.10, -.10, .95), elbow='down back'))
except Exception as e: bad.append(f'from the back: {e!r}')
print(json.dumps([len(W) + 1, bad, sorted(m for m in ('handside', 'look', 'seamcheck') if m in sys.modules)]))'''


def hands():
    print('hands')
    code, text = run('-c', HANDS, KIT / 'kit'); n, wrong, _ = json.loads(text.splitlines()[-1]) if code == 0 else (0, [text], [])
    say(n > 25 and not wrong, f'{n} ways to draw a hand draw, with only the drawing code loaded', '\n'.join(wrong))
    import look, math, functools, demo_people as D; from figures import lady
    a = math.radians(120); D.POSES['fan'] = ('lady', {**D.STAND, 'right hand': dict(to=('own', -.24, .24, 1.20), at='wrist', shape='fist', palm=(math.sin(a), -math.cos(a), .05), fingers=(.10, -.10, .95), elbow='down back'), **D.hangs_('left', .22, .84)}, functools.partial(lady, hands=dict(right=dict(what='fan_point'))))
    q = look.ask('fan', functools.partial(D.draw, 'fan'), ('hands', 'seams'))[0]; say(all(r['pass'] is True for r in q.values()), 'a closed fan held from the back: right side of the hand, whole outline', q)


def heads():
    """Somebody new out of three lines, and what she has without a word: skull.py"""
    print('heads')
    import headcheck, neckfit, skull, small, tube, pen, parts, numpy as np, skia, ladies as L, gentlemen as G, people, types
    r, text = quiet(headcheck.proof); say(r == 0 and 'PROOF OK' in text, 'headcheck: a blurred patch, eyes of one width, a cheek like a ruler and a mirror are refused, the heads of the kit pass', text)
    M, B, draw, posed, behind = L.person('anna', L.other(L.SHE, M=dict(mouth=(60, 190, 865)), lines=("188,760 208,792 214,828",)), dict(L.LADY, hair=['#8d8a88', '#625e60', '#454145', '#252228']), age=60, height=1.60); her = types.ModuleType('anna'); her.M, her.BASE, her.draw = M, B, draw
    N = G.person('karl', G.HE, dict(G.GENTLEMAN, coat=['#5a4438', '#3b2c25', '#271c18', '#120c0a']), age=24)[1]
    say(people.PEOPLE['anna']['height'] == 1.60 and people.PEOPLE['anna']['sex'] == 'f' and tube.MODEL['anna'] is M and M['near'] == L.M['near'] and B['shine'] != L.LADY['shine'] and N['collar'] != G.GENTLEMAN['collar'] and L.SHE['M']['mouth'] != M['mouth'], 'three lines are a person: body, neck, the rest of her face, the light on grey hair, the collar of a brown coat; and the lady stays who she is', (people.PEOPLE['anna'], B['shine']))
    q, why = neckfit.measure(her); F = neckfit.faults(q, '34') if q else [why]; say(not F, 'the rulers for portraits pass her', F)
    def drawn(size, mouth='shut', who=her):
        s = skia.Surface(320, 320); c = s.getCanvas(); c.clear(skia.ColorWHITE); c.translate(140, 150); c.scale(size / 236, size / 236); pen.PAPER, was = True, pen.BASE; pen.BASE = 1.
        try: who.draw(c, 'room', mouth=mouth); return small.now(c), s.makeImageSnapshot().toarray()[..., :3].astype(int)
        finally: pen.PAPER, pen.BASE = False, was
    import mouths; S = {m: drawn(180, m)[1] for m in ('shut', *mouths.SET['34'])}; mute = [m for m in ('half', 'open', 'wide', 'laugh') if m in S and (np.abs(S[m] - S['shut']).max(2) > 40).sum() < 12]; say(drawn(70)[0] and not drawn(180)[0] and not mute, 'she speaks, and far away she has the small head', mute)
    C = pen.row("0,0 60,-20 110,-60 140,-110 150,-160"); who = dict(M=L.M)
    def line_of(f):
        """How much of the last quarter of a jaw, before the ear, is drawn"""
        s = skia.Surface(200, 200); c = s.getCanvas(); c.clear(skia.ColorWHITE); c.translate(20, 180); f(c); a = 255 - s.makeImageSnapshot().toarray()[..., 0].astype(int); return int(a[:50].sum() // 255), int(a[110:].sum() // 255)
    a, b = line_of(lambda c: skull.near(c, C, '#000000', 1.6, who=dict(M=G.M))), line_of(lambda c: parts.cline(c, C, '#000000', 1.6)); say(a[0] == 0 and a[1] > 20 and b[0] > 20, 'the line of the jaw begins at the chin and runs out before the ear: the face grows out of the neck', (a, b))
    def inked_in(comb):      # how many strokes the pen makes inside the hair
        n, was = [0], skull.ink; skull.ink = lambda *a, **k: (n.__setitem__(0, n[0] + 1), was(*a, **k))[1]
        try: skull.grows(skia.Surface(900, 900).getCanvas(), parts.Pal(G.GENTLEMAN, 'room'), [dict(m, **({'comb': comb} if comb else {})) for m in G.HE['hair']]); return n[0]
        finally: skull.ink = was
    pen.PAPER = True
    try: said = inked_in(None), inked_in('blades'), inked_in('few'), inked_in('combed')
    finally: pen.PAPER = False
    say(said[0] == said[1] < .75 * said[2] and said[2] < said[3], f'hair is a few blades unless somebody says otherwise: {said[0]} strokes, {said[2]} and {said[3]} with the finer combs', said)
    curl = "150,140 190,40 260,10 310,70 290,180", (100, 150, 160, 150, 90); e = skull.lock(*curl, tied=True)[1:3]; raw = [np.stack([80 * np.cos(v) * (1 - .5 * v / 6), 80 * np.sin(v)], 1) for v in (np.linspace(0, 6, 72),)][0]; loop = np.stack([np.interp(np.linspace(0, 3, 40), (0, 1, 2, 3), K) for K in ((0, 60, 60, 20), (0, 40, 0, 60))], 1); short = skull.untangled(loop); long = lambda K: float(np.hypot(*np.diff(K, axis=0).T).sum())
    say(all(np.allclose(skull.untangled(k), k) for k in (*e, raw)) and len(short) == 40 and long(short) < .75 * long(loop), 'a curl has no loop in its middle', (long(short), long(loop)))


ONE = '''import sys; sys.dont_write_bytecode = True; sys.path[:0] = sys.argv[1:3]
import numpy as np, skia, cut, gentlemen as G, oneshade
def drawn(paint):
    s = skia.Surface(700, 800); c = s.getCanvas(); c.clear(0xffffffff); c.translate(300, 280); c.scale(2, 2); paint(c, G.draw, 'room', {}); return s.toarray()[..., :3].astype(int)
a, b = drawn(cut.paint_figure), drawn(lambda c, f, l, st: f(c, l, **st)); d = b.sum(2) - a.sum(2); print(int((d > 30).sum()), oneshade.NOTE)'''


def one_shade():
    """The step that lays one shadow over ear, jaw, neck and collar (film/oneshade.py): there, and off"""
    print('one shade'); out = {}
    for on in '01':
        p = subprocess.run([sys.executable, '-B', '-c', ONE, str(KIT / 'film'), str(KIT / 'kit')], capture_output=True, text=True, env={**os.environ, 'BOA_JOIN': on, 'FILM': str(KIT / 'film/example')}); out[on] = p.stdout.strip().splitlines()[-1:] or [p.stderr[-600:]]
    say(out['0'] == ['0 []'] and out['1'][0].endswith('[]') and int(out['1'][0].split()[0]) > 400, 'without BOA_JOIN every point is as it was drawn; with it the shadow of the head goes on over the neckcloth', out)


def cloth():
    print('cloth')
    import numpy as np, skia, pen, whole, behind as BH, streamer as SM, demo_people as D, ladies; from parts import Pal
    b = D.body_of('lady, three-quarter view'); hip = b.J3['left hip']; way = SM.along({1: hip - (2.3, 0, 0), 25: hip, 28: hip + (.04, 0, 0), 60: hip + (.04, 0, 0)}); P = Pal({**ladies.LADY, 'ribbon': ['#b8324a', '#701a36', '#470f24', '#270812']}, 'room'); W = dict(to=(0, .05, -.6), swing=.03)      # she runs to the right and stops in picture 25; there is no wind
    L = {t: SM.line(b, way, t, **W) for t in range(4, 56)}; long = [float(np.linalg.norm(np.diff(l, axis=0), axis=1).sum()) for l in L.values()]; behind = lambda t: float((L[t][0] - L[t][-1])[0]); tones = set()
    say(max(long) - min(long) < .01 and behind(20) > .10 and behind(26) > .04 > abs(np.mean([behind(t) for t in range(32, 56)])), f'a ribbon behind somebody who runs: {long[0]:.2f} m long in every picture, its end hangs {100 * behind(20):.0f} cm behind, arrives after her and then hangs down', [round(behind(t), 2) for t in L])
    for t in range(4, 28, 2):
        s = skia.Surface(1920, 1080); c = s.getCanvas(); c.clear(0); SM.flies(c, b, way, t, P, **W); a = s.toarray(colorType=skia.kRGBA_8888_ColorType); on = a[..., 3] > 250; tones |= {k for k in ('ribbon', 'ribbon2') if (np.abs(a[on][:, :3].astype(int) - [int(P[k][i:i + 2], 16) for i in (1, 3, 5)]).max(1) < 3).sum() > 60}
    say(tones == {'ribbon', 'ribbon2'}, 'it is painted, and one sees its light and its dark side', tones)
    import cloth as CL, limbcheck, types; s = skia.Surface(900, 700); c = s.getCanvas(); c.clear(0); G_ = Pal(__import__('gentlemen').GENTLEMAN, 'room'); q = CL.Drawn((400, 200), (440, 400), (600, 460), 260, 'coat', round=True); q.cuff(c, G_); q.paint(c, G_, 'coat', neck=(300, 150)); a = s.toarray(colorType=skia.kRGBA_8888_ColorType); on = np.flatnonzero(a[300, :, 3] > 128); wide = (on[-1] - on[0]) / 260 if len(on) else 0
    who = lambda y: dict(what='sleeve', b=types.SimpleNamespace(J={'left knee': (0, y), 'right knee': (0, y)})); say(.5 < wide < .95 and limbcheck.hangs(who(1500), {'upper': 1.5}, 'upper') and not limbcheck.hangs(who(700), {'upper': 1.5}, 'upper') and not limbcheck.hangs(who(1500), {'upper': 2.2}, 'upper'), f'a sleeve over three points of a drawing is {wide:.2f} of a head broad; the ruler lets that pass on a half figure, not on a whole one, and no balloon', wide)
    def beside(M, paint):      # how many contours a program draws, and how far they lie beside the edge of their paint
        A, C, area, con = [], [], M.area, M.con; M.area = lambda c, K, *a, **k: (A.append(K), area(c, K, *a, **k))[1]; M.con = lambda c, K, *a, **k: (k.get('closed') or C.append(K), con(c, K, *a, **k))[1]
        try: paint(skia.Surface(1920, 1080).getCanvas())
        finally: M.area, M.con = area, con
        R = [np.concatenate(r) for r in (whole.rings(BH.path(BH.R0(K)), .5) for K in A) if r]; return len(C), max(min(float(np.sqrt(((np.asarray(pen.line(BH.R0(K), step=1.))[:, None, :2] - r[None]) ** 2).sum(2)).min(1).max()) for r in R) for K in C)
    n, far = beside(BH, lambda c: D.draw('gentleman, from behind', c)); say(n > 8 and far < 1.2, f'a coat from behind: its {n} contours lie on the edge of their paint, at most {far:.1f} points beside it', far)
    import coats as CO; n, far = beside(CO, lambda c: CO.tail(c, D.body_of('gentleman, three-quarter view'), 1, G_)); say(n == 3 and far < 1.2, f'the skirt of a coat from in front, both sides and the hem: at most {far:.1f} points beside it', far)


def one_leg():
    """The trunk answers the hips, of whoever stands on one leg, still or in a movement, and nobody has written it"""
    import living, numpy as np, demo_people as D; from body import Body, poses
    base = {'pose': 'contrapposto', 'side': 'left', 'face': -20, **D.hangs_('left', .24, .84), **D.hangs_('right', .24, .84)}; high = lambda b, w: 100 * float((b.J3[f'left {w}'] - b.J3[f'right {w}'])[2])      # cm by which his left side stands higher
    def stands(way, **words):
        pose = {**base, **words}; k = {'moves': living.alive({1: pose}, 24, life=0)} if way == 'moves' else pose; b = Body(poses(dict(fingers=True, camera=D.CAM, light=D.LIGHT, people=[dict(who='gentleman', **k)])), 'gentleman'); a = np.radians(-20); left = np.array([np.cos(a), np.sin(a), 0])
        return round(high(b, 'hip'), 1), round(high(b, 'shoulder'), 1), round(100 * float((b.J3['neck'] - b.J3['left ankle']) @ left), 1)
    V = {f'{way}, {what}': stands(way, **w) for way, what, w in (('still', 'only a bend is told', dict(spine=dict(bend=2))), ('moves', 'only a bend is told', dict(spine=dict(bend=2))), ('moves', 'zeros written over it', dict(spine=dict(bend=2, lean=0, twist=0))), ('moves', 'leant the way of the hips', dict(spine=dict(bend=2, lean=-4))))}
    A = stands('moves', spine=dict(bend=0, lean=0, twist=0), hips=dict(lean=0, tilt=0), answer=0)
    say(all(h > 1.5 and s < -1.2 and abs(n + 2.2) < 1.5 for h, s, n in V.values()) and abs(A[0]) < .3 and abs(A[1]) < .6, 'on one leg the trunk answers the hips by itself, and the neck stands over the ankle; only who is told `answer=0` stands like a board', (V, A))


def movement():
    """living.py, the time sheet of this style. Only its numbers are asked here; film/test_film.py asks whole films."""
    print('movement'); import living, demo_people as D; one_leg()
    rest = {**D.STAND, **D.hangs_('left', .22, .84), **D.hangs_('right', .22, .84)}; up = {**rest, 'left hand': D.POSES['lady, long gloves and a fan'][1]['left hand']}
    T = living.alive({1: rest, 20: up, 60: rest}, 84).times; still = living.alive({1: rest}, 48).times; hold = max(b - a for a, b in zip(T, T[1:]))
    say(len(T) <= 14 and hold >= 24 and len(still) == 1, f'a gesture and back again: {len(T)} drawings for 84 pictures, held for {hold} of them; somebody who does nothing: {len(still)} drawing', T)


def demo():
    print('demo')
    import cv2, numpy as np
    with tempfile.TemporaryDirectory() as d:
        code, text = run(KIT / 'kit/demo.py', d + '/heads.png'); im = cv2.imread(d + '/heads.png'); say(code == 0 and im is not None and len(np.unique(im.reshape(-1, 3)[::97], axis=0)) > 60, 'heads', text)
        for f in ('demo_people',):
            code, text = run(KIT / f'kit/{f}.py', d + f'/{f}.png', '--small'); im = cv2.imread(d + f'/{f}.png')
            if code or im is None: say(False, f, text); continue
            h, w = im.shape[0] // 2, im.shape[1] // 4; cells = [im[y * h:(y + 1) * h, x * w:(x + 1) * w].astype(int) for y in (0, 1) for x in range(4)]; drawn = [float((np.abs(c - np.median(c[h // 8:h // 2, :w // 10].reshape(-1, 3), axis=0)).max(-1) > 40).mean()) for c in cells]      # how much of a cell is somebody and not wall
            say(im.shape[1] == 960 and min(drawn) > .06, f'{f}: eight figures are drawn', [round(x, 3) for x in drawn])
            code, text = run(KIT / 'rulers/look.py', KIT / f'kit/{f}.py', '--json', d + '/asked.json'); A = json.loads(Path(d + '/asked.json').read_text()) if code in (0, 1) else {}; n = sum(q['asked'] for r in A.get('pictures', {}).values() for q in r.values()); say(code == 0 and A.get('pass') is True and len(A['pictures']) == 8 and n > 40, f'{f}: the rulers say OK, {n} questions about 8 pictures', text)


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['--quick']): print(__doc__); sys.exit(2)
    t0 = time.time(); files(); rulers(); heads(); '--quick' in sys.argv or hands(); one_shade(); cloth(); movement(); demo()
    print(f"\n{'BAD: ' + str(len(bad)) + ' of these are not true' if bad else 'OK: all true'}, {time.time() - t0:.0f} s"); sys.exit(1 if bad else 0)
