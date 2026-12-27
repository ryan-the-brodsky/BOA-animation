"""neckruler.py : what real necks allow. 17 television frames (11 three-quarter, 6 fronts) were traced by hand under a grid (reading error about .02 E, 5 degrees); the ranges stand in ../outlines.json.
The measurement is that of the main plugin, scripts/stylekit/outlines.py: its page says what near, far, width, corner, bulge, lobe and slope are, and the course of the two lines (throat, nape). E = from the middle of the eyes to the tip of the chin.
Here is only what a drawing needs besides: how far down one sees the neck, and how long each side runs before a shoulder begins. A raised arm or a bowed head leaves too little to judge.

Why the course: the places were all right in necks that were refused at one glance, because a vase has the same width and the same foot as a neck.

  neckruler.py            the ranges the checker uses"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (os.path.join(os.path.dirname(HERE), 'kit'),) if p not in sys.path]; sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
import numpy as np
O = where.general('stylekit/outlines'); F34, FRONT = '34', 'front'
REAL = json.load(open(os.path.join(os.path.dirname(HERE), 'outlines.json'), encoding='utf-8'))['necks']      # {view: {number: low, mid, high, n}}, widened by the reading error
MEN_LIMIT = REAL['man']['near']['low'], REAL['man']['near']['high']      # men, three-quarter view: how far the near side of the neck stands from the tip of the chin at the height of the chin, in E. It stands directly under the ear lobe, and behind the shadow of the jaw there is a light strip of nape
flat = lambda K: np.asarray(K, float)[:, :2]


def measure(view, chin, eyes, lobe, near, far):
    """The numbers of one neck. chin, eyes, lobe: points; near, far: outlines from the head down. y grows downwards. seen: how far below the chin the near side is known."""
    near, far = flat(near), flat(far); chin = np.asarray(chin, float)[:2]; E = float(np.hypot(*(chin - np.mean(np.asarray(eyes, float), 0)))); return dict(O.neck(dict(view=view, chin=chin, eyes=eyes, lobe=lobe, near=near, far=far)), seen=float(near[-1, 1] - chin[1]) / E)


def runs(K, way, foot):
    """(long, free): the length of a side from the head down to its foot, and as far as it runs before it leans over by more than 45 degrees."""
    if way < 0: K = K[next((j for j in range(len(K)) if K[j, 1] >= -.02), 0):]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(K, axis=0).T))]; first = lambda ok: int(np.argmax(ok)) if ok.any() else len(K) - 1; return float(max(1e-6, s[first(K[:, 1] >= foot - 1e-9)])), float(s[first(O.leaning(K, way) > 45)])


def form(chin, eyes, near, far, up=(0., -1.)):
    """How the two lines of a neck run. Points of the picture, y down; up: the direction of the trunk (upright in the real frames). Keys throat_first, throat_lean, throat_knee, nape_..., nape_waist, start; and throat_long, throat_free, nape_long, nape_free."""
    near, far, chin, up = flat(near), flat(far), np.asarray(chin, float), tuple(map(float, up)); t = O.course(dict(chin=chin, eyes=eyes, near=near, far=far, up=up)); E = float(np.hypot(*(chin - np.mean(np.asarray(eyes, float), 0))))
    down = -np.asarray(up) / np.hypot(*up); n, f = (O.soft(K, .01 * E) for K in (near, far)); out = np.array([-down[1], down[0]]); out = out if (n.mean(0) - f.mean(0)) @ out > 0 else -out
    N, F = (np.stack([(p - chin) @ out, (p - chin) @ down], 1) / E for p in (n, f)); a = O.side_of(F, -1); b = O.side_of(N, 1, a['foot'] + .06 if a['reached'] else None)
    (t['throat_long'], t['throat_free']), (t['nape_long'], t['nape_free']) = runs(F, -1, a['foot']), runs(N, 1, b['foot']); return t


FORM = ('throat_first', 'throat_lean', 'throat_knee', 'nape_first', 'nape_lean', 'nape_knee', 'nape_waist', 'start')


def read(keys):
    """{(view, key): (from, to, middle, how many)} : the real frames, widened by the reading error."""
    return {(view, k): tuple(REAL[view][k][x] for x in ('low', 'high', 'mid', 'n')) for view in (F34, FRONT) for k in keys if k in REAL[view]}


def form_ranges(): return read(FORM)


def ranges(): return read(('near', 'far', 'width', 'corner', 'bulge', 'slope', 'lobe'))


if __name__ == '__main__':
    for (v, k), r in {**ranges(), **form_ranges()}.items(): print(f'{v:5} {k:13} allowed {r[0]:6.2f} to {r[1]:6.2f}   middle {r[2]:6.2f}   of {r[3]}')
