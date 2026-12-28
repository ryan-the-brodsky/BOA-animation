"""Draws all finished bodies (or the people of a film) in front, side and back with a line for every head height, and the table of measures:
    python types_sheet.py OUT.jpg [--people FILE.py] [--only WORD] [--big PIXELS_PER_METRE]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import turn
if __name__ == '__main__': turn.take()
import cv2, numpy as np
import bodies, body as B, stage as G

STAND = {'pose': 'stand', 'left arm': dict(front=2, out=9, bend=10, palm=0), 'right arm': dict(front=2, out=9, bend=10, palm=0), 'look': None}


def three(name, p, ppm, exe=None, feet='bare'):
    """Front, side and back of one body, seen from far away, with a line for every one of its own heads."""
    gap, high = .80, 2.04; W, H = int(3 * gap * ppm), int(high * ppm); far = 60.; shape = dict(p, locked=True, feet=feet); people = [dict(STAND, name='%s %d' % (name, i), body=shape, at=((i - 1) * gap, 0), face=f) for i, f in enumerate((0, 90, 180))]
    for q in people: q.pop('look')
    d = dict(people=people, size=(W, H), camera=dict(at=(0, -far, high / 2 - .05), to=(0, 0, high / 2 - .05), view=float(2 * np.degrees(np.arctan(3 * gap / 2 / far)))), light=dict(sun='left front', height=48)); sc = G.Scene(d, {}); sc.build(); cam = sc.look()
    big = dict(cam); big.update(W=W * 2, H=H * 2, f=cam['f'] * 2); buf = G.shoot([big], sc.light, sc.geometry(cam=cam, tall=1000), exe)[0]; im = cv2.resize(G.two_tone(sc, buf), (W, H), interpolation=cv2.INTER_AREA); b = sc.people[sc.names[0]].b
    own = np.zeros((H, W), bool) | (cv2.resize((buf['owner'] >= G.FOLK).astype('u1') * 255, (W, H), interpolation=cv2.INTER_AREA) > 100); im[~own] = np.where(np.abs(im[~own].astype(int).sum(1, keepdims=True)) > 500, 250, im[~own]); V = b.V[b.skin]; top, chin = b.H + (V[:, 2].min() if feet == 'bare' else 0), b.V[5296, 2]; m = bodies.measure(b); h = m['head']; row = lambda z: int(round(H - (z + .05) * ppm)); n = 0
    while top - n * h > -.6 * h:
        y = row(max(top - n * h, 0)); line = im[y]; line[~own[y]] = (90, 90, 230) if n < 2 else (190, 190, 215); n += 1
        if n < 9: cv2.putText(im, str(n), (3, y + int(h * ppm / 2)), 0, .36 * ppm / 240, (150, 150, 190), 1, cv2.LINE_AA)
    return im, b


def main():
    a = sys.argv[1:]; get = lambda k, d: a[a.index(k) + 1] if k in a else d; people = dict(bodies.TYPES); ppm = float(get('--big', 240)); word = get('--only', '')
    if '--people' in a: import runpy; people = runpy.run_path(get('--people', ''))['PEOPLE']
    people = {k: v for k, v in people.items() if word in k and (k not in ('black man', 'slim man') or word)}; cells = []; k = ppm / 240; rows = []
    for name, p in people.items():
        im, b = three(name, p, ppm, feet='bare'); m, n = bodies.measure(b), bodies.normal(**p); o = bodies.outcome(b, **p); rows.append((name, m, n, o)); cap = np.full((int(44 * k), im.shape[1], 3), 255, 'u1'); cv2.putText(cap, '%s   %.0f cm, %.0f kg, %.1f heads' % (name, 100 * m['height'], b.fit['kg'], m['heads']), (int(8 * k), int(28 * k)), 0, .72 * k, (30, 30, 30), max(1, int(1.6 * k)), cv2.LINE_AA); cells.append(np.vstack([cap, im]))
    cols = min(6, len(cells)); cols = 3 if len(cells) in (3, 5) else cols; h, w = cells[0].shape[:2]; line = lambda c: np.hstack(c + [np.full((h, w, 3), 255, 'u1')] * (cols - len(c))); g = []; i = 0
    groups = [[c for c, (n, *_) in zip(cells, rows) if t(people[n])] for t in (lambda p: p['age'] > 17 and p['sex'] == 'm', lambda p: p['age'] > 17 and p['sex'] == 'f', lambda p: p['age'] <= 17)] if len(cells) > 6 else [cells]
    for c in groups:
        for i in range(0, len(c), cols): g.append(line(c[i:i + cols]))
    names = [n for n in bodies.NAMES if n != 'ankle']; more = ['arm span', 'sitting height', 'shoulders with muscle', 'hips']; W = g[0].shape[1]
    if '--bare' not in a:
        s = max(.5, W / 3450.); tb = np.full((int((len(rows) + 3) * 40 * s), W, 3), 255, 'u1'); x0 = 250 * s; dx = (W - x0) / (len(names) + len(more) + 1.); put = lambda t, x, y, c=(30, 30, 30), z=.62: cv2.putText(tb, t, (int(x), int(y)), 0, z * s, c, max(1, int(1.5 * s)), cv2.LINE_AA)
        put('cm (difference to the usual measure for this sex, age and height). Head to trunk are built to measure; span, sitting height, width with muscle and hips come out by themselves: the check. Usual: Drillis and Contini, de Leva, ANSUR, CDC, Snyder, from memory.', 10 * s, 26 * s, (90, 90, 90), .6); [put(n, x0 + i * dx, 64 * s, (150, 60, 20), .6) for i, n in enumerate(['heads'] + names + [q.replace('shoulders with muscle', 'with muscle') for q in more])]
        for j, (name, m, n, o) in enumerate(rows):
            y = (104 + 40 * j) * s; put(name, 10 * s, y); put('%.2f' % m['heads'], x0, y)
            for i, (v, u) in enumerate([(m[q], n[q]) for q in names] + [o[q] for q in more]): e = round(100 * (v / u - 1)); put('%.1f (%+d%%)' % (100 * v, e) if e else '%.1f (0%%)' % (100 * v), x0 + (i + 1) * dx, y, (30, 30, 30) if abs(e) <= 5 else (40, 40, 200))
        g.append(tb)
    out = np.vstack(g); q = int(get('--quality', 84)); cv2.imwrite(a[0], out, [cv2.IMWRITE_JPEG_QUALITY, q]); print(a[0], out.shape[1], out.shape[0])


if __name__ == '__main__': main()
