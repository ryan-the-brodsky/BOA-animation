#!/usr/bin/env python3
"""motion.py: a ruler for movement. Works on any movie and on a folder of numbered pictures.

  motion.py scan SOURCE [FIRST LAST] [--keep FILE.npz]            cuts, camera, and for every picture: what share was drawn anew
  motion.py runs SOURCE FIRST LAST [--boxes JSON]                 one shot: pictures between new drawings by place, and the share of the time a to f
  motion.py follow SOURCE FIRST LAST X,Y,W,H HEAD [--at N]        the way of one part (head) in thousandths of H, move by move

SOURCE      movie file, or folder of numbered pictures
FIRST LAST  first and last picture, counted from 0
HEAD        head height H in pixels: top of the hair to the chin
--at        the picture in which X,Y,W,H holds the part (default FIRST)
--boxes     {"mouth":[x,y,w,h],"eyes":[..],"head":[..],"hand":[..],"hair":[..],"fx":[..]} in pixels of the source, in the place they have in the first picture.
            What lies in no box is body (inside "body") or ground. The small boxes win over the large ones.

How it works. Pictures are compared at 360 lines, colour by colour. The camera is found first: up to 400 marks are followed from picture to picture, and the
way that most marks near the edge of the frame have in common is the camera. The old picture is laid onto the new one with that way, and only then compared.
A spot counts as drawn anew when it differs by more than T grey levels (12) plus a part of the local steepness (so that half a pixel of slip at an outline is
no drawing), and is larger than 12 dots of the 640 x 360 picture. Compression noise and grain stay under that.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import argparse, json, os, sys
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mouth
from mouth import frames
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


def runs(R, p, q, least=0.):
    """lengths of held pictures inside the shot p..q (indices). A new drawing begins where the changed share is above least."""
    n = [p] + [i for i in range(p + 1, q + 1) if R['new'][i] > least] + [q + 1]
    return [b - a for a, b in zip(n, n[1:])], n[1:-1]


# ---------------------------------------------------------------- where was it, and what is it
SMALL_FIRST = ('mouth', 'eyes', 'hand', 'fx', 'hair', 'head', 'body')


def layer(boxes, only=None):
    """map of 36 x 64 cells: number of the box that owns the cell (percent boxes [x0, y0, x1, y1]; lists of boxes are allowed); 7 = ground"""
    m = np.full((GY, GX), len(SMALL_FIRST), np.uint8)
    for k in range(len(SMALL_FIRST) - 1, -1, -1):
        B = boxes.get(SMALL_FIRST[k], [])
        for x0, y0, x1, y1 in ([B] if B and not isinstance(B[0], (list, tuple)) else B):
            m[int(round(y0 / 100 * GY)):int(round(y1 / 100 * GY)), int(round(x0 / 100 * GX)):int(round(x1 / 100 * GX))] = k
    return m


def name_of(cell, m, least=0.0004):
    """what changed in this picture: mouth, eyes, face (both), hand, fx, hair, head, body, ground, or '' (nothing)"""
    c = cell.astype(float) / 255; t = c.sum() / c.size
    if t < least: return ''
    w = [float(c[m == k].sum() / c.sum()) for k in range(len(SMALL_FIRST) + 1)]; mo, ey, ha, fx, hr, he, bo, gr = w
    if mo + ey > .72: return 'mouth' if mo > .72 else 'eyes' if ey > .72 else 'face'
    if fx > .7: return 'fx'
    if hr > .7 or fx + hr > .75: return 'hair'
    if ha > .6: return 'hand'
    if mo + ey + hr + he > .62: return 'head'
    a = [max(1, int((m == k).sum())) for k in range(len(SMALL_FIRST) + 1)]
    if gr < .55 and not (bo > .3 and gr / a[7] > .5 * bo / a[6]): return 'body'       # speed lines and petals run behind the figure too: as dense beside it as on it = ground
    return 'ground'


def pushed(src, a, b, R, only=None):
    """second walk through one shot: for every picture with a change, the share of it that is only an old drawing pushed to another place.
    Only where moving_camera(...).mean() > .15: a head that turns in one piece looks the same to it (in one shot of ours 22 of 23 drawings of a head were booked as camera)"""
    out = {}; old = None; k0 = int(R['nr'][0])
    for i, im in frames(src, a, b):
        c = size(im, LINES)
        if old is not None and R['new'][i - k0] > .002 and (only is None or i in only):
            m = change(cv2.GaussianBlur(old, (3, 3), .8), cv2.GaussianBlur(c, (3, 3), .8)); out[i] = slides(old, c, m)
        old = c
    return out


def gaps(ev, longest=8):
    """pictures between one new drawing and the next, inside one move (a gap above `longest` is a rest)"""
    return [b - a for a, b in zip(ev, ev[1:]) if b - a <= longest]


def alive(ev, n, longest=8, tail=3):
    """pictures during which something goes on, given the pictures of the new drawings"""
    a = np.zeros(n, bool)
    for i, e in enumerate(ev):
        nx = ev[i + 1] if i + 1 < len(ev) and ev[i + 1] - e <= longest else e + tail
        a[e:min(n, nx)] = True
    return a


def moving_camera(R, p, q, least=(.15, .10)):
    """pictures in which the ground moves: measured over six pictures (percent of the width, percent of size)"""
    s = R['slow'][p:q + 1]; n = len(s); a = np.zeros(n, bool)
    for i in range(n):
        if np.isfinite(s[i]).all() and i >= 6 and (np.hypot(s[i][0], s[i][1]) * 6 > least[0] or abs(s[i][2]) * 6 > least[1]): a[i - 6:i + 1] = True
    c = R['cam'][p:q + 1]; a |= (np.hypot(c[:, 0], c[:, 1]) > .12) | (np.abs(c[:, 2]) > .12); return a


def shares(R, p, q, boxes, person=('head', 'body', 'hand'), least=.0004, push=None):
    """one shot: the pictures of new drawings by place, and the share of the time by kind"""
    n = q - p + 1; still = None if callable(boxes) else layer(boxes)            # boxes may also be a function of the picture (in a film of your own you know where the camera carries them)
    ev = {}; big = np.zeros(n, bool)
    cam0 = moving_camera(R, p, q)
    for i in range(1, n):
        v = R['new'][p + i]
        if cam0[i] and v < .003:                                   # crumbs that the moving ground leaves in every picture are no drawing
            near = [R['new'][j] for j in range(max(p + 1, p + i - 3), min(q, p + i + 3) + 1) if j != p + i]
            if v < 3 * np.median(near): continue
        k = name_of(R['cell'][p + i], layer(boxes(i)) if still is None else still, least)
        if k and k not in ('mouth', 'eyes', 'face') and push and push.get(p + i, 0) > .7: k = 'push'        # a held drawing that slides
        if k: ev.setdefault(k, []).append(i)
        big[i] = R['new'][p + i] > .45
    get = lambda *K: sorted(sum((ev.get(k, []) for k in K), []))
    cam = cam0 | alive(ev.get('push', []), n, longest=3, tail=1); act = alive(get(*person), n); air = alive(get('fx', 'hair', 'ground'), n); face = alive(get('mouth', 'eyes', 'face'), n); bg = alive([i for i in range(n) if big[i]], n, tail=1)
    o = np.full(n, 'a'); o[face] = 'b'; o[cam] = 'c'; o[air] = 'd'; o[act] = 'e'; o[(act | air) & cam] = 'f'; o[bg] = 'f'
    allv = get(*[k for k in ev]); return dict(events=ev, time={k: float((o == k).mean()) for k in 'abcdef'}, same=float(1 - len(set(allv) | {i for i in range(1, n) if R['raw'][p + i] > .0005}) / max(1, n - 1)),
                                 first=allv[0] if allv else n, last=n - 1 - allv[-1] if allv else n, states=''.join(o), camera=float(cam.mean()))


# ---------------------------------------------------------------- the way of one part
def follow(src, a, b, box, H, at, R=None, thr=.0008):
    """holds a head (box: round the mouth in picture `at`, in pixels, like mouth.py). Returns one row per drawing: picture, pictures it is held, x, y (thousandths of H against the
    drawing `at`), turn in degrees, how well it was held. The camera is taken out if a scan R is given. Uses the registration of mouth.py: nose, brows and cheeks are the marks."""
    im = {i: q for i, q in frames(src, a, b)}; k0 = int(R['nr'][0]) if R else 0
    st = [a] + [i for i in range(a + 1, b + 1) if (R['new'][i - k0] > thr if R else True)]; own = max(i for i in st if i <= at); out = {}
    for order in ([i for i in st if i >= own], [i for i in st if i <= own][::-1]):
        h = mouth.Hold(im[own], box, H)
        for i in order: Q, c = h.to(im[i]); out[i] = (Q.copy(), c)
    p0 = np.array([box[0] + box[2] / 2, box[1] + box[3] / 2 - .17 * H, 1.]); rows = []; cam = np.cumsum(R['cam'][:, :2], 0) / 100 * im[own].shape[1] if R else None
    for j, i in enumerate(st):
        Q, c = out[i]; q = (Q @ p0)[:2] - p0[:2]
        if R: q = q - (cam[i - k0] - cam[own - k0])
        rows.append([i, (st[j + 1] if j + 1 < len(st) else b + 1) - i, round(float(q[0] / H * 1000), 1), round(float(q[1] / H * 1000), 1), round(float(np.degrees(np.arctan2(Q[1, 0], Q[0, 0]))), 1), round(float(c), 2)])
    return rows


def split(rows, small=5., rest=7):
    """cuts a way into moves: a drawing held for `rest` pictures or longer, or two drawings in a row that go less than `small`, end a move"""
    out, now = [], [rows[0]]
    for p, q in zip(rows, rows[1:]):
        d = np.hypot(q[2] - p[2], q[3] - p[3]) + abs(q[4] - p[4]) * 4
        if p[1] >= rest and len(now) > 1: out.append(now); now = [p]
        elif p[1] >= rest: now = [p]
        if d < small:
            if len(now) > 1: out.append(now)
            now = [q]; continue
        now.append(q)
    if len(now) > 1: out.append(now)
    return out


def gait(m):
    """numbers of one move (rows of follow): drawings, pictures, way, percent after every drawing along the main direction, widest gap and where it lies, overshoot"""
    P = np.array([[r[2], r[3]] for r in m]); step = np.hypot(*np.diff(P, axis=0).T); d = P[-1] - P[0]; far = np.argmax(np.hypot(*(P - P[0]).T)); D = P[far] - P[0]; L = float(np.hypot(*D)) or 1.
    s = (P - P[0]) @ D / L; pic = [r[0] - m[1][0] for r in m]                # picture 0 = the first new drawing
    return dict(first=m[1][0], drawings=len(m) - 1, pictures=m[-1][0] - m[1][0] + min(3, m[-1][1]), way=round(L), turn=round(m[-1][4] - m[0][4], 1), rows=[[int(t), round(float(100 * v / L))] for t, v in zip(pic[1:], s[1:])],
                widest=round(float(step.max())), widest_at=int(np.argmax(step)) + 1, back=round(float(100 * (1 - s[-1] / L))), before=round(float(-100 * min(0, s.min()) / L)), direction=[round(float(D[0])), round(float(D[1]))])


def part(src, a, b):
    """scan only FIRST to LAST, but keep the numbers of the pictures"""
    return {k: np.concatenate([np.zeros((a,) + v.shape[1:], v.dtype), v]) if np.ndim(v) else v for k, v in scan(src, a, b).items()}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=['scan', 'runs', 'follow']); p.add_argument('src'); p.add_argument('rest', nargs='*'); p.add_argument('--keep'); p.add_argument('--boxes'); p.add_argument('--at', type=int)
    o = p.parse_args(); ab = [int(v) for v in o.rest[:2]]
    if o.what == 'scan':
        R = scan(o.src, *ab)
        if o.keep: np.savez_compressed(o.keep, **R)
        for a, b in shots(R): r, n = runs(R, a, b); print(R['nr'][a], R['nr'][b], 'pictures', b - a + 1, 'new', len(n), 'runs', ' '.join(map(str, r)))
    if o.what == 'runs':
        a, b = ab; R = part(o.src, a, b); h, w = next(im for _, im in frames(o.src, a, a)).shape[:2]; B = json.loads(o.boxes) if o.boxes else {}
        B = {k: [[v[0] / w * 100, v[1] / h * 100, (v[0] + v[2]) / w * 100, (v[1] + v[3]) / h * 100] for v in (V if isinstance(V[0], list) else [V])] for k, V in B.items()}
        q = shares(R, a, b, B, push=pushed(o.src, a, b, R))
        for k, v in q['events'].items(): print(f'{k:7}', len(v), 'drawings, pictures apart', ' '.join(str(j - i) for i, j in zip(v, v[1:])))
        print('time', {k: round(v, 2) for k, v in q['time'].items()}, 'same as the picture before', round(q['same'], 2), 'first', q['first'], 'still before the end', q['last'], 'camera', round(q['camera'], 2))
    if o.what == 'follow':
        a, b = ab; R = part(o.src, a, b)
        for m in split(follow(o.src, a, b, tuple(float(v) for v in o.rest[2].split(',')), float(o.rest[3]), a if o.at is None else o.at, R)):
            q = gait(m); print('from', q['first'], 'drawings', q['drawings'], 'pictures', q['pictures'], 'way', q['way'], 'turn', q['turn'], 'widest', q['widest'], 'at drawing', q['widest_at'], 'past the end %', q['back'], 'against %', q['before'], 'rows', q['rows'])
