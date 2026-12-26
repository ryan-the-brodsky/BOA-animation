"""Parts of an anime figure on measured construction points.

Units: skull radius 100, crown y -98, chin y 138 (head height 236). The measured lists are in thousandths of the head height
(0 = top of the skull, 1000 = chin): q("x,y ...") turns a three-quarter list into units, f("...") a front list, p("...") a profile list.
Paint: Pal(base, light) gives every material a lit and a shadow colour for the light of the scene."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colorsys, math, random
import numpy as np, skia
from pen import *

HEAD = 236.0
LOOK = int(os.environ.get('BOA_LOOK', '2'))       # 2 = the handwriting of 24 December, 20:30: measured flesh, eyes without make-up, flatter brows, plain mouths. 1 = as before, for comparing
# Parts of LOOK 2 that stay in the old drawing. Blind comparisons of whole faces, four people, five looks each (critics/pair.py, 24 December, 21:05): LOOK 2 with its new eyes, brows and noses lost to the old look 6 to 14 ('eyelid contours, brows and nose less decisive');
# with the OLD eyes, brows and noses on the new jaw, chin, neck shadow, hair and colours it won 14 to 6. So: eye, brow, nose stay old. For tests BOA_OLD=... names other parts: socket, white, wedge, mouth, curls, shine, stub, jawk, fold.
OLD = set(os.environ.get('BOA_OLD', 'eye,brow,nose,mark,lash,comb,simple,tone,meye,cast,ifan,elder,thick,weave,vform,vplane,vbrow,vear,lidp,ceye,deye').split(','))
SEX = 'm'            # whose face is being drawn, set by face34, facefront, faceside: the simple nose and the lash tips won for the women (Lise 5 of 5, Anna 3) and lost for the men (Andrei 0 of 5, Pierre 2, Vasili 2; 24 December, 21:30)
def new(part): return LOOK > 1 and (part not in OLD or part in os.environ.get('BOA_TRY', '').split(',') or SEX == 'w' and part in ('mark', 'lash') and 'w' + part not in OLD)
if new('hand'): import pen; pen.HAND = float(os.environ.get('BOA_HAND', .8))
if new('solid'): import pen; pen.SOLID = True
if new('exact'): import pen; pen.EXACT = True


def _u(s, dx, k=.236):
    return [(x * k + dx, y * k - 98, c) for x, y, c in row(s)]


def q(s): return _u(s, -50)
def f(s): return _u(s, 0)
def p(s): return _u(s, -98)


# ---- paint -----------------------------------------------------------------------------------------------------------
LIGHTS = {  # lit, shadow, how much of the light the eyes take
    'day':     ((1, 1, 1), (1, 1, 1)),
    'evening': ((1, .90, .74), (.90, .68, .64)),
    'salon':   ((1, .945, .86), (.93, .82, .82)),
    'candle':  ((1, .84, .60), (.62, .40, .40)),
    'moon':    ((.52, .62, .82), (.32, .39, .60)),
    'dawn':    ((.97, .92, .96), (.74, .68, .84)),
    'dark':    ((.60, .52, .56), (.30, .25, .33)),
}


def rgb(c): c = c.lstrip('#'); return [int(c[i:i + 2], 16) for i in (0, 2, 4)]
def hexa(v): return '#%02x%02x%02x' % tuple(int(max(0, min(255, round(x)))) for x in v)
def mul(c, m, keep=0): return hexa([x * (k * (1 - keep) + keep) for x, k in zip(rgb(c), m)])
def blend(a, b, t): return hexa([x * (1 - t) + y * t for x, y in zip(rgb(a), rgb(b))])


def shadow_of(c, v=.76, hue=-14, sat=9):
    """A cel shadow: darker, a little redder, a little stronger."""
    h, s, b = colorsys.rgb_to_hsv(*[x / 255 for x in rgb(c)])
    r = colorsys.hsv_to_rgb((h + hue / 360) % 1, min(1, s + sat / 100), b * v); return hexa([x * 255 for x in r])


def _lab(c): import cv2; return cv2.cvtColor(np.float32([[[v / 255 for v in rgb(c)]]]), cv2.COLOR_RGB2Lab)[0, 0]
def _hex(v): import cv2; return hexa([float(x) * 255 for x in cv2.cvtColor(np.float32([[v]]), cv2.COLOR_Lab2RGB)[0, 0]])


def near_hue(lit, dark, dh=14, more=3.0):
    """The shadow of skin stays skin: on 21 real heads (measure/skin.py) its hue lies 10 degrees from the lit skin (half of them 3 to 18) and it is not stronger in colour. Ours went 30 to 35 degrees into pink. Lightness is left alone."""
    a, b = _lab(lit), _lab(dark); h = lambda v: math.degrees(math.atan2(v[2], v[1])); C = lambda v: math.hypot(v[1], v[2]); d = (h(b) - h(a) + 180) % 360 - 180; H = math.radians(h(a) + max(-dh, min(dh, d))); k = min(C(b), C(a) + more); return _hex([b[0], k * math.cos(H), k * math.sin(H)])


SKINS = ('skin', 'skin2', 'skin3', 'skin_', 'skin+')
def in_the_light(k, v):
    """People and room lie in one light. Skin in 21 faces of real waist shots (25 December): lightness 78, strength of colour 15, its hue 6 degrees from the hue of the whole picture. Ours: 83, 23, hue 72 before a room of 30 to 45.
    And no cloth as strong as a poster: the crimson dress had 63, the strongest tenth of a real frame begins at 28."""
    if not isinstance(v, str) or len(v) != 7: return v
    L, a, b = _lab(v); C, h = math.hypot(a, b), math.degrees(math.atan2(b, a))
    if k in SKINS: C *= .74; h -= 9 if 40 < h < 90 else 0; L -= 2.5 if k in ('skin', 'skin+') else 0
    elif not k.startswith(('eye', 'glint', 'lash')): C *= 1 - .27 * min(1, max(0, (C - 8) / 45)); L *= .97
    return _hex([L, C * math.cos(math.radians(h)), C * math.sin(math.radians(h))])


# Measured with measure/tones.py on 21 real heads: lit skin has lightness 80 (half of them 70 to 82), ours had 87 to 94: porcelain. All lights of LOOK 2 are a step darker since 24 December, 20:51.
LIGHTS2 = {  # LOOK 2. lit, shadow, how hard the side light is (0 only the neck is dark, 1 half the cheek too)
    'gold': ((.955, .90, .80), (.795, .70, .765), .45),             # the low sun of the evening from one side, the shade goes to violet
    'dusk': ((.905, .79, .805), (.59, .48, .65), .40),               # scene 5: the sky glows low on the left
    'gold_back': ((.885, .79, .75), (.69, .56, .62), .0),         # somebody before the bright windows: in the shade, with a bright edge
    'candle': ((.945, .85, .725), (.66, .52, .575), .60),
    'salon': ((.955, .92, .87), (.86, .81, .81))}        # the drawing room of an evening in July: daylight with a little gold in it. (1, .945, .86) made every skin orange: strength of colour 24, on real heads 17


# LOOK 2: hair has to stand apart from skin. On 21 real heads the two lie 34 to 73 apart (dE, half of them 41 to 58); Pierre had 26, Helene 19, Vasili 24, all of one mustard or porcelain. By the first colour of the old palette, so that every drawing of a person follows.
HAIR2 = {'#c6cad6': ['#9ea4b6', '#6a7089', '#464a62', '#26283b'], '#bb9f70': ['#96683f', '#64402b', '#41271d', '#291512'], '#ead7ab': ['#dba850', '#a4713a', '#70492b', '#3f281d'], '#dccda8': ['#c9a35e', '#92693f', '#62432c', '#392419'], '#e9d8b2': ['#d8b678', '#a07a4f', '#6e4f36', '#45301f']}
SHINE2 = {'#f3e2b8': '#dfae74', '#fffaf0': '#f6de9c'}


class Pal(dict):
    """P['skin'] lit, P['skin2'] shadow, P['skin3'] darkest, P['skin_'] the line on that material."""
    def __init__(self, base, light='day', keep_eyes=.30):
        light_ = (LIGHTS2.get(light) if LOOK > 1 and isinstance(light, str) and light in LIGHTS2 else LIGHTS[light]) if isinstance(light, str) else light; lit, sh = light_[:2]; self.light = light
        h = 1 - sum(sh) / max(.01, sum(lit)); self.hard = 0 if light == 'day' else max(0, min(1, (h - .24) / .14)) if len(light_) < 3 or not isinstance(light_[2], (int, float)) else light_[2]    # 0 ordinary light: lit cheek, dark neck. 1 side light: half the cheek and the side of the nose dark
        for k, v in base.items():
            v = list(v) if isinstance(v, (list, tuple)) else [v]
            if LOOK > 1 and k == 'hair': v = HAIR2.get(v[0], v)
            if LOOK > 1 and k == 'skin' and _lab(v[0])[0] > 90: q_ = _lab(v[0]); v = [_hex([90, q_[1] * 1.12, q_[2] * 1.12])] + v[1:]              # nobody is paler than the palest real head
            if LOOK > 1 and k == 'shine': v = [SHINE2.get(v[0], v[0])] + v[1:]
            a = v[0]; b = v[1] if len(v) > 1 and v[1] else shadow_of(a); d = v[2] if len(v) > 2 and v[2] else shadow_of(b, .72, -8, 6)
            e = (keep_eyes if LOOK < 2 else .10) if k.startswith('eye') else 0
            if LOOK > 1 and k == 'lash': a, b, d = (blend(x, '#140a0c', .45) for x in (a, b, d))                     # real upper lids: lightness 17 at the size of a film picture, ours 21 to 30
            if LOOK > 1 and k.startswith('eye') and 'white' in k: a, b, d = (blend(x, '#a99fb0', .22) for x in (a, b, d))      # the white of an eye lies in the shade of the lid
            self[k] = mul(a, lit, e); self[k + '2'] = mul(b, sh, e); self[k + '3'] = mul(d, sh, e)
            if LOOK > 1 and k in ('skin', 'ear', 'face'): self[k + '2'] = near_hue(self[k], self[k + '2']); self[k + '3'] = near_hue(self[k], self[k + '3'], 24, 6)
            l = v[3] if len(v) > 3 else None; self[k + '_'] = mul(l, [max(.45, (x + y) / 2) for x, y in zip(lit, sh)]) if l else blend(self[k + '3'], '#140d16', .62)
        if new('tone') and light in LIGHTS2:
            for k in list(self): self[k] = in_the_light(k, self[k])


# ---- lines -----------------------------------------------------------------------------------------------------------
W = .94            # contour; inner lines take .72 of it


def cline(c, P, col_, w=None, a=.22, b=.30, thin=.18, **k): ink(c, P, w or W, col_, a, b, thin, **k)
def inner(c, P, col_, w=None, a=.45, b=.55, thin=.06, **k): ink(c, P, w or W * .72, col_, a, b, thin, **k)


# ---- eye --------------------------------------------------------------------------------------------------------------
def _mix(A, B, t): return A * (1 - t) + B * t


def _even(P, n=40):
    k = P if isinstance(P, np.ndarray) else line(P, step=.4); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(k, axis=0).T))]); u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, k[:, i]) for i in (0, 1)], 1)


def poly(*Q):
    return polygon(bent(np.concatenate(Q)))


def oval(x, y, rx, ry, rot=0):
    a = np.linspace(0, 2 * np.pi, 56, endpoint=False); X, Y = rx * np.cos(a), ry * np.sin(a); t = math.radians(rot)
    return poly(np.stack([x + X * math.cos(t) - Y * math.sin(t), y + X * math.sin(t) + Y * math.cos(t)], 1))


def clear_eye(c):
    """The eye of 25 December (`ceye`, `deye`): one tapered lid, an iris that is dark above and flat below, a white without colour. With `deye` in close-ups and in profile as well."""
    return new('ceye') and (size_of(c) < 2.6 or new('deye'))


def eye(c, up, lo, iris, P, eye='eye', lash=(.9, 3.0, 3.9, 1.8), wing=(5.5, -1.2), look=(0, 0), open=1.0, low=1.0, fold=6.6, lower=(.42, 1.0), spikes=0, glint=(-.34, -.42, .30, .24), shade=3.4,
        lashcol=None, far=False, wide=0, small=1.0, wet=0, tear=0):
    """up, lo: lids from the inner to the outer corner, in units. iris: x, y, rx, ry. open 1 = as drawn, 0 = shut; low < 1 raises the lower lid.
    wide > 0 lifts the upper lid off the iris (shock); small < 1 shrinks iris and pupil. Returns the lid curves."""
    small_ = new('meye') and size_of(c) < 2.2                                                                         # an eye 70 pixels wide: two tones, a pupil, one glint, no single lashes, one stroke below (20 real eyes in waist shots, 25 December)
    if small_: spikes = 0; wing = (wing[0] * .66, wing[1]); lash = tuple(v * (.86 if SEX == 'w' else 1.12) for v in lash)
    bold = new('beye') and size_of(c) < 2.2                                                                            # the other way round: at this size the ink has to be stronger. Real ones (168114, 168123, 227791, 305764): the iris touches both lids, the band of the lashes is thickest outside and holds the outer corner, one large glint
    if bold: w_ = SEX == 'w'; lash = tuple(v * k_ for v, k_ in zip(lash, (1.10, 1.30, 1.50, 1.70) if w_ else (1.15, 1.30, 1.35, 1.35))) if len(lash) == 4 else tuple(v * 1.35 for v in lash); iris = (iris[0], iris[1], iris[2] * (1.13 if w_ else 1.08), iris[3] * (1.13 if w_ else 1.08)); glint = (glint[0], glint[1], glint[2] * 1.30, glint[3] * 1.30)
    clear = clear_eye(c)                                                                           # 25 December, 4:50: in 22 of 30 looks the eye gave the picture away first: "irises fade away at the bottom, golden flecks, soft brown fans, grey haze". Twenty real frames: the white is as light as the skin (+4) but has no colour (chroma 6 against 16), the rim of the iris is closed below, a fine line says the lower lid
    if clear: spikes = 0; wing = (wing[0] * 1.10, wing[1] - .3); glint = (glint[0], glint[1], .27, .27)
    deep = clear and new('deye')
    if deep:                                                                                                          # the band of the lid thin over the iris, thickest at the outer corner
        q_ = np.interp(np.linspace(0, 1, 7), np.linspace(0, 1, len(lash)), lash); lash = tuple(np.minimum(q_, (1.0, 2.0, 2.7, 3.1, 3.5, 3.8, 3.0) if SEX == 'w' else (1.0, 1.8, 2.3, 2.6, 2.8, 2.8, 1.8))); glint = (glint[0], glint[1], .25, .23)
    U, L = _even(up), _even(lo); lc = lashcol or P['lash']; n = len(U); t = np.linspace(0, 1, n); arch = np.sin(t * np.pi) ** .8
    U = U - np.stack([np.zeros(n), arch * wide], 1)
    shut = L.copy(); shut[:, 1] += arch * .8; M = _mix(shut, U, open)
    Lo = L.copy(); Lo[:, 1] = _mix(M[:, 1] * .5 + L[:, 1] * .5, L[:, 1], low) if low < 1 else L[:, 1]
    white = poly(M, Lo[::-1]); x, y, rx, ry = iris; x += look[0]; y += look[1]; kx, ky = rx * small, ry * small
    if clear: kx *= 1.03 if deep else .92; ky *= 1.10 if deep else 1.; o_ = np.argsort(Lo[:, 0]); d_ = min(float(np.interp(x + s_ * kx * .45, Lo[o_, 0], Lo[o_, 1])) for s_ in (-1, 1)) - (y + ky * 1.0); y += max(-.34 * ky, min(.10 * ky, d_)) if wide < 1 else 0      # it stands on the lower lid
    if open > .12:
        fill(c, white, blend(P[eye + 'white'], P['skin'], .05 if deep else .20) if clear else P[eye + 'white'] if not new('lash') else blend(P[eye + 'white'], P['skin2'], .26))
        with inside(c, white):
            c.drawPath(oval(x, y, kx * 1.05, ky * 1.04), paint(P[eye + 'rim']))
            r_ = (.90, .93) if clear else (.88, .90); c.drawPath(oval(x, y, kx * r_[0], ky * r_[1]), paint(P[eye] if not small_ else blend(P[eye], P[eye + 'dark'], .16)))
            with inside(c, oval(x, y, kx * r_[0], ky * r_[1])):
                if deep: c.drawPath(oval(x, y, kx, ky), paint(blend(P[eye], P[eye + 'dark'], .22)))
                if clear: v_ = float(np.interp(x, M[np.argsort(M[:, 0]), 0], M[np.argsort(M[:, 0]), 1])); h_ = y + ky - v_; fill(c, [(x - kx * 1.1, y - ky * 1.2, 1), (x + kx * 1.1, y - ky * 1.2, 1), (x + kx * 1.1, v_ + h_ * (.60 if deep else .50), 1), (x + kx * .5, v_ + h_ * (.68 if deep else .60), 0), (x - kx * .4, v_ + h_ * (.66 if deep else .56), 0), (x - kx * 1.1, v_ + h_ * (.56 if deep else .44), 1)], P[eye + 'dark'] if not deep else next((h__ for h__ in (blend(P[eye + 'dark'], P[eye + 'pupil'], v__) for v__ in (.62, .72, .82, .92)) if _lab(h__)[0] <= 22), blend(P[eye + 'dark'], P[eye + 'pupil'], .92)))      # the upper half of what is seen of it is dark
                if deep and size_of(c) >= 2.6: c.drawPath(oval(x, y + ky * .74, kx * .50, ky * .24), paint(blend(P[eye], P[eye + 'light'], .75)))      # large: one small light at the lower edge (102, 1383)
                small_ or clear or c.drawPath(oval(x, y + ky * .62, kx * .74, ky * .50), paint(P[eye + 'light']))                     # light gathers below
                fill(c, [(x - kx * 1.1, y - ky * 1.2, True), (x + kx * 1.1, y - ky * 1.2, True), (x + kx * 1.1, y + ky * .02, True), (x + kx * .45, y + ky * .16, False), (x - kx * .4, y + ky * .10, False), (x - kx * 1.1, y - ky * .10, True)], P[eye + 'dark']) if not deep else None
            c.drawPath(oval(x, y + ky * .04, kx * (.46 if small_ else .40), ky * (.48 if small_ else .42)), paint(P[eye + 'pupil']))
            if clear: c.drawPath(oval(x, y + ky * .02, kx * .50, ky * .54), paint(P[eye + 'pupil']))
            s = M + np.stack([np.zeros(n), shade * (.55 + .45 * arch) if not new('white') else shade * (.80 if deep else 1.15) * arch], 1); c.drawPath(poly(M - [0, 4], s[::-1]), paint(P[eye + 'white2'] if not new('white') else blend(P[eye + 'white2'], '#8d8580', .45), .72, 'Multiply'))   # shadow of the lid: LOOK 2 lets it run out at the corners (critics: two equal violet wedges)
            gx, gy, gw, gh = glint
            if clear and gw: gy = (v_ + h_ * .30 - y) / ky
            if gw: c.drawPath(oval(x + gx * kx, y + gy * ky, gw * kx, gh * ky, -14), paint(P['glint']))
            if wet: c.drawPath(oval(x - gx * kx * .9, y + ky * .52, gw * kx * .55, gh * ky * .5), paint(P['glint'], .9))
    d = np.gradient(M, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([d[:, 1], -d[:, 0]], 1); N[N[:, 1] > 0] *= -1
    th = np.interp(t, np.linspace(0, 1, len(lash)), lash) * (.8 + .2 * open); top = M + N * th[:, None]; e = M[-1]; wx, wy = wing; sg = 1 if M[-1][0] > M[0][0] else -1
    tip = np.array([[e[0] + sg * wx, e[1] + wy + (1 - open) * 2.2]]); under = np.array([[e[0] + sg * wx * .25, e[1] + 1.1]])
    c.drawPath(poly(M, under, tip, top[::-1]), paint(lc))
    if deep and SEX == 'w' and open > .3:                                                                             # the outer corner ends in two short points, not in one sweep
        k = n - 6; b0 = Lo[-1] * .35 + M[-1] * .65; c.drawPath(poly(np.array([M[k] + [0, .2], M[-1] + [0, .1], b0 + [sg * wx * .62, 1.9], b0 + [sg * wx * .10, 1.5], M[k] + [0, .9]])), paint(lc))
    for i in range(spikes):
        k = int(n * (.80 - i * .13)); b0, b1 = top[k], top[min(n - 1, k + 4)]; l = wx * (.95 - .16 * i); a = math.radians((-34 - i * 17)); m = np.array([b0[0] + sg * l * math.cos(a) * 1.05, b0[1] + l * math.sin(a)])
        c.drawPath(poly(np.array([b0 + [0, 1.1], (b0 + m) / 2 + [sg * .2, .9], m, (b1 + m) / 2 + [sg * .9, .8], b1 + [0, 1.4]])), paint(lc))
    if bold and open > .3: k = int(n * (.70 if SEX == 'w' else .80)); q_ = Lo[k:]; dn = np.linspace(0, 1, len(q_))[:, None]; c.drawPath(poly(q_ - [0, .25], (q_ + np.concatenate([dn * 0, dn ** 1.3 * (2.3 if SEX == 'w' else 1.5)], 1))[::-1]), paint(lc))
    if lower and clear: i, j = int(.20 * (n - 1)), int(.90 * (n - 1)); ink(c, Lo[i:j + 1] + [0, .35], W * (.74 if SEX == 'w' else .66), blend(lc if isinstance(lc, str) else P['lash'], P['skin_'], .30), .45, .20, .10, weight=0)
    elif lower and small_: i, j = int(.40 * (n - 1)), int(.84 * (n - 1)); ink(c, Lo[i:j + 1] + [0, .6], W * .50, blend(lc if isinstance(lc, str) else P['lash'], P['skin_'], .5), .3, .3, .10, weight=0)
    elif lower and new('lash'):                                                                                        # still 100 and most of its shelf: the lower lid is said by two short strokes a little below the eye, never by a closed line
        for a, b, w_ in ((.34, .48, .56), (.62, .82, .66)): i, j = int(a * (n - 1)), int(b * (n - 1)); ink(c, Lo[i:j + 1] + [0, 1.5], W * w_, blend(lc if isinstance(lc, str) else P['lash'], P['skin_'], .35), .35, .35, .10, weight=0)
    elif lower:
        a, b = lower; i, j = int(a * (n - 1)), int(b * (n - 1)); ink(c, Lo[i:j + 1], W * .62, lc, .7, .12, .06, weight=0)
    if fold:
        g = _mix(M, U, .55) - np.stack([np.zeros(n), fold * (.60 + .40 * arch)], 1); ink(c, g[int(n * .10):int(n * .97)], W * .60, P['skin_'], .5, .4, .05, weight=0)
    return M, Lo


def nosemark(c, top, tip, u, S2, line_, woman, turn=0):
    """LOOK 2, 'mark': the nose as real adults have it (still 100, and 095 097 098 099 of the same shelf): ONE flat shadow beside the ridge, no line at all, and a dot for the nostril. Height .11 of the head, width .038.
    top: a point on the ridge, tip: the tip, u: size of the underside in units. turn: 0 front view, 1 three-quarter view (there the tip keeps a short stroke, because it stands out from the cheek)."""
    (ax, ay), (tx, ty) = top, tip; k = u / 10
    fill(c, [(ax, ay, 1), ((ax + tx) / 2 - .2 * k, (ay + ty) / 2, 0), (tx, ty, 1), (tx + 4.2 * k, ty + 4.0 * k, 1), (tx + 7.6 * k, ty + 1.2 * k, 1), (ax + (tx - ax) * .62 + 5.4 * k, ay + (ty - ay) * .62, 0)], S2)
    if turn: inner(c, [(ax + (tx - ax) * .72, ay + (ty - ay) * .72, 0), (tx + .1, ty - 1.2 * k, 0), (tx + .5 * k, ty + .7 * k, 0)], line_, .70, .75, .25, .05)
    x, y = tx + (10.6 if turn else 9.4) * k, ty + 2.9 * k; inner(c, [(x - .9 * k, y + .35 * k, 0), (x + .9 * k, y - .25 * k, 0)], line_, .62, .3, .3, .3)


def socket(c, U, S2, sg):
    """LOOK 2, 'lash': the small flat shade between the inner corner of the eye and the brow. U: the upper lid from the inner corner; sg: 1 if the eye runs to the right."""
    x, y = U[0][0], U[0][1]; fill(c, [(x + sg * .6, y - 3.0, 1), (x + sg * 1.4, y - 7.6, 0), (x + sg * 6.4, y - 10.6, 1), (x + sg * 11.4, y - 11.0, 1), (x + sg * 7.0, y - 7.4, 0)], S2)


def size_of(c):
    """How large the head is drawn: 2.75 = portrait, about 1.4 = from the waist up."""
    import pen; m = c.getTotalMatrix(); return abs(m.getScaleX() * m.getScaleY() - m.getSkewX() * m.getSkewY()) ** .5 / pen.BASE


def shutmouth(c, m, kind, P, line_, woman):
    """LOOK 2, 'mark': a shut mouth is two short strokes at the corners and a dab of shadow under the lip (still 100). Men keep more of the line, thin in the middle."""
    a, b, d = dict(shut=(0, 0, 0), still=(1, 1, 0), smile=(-6, -13, 5), frown=(7, 10, -3), grit=(2, 1, -2))[kind]; r = (.40 if woman else .43) if new('mgap') else .24 if woman else .40; dark = blend(line_, P['skin_'], .3)
    if new('mid') and size_of(c) < 2.2:                                                                                     # from the waist up, two dashes and a dab are three specks (critics: 6 of 14 looks): one stroke, and a short one below
        ink(c, m(f'.06,{a} .26,{a * .3 + d * .8 - 1:.1f} .50,{d} .74,{b * .3 + d * .8 - 1:.1f} .94,{b}'), 1.25, dark, .10, .14, .42, weight=0); v = 32 if woman else 38; ink(c, m(f'.38,{v} .50,{v + 3} .64,{v}'), 1.0, blend(P['skin_'], P['skin2'], .45), .25, .3, .3, weight=0); return
    ink(c, m(f'0,{a} {r * .5:.2f},{a * .35 + d * .5} {r},{d}'), 1.0 if woman else 1.05, dark, .18, .55, .10, weight=0); ink(c, m(f'{1 - r},{d} {1 - r * .5:.2f},{b * .35 + d * .5} 1,{b}'), 1.0 if woman else 1.05, dark, .55, .18, .10, weight=0)
    v = 34 if woman else 40; fill(c, m(f'.34,{v}! .50,{v - 3} .70,{v - 1}! .62,{v + 11} .50,{v + 14} .40,{v + 10}!'), P['skin2'])


def eye_plain(c, up, lo, iris, P, eye='eye', lash=(.9, 3.0, 3.9, 1.8), wing=(5.5, -1.2), look=(0, 0), open=1.0, low=1.0, fold=6.6, lower=(.42, 1.0), spikes=0, glint=(-.34, -.42, .30, .24), shade=3.4,
        lashcol=None, far=False, wide=0, small=1.0, wet=0, tear=0):
    """The eye of finished series, after 24 real ones at the same size (headwall.py, box -.20,.36,.44,.68). What ours had and none of them has: a cat's-eye wing, a coloured lid, a closed lower line, an iris in glass segments.
    The lid is one thick band, flat over the iris, thickest behind it; it goes past the corner, ends blunt and hangs a little down over it. The lower line is short and lighter. The iris has two tones, the pupil grows out of the dark one, and the lid lies on it."""
    U, L = _even(up), _even(lo); lc = lashcol or P['lash']; n = len(U); t = np.linspace(0, 1, n); arch = np.sin(t * np.pi) ** .8; sg = 1 if U[-1][0] > U[0][0] else -1
    ch = U[0] + (U[-1] - U[0]) * t[:, None]; top_ = U[:, 1].min(); flat = np.clip((t - .26) / .10, 0, 1) * np.clip((.80 - t) / .12, 0, 1); U = U.copy(); U[:, 1] += (top_ + .55 - U[:, 1]) * flat * .45                    # flat over the iris
    U = U - np.stack([np.zeros(n), arch * wide], 1); shut = L.copy(); shut[:, 1] += arch * .8; M = _mix(shut, U, open)
    Lo = L.copy(); Lo[:, 1] = _mix(M[:, 1] * .5 + L[:, 1] * .5, L[:, 1], low) if low < 1 else L[:, 1]
    white = poly(M, Lo[::-1]); x, y, rx, ry = iris; x += look[0]; y += look[1]; kx, ky = rx * small, ry * small * 1.02; h = float(np.max(Lo[:, 1] - M[:, 1])); big = abs(U[-1][0] - U[0][0])
    if open > .12:
        fill(c, white, P[eye + 'white'])
        with inside(c, white):
            c.drawPath(oval(x, y, kx, ky), paint(P[eye + 'rim'])); I = oval(x, y, kx * .90, ky * .92); low_ = blend(P[eye], P[eye + 'dark'], .34); c.drawPath(I, paint(low_)); dk = blend(P[eye + 'dark'], P[eye + 'pupil'], .50)            # real irises: lightness 28 above, 44 below; ours 33 and 65
            with inside(c, I):
                c.drawPath(oval(x, y + ky * .74, kx * .66, ky * .34), paint(blend(low_, P[eye + 'light'], .38)))                       # a little light below, no bowl
                fill(c, [(x - kx * 1.1, y - ky * 1.2, True), (x + kx * 1.1, y - ky * 1.2, True), (x + kx * 1.05, y - ky * .06, True), (x + kx * .50, y + ky * .02, False), (x, y + ky * .10, False), (x - kx * .50, y + ky * .02, False), (x - kx * 1.05, y - ky * .06, True)], dk)
                c.drawPath(oval(x, y + ky * .10, kx * .40, ky * .40), paint(P[eye + 'pupil']))
            s = M + np.stack([np.zeros(n), (shade * 1.45) * (.62 + .38 * arch)], 1); c.drawPath(poly(M - [0, 4], s[::-1]), paint(P[eye + 'white2'], .80, 'Multiply'))
            gx, gy, gw, gh = glint
            if gw: r = kx * .30; gy_ = max(y - ky * .40, float(np.interp((x - kx * .36) * sg, M[:, 0] * sg, M[:, 1])) + r * .85); c.drawPath(oval(x - kx * .36, gy_, r, r * 1.06), paint(P['glint'])); c.drawPath(oval(x + kx * .40, y + ky * .44, r * .40, r * .40), paint(P['glint'], .75))
            if wet: c.drawPath(oval(x + kx * .30, y + ky * .52, kx * .17, ky * .12), paint(P['glint'], .9))
    d = np.gradient(M, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([d[:, 1], -d[:, 0]], 1); N[N[:, 1] > 0] *= -1
    W_ = max(lash); prof = (.10, .34, .66, .84, 1.0, .62); th = np.interp(t, (0, .16, .38, .62, .84, 1), prof) * W_ * .86 * (.80 + .20 * open); top = M + N * th[:, None]; e = M[-1]; out = min(3.6, .10 * big)
    wing_ = 1.0 if W_ > 6.6 else .62; end = np.array([[e[0] + sg * out * 1.05 * wing_, e[1] - .4], [e[0] + sg * out * .55 * wing_, e[1] - .2], [e[0] + sg * out * 1.35 * wing_, e[1] + min(2.4, h * .13)], [e[0] + sg * .1, e[1] + .3]])[::-1]; k = int(n * .84); q_ = Lo[k:]; dn = np.linspace(0, 1, len(q_))[:, None]; c.drawPath(poly(M, end, (top + [sg * .5, 0])[::-1]), paint(lc))      # the band runs past the corner and ends in one blunt point, a little lower
    if open > .3: c.drawPath(poly(q_ - [0, .2], (q_ + np.concatenate([dn * 0, dn ** 1.5 * 1.5], 1))[::-1]), paint(lc))                                                               # and holds the corner of the lower lid
    if lower: a, b = (.46, .86) if not far else (.40, .82); i, j = int(a * (n - 1)), int(b * (n - 1)); ink(c, Lo[i:j + 1], W * .60, blend(lc if isinstance(lc, str) else P['lash'], P['skin_'], .45), .45, .30, .05, weight=0)
    if fold: g = _mix(M, U, .55) - np.stack([np.zeros(n), (th * .85 + fold * .42) * (.72 + .28 * arch)], 1); ink(c, g[int(n * .20):int(n * .84)], W * .56, P['skin_'], .5, .5, .05, weight=0)
    return M, Lo


def calm_brow(P, long=0):
    """Arch of a real brow: .06 to .11 of its length (men .098, women .081 in the middle), ours .15 to .22; women's were a third too short. The inner end stays, the arch sinks to half, the outer end goes on."""
    k = [list(p) for p in row(P)]; a, b = k[0], k[-1]; L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1; out = []
    for x, y, q_ in k:
        t = ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / L ** 2; cy = a[1] + (b[1] - a[1]) * t; out.append([a[0] + (x - a[0]) * (1 + long), cy + (y - cy) * .52, q_])
    return out


BROWK, BROWY = float(os.environ.get('BOA_BROWK', 1)), float(os.environ.get('BOA_BROWY', 0))           # men's brows, an experiment: how much thicker, how much lower (units of the head, 236)


def brow(c, P, prof, colour, thick=False):
    """A brow is one shape: prof = thickness from the inner to the outer end. Never thicker than .014 of the head, as on the kept stills, unless the person's M says so (thick)."""
    k = min(1, 3.3 / max(prof)) if not thick else 1; prof = [v * k for v in prof]
    if new('beye') and size_of(c) < 2.2: prof = [v * (1.34 if SEX == 'm' else 1.16) for v in prof]
    if SEX == 'm' and LOOK > 1 and (BROWK != 1 or BROWY): prof = [v * BROWK * w_ for v, w_ in zip(np.interp(np.linspace(0, 1, 5), np.linspace(0, 1, len(prof)), prof), (.82, 1.12, 1.0, .72, .30))]; P = [(x, y + BROWY, k_) for x, y, k_ in P]
    if new('brow'): prof = [prof[0] * .42, *np.interp((.18, .42, .68), np.linspace(0, 1, len(prof)), prof).tolist(), prof[-1]]             # the pen sets down lightly at the inner end: no cut-off bar
    s = _even(P, 50); d = np.gradient(s, axis=0); d /= np.hypot(*d.T)[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1); h = np.interp(np.linspace(0, 1, 50), np.linspace(0, 1, len(prof)), prof)[:, None] / 2
    c.drawPath(poly(s + N * h, (s - N * h)[::-1]), paint(colour))


def neck_shade(c, T, S2, SL, pit=(25, 206), side=True):
    """LOOK 2: the shadow of the head on a bare neck, three-quarter view, inside the neck. Straight slanting edge under the jaw, then a tooth down along the muscle that runs from behind the ear to the pit of the throat; the hollow behind it is dark, the front of the neck and the muscle stay lit. (Critics on ours, 14 of 21: a column without anatomy. A bowl-shaped shadow makes every neck a pipe.)
    T: turns points with the head. pit: pit of the throat."""
    x, y = pit; P = [(*T(-60, 90), 1), (*T(-15, 146), 1), (*T(9, 155), 0), (*T(38, 163), 1), (x + 4, y - 9, 1), (x + 19, y - 21, 0), (x + 38, y - 17, 1)]
    P += [(x + 60, y - 5, 0), (x + 102, y + 14, 0), (x + 142, y + 33, 0), (x + 163, y + 58, 0), (x + 177, y + 124, 1), (x + 230, y + 124, 1)] if side else [(x + 60, y - 9, 1), (x + 120, y - 9, 1)]
    fill(c, P + [(x + 215, y - 60, 1), (*T(120, 20), 1), (*T(0, 60), 1)], S2)


def _s(v): v = np.clip(v, 0, 1); return v * v * (3 - 2 * v)


def _bust34(q):
    """Women, three-quarter view. Wall of 16 real necks beside ours (24 December, 20:38): real necks .31 of the head wide and nearly straight, the shoulders begin .10 to .23 below the chin; ours pinched to .22 and poured into bottle shoulders (blind critics, 7 pictures of 7)."""
    x, y = q[:, 0], q[:, 1]; k = 1 + .19 * _s((y - 112) / 22) * (1 - _s((y - 186) / 34))
    return np.stack([34 + (x - 34) * k, y - 15 * _s((y - 150) / 40) - 9 * _s((abs(x - 34) - 40) / 75) * _s((y - 170) / 30) * (1 - _s((y - 290) / 110))], 1)


class bust:
    """with bust(): the body of a woman with a shorter, stronger neck and higher shoulders (LOOK 2 only)."""
    def __enter__(self): import pen; self.was, pen.WARP = pen.WARP, _bust34 if LOOK > 1 else None
    def __exit__(self, *_): import pen; pen.WARP = self.was


def pearls(c, K, n, r, P, seed=1, light=None, wrap=0):
    """A string of pearls as a hand draws it: no two of the same size or distance, the ring stays open, the light sits on some of them only. K: points along the string. wrap: the string goes round a neck; degrees at which its ends disappear: toward them the pearls stand closer, overlap and get smaller (critics on Anna, 24 December: "a stiff, shallow curve", three of three)."""
    R = __import__('random').Random(seed); S = np.r_[0, np.cumsum(np.hypot(*np.diff(np.asarray(K)[:, :2], axis=0).T))]; T = np.cumsum([0] + [R.uniform(.80, 1.20) for _ in range(n)]); T = (T[:-1] + T[1:]) / 2 / T[-1]; z = np.radians(wrap) * (2 * T - 1); T = ((np.sin(z) / math.sin(math.radians(wrap)) + 1) / 2 if wrap else T) * S[-1]; order = sorted(range(n), key=lambda i: -abs(z[i]))          # the ones farthest round first, the front ones lie over them
    for i in order:
        t = T[i]; x, y = np.interp(t, S, K[:, 0]), np.interp(t, S, K[:, 1]); q = r * R.uniform(.86, 1.10) * (.66 + .34 * math.cos(z[i])); a0 = R.uniform(0, 6.28); w = np.linspace(a0, a0 + R.uniform(4.7, 5.7), 26); c.drawPath(oval(x, y, q, q * R.uniform(.92, 1.04)), paint(P['pearl2'])); c.drawPath(oval(x - q * .24, y - q * .24, q * .70, q * .68), paint(P['pearl']))
        ink(c, np.stack([x + q * np.cos(w), y + q * np.sin(w)], 1), W * .62, P['pearl_'], .25, .35, .2, weight=.2)
        if light and R.random() < .4: c.drawPath(oval(x - q * .34, y - q * .38, q * .24, q * .22), paint(light))


def neck_lines(c, SL, pit=(25, 206)): x, y = pit; inner(c, [(x + 22, y - 52, 0), (x + 14, y - 28, 0), (x - 1, y + 4, 0)], SL, W * .66, .75, .5)


eye_old = eye
if new('eye'): eye = eye_plain


def ear(c, box, P, lean=0, lit=True, flip=False):
    """An ear seen from the side: outer rim, inner rim, fold, one dark hollow. box in units: x0, y0, x1, y1."""
    x0, y0, x1, y1 = box; g = lambda s: [(x0 + (1 - u if flip else u) * (x1 - x0) + lean * (1 - v), y0 + v * (y1 - y0), k) for u, v, k in row(s)]
    O_ = g("0.10,0.40 0.08,0.16 0.34,0.01 0.72,0.03 0.99,0.24 0.96,0.52 0.74,0.76 0.52,0.95 0.30,1.0 0.12,0.90"); fill(c, O_ + g("-0.1,0.90! -0.1,0.40!"), P['skin'] if lit else P['skin2'])
    S_ = P['skin2'] if lit else P['skin3']
    fill(c, g("0.24,0.38! 0.36,0.22 0.58,0.17 0.80,0.30 0.82,0.48! 0.70,0.36 0.56,0.34 0.46,0.44! 0.58,0.52 0.50,0.68 0.32,0.78! 0.36,0.64 0.26,0.56!"), S_); fill(c, g("0.96,0.40! 0.94,0.54 0.74,0.76 0.52,0.95! 0.62,0.74 0.82,0.58!"), S_)
    cline(c, O_, P['skin_'], None, .12, .25); inner(c, g("0.20,0.44 0.28,0.24 0.54,0.13 0.80,0.25 0.85,0.46 0.74,0.62"), P['skin_'], None, .2, .5); inner(c, g("0.42,0.42 0.56,0.34 0.64,0.48 0.54,0.66 0.36,0.76"), P['skin_'], None, .5, .4); inner(c, g("0.12,0.52 0.26,0.57 0.24,0.68 0.12,0.72"), P['skin_'], None, .3, .4)


class posed:
    """with posed(c, angle, at, dx, dy): the head (or the body) leans round a point. Angles in degrees, clockwise."""
    def __init__(self, c, angle, at, dx=0, dy=0): self.c, self.k = c, (angle, at, dx, dy)
    def __enter__(self): a, (x, y), dx, dy = self.k; self.c.save(); self.c.translate(x + dx, y + dy); self.c.rotate(a); self.c.translate(-x, -y)
    def __exit__(self, *_): self.c.restore()


def turn(pt, angle, at, dx=0, dy=0):
    """Where a point of the leaning head lies."""
    t = math.radians(angle); x, y = pt[0] - at[0], pt[1] - at[1]; return (at[0] + dx + x * math.cos(t) - y * math.sin(t), at[1] + dy + x * math.sin(t) + y * math.cos(t))


# ---- photography --------------------------------------------------------------------------------------------------------
def arr(s):
    im = s.makeImageSnapshot() if hasattr(s, 'makeImageSnapshot') else s
    return im.toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType).astype(np.float32) / 255


def straight(s): return (s.makeImageSnapshot() if hasattr(s, 'makeImageSnapshot') else s).toarray(colorType=skia.kBGRA_8888_ColorType).astype(np.float32) / 255      # colours not multiplied; the outdoor pictures were tuned with it


def soft(a, sigma):
    """A wide blur, cheaply: at a small size."""
    import cv2
    if sigma < 6: return cv2.GaussianBlur(a, (0, 0), sigma)
    k = 4 if sigma < 24 else 8; h, w = a.shape[:2]; s = cv2.resize(a, (w // k, h // k), interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(s, (0, 0), sigma / k), (w, h), interpolation=cv2.INTER_LINEAR)


def over(back, fore):
    a = fore[..., 3:]; o = back.copy(); o[..., :3] = back[..., :3] * (1 - a) + fore[..., :3]; return o           # fore is premultiplied


def photo(bg, cel, out=(1280, 720), rim=None, wrap=.0, para=None, glow=.16, grain=.012, seed=1, soften=.55, curve=.06, tint=None):
    """The last station: ground and cel become one photograph.
    rim: (dx, dy, colour, strength) light along one edge of the figure. para: list of (x0,y0,x1,y1, colour, strength, mode). glow: diffusion. All in the size of the drawing."""
    import cv2
    h, w = bg.shape[:2]; img = bg[..., :3].copy(); cel = cel.copy(); A = cel[..., 3:]
    if rim:
        dx, dy, colour, k = rim; M = np.float32([[1, 0, dx], [0, 1, dy]]); off = cv2.warpAffine(cel[..., 3], M, (w, h)); e = (cv2.GaussianBlur(np.clip(cel[..., 3] - off, 0, 1), (0, 0), 1.1) * np.clip(cel[..., 3] * 1.0, 0, 1))[..., None]      # soft, so that it never breaks into dashes
        cb = np.array(rgb(colour)[::-1], np.float32) / 255; cel[..., :3] = 1 - (1 - cel[..., :3]) * (1 - cb * e * k); cel[..., :3] *= np.where(A > 0, 1, 0)
    if wrap: cel[..., :3] += soft(img, 26) * wrap * soft(1 - A, 14)[..., None] * A if A.ndim == 3 and soft(1 - A, 14).ndim == 2 else soft(img, 26) * wrap * soft(1 - A, 14) * A
    img = img * (1 - A) + cel[..., :3]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for x0, y0, x1, y1, colour, k, mode in (para or ()):
        t = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1); t = (t * t * (3 - 2 * t))[..., None] * k; cb = np.array(rgb(colour)[::-1], np.float32) / 255
        img = img * (1 - t + cb * t) if mode == 'mul' else 1 - (1 - img) * (1 - cb * t)
    if glow:
        b = np.clip(img, 0, 1); hi = np.clip(b - .42, 0, 1) * 1.6; g = soft(hi, 14) * .55 + soft(hi, 46) * .6; img = 1 - (1 - b) * (1 - np.clip(g, 0, 1) * glow * 2.2)
    if curve: img = np.clip(img, 0, 1); img = img * (1 - curve) + (img * img * (3 - 2 * img)) * curve
    if tint: cb = np.array(rgb(tint)[::-1], np.float32) / 255; img = img * (.88 + .12 * cb * 1.4)
    if out and (w, h) != tuple(out): img = cv2.resize(img, out, interpolation=cv2.INTER_AREA)
    if soften: img = cv2.GaussianBlur(img, (0, 0), soften)
    if grain:
        r = np.random.RandomState(seed); n = r.randn(img.shape[0], img.shape[1], 1).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), .7)[..., None] * 1.7; img = img + n * grain
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)
