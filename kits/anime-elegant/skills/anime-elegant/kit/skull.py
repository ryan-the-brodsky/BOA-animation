"""skull.py: a head built from the skull outwards, three-quarter view (looking left) and from the front. ladies.py and gentlemen.py are made with it, and so is everybody of a film whom `person` makes.

    who = dict(M=..., hair=[mass, mass, ...], cast=..., loose=(...), ...)     a person is numbers and groups of hair, no code. ladies.SHE and gentlemen.HE are whole ones
    person('anna', other(SHE, M=dict(mouth=...), hair=[...]), dict(LADY, hair=[...]), age=50)      a person of your own: the file cast/anna.py is this one line (ladies.person, gentlemen.person). Only what is different is said
    head(c, P, who, look=, open=, mouth=, brow=, sway=)                       draws the head, large or small

Numbers are thousandths of the head, as in face34.py and facefront.py: 0 the top of the hair, 1000 the chin.
A MASS of hair is dict(groups=[...]): everything that lies in one direction from the parting, from below to above. behind=True: it lies behind face and neck. A GROUP is
    (spine from the root to the tip, full width along it, how far its shadow falls on what lies below, where the light crosses its two edges or None, how it ends: a key of ENDS, and if it turns away from the light: where its shade begins on the two edges)
The root lies in the parting or under another group. Never two neighbours alike: 10 to 30 wide for a lock that got loose, 40 to 70 for a middle one, 90 to 150 for a wide one, and three or four on a side.
COMBS, comb='...' of a mass: 'blades' (what everybody gets): few large locks, at most one line in each, one long light and one short; 'few' has twice as many lines and lights; 'combed' and 'smooth' many fine lines, for black or dark blue hair, where one hardly sees them; 'wild' short and uncombed; 'locks' three to five large locks beside a bald skull, one flat shade for all.

What blind judges paid for (+4.3 / +3.1, with the comb 'few'; decisions.md), and what this file therefore does by itself: features that turn with the skull, the far eye two thirds of the near one, an outline that breaks at brow, socket and cheekbone; planes in half tones instead of an empty cheek;
hair in few large locks out of one parting, one line of the skull over both halves; ONE shade over everything that turns away from the light, its edge in long teeth along the hair. That last step was the largest. What lost: many even comb lines ("ruled, engraved"), a light with teeth ("pasted zigzag"), a cluster of fine lights ("airbrush"), a hair patch with a soft edge.
rulers/headcheck.py asks every portrait of a film."""
import functools
from parts import *
from parts import _even
import small as SM

ENDS = {      # how a wide group ends: (place across, -.5 to .5 | where its tip lies along the spine | half its width | how far it turns out, units). 0 one tip, 1 to 3 three or four of different length; 'thick...' two blunt ones, for short wild hair: with slim ones it became a thatched roof; 'tied' it runs under something, a ribbon, a knot, an ear: no tip at all
    0: ((0., 1., .5, 0.),), 'tied': ((0., 1., .5, 0.),), 1: ((-.36, .80, .17, -3.), (-.14, 1., .22, 0.), (.12, .90, .20, 1.), (.36, .72, .17, 4.)), 2: ((-.30, .88, .23, -2.), (.02, 1., .22, 1.), (.33, .77, .19, 5.)), 3: ((-.27, 1., .25, 0.), (.12, .86, .22, 2.), (.37, .94, .15, 5.)),
    'thick': ((-.22, 1., .31, -2.), (.25, .82, .27, 4.)), 'thick2': ((-.06, 1., .42, 0.), (.33, .72, .20, 5.)), 'thick3': ((-.30, .80, .24, -4.), (.08, 1., .34, 1.))}
JAW = dict(man=.62, woman=.88, old=.66)                                    # how far the line of the jaw goes from the chin towards the ear. A pale face before a pale neck needs a longer one, very thin
BAND = 0, 0, 7, 19, 26, 22, 0                                               # how far the shade of the neck reaches into the face along the jaw, from the chin to the lobe of the ear, thousandths: it begins and ends in a point. A flat lid under the ear is what nobody draws
PALE = dict(man=.34, woman=.42, old=.50)                                   # how much of its strength a larger shade on cheek and jaw keeps (`cheek`): a dark patch with a hard upper edge at the ear is a mask


def other(who, **own):
    """The next person: the same head with these numbers instead. M is laid over the old one, everything else takes its place."""
    return dict(who, **{**own, 'M': dict(who['M'], **own.get('M', {}))})


def person(name, who, base, module, **body):
    """Somebody of your own, from head to foot -> M, BASE, draw, posed, behind: all that a file in cast/ has to hold. body: age, height, kg, build ... (people.py); what is left out is that of the lady or the gentleman"""
    import figures as F, people, tube
    first = getattr(module, 'LADY', None) or module.GENTLEMAN; mixed = lambda a, u: [blend(p, q_, u) for p, q_ in zip(a, (*a[1:], a[-1]))]
    if base['hair'] != first['hair'] and base['shine'] == first['shine']: base = dict(base, shine=[blend(base['hair'][0], '#fff1de', .40)])      # what goes with a colour goes with it by itself: the light on the hair, the collar of a coat
    if 'coat' in base and base['coat'] != first['coat'] and base['collar'] == first['collar']: base = dict(base, collar=mixed(base['coat'], .62))
    kind = 'lady' if who['M']['lips'] else 'gentleman'; people.PEOPLE[name] = dict(people.PEOPLE[kind], **body); tube.MODEL[name] = who['M']; head_ = functools.partial(module.head, who=who)
    return who['M'], base, functools.partial(module.draw, who=who, base=base), functools.partial(getattr(F, kind), head=head_), getattr(F, kind + '_from_behind')


def person_front(name, who, module):
    """The same person from the front -> M, BASE, draw, for cast/NAME_front.py"""
    import importlib
    base = importlib.import_module(name).BASE; return who['M'], base, functools.partial(module.draw_front, who=who, base=base)


def _cached(f): return functools.lru_cache(4096)(f)


# ---- hair ----------------------------------------------------------------------------------------------------------------------
def untangled(E):
    """The inner edge of a curl crosses itself and makes a small loop in the middle. It turns round where it crosses, and has as many points as before"""
    E, i = E.copy(), 0
    while i < len(E) - 3:
        r, q, s = E[i + 1] - E[i], E[i + 2:-1] - E[i], E[i + 3:] - E[i + 2:-1]; k = r[0] * s[:, 1] - r[1] * s[:, 0]; k = np.where(np.abs(k) < 1e-9, np.nan, k); hit = np.flatnonzero((np.abs((q[:, 0] * s[:, 1] - q[:, 1] * s[:, 0]) / k - .5) < .5001) & (np.abs((q[:, 0] * r[1] - q[:, 1] * r[0]) / k - .5) < .5001))
        if len(hit): j = i + 2 + int(hit[-1]); E[i + 1:j + 1] = E[i] + r * float((q[hit[-1], 0] * s[hit[-1], 1] - q[hit[-1], 1] * s[hit[-1], 0]) / k[hit[-1]]); i = j
        i += 1
    return E


@_cached
def lock(spine, width, sway=0., at=-50., tied=False, n=72):
    """One group -> (outline, one edge, the other, spine), in units. sway: how far the tips stand beside their place"""
    r = row(spine); m = len(r) - 1; r = [(x * .236 + at + sway * (i / m) ** 1.6, y * .236 - 98, 0) for i, (x, y, _) in enumerate(r)]; z = _even(r, n); d = np.gradient(z, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1)
    u = np.linspace(0, 1, n); w = np.interp(u, np.linspace(0, 1, len(width)), width); k = np.hanning(17); k /= k.sum(); w = np.convolve(np.pad(w, 8, mode='edge'), k, 'valid') * (np.clip((1 - u) / .10, 0, 1) ** .8 if not tied else 1); h = w * .118
    e1, e2 = (untangled(z + s * N * h[:, None]) for s in (1, -1)); return np.vstack([e1, e2[::-1]]), e1, e2, z


@_cached
def strands(spine, width, sway=0., ends=0, at=-50.):
    """A wide group ends in tips of different length -> its strands (outline, edge, edge), one mass at the root"""
    O_, a, b, z = lock(spine, width, sway, at, ends == 'tied'); e_ = ENDS[ends]
    if len(e_) == 1: return ((O_, a, b),)
    n = len(z); u = np.linspace(0, 1, n); N = b - a; N /= np.maximum(1e-6, np.hypot(*N.T))[:, None]; N[-6:] = N[-6]; w = width; pk = int(np.argmax(w)); top = max(w); prof = [v if i <= pk else max(v, top * (1 - .42 * (i - pk) / max(1, len(w) - 1 - pk))) for i, v in enumerate(w)]; E = np.interp(u, np.linspace(0, 1, len(w)), prof) * .236; k = np.hanning(15); k /= k.sum(); E = np.convolve(np.pad(E, 7, mode='edge'), k, 'valid'); R = []
    for p, end, hw, out in e_:
        v = np.linspace(0, end, n); x = v / end; along = lambda Q: np.stack([np.interp(v, u, Q[:, i]) for i in (0, 1)], 1); m = along(z) + along(N) * (p * np.interp(v, u, E) + out * np.clip((x - .5) / .5, 0, 1) ** 2)[:, None]; d = np.gradient(m, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]
        h = (hw * np.interp(v, u, E) * np.clip(1 - np.clip((x - .52) / .48, 0, 1) ** 1.35, 0, 1))[:, None]; M_ = np.stack([-d[:, 1], d[:, 0]], 1); R.append((np.vstack([m + M_ * h, (m - M_ * h)[::-1]]), m + M_ * h, m - M_ * h))
    return tuple(R)


def one(*P):
    """Several shapes as one path"""
    o = P[0]
    for p in P[1:]: o = skia.Op(o, p, skia.PathOp.kUnion_PathOp) or o
    return o


@_cached
def ground(G, sway=0., at=-50., long=.72, tight=1.6, close=15):
    """The dark between the groups of a mass, made out of the groups: their bodies without the tips, small gaps closed, a little smaller than they are. So it always lies inside their outline"""
    S = 3; X0, Y0, w, h = -260, -240, 620, 760; im = np.zeros((h * S, w * S), np.uint8)
    import cv2
    for sp, wd, _, _, e, *_ in G:
        _, a, b, z = lock(sp, wd, sway, at, e == 'tied'); n = max(4, int(len(a) * (long if e != 'tied' else 1))); cv2.fillPoly(im, [np.round((np.vstack([a[:n], b[:n][::-1]]) - (X0, Y0)) * S * 16).astype(np.int32)], 255, shift=4)
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * S) + 1,) * 2); im = cv2.erode(cv2.morphologyEx(im, cv2.MORPH_CLOSE, disc(close)), disc(tight)); C = [c[:, 0] / S + (X0, Y0) for c in cv2.findContours(im, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0] if len(c) > 40]
    k = np.hanning(9); k /= k.sum(); C = [np.stack([np.convolve(np.pad(c[:, i], 4, mode='wrap'), k, 'valid') for i in (0, 1)], 1) for c in C]; return tuple(C)


def _way(a, b): n = len(a) - 1; return lambda p, t0, t1: np.array([a[int(t * n)] * (1 - p) + b[int(t * n)] * p for t in np.linspace(max(0, t0), min(1, t1), 28)])


def combed(c, P, a, b, lit, r, ln, fine):
    """What the comb left: a few long lines of very different length from the root, and the light as a cluster of slim spindles on the same way, wide apart at the edges, together in the middle"""
    wide = float(np.max(np.hypot(*(b - a).T))); way = _way(a, b)
    if wide < 13: return
    if lit:
        H = blend(P['hair'], P['shine'], .34)
        for p, h in ((.18, .05), (.27, .10), (.33, .15), (.40, .09), (.47, .17), (.55, .12), (.62, .06), (.74, .08), (.80, .04))[::1 if fine else 2]: t0 = lit[0] + (lit[1] - lit[0]) * p; ink(c, way(p, t0 - h * .5 * r.uniform(.8, 1.1), t0 + h * .6 * r.uniform(.7, 1.2)), wide * (.085 if fine else .12) * r.uniform(.7, 1.25), H, .5, .5, .02, weight=0, wob=0)
    p = r.uniform(.12, .24) if fine else r.uniform(.30, .45)
    while p < .92: t0 = r.choice((.03, .05, .16, .30)); ink(c, way(p, t0, t0 + r.uniform(.16, .52)), W * r.uniform(.40, .66), ln, .25, .7, .04, weight=0); p += r.choice((.17, .24, .31, .38)) if fine else r.uniform(.34, .5)


def smooth(c, P, a, b, lit, r, ln, fine):
    """Hair that is drawn tight: one band of a few broad spindles that grow together in the middle. Eleven even thin lines read as scratched"""
    wide = float(np.max(np.hypot(*(b - a).T))); way = _way(a, b)
    if wide < 7: return
    if lit:
        H = blend(P['hair'], P['shine'], .52)
        for p, h, f_ in ((.12, .07, .5), (.22, .16, .9), (.31, .25, 1.7), (.39, .31, 2.3), (.47, .27, 2.1), (.55, .33, 2.4), (.63, .24, 1.8), (.72, .15, .9), (.84, .07, .5))[0 if fine else 1::1 if fine else 2]: t0 = lit[0] + (lit[1] - lit[0]) * p; ink(c, way(p, t0 - h * .5 * r.uniform(.8, 1.1), t0 + h * .5 * r.uniform(.8, 1.2)), max(.46, wide * (.036 if fine else .055) * f_ * r.uniform(.8, 1.2)), H, .5, .5, .02, weight=0, wob=0)
    for p, t0, l in (((.15, .02, .42), (.30, .12, .50), (.52, .03, .26), (.70, .22, .56), (.86, .05, .38)) if fine else ((.34, .05, .55), (.68, .16, .5))) if wide > 15 else ((.48, .08, .6),): p += r.uniform(-.04, .04); ink(c, way(p, t0, t0 + l * r.uniform(.8, 1.1)), W * r.uniform(.40, .62), ln, .3, .7, .04, weight=0)


def wild(c, P, a, b, lit, r, ln, fine):
    """Nobody combs it: one or two long lines in a group, the light as four broad strokes"""
    wide = float(np.max(np.hypot(*(b - a).T))); way = _way(a, b)
    if wide < 13: return
    if lit:
        for p, h in ((.24, .13), (.38, .20), (.52, .15), (.72, .09)): t0 = lit[0] + (lit[1] - lit[0]) * p + r.uniform(-.03, .03); ink(c, way(p, t0 - h * .5, t0 + h * .6), wide * .085, blend(P['hair'], P['shine'], .42), .5, .5, .02, weight=0, wob=0)
    for p in (r.uniform(.24, .40), r.uniform(.60, .78))[:2 if wide > 26 and fine else 1]: t0 = r.choice((.04, .10, .22)); ink(c, way(p, t0, t0 + r.uniform(.30, .52)), W * r.uniform(.5, .72), ln, .25, .7, .04, weight=0)


def locks(c, P, a, b, lit, r, ln, fine):
    """Beside a bald skull: one line in a large lock, no light. Three rounds of judges called many fine streaks with a soft upper edge "a patch, pasted on the skull" """
    if float(np.max(np.hypot(*(b - a).T))) > 9: p = r.uniform(.38, .62); ink(c, _way(a, b)(p, .16, r.uniform(.60, .82)), W * .66, ln, .3, .6, .05, weight=0)


def shine(c, P, a, b, lit, r):
    """The light on a large lock: two or three slim lenses along the hair, one long, the others short, side by side. A cluster of fine strokes reads as an airbrush, one shape with teeth across the lock as a sticker"""
    way = _way(a, b); wide = float(np.max(np.hypot(*(b - a).T)))
    for p, h, w in ((r.uniform(.30, .38), .26, .085), (r.uniform(.48, .54), .15, .060), (r.uniform(.62, .70), .09, .040))[:3 if wide > 22 else 1]: t0 = lit[0] + (lit[1] - lit[0]) * p + r.uniform(-.04, .04); ink(c, way(p, t0 - h * .5, t0 + h * .5), max(.8, wide * w), blend(P['hair'], P['shine'], .46), .5, .5, .03, weight=0, wob=0)


def teeth(c, colour, a, b, begins, r):
    """The part of a lock that turns away from the light: one flat shade, its edge in long teeth along the hair. Read off three stills"""
    way = _way(a, b); m = 2 if float(np.max(np.hypot(*(b - a).T))) < 24 else 3; E = np.linspace(0, 1, 2 * m + 1); K = [(*way(p, *(lambda t: (t, min(1., t + .01)))(max(0., begins[0] + (begins[1] - begins[0]) * p - (r.uniform(.14, .26) if i % 2 else r.uniform(-.03, .03)))))[0], 1) for i, p in enumerate(E)]
    fill(c, K + [(*p, 0) for p in way(1.02, max(0., begins[1]), 1.)] + [(*p, 0) for p in way(-.02, max(0., begins[0]), 1.)[::-1]], colour)


def few(c, P, a, b, lit, r, ln, fine):
    """A few large locks: one or two lines in each, near the tone of the hair, and one crisp light"""
    wide = float(np.max(np.hypot(*(b - a).T))); way = _way(a, b)
    if wide < 9: return
    lit and shine(c, P, a, b, lit, r)
    for p in ((r.uniform(.28, .42), r.uniform(.62, .78)) if wide > 20 and fine else (r.uniform(.4, .6),)): t0 = r.choice((.06, .16, .30)); ink(c, way(p, t0, t0 + r.uniform(.30, .55)), W * r.uniform(.44, .62), blend(P['hair'], P['hair2'], .72), .3, .7, .04, weight=0)


def blades(c, P, a, b, lit, r, ln, fine):
    """What everybody gets: a lock is a blade with an edge and hardly anything in it. A wide one has ONE line, which comes in from the root and stops, never two side by side. The light follows the sweep of the lock: one long lens, and on a wide lock a short one that begins elsewhere"""
    wide = float(np.max(np.hypot(*(b - a).T))); way = _way(a, b)
    if wide < 9: return
    if lit:
        for p, h, w, at in ((r.uniform(.32, .42), r.uniform(.24, .34), .085, 0.), (r.uniform(.56, .68), r.uniform(.09, .15), .055, r.choice((-.10, .09, .13))))[:2 if wide > 22 else 1]: t0 = lit[0] + (lit[1] - lit[0]) * p + at; ink(c, way(p, t0 - h * .5, t0 + h * .5), max(.8, wide * w), blend(P['hair'], P['shine'], .46), .5, .5, .03, weight=0, wob=0)
    if wide > 16: t0 = r.choice((.05, .14, .28)); ink(c, way(r.uniform(.44, .74), t0, t0 + r.uniform(.24, .56)), W * r.uniform(.48, .64), blend(P['hair'], P['hair2'], .74), .3, .7, .04, weight=0)


COMBS = dict(blades=blades, few=few, combed=combed, smooth=smooth, wild=wild, locks=locks)


def grows(c, P, masses, sway=0., at=-50., dark=False):
    """Masses of hair that lie side by side: one dark ground under all of them, then group over group. Each throws its shadow on what already lies there, and only there; that is where the hair is dark"""
    tiny = SM.now(c); fine = size_of(c) > 1.25; keep = lambda m: tuple(g for g in m['groups'] if not tiny or max(g[1]) >= 40); loose_ = lambda m: m.get('comb') == 'locks'; every = tuple(g for m in masses if not loose_(m) for g in keep(m)); below = None
    H, H2, HL = (P['hair'], blend(P['hair2'], P['hair'], .30), blend(P['hair_'], P['hair2'], .30)) if not dark else (blend(P['hair2'], P['hair'], .34), blend(P['hair2'], P['hair3'], .40), P['hair_']); ln = blend(H2, HL, .42); Q = dict(P, hair=H)
    if every: below = polygon(*ground(every, sway, at)); c.drawPath(below, paint(H2))
    for m in masses:
        name = m.get('comb') or ('blades' if new('blades') else 'few'); G, comb, flat = keep(m), COMBS[name], loose_(m); all_ = one(*(poly(O_) for sp, w, _, _, e, *_ in G for O_, *_ in strands(sp, w, sway, e, at))) if flat and G else None
        for sp, w, deep, lit, ends, *turned in G:
            S = strands(sp, w, sway, ends, at); o = one(*(poly(O_) for O_, *_ in S)); _, a, b, z = lock(sp, w, sway, at, ends == 'tied'); n = len(a)
            if below is not None and deep and not flat:
                with inside(c, below): c.save(); c.translate(deep * .06, deep * .236 * (1.25 if tiny else 1)); c.drawPath(o, paint(H2)); c.restore()
            c.drawPath(o, paint(H)); below = o if below is None else one(below, o)
            with inside(c, o):
                if flat: c.drawPath(pen.minus(all_, moved(all_, -2.2, -5.4)), paint(H2))                                  # one flat shade for all of them, along the lower side of the whole
                if turned: teeth(c, H2, a, b, turned[0], random.Random(len(w) * 31 + int(w[0])))
                if not tiny:
                    comb(c, Q, a, b, lit if not dark else None, random.Random(int(deep) * 7 + len(w) + int(row(sp)[0][0])), ln, fine)
                    name == 'blades' or [ink(c, e[int(n * (.50 + .07 * ((i + j) % 3))):-1], W * .66, ln, .7, .05, .05, weight=.1) for i, (_, *E) in enumerate(S) if len(S) > 1 for j, e in enumerate(E)]
            last = len(S) - 1; k = W * (.84 if not tiny else 1.); half = int(n * .46)
            for i, (_, e1, e2) in enumerate(S):                                                                          # the line begins open, in the mass of the hair, and closes only at the tip
                ink(c, e1 if i == 0 else e1[half:], k, HL, .34 if i == 0 else .5, .02, .06, weight=.12); ink(c, e2 if i == last else e2[half:], k, HL, .34 if i == last else .5, .02, .06, weight=.12)


def stroke(c, P, K, w, sway=0., at=-50.):
    """A lock that got loose and lies on the skin: ONE stroke of the brush that comes out of the mass and ends in a point, with a dark line along one side. No closed outline: that would be a thing that lies there"""
    if SM.now(c) and w < 16: return
    r = row(K); m = len(r) - 1; z = _even([(x * .236 + at + sway * (i / m) ** 1.6, y * .236 - 98, 0) for i, (x, y, _) in enumerate(r)], 60); w *= .236; ink(c, z, w, P['hair'], .22, .74, .10, weight=0, wob=.03)
    d = np.gradient(z, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1); N *= np.sign(N[30][0]) or 1; h = np.interp(np.linspace(0, 1, 60), (0, .22, .30, 1), (.3, .5, .5, 0))[:, None] * w; ink(c, (z + N * h)[2:], W * .72, P['hair_'], .30, .30, .10, weight=0)


def roots(c, P, who, sway=0., at=-50.):
    """Hair grows out of the skin: along the edge of the lowest lock of every mass short strokes begin on the forehead and run into the hair, no two alike. A clean edge between hair and skin is the rim of a cap"""
    if SM.now(c): return
    r = random.Random(7); colour = blend(P['hair'], P['hair2'], .35)
    for m in who['hair']:
        if m.get('behind') or not m.get('roots', True): continue
        sp, w, *_ = m['groups'][0]; _, a, b, z = lock(sp, w, sway, at); n = len(z); e = a if a[:, 1].mean() > b[:, 1].mean() else b; t = .10
        while t < (.80 if not new('blades') else .46):
            i = int(t * n); j = min(n - 1, i + int(n * r.uniform(.13, .22))); out = e[i] - z[i]; l = max(1e-6, float(np.hypot(*out))); p = e[i] + out / l * r.uniform(1.2, 3.4); q_ = e[j] + (z[j] - e[j]) * .55; mid = (p + q_) / 2 + out / l * r.uniform(.4, 1.2); ink(c, [(*p, 0), (*mid, 0), (*q_, 0)], r.uniform(1.0, 1.8), colour, .75, .15, .05, weight=0, wob=0); t += r.choice((.08, .12, .17, .22))


def thrown(who, sway=0., at=-50.):
    """What the hair throws on the forehead: `cast` = (from, to, how deep). Its own edge: nothing at both ends, most in the middle. A shadow of one width all the way round is a drop shadow"""
    if not who.get('cast'): return []
    x0, x1, deep = who['cast']; x0, x1 = (v * .236 + at for v in (x0, x1)); s = lambda x: np.sin(np.pi * np.clip((x - x0) / (x1 - x0), 0, 1)) ** .85 * deep * .236
    G = tuple(g for m in who['hair'] if not m.get('behind') for g in m['groups'] if max(g[1]) > 30); return [one(*(poly(O_ + s(O_[:, 0])[:, None] * (.22, 1.)) for O_ in (*ground(G, sway, at), *(O_ for sp, w, _, _, e, *_ in G for O_, *_ in strands(sp, w, sway, e, at)))))]


# ---- the face -----------------------------------------------------------------------------------------------------------------
def kind(M): return 'old' if M.get('old') else 'woman' if M.get('lips') else 'man'
def tone(P, S2, who): return blend(P['skin'], S2, who.get('pale', PALE[kind(who['M'])]))


def marked(c, view):
    """Called when the outline of a face has just been set as the edge of what follows. Does nothing: film/oneshade.py listens here"""


def plane(c, K, P, S2, who):
    """A piece of shade inside a face. A large one on cheek and jaw comes out pale, all others as they are"""
    b = pen.path(K).getBounds(); fill(c, K, tone(P, S2, who) if b.height() > 38 and b.bottom() > 34 else S2)


def near(c, C, colour, w=None, a=.15, b=.30, thin=.18, who=None, **k):
    """The jaw on the near side, from the chin to the ear: it gets thinner and ends before the ear, and the face grows out of the neck. A closed line from the chin to the ear is the edge of a mask that lies on top"""
    M = who['M'] if who else {}
    if not new('jaw') or len(C) < 3: return cline(c, C, colour, w, a, b, thin, **k)
    z = _even(C, 60); cline(c, z[:max(6, int(round(60 * ((who or {}).get('jaw') or JAW[kind(M)]))))], colour, w, a, .72, .05, **k)


def band(c, C, S2, wide=BAND, side=1):
    """One tone on both sides of the jaw: the shade of the neck goes on for a narrow band inside the face, from a point behind the chin to the lobe of the ear. C: the contour from the chin to the ear. wide: how far it reaches in, thousandths of the head"""
    z = _even(C, 60); d = np.gradient(z, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; N = np.stack([d[:, 1], -d[:, 0]], 1) * side; h = np.interp(np.linspace(0, 1, 60), np.linspace(0, 1, len(wide)), wide)[:, None] * .236; c.drawPath(poly(z - N * 3, (z + N * h)[::-1]), paint(S2))


def ear(c, P, box):
    """Rim, one hooked line, one flat shade. Open to the cheek"""
    x0, y0, x1, y1 = box; g = lambda s: [(x0 + u * (x1 - x0) + 2.4 * (1 - v), y0 + v * (y1 - y0), k) for u, v, k in row(s)]; L = P['skin_']
    O_ = g(".10,.44 .04,.20 .26,.02 .62,-.01 .94,.17 .98,.42 .82,.66 .60,.86 .36,1.0 .12,.94"); fill(c, O_ + g("-.02,.80! -.6,.46! -.6,0! .1,0!"), P['skin'])                  # the lobe hangs free: with a straight edge from here to the cheek the shade of the neck ended under the ear in a flat lid
    fill(c, g(".20,.30! .34,.14 .62,.11 .84,.26 .86,.46 .72,.66! .74,.44 .66,.28 .48,.26 .40,.40! .52,.50 .50,.68 .30,.80! .32,.64 .12,.54!"), P['skin2'])
    cline(c, O_, L, None, .05, .25); inner(c, g(".16,.30 .32,.13 .62,.10 .86,.27 .84,.50 .72,.66"), L, .72, .2, .5); inner(c, g(".12,.50 .28,.56 .30,.70"), L, .8, .2, .5)


def eyebrow(c, P, K, prof, a, b, colour):
    """One shape with a blunt inner end, thickest a third of the way out. K in units; a, b: how much lower its inner and its outer end stand, thousandths"""
    k_ = min(1, 3.7 / max(prof)); prof = [v * k_ for v in prof]; n = len(K); K = [(x, y + (a * (1 - i / (n - 1)) + b * i / (n - 1)) * .236, k) for i, (x, y, k) in enumerate(K)]; z = _even(K, 44); d = np.gradient(z, axis=0); d /= np.hypot(*d.T)[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1); h = np.interp(np.linspace(0, 1, 44), np.linspace(0, 1, len(prof)), prof)[:, None] / 2; c.drawPath(poly(z + N * h, (z - N * h)[::-1]), paint(P[colour]))


NOSE = dict(shade=((.86, -1.40, 1), (.52, -.70, 0), (.04, 0, 1), (.19, .44, 0), (.67, .90, 0), (1.12, 1.02, 1), (1.42, 1.06, 0), (1.62, .84, 1), (1.52, .56, 0), (1.16, .34, 1), (.92, .02, 0), (.84, -.66, 1)),
            lines=((((1.12, -2.33), (.88, -1.67), (.42, -.71), (0, 0)), .95, .75, .15), (((0, 0), (.06, .42), (.46, .79), (.83, .96)), 1.0, .1, .5), (((1.33, 1.04), (1.62, 1.12), (1.92, .96)), .9, .3, .4), (((2.10, .87), (2.29, .54), (2.17, .17)), .7, .3, .6)))      # from the tip, in heights of its underside: a shade from half the nose down, never from the brow; ridge, tip, base and wing each a line of its own


def nose(c, P, M, S2, what):
    """The nose of a man in three-quarter view, hung on the tip of his M"""
    u = M.get('under', 46); x, y, _ = min(row(M['nose'])); at = lambda K: q([(x + p[0] * u, y + p[1] * u, p[2] if len(p) > 2 else 0) for p in K])
    if what == 'shade': fill(c, at(NOSE['shade']), S2)
    else: [inner(c, at(K), P['skin_'], w, a, b) for K, w, a, b in NOSE['lines']]


def lips_shut(c, P, m, kind, woman=False):
    """A mouth that is shut. A man's: one line that thins out, a corner that lifts when he smiles, a short shade under the lip. A woman's: two short strokes and a dab, `mark` of parts.py"""
    if woman: return shutmouth(c, m, kind, P, P['lip_'], True)
    L = blend(P['skin_'], P['skin2'], .10); ink(c, m(dict(smile="0,3 .22,1 .46,3 .70,1 .88,-6 1,-16", frown="0,7 .24,1 .5,0 .78,2 1,8").get(kind, "0,3 .24,0 .48,2 .74,0 1,3")), 1.15, L, .16, .2, .22, weight=0)
    if kind == 'smile': inner(c, m("1.05,-24 1.10,-14 1.09,-4"), L, .6, .4, .5)
    fill(c, m(".32,38! .50,35 .72,37! .64,48 .50,51 .38,47!"), P['skin2'])


def eyes(c, P, M, E, look, open, brow, wide, small, wet, to, x_, y_):
    """E: (which eye, light in it, how much of the look it takes). Lids, iris and brow come from M"""
    for i, (e, g, less) in enumerate(E):
        e = M[e]; x, y, rx, ry = e['iris']; U = to(e['up'])
        if 'lid' in P: fill(c, [(a, b - 1.2, k_) for a, b, k_ in U] + [(a, b - M['fold'] * .95 * (.5 if i_ in (0, 4) else 1), k_) for i_, (a, b, k_) in list(enumerate(U))[::-1]], P['lid'], .55)
        eye(c, to(e['up']), to(e['lo']), (x_(x), y_(y), rx, ry), P, **{**thinlid(c, e, M.get('lids')), **(dict(glint=g) if g else {})}, look=(look[0] * less, look[1]), open=open if not isinstance(open, (tuple, list)) else open[i], fold=M['fold'], shade=M['lidshade'], lashcol=P['lash'], lower=(.42, .92), wide=wide, small=small, wet=wet, spikes=(2, 1)[i] if M['lips'] and new('lash') else 0)
    for s, w in zip(M['brows'], M['browfat']): eyebrow(c, P, to(s), w, *brow, M['browcol'])


def face34(c, P, who, look, open, mouth, brow, wide=0, small=1.0, wet=0, sway=0.):
    """Ear, face, features in three-quarter view -> the face as a polygon"""
    import parts, face34 as F, mouths; M = who['M']
    parts.SEX = 'w' if M['lips'] else 'm'; L, S2 = P['skin_'], P['skin2']; j = 1.5 * mouths.DROP.get(mouth, 0); C = [(x, y + max(0, min(1, (y - F._y(800)) / 50)) * j * .236, k) for x, y, k in q(M['contour'])]; n = len(C); chin = max(range(n), key=lambda i: C[i][1]); S = C + q(M.get('skull', F.SKULL)); ear(c, P, M['ear']); m = lambda s: [(F._x(M['mouth'][0] + (M['mouth'][1] - M['mouth'][0]) * u), F._y(M['mouth'][2] + v), k) for u, v, k in row(s)]
    if SM.now(c): x0, x1, y_ = M['mouth']; tip = min(q(M['nose'])); return SM.face(c, P, dict(M, shade="470,180! 470,1040! 460,1040! 460,180!"), '34', [C], S, q, [(q(M[e]['up']), q(M[e]['lo']), s) for e, s in (('near', 1), ('far', -1))], [q(s) for s in M['brows']], (F._x((x0 + x1) / 2), F._y(y_), (x1 - x0) * .118), (tip[0], tip[1], 1), look, open, mouth, brow, None)
    fill(c, S, P['skin'])
    with inside(c, S):
        marked(c, '34'); [fill(c, K, S2) for K in thrown(who, sway)]; band(c, C[chin:], S2, who.get('band', BAND))
        if parts.hard(P): fill(c, [(x + 92 * .236 * (1 - parts.hard(P)), y, k) for x, y, k in q(M['shade'])], S2)                                  # the hard light of a villain
        if who.get('cheek'): plane(c, q(who['cheek']), P, S2, who)
        for s in who.get('soft', ()): fill(c, q(s), blend(P['skin'], S2, .5))                                                                 # age and bone: planes in a half tone, never many lines
        if M['lips']: N = q(M['nose']); tx, ty = min(N)[:2]; T0 = N[0]; nosemark(c, (T0[0] + (tx - T0[0]) * .40, T0[1] + (ty - T0[1]) * .40), (tx, ty), M.get('under', 44) * .236 * .92, S2, L, True, 1)
        else: nose(c, P, M, S2, 'shade')
    cline(c, C[:5], L, W, .4, .25); cline(c, C[4:chin + 2], L, W, .05, .3); near(c, C[chin:], L, W * 1.05, .15, .3, who=who); M['lips'] or nose(c, P, M, S2, 'lines')
    lips_shut(c, P, m, mouth, M['lips']) if mouth in ('shut', 'smile', 'frown', 'still') else F.mouth34(c, P, M, mouth)
    for s in who.get('lines', ()): inner(c, q(s), blend(L, S2, .5), .6, .4, .5)
    eyes(c, P, M, (('near', None, 1), ('far', (-.2, -.42, .34, .24), .8)), look, open, brow, wide, small, wet, q, F._x, F._y); return S


def facefront(c, P, who, look, open, mouth, brow, wide=0, small=1.0, wet=0, sway=0.):
    """The same from the front. Nothing is mirrored: the light comes from the left"""
    import parts, facefront as F, mouths; M = who['M']; parts.SEX = 'w' if M['lips'] else 'm'; L, S2 = P['skin_'], P['skin2']; j = 1.5 * mouths.DROP.get(mouth, 0); down = lambda K: [(x, y + max(0, min(1, (y - F._y(800)) / 50)) * j * .236, k) for x, y, k in K]; A, B = down(f(M['left'])), down(f(M['right'])); S = A + B[::-1][1:] + f(M.get('skull', F.SKULL)); m = lambda s: [(F._x(M['mouth'][0] + (M['mouth'][1] - M['mouth'][0]) * u), F._y(M['mouth'][2] + v - M.get('lift', 0) * (u - .5)), k) for u, v, k in row(s)]
    for bx, lit in zip(M['ears'], (True, False)): F.earfront(c, bx, P, lit)
    if SM.now(c): x0, x1, y_ = M['mouth']; return SM.face(c, P, dict(M, shade="400,180! 400,1040! 390,1040! 390,180!"), 'front', [A[2:] + B[-2:1:-1]], S, lambda s: down(f(s)), [(f(M[e]['up']), f(M[e]['lo']), 1 if e == 'righteye' else -1) for e in ('lefteye', 'righteye')], [f(s) for s in M['brows']], (F._x((x0 + x1) / 2), F._y(y_), (x1 - x0) * .118), (F._x(9), F._y(748), -.7), look, open, mouth, brow, None)
    fill(c, S, P['skin'])
    with inside(c, S):
        marked(c, 'front'); [fill(c, K, S2) for K in thrown(who, sway, 0.)]                                                                                         # no shade along this jaw: from the front it is an edge before the ear, a mask (facelight.py)
        if parts.hard(P): fill(c, [(x + 92 * .236 * (1 - parts.hard(P)), y, k) for x, y, k in down(f(M['shade']))], S2)
        if who.get('cheek'): plane(c, down(f(who['cheek'])), P, S2, who)
        for s in who.get('soft', ()): fill(c, down(f(s)), blend(P['skin'], S2, .5))
        nosemark(c, (F._x(9), F._y(672)), (F._x(3), F._y(752)), 10.2, S2, L, True) if M['lips'] else fill(c, f(M['wedge']), S2)
    n = min(range(len(A)), key=lambda i: abs(A[i][1] - F._y(690))); cline(c, A[n:] + B[-2:-4:-1], L, W, .34, .30); near(c, B[n:-1][::-1], L, W * 1.12, .10, .22, who=who)
    for s, w in ((M['ridge'], .72), (M['under'], .72), (M['nostril'], .62)): s and not M['lips'] and inner(c, f(s), L, w, .6, .3, .05)
    lips_shut(c, P, m, mouth, M['lips']) if mouth in ('shut', 'smile', 'frown', 'still') else F.mouthfront(c, P, M, mouth)
    for s in who.get('lines', ()): inner(c, f(s), blend(L, S2, .5), .6, .4, .5)
    eyes(c, P, M, (('righteye', None, 1), ('lefteye', None, 1)), look, open, brow, wide, small, wet, f, F._x, F._y); return S


def head(c, P, who, look=(0, 0), open=.80, mouth='shut', brow=(0, 0), sway=0., **k):
    """The whole head. The order is the whole art: what lies behind, the face, what got loose and lies on the skin, the masses from below to above, the parting, single hairs"""
    M = who['M']; front = 'left' in M; at = 0. if front else -50.; to = f if front else q
    for d in (True, False): (B := [m for m in who['hair'] if m.get('behind') and m.get('dark', True) == d]) and grows(c, P, B, sway, at, dark=d)
    S = (facefront if front else face34)(c, P, who, look, open, mouth, brow, sway=sway, **{a: b for a, b in k.items() if a in ('wide', 'small', 'wet')})
    for K, w in who.get('loose', ()): stroke(c, P, K, w, sway, at)
    roots(c, P, who, sway, at); grows(c, P, [m for m in who['hair'] if not m.get('behind')], sway, at)
    if who.get('parting') and not SM.now(c): inner(c, to(who['parting']), P['hair_'], 1.05, .05, .75)
    if not SM.now(c):
        for l in who.get('hairs', ()): ink(c, [(x + sway * (i / 2) ** 1.6, y, e) for i, (x, y, e) in enumerate(to(l))], .9, P['hair_'], .5, .5, .05, weight=0)
    return S
