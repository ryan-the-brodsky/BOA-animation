"""labels.py: every drawing says itself what is what. No drawing has to name its parts, but each takes every colour from ONE function, parts.Pal(BASE, light), by the name of the material: 'skin', 'hair', 'collar', 'linen'. So the palette is the label:
this file hands out numbered flat colours instead of paint, the drawing is drawn as always, and what comes back is a map: this pixel is skin, this one collar. (In one film the ruler for necks ran over forty portraits, had no neck to ask in any of them, and all of them counted as passed.)

    sheet(draw, box, scale, light, **state)      -> a map of one portrait (an array of numbers, KIND[number] is the kind), and the matrix units -> pixels. draw: ladies.draw, or the draw of a file in cast/
    named()                                      inside of this every drawing is drawn in names instead of colours: film/coverage.py looks at whole pictures like that
    KIND, RULES                                  what a name of the palette counts as. A name that is not here is 'other', and `unknown()` lists it, so that nothing gets lost in silence

  labels.py OUT.png MODULE [STATE=VALUE ...]     what a portrait consists of, in colours that one can read, and the names nobody knows"""
import contextlib, re, sys
import numpy as np, skia
from pen import surface

KIND = ['nothing', 'skin', 'line', 'face', 'eye', 'hair', 'neckwear', 'collar', 'cloth', 'metal', 'other']      # the number is the place in this list
N = {k: i for i, k in enumerate(KIND)}
RULES = [      # the first that fits the bare name of the material (without 2, 3, _, + at its end)
    (r'skin|face|ear|hand|flesh|palm', 'skin'), (r'lip|teeth|tongue|mouth|blush|cheek|lid|scar|red|nail|gloss|wart|tear', 'face'), (r'eye|white|iris|pupil|glint|lash', 'eye'),
    (r'hair|brow|shine|beard|whisker|sideburn|grey|wig|curl|moustache', 'hair'), (r'stock(?!ing)|cravat|linen|muslin|frill|ruff|lace|jabot|shirt|tie|scarf|fichu|chemisette', 'neckwear'), (r'collar', 'collar'),
    (r'gold|gilt|silver|brass|metal|steel|pearl|medal|star|order|jewel|gem|ring|button', 'metal'),
    (r'coat|dress|gown|vest|waist|sleeve|velvet|silk|satin|cloth|robe|mantle|cloak|shawl|bodice|sash|breech|boot|glove|cuff|lining|trim|ribbon|bow|cap|bonnet|turban|hat|fur|jacket|uniform|apron|sheen|braid|cord|epaul|hose|shoe|stocking|slipper|frock|trouser|facing|stripe|patch', 'cloth')]
SEEN = {}                                                         # names that came by, and what they were taken for


def kind(name):
    bare = re.sub(r'[0-9_+]+$', '', name)
    if name not in SEEN: SEEN[name] = next((k for p, k in RULES if re.match(p, bare)), None) or next((k for p, k in RULES if re.search(p, bare)), 'other')
    return SEEN[name]


def unknown(): return sorted(k for k, v in SEEN.items() if v == 'other')


CODE = dict(nothing='#000000', skin='#ff0000', line='#0080ff', face='#ffff00', eye='#80ff80', hair='#00ff00', neckwear='#0000ff', collar='#00ffff', cloth='#ff00ff', metal='#ff8000', other='#a0a0a0')      # far apart in hue: when they lay in pairs 28 apart a shade on somebody turned hair into skin, and guests were bald
_C = np.array([[int(CODE[k][j:j + 2], 16) for j in (1, 3, 5)] for k in KIND], np.int32)


class Named(dict):
    """Stands in for parts.Pal: the same names, but numbered colours. A line that belongs to skin counts as skin: 'skin_' is where the skin ends."""
    def __init__(s, base, light='room', keep_eyes=.3):
        s.light, s.hard = light, 0
        for k in base:
            for e in ('', '2', '3', '_'): s[k + e] = CODE[kind(k)]
    def __missing__(s, k): s[k] = CODE[kind(k)]; return s[k]


@contextlib.contextmanager
def named():
    """Inside of this every drawing is drawn in names instead of colours: no shine, no blends between two materials, no soft edges."""
    import parts; mods = [m for m in list(sys.modules.values()) if getattr(m, 'Pal', None) is parts.Pal]; P = parts.Pal
    for m in mods: m.Pal = Named
    try: yield
    finally:
        for m in list(sys.modules.values()):
            if getattr(m, 'Pal', None) is Named: m.Pal = P


def read(a, tol=36):
    """Colours -> numbers. a: BGRA, premultiplied. What lies between two colours (a soft edge, a blend) becomes 'line' if it is dark, else the nearer one."""
    A = a[..., 3]; rgb = a[..., 2::-1].astype(np.int32); out = np.zeros(A.shape, np.uint8); on = A > 127; q = rgb[on]; d = np.abs(q[:, None] - _C[None, 1:]).sum(2); i = d.argmin(1) + 1; m = d.min(1); i[m > 150] = N['other']; out[on] = i; return out


def sheet(draw, box=(-260, -190, 330, 420), scale=2., light='room', **state):
    w, h = int((box[2] - box[0]) * scale), int((box[3] - box[1]) * scale); s = surface(w, h); c = s.getCanvas(); c.clear(0); c.scale(scale, scale); c.translate(-box[0], -box[1])
    with named(): draw(c, light, **state)
    return read(s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)), lambda x, y: ((x - box[0]) * scale, (y - box[1]) * scale)


PAINT = np.array([[0, 0, 0], [250, 214, 190], [90, 40, 40], [214, 90, 90], [90, 150, 90], [120, 80, 50], [225, 225, 245], [190, 40, 50], [70, 100, 140], [230, 190, 90], [160, 160, 160]], np.uint8)
def look(m): return PAINT[m][..., ::-1]                           # a map as a picture that one can read


if __name__ == '__main__':
    import importlib, cv2, where
    if len(sys.argv) < 3: sys.exit(print(__doc__) or 2)
    f = importlib.import_module(sys.argv[2]).draw; st = dict(a.split('=') for a in sys.argv[3:]); m, _ = sheet(f, **{k: float(v) if re.match(r'^-?[0-9.]+$', v) else v for k, v in st.items()}); cv2.imwrite(sys.argv[1], look(m)); print(sys.argv[1], 'other:', unknown())
