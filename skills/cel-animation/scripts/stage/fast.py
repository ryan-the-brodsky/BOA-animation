"""The pictures of the stage without Blender, and the heavy loops of the skin: compiles fast.c once and calls it. Without a compiler everything returns None and numpy does the same more slowly (with STAGE_NUMPY=1 the loops of the skin, for tests)."""
import ctypes as C, hashlib, os, platform, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
LIB = None


class Cam(C.Structure):
    _fields_ = [(n, C.c_double * 3) for n in ('at', 'r', 'u', 'f')] + [('k', C.c_double)] + [(n, C.c_int32) for n in ('W', 'H', 'ortho', 'pad')]


def lib():
    """The compiled helper, or None. Kept beside this file (or in the temporary folder) under the name of its source's fingerprint."""
    global LIB
    if LIB is not None: return LIB or None
    src = HERE / 'fast.c'; end = {'darwin': '.dylib', 'win32': '.dll'}.get(sys.platform, '.so'); tag = hashlib.sha1(src.read_bytes()).hexdigest()[:10] + '-' + platform.machine() if src.exists() else ''
    for place in (HERE, Path(tempfile.gettempdir())):
        f = place / ('fast-%s%s' % (tag, end))
        if tag and not f.exists():
            cc = next((c for c in (os.environ.get('CC'), 'cc', 'clang', 'gcc') if c and shutil.which(c)), None)
            if not cc: break
            t = f.with_name('%s.%d' % (f.name, os.getpid()))
            try:
                if subprocess.run([cc, *(['-arch', platform.machine()] if sys.platform == 'darwin' else []), '-O3', '-shared', '-fPIC', '-o', str(t), str(src), '-lm'], capture_output=True).returncode == 0: os.replace(t, f)
            except OSError: continue
        if tag and f.exists():
            try: LIB = C.CDLL(str(f)); return LIB
            except OSError: pass
    LIB = False; return None


def need():
    """The same for work that numpy cannot do instead: finished drawings."""
    if lib() is None: raise SystemExit('CANNOT RUN: finished drawings need a C compiler once. On a Mac: xcode-select --install. On Linux: apt install gcc')
    return LIB


ROOM = {}


def room(name, n, kind):
    """Memory that is used again for the next picture; asking the system for 64 MB each time takes longer than filling it."""
    if name not in ROOM or len(ROOM[name]) < n: ROOM[name] = np.empty(n, kind)
    return ROOM[name][:n]


def cam(c): return Cam(*[(C.c_double * 3)(*map(float, c[k])) for k in ('at', 'right', 'up', 'fwd')], float(c['f']), int(c['W']), int(c['H']), int(bool(c['ortho'])), 0)


def shoot(cams, light, geo, shadows=True, fine=4096):
    """geo as the stage gives it: corners, normals, triangles, owner of each triangle, corners that cast a shadow."""
    L = lib()
    if not L: return None
    import plain as R
    V, N, T, O, caster = geo; V = np.ascontiguousarray(V, 'f8'); N = np.ascontiguousarray(N, 'f8'); T = np.ascontiguousarray(T, 'i4'); p = lambda a: a.ctypes.data_as(C.c_void_p) if a is not None else None
    lc = m = None; texel = 0.
    if light is None:                                                 # only who and how far
        out = []
        for c in cams:
            s = c['H'], c['W']; near, tid = room('near', s[0] * s[1], 'f4').reshape(s), room('who', s[0] * s[1], 'i4').reshape(s); k = cam(c); L.raster(C.byref(k), p(V), C.c_int64(len(V)), p(T), C.c_int64(len(T)), None, p(near), p(tid)); on = tid >= 0; far = np.full(s, np.inf, 'f4'); far[on] = -near[on] if c['ortho'] else 1 / near[on].astype(float)
            out.append(dict(owner=np.where(on, O[tid.clip(0)], -1).astype('i2'), far=far, lit=np.ones(s, 'f4')))
        return out
    if shadows and len(caster):
        q = R.light_camera(light, V, caster, fine); is_ = np.zeros(len(V), bool); is_[caster] = True; use = is_[T[:, 0]].astype('u1'); m = room('light', fine * fine, 'f4'); lc = cam(q); texel = 1 / q['f'] if q['ortho'] else 0.
        L.raster(C.byref(lc), p(V), C.c_int64(len(V)), p(T), C.c_int64(len(T)), p(use), p(m), None)
    out = []; sun = 'sun' in light; d = np.array(light['sun' if sun else 'lamp'], 'f8')
    for c in cams:
        k = cam(c); n = c['W'] * c['H']; near, tid = room('near', n, 'f4'), room('who', n, 'i4'); far, lit = np.empty(n, 'f4'), np.empty(n, 'f4')
        L.raster(C.byref(k), p(V), C.c_int64(len(V)), p(T), C.c_int64(len(T)), None, p(near), p(tid)); L.shade(C.byref(k), p(V), p(N), p(T), p(near), p(tid), C.c_int(sun), p(d), C.byref(lc) if lc else None, p(m), C.c_double(texel), p(far), p(lit))
        s = (c['H'], c['W']); out.append(dict(owner=np.where(tid >= 0, O[tid.clip(0)], -1).astype('i2').reshape(s), far=far.reshape(s), lit=lit.reshape(s)))
    return out


# ---------------------------------------------------------------- the same loops as in body.py and stage.py (each returns None without a compiler)
def loops(): return None if os.environ.get('STAGE_NUMPY') else lib()


def call(name, *a):
    """Arrays as pointers, whole numbers as 64 bits where the array lengths stand; see fast.c."""
    L = loops()
    if L: getattr(L, name)(*[x.ctypes.data_as(C.c_void_p) if isinstance(x, np.ndarray) else x for x in a])
    return bool(L)


n8 = C.c_int64
i4 = lambda a: np.ascontiguousarray(a, 'i4')
f8 = lambda a: np.ascontiguousarray(a, 'f8')


def finer(net, V):
    if not loops(): return None
    q = net.__dict__.get('c') or net.__dict__.setdefault('c', [i4(x) for x in (net.F, net.e, net.inv, net.ec, net.val, net.fc)] + [net.border.astype('u1')]); F, e, inv, ec, val, fc, border = q; out = np.empty((net.n + len(e) + len(F), 3)); call('finer', f8(V), n8(net.n), F, n8(len(F)), e, n8(len(e)), inv, ec, val, fc, border, out); return out


def normals(V, F):
    if not loops(): return None
    N = np.empty((len(V), 3)); F = i4(F); call('normals', f8(V), n8(len(V)), F, n8(len(F)), C.c_int(F.shape[1]), N); return N


def smooth(V, e, many, rounds, share):
    if not loops(): return None
    V = np.array(V, 'f8', order='C'); call('smooth', V, n8(len(V)), e, n8(len(e)), many, C.c_int(rounds), C.c_double(share)); return V


def boxes(o, K):
    if not loops(): return None
    q = np.empty((K, 5), 'i4'); call('boxes', np.ascontiguousarray(o), *map(C.c_int, o.shape), C.c_int(K), q); return q


def tones(o, dark, col):
    if not loops(): return None
    im = np.empty(o.shape + (3,), 'u1'); call('tones', np.ascontiguousarray(o), np.ascontiguousarray(dark, 'u1'), n8(o.size), np.ascontiguousarray(col, 'u1'), im); return im


def contour(o, who, far):
    if not loops(): return None
    e = np.empty(o.shape, 'u1'); call('contour', np.ascontiguousarray(o), np.ascontiguousarray(who, 'i2'), np.ascontiguousarray(far, 'f4'), *map(C.c_int, o.shape), e); return e.astype(bool)


def fronts(o, far, K):
    if not loops(): return None
    q = np.empty((2, K, K), 'i4'); call('fronts', np.ascontiguousarray(o), np.ascontiguousarray(far, 'f4'), *map(C.c_int, o.shape), C.c_int(K), q); return q


def skin(V, wi, wt, q, dual):
    if not loops(): return None
    out = np.empty((len(V), 3)); call('skin', f8(V), n8(len(V)), i4(wi), f8(wt), f8(q), f8(dual), out); return out


def closest(V, q):
    if not loops(): return None
    V = f8(V); q = f8(q); ax = int(np.ptp(V, 0).argmax()); o = np.argsort(V[:, ax], kind='stable').astype('i8'); out = np.empty(len(q), 'i8'); call('closest', f8(V[o]), o, n8(len(V)), C.c_int(ax), q, n8(len(q)), out); return out
