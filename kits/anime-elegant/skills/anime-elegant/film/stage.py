"""stage.py: what the scenes take their material from: `from stage import *`. Everything has a stand-in, so the film can be watched from the first day; the gate says which shots still have one (question `drawn`).

    C.ground(label(fade('#8f97a6', '#23262e'), 'her face in the dark window'))      nothing drawn yet: a card with a wish on it
    C.ground(place('salon', 'window', blur=4))      a painted view: the function salon(view, ...) in FILM/places/salon.py -> a picture (1920 x 1080, BGR). It is painted once and kept in FILM/out/places until something changes on which it stands
    C.ground(G('burst', at=(1100, 420)), hold=2)    an abstract ground of graphic.py as a function of time
    C.ground(V('river', wind=keys(...)))            a painted world that moves: river(t, w, h, ...) in a module that style.json names, "worlds": ["worlds"]. Every state may be a function of the picture, counted from the beginning of the shot
    C.figure(hand('fist', of='lady'), at=..., scale=3)      a hand or a thing of kit/hands.py, large, in the colours of a person
    C.over(card('Miss Hale', 'the new teacher'), hold=2, at=keys(...))      a name card that finds a place where it covers no face
    C.over(lettering('LONDON', 200, at=(960, 900)), alpha=appear(12))"""
from cut import *
import cut as K, glob, importlib

BGDIR = OUT + '/places'


def flat(colour, w=W, h=H): return np.full((h, w, 3), np.array(rgb(colour)[::-1], np.float32) / 255, np.float32)


def fade(a, b, w=W, h=H, side=False):
    """From one colour to another, top to bottom (or left to right)."""
    u = np.linspace(0, 1, w if side else h, dtype=np.float32); u = u * u * (3 - 2 * u); A, B = (np.array(rgb(c)[::-1], np.float32) / 255 for c in (a, b)); r = A + (B - A) * u[:, None]
    return np.broadcast_to(r[None] if side else r[:, None], (h, w, 3)).copy()


def written(a, text): a = (a * 255).astype(np.uint8).copy(); cv2.putText(a, text, (40, 80), 0, 1.6, (255, 255, 255), 3, cv2.LINE_AA); return a.astype(np.float32) / 255


def label(a, text):
    """An empty card that says what one has to see here, until somebody has drawn it. It holds the place in a rough cut and is no drawing: the gate refuses the shot (`drawn`). Six shots of one film were such cards and had passed, because a card was a picture like any other"""
    a = written(a, text).view(Wish); a.wish = str(text); K.MISSING.add(wished(text)); return a


def _place(module, fn, view, colours, **k):
    """A painted view, kept as a file; or a plain stand-in as long as nobody has painted it."""
    K.USES.add(f'{module}.py:{fn}'); standin_ = lambda why: (K.MISSING.add(why), written(fade(*colours, w=k.get('w', W) + k.get('pan', 0), h=k.get('h', H)), f'{fn}: {view}'))[1]
    try: m = importlib.import_module(module); f = getattr(m, fn)
    except (ModuleNotFoundError, AttributeError): return standin_(f'{fn} {view}')
    name = '_'.join([fn, view] + [f'{a}{b}' for a, b in sorted(k.items())]).replace('.', '-'); p = f"{BGDIR}/{name}-{K.sign(f'{module}.py:{fn}')}.png"; os.makedirs(BGDIR, exist_ok=True)
    if os.path.exists(p): return cv2.imread(p, cv2.IMREAD_UNCHANGED)                                                 # with its transparency, if it has one
    [os.remove(q) for q in glob.glob(f'{BGDIR}/{glob.escape(name)}-??????????.png') if time.time() - os.path.getmtime(q) > 900]      # how it was painted before; somebody may still be reading a fresh one
    try: a = f(view, **k)
    except (KeyError, ValueError, NotImplementedError, TypeError, AttributeError) as e: return standin_(f'{fn} {view}: {e}')
    a = u8(a); cv2.imwrite(p, a); return a


def place(name, view, blur=0, **k):
    K.VIEW, blur = view, K.in_focus(blur)
    if K.MOOD and 'light' not in k: k['light'] = K.MOOD                                                               # the light of the scene (style.json, "mood")
    return _place(name, name, view, ('#a8a39c', '#6d6a6c'), blur=blur, **k)


def _find(name, modules):
    for m in modules:
        try: w = importlib.import_module(m)
        except ModuleNotFoundError: continue
        if hasattr(w, name): return m, getattr(w, name)
    return modules[-1], None


def _small(): return {} if K.SMALL == 1 else dict(w=int(W * K.SMALL), h=int(H * K.SMALL))
def _nothing(name, L):
    """In place of something that is not there or breaks: before the people a sheet of glass, behind them a brown plate."""
    if L and L['kind'] == 'over': return np.zeros((H, W, 4), np.uint8)
    return written(fade('#4a2a1e', '#120c12'), name)


def G(name, /, start=0, speed=1.0, **k):
    """A graphic ground or effect as a function of time."""
    at = []
    def f(t):
        m, g = _find(name, ('graphic', *STYLE.get('graphic', ()))); K.USES.add(f'{m}.py:{name}')
        try: return g(int(start + t * speed), **_small(), **k)
        except Exception as e: K.MISSING.add(f'{m} {name}: {str(e)[:60]}'); return _nothing(name, at and at[0])
    f.bind, f.graphic = lambda T, L: at.append(L), name
    return f


def V(name, /, start=0, **k):
    """A painted world as a function of time. Its states count from the beginning of the SHOT, also when the world is laid down later (start=)."""
    at = []
    def f(t):
        m, g = _find(name, STYLE.get('worlds', ('worlds',))); K.USES.add(f'{m}.py:{name}')
        try: return g(int(start + t), **_small(), **{a: K._v(b, t + (at[0]['start'] if at else 0)) for a, b in k.items()})
        except Exception as e: K.MISSING.add(f'{m} {name}: {str(e)[:60]}'); return _nothing(name, at and at[0])
    f.bind = lambda T, L: at.append(L)                                                                    # cut.py calls it when the layer is laid on the table
    return f


def hand(name, of, **fixed):
    """A hand or a thing from hands.py as a figure: C.figure(hand('fan_point', of='lady'), at=..., scale=..., out=keys(...))"""
    def draw(c, light='room', open=None, **st):
        import hands; K.USES.update((f'hands.py:{name}', f'{of}.py:BASE'))
        if open is not None: st['open'] = open
        getattr(hands, name)(c, Pal(importlib.import_module(of).BASE, light), **{**fixed, **st})
    draw.__name__ = name; return draw


# ---- letters ------------------------------------------------------------------------------------------------------------------------------
FONTS = dict(big='Bodoni 72 Smallcaps', roman='Didot', hand='Snell Roundhand', plain='Baskerville')


def lettering(text, size=200, font='roman', colour='#ffffff', edge=None, ew=0, at=(W / 2, H / 2), turn=0, bold=False, italic=False, space=0, jitter=0, w=W, h=H, skew=0, seed=1):
    """Letters set one by one, slightly uneven, as premultiplied BGRA."""
    s = surface(w, h); c = s.getCanvas(); c.clear(0); st = skia.FontStyle(skia.FontStyle.kBold_Weight if bold else skia.FontStyle.kNormal_Weight, skia.FontStyle.kNormal_Width, skia.FontStyle.kItalic_Slant if italic else skia.FontStyle.kUpright_Slant)
    f = skia.Font(skia.Typeface(FONTS.get(font, font), st), size); f.setEdging(skia.Font.Edging.kAntiAlias); r = random.Random(seed); lines = text.split('\n'); c.translate(*at); c.rotate(turn); c.skew(skew, 0); y = -(len(lines) - 1) * size * .56 + size * .34
    for ln in lines:
        ws = [f.measureText(ch) + space for ch in ln]; x = -sum(ws) / 2
        for ch, wd in zip(ln, ws):
            c.save(); c.translate(x + wd / 2, y + r.uniform(-1, 1) * jitter); c.rotate(r.uniform(-1, 1) * jitter * .35)
            if edge: c.drawString(ch, -(wd - space) / 2, 0, f, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(edge)), Style=skia.Paint.kStroke_Style, StrokeWidth=ew, StrokeJoin=skia.Paint.kRound_Join))
            c.drawString(ch, -(wd - space) / 2, 0, f, skia.Paint(AntiAlias=True, Color=skia.ColorSetRGB(*rgb(colour)))); c.restore(); x += wd
        y += size * 1.12
    return arr(s)


def card(name, line):
    """A name card as a loose sheet, so that somebody can look at it until it leaves. It finds its own place: never over a face (cardfree.py)."""
    import cardfree; return cardfree.Card(name, line)


def pop(t0, k=.12): return keys((t0 - 1, 0.0), (t0 + 3, 1 + k), (t0 + 6, 1.0))                            # size of a thing that jumps in
def appear(a, b=None, n=3, m=6):                                                                       # how visible, from picture a to b
    return (lambda t: max(0.0, min(1.0, (t - a) / max(1, n)))) if b is None else (lambda t: max(0.0, min(1.0, (t - a) / max(1, n), (b - t) / max(1, m))))
