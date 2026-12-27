#!/usr/bin/env python3
"""filmstats.py: measure the cuts, the camera, the drawings and the size of the movements of any film.

    python3 filmstats.py FILM [--name NAME] [--from S] [--to S] [--out FOLDER] [--sheet] [--heat quiet|talk|tense|wild]
    python3 filmstats.py FILM --watch S PICTURES [--out FOLDER]        a strip that shows what the program sees
    python3 filmstats.py --name NAME --out FOLDER --scene office:36-68 camera places in scenes marked by a person
    python3 filmstats.py --plan LAYOUTS.json                           the cuts of a film that is only planned
    python3 filmstats.py --table --out FOLDER                          all films of the folder side by side

Leave titles and credits out with --from and --to. It needs ffmpeg, numpy and opencv and about 500 MB of memory;
on a busy computer it takes about as long as the film lasts. It writes NAME.shots.csv, NAME.cuts.csv, NAME.moves.csv
and NAME.json and prints the values beside those of professional films (RANGES below). --sheet draws every cut as a
pair of pictures and the first picture of every shot.

ALWAYS LOOK AT THE SHEET. In seven professional films the eye had to correct 93 of 520 changes of shot:
explosions, flashes, whip pans and fast poses before a plain ground look like cuts, a dissolve under a moving
camera is missed. In films made by code (hard cuts, clean pictures) it was right in all 80 pairs that were looked at.
A range is not a target: a film may lie outside it for a reason, but somebody must know the reason.

What the words mean
  picture      one picture of the film (24 a second)
  new drawing  a picture in which something visible is different from the last one, the camera taken away
  place        one connected area in which something moves; places closer than 10% of the height are one
  small        all the places together cover less than 2.5% of the picture: a mouth, eyes, a finger
  step         how far a thing travels from one new drawing to the next, in % of the height of the picture
  movement     new drawings of one place that follow each other without a stop of more than 6 pictures
How it avoids being fooled: black borders are cut off; copies at 30 pictures a second that repeat every fifth
picture are brought back to 24; a difference counts only when it lies outside the values of the neighbouring
pixels (so a trembling scan or half a pixel of drift is nothing new) and above the noise of this copy; a spot
that is there for one picture only (dirt) does not count; flicker of the light is levelled out; on scanned prints
spots under 0.4% of the picture and thin scratches are left out (so a small mouth far away is missed there).
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import right_python; right_python.go()
import argparse, csv, hashlib, json, math, os, subprocess, sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
import heat

cv2.setNumThreads(1 if os.environ.get('STAGE_ONE_THREAD') else 2)
FF, FP = os.environ.get('FFMPEG', 'ffmpeg'), os.environ.get('FFPROBE', 'ffprobe')
H = 360                         # lines of the working picture
K3 = np.ones((3, 3), np.uint8)
SMALL, STOP, REST = 2.5, 6, 8


# ---------------------------------------------------------------- reading
def probe(film):
    o = subprocess.run([FP, '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height,avg_frame_rate,sample_aspect_ratio:format=duration', '-of', 'json', film],
                       capture_output=True, text=True, check=True).stdout
    j = json.loads(o); s = j['streams'][0]
    a, b = s['avg_frame_rate'].split('/')
    r = s.get('sample_aspect_ratio', '1:1').replace('N/A', '1:1').split(':')
    r = float(r[0]) / float(r[1]) if float(r[0]) and float(r[1]) else 1.
    return s['width'], s['height'], float(a) / float(b), float(j['format']['duration']), r


def read(film, vf, w, h, start=0., length=None, grey=False):
    cmd = [FF, '-v', 'fatal', '-threads', '2'] + (['-ss', '%.4f' % start] if start else []) + ['-i', film]
    cmd += (['-t', '%.4f' % length] if length else []) + ['-map', '0:v:0', '-vf', vf + ',scale=%d:%d:flags=area,format=%s' % (w, h, 'gray' if grey else 'bgr24')]
    p = subprocess.Popen(cmd + ['-fps_mode', 'passthrough', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE, bufsize=1 << 22)
    n = w * h * (1 if grey else 3)
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n: break
            yield np.frombuffer(b, np.uint8).reshape((h, w) if grey else (h, w, 3))
    finally:
        p.stdout.close(); p.kill(); p.wait()


def block_noise(d):
    """the strongest difference in the middle one of all the blocks of 40 pixels"""
    h, w = d.shape; b = d[:h // 40 * 40, :w // 40 * 40].reshape(h // 40, 40, w // 40, 40).max((1, 3)); return float(np.median(b))


def look_at_copy(film, a, b):
    """black borders, repeated pictures, noise of this copy"""
    w, h, fps, dur, sar = probe(film); b = min(b, dur)
    ww, hh = int(round(w * sar * H / h / 2)) * 2, H
    top = np.zeros((hh, ww), np.uint8)
    pool = ThreadPoolExecutor(4)
    for g in pool.map(lambda t: next(read(film, 'null', ww, hh, t, .09, True), None), np.linspace(a + .03 * (b - a), a + .95 * (b - a), 24)):
        if g is not None: top = cv2.max(top, g)
    rows, cols = np.flatnonzero(np.percentile(top, 90, 1) > 32), np.flatnonzero(np.percentile(top, 90, 0) > 32)
    y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    crop = 'null'
    if (y1 - y0) < .985 * hh or (x1 - x0) < .985 * ww:
        crop = 'crop=%d:%d:%d:%d' % (int((x1 - x0 - 4) * w / ww) // 2 * 2, int((y1 - y0 - 4) * h / hh) // 2 * 2, int((x0 + 2) * w / ww) // 2 * 2, int((y0 + 2) * h / hh) // 2 * 2)
        aspect = (x1 - x0 - 4) / (y1 - y0 - 4)
    else: aspect = ww / hh
    W = int(round(H * aspect / 2)) * 2
    # noise and repeats, from 30 places of 21 pictures
    noise, slot = [], []
    for g in pool.map(lambda t: [cv2.GaussianBlur(x, (3, 3), 0) for x in read(film, crop, W, H, t, 21 / fps, True)], np.linspace(a + .02 * (b - a), a + .97 * (b - a), 30)):
        noise += [block_noise(outside(x, y)) for x, y in zip(g, g[1:])]
        m = [float(np.abs(x.astype(np.int16) - y).mean()) for x, y in zip(g, g[1:])]
        if len(m) >= 20 and np.median(m) > .5:
            f = np.array(m[:20]).reshape(4, 5); r = [f[:, k].max() / (np.median(np.delete(f, k, 1)) + 1e-6) for k in range(5)]; slot.append(min(r))
    pulled = 29 < fps < 31 and len(slot) > 4 and np.mean(np.array(slot) < .45) > .5
    n = float(np.percentile(noise, 25)); grey = float(np.clip(1.5 * n + 5, 9, 22))
    vf = crop + (',decimate' if pulled else '')
    return dict(w=w, h=h, fps_file=fps, fps=fps * .8 if pulled else fps, pulled=bool(pulled), slot=[round(float(x), 2) for x in slot], dur=b, vf=vf, W=W, noise=n, grey=grey, old=n >= 2)


# ---------------------------------------------------------------- comparing two pictures
def outside(a, b):
    """how far every pixel lies outside the range of its neighbours in the other picture"""
    r = cv2.max(cv2.subtract(a, cv2.dilate(b, K3)), cv2.subtract(cv2.erode(b, K3), a))
    q = cv2.max(cv2.subtract(b, cv2.dilate(a, K3)), cv2.subtract(cv2.erode(a, K3), b))
    return cv2.max(r, q)


def level(a, b):
    d = float(np.median(a[::8, ::8].astype(np.int16) - b[::8, ::8]))
    return a if abs(d) < 1 else (cv2.add(a, -d) if d < 0 else cv2.subtract(a, d))


def newly(ref, cur, grey):
    """mask of what differs"""
    if (cv2.absdiff(ref, cur) > grey).sum() < 6: return None
    m = (outside(level(cur, ref), ref) > grey).astype(np.uint8)
    m &= (cv2.boxFilter(m, -1, (3, 3), normalize=False) >= 3).astype(np.uint8)
    return m if m.sum() >= 12 else None


def edges(m):
    h, w = m.shape
    return sum(z.mean() > .01 for z in (m[:, :w // 5], m[:, -(w // 5):], m[:h // 5], m[-(h // 5):]))


def spread_points(g):
    h, w = g.shape
    e = cv2.cornerMinEigenVal(g, 5); e[:8], e[-8:], e[:, :8], e[:, -8:] = 0, 0, 0, 0
    top = cv2.dilate(e, np.ones((9, 9), np.uint8)); p = []
    for y in range(0, h - 59, 60):
        for x in range(0, w - 59, 60):
            b = e[y:y + 60, x:x + 60]; ys, xs = np.nonzero((b == top[y:y + 60, x:x + 60]) & (b > 2e-5))
            for i in np.argsort(-b[ys, xs])[:6]: p.append((xs[i] + x, ys[i] + y))
    return np.array(p, np.float32).reshape(-1, 1, 2)


def camera(a, b, least=.25):
    """the way the whole picture moves from a to b: (dx, dy, growth, turn) about the middle, or None"""
    h, w = a.shape; p = spread_points(a)
    if len(p) < 14: return None
    q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, winSize=(21, 21), maxLevel=4)
    r, bk, _ = cv2.calcOpticalFlowPyrLK(b, a, q, None, winSize=(21, 21), maxLevel=4)
    good = (ok.ravel() == 1) & (bk.ravel() == 1) & (np.abs(r - p).reshape(-1, 2).max(1) < .6)
    p, q = p[good].reshape(-1, 2), q[good].reshape(-1, 2)
    if len(p) < 14: return None
    c = np.array([w / 2, h / 2], np.float32)
    m, inl = cv2.estimateAffinePartial2D(p - c, q - c, method=cv2.RANSAC, ransacReprojThreshold=.9, maxIters=800)
    if m is None: return None
    i = inl.ravel() == 1; P = p[i]
    side = sum(k > 1 for k in ((P[:, 0] < .25 * w).sum(), (P[:, 0] > .75 * w).sum(), (P[:, 1] < .25 * h).sum(), (P[:, 1] > .75 * h).sum()))
    g = math.hypot(m[0, 0], m[1, 0]); v = (float(m[0, 2]), float(m[1, 2]), g, math.atan2(m[1, 0], m[0, 0]))
    if i.sum() < 14 or not .7 < g < 1.4 or way(v, w) < least: return None
    if i.mean() >= .4 and side >= 3: return v
    # a soft background has no points to follow: then the whole picture must fit better after the shift
    if i.mean() < .3 or side < 2 or way(v, w) < 1.5: return None
    d0 = cv2.blur(cv2.absdiff(a, b), (40, 40))[20::40, 20::40].astype(float); d1 = cv2.blur(cv2.absdiff(shifted(a, v), b), (40, 40))[20::40, 20::40]; on = d0 > 1.5
    return v if on.mean() > .4 and (d1[on] < .5 * d0[on]).mean() > .7 else None


def way(v, w): return max(math.hypot(v[0], v[1]), abs(v[2] - 1) * w / 2, abs(v[3]) * w / 2)


def shifted(g, v, border=cv2.BORDER_REPLICATE):
    h, w = g.shape; c, s = v[2] * math.cos(v[3]), v[2] * math.sin(v[3])
    m = np.array([[c, -s, w / 2 + v[0] - c * w / 2 + s * h / 2], [s, c, h / 2 + v[1] - s * w / 2 - c * h / 2]])
    return cv2.warpAffine(g, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=border)


def in_place(a, b):
    """the same camera on the same thing: the outlines stay where they are, only light, pose or colour jumps"""
    q = []
    for x in (a, b):
        g = cv2.GaussianBlur(cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (160, 90), interpolation=cv2.INTER_AREA), (3, 3), 0).astype(np.float32); q.append(np.log1p(np.hypot(cv2.Sobel(g, 5, 1, 0), cv2.Sobel(g, 5, 0, 1))))
    if min(q[0].std(), q[1].std()) < 1e-3: return False
    return np.corrcoef(q[0].ravel(), q[1].ravel())[0, 1] > .72


def unexplained(a, b):
    """small colour pictures: how much of b cannot be found in a within a tenth of the width (0 to 255)"""
    h, w = b.shape[:2]; best = np.full((h, w), 255, np.uint8); pad = cv2.copyMakeBorder(a, 8, 8, 10, 10, cv2.BORDER_REPLICATE)
    for dy in range(-8, 9, 2):
        for dx in range(-10, 11, 2):
            d = cv2.absdiff(b, pad[8 + dy:8 + dy + h, 10 + dx:10 + dx + w]).max(2); best = cv2.min(best, cv2.blur(d, (9, 9)))
    return float(best.mean())


# ---------------------------------------------------------------- one shot
class Shot:
    def __init__(s, first, film):
        s.first, s.f, s.n = first, film, 0
        s.ref = None; s.old = deque(maxlen=7); s.new = []; s.cam = []; s.tracks = []; s.wide = []; s.state = []; s.live = []; s.last4 = deque(maxlen=4); s.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST); s.unsure = 0

    def add(s, g, nxt):
        """g: this picture; nxt: the next one of the same shot or None"""
        t = s.n; s.n += 1; s.old.append(g); W, G = s.f['W'], s.f['grey']; new = moved = False
        # camera: every third picture against six before
        v = None
        if len(s.old) == 7 and t % 3 == 0:
            d = cv2.absdiff(s.old[0], g) > G
            if edges(d) >= 3: v = camera(s.old[0], g)
            s.cam.append((t, v))
        if s.ref is None: s.ref = g.copy(); s.new.append(True); s.state.append([]); s.live.append((0, 0.)); return
        m = newly(s.ref, g, G); a = s.ref
        if m is not None and edges(m) >= 3 and m.mean() > .02:
            c = camera(s.ref, g)
            if c:
                a = shifted(s.ref, c); k = shifted(np.full_like(g, 255), c, cv2.BORDER_CONSTANT); moved = True
                m = newly(a, g, 1.5 * G)
                if m is not None: m &= (cv2.erode(k, np.ones((9, 9), np.uint8)) > 250).astype(np.uint8)
        if m is not None and nxt is not None and not moved:
            m2 = newly(s.ref, nxt, G)
            m = None if m2 is None else m & cv2.dilate(m2, np.ones((9, 9), np.uint8))
        comps = []
        if m is not None and m.sum() >= 12:
            j = cv2.dilate(cv2.resize(m, (W // 4, H // 4), interpolation=cv2.INTER_AREA) if False else (cv2.boxFilter(m, cv2.CV_16U, (4, 4), normalize=False)[2::4, 2::4] > 0).astype(np.uint8), np.ones((5, 5), np.uint8))
            k, lab, st, cen = cv2.connectedComponentsWithStats(j)
            full = cv2.resize(lab.astype(np.uint8 if k < 256 else np.uint16), (W, H), interpolation=cv2.INTER_NEAREST); cnt = np.bincount(full[m > 0].ravel(), minlength=k)
            for i in range(1, k):
                if cnt[i] >= 12: comps.append((i, st[i], int(cnt[i])))
            comps.sort(key=lambda x: -x[2])
            if s.f.get('old') and not moved:                        # a scanned print: dirt, scratches and weave are not drawings
                bad = [c for c in comps if c[1][4] * 16 < .004 * W * H or min(c[1][2], c[1][3]) <= 6]; comps = [c for c in comps if not any(c is b for b in bad)]
                for _, b, _ in bad: x, y, w, h = [int(q) * 4 for q in b[:4]]; s.ref[y:y + h, x:x + w] = g[y:y + h, x:x + w]
        area = sum(c[1][4] for c in comps) / (W // 4 * (H // 4)) * 100
        if moved: s.ref = g.copy()
        if comps:
            new = True
            if area > 55: s.wide.append(t)
            tiny = [c for c in comps if c[1][4] * 16 < .004 * W * H]
            if len(tiny) > 4: comps = [c for c in comps if c[1][4] * 16 >= .004 * W * H] + tiny[:1]      # snow, sparks: one thing
            for i, st_, n in comps[:12]:
                x, y, w, h = [int(q) * 4 for q in st_[:4]]; x0, y0, x1, y1 = max(0, x - 16), max(0, y - 16), min(W, x + w + 16), min(H, y + h + 16)
                step, told = None, None
                if n >= 30 and area <= 55 and st_[4] * 16 > .007 * W * H:
                    A, B = a[y0:y1, x0:x1].copy(), g[y0:y1, x0:x1].copy()
                    if min(A.shape) >= 32:                      # OpenCV's flow ends the whole program at a region under 32 rows and over 80 columns: something flat at the edge of the picture
                        big = min(A.shape) > 120
                        if big: fl = 2 * cv2.resize(s.dis.calc(cv2.resize(B, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), cv2.resize(A, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), None), (A.shape[1], A.shape[0]))
                        else: fl = s.dis.calc(B, A, None)
                        mm = m[y0:y1, x0:x1] > 0; mag = np.hypot(fl[..., 0], fl[..., 1])
                        yy, xx = np.mgrid[0:A.shape[0], 0:A.shape[1]].astype(np.float32); back = cv2.remap(A, xx + fl[..., 0], yy + fl[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                        e0, e1 = float(cv2.absdiff(A, B)[mm].mean()), float(cv2.absdiff(back, B)[mm].mean()); told = 1 - e1 / (e0 + 1e-6); step = float(np.percentile(mag[mm], 80)) / H * 100
                box = (x, y, x + w, y + h); best = None
                for tr in s.tracks:
                    if t - tr['last'] > 24: continue
                    b = tr['box']; ov = max(0, min(b[2], box[2]) - max(b[0], box[0])) * max(0, min(b[3], box[3]) - max(b[1], box[1]))
                    if ov > 0 and (best is None or ov > best[0]) and tr['last'] < t: best = (ov, tr)
                if best is None: tr = dict(ev=[], last=-99, box=box); s.tracks.append(tr)
                else: tr = best[1]
                tr['ev'].append((t, step, told, st_[4] / (W // 4 * (H // 4)) * 100, moved)); tr['last'] = t; tr['box'] = box
                if not moved: s.ref[y0:y1, x0:x1] = g[y0:y1, x0:x1]
            if len(comps) > 12 and not moved: s.ref = g.copy()
        s.seen = [[int(q) * 4 for q in c[1][:4]] for c in comps[:12]]; s.moved = moved
        # what lives now: everything that was new in the last four pictures, laid together
        s.last4.append(np.isin(lab, [c[0] for c in comps]).astype(np.uint8) if comps else None); z = [q for q in s.last4 if q is not None]
        if z:
            u = cv2.dilate(np.bitwise_or.reduce(z), np.ones((7, 7), np.uint8)); k, _, st, _ = cv2.connectedComponentsWithStats(u); ar = np.maximum(1, (np.sqrt(st[1:, 4]) - 6)) ** 2; nt = int((ar < .004 * u.size).sum()); s.live.append((k - 1 if nt <= 4 else k - nt, 100. * float(np.bitwise_or.reduce(z).sum()) / u.size))
        else: s.live.append((0, 0.))
        s.new.append(new or moved); s.state.append([(c[1][4] / (W // 4 * (H // 4)) * 100) for c in comps])

    def close(s):
        n, W, fps = s.n, s.f['W'], s.f['fps']; L = s.L
        drawn = np.array([bool(x) for x in s.state]); drawn[:1] = True
        kind = s.live
        kind = np.array(kind, float).reshape(-1, 2)
        still = kind[:, 0] == 0; small = (~still) & (kind[:, 1] <= SMALL)
        # rests: 8 pictures or more in which at most something small moves
        quiet = still | small; rests, i = [], 0
        while i < n:
            j = i
            while j < n and quiet[j]: j += 1
            if j - i >= REST: rests.append(j - i)
            i = max(j, i + 1)
        # camera
        cam = np.zeros((n, 4)); cam[:, 2] = 1
        for t, v in s.cam:
            if v: cam[max(0, t - 3):t] = (v[0] / 6, v[1] / 6, v[2] ** (1 / 6), v[3] / 6)
        e = np.max([np.hypot(cam[:, 0], cam[:, 1]), np.abs(cam[:, 2] - 1) * W / 2, np.abs(cam[:, 3]) * W / 2], 0) if n else np.zeros(0)
        moves, i = [], 0
        while i < n:
            if e[i] <= 0: i += 1; continue
            j = i
            while j < n and e[j:j + 7].any(): j += 1
            x = cam[i:j]; d, g, r = math.hypot(x[:, 0].sum(), x[:, 1].sum()), float(np.prod(x[:, 2])), float(x[:, 3].sum()); net, tot = max(d, abs(g - 1) * W / 2, abs(r) * W / 2), float(e[i:j].sum())
            if j - i >= 8:
                if net >= .35 * tot and net > .006 * W:
                    sp = e[i:j]; pk = sp.max(); soft = (sp[:max(3, len(sp) // 8)].mean() / pk, sp[-max(3, len(sp) // 8):].mean() / pk)
                    moves.append(dict(kind='pan' if d >= .8 * net else ('turn' if abs(r) * W / 2 == net else ('in' if g > 1 else 'out')), first=i, len=(j - i) / fps, shift=d / W * 100, grow=(g - 1) * 100, soft_in=soft[0], soft_out=soft[1]))
                elif tot > .01 * W: moves.append(dict(kind='shake', first=i, len=(j - i) / fps, shift=tot / W * 100, grow=0, soft_in=1, soft_out=1))
            i = j
        # movements: events of one track without a stop longer than STOP pictures
        mv = []; gaps = []
        for tr in s.tracks:
            ev, run = tr['ev'], []
            for q in ev:
                if run and q[0] - run[-1][0] > STOP: mv.append(run); run = []
                if run: gaps.append((q[0] - run[-1][0], q[3], q[4]))
                run.append(q)
            if run: mv.append(run)
        for k in range(len(mv)):
            r = mv[k]; st = [q[1] if q[1] is not None else 0 for q in r]
            mv[k] = dict(first=r[0][0], pictures=r[-1][0] - r[0][0] + 1, drawings=len(r), area=round(float(np.max([q[3] for q in r])), 2), path=round(float(sum(st)), 2), steps=' '.join('%.2f' % q for q in st), told=round(float(np.mean([q[2] for q in r if q[2] is not None] or [0])), 2), cam=int(any(q[4] for q in r)))
        line = ''.join('.' if a else '-' if b else str(min(9, int(k))) for a, b, k in zip(still, small, kind[:, 0]))      # picture by picture: . nothing moves, - something small, otherwise how many places
        return dict(first=s.first, how=s.how, line=line, n=n, seconds=L, new_any=int(sum(s.new)), new_drawn=int(drawn.sum()), still=int(still.sum()), small=int(small.sum()), one=int((~quiet & (kind[:, 0] <= 1)).sum()), two=int((~quiet & (kind[:, 0] == 2)).sum()), three=int((~quiet & (kind[:, 0] >= 3)).sum()), places=float(kind[:, 0].sum()), wide=len(s.wide), same=int(n - drawn.sum()), rests=rests, moves=moves, cam_n=int(sum(m['len'] for m in moves if m['kind'] != 'shake') * fps), shake_n=int(sum(m['len'] for m in moves if m['kind'] == 'shake') * fps), gaps=gaps, mv=mv)


# ---------------------------------------------------------------- the cuts
class Alike:
    def __init__(s): s.o = cv2.SIFT_create(1400, contrastThreshold=.02); s.c = {}
    def points(s, im):
        """(places of the points, their descriptions: whole numbers from 0 to 255)"""
        k, p = s.o.detectAndCompute(im, None); return np.float32([q.pt for q in k]).reshape(-1, 2), None if p is None else p.astype(np.uint8)
    def f(s, k, jpg):
        if k not in s.c: s.c[k] = s.points(cv2.imdecode(jpg, 0))
        return s.c[k]
    def __call__(s, a, b, W, z=1):
        (k, p), (l, q) = a, b
        if p is None or q is None or len(k) < 12 or len(l) < 12: return 0., 1., 0.
        p, q = p.astype(np.float32), q.astype(np.float32); d = (p * p).sum(1)[:, None] + (q * q).sum(1) - 2 * (p @ q.T)      # exact, the numbers are whole; ten times as fast as a matcher
        row = np.arange(len(p)); near = d.argmin(1); one = d[row, near]; d[row, near] = np.inf; m = np.flatnonzero(np.sqrt(one).astype(float) < .78 * np.sqrt(d.min(1)).astype(float))
        if len(m) < 10: return 0., 1., 0.
        P, Q = z * k[m], z * l[near[m]]; M, ok = cv2.estimateAffinePartial2D(P, Q, method=cv2.RANSAC, ransacReprojThreshold=5)
        if M is None: return 0., 1., 0.
        ok = ok.ravel() > 0
        if ok.sum() < 8: return 0., 1., 0.
        cell = {(int(x // 40), int(y // 40)) for x, y in Q[ok]}; mid = M @ np.array([W / 2, H / 2, 1.])
        return len(cell) / (W / 40 * H / 40), float(np.hypot(M[0, 0], M[1, 0])), float(np.hypot(mid[0] - W / 2, mid[1] - H / 2)) / W


def boundaries(film, F, a, length):
    """first pass, on tiny pictures: where one shot ends and the next begins.
    A cut: this picture cannot be found in the one before, though its neighbours find each other.
    A dissolve: the pictures between are the mix of both ends. A fade: through black.
    A jump in place is no cut: the outlines stay, only the light, a pose or a colour jumps."""
    s = Seam(F['W'])
    for x in read(film, F['vf'], s.w, 180, a, length): s.feed(x)
    cuts, place = [], []
    for i in sorted(s.cand):
        k = s.kind(i)
        if k: (place if k == 'place' else cuts).append(i)
    soft = slow(s.S, cuts)
    return sorted([(i, i, 'cut') for i in cuts if not any(p <= i <= q for p, q, _ in soft)] + soft), place, len(s.S)


class Seam:
    """Fed with tiny pictures (Seam.w x 180) in order: where one of them cannot be found in the one before, and whether that is a cut or a jump in place."""
    def __init__(s, W):
        s.w = int(round(W / 4)) * 2; s.S, s.u, s.cand, s.big = [], [], {}, None
        s.al = Alike(); s.al.o = cv2.SIFT_create(700, contrastThreshold=.015)

    def feed(s, x):
        q = cv2.resize(x, (64, 36), interpolation=cv2.INTER_AREA); e = 0. if not s.S else float(cv2.absdiff(q, s.S[-1]).mean()); v = unexplained(s.S[-1], q) if e > 3.5 else 0.
        if v > 5:
            t = len(s.S); s.cand[t] = in_place(s.big, x)
            if not s.cand[t]:                                        # is it the same camera, only something very fast in front of it?
                z = s.al(s.al.points(s.big), s.al.points(x), 2 * s.w, 2); s.cand[t] = z[0] > .10 and .95 < z[1] < 1.053 and z[2] < .04
        s.S.append(q); s.u.append(v); s.big = x.copy()

    def kind(s, i):
        """'cut', 'place' (a jump in place) or None. It has to know six pictures after i, if there are so many."""
        S, u, t = s.S, np.array(s.u[max(0, i - 6):i + 7]), len(s.S); m = i - max(0, i - 6)
        near = np.sort(np.r_[u[:m], u[m + 1:]])
        clear = len(near) >= 3 and u[m] > 2.6 * near[len(near) // 2] + 3 and u[m] > 1.25 * near[-2]
        if not clear:                                               # a cut in the middle of fast action: both sides hold together better than they fit each other
            if u[m] < 20 or i < 6 or i + 5 >= t or u[m] < u[max(0, m - 3):m + 4].max(): return None
            inner = max(unexplained(S[i - 6], S[i - 1]), unexplained(S[i - 3], S[i - 1]), unexplained(S[i], S[i + 5]), unexplained(S[i], S[i + 2]))
            if min(unexplained(S[p], S[q]) for p in (i - 1, i - 6) for q in (i, i + 5)) < 1.25 * inner: return None
        # a flash comes back to the picture before within 5 pictures
        if any(unexplained(S[i - 1], S[k]) < .35 * u[m] for k in range(i + 1, min(t, i + 6))) or any(unexplained(S[k], S[i]) < .35 * u[m] for k in range(max(0, i - 6), i - 1)): return None
        return 'place' if s.cand[i] else 'cut'


def slow(S, cuts):
    """[(first picture, last, 'dissolve' or 'fade')] of tiny pictures in order"""
    soft, i, t = [], 0, len(S)
    lum = np.array([float(np.percentile(q, 98)) for q in S]); mean = np.array([float(q.mean()) for q in S]); dark = lum < 26
    while i < t:                                                    # fades through black
        if not dark[i]: i += 1; continue
        j = i
        while j < t and dark[j]: j += 1
        p, q = i, j
        while p > 0 and i - p < 60 and mean[p - 1] > mean[p] + .15: p -= 1
        while q < t - 1 and q - j < 60 and mean[q + 1] > mean[q] + .15: q += 1
        if i > 0 and j < t and (i - p > 5 or q - j > 5): soft.append((p, q, 'fade'))
        i = j
    hard = np.zeros(t + 1, int); hard[cuts] = 1; hard = np.cumsum(hard); c = 8; until = -1; L = [cv2.resize(q, (32, 18), interpolation=cv2.INTER_AREA).astype(np.float32) for q in S]
    while c < t - 8:
        if c <= until or any(p - 4 <= c <= q + 4 for p, q, _ in soft): c += 2; continue
        for half in (60, 44, 32, 22, 14, 9):
            if c - half < 0 or c + half >= t or hard[c - half] != hard[c + half]: continue
            A, B, M = L[c - half], L[c + half], L[c]; ab = np.abs(A - B).mean()
            if ab < 12: continue
            r = np.abs(M - (A + B) / 2).mean() / ab; h = half // 2; r2 = (np.abs(L[c - h] - (.75 * A + .25 * B)).mean() + np.abs(L[c + h] - (.25 * A + .75 * B)).mean()) / 2 / ab
            if r > .33 or r2 > .3: continue
            far = unexplained(S[c - half], S[c + half])             # with a moving camera the mix is less exact, then both ends must be very different
            if far > (7 if r < .2 and r2 < .22 else 30) and not in_place(S[c - half], S[c + half]):
                soft.append((c - half, c + half, 'dissolve')); until = c + half + 6; break
        c += 2
    soft.sort(); one = []
    for q in soft:                                                   # two halves of one long change
        if one and q[0] - one[-1][1] < 24: one[-1] = (one[-1][0], max(q[1], one[-1][1]), 'fade' if 'fade' in (q[2], one[-1][2]) else 'dissolve')
        else: one.append(q)
    return one


def measure(film, name, a, b, out, sheet, watch=None, old=None, edges=None):
    """edges: the first picture of every shot but the first, if somebody knows them better than this program (a storyboard, a list made by hand)"""
    F = look_at_copy(film, a, b); W, fps = F['W'], F['fps']; F['from'], F['name'], F['film'] = a, name, os.path.basename(film); F['old'] = F['old'] if old is None else old == 'old'; length = F['dur'] - a if (a or b < 1e8) else None
    print('%s: %dx%d, %.3f pictures a second in the file%s; working picture %dx%d; noise %.1f, threshold %.1f%s' % (name, F['w'], F['h'], F['fps_file'], ', every fifth is a repeat: brought back to %.3f' % fps if F['pulled'] else '', W, H, F['noise'], F['grey'], ', scanned print: small spots left out' if F['old'] else ''), flush=True)
    bound, place, total = boundaries(film, F, a, length); print('  %d changes of shot: %s' % (len(bound), ', '.join('%d %s' % (sum(q[2] == k for q in bound), k) for k in ('cut', 'dissolve', 'fade'))), flush=True)
    if edges is not None:
        k = .8 if F['pulled'] else 1; soft = [q for q in bound if q[2] != 'cut']; bound = []
        for e in sorted({round(e * k) for e in edges}):
            q = next((q for q in soft if q[0] <= e <= q[1]), (e, e, 'cut')); bound += [q] if q not in bound and 0 < e < total else []
        place = [q for q in place if not any(p <= q <= r for p, r, _ in bound)]
    start = [0] + [q[1] for q in bound]; stop = [q[0] for q in bound] + [total]; mid = [0] + [(q[0] + q[1]) / 2 for q in bound] + [total]; stop = [max(p + 1, q) for p, q in zip(start, stop)]; jump = set(place)
    src = read(film, F['vf'], W, H, a, length); shots, pics, buf, k, shot, t, shut = [], {}, deque(), 0, None, 0, []
    def jpg(x): return cv2.imencode('.jpg', x, [1, 86])[1]
    def take():
        x = next(src, None)
        if x is not None: buf.append((x, cv2.GaussianBlur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (3, 3), 0)))
    take(); take(); prevx = None
    while buf:
        x, g = buf.popleft(); take()
        if shot is not None and t >= stop[k]: shots.append(shot.close()); pics[k].append(jpg(prevx)); shot = None; k += 1
        if shot is None and k < len(start) and t >= start[k]: shot = Shot(t, F); shot.L = (mid[k + 1] - mid[k]) / fps; shot.how = 'start' if k == 0 else bound[k - 1][2]; pics[k] = [jpg(x)]
        if shot is not None:
            if t in jump: shot.ref = g.copy()
            shot.add(g, buf[0][1] if buf and t + 1 < stop[k] and t + 1 not in jump else None)
            if watch is not None: watch.append((x, t / fps + a, shot.new[-1], getattr(shot, 'seen', []), getattr(shot, 'moved', False), shot.n == 1))
        prevx = x; t += 1
        if t % 4000 == 0: print('  %d:%02d' % (t / fps // 60, t / fps % 60), flush=True)
    if shot is not None: shots.append(shot.close()); pics[k].append(jpg(prevx))
    cuts, group = compose(pics, shots, F)
    F.update(pictures=t, seconds=t / fps, jumps_in_place=[round(q / fps + a, 2) for q in place], soft=[(round(p / fps + a, 2), round((q - p) / fps, 2), h) for p, q, h in bound if h != 'cut'])
    save(F, shots, cuts, group, out, name)
    if sheet:
        draw(pics, cuts, os.path.join(out, name)); draw_shots(pics, shots, group, F, os.path.join(out, name)); np.savez(os.path.join(out, name + '.pics.npz'), **{'%d_%d' % (i, k): pics[i][k] for i in pics for k in (0, 1)})
    return F


def compose(pics, shots, F, last=90., many=14, known=None):
    """what every change of shot does to the picture, and to which earlier picture it goes back.
    pics: number of the shot -> [first picture, last picture] as jpg; looks back over the last 90 seconds or 14 shots
    known: {two pictures: how alike}, from the last time, filled here"""
    known = {} if known is None else known; name = {(i, k): hashlib.md5(np.asarray(p[k]).tobytes()).hexdigest()[:16] for i, p in pics.items() for k in (0, 1)}; used = {}
    al, cuts, feats, small, W, fps, a = Alike(), [], {}, {}, F['W'], F['fps'], F['from']
    old = {z[k:k + 16] for z in known for k in (0, 16)}; todo = [q for q in name if name[q] not in old]      # points of new pictures, several at a time
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool: al.c.update(zip(todo, pool.map(lambda q: Alike().points(cv2.imdecode(pics[q[0]][q[1]], 0)), todo)))
    def ft(i, k):
        if (i, k) not in feats: feats[i, k] = al.f((i, k), pics[i][k])
        return feats[i, k]
    def pair(p, q):
        z = name[p] + name[q]
        used[z] = known[z] if z in known else [float(v) for v in al(ft(*p), ft(*q), W)]
        return used[z]
    def lay(i, k):
        if (i, k) not in small: small[i, k] = cv2.GaussianBlur(cv2.resize(cv2.imdecode(pics[i][k], 1), (32, 18), interpolation=cv2.INTER_AREA), (3, 3), 0).astype(np.float32).ravel()
        return small[i, k]
    def like(p, q): return float(np.corrcoef(p, q)[0, 1]) if min(p.std(), q.std()) > 1 else 0.
    group = list(range(len(shots)))
    for i in range(1, len(shots)):
        same, size, shift = pair((i - 1, 1), (i, 0)); back, who = 0., -1; B = lay(i, 0); layout = like(lay(i - 1, 1), B)
        for j in range(i - 2, max(-1, i - many), -1):
            if (shots[i]['first'] - shots[j]['first']) / fps > last: break
            for k in (1, 0):
                q = pair((j, k), (i, 0)); Z = lay(j, k)
                if q[0] > .16 and .8 < q[1] < 1.25 and q[2] < .2 and q[0] > back: back, who = q[0], j
                elif back < .16 and B.std() > 12 and like(Z, B) > .93 and np.abs(Z - B).mean() < 14: back, who = .16, j
            if back > .3: break
        near = same > .10 and .72 < size < 1.38 and shift < .35
        what = 'nearly the same picture' if near else ('same view, closer' if same > .08 and size >= 1.38 else ('same view, wider' if same > .08 and size <= .72 else 'another picture'))
        if near: group[i] = group[i - 1]
        elif who >= 0: group[i] = group[who]
        T = shots[i]['first'] / fps + a
        cuts.append(dict(cut=i, time='%d:%05.2f' % (T // 60, T % 60), before_s=round(shots[i - 1]['seconds'], 2), after_s=round(shots[i]['seconds'], 2), how=shots[i]['how'], what=what, same=round(same, 2), size=round(size, 2), shift=round(shift, 2), layout=round(layout, 2), back=round(back, 2), back_to=who if who >= 0 else '', setup=group[i]))
        for k in [k for k in feats if k[0] < i - many]: feats.pop(k); al.c.pop(k, None)
    known.clear(); known.update(used)
    return cuts, group


# ---------------------------------------------------------------- sums
def save(F, shots, cuts, group, out, name):
    os.makedirs(out, exist_ok=True); fps, a = F['fps'], F['from']; at = lambda t: '%d:%05.2f' % (t // 60, t % 60)
    with open(os.path.join(out, name + '.shots.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow('shot first time seconds begins setup new_pictures_s new_drawings_s still_pct small_pct one_pct two_pct three_pct places rests longest_rest_s camera camera_s wide_pct movements'.split())
        for i, s in enumerate(shots):
            n = max(1, s['n']); w.writerow([i, s['first'], at(s['first'] / fps + a), round(s['seconds'], 2), s['how'], group[i], round(s['new_any'] / n * fps, 1), round(s['new_drawn'] / n * fps, 1)] + [round(100 * s[k] / n, 1) for k in ('still', 'small', 'one', 'two', 'three')] + [round(s['places'] / n, 2), len(s['rests']), round(max(s['rests'] or [0]) / fps, 2), '+'.join(m['kind'] for m in s['moves']), round(s['cam_n'] / fps, 2), round(100 * s['wide'] / n, 1), len(s['mv'])])
    with open(os.path.join(out, name + '.cuts.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, 'cut time before_s after_s how what same size shift layout back back_to setup'.split()); w.writeheader(); w.writerows(cuts)
    with open(os.path.join(out, name + '.moves.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow('shot time pictures drawings area_pct path_pct explained camera steps_pct_of_height'.split())
        for i, s in enumerate(shots):
            for m in s['mv']: w.writerow([i, at((s['first'] + m['first']) / fps + a), m['pictures'], m['drawings'], m['area'], m['path'], m['told'], m['cam'], m['steps']])
    g = np.array([q[0] for s in shots for q in s['gaps'] if not q[2]] or [0]); holds = {str(k): int(g[g == k].sum()) for k in range(1, STOP + 1)}
    json.dump(dict(film=F, holds=holds, shots=[{k: s[k] for k in s if k not in ('gaps', 'mv')} for s in shots]), open(os.path.join(out, name + '.json'), 'w'), default=float)


def pct(x, q): return float(np.percentile(x, q)) if len(x) else float('nan')


def values(out, name):
    """all the numbers of one film, from the saved tables"""
    stem = os.path.join(out, name); j = json.load(open(stem + '.json')); S = j['shots']; fps = j['film']['fps']; C, M = [list(csv.DictReader(open(stem + e))) for e in ('.cuts.csv', '.moves.csv')]
    L = np.array([s['seconds'] for s in S]); T = L.sum(); N = sum(s['n'] for s in S); K = max(1, len(S)); hard = [c for c in C if c['how'] == 'cut'] or [dict(what='', back_to='')]; mean = lambda x: 100 * float(np.mean(x)) if len(x) else float('nan'); o = {}
    o['minutes'] = T / 60; o['shots'] = len(S)
    o['shot_mean_s'] = L.mean(); o['shot_middle_s'] = np.median(L); o['shot_p10_s'] = pct(L, 10); o['shot_p90_s'] = pct(L, 90); o['longest_shot_s'] = L.max(); o['shot_spread'] = L.std() / L.mean()
    o['shots_1.5_to_3.5s_pct'] = mean((L >= 1.5) & (L <= 3.5)); o['shots_under_1s_pct'] = mean(L < 1); o['time_in_shots_over_6s_pct'] = 100 * L[L > 6].sum() / T
    o['cut_nearly_same_pct'] = mean([c['what'].startswith('nearly') for c in hard]); o['cut_same_view_other_size_pct'] = mean([c['what'].startswith('same') for c in hard]); o['cut_same_painting_pct'] = o['cut_nearly_same_pct'] + o['cut_same_view_other_size_pct']
    o['cut_back_pct'] = mean([c['back_to'] != '' for c in hard]); o['setups_per_min'] = len({c['setup'] for c in C}) / T * 60; o['soft_changes_pct'] = 100 * sum(c['how'] != 'cut' for c in C) / max(1, len(C))
    mv = [m for s in S for m in s['moves']]; real = [m for m in mv if m['kind'] != 'shake']; has = lambda *k: 100 * sum(any(m['kind'] in k for m in s['moves']) for s in S) / K
    o['camera_shots_pct'] = has('pan', 'in', 'out', 'turn'); o['camera_time_pct'] = 100 * sum(s['cam_n'] for s in S) / N; o['pan_shots_pct'] = has('pan'); o['in_shots_pct'] = has('in'); o['out_shots_pct'] = has('out'); o['shake_shots_pct'] = has('shake')
    o['camera_moves'] = len(real); o['camera_move_s'] = pct([m['len'] for m in real], 50); o['pan_way_pct'] = pct([m['shift'] for m in real if m['kind'] == 'pan'], 50); o['pan_speed_pct_s'] = pct([m['shift'] / m['len'] for m in real if m['kind'] == 'pan'], 50); o['push_growth_pct'] = pct([abs(m['grow']) for m in real if m['kind'] in ('in', 'out')], 50); o['push_speed_pct_s'] = pct([abs(m['grow']) / m['len'] for m in real if m['kind'] in ('in', 'out')], 50)
    o['camera_first_speed'] = pct([m['soft_in'] for m in real], 50); o['camera_last_speed'] = pct([m['soft_out'] for m in real], 50)
    o['new_pictures_s'] = sum(s['new_any'] for s in S) / N * fps; o['new_drawings_s'] = sum(s['new_drawn'] for s in S) / N * fps
    for k in ('still', 'small', 'one', 'two', 'three'): o[k + '_pct'] = 100 * sum(s[k] for s in S) / N
    o['large_moves_pct'] = o['one_pct'] + o['two_pct'] + o['three_pct']; o['places_at_once'] = sum(s['places'] for s in S) / max(1, N - sum(s['still'] for s in S))
    h = {int(k): v for k, v in j['holds'].items()}; n = max(1, sum(h.values()))
    for k in range(1, STOP + 1): o['stays_%d_pct' % k] = 100 * h.get(k, 0) / n
    long = [s for s in S if s['seconds'] >= 1]; o['shots_without_rest_pct'] = mean([not s['rests'] for s in long]); r = [x / fps for s in S for x in s['rests']]; o['rest_middle_s'] = pct(r, 50); o['rest_time_pct'] = 100 * sum(r) / (N / fps)
    q = [m for m in M if float(m['area_pct']) > 1 and m['camera'] == '0']; way = [m for m in q if float(m['path_pct']) >= 4]; num = lambda m: np.array([float(x) for x in m['steps_pct_of_height'].split()])
    st = np.concatenate([num(m) for m in q if float(m['explained']) >= .3] or [np.zeros(0)]); st = st[st > 0]; o['movements_per_min'] = len(way) / T * 60; o['movement_way_pct'] = pct([float(m['path_pct']) for m in way], 50); o['movement_s'] = pct([int(m['pictures']) / fps for m in way], 50); o['sudden_pct'] = mean([int(m['drawings']) <= 2 for m in way])
    o['step_middle_pct'] = pct(st, 50); o['step_p90_pct'] = pct(st, 90); o['step_p98_pct'] = pct(st, 98)
    g = [(num(m), m) for m in way if int(m['drawings']) >= 4 and float(m['explained']) >= .3]; o['speed_pct_s'] = pct([x.sum() / int(m['pictures']) * fps for x, m in g], 50); o['fast_movements_pct'] = mean([x.max() >= 6 for x, m in g])
    g = [x[x > 0] for x, _ in g if (x > 0).sum() >= 4]; o['largest_to_mean_step'] = pct([x.max() / x.mean() for x in g], 50); o['first_step_of_largest'] = pct([x[0] / x.max() for x in g], 50); o['last_step_of_largest'] = pct([x[-1] / x.max() for x in g], 50); o['movements_measured'] = len(g)
    return {k: (None if x is None or x != x else round(float(x), 2)) for k, x in o.items()}


# professional films measured with this program on 23 December 2026: lowest, middle half, highest (see RANGE_FILMS)
RANGE_FILMS = 'Superman: The Mad Scientist (1941), Private Snafu: The Goldbrick (1943), Destination Earth (1956), Colonel Bleep: Exposed (1957), Morevna 3 (2017), Hero (2018), Wing It! (2023)'
RANGES = {
    'shot_mean_s': (2.93, 3.69, 5.76, 7.3),
    'shot_middle_s': (2.23, 2.93, 4.92, 5.76),
    'shot_spread': (0.62, 0.705, 0.805, 0.83),
    'shots_1.5_to_3.5s_pct': (13.4, 27.8, 41.4, 53.3),
    'time_in_shots_over_6s_pct': (26.4, 38.4, 61.6, 80.2),
    'longest_shot_s': (10.9, 14.9, 24.3, 27),
    'cut_nearly_same_pct': (0, 0, 1.93, 2.78),
    'cut_same_painting_pct': (0, 0.52, 2.46, 5.17),
    'cut_back_pct': (0, 3.98, 11.3, 26.1),
    'setups_per_min': (7.4, 8.71, 15.9, 19.8),
    'soft_changes_pct': (1.69, 15.4, 26.5, 32.5),
    'camera_shots_pct': (22, 28.4, 47.8, 62.8),
    'pan_shots_pct': (6.78, 21.6, 40.9, 46.3),
    'in_shots_pct': (3.33, 3.82, 8.45, 11.9),
    'out_shots_pct': (0, 1.7, 9.12, 11.9),
    'camera_time_pct': (11.3, 14.5, 42.9, 51.3),
    'new_drawings_s': (16.4, 17.4, 19.6, 20.1),
    'still_pct': (3.91, 4.83, 8.71, 14.3),
    'small_pct': (2.32, 3.54, 9.82, 25.5),
    'large_moves_pct': (67.6, 81.2, 90.2, 93.8),
    'three_pct': (12.7, 17.9, 44.5, 49.8),
    'rest_time_pct': (3.57, 4.8, 14.8, 21),
    'shots_without_rest_pct': (32.8, 54.5, 83, 89.1),
    'stays_1_pct': (12.8, 16.9, 27.7, 32.6),
    'stays_2_pct': (13.7, 20.6, 37.4, 38.8),
    'stays_3_pct': (5.08, 8.62, 13.8, 14.9),
    'stays_4_pct': (10.9, 11.5, 18.8, 22.8),
    'movements_per_min': (31.9, 53.7, 79.5, 128),
    'movement_way_pct': (7.79, 9.03, 10.4, 10.9),
    'movement_s': (0.25, 0.4, 0.46, 1.08),
    'step_middle_pct': (0.56, 1.25, 1.8, 2.15),
    'step_p90_pct': (2.21, 4.34, 5.47, 7.73),
    'step_p98_pct': (5.17, 7.63, 10.4, 20),
    'speed_pct_s': (7.77, 22.7, 25.8, 27.9),
    'fast_movements_pct': (8.42, 20.5, 29.1, 36.1),
    'largest_to_mean_step': (1.46, 1.64, 1.71, 1.85),
    'sudden_pct': (4.9, 10.9, 19.5, 26.3)}
WORDS = {  # name: (what it is, unit)
    'shot_mean_s': ('average length of a shot', 's'), 'shot_middle_s': ('middle length of a shot', 's'), 'shot_spread': ('spread of the lengths (standard deviation / average)', ''), 'shots_1.5_to_3.5s_pct': ('shots of 1.5 to 3.5 s', '% of shots'), 'time_in_shots_over_6s_pct': ('time in shots over 6 s', '% of time'), 'longest_shot_s': ('longest shot', 's'),
    'cut_nearly_same_pct': ('cuts to nearly the same picture', '% of cuts'), 'cut_same_painting_pct': ('cuts that stay in the same painting, any size', '% of cuts'), 'cut_back_pct': ('cuts back to a picture seen before', '% of cuts'), 'setups_per_min': ('camera places a minute', ''), 'soft_changes_pct': ('dissolves and fades', '% of changes'),
    'camera_shots_pct': ('shots with a moving camera', '% of shots'), 'pan_shots_pct': ('shots with a pan', '% of shots'), 'in_shots_pct': ('shots with a push in', '% of shots'), 'out_shots_pct': ('shots with a pull out', '% of shots'), 'camera_time_pct': ('time with a moving camera', '% of time'),
    'new_drawings_s': ('new drawings a second, camera taken away', ''), 'still_pct': ('nothing moves', '% of time'), 'small_pct': ('only something small moves (mouth, eyes)', '% of time'), 'large_moves_pct': ('something larger moves', '% of time'), 'three_pct': ('three or more things move', '% of time'), 'rest_time_pct': ('time in rests of 8 pictures or more', '% of time'), 'shots_without_rest_pct': ('shots without any rest', '% of shots'),
    'stays_1_pct': ('a drawing stays 1 picture', '% of moving time'), 'stays_2_pct': ('a drawing stays 2 pictures', '% of moving time'), 'stays_3_pct': ('a drawing stays 3 pictures', '% of moving time'), 'stays_4_pct': ('a drawing stays 4 pictures', '% of moving time'),
    'movements_per_min': ('movements a minute (way over 4% of the height)', ''), 'movement_way_pct': ('way of a movement', '% of height'), 'movement_s': ('length of a movement', 's'), 'step_middle_pct': ('step from drawing to drawing, middle one', '% of height'), 'step_p90_pct': ('large steps (one in ten is larger)', '% of height'), 'step_p98_pct': ('very large steps (one in fifty is larger)', '% of height'), 'speed_pct_s': ('speed of a movement', '% of height a second'), 'fast_movements_pct': ('movements with a step over 6%', '% of movements'), 'largest_to_mean_step': ('largest step against the average step', 'times'), 'sudden_pct': ('movements told with 1 or 2 drawings', '% of movements')}


def report(v, warm=None):
    print('\n%-58s %8s   %-24s %s' % ('', 'this', 'professional: from, half, to', ''))
    for k, (t, u) in WORDS.items():
        if v.get(k) is None or k not in RANGES: continue
        a, b, c, d = RANGES[k]; x = v[k]; flag = 'OUTSIDE, too low' if x < a else ('OUTSIDE, too high' if x > d else ('low' if x < b else ('high' if x > c else '')))
        print('%-58s %8.4g   %5.4g  %5.4g-%-5.4g  %5.4g   %s' % ((t + (', ' + u if u else ''))[:58], x, a, b, c, d, flag))
    print('Professional: ' + RANGE_FILMS)
    if warm and v.get('new_drawings_s') is not None:           # one scene, judged by its temperature
        h = heat.of(warm); bad = v['new_drawings_s'] < h['drawings'] or v['still_pct'] > 100 * h['film']
        print('%s for a scene that is %s: %.1f new drawings a second (at least %g), nothing moves for %.0f %% of the time (at most %.0f)' % ('LOOK' if bad else 'OK', warm, v['new_drawings_s'], h['drawings'], v['still_pct'], 100 * h['film']))


def table(out):
    names = sorted(f[:-5] for f in os.listdir(out) if f.endswith('.json') and os.path.exists(os.path.join(out, f[:-5] + '.moves.csv'))); V = {n: values(out, n) for n in names}; keys = list(V[names[0]])
    with open(os.path.join(out, 'All-films.csv'), 'w', newline='') as f: w = csv.writer(f); w.writerow(['film'] + keys); w.writerows([[n] + [V[n][k] for k in keys] for n in names])
    print('%-30s' % '' + ' '.join('%10s' % n[:10] for n in names))
    for k in keys: print('%-30s' % k[:30] + ' '.join('%10s' % ('-' if V[n][k] is None else V[n][k]) for n in names))



def plan(path, fps=24):
    """cuts of a film that is only planned: a list of shots with place, length (in pictures) and camera x, y, w or start and end"""
    J = json.load(open(path)); J = J if isinstance(J, list) else J['shots']; n = len(J); L = np.array([s['length'] / fps for s in J]); t = np.concatenate([[0], np.cumsum(L)]); c = lambda s: s['camera']
    first = lambda s: c(s).get('start') or [c(s)['x'], c(s)['y'], c(s)['w']]; last = lambda s: c(s).get('end') or first(s); who = lambda s: sorted({p['who'] for p in s.get('people', [])}); same = lambda p, q: .72 <= p[2] / q[2] <= 1.38 and math.hypot(p[0] - q[0], p[1] - q[1]) / max(p[2], q[2]) < .35
    pct_ = lambda x: 100. * float(np.mean(x)); v = dict(shots=n, shot_mean_s=L.mean(), shot_middle_s=np.median(L), longest_shot_s=L.max(), shot_spread=L.std() / L.mean()); v['shots_1.5_to_3.5s_pct'] = pct_((L >= 1.5) & (L <= 3.5)); v['time_in_shots_over_6s_pct'] = 100 * L[L > 6].sum() / L.sum()
    near = [i for i in range(1, n) if J[i]['place'] == J[i - 1]['place'] and same(last(J[i - 1]), first(J[i]))]; paint = [i for i in range(1, n) if J[i]['place'] == J[i - 1]['place'] and math.hypot(last(J[i - 1])[0] - first(J[i])[0], last(J[i - 1])[1] - first(J[i])[1]) / max(last(J[i - 1])[2], first(J[i])[2]) < .75]
    v['cut_nearly_same_pct'] = 100 * len(near) / (n - 1); v['cut_same_painting_pct'] = 100 * len(paint) / (n - 1); v['cut_back_pct'] = 100 * sum(any(J[h]['place'] == J[i]['place'] and same(last(J[h]), first(J[i])) for h in range(max(0, i - 14), i - 1) if t[i] - t[h + 1] <= 90) for i in range(1, n)) / (n - 1)
    v['camera_shots_pct'] = pct_([not np.allclose(first(s), last(s), rtol=.01) for s in J]); report(v); print('\nCuts to nearly the same piece of the same painting (look at each: are other people there? is that enough?)')
    for i in near: a, b = last(J[i - 1]), first(J[i]); print('  %d:%05.2f  %-16s -> %-16s %-22s size x%.2f, shift %.2f   %s' % (t[i] // 60, t[i] % 60, J[i - 1]['shot'], J[i]['shot'], J[i]['place'], a[2] / b[2], math.hypot(a[0] - b[0], a[1] - b[1]) / max(a[2], b[2]), 'THE SAME PEOPLE' if who(J[i - 1]) == who(J[i]) and who(J[i]) else ''))


def scenes(out, name, marks):
    """set-ups inside scenes that a person has marked on the sheet of shots, e.g. office:36-68"""
    j = json.load(open(os.path.join(out, name + '.json'))); S = j['shots']; P = np.load(os.path.join(out, name + '.pics.npz')); W = j['film']['W']
    for z in marks:
        t, r = z.rsplit(':', 1); a, b = map(int, r.split('-')); pics = {i - a: [P['%d_0' % i], P['%d_1' % i]] for i in range(a, b + 1)}; part = [dict(S[i]) for i in range(a, b + 1)]
        cuts, g = compose(pics, part, dict(W=W, fps=j['film']['fps'], **{'from': 0}), 1e9, 10 ** 6); L = np.array([s['seconds'] for s in part]); n = len(set(g)); same = sum(not c['what'].startswith('another') for c in cuts)
        print('%-32s %3d shots, %4.0f s, %4.1f s each; %2d camera places (%.1f a minute, %.1f shots each); %2.0f%% of the cuts go back, %2.0f%% stay in the same painting' % (t, len(L), L.sum(), L.mean(), n, n / L.sum() * 60, len(L) / n, 100 * sum(c['back_to'] != '' for c in cuts) / max(1, len(cuts)), 100 * same / max(1, len(cuts))))


def strip(watch, path, across=8):
    """what the program saw: every picture, boxes round the places that are new, a grey bar when nothing is new, blue when the camera moves"""
    c = []
    for x, t, new, seen, moved, first in watch:
        y = x.copy(); h, w = y.shape[:2]
        for q in (seen if new and not first else []): cv2.rectangle(y, (q[0], q[1]), (q[0] + q[2], q[1] + q[3]), (60, 60, 255), 3)
        y = cv2.resize(y, (int(w * 150 / h), 150), interpolation=cv2.INTER_AREA); bar = np.zeros((14, y.shape[1], 3), np.uint8); bar[:] = (255, 255, 255) if first else ((230, 150, 40) if moved else ((60, 60, 220) if new else (70, 70, 70))); cv2.putText(bar, '%.2f' % t, (2, 11), 0, .38, (0, 0, 0), 1, cv2.LINE_AA); c.append(np.vstack([bar, y]))
    while len(c) % across: c.append(np.zeros_like(c[0]))
    cv2.imwrite(path, np.vstack([np.hstack(c[i:i + across]) for i in range(0, len(c), across)]), [1, 80])


def draw(pics, cuts, stem, per=40):
    pick = cuts if len(cuts) <= per else [cuts[int(i)] for i in np.linspace(0, len(cuts) - 1, per)]
    cells = []
    for c in pick:
        A, B = [cv2.resize(cv2.imdecode(p, 1), (240, 135), interpolation=cv2.INTER_AREA) for p in (pics[c['cut'] - 1][1], pics[c['cut']][0])]; x = np.zeros((157, 492, 3), np.uint8); x[20:155, :240] = A; x[20:155, 244:484] = B
        col = (80, 80, 255) if c['what'].startswith('nearly') else ((80, 220, 255) if c['what'].startswith('same') else (220, 220, 220)); cv2.putText(x, '%s %s%s %.2f x%.2f L%.2f%s' % (c['time'], '' if c['how'] == 'cut' else c['how'].upper() + ' ', c['what'][:22], c['same'], c['size'], c['layout'], ' BACK %s' % c['back_to'] if c['back_to'] != '' else ''), (2, 14), 0, .42, col, 1, cv2.LINE_AA); cells.append(x)
    while len(cells) % 4: cells.append(np.zeros((157, 492, 3), np.uint8))
    cv2.imwrite(stem + '.cuts.jpg', np.vstack([np.hstack(cells[i:i + 4]) for i in range(0, len(cells), 4)]), [1, 82])


def draw_shots(pics, shots, group, F, stem, across=16):
    """the first picture of every shot, with its number, time and length; the same colour of the bar means the same set-up"""
    c = []; w = int(round(100 * F['W'] / H)); many = {g: group.count(g) for g in group}; hue = {g: i for i, g in enumerate(sorted(g for g in many if many[g] > 1))}
    for i, s in enumerate(shots):
        x = np.zeros((116, w + 4, 3), np.uint8); x[16:, :w] = cv2.resize(cv2.imdecode(pics[i][0], 1), (w, 100), interpolation=cv2.INTER_AREA); T = s['first'] / F['fps'] + F['from']
        if group[i] in hue: x[:14, :w] = cv2.cvtColor(np.uint8([[[hue[group[i]] * 47 % 180, 200, 150]]]), cv2.COLOR_HSV2BGR)[0, 0]
        cv2.putText(x, '%d %d:%02d %.1fs' % (i, T // 60, T % 60, s['seconds']), (2, 11), 0, .36, (255, 255, 255), 1, cv2.LINE_AA); c.append(x)
    while len(c) % across: c.append(np.zeros_like(c[0]))
    cv2.imwrite(stem + '.shots.jpg', np.vstack([np.hstack(c[i:i + across]) for i in range(0, len(c), across)]), [1, 82])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('film', nargs='?', help='any movie file'); p.add_argument('--name', help='name of the results'); p.add_argument('--from', dest='a', type=float, default=0., help='first second (leave titles out)'); p.add_argument('--to', dest='b', type=float, default=1e9, help='last second (leave credits out)'); p.add_argument('--out', default='filmstats', help='folder of the results')
    p.add_argument('--print', dest='old', choices=('old', 'clean'), help='scanned film with dirt (small spots are not counted) or clean file; decided by the noise if left out')
    p.add_argument('--sheet', action='store_true', help='draw all cuts and all shots for the eye'); p.add_argument('--watch', type=float, nargs=2, metavar=('S', 'PICTURES'), help='draw what the program sees, from second S on')
    p.add_argument('--scene', nargs='+', metavar='NAME:FIRST-LAST', help='count the camera places in these scenes (after --sheet)'); p.add_argument('--plan', metavar='LAYOUTS.json', help='check the cuts of a planned film before it is drawn'); p.add_argument('--table', action='store_true', help='all films in the folder side by side'); p.add_argument('--heat', choices=tuple(heat.HEAT), help='how warm this scene is: judges how long nothing moves (heat.py)'); q = p.parse_args()
    if q.table: return table(q.out)
    if q.plan: return plan(q.plan)
    name = q.name or os.path.splitext(os.path.basename(q.film))[0]; os.makedirs(q.out, exist_ok=True)
    if q.scene: return scenes(q.out, name, q.scene)
    if q.watch:
        w = []; A = max(0, q.watch[0] - .5); fps = min(24, probe(q.film)[2]); n = int(q.watch[1]); measure(q.film, name + '.watch', A, A + 1 + n / fps, q.out, False, w, q.old); k = [i for i, z in enumerate(w) if z[1] >= q.watch[0] - .001][:n]; f = os.path.join(q.out, '%s.watch-%07.2f.jpg' % (name, q.watch[0])); strip([w[i] for i in k], f)
        for e in ('shots.csv', 'cuts.csv', 'moves.csv', 'json'): os.remove(os.path.join(q.out, name + '.watch.' + e))
        return print(f)
    measure(q.film, name, q.a, q.b, q.out, q.sheet, None, q.old); report(values(q.out, name), q.heat)


if __name__ == '__main__': main()
