"""Streets, squares, parks and what one sees through a window: house fronts, shops, trees, street furniture, far town. Used by places.py."""
import numpy as np
import places_things as T
from places_mesh import ACROSS, GLAZED, NOLINE, NOSUN, SHELL, SMOOTH, THIN, UPGRAIN, Chance
size, ledge, put = T.size, T.ledge, T.put
FRONTS = dict(brick=('brick', 'plainstone'), brown=('brick2', 'plainstone'), yellow=('brick3', 'plainstone'), plaster=('render', 'plainstone'), stone=('ashlar', 'stone'), boards=('siding', 'trim'))
SHOPS = ('bread', 'book', 'key', 'cup', 'fish', 'flower', 'shoe', 'clock')


# ---------------------------------------------------------------- windows, no two alike
def curtainside(m, c, x0, x1, z0, z1, y, q): m.cloth(c, lambda u, v: (x0 + (x1 - x0) * u * (1 - .25 * v * (1 - v) * 2), y + .02 * np.sin(u * 17 + q), z1 - (z1 - z0) * v), 10, 4, flag=GLAZED)
def pane(m, R, w, h, trim, detail=1, bars=None, lit=None):
    """a window in its hole: x from 0 to w, z from 0 to h, the front of the wall is y = 0"""
    y = .15; k = R.pick(('plain', 'curtains', 'curtains', 'blind', 'half', 'one', 'dark', 'net')); key = f'{k}{R(0, 9):.4f}'; m.plate('skyglass', 0, 0, w, h, y, key=key, flag=NOSUN if R.yes(.3) else 0)
    if detail > .4:
        c = m.mat('curtain', col=R.pick(('b5694a', 'd8c9a4', '6f8a8c', '8a5a62', 'c9a45e', 'e2dac8')))
        if k in ('curtains', 'one'): g = R(.2, .38) * w; curtainside(m, c, .04, g, .04, h - .03, y - .012, R(0, 6)); k == 'curtains' and curtainside(m, c, w - g * R(.7, 1.1), w - .04, .04, h - .03, y - .012, R(0, 6))
        if k in ('blind', 'half'): f = R(.25, .85) if k == 'blind' else R(.45, .6); z0, z1 = (h * (1 - f), h - .03) if k == 'blind' else (.04, h * f); m.plate(m.mat('blind', col=R.pick(('d9cfb4', 'c9b48f', 'cfd4c8'))), .04, z0, w - .04, z1, y - .012, flag=GLAZED)
        if k == 'net': m.plate(m.mat('linen'), .04, .04, w - .04, h * R(.5, .95), y - .010, flag=GLAZED, tone=-.12)
        if R.yes(.22): x = R(.15, w - .15); m.ball(m.mat('leaf'), x, y - .03, .22, (.12, .02, .15), rough=.3, n=8, rnd=R, flag=GLAZED); m.box('pot', x - .06, y - .05, .03, .12, .03, .1, flag=GLAZED)
    f = .05
    for x in (0, w - f): m.box(trim, x, y - .06, 0, f, .06, h, flag=UPGRAIN)
    for z in (0, h - f): m.box(trim, 0, y - .06, z, w, .06, f)
    nx, nz = bars or R.pick(((1, 2), (1, 2), (2, 2), (2, 1), (2, 3)))
    if detail > .25: [m.box(trim, w * i / nx - .016, y - .035, 0, .032, .035, h, flag=UPGRAIN) for i in range(1, nx)]; [m.box(trim, 0, y - .045, h * i / nz - .018, w, .045, .036) for i in range(1, nz)]


def lintel(m, R, kind, stone, x, w, z):
    if kind == 'flat': m.box(stone, x - .12, -.035, z, w + .24, .06, .2)
    elif kind == 'key': m.box(stone, x - .10, -.03, z, w + .2, .05, .17); m.shape(stone, [(x + w / 2 - .07, z - .02), (x + w / 2 + .07, z - .02), (x + w / 2 + .11, z + .27), (x + w / 2 - .11, z + .27)], .08, -.065)
    elif kind == 'hood': m.box(stone, x - .10, -.03, z, w + .2, .05, .12); m.run(stone, [(0, z + .12), (-.13, z + .16), (-.15, z + .21), (0, z + .24)], x - .16, x + w + .16)
    elif kind == 'arch':
        n = 7; a = np.linspace(np.pi * .83, np.pi * .17, n + 1); r = w / 2 / np.cos(np.pi * .17); cz = z - r * np.sin(np.pi * .17); q = lambda t, rr: (x + w / 2 + rr * np.cos(t), cz + rr * np.sin(t))
        [m.shape(stone, [q(a[i], r), q(a[i + 1], r), q(a[i + 1], r + .2), q(a[i], r + .2)], .05, -.035) for i in range(n)]; m.shape(stone, [q(t, r) for t in a], .03, .0, flag=NOLINE)


def cornice(m, stone, w, z, big=1.):
    m.run(stone, [(0, z), (-.08 * big, z + .02), (-.10 * big, z + .16 * big), (-.26 * big, z + .24 * big), (-.32 * big, z + .34 * big), (-.32 * big, z + .42 * big), (0, z + .45 * big)], -.05, w + .05); n = max(3, int(w / (.42 * big))); [m.box(stone, w * (i + .5) / n - .05, -.20 * big, z + .05 * big, .10, .2 * big, .17 * big) for i in range(n)]


# ---------------------------------------------------------------- a house: x from 0 to w, front at y = 0, looks to -y
def house(m, t, R, detail=1.):
    """house: brick, brown, yellow, plaster, stone, boards. wide 7, floors 3, shop: bread ..., roof: flat or tiles, colour"""
    of = t.get('house'); of = of if of in FRONTS else R.pick(('brick', 'brown', 'plaster', 'yellow', 'brick', 'plaster')); wall, stone = FRONTS[of]; w = float(t.get('wide', 7)); n = int(t.get('floors', R.whole(2, 4))); shop = t.get('shop'); roof = t.get('roof', 'flat' if R.yes(.6) else 'tiles'); dp = float(t.get('deep', 9))
    if 'colour' in t: wall = m.mat(wall, col=t['colour'])
    elif of == 'plaster': wall = m.mat('render', col=R.pick(('d2b993', 'c9a58a', 'b9bfae', 'd8c7a6', 'b99a8a', 'a9b3b5')))
    elif of == 'boards': wall = m.mat('siding', col=R.pick(('b9c1ae', '9fb0b4', 'd0c4a4', 'b98f7a')))
    trim = m.mat('trim', col=R.pick(('e0d8c4', '5d6b60', '6b4432', 'd8d4c8', '4a5a68'))); g = 3.7 if shop else R(3.0, 3.4); fl = [g] + [R(2.85, 3.15)] * (n - 1); cols = max(1, int(round(w / R(1.95, 2.5)))); ww = min(R(.95, 1.2), w / cols - .55); hh = R(1.5, 1.8); style_ = t.get('lintel', R.pick(('flat', 'key', 'hood', 'arch')) if of != 'boards' else 'flat'); xs = [w * (i + .5) / cols - ww / 2 for i in range(cols)]; holes, spots = [], []; z = 0
    bars = R.pick(((1, 2), (2, 2), (2, 3), (1, 2)))
    dc = t.get('door', R.whole(0, cols - 1) if cols > 1 else 0)
    for f in range(n):
        for i, x in enumerate(xs):
            if f == 0 and shop: continue
            if f == 0 and i in t.get('blind', ()): continue        # a plain piece of wall, calm behind a head
            if f == 0 and i == dc: holes.append((x + ww / 2 - .5, x + ww / 2 + .5, .32, 2.5)); spots.append(('door', x + ww / 2 - .5, .32, 1., 2.18)); continue
            h = hh if f < n - 1 or n < 3 else hh * .85; u = z + (.95 if f else 1.15); holes.append((x, x + ww, u, u + h)); spots.append(('win', x, u, ww, h))
        z += fl[f]
    top = z + (.35 if roof == 'flat' else 0); hs = list(holes)
    if shop: hs.append((.12, w - .12, 0., 3.05))
    m.wall(wall, 0, w, top, .3, hs, back=False, outer=stone if of in ('stone', 'plaster') else wall); m.box(wall, 0, .3, 0, .02, dp, top); m.box(wall, w - .02, .3, 0, .02, dp, top); m.box(wall, 0, dp + .28, 0, w, .02, top); m.box('hollow', .02, .32, 0, w - .04, .02, top - .02, flag=NOLINE) if not shop else m.box('hollow', .02, 1.7, 0, w - .04, .02, top - .02, flag=NOLINE)
    if not shop: m.box(stone, -.01, -.05, 0, w + .02, .06, .5, tone=-.05)
    for k, x, u, a, h in spots:
        if k == 'door': frontdoor(m, R, t, x, u, a, h, stone, trim); continue
        with m.here(x, 0, u): pane(m, R, a, h, trim, detail, bars)
        m.box(stone, x - .10, -.10, u - .09, a + .2, .26, .09); lintel(m, R, style_, stone, x, a, u + h)
        if detail > .5:
            if R.yes(.13) and u > 3: T_box(m, R, x + .06, u + .0, a - .12)
            elif R.yes(.14): flowerbox(m, R, x, u, a)
    if n > 1 and of != 'boards': m.run(stone, [(0, g - .32), (-.07, g - .30), (-.09, g - .20), (0, g - .16)], 0, w)
    if of in ('stone', 'plaster') and R.yes(.7) and t.get('corners', True): [m.box(stone, x, -.045, zz, .34 + .12 * (i % 2), .05, .36, flag=0) for x in (0,) for i, zz in enumerate(np.arange(.5 if not shop else g, top - .5, .40))]; [m.box(stone, w - .34 - .12 * (i % 2), -.045, zz, .34 + .12 * (i % 2), .05, .36) for i, zz in enumerate(np.arange(.5 if not shop else g, top - .5, .40))]
    if roof == 'flat':
        cornice(m, stone, w, top - .55, R(.8, 1.15)); m.box('tar', 0, .3, top - .3, w, dp, .02); m.box(stone, -.03, -.06, top, w + .06, .42, .08)
        if R.yes(.5): chimney(m, R, wall, R(1, w - 1), R(2, 5), top - .3)
        if R.yes(.3) and n > 2: tank(m, R, R(1.8, w - 1.8), 4.5, top - .3)
    else:
        rh = R(2.0, 3.); k = R.pick(('roof', 'roof', 'slates')); ov = .35
        with m.here(-.15, -ov, top - .12, 0, np.degrees(np.arctan2(rh, dp / 2 + ov))): m.box(k, 0, 0, 0, w + .3, np.hypot(rh, dp / 2 + ov), .09)
        m.quad(k, [(w + .15, dp + ov, top - .1), (-.15, dp + ov, top - .1), (-.15, dp / 2, top + rh), (w + .15, dp / 2, top + rh)]); [m.add(wall, [(x, 0, top), (x, dp + .3, top), (x, dp / 2, top + rh - .05)], [[0, 1, 2]]) for x in (0.01, w - .01)]; m.tube('iron', [(-.1, -ov - .05, top - .1), (w + .1, -ov - .05, top - .1)], .07, 7); chimney(m, R, wall, w * R(.15, .85), dp / 2, top + rh - .9)
        if w > 5 and R.yes(.6): dormer(m, R, w / 2, top, rh, dp, ov, k, trim, stone, detail)
    x = R.pick((.14, w - .14)); m.rod('iron', (x, -.09, .1), (x, -.09, top - .2), .05, 7); [m.drum('iron', x, -.09, zz, .065, .06, 7) for zz in np.arange(1.2, top - .4, 2.3)]
    if n > 2 and of in ('brick', 'brown') and detail > .5 and t.get('escape', R.yes(.35)): escape(m, R, xs[-1] - .4, ww + .8, g, fl, n, hh)
    if shop: shopfront(m, t, R, w, shop, stone, detail)
    if detail > .5:
        if R.yes(.5): xx = xs[0] - .25; m.rod('wire', (xx, -.02, g + .2), (xx, -.02, top - .7), .010, 4)
        if R.yes(.4) and not shop: xx = w * R(.35, .65); m.box('machine', xx, -.09, 1.2, .3, .1, .42)
    return top


def T_box(m, R, x, z, w): m.box('enamel', x, -.38, z, w, .4, .42); [m.box(m.mat('enamel', tone=0), x + .05, -.385, z + .06 + .05 * i, w - .1, .01, .018, flag=THIN) for i in range(6)]; m.rod('iron', (x + .05, 0, z - .3), (x + .05, -.35, z), .012); m.rod('iron', (x + w - .05, 0, z - .3), (x + w - .05, -.35, z), .012)
def flowerbox(m, R, x, z, w):
    m.box('pot', x + .02, -.28, z + .0, w - .04, .18, .17)
    with m.lives('bush', fork=z + .15, top=z + .42, r=w * .5):
     for i in range(int(w * 22)): q = (x + .06 + R(0, w - .12), -.19 + R.near(0, .09), z + .20 + R(0, .16)); m.ball(m.mat('leaf'), *q, .055, rough=.35, n=6, rnd=R) if i % 2 else m.ball(m.mat('plain', col=R.pick(('d9665a', 'e0a24c', 'e8d8c4', 'c25a72'))), *q, .035, rough=.2, n=6, rnd=R)
def chimney(m, R, wall, x, y, z): m.slab(wall, x, y, z, .7, .5, 1.5); m.slab('plainstone', x, y, z + 1.45, .82, .62, .1); [m.lathe('pot', [(.11, 0), (.09, .35), (.12, .4)], x + a, y, z + 1.55, 8) for a in (-.17, .17)]; m.spot('smoke', x - .17, y, z + 1.97, size=.12)
def tank(m, R, x, y, z): [m.rod('iron', (x + a, y + b, z), (x + a * .8, y + b * .8, z + 2.2), .05) for a in (-.9, .9) for b in (-.9, .9)]; m.lathe('wicker', [(1.15, 0), (1.12, 2.)], x, y, z + 2.2, 14); m.lathe('tar', [(1.25, 0), (0, .9)], x, y, z + 4.2, 14)
def dormer(m, R, x, top, rh, dp, ov, k, trim, stone, detail):
    y = 1.3; z = top + (y + ov) * rh / (dp / 2 + ov) - .3; m.box('render', x - .75, y, z, 1.5, 2., 1.5); m.shape('render', [(x - .75, z + 1.5), (x + .75, z + 1.5), (x, z + 2.1)], 2., y); m.quad(k, [(x - .9, y - .15, z + 1.4), (x, y - .15, z + 2.2), (x, y + 2.3, z + 2.2), (x - .9, y + 2.3, z + 1.4)]); m.quad(k, [(x, y - .15, z + 2.2), (x + .9, y - .15, z + 1.4), (x + .9, y + 2.3, z + 1.4), (x, y + 2.3, z + 2.2)])
    with m.here(x - .45, y - .17, z + .35): pane(m, R, .9, 1.05, trim, detail)
def frontdoor(m, R, t, x, z, w, h, stone, trim):
    c = m.mat('doorpaint', col=t.get('door_colour', R.pick(('6d8478', '8a4038', '3f5a72', 'b58a3f', '5a4a3c')))); [m.box(stone, x - .25 - .12 * i, -.32 * (i + 1), 0, w + .5 + .24 * i, .34, z - .15 * i if z - .15 * i > 0 else .05) for i in (0, 1)]; m.box('hollow', x, .20, z, w, .02, h); hb = h - .42; m.box(c, x + .06, .12, z, w - .12, .05, hb, flag=UPGRAIN)
    for a, b in ((.12, .62), (.9, hb - 1.05)):
        for s in (.14, w / 2 + .03): m.box(c, x + s, .108, z + a, w / 2 - .17, .02, b, tone=.07, flag=UPGRAIN)
    m.box(trim, x, .08, z, .06, .1, h); m.box(trim, x + w - .06, .08, z, .06, .1, h); m.box(trim, x, .08, z + hb, w, .1, .06); m.plate('skyglass', x + .06, z + hb + .06, x + w - .06, z + h, .13); m.ball('brass', x + w - .16, .09, z + 1.02, .035, n=8); m.box('brass', x + w / 2 - .12, .10, z + 1.12, .24, .015, .05, flag=THIN); [m.box(stone, a, -.06, z - .32, .22, .08, h + .4) for a in (x - .26, x + w + .04)]; m.run(stone, [(0, z + h + .06), (-.12, z + h + .10), (-.3, z + h + .16), (-.32, z + h + .24), (0, z + h + .3)], x - .34, x + w + .34)
    m.lathe('glow', [(.05, 0), (.075, .05), (.065, .17), (.02, .2)], x - .42, -.14, z + h - .55, 8); m.tube('iron', [(x - .42, 0, z + h - .25), (x - .42, -.14, z + h - .24), (x - .42, -.14, z + h - .33)], .014); m.lamp(x - .42, -.2, z + h - .5, reach=1.2, power=.9, shadow=False)


def escape(m, R, x, w, g, fl, n, hh):
    """iron stairs on the front"""
    z = g
    for f in range(1, n):
        zz = z + .7; c = 'iron'; m.box(c, x, -1.05, zz, w, 1.05, .04, flag=THIN); [m.box(c, x, -1.05 + .1 * i, zz + .041, w, .03, .01, flag=THIN) for i in range(0, 11, 2)]
        for h in (.45, .9): m.tube(c, [(x, 0, zz + h), (x, -1.05, zz + h), (x + w, -1.05, zz + h), (x + w, 0, zz + h)], .014, 4)
        [m.rod(c, (q, -1.05, zz), (q, -1.05, zz + .9), .009, 4, flag=THIN) for q in np.arange(x, x + w + .01, .16)]; [m.rod(c, (q, 0, zz - .7), (q, -1.0, zz), .02, 5) for q in (x + .05, x + w - .05)]
        if f < n - 1:
            L = fl[f]; a, b = np.array([x + .25, -.75, zz]), np.array([x + w - .25, -.75, zz + L]); [m.rod(c, a + (0, d, 0), b + (0, d, 0), .02, 5) for d in (0, .45)]; [m.box(c, *(a + (b - a) * i / 11), .2, .45, .02, flag=THIN) for i in range(1, 11)]; m.rod(c, a + (0, 0, .85), b + (0, 0, .85), .013, 4)
        z += fl[f]


def icon(m, what, x, z, s, y):
    """a sign without words"""
    c = m.mat('sign', col='ecdcb4'); f = dict(flag=THIN); o = lambda pts: m.shape(c, [(x + a * s, z + b * s) for a, b in pts], .012, y, **f); ring = lambda r, a=0, b=0, n=14: [(a + r * np.cos(q), b + r * np.sin(q)) for q in np.arange(n) * 2 * np.pi / n]
    if what == 'bread': m.shape(c, [(x + s * .8 * np.cos(q), z + s * .42 * np.sin(q)) for q in np.arange(14) * 2 * np.pi / 14], .012, y, **f); [m.shape('bark', [(x + (a - .05) * s, z - .2 * s), (x + (a + .02) * s, z - .2 * s), (x + (a + .16) * s, z + .22 * s), (x + (a + .09) * s, z + .22 * s)], .006, y - .006, **f) for a in (-.45, -.1, .25)]
    elif what == 'book': o([(-.8, -.45), (0, -.6), (0, .45), (-.8, .6)]); o([(.06, -.6), (.8, -.45), (.8, .6), (.06, .45)])
    elif what == 'key': m.tube(c, [(x - .45 * s + .26 * s * np.cos(q), y, z + .26 * s * np.sin(q)) for q in np.linspace(0, 6.28, 13)], .07 * s, 5); o([(-.2, -.07), (.8, -.07), (.8, .07), (-.2, .07)]); o([(.5, -.35), (.62, -.35), (.62, 0), (.5, 0)]); o([(.7, -.28), (.8, -.28), (.8, 0), (.7, 0)])
    elif what == 'cup': o([(-.45, .35), (-.35, -.4), (.25, -.4), (.35, .35)]); m.tube(c, [(x + .32 * s, y, z + .2 * s), (x + .62 * s, y, z + .15 * s), (x + .55 * s, y, z - .15 * s), (x + .28 * s, y, z - .2 * s)], .05 * s, 5)
    elif what == 'fish': m.shape(c, [(x + s * (.62 * np.cos(q) - .1), z + s * .32 * np.sin(q)) for q in np.arange(14) * 2 * np.pi / 14], .012, y, **f); o([(.42, 0), (.85, .32), (.75, 0), (.85, -.32)])
    elif what == 'flower': [o(ring(.24, .42 * np.cos(q), .42 * np.sin(q), 9)) for q in np.arange(6) * np.pi / 3]; m.shape('bark', [(x + a * s, z + b * s) for a, b in ring(.2)], .006, y - .006, **f)
    elif what == 'bus': m.shape('bark', [(x + a * s, z + b * s) for a, b in ((-.9, -.42), (.9, -.42), (.9, .3), (.78, .46), (-.78, .46), (-.9, .3))], .008, y, **f); [m.shape(c, [(x + a * s, z - .02 * s), (x + (a + .4) * s, z - .02 * s), (x + (a + .4) * s, z + .28 * s), (x + a * s, z + .28 * s)], .006, y - .008, **f) for a in (-.74, -.2, .34)]; [m.shape('bark', [(x + a * s, z + b * s) for a, b in ring(.2, q, -.46, 12)], .008, y - .006, **f) for q in (-.5, .5)]
    elif what == 'shoe': o([(-.75, -.35), (.8, -.35), (.8, -.05), (.3, .1), (-.1, .45), (-.6, .45)])
    else: o(ring(.6)); m.shape('bark', [(x - .04 * s, z), (x + .04 * s, z), (x + .04 * s, z + .45 * s), (x - .04 * s, z + .45 * s)], .006, y - .006, **f); m.shape('bark', [(x, z - .04 * s), (x + .35 * s, z - .04 * s), (x + .35 * s, z + .04 * s), (x, z + .04 * s)], .006, y - .006, **f)


def shopfront(m, t, R, w, what, stone, detail):
    """the ground floor of a shop, 3.05 high in its hole"""
    c = m.mat('shopwood', col=t.get('shop_colour', R.pick(('3f6258', '7a3a34', '3f5468', '8a6a3a', '5a4460', '2f4a4a')))); what = what if isinstance(what, str) else R.pick(SHOPS); dw = 1.0; right = R.yes(.5); a0, a1 = (.3, w - .35 - dw) if right else (.35 + dw, w - .3); xd = a1 + .02 if right else a0 - .04 - dw; yb = 1.5
    for x in (.06, w - .3): m.box(c, x, -.06, 0, .24, .2, 3.05, flag=UPGRAIN); m.box(c, x + .04, -.08, .5, .16, .03, 2.2, tone=.06, flag=UPGRAIN); m.box(c, x - .03, -.09, 0, .30, .24, .35)
    m.box(c, a0, 0, 0, a1 - a0, .18, .55); n = max(1, int((a1 - a0) / .8)); [m.box(c, a0 + (a1 - a0) * i / n + .05, -.015, .1, (a1 - a0) / n - .1, .02, .36, tone=.06) for i in range(n)]; m.box(c, a0 - .02, -.04, .55, a1 - a0 + .04, .26, .06)
    for i in range(n + 1): m.box(c, a0 + (a1 - a0) * i / n - .025, .02, .6, .05, .06, 2.4, flag=UPGRAIN)
    m.box(c, a0, .02, 2.45, a1 - a0, .06, .05); m.box(c, .05, -.10, 3.05, w - .1, .16, .62); m.run(c, [(-.1, 3.62), (-.24, 3.68), (-.26, 3.76), (0, 3.8)], .02, w - .02, tone=.05); m.box(m.mat('shopwood', col=t.get('sign_colour', '2f3a44')), .35, -.115, 3.14, w - .7, .02, .42)
    icon(m, what, w / 2, 3.35, .2, -.135); [m.box(m.mat('sign', col='c9a45e'), w / 2 + s * (.45 + (w / 2 - .95) / 2) - (w / 2 - .95) / 2, -.13, 3.34, w / 2 - .95, .01, .025, flag=THIN) for s in (-1, 1)] if w > 3 else None
    warm = m.mat('render', col=R.pick(('c9a070', 'b98f6a', 'a8a088'))); m.box(warm, .1, yb, 0, w - .2, .02, 3.05, flag=GLAZED | NOLINE); m.box('boards', .1, .1, 0, w - .2, yb - .1, .02, flag=NOLINE); m.box(warm, .1, .2, 3.0, w - .2, yb - .2, .02, tone=-.15, flag=NOLINE); m.box('wood', a0, .16, .6, a1 - a0, .5, .05, flag=GLAZED); m.lamp((a0 + a1) / 2, .65, 2.75, 'ffcf8a', 3.4, 0, 1.1, shadow=detail > .5); m.lathe('glow', [(.12, 0), (.03, .14)], (a0 + a1) / 2, .65, 2.6, 8)
    if detail > .4:
        hold = dict(bread=('bread', 'basket', 'jars'), book=('books', 'books', 'pile', 'frame'), cup=('cups', 'jars', 'bottles'), flower=('pot', 'pot', 'basket'), key=('jars', 'carton'), fish=('basket', 'carton'), shoe=('carton', 'carton', 'frame'), clock=('frame', 'bowl', 'jars')).get(what, ('jars', 'books'))
        with m.here(a0 + .08, .38, .65): T.fillshelf(m, R, a1 - a0 - .16, .3, .62, hold)
        for z in (1.35, 1.95):
            m.box('wood', a0 + .1, yb - .32, z, a1 - a0 - .2, .3, .03)
            with m.here(a0 + .14, yb - .16, z + .03): T.fillshelf(m, R, a1 - a0 - .3, .26, .5, hold)
        if R.yes(.35): m.box(m.mat('blind'), a0 + .05, .1, 2.45 - R(.1, .5), (a1 - a0) - .1, .01, .55, flag=GLAZED)
    # the door stands back a little
    m.box(c, xd, .45, 0, .08, .06, 2.45, flag=UPGRAIN); m.box(c, xd + dw - .08, .45, 0, .08, .06, 2.45, flag=UPGRAIN); m.box(c, xd, .45, .05, dw, .06, .5); m.box(c, xd, .45, 2.35, dw, .06, .12); m.box(c, xd, .40, 1.0, dw, .03, .05); m.plate('skyglass', xd + .08, .55, xd + dw - .08, 2.35, .48); m.box(c, a1 if right else a0 - .06, .02, 0, .05, .48, 3.0); m.box('plainstone', xd - .02, -.12, 0, dw + .04, .6, .06); m.box('blind' if R.yes(.5) else 'letter', xd + dw / 2 - .12, .46, 1.5, .24, .01, .16, flag=THIN)
    if t.get('awning', R.yes(.65)):
        d = 1.35; k = m.mat('awning', col=t['awning'] if isinstance(t.get('awning'), str) else R.pick(('b8493c', '4f7a6a', 'c98f3c', '4d6684')), a=.26); zt, zb = 3.05, 2.42
        with m.here(.12, -.1, zt, 0, np.degrees(np.arctan2(zb - zt, -d)) - 180): L = np.hypot(d, zt - zb)
        th = np.arctan2(zt - zb, d); R_ = np.array([[1, 0, 0], [0, -np.cos(th), 0], [0, -np.sin(th), 1]]); L = np.hypot(d, zt - zb)
        with m.here(.12, -.1, zt):
          m.add(k, [(0, 0, 0), (w - .24, 0, 0), (w - .24, -d, zb - zt), (0, -d, zb - zt)], [[0, 1, 2], [0, 2, 3]])
          with m.lives('edge', top=zb - zt, long=.22, wide=w): m.cloth(k, lambda u, v: (u * (w - .24), np.full_like(u, -d - .005) + .01 * np.sin(u * 40), (zb - zt) - v * (.17 + .05 * np.abs(np.sin(u * (w - .24) / .26 * np.pi)))), int(w / .065), 3)
          [m.add(k, [(x, 0, 0), (x, -d, zb - zt), (x, 0, zb - zt + .05)], [[0, 1, 2]], tone=-.05) for x in (0, w - .24)]; [m.rod('iron', (x, .02, zb - zt - .05), (x, -d, zb - zt), .013) for x in (.05, w - .3)]
    if R.yes(.75): x = w - .2 if not right else .2; m.rod('iron', (x, 0, 4.05), (x, -.95, 4.05), .018); m.rod('iron', (x, 0, 4.35), (x, -.6, 4.05), .010); blade(m, R, what, x)
def blade(m, R, what, x):
    """a round sign that sticks out from the wall, seen from both ends of the street"""
    c = m.mat('sign', col=R.pick(('9c4438', '3f5a72', '4f6a4a', '8a6a3a')))
    for s in (1, -1):
        with m.here(x, -.55, 3.72, 90 * s): m.shape(c, [(.33 * np.cos(q), .33 * np.sin(q)) for q in np.arange(20) * np.pi / 10], .02, -.022); m.tube(m.mat('sign', col='e0c890'), [(.31 * np.cos(q), -.024, .31 * np.sin(q)) for q in np.linspace(0, 2 * np.pi, 21)], .014, 4); icon(m, what, 0, 0, .23, -.04)


# ---------------------------------------------------------------- what grows
def tree(m, t, R):
    """5.5 high; like: round, tall, bare, fir; colour of the leaves"""
    h, = size(t, 5.5); k = t.get('like', 'round'); g = m.mat('leaf', **({'col': t['colour']} if 'colour' in t else {'col': R.pick(('6f8a4a', '7d8f4c', '5f8052', '86904f'))})); lean = R.near(0, .25); fork = h * R(.30, .38)
    if t.get('grate', False): m.slab('iron', 0, 0, .002, 1.1, 1.1, .015)
    if k == 'fir':
        m.rod('bark', (0, 0, 0), (0, 0, h * .3), .12, 8)
        with m.lives('tree', fork=h * .14, top=h, r=h * .22): fir(m, g, R, h)
        return
    m.tube('bark', [(0, 0, -.05), (lean * .15, 0, fork * .5), (lean * .4, .03, fork)], [h * .034, h * .025, h * .022], 9)
    with m.lives('tree', fork=fork, top=h, r=h * .3): crown(m, t, R, h, k, g, lean, fork)
def fir(m, g, R, h):
        for i in range(9): z = h * (.14 + .09 * i); r = h * .22 * (1 - i / 9.6); n = 13; a = np.arange(n * 2) * np.pi / n + R(0, 6); q = np.where(np.arange(n * 2) % 2, r * .72, r * np.array([R(.85, 1.15) for _ in range(n * 2)])); m.add(g, np.vstack([np.c_[q * np.cos(a), q * np.sin(a), z - .10 * r + np.array([R.near(0, .05) for _ in a])], [[0, 0, z + h * .17]]]), [[j, (j + 1) % (n * 2), n * 2] for j in range(n * 2)], tone=-.12 + .03 * i)
def crown(m, t, R, h, k, g, lean, fork):
    tips = []
    for i in range(R.whole(6, 8)): a = i * 1.05 + R.near(0, .3); L = h * R(.2, .36) * (1 if k != 'tall' else .62); p = np.array([lean * .4, .03, fork - .1]); q = p + (np.cos(a) * L * .45, np.sin(a) * L * .45, L * .6); e = q + (np.cos(a) * L * .4, np.sin(a) * L * .4, L * R(.35, .6)); m.tube('bark', [p, q, e], [h * .014, h * .009, h * .004], 6); tips.append((q, e))
    if k == 'bare':
        for q, e in tips:
            for _ in range(7): s = q + (e - q) * R(.0, 1); d = e - q; d = d / np.linalg.norm(d) + np.array([R.near(0, .7), R.near(0, .7), R(.1, .6)]); f = s + d * h * R(.06, .15); m.tube('bark', [s, (s + f) / 2 + (0, 0, .04), f], [h * .004, h * .003, h * .0012], 4, flag=THIN); [m.tube('bark', [f, f + (R.near(0, .3), R.near(0, .3), R(.05, .3))], [h * .0018, h * .0008], 3, flag=THIN) for _ in range(3)]
        return
    rx = h * (.30 if k == 'round' else .18); cz = h * .69; rz = h * .27 if k == 'round' else h * .33; mid = np.array([lean * .5, 0, cz - rz * .25]); n = 26; near = t.get('leaves', 230); lf = t.get('leaf', .25)
    for i in range(n):                                               # bunches on an egg, with gaps where the sky looks through
        a = i * 2.4 + R.near(0, .45); b = np.arccos(1 - 1.75 * (i + .5) / n); f = R(.62, 1.05); c = np.array([lean * .5 + np.cos(a) * np.sin(b) * rx * f, np.sin(a) * np.sin(b) * rx * f, cz + np.cos(b) * rz * f]); r = h * R(.075, .125); clump(m, g, R, c, r, tone=R.near(0, .035), leaves=near, crown=mid, leaf=lf)
    clump(m, g, R, (lean * .5, 0, cz), h * .15, tone=-.06, leaves=0, crown=mid)
def clump(m, g, R, c, r, tone=0., leaves=90, part=None, crown=None, leaf=.21):
    """one bunch: a dark core, and leaves that make its edge. crown: the middle of the whole tree, from which the light side is reckoned"""
    p = part or m.new(); c = np.array(c, float); o0 = c if crown is None else np.array(crown) * .5 + c * .5
    with m.here(*o0):
        m.ball(g, *(c - o0), r * (.80 if leaves else 1), rough=.10, n=9, squash=.8, rnd=R, tone=tone - .17, part=p)
        if not leaves: return
        q = R.r.normal(0, 1, (leaves, 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); o = q * r * (1, 1, .8) * R.r.uniform(.80, 1.12, (leaves, 1)) + c - o0; s = R.r.normal(0, 1, (leaves, 3)) + (0, 0, -.5); u = s - q * (s * q).sum(1, keepdims=True) * .55; u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(q, u); w /= np.linalg.norm(w, axis=1, keepdims=True) + 1e-9; L = R.r.uniform(.55, 1.1, (leaves, 1)) * leaf * min(1, r / .45) * .5
        V = np.stack([o - u * L, o + w * L * .46 - u * L * .1, o + u * L, o - w * L * .46 - u * L * .1], 1).reshape(-1, 3); i = np.arange(leaves) * 4; m.add(g, V, np.stack([i, i + 1, i + 2, i, i + 2, i + 3], 1).reshape(-1, 3), tone=tone, part=p, key='leaves', flag=1 | 4)
def bush(m, t, R):
    """1.2 across"""
    w, = size(t, 1.2)
    with m.lives('bush', fork=0, top=w * .8, r=w * .5): [clump(m, m.mat('hedge', **({'col': t['colour']} if 'colour' in t else {})), R, (R.near(0, w * .3), R.near(0, w * .25), w * R(.2, .42)), w * R(.2, .3), leaves=110, crown=(0, 0, 0), leaf=.12) for _ in range(6)]
def hedge(m, t, R):
    """[x, y] is its middle; 4 long, .7 deep, 1.2 high"""
    L, d, h = size(t, 4., .7, 1.2); g = m.mat('hedge'); p = m.new(); m.slab(g, 0, 0, 0, L, d * .8, h * .92, part=p); n = int(L * h * 26); q = R.r.uniform(-.5, .5, (n * 2, 3)); side = R.r.integers(0, 3, n * 2); o = np.where((side == 0)[:, None], np.stack([q[:, 0] * L, np.full(n * 2, -d * .42), (q[:, 1] + .5) * h], 1), np.where((side == 1)[:, None], np.stack([q[:, 0] * L, q[:, 1] * d * .9, np.full(n * 2, h * .94)], 1), np.stack([q[:, 0] * L, np.full(n * 2, d * .42), (q[:, 1] + .5) * h], 1))); u = R.r.normal(0, 1, (n * 2, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(u, R.r.normal(0, 1, (n * 2, 3))); w /= np.linalg.norm(w, axis=1, keepdims=True); l = R.r.uniform(.05, .11, (n * 2, 1)); i = np.arange(n * 2) * 4; m.add(g, np.stack([o - u * l, o + w * l * .55, o + u * l, o - w * l * .55], 1).reshape(-1, 3), np.concatenate([np.stack([i, i + 1, i + 2], 1), np.stack([i, i + 2, i + 3], 1)]), part=p, tone=.05)
def tufts(m, R, col, box, n, h=.16, avoid=None):
    """blades of grass, near the people"""
    x = R.r.uniform(box[0], box[2], n); y = R.r.uniform(box[1], box[3], n); k = np.ones(n, bool) if avoid is None else ~avoid(x, y); x, y = x[k], y[k]; n = len(x); V, F = [], []; a = R.r.uniform(0, 6.28, (n, 4)); l = R.r.uniform(.5, 1.1, (n, 4)) * h
    for j in range(4): d = np.stack([np.cos(a[:, j]), np.sin(a[:, j])], 1); b = np.stack([x, y], 1) + d * .02; s = np.stack([-d[:, 1], d[:, 0]], 1) * .009; z = np.zeros(n); V.append(np.stack([np.c_[b - s, z], np.c_[b + s, z], np.c_[b + d * l[:, j:j + 1] * .45, l[:, j]]], 1).reshape(-1, 3))
    V = np.concatenate(V); m.add(col, V, np.arange(len(V)).reshape(-1, 3), flag=NOLINE, part=m.new())
def leaves(m, R, box, n, col=None):
    """fallen leaves"""
    x = R.r.uniform(box[0], box[2], n); y = R.r.uniform(box[1], box[3], n); a = R.r.uniform(0, 6.28, n); l = R.r.uniform(.03, .06, n)[:, None]; d = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1); s = np.stack([-np.sin(a), np.cos(a), np.zeros(n)], 1); o = np.stack([x, y, np.full(n, box[4] if len(box) > 4 else .006)], 1); t = R.r.uniform(0, .5, (n, 1)) * (0, 0, 1); i = np.arange(n) * 4
    for j, c in enumerate(col or ('c07a35', 'a8553a', 'c9a045')): k = np.arange(n) % 3 == j; V = np.stack([o - d * l, o + s * l * .5 + t * l, o + d * l, o - s * l * .5], 1)[k].reshape(-1, 3); q = np.arange(k.sum()) * 4; m.add(m.mat('fallen', col=c), V, np.concatenate([np.stack([q, q + 1, q + 2], 1), np.stack([q, q + 2, q + 3], 1)]), flag=THIN)


# ---------------------------------------------------------------- street furniture. Front to -y
def lamppost(m, t, R):
    """3.8 high; like: old or bow"""
    h, = size(t, 3.8); c = 'lamppost'; m.lathe(c, [(.17, 0), (.17, .1), (.12, .16), (.13, .45), (.09, .55), (.06, .7), (.045, h - .5), (.08, h - .46), (.03, h - .4)], n=10)
    if t.get('like') == 'bow': m.tube(c, [(0, 0, h - .5), (0, -.1, h + .2), (0, -.6, h + .45), (0, -1.1, h + .3)], .035, 7); m.lathe(c, [(.3, 0), (.12, .16), (.04, .22)], 0, -1.1, h + .08, 12); m.lathe('glow', [(.2, .0), (0, -.09)], 0, -1.1, h + .08, 10); m.lamp(0, -1.1, h, reach=3.8, down=.95, power=1.)
    else: m.lathe('glow', [(.09, 0), (.15, .36), (.14, .37)], 0, 0, h - .4, 6); [m.rod(c, (np.cos(a) * .10, np.sin(a) * .10, h - .4), (np.cos(a) * .16, np.sin(a) * .16, h - .02), .010, 4) for a in np.arange(6) * np.pi / 3 + .52]; m.lathe(c, [(.21, 0), (.10, .13), (.05, .16), (.02, .27)], 0, 0, h - .03, 6); m.lamp(0, 0, h - .2, reach=3.5, power=1.)
def wheel(m, x, y, s):
    with m.here(x, y, .31, R=[[1, 0, 0], [0, 0, 1], [0, -1, 0]] if s > 0 else [[1, 0, 0], [0, 0, -1], [0, 1, 0]]): m.lathe('hollow', [(.38, -.01), (.38, .004)], n=16, flag=NOLINE); m.lathe('tyre', [(.31, 0), (.31, .03), (.20, .035)], n=16); m.lathe('chrome', [(.19, .034), (.05, .05)], n=12)


def van(m, t, R):
    """4.9 long, 2.2 high, nose to -x; seen from far away only"""
    c = m.mat('enamel', col=t.get('colour', R.pick(('b9b2a2', '9a5a48', '6c8a94', 'a8935c'))), vary=0.); L, w = 4.9, 1.8; x0 = -L / 2; m.shape(c, [(x0 + a, b) for a, b in ((0, .35), (.04, .95), (.85, 1.15), (1.42, 2.03), (1.7, 2.18), (L - .05, 2.18), (L, .35))], w, -w / 2)
    for s in (-1, 1): m.add('skyglass', [(x0 + a, s * (w / 2 + .008), b) for a, b in ((1.12, 1.2), (2.05, 1.2), (2.05, 1.95), (1.58, 1.95))], [[0, 1, 2], [0, 2, 3]]); [wheel(m, x0 + a, s * (w / 2 - .02), s) for a in (.85, 3.95)]
    m.add('skyglass', [(x0 + .88, -w / 2 + .12, 1.19), (x0 + .88, w / 2 - .12, 1.19), (x0 + 1.41, w / 2 - .16, 2.0), (x0 + 1.41, -w / 2 + .16, 2.0)], [[0, 1, 2], [0, 2, 3]]); m.slab('hollow', 0, 0, .02, L - .3, w - .2, .3, flag=NOLINE)


def passers(m, side, x):
    """A car and a van that cross the street far away, now and then. They lie deep under the ground, until places_life.py paints them where they drive."""
    for way, f in ((1, car), (-1, van)):
        R = m.begin(f'{side} {f.__name__} that passes', 'passer', casts=False)
        with m.here(x + 1.6 * way, 0, -60., -90 * way), m.lives('pass', way=way, up=59.87): f(m, {}, R)


def car(m, t, R):
    """4.1 long, 1.65 wide, nose to -x; colour"""
    c = m.mat('enamel', col=t.get('colour', R.pick(('8a4a42', '5f7a86', 'c2a86a', '6f7f68', 'cfc6b4', '4a5468'))), vary=0.); L, w = 4.1, 1.62; x0 = -L / 2
    body = [(0, .32), (.05, .62), (.25, .80), (1.15, .90), (3.15, .92), (3.95, .86), (4.08, .60), (4.08, .32)]
    for y0, y1, tone in ((-w / 2, w, 0),): m.shape(c, [(x0 + a, b) for a, b in body], w, -w / 2)
    m.shape(c, [(x0 + a, b) for a, b in ((1.62, 1.40), (1.85, 1.46), (2.75, 1.46), (3.0, 1.40))], w - .28, -w / 2 + .14); glass = 'skyglass'
    m.add(glass, [(x0 + 1.12, -w / 2 + .10, .90), (x0 + 1.12, w / 2 - .10, .90), (x0 + 1.63, w / 2 - .2, 1.41), (x0 + 1.63, -w / 2 + .2, 1.41)], [[0, 1, 2], [0, 2, 3]]); m.add(glass, [(x0 + 3.45, -w / 2 + .10, .90), (x0 + 3.45, w / 2 - .10, .90), (x0 + 2.98, w / 2 - .2, 1.41), (x0 + 2.98, -w / 2 + .2, 1.41)], [[0, 1, 2], [0, 2, 3]])
    for s in (-1, 1):
        q = lambda a, z, s=s: (x0 + a, s * (w / 2 - (.06 if z < 1 else .16)), z); m.add(glass, [q(1.18, .91), q(3.4, .91), q(2.98, 1.41), q(1.64, 1.41)], [[0, 1, 2], [0, 2, 3]]); m.add(c, [q(2.22, .91), q(2.32, .91), q(2.32, 1.42), q(2.22, 1.42)], [[0, 1, 2], [0, 2, 3]], tone=0) ; m.rod(c, (x0 + 1.15, s * (w / 2 - .07), .9), (x0 + 1.64, s * (w / 2 - .17), 1.42), .025); m.rod(c, (x0 + 3.42, s * (w / 2 - .07), .9), (x0 + 2.97, s * (w / 2 - .17), 1.42), .03)
        for a in (.78, 3.28):
            wheel(m, x0 + a, s * (w / 2 - .02), s)
        m.box('hollow', x0 + 1.5, s * (w / 2) - .003, .42, .008, .006, .48, flag=THIN); m.box('hollow', x0 + 2.45, s * (w / 2) - .003, .42, .008, .006, .48, flag=THIN); m.box('chrome', x0 + 2.2, s * (w / 2) - .01, .74, .16, .02, .03, flag=THIN)
    for y in (-.55, .55):
        with m.here(x0 + .10, y, .62, R=[[0, 0, -1], [0, 1, 0], [1, 0, 0]]): m.lathe('china', [(.10, 0), (.10, .05), (0, .07)], n=10)
        m.box(m.mat('plain', col='a83a34'), x0 + L - .06, y - .1, .60, .04, .2, .12, flag=THIN)
    m.box('chrome', x0 - .06, -w / 2 + .05, .36, .1, w - .1, .10); m.box('chrome', x0 + L - .06, -w / 2 + .05, .36, .1, w - .1, .10); m.box('hollow', x0 + .01, -.36, .5, .06, .72, .14); m.slab('hollow', 0, 0, .02, L - .3, w - .2, .3, flag=NOLINE)
def bicycle(m, t, R):
    """1.75 long"""
    c = m.mat('enamel', col=t.get('colour', R.pick(('3f6a72', '8a3f3a', '4a5a3c', '2f3440')))); r = .33
    for x in (-.52, .52): m.tube('tyre', [(x + r * np.cos(a), 0, r + .01 + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 25)], .016, 5); [m.rod('chrome', (x, 0, r), (x + r * np.cos(a), 0, r + r * np.sin(a)), .0025, 3, flag=THIN) for a in np.arange(12) * np.pi / 6]
    p = dict(b=(-.02, .28), s=(-.2, .78), h=(.38, .80), r=(-.52, .34), f=(.52, .34)); q = lambda a: (p[a][0], 0, p[a][1]); [m.rod(c, q(a), q(b), .016) for a, b in ('bs', 'sh', 'bh', 'br', 'sr', 'hf')]; m.rod('chrome', q('h'), (.34, 0, .98), .012); m.tube('chrome', [(.24, -.26, .98), (.36, -.2, 1.0), (.36, .2, 1.0), (.24, .26, .98)], .012); m.rod('chrome', q('s'), (-.23, 0, .9), .012); m.ball('leather', -.25, 0, .92, (.13, .07, .035), n=9); m.rod('bakelite', (-.02, -.08, .16), (-.02, .1, .4), .012); m.tube('bakelite', [(-.52, .04, .34), (-.02, .05, .37), (-.02, .05, .19), (-.52, .04, .30)], .006, 4)
def postbox(m, t, R): c = m.mat('enamel', col=t.get('colour', 'a8443a')); m.lathe(c, [(.24, 0), (.24, .12), (.21, .14), (.21, 1.2), (.25, 1.22), (.25, 1.3), (.12, 1.4), (0, 1.42)], n=16); m.box('hollow', -.11, -.225, 1.05, .22, .03, .035); m.box('letter', -.07, -.222, .8, .14, .02, .16)
def hydrant(m, t, R): c = m.mat('enamel', col=t.get('colour', 'b5523f')); m.lathe(c, [(.14, 0), (.14, .05), (.09, .06), (.09, .5), (.12, .52), (.12, .56), (.08, .66), (.02, .72)], n=10); m.rod(c, (-.17, 0, .4), (.17, 0, .4), .045, 8); m.rod(c, (0, 0, .4), (0, -.16, .4), .055, 8)
def bins(m, t, R):
    """rubbish: bins, bags and cartons"""
    for i, x in enumerate((-.45, .1)): m.lathe('tin', [(.22, 0), (.26, .62)], x, R.near(0, .05), 0, 12); m.lathe('tin', [(.28, 0), (.27, .04), (.1, .1), (0, .1)], x + (.0 if i else .03), 0, .62, 12) if i == 0 or R.yes(.5) else m.ball('rubbish', x, 0, .66, (.2, .2, .16), rough=.15, n=9, rnd=R)
    [m.ball('rubbish', .55 + .28 * i, R.near(-.05, .12), .2, (.24, .22, .24), rough=.13, n=10, rnd=R) for i in range(R.whole(1, 2))]; T.carton(m, R, -.95, -.05, .36)
def crates(m, t, R):
    """fruit in front of a shop, 2.0 wide"""
    w, = size(t, 2.); n = max(1, int(w / .5))
    for i in range(n):
        with m.here(-w / 2 + (i + .5) * w / n, 0, .32, 0, 24):
            q = w / n - .05; [m.box('slat', -q / 2, y, 0, q, .02, .2) for y in (-.27, .25)]; [m.box('slat', x, -.27, 0, .02, .54, .2) for x in (-q / 2, q / 2 - .02)]; m.box('slat', -q / 2, -.27, 0, q, .54, .02); c = R.pick(('d9782f', 'c8453a', 'a8b04a', 'e0b84a', '8a5a8a')); k = m.mat('plain', col=c, vary=.09, warm=.05); [m.ball(k, -q / 2 + .07 + a * (q - .14) / 4 + R.near(0, .015), -.2 + b * .1 + R.near(0, .015), .2 + R(0, .04), .056, n=8, rnd=R) for a in range(5) for b in range(5)]
    m.box('wood', -w / 2, .02, 0, w, .28, .22)
def planter(m, t, R): """1.2 x .5"""; w, d = size(t, 1.2, .5); m.slab(t.get('of', 'plainstone'), 0, 0, 0, w, d, .48); m.slab(t.get('of', 'plainstone'), 0, 0, .44, w + .08, d + .08, .06); grows(m, R, w, d)
def grows(m, R, w, d):
    with m.lives('bush', fork=.48, top=.9, r=w * .5): [clump(m, 'hedge', R, (R.near(0, w * .38), R.near(0, d * .22), R(.55, .72)), R(.13, .2), leaves=34) for _ in range(6)]; [m.ball(m.mat('plain', col=R.pick(('d9665a', 'e0a24c', 'e8d8c4'))), R.near(0, w * .42), R.near(0, d * .4), R(.62, .86), .035, rough=.2, n=6, rnd=R) for _ in range(16)]
def bollard(m, t, R): m.lathe('iron', [(.09, 0), (.08, .1), (.065, .12), (.06, .75), (.09, .78), (.07, .88), (0, .92)], n=9)
def bollards(m, t, R): """a row, 6 long"""; L, = size(t, 6.); [m.lathe('iron', [(.09, 0), (.08, .1), (.065, .12), (.06, .75), (.09, .78), (.07, .88), (0, .92)], x, 0, 0, 9) for x in np.arange(-L / 2, L / 2 + .1, 1.6)]
def sandwichboard(m, t, R):
    for s, a in ((-1, -14), (1, 14)):
        with m.here(0, s * .16, 0, 0, a): m.slab('wood', 0, 0, .05, .56, .025, .92); m.plate('slateboard', -.23, .14, .23, .9, -.016 if s < 0 else .016)
def busstop(m, t, R):
    """3.0 x 1.4, 2.4 high, with a bench"""
    w, d, h = 3., 1.3, 2.4; c = 'lamppost'; [m.slab(c, x, y, 0, .07, .07, h) for x in (-w / 2, w / 2) for y in (-d / 2, d / 2)]; m.slab(c, 0, 0, h, w + .3, d + .3, .09); g = m.mat('skyglass', col='8fa6aa'); [m.slab(c, 0, d / 2, z, w, .04, .05) for z in (.35, 1.2, 2.1)]; m.slab(c, 0, d / 2, .35, .05, .04, 1.8); [m.slab(c, x, 0, z, .04, d, .05) for x in (-w / 2, w / 2) for z in (.35, 2.1)]
    with m.here(0, .32, 0): T.bench(m, dict(name=t['name'], size=[2.2, .42], back=False), R)
    m.slab(c, w / 2 + .5, -d / 2, 0, .06, .06, 2.7); m.shape(m.mat('sign', col='c98f3c'), [(w / 2 + .5 + .24 * np.cos(q), 2.75 + .24 * np.sin(q)) for q in np.arange(18) * np.pi / 9], .03, -d / 2 - .02); m.box('letter', -w / 2 + .3, d / 2 - .05, 1.3, .55, .01, .7, flag=THIN)
def fountain(m, t, R): r, = size(t, 1.8); m.lathe('plainstone', [(r, 0), (r + .08, .05), (r, .45), (r + .06, .5), (r - .14, .5), (r - .16, .36)], n=24); pool(m, r - .15, .38); m.lathe('plainstone', [(.3, .3), (.2, .5), (.12, 1.2), (.55, 1.4), (.6, 1.48), (.1, 1.46), (.08, 1.8), (.14, 1.9), (0, 2.05)], n=14)
def pool(m, r, z):
    with m.lives('water'): m.lathe('water', [(r, z), (0, z)], n=24, flag=NOLINE)
def statue(m, t, R): m.slab('plainstone', 0, 0, 0, 1.5, 1.5, .25); m.slab('plainstone', 0, 0, .25, 1., 1., 1.4); m.slab('plainstone', 0, 0, 1.6, 1.15, 1.15, .1); g = m.mat('iron', col='5f7a6c'); m.lathe(g, [(.34, 0), (.24, .5), (.2, 1.), (.27, 1.35), (.09, 1.55)], 0, 0, 1.7, 12, squash=.75); m.ball(g, 0, 0, 3.38, (.12, .14, .17), n=12); m.tube(g, [(.2, 0, 3.0), (.38, -.2, 2.75), (.25, -.42, 2.9)], .06, 7)
def well(m, t, R): m.lathe('stone', [(.62, 0), (.62, .8), (.42, .8), (.42, .3)], n=16); [m.slab('bark', x, 0, 0, .1, .1, 2.) for x in (-.6, .6)]; m.rod('bark', (-.6, 0, 1.5), (.6, 0, 1.5), .06); [m.quad('roof', [(-.85, s * .6, 1.75), (.85, s * .6, 1.75), (.85, 0, 2.3), (-.85, 0, 2.3)]) for s in (-1, 1)]; m.lathe('slat', [(.12, 0), (.15, .24)], .1, 0, .95, 10); m.rod('wire', (.1, 0, 1.15), (.1, 0, 1.5), .012)
def woodpile(m, t, R): w, = size(t, 2.); [m.rod('bark', (-w / 2 + .17 * i + .085 * (j % 2), -.25, .09 + .15 * j), (-w / 2 + .17 * i + .085 * (j % 2), .25, .09 + .15 * j), R(.065, .085), 7) for j in range(6) for i in range(int(w / .17))]
def fence(m, t, R):
    """boards or rails: from [x, y] to [x, y]; high 1.1; like: pales, rails, iron"""
    a, b = np.array(t['fence'], float), np.array(t['to'], float); L = np.hypot(*(b - a)); h = t.get('high', 1.1); k = t.get('like', 'pales'); c = t.get('of', 'fence')
    with m.here(0, 0, 0, np.degrees(np.arctan2(*(b - a)[::-1]))):
        n = max(1, round(L / 2)); [m.slab('iron' if k == 'iron' else c, L * i / n, .05, 0, .1, .1, h + .1, flag=UPGRAIN) for i in range(n + 1)]
        for z in ((.25, h - .2) if k != 'rails' else (.35, .7, h - .05)): m.box('iron' if k == 'iron' else c, 0, .0, z, L, .035, .10 if k != 'iron' else .03)
        if k == 'pales': [m.shape(c, [(x, .06), (x + .085, .06), (x + .085, q), (x + .042, q + .05), (x, q)], .02, -.022, flag=UPGRAIN) for i in range(int(L / .135)) for x, q in ((i * .135 + R.near(.02, .006), h + R.near(0, .015)),) if not R.yes(.02)]
        if k == 'iron': [m.rod('iron', (x, .017, .05), (x, .017, h + .06), .009, 4, flag=THIN) for x in np.arange(.13, L, .13)]
def lowwall(m, t, R):
    """a garden wall: from [x, y] to [x, y]; high .8; of: stone, brick"""
    a, b = np.array(t['lowwall'], float), np.array(t['to'], float); L = np.hypot(*(b - a)); h = t.get('high', .8)
    with m.here(0, 0, 0, np.degrees(np.arctan2(*(b - a)[::-1]))): m.box(t.get('of', 'ashlar'), 0, -.15, 0, L, .3, h); m.box('plainstone', -.04, -.2, h, L + .08, .4, .08)
def wires(m, t, R):
    """from [x, y] to [x, y], 6 high, three cables with birds"""
    a, b = np.array(t['wires'], float), np.array(t['to'], float); h = t.get('high', 6.)
    for i in range(int(t.get('many', 3))): u = np.linspace(0, 1, 15); d = (b - a)[::-1] * (-1, 1) / (np.hypot(*(b - a)) + 1e-9) * .25 * i; p = np.c_[(b - a) * u[:, None] + d, h + .3 * i - 4 * R(.4, .8) * u * (1 - u)]; m.tube('wire', p, .012, 4, flag=THIN); [m.ball('bakelite', *(p[j] + (0, 0, .06)), (.10, .05, .06), n=7) for j in range(3, 12) if R.yes(.12)]
def pond(m, t, R): """4 x 2.5"""; w, d = size(t, 4., 2.5); a = np.arange(26) * 2 * np.pi / 26; r = 1 + .13 * np.sin(a * 3 + R(0, 6)) + .07 * np.sin(a * 5 + R(0, 6)); p = np.c_[w / 2 * r * np.cos(a), d / 2 * r * np.sin(a)]; m.poly('dirt', np.c_[p * 1.10, np.full(26, .008)], flag=NOLINE); sheet(m, p); [m.ball('plainstone', *(p[i] * 1.06), .05, (R(.12, .3), R(.1, .2), R(.08, .16)), rough=.15, n=9, rnd=R) for i in range(0, 26, 2)]
def sheet(m, p):
    with m.lives('water'): m.poly('water', np.c_[p, np.full(26, .014)])
def rock(m, t, R): w, = size(t, .8); [m.ball('plainstone', R.near(0, w * .3), R.near(0, w * .3), w * .1, (w * R(.3, .5), w * R(.25, .4), w * R(.2, .4)), rough=.14, n=11, rnd=R) for _ in range(3)]
def swing(m, t, R): c = 'fence'; [m.rod(c, (x, y, 0), (x, 0, 2.3), .05, 7) for x in (-1.3, 1.3) for y in (-.7, .7)]; m.rod(c, (-1.45, 0, 2.3), (1.45, 0, 2.3), .05, 7); [[m.rod('wire', (x + s * .2, 0, 2.28), (x + s * .2, .0, .5), .008, 4) for s in (-1, 1)] + [m.slab('slat', x, 0, .47, .48, .2, .035)] for x in (-.6, .6)]
def sign(m, t, R): """a signpost, 2.3 high, with a picture instead of words"""; m.slab('lamppost', 0, .03, 0, .06, .06, 2.3); m.box(m.mat('sign', col=t.get('colour', '3f5a72')), -.35, -.02, 1.75, .7, .03, .5); icon(m, t.get('shows', 'cup'), 0, 2., .2, -.035)
def stopsign(m, t, R):
    """the pole of a bus stop, 1.9 high, with a bus and a timetable, both low enough to stand in a close picture"""
    h, = size(t, 1.9); m.lathe('lamppost', [(.15, 0), (.15, .03), (.04, .05)], n=14); m.rod('lamppost', (0, 0, 0), (0, 0, h), .024, 8); y = -.03; q = m.mat('sign', col=t.get('colour', 'd0a044')); u = h - .47; m.shape(q, [(a, u + b) for a, b in ((-.2, .03), (-.17, 0), (.17, 0), (.2, .03), (.2, .39), (.17, .42), (-.17, .42), (-.2, .39))], .025, y); icon(m, 'bus', 0, u + .215, .155, y - .014)
    m.box('lamppost', -.15, y - .012, u - .43, .3, .03, .36); m.box('letter', -.13, y - .018, u - .41, .26, .01, .32, flag=THIN); [m.box(m.mat('lamppost', tone=.1), -.105, y - .022, u - .16 - .052 * i, w_, .006, .014, flag=NOLINE) for i, w_ in enumerate((.12, .2, .17, .2, .13))]
def path(m, t, R):
    """from point to point: {"path": [[x, y], ...], "wide": 1.6, "of": "gravel"}"""
    p = np.array(t['path'], float); w = t.get('wide', 1.6); q = np.concatenate([np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / .5)))[:-1] for a, b in zip(p, p[1:])] + [p[-1:]]); 
    for _ in range(4): q[1:-1] = (q[:-2] + q[2:] + 2 * q[1:-1]) / 4
    d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.stack([-d[:, 1], d[:, 0]], 1); e = np.array([[R.near(0, .09), R.near(0, .09)] for _ in q]); L, Q = q + n * (w / 2 + e[:, :1]), q - n * (w / 2 + e[:, 1:]); V = np.concatenate([np.c_[L, np.full(len(q), .006)], np.c_[Q, np.full(len(q), .006)]]); k = len(q); i = np.arange(k - 1); m.add(t.get('of', 'gravel'), V, np.concatenate([np.stack([i, i + 1, i + k + 1], 1), np.stack([i, i + k + 1, i + k], 1)]))
def stall(m, t, R):
    """a market stall, 2.4 x 1.3, with an awning; sells: fruit, bread, flowers, books"""
    w, d = size(t, 2.4, 1.3); c = m.mat('awning', col=t.get('colour', R.pick(('b8493c', '4f7a6a', 'c98f3c', '4a6a8a')))); [m.slab('slat', x * (w / 2 - .04), y * (d / 2 - .04), 0, .06, .06, 2.05 if y < 0 else 2.4, flag=UPGRAIN) for x in (-1, 1) for y in (-1, 1)]; m.quad(c, [(-w / 2 - .15, -d / 2 - .35, 1.98), (w / 2 + .15, -d / 2 - .35, 1.98), (w / 2 + .15, d / 2 + .05, 2.46), (-w / 2 - .15, d / 2 + .05, 2.46)])
    n = int((w + .3) / .24)
    with m.lives('edge', top=1.98, long=.21, wide=w): [m.shape(c, [(x, 1.98), (x + .23, 1.98), (x + .23, 1.83), (x + .115, 1.77), (x, 1.83)], .01, -d / 2 - .35, tone=-.03) for x in (-w / 2 - .15 + .24 * i for i in range(n))]
    m.box('slat', -w / 2, -d / 2 + .05, .72, w, d - .5, .04); m.cloth(m.mat('linen', col=t.get('cloth', 'c9b48f')), lambda u, v: (-w / 2 + u * w, -d / 2 + .03 + .02 * np.sin(u * 38) * v, .765 - .7 * v), 60, 3); s = t.get('sells', 'fruit')
    if s == 'fruit': m.here(0, -.1, .46).__enter__(); crates(m, dict(size=[w - .1]), R); m.__exit__()
    else: T.put(m, R, {'bread': ('basket', 'bread', 'basket', 'bread', 'basket'), 'flowers': ('flowers',) * 7, 'books': ('books', 'pile', 'books', 'pile')}.get(s, ('basket', 'jars', 'carton')), -w * .44, w * .44, -d * .3, d * .1, .765)
    T.ledge(m, t['name'], -w / 2, w / 2, -d / 2 + .05, d / 2 - .45, .76)
def chimneys(m, t, R): """a brick chimney on a roof, 2.2 high"""; w, d, h = T.size(t, 1.3, .7, 2.2); c = t.get('of', 'brick'); m.slab(c, 0, 0, 0, w, d, h); m.slab('plainstone', 0, 0, h, w + .14, d + .14, .1); n = max(1, int(w / .42)); [m.lathe('pot', [(.12, 0), (.1, .38), (.13, .44)], -w / 2 + (i + .5) * w / n, 0, h + .1, 10) for i in range(n)]; m.spot('smoke', -w / 2 + .5 * w / n, 0, h + .56, size=.13)
def watertank(m, t, R): """on legs, 5 m high"""; tank(m, R, 0, 0, 0)
def skylight(m, t, R): """1.8 x 1.2, .7 high, light from below in the evening"""; w, d = size(t, 1.8, 1.2); m.slab('tin', 0, 0, 0, w, d, .28); g = m.mat('skyglass'); [m.quad(g, [(-w / 2, s * d / 2, .28), (w / 2, s * d / 2, .28), (w / 2, 0, .72), (-w / 2, 0, .72)]) for s in (-1, 1)]; [m.poly('tin', [(x, -d / 2, .28), (x, d / 2, .28), (x, 0, .72)]) for x in (-w / 2, w / 2)]; [m.rod('tin', (-w / 2 + w * i / 4, s * d / 2, .285), (-w / 2 + w * i / 4, 0, .725), .018, 5) for i in range(5) for s in (-1, 1)]
def rooftop(m, t, R): """the house of the stairs on a flat roof, 2.4 x 2.6, 2.5 high, with a door"""; w, d, h = T.size(t, 2.4, 2.6, 2.5); c = t.get('of', 'brick'); m.slab(c, 0, 0, 0, w, d, h); m.slab('tar', 0, 0, h, w + .3, d + .3, .12); y = -d / 2; m.box('trim', -.54, y - .03, 0, 1.08, .03, 2.12); m.box(m.mat('doorpaint', col=t.get('colour', '6d8478')), -.45, y - .05, .04, .9, .03, 2.0); m.ball('brass', .36, y - .09, 1.0, .03, n=8); m.lathe('glow', [(.05, 0), (.07, .05), (0, .1)], 0, y - .1, 2.22, 8, flag=NOLINE); m.lamp(0, y - .16, 2.2, reach=2.4, down=.6, power=1.)
def washing(m, t, R):
    """a line from [x, y] to [x, y] with shirts and sheets"""
    a, b = np.array(t['washing'], float), np.array(t['to'], float); L = np.hypot(*(b - a)); h = t.get('high', 1.95)
    with m.here(0, 0, 0, np.degrees(np.arctan2(*(b - a)[::-1]))):
        [m.rod('slat', (x, 0, 0), (x, 0, h + .1), .035, 7) for x in (0, L)]; sag = lambda x: h - .5 * (x / L) * (1 - x / L); m.tube('wire', [(x, 0, sag(x)) for x in np.linspace(0, L, 12)], .007, 4, flag=THIN); x = .35
        while x < L - .7:
            w, q, f = R(.45, 1.1), R(.55, 1.05), R(0, 6); col = R.pick(('e2dac8', 'c9d4d8', 'b8584a', '6f8a9a', 'd8bf8e')); top = min(sag(x), sag(x + w))
            with m.lives('sheet', top=top, long=q, wide=w, x=x): m.cloth(m.mat('linen', col=col), lambda u, v, x=x, w=w, q=q, f=f, top=top: (x + u * w, .05 * np.sin(u * 9 + f) * v + .10 * v, top - v * q), 16, 8)
            x += w + R(.08, .3)
def bridge(m, t, R):
    """a railway bridge across the street, 5 m up: {"bridge": [x, y], "size": [14]}"""
    L, = size(t, 16.); z = 4.9; c = m.mat('iron', col='56606a'); m.box(c, -L / 2, 0, z, L, 3.2, .3); [m.box(c, -L / 2, y, z - .1, L, .12, 1.0) for y in (0, 3.1)]; [m.box(c, x, -.05, z - .1, .1, .1, 1.) for x in np.arange(-L / 2, L / 2, 1.1)]; [m.rod(c, (x, 0, z + .9), (x, 0, z + 1.9), .025, 5) for x in np.arange(-L / 2, L / 2, 1.1)]; [m.rod(c, (-L / 2, 0, z + h), (L / 2, 0, z + h), .02, 4) for h in (1.4, 1.9)]; [m.slab(c, x, 1.6, 0, .4, .4, z) for x in (-L * .27, L * .27)]; [m.rod(c, (x, 1.6, z - 1.2), (x + s * 1.3, 1.6, z), .08) for x in (-L * .27, L * .27) for s in (-1, 1)]
OUT = 'tree bush hedge lamppost car bicycle postbox hydrant bins crates planter bollard bollards sandwichboard busstop stopsign fountain statue well woodpile fence lowwall wires pond rock swing sign path bridge stall chimneys watertank skylight rooftop washing'.split()


# ---------------------------------------------------------------- the ground and the houses
def town(m, name, x0, x1, y0, y1, n=16, base=0., tall=(12, 46)):
    """far houses, paler and paler"""
    R = m.begin(name, 'town', layer='far', casts=False)
    for i in range(n):
        x, y = R(x0, x1), R(y0, y1); w, d, h = R(9, 20), R(9, 16), R(*tall); m.slab('tower', x, y, base, w, d, h)
        if R.yes(.4): m.slab('tower', x + R.near(0, 2), y, base + h, w * R(.4, .7), d * .6, h * R(.1, .3))
        if R.yes(.3): m.rod('iron', (x, y, base + h), (x, y, base + h + R(3, 7)), .12, 4)
        if R.yes(.2): tank(m, R, x + w * .2, y, base + h)


def row(m, side, houses, x0, y, deg, far=None, outside=False, base=0.):
    x = 0; top = 0
    for i, h in enumerate(houses):
        h = {'house': h} if isinstance(h, str) else dict(h); w = float(h.get('wide', h.get('gap', 7)))
        with m.here(x0, y, base, deg):
            nm = h.get('name', f'{side} {"gap" if "gap" in h else "house"} {i + 1}'); R = m.begin(nm, 'house' if 'gap' not in h else 'gap', **({'outside': True} if outside else {}))
            with m.here(x if deg == 0 else -x - w, 0, 0):
                if 'gap' in h: gap(m, h, R, w)
                else: h.setdefault('wide', w); house(m, h, R, .45 if outside else h.get('detail', 1.))
        x += w
    return x


def gap(m, h, R, w):
    k = h.get('with', 'fence'); m.box('brick2', -.0, 7, 0, w, .3, 4.5) if k == 'alley' else None
    if k in ('fence', 'trees'): T_ = dict(name='x', fence=[0, 0], to=[w, 0], high=1.8 if k == 'fence' else 1.1, like='pales' if k == 'fence' else 'iron'); fence(m, T_, R)
    if k == 'wall': m.box('brick2', 0, 0, 0, w, .3, 2.4); m.box('plainstone', -.02, -.05, 2.4, w + .04, .4, .1)
    if k in ('fence', 'trees', 'wall'): [m.here(w * (i + .5) / max(1, round(w / 3.5)), 3 + R(0, 1.5), 0).__enter__() and (tree(m, dict(size=R(5, 7), leaves=130, leaf=.32), R), m.__exit__()) for i in range(max(1, round(w / 3.5)))]; m.flat('grass', 0, .3, w, 9, .0)
    if k == 'lawn': m.flat('grass', 0, .3, w, 1.6, .03); m.flat('grass', -90, 1.6, w + 120, 190, .03); blow(m, R, w)      # open land behind the street
    if k == 'alley': m.flat('cobbles', 0, 0, w, 7, .003); m.here(w * .5, 4.5, 0).__enter__(); bins(m, {}, R); m.__exit__()


def blow(m, R, w):
    with m.lives('grass'): tufts(m, R, m.mat('leaf', col='6f8248', vary=.1), (0, .4, w + 6, 9), int(w * 30))


def things(m, plan, s, floor=lambda x, y: 0.):
    known = set(OUT) | set(T.ROOM) | {'house'}; names = {}
    import places
    for t in plan.get('things', []):
        k = places.kind_of(t, known); names[k] = names.get(k, 0) + 1; t['kind'], t['where'] = k, t[k]; t.setdefault('name', k if names[k] == 1 else f'{k} {names[k]}'); at = t.get('at', t[k]) if k == 'house' else t[k]; at = at if not isinstance(at[0], (list, tuple)) else [0, 0]
        if k == 'path': at = [0, 0]
        R = m.begin(t['name'], k, **({'layer': t['layer']} if 'layer' in t else {}), floor=k in ('path', 'pond', 'rug')); f = house if k == 'house' else globals().get(k) if k in OUT else getattr(T, k)
        with m.here(at[0], at[1], at[2] if len(at) > 2 else floor(at[0], at[1]), t.get('turn', 0)):
            if k == 'house': t.setdefault('wide', 7); m.here(-t['wide'] / 2, 0, 0).__enter__(); house(m, t, R); m.__exit__()
            else: f(m, t, R)


def build(m, plan, s):
    k = plan.get('kind', 'room'); w = {'road': 'asphalt', 'pavement': 'slabs', 'grass': 'grass', **plan.get('of', {})}
    if k == 'street':
        x0, x1 = plan.get('along', [-20, 24]); r = plan.get('road', 6.4) / 2; p = plan.get('pavement', 2.8); F = r + p; far = 140
        m.begin('road', 'ground', layer='ground'); m.flat(w['road'], x0 - far, -r, x1 + far, r, -.13, flag=NOLINE)
        for sg in (-1, 1): m.begin(f'{"south" if sg < 0 else "north"} pavement', 'ground', layer='ground'); a, b = sorted((sg * (r + .15), sg * (F + 12))); m.flat(w['pavement'], x0 - 30, a, x1 + 30, b, 0, flag=NOLINE); a, b = sorted((sg * r, sg * (r + .15))); m.box('kerb', x0 - 30, a, -.13, x1 - x0 + 60, .15, .13)
        R = m.begin('wear', 'ground', layer='ground'); 
        for _ in range(int((x1 - x0) / 9) + 1): x, y = R(x0, x1), R.near(0, r * .7); m.lathe(m.mat('iron', col='57545c'), [(.33, -.128), (.31, -.122), (0, -.122)], x, y, 0, 16)
        for x in np.arange(x0 + 3, x1, 11.): [m.box('iron', x, sg * (r - .32) - .16, -.13, .5, .32, .006) for sg in (-1, 1)]; [m.box('hollow', x + .05 + .09 * i, sg * (r - .32) - .13, -.123, .045, .26, .002, flag=THIN) for i in range(5) for sg in (-1, 1)]
        for x in plan.get('crossing', []): [m.box('paint', x - 1.4, y, -.1295, 2.8, .42, .003, flag=NOLINE) for y in np.arange(-r + .3, r - .4, .85)]
        if plan.get('line', True): [m.box('paint', x, -.06, -.1295, 1.6, .12, .002, flag=NOLINE) for x in np.arange(x0 - 60, x1 + 60, 4.2) if not any(abs(x + .8 - c) < 2.6 for c in plan.get('crossing', []))]
        n = lambda side: plan.get(side) or [dict(house=None, wide=Chance(f'{s.name}{side}{i}')(5.5, 9)) for i in range(int((x1 - x0) / 7))]
        for side, y, deg in (('north', F, 0), ('south', -F, 180)): L = row(m, side, n(side), x0, y, deg)
        ends = plan.get('ends', {})
        for side, sg, xe in (('west', -1, x0), ('east', 1, x1)):
            e = ends.get(side, 'town'); R = Chance(s.name + side)
            if e == 'houses': m.begin(side + ' end', 'house'); [house_at(m, xe + sg * 9, -F - 8 + 7.5 * i, -90 if sg > 0 else 90, Chance(f'{s.name}{side}{i}'), wide=7.5) for i in range(5)]
            elif e == 'fields':                                     # the town ends here: the road runs out into open land
                m.begin(side + ' fields', 'ground', layer='ground'); a, b = sorted((xe, xe + sg * 210)); m.flat('grass', a, -200, b, 200, -.14); [m.flat('grass', a, min(q * r, q * 200), b, max(q * r, q * 200), .03) for q in (-1, 1)]; m.begin(side + ' trees', 'trees', layer='far')
                for i in range(16): d = R(22, 120); m.here(xe + sg * d, (1, -1)[i % 2] * (8 + .13 * d + R(0, 16)), 0).__enter__(); tree(m, dict(size=R(5, 8), leaves=70, leaf=.45), R); m.__exit__()
            else:
                for i in range(6):                                  # the street goes on
                    for sd, y, deg in ((1, F, 0), (-1, -F, 180)): h = dict(wide=8., floors=R.whole(2, 4), detail=.35); nm = f'{side} on {i} {sd}'; q = m.begin(nm, 'house'); a = xe + sg * (8 * i + (0 if sg > 0 else 8)); m.here(a if deg == 0 else a + 8, y, 0, deg).__enter__(); house(m, h, q, .35); m.__exit__()
                passers(m, side, xe + sg * 52)
                if e in ('town', 'bridge'): town(m, side + ' town', *sorted((xe + sg * 90, xe + sg * 190)), -75, 75, 22)
                if e == 'trees': m.begin(side + ' trees', 'trees'); [m.here(xe + sg * (56 + R(0, 14)), -20 + 5 * i, 0).__enter__() and (tree(m, dict(size=R(7, 10), leaves=60, leaf=.5), R), m.__exit__()) for i in range(9)]
                if e == 'bridge': m.begin(side + ' bridge', 'bridge'); m.here(xe + sg * 46, 0, 0, 90).__enter__(); bridge(m, dict(size=[2 * F + 8]), R); m.__exit__()
        for sg in (-1, 1): town(m, f'town {sg}', x0 - 30, x1 + 30, *sorted((sg * 40, sg * 90)), 8, tall=(14, 30))
        things(m, plan, s, lambda x, y: -.13 if abs(y) < r else 0.)
        if plan.get('leaves'): R = m.begin('leaves', 'ground', layer='ground'); n = int(260 * float(plan['leaves'])); [leaves(m, R, b, n) for b in ((x0, r + .15, x1, F, .006), (x0, r - .5, x1, r - .02, -.122), (x0, -F, x1, -r - .15, .006), (x0, -r, x1, -r + .5, -.122))]
        return (x0, -F, x1, F)
    if k == 'open':
        x0, y0, x1, y1 = plan.get('box', [-12, -9, 12, 9]); m.begin('ground', 'ground', layer='ground'); dn = float(plan.get('down', 0)); g = w.get('ground', 'tar' if dn else 'grass')
        if dn: m.flat(g, x0, y0, x1, y1, 0, flag=NOLINE); m.box(w.get('wall', 'brick'), x0, y0, -dn, x1 - x0, y1 - y0, dn - .01); m.begin('ground below', 'ground', layer='far', casts=False); m.flat('asphalt', x0 - 150, y0 - 150, x1 + 150, y1 + 150, -dn, flag=NOLINE)
        else: m.flat(g, x0 - 150, y0 - 150, x1 + 150, y1 + 150, 0, flag=NOLINE)
        things(m, plan, s); R = m.begin('blades', 'ground', layer='ground')
        if g == 'grass':
            P_ = [(np.array(t['path'], float), t.get('wide', 1.6) / 2) for t in plan.get('things', []) if t.get('kind') == 'path'] + [(np.array([t['pond']], float), max(T.size(t, 4., 2.5)) * .62) for t in plan.get('things', []) if t.get('kind') == 'pond']
            def on(x, y):
                hit = np.zeros(len(x), bool)
                for p, r in P_:
                    for a, b in zip(p, p[1:] if len(p) > 1 else p): d = b - a; u = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d @ d + 1e-9), 0, 1); hit |= np.hypot(x - a[0] - u * d[0], y - a[1] - u * d[1]) < r + .05
                return hit
            with m.lives('grass'):
                for c in ('8a9a56', '6f8248', 'a09a58'): tufts(m, R, m.mat('leaf', col=c, vary=.1), (x0, y0, x1, y1), int(5 * (x1 - x0) * (y1 - y0) * plan.get('blades', 1.)), avoid=on)
        if plan.get('leaves'): leaves(m, R, (x0, y0, x1, y1), int(900 * float(plan['leaves'])))
        for side in ('north', 'south', 'east', 'west'):
            if dn: [town(m, f'{side} {k}', *{'north': (x0 - 40, x1 + 40, y1 + a, y1 + b), 'south': (x0 - 40, x1 + 40, y0 - b, y0 - a), 'east': (x1 + a, x1 + b, y0 - 40, y1 + 40), 'west': (x0 - b, x0 - a, y0 - 40, y1 + 40)}[side], n, -dn, h) for k, a, b, n, h in (('roofs', 22, 70, 16, (dn * .6, dn * 1.35)), ('town', 95, 190, 24, (dn, dn + 40)))]
            else: beyond(m, plan.get('beyond', {}).get(side, 'trees'), side, (x0, y0, x1, y1), s.name)
        return (x0, y0, x1, y1)
    # ---- a room with something outside its windows
    W, D, H = plan['size']; o = plan.get('outside'); o = {'like': o} if isinstance(o, str) else dict(o); z = -float(o.get('down', .5)); seen = {t['where'] for t in plan['things'] if t['kind'] == 'window'} | {t['where'] for t in plan['things'] if t['kind'] == 'door' and (t.get('glass') or t.get('open'))}; like = o.get('like', 'street'); m.begin('ground outside', 'ground', outside=True, layer='far', casts=False); m.flat('grass' if like in ('garden', 'trees', 'hills', 'fields') else 'slabs', -80, -80, W + 80, D + 80, z, flag=NOLINE)
    for side in [q for q in ('north', 'south', 'east', 'west') if q in seen]:
        deg = {'north': 0, 'south': 180, 'east': -90, 'west': 90}[side]; o_ = {'north': (0, D), 'south': (W, 0), 'east': (W, D), 'west': (0, 0)}[side]
        with m.here(*o_, z, deg):
            if like == 'street':
                m.begin(side + ' street', 'ground', outside=True, layer='far', casts=False); m.flat('asphalt', -60, 3, 60, 9.5, .01); m.box('kerb', -60, 2.85, 0, 120, .15, .14); m.box('kerb', -60, 9.5, 0, 120, .15, .14)
                for i, x in enumerate(np.arange(-24, 30, 8.)): R = m.begin(f'{side} opposite {i}', 'house', outside=True, layer='far', casts=False); m.here(x, 12.5, 0).__enter__(); house(m, dict(wide=8., floors=R.whole(2, 4), shop=R.yes(.5)), R, .5); m.__exit__()
                for x in (-5, 4.5): R = m.begin(f'{side} tree {x}', 'tree', outside=True, layer='far', casts=False); m.here(x, 10.4, 0).__enter__(); tree(m, dict(size=5.5, leaves=110, leaf=.34), R); m.__exit__()
            elif like == 'garden':
                for i in range(7): R = m.begin(f'{side} tree {i}', 'tree', outside=True, layer='far', casts=False); m.here(-12 + 5 * i + R.near(0, 1), R(6, 15), 0).__enter__(); tree(m, dict(size=R(4.5, 7), leaves=110, leaf=.34), R); m.__exit__()
                R = m.begin(side + ' hedge', 'hedge', outside=True, layer='far', casts=False); m.here(2, 17, 0).__enter__(); hedge(m, dict(size=[46, 1., 1.9]), R); m.__exit__()
        if like in ('trees', 'hills', 'fields'):
            i = len(m.things); m.here(0, 0, z).__enter__(); beyond(m, like, side, (0, 0, W, D), s.name); m.__exit__(); [q.update(outside=True) for q in m.things[i:]]
        if like in ('town', 'street'):
            b = {'north': (-60, W + 60, D + 40, D + 100), 'south': (-60, W + 60, -100, -40), 'east': (W + 40, W + 100, -60, D + 60), 'west': (-100, -40, -60, D + 60)}[side]; town(m, side + ' town', *b, 16, z - (20 if like == 'town' else 0), (18, 44)); m.things[m.thing]['outside'] = True


def house_at(m, x, y, deg, R, **t): m.here(x, y, 0, deg).__enter__(); house(m, t, R, .5); m.__exit__()


def beyond(m, what, side, box, name):
    """what closes the view on this side: trees, hills, town, houses, fields"""
    x0, y0, x1, y1 = box; R = m.begin(f'{side} {what}', what, layer='far', casts=False); f = {'north': (x0 - 40, x1 + 40, lambda a, d: (a, y1 + d)), 'south': (x0 - 40, x1 + 40, lambda a, d: (a, y0 - d)), 'east': (y0 - 40, y1 + 40, lambda a, d: (x1 + d, a)), 'west': (y0 - 40, y1 + 40, lambda a, d: (x0 - d, a))}[side]
    if what in ('trees', 'hills', 'fields'):
        for i in range(16 if what == 'trees' else 7): q = f[2](f[0] + (f[1] - f[0]) * (i + R(.2, .8)) / (16 if what == 'trees' else 7), R(12, 30)); m.here(*q, 0).__enter__(); tree(m, dict(size=R(6, 10), leaves=60, leaf=.5), R); m.__exit__()
    if what in ('hills', 'fields', 'trees'):
        for j, (d, h, c) in enumerate(((95, 9, '7f9468'), (170, 22, '7a8f7a'), (260, 38, '76899a'))): g = m.mat('grass', col=c, d=0.); a = np.linspace(f[0] - 260, f[1] + 260, 34); z = h * (.55 + .45 * np.sin(a / (31 + 13 * j) + R(0, 6))) * (1 if what != 'fields' else .4) + 1; p = np.array([f[2](q, d) for q in a]); V = np.concatenate([np.c_[p, np.full(34, -2.)], np.c_[p, z]]); i = np.arange(33); m.add(g, V, np.concatenate([np.stack([i, i + 1, i + 35], 1), np.stack([i, i + 35, i + 34], 1)]), flag=NOSUN)
    if what == 'town': q = [f[2](f[0] - 30, 95), f[2](f[1] + 30, 190)]; [m.here(*f[2](f[0] + (f[1] - f[0]) * (i + R(.1, .9)) / 11, R(16, 34)), 0).__enter__() and (tree(m, dict(size=R(5, 8), leaves=60, leaf=.45), R), m.__exit__()) for i in range(11)]; town(m, side + ' town', *sorted((q[0][0], q[1][0])), *sorted((q[0][1], q[1][1])), 26, tall=(12, 44))
    if what == 'houses':
        deg = {'north': 0, 'south': 180, 'east': -90, 'west': 90}[side]
        for i in range(8): q = f[2](f[0] + 12 + (f[1] - f[0] - 12) * i / 8, 8 + R(0, 4)); r = m.begin(f'{side} house {i}', 'house', casts=False); m.here(*q, 0, deg).__enter__(); house(m, dict(house=r.pick(('plaster', 'boards', 'brick')), wide=r(6, 8), floors=r.whole(1, 2), roof='tiles'), r, .6); m.__exit__()
