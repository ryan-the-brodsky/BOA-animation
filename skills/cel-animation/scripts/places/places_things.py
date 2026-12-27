"""Everything that can stand in a room or in a street, built from places_mesh.py. Each function gets the mesh (already standing on its spot, front to -y), its row of the plan, and its own chance numbers.
A new thing: write `def NAME(m, t, R)` here, and it can be named in a plan. The first line of each says its usual size."""
import contextlib
import numpy as np
from places_mesh import ACROSS, GLAZED, NOLINE, NOSUN, SHELL, SMOOTH, THIN, UPGRAIN, Chance


def size(t, *usual):
    s = t.get('size', usual); s = list(s) if isinstance(s, (list, tuple)) else [s]; return [float(a if a is not None else b) for a, b in zip(s + [None] * 9, usual)]


def ledge(m, name, x0, x1, y0, y1, z):
    """a place where things and hands can lie"""
    m.things[m.thing].setdefault('ledges', []).append(dict(name=name, corners=[m.world(p).tolist() for p in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]))


BOOKS = ('8c4a3f', '4d6478', 'b08a4e', '5f7257', '7a5a76', 'c2b391', '3f4d5c', 'a65f45', '6f8a8c', '8f8266')
JARS = ('b5653a', 'c79a4b', '7e8f5a', '8f4538', 'd8c9a4', '6e7f86', 'a8744a')


# ---------------------------------------------------------------- small things: put(m, 'cups', x, y, z)
def books(m, R, w, h=.30, lean=True, d=.17):
    """a row of books, w wide, seen from the front"""
    x = 0
    while x < w - .02:
        if R.yes(.07) and x > .1: x += R(.04, .14); continue
        b = R(.018, .05); g = h * R(.62, .95); c = R.pick(BOOKS)
        if lean and R.yes(.06) and x + .13 < w:
            with m.here(x + .02, 0, 0, R=[[np.cos(.24), 0, np.sin(.24)], [0, 1, 0], [-np.sin(.24), 0, np.cos(.24)]]): m.box('book', 0, .02, 0, b, d, g, tone=0)
            x += b + .09; continue
        if x + b > w: break
        k = m.mat('book', col=c); m.box(k, x, R(.0, .03), 0, b, d * R(.8, 1), g)
        if R.yes(.45): m.box(m.mat('paper', col='d9c79a'), x + b * .12, -.002 + .0, g * R(.6, .78), b * .76, .02, g * .10, flag=THIN)
        x += b + .001


def pile(m, R, n=4, col=None):
    z = 0
    for i in range(n):
        h = R(.018, .045); w, d = R(.16, .24), R(.12, .17)
        with m.here(R.near(0, .015), R.near(0, .015), z, R.near(0, 14)): m.slab(m.mat('book', col=col or R.pick(BOOKS)), 0, 0, 0, w, d, h); m.slab('paper', .004, 0, h * .14, w - .006, d + .002, h * .72, flag=THIN)
        z += h


def bottle(m, R, x=0, y=0, h=None, col=None): h = h or R(.2, .32); r = h * R(.12, .16); m.lathe(m.mat('glassware', col=col or R.pick(('5f7a62', '7a5a3c', '8fa7a0', '4a5f6e', 'b0b7a0'))), [(r, 0), (r, h * .58), (r * .4, h * .75), (r * .36, h * .94), (r * .46, h * .95), (r * .46, h)], x, y, 0, 8); m.lathe('paper', [(r * 1.03, h * .2), (r * 1.03, h * .46)], x, y, 0, 8, flag=THIN)
def jar(m, R, x=0, y=0, h=None): h = h or R(.12, .22); r = h * R(.32, .45); m.drum(m.mat('glassware', col=R.pick(JARS)), x, y, 0, r, h * .84, 9); m.drum(R.pick(('wooddark', 'tin', 'wood')), x, y, h * .84, r * .92, h * .16, 9)
def cup(m, R, x=0, y=0, col=None): m.spot('steam', x, y, .09, size=.04); c = m.mat('china', **({'col': col} if col else {})); m.lathe(c, [(.022, 0), (.034, .02), (.04, .08)], x, y, 0, 10); m.lathe('coffee', [(.036, .074), (0, .075)], x, y, 0, 10, flag=NOLINE); a = R(-60, 60); a = np.radians(a); m.tube(c, [(x + np.cos(a) * r, y + np.sin(a) * r, z) for r, z in ((.036, .066), (.062, .06), (.062, .03), (.034, .022))], .006, 5, flag=THIN)
def plate(m, R, x=0, y=0): m.lathe('china', [(.05, 0), (.06, .008), (.105, .018)], x, y, 0, 14)
def bowl(m, R, x=0, y=0): m.lathe(m.mat('china', col=R.pick(('c9b48f', '7f9aa0', 'd8d0c0', 'a8604a'))), [(.045, 0), (.09, .035), (.12, .08)], x, y, 0, 12); [m.ball(m.mat('plain', col=R.pick(('c8553d', 'd99a3e', '9aa84c', 'c77f3a'))), x + R.near(0, .05), y + R.near(0, .05), .085, .036, n=8) for _ in range(4)]
def carton(m, R, x=0, y=0, w=None): w = w or R(.18, .4); d, h = w * R(.6, 1), w * R(.4, .9); m.slab('carton', x, y, 0, w, d, h); m.slab(m.mat('paper', col='c9b183'), x, y, h * .001 + .001, w * .16, d + .004, h + .002, flag=THIN)
def basket(m, R, x=0, y=0, w=.32): m.lathe('wicker', [(w * .38, 0), (w * .5, w * .4), (w * .53, w * .42)], x, y, 0, 10); [m.ball(m.mat('plain', col=R.pick(('c9923f', 'b87a35', 'd8ab62'))), x + R.near(0, w * .28), y + R.near(0, w * .28), w * .42, w * .17, n=8, squash=.6) for _ in range(7)]
def papers(m, R, x=0, y=0, n=4):
    for i in range(n):
        with m.here(x + R.near(0, .06), y + R.near(0, .05), .0015 * i, R.near(0, 28)): m.slab('letter', 0, 0, 0, .21, .297, .0015, flag=THIN)
def pens(m, R, x=0, y=0): m.drum(R.pick(('leather', 'tin', 'china')), x, y, 0, .035, .10, 9); [m.rod(m.mat('plain', col=R.pick(('a8483c', '3d4a5c', 'c89a45', '2f2b33'))), (x + R.near(0, .014), y + R.near(0, .014), .02), (x + R.near(0, .05), y + R.near(0, .04), R(.15, .19)), .004, 4, flag=THIN) for _ in range(5)]
def telephone(m, R, x=0, y=0): m.shape('bakelite', [(x - .1, 0), (x + .1, 0), (x + .085, .05), (x + .05, .085), (x - .05, .085), (x - .085, .05)], .16, y - .08); m.tube('bakelite', [(x - .11, y, .10), (x - .09, y, .125), (x + .09, y, .125), (x + .11, y, .10)], [.026, .017, .017, .026], 6); m.lathe('china', [(.038, .0), (.036, .006)], x, y - .083, .035, 10, flag=THIN)
def desklamp(m, R, x=0, y=0, col=None):
    c = m.mat('lampshade', **({'col': col} if col else {})); m.lathe('brass', [(.085, 0), (.08, .02), (.02, .035), (.014, .05)], x, y, 0, 12); m.rod('brass', (x, y, .04), (x, y, .36), .009); m.lathe(c, [(.055, .16), (.15, 0)], x, y, .33, 12); m.lathe('glow', [(.03, 0), (.04, .03), (.0, .06)], x, y, .335, 8, flag=NOLINE); m.lamp(x, y, .36, reach=.75, down=.95, power=1.)
def pot(m, R, x=0, y=0, h=.45, kind=None, r=None):
    """a plant in a pot"""
    r = r or h * .2; m.lathe(m.mat('pot', col=R.pick(('a8643f', '8f8a80', '6f7f86', 'c2a878'))), [(r * .72, 0), (r, r * 1.5), (r * 1.1, r * 1.5), (r * 1.1, r * 1.75)], x, y, 0, 12); m.lathe('soil', [(r, r * 1.65), (0, r * 1.7)], x, y, 0, 10, flag=NOLINE); kind = kind or R.pick(('blades', 'round', 'hang')); z = r * 1.7; c = m.mat('leaf', col=R.pick(('5d7a4a', '4f7355', '77864a')))
    for i in range({'blades': 16, 'round': 22, 'hang': 26}[kind]):
        a = R(0, 6.28); L = (h - z) * R(.6, 1.05); w = L * {'blades': .13, 'round': .34, 'hang': .2}[kind]; b = R(.15, .5) if kind == 'blades' else R(.3, .95); dx, dy = np.cos(a), np.sin(a); s = np.array([-dy, dx, 0]); drop = -.55 if kind == 'hang' else 0
        if kind == 'blades': p = [np.array([x, y, z]), np.array([x + dx * L * b * .5, y + dy * L * b * .5, z + L * .6]), np.array([x + dx * L * b, y + dy * L * b, z + L * .92])]; m.add(c, [p[0] - s * w * .4, p[0] + s * w * .4, p[1] + s * w * .6, p[1] - s * w * .6, p[2]], [[0, 1, 2], [0, 2, 3], [3, 2, 4]], tone=R.near(0, .1))
        else: q = np.array([x + dx * L * b * .55, y + dy * L * b * .55, z + L * (.95 - b * .6) + drop * L * b]); o = np.array([dx, dy, .35 + drop]) * w; m.add(c, [q - o * .9, q + s * w * .55, q + o * 1.1, q - s * w * .55], [[0, 1, 2], [0, 2, 3]], tone=R.near(0, .13)); m.rod(m.mat('leaf', col='5a6a40'), (x, y, z), q, .004, 4, flag=THIN) if i % 2 == 0 else None
def clocksmall(m, R, x=0, y=0): m.lathe('wooddark', [(.06, 0), (.07, .02), (.05, .04)], x, y, 0, 10); m.ball('brass', x, y, .10, .06, squash=1., n=12)
def frame(m, R, x=0, y=0, w=.15, h=.2):
    with m.here(x, y, 0, R.near(0, 15), -12): m.slab(R.pick(('wooddark', 'brass', 'whitewood')), 0, 0, 0, w, .012, h); m.plate(m.mat('picture', col=R.pick(('c9b48f', '9fb0a8', 'c79a7a')), col2=R.pick(('6f8a8c', '8a6a5a', '5f7257')), c=w / 2 - .02, d=h / 2 - .02), -w / 2 + .02, .02, w / 2 - .02, h - .02, -.007, flag=THIN)
def till(m, R, x=0, y=0): m.slab('machine', x, y, 0, .42, .4, .14); m.shape('machine', [(x - .19, .14), (x + .19, .14), (x + .19, .3), (x - .19, .3)], .2, y); m.quad(m.mat('machine', tone=-.1), [(x - .19, y - .16, .14), (x + .19, y - .16, .14), (x + .19, y, .29), (x - .19, y, .29)]); [m.slab('china', x - .14 + .07 * i, y - .13 + .045 * j, .155 + .042 * j, .04, .03, .02, flag=THIN) for i in range(5) for j in range(3)]; m.slab('machine', x + .1, y + .1, .3, .16, .05, .1); m.plate('glow', x + .04, .32, x + .16, .38, y + .073, flag=THIN)
def coffeemachine(m, R, x=0, y=0): m.slab('machine', x, y, 0, .62, .46, .10); m.slab('chrome', x, y + .12, .10, .60, .2, .34); m.slab('machine', x, y, .40, .64, .46, .12); [m.drum('chrome', x + a, y - .1, .30, .03, .1, 8) or m.rod('bakelite', (x + a, y - .1, .32), (x + a, y - .3, .30), .012) for a in (-.15, .15)]; [m.lathe('china', [(.025, .52), (.038, .58)], x - .25 + .1 * i, y + R.near(0, .06), 0, 8) for i in range(6)]; m.drum('chrome', x + .2, y - .14, .13, .045, .09, 9)
def cake(m, R, x=0, y=0): m.lathe('china', [(.06, 0), (.02, .02), (.02, .1), (.15, .115)], x, y, 0, 14); m.drum(m.mat('plain', col=R.pick(('b8703f', 'e0c08a', '8a4f3a', 'd99a9a'))), x, y, .12, .115, R(.06, .1), 14)
def bread(m, R, x=0, y=0): [m.ball(m.mat('plain', col=R.pick(('c58b45', 'b8773a', 'd6a35c')), vary=.05), x + .13 * i, y + R.near(0, .02), .045, (.06, .13, .06), rough=.05, n=9, squash=.8, rnd=R) for i in range(R.whole(2, 4))]
def candle(m, R, x=0, y=0): h = R(.08, .18); m.drum('brass', x, y, 0, .04, .015, 10); m.drum('china', x, y, .015, .014, h, 7); m.spot('flame', x, y, h + .012, size=.02)
def radio(m, R, x=0, y=0): m.slab('wooddark', x, y, 0, .34, .16, .2); m.plate(m.mat('cloth', col='b89a6a'), x - .15, .03, x + .03, .17, y - .082, flag=THIN); m.lathe('brass', [(.03, 0), (.028, .01)], x + .1, y - .09, .1, 10, flag=THIN); m.plate('glow', x + .055, .135, x + .15, .165, y - .082, flag=THIN)
def screen(m, R, x=0, y=0): m.slab('bakelite', x, y, 0, .22, .16, .012); m.slab('bakelite', x, y + .02, 0, .05, .03, .16); m.slab('bakelite', x, y, .12, .56, .035, .34); m.plate(m.mat('skyglass'), x - .265, .135, x + .265, .445, y - .019, flag=THIN | NOLINE); m.slab('machine', x, y - .24, 0, .42, .14, .018)
def kettle(m, R, x=0, y=0): m.spot('steam', x + .155, y, .15, size=.05, hot=True); c = m.mat('enamel', col=R.pick(('b5523f', '6f8f96', 'd6cdb8'))); m.lathe(c, [(.085, 0), (.095, .05), (.075, .12), (.03, .145), (.012, .16)], x, y, 0, 12); m.tube(c, [(x + .08, y, .06), (x + .13, y, .10), (x + .155, y, .14)], [.018, .013, .01], 6); m.tube('bakelite', [(x - .07, y, .12), (x - .06, y, .2), (x + .05, y, .21), (x + .07, y, .13)], .008, 5)
def saucepan(m, R, x=0, y=0): r = R(.08, .12); m.drum(R.pick(('chrome', 'iron', 'enamel')), x, y, 0, r, r * 1.05, 12); m.rod('bakelite', (x - r, y, r * .8), (x - r - .16, y - .04, r * .9), .009)
def fruit(m, R, x=0, y=0): bowl(m, R, x, y)
def toys(m, R, x=0, y=0): [m.slab(m.mat('plain', col=R.pick(('b8584a', 'd0a24c', '5d7f8c', '6f8a57'))), x + .07 * i, y + R.near(0, .03), 0, .055, .055, .055) for i in range(3)]
def book(m, R, x=0, y=0):
    with m.here(x, y): pile(m, R, 1)
def typewriter(m, R, x=0, y=0):
    c = m.mat('machine', col=R.pick(('4f5a54', '5a4a44', '6b7a78'))); m.slab(c, x, y, 0, .34, .32, .07); m.slab(c, x, y + .07, .07, .30, .16, .07); m.rod('bakelite', (x - .2, y + .06, .16), (x + .2, y + .06, .16), .022, 9); m.plate('letter', x - .11, .15, x + .11, .33, y + .075, flag=THIN)
    [m.slab('china', x - .12 + .03 * i, y - .05 - .035 * j, .07 - .006 * j, .02, .02, .012, flag=THIN) for j in range(3) for i in range(9)]
def flowers(m, R, x=0, y=0):
    m.lathe(m.mat('glassware', col=R.pick(('7f9aa0', 'c9b48f', '8a5a6a'))), [(.035, 0), (.05, .07), (.025, .14), (.035, .17)], x, y, 0, 10)
    for i in range(9): a, b = R(0, 6.28), R(.03, .13); z = R(.25, .38); m.rod(m.mat('leaf'), (x, y, .15), (x + b * np.cos(a), y + b * np.sin(a), z), .003, 4, flag=THIN); m.ball(m.mat('plain', col=R.pick(('d98a6a', 'e0c06a', 'c26a72', 'e8dcc4'))), x + b * np.cos(a), y + b * np.sin(a), z, .026, rough=.2, n=7, rnd=R)


SMALL = {k: globals()[k] for k in 'books pile bottle jar cup plate bowl carton basket papers pens telephone desklamp pot clocksmall frame till coffeemachine cake bread candle radio screen kettle saucepan fruit toys flowers book typewriter'.split()}
MANY = dict(cups='cup', bottles='bottle', jars='jar', plates='plate', cartons='carton', plant='pot', plants='pot', lamp='desklamp', clock='clocksmall', letters='papers', phone='telephone', photo='frame', cakes='cake')


def put(m, R, what, x0, x1, y0, y1, z):
    """things of the list spread along a ledge; ["cups", 3], "till", {"small": "lamp", "x": .4}"""
    W = []
    for w in what:
        if isinstance(w, dict): W.append((w['small'], w))
        elif isinstance(w, (list, tuple)): W += [(w[0], {})] * int(w[1])
        else: W.append((w, {}))
    n = len(W)
    for i, (w, own) in enumerate(W):
        k = MANY.get(w, w)
        if k not in SMALL: raise SystemExit(f'Nothing small is called "{w}". There are: {", ".join(sorted(set(SMALL) | set(MANY)))}')
        x = own.get('x', x0 + (x1 - x0) * (i + .5) / n + R.near(0, .18 * (x1 - x0) / n)); y = own.get('y', (y0 + y1) / 2 + R.near(0, max(0, (y1 - y0) / 2 - .12)) * .8)
        with m.here(x, y, z, own.get('turn', R.near(0, 12))):
            if k == 'books':
                with m.here(-.2, -.08, 0): books(m, R, own.get('wide', .4), .26)
            elif k == 'pot': pot(m, R, h=own.get('high', .38))
            else: SMALL[k](m, R)


def fillshelf(m, R, w, d, h, what=None):
    """what stands on one board, w wide, with h of room above it: every board another mixture"""
    x = 0
    while x < w - .06:
        room = w - x; k = R.pick(what or ('books', 'books', 'books', 'jars', 'bottles', 'carton', 'bowl', 'gap', 'frame', 'pile', 'pot')); g = min(room, R(.25, .7))
        if k == 'books':
            with m.here(x, -d / 2 + .02, 0): books(m, R, g, min(h * .93, R(.24, .33)), d=min(d * .8, .2))
        elif k in ('jars', 'bottles'):
            q = x + .06
            while q < x + g - .03: (jar if k == 'jars' else bottle)(m, R, q, R.near(-.02, .05), min(h * .86, R(.13, .22) if k == 'jars' else R(.2, .3))); q += R(.1, .15)
        elif k == 'carton': w_ = min(g, h * .95, .36); carton(m, R, x + w_ / 2, 0, w_ * .9); g = w_ + .05
        elif k == 'bowl': g = .27; bowl(m, R, x + .13, 0)
        elif k == 'frame': g = .2; frame(m, R, x + .1, 0, .14, min(.2, h * .8))
        elif k == 'bread': g = .5; bread(m, R, x + .08, 0)
        elif k == 'basket': g = .36; basket(m, R, x + .18, 0, .3)
        elif k == 'folders':
            q = x
            while q < x + g - .07: m.box(m.mat('book', col=R.pick(('6b7078', '8a8f86', '9a6a52', '4f5f6e'))), q, -d / 2 + .02, 0, .07, d * .8, min(h * .9, .31)); m.box('paper', q + .015, -d / 2 + .015, h * .45, .04, .02, .07, flag=THIN); q += .074
        elif k == 'plates': g = .26; [m.lathe('china', [(.06, 0), (.11, .016)], x + .13, 0, .017 * i, 12) for i in range(R.whole(3, 7))]
        elif k == 'cups': [m.lathe(m.mat('china'), [(.025, 0), (.04, .08)], x + .06 + .1 * i, R.near(0, .04), 0, 9) for i in range(int(g / .1))]
        elif k == 'pile':
            with m.here(x + .12, 0, 0): pile(m, R, R.whole(2, 5))
            g = .27
        elif k == 'pot': g = .28; pot(m, R, x + .13, 0, h=min(h * .9, .3))
        x += g + R(.0, .05)


# ---------------------------------------------------------------- furniture. Front to -y, middle of the foot at 0, 0
def table(m, t, R):
    """1.4 x .8, .75 high"""
    w, d, h = size(t, 1.4, .8, .75); c = t.get('of', 'wood'); r = t.get('round')
    if r: m.lathe(c, [(.0, 0), (w / 2 - .01, 0), (w / 2, .012), (w / 2, .035)], 0, 0, h - .035, 22); m.lathe(R.pick(('iron', 'wooddark')), [(w * .3, 0), (w * .28, .02), (.035, .05), (.03, h - .04)], n=10)
    else:
        m.slab(c, 0, 0, h - .035, w, d, .035); m.slab(c, 0, 0, h - .13, w - .14, d - .14, .095, tone=-.1)
        for x in (-1, 1):
            for y in (-1, 1): m.slab(c, x * (w / 2 - .075), y * (d / 2 - .075), 0, .06, .06, h - .035, flag=UPGRAIN, tone=-.05)
    if t.get('cloth'): c2 = m.mat('cloth', **({} if t['cloth'] is True else {'col': t['cloth']})); m.slab(c2, 0, 0, h, w + .02, d + .02, .004); [m.cloth(c2, lambda u, v, s=s: ((u - .5) * (w + .02), np.full_like(u, s * (d / 2 + .012)) + s * .012 * np.sin(u * 40) * v, h + .004 - v * (.2 + .02 * np.sin(u * 9 + s))), 40, 3) for s in (-1, 1)]; [m.cloth(c2, lambda u, v, s=s: (np.full_like(u, s * (w / 2 + .012)) + s * .012 * np.sin(u * 30) * v, (u - .5) * (d + .02), h + .004 - v * (.2 + .02 * np.sin(u * 7 + s))), 26, 3) for s in (-1, 1)]
    ledge(m, t['name'], -w / 2 + .05, w / 2 - .05, -d / 2 + .05, d / 2 - .05, h); k = .3 if r else .42; put(m, R, t.get('with', ()), -w * k, w * k, -d * .3, d * .3, h + (.004 if t.get('cloth') else 0))
def desk(m, t, R):
    """1.5 x .75, .75 high, with drawers"""
    w, d, h = size(t, 1.5, .75, .75); c = t.get('of', 'wood'); m.slab(c, 0, 0, h - .04, w, d, .04); m.box(c, -w / 2 + .03, d / 2 - .06, .12, w - .06, .025, h - .16, tone=-.1)
    for s in (-1, 1):
        x = s * (w / 2 - .22) - .19; m.box(c, x, -d / 2 + .04, .06, .38, d - .1, h - .10, tone=-.05)
        for i in range(3): z = .09 + i * (h - .16) / 3; m.box(c, x + .02, -d / 2 + .025, z, .34, .02, (h - .16) / 3 - .02); m.rod('brass', (x + .13, -d / 2 + .012, z + .1), (x + .25, -d / 2 + .012, z + .1), .006, 5, flag=THIN)
        m.box('wooddark', x + .02, -d / 2 + .08, 0, .34, d - .18, .06)
    ledge(m, t['name'], -w / 2 + .05, w / 2 - .05, -d / 2 + .05, d / 2 - .05, h); put(m, R, t.get('with', ('papers', 'pens', 'lamp', 'pile')), -w * .44, w * .44, -d * .32, d * .34, h)
def counter(m, t, R):
    """2.4 x .65, 1.0 high: boards in front, a thick top, a foot rail"""
    w, d, h = size(t, 2.4, .65, 1.); c = t.get('of', 'panel'); top = t.get('top', 'wood'); m.slab(c, 0, 0, .08, w - .06, d - .08, h - .13, flag=UPGRAIN); m.slab('wooddark', 0, .02, 0, w - .1, d - .14, .08); m.slab(top, 0, 0, h - .05, w + .04, d + .04, .05); m.slab(top, 0, 0, h - .075, w, d, .025, tone=-.12); n = max(2, round(w / .55)); q = (w - .06) / n
    for y in (-1, 1) if t.get('both', True) else (-1,):
        for i in range(n):
            x = -w / 2 + .03 + q * i; e = y * (d / 2 - .04)
            if y < 0: m.box(c, x + .05, e - .012, .17, q - .10, .014, h - .37, flag=UPGRAIN, tone=.06); m.box(c, x + .09, e - .018, .21, q - .18, .014, h - .45, flag=UPGRAIN, tone=-.04)
            else: m.box(c, x + .015, e, .12, q - .03, .014, h - .26, tone=-.03); m.rod('brass', (x + q / 2 - .05, e + .025, h - .22), (x + q / 2 + .05, e + .025, h - .22), .006, 5, flag=THIN)
    if t.get('rail', True): m.rod('brass', (-w / 2 + .1, -d / 2 - .07, .17), (w / 2 - .1, -d / 2 - .07, .17), .017); [m.rod('brass', (x, -d / 2 - .07, .17), (x, -d / 2 + .05, .17), .012) for x in np.linspace(-w / 2 + .2, w / 2 - .2, max(2, int(w)))]
    ledge(m, t['name'], -w / 2 + .05, w / 2 - .05, -d / 2 + .05, d / 2 - .05, h); put(m, R, t.get('with', ()), -w * .46, w * .46, -d * .2, d * .3, h)
    if t.get('case'): W = float(t['case']) if t['case'] is not True else .9; x = t.get('case_at', w / 2 - W / 2 - .06); showcase(m, dict(size=[W, d * .8, .42]), R, x, h)
def showcase(m, t, R, x=0, z=0):
    """.9 x .5, .42 high: a glass case with cakes and bread"""
    w, d, h = size(t, .9, .5, .42)
    with m.here(x, 0, z):
        m.slab('chrome', 0, 0, 0, w, d, .03); m.slab('chrome', 0, 0, h - .02, w, d, .02); [m.slab('chrome', a * (w / 2 - .01), b * (d / 2 - .01), 0, .015, .015, h) for a in (-1, 1) for b in (-1, 1)]; m.slab(m.mat('skyglass', col='b9c8c4'), 0, 0, h * .5, w - .03, d - .06, .008, flag=THIN)
        for zz in (.03, h * .5 + .008):
            q = -w / 2 + .14
            while q < w / 2 - .1: (cake if R.yes(.5) else bread)(m, R, q, 0) if zz < .1 and False else m.ball(m.mat('plain', col=R.pick(('c58b45', 'b8773a', 'd9a7a0', '8a4f3a', 'e2c68e'))), q, R.near(0, .08), zz + .035, (.062, .062, .045), rough=.05, n=9, rnd=R); q += .13
def chair(m, t, R):
    """.42 wide, seat .45 high, back to +y"""
    w, h = .42, .45; c = t.get('of', 'wood'); b = t.get('back', .88); m.slab(m.mat('seat', **({'col': t['seat']} if 'seat' in t else {})) if t.get('seat') else c, 0, -.01, h - .035, w, w, .04)
    for x in (-1, 1): m.rod(c, (x * .17, -.17, h - .03), (x * .185, -.195, 0), .016); m.rod(c, (x * .165, .17, h - .03), (x * .175, .225, 0), .016); m.tube(c, [(x * .17, .18, h - .02), (x * .172, .2, h + .2), (x * .175, .25, b)], .015); m.rod(c, (x * .18, -.185, .16), (x * .172, .205, .16), .010)
    m.box(c, -.19, .232, b - .11, .38, .022, .1); [m.rod(c, (x, .2, h), (x, .243, b - .09), .009, 5) for x in (-.09, 0, .09)]; m.rod(c, (-.18, -.185, .22), (.18, -.185, .22), .010)
def stool(m, t, R):
    """.36 across, .72 high"""
    w, h = size(t, .36, .72); m.lathe(m.mat('seat', **({'col': t['seat']} if 'seat' in t else {})), [(w / 2 - .02, 0), (w / 2, .02), (w / 2, .045), (w / 2 - .03, .06)], 0, 0, h - .06, 16); [m.rod('iron', (np.cos(a) * w * .3, np.sin(a) * w * .3, h - .06), (np.cos(a) * w * .5, np.sin(a) * w * .5, 0), .012) for a in np.arange(4) * np.pi / 2 + .78]; r = w * .43; m.tube('iron', [(r * np.cos(a), r * np.sin(a), .25) for a in np.linspace(0, 2 * np.pi, 15)], .008, 5)
def armchair(m, t, R):
    """.85 x .85, with cushions"""
    w, d, h = size(t, .85, .85, .92); c = m.mat('sofa', **({'col': t['colour']} if 'colour' in t else {})); L = w - .36; m.slab(c, 0, 0, .12, w - .1, d - .08, .22, tone=-.08); cushion(m, c, -L / 2, -d / 2 + .02, .33, L, d - .25, .15); n = max(1, round(L / .7))
    for x in (-1, 1): m.shape(c, [(x * w / 2 - (.19 if x > 0 else 0) + a, b) for a, b in ((0, .1), (.19, .1), (.19, .5), (.165, .57), (.095, .6), (.025, .57), (0, .5))], d - .06, -d / 2 + .02); [m.rod('wooddark', (x * (w / 2 - .09), y * (d / 2 - .1), .12), (x * (w / 2 - .08), y * (d / 2 - .09), 0), .02) for y in (-1, 1)]
    with m.here(0, d / 2 - .2, .3, 0, -11): m.slab(c, 0, .06, 0, w - .16, .15, h - .33, tone=-.04); [cushion(m, c, -L / 2 + i * L / n, -.13, .16, L / n - .01, .14, h - .5, up=True) for i in range(n)]
    if t.get('pillow', R.yes(.6)):
        with m.here(R.near(0, L * .3), 0, .5, R.near(0, 20), -25): cushion(m, m.mat('cloth', col=t.get('pillow') if isinstance(t.get('pillow'), str) else R.pick(('c79a4b', 'a8553f', '5d7f8c', 'd8c9a4'))), -.2, -.05, 0, .4, .12, .36, up=True)
def cushion(m, c, x, y, z, w, d, h, up=False):
    """a box that has been sat on"""
    a, b, q = 5, 4, 3; u, v = np.meshgrid(np.linspace(-1, 1, a + 1), np.linspace(-1, 1, b + 1)); r = lambda g: np.sign(g) * np.abs(g) ** .8; bul = (1 - u ** 4) * (1 - v ** 4); i = (np.arange(b)[:, None] * (a + 1) + np.arange(a)).ravel(); T = np.concatenate([np.stack([i, i + 1, i + a + 2], 1), np.stack([i, i + a + 2, i + a + 1], 1)]); n = (a + 1) * (b + 1); X, Y, s = r(u).ravel(), r(v).ravel(), (.78 + .22 * bul.ravel() ** .5); rim = np.r_[np.arange(a + 1), np.arange(1, b + 1) * (a + 1) + a, b * (a + 1) + np.arange(a)[::-1], np.arange(1, b)[::-1] * (a + 1)]; j = np.roll(rim, -1); S = np.concatenate([np.stack([rim, j, j + n], 1), np.stack([rim, j + n, rim + n], 1)])
    f = (lambda s_: np.stack([x + (X + 1) / 2 * w, y + (Y + 1) / 2 * d, z + h / 2 + s_ * h / 2 * s], 1)) if not up else (lambda s_: np.stack([x + (X + 1) / 2 * w, y + d / 2 - s_ * d / 2 * s, z + (Y + 1) / 2 * h], 1)); m.add(c, np.concatenate([f(-1), f(1)]), np.concatenate([T, T + n, S]), flag=SMOOTH)
def sofa(m, t, R):
    """1.9 x .9"""
    armchair(m, {**t, 'size': t.get('size', [1.9, .9, .85])}, R)
def bed(m, t, R):
    """1.4 x 2.0, head at +y"""
    w, d = size(t, 1.4, 2.); c = t.get('of', 'wooddark'); b = m.mat('blanket', **({'col': t['colour']} if 'colour' in t else {})); m.slab(c, 0, 0, .18, w, d, .16); m.box(c, -w / 2 - .02, d / 2 - .02, 0, w + .04, .06, 1.02, flag=UPGRAIN); m.box(c, -w / 2 - .02, -d / 2 - .04, 0, w + .04, .05, .58); [m.slab(c, x * (w / 2), y * (d / 2), 0, .07, .07, 1.08 if y > 0 else .64, flag=UPGRAIN) for x in (-1, 1) for y in (-1, 1)]; cushion(m, 'linen', -w / 2 + .02, -d / 2 + .02, .32, w - .04, d - .04, .2)
    n = 1 if w < 1.1 else 2; [cushion(m, 'linen', -w / 2 + .06 + i * (w - .1) / n, d / 2 - .52, .49, (w - .14) / n, .4, .15) for i in range(n)]; f = Chance(m.things[m.thing]['name'] + 'folds'); a, q = f(0, 6), f(4, 7)
    m.cloth(b, lambda u, v: ((u - .5) * (w + .16) * (1 - .0 * v), -d / 2 + v * d * .70, .56 - .0 + .02 * np.sin(u * q * 2 + v * 5 + a) - np.clip(np.abs(u - .5) * 2 - .88, 0, 1) * 2.6), 26, 16); m.box('linen', -w / 2 - .03, d * .19, .555, w + .06, .16, .025)
def cupboard(m, t, R):
    """1.0 x .5, 1.9 high, with doors"""
    w, d, h = size(t, 1., .5, 1.9); c = t.get('of', 'wood'); m.slab(c, 0, 0, .08, w, d, h - .12, flag=UPGRAIN); m.slab(c, 0, .01, 0, w - .06, d - .06, .08, tone=-.2); m.slab(c, 0, -.01, h - .05, w + .07, d + .05, .05); n = max(1, round(w / .5)); q = w / n; k = t.get('drawers', 1)
    for i in range(n):
        x = -w / 2 + q * i; z0 = .1 + .17 * k; m.box(c, x + .02, -d / 2 - .012, z0, q - .04, .016, h - z0 - .08, flag=UPGRAIN, tone=.04); m.box(c, x + .08, -d / 2 - .018, z0 + .07, q - .16, .012, h - z0 - .22, flag=UPGRAIN, tone=-.05); s = q - .07 if i % 2 == 0 else .05; m.ball('brass', x + s, -d / 2 - .03, (z0 + h) / 2, .017, n=7)
        for j in range(k): m.box(c, x + .02, -d / 2 - .012, .1 + .17 * j, q - .04, .016, .15, tone=.02); m.ball('brass', x + q / 2, -d / 2 - .03, .175 + .17 * j, .015, n=7)
    ledge(m, t['name'], -w / 2, w / 2, -d / 2, d / 2, h); put(m, R, t.get('with', ('carton', 'basket') if h > 1.5 else ('plant', 'frame', 'pile')), -w * .4, w * .4, -d * .2, d * .3, h)
def sideboard(m, t, R): """1.5 x .45, .85 high"""; cupboard(m, {**t, 'size': t.get('size', [1.5, .45, .85])}, R)
def shelf(m, t, R):
    """1.0 x .3, 2.1 high, full of things. holds: books, jars, bottles, folders, bread, plates, cups, cartons ..."""
    w, d, h = size(t, 1., .3, 2.1); c = t.get('of', 'wood'); n = t.get('boards', max(2, round(h / .38))); holds = t.get('holds'); holds = [holds] if isinstance(holds, str) else holds
    if t.get('back', True): m.box(c, -w / 2, d / 2 - .015, .05, w, .015, h - .05, tone=-.22)
    for x in (-1, 1): m.slab(c, x * (w / 2 - .0125), 0, 0, .025, d, h, flag=UPGRAIN, tone=-.04)
    for i in range(n + 1):
        z = .07 + (h - .095) * i / n; m.slab(c, 0, 0, z, w - .05, d - .01, .025, tone=.03)
        if i < n:
            with m.here(-w / 2 + .035, 0, z + .025): fillshelf(m, R, w - .07, d, (h - .095) / n - .03, holds)
    m.slab(c, 0, -.01, h - .02, w + .03, d + .02, .03); put(m, R, t.get('with', ('carton', 'plant')), -w * .4, w * .4, -.05, .05, h + .01)
def wallshelf(m, t, R):
    """1.2 x .24, one board on brackets, 1.6 up"""
    w, d = size(t, 1.2, .24); n = t.get('boards', 1)
    for i in range(n):
        z = t.get('up', 1.6) + .38 * i; m.box(t.get('of', 'wood'), -w / 2, -d + d / 2, z, w, d, .028); [m.shape('iron', [(x, z), (x + .015, z), (x + .015, z - .16), (x, z - .16)], .02, d / 2 - .02) or m.rod('iron', (x + .007, -d * .3, z), (x + .007, d / 2 - .01, z - .15), .007) for x in (-w * .4, w * .4)]
        with m.here(-w / 2 + .03, 0, z + .028): fillshelf(m, R, w - .06, d, .33, t.get('holds'))
def fridge(m, t, R): """.6 x .62, 1.75 high"""; w, d, h = size(t, .6, .62, 1.75); c = m.mat('enamel', **({'col': t['colour']} if 'colour' in t else {})); m.slab(c, 0, 0, .05, w, d, h - .05); m.slab('bakelite', 0, .03, 0, w - .04, d - .08, .05); m.box(c, -w / 2 + .006, -d / 2 - .03, .08, w - .012, .034, h * .62, tone=.03); m.box(c, -w / 2 + .006, -d / 2 - .03, h * .62 + .1, w - .012, .034, h * .38 - .12, tone=.03); [m.box('chrome', -w / 2 + .05, -d / 2 - .06, z, .022, .03, .24) for z in (h * .38, h * .62 + .14)]; [m.box(m.mat('letter', col=R.pick(('e8dcc0', 'c9d4d0', 'e0b98a', 'd99a8a'))), R(-w * .1, w * .28), -d / 2 - .034, R(.8, 1.35), R(.07, .13), .003, R(.08, .15), flag=THIN) for _ in range(4)]; put(m, R, t.get('with', ('carton', 'basket')), -.2, .2, -.1, .1, h)
def stove(m, t, R):
    """.6 x .6, .9 high"""
    w, d, h = size(t, .6, .6, .9); c = m.mat('enamel', **({'col': t['colour']} if 'colour' in t else {})); m.slab(c, 0, 0, .06, w, d, h - .06); m.slab('bakelite', 0, .02, 0, w - .04, d - .08, .06); m.box('bakelite', -w / 2 + .06, -d / 2 - .012, .28, w - .12, .014, .32); m.rod('chrome', (-w / 2 + .06, -d / 2 - .04, .66), (w / 2 - .06, -d / 2 - .04, .66), .01); [m.rod('bakelite', (x, -d / 2 - .03, .78), (x, -d / 2, .78), .022, 8) for x in np.linspace(-.22, .22, 5)]; m.slab('iron', 0, 0, h, w - .04, d - .06, .012); [m.lathe('iron', [(.08, 0), (.08, .02), (.05, .02)], x, y, h + .01, 10) for x in (-.14, .14) for y in (-.12, .13)]; m.box(c, -w / 2, d / 2 - .03, h, w, .03, .16)
    with m.here(-.14, .13, h + .03): kettle(m, R)
    with m.here(.14, -.10, h + .03): saucepan(m, R)
def sink(m, t, R):
    """1.2 x .6, .9 high: a cupboard with a basin and a tap"""
    w, d, h = size(t, 1.2, .6, .9); kitchen(m, {**t, 'size': [w, d, h], 'with': ()}, R); m.slab('chrome', 0, -.02, h - .002, .52, .4, .008); m.slab(m.mat('chrome', tone=-.2, col='7d8488'), 0, -.02, h + .004, .44, .32, .003); m.tube('chrome', [(0, .2, h), (0, .2, h + .26), (0, .15, h + .31), (0, .06, h + .30), (0, .04, h + .25)], .013); put(m, R, t.get('with', ('plates', 'bottle', 'cup', 'jar')), -w * .46, -.3, -.1, .15, h); put(m, R, ('cup', 'plate'), .3, w * .46, -.1, .15, h)
def kitchen(m, t, R):
    """1.2 x .6, .9 high: kitchen units, doors and drawers"""
    w, d, h = size(t, 1.2, .6, .9); c = m.mat(t.get('of', 'unit'), **({'col': t['colour']} if 'colour' in t else {})); m.slab(c, 0, .01, .1, w, d - .04, h - .14); m.slab('bakelite', 0, .05, 0, w, d - .1, .1); m.slab(t.get('top', 'wood'), 0, 0, h - .04, w + .01, d, .04); n = max(1, round(w / .5)); q = w / n; dr = R.whole(0, n - 1)
    for i in range(n):
        x = -w / 2 + q * i
        for z, g in ([(.12, .22), (.35, .22), (.58, .25)] if i == dr else [(.12, .52), (.65, .18)]): m.box(c, x + .012, -d / 2 + .018, z, q - .024, .016, g * (h / .9) - .01, tone=.04); m.rod('chrome', (x + q / 2 - .06, -d / 2 + .002, z + g - .06), (x + q / 2 + .06, -d / 2 + .002, z + g - .06), .006, 5, flag=THIN)
    ledge(m, t['name'], -w / 2 + .02, w / 2 - .02, -d / 2 + .03, d / 2 - .05, h); put(m, R, t.get('with', ('jars', 'jar', 'bottle', 'bowl')), -w * .45, w * .45, -.02, d * .3, h)
def wallunit(m, t, R): """1.2 x .34, .6 high, 1.45 up"""; w, d, h = size(t, 1.2, .34, .6); u = t.get('up', 1.45); c = m.mat(t.get('of', 'unit'), **({'col': t['colour']} if 'colour' in t else {})); m.slab(c, 0, 0, u, w, d, h, tone=-.04); n = max(1, round(w / .45)); q = w / n; [m.box(c, -w / 2 + q * i + .01, -d / 2 - .014, u + .012, q - .02, .016, h - .024, tone=.04) or m.box('chrome', -w / 2 + q * i + (.05 if i % 2 else q - .06), -d / 2 - .03, u + .05, .012, .02, .1, flag=THIN) for i in range(n)]
def workbench(m, t, R):
    """2.0 x .7, .88 high: a thick top, a vice, a board with boxes below"""
    w, d, h = size(t, 2., .7, .88); c = t.get('of', 'wood'); m.slab(c, 0, 0, h - .08, w, d, .08); [m.slab(c, x * (w / 2 - .08), y * (d / 2 - .07), 0, .09, .09, h - .08, flag=UPGRAIN) for x in (-1, 1) for y in (-1, 1)]; m.slab(c, 0, .02, .2, w - .1, d - .12, .03); m.box(c, -w / 2 + .1, -d / 2 + .03, h - .22, w - .2, .03, .14, tone=-.05)
    x = -w * .32; m.box('iron', x - .09, -d / 2 - .02, h - .12, .18, .05, .16); m.box('iron', x - .09, -d / 2 - .15, h - .12, .18, .05, .16); m.rod('chrome', (x, -d / 2 - .22, h - .06), (x, -d / 2, h - .06), .016, 8); m.rod('chrome', (x - .11, -d / 2 - .22, h - .06), (x + .11, -d / 2 - .22, h - .06), .008, 5)
    m.here(0, 0, .23).__enter__(); [carton(m, R, -w * .3 + w * .3 * i, .03, R(.26, .34)) for i in range(3) if R.yes(.8)]; m.__exit__(); ledge(m, t['name'], -w / 2, w / 2, -d / 2, d / 2, h); put(m, R, t.get('with', ('jar', 'papers', 'pens', 'carton')), -w * .12, w * .45, -d * .25, d * .3, h)
def barrel(m, t, R): """.6 across, .85 high"""; r, h = size(t, .6, .85); r /= 2; m.lathe('slat', [(r * .82, 0), (r * .97, h * .25), (r, h * .5), (r * .97, h * .75), (r * .82, h), (r * .76, h), (r * .76, h - .04), (0, h - .04)], n=18, flag=UPGRAIN); [m.lathe('iron', [(r * q + .004, h * a), (r * q + .012, h * a + .01), (r * q + .004, h * a + .045)], n=18) for q, a in ((.9, .1), (.985, .3), (.985, .66), (.9, .85))]
def ladder(m, t, R): """2.4 long, leans back"""; h, = size(t, 2.4); [m.rod('woodpale', (x * 1.1, -.45, 0), (x, 0, h), .024, 6) for x in (-.2, .2)]; [m.rod('woodpale', (-.21, -.45 * (1 - q), h * q), (.21, -.45 * (1 - q), h * q), .014, 5) for q in np.arange(.1, .98, .3 / h)]
def planks(m, t, R): """boards that lean on something, 1.0 across, 2.2 high"""; w, h = size(t, 1., 2.2); n = max(3, int(w / .16)); [m.quad(c, [(x, y, 0), (x + b, y, 0), (x + b + s, y + .34, q), (x + s, y + .34, q)], tone=R.near(0, .1), flag=UPGRAIN) for i in range(n) for x, y, b, q, s, c in ((-w / 2 + i * w / n + R.near(0, .03), -.34 - .012 * (i % 3), R(.12, .2), h * R(.72, 1.), R.near(0, .06), R.pick(('wood', 'woodpale', 'slat'))),)]
def trainseat(m, t, R):
    """for two: 1.05 x .6, back 1.2 high"""
    w, d, h = size(t, 1.05, .6, 1.2); c = m.mat('seat', **({'col': t['colour']} if 'colour' in t else {})); m.slab('panel', 0, .02, 0, w - .1, d - .16, .3); m.box('wooddark', -w / 2, d / 2 - .08, .25, w, .07, h - .25, flag=UPGRAIN)
    for i in (0, 1): x = -w / 2 + .03 + i * (w - .06) / 2; cushion(m, c, x + .01, -d / 2, .3, (w - .06) / 2 - .02, d - .1, .16); m.box(c, x + .015, d / 2 - .16, .46, (w - .06) / 2 - .03, .09, h - .60); m.box('linen', x + .06, d / 2 - .172, h - .36, (w - .06) / 2 - .12, .015, .2)
    [m.box('wooddark', x, -d / 2 + .06, .6, .045, d - .12, .04) for x in (-w / 2 - .02, w / 2 - .025)]; [m.box('iron', x + .01, -d / 2 + .1, .1, .025, .03, .5) for x in (-w / 2 - .02, w / 2 - .025)]
def bench(m, t, R):
    """1.6 x .5: wooden slats on iron"""
    w, d = size(t, 1.6, .5); c = t.get('of', 'slat'); [m.box(c, -w / 2, -d / 2 + i * d / 4 + .01, .44, w, d / 4 - .022, .035) for i in range(4)]
    if t.get('back', True): [m.box(c, -w / 2, d / 2 + .015 + .02 * i, .58 + .14 * i, w, .03, .1) for i in range(3)]
    for x in (-w / 2 + .15, w / 2 - .15) if w < 2 else (-w / 2 + .15, 0, w / 2 - .15): m.tube('iron', [(x, -d / 2 + .02, 0), (x, -d / 2 + .05, .4), (x, d / 2 - .02, .42), (x, d / 2 + .04, .7), (x, d / 2 + .09, .98 if t.get('back', True) else .7)][:5 if t.get('back', True) else 3], .018); m.rod('iron', (x, d / 2 - .03, .42), (x, d / 2 + .05, 0), .018)
    ledge(m, t['name'], -w / 2, w / 2, -d / 2, d / 2, .475)
def plant(m, t, R): """1.3 high, in a pot on the floor"""; h, = size(t, 1.3); pot(m, R, h=h, r=min(.19, h * .16), kind=t.get('like'))
def floorlamp(m, t, R): """1.6 high"""; h, = size(t, 1.6); m.lathe('iron', [(.15, 0), (.14, .02), (.02, .035)]); m.rod('brass', (0, 0, .03), (0, 0, h - .1), .012); m.lathe(m.mat('lampshade', **({'col': t['colour']} if 'colour' in t else {})), [(.21, 0), (.14, .26)], 0, 0, h - .28, 16); m.lathe('glow', [(.19, .003), (0, .01)], 0, 0, h - .28, 12, flag=NOLINE); m.lamp(0, 0, h - .2, reach=1.35, down=0, power=.9)
def lamp(m, t, R):
    """hangs from the ceiling, 1.9 over the floor; like: shade, globe, tube"""
    top = t.get('ceiling', 2.8); z = t.get('up', 2.0); k = t.get('like', 'shade')
    if k == 'tube': [m.rod('iron', (x, 0, top), (x, 0, z + .05), .004, 4) for x in (-.5, .5)]; m.slab('enamel', 0, 0, z, 1.3, .14, .06); m.slab(m.mat('glow', col='eef4ea'), 0, 0, z - .03, 1.22, .05, .03, flag=NOLINE); m.lamp(0, 0, z - .06, 'dfeee6', 2.6, 1., .85); return
    m.rod('bakelite', (0, 0, top), (0, 0, z + .2), .005, 4, flag=THIN); m.lathe('brass', [(.05, 0), (.05, .02)], 0, 0, top - .02, 10)
    if k == 'globe': m.ball('glow', 0, 0, z + .05, .13, n=14); m.drum('brass', 0, 0, z + .17, .04, .05, 8); m.lamp(0, 0, z + .05, reach=2., power=.9); return
    m.lathe(m.mat('lampshade', **({'col': t['colour']} if 'colour' in t else {})), [(.2, 0), (.17, .07), (.06, .17), (.03, .2)], 0, 0, z, 16); m.lathe('glow', [(.05, .0), (.05, .06), (0, .08)], 0, 0, z + .0, 10, flag=NOLINE); m.lamp(0, 0, z + .03, reach=1.7, down=.86, power=1.)
def rug(m, t, R):
    """2.0 x 1.3"""
    w, d = size(t, 2., 1.3); k = m.mat('rug', c=w / 2, d=d / 2, **{a: t[b] for a, b in (('col', 'colour'), ('col2', 'second')) if b in t}); m.slab(k, 0, 0, .001, w, d, .008); n = int(d / .05); [m.box('linen', s * w / 2 - (.05 if s < 0 else 0), -d / 2 + d * (i + .3) / n, .002, .05, .018, .003, flag=THIN | NOLINE) for i in range(n) for s in (-1, 1)]
def bin(m, t, R): """.28 across, .35 high"""; r, h = size(t, .28, .35); r /= 2; m.lathe('tin', [(r * .8, 0), (r, h)], n=12); m.lathe('hollow', [(r * .95, h - .02), (0, h - .03)], n=12, flag=NOLINE); [m.ball('letter', R.near(0, .06), R.near(0, .06), h, .045, rough=.4, n=7, rnd=R) for _ in range(3)]
def boxes(m, t, R): """a pile of cartons, 1 across"""; w, = size(t, 1.); z = [0, 0]; [carton(m, R, -w / 4 + w / 2 * (i % 2) + R.near(0, .03), R.near(0, .05), w * R(.4, .5)) if i < 2 else None for i in range(2)]; m.here(R.near(0, .1), 0, w * .33, R.near(0, 25)); m.__enter__(); carton(m, R, 0, 0, w * .36); m.__exit__()
def coatstand(m, t, R):
    """1.75 high, with coats"""
    h = 1.75; m.rod('wooddark', (0, 0, 0), (0, 0, h), .02); [m.tube('wooddark', [(0, 0, .3), (np.cos(a) * .16, np.sin(a) * .16, .12), (np.cos(a) * .27, np.sin(a) * .27, 0)], .014) for a in np.arange(4) * 1.57]; [m.tube('wooddark', [(0, 0, h - .2), (np.cos(a) * .1, np.sin(a) * .1, h - .16), (np.cos(a) * .14, np.sin(a) * .14, h - .05)], .01) for a in np.arange(5) * 1.256]
    for i, a in enumerate(np.arange(3) * 1.256 + .3): hang(m, R, np.cos(a) * .13, np.sin(a) * .13, h - .12, R(.7, 1.05), R.pick(('4d5a68', '7d5a45', '8a3f3c', '5f6650')), a * 57.3 + 90)
def hang(m, R, x, y, z, L, col, deg=0):
    """a coat on its hook"""
    q = R(0, 6)
    with m.here(x, y, z, deg): m.cloth(m.mat('cloth', col=col, vary=.03), lambda u, v: (np.cos(u * 2 * np.pi) * (.05 + .13 * v ** .6 + .015 * np.sin(u * 25 + q) * v), np.sin(u * 2 * np.pi) * (.04 + .05 * v ** .5 + .012 * np.sin(u * 31 + q) * v), -v * L), 24, 6)
def parcel(m, t, R): carton(m, R, 0, 0, size(t, .4)[0])
def box(m, t, R): """any box: size, of"""; w, d, h = size(t, .5, .5, .5); m.slab(t.get('of', 'wood'), 0, 0, 0, w, d, h); ledge(m, t['name'], -w / 2, w / 2, -d / 2, d / 2, h); put(m, R, t.get('with', ()), -w * .4, w * .4, -d * .3, d * .3, h)
def piano(m, t, R): """1.45 x .6, 1.2 high"""; c = 'wooddark'; m.slab(c, 0, .1, .1, 1.45, .4, 1.08); m.slab(c, 0, .08, 1.18, 1.5, .46, .03); m.box(c, -.725, -.3, .62, 1.45, .22, .06); m.box('china', -.66, -.29, .68, 1.32, .15, .015, flag=NOLINE); [m.box('bakelite', -.65 + .0255 * i, -.22, .695, .014, .09, .01, flag=THIN | NOLINE) for i in range(51) if i % 7 not in (2, 6)]; [m.slab(c, x, -.24, 0, .06, .06, .62) for x in (-.68, .68)]; m.box(c, -.7, -.12, .82, 1.4, .02, .3, tone=.06); m.box('letter', -.2, -.16, .72, .4, .02, .28); ledge(m, t['name'], -.7, .7, -.1, .3, 1.21); put(m, R, t.get('with', ('frame', 'candle', 'flowers', 'frame')), -.6, .6, 0, .2, 1.21)


# ---------------------------------------------------------------- on a wall. The mesh stands on the wall's foot, y = 0 is its face, the room lies at -y
def door(m, t, R):
    """.9 x 2.05; open: degrees; glass: true. The wall already has the hole."""
    w, h = size(t, .9, 2.05); c = m.mat(t.get('of', 'doorpaint'), **({'col': t['colour']} if 'colour' in t else {})); f = t.get('frame', 'trim'); th = t['thick']
    for x in (-w / 2 - .09, w / 2): m.box(f, x, -.025, 0, .09, .03, h + .09, flag=UPGRAIN)
    m.box(f, -w / 2 - .12, -.032, h, w + .24, .04, .12); m.box('wooddark', -w / 2, 0, 0, w, th, .015)
    with m.here(-w / 2, .05, 0, t.get('open', 0)):
        z = .02; q = [(z + .10, .62), (z + .80, h - .98)] if not t.get('glass') else [(z + .10, .62)]
        m.box(c, .005, 0, .01, w - .01, .04, h - .015, flag=UPGRAIN)
        for a, g in q:
            for x in ((.11, w / 2 - .16), (w / 2 + .05, w / 2 - .16)): m.box(c, x[0], -.008, a, x[1], .012, g, tone=.07, flag=UPGRAIN); m.box(c, x[0] + .035, -.013, a + .035, x[1] - .07, .012, g - .07, tone=-.05, flag=UPGRAIN); m.box(c, x[0], .038, a, x[1], .010, g, tone=-.05, flag=UPGRAIN)
        if t.get('glass'): m.box(f, .10, -.012, .86, w - .2, .064, h - 1.02); m.box('skyglass', .14, -.016, .90, w - .28, .072, h - 1.10, flag=NOSUN)
        m.rod('brass', (w - .07, -.01, 1.03), (w - .07, -.06, 1.03), .010); m.rod('brass', (w - .07, -.055, 1.03), (w - .18, -.055, 1.03), .010); m.box('brass', w - .095, -.006, .92, .05, .05, .2, flag=THIN)
        if t.get('sign'): m.box('letter', w / 2 - .09, -.02, 1.45, .18, .01, .12)
    if t.get('open'): m.quad(m.mat('hollow'), [(-w, 1.6, -.02), (w, 1.6, -.02), (w, 1.6, h + .5), (-w, 1.6, h + .5)], flag=NOLINE) if t.get('beyond', 'dark') == 'dark' else None
def window(m, t, R):
    """1.2 x 1.4, sill .9 up; blind: 0..1, curtain: true or colour (it blows about only with "open": true), panes: across, down"""
    w, h = size(t, 1.2, 1.4); u = t.get('up', .9); f = t.get('frame', 'trim'); th = t['thick']; nx, nz = t.get('panes', [2, 2])
    for x in (-w / 2 - .08, w / 2): m.box(f, x, -.022, u - .02, .08, .026, h + .10, flag=UPGRAIN)
    m.box(f, -w / 2 - .11, -.03, u + h, w + .22, .036, .1); m.box(f, -w / 2 - .12, -.12, u - .045, w + .24, .12 + th * .6, .045); m.box(f, -w / 2 - .08, -.022, u - .14, w + .16, .024, .095, tone=-.06); y = th * .55
    for x, g in ((-w / 2, .05), (w / 2 - .05, .05)): m.box(f, x, y, u, g, .05, h, flag=UPGRAIN)
    for z in (u, u + h - .05): m.box(f, -w / 2, y, z, w, .05, .05)
    for i in range(1, nx): m.box(f, -w / 2 + w * i / nx - .016, y + .008, u, .032, .034, h, flag=UPGRAIN)
    for i in range(1, nz): m.box(f, -w / 2, y + .008, u + h * i / nz - .014, w, .034, .028 if nz > 2 else .04)
    ledge(m, t['name'], -w / 2, w / 2, -.11, th * .5, u)
    if t.get('blind'):
        n = int(h * float(t['blind']) / .055); m.box('whitewood', -w / 2 + .01, .01, u + h - .05, w - .02, .05, .05); a = np.radians(t.get('slats', 32)); c, s = .024 * np.cos(a), .024 * np.sin(a); k = m.new()
        for i in range(n): z = u + h - .07 - i * .055; m.quad(m.mat('blind'), [(-w / 2 + .012, .035 - c, z - s), (w / 2 - .012, .035 - c, z - s), (w / 2 - .012, .035 + c, z + s), (-w / 2 + .012, .035 + c, z + s)], key='slat%d' % i, flag=THIN)
        [m.rod('linen', (x, .034, u + h - .05), (x, .034, u + h - .07 - n * .055), .003, 4, flag=THIN) for x in (-w * .32, w * .32)]
    if t.get('curtain'):
        k = m.mat('curtain', **({'col': t['curtain']} if isinstance(t['curtain'], str) else {})); top = u + h + .16; lo = u - .12 if u > .5 and not t.get('long') else .06; m.rod('brass', (-w / 2 - .3, -.09, top), (w / 2 + .3, -.09, top), .013); [m.ball('brass', x, -.09, top, .028, n=8) for x in (-w / 2 - .31, w / 2 + .31)]
        with m.lives('curtain', top=top - .01, long=top - lo, wide=w, inside=True) if t.get('open') else contextlib.nullcontext():
         for s in (-1, 1): q = R(0, 6); g = R(.26, .36); m.cloth(k, lambda u_, v: (s * (w / 2 + .24 - (u_ * g * (1 - .22 * np.sin(np.pi * np.clip(v, 0, 1)) ** 2))), -.09 - .062 * v + .035 * np.sin(u_ * 28 + q + .5 * np.sin(v * 3)) * (.6 + .1 * v), top - .01 - v * (top - lo)), 30, 10)
    put(m, R, t.get('with', ()), -w * .42, w * .42, -.06, .02, u)
def blackboard(m, t, R): """1.0 x .7, 1.3 up: chalk lines, no words"""; w, h = size(t, 1., .7); u = t.get('up', 1.3); m.box('wood', -w / 2, -.03, u, w, .03, h); m.plate(m.mat('slateboard'), -w / 2 + .04, u + .04, w / 2 - .04, u + h - .04, -.033); [m.tube('chalk', [(x + g * q, -.036, z + R.near(0, .008)) for q in np.linspace(0, 1, 5)], .004, 4, flag=NOLINE) for z in np.arange(u + .12, u + h - .1, .09) for x, g in ((-w / 2 + .1, w * R(.2, .42)),)]; w > 1.8 and m.tube('chalk', [(w / 2 - a, -.036, u + b) for a, b in ((.75, .2), (.2, .2), (.2, .55), (.75, .2))], .004, 4, flag=NOLINE)
def picture(m, t, R):
    """.5 x .4, middle at 1.55"""
    w, h = size(t, .5, .4); z = t.get('up', 1.55) - h / 2; f = t.get('of', R.pick(('wooddark', 'brass', 'wood'))); m.box(f, -w / 2, -.028, z, w, .028, h); m.plate('paper', -w / 2 + .025, z + .025, w / 2 - .025, z + h - .025, -.030, flag=THIN); b = .06 if min(w, h) > .3 else .035
    with m.here(0, 0, z + h / 2): m.plate(m.mat('picture', col=t.get('colour', R.pick(('c9b48f', '9fb8b4', 'd0a080', 'b9c29a'))), col2=t.get('second', R.pick(('6f8a8c', '8a6a5a', '5f7257', '4f5f78'))), c=w / 2 - b, d=h / 2 - b), -w / 2 + b, -h / 2 + b, w / 2 - b, h / 2 - b, -.032, flag=THIN)
def pictures(m, t, R):
    """a group of pictures, 1.4 wide"""
    w, = size(t, 1.4); x = -w / 2
    while x < w / 2 - .15: a, b = R(.2, .42), R(.2, .46); m.here(x + a / 2, 0, 0); m.__enter__(); picture(m, dict(size=[a, b], up=1.55 + R.near(0, .12)), R); m.__exit__(); x += a + R(.06, .12)
def clock(m, t, R):
    """.32 across, middle 2.1 up; time: [10, 9]"""
    r, = size(t, .32); r /= 2; z = t.get('up', 2.1); a = np.arange(24) * np.pi / 12; ring = lambda q, y: [(q * np.cos(b), y, z + q * np.sin(b)) for b in a]; m.tube(t.get('of', 'wooddark'), ring(r, -.02) + [ring(r, -.02)[0]], .016, 6); m.poly('china', ring(r - .005, -.022), flag=THIN); m.poly('hollow', ring(r, -.004), flag=NOLINE); m.spot('tick', 0, -.034, z, twelve=m.world((0, -.034, z + r)), three=m.world((r, -.034, z))); H, M = t.get('time', [R.whole(1, 12), R.whole(0, 59)])
    for b, q in [(k * np.pi / 6, .1) for k in range(12)]: m.rod('bakelite', (np.sin(b) * r * .8, -.026, z + np.cos(b) * r * .8), (np.sin(b) * r * .9, -.026, z + np.cos(b) * r * .9), .004, 4, flag=THIN)
    for b, q, g in (((H % 12 + M / 60) * np.pi / 6, .5, .008), (M * np.pi / 30, .74, .006)): m.rod('bakelite', (0, -.03, z), (np.sin(b) * r * q, -.03, z + np.cos(b) * r * q), g, 4)
def radiator(m, t, R): """1.0 wide, .6 high"""; w, h = size(t, 1., .6); n = int(w / .065); [m.shape('radiator', [(-w / 2 + i * .065 + a, b) for a, b in ((.006, .12), (.052, .12), (.056, .16), (.056, h - .03), (.045, h), (.013, h), (.002, h - .03), (.002, .16))], .12, -.16) for i in range(n)]; m.rod('radiator', (-w / 2, -.1, .16), (-w / 2 - .12, -.1, .16), .014); m.rod('radiator', (-w / 2 - .12, -.1, .16), (-w / 2 - .12, -.1, 0), .014); m.rod('bakelite', (-w / 2 - .06, -.1, .16), (-w / 2 - .06, -.17, .16), .025, 8)
def hooks(m, t, R):
    """1.0 wide board with hooks, coats and a hat, 1.65 up"""
    w, = size(t, 1.); z = t.get('up', 1.65); m.box('wooddark', -w / 2, -.022, z, w, .022, .10); n = max(2, int(w / .2))
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n; m.tube('brass', [(x, -.02, z + .05), (x, -.07, z + .04), (x, -.08, z + .08)], .007, 5)
        if R.yes(.55): hang(m, R, x, -.10, z + .06, R(.55, .95), R.pick(('4d5a68', '7d5a45', '8a3f3c', '5f6650', 'a89468')))
def pipes(m, t, R): """two pipes from floor to ceiling"""; h = t.get('ceiling', 2.8); [m.rod('pipe', (x, -.06, 0), (x, -.06, h), .022, 8) for x in (0, .11)]; [m.drum('pipe', x, -.06, z, .03, .04, 8) for x in (0, .11) for z in (.4, h * .6)]; m.rod('brass', (0, -.06, 1.1), (0, -.13, 1.1), .015); m.tube('brass', [(.045 * np.cos(a), -.13, 1.1 + .045 * np.sin(a)) for a in np.linspace(0, 6.28, 9)], .007, 5)
def noticeboard(m, t, R):
    """1.0 x .7, 1.2 up: sheets of paper, no words"""
    w, h = size(t, 1., .7); u = t.get('up', 1.2); m.box('wood', -w / 2, -.025, u, w, .025, h); m.plate(m.mat('cork'), -w / 2 + .03, u + .03, w / 2 - .03, u + h - .03, -.027)
    for i in range(int(w * h * 14)): a, b = R(.09, .17), R(.1, .22); x, z = R(-w / 2 + .05, w / 2 - .05 - a), R(u + .05, u + h - .05 - b); s = R.near(0, .03); m.quad(m.mat('letter', col=R.pick(('e8dcc0', 'd8dcd0', 'e6c98f', 'c9d4d8', 'dfae98')), c=a / 2), [(x, -.03 - .001 * i, z), (x + a, -.03 - .001 * i, z + s), (x + a - s, -.03 - .001 * i, z + b + s), (x - s, -.03 - .001 * i, z + b)]); m.ball(m.mat('plain', col=R.pick(('a8483c', '3f5f7a', 'c89a45'))), x + a / 2, -.032 - .001 * i, z + b - .015, .008, n=6, flag=THIN)
def toolboard(m, t, R):
    """1.4 x .8, 1.15 up: tools in their places"""
    w, h = size(t, 1.4, .8); u = t.get('up', 1.15); m.box('woodpale', -w / 2, -.025, u, w, .025, h); x = -w / 2 + .1; y = -.035
    while x < w / 2 - .12:
        k = R.pick(('saw', 'mallet', 'turner', 'spanner', 'pliers', 'square')); z = u + h - .1 - R(0, .05); L = min(R(.26, .42), h - .2); g = m.mat('plain', col=R.pick(('a8483c', '3f5f7a', 'c89a45', '6b4432')))
        if k == 'saw': m.shape('tin', [(x, z - .16), (x + .05, z - .16 - L * .9), (x + .09, z - .16 - L * .9), (x + .13, z - .16)], .006, y); m.shape(g, [(x, z - .16), (x + .13, z - .16), (x + .12, z), (x + .02, z)], .02, y - .008); x += .22
        elif k == 'mallet': m.rod(g, (x + .06, y, z - L), (x + .06, y, z), .012, 6); m.box('iron', x, y - .02, z - .05, .13, .04, .055); x += .21
        elif k == 'turner': m.rod('chrome', (x + .02, y, z - L), (x + .02, y, z - .1), .006, 5); m.rod(g, (x + .02, y, z - .1), (x + .02, y, z), .016, 7); x += .11
        elif k == 'spanner': m.box('chrome', x + .02, y, z - L, .03, .008, L); [m.shape('chrome', [(x + .035 + .035 * np.cos(a), q + .035 * np.sin(a)) for a in np.arange(8) * .785], .01, y - .002) for q in (z, z - L)]; x += .14
        elif k == 'pliers': [m.tube(g, [(x + .04 + s * .035, y, z - .22), (x + .04 + s * .03, y, z - .1), (x + .04, y, z - .06)], .011, 6) for s in (-1, 1)]; m.shape('iron', [(x + .015, z - .06), (x + .065, z - .06), (x + .045, z + .02), (x + .035, z + .02)], .015, y - .006); x += .15
        else: m.box('chrome', x, y, z - .3, .03, .006, .3); m.box(g, x, y - .006, z - .03, .2, .016, .035); x += .28
def rack(m, t, R):
    """a luggage rack with cases, 1.6 wide, 1.75 up"""
    w, = size(t, 1.6); u = t.get('up', 1.75); [m.rod('brass', (-w / 2, -.08 * i, u - .012 * i), (w / 2, -.08 * i, u - .012 * i), .009, 5) for i in range(1, 5)]; [m.tube('brass', [(x, 0, u - .16), (x, -.2, u - .06), (x, -.36, u - .04), (x, -.36, u + .05)], .012, 5) for x in (-w / 2 + .05, 0, w / 2 - .05)]; x = -w / 2 + .05
    while x < w / 2 - .3:
        b = R(.32, .52)
        if x + b < w / 2 and R.yes(.7): q = R(.2, .3); m.box(m.mat('leather', col=R.pick(('6d3f34', '8a6a48', '4f5a52', '5a4a5e'))), x, -.33, u + .005, b, .28, q); [m.box('brass', x + b * k - .012, -.336, u + .005, .024, .29, q + .004, flag=THIN) for k in (.22, .78)]; m.tube('leather', [(x + b * .4, -.34, u + q * .7), (x + b * .42, -.37, u + q * .55), (x + b * .58, -.37, u + q * .55), (x + b * .6, -.34, u + q * .7)], .009, 5)
        x += b + R(.05, .2)
def hatch(m, t, R): """a window in the wall to the next room, 1.1 x .8, 1.0 up"""; w, h = size(t, 1.1, .8); u = t.get('up', 1.0); f = t.get('frame', 'wood'); m.box(f, -w / 2 - .07, -.03, u - .03, .07, .1, h + .1); m.box(f, w / 2, -.03, u - .03, .07, .1, h + .1); m.box(f, -w / 2 - .07, -.03, u + h, w + .14, .1, .07); m.box(f, -w / 2 - .12, -.18, u - .05, w + .24, .3, .05); m.quad('hollow', [(-w / 2 - .3, 1.2, u - .4), (w / 2 + .3, 1.2, u - .4), (w / 2 + .3, 1.2, u + h + .4), (-w / 2 - .3, 1.2, u + h + .4)]); ledge(m, t['name'], -w / 2, w / 2, -.17, .1, u)
def fireplace(m, t, R): """1.4 wide, 1.15 high"""; w, h = 1.4, 1.15; m.box('stone', -w / 2, -.22, 0, .3, .22, h - .08); m.box('stone', w / 2 - .3, -.22, 0, .3, .22, h - .08); m.box('stone', -w / 2, -.22, h - .32, w, .22, .24); m.box('trim', -w / 2 - .08, -.3, h - .08, w + .16, .3, .06); m.plate('hollow', -w / 2 + .3, 0, w / 2 - .3, h - .32, -.02); m.box('stone', -w / 2 - .05, -.55, 0, w + .1, .34, .05); [m.rod('bark', (-.22 + .1 * i, -.14, .1 + .06 * (i % 2)), (.2 - .03 * i, -.1, .12 + .05 * i), .04, 7) for i in range(4)]; [m.ball(m.mat('glow', col='ff9a4a'), R.near(0, .2), -.12, .09, .05, rough=.4, n=6, rnd=R, flag=NOLINE) for _ in range(6)]; m.lamp(0, -.3, .25, 'ff9a55', 1.1, 0, .9); m.spot('fire', 0, -.12, .1, size=.26); ledge(m, t['name'], -w / 2, w / 2, -.28, 0, h - .02); put(m, R, t.get('with', ('candle', 'frame', 'clock', 'frame', 'candle')), -w * .42, w * .42, -.2, -.08, h - .02)
ON_WALL = {'door', 'window', 'blackboard', 'picture', 'pictures', 'clock', 'radiator', 'hooks', 'pipes', 'noticeboard', 'hatch', 'fireplace', 'toolboard', 'rack'}
AT_WALL = {'wallshelf', 'wallunit'}                                   # furniture that hangs
ROOM = 'table desk counter showcase chair stool armchair sofa bed cupboard sideboard shelf wallshelf fridge stove sink kitchen wallunit bench plant floorlamp lamp rug bin boxes coatstand parcel box piano workbench barrel ladder planks trainseat'.split()
