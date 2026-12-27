"""From triangles to painted layers: light and its shadow maps, the sky, the call of places.c. Used by places.py."""
import contextlib, ctypes as C, hashlib, json, os, shutil, subprocess, sys, tempfile, platform
from pathlib import Path
import cv2, numpy as np
from places_mesh import KINDS, SHELL, UPGRAIN, Chance, rgb
HERE = Path(__file__).resolve().parent
LIB = None
F3, D3 = C.c_float * 3, C.c_double * 3


class Eye(C.Structure): _fields_ = [(n, D3) for n in ('at', 'r', 'u', 'f')] + [(n, C.c_double) for n in ('k', 'cx', 'cy')] + [(n, C.c_int32) for n in ('W', 'H', 'ortho', 'pad', 'ox', 'oy', 'FW', 'FH')]
class Mat(C.Structure): _fields_ = [('kind', C.c_int32), ('pad', C.c_int32), ('col', F3), ('col2', F3)] + [(n, C.c_float) for n in ('vary', 'warm', 'a', 'b', 'c', 'd')]
class Lamp(C.Structure): _fields_ = [('at', F3), ('col', F3), ('reach', C.c_float), ('down', C.c_float), ('power', C.c_float), ('rest', C.c_float), ('cube', C.c_int32)]
class Look(C.Structure):
    _fields_ = [('nt', C.c_int64)] + [(n, C.c_void_p) for n in ('V', 'T', 'part', 'frame', 'mat', 'flag', 'tone', 'seed', 'F', 'M', 'noise')] + [(n, C.c_int32) for n in ('sunny', 'nlamp', 'nao', 'outside')] + [('sun', D3)] + [(n, C.c_void_p) for n in ('sunnear', 'sunfar', 'mapnear', 'mapfar', 'lamp', 'cubes')] + [('cube', C.c_int32), ('pad0', C.c_int32), ('aoeye', C.c_void_p), ('aomap', C.c_void_p)] + \
        [(n, F3) for n in ('light', 'shade', 'air')] + [(n, C.c_float) for n in ('airfar', 'airfrom', 'night')] + [(n, F3) for n in ('skyhi', 'skymid', 'skylo', 'key')] + [('line', C.c_float), ('lineink', F3)] + [(n, C.c_float) for n in ('linedark', 'wobble', 'lost', 'brush', 'stones', 'joints', 'hatch', 'wet', 'snow')] + [('bounce', F3), ('leaves', C.c_float), ('mirror', C.c_void_p), ('mw', C.c_int32), ('mh', C.c_int32)] + [(n, C.c_float) for n in ('seedling', 'tones', 'detail', 'phase')] + [('round', C.c_void_p), ('calm', C.c_float * 32), ('ncalm', C.c_int32), ('pad2', C.c_int32), ('home', C.c_void_p), ('still', C.c_void_p), ('stillround', C.c_void_p)]


def lib():
    """places.c, compiled once and kept beside it (or in the temporary folder) under the fingerprint of its text."""
    global LIB
    if LIB: return LIB
    src = HERE / 'places.c'; tag = hashlib.sha1(src.read_bytes()).hexdigest()[:10] + '-' + platform.machine(); end = {'darwin': '.dylib', 'win32': '.dll'}.get(sys.platform, '.so')
    own = Path(tempfile.gettempdir()) / f"places-{getattr(os, 'getuid', int)()}"; own.mkdir(mode=0o700, exist_ok=True)
    for place in [q for q in (HERE, own) if os.access(q, os.W_OK)]:
        f = place / f'places-{tag}{end}'
        if not f.exists():
            cc = next((c for c in (os.environ.get('CC'), 'cc', 'clang', 'gcc') if c and shutil.which(c)), None)
            if not cc: raise SystemExit('places.py needs a C compiler once: on a Mac run "xcode-select --install", on Linux install gcc')
            t = f.with_name(f'{f.name}.{os.getpid()}'); r = subprocess.run([cc, *(['-arch', platform.machine()] if sys.platform == 'darwin' else []), '-O3', '-ffast-math', '-shared', '-fPIC', '-o', str(t), str(src), '-lm', '-lpthread'], capture_output=True, text=True)
            if r.returncode: raise SystemExit('places.c could not be compiled:\n' + r.stderr[-1500:])
            try: os.replace(t, f)
            except OSError: continue
        LIB = C.CDLL(str(f)); return LIB


ptr = lambda a: a.ctypes.data_as(C.c_void_p)
def eye(at, r, u, f, k, cx, cy, W, H, ortho=0, ox=0, oy=0, FW=0, FH=0): return Eye(D3(*map(float, at)), D3(*map(float, r)), D3(*map(float, u)), D3(*map(float, f)), float(k), float(cx), float(cy), int(W), int(H), int(ortho), 0, int(ox), int(oy), int(FW), int(FH))
def window(e, x, y, w, h): """a piece of the picture, painted exactly as in the whole"""; return eye(e.at, e.r, e.u, e.f, e.k, e.cx - x, e.cy - y, w, h, e.ortho, e.ox + x, e.oy + y, e.FW or e.W, e.FH or e.H)
NOISE = None


def noises(n=512):
    """Four fields that repeat without a seam: soft clouds, cloudy, grain, long strokes."""
    global NOISE
    if NOISE is None:
        out = []; y, x = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing='ij'); q2 = x ** 2 + y ** 2
        for seed, q in ((1, np.exp(-q2 / (2 * 7 ** 2))), (2, 1 / (1 + q2 ** .5) ** 1.3), (3, np.exp(-q2 / (2 * 110 ** 2)) * (1 - np.exp(-q2 / (2 * 35 ** 2)))), (4, np.exp(-x ** 2 / (2 * 8 ** 2) - y ** 2 / (2 * 60 ** 2)))):
            a = np.real(np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).normal(0, 1, (n, n))) * q)).astype('f4'); a -= a.mean(); out.append(a / a.std())
        NOISE = np.ascontiguousarray(np.stack(out), 'f4')
    return NOISE


def ortho_eye(d, V, px, lo=None, hi=None):
    """The picture that the sun sees: along d, just large enough for the corners V."""
    d = np.array(d, float) / np.linalg.norm(d); a = np.array([0, 0, 1.]) if abs(d[2]) < .95 else np.array([0, 1., 0]); r = np.cross(d, a); r /= np.linalg.norm(r); u = np.cross(r, d); q = np.stack([V @ r, V @ u], 1); lo, hi = q.min(0) - .05, q.max(0) + .05; k = px / (hi - lo).max(); W, H = np.maximum(8, np.ceil((hi - lo) * k)).astype(int); at = r * lo[0] + u * hi[1] + d * ((V @ d).min() - 1)
    return eye(at, r, u, d, k, 0, 0, W, H, 1)


class Scene:
    """A built place under the light of one hour, ready to be painted by any camera."""
    def __init__(s, G, style, hour, outside, focus, reach=9., sun=None, wet=0., snow=0., fine=3072, light=None, beyond=None):
        s.beyond, s.street_ = beyond, None if outside else np.array([bool(t.get('outside')) for t in G['things']])[G['thing']]      # beyond: the hour outside the windows of a room; street_: which triangles lie there
        s.G, s.outside, s.unit = G, outside, None; H = {**style['hours'][hour], **(light or {})}; s.hour = H; s.style = style; s.nv = len(G['V']); s.hold = []; L = s.L = Look(); V, T = G['V'], G['T']; L.nt = len(T); st = {**dict(line='ink', lineink='4a3440', linedark=.62, wobble=1., lost=.35, brush=1., stones=1., joints=1., tones=3, detail=1.), **style.get('drawing', {})}
        st['joints'] = st['joints'] * (.55 if st['line'] == 'none' else 1); st['line'] = {'none': 0., 'thin': .85, 'ink': 1.5, 'bold': 2.4}.get(st['line'], st['line'])
        for n in ('V', 'T', 'part', 'frame', 'mat', 'flag', 'tone', 'seed', 'F'): G[n] = np.ascontiguousarray(G[n]); setattr(L, n, ptr(G[n]))
        M = (Mat * len(G['mats']))()
        for q, r in zip(M, G['mats']): q.kind = KINDS.index(r['kind']); q.col, q.col2 = F3(*rgb(r['col'])), F3(*rgb(r['col2'])); q.vary, q.warm, q.a, q.b, q.c, q.d = [float(r.get(k, v)) for k, v in (('vary', .03), ('warm', .01), ('a', .1), ('b', .3), ('c', 1.), ('d', 0.))]
        s.M = M; L.M = C.cast(M, C.c_void_p); L.noise = ptr(noises()); L.outside = int(outside); rd = np.empty((len(T), 9), 'f4'); lib().rounds(C.c_int64(s.nv), C.byref(L), ptr(rd)); s.hold.append(rd); L.round = ptr(rd)
        for n in ('light', 'shade', 'air'): setattr(L, n, F3(*[x * H.get(n + '_strength', 1.) * (1.16 if n == 'shade' and not outside else 1.) for x in rgb(H[n])]))
        L.airfar, L.airfrom, L.night = H.get('air_far', 220) if outside else 900, H.get('air_from', 14), H.get('lamps', 0.); L.skyhi, L.skymid, L.skylo = (F3(*rgb(H['sky'][i])) for i in (0, len(H['sky']) // 2, -1)); L.bounce = F3(*[a * b * .16 for a, b in zip(rgb(H['light']), (1., .85, .7))]) if outside else F3(.05, .04, .03)
        for n in ('line', 'linedark', 'wobble', 'lost', 'brush', 'stones', 'joints', 'detail'): setattr(L, n, float(st[n]))
        L.tones = float(st['tones']); L.lineink = F3(*rgb(st['lineink'])); L.wet, L.snow = float(wet), float(snow); s.line = float(st['line']); s.wobble = float(st['wobble'])
        casts = np.array([KINDS[M[i].kind] not in ('glow', 'skypane') for i in range(len(G['mats']))])[G['mat']] & (G['cast'] if 'cast' in G else True); leaf = np.array([KINDS[M[i].kind] == 'leaf' for i in range(len(G['mats']))])[G['mat']]; casts &= ~(leaf & ((G['flag'] & UPGRAIN) > 0)); s.casts = casts
        # ---- the sun: one fine map round the people, one for everything
        sun = np.array(sun, float) / np.linalg.norm(sun) if sun is not None and H.get('sunny', True) else None; L.sunny = int(sun is not None); s.sun = sun; focus = np.array(focus, float)
        if sun is not None:
            L.sun = D3(*sun); b = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], float); near = ortho_eye(sun, focus + b * (reach, reach, 3.2), fine); far = ortho_eye(sun, V[np.unique(T[casts])] if outside else V[np.unique(T[G['inside']])], 2048)
            for n, e in (('near', near), ('far', far)): m = s.map(e, casts); setattr(L, 'sun' + n, C.cast(C.pointer(e), C.c_void_p)); setattr(L, 'map' + n, ptr(m)); s.hold += [e]
            L.key = F3(*(np.array([-sun[0] * .55, -sun[1] * .55, .55])))
        else: L.key = F3(*H.get('key', (-.35, -.3, .6)))
        # ---- how much sky each spot sees
        dirs = [(0, 0, -1)] + [(-np.cos(a) * np.cos(h), -np.sin(a) * np.cos(h), -np.sin(h)) for h, k, o in ((.95, 5, .2), (.38, 7, .5)) for a in np.arange(k) * 2 * np.pi / k + o]; px = 900; A = (Eye * len(dirs))(); cast = casts & ~((G['flag'] & SHELL) > 0) if not outside else casts & ~leaf; box = focus + np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (0, 1)], float) * ((reach * 1.6, reach * 1.6, 5.) if outside else (reach, reach, 3.2)); maps = np.empty((len(dirs), px, px), 'f4')
        for i, d in enumerate(dirs): e = ortho_eye(d, box, px); e.W = e.H = px; A[i] = e; maps[i] = s.map(e, cast, hold=False)
        s.hold += [A, maps]; L.nao = len(dirs); L.aoeye = C.cast(A, C.c_void_p); L.aomap = ptr(maps)
        # ---- lamps
        N = 384; on = [q for q in G['lamps'] if H.get('lamps', 0) > .05 or q['always']]; P = (Lamp * max(1, len(on)))(); near = sorted(range(len(on)), key=lambda i: np.linalg.norm(np.array(on[i]['at']) - focus))[:6]; cubes = np.empty((max(1, len(near)), 6, N, N), 'f4')
        for i, q in enumerate(on):
            P[i] = Lamp(F3(*q['at']), F3(*q['col']), q['reach'], q['down'], q['power'] * (1 if q['always'] else min(1, H.get('lamps', 0) * 1.25)) * H.get('lamp_strength', .8), q['reach'], near.index(i) if i in near and q['shadow'] else -1)
            if P[i].cube >= 0:
                for ax in range(3):
                    for g, sg in enumerate((1, -1)): e = eye(q['at'], np.eye(3)[(ax + 1) % 3] * sg, np.eye(3)[(ax + 2) % 3], np.eye(3)[ax] * sg, N / 2, N / 2, N / 2, N, N); lib().depth(C.byref(e), C.byref(L), C.c_int64(s.nv), ptr((casts & (G['thing'] != q['thing'])).astype('u1')), ptr(cubes[P[i].cube, 2 * ax + g]), None)
        s.hold += [P, cubes]; s.lamps = on, P; L.nlamp = len(on); L.lamp = C.cast(P, C.c_void_p); L.cubes = ptr(cubes); L.cube = N; L.mirror = None

    def map(s, e, casts, hold=True):
        m = np.empty((e.H, e.W), 'f4'); lib().depth(C.byref(e), C.byref(s.L), C.c_int64(s.nv), ptr(np.ascontiguousarray(casts, 'u1')), ptr(m), None)
        if hold: s.hold.append(m)
        return m

    @contextlib.contextmanager
    def street(s):
        """What one sees through the windows of a room: its own light, no light from the lamps in the room, and in the evening no sun on the walls, but lit windows."""
        L, H, (on, P) = s.L, {**s.hour, **(s.beyond or {})}, s.lamps; plain = ('sunny', 'night', 'airfar', 'airfrom'); keep = {n: F3(*getattr(L, n)) for n in ('light', 'shade', 'air')}, {n: getattr(L, n) for n in plain}, [P[i].power for i in range(len(on))]
        for n in keep[0]: setattr(L, n, F3(*[x * H.get(n + '_strength', 1.) for x in rgb(H[n])]))
        L.night, L.airfar, L.airfrom = H.get('lamps', 0.), H.get('air_far', 220), H.get('air_from', 14)
        if H.get('lamps', 0) > .9 or not H.get('sunny', True): L.sunny = 0
        for i, q in enumerate(on): P[i].power = P[i].power if s.G['things'][q['thing']].get('outside') else 0.
        try: yield
        finally:
            for n, v in {**keep[0], **keep[1]}.items(): setattr(L, n, v)
            for i, v in enumerate(keep[2]): P[i].power = v

    def paint(s, e, use, *a, mine=None, **k):
        """One layer (_paint). What lies outside the windows of a room has the light of the street."""
        what = use if mine is None else mine
        with s.street() if s.street_ is not None and what.any() and s.street_[what].all() else contextlib.nullcontext(): return s._paint(e, use, *a, mine=mine, **k)

    def _paint(s, e, use, ss=2, threads=None, dist=False, calm=(), mine=None):
        """One layer: red, green, blue, cover. calm: (x, y, width, height) of quiet spots behind heads. mine: only these triangles, cut out by what stands before them."""
        s.L.ncalm = min(8, len(calm)); s.L.calm = (C.c_float * 32)(*[float(x) for q in calm[:8] for x in q])
        out = np.empty((e.H, e.W, 4), 'u1'); d = np.empty((e.H, e.W), 'f4') if dist else None; k = s.unit or (e.FW or e.W) / 1920; s.L.hatch = k; s.L.line = s.line * k; s.L.wobble = s.wobble * max(k, .5); lib().paint(C.byref(e), C.byref(s.L), C.c_int64(s.nv), ptr(np.ascontiguousarray(use, 'u1')), None if mine is None else ptr(np.ascontiguousarray(mine, 'u1')), C.c_int(ss), C.c_int(threads or int(os.environ.get('PLACES_THREADS', min(4, os.cpu_count() or 1)))), ptr(out), ptr(d) if dist else None); return (out, d) if dist else out

    def bent(s, V, F, folds=False):
        """The same place with some corners elsewhere: one phase of what lives. folds: cloth needs new directions for its light. Shadows stay as they are."""
        V, F = np.ascontiguousarray(V), np.ascontiguousarray(F); s.kept = V, F; s.L.V, s.L.F, s.L.home = ptr(V), ptr(F), ptr(s.G['F']); s.L.still, s.L.stillround = ptr(s.G['V']), ptr(s.hold[0])
        if folds: rd = np.empty((s.L.nt, 9), 'f4'); lib().rounds(C.c_int64(s.nv), C.byref(s.L), ptr(rd)); s.folds = rd; s.L.round = ptr(rd)
        else: s.L.round = ptr(s.hold[0])

    def who(s, e, use):
        near, tid = np.empty((e.H, e.W), 'f4'), np.empty((e.H, e.W), 'i4'); lib().depth(C.byref(e), C.byref(s.L), C.c_int64(s.nv), ptr(np.ascontiguousarray(use, 'u1')), ptr(near), ptr(tid)); return np.where(tid >= 0, 1 / np.maximum(near, 1e-9), 1e9), tid

    def reflect(s, e, use, sky):
        """What wet ground shows: the place upside down, seen by the same camera, small."""
        k = .5
        # a camera under the ground: its picture upside down is the picture in the water
        f = eye((e.at[0], e.at[1], -e.at[2]), e.r, e.u, e.f, e.k * k, e.cx * k, e.H * k - e.cy * k, round(e.W * k), round(e.H * k)); s.L.mirror = None; im = s.paint(f, use, 1)[::-1]; bg = cv2.resize(sky[:, :, :3], (f.W, f.H), interpolation=cv2.INTER_AREA)
        hz = e.cy * k; y = (2 * hz - np.arange(f.H)).round().astype(int); m = bg[np.clip(y, 0, f.H - 1)]; a = im[:, :, 3:].astype('f4') / 255; b = e.W / 1920; r = np.ascontiguousarray(cv2.blur((im[:, :, :3] * a + m * (1 - a)).astype('u1'), (max(3, round(7 * b)) | 1, max(3, round(26 * b)) | 1))); s.hold.append(r); s.L.mirror, s.L.mw, s.L.mh = ptr(r), f.W, f.H; return r


def over(a, b):
    """b over a, both 0 .. 255"""
    k = b[:, :, 3:].astype('u2'); return ((a[:, :, :3].astype('u2') * (255 - k) + b[:, :, :3].astype('u2') * k + 127) // 255).astype('u1')


# ---------------------------------------------------------------- the sky: flat bands with slow edges, flat clouds. It belongs to the compass, so another camera sees another piece of the same sky
def sky(e, hour, name='sky', weather=''):
    import skia
    W, H, cy, k = e.W, e.H, e.cy, e.k; yaw = np.degrees(np.arctan2(e.f[0], e.f[1])); R = Chance(name); sf = skia.Surface(W, H); c = sf.getCanvas(); P = lambda col, a=1.: skia.Paint(AntiAlias=True, Color4f=skia.Color4f(*[float(x) for x in rgb(col)], float(a))); X = lambda az: e.cx + k * np.tan(np.radians(np.clip((az - yaw + 180) % 360 - 180, -80, 80))); up = lambda el: cy - k * np.tan(np.radians(el)); seen = lambda az: abs((az - yaw + 180) % 360 - 180) < 75
    bands = hour['sky']; n = len(bands); edges = hour.get('bands') or [4 + 40 * (i / (n - 1)) ** 1.4 for i in range(n)][: n - 1]; c.clear(skia.Color4f(*rgb(bands[0]), 1.))
    for i in range(1, n):                                            # bands[0] is the highest
        el = edges[::-1][i - 1]; q = skia.Path(); q.moveTo(-9, H + 9); r = Chance(f'{name}{i}'); az = np.arange(-180, 541, 22.5); ofs = [r.near(0, .16) for _ in range(16)]; pts = [(X(a), up(el * (1 + ofs[j % 16]))) for j, a in enumerate(az[:-16]) if seen(a)]
        pts = sorted(pts); q.lineTo(-9, pts[0][1]); [q.lineTo(float(a), float(b)) for a, b in pts]; q.lineTo(W + 9, pts[-1][1]); q.lineTo(W + 9, H + 9); q.close(); c.drawPath(q, P(bands[i]))
        for _ in range(14):                                          # dry strokes along the edge
            a = r(0, 360); w = r(2, 9); d = r(-.12, .16); th = r(.05, .22)
            if seen(a): c.drawOval(skia.Rect.MakeLTRB(float(X(a - w)), float(up(el * (1 + d) + th)), float(X(a + w)), float(up(el * (1 + d) - th))), P(bands[i] if d > 0 else bands[i - 1], .8))
    if hour.get('stars'):
        for _ in range(420): a, el = R(0, 360), R(9, 60); s = k * R(.0004, .0012); seen(a) and c.drawCircle(float(X(a)), float(up(el)), float(s), P('fff4dc', R(.35, .95)))
    if hour.get('moon'):
        a, el = hour['moon']; seen(a) and c.drawCircle(float(X(a)), float(up(el)), float(k * .018), P('f6ecd0'))
    cl = hour.get('clouds')
    if cl:
        for i in range(hour.get('many', 11)):
            r = Chance(f'{name} cloud {i}'); a = (i + r(.1, .9)) * 360 / hour.get('many', 11); el = r(5, 24); w = r(7, 17); 
            if not seen(a): continue
            x0, y0, s = X(a), up(el), k * np.tan(np.radians(w)) / 2
            if hour.get('flat'):                                     # thin lying clouds of the evening
                for j in range(3): q = skia.Path(); x, y, ww, hh = x0 + r.near(0, s * .8), y0 + r.near(0, s * .22), s * r(.4, 1.1), s * r(.03, .07); q.moveTo(x - ww, y); q.lineTo(x - ww * .3, y - hh * r(.6, 1)); q.lineTo(x + ww * .1, y - hh * 1.2); q.lineTo(x + ww * .45, y - hh * r(.4, .8)); q.lineTo(x + ww, y); q.lineTo(x + ww * .3, y + hh * .35); q.lineTo(x - ww * .4, y + hh * .3); q.close(); c.drawPath(q, P(cl[-1], .9))
                continue
            for layer, (dx, dy, f) in enumerate(((0, 0, 1.), (-.05, -.05, .94), (-.10, -.12, .74))):
                q = skia.Path(); g = Chance(f'{name} cloud {i}'); 
                q.addPath(skia.Path().addOval(skia.Rect.MakeLTRB(float(x0 + dx * s - s * f), float(y0 + dy * s - s * .17 * f), float(x0 + dx * s + s * f), float(y0 + dy * s + s * .17 * f))))
                for j in range(1, 7): cx, rr = x0 + s * (j / 3.5 - 1) * .72 + dx * s, s * g(.18, .36) * (1.2 - .7 * abs(j / 3.5 - 1)); q.addPath(skia.Path().addCircle(float(cx), float(y0 - rr * .5 + dy * s), float(rr * f)))
                c.save(); c.clipRect(skia.Rect.MakeLTRB(-9, -9, W + 9, float(y0 + s * (.03 - .05 * layer)))); q = skia.Simplify(q) if hasattr(skia, 'Simplify') else q; c.drawPath(q, P(cl[layer], .95)); c.restore()
    a = np.asarray(sf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)); return np.ascontiguousarray(a)
