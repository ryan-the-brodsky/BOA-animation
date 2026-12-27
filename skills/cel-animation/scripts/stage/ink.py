"""From solid shapes to a drawing: outline with an even thin pen, flat colour, one hard angular shadow.

    s = Sheet(view, size)                 view: metres -> points of the drawing; see View
    s.add('arm.L', V, T, skin, ...)       one piece of the figure: corners in the room, triangles
    s.paint(canvas)                       pieces from the back to the front

A piece is drawn whole, also where another one covers it, exactly as with paint on film: so the lines meet as in a drawing by hand. Outlines are the edge of the shape, drawn again with few long curves (Schneider's fit); shadows get straight edges and points."""
import ctypes as C
import sys
from pathlib import Path
import cv2
import numpy as np
import skia as sk
from scipy import ndimage
STAGE = Path(__file__).resolve().parent
for p in (str(STAGE), str(STAGE.parent)):
    if p not in sys.path: sys.path.insert(0, p)
import body as B, fast
import plain, cutsafe      # (cutsafe: a shape that Skia cannot cut does not stop the work)

INK = '1c1715'


class View:
    """A lens: place and directions, f in points for one metre at one metre, (cx, cy) the point where the axis of the lens meets the picture."""
    def __init__(s, at, right, up, fwd, f, cx, cy): s.at, s.R, s.f, s.cx, s.cy = np.array(at, float), np.array([right, up, fwd], float), f, cx, cy
    def __call__(s, P): Q = (np.asarray(P, float) - s.at) @ s.R.T; z = np.maximum(Q[..., 2], .05); return np.stack([s.cx + s.f * Q[..., 0] / z, s.cy - s.f * Q[..., 1] / z, z], -1)
    def scaled(s, k, x0=0, y0=0): return View(s.at, *s.R, s.f * k, (s.cx - x0) * k, (s.cy - y0) * k)


ptr = lambda a: a.ctypes.data_as(C.c_void_p)


def flat_cam(W, H): return dict(at=(0, 0, 0), right=(1, 0, 0), up=(0, -1, 0), fwd=(0, 0, 1), W=W, H=H, f=1000., ortho=False)


def raster(q, T, W, H):
    """q: (x, y, distance) of every corner in points -> distance and number of the triangle seen at each point."""
    z = q[:, 2]; U = np.ascontiguousarray(np.stack([(q[:, 0] - W / 2) * z / 1000, (q[:, 1] - H / 2) * z / 1000, z], 1)); T = np.ascontiguousarray(T, 'i4'); near = np.empty((H, W), 'f4'); tid = np.empty((H, W), 'i4'); c = fast.cam(flat_cam(W, H))
    fast.need().raster(C.byref(c), ptr(U), C.c_int64(len(U)), ptr(T), C.c_int64(len(T)), None, ptr(near), ptr(tid)); return np.where(tid >= 0, 1 / np.maximum(near, 1e-9), np.inf).astype('f4'), tid


# ---------------------------------------------------------------- long clean curves through many points
def bez(c, t): t = t[:, None]; return (1 - t) ** 3 * c[0] + 3 * t * (1 - t) ** 2 * c[1] + 3 * t * t * (1 - t) * c[2] + t ** 3 * c[3]
def fit_one(p, u, a, b):
    A = np.stack([3 * u * (1 - u) ** 2, 3 * u * u * (1 - u)], 1); X = p - ((1 - u) ** 3 + 3 * u * (1 - u) ** 2)[:, None] * p[0] - (u ** 3 + 3 * u * u * (1 - u))[:, None] * p[-1]; c00, c01, c11 = (A[:, 0] ** 2).sum(), (A[:, 0] * A[:, 1]).sum() * (a @ b), (A[:, 1] ** 2).sum(); x0, x1 = (A[:, 0] * (X @ a)).sum(), (A[:, 1] * (X @ b)).sum(); D = c00 * c11 - c01 * c01; L = np.linalg.norm(p[-1] - p[0]); l, r = ((x0 * c11 - x1 * c01) / D, (c00 * x1 - c01 * x0) / D) if abs(D) > 1e-9 else (0, 0)
    if l < 1e-3 * L or r < 1e-3 * L or l > 3 * L + 9 or r > 3 * L + 9: l = r = L / 3
    return np.array([p[0], p[0] + a * l, p[-1] + b * r, p[-1]])


def tangent(p, k): q = p[:min(k, len(p) - 1) + 1]; d = q[1:] - q[0]; w = np.linspace(1, .4, len(d))[:, None]; v = (d * w).sum(0); n = np.linalg.norm(v); return v / n if n > 1e-9 else np.array([1., 0.])


def fit(p, err, a=None, b=None, k=8, deep=0):
    """Bezier curves through the points p, nowhere further away than err."""
    if len(p) < 3 or np.linalg.norm(np.diff(p, axis=0), axis=1).sum() < 2: return [np.array([p[0], p[0] + (p[-1] - p[0]) / 3, p[0] + (p[-1] - p[0]) * 2 / 3, p[-1]])]
    a = tangent(p, k) if a is None else a; b = tangent(p[::-1], k) if b is None else b; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; u = s / s[-1]
    for i in range(5):
        c = fit_one(p, u, a, b); q = bez(c, u); d = ((q - p) ** 2).sum(1); m = int(d.argmax())
        if d[m] < err * err: return [c]
        if d[m] > (err * 6) ** 2: break
        d1 = 3 * ((1 - u)[:, None] ** 2 * (c[1] - c[0]) + 2 * (u * (1 - u))[:, None] * (c[2] - c[1]) + u[:, None] ** 2 * (c[3] - c[2])); d2 = 6 * ((1 - u)[:, None] * (c[2] - 2 * c[1] + c[0]) + u[:, None] * (c[3] - 2 * c[2] + c[1])); n = ((q - p) * d1).sum(1); m_ = (d1 * d1).sum(1) + ((q - p) * d2).sum(1); u = np.clip(np.maximum.accumulate(u - np.where(np.abs(m_) > 1e-9, n / np.where(np.abs(m_) > 1e-9, m_, 1), 0)), 0, 1)
    m = min(max(m, 2), len(p) - 3) if len(p) > 5 else len(p) // 2; w = min(k, m, len(p) - 1 - m); t = p[m + w] - p[m - w]; n = np.linalg.norm(t); t = t / n if n > 1e-9 else np.array([1., 0.]); return fit(p[:m + 1], err, a, -t, k, deep + 1) + fit(p[m:], err, t, b, k, deep + 1)


def even(p, step, closed=False):
    p = np.asarray(p, float); q = np.vstack([p, p[:1]]) if closed else p; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; n = max(2, int(round(s[-1] / step))); t = np.linspace(0, s[-1], n + 1)[:n + (not closed)]; return np.stack([np.interp(t, s, q[:, 0]), np.interp(t, s, q[:, 1])], 1)


def soft(p, sig, closed):
    from scipy.ndimage import gaussian_filter1d as g
    return g(p, sig, axis=0, mode='wrap' if closed else 'nearest') if len(p) > 4 else p


def corners(p, k, deg):
    """Where a closed outline turns sharply."""
    a = p - np.roll(p, k, 0); b = np.roll(p, -k, 0) - p; t = np.degrees(np.abs(np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1)))); n = len(p); out = []
    for i in np.argsort(-t):
        if t[i] < deg: break
        if all(min(abs(i - j), n - abs(i - j)) > k * 1.5 for j in out): out.append(int(i))
    return sorted(out)


def curves(p, closed, err, sharp=58, k=5, sig=1.6):
    """One contour as a list of Bezier curves; corners stay corners."""
    p = even(p, 1., closed)
    if len(p) < 8: return []
    if not closed: return fit(soft(p, sig * 1.5, False), err)
    c = corners(soft(p, sig * .8, True), k, sharp); q = soft(p, sig, True); raw = soft(p, .5, True)
    if not c: i = int(np.argmin(q[:, 1])); c = [i]; q = np.roll(q, -i, 0); t = q[4] - q[-4]; t = t / (np.linalg.norm(t) + 1e-9); return fit(np.vstack([q, q[:1]]), err, t, -t)
    out = []; n = len(p)
    for i, j in zip(c, c[1:] + [c[0] + n]):
        ix = np.arange(i, j + 1) % n; g = raw[ix]; g = soft(g, sig * 1.5, False) if len(g) > 6 else g; g[0], g[-1] = raw[i], raw[j % n]; out += fit(g, err)
    return out


def path_of(cs, closed=True, path=None):
    path = path or sk.Path()
    if not len(cs): return path      # a line too short to be one
    path.moveTo(*map(float, cs[0][0]))
    for c in cs: path.cubicTo(*map(float, np.concatenate(c[1:])))
    if closed: path.close()
    return path


def outline(mask, err=1.6, least=60, holes=True, sharp=58, off=(0, 0)):
    """A shape of points -> path of long curves. least: smaller islands and holes are left out."""
    path = sk.Path(); path.setFillType(sk.PathFillType.kEvenOdd); con, tree = cv2.findContours(mask.astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    for c, h in zip(con, tree[0] if tree is not None else ()):
        if cv2.contourArea(c) < least or (h[3] >= 0 and (not holes or cv2.contourArea(c) < least * 1.5)): continue
        p = c[:, 0].astype(float) + .5 + off; p = (p - p.mean(0)) * (1 + .5 / max(6, np.ptp(p, 0).mean() / 2)) + p.mean(0) if h[3] < 0 else p; cs = curves(p, True, err, sharp)
        if cs: path_of(cs, True, path)
    return path


def open_outline(mask, off, gone, err, least):
    """The outline without some of it. gone(points) -> which of them have no line (where a sleeve goes over into the shirt)."""
    out = []; con, _ = cv2.findContours(mask.astype('u1'), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    for c in con:
        if cv2.contourArea(c) < least: continue
        p = soft(even(c[:, 0].astype(float) + .5 + off, 1., True), 1., True); n = len(p); far = ~(ndimage.uniform_filter1d(gone(p).astype('f4'), 9, mode='wrap') > .5)
        if far.all(): out.append(path_of(curves(p, True, err))); continue
        if not far.any(): continue
        i = int(np.argmin(far)); p, far = np.roll(p, -i, 0), np.roll(far, -i); a = None
        for k in range(n + 1):
            on = k < n and far[k]
            if on and a is None: a = k
            if not on and a is not None:
                g = p[a:k]; a = None
                if len(g) < 8: continue
                t = corners(np.vstack([g, g[::-1][1:-1]]), 5, 58) if False else [q for q in corners(g, 5, 58) if 8 < q < len(g) - 8]; path = sk.Path(); [path_of(fit(soft(g[x:y + 1], 2.2, False), err), False, path) for x, y in zip([0] + t, t + [len(g) - 1])]; out.append(path)
    return out


def fewer(p, least):
    """A closed line of straight edges without its small notches: the corner whose triangle is smallest goes first, until every triangle has at least this area."""
    p = list(map(tuple, p.astype(float)))
    while len(p) > 3:
        q = np.array(p); a, c = np.roll(q, 1, 0) - q, np.roll(q, -1, 0) - q; k = np.abs(a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]) / 2; i = int(k.argmin())
        if k[i] >= least: break
        p.pop(i)
    return np.array(p)


def tips(p, short):
    """A tongue of shade ends in a point, never in a short straight edge: the two corners of such an end become one."""
    i = 0
    while len(p) > 4 and i < len(p):
        a, b, c, d = (p[(i + j) % len(p)] for j in range(4)); u, v, w = b - a, c - b, d - c; n = np.linalg.norm(v)
        if n < short and u @ w < -.5 * np.linalg.norm(u) * np.linalg.norm(w) and min(np.linalg.norm(u), np.linalg.norm(w)) > n and (u[0] * v[1] - u[1] * v[0]) * (v[0] * w[1] - v[1] * w[0]) > 0: p = p.copy(); p[(i + 1) % len(p)] = (b + c) / 2; p = np.delete(p, (i + 2) % len(p), 0)
        else: i += 1
    return p


def reaching(p, way):
    """Which corners of a shade reach into the light, and how flat each one is. way: 1 or -1, the turn of its outline (turning)."""
    a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p; size = lambda v: np.linalg.norm(v, axis=-1); return (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) * way > 0, (a * b).sum(1) / (size(a) * size(b) + 1e-9)


def turning(p, hole): q = np.roll(p, -1, 0); return (1 if (p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() > 0 else -1) * (-1 if hole else 1)


def plain_edge(p, hole, on):
    """A corner that is nearly flat is none: the bow of the longer stretch (eased) says the same, and says it in every drawing. Nothing of the old edge may lie further from the new one than such a bow."""
    way = turning(p, hole); all_ = p; at = list(range(len(p))); n = len(p); firm = ~on.where(p); up = lambda e: way * np.array([e[1], -e[0]]) / max(1e-6, np.hypot(*e))
    while len(at) > 4:
        best = None
        for j, i in enumerate(at):
            if firm[i]: continue
            a, b = at[j - 1], at[(j + 1) % len(at)]; e = all_[b] - all_[a]; L = np.hypot(*e); u = up(e); between = [(a + k) % n for k in range(1, (b - a) % n)]; h = (all_[between] - all_[a]) @ u / max(L, 1e-6)
            if L < 1 or h.min() < -.02 or h.max() > .075: continue
            q = on.who(np.stack([all_[i] + u * 7, all_[i] - u * 7]), False)
            if q[0] != q[1]: firm[i] = True; continue      # (the edge of a sleeve that lies over the body)
            big = np.abs(h).max() * L * L
            if best is None or big < best[0]: best = (big, j)
        if best is None: break
        at.pop(best[1])
    return all_[at]


def folds(p, hole, on):
    """Only a few points of a shade stay sharp, on every piece of cloth the flattest give way: a tiny one goes, a larger one is only rounded, else a whole piece of shade would come and go from one drawing to the next. Gives the corners and which of the points are rounded (on: as for eased)."""
    p = plain_edge(p, hole, on); way = turning(p, hole); dull = np.zeros(len(p), bool)
    while len(p) > 4:
        tip, flat = reaching(p, way); own = np.where(tip & ~dull & on.seen(p), on.who(p), 0); more = [w for w in set(own.tolist()) - {0} if (own == w).sum() > on.most[w]]
        if not more: break
        i = np.nonzero(np.isin(own, more))[0]; i = i[flat[i].argmax()]; a, b = p[i - 1] - p[i], p[(i + 1) % len(p)] - p[i]
        if abs(a[0] * b[1] - a[1] * b[0]) / 2 < on.tiny: p, dull = np.delete(p, i, 0), np.delete(dull, i)
        else: dull[i] = True
    return p, dull


def eased(p, dull, hole, on, path, off, full):
    """The edge of a shade as a hand draws it: every stretch bows a little towards the light, as the body under it is round. Points that reach into the light stay sharp, they are folds; what points back into the dark is rounded, and so is what is dull (folds). on: the cloth (core, where: is this point on it, seen: does nothing cover it, who: which piece, most: so many points on that piece, tiny: the area of a point nobody misses, turn: how far the cloth turns between two points). full: the whole shade, filled; a narrow tongue of light bows less, else it breaks in two."""
    way = turning(p, hole); size = lambda v: np.linalg.norm(v, axis=-1); n = len(p); tip, flat = reaching(p, way); q = np.roll(p, -1, 0); d = q - p; L = size(d); here = on.where(p); inner = np.sum([on.where(p + d * k) for k in (.25, .5, .75)], 0) > 1
    bow = np.array([.03 + .04 * on.turn(p[i] + d[i] * .15, p[i] + d[i] * .85) if inner[i] else 0. for i in range(n)]); up = way * np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(L, 1e-6)[:, None]
    for i in np.nonzero(bow)[0]:
        s = np.arange(4., 4 * bow[i] * L[i] + 6, 2.); room = 1e9; seam = 0
        for k in (.25, .5, .75):
            m = p[i] + d[i] * k; x, y = (m + up[i] * s[:, None]).round().astype(int).T; x, y = x.clip(0, full.shape[1] - 1), y.clip(0, full.shape[0] - 1); shut = (full[y, x] > 0) | ~on.core[y, x]; a, b = on.who(np.stack([m + up[i] * 7, m - up[i] * 7]), False)
            room = min(room, s[shut.argmax()] if shut.any() else 1e9); seam += a != b and a > 0 and b > 0
        bow[i] = 0. if seam > 1 else min(bow[i], .3 * room / L[i])      # (where a sleeve lies over the body the edge is the edge of the sleeve)
    c = (p + q) / 2 + up * (2 * bow * L)[:, None]      # (a curve of this kind reaches half way to its handle)
    cut = np.where(here & (~tip | dull), np.clip(.12 * np.tan(np.arccos(np.clip(flat, -1, 1)) / 2), .15, .3) * np.minimum(L, np.roll(L, 1)), 0.); a, z = cut / np.maximum(L, 1e-6), 1 - np.roll(cut, -1) / np.maximum(L, 1e-6); at = lambda i, k: (1 - k) ** 2 * p[i] + 2 * k * (1 - k) * c[i] + k * k * q[i]; P2 = lambda v: tuple(float(x) for x in v + off)
    path.moveTo(*P2(at(0, a[0])))
    for i in range(n):
        if bow[i]: m = (1 - z[i]) * ((1 - a[i]) * p[i] + a[i] * c[i]) + z[i] * ((1 - a[i]) * c[i] + a[i] * q[i]); path.quadTo(*P2(m), *P2(at(i, z[i])))
        else: path.lineTo(*P2(at(i, z[i])))
        j = (i + 1) % n
        if cut[j]:
            u, v = c[i] * (1 - z[i]) + q[i] * z[i] - p[i] * (1 - z[i]) - c[i] * z[i], c[j] * (1 - a[j]) + q[j] * a[j] - p[j] * (1 - a[j]) - c[j] * a[j]; s, e = at(i, z[i]), at(j, a[j]); x = u[0] * v[1] - u[1] * v[0]; k = ((e - s)[0] * v[1] - (e - s)[1] * v[0]) / x if abs(x) > 1e-6 else 0.; m = s + u * k; path.quadTo(*P2(m if k > 0 and size(m - q[i]) < 2 * cut[j] else q[i]), *P2(e))
    path.close()


def angular(mask, eps, least, off=(0, 0), few=0, on=None):
    """A shadow with straight edges and points. few: how much of its small notches goes (fewer). on: the cloth it lies on (eased)."""
    path = sk.Path(); path.setFillType(sk.PathFillType.kEvenOdd); con, tree = cv2.findContours(mask.astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); round_ = []
    for c, h in zip(con, tree[0] if tree is not None else ()):
        if cv2.contourArea(c) < least: continue
        p = cv2.approxPolyDP(soft(c[:, 0].astype(float), 2., True).astype('f4')[:, None], eps, True)[:, 0]
        if few and len(p) > 3: p = tips(fewer(p, few * eps * eps), 3.2 * eps)
        if on is not None and len(p) > 2: round_.append((*folds(p.astype(float), h[3] >= 0, on), h[3] >= 0)); continue
        if len(p) > 2: p = p + np.array(off); path.moveTo(*map(float, p[0])); [path.lineTo(*map(float, q)) for q in p[1:]]; path.close()
    if round_: full = np.zeros(mask.shape, 'u1'); cv2.fillPoly(full, [p.round().astype('i4') for p, _, _ in round_], 1); [eased(p, dull, hole, on, path, np.array(off, float), full) for p, dull, hole in round_]
    return path


def flowing(dark, mask, sig, least, off, u):
    """The border of a shade as one smooth line. Fewest corners (angular) means one corner more in this drawing and one less in the next: a kink that comes and goes. Here every line is evened out over the same width, so a small change of the shape is a small change of the line.
    Beyond the edge of the cloth it goes on as it ends there."""
    h, w = mask.shape; r = int(3 * sig / 2) + 3; n2 = (max(2, (w + 1) // 2), max(2, (h + 1) // 2)); half = lambda a: cv2.copyMakeBorder(cv2.resize(a.astype('f4'), n2, interpolation=cv2.INTER_AREA), r, r, r, r, cv2.BORDER_CONSTANT, value=0)
    m = half(mask) > .5; path = sk.Path()
    if not m.any(): return path
    d = half(dark & mask) > .5; _, lab = cv2.distanceTransformWithLabels((~m).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); own = np.zeros(lab.max() + 1, 'f4'); own[lab[m]] = d[m]; s = cv2.GaussianBlur(own[lab], (0, 0), max(.8, sig / 2)) > .5
    if s.all(): x, y = off; path.addRect(sk.Rect.MakeXYWH(float(x) - 2 * r, float(y) - 2 * r, w + 4. * r, h + 4. * r)); return path
    path = outline(np.pad(s, 1), err=.35 * u, least=least / 4, sharp=75, off=(-r - 1, -r - 1)); m_ = sk.Matrix(); m_.setScale(2, 2); m_.postTranslate(float(off[0]), float(off[1])); path.transform(m_); return path


def pointed(lit, mask, sig, wide, share, seen=None, sure=False):
    """Shade as somebody draws it. A piece of shade or of light that is nowhere as wide as `wide` is left out whole; what stays keeps its thin points (share). No sliver runs along the outline, and no small island floats in the middle. seen: the part that nothing covers, at half size. (Worked out at half size: the edges become straight lines anyway.) sure: which patches are there has been decided for the whole movement (steady.py), here only crumbs go."""
    h, w = mask.shape; n2 = (max(2, (w + 1) // 2), max(2, (h + 1) // 2)); sig, wide = sig / 2, wide / 2; disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * max(1, int(round(r))) + 1,) * 2); half = lambda a: cv2.copyMakeBorder(cv2.resize(a, n2, interpolation=cv2.INTER_AREA), 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    a = half(mask.astype('f4')); full = a > .5; m = full if seen is None else full & (np.pad(seen.astype('u1'), 1) > 0); area = m.sum()
    if not full.any(): return np.zeros(mask.shape, bool)
    k = cv2.GaussianBlur(a, (0, 0), sig); l = cv2.GaussianBlur(half(np.clip(lit, -.5, .5) * mask), (0, 0), sig) / np.maximum(k, 1e-3); edge = m & (cv2.erode(m.astype('u1'), np.ones((3, 3), 'u1')) == 0); opened = lambda x, r: cv2.morphologyEx(x.astype('u1'), cv2.MORPH_OPEN, disc(r))
    def whole(x, r, thin, least):
        x = opened(x, wide * share); slim = x & (opened(x, thin) == 0); n, lab = cv2.connectedComponents(slim)      # what is thin and runs along the outline goes
        if n > 1: L = np.bincount(lab[edge], minlength=n); A = np.bincount(lab.ravel(), minlength=n); D = np.bincount(lab[cv2.dilate((m & (x == 0)).astype('u1'), np.ones((3, 3), 'u1')) > 0], minlength=n); bad = (A < 1.5 * thin * L) & (L > 2 * thin) & (D > .5 * L); bad[0] = False; x = x & ~bad[lab]
        n, lab = cv2.connectedComponents(x.astype('u1')); ok = np.zeros(n, bool); ok[lab[cv2.distanceTransform(x.astype('u1'), cv2.DIST_L2, 3) >= r]] = True; size = np.bincount(lab.ravel(), minlength=n); ok &= ((np.bincount(lab[edge], minlength=n) > 0) & (size > least * area)) | (size > .08 * area); ok[0] = False
        if sure: ok = np.zeros(n, bool); ok[lab[cv2.distanceTransform(x.astype('u1'), cv2.DIST_L2, 3) >= .55 * r]] = True; ok[0] = False; return ok[lab]
        if least > .05: size = size * ok; ok &= (size > .15 * area) | (size > .4 * size.max()); ok &= size.sum() > .2 * area      # light: one or two large pieces, or the thing is dark altogether
        return ok[lab]
    light = whole(m & (l >= 0), wide * 1.1, wide * 1.9, .08); d = whole(m & ~light, wide * .95, wide * 1.0, .02) | full & ~m & (l < 0); return cv2.resize(d[1:-1, 1:-1].astype('u1'), (w, h), interpolation=cv2.INTER_NEAREST) > 0


def threads(E):
    """Thin lines of points -> ordered polylines (x, y)."""
    left = set(zip(*np.nonzero(E))); out = []; near = [(-1, 0), (0, 1), (1, 0), (0, -1), (-1, -1), (-1, 1), (1, 1), (1, -1)]; nb = lambda p: [(p[0] + a, p[1] + b) for a, b in near if (p[0] + a, p[1] + b) in left]
    for start in sorted(left, key=lambda p: len(nb(p))):
        if start not in left: continue
        l = [start]; left.discard(start)
        for _ in (0, 1):
            while True:
                n = nb(l[-1])
                if not n: break
                if len(l) > 5: d = np.subtract(l[-1], l[-6]); n.sort(key=lambda q: -np.dot(np.subtract(q, l[-1]), d) / np.hypot(*np.subtract(q, l[-1])))
                q = n[0]; left.discard(q); l.append(q)
                for r in n[1:]:
                    if abs(r[0] - q[0]) + abs(r[1] - q[1]) == 1: left.discard(r)
            l = l[::-1]
        out.append(np.array(l, float)[:, ::-1] + .5)
    return out


def col(h, a=255): return sk.Color(int(h[:2], 16), int(h[2:4], 16), int(h[4:], 16), a)
def fill(h, a=255): p = sk.Paint(AntiAlias=True, Color=col(h, a)); return p
def pen(w, h=INK, a=255): return sk.Paint(AntiAlias=True, Color=col(h, a), Style=sk.Paint.kStroke_Style, StrokeWidth=float(w), StrokeCap=sk.Paint.kRound_Cap, StrokeJoin=sk.Paint.kRound_Join)


def brush(p, w0, w1, power=1.):
    """A stroke that runs thin: outline of a line p with width w0 at its start and w1 at its end."""
    p = even(p, 1.5); t = np.gradient(p, axis=0); n = np.stack([-t[:, 1], t[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; w = (w0 + (w1 - w0) * np.linspace(0, 1, len(p)) ** power)[:, None] / 2; q = np.vstack([p + n * w, (p - n * w)[::-1]]); path = sk.Path(); path.addPoly([sk.Point(*map(float, x)) for x in q], True); return path


# ---------------------------------------------------------------- the figure as a pile of painted pieces
class Piece:
    def __init__(s, name, V, T, tone, **how):
        s.name, s.V, s.T, s.tone, s.how, s.held = name, V, T, tone, how, None; s.N = how['N'] if how.get('N') is not None else B.normals(V, T)


AWAY = 60      # so many drawing units a window may reach beyond the sheet: the edge where it is cut never comes into the picture
LARGE = 1 << 20      # only a window with more points than this is cut: every drawing of a whole figure stays the same to the point
PART = 1 << 17      # points shaded at one time; all at once needs 400 bytes for every point of the piece


class Sheet:
    """view: metres -> points of this sheet (W x H). Pieces are added, `below` says what always lies under what; everything else goes by distance."""
    def __init__(s, view, W, H, sun, unit): s.view, s.W, s.H, s.sun, s.u, s.p, s.rules, s.extra = view, W, H, B.unit(np.array(sun, float)), unit, [], [], {}

    def add(s, name, V, T, tone, **how): p = Piece(name, V, T, tone, **how); s.p.append(p); return p
    def below(s, a, *b): s.rules += [(a, x) for x in b]

    def look(s, edge=.12):
        """What each piece covers, how far it is, what is in shadow. A large window never reaches further than AWAY units beyond the sheet: what lies near the lens or behind it would else be a window of a hundred million points. A piece wholly outside keeps a tiny empty window."""
        out = int(np.ceil(AWAY * max(1., s.u))); far = np.array([s.W, s.H]) + out
        for p in s.p:
            q = s.view(p.V); e = q[np.unique(p.T), :2].clip(-1e6, 1e6); lo = np.floor(e.min(0)).astype(int) - 4; hi = np.ceil(e.max(0)).astype(int) + 5
            if (hi - lo).prod() > LARGE: lo = np.clip(lo, -out, far - 8); hi = np.maximum(np.minimum(hi, far), lo + 8)
            p.box = lo[0], lo[1], hi[0], hi[1]; p.off = lo.astype(float); p.q = q - [lo[0], lo[1], 0]      # every piece only has its own small window
            p.far, p.tid = raster(p.q, p.T, hi[0] - lo[0], hi[1] - lo[1]); m = p.tid >= 0; a, b, c = (p.q[p.T[:, i], :2] for i in range(3)); p.face = ((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) < 0; p.mask = m if not p.how.get('clean') else cv2.morphologyEx(m.astype('u1'), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(p.how['clean'] * s.u / 2) + 1,) * 2)) > 0      # no slivers
        s.shade(edge); new = []
        for p in list(s.p):
            if not p.how.get('open'): continue
            back = p.mask & ~p.face[p.tid.clip(0)]; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)); back = cv2.morphologyEx(back.astype('u1'), cv2.MORPH_OPEN, k) > 0; p.how.get('points') and not p.how.get('leaf') and back.any() and s.within(p, back)      # (leaf: a collar. Nobody looks up into it as into a sleeve)
            if back.sum() > 45 * s.u * s.u:      # the inside of a sleeve or a hem that one looks into
                q = Piece(p.name + ' inside', p.V, p.T, (p.tone[1], p.tone[1]), N=p.N); q.q, q.far, q.tid, q.face, q.box, q.off, q.dark = p.q, p.far, p.tid, p.face, p.box, p.off, None; q.mask = cv2.dilate(back.astype('u1'), k) * p.mask > 0; new.append(q); r_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(1.5 * s.u) + 1,) * 2); p.mask, p.big = (cv2.morphologyEx((m_ & ~back).astype('u1'), cv2.MORPH_OPEN, r_) > 0 for m_ in (p.mask, p.big)); s.rules.append((q.name, p.name)); s.rules += [(q.name, b) for b, a in s.rules if a == p.name and b != q.name]
        s.p += new

    def within(s, p, back):
        """What one sees through an opening belongs to the inside, whichever way it faces: a wide sleeve lets one look up to the shoulder."""
        f = np.where(p.mask, p.far, 0).astype('f4'); front = p.mask & ~back; jump = (np.abs(np.diff(f, axis=0, prepend=f[:1])) > .015) | (np.abs(np.diff(f, axis=1, prepend=f[:, :1])) > .015); n, lab, info, _ = cv2.connectedComponentsWithStats((front & ~jump).astype('u1'), connectivity=4); near = np.ones((7, 7), 'u1')
        for j in range(1, n):
            x, y, w, h, a = info[j]
            if a < 9 or j == 1 + info[1:, 4].argmax(): continue
            z = np.s_[max(0, y - 4):y + h + 4, max(0, x - 4):x + w + 4]; c = lab[z] == j; wide = cv2.dilate(c.astype('u1'), near) > 0; ring = wide & back[z]; rim = wide & front[z] & ~c; deep = np.median(f[z][c])
            if ring.sum() > .2 * (wide & ~c).sum() and (deep > np.median(f[z][ring]) - .003 or rim.any() and deep > np.median(f[z][rim]) + .015): back[z] |= wide & front[z] & (f[z] > deep - .02)

    def falls(s, p, X, N, lam, q, smap, fine):
        """The light on places X of the piece p (N: which way they face, lam: how much they face the sun), with the shadows that others throw."""
        U = X + N * .012 - q['at']; u, v, z = U @ q['right'], U @ q['up'], U @ q['fwd']; iu, iv = np.floor(fine / 2 + u * q['f']).astype(int).clip(0, fine - 1), np.floor(fine / 2 - v * q['f']).astype(int).clip(0, fine - 1); near = -smap[iv, iu]
        hid = (near < z - .014) & p.how.get('shadowed', True); return np.where(hid, np.minimum(lam, -.25), lam)

    def light_on(s, p, ys, xs, q, smap, fine):
        """How much light falls on these points of the piece p. held: it is known for each corner already, for the whole movement (steady.py)."""
        tt = p.tid[ys, xs]; A = p.q[p.T[tt]]; x, y = xs + .5, ys + .5; d = (A[:, 1, 1] - A[:, 2, 1]) * (A[:, 0, 0] - A[:, 2, 0]) + (A[:, 2, 0] - A[:, 1, 0]) * (A[:, 0, 1] - A[:, 2, 1]); d = np.where(np.abs(d) < 1e-9, 1e-9, d); a = ((A[:, 1, 1] - A[:, 2, 1]) * (x - A[:, 2, 0]) + (A[:, 2, 0] - A[:, 1, 0]) * (y - A[:, 2, 1])) / d; b = ((A[:, 2, 1] - A[:, 0, 1]) * (x - A[:, 2, 0]) + (A[:, 0, 0] - A[:, 2, 0]) * (y - A[:, 2, 1])) / d; w = np.clip(np.stack([a, b, 1 - a - b], 1), 0, 1)
        if p.held is not None: return (p.held[p.T[tt]] * w).sum(1) / np.maximum(w.sum(1), 1e-6)
        N = (p.N[p.T[tt]] * w[..., None]).sum(1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9; X = (p.V[p.T[tt]] * w[..., None]).sum(1); lam = N @ p.how.get('sun', s.sun); return s.falls(p, X, N, np.where(p.face[tt], lam, -lam), q, smap, fine)

    def sunmap(s):
        """What the sun sees: its camera, how far everything is from it, how fine."""
        cast = [p for p in s.p if p.how.get('casts', True)]; V = np.concatenate([p.V for p in cast]); T, n = [], 0
        for p in cast: T.append(p.T + n); n += len(p.V)
        T = np.ascontiguousarray(np.concatenate(T), 'i4'); fine = 1536; q = plain.light_camera(dict(sun=tuple(-s.sun)), V, np.arange(len(V)), fine); m = np.empty(fine * fine, 'f4'); lc = fast.cam(q); L = fast.lib(); V = np.ascontiguousarray(V, 'f8'); L.raster(C.byref(lc), ptr(V), C.c_int64(len(V)), ptr(T), C.c_int64(len(T)), None, ptr(m), None); texel = 1 / q['f']
        return q, m.reshape(fine, fine), fine

    def shade(s, edge):
        q, smap, fine = s.sunmap() if any(p.held is None and not p.how.get('flat') for p in s.p) else (None, None, 0)
        for p in s.p:
            if p.how.get('flat'): p.dark = None; continue
            Y_, X_ = np.nonzero(p.mask); lit = np.zeros(p.mask.shape, 'f4')
            for i in range(0, len(Y_), PART): ys, xs = Y_[i:i + PART], X_[i:i + PART]; lit[ys, xs] = s.light_on(p, ys, xs, q, smap, fine) - (edge + p.how.get('dim', 0) if p.held is None else 0.)
            p.lit = lit
        s.expose()
        for p in s.p:
            if p.how.get('flat'): continue
            lit, mask = p.lit, p.mask; mates = [q for q in s.p if q is not p and p.how.get('mates') and q.how.get('mates') == p.how['mates']]      # a sleeve and its shirt are one cloth: shaded together, and each goes a little way under the other
            for q in mates:
                x0, y0, x1, y1 = max(p.box[0], q.box[0]), max(p.box[1], q.box[1]), min(p.box[2], q.box[2]), min(p.box[3], q.box[3])
                if x1 <= x0 or y1 <= y0: continue
                A, B_ = (np.s_[y0 - r.box[1]:y1 - r.box[1], x0 - r.box[0]:x1 - r.box[0]] for r in (p, q)); more = q.mask[B_] & ~mask[A]; lit, mask = lit.copy(), mask.copy(); lit[A] = np.where(more, q.lit[B_], lit[A]); mask[A] |= more
            own = p.mask if not mates else (cv2.dilate(p.mask.astype('u1'), np.ones((3, 3), 'u1')) > 0) & mask; p.big = own
            if p.how.get('points'): p.open = s.open_to(p); p.dark = pointed(lit, mask, p.how.get('blur', 2.2) * s.u, p.how.get('thin', 3.) * s.u, p.how['points'], p.open | (mask & ~p.mask)[::2, ::2], p.held is not None) & (cv2.dilate(own.astype('u1'), np.ones((3, 3), 'u1')) > 0); continue
            sig = p.how.get('blur', 2.2) * s.u; k = cv2.GaussianBlur(mask.astype('f4'), (0, 0), sig); l = cv2.GaussianBlur(np.clip(lit, -.5, .5), (0, 0), sig) / np.maximum(k, 1e-3); d = (l < 0) & mask; disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r * s.u) + 1,) * 2); thin = p.how.get('thin', 3.); light = cv2.morphologyEx((mask & ~d).astype('u1'), cv2.MORPH_OPEN, disc(thin)); d = cv2.morphologyEx((mask & (light == 0)).astype('u1'), cv2.MORPH_OPEN, disc(thin * .8)); p.dark = (cv2.dilate(d, np.ones((3, 3), 'u1')) > 0) & (cv2.dilate(own.astype('u1'), np.ones((3, 3), 'u1')) > 0)      # no slivers of light or shadow

    def expose(s): pass      # (wardrobe.py: how much of the person lies in shade)

    def open_to(s, p):
        """Which part of a piece nothing else covers (every second point): only there it matters how a piece of shade looks."""
        cut = lambda q: (lambda x, y, h, w: (np.s_[max(0, y):max(0, min(s.H // 2 + 2, y + h)), max(0, x):max(0, min(s.W // 2 + 2, x + w))], np.s_[max(0, -y):max(0, min(h, s.H // 2 + 2 - y)), max(0, -x):max(0, min(w, s.W // 2 + 2 - x))]))(int(q.box[0]) // 2, int(q.box[1]) // 2, *q.far[::2, ::2].shape)
        if getattr(s, 'front', None) is None:
            s.front = np.full((s.H // 2 + 2, s.W // 2 + 2), np.inf, 'f4')
            for q in s.p: a, b = cut(q); f = q.far[::2, ::2][b]; s.front[a] = np.minimum(s.front[a], np.where(q.mask[::2, ::2][b], f, np.inf))
        a, b = cut(p); out = np.zeros(p.far[::2, ::2].shape, bool); out[b] = p.far[::2, ::2][b] <= s.front[a] + .0025; return out & p.mask[::2, ::2]

    def order(s):
        """From the back to the front: rules first, then distance where two pieces cover each other, the largest cover first."""
        n = len(s.p); at = {p.name: i for i, p in enumerate(s.p)}; under = [set() for _ in range(n)]      # under[i]: what lies above i, directly
        def reach(i, j):
            todo, seen = [i], set()
            while todo:
                x = todo.pop()
                if x == j: return True
                if x not in seen: seen.add(x); todo += under[x]
            return False
        for a, b in s.rules:
            if a in at and b in at and not reach(at[b], at[a]): under[at[a]].add(at[b])
        votes = []
        for i in range(n):
            for j in range(i + 1, n):
                a, b = s.p[i], s.p[j]; x0, y0, x1, y1 = max(a.box[0], b.box[0]), max(a.box[1], b.box[1]), min(a.box[2], b.box[2]), min(a.box[3], b.box[3])
                if x1 <= x0 or y1 <= y0: continue
                A, B_ = (np.s_[y0 - p.box[1]:y1 - p.box[1], x0 - p.box[0]:x1 - p.box[0]] for p in (a, b)); m = a.mask[A] & b.mask[B_]; k = int(m.sum())
                if k > 12: d = a.far[A][m] - b.far[B_][m]; v = float(np.sign(d).sum()); votes.append((abs(v), i, j) if v > 0 else (abs(v), j, i))
        for v, a, b in sorted(votes, reverse=True):
            if not reach(b, a): under[a].add(b)
        out, left = [], set(range(n)); deg = [0] * n
        for a in range(n):
            for b in under[a]: deg[b] += 1
        while left: i = min((x for x in left if deg[x] == 0), key=lambda x: -np.median(s.p[x].far[s.p[x].mask]) if s.p[x].mask.any() else 0); left.discard(i); out.append(s.p[i]); [deg.__setitem__(b, deg[b] - 1) for b in under[i]]
        s.p = out; top = np.full((s.H, s.W), -1, 'i2')
        for i, p in enumerate(out): x0, y0, x1, y1 = p.box; a, b = max(0, -x0), max(0, -y0); w = top[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]; w[p.mask[b:b + w.shape[0], a:a + w.shape[1]]] = i
        s.top = top; return out

    def seen(s, X, p, slack=.02):
        """Which points of the room X, on the piece p, one sees."""
        q = s.view(X); x, y = q[:, 0].astype(int), q[:, 1].astype(int); ok = (x >= 0) & (y >= 0) & (x < s.W) & (y < s.H); x, y = x.clip(0, s.W - 1), y.clip(0, s.H - 1); i = s.p.index(p); around = np.zeros(len(x), bool)
        for a, b in ((0, 0), (2, 0), (-2, 0), (0, 2), (0, -2)): around |= s.top[(y + a).clip(0, s.H - 1), (x + b).clip(0, s.W - 1)] == i
        h, w_ = p.far.shape; return ok & around & (q[:, 2] < p.far[(y - p.box[1]).clip(0, h - 1), (x - p.box[0]).clip(0, w_ - 1)] + slack), q[:, :2]

    def creases(s, p, jump, parts=None, least=6, only=None):
        """Lines inside a piece: where one part of it stands in front of another."""
        f = np.where(p.mask, p.far, np.nan); E = np.zeros(p.mask.shape, bool)
        for ax, by in ((0, 1), (0, -1), (1, 1), (1, -1)): E |= np.nan_to_num(np.roll(f, by, ax) - f, nan=0) > jump
        if parts is not None:
            o = np.where(p.mask, parts[p.tid.clip(0)], 0); a = np.roll(o, 1, 0); b = np.roll(o, 1, 1); E |= (o != a) & (o > 0) & (a > 0) | (o != b) & (o > 0) & (b > 0)
        if only is not None: E &= only[p.tid.clip(0)]
        E &= cv2.erode(p.mask.astype('u1'), np.ones((3, 3), 'u1')) > 0; return [curves(l + p.off, False, 1.1) for l in threads(E) if len(l) > least * s.u]


def spline(p, closed=False, path=None):
    """A soft curve exactly through a few points (Catmull and Rom, centripetal)."""
    p = np.asarray(p, float); n = len(p)
    if n < 3: q = path or sk.Path(); q.moveTo(*map(float, p[0])); q.lineTo(*map(float, p[-1])); return q
    d = lambda a, b: max(np.linalg.norm(a - b) ** .5, 1e-3); g = (lambda i: p[i % n]) if closed else (lambda i: p[i] if 0 <= i < n else (2 * p[0] - p[1] if i < 0 else 2 * p[-1] - p[-2])); cs = []
    for i in range(n if closed else n - 1):
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2); x, y, z = d(a, b), d(b, c), d(c, e); m = (b - a) / x - (c - a) / (x + y) + (c - b) / y; k = (c - b) / y - (e - b) / (y + z) + (e - c) / z; cs.append(np.array([b, b + m * y / 3, c - k * y / 3, c]))
    return path_of(cs, closed, path)
def polygon(p): q = sk.Path(); q.addPoly([sk.Point(*map(float, x)) for x in p], True); return q
def through(p, n=24):
    """The same curve as points."""
    m = sk.PathMeasure(spline(p), False); L = m.getLength(); return np.array([(lambda r: (r[0].x(), r[0].y()))(m.getPosTan(L * i / (n - 1))) if L > 0 else tuple(p[0]) for i in range(n)])
