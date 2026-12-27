"""seamfilm.py: rulers/seamcheck.py while a shot is filmed. Every pose of a body that stands for six pictures is asked once, on the drawing before light and camera, and nothing is drawn a second time.

  W = Watch(camera); W.on(); film; W.off(); W.write(SHOT)       gate.py does this -> FILM/out/gate/parts/SHOT-seams.json
  gate.py eye SHOT seams "what was seen"                        somebody has looked at the arms of exactly this piece of film, large and all through, because no program can ask them; filmed anew it is NOT CHECKED again

SHOT-seams.json: {"check": "seams", "cut", "pass", "limit", "how", "asked": arms, "pictures": looked at, "found": [...], "near": [...]}, a fault is {"who", "joint", "picture", "x", "y", "length", "kind", "cm", "by", "pictures"}; x, y and length are points of a
film picture 1920 wide (corner: degrees). `found` refuses: long enough to be seen (seamcheck.SURE). `near` is noted and refuses nothing. pass null means NOT CHECKED and never "fine", `missing` says why: somebody is drawn in this shot and no arm was asked,
because another program draws it; a shot in which nobody is drawn passes with "nobody": true. Nothing looked at, or the looking itself went wrong: no file.
What is right although it looks like a seam stands with its reason in FILM/meant.json (gate.py)."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
import numpy as np, skia
where.film()
import cut as M, seamcheck
from seamcheck import Ear, Picture, LIMIT, SURE


def asked(C, L, t, src, S, im):
    """The faults of one painted figure layer, with their places and lengths on the film picture (1920 x 1080), and whose arms were drawn. Of what lies outside the picture nobody sees anything."""
    at = tuple(a + b for a, b in zip(M._v(L.get('move', (0, 0)), t), C.region(L))); m = C.matrix(*C.cam(t), L['depth'], src, at, L.get('size', 1.0)); k = abs(m.getScaleX() * m.getScaleY() - m.getSkewX() * m.getSkewY()) ** .5 / C.s; out = []
    for f in Picture(im, S).look():
        q = m.mapXY(*f.pop('at')); x, y, l = q.x() / C.s, q.y() / C.s, f.pop('px'); box = f.pop('box', None)
        if box:                                                                                                         # a hair of light counts as long as it is on the picture: a light patch that runs on below the edge is cut off by the edge, not by a shadow
            c = np.array([(q.x() / C.s, q.y() / C.s) for q in (m.mapXY(*box[:2]), m.mapXY(*box[2:]))]); a, e = np.clip([c.min(0), c.max(0)], 0, (1920, 1080)); part = float(np.hypot(*(e - a)) / max(1e-6, np.hypot(*(c[1] - c[0]))))
            if l * part < LIMIT['light_px']: continue
            if part < .999: l *= part; x, y = (a + e) / 2
        if 0 <= x < 1920 and 0 <= y < 1080: out.append(dict(f, x=round(x), y=round(y), length=round(l if f['kind'] == 'corner' else l * k, 1)))
    return out, {(str(getattr(q['b'], 'who', '?')), q['side']) for q in S if q['side']}


class Listener:
    """with Listener() as Z: a figure is painted -> Z.S its lines, Z.im its drawing before light and camera, Z.wrong what went wrong with listening."""
    def __enter__(s):
        s.S, s.im, s.wrong, s.was = [], None, None, M.paint_figure

        def paint(c, f, light, st):
            Ear.base = c.getTotalMatrix()
            try:
                with Ear() as E: s.was(c, f, light, st)
            finally: Ear.base = None
            s.S, s.wrong = E.S, s.wrong or E.wrong
            if s.S: s.im = c.toarray(colorType=skia.kRGBA_8888_ColorType)
        M.paint_figure = paint; return s

    def __exit__(s, *a): M.paint_figure = s.was


class Watch:
    """It never stops the film: whatever goes wrong here means "not checked"."""
    STANDS = 6                                                                                                         # so many pictures a pose has to stay before anybody can see its seams
    def __init__(s, C): s.C, s.kept, s.long, s.R, s.arms, s.pics, s.wrong = C, {}, None, [], 0, [], None
    def on(s): s.fig = s.C.figure; s.C.figure = s.figure

    def figure(s, L, t):
        with Listener() as Z: r = s.fig(L, t)
        s.wrong = s.wrong or Z.wrong
        if Z.S:
            pose = tuple(sorted({(str(getattr(q['b'], 'who', '?')), float(getattr(q['b'], 'pic', 0) or 0)) for q in Z.S})); k = s.kept.get(id(L))
            if k is None or k['pose'] != pose: k and s.done(k, t); s.kept[id(L)] = dict(pose=pose, L=L, t=t, src=r[1][1], S=Z.S, im=Z.im)      # only the mouth has moved: the arms are the same drawing
        return r

    def done(s, k, t):
        """The pose of this layer is over at picture t: did it stand?"""
        k['n'] = t - k['t']
        if k['n'] >= s.STANDS: s.ask(k)
        elif not s.pics and (s.long is None or k['n'] > s.long['n']): s.long = k                                        # nobody stands in this shot: at least the drawing that stays longest

    def ask(s, k):
        try: F, n = asked(s.C, k['L'], k['t'], k['src'], k['S'], k['im']); s.R += [(k['t'] + 1, F)]; s.arms += len(n); s.pics.append(k['t'] + 1)
        except Exception as e: s.wrong = s.wrong or repr(e)[:160]
        s.long = None

    def off(s):
        s.C.figure = s.fig
        for k in s.kept.values(): s.done(k, min(k['L']['end'], s.C.T.n))
        s.long and s.ask(s.long); s.kept = {}

    def write(s, id):
        if s.wrong: return unchecked(id, s.wrong)
        return verdict(id, s.R, s.arms, sorted(set(s.pics)), s.C.T)


def place(id): d = M.OUT + '/gate/parts'; os.makedirs(d, exist_ok=True); return f'{d}/{id}-seams.json'


def unchecked(id, why):
    """Nobody has looked at this piece of film: then there is no file, also no old one, and the gate says "not checked" and never "fine"."""
    os.path.exists(place(id)) and os.remove(place(id)); print(f'{id} seams not checked: {why}', flush=True); return {'check': 'seams', 'cut': id, 'pass': None, 'missing': str(why), 'found': [], 'near': []}


def verdict(id, R, arms, pics, T):
    """R: [(picture, faults)]. Two faults of the same kind at the same joint are one line, with the picture in which it is longest. No arm asked: NOT CHECKED, unless nobody is drawn in this shot at all."""
    W = {}
    for p, F in R:
        for f in F:
            k = (f['who'], f['joint'], f['kind']); w = W.setdefault(k, dict(f, picture=p, in_=set())); w['in_'].add(p)
            if f['length'] > w['length']: w.update(f, picture=p)
    L = sorted((dict({k: v for k, v in w.items() if k != 'in_'}, pictures=len(w['in_'])) for w in W.values()), key=lambda w: (-w['pictures'], -w['length'])); sure = lambda w: w['length'] >= SURE[w['kind']]
    own = sorted({getattr(L_['who'], '__name__', str(L_['who'])) for L_ in T.layers if L_['kind'] == 'figure' and not busts(L_)}) if not arms else []; none = {'pass': None, 'missing': f'NOT CHECKED: no arm was asked, the arms are drawn by {", ".join(own)}; look at the film, then sign: gate.py eye {id} seams "what was seen"'} if own else {'pass': True, 'nobody': True}
    d = dict(check='seams', cut=id, ruler=getattr(seamcheck, 'RULER', 1), **({'pass': not any(map(sure, L))} if arms else none), limit=dict(longer_than=SURE, **LIMIT), how='while it was filmed', asked=arms, pictures=pics, found=[w for w in L if sure(w)], near=[w for w in L if not sure(w)]); f = place(id); json.dump(d, open(f + '.part', 'w'), indent=1); os.replace(f + '.part', f); return d


def busts(L):
    """A portrait says in its M where its chin is: a bust, without an arm in the picture. If it holds something, the hand is found by coverage.py."""
    import neckfit; return isinstance(L['who'], str) and L['view'] != 'back' and neckfit.head(L['who'], L['view']) is not None


def eye(id, words, kind='proof'):
    """No program can ask the arms of this shot, and somebody has looked at them in the finished film. It holds for this piece of film and no other."""
    import gate; f = place(id); piece = gate.mark(f'{M.OUT}/{"cuts" if kind == "make" else kind}/{id}.mp4'); was = json.load(open(f)) if os.path.exists(f) else {}
    if not piece or len(words.split()) < 3: raise SystemExit(f'{id}: no such piece of film' if not piece else 'say in a few words what was looked at')
    if was.get('asked') or was.get('found'): raise SystemExit(f'{id}: here the program has asked {was["asked"]} arms, an eye does not overrule it')
    d = {'check': 'seams', 'cut': id, 'pass': True, 'how': 'looked at by eye, ' + time.strftime('%d %B, %H:%M') + ': ' + words, 'piece': piece, 'asked': 0, 'found': [], 'near': []}; json.dump(d, open(f + '.part', 'w'), indent=1); os.replace(f + '.part', f); return d
