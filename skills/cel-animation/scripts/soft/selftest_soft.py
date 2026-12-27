"""Does the soft renderer work on this computer? Under a minute.   python3 scripts/soft/selftest_soft.py"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parent / 'night')]; sys.dont_write_bytecode = True
if __name__ == '__main__': import right_python; right_python.go()
import json, os, time
import cv2, numpy as np, skia as sk
import drawing, soft, soft_demo, soft_fields as F, soft_figure as S
from soft_whole import whole

BAD, START = [], time.time()
GREY = 'c8c8c8'


def check(name, ok, more=''): print(('ok     ' if ok else 'WRONG  ') + name + (f'   {more}' if more else '')); ok or BAD.append(name)


def pixels(s): return s.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType)[..., :3].astype(int)


def shown(look, pose, k=1.5, head=False, **view):
    """The person on an even ground: the picture, the body, and where something was painted."""
    b = soft.posed(look, pose, **view); s = sk.Surface.MakeRasterN32Premul(int(960 * k), int(540 * k)); c = s.getCanvas(); c.clear(soft.color(GREY))
    with soft.layer(c, 0, 0, k): f = soft.figure(c, b, look, soft.cast_head(b, look) if head else None)
    a = pixels(s); return a, b, f, np.abs(a - 200).max(-1) > 6


def body_mask(b, k, shape, skip=('head', 'neck', 'left foot', 'right foot')):
    m = np.zeros(shape, 'u1')
    for name in b.p['parts']:
        if name not in skip: cv2.fillPoly(m, [np.round(np.array(o) * k).astype('i4') for o in b.outlines(name)], 1)
    return m > 0


def without_c(work):
    os.environ['SOFT_NUMPY'] = '1'
    try: return work()
    finally: del os.environ['SOFT_NUMPY']


def rgb(col): return [int(col[i:i + 2], 16) for i in (0, 2, 4)]


def raised(work):
    try: work()
    except ValueError as e: return str(e)
    return ''


def _empty():
    with whole(soft.sheet(20, 20)[1]): pass


cast = {n: json.loads((soft.COSTUMES / f'{n}.json').read_text(encoding='utf-8')) for n in ('suit', 'coat', 'jacket', 'dress')}
cast['shirt'] = {k: v for k, v in cast['jacket'].items() if k != 'coat'} | {'tie': '7a2f38'}; cast['child'] = cast['shirt'] | {'body': {'who': 'boy of 6'}, 'top': {'kind': 'pullover', 'colour': '8a5a3a'}}
# ---- the C program and numpy
check('the C program was compiled', bool(F.lib()), 'without it everything works, but slowly' if not F.lib() else '')
p = np.stack([np.linspace(0, 300, 60), 40 * np.sin(np.linspace(0, 6, 60))], 1); check('brush line: C and numpy agree', np.abs(F.nib(p, 5., 3, .8, .5, False) - without_c(lambda: F.nib(p, 5., 3, .8, .5, False))).max() < 1e-3)
pose = {'pose': 'stand', 'right hand': {'to': 'breastbone', 'shape': 'relaxed'}, 'left hand': {'to': 'left hip', 'shape': 'fist'}}; a, *_ = shown(cast['suit'], pose, 1.); b = without_c(lambda: shown(cast['suit'], pose, 1.)[0]); check('a whole figure: C and numpy draw the same', np.abs(a - b).mean() < .25, f'mean difference {np.abs(a - b).mean():.3f} of 255')
# ---- people
for name, pose, view in (('suit', pose, {}), ('coat', 'stands, one hand on the hip', dict(looks=-30)), ('shirt', 'sits, hands on the thighs', dict(looks=35)), ('jacket', 'stands, weight on one leg', dict(looks=5)), ('child', 'stands, hands folded in front', dict(tall=1.6))):
    a, b, f, painted = shown(cast[name], pose, **view); body = body_mask(b, 1.5, painted.shape); inside = (painted & body).sum() / body.sum(); over = painted.sum() / body.sum()
    check(f'{name}: the drawing covers the body of the pose', inside > .955 and over < 1.62, f'{inside:.1%} of it, painted {over:.2f} times its size')
crossed = {'pose': 'stand', 'right hand': {'to': [.06, -.24, 1.08], 'shape': 'relaxed'}, 'left hand': {'to': [-.06, -.31, 1.15], 'shape': 'relaxed'}}; b, v = soft.posed(cast['suit'], crossed, looks=0), []
for cuffs in (True, False): s, c = soft.sheet(960, 540); f = soft.figure(c, b, cast['suit'], cuffs=cuffs); v.append(pixels(s))
on = f.sh.P[(f.fore['left'].d < -3) & (np.linalg.norm(f.sh.P - f.joints['left'][2], axis=-1) > .07 * f.k)].astype(int); on = (np.abs(v[0] - v[1]).max(-1)[on[:, 1], on[:, 0]] > 12).mean(); check('crossed forearms: the farther cuff does not lie on the nearer sleeve', on < .01, f'{on:.1%} of the sleeve')
heads, v = (soft.cast_head(b, cast['suit']).look(('anger', 'O')), soft.cast_head(b, cast['suit'], ('anger', 'O')), soft.cast_head(b, cast['suit'])), []
for h in heads: s, c = soft.sheet(960, 540); h(c); v.append(pixels(s))
check('head.look(face) draws what a head made new with that face draws', np.abs(v[0] - v[1]).max() < 3 and np.abs(v[0] - v[2]).max() > 60)
import wardrobe
bends = wardrobe.Bend.__new__(wardrobe.Bend); bends.memo, bends.move = {}, lambda q, J, smile: q      # a short line that is thrown away gives back its address: the next one there must not get its points (until December 2026 a jaw line was now and then that of another shape)
def bent(x): p = sk.Path(); p.moveTo(x, 0); p.lineTo(x, 9); return bends(p, .5, 0).getPoint(0).x()
check('a line that is bent keeps its own points', all(bent(x) == x for x in range(300)) and len(bends.memo) <= 201)
# ---- seams
for name, kind, draw in soft_demo.PAIRS:
    def picture(how, closed):
        s = sk.Surface.MakeRasterN32Premul(560, 560); c = s.getCanvas(); c.clear(soft.color(GREY)); n = drawing.Canvas() if how == 'film machine' else c
        if closed:
            with whole(n, kind) as q: draw(q)
        else: draw(n)
        if n is not c: drawing.play(c, n.ops)
        return pixels(s)
    before, after, film = picture('plain', False), picture('plain', True), picture('film machine', True); form = cv2.erode((np.abs(before - 200).max(-1) > 6).astype('u1'), np.ones((21, 21), 'u1')) > 0; lines = [((np.abs(v - [0x38, 0x29, 0x32]).max(-1) < 40) & form).sum() for v in (before, after)]
    check(f'{name}: the inner ends are gone', lines[1] < .45 * lines[0], f'{lines[0]} points of line inside before, {lines[1]} after'); check(f'{name}: the same on the canvas of the film machine', np.abs(after - film).mean() < .8, f'mean difference {np.abs(after - film).mean():.2f}')
s, c = soft.sheet(300, 200)
with whole(c, 'skin') as c: c.drawCircle(90, 100, 40, sk.Paint(Color=0xffe8b896, AntiAlias=True)); c.save(); c.translate(100, 0); c.drawCircle(40, 100, 34, sk.Paint(Color=0xffe8b896, AntiAlias=True)); c.restore()
c.drawRect(sk.Rect.MakeXYWH(250, 20, 20, 20), sk.Paint(Color=0xff3040a0)); v = pixels(s); check('after the block c is the canvas again', v[30, 260, 2] > 130 and v[100, 115, 0] > 200)
def box(c, x, y, w, h, col): c.drawRect(sk.Rect.MakeXYWH(x, y, w, h), sk.Paint(Color=soft.color(col), AntiAlias=True))


s, c = soft.sheet(400, 200)
with whole(c, 'skin', bases=('e8b896',)) as c: box(c, 20, 40, 60, 120, '3040a0'); box(c, 60, 70, 140, 60, 'e8b896'); box(c, 180, 50, 120, 100, '7a9a60')
off = np.abs(pixels(s)[100, [30, 70, 120, 280]] - [rgb(x) for x in ('3040a0', 'e8b896', 'e8b896', '7a9a60')]).max(); check('a block keeps what lies behind the surface and a part in another colour', off < 30, f'off by {off} of 255')
# ---- what it says when it cannot
check('a dress is refused in words', 'cannot sew' in raised(lambda: soft.sewn(cast['dress']))); check('whole() without "as c" is explained', 'as c' in raised(_empty))
print(f'\n{"ALL GOOD" if not BAD else "WRONG: " + "; ".join(BAD)}   {time.time() - START:.0f} s'); sys.exit(bool(BAD))
