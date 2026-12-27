"""small.py: the face of somebody who is small in the picture: under 90 points from the crown to the chin (LIMIT). A portrait made small has eyes that are too fine, five lines round the mouth that become dirt, and hair like a helmet.
This is another drawing on the same head: eyes large and a little low, one iris that touches both lids, one light, one lash line that is thick at its outer end; a brow of one stroke; one short line for the nose; one line or one dark shape for the mouth; one shade under the hair;
the hair one band of shade, one of light and a few lines. For one woman it was the largest single step of all, +10 / +11 among the same real frames; for sixteen other heads a small gain, and none of them lost (decisions.md).

Nobody calls it. face34, facefront and faceside ask now(c) and hand over, and so does up.py for the hair: whoever is drawn on this construction has his small head already, with his own numbers.
The size is that of the finished picture: with the camera at its nearest (pen.SEEN), and with the largest head that somebody who walks towards us has in the shot (Body.head), so that nobody changes his face on the way."""
import math
from parts import *
import parts, pen
LIMIT = 90.
GROWS = [1.]                                                         # how much larger this head becomes in the course of the shot
WOMAN, MAN = dict(eye=1.10, brow=2.2, up=2., lid=.94), dict(eye=1., brow=3.3, up=0., lid=.86)      # against the eye of the portrait; how thick a brow is; how much lower the eye sits; how much of it the upper lid leaves free
SHUT = dict(shut=0, still=0, frown=3, grit=1, smile=-3.5)            # how far the corners of a shut mouth hang
OPENS = dict(pout=(.26, 5.), small=(.34, 5.), half=(.60, 6.5), round=(.42, 12.), open=(.66, 14.), laugh=(.95, 14.), wide=(.70, 22.), grit=(.80, 7.))      # half its width, against a shut one, and its height


def now(c): return new('tiny') and HEAD * parts.size_of(c) * pen.SEEN * GROWS[0] < LIMIT
def mix(a, b, t): return blend(a, b, t) if parts.Pal.__name__ == 'Pal' else a      # between two names there is no third one (labels.py)


def eye(c, P, x, y, w, out, look, o, side=False):
    """x, y: its middle; w: half its width; out: 1 if its outer corner lies to the right; o: how far it is open"""
    h, r = .54 * w if not side else .88 * w, .45 * w if not side else .50 * w; h, r = (h, r) if w > 16 or side else (.80 * w, .52 * w)
    if o < .16: ink(c, [(x - w * out, y + 1, 0), (x - w * .2 * out, y + 6, 0), (x + w * .6 * out, y + 5, 0), (x + w * 1.15 * out, y - .5, 0)], 3.2, P['lash'], .5, .12, .3); return
    t = y - h * (.12 + .88 * o); up = [(x - w * out, y + 2.6, 1), (x - w * .58 * out, t + h * .22 * o, 0), (x + w * .06 * out, t, 0), (x + w * .68 * out, t + h * .30 * o, 0), (x + w * 1.02 * out, y + .6, 1)]; E = up + [(x + w * .72 * out, y + h * .66, 0), (x + w * .05 * out, y + h * .84, 0), (x - w * .62 * out, y + h * .60, 0)]
    fill(c, E, mix(P['eyewhite'], P['skin'], .20)); ix, iy = x + look[0] * 1.5 - (4.2 if side else 1.2 * out), y - .8 + look[1]
    with inside(c, E):
        for q, a, b, col_ in ((0., r, h * 1.02, 'eyerim'), (4.6, r * .74, h * .53, 'eye'), (-.6, r * .46, h * .49, 'eyepupil')): c.drawPath(oval(ix, iy + q, a, b), paint(P[col_]))
        fill(c, up + [(x + w * out, t + h * .85, 1), (x, t + h * .50, 0), (x - w * out, y + 1, 1)], P['eyerim'], .5); c.drawPath(oval(ix - r * .34, iy - 4.2, r * .27, 2.9), paint(P['glint']))
    fill(c, up + [(x + w * 1.30 * out, y - 2.6, 1), (x + w * .80 * out, t + h * .08 * o - 2.2, 0), (x + w * .06 * out, t - 4.2, 0), (x - w * .64 * out, t + h * .16 * o - 1.8, 0)], P['lash'])


def brow_(c, P, K, move, fat, lift, colour):
    """K: the brow of the portrait, from its inner end. One stroke, as high above the larger eye as it was above the finer one"""
    i, m, e = K[0], K[len(K) // 2], K[-1]; a, b = (.236 * v for v in move); u = (m[0] - i[0]) / ((e[0] - i[0]) or 1.); flat = i[1] + (e[1] - i[1]) * u; ink(c, [(i[0], i[1] + a - lift, 0), (m[0], flat + (m[1] - flat) * .55 + (a + b) / 2 - lift, 0), (e[0], e[1] + b - lift, 0)], fat, mix(colour, P['hair_'], .25), .14, .55, .30)


def mouth(c, P, x, y, w, kind, lips, side=False):
    S = P['skin_']; w *= .94 if lips else 1.10
    if kind not in OPENS:
        u = SHUT.get(kind, 0); K = [(x - w, y, 0), (x, y + .4, 0), (x + w, y + u, 0)] if side else [(x - w, y + u, 0), (x - w * .38, y + (1.2 if u < 0 else -1.), 0), (x, y + (1.6 if u < 0 else .2), 0), (x + w * .38, y + (1.4 if u < 0 else -1.), 0), (x + w, y + u - .3, 0)]
        ink(c, K, 1.25, S, .06 if side else .40, .45, .12); lips and not side and fill(c, [(x - w * .42, y + 5.5, 1), (x, y + 4.4, 0), (x + w * .42, y + 5.5, 1), (x, y + 8.8, 0)], P['lip']); return
    v, h = OPENS[kind]; v *= w * 1.05; u = -3. if kind == 'laugh' else 0.
    K = [(x - w - 1.5, y - 1.5, 1), (x + v * .55, y + u, 1), (x + v * .1, y + h * .62, 0), (x - w + 2.5, y + h * .92, 1)] if side else [(x - v, y + h * .35, 0), (x, y - 2, 0), (x + v, y + h * .35, 0), (x, y + h, 0)] if kind in ('round', 'small', 'pout') else [(x - v, y + u, 1), (x, y - 2.2 + (1.5 if u else 0), 0), (x + v, y + u, 1), (x + v * .62, y + h * .72, 0), (x, y + h, 0), (x - v * .62, y + h * .72, 0)]
    fill(c, K, P['lip3'])
    if h > 7 and kind != 'round':                                    # one edge of teeth
        with inside(c, K): fill(c, [(x - w * 2, y - 8, 1), (x + w * 2, y - 8, 1), (x + w * 2, y + 1.6 + h * .06, 1), (x, y + 2.6 + h * .06, 0), (x - w * 2, y + 1.6 + h * .06, 1)], P['teeth'] if 'teeth' in P else P['eyewhite'])
    cline(c, K, S, 1., .02, .02, closed=True)


def face(c, P, M, view, contour, whole, at, eyes, brows, lips_at, nose, look, open, kind, brow, fringe):
    """What face34, facefront and faceside hand over. contour: rows of the outline that get a line; whole: the face with the skull; at: thousandths of the head -> units; eyes: (upper lid, lower lid, does it run to the right) in units; nose: where its tip is, and to which side it points; None: the outline has it"""
    G = WOMAN if M.get('lips') else MAN; L = P['skin_']; fill(c, whole, P['skin'])
    with inside(c, whole):
        for F in (fringe if isinstance(fringe, (list, tuple)) and fringe and isinstance(fringe[0], str) else [fringe] if fringe else []):
            fill(c, F, P['skin2'])
            with posed(c, 0, (0, 0), 2.4, 8.5): fill(c, F, P['skin2'])
        fill(c, [(x + 92 * .236 * (1 - parts.hard(P)), y, k) for x, y, k in at(M['shade'])], P['skin2'])
    for K in contour: cline(c, K, L, W * .92, .04, .10)
    if nose: x, y, way = nose; ink(c, [(x + 9 * way, y - 14, 0), (x, y, 0), (x + 9 * way, y + 5, 1)], 1.15, L, .55, .05, .25)
    mouth(c, P, *lips_at, kind, M.get('lips'), view == 'side')
    o = open if isinstance(open, (tuple, list)) else (open, open); lift = []
    for n, (U, D, out) in enumerate(eyes):
        a, z = U[0], U[-1]; w = abs(z[0] - a[0]) / 2 * 1.16 * G['eye']; mid = (min(q[1] for q in U) + max(q[1] for q in D)) / 2; v = o[min(n, 1)]; eye(c, P, (a[0] + z[0]) / 2, mid + G['up'], w, out, look, 0. if v < .16 else max(.24, min(1.05, v / .80) * G['lid']), view == 'side'); lift.append(max(0., .16 * w - 1.6))
    for K, l in zip(brows, (lift * 2)[:len(brows)]): brow_(c, P, K, brow, G['brow'] * (1.25 if M.get('thick') else 1.), l, P[M['browcol']])
    return whole


def hair(c, shape, P, K, points, corners, wedge, base='hair', dark='hair2', line_='hair_', light=.50):
    """up.mass for a small head: one band of shade, one of light, and of the many locks every second, broader"""
    fill(c, shape, P[base])
    with inside(c, shape):
        for d in K.get('D', ()): fill(c, corners(d), mix(P[dark], P[base], .30))
        S = sorted(K.get('S', ()), key=lambda s: -s[1])[:2]
        for k, h in S: ink(c, points(k), 1.7 * h, mix(P[base], P['shine'], light), .45, .45, .05, weight=0)
        locks = list(K.get('W', ()))[::2]
        for q in locks: c.drawPath(wedge(points(q[0]), 1.25 * q[1], q[2] if len(q) > 2 else 1), paint(mix(P[dark], P[base], .30)))
        for q in locks: ink(c, points(q[0]), W * 1.0, P[line_], .10, .40, .30, weight=0)


def strung(c, L, P): ink(c, [(*p, 0) for p in L[::max(1, len(L) // 8)]], 2.3, mix(P['pearl'], P['pearl2'], .35), .05, .05, .9, weight=0)      # a string of pearls: one light line
