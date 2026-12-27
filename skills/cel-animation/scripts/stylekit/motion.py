#!/usr/bin/env python3
"""What moves in a film, picture by picture: the camera, and what share of the picture was drawn anew. bodyshare.py and stylekit.py read a film with it. Works on any movie and on a folder of numbered pictures.

How it works. Pictures are compared at 360 lines, colour by colour. The camera is found first: up to 400 marks are followed from picture to picture, and the
way that most marks near the edge of the frame have in common is the camera. The old picture is laid onto the new one with that way, and only then compared.
A spot counts as drawn anew when it differs by more than T grey levels (12) plus a part of the local steepness (so that half a pixel of slip at an outline is
no drawing), and is larger than 12 dots of the 640 x 360 picture. Compression noise and grain stay under that.
"""
import glob, os, pathlib, re
import cv2, numpy as np
cv2.setNumThreads(1)

LINES, T, SPOT, SLIP = 360, 12., 12, .45
GX, GY = 64, 36                                                    # cells in which the change is remembered


def size(im, h):
    k = h / im.shape[0]
    if k == 1: return im
    if k < .6 and k * 2 != 1 or k < .5: im = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    return cv2.resize(im, (int(round(im.shape[1] * h / im.shape[0])), h), interpolation=cv2.INTER_LINEAR)


def most(x): a, b, c = cv2.split(x); return cv2.max(cv2.max(a, b), c)                                       # the colour that differs most


def tiny(im): return cv2.resize(cv2.resize(im, (256, 144), interpolation=cv2.INTER_LINEAR), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32)


def is_cut(a, b, after=None):
    """a, b: tiny pictures before and after. after: the picture behind b, so that one flash is no cut."""
    d = lambda x, y: (np.abs(x - y).mean(), np.corrcoef(x.ravel(), y.ravel())[0, 1])
    m, r = d(a, b)
    if not (m > 9 and r < .62 or m > 38 and r < .85): return False
    if after is not None:
        m2, r2 = d(a, after)
        if m2 < .4 * m and r2 > .8: return False
    return True


def frames(src, a, b):
    """picture number, picture"""
    if os.path.isfile(src):
        c = cv2.VideoCapture(src)
        for i in range(b + 1):
            if i < a:
                if not c.grab(): return
                continue
            ok, im = c.read()
            if not ok: return
            yield i, im
        return
    fs = glob.glob(src) if '*' in src else [str(p) for p in pathlib.Path(src).iterdir()
                                            if p.suffix.lower() in ('.png', '.jpg', '.jpeg')]
    fs.sort(key=lambda f: [int(x) for x in re.findall(r'\d+', os.path.basename(f))] or [0])
    for i, f in enumerate(fs[:b + 1]):
        if i >= a: yield i, cv2.imread(f)


# ---------------------------------------------------------------- the camera
def ways(g0, g1, mask=None):
    """marks of g0, their places in g1"""
    p = cv2.goodFeaturesToTrack(g0, 400, .012, 6, mask=mask)
    if p is None or len(p) < 8: return None, None
    q, ok, _ = cv2.calcOpticalFlowPyrLK(g0, g1, p, None, winSize=(17, 17), maxLevel=3)
    r, ok2, _ = cv2.calcOpticalFlowPyrLK(g1, g0, q, None, winSize=(17, 17), maxLevel=3)
    good = (ok.ravel() == 1) & (ok2.ravel() == 1) & (np.abs(p - r).reshape(-1, 2).max(1) < .4)
    return p.reshape(-1, 2)[good], q.reshape(-1, 2)[good]


def camera(g0, g1, rest=.12, mask=None):
    """(2x3 way of the ground from g0 to g1, share of edge marks that agree, number of edge marks). None: the camera stands."""
    p, q = ways(g0, g1, mask)
    if p is None or len(p) < 8: return None, 0., 0
    h, w = g0.shape
    edge = (p[:, 0] < .17 * w) | (p[:, 0] > .83 * w) | (p[:, 1] < .15 * h)
    if edge.sum() < 10: edge = np.ones(len(p), bool)
    f = np.hypot(*(q - p).T)
    still = float((f[edge] < rest).mean())
    if still > .45: return None, still, int(edge.sum())
    best = (None, 0., int(edge.sum())); P, Q = p, q
    for _ in range(3):                                             # up to three layers; the one that holds the edge is the camera
        if len(P) < 8: break
        M, inl = cv2.estimateAffinePartial2D(P, Q, method=cv2.RANSAC, ransacReprojThreshold=.6, maxIters=400, confidence=.99)
        if M is None: break
        inl = inl.ravel().astype(bool)
        e = np.hypot(*((p @ M[:, :2].T + M[:, 2]) - q).T) < .8
        s = float(e[edge].mean())
        if s > best[1]: best = (M, s, int(edge.sum()))
        P, Q = P[~inl], Q[~inl]
    if best[1] < max(.3, still + .1): return None, best[1], best[2]
    return best


def spots(d, small=SPOT):
    m = (d > 0).astype(np.uint8); n, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    keep = np.zeros(n, bool); keep[1:] = st[1:, 4] >= small
    return keep[lb]


def change(a, b, M=None, t=T):
    """where picture b was drawn anew against picture a (both 360 lines, slightly blurred); M: way of the camera from a to b in these pixels"""
    slip = 0.
    if M is not None:
        a = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0)); slip = SLIP
    d = most(cv2.absdiff(a, b)).astype(np.float32)
    if slip:
        g = most(b); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, scale=.125); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, scale=.125)
        d = d - slip * cv2.dilate(cv2.magnitude(gx, gy), np.ones((3, 3)))
        o = cv2.warpAffine(np.full(d.shape, 255, np.uint8), M, (d.shape[1], d.shape[0]), flags=cv2.INTER_NEAREST) < 255
        d[cv2.dilate(o.astype(np.uint8), np.ones((5, 5))) > 0] = 0
    return spots(d - t)


def slides(a, b, m, M=None):
    """share of the changed spots that is explained by shifting pieces of the old picture (a held drawing that is pushed): block by block"""
    ys, xs = np.nonzero(m)
    if len(xs) < 60: return 0.
    ok = n = 0; h, w = m.shape
    for y in range(0, h - 24, 24):
        for x in range(0, w - 24, 24):
            c = m[y:y + 24, x:x + 24].sum()
            if c < 40: continue
            B = b[y:y + 24, x:x + 24]; y0, x0 = max(0, y - 20), max(0, x - 20); A = a[y0:y + 44, x0:x + 44]
            if B.std() < 6 or A.shape[0] < 30 or A.shape[1] < 30: continue
            r = cv2.matchTemplate(A, B, cv2.TM_SQDIFF).min() / (24 * 24 * 3); n += c; ok += c * (r < 30 + .08 * float(B.var()))
    return float(ok / n) if n else 0.


def cells(m): return np.clip(np.round(cv2.resize(m.astype(np.float32), (GX, GY), interpolation=cv2.INTER_AREA) * 255), 0, 255).astype(np.uint8)


def scan(src, a=0, b=10 ** 9, slide=False, print_=()):
    """walks through the movie once. Returns a dictionary of arrays, one value a picture. print_: boxes in percent with a logo or subtitles, which stand still while the picture moves."""
    pm = None
    out = dict(nr=[], cut=[], raw=[], new=[], cam=[], agree=[], edge=[], slow=[], cell=[], slid=[])
    old = None; T_ = []; G6 = []
    it = frames(src, a, b); hold = next(it, None)
    if hold is None: return None
    look = []                                                      # one picture of look-ahead, for flashes
    def feed():
        nonlocal hold
        while hold is not None:
            nxt = next(it, None); yield hold[0], hold[1], (tiny(nxt[1]) if nxt else None); hold = nxt
    for i, im, after in feed():
        c = size(im, LINES); g = cv2.cvtColor(size(c, 240), cv2.COLOR_BGR2GRAY); t = tiny(im); c = cv2.GaussianBlur(c, (3, 3), .8)
        if print_ and pm is None:
            pm = np.full(g.shape, 255, np.uint8)
            for x0, y0, x1, y1 in print_: pm[int(y0 * g.shape[0] / 100):int(y1 * g.shape[0] / 100), int(x0 * g.shape[1] / 100):int(x1 * g.shape[1] / 100)] = 0
            pc = cv2.resize(pm, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_NEAREST)
        if print_: c[pc == 0] = 0
        cut = old is None or is_cut(old[2], t, after)
        if cut: raw = new = 0.; M = None; ag, ed = 0., 0; sl = np.zeros(3); m = np.zeros(c.shape[:2], bool); G6 = []; sd = 0.
        else:
            m = change(old[0], c); raw = float(m.mean()); M, ag, ed, sd = None, 0., 0, 0.
            if raw > .0005:
                M, ag, ed = camera(old[1], g, mask=pm)
                if M is not None:
                    k = LINES / 240.; N = M.copy(); N[:, 2] *= k; m2 = change(old[0], c, N)
                    if m2.mean() < m.mean(): m = m2
                    else: M = None
                if slide and m.mean() > .002: sd = slides(old[0], c, m)
            new = float(m.mean()); sl = np.full(3, np.nan)
            if len(G6) >= 6 and (len(out['nr']) % 3 == 0):         # slow camera: against the picture six before
                M6, a6, e6 = camera(G6[-6], g, rest=.25, mask=pm)
                sl = np.zeros(3) if M6 is None else way(M6, g.shape) / 6
        out['nr'].append(i); out['cut'].append(cut); out['raw'].append(raw); out['new'].append(new); out['agree'].append(ag); out['edge'].append(ed)
        out['cam'].append(np.zeros(3) if M is None else way(M, g.shape)); out['slow'].append(sl); out['cell'].append(cells(m)); out['slid'].append(sd)
        old = (c, g, t); G6.append(g); G6 = G6[-6:]
    r = {k: np.array(v) for k, v in out.items()}; r['shape'] = np.array(im.shape[:2]); return r


def way(M, shape):
    """(right, down, zoom) of a camera way: percent of the picture width of the point in the middle, and percent of size"""
    h, w = shape; c = np.array([w / 2, h / 2]); d = M[:, :2] @ c + M[:, 2] - c
    return np.array([d[0] / w * 100, d[1] / w * 100, (np.hypot(M[0, 0], M[1, 0]) - 1) * 100])


def shots(R):
    s = [i for i, c in enumerate(R['cut']) if c] + [len(R['nr'])]
    return [(int(p), int(q) - 1) for p, q in zip(s, s[1:])]


# ---------------------------------------------------------------- where was it, and what is it
SMALL_FIRST = ('mouth', 'eyes', 'hand', 'fx', 'hair', 'head', 'body')


def moving_camera(R, p, q, least=(.15, .10)):
    """pictures in which the ground moves: measured over six pictures (percent of the width, percent of size)"""
    s = R['slow'][p:q + 1]; n = len(s); a = np.zeros(n, bool)
    for i in range(n):
        if np.isfinite(s[i]).all() and i >= 6 and (np.hypot(s[i][0], s[i][1]) * 6 > least[0] or abs(s[i][2]) * 6 > least[1]): a[i - 6:i + 1] = True
    c = R['cam'][p:q + 1]; a |= (np.hypot(c[:, 0], c[:, 1]) > .12) | (np.abs(c[:, 2]) > .12); return a
