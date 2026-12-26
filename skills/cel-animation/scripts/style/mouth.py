#!/usr/bin/env python3
"""mouth.py: a ruler for speaking mouths. Works on any movie and on a folder of numbered pictures.

  mouth.py SOURCE FIRST LAST X,Y,W,H HEAD [options]

SOURCE  movie file, or folder of numbered pictures (or name patterns, "folder/a_*.png")
FIRST LAST  first and last picture, counted from 0, both measured
X,Y,W,H     box round the mouth in picture FIRST, in its pixels: big enough for the widest mouth
HEAD    head height H in pixels: top of the hair to the chin (hair cut off: eyes to chin / .465)

--name N     name of the shot              --sheets DIR  where the sheet of drawings goes
--json FILE  shots.json to add the shot to --info JSON   more fields for that entry
--look l|r|f the face looks left, right, front (the far corner is 0 in the outlines)
--same T     two pictures closer than T grey levels are the same drawing (else found by itself)
--dark T     colour distance from the skin that counts as mouth (else found by itself)
--fix JSON   by hand, after looking at the sheet: {"B":[height,width],"C":"A"} (C is the same as A)
--loud FILE  loudness, one "second value" a line, second 0 = picture 0 of SOURCE
--first-time S  second of picture 0 in the loudness file (folders)
--at N       the box was set in picture N, not in FIRST
--skip a-b,c-d  pictures in which the mouth is hidden

What it does. Every picture is laid back onto the first one (nose, brow and cheeks are the marks, the
mouth itself does not count), so a moving head does no harm. The mouth is then compared picture by picture
and the drawings are sorted into groups. All sizes are thousandths of H. Height = biggest upright
distance between the upper and the lower edge, lines included; width = corner to corner.
"""
if __name__ == "__main__":                                     # the Python that has the packages
    import sys
    from pathlib import Path
    sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
    import right_python; right_python.go()
import argparse, glob, json, os, pathlib, re, sys
import cv2, numpy as np
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

K = .4                       # small copy for comparing: H = 400 pixels
BX = (-.30, .30, -.40, .34)  # what is kept round the mouth, in H: left, right, up, down


# ---------------------------------------------------------------- pictures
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


# ---------------------------------------------------------------- holding the head
class Hold:
    """lays every picture back onto the first one: M takes points of picture FIRST to the picture now"""
    def __init__(s, im, box, H):
        s.H, s.im0 = H, im
        x, y, w, h = box
        mx, my = x + w / 2, y + h / 2
        hh, ww = im.shape[:2]
        s.r = [int(max(0, mx - .34 * H)), int(max(0, my - .46 * H)), int(min(ww, mx + .34 * H)), int(min(hh, my + .20 * H))]
        s.f = min(1., 260 / H)
        m = np.zeros((hh, ww), np.uint8); m[s.r[1]:s.r[3], s.r[0]:s.r[2]] = 255
        g = .02 * H                                            # the mouth and what lies under it do not count
        m[int(max(0, y - g)):int(y + h + .3 * H), int(max(0, x - g)):int(x + w + g)] = 0
        s.mask0 = m
        s.key(im, np.eye(3))
        s.M, s.last, s.cc = np.eye(3), None, 1.

    def small(s, im, M):
        """the head window of the first picture, taken out of picture im"""
        x0, y0, x1, y1 = s.r
        A = np.array([[1 / s.f, 0, x0], [0, 1 / s.f, y0], [0, 0, 1.]])
        size = (int((x1 - x0) * s.f), int((y1 - y0) * s.f))
        T = (M @ A)[:2]
        return cv2.warpAffine(im, T, size, flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), A

    def key(s, im, M):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        s.T, s.A = s.small(g, M)
        mk, _ = s.small(s.mask0, np.eye(3))
        s.mask = (mk > 128).astype(np.uint8) * 255
        s.T = cv2.GaussianBlur(s.T, (0, 0), 1).astype(np.float32)

    def ecc(s, g, M, model=cv2.MOTION_AFFINE):
        J, A = s.small(g, M)
        J = cv2.GaussianBlur(J, (0, 0), 1).astype(np.float32)
        W = np.eye(2, 3, dtype=np.float32)
        try:
            cc, W = cv2.findTransformECC(J, s.T, W, model, (3, 25, 3e-4), s.mask, 3)
        except cv2.error:
            return 0, M
        W = np.vstack([W, [0, 0, 1]]).astype(float)            # J -> key, in small pixels
        return cc, M @ A @ np.linalg.inv(W) @ np.linalg.inv(A)

    def jump(s, g, M):
        """look for the head in a wide window"""
        k = s.f
        x0, y0, x1, y1 = s.r
        G = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        S = np.linalg.inv(s.A)
        T = s.T.astype(np.uint8)
        P = cv2.copyMakeBorder(G, 60, 60, 60, 60, cv2.BORDER_REPLICATE)
        if P.shape[0] < T.shape[0] or P.shape[1] < T.shape[1]: return M
        R = cv2.matchTemplate(P, T, cv2.TM_CCOEFF_NORMED, mask=s.mask)
        R[~np.isfinite(R)] = -1
        _, v, _, (px, py) = cv2.minMaxLoc(R)
        N = np.eye(3); N[0, 2] = (px - 60) / k - x0; N[1, 2] = (py - 60) / k - y0
        return N

    def to(s, im):
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        if s.last is not None:
            a, _ = s.small(g, s.M); b, _ = s.small(s.last, s.M)
            d = cv2.blur(cv2.absdiff(a, b), (5, 5))[s.mask > 0]
            if d.size and np.percentile(d, 99) < 2.5:          # nothing moved
                s.last = g; return s.M, s.cc
        cc, M = s.ecc(g, s.M)
        if cc < .93:
            c2, M2 = s.ecc(g, s.jump(g, s.M), cv2.MOTION_EUCLIDEAN)
            c3, M3 = s.ecc(g, M2)
            if c3 > c2: c2, M2 = c3, M3
            if c2 > cc + .01: cc, M = c2, M2
        sc = np.sqrt(abs(np.linalg.det(M[:2, :2])))
        if cc < .45 or not .6 < sc < 1.7: cc, M = 0, s.M       # lost: stay where we were
        s.M, s.cc = M, cc
        if .45 < cc < .9:                                      # the head was drawn anew: new mark
            s.key(im, M)
        s.last = g
        return M, cc


def patch(im, M, box, H, k):
    mx, my = box[0] + box[2] / 2, box[1] + box[3] / 2
    s = H / (1000 * k)
    A = np.array([[s, 0, mx + BX[0] * H], [0, s, my + BX[2] * H], [0, 0, 1.]])
    size = (int((BX[1] - BX[0]) * 1000 * k), int((BX[3] - BX[2]) * 1000 * k))
    return cv2.warpAffine(im, (M @ A)[:2], size, flags=(cv2.INTER_CUBIC if s < 1 else cv2.INTER_AREA) | cv2.WARP_INVERSE_MAP,
                          borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------- same drawing or not
def dist(a, b, r=1):
    """biggest difference that fills a spot of 12 thousandths of H; a shift of r pixels is forgiven"""
    h, w = a.shape[:2]
    best = 1e9
    A = a[r:h - r, r:w - r].astype(np.int16)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            B = b[r + dy:h - r + dy, r + dx:w - r + dx].astype(np.int16)
            d = np.abs(A - B).max(2).astype(np.float32)
            v = cv2.blur(d, (5, 5)).max()
            if v < best: best = v
    return float(best)


def valley(v, lo, hi):
    """threshold between noise and change: the widest gap on a log scale inside lo..hi"""
    v = np.sort(np.clip(np.asarray(v, float), .3, None))
    e = np.unique(np.concatenate([[lo], v[(v > lo) & (v < hi)], [hi]]))
    i = int(np.argmax(np.diff(np.log(e))))
    return float(np.sqrt(e[i] * e[i + 1])), float(e[i + 1] / e[i])


# ---------------------------------------------------------------- the opening of one drawing
def lab(im):
    return cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB)


def zone(var, bx):
    """the rectangle in which the drawings differ from each other: there the mouth is"""
    x0, y0, x1, y1 = bx
    m = np.zeros(var.shape, np.uint8); m[y0:y1, x0:x1] = var[y0:y1, x0:x1] > .16
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 25), np.uint8))
    n, lb, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n < 2: return None
    w = np.array([0] + [float(var[lb == i].sum()) for i in range(1, n)])
    k = [i for i in range(1, n) if w[i] > .2 * w.max()]
    r = (min(st[i, 0] for i in k), min(st[i, 1] for i in k), max(st[i, 0] + st[i, 2] for i in k), max(st[i, 1] + st[i, 3] for i in k))
    return None if (r[2] - r[0]) * (r[3] - r[1]) > .8 * (x1 - x0) * (y1 - y0) else r


def skins(ims, bx, var):
    """the flat colours round the mouth that stay when the mouth moves: skin in light, skin in shadow"""
    x0, y0, x1, y1 = bx
    still = np.ones((y1 - y0, x1 - x0), bool)
    z = zone(var, bx)
    if z: still[max(0, z[1] - y0 - 8):z[3] - y0 + 8, max(0, z[0] - x0 - 8):z[2] - x0 + 8] = False
    out = []
    p = np.concatenate([lab(cv2.GaussianBlur(im, (0, 0), 2))[y0:y1, x0:x1].reshape(-1, 3)[still.ravel()] for im in ims])
    if len(p) < 400: p = np.concatenate([lab(cv2.GaussianBlur(im, (0, 0), 2))[y0:y1, x0:x1].reshape(-1, 3) for im in ims])
    q = (p / 4).round().astype(int)
    u, n = np.unique(q, axis=0, return_counts=True)
    for i in np.argsort(-n)[:16]:
        if n[i] < (.05 if out else 0) * len(p): break
        c = p[(q == u[i]).all(1)].mean(0)
        if out and c[0] < .45 * out[0][0]: continue            # a dark coat or hair is no skin
        if all(np.linalg.norm(c - d) > 7 for d in out): out.append(c)
        if len(out) == 3: break
    return out


def away(L, skin):
    """colour distance from the skin; a blend of two skin tones (soft edge of a shadow) is skin too"""
    d = np.min([np.linalg.norm(L - c, axis=2) for c in skin], 0)
    for i in range(len(skin)):
        for j in range(i):
            e = skin[j] - skin[i]
            t = np.clip(((L - skin[i]) @ e) / (e @ e), 0, 1)[..., None]
            d = np.minimum(d, np.linalg.norm(L - skin[i] - t * e, axis=2))
    return d


def opening(im, bx, var, T, look, skin):
    """mask, height, width, corner points, outline of the mouth in a patch with H = 1000"""
    L = lab(cv2.GaussianBlur(im, (0, 0), 1.2))
    d = away(L, skin)
    x0, y0, x1, y1 = bx
    m = np.zeros(d.shape, np.uint8); m[y0:y1, x0:x1] = (d[y0:y1, x0:x1] > T)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 9), np.uint8))
    n, lb, st, ce = cv2.connectedComponentsWithStats(m, connectivity=8)
    best, sc = None, 0
    z = zone(var, bx)
    for i in range(1, n):
        c = lb == i
        if st[i, 4] < 60: continue
        v = float(var[c].sum()) + .15 * st[i, 2] + .02 * st[i, 4]
        touch = (st[i, 0] <= x0 + 1) + (st[i, 0] + st[i, 2] >= x1 - 1) + (st[i, 1] <= y0 + 1) + (st[i, 1] + st[i, 3] >= y1 - 1)
        v *= .35 ** touch
        if z: v *= .05 + float(c[max(0, z[1] - 6):z[3] + 6, max(0, z[0] - 12):z[2] + 12].sum()) / st[i, 4]
        if v > sc: best, sc = i, v
    if best is None: return None
    keep = lb == best
    bx0, bw, by0, bh = st[best, 0], st[best, 2], st[best, 1], st[best, 3]
    for i in range(1, n):                                      # pieces of a broken line that go on sideways
        if i == best or st[i, 4] < 30: continue
        gapx = max(st[i, 0] - (bx0 + bw), bx0 - (st[i, 0] + st[i, 2]))
        gapy = max(st[i, 1] - (by0 + bh), by0 - (st[i, 1] + st[i, 3]))
        thin = max(st[i, 3], bh) < 24 and abs(ce[i][1] - ce[best][1]) < 16
        if (gapy < 4 and -10 < gapx < 14 and st[i, 3] < 22) or (thin and 0 <= gapx < 80): keep |= lb == i
    k = keep.astype(np.uint8)
    cs, _ = cv2.findContours(k, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    f = np.zeros_like(k); cv2.drawContours(f, cs, -1, 1, -1)
    return shape(f, look)                                      # a shut mouth in two pieces keeps both pieces


def shape(f, look):
    ys, xs = np.nonzero(f)
    if len(xs) < 40: return None
    a, b = xs.min(), xs.max()
    e = max(2, int(.03 * (b - a)))
    l = (a, ys[xs <= a + e].mean()); r = (b, ys[xs >= b - e].mean())
    an = np.degrees(np.arctan2(r[1] - l[1], r[0] - l[0]))
    R = cv2.getRotationMatrix2D(((l[0] + r[0]) / 2, (l[1] + r[1]) / 2), an, 1)
    g = cv2.warpAffine(f * 255, R, f.shape[::-1]) > 127
    ys, xs = np.nonzero(g)
    if len(xs) < 40: return None
    a, b = xs.min(), xs.max()
    cols = range(a, b + 1)
    up = np.array([np.nonzero(g[:, x])[0].min() if g[:, x].any() else np.nan for x in cols], float)
    lo = np.array([np.nonzero(g[:, x])[0].max() + 1 if g[:, x].any() else np.nan for x in cols], float)
    ok = ~np.isnan(up); ix = np.arange(len(up))
    up, lo = np.interp(ix, ix[ok], up[ok]), np.interp(ix, ix[ok], lo[ok])
    base = (l[1] + r[1]) / 2
    w = b - a + 1
    t = np.array([.0, .12, .3, .5, .7, .88, 1.])
    j = (t * (w - 1)).round().astype(int)
    if look == 'r': j = j[::-1]
    pts = [[float(q), round(float((up[i] - base) / w), 3)] for q, i in zip(t, j)] + \
          [[float(q), round(float((lo[i] - base) / w), 3)] for q, i in list(zip(t, j))[-2:0:-1]]
    return dict(mask=f, height=float(np.max(lo - up)), width=float(w), mean=float(np.mean(lo - up)),
                box=float(max(lo) - min(up)), tilt=round(float(an), 1), outline=pts,
                corners=[[round(float(v), 1) for v in l], [round(float(v), 1) for v in r]],
                top=float(up.min()), bottom=float(lo.max()))


def colours(im, f):
    """flat colours inside the opening: share, colour, how high they lie (0 top, 1 bottom)"""
    e = cv2.erode(f, np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(e)
    if len(xs) < 150: return []
    P = lab(cv2.GaussianBlur(im, (0, 0), 1))[ys, xs].astype(np.float32)
    kk = min(4, max(1, len(xs) // 100))
    cv2.setRNGSeed(1)
    _, l, c = cv2.kmeans(P, kk, None, (3, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    l = l.ravel(); out = []
    for i in range(kk):
        s = l == i
        if s.mean() < .06: continue
        bgr = np.clip(im[ys[s], xs[s]].mean(0), 0, 255).astype(int)
        out.append(dict(share=round(float(s.mean()), 2), rgb='#%02x%02x%02x' % tuple(int(v) for v in bgr[::-1]),
                        light=round(float(c[i][0])), chroma=round(float(np.hypot(c[i][1], c[i][2]))),
                        y=round(float((np.median(ys[s]) - ys.min()) / max(1, ys.max() - ys.min())), 2)))
    return sorted(out, key=lambda o: -o['share'])


def slide(a, b, box, lim=70):
    """how far the strip under the mouth (chin line) moves down from drawing a to drawing b"""
    x0, y0, x1, y1 = box
    A = cv2.GaussianBlur(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (0, 0), 1.5).astype(np.float32)
    B = cv2.GaussianBlur(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (0, 0), 1.5).astype(np.float32)
    best = []
    for s in range(-25, lim):
        if y1 + s > B.shape[0]: break
        best.append((float(np.abs(A[y0:y1, x0:x1] - B[y0 + s:y1 + s, x0:x1]).mean()), s))
    z = [v for v, s in best if s == 0][0]
    v, s = min(best)
    return (s if v < .8 * z else 0), round(z, 1), round(v, 1)


# ---------------------------------------------------------------- everything together
def names(n):
    return [chr(65 + i) if i < 26 else 'A' + chr(65 + i - 26) for i in range(n)]


def measure(src, a, b, box, H, look='f', same=None, dark=None, fix=None, skip=(), sheet=None, name='shot', at=None):
    at = a if at is None else at
    P, Ms, cc, nr, ev = [], [], [], [], {k: [] for k in ('eyes', 'hair', 'body', 'back')}
    z = min(1., 200 / H); mx, my = (box[0] + box[2] / 2) * z, (box[1] + box[3] / 2) * z; h_ = H * z
    little = lambda im: cv2.GaussianBlur(cv2.resize(im, None, fx=z, fy=z, interpolation=cv2.INTER_AREA), (0, 0), 1).astype(np.int16)
    def part(D, x0, x1, y0, y1):
        p = D[int(max(0, my + y0 * h_)):int(max(0, my + y1 * h_)), int(max(0, mx + x0 * h_)):int(max(0, mx + x1 * h_))]
        return float((p > 14).mean() * 100) if p.size > 50 else np.nan
    # cuts first: only the shot that holds the marked picture is measured
    old = None
    for i, im in frames(src, a, b):
        u = little(im)[::3, ::3].astype(np.float32)
        if i == at: key = im
        if old is not None and np.abs(u - old).mean() > 9 and np.corrcoef(u.ravel(), old.ravel())[0, 1] < .55:
            if i <= at: a = i
            else: b = i - 1; break
        old = u
    hold = Hold(key, box, H)
    if at > a:                                                 # walk back from the marked picture to the first
        back = [im for _, im in frames(src, a, at)]
        for im in back[::-1]: hold.to(im)
        del back
    prev = None
    for i, im in frames(src, a, b):
        M, c = hold.to(im)
        W = cv2.warpAffine(im, M[:2], (im.shape[1], im.shape[0]), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        q, u = little(W), little(im)
        if prev is not None:
            dW, dU = np.abs(q - prev[0]).max(2), np.abs(u - prev[1]).max(2)
            ev['eyes'].append(part(dW, -.30, .30, -.42, -.17)); ev['hair'].append(part(dW, -.5, .5, -.9, -.43))
            ev['body'].append(part(dU, -.8, .8, .30, 1.2))
            far = dU.copy(); far[:, int(max(0, mx - .75 * h_)):int(mx + .75 * h_)] = 0
            ev['back'].append(float((far > 14).mean() * 100))
        prev = (q, u)
        nr.append(i); Ms.append(M.copy()); cc.append(c); P.append(patch(im, M, box, H, K))
    n = len(P)
    s0 = lambda v: int(round(v * 1000 * K))
    bw, bh = box[2] / H, box[3] / H
    cx, cy = -BX[0], -BX[2]
    c0 = [max(0, s0(cx - bw / 2)), max(0, s0(cy - bh / 2)), s0(cx + bw / 2), s0(cy + bh / 2)]
    G = [cv2.GaussianBlur(p[c0[1]:c0[3], c0[0]:c0[2]], (0, 0), .8) for p in P]
    hidden = np.zeros(n, bool)
    for q in skip:
        for t, i in enumerate(nr):
            if q[0] <= i <= q[1]: hidden[t] = True
    step = [dist(G[t - 1], G[t]) for t in range(1, n)]
    allp = np.stack(G[::max(1, n // 60)]).astype(np.float32)
    con = float(np.percentile(allp.max(3), 95) - np.percentile(allp.min(3), 1))   # contrast of this shot
    if same is None: same, gap = valley(step, max(4., .05 * con), max(12., .22 * con))
    else: gap = 0
    # runs, each compared with the middle of the run so far
    runs = [[0, 0]]; ref = G[0].astype(np.float32); m = 1
    for t in range(1, n):
        if step[t - 1] > same or dist(ref.astype(np.uint8), G[t]) > same * 1.25 or hidden[t] != hidden[t - 1]:
            runs.append([t, t]); ref = G[t].astype(np.float32); m = 1
        else:
            runs[-1][1] = t; m += 1; ref += (G[t] - ref) / m
    mean = [np.mean([G[t].astype(np.float32) for t in range(p, q + 1)], 0).astype(np.uint8) for p, q in runs]
    r = len(runs)
    if r > 1:
        D = np.zeros((r, r))
        for i in range(r):
            for j in range(i): D[i, j] = D[j, i] = dist(mean[i], mean[j], 3)
        cl = fcluster(linkage(squareform(D), 'average'), same * 1.35, 'distance')
    else: cl = np.array([1])
    # big middle picture of every group
    order = {}
    for c in cl:
        if c not in order: order[c] = len(order)
    cl = [order[c] for c in cl]; g = len(order); nm = names(g)
    who = np.zeros(n, int)
    for (p, q), c in zip(runs, cl): who[p:q + 1] = c
    acc = [None] * g; cnt = [0] * g
    for t, (i, im) in enumerate(frames(src, a, b)):
        c = who[t]
        if hidden[t] or cnt[c] >= 12: continue
        p = patch(im, Ms[t], box, H, 1.).astype(np.float32)
        acc[c] = p if acc[c] is None else acc[c] + p; cnt[c] += 1
    big = [None if x is None else np.clip(x / k, 0, 255).astype(np.uint8) for x, k in zip(acc, cnt)]
    c1 = [max(0, int((cx - bw / 2) * 1000)), max(0, int((cy - bh / 2) * 1000)), int((cx + bw / 2) * 1000), int((cy + bh / 2) * 1000)]
    ok = [x for x in big if x is not None]
    var = np.std(np.stack([cv2.GaussianBlur(x, (0, 0), 1.5) for x in ok]).astype(np.float32), 0).max(2) / 40 if len(ok) > 1 else np.zeros(ok[0].shape[:2])
    skin = skins(ok, c1, var)
    if dark is None:
        far = np.concatenate([away(lab(cv2.GaussianBlur(x, (0, 0), 1.2))[c1[1]:c1[3], c1[0]:c1[2]], skin).ravel() for x in ok])
        dark = float(np.clip(.27 * np.percentile(far, 99), 6, 15))
    S = [None if x is None else opening(x, c1, var, dark, look, skin) for x in big]
    fix = fix or {}
    out = {}
    for i, s in enumerate(S):
        d = dict(pictures=int(sum((who == i) & ~hidden)))
        if s: d.update(height=round(s['height']), width=round(s['width']), mean=round(s['mean']), tilt=s['tilt'], outline=s['outline'],
                       colours=colours(big[i], s['mask']))
        f = fix.get(nm[i])
        if isinstance(f, list): d.update(height=f[0], width=f[1], by_hand=True)
        out[nm[i]] = d
    alias = {k: v for k, v in fix.items() if isinstance(v, str)}
    lab_ = ['-' if hidden[t] else alias.get(nm[who[t]], nm[who[t]]) for t in range(n)]
    for k, v in alias.items():
        out[v]['pictures'] += out[k]['pictures']; out[k]['same_as'] = v
    # chin against the most shut drawing
    ids = [i for i in range(g) if S[i] and nm[i] not in alias]
    if ids:
        z = min(ids, key=lambda i: out[nm[i]]['height'])
        yb = max(S[i]['bottom'] for i in ids)
        y0 = int(max(cy * 1000 + 60, S[z]['bottom'] + 25)); y1 = int(min((cy + .26) * 1000, big[z].shape[0] - 72))
        xm = int(np.mean([S[z]['corners'][0][0], S[z]['corners'][1][0]]))
        for i in ids:
            if y1 - y0 > 30: out[nm[i]]['chin'], *out[nm[i]]['chin_diff'] = slide(big[z], big[i], (max(0, xm - 110), y0, xm + 110, y1))
    M = np.array(Ms)
    mxy = np.array([box[0] + box[2] / 2, box[1] + box[3] / 2, 1.])
    pos = (M[:, :2] @ mxy) / H * 1000
    rot = np.degrees(np.arctan2(M[:, 1, 0], M[:, 0, 0]))
    rr = [];                                                   # runs after joining by hand
    for t in range(n):
        if rr and rr[-1][0] == lab_[t]: rr[-1][1] += 1
        else: rr.append([lab_[t], 1])
    res = dict(name=name, source=os.path.basename(src.rstrip('/')), first=nr[0], last=nr[-1], pictures=n, H=H, box=list(box),
               same=round(same, 1), gap=round(gap, 2), noise=round(float(np.median(step)), 1), contrast=round(con), dark=round(dark, 1),
               runs=rr, drawings=out, held=round(float(np.min(cc)), 3),
               head=dict(dx=[round(float(v)) for v in (pos[:, 0].min() - pos[0, 0], pos[:, 0].max() - pos[0, 0])],
                         dy=[round(float(v)) for v in (pos[:, 1].min() - pos[0, 1], pos[:, 1].max() - pos[0, 1])],
                         turn=[round(float(rot.min()), 1), round(float(rot.max()), 1)],
                         moves=int(sum(np.hypot(*(pos[1:] - pos[:-1]).T) > 1.5))),
               else_={k: dict(changes=int(np.sum(np.nan_to_num(v) > .6)), seen=bool(np.isfinite(v).any())) for k, v in ev.items() if v})
    table = [(nr[t], lab_[t], out.get(lab_[t], {}).get('height', ''), out.get(lab_[t], {}).get('width', ''), round(float(pos[t, 0] - pos[0, 0]), 1),
              round(float(pos[t, 1] - pos[0, 1]), 1), round(float(rot[t]), 2), round(step[t - 1], 1) if t else 0, round(cc[t], 3)) for t in range(n)]
    if sheet: draw(sheet, name, big, S, out, nm, c1, H, res)
    return res, table


def draw(d, name, big, S, out, nm, c1, H, res):
    """every drawing large, once clean and once with the outline that was measured"""
    os.makedirs(d, exist_ok=True)
    x0, x1 = max(0, c1[0] - 60), min(big[0].shape[1] if big[0] is not None else 600, c1[2] + 60)
    y0, y1 = max(0, c1[1] - 60), min(740, c1[3] + 130)
    cells = []
    o = sorted([i for i in range(len(big)) if big[i] is not None and not out[nm[i]].get('same_as')], key=lambda i: out[nm[i]].get('height', 0))
    for i in o:
        a = big[i].copy(); b = a.copy(); e = out[nm[i]]
        if S[i]:
            cs, _ = cv2.findContours(S[i]['mask'], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(b, cs, -1, (0, 255, 0), 1)
        cv2.rectangle(b, (c1[0], c1[1]), (c1[2], c1[3]), (255, 160, 0), 1)
        if e.get('chin') is not None: cv2.putText(b, f"chin {e['chin']}", (x0 + 6, y1 - 8), 0, .55, (0, 0, 255), 1, 16)
        c = np.vstack([a[y0:y1, x0:x1], b[y0:y1, x0:x1]])
        t = np.full((26, c.shape[1], 3), 255, np.uint8)
        cv2.putText(t, f"{nm[i]}  h{e.get('height', '?')} w{e.get('width', '?')}  {e['pictures']}p", (4, 19), 0, .6, (0, 0, 0), 1, 16)
        cells.append(np.vstack([t, c]))
    if not cells: return
    few = sorted(sorted(o, key=lambda i: -out[nm[i]]['pictures'])[:10], key=lambda i: out[nm[i]].get('height', 0))
    row = []                                                   # the ten most used ones, only the box, for a quick look
    for i in few:
        b = big[i].copy()
        if S[i]: cv2.drawContours(b, cv2.findContours(S[i]['mask'], cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, (0, 255, 0), 1)
        c = b[max(0, c1[1] - 12):c1[3] + 12, max(0, c1[0] - 12):c1[2] + 12]; c = cv2.resize(c, (190, int(c.shape[0] * 190 / c.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.putText(c, f"{nm[i]} {out[nm[i]].get('height', '?')}x{out[nm[i]].get('width', '?')} {out[nm[i]]['pictures']}p c{out[nm[i]].get('chin', '?')}", (3, 12), 0, .42, (0, 0, 0), 3, 16)
        cv2.putText(c, f"{nm[i]} {out[nm[i]].get('height', '?')}x{out[nm[i]].get('width', '?')} {out[nm[i]]['pictures']}p c{out[nm[i]].get('chin', '?')}", (3, 12), 0, .42, (255, 255, 255), 1, 16)
        row.append(c)
    while len(row) < 10: row.append(np.zeros_like(row[0]))
    cv2.imwrite(os.path.join(d, name + '_small.jpg'), np.hstack(row), [1, 88])
    k = min(8, len(cells))
    while len(cells) % k: cells.append(np.full_like(cells[0], 255))
    cv2.imwrite(os.path.join(d, name + '.jpg'), np.vstack([np.hstack(cells[i:i + k]) for i in range(0, len(cells), k)]), [1, 88])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('src'); p.add_argument('first', type=int); p.add_argument('last', type=int); p.add_argument('box'); p.add_argument('H', type=float)
    p.add_argument('--name', default='shot'); p.add_argument('--sheets'); p.add_argument('--json'); p.add_argument('--info', default='{}')
    p.add_argument('--look', default='f'); p.add_argument('--same', type=float); p.add_argument('--dark', type=float); p.add_argument('--fix', default='{}')
    p.add_argument('--loud'); p.add_argument('--first-time', type=float, default=0); p.add_argument('--skip', default=''); p.add_argument('--table'); p.add_argument('--at', type=int)
    o = p.parse_args()
    skip = [tuple(int(v) for v in q.split('-')) for q in o.skip.split(',') if q]
    res, table = measure(o.src, o.first, o.last, [float(v) for v in o.box.split(',')], o.H, o.look, o.same, o.dark, json.loads(o.fix), skip, o.sheets, o.name, o.at)
    res.update(look=o.look); res.update(json.loads(o.info))
    if o.loud:
        L = np.array([[float(v) for v in l.split()[:2]] for l in open(o.loud) if l.strip()])
        t = o.first_time + (np.array([r[0] for r in table]) + .5) / 24
        res['loud'] = [round(float(v), 4) for v in np.interp(t, L[:, 0], L[:, 1])]
    if o.table:
        with open(o.table, 'w') as f:
            f.write('picture,drawing,height,width,head_x,head_y,turn,change,held\n' + '\n'.join(','.join(str(v) for v in r) for r in table) + '\n')
    if o.json:
        q = pathlib.Path(o.json); A = json.loads(q.read_text()) if q.exists() else []
        A = [e for e in A if e.get('name') != o.name] + [res]
        q.write_text('[\n' + ',\n'.join(json.dumps(e, ensure_ascii=False) for e in A) + '\n]\n')
    print(o.name, f"{res['pictures']}p same<{res['same']} gap {res['gap']} noise {res['noise']} contrast {res['contrast']} dark {res['dark']} held {res['held']} head {res['head']} else {res['else_']}")
    print(' '.join(f'{k}{n}' for k, n in res['runs']))
    print('  '.join(f"{k}:{v.get('height', '?')}x{v.get('width', '?')}/{v['pictures']}p chin{v.get('chin', '?')}" for k, v in res['drawings'].items() if not v.get('same_as')))


if __name__ == '__main__': main()
