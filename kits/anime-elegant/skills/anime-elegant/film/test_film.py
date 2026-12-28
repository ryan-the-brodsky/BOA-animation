#!/usr/bin/env python3
"""test_film.py: the gate against itself. One planted fault for each question must be refused by this question, and the right shots must pass with every question really asked.

  test_film.py                  all of it: two programs side by side, two to three minutes; the first time more, because the figures have to be posed
  test_film.py fault [NAME ...]    only the planted faults, or one of them
  test_film.py quick            what needs no piece of film: half a minute
  test_film.py right            only the example film: laid out by start.py, filmed, joined, handed over to the line of the main plugin, asked by its programs; and which change makes which of its shots old

A fault that the gate lets through is a hole in the gate and not in the film. Whoever finds one in a film plants it here first, then repairs the ruler."""
import contextlib, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FAILED = []

SCENE = '''"""Planted: one fault in each shot. 900, 901 and 902 are right."""
import math
from stage import *
import collars, coverage, posed
from posed import own, hangs
from body import Body, poses

SHOWS = dict(to=own(-.36, .24, 1.26), at='wrist', shape='relaxed', palm=(-.05, -.60, .80), fingers=(-.90, -.36, .24), elbow='down back')
HER = {'who': 'lady', 'at': (.44, .06), 'pose': 'contrapposto', 'side': 'left', 'face': -30, 'spine': dict(bend=1), 'head': dict(turn=-6, nod=1, tilt=-2), **hangs('left', .22, .84), **hangs('right', .22, .84)}
HIM = {'who': 'gentleman', 'at': (-.22, 0), 'pose': 'contrapposto', 'side': 'right', 'face': 24, 'spine': dict(bend=-2, twist=-6), 'head': dict(turn=10, nod=-1, tilt=3), **hangs('left', .27), 'right hand': SHOWS}


HANDS, WISH = [], label(fade('#8f97a6', '#23262e'), 'her face in the dark window')
def two_arms(c, light='room', **k):
    """The arms of a guest, drawn line by line (cast/arms.json says where they are): twice the same hand, a left one that shows its back"""
    import handwork as HW, ladies; [HW.draw(c, Pal(ladies.LADY, light), 'flat', (x, 150), 2.4, flip=True) for x in (-300, 300)]
def paper_hand(c, light='room', side='right', turned=False, thumb=1., long=1., shut=False, comb=False, **k):
    """The back of a hand, line by line, that says itself what it is"""
    import ladies; P = Pal(ladies.LADY, light); g = -1 if turned else 1; J = {n: np.array(q, float) * (g, 1) for n, q in dict(index=[(-46, -150), (-62, -215), (-70, -262), (-70, -302)], middle=[(-12, -162), (-8, -238), (0, -290), (12, -330)], ring=[(20, -156), (30, -222), (42, -268), (58, -302)], little=[(48, -138), (76, -184), (98, -216), (122, -240)], thumb=[(-36, -60), (-86, -106), (-118, -144), (-138, -186)]).items()}
    for n, Q in J.items():
        if n != 'thumb' and comb: Q[1:] = Q[0] + np.array([(-2, -70), (0, -118), (4, -158)]) * (g, 1) * dict(index=.93, middle=1., ring=.95, little=.8)[n]      # four fingers with one bend
        if n != 'thumb': Q[:] = Q[0] + (Q - Q[0]) * long
        if n != 'thumb' and shut: Q[1:] = [Q[0] + (Q[1] - Q[0]) * v for v in (.35, .2, .05)]                              # seen from behind they are short, and their tips come back
        for a, b, w in zip(Q, Q[1:], (33, 31, 17)): c.drawLine(*map(float, (*a, *b)), skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(P['skin'])), StrokeWidth=w * (thumb if n == 'thumb' else 1), StrokeCap=skia.Paint.kRound_Cap))
    fill(c, [(g * x, y, 1) for x, y in ((-32, 10), (-62, -60), (-66, -150), (-20, -178), (30, -172), (66, -140), (60, -50), (32, 10))], P['skin']); HANDS[:] = [dict(name=f'{side} hand', kind='open and relaxed', seen='back', poly=[(-170, 30), (-170, -350), (170, -350), (170, 30)], wrist=(0, 0), joints={n: list(Q) for n, Q in J.items()}, m=c.getTotalMatrix())]
def closed_hand(c, light='room', **k): paper_hand(c, light, side='left', turned=True, shut=True)


def both(id, him={}, her={}, n=12, then=None, **k):
    """him, her: another pose for one of them, None takes a word out. then: what he changes in the course of the shot"""
    he = {k: v for k, v in {**HIM, **him}.items() if v}; pose = {k: v for k, v in he.items() if k not in ('who', 'at')}; he = {'who': 'gentleman', 'at': he['at'], 'moves': {1: pose, 14: {**pose, **then}}} if then else he
    posed.SHOTS[id] = dict(cam=dict(at=(0, -3.6, 1.44), to=(0, 0, 1.44), lens=76), order=('lady', 'gentleman'), people=[{**HER, **her}, he], gentleman=dict(mirror=True, hands=dict(right=dict(what='offer', **k))))
    @cut(id, n / 24, [], 'two people')
    def _(C): C.ground(place('salon', 'wall', blur=5)); posed.shoot(C, id)


def one(id, n=12, scale=2.7, sheet=None, who='lady', view='window', says=(), **state):
    @cut(id, n / 24, [(l, 0.) for l in says], 'a portrait')
    def _(C): C.ground(place('salon', view, blur=9)); C.figure(who, '34', at=(1080, 440), scale=scale, blink=None, **state, **({'mouth': C.lips(*says)} if says else {})); sheet is None or C.over(sheet, hold=2)


def mute(c, light='room', mouth='shut', **k): import lady; lady.draw(c, light, mouth='shut', **k)      # it takes the mouth, and draws a shut one


both('901'); posed.SHOTS['900'] = dict(posed.SHOTS['901'], cam=dict(at=(0, -6.6, 1.1), to=(0, 0, .86), lens=50))
@cut('900', .5, [], 'two people from head to foot')
def _(C): C.ground(place('salon', 'wall', blur=5)); posed.shoot(C, '900')
one('902', sheet=card('A name', 'and a word'), says=['A9'])
one('903', scale=2.8)
one('904', sheet=lettering('A TITLE HERE', 210, at=(1010, 520)))
one('905', n=60, who='gentleman', view='mantel', tilt=lambda t: 5 * math.sin(t / 3))
one('906', who='wrong'); one('945', who='streaked', view='mantel'); one('907', who='nobody'); one('925', who=mute, says=['A9'])
@cut('908', .5, [], 'a hand that nobody has named')
def _(C): C.ground(place('salon', 'mantel', blur=9)); C.figure(coverage.on_a_chair, at=(960, 540), scale=2.4, blink=None)
ARM = {'right hand': None, 'right arm': dict(front=20, out=10, bend=60)}
both('909', him=ARM, then={'right arm': dict(front=20, out=10, bend=60, wrist=130)}, n=30); both('910', him={**ARM, 'right arm': dict(front=20, out=85, bend=90, turn=0)})
both('911', him={'left hand': dict(to=(.36, -.20, 1.505), at='wrist', shape='relaxed', palm='down', elbow='down back')}, her={'at': (.42, .10)}, n=20); both('912', flip=True)
both('913'); both('914'); both('915'); both('916'); both('917'); both('918'); both('919', him={'right hand': dict(SHOWS, to=own(-.34, .02, 1.44), elbow=own(-.52, -.30, 1.50))})
both('923'); both('920'); posed.SHOTS['920'].update(order=('gentleman',), people=[HIM])
def turns(i): return {**HER, 'at': (0, 0), 'face': -40 + 4 * i, 'spine': dict(bend=5 * math.sin(i / 3), twist=4 * math.cos(i / 4)), 'right hand': dict(to=own(-.32 + .12 * math.sin(i / 2), .20, 1.16 + .16 * math.cos(i / 2.6)), at='wrist', shape='relaxed', palm='in', fingers='down', elbow='down back')}
FILMED = dict(people=[{'who': 'lady', 'moves': {1 + 2 * i: {k: v for k, v in turns(i).items() if k != 'who'} for i in range(24)}}], camera=dict(at=(0, -5.2, 1.0), to=(0, 0, .88), lens=50), light=posed.LIGHT, fingers=True)
def filmed(c, light='room', pic=1, **k):
    b = Body(poses(FILMED), 'lady', pic)
    for s in ('left', 'right'):
        for a, z in (('shoulder', 'elbow'), ('elbow', 'wrist'), ('hip', 'knee'), ('knee', 'ankle')): (p, q), (u, v) = b.J[f'{s} {a}'][:2] - (960, 540), b.J[f'{s} {z}'][:2] - (960, 540); c.drawLine(p, q, u, v, skia.Paint(Color=skia.ColorWHITE, StrokeWidth=9))
@cut('926', 2., [], 'somebody who was filmed, a new drawing on every second picture')
def _(C): C.ground(flat('#2a2030')); C.figure(filmed, at=(960, 540), scale=1., blink=None, hold=2, pic=lambda t: t + 1)
def card_man(c, light='room', up=0., **k):
    P = Pal(__import__('gentleman').BASE, light); fill(c, "-110,-250! 110,-250! 130,120! 90,480! 20,480! 0,140! -20,480! -90,480! -130,120!", P['coat']); fill(c, "-60,-420 60,-420 66,-300 0,-240 -66,-300", P['skin'])
    x, y = -110 - 190 * math.cos(up), -230 - 190 * math.sin(up); fill(c, [(-110, -250, 1), (x, y - 30, 1), (x, y + 30, 1), (-110, -170, 1)], P['coat']); c.drawCircle(x, y, 42, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(P['skin']))))
def eye_of_light(c, light='room', shot='901', pic=1, **k): posed.draw(c, light, shot, pic, **k); x, y = posed.bodies(shot, pic)['lady'].J['spine middle'][:2]; c.drawCircle(x - 960, y - 540, 12, skia.Paint(AntiAlias=True, BlendMode=skia.BlendMode.kClear))
@cut('928', .5, [], 'the room shows through her coat')
def _(C): C.ground(place('salon', 'wall', blur=5)); C.figure(eye_of_light, at=(960, 540), scale=1., blink=None, rim=False, hold=1)
def caped(c, light='room', pic=1, skirt=.52, neck=True, **k):
    """The lady of 901 in a cape, and nobody has drawn her dress under it: the skirt begins a hand's breadth lower. Or her neck has been forgotten"""
    import figures as F; b = posed.bodies('901', pic)['lady']; P = Pal(F.ladies.LADY, light); ring = lambda *a: b.at(b.ring(*a)[0]); c.save(); c.translate(-960, -540); F.skirt(c, b, P, t0=skirt); A = {s: F.bare_arm(c, b, s, P) for s in ('right', 'left')}; neck and F.neck(c, b, F.Chest(b), P); [F.give(c, b, P, s, *a, 'inked', kind='woman') for s, a in A.items()]
    c.drawPath(polygon(cv2.convexHull(np.concatenate([ring('trunk', .97, .01), ring('trunk', .62, .05), *(ring(s + ' arm', t, .02) for s in A for t in (.04, .30))]).astype(np.float32))[:, 0]), skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(P['dress2']))))
    with b.head(c): F.ladies.head(c, P)
    c.restore()
@cut('929', .5, [], 'a cape floats above its skirt')
def _(C): C.ground(place('salon', 'wall', blur=5)); C.figure(caped, at=(960, 540), scale=1., blink=None, rim=False, hold=1)
@cut('933', .5, [], 'a head floats above a cape')
def _(C): C.ground(place('salon', 'wall', blur=5)); C.figure(caped, at=(960, 540), scale=1., blink=None, rim=False, hold=1, skirt=.70, neck=False)
def capped(c, light='room', **k):
    import ladies, parts, throat; P = Pal(ladies.LADY, light); ladies.draw(c, light, **k)
    with parts.posed(c, 3, ladies.PIVOT, 12, 9 + throat.DOWN): fill(c, "-100,4! -112,-50 -70,-108 20,-124 104,-98 130,-30! 70,-44 -20,-44!", P['lace']); fill(c, "0,-92! 12,-101 28,-102 42,-94 32,-88! 22,-94 10,-90!", P['hair'])
one('930', who=capped)
TILTED = [0]
def remembers(c, light='room', **k): import ladies; c.save(); c.translate(0, -TILTED[0]); ladies.draw(c, light, **k); c.restore(); TILTED[0] = 9      # she measures her head when her first drawing has tilted it already
one('934', who=remembers, mouth=lambda t: 'shut' if t < 6 else 'half')
@cut('935', .5, [], 'two people in one drawing, and one of them has a collar like a pillow')
def _(C): C.ground(flat('#6b5560')); C.figure(collars.two_at_a_table, at=(960, 560), scale=1.5, blink=None)
def lights_himself(c, light='room', **k):
    """A drawing that lights its own head: no program of the kit knows of it"""
    import gentlemen, parts; parts.STARK = True; gentlemen.draw(c, light, **k); parts.STARK = False
one('936', who=lights_himself, view='mantel'); one('937', who='gentleman', view='mantel', stark='he threatens them all, alone before the fire')
@cut('938', .5, [], 'nothing is drawn yet: a card with a wish on it')
def _(C): C.ground(WISH)
def stuck(t): return 'shut' if t < 3 else 'open'
stuck.exact, stuck.lines = True, [('A8', 0)]
@cut('939', 1.5, [('A8', 0.)], 'her mouth opens and stands, and the voice goes on')
def _(C): C.ground(place('salon', 'window', blur=9)); C.figure('lady', '34', at=(1080, 440), scale=2.7, blink=None, mouth=stuck)
def undressed(c, light='room', pic=1, **k):
    """The lady of 901, and the front of her gown is not there: from the breast down to the waist one sees skin"""
    import figures as F, holes; was = F.gown; F.gown = holes.no_front; c.save(); c.translate(-960, -540)
    try: F.lady(c, posed.bodies('901', pic)['lady'], F.Pal(F.ladies.LADY, light), look=(-1., .1))
    finally: F.gown = was; c.restore()
@cut('940', .5, [], 'a gown without its front')
def _(C): C.ground(place('salon', 'wall', blur=5)); C.figure(undressed, at=(960, 540), scale=1., blink=None, rim=False, hold=1)
one('941', n=84, who='gentleman', view='mantel', tilt=lambda t: (0, 4, 0, -4)[t // 12 % 4])
for i, masked in (('942', True), ('943', False)):
    @cut(i, .5, [], 'a gentleman from the side')
    def _(C, masked=masked): C.ground(place('salon', 'mantel', blur=9)); C.figure('profile', 'side', at=(1000, 520), scale=2.7, blink=None, masked=masked)
@cut('931', .5, [], 'a left hand on the right arm')
def _(C): C.ground(flat('#6b5560')); C.figure(two_arms, at=(960, 600), scale=1., blink=None)
@cut('932', .5, [], 'four hands: a thin thumb; the wrong way round; short fingers; a closed one')
def _(C): C.ground(flat('#6b5560')); [C.figure(f, at=(300 + 440 * i, 700), scale=1., blink=None, **k) for i, (f, k) in enumerate(((paper_hand, dict(thumb=.6)), (paper_hand, dict(turned=True)), (paper_hand, dict(side='left', turned=True, long=.4)), (closed_hand, {})))]
@cut('944', .5, [], 'four fingers that bend alike, side by side')
def _(C): C.ground(flat('#6b5560')); C.figure(paper_hand, at=(960, 700), scale=1., blink=None, comb=True)
@cut('927', .75, [], 'a man cut out of paper waves')
def _(C): C.ground(flat('#2a2030')); C.figure(card_man, at=(960, 540), scale=1., blink=None, hold=3, up=lambda t: t / 14)
@cut('924', 4., [], 'a hand that is there for half a second')
def _(C): C.ground(place('salon', 'mantel', blur=9)); C.figure('lady', '34', at=(1080, 440), scale=2.7, blink=None); C.figure(coverage.on_a_chair, at=(420, 540), scale=2.4, blink=None, start=32, end=46)
def rowed(c, light='room', **k):
    """Nine strokes in her hair, one like the other, and all as far apart"""
    import ladies; P = Pal(ladies.LADY, light); ladies.draw(c, light, **k); [ink(c, [(7 * i - 42, -70, 0), (7 * i - 41, -59, 0), (7 * i - 42, -48, 0)], .8, P['hair_']) for i in range(1, 10)]
one('950', who=rowed); one('951')
__import__('json').dump({'old': [str(i) for i in range(903, 950)]}, open(__import__('os').environ['FILM'] + '/simple.json', 'w'))      # planted before anybody asked for the address of a drawing: hints only (few.py)
for i in ('900', '901', '902', '950'): __import__('cut').CUTS[i].update(detail='the eyes: they look past us', folds={'elbow': 'his arm is bent and shows the way'})
for i in ('921', '922'): cut(i, .5, [], 'the room leaves')(lambda C: C.ground(G('burst', at=(960, 480)), hold=2))
'''
WRONG = '''"""The gentleman without a neckcloth, and his neck stands too far back"""
import gentlemen as G, neckfit
M, BASE = G.M, G.GENTLEMAN
def draw(c, light='room', **k): P = G.Pal(BASE, light); G.fill(c, "-30,196! -124,290 -132,460! 222,460! 206,284 122,208 84,160!", P['coat']); neckfit.behind_the_chin(c, P, 6, 2, 6); G.head(c, P)
'''



STREAKED = '''"""The gentleman, and somebody has painted him a grey patch with a soft edge at the temple, as the side hair of bald men was really drawn once"""
import gentlemen as G, skia
from parts import oval, col
M, BASE = G.M, G.GENTLEMAN
def draw(c, light='room', **k): G.draw(c, light, **k); p = skia.Paint(AntiAlias=True, Color=col(G.Pal(BASE, light)['hair_'])); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 7.)); c.drawPath(oval(66, -40, 30, 38), p)
'''


PROFILE = '''"""A gentleman from the side. masked: he lights himself, as all profiles were lit once: the shade begins before his ear"""
import gentlemen, faceside as FS, parts
from parts import *
M, BASE = dict(FS.MAN), gentlemen.GENTLEMAN
def draw(c, light='room', masked=False, **k):
    P = Pal(BASE, light); c.drawPath(oval(20, -26, 104, 88), paint(P['hair'])); fill(c, "-20,120! 60,90! 70,230! -10,230!", P['skin2']); parts.STARK = masked; FS.faceside(c, P, M, open=.8); parts.STARK = False
'''


OWN = '''"""Planted: fingers nearly twice as long as the back of the hand, as they were really drawn once"""
import os
def longer():
    import handwork as H
    for f in H.F4: P = H.J_(H.POSES['offer'][f]); H.POSES['offer'] = {**H.POSES['offer'], f: ' '.join(f'{x:.0f},{y:.0f}' for x, y in P[0] + (P - P[0]) * 1.7)}
if os.environ.get('PLANTED') == 'fingers': longer()
'''


@contextlib.contextmanager
def long_fingers():
    """This question looks in a process of its own: the fault has to reach it there, too (own.py)"""
    import handwork as H, own; was = H.POSES['offer']; os.environ['PLANTED'] = 'fingers'; own.longer()
    try: yield
    finally: H.POSES['offer'] = was; del os.environ['PLANTED']


SAID = '\n| A8 | She was here all evening. |\n| A9 | Good evening to you. |\n'
WHO = {'card_man': {'guest': ['face', 'right hand']}, 'two_arms': {'guest': ['right hand', 'left hand']}}
ARMS = {'two_arms': {'guest': {'right': [[-300, 600], [-300, 420], [-300, 150]], 'left': [[300, 600], [300, 420], [300, 150]]}}}


def say(ok, what, more=''):
    print(('  ok   ' if ok else '  BAD  ') + what, flush=True); ok or FAILED.append(what)
    if not ok and more: print('       ' + str(more).strip().replace('\n', '\n       ')[-1200:], flush=True)


def new(folder, title='Ten o\'clock'):
    p = subprocess.run([sys.executable, '-B', HERE + '/start.py', folder, title], capture_output=True, text=True); return p.returncode == 0, p.stdout + p.stderr


@contextlib.contextmanager
def swap(m, name, f):
    old = getattr(m, name); setattr(m, name, f(old))
    try: yield
    finally: setattr(m, name, old)


def plants():
    """{question: (shot, what is wrong in it, how it gets in: nothing if the scene already says it; the question that has to refuse it, if that is not its name; a word of its sentence, if it knows several faults)}"""
    import limbcheck, parts, seamcheck, tube, wear; drawn_as = lambda w: swap(parts, 'OLD', lambda o: set(o) | {w}); no = contextlib.nullcontext
    return dict(holes=('928', 'an eye of light in her coat', no), bare=('940', 'a gown without its front', no, 'holes', 'bare skin'), beat=('941', 'a head that tips every half second', no, 'movement', 'like a clock'), cape=('929', 'a cape, and a skirt that begins below it', no, 'holes', 'two pieces'), head=('933', 'a head without a neck floats above her cape', no, 'holes', 'head floats'), lock=('930', 'a lock of hair on her cap', no, 'holes', 'lock of hair'), twice=('934', 'a drawing function that remembers', no), traced=('926', 'a movement in which no pose stands and every step is like the one before', no), flat=('927', 'a whole figure that acts, and no posed body lies under it', no, 'traced'), cut=('903', 'the same person, hardly larger, before the same wall: the picture jumps', no), cards=('904', 'a title across the eyes', no), movement=('905', 'somebody who sways without end', no), portraits=('906', 'an open collar, and the neck stands behind the chin', no), patch=('945', 'a blurred patch of hair at his temple', no, 'portraits', 'blurred edge'),
        drawn=('907', 'somebody whom nobody has drawn', no), card=('938', 'an empty card that says what one has to see', no, 'drawn', 'empty card'), coverage=('908', 'a hand on a chair that nobody has named', no), moments=('924', 'the same hand, in the picture for half a second only', no), joints=('909', 'a hand that bends 50 degrees too far in the course of a movement', no), gestures=('910', 'an upper arm held level to the side, and the forearm forwards', no), faces=('911', 'his arm lies across her mouth', no),
        hands=('912', 'the thumb on the wrong side', no), handform=('923', 'fingers nearly twice as long as the back of the hand, as they were really drawn once', long_fingers), necks=('913', 'a neck half as wide again', lambda: swap(tube, 'WIDE', lambda w: 1.5 * w)), swapped=('931', 'a left hand on the right arm', no, 'handform', 'of a right hand'), comb=('944', 'four fingers that bend alike and lie side by side', no, 'handform', 'a comb'), thin=('932', 'a thumb thinner than the fingers', no, 'handform', 'thin thumb'), told=('932', 'the wrong way round, in a drawing that says itself what its hand is', no, 'handform', 'swapped'), short=('932', 'fingers half as long as they should be', no, 'handform', 'too short'), neckform=('914', 'a neck that comes in on its way down, as it was really drawn once', lambda: drawn_as('tube')), speaks=('925', 'somebody who speaks with a mouth that the drawing does not draw', no), frozen=('939', 'an open mouth that stands while the voice goes on', no, 'speaks', 'one open mouth'), limbs=('915', 'an arm thin as a stick', lambda: swap(wear, 'arm_scale', lambda f: lambda *a, **k: (lambda g: lambda t: .55 * g(t))(f(*a, **k)))),
        shoulders=('916', 'a sleeve like an egg on the shoulder, as it was really drawn once', lambda: drawn_as('sewn')), collars=('935', 'a collar like a pillow, on somebody in a drawing of two', no), facelight=('936', 'a drawing that lights its own head: a face like a mask', no), profile=('942', 'a profile whose shade begins before the ear', no, 'facelight'), seams=('917', 'the paint of a sleeve does not reach its line', lambda: swap(seamcheck.Ear, 'plant', lambda _: seamcheck.planted('gap', 'right'))), unmeasured=('918', 'an arm that its ruler cannot measure', lambda: swap(limbcheck, 'number', lambda f: lambda d: None)), nobody=('919', 'a hand where nobody was ever recorded with it', no),
        few=('950', 'nine strokes in her hair, one like the other', no), address=('951', 'nobody has said where the drawing goes', no))


def faults(names):
    """Films the planted shots, all in this program"""
    d = tempfile.mkdtemp(prefix='gate-') + '/film'; ok, text = new(d); say(ok, 'a folder for the planted faults', text); open(d + '/scene9.py', 'w').write(SCENE); open(d + '/cast/wrong.py', 'w').write(WRONG); open(d + '/cast/streaked.py', 'w').write(STREAKED); open(d + '/own.py', 'w').write(OWN); open(d + '/cast/profile_side.py', 'w').write(PROFILE); [json.dump(q, open(f'{d}/cast/{n}.json', 'w')) for n, q in (('who_is_in', WHO), ('arms', ARMS))]; open(d + '/script.md', 'a').write(SAID); os.environ['FILM'] = d; where.film()
    import cut as M, gate; M.load(); M.ORDER[:] = [i for i in M.ORDER if i[0] == '9']; Q = plants(); asked = {}
    for id in ('900', '901', '902') if not names else ():
        M.make(id, 'proof'); r = json.load(open(f'{d}/out/gate/{id}.json')); say(r['pass'], f'{id} is right and passes', '; '.join(r['why'])); [asked.__setitem__(k, c['pass']) for k, c in r['checks'].items() if c.get('asked') or c['pass']]
    if not names: say(not (rest := [k for k in gate.ASKED if not asked.get(k)]), f'{len(gate.ASKED)} questions found something to ask in these three shots', 'nothing to ask: ' + ', '.join(rest)); say(not (rest := set(gate.ASKED) - set(Q)), 'every question has a planted fault', rest)
    last = None
    for name, (id, what, how, *k) in Q.items():
        if names and name not in names: continue
        k, word = k[0] if k else name, k[1] if len(k) > 1 else ''
        if id != last or how is not contextlib.nullcontext:                                                                    # several faults in one shot: it is filmed once
            with how(): M.make(id, 'proof')
        last = id
        r = json.load(open(f'{d}/out/gate/{id}.json')); c = r['checks']; F = [w for w in r['why'] if w.startswith('not looked at yet')] if k not in c else [f for f in c[k]['found'] if word in str(f.get('what', f.get('beat')))] if c[k]['pass'] is False else []; say(bool(F) and not r['pass'], f"{name}: {what}: {(F[0] if isinstance(F[0], str) else F[0].get('what') or F[0].get('beat') or F[0].get('kind') or F[0]) if F else 'NOT REFUSED'}", '; '.join(r['why']) or 'the gate says: passes')
    if not names: rules(d, M, gate); whole(d, M)
    shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def quiet(f):
    """(what a proof returns, what it says)"""
    import io; out = io.StringIO()
    with contextlib.redirect_stdout(out): r = f()
    return r, out.getvalue()


def quick(M, gate):
    """What needs no piece of film: half a minute"""
    for m, what in (('coverage', 'a hand on a chair is refused, posed bodies and portraits are asked'), ('collars', 'the gentleman of this kit in five collars, and two people in one drawing'), ('facelight', 'eight heads from three sides in every light of the kit, each also lit like a villain')):      # in programs of their own: they exchange the palettes
        p = subprocess.run([sys.executable, '-B', f'{HERE}/{m}.py', 'proof'], capture_output=True, text=True); say(p.returncode == 0 and 'PROOF OK' in p.stdout, f'{m}.py: {what}', p.stdout + p.stderr)
    import collars, coverage, facelight, meanwhile, upright; f = meanwhile.file('none'); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump({'pass': True, 'asked': 9, 'found': [], 'near': [], 'heads': upright.begin(), 'rulers': {'heads': 9}}, open(f, 'w'))
    r = [coverage.check('none')]
    with swap(upright, 'of', lambda _: lambda id: None): r += [collars.check('none'), facelight.check('none')]
    with swap(upright, 'of', lambda _: lambda id: dict(upright.begin(), heads=[dict(who='lady', picture=0, x=900., y=300., E=200., tilt=0., looks='left', view='34', names=None)])): r += [collars.check('none')]
    say([q['pass'] for q in r] == [False] * 4 and all('nobody could' in q['found'][0]['what'] for q in r), 'a question that breaks refuses the shot, also when the answer of last time still lies there', r)
    from itertools import groupby; T = M.Table(dict(id='999', n=99, lines=[('A9', 0.)])); M.LINES['A9'].update(guess=True); word = [(3 * i, 3, k, 1) for i, k in enumerate(('open', 'round', 'half', 'open') * 7)] + [(84, 3, 'shut', 0)]; run = lambda v: max(len(list(g)) for k, g in groupby(v(t) for t in range(84)) if k != 'pout')
    with swap(M, 'guessed', lambda _: lambda id: word), swap(M, 'place_of', lambda _: lambda *a: (0, 0)): small, few = T.lips('A9', loudest='half', shut='pout'), T.lips('A9', few=True, shut='pout')
    say(run(small) <= 9 and run(few) <= 9 and small(84) == few(84) == 'pout' and {few(t) for t in range(84)} == {'half', 'open'}, 'a small mouth and one of three shapes: neither stands for longer than nine pictures, and the mouth in rest stays as it is', ([small(t) for t in range(87)], [few(t) for t in range(87)]))
    import acting, stage; words = {'X1': dict(words=[['a', 0., 5.]])}
    with swap(acting, 'stress', lambda _: lambda id, *a: [(1., 1.), (3.5, .6)]), swap(acting, 'LINES', lambda _: lambda: words): f, loud = (acting.act('lady', [('X1', 0)], 120, s) for s in (1., 'overacted')); tilt = [f(3 * t)['tilt'] for t in range(40)]; new = sum(a != b for a, b in zip(tilt, tilt[1:]))
    say(min(tilt) <= -2.6 and new == 6 and tilt[20:26] == tilt[20:21] * 6 and len({loud(3 * t)['tilt'] for t in range(40)}) > new, f'two stressed words: a head nods twice by {-min(tilt):.1f} degrees, {new} new drawings, and stands in between; only a scene that asks for it by name overacts', tilt)
    say(gate.beat('x', [0, 12, 25, 37, 49]) and not gate.beat('x', [6, 40, 58, 104, 131]) and not gate.beat('x', [0, 12, 24]) and not gate.beat('x', [0, 9, 18, 27, 36], []), 'five movements after equal pauses are a clock; unequal ones, only three, or steps of the camera are not')
    def view(ground, *K, **k): T = M.Table(dict(id='999', n=48, lines=[])); T.ground(ground, depth=1., **k); T.camera(*K); M.inside(T); return [tuple(round(v, 2) for v in q[1:4]) for q in T.cam]
    wall = M.np.random.RandomState(1).rand(1080, 1920, 3).astype(M.np.float32); V = view(wall, (0, 1.2, 960, 540), (47, 1.2, 1040, 640)), view(wall, (0, 1.0, 900, 540), (47, 1.0, 1020, 540)), view(M.np.concatenate([wall, wall], 1), (0, 1.0, 960, 540), (47, 1.0, 1500, 540)), view(stage.flat('#334455'), (0, 1.0, 900, 540)), view(wall, (0, 1.0, 900, 540), size=1.2)
    say(V[0] == [(1.2, 960, 540), (1.2, 1040, 630)] and V[1][1][1] - V[1][0][1] >= 90 and V[1][0][0] > 1.04 and V[2][1] == (1., 1500, 540) and V[3] == [(1., 900, 540)] and V[4] == [(1., 900, 540)], 'the camera stays in the painting: it looks less far, or comes nearer where a pan would be lost; a wide painting, a plain colour and a ground of its own size are left alone', V)
    np, cv2 = M.np, M.cv2; ramp = M.film_black(np.repeat(np.arange(256, dtype=np.uint8)[None, :, None], 3, 2))[0, :, 0].astype(int); say(ramp[0] in (23, 24) and (np.diff(ramp) >= 0).all() and (ramp[62:] == np.arange(62, 256)).all() and not M.film_black(np.zeros((90, 160, 3), np.uint8)).any(), 'the darkest tones are lifted, everything from 62 on stays as it is, and a black picture is black', ramp[:70:10])
    def laid(f, id='998'):
        M.cut(id, .5, [], 'for a test')(f)
        try: return M.table(id)
        finally: M.CUTS.pop(id); M.ORDER.remove(id)
    def head(lids, **light): return laid(lambda C: (C.ground(np.full((1080, 1920, 3), .6, np.float32), blur=5), C.figure('ladies', '34', at=(1080, 440), scale=2.7, blink=None, open=lids), C.photo(**light)))
    A, B = head(.70), head(.70, plain=True); low = head(M.keys((0, .82), (5, .62)))
    say(A.layers[1]['state']['open'] == .84 and A.layers[1]['state']['tilt'] == M.CHIN and [round(low.layers[1]['state']['open'](t), 2) for t in (0, 9)] == [.84, .64] and head(.3).layers[1]['state']['open'] == .3 and 'tilt' not in B.layers[1]['state'] and B.layers[1]['state']['open'] == .70, 'a portrait: tired lids open, lids that sink in the shot sink from there, lids that are nearly shut stay so, the chin is up; `plain` leaves it all as it is written', [q.layers[1]['state'] for q in (A, B)])
    at = lambda v: M.quieted(np.full((1080, 1920, 3), v, np.float32), (960, 440))[440, 960, 0] / v; loud_ = laid(lambda C: (C.ground(stage.G('burst')), C.figure('ladies', '34', at=(1080, 440), scale=2.7, blink=None))); V = [at(v) for v in (.12, .42, .52, .60, .75)]; say(V[0] == V[3] == V[4] == 1. and .6 < V[1] < .7 and V[1] < V[2] < 1. and 'quiet' in A.layers[0] and 'quiet' not in B.layers[0] and 'quiet' not in loud_.layers[0], 'behind a head a ground of middle light becomes one quiet tone; a dark room stays, a room full of daylight stays (dimmed it lost 2.2 / 2.5), and so do rays and roses', V)
    import posed; posed.SHOTS['998'] = dict(cam=dict(at=(0, -5.2, 1.0), to=(0, 0, .88), lens=50), order=('lady',), people=[dict(who='lady', pose='stand')]); posed.SHOTS['997'] = dict(posed.SHOTS['998'], cam=dict(at=(0, -3.6, 1.44), to=(0, 0, 1.44), lens=76)); room = lambda i, **k: laid(lambda C: (C.ground(np.zeros((1080, 1920, 3), np.float32), blur=5), posed.shoot(C, i), C.photo(**k))).layers[0]['blur']; V = room('998'), room('997'), room('998', plain=True); say(V == (0, 5, 5), 'behind somebody whose feet one sees the room is sharp; behind two people from the waist up it stays soft', V)
    import floor, labels, skia; from body import Body, poses
    def under(kind='stands', gown=False, sky=False, names=False):
        """How dark the floor becomes under somebody, and how far down in the picture it reaches below his heels"""
        b = Body(poses(dict(fingers=True, camera=dict(at=(0, -5.2, 1.0), to=(0, 0, .88), lens=50), light=posed.LIGHT, people=[dict(who='gentleman', **({'pose': 'sit', 'on': .47} if kind == 'sits' else {'pose': 'stand'}))])), 'gentleman')
        if kind == 'leaps': b.J3 = {k: v + (0, 0, .4) for k, v in b.J3.items()}; b.T3 = {k: (v[0] + (0, 0, .4), v[1]) for k, v in b.T3.items()}
        s = skia.Surface(1920, 1080); c = s.getCanvas(); c.clear(skia.ColorWHITE)
        with floor.under_the_sky() if sky else contextlib.nullcontext(), labels.named() if names else contextlib.nullcontext(): floor.stands(c, b, gown); floor.stands(c, b, gown)
        a = 255. - s.makeImageSnapshot().toarray()[..., 0]; y = np.flatnonzero(a.max(1) > 40); return round(float(a.max())), round(float(y.max() - max(b.T[f'{s} heel'][1] for s in ('left', 'right')))) if len(y) else None
    V = {k: under(*k) for k in (('stands',), ('stands', True), ('stands', False, True), ('sits',), ('leaps',), ('stands', False, False, True))}; F = list(V.values()); say(all(100 < f[0] < 220 for f in F[:3]) and F[2][1] > F[0][1] + 60 and [f[0] for f in F[3:]] == [0, 0, 0], 'whoever stands touches the floor, once, with a sole or a hem; on open ground his outline lies there towards us; who sits or leaps throws nothing, and in names it is not there', V)
    import ladies, mouths, pen, small
    def head_(units, mouth='shut', seen=1., grows=1., view='34'):
        """A lady whose head is so many points high -> (is it the small one, the picture)"""
        s = skia.Surface(260, 260); c = s.getCanvas(); c.clear(skia.ColorWHITE); c.translate(130, 120); k = units / 236; c.scale(k, k); pen.BASE, pen.PAPER, pen.SEEN, small.GROWS[0] = 1., True, seen, grows; P = ladies.Pal(ladies.LADY, 'room')
        try: is_ = small.now(c); ladies.head(c, P, mouth=mouth) if view == '34' else importlib.import_module('face' + view).__dict__['face' + view](c, P, importlib.import_module('face' + view).WOMAN, mouth=mouth); return is_, s.makeImageSnapshot().toarray()[..., :3].astype(int)
        finally: pen.PAPER, pen.SEEN, small.GROWS[0] = False, 1., 1.
    import importlib; V = head_(86)[0], head_(94)[0], head_(70, seen=1.4)[0], head_(70, grows=1.4)[0]; T_ = {(v, m): head_(80, m, view=v) for v, S_ in mouths.SET.items() for m in ('shut', 'smile', 'frown', *S_)}; mute_ = [k for k, (_, a) in T_.items() if k[1] in ('half', 'open', 'wide') and np.abs(a - T_[k[0], 'shut'][1]).max(2).__gt__(40).sum() < 8]
    say(V == (True, False, False, False) and all(q[0] for q in T_.values()) and not mute_, f'under 90 points a head is drawn small, in all its {len(T_)} mouths and three views; not when the camera comes near, nor when its owner does', (V, mute_)); d_ = lambda h: {'film_head': {'height': h}}; Q = lambda: None; Q.made = dict(drawings={'1': {'people': {'x': d_(60)}}, '2': {'people': {'x': d_(120)}}}), 'x', None, False; say(abs(Body.largest.fget(Q) * 236 - 120) < 1, 'who comes towards us has one face in the whole shot', '')
    import fluid; r, t = quiet(fluid.proof); say(not r, 'fluid.py: a turn, a leap and a run are fluid; four rows that were spoilt are not', t); one_ = next(iter(M.CUTS)); M.CUTS[one_]['fluid'] = 'the only turn that one sees'; F = {}
    for w in ('FLUID', 'WESTERN', 'LIMITED', 'NOT MEASURED'):
        with swap(fluid, 'ask', lambda _: lambda path: (w, ['as the ruler says'], None, None)): F[w] = gate.flows(one_, __file__, 60)[1:]
    with swap(fluid, 'ask', lambda _: lambda path: ('FLUID', [''], None, None)): long = gate.flows(one_, __file__, 200)[1]
    say(gate.limit(one_, 60) == 1 and F['FLUID'] == ([], []) and F['WESTERN'][0] and F['LIMITED'][0] and not F['NOT MEASURED'][0] and F['NOT MEASURED'][1] and '24 to 120' in long[0], 'a shot that asks to be fluid may move all the time and has to be fluid; without Vision that is a hint and no fault', (F, long)); M.CUTS[one_].pop('fluid'); say(gate.flows(one_, __file__, 60) is None and gate.limit(one_, 60) < 1, 'nobody else is asked', '')
    T = M.Table(dict(id='999', n=6, lines=[])); T.ground(stage.flat('#2a2030')); T.figure('gentlemen', '34', at=(960, 420), scale=1.1, blink=None, light='candle'); shots = {}
    for stark in ('', 'the light of the villain, as it was'): T.layers[1]['state']['stark'] = stark; shots[bool(stark)] = (M.Camera(T, 2 / 3).shot(0) * .15).astype(M.np.uint8)
    with tempfile.TemporaryDirectory() as t: subprocess.run([M.FFMPEG, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1280x720', '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', t + '/a.mp4'], input=shots[True].tobytes() * 3, check=True); old_ = M.cv2.VideoCapture(t + '/a.mp4').read()[1]
    V = [M.fields(old_, shots[k]) for k in (True, False)]; say(V[0][0] < 16 and V[0][1] < M.SHADE and V[1][0] < 16 and V[1][1] > 1.4 * M.SHADE, f'an old piece of film with a mask on a small face in a dark room: {V[1][0]:.1f} point by point, which the old rule had signed as the same, and {V[1][1]:.1f} on the whole; against its own drawing {V[0][1]:.1f}', V)


def rules(d, M, gate):
    """What the gate does with an answer"""
    quick(M, gate)
    import address, few, fewcheck; r, t = quiet(address.proof); say(not r, 'address.py: one place and a reason, what pulls the folds and why', t); r, t = quiet(fewcheck.proof); say(not r, 'fewcheck.py: planted rows, gathered cloth, pleats, and the people of this kit', t)
    a = gate.before('951', 'make'); say(a and not a['pass'] and gate.before('901', 'make') is None, 'without an address nothing is filmed for good', a); s = f'{d}/simple.json'; was = open(s).read(); json.dump({'old': ['950', '951']}, open(s, 'w')); V = [m.check(i) for m, i in ((few, '950'), (address, '951'))]
    say(all(v['pass'] and v['near'] for v in V) and gate.before('951', 'make') is None, 'the same two shots in a film that is older than the question: hints, and nothing is refused', V); g = f'{d}/out/gate/901.json'; k = open(g).read(); q = json.loads(k); q['checks'].pop('few'); json.dump(q, open(g, 'w')); os.remove(s); V = few.old('901'), few.old('902'); open(g, 'w').write(k); open(s, 'w').write(was); say(V == (True, False), 'the list of old shots writes itself: what a gate without this question has answered', V)
    import moments; r, t = quiet(moments.proof); say(not r, 'moments.py: whoever is there for a moment or comes late is in one of the pictures that are looked at', t)
    J = lambda id: json.load(open(f'{d}/out/gate/{id}.json')); import cutfit, holes; r, t = quiet(holes.proof); say(not r, 'holes.py: a cape above its skirt, a head above its collar, a lock on a hat, and eleven things that only look like it; the lady from six sides, dressed and without the front of her gown', t)
    p = f'{d}/out/gate/parts/928-coverage.json'; was = open(p).read(); q = json.loads(was); [x.__setitem__(0, 300) for x in q['holes']['at'].values()]; json.dump(q, open(p, 'w')); r = holes.check('928'); open(p, 'w').write(was); say(r['pass'] and len(r['near']) == 1, 'a hole of 300 points is a hint, and no more', r)
    def lags(blur, **k): T = M.Table(dict(id='999', n=12, lines=[])); T.ground(M.np.zeros((8, 8, 3), M.np.float32), blur=blur); T.figure('lady', blink=None, **k); M.stands_on(T); return T.layers[0]['depth']
    G_ = lambda i: next(L['depth'] for L in M.table(i).layers if L['kind'] == 'ground'); V = [lags(b, **k) for b in (0, 9) for k in (dict(at=(960, 540), scale=1.), dict(at=(1080, 440), scale=2.7))]; say(V == [1., .55, .55, .55] and G_('901') == 1. and G_('902') == .55, 'whoever stands in a sharp room follows the camera together with its floor; a blurred wall lags, and so does every wall behind a portrait', (V, G_('901'), G_('902')))
    h = J('932')['checks']['handform']; q = next(q for q in json.load(open(f'{d}/out/gate/parts/932-hands.json')) if q['who'] == 'closed_hand'); R = where.general('stylekit/handforms'); r = R.verdict(R.form(dict(q, kind='open and relaxed'), M.cv2.imread(f"{d}/{q['mask']}", 0)), json.load(open(os.path.dirname(HERE) + '/hands.json')), 'open and relaxed')
    say(any(w == 2 and 'too short' in t for w, _, t, _ in r) and not any(f['who'] == 'closed_hand' for f in h['found']) and any(f['who'] == 'closed_hand' and 'it is closed' in f['what'] for f in h['near']), 'folded: as an open hand this one would have far too short fingers; it is closed, so nobody measures them, and somebody has to look', (r, h))
    import handform; row = lambda b: {n: [(x, 0), (x + 1, -40), (x + 3 + b * i, -66), (x + 6 + 2 * b * i, -90)] for i, (n, x) in enumerate(dict(index=-30, middle=-10, ring=10, little=30).items())}; flat_ = lambda b: {m: w for w, m, *_ in handform.ask(dict(how='inked', pose='posed', wrist=(0, 90), joints=row(b), map=M.np.full((99, 99), 255, M.np.uint8)))[1]}
    say(flat_(0).get('comb') == 2 and 'comb' not in flat_(9), 'the hand of a posed body: a comb is refused, for its fingers are the pose; whatever else the ruler finds stays a hint', (flat_(0), flat_(9)))
    say([f['side'] for f in J('931')['checks']['handform']['found']] == ['right'], 'a left hand on the left arm is right', J('931')['checks']['handform']['found'])
    import reel; S = reel.PLAIN; short = lambda t: 0 < len(t.split()) < 9 and not re.search(r'\d', t); say(set(S) == set(gate.ASKED) and len({R[-1][1] for R in S.values()}) == len(S) and all(R[-1][0] == '' for R in S.values()) and not (rest := [b for R in S.values() for _, b in R if not short(re.sub(r'\\\d', 'left', b))]), 'every question of the gate has a plain sentence of its own for the picture of a refused shot: fewer than nine words, no number', rest if set(S) == set(gate.ASKED) else set(S) ^ set(gate.ASKED))
    N = {i: reel.label(i, w) for i in M.ORDER if os.path.exists(f'{d}/out/gate/{i}.json') and (w := [w for w in J(i)['why'] if not gate.only_open([w])])}; two = [w for w in J('929')['why'] if 'two pieces' in w]; bare = [t.partition(' not finished: ')[2].removesuffix(', and more') for t in N.values()]; say(all(map(short, bare)) and reel.label('929', two) == '929 not finished: somebody is in two pieces', f'what stands on {len(N)} planted shots, among it: ' + '; '.join(list(dict.fromkeys(bare))[:9]), N)
    f = reel.labelled({'929': two}, d + '/out/proof', d + '/out/labelled')['929']; v, w = (M.cv2.VideoCapture(x) for x in (f, d + '/out/proof/929.mp4')); a, b = v.read()[1], w.read()[1]; say(v.get(7) == w.get(7) and M.np.abs(a.astype(int) - b)[-60:, :400].mean() > 20, 'and it stands there from the first picture to the last', f)
    M.make('943', 'proof'); r = J('943')['checks']['facelight']; say(r['pass'] and r['of'] == ['profile'], 'a profile that is lit as far as the ear was asked and passes', r)
    r = J('937')['checks']['facelight'] if os.path.exists(f'{d}/out/gate/937.json') else (M.make('937', 'proof'), J('937')['checks']['facelight'])[1]; say(r['pass'] and r['meant'][0]['why'].startswith('he threatens'), 'the same light on a villain passes, and its reason is written down', r)
    import speaks; T = M.table('902'); [L['state'].pop('mouth', None) for L in T.layers if L['kind'] == 'figure']; r = speaks.check('902', T); say(r['pass'] is False, 'speaks: somebody whose face one sees says a line, and nobody has told the mouth', r)
    say(gate.released('901')[0] and not gate.released('903')[0], 'only what has passed is released'); json.dump({'cards 904 lady': 'the title is meant to blind her'}, open(d + '/meant.json', 'w')); cutfit.meant.cache_clear() if hasattr(cutfit.meant, 'cache_clear') else None
    M.make('904', 'proof'); say(J('904')['checks']['cards']['pass'] and J('904')['checks']['cards'].get('meant'), 'what is meant so, with its reason in meant.json, passes and is written down', J('904')['why'])
    q = json.loads(was); q.pop('rulers'); json.dump(q, open(p, 'w')); r = J('928'); r['checks']['holes'] = {'pass': True, 'asked': 1, 'found': [], 'near': []}; json.dump(dict(r, **{'pass': True}), open(f'{d}/out/gate/928.json', 'w')); young = gate.released('928'); t = M.spared('928', 'proof') or ''; r = J('928')
    say(young == (False, ['was never asked: holes, with the sharper ruler']) and 'nothing is filmed' in t and not r['pass'] and r['checks']['holes']['found'] and r['checks']['holes']['ruler'] == holes.RULER, 'what a duller ruler has passed counts as never asked, and is asked once more, by itself: ' + t[-60:], (young, t, r['why'])); say(set(gate.FILE) == set(gate.ASKED) and all(gate.sharp(k) for k in gate.ASKED), 'and of every question the gate knows how sharp its ruler is', set(gate.FILE) ^ set(gate.ASKED))
    json.dump({'holes 928': 'a brooch of glass'}, open(d + '/meant.json', 'w')); r = gate.let_through('928', J('928')['checks'])['holes']; say(r['pass'] and r['meant'][0]['why'] == 'a brooch of glass', 'a hole that is meant needs the shot and a reason, and nobody by name', r)
    gate.check('912'); say(not J('912')['pass'], 'a refused shot that is asked again without being filmed stays refused'); f = f'{d}/out/gate/901.json'; r = J('901'); r['checks'].pop('faces'); json.dump(r, open(f, 'w')); say(not gate.released('901')[0], 'a shot that was never asked one of the questions is not released')
    r['checks']['necks']['ruler'] = 0; json.dump(r, open(f, 'w')); young = gate.released('901')[1]; t = M.spared('901', 'proof'); say('necks, with the sharper ruler' in young[0] and t and gate.released('901')[0], 'the same for a ruler that looks on while a shot is filmed: it is put to the poses that stand, and nothing is filmed', (young, t, J('901')['why']))
    p = f'{d}/out/gate/parts/901-seams.json'; was = open(p).read(); json.dump(dict(json.loads(was), ruler=0), open(p, 'w')); r = gate.seams('901', None); open(p, 'w').write(was); say(r['pass'] is None and 'film it again' in r['missing'] and gate.seams('901', None)['pass'], 'only the seams need the brush itself: for them the shot is filmed once more', r)
    open(f'{d}/out/proof/902.mp4', 'ab').write(b'x'); say(gate.released('902') == (False, ['filmed again since it was checked']), 'another piece of film than the one that was asked is not released')
    import fcntl; line = tempfile.mkdtemp(); open(line + '/.turns', 'w').write('1'); f = open(line + '/.turn', 'a'); fcntl.flock(f, fcntl.LOCK_EX)
    try: p = subprocess.run([sys.executable, '-B', HERE + '/gate.py', 'eye', '908', 'guest right hand', 'laid beside three real ones'], capture_output=True, text=True, timeout=120, env={k: v for k, v in dict(os.environ, STAGE_LINE=line).items() if k != 'STAGE_TURN'}); r = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired: r = 1, 'it stood in the line'
    f.close(); shutil.rmtree(line, ignore_errors=True); say(r[0] == 0 and 'before me' not in r[1], 'whoever signs a drawing stands in no line, also when every place is taken', r)


def whole(d, M):
    """The questions about the film as a whole"""
    import asked, company, context, manner; order = list(M.ORDER); L = json.load(open(d + '/context.json'))
    def ask(what, shots, f, want):
        M.ORDER[:] = shots; F = f(); say(bool(F) == want, f"{what}: {(F[0] if isinstance(F[0], str) else F[0].get('words') or company.words(F[0])) if F else 'passes'}", F)
    try:
        ask('she stands beside him, and after the cut she is gone', ['901', '920'], lambda: company.film()['found'], True); ask('both are still there', ['901', '918'], lambda: company.film()['found'], False)
        loud = lambda: [w for w in manner.check()['found'] if 'loud' in w]; ask('the room leaves twice within three seconds', ['921', '905', '922'], loud, True); ask('it leaves once', ['901', '921', '905'], loud, False)
        first = [i for i in M.CUTS if i[0] == '1']; ask('every line has a cause and an answer', first, lambda: context.check(L, save=False)['found'], False); L['lines']['B1'].pop('prompt'); ask('a line that nothing in the film causes', first, lambda: context.check(L, save=False)['found'], True)
        put = lambda: asked.check()['found']; ask('a shot in which the ruler for arms was blind', ['918'], put, True); ask('a man cut out of paper: he has an arm, and no ruler can measure it', ['927'], put, True); ask('two shots in which every question was put', ['901', '902'], put, False)
    finally: M.ORDER[:] = order


CHANGES = (      # what is changed, in which file, how, and which shots of the example are old then
    ('a drawing of the kit that this film does not use', 'hands', 'def fan_point(c, P, at=(0, 0), size=1.0', 'def fan_point(c, P, at=(0, 0), size=1.1', ''), ('the words that tell people what one sees', 'scene1', 'He has nothing to say.', 'He says nothing.', ''),
    ('how wide the arm of a lady is', 'wear', 'def arm_scale(b, kind, slim=(1., 1., 1.))', 'def arm_scale(b, kind, slim=(1., 1., .9))', '104'), ('where he stands', 'scene1', "'at': (-.22, .0)", "'at': (-.24, .0)", '104'),
    ('when he shuts his eyes', 'scene1', 'blink=[13, 36]', 'blink=[13, 40]', '106'), ('the walls of the room', 'salon', 'def shell(c, seed):', 'def shell(c, seed, high=1):', '101 102 104 105 106'))


def old(d):
    """A shot is old when something it stands on has changed, and only then. No file is touched: the program is told that another text stands in it"""
    os.environ['FILM'] = d; where.film(); import cut as M, depends as D, ladies; M.load(); r, t = quiet(D.proof); say(not r, 'depends.py: thirteen changes, and for each those who stand on it', t); say(not M.stale('proof'), 'right after it was filmed no shot is old', M.stale('proof'))
    @contextlib.contextmanager
    def told(file, a, b):
        p = where.source(file); was = D.text(p); assert a in was, f'{file}.py no longer says {a}'; D.TEXTS[p] = was.replace(a, b, 1); M.SIGNS.clear(); D.forget()
        try: yield
        finally: D.TEXTS[p] = was; M.SIGNS.clear(); D.forget()
    for what, file, a, b, want in CHANGES:
        with told(file, a, b): r = M.stale('proof'); say(' '.join(r) == want, f"changed: {what}. Old: {' '.join(r) or 'nothing'}", r)
    j = M.piece('102', 'proof')[1]
    with told('ladies', 'LADY = ', 'LADY = LADIES = '): t = M.spared('102', 'proof') or ''; say('nothing is filmed' in t and M.piece('102', 'proof')[1]['drawing'] == j['drawing'], 'a new program that draws the same: compared, signed, not filmed again', t)
    p_, f_ = f'{d}/out/gate/parts/102-seams.json', f'{d}/out/gate/102.json'; was_, sure = open(p_).read(), open(f_).read(); json.dump(dict(json.loads(was_), found=[dict(kind='gap', who='lady', joint='right knee', picture=1)], **{'pass': False}), open(p_, 'w')); json.dump(dict(json.loads(sure), **{'pass': False}), open(f_, 'w'))      # as gate.check leaves a refused shot: the ruler and the answer both say no
    with told('ladies', 'LADY = ', 'LADY = LADIES = '), contextlib.redirect_stdout(None): t = M.spared('102', 'proof')
    open(p_, 'w').write(was_); open(f_, 'w').write(sure); say(t is None, 'the same for a shot that was refused: it is filmed again, for a cure can be a hair thin', t)
    was = ladies.LADY['hair']; ladies.LADY['hair'] = ['#4a6f9a', '#2f4f7a', '#1f355a', '#0f1a30']
    with told('ladies', 'LADY = ', 'LADY = ALL = '), contextlib.redirect_stdout(None): t = M.spared('102', 'proof')
    say(t is None, 'a new program that draws something else: it wants to be filmed', t)
    ladies.LADY['hair'] = was; j.pop('id'); M.note('102', 'proof', **j)


def handed(d):
    """What the line is told about the example: hands with their pictures, each drawing once. And what comes back from its checkers"""
    import hand_over as H; R = {r['id']: r for r in json.load(open(d + '/register/104.json'))}; h = R['gentleman']['parts'].get('right hand') or {}; say(h.get('mask') and os.path.exists(f"{d}/{h['mask']}") and len(h['joints']) == 5 and R['gentleman']['parts']['left hand'] == {'large': 0}, 'every hand that one sees stands in the register with its small picture and its joints', R['gentleman']['parts'])
    J = json.load(open(d + '/joints.json')); mine = {x: sorted((k, w) for k, P in J.items() for w, q in P.items() if x not in q['same']) for x in ('right', 'left', 'neck')}; say(len(mine['neck']) == 4 and len([k for k, w in mine['right'] if w == 'gentleman']) == 2, 'four necks, and his right hand twice, hanging and raised: every drawing is to be asked about once, however often one sees it', mine)
    s = d + '/out/swarm'; os.makedirs(s + '/answers', exist_ok=True); form = json.load(open(where.skill() / 'assets/swarm-form.json'))['pages']['hand']['ask'][0]['answers']; ok = next(chr(65 + n) for n, (a, _) in enumerate(form) if not a.startswith(('no hand', 'cannot'))); K = [k for k, w in mine['right'] if w == 'gentleman']; seen = []
    json.dump([dict(key=k, kind='hand', person='gentleman', picture=k, side='right', also=[a for a, P in J.items() if P.get('gentleman', {}).get('same', {}).get('right') == k], pages=['p'], file='x.jpg') for k in K], open(s + '/asked.json', 'w')); open(s + '/faults.csv', 'w').write('state,picture,person,side,checkers,signs,also,judge\n')
    for n in (1, 2):
        json.dump({f'{k}-hand': ['a hand that offers', ok] for k in K[:n]}, open(s + '/answers/p.json', 'w')); os.utime(s + '/faults.csv', (time.time() + n * 9,) * 2); H.took_new(); L = json.load(open(d + '/looked.json')); seen.append('gentleman right hand' in L.get('104', {})); os.utime(d + '/out/line/claims.json', (time.time() + n * 9 + 1,) * 2)
    say(seen == [False, True], 'a hand with two drawings counts as looked at when both have been, and nobody has to write it down', seen); shutil.rmtree(s); os.remove(d + '/looked.json'); os.remove(d + '/out/line/claims.json')


def right():
    """The whole way of a film, as somebody goes it who has only read the page"""
    d = tempfile.mkdtemp(prefix='film-') + '/ten'; ok, text = new(d); say(ok, 'start.py lays out a film', text); env = {**os.environ, 'BOA_SKILL': str(where.skill())}
    def cel(*a, **k): p = subprocess.run([d + '/cel', *a], cwd=d, capture_output=True, text=True, env={**env, **k}); return p.returncode, (p.stdout + p.stderr).strip()
    c, t = cel('cut', 'proof', 'all', 'at_once=2'); say(c == 0 and '6 of 6 pass' in t, 'its six shots are filmed and pass the gate', t); c, t = cel('cut', 'proof', 'all'); say(c == 0 and '6 stand as they were filmed' in t, 'asked for once more, nothing is filmed twice', t)
    def duller(id): f = f'{d}/out/gate/{id}.json'; r = json.load(open(f)); r['checks']['holes']['ruler'] = 0; json.dump(r, open(f, 'w'))
    duller('102'); c, t = cel('cut', 'proof', 'all'); say(c == 0 and '5 stand as they were filmed' in t and '102 stands as it was filmed, nothing is filmed' in t and json.load(open(d + '/out/gate/102.json'))['checks']['holes']['ruler'] > 0, 'a ruler has become sharper: the same command asks this one question again, and films nothing', t); old(d); c, t = cel('gate', 'film'); say(c == 0, 'the film as a whole passes: ' + t.splitlines()[0], t)
    c, t = cel('heard', 'proof'); say(c == 0, 'heard.py: ' + t.splitlines()[0], t); f = d + '/sounds/effects/effects.json'; s = open(f).read(); open(f, 'w').write(s.replace('"at": 1.0, "gain": 7', '"at": 1.0, "gain": -40')); c, t = cel('heard'); say(c == 1 and 'cloth' in t, 'a noise that nobody hears is named: ' + t.splitlines()[-1], t); open(f, 'w').write(s)
    c, t = cel('reel', 'proof', 'out/film.mp4'); q = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', d + '/out/film.mp4'], capture_output=True, text=True).stdout.split(); say(c == 0 and q == ['video', 'audio'], 'they are joined with their sound', t)
    c, t = cel('hand_over'); say(c == 0, 'the film is handed over to the line of the main plugin', t); handed(d); c, t = cel('line', 'round', '.', 'free'); m = re.search(r'(\d+) of 6 shots have passed everything. (\d+) faults, (\d+) to look at', t); say(bool(m) and m[2] == '0' and 'CANNOT RUN' not in t, f"its programs run, and find no fault{', ' + m[3] + ' places to look at' if m else ''}", t)
    duller('102'); c, t = cel('line_state', '102'); say(c == 1 and 'was never asked: holes, with the sharper ruler' in t, 'until it has been asked again, the shot is open', t); cel('gate', 'later', '102')
    c, t = cel('line_state', *(str(i) for i in range(101, 107))); say(c == 1 and t.count('nobody has been asked') == 6, 'what no checker has been asked yet is open and not passed: all six shots. The line itself only has hints: ' + ('; '.join(f'{x[:50]} [{y}]' for x, y in re.findall(r'no or small to: ([^\[\n]+)\[([^\]]+)\]', t)[:4]) or 'none'), t); c, t = cel('reel', 'make', 'out/last.mp4'); say(c != 0 and not os.path.exists(d + '/out/last.mp4'), 'so the film is not released', t)
    her = d + '/cast/lady.py'; s = open(her).read(); open(her, 'w').write('from ladies import LADY as BASE, M; import ladies      # her colours; SIZE = 1.\ndef draw(c, light="room", **k): c.scale(SIZE, SIZE); ladies.draw(c, light, **k)\nfrom figures import lady as posed, lady_from_behind as behind\n')      # a remark has swallowed the end of its line
    c, t = cel('cut', 'proof', '102', '103'); say(c == 1 and '102 BROKE: lady.py:2 draw uses "SIZE", and nobody defines it' in t and '1 stand as they were filmed: 103' in t, 'a word that nobody defines is named before anything is drawn, and only who stands on it is held back', t); c, t = cel('line_state', '102'); say(c == 1 and 'could not be drawn' in t, 'and the state of the line says so until it can be drawn', t); open(her, 'w').write(s)
    s = open(d + '/scene1.py').read(); open(d + '/scene1.py', 'w').write(s.replace('blink=[13, 36]', 'blink=[13, 40]')); c, t = cel('line_state', 'hook', CEL_EVENT='end', CEL_CHANGED='scene1.py'); say(c == 1 and '106' in t and 'not filmed' in t, 'a shot that is changed and not filmed is named at the end of the turn', t); shutil.rmtree(os.path.dirname(d), ignore_errors=True)


def main(A):
    if A[:1] == ['fault']: faults(A[1:])
    elif A == ['right']: right()
    elif A == ['quick']:
        d = tempfile.mkdtemp(prefix='quick-') + '/film'; new(d); open(d + '/script.md', 'a').write(SAID); os.environ['FILM'] = d; where.film(); import cut as M, gate; M.load(); quick(M, gate); shutil.rmtree(os.path.dirname(d), ignore_errors=True)
    elif not A:
        P = [(k, subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), k], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for k in ('fault', 'right')]
        for k, p in P: t = p.communicate()[0]; print({'fault': 'planted faults', 'right': 'the example film'}[k] + '\n' + '\n'.join(l for l in t.splitlines()[:-1] if not l.startswith('  !'))); p.returncode and FAILED.append(k)
    else: print(__doc__); return 2
    print(f'BAD: {len(FAILED)}' if FAILED else 'OK'); return int(bool(FAILED))


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
