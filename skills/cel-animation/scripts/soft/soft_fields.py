"""The arithmetic of the soft renderer: distances to chains of balls, soft joins, blur, paper, brush line. soft.c is compiled once, on first use, as scripts/stage/fast.py does it.
Without a compiler (or with SOFT_NUMPY=1 in the environment, for tests) numpy draws the same picture, only slower. Change one, change the other."""
import ctypes as C, hashlib, os, platform, shutil, subprocess, sys, tempfile
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np

HERE = Path(__file__).resolve().parent
_LIB = None


def lib():
    """The compiled helper, or None. Kept beside this file (or in the temporary folder) under the name of its source's fingerprint."""
    global _LIB
    if os.environ.get('SOFT_NUMPY'): return None
    if _LIB is not None: return _LIB or None
    src = HERE / 'soft.c'; end = {'darwin': '.dylib', 'win32': '.dll'}.get(sys.platform, '.so'); tag = hashlib.sha1(src.read_bytes()).hexdigest()[:10] + '-' + platform.machine() if src.exists() else ''
    for place in (HERE, Path(tempfile.gettempdir())):
        f = place / f'soft-{tag}{end}'
        if tag and not f.exists():
            cc = next((c for c in (os.environ.get('CC'), 'cc', 'clang', 'gcc') if c and shutil.which(c)), None)
            if not cc: break
            t = f.with_name(f'{f.name}.{os.getpid()}')
            try:
                if subprocess.run([cc, *(['-arch', platform.machine()] if sys.platform == 'darwin' else []), '-O3', '-shared', '-fPIC', '-ffp-contract=off', '-fno-math-errno', '-o', str(t), str(src), '-lm'], capture_output=True).returncode == 0: os.replace(t, f)
                else: t.unlink(missing_ok=True); break
            except OSError: continue
        if tag and f.exists():
            try: _LIB = _typed(C.CDLL(str(f))); return _LIB
            except OSError: pass
    print('soft_fields.py: soft.c could not be compiled (no C compiler found?). numpy draws the same picture, slowly', file=sys.stderr)
    _LIB = False; return None


def _typed(c):
    D, L, I, P, F = C.c_double, C.c_long, C.c_int, C.c_void_p, C.c_float
    c.soft_rows.argtypes, c.soft_limb.argtypes, c.soft_points.argtypes = [D, D, D, L, L, P, P, I, D, D, P], [D, D, D, L, L, L, L, P, D, P, P, P], [D, D, D, P, P, L, P]
    c.soft_capsule.argtypes, c.soft_join.argtypes, c.soft_pit.argtypes = [P, L, P, P, P, P], [P, P, P, I, L, P], [D, D, D, L, L, D, D, D, D, D, P]
    c.soft_blur.argtypes, c.soft_cover.argtypes = [P, L, L, P, L, I, P, L, P], [D, D, D, L, L, I, P, D, P, P]
    c.soft_looks.argtypes, c.soft_shine.argtypes = [D, D, D, L, L, I, P, P, P, P, P, D, D, L, P, D, P, P], [P, L, L, P, I, P, L, P, D, P]
    c.soft_paper.argtypes, c.soft_nib.argtypes = [P, I, I, F], [P, I, F, I, F, F, I, P]
    c.soft_capsule.restype = c.soft_join.restype = c.soft_pit.restype = c.soft_paper.restype = None
    return c


def floats(*v):
    """Numbers side by side, as C wants them. Hold on to them until the call is over."""
    return [np.ascontiguousarray(x, float) for x in v]


def capsule(P, a, b):
    """Distance to the hull of two balls (x, y, r), and how far along each point lies (0 to 1)."""
    if L := lib():
        P, a, b = floats(P, a, b); e, t = np.empty(P.shape[:-1]), np.empty(P.shape[:-1])
        L.soft_capsule(P.ctypes.data, e.size, a.ctypes.data, b.ctypes.data, e.ctypes.data, t.ctypes.data); return e, t
    d = b[:2] - a[:2]; t = np.clip(((P - a[:2]) @ d) / max(1e-6, d @ d), 0, 1)
    return np.linalg.norm(P - a[:2] - t[..., None] * d, axis=-1) - (a[2] + (b[2] - a[2]) * t), t


def join(a, b, soft):
    """Two forms become one: where they meet the edge runs in a curve that is `soft` wide."""
    L = lib()
    if L and np.ndim(a) and np.shape(a) == np.shape(b) and np.shape(soft) in ((), np.shape(a)) and float in (a.dtype, b.dtype):
        a, b, soft = floats(a, b, soft); d = np.empty(a.shape)
        L.soft_join(a.ctypes.data, b.ctypes.data, soft.ctypes.data, soft.size == 1, d.size, d.ctypes.data); return d
    h = np.clip(.5 + .5 * (b - a) / soft, 0, 1)
    return b + (a - b) * h - soft * h * (1 - h)


gauss = lru_cache(None)(lambda r: cv2.getGaussianKernel(round(8 * r + 1) | 1, r, cv2.CV_32F).ravel())


def blur(a, r, sparse=False, at=None):
    """sparse: most of a is 0. at: only near these points of the grid is the result wanted; elsewhere there is nothing sensible."""
    a, r, L = np.ascontiguousarray(a, 'f4'), max(.3, float(r)), lib()
    if L and r > .8:                                          # the same bits as OpenCV's
        k, o, at = gauss(r), np.empty(a.shape, 'f4'), None if at is None else np.ascontiguousarray(at, 'i8')
        if L.soft_blur(a.ctypes.data, *a.shape[::-1], k.ctypes.data, len(k) // 2, sparse, None if at is None else at.ctypes.data, 0 if at is None else len(at), o.ctypes.data) == 0: return o
    return cv2.GaussianBlur(a, (0, 0), r)


# ---------------------------------------------------------------- paper
def _ramp(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def _hash(a):
    a = a.astype('u4'); a ^= a >> np.uint32(16); a *= np.uint32(0x7feb352d); a ^= a >> np.uint32(15); a *= np.uint32(0x846ca68b); a ^= a >> np.uint32(16)
    return (a & np.uint32(65535)).astype('f4') / np.float32(32767.5) - np.float32(1)


def _ring(u, v, pu, pv, seed):
    i, j = np.floor(u).astype('i4'), np.floor(v).astype('i4'); s, t = _ramp(u - i), _ramp(v - j)
    knot = lambda i, j: _hash((i % pu).astype('u4') * np.uint32(7919) + (j % pv).astype('u4') * np.uint32(104729) + np.uint32(seed * 2654435761 & 0xffffffff))
    a, b, c, d = knot(i, j), knot(i + 1, j), knot(i, j + 1), knot(i + 1, j + 1); a = a + (b - a) * s; c = c + (d - c) * s; return a + (c - a) * t


def paper(n, seed, gain):
    """A sheet of paper, n x n x 4 bytes: 128 + gain * offset. Its edges meet."""
    if L := lib(): o = np.empty((n, n, 4), 'u1'); L.soft_paper(o.ctypes.data, n, seed, gain); return o
    y, x = np.mgrid[:n, :n].astype('u4'); X, Y = x.astype('f4') / np.float32(n), y.astype('f4') / np.float32(n)
    a = X + _ring(X * 7, Y * 9, 7, 9, seed + 11) * .021 + _ring(X * 19, Y * 17, 19, 17, seed + 12) * .0065; b = Y + _ring(X * 8, Y * 6, 8, 6, seed + 13) * .021 + _ring(X * 17, Y * 21, 17, 21, seed + 14) * .0065
    wide, wash, other = _ring(a * 4, b * 5, 4, 5, seed + 1), _ring(a * 10, b * 14, 10, 14, seed + 2), _ring(a * 21, b * 33, 21, 33, seed + 87); ft = _hash(x + y * np.uint32(n) + np.uint32(seed * 977))
    v = wash * .54 + other * .44 + .32 * _ring(a * 62, b * 61, 62, 61, seed + 237) + .18 * _ring(X * 195, Y * 184, 195, 184, seed + 1001); grain = _ring(X * 389, Y * 461, 389, 461, seed + 506); v = v + .095 * grain + .34 * wide
    l = 15 * v + 7 * ft + 2.1 * _ring(X * 512, Y * 154, 512, 154, seed + 5) + 3 * grain - 6 * (1 - _ramp(np.abs(v + .28) * 8)) + .6
    o = np.full((n, n, 4), 255, 'u1')
    for i, q in enumerate((l * .8 + 3 * other, l, l * 1.07 - 3 * wash)): o[..., i] = np.clip(128 + gain * q + .5, 0, 255)
    return o


# ---------------------------------------------------------------- the brush
def nib(p, w, seed=0, taper=.9, rough=.7, closed=False):
    """The outline of a stroke through close points p: pressed, lifted, with tips that run out. closed: the last point is the first."""
    p = np.ascontiguousarray(p, 'f4'); n = len(p)
    if n < 2: return np.empty((0, 2), 'f4')
    if L := lib(): o = np.empty((2 * n, 2), 'f4'); L.soft_nib(p.ctypes.data, n, w, seed, taper, rough, bool(closed), o.ctypes.data); return o
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; L_, start = max(float(t[-1]), 1e-6), seed * .482 + 1; turn = 2 * np.pi / L_
    f1, f2 = (turn * np.floor(.083 / turn + .5), turn * np.floor(.313 / turn + .5)) if closed else (.083, .313)
    a, b = np.r_[n - 2 if closed else 0, np.arange(n - 1)], np.r_[np.arange(1, n), 1 if closed else n - 1]; d = p[b] - p[a]; d = d / np.maximum(.01, np.linalg.norm(d, axis=1))[:, None]; k = np.stack([d[:, 1], -d[:, 0]], 1)
    end = np.minimum(L_ - t, t); press = 1 + .145 * np.sin(start + t * f1) + .09 * np.sin(t * f2 + start * 12) + .137 * np.sin(t / L_ * (2 * np.pi if closed else 7) + start)
    if not closed: press = press * (1 + (.07 + .93 * _ramp(np.sqrt(np.maximum(end, 0) / min(w * 6.2, L_ * .34))) - 1) * taper)
    q = p + k * (rough * (.30 * np.sin(t * .155 + start) + .42 * np.sin(t * .072 + start * 3.2) + .23 * np.sin(t * .633 + start * 11.4)) * _ramp(end / 8))[:, None]; r = k * (.5 * w * press)[:, None]
    return np.concatenate([q + r, (q - r)[::-1]]).astype('f4')
