#!/usr/bin/env python3
"""strobe.py FILM [from=N to=N] [sheet=OUT.jpg]      frames counted from 0

Two faults that nobody sees in a single picture, and that are plain to see in the running film:
1. Light that pumps: an area without a moving outline gets brighter and comes back (or darker and back) by more than 2 levels of 255, on at least 3 % of the picture, twice or more.
2. Paper that jumps: the outlines stay where they are, and the grain inside them is another one from drawing to drawing (4 % of the picture or more). It happens when the place of the paint on the
   paper hangs on something that changes with time, for example on its colour. The cure: one piece of paper for each surface, chosen by its name.
Both name places to LOOK at. A spark, a lamp that flares, a camera that follows somebody and running lights are named too. sheet=OUT.jpg puts beside every place the picture and what changed, six
times as strong: the fault is a cloudy pattern inside a shape that stands still.
Prints for every place: first and last frame, how often, how much of the picture, how strong, where (x0,y0,x1,y1 of 1920 x 1080). About a second of the processor for 100 frames.
Ends with 0 = nothing found, 1 = something to look at. The unsafe kind of flicker (the whole picture) is found by  filmcheck.py flicker."""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import os
import subprocess
import sys
import cv2
import numpy as np
cv2.setNumThreads(1)
FF, W, H, CELL = os.environ.get('FFMPEG', 'ffmpeg'), 480, 270, 10
r, c = H // CELL, W // CELL
cells = lambda d: d[:r * CELL, :c * CELL].reshape(r, CELL, c, CELL).transpose(0, 2, 1, 3).reshape(r, c, -1)


def pictures(files, gray=True, size=(W, H)):
    """(number, picture) of films one after the other; files: [(first number, path, from, to or None)]"""
    w, h = size; k = w * h * (1 if gray else 3)
    for n, f, a, b in files:
        cut = (['-ss', f'{max(0, (a - .5) / 24):.5f}'] if a else []) + ['-i', str(f)] + (['-frames:v', str(b - a)] if b else [])
        p = subprocess.Popen([FF, '-v', 'error', *cut, '-fps_mode', 'passthrough', '-vf', f'scale={w}:{h}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray' if gray else 'bgr24', '-'], stdout=subprocess.PIPE)
        i = n
        while len(q := p.stdout.read(k)) == k:
            yield i, np.frombuffer(q, 'u1').reshape(h, w, *(() if gray else (3,)))
            i += 1
        p.stdout.close(); p.wait()


class Light:
    """Every cell of 40 by 40 pixels as a line of brightness over time; a place counts where the line turns round and has turned the other way less than a second and a half ago.
    A cell's change is the middle value inside it, so an outline that crosses it does nothing; where half of a cell changes differently from the other half something moves, and its line begins anew."""

    def __init__(self, least=2., quick=36):
        self.least, self.quick, self.hits, self.v = least, quick, [], None

    def step(self, i, d):
        if self.v is None or np.abs(d).mean() > 14:                      # the first picture, or a cut
            self.v, self.lo, self.hi, self.way, self.turned = np.zeros((r, c)), np.zeros((r, c)), np.zeros((r, c)), np.zeros((r, c), int), np.full((r, c), -999)
            if np.abs(d).mean() > 14: return
        q = cells(d); m = np.median(q, 2); v, lo, hi, way, turned, least = self.v, self.lo, self.hi, self.way, self.turned, self.least
        loose = (np.abs(q - m[..., None]) > np.maximum(4, .5 * np.abs(m))[..., None]).mean(2) > .4
        loose |= np.abs(m) > 34                                          # so much at once is no light: a thing has covered the place
        v = v + m
        v[loose] = lo[loose] = hi[loose] = 0; way[loose] = 0; turned[loose] = -999
        hi, lo = np.where(way >= 0, np.maximum(hi, v), hi), np.where(way <= 0, np.minimum(lo, v), lo)
        down, up = (way >= 0) & (hi - v >= least), (way <= 0) & (v - lo >= least)
        size = np.where(down, hi - v, np.where(up, v - lo, 0)); turn = down | up
        both = turn & (way != 0) & (i - turned <= self.quick)
        self.way = np.where(down, -1, np.where(up, 1, way)); self.lo, self.hi = np.where(down, v, lo), np.where(up, v, hi); self.turned = np.where(turn, i, turned); self.v = v
        if both.any(): self.hits.append((i, both.mean() * 100, float(size[both].max()), both))

    def places(self, area=3., gap=20):
        """Turns close after each other in time are one place; it counts when `area` percent of the picture turn within five frames, twice or more."""
        out = []
        for i, share, v, m in self.hits:
            if out and i - out[-1]['last'] <= gap: q = out[-1]
            else: q = dict(first=i, last=i, level=0., map=np.zeros(m.shape, int), at=[]); out.append(q)
            q['last'] = i; q['level'] = max(q['level'], v); q['map'] += m; q['at'].append((i, share))
        good = []
        for q in out:
            steps = {}
            for i, s in q['at']: steps[i // 5] = steps.get(i // 5, 0) + s
            q['n'], q['most'] = sum(s >= area for s in steps.values()), max(steps.values()); top = max(q['at'], key=lambda k: k[1])[0]; q['pair'] = (None, top)
            if q['n'] >= 2: good.append(q)
        return good


class Paper:
    """A pair of neighbouring drawings with the same outlines (at least 70 % of the strong ones stand still) in which the brightness changes in patches, up here and down there."""

    def __init__(self, area=4., least=1.1):
        self.area, self.least, self.hits = area, least, []

    def step(self, j, i, a, x, d):
        if np.abs(d).mean() > 14: return
        a, x = a.astype(np.float32), x.astype(np.float32); ea, ex = a - cv2.blur(a, (5, 5)), x - cv2.blur(x, (5, 5)); strong = np.abs(ea) > 14
        if strong.sum() < 800 or (np.abs(d)[strong] < 9).mean() < .7: return
        q = cells(d); m = np.median(q, 2); loose = (np.abs(q - m[..., None]) > np.maximum(6, 1.5 * np.abs(m))[..., None]).mean(2) > .3
        moved = cv2.dilate((cells(np.abs(ex - ea) > 14).sum(2) >= 3).astype('u1'), np.ones((3, 3), 'u1')) > 0      # an outline went or came here or next to it
        m[loose | moved] = 0; rough = np.abs(m - cv2.blur(m, (3, 3))); hit = (rough > self.least) & (np.abs(m) < 30)
        if hit.mean() * 100 >= self.area: self.hits.append((j, i, hit.mean() * 100, float(np.abs(m[hit]).max()), hit))

    def places(self, gap=30):
        out = []
        for j, i, share, v, m in self.hits:
            if out and j - out[-1]['last'] <= gap: q = out[-1]
            else: q = dict(first=j, last=i, n=0, level=0., most=0., map=np.zeros(m.shape, int)); out.append(q)
            q['last'] = i; q['n'] += 1; q['level'] = max(q['level'], v); q['map'] += m
            if share > q['most']: q['most'], q['pair'] = share, (j, i)
        return out


def sheet(P, files, out):
    """Beside every place: the picture and the difference to the drawing before, six times as strong."""
    want = {n for q in P for n in (q['pair'][1] - 2 if q['pair'][0] is None else q['pair'][0], q['pair'][1])}; got = {}
    for n, f, a, b in files:
        for k in sorted(w for w in want if n <= w and (b is None or w < n + b - a)):
            for i, x in pictures([(k, f, a + k - n, a + k - n + 1)], False): got.setdefault(i, x)
    rows = []
    for q in P:
        j, i = q['pair']; j = i - 2 if j is None else j
        if j not in got or i not in got: continue
        d = ((got[i].astype(np.float32) - got[j]) * 6 + 128).clip(0, 255).astype('u1'); p = np.hstack([got[i], d]).copy()
        cv2.putText(p, f"{q['name']} {q['first']}-{q['last']}: {j} > {i}", (6, 18), 0, .5, (0, 0, 255), 2); rows.append(p)
    if rows:
        rows += [np.zeros_like(rows[0])] * (len(rows) % 2); cv2.imwrite(out, np.vstack([np.hstack(rows[i:i + 2]) for i in range(0, len(rows), 2)]), [1, 88])


class Eye:
    """Both faults, fed with every picture in order (480 x 270, grey)."""

    def __init__(self):
        self.light, self.paper, self.last = Light(), Paper(), None

    def feed(self, i, x):
        if self.last is not None:
            j, y = self.last
            if np.abs(x[::2, ::2].astype(np.int16) - y[::2, ::2]).max() < 3: return          # the same drawing once more
            d = x.astype(np.float32) - y; self.light.step(i, d); self.paper.step(j, i, y, x, d)
        self.last = (i, x)

    def places(self):
        """[places], each with name, first, last, n, level, most, box in 1920 x 1080"""
        P = [dict(q, name='light') for q in self.light.places()] + [dict(q, name='paper') for q in self.paper.places()]
        for q in P:
            ys, xs = np.nonzero(q['map'] >= max(1, q['map'].max() / 2)); q['box'] = [int(k) * CELL * 4 for k in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)]
        return P


def look(files):
    """-> (pictures read, [places])"""
    eye, n = Eye(), 0
    for i, x in pictures(files):
        n += 1
        eye.feed(i, x)
    return n, eye.places()


def main(words):
    opt = dict(w.split('=', 1) for w in words if '=' in w); pos = [w for w in words if '=' not in w]
    if not pos: raise SystemExit(__doc__)
    a = int(opt.get('from', 0)); files = [(a, pos[0], a, int(opt['to']) if 'to' in opt else None)]
    n, P = look(files)
    for name, say in (('light', 'where light pumps'), ('paper', 'where the paper may jump')):
        R = [q for q in P if q['name'] == name]; print(f"{n} pictures read; {len(R)} places {say}" + (':' if R else ''))
        for q in R:
            print(f"  {q['first']}-{q['last']} ({q['first'] // 24 // 60}:{q['first'] / 24 % 60:04.1f})  {q['n']} times, up to {q['level']:.0f} levels, at most {q['most']:.0f} % of the picture at once, box {','.join(map(str, q['box']))}")
    if 'sheet' in opt: sheet(P, files, opt['sheet'])
    return bool(P)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
