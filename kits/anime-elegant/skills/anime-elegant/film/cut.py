#!/usr/bin/env python3
"""cut.py: the shooting table. A shot is a function that puts layers on it; this program photographs them, 24 pictures a second, drawings held on threes. The shots stand in FILM/scene1.py, scene2.py ..., in the order of the film.

    @cut('105', 1.9, [('A3', .1)], 'She points the fan at us')          name, seconds, lines and the second at which they begin, what one sees
    def _(C):
        C.ground(place('salon', 'window', blur=4))
        C.figure('lady', '34', at=(960, 420), scale=2.6, mouth=C.lips('A3'), brow=(-18, 6))
        C.camera((0, 1.2), (5, 1.0), ease='out')

  cut.py list                     shots, times, lines
  cut.py look 105 [106 ...]       a sheet of ten pictures, in seconds              -> FILM/out/look/105.jpg
  cut.py still 105:20 ...         single pictures at full size                     -> FILM/out/still/
  cut.py draft 105 | all          small and on threes, for the animatic            -> FILM/out/draft/
  cut.py proof 105 | all          1280 x 720, and the gate looks on (gate.py)      -> FILM/out/proof/
  cut.py make 105 | all           the real thing, 1920 x 1080. A shot in a pose that no person can take is not filmed
                                  Several shots are filmed side by side, each in a program of its own: at_once=3
  cut.py stale proof [-v]         shots whose drawings, grounds or lines have changed since they were filmed
  cut.py same 105 ...             only a program has changed, not the picture? compares, and signs the old draft"""
import sys, os, re, ast, bisect, json, math, time, hashlib, importlib, inspect, random, subprocess, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = where.film()
import cv2, numpy as np
from parts import *
import speech, pen

W, H, FPS = 1920, 1080, 24
SMALL = 1.0                                                        # grounds and effects are computed this much smaller in a draft
OUT = FILM + '/out'; VOICE = FILM + '/sounds/voice'; LINES = dict(speech.lines()); STYLE = json.load(open(FILM + '/style.json', encoding='utf-8')); FFMPEG = os.environ.get('FFMPEG', 'ffmpeg')


def guess():
    """Lines of script.md that nobody has recorded yet get a likely length (three words a second, a stop at every mark), so that a film can be cut before it has voices."""
    p = FILM + '/script.md'; T = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    for id, text in re.findall(r'^\|\s*([A-Z]\d+)\s*\|\s*(.+?)\s*\|', T, re.M):
        if id in LINES: continue
        t, W_ = .06, []
        for w in text.split(): d = .13 + .046 * len(re.sub(r'\W', '', w)); W_.append([w, round(t, 3), round(t + d, 3)]); t += d + .02 + (.45 if w.endswith('...') else .30 if w[-1] in '.!?' else .14 if w[-1] in ',;:' else 0)
        LINES[id] = dict(who=id[0], text=text, seconds=round(t + .1, 2), words=W_, guess=True)


def guessed(id):
    """Mouths for a guessed line: every word opens and shuts."""
    o = [(0, 1, 'shut', 0)]
    for i, (w, a, b) in enumerate(LINES[id]['words']):
        p, q = round(a * FPS), round(b * FPS); o += [(t, 3, ('open', 'half', 'round', 'half')[(k + i) % 4], 1) for k, t in enumerate(range(p, max(p + 1, q - 1), 3))] + [(q, 3, 'shut', 0)]
    return o


def sounds():
    """Lines whose sounds have been read (speech.py align). All others move their mouths by guess."""
    try: return set(speech.phones())
    except (OSError, ValueError): return set()


guess(); SOUNDS = sounds()
CUTS, ORDER = {}, []
USES, SIGNS = set(), {}                                            # what the shot on the table is drawn with: 'lady.py', 'salon.py', 'graphic.py:burst'


def cut(id, secs, lines=(), words='', **k):
    def put(f): CUTS[id] = dict(id=id, n=round(secs * FPS), lines=list(lines), words=words, f=f, **k); ORDER.append(id); return f
    return put


# ---- values that change over time -----------------------------------------------------------------------------------------------------------
EASE = dict(lin=lambda u: u, io=lambda u: u * u * (3 - 2 * u), out=lambda u: 1 - (1 - u) ** 3, **{'in': lambda u: u ** 3}, snap=lambda u: 1 - (1 - u) ** 6, back=lambda u: 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2)


def _glide(x, y, u): return tuple(_glide(p, q, u) for p, q in zip(x, y)) if isinstance(x, (tuple, list)) else x + (y - x) * u


def keys(*K, ease='io'):
    """keys((0, 1.0), (12, .3), (30, 1.0)): numbers and tuples glide, words jump."""
    def v(t):
        if t <= K[0][0]: return K[0][1]
        for (a, x, *_), (b, y, *e) in zip(K, K[1:]):
            if t < b:
                if isinstance(x, (str, bool)) or x is None or isinstance(y, (str, bool)) or y is None: return x
                return _glide(x, y, EASE[e[0] if e else ease]((t - a) / (b - a)))
        return K[-1][1]
    return v


def loud(id, step=3):
    """Loudness of a spoken line in windows of three pictures, 0 to 1."""
    with wave.open(f'{VOICE}/{id}.wav') as f: r, c, w = f.getframerate(), f.getnchannels(), f.getsampwidth(); a = np.frombuffer(f.readframes(f.getnframes()), {2: np.int16, 4: np.int32}[w]).reshape(-1, c).mean(1) / float(2 ** (8 * w - 1))
    k = int(r * step / FPS); a = a[:len(a) // k * k].reshape(-1, k); e = np.sqrt((a ** 2).mean(1)); return e / (np.percentile(e, 95) + 1e-9)


def sec(id): return LINES[id]['seconds']                            # how long a line is


def said(id, word, n=1, end=False):
    """Second of a line in which a word begins (or ends): lengths of cuts that follow the voice by themselves."""
    c = lambda x: ''.join(k for k in x.lower() if k.isalnum()); return [b if end else a for x, a, b in LINES[id]['words'] if c(x) == c(word)][n - 1]


class Table:
    """What a cut function gets."""
    def __init__(self, d): self.d, self.n, self.id = d, d['n'], d['id']; self.layers, self.cam, self.shakes, self.light = [], [(0, 1, W / 2, H / 2, 0)], [], {}; self.cam_ease = 'io'; self.after = []; self.marks = set(); self.waits = []; self.seed = sum(map(ord, self.id))

    def at(self, id):                                                                                                 # picture in which a line begins, also when it began in an earlier cut
        S, _ = starts(); return next(S[c['id']] + int(round(s * FPS)) for c in CUTS.values() for l, s in c['lines'] if l == id) - S[self.id]

    def word(self, id, w, n=1):                                                                                       # picture in which a word is said (for the n-th time): C.word('A4', 'NEVER')
        c = lambda x: ''.join(k for k in x.lower() if k.isalnum()); return self.at(id) + int([a for x, a, b in LINES[id]['words'] if c(x) == c(w)][n - 1] * FPS)

    # -- acting
    def lips(self, *ids, loudest='open', shut='shut', calm='half', few=False):
        """Mouths from the sheet of the line (speech.py): sounds, not loudness. Three drawings on threes, lips together on m, b, p and in pauses.
        loudest: the largest mouth this speaker makes here; shut: the mouth in rest (a smile, bored); calm: another drawing for the half open mouth; few: small figures get shut, half, open only."""
        S = []; USES.add('speech.py')
        for id in ids:
            a = self.at(id)
            for t, l, k, _ in (guessed(id) if LINES[id].get('guess') or id not in SOUNDS else speech.sheet(id)): S.append((a + t, k))
        S.sort(); top = speech.RANK.get(loudest, 3); out = []
        for a, k in S:
            if k == 'shut': k = _v(shut, a)
            elif loudest == 'laugh' and speech.RANK[k] >= 2.6: k = 'laugh'
            elif speech.RANK[k] > top: k = ('pout' if top < 2.6 else 'round') if k == 'round' else loudest
            elif k == 'half' and calm not in ('half', 'small', 'shut'): k = calm
            if few: k = dict(pout='half', small='half', round='open', wide='open').get(k, k)
            if not out or out[-1][1] != k: out.append((a, k))
        self.marks |= {a for a, _ in out if 0 <= a < self.n}; T = [a for a, _ in out]
        def v(t): i = bisect.bisect_right(T, t) - 1; return out[i][1] if i >= 0 else _v(shut, t)
        v.exact = True; v.lines = [(id, self.at(id)) for id in ids]; return v

    def blinks(self, *at, every=68, first=None, wide=1.0):
        """Eyelids: half two pictures, shut three, half two. Without numbers: every three seconds, a little uneven."""
        r = random.Random(self.seed); A = list(at)
        if not A:
            t = first if first is not None else r.randint(20, 50)
            while t < self.n - 8: A.append(t); t += int(every * r.uniform(.7, 1.35))
        def v(t):
            for a in A:
                if a <= t < a + 7: return .45 if t - a < 2 or t - a >= 5 else 0.0
            return 1.0
        return v

    # -- layers
    def ground(self, src, hold=1, depth=.55, at=(0, 0), size=1.0, blur=0, start=0, end=None):
        """src: picture (float BGR), or function of t. depth: how much of the camera it follows (1 like the figures, less = far away)."""
        self.layers.append(dict(kind='ground', src=src, hold=hold, depth=depth, at=at, size=size, blur=blur, start=start, end=end if end is not None else self.n)); hasattr(src, 'bind') and src.bind(self, self.layers[-1])      # a world that begins later learns when

    def figure(self, who, view='34', at=(960, 400), scale=2.5, flip=False, light=None, depth=1.0, hold=3, start=0, end=None, blink='auto', rim=None, blur=0, alpha=1.0, move=(0, 0), act=None, **state):
        """who: name of a cast file or a function draw(c, light, **state). Every state value may be a number, a word, or a function of t (keys, lips)."""
        if blink == 'auto': blink = self.blinks()
        elif isinstance(blink, (list, tuple)): blink = self.blinks(*blink) if blink else None
        L = getattr(state.get('mouth'), 'lines', None); own = any(callable(state.get(k)) for k in ('tilt', 'dy', 'lean', 'nod'))
        if act is None: act = 0 if own or self.id in STYLE.get('plain', ()) else STYLE.get('acting', {}).get(self.id[0], 0)
        if act and L and isinstance(who, str) and all(i in SOUNDS and not LINES[i].get('guess') for i, _ in L): state = self.accents(who, view, L, state, act)
        self.layers.append(dict(kind='figure', who=who, view=view, at=at, scale=scale, flip=flip, light=light, depth=depth, hold=hold, start=start, end=end if end is not None else self.n, blink=blink, rim=rim, blur=blur, alpha=alpha, move=move, state=state))

    def accents(self, who, view, lines, state, act):
        """Overacting (acting.py): on the stressed words the head, the shoulders, the brows and the eyes strike a pose, each person in their own way. Nothing moves in between."""
        import acting
        USES.add('acting.py'); par = inspect.signature(_drawer(who, view)).parameters; f = acting.act(who, lines, self.n, act); state = dict(state)
        for k in ('tilt', 'dx', 'dy', 'lean'):
            if k in par: b = state.get(k, par[k].default); b = -3 if b is None else b; state[k] = (lambda k, b: lambda t: _v(b, t) + f(t)[k])(k, b)
        if 'brow' in state or 'brow' in acting.temper(who):
            b = state.get('brow', (0, 0)); state['brow'] = (lambda b: lambda t: tuple(x + y for x, y in zip(_v(b, t), (f(t)['up'] * -13, f(t)['up'] * -9))))(b)
        if 'open' in state: o = state['open']; state['open'] = (lambda o: lambda t: _v(o, t) * (1 + .13 * f(t)['up']) if _v(o, t) > .3 else _v(o, t))(o)
        return state

    def over(self, src, hold=2, depth=0.0, start=0, end=None, mode='over', alpha=1.0, at=(0, 0)):
        """On top: function of t or picture, premultiplied BGRA float (or BGR for mode 'screen' / 'mul' / 'whole')."""
        self.layers.append(dict(kind='over', src=src, hold=hold, depth=depth, start=start, end=end if end is not None else self.n, mode=mode, alpha=alpha, at=at, size=1.0, blur=0)); hasattr(src, 'bind') and src.bind(self, self.layers[-1])      # a name card looks at the table before it chooses its place

    def wait(self, at, n, room=False):
        """The stage waits: everything that lies on the table so far stays as it is in picture `at`, for n pictures, and then goes on as written. Lips, lids, the camera and what is laid down after this call keep their own time.
        For a narrator who needs longer than the gesture (limited animation: he talks, the drawing stands). The cut has to be n pictures longer than its table."""
        w = lambda t: t if t < at else at if t < at + n else t - n
        def late(v, s=0, s2=0):
            if not callable(v) or getattr(v, 'lines', None): return v
            f = lambda t: v(w(t + s2) - s)
            if getattr(v, 'exact', False): f.exact = True
            return f
        for L in self.layers:
            if L['kind'] == 'ground' and not room: continue
            s = L['start']; L['start'] = s2 = s + n if s > at else s; L['end'] = L['end'] + n if at < L['end'] < self.n else L['end']
            if callable(L.get('src')): L['src'] = late(L['src'], s, s2)
            for k in ('light', 'alpha', 'move', 'blur', 'at'):
                if k in L: L[k] = late(L[k])
            if 'state' in L: L['state'] = {k: late(v) for k, v in L['state'].items()}
        self.shakes = [(a + n, b + n, z) if a >= at else (a, b, z) for a, b, z in self.shakes]; self.waits.append((at, n))

    def again(self, a, b, at):
        """Pictures a to b of what lies on the table are shown once more, from picture `at` on: a cap whose bows nod again."""
        w = lambda t: a + t - at if at <= t < at + b - a else t
        for L in self.layers:
            if 'state' in L: L['state'] = {k: v if not callable(v) or getattr(v, 'lines', None) else (lambda v: (lambda f: (setattr(f, 'exact', getattr(v, 'exact', False)), f)[1])(lambda t: v(w(t))))(v) for k, v in L['state'].items()}

    def later(self, t):
        """Picture of the table -> picture of the film, after all waits."""
        for at, n in self.waits: t = t + n if t > at else t
        return t

    # -- camera and light
    def camera(self, *K, ease='io'):
        """(picture, zoom, x, y, turn): x, y = point of the layout in the middle of the frame."""
        self.cam = [(k + (1, W / 2, H / 2, 0)[len(k) - 1:]) if len(k) < 5 else k for k in K]; self.cam_ease = ease

    def shake(self, a, b, size=8): self.shakes.append((a, b, size))

    def photo(self, **k): self.light.update(k)                                                                       # para, glow, curve, tint, grain, soften, dark (vignette), bars

    def frame(self, f): self.after.append(f)                                                                          # f(picture uint8, t) -> picture, the very last word


def _v(x, t): return x(t) if callable(x) else x


SNAP = {}


def _text(path):
    """A source file as it was when this program started. A piece of film is signed with what drew it, not with what lies on the disk when it is finished."""
    if path not in SNAP: SNAP[path] = open(path, encoding='utf-8').read()
    return SNAP[path]


def sign(use):
    """Short fingerprint of a drawing program and everything of ours it imports; for 'file.py:name' only of that function and what it calls."""
    if use in SIGNS: return SIGNS[use]
    file, _, name = use.partition(':'); path = where.source(os.path.basename(file)[:-3])
    if not path: SIGNS[use] = 'none'; return 'none'
    src = _text(path); bits = []
    if name:
        top = {}
        for n in ast.parse(src).body:
            for x in ([n.name] if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else [t.id for a in getattr(n, 'targets', ()) for t in ast.walk(a) if isinstance(t, ast.Name)]): top[x] = n
        todo, seen = [name], set()
        while todo:
            x = todo.pop()
            if x in seen or x not in top: continue
            seen.add(x); bits.append(ast.get_source_segment(src, top[x])); todo += [n.id for n in ast.walk(top[x]) if isinstance(n, ast.Name)]
        bits.sort()
    else:
        todo, seen = [path], set()
        while todo:
            f = todo.pop()
            if f in seen: continue
            seen.add(f); t = _text(f); bits.append(t); todo += [g for m in re.findall(r'^\s*(?:from|import)\s+(\w+)', t, re.M) if m != 'cut' and (g := where.source(m))]
    SIGNS[use] = hashlib.md5('\n'.join(bits).encode()).hexdigest()[:10]; return SIGNS[use]


def code(id):
    return hashlib.md5((inspect.getsource(CUTS[id]['f']) + str(starts()[0][id])).encode()).hexdigest()[:10]


def staged(id):
    """Fingerprint of the functions of stage.py that a cut calls (shards, thrust, hand ...), with everything these call in turn."""
    f = CUTS[id]['f']; src = _text(where.source('stage')); top = {n.name: n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}; todo = re.findall(r'\b([A-Za-z_]\w*)\(', inspect.getsource(f)); seen = {}
    while todo:
        x = todo.pop()
        if x in top and x not in seen and x not in ('G', '_place', 'label', 'flat', 'fade'): seen[x] = ast.get_source_segment(src, top[x]); todo += [n.id for n in ast.walk(top[x]) if isinstance(n, ast.Name)]
    return hashlib.md5('\n'.join(seen[k] for k in sorted(seen)).encode()).hexdigest()[:10]


def stale(kind='draft'):
    """Cuts that have to be made again, with the reason."""
    r = {}
    for i in ORDER:
        f = f'{OUT}/{kind}/{i}'
        if not os.path.exists(f + '.mp4') or not os.path.exists(f + '.json'): r[i] = 'not made'; continue
        d = json.load(open(f + '.json'))
        if 'uses' not in d: r[i] = 'unknown'; continue
        w = [u for u, x in d['uses'].items() if sign(u) != x] + (['cut'] if d.get('code') != code(i) else []) + (['stage'] if 'staged' in d and d['staged'] != staged(i) else [])
        if w: r[i] = ' '.join(w)
    return r


def _drawer(who, view):
    if callable(who): return who
    USES.add(who + {'34': '', 'front': '_front', 'side': '_side', 'back': '_side'}.get(view, '_' + view) + '.py')
    try: m = importlib.import_module(who + {'34': '', 'front': '_front', 'side': '_side', 'back': '_side'}.get(view, '_' + view)); return m.back if view == 'back' else m.draw
    except (ModuleNotFoundError, AttributeError) as e: MISSING.add(f'{who} {view}'); return standin(who, view)


MISSING = set()


def standin(who, view='34'):
    """Somebody who is not drawn yet: head, shoulders, name."""
    def draw(c, light='room', mouth='shut', open=1.0, **k):
        p = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(STYLE.get('stand_in', {}).get(who, '#777777')))); body = skia.Path(); body.moveTo(-150, 420); body.cubicTo(-150, 220, -60, 205, -38, 180); body.lineTo(-34, 100); body.lineTo(40, 100); body.lineTo(44, 180); body.cubicTo(70, 205, 160, 220, 170, 420); body.close(); c.drawPath(body, p)
        s = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(236, 212, 190)); c.drawOval(skia.Rect.MakeLTRB(-82, -98, 88, 138), s); d = skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(60, 40, 40)); x = {'front': 0, '34': -22, 'side': -52}.get(view, 0); h = 9 * max(.12, open)
        for u in ((-38, 34) if view != 'side' else (-14,)): c.drawOval(skia.Rect.MakeLTRB(x + u - 13, 26 - h, x + u + 13, 26 + h), d)
        m = dict(shut=1.5, small=4, half=6, open=12, wide=18, laugh=14).get(mouth, 3); c.drawOval(skia.Rect.MakeLTRB(x - 20, 94 - m, x + 20, 94 + m), d); c.drawString(who, -40, 330, skia.Font(skia.Typeface('Helvetica'), 34), skia.Paint(AntiAlias=True, Color=skia.ColorWHITE))
    return draw


def paint_figure(c, f, light, st):
    """Draws, and leaves out what this figure cannot do yet instead of stopping the film."""
    st = dict(st)
    while True:
        n = c.save()
        try: f(c, light, **st); c.restoreToCount(n); return
        except TypeError as e:
            c.restoreToCount(n); bad = str(e).split("argument '")[-1].rstrip("'") if 'unexpected keyword' in str(e) else None
            if bad not in st: raise
            MISSING.add(f'{getattr(f, "__module__", "?")} cannot {bad}'); st.pop(bad); c.clear(0)


GRAIN = {}
SAMPLE = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
MODES = dict(over=skia.BlendMode.kSrcOver, whole=skia.BlendMode.kSrcOver, screen=skia.BlendMode.kScreen, mul=skia.BlendMode.kMultiply, add=skia.BlendMode.kPlus)


def u8(a): return a if a.dtype == np.uint8 else (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)


def plate(a):
    """A picture as something the camera can lay down: premultiplied BGRA."""
    a = u8(a); a = cv2.cvtColor(a, cv2.COLOR_BGR2BGRA) if a.shape[2] == 3 else a; return skia.Image.fromarray(np.ascontiguousarray(a), skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType)


class Camera:
    """Photographs one table. Layers are laid down by Skia in eight bits, light and film are added with cv2: about a tenth of a second a picture."""
    def __init__(self, T, scale=1.0): self.T, self.s = T, scale; self.w, self.h = int(W * scale), int(H * scale); self.store, self.ordered, self.bytes = {}, [], 0; self.zmax = max(k[1] for k in T.cam); self.last = None; self.drawn = set(); self.edged = None; self.surf = skia.Surface.MakeRaster(skia.ImageInfo.Make(self.w, self.h, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType)); self.buf = np.empty((self.h, self.w, 4), np.uint8); self._field(); self._lut()

    def _field(self):
        k = 4; w, h = self.w // k, self.h // k; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * k / self.s; M = np.ones((h, w, 3), np.float32); S = np.zeros_like(M)
        for x0, y0, x1, y1, colour, a, mode in self.T.light.get('para', ()):
            t = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1); t = (t * t * (3 - 2 * t))[..., None] * a; cb = np.array(rgb(colour)[::-1], np.float32) / 255
            if mode == 'mul': M *= 1 - t + cb * t
            else: S = 1 - (1 - S) * (1 - cb * t)
        v = self.T.light.get('dark', .10)
        if v: r = np.hypot((xx - W / 2) / (W * .62), (yy - H / 2) / (H * .70)); M *= (1 - v * np.clip(r - .55, 0, 1) ** 1.6 * 2.0)[..., None]
        big = lambda a: cv2.resize(a, (self.w, self.h), interpolation=cv2.INTER_LINEAR); self.M = None if M.min() > .996 else u8(big(M)); self.S = None if S.max() < .004 else 255 - u8(big(S))

    def _lut(self):
        x = np.arange(256, dtype=np.float32) / 255; k = self.T.light.get('curve', .06); y = x * (1 - k) + x * x * (3 - 2 * x) * k; L = np.stack([y] * 3, 1)
        if self.T.light.get('tint'): L = L * (.88 + .168 * np.array(rgb(self.T.light['tint'])[::-1], np.float32) / 255)
        self.lut = u8(L).reshape(1, 256, 3)

    def keep(self, key, make):
        if key not in self.store:
            v = make(); n = v[0].width() * v[0].height() * 4
            while self.ordered and self.bytes + n > 240e6: old = self.ordered.pop(0); o = self.store.pop(old); self.bytes -= o[0].width() * o[0].height() * 4
            self.store[key] = v; self.ordered.append(key); self.bytes += n; self.drawn.add(key)
        return self.store[key]

    def cam(self, t):
        K = self.T.cam; z, x, y, r = keys(*[(k[0], k[1:]) for k in K], ease=self.T.cam_ease)(t) if len(K) > 1 else K[0][1:]
        for a, b, size in self.T.shakes:
            if a <= t < b: q = random.Random(self.T.seed + t // 2 * 7); d = 1 - (t - a) / (b - a); x += q.uniform(-1, 1) * size * d; y += q.uniform(-1, 1) * size * d
        return z, x, y, r

    def matrix(self, z, x, y, r, depth, src=1.0, at=(0, 0), size=1.0):
        """From a layer drawn src times as large to the frame."""
        z = 1 + (z - 1) * depth; x, y = W / 2 + (x - W / 2) * depth, H / 2 + (y - H / 2) * depth; a = math.radians(r); k = z * size / src * self.s; c, s = math.cos(a) * k, math.sin(a) * k
        X, Y = (x - at[0]) / size * src, (y - at[1]) / size * src; return skia.Matrix.MakeAll(c, -s, W / 2 * self.s - c * X + s * Y, s, c, H / 2 * self.s - s * X - c * Y, 0, 0, 1)

    def grown(self, L, t):
        """(scale at which a figure is drawn, how much of it it has in picture t). A number: drawn like that. A function of the picture (she comes nearer with every word): drawn at its largest and laid down smaller, so it grows with every picture and not with every drawing."""
        if not callable(L['scale']): return L['scale'], 1.0
        if 'largest' not in L: L['largest'] = max(float(L['scale'](u)) for u in range(L['start'], max(L['start'] + 1, min(L['end'], self.T.n))))
        return L['largest'], float(L['scale'](t)) / L['largest']

    def region(self, L):
        """The part of the table this figure is seen in during the whole cut; it is drawn exactly that far. (When the camera drops or turns, one would otherwise see where the drawing ends.)"""
        if 'region' not in L:
            X, Y, d = [], [], L['depth']
            for t in range(L['start'], max(L['start'] + 1, min(L['end'], self.T.n))):
                z, x, y, r = self.cam(t); z = 1 + (z - 1) * d; x, y = W / 2 + (x - W / 2) * d, H / 2 + (y - H / 2) * d; a = math.radians(r); mx, my = _v(L.get('move', (0, 0)), t); n = len(X)
                for u in (-W / 2, W / 2):
                    for v in (-H / 2, H / 2): X.append(x + (math.cos(a) * u + math.sin(a) * v) / z - mx); Y.append(y + (math.cos(a) * v - math.sin(a) * u) / z - my)
                if callable(L['scale']): k = self.grown(L, t)[1]; X[n:] = [L['at'][0] + (q - L['at'][0]) / k for q in X[n:]]; Y[n:] = [L['at'][1] + (q - L['at'][1]) / k for q in Y[n:]]
            L['region'] = (int(max(min(X) - 16, -W * .7)), int(max(min(Y) - 16, -H * .7)), int(min(max(X) + 16, W * 1.7)), int(min(max(Y) + 16, H * 1.7)))
        return L['region']

    def figure(self, L, t):
        f = L['hold']; q = L['start'] + (t - L['start']) // f * f; st = {k: _v(v, t if getattr(v, 'exact', False) else q) for k, v in L['state'].items()}; b = _v(L['blink'], t // 2 * 2) if L['blink'] else 1.0          # mouths keep their own time
        if b < 1: st['open'] = st.get('open', .8) * b
        st = {k: (round(v, 3) if isinstance(v, float) else tuple(round(float(x), 2) for x in v) if isinstance(v, (tuple, list)) and v and isinstance(v[0], (int, float)) else v) for k, v in st.items()}
        light = _v(L['light'], q) or 'room'; light = getattr(self.T, 'figure_light', light) if light == 'room' else light; src = min(1.7, max(1.0, 1 + (self.zmax - 1) * L['depth'])) * self.s; bl = round(float(_v(L['blur'], q)), 1); key = (id(L), str(light) + str(bl), tuple(sorted((k, str(v)) for k, v in st.items())))
        def make():
            x0, y0, x1, y1 = self.region(L); w, h = max(4, math.ceil((x1 - x0) * src)), max(4, math.ceil((y1 - y0) * src)); s = surface(w, h); c = s.getCanvas(); c.clear(0); c.scale(src, src); c.translate(L['at'][0] - x0, L['at'][1] - y0); big = self.grown(L, t)[0]; c.scale(-big if L['flip'] else big, big); pen.BASE, pen.PAPER = src, True
            try: paint_figure(c, _drawer(L['who'], L['view']), light, st)
            finally: pen.PAPER = False
            a = s.makeImageSnapshot().toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType)
            rim = L['rim'] if L['rim'] is not None else self.T.light.get('rim', (-5, 1, '#bcd4e4', .45) if LOOK < 2 else None)          # a bright line all round a figure reads as computer light: only the side the light comes from, and only against the sky or the windows
            air = getattr(self.T, 'air', {}); rims = [rim] if L['rim'] is not None or not air or self.T.light.get('rim') else [r for r in (air.get('rim'), air.get('rim2')) if r]
            for rim in rims if rim else ():
                dx, dy, colour, k = rim; dx *= src * (-1 if L['flip'] else 1); A = a[..., 3]; e = cv2.subtract(A, cv2.warpAffine(A, np.float32([[1, 0, dx], [0, 1, dy * src]]), (w, h))); e = cv2.multiply(cv2.GaussianBlur(e, (0, 0), max(.3, 1.1 * src)), A, scale=k / 255.0)
                C = cv2.merge([cv2.convertScaleAbs(e, alpha=v / 255.0) for v in rgb(colour)[::-1]]); I = 255 - a[..., :3]; a = np.dstack([255 - cv2.multiply(I, 255 - C, scale=1 / 255.0), A])
            if bl: a = u8(soft(a.astype(np.float32) / 255, bl * src))
            return plate(a), src
        return key, self.keep(key, make)

    def picture(self, L, t):
        f = L['hold']; q = L['start'] + (t - L['start']) // f * f; fn = callable(L['src']); key = (id(L), q if fn else 0)
        def make():
            a = L['src'](q - L['start']) if fn else L['src']; L['goes_on'] = getattr(a, 'goes_on', False)                     # a thing on top that says of itself that it goes on past the picture (the cloth before us, fire from below) is stretched outwards like a ground when the camera shakes
            if L['blur']: a = soft(u8(a).astype(np.float32) / 255, L['blur'])
            return plate(a), (a.shape[0] / H if fn else 1.0)
        return key, self.keep(key, make)

    def reach(self, im, m):
        """(picture, border): the ground, with its edge stretched outwards when the camera looks past it. Never lay a ground with makeShader: the same pixels take 2 seconds instead of 16 milliseconds."""
        inv = skia.Matrix(); m.invert(inv); q = [inv.mapXY(x, y) for x in (0, self.w) for y in (0, self.h)]; need = max(-min(a.x() for a in q), -min(a.y() for a in q), max(a.x() for a in q) - im.width(), max(a.y() for a in q) - im.height())
        if need <= .01: return im, 0
        d = int(math.ceil((need + 2) / 64) * 64); k = (im.uniqueID(), d)
        if self.edged is None or self.edged[0] != k: self.edged = (k, plate(cv2.copyMakeBorder(im.toarray(colorType=skia.kBGRA_8888_ColorType, alphaType=skia.kPremul_AlphaType), d, d, d, d, cv2.BORDER_REPLICATE)))
        return self.edged[1], d

    def shot(self, t, grain=True):
        T = self.T; z, x, y, r = self.cam(t); K = [tuple(round(v, 4) for v in (z, x, y, r))]; todo = []
        for L in T.layers:
            if L['start'] <= t < L['end']:
                key, pic = (self.figure if L['kind'] == 'figure' else self.picture)(L, t); al = float(_v(L.get('alpha', 1.0), t)); at = _v(L['at'], t) if L['kind'] != 'figure' else tuple(p + q for p, q in zip(_v(L.get('move', (0, 0)), t), self.region(L))); size = L.get('size', 1.0)
                if L['kind'] == 'figure' and callable(L['scale']): size = self.grown(L, t)[1]; at = tuple(m + a + (o - a) * size for m, a, o in zip(_v(L.get('move', (0, 0)), t), L['at'], self.region(L)))
                K.append((key, round(al, 3), at)); todo.append((L, pic, al, at, size))
        if self.last and self.last[0] == K: img = self.last[1]
        else:
            c = self.surf.getCanvas(); c.clear(skia.ColorBLACK)
            for L, (im, src), al, at, size in todo:
                p = skia.Paint(Alphaf=max(0, min(1, al)), BlendMode=MODES[L.get('mode', 'over')], AntiAlias=True); m = self.matrix(z, x, y, r, L['depth'], src, at, size); c.save(); c.concat(m)
                if L['kind'] == 'ground' or L.get('goes_on'): im, d = self.reach(im, m); c.drawImage(im, -d, -d, SAMPLE, p)
                else: c.drawImage(im, 0, 0, SAMPLE, p)
                c.restore()
            self.surf.readPixels(skia.ImageInfo.Make(self.w, self.h, skia.kBGRA_8888_ColorType, skia.kPremul_AlphaType), self.buf, self.w * 4, 0, 0); img = cv2.cvtColor(self.buf, cv2.COLOR_BGRA2BGR)
            if self.M is not None: img = cv2.multiply(img, self.M, scale=1 / 255.0)
            if self.S is not None: img = 255 - cv2.multiply(255 - img, self.S, scale=1 / 255.0)
            g = T.light.get('glow', .16)
            if g:
                b = cv2.resize(img, (self.w // 8, self.h // 8), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; b = np.clip(b - .42, 0, 1) * 1.6; b = cv2.GaussianBlur(b, (0, 0), 1.8 * self.s) * .55 + cv2.GaussianBlur(b, (0, 0), 6 * self.s) * .6
                img = 255 - cv2.multiply(255 - img, 255 - cv2.resize(u8(np.clip(b, 0, 1) * g * 2.2), (self.w, self.h), interpolation=cv2.INTER_LINEAR), scale=1 / 255.0)
            img = cv2.LUT(img, self.lut); q = T.light.get('soften', SOFT) * self.s; img = cv2.GaussianBlur(img, (0, 0), q) if q > .3 else img; self.last = (K, img)
        n = T.light.get('grain', DUST); o = img
        if grain and n:
            key = ((t // 2) % 6, self.w, n)
            if key not in GRAIN: q = cv2.GaussianBlur(np.random.RandomState(key[0]).randn(self.h, self.w).astype(np.float32), (0, 0), .9)[..., None] * 2.0 * n * 255; q = np.repeat(q, 3, 2); GRAIN[key] = (np.clip(q + .5, 0, 255).astype(np.uint8), np.clip(-q + .5, 0, 255).astype(np.uint8))
            o = cv2.subtract(cv2.add(img, GRAIN[key][0]), GRAIN[key][1])
        b = T.light.get('bars', 0)
        if b: o = o.copy(); b = int(b * self.s); o[:b] = 0; o[-b:] = 0
        for f in T.after: o = f(o, t)
        return o


# What lies over the whole picture. Measured on 134 frames of finished series: an edge is 2.5 to 3.2 px soft (middle 2.70), ours was 2.3, sharper than nine of ten; grain in flat fields .03 to .19 (middle .10), ours .25 to .28.
SOFT, DUST = (.75, .005) if LOOK < 2 else (float(os.environ.get('BOA_SOFT', 1.0)), float(os.environ.get('BOA_DUST', .002)))


# The light of a scene, for the painted room and for whoever stands in it. style.json: "mood": {"1": "gold", "4": "candle", "413": null} (by scene, or by shot); "air": {"candle": {"glow": .20, "dark": .24, ...}} (how this light is
# photographed, the words of C.photo and "rim"); "back": ["windows"] (views with the light behind whoever stands there: they take the air "gold_back", if there is one)
MOOD, VIEW = None, None
def mood_of(id): m = STYLE.get('mood', {}); return m.get(id, m.get(id[0]))


def table(id):
    global MOOD, VIEW
    d = CUTS[id]; T = Table(d); MOOD, VIEW = mood_of(id), None
    try: d['f'](T)
    finally: M_, V_, MOOD, VIEW = MOOD, VIEW, None, None
    if M_ and V_:
        A = STYLE.get('air', {}); T.figure_light = M_ + '_back' if V_ in STYLE.get('back', ()) and M_ + '_back' in A else M_; T.air = A.get(T.figure_light, {})
        T.light = {**{k: v for k, v in T.air.items() if k not in ('rim', 'rim2')}, **T.light}
    return T


def load():
    for f in sorted(os.listdir(FILM)):
        if f.startswith('scene') and f.endswith('.py'): importlib.import_module(f[:-3])
    [_text(f'{d}/{f}') for d in where.FOLDERS for f in os.listdir(d) if f.endswith('.py')]
    for i in CUTS: code(i)                                                                                              # inspect reads the scenes now, while they are still what was loaded


def starts():
    s, r = 0, {}
    for i in ORDER: r[i] = s; s += CUTS[i]['n']
    return r, s


def look(id, k=10, cols=5):
    global SMALL; SMALL = .5; T = table(id); C = Camera(T, .34); I = []; F = [round(i * (T.n - 1) / (k - 1)) for i in range(k)]
    for t in F: o = cv2.resize(C.shot(t), (480, 270), interpolation=cv2.INTER_AREA); cv2.putText(o, f'{t}', (6, 262), 0, .5, (255, 255, 255), 2); cv2.putText(o, f'{t}', (6, 262), 0, .5, (0, 0, 0), 1); I.append(o)
    os.makedirs(OUT + '/look', exist_ok=True); f = f'{OUT}/look/{id}.jpg'; cv2.imwrite(f, np.vstack([np.hstack(I[i:i + cols]) for i in range(0, k, cols)]), [cv2.IMWRITE_JPEG_QUALITY, 88]); return f


def still(id, t, out=None):
    """One picture of the film at full size, for critics and pages: still 105 20 -> FILM/out/still/105_020.png"""
    global SMALL; SMALL = 1.0; T = table(id); t = int(t); f = out or f'{OUT}/still/{id}_{t:03d}.png'; os.makedirs(os.path.dirname(f), exist_ok=True); cv2.imwrite(f, Camera(T, 1.0).shot(t)); return f


# size of the picture, size of the painted effects, every how many pictures one is drawn, speed and quality of the film file. draft: to see whether it works. proof: to watch (1280 x 720). make: the master
KINDS = dict(draft=(1 / 3, .5, 3, 'veryfast', 24), proof=(2 / 3, 2 / 3, 1, 'medium', 19), make=(1.0, 1.0, 1, 'medium', 15))


def make(id, kind='make'):
    import body, gate; body.USED.clear(); global SMALL; s, SMALL, every, speed, crf = KINDS[kind]; MISSING.clear(); USES.clear(); T = table(id); C = Camera(T, s); E = None if kind == 'draft' else gate.Eyes(C); d = f'{OUT}/{"cuts" if kind == "make" else kind}'; os.makedirs(d, exist_ok=True); f = f'{d}/{id}.mp4'; t0 = time.time(); p0 = time.process_time()
    p = subprocess.Popen([FFMPEG, '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{C.w}x{C.h}', '-r', str(FPS), '-i', '-', '-threads', '2', '-c:v', 'libx264', '-preset', speed, '-crf', str(crf), '-pix_fmt', 'yuv420p', f + '.part.mp4'], stdin=subprocess.PIPE); o = None
    if E: E.__enter__()                                                                                                   # gate.py looks on while it is painted; there is no switch to film past it
    try:
        for t in range(T.n):
            if every == 1 or t % every == 0 or t in T.marks or o is None:
                o = C.shot(t)
                if E: E.look(t)
            if t == 0 and kind == 'make' and (no := gate.before(id, kind)): p.stdin.close(); p.wait(); os.remove(f + '.part.mp4'); return f'{id} REFUSED, not filmed: ' + '; '.join(no['why'])
            p.stdin.write(o.tobytes())
    finally:
        if E: E.__exit__()
    drawn = {k for k in C.drawn if len(k) == 3}; p.stdin.close(); p.wait(); os.replace(f + '.part.mp4', f); cpu = time.process_time() - p0
    json.dump(dict(id=id, n=T.n, drawings=len(drawn), seconds=round(time.time() - t0, 1), cpu=round(cpu, 1), missing=sorted(MISSING), code=code(id), staged=staged(id), uses={u: sign(u) for u in sorted(USES)}), open(f'{d}/{id}.json', 'w')); t1 = time.time(); g = gate.check(id, kind, E) if E else None
    return f'{id} {T.n} pictures, {len(drawn)} drawings, {t1 - t0:.0f} s ({cpu:.0f} s of processor time)' + ('' if g is None else f', gate {time.time() - t1:.0f} s: ' + ('passes' if g['pass'] else 'REFUSED ' + '; '.join(g['why'][:3])))


def same(id, kind='draft', limit=16.0):
    """A drawing program has changed, but perhaps nothing that one sees in this cut: draws three pictures again and compares them with the film, field by field. Alike: the old film is signed as up to date.
    Measured: grain and compression alone give up to 11 in the worst field, a changed figure 140."""
    global SMALL; f = f'{OUT}/{"cuts" if kind == "make" else kind}/{id}'; SMALL = KINDS[kind][1]; USES.clear(); T = table(id); C = Camera(T, KINDS[kind][0]); v = cv2.VideoCapture(f + '.mp4'); d = 0
    for u in (.1, .45, .8):
        t = int(T.n * u) // 3 * 3; v.set(cv2.CAP_PROP_POS_FRAMES, t); ok, a = v.read()
        if not ok: return f'{id} cannot be read'
        b = np.asarray(C.shot(t))[:, :, :3]; d = max(d, float(cv2.resize(cv2.absdiff(a, b).astype(np.float32).mean(2), (C.w // 12, C.h // 12), interpolation=cv2.INTER_AREA).max()))
    if d >= limit or json.load(open(f + '.json'))['n'] != T.n: return f'{id} differs ({d:.1f}): draw it again'
    j = json.load(open(f + '.json')); j.update(code=code(id), staged=staged(id), uses={u: sign(u) for u in sorted(USES)}); json.dump(j, open(f + '.json', 'w')); return f'{id} is the same ({d:.1f}), signed'


def side_by_side(cmd, ids, k):
    """Several shots at once, each in a program of its own; the queue of the main plugin lets in as many as this computer can bear (wait_turn.py)."""
    from concurrent.futures import ThreadPoolExecutor
    def one(i): p = subprocess.run([sys.executable, '-B', os.path.abspath(__file__), cmd, i], capture_output=True, text=True); s = p.stdout.strip().splitlines(); print(s[-1] if s and not p.returncode else f'{i} BROKE: ' + (p.stderr.strip().splitlines() or s or ['?'])[-1][:300], flush=True); return p.returncode or 'REFUSED' in (s or [''])[-1]
    with ThreadPoolExecutor(k) as pool: bad = sum(map(bool, pool.map(one, ids)))
    print(f'{len(ids) - bad} of {len(ids)} pass'); return int(bool(bad))


def main(A):
    k = next((int(a[8:]) for a in A if a.startswith('at_once=')), 3); A = [a for a in A if not a.startswith('at_once=')]
    if not A or A[0] not in ('list', 'look', 'still', 'draft', 'proof', 'make', 'stale', 'same'): print(__doc__); return 2
    load(); cmd, *ids = A; ids = ORDER if ids == ['all'] else ids; wrong = [i for i in ids if i.split(':')[0] not in CUTS and cmd != 'stale']
    if wrong: print(f'CANNOT RUN: there is no shot {wrong[0]}. There are: {" ".join(ORDER)}'); return 2
    if cmd == 'list':
        S, n = starts()
        for i in ORDER: d = CUTS[i]; print(f"{i:5} {S[i] / 24:6.1f} {d['n'] / 24:5.1f}  {' '.join(l for l, _ in d['lines']):12} {d['words'][:90]}")
        print(f'{len(ORDER)} shots, {n / 24:.1f} seconds'); return 0
    if cmd == 'stale': r = stale(*ids[:1]); print(' '.join(r) if '-v' not in ids else '\n'.join(f'{i} {w}' for i, w in r.items())); return 0
    if cmd in KINDS and len(ids) > 1: return side_by_side(cmd, ids, k)
    where.general('wait_turn').here('a place to draw')
    for x in ids: print(still(*x.split(':')) if cmd == 'still' else same(x) if cmd == 'same' else look(x) if cmd == 'look' else make(x, cmd), flush=True)
    if MISSING: print('missing:', ', '.join(sorted(MISSING)))
    return 0


if __name__ == '__main__': import cut; sys.exit(cut.main(sys.argv[1:]))                                                    # one module, one list of shots
