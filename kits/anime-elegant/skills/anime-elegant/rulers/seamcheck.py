"""seamcheck.py : does a joint show that it was put together from parts? It looks over the pen's shoulder: every line of an arm, a hand and a sleeve is noted while the picture is painted, with its body and its side;
then the finished drawing is asked, before light and camera, what lies left and right of that line.

  seamcheck.py FILE.py [NAME ...] [--json OUT] [-v]     every arm of these pictures (what FILE.py has to hold: look.py). Ends with 1 if one is refused
  seamcheck.py proof                                    faults planted into clean pictures of kit/demo_people.py must be refused, the clean pictures must pass
  with seamcheck.Ear() as E: paint(c)                   then seamcheck.verdict(PICTURE, E.S, E.wrong): for a program of your own. PICTURE: the drawing as red, green, blue, alpha, on nothing

A fault is {"who", "joint", "x", "y", "length", "kind", "cm", "by"}; x, y and length are points of a picture 1920 wide (corner: degrees).
`found` refuses: long enough to be seen (SURE). `near` is noted and refuses nothing. pass null means NOT ASKED and never "fine": no arm was drawn with the shared functions.

What it knows (clean-up.md of the main skill, checks 1, 2, 6 and 7), always at a wrist, an elbow or a shoulder:
  end      a line right across the limb with the same skin or cloth on both sides: the closed end of a part. A real seam (cuff, band, edge of a glove, armhole) is drawn by its own function and may stay
  hook     a line inside one surface that curls round on itself: a fold drawn as a little island
  step     the outline of the arm stops beside the outline of the hand, or one outline makes a square step near the wrist
  cut      the visible outline of a bare or gloved hand ends where no other line goes on: a piece of arm that was laid over something and shows its bare end
  double   two outlines run side by side
  bite     for a few points the outline has less than half of its width between arm and hand, on the way of the line itself (added for this kit: seen at the wrists of figures from head to foot)
  corner   the outline turns suddenly at the wrist, more than the hand is bent
  gap      a stripe of something else between the line and its paint, or a line that stands alone in the air beside its paint ("loose"); anywhere on a figure, whatever the shared files draw
  light    a hair of light between two shadows of one surface
  hole     along the middle of the arm skin or glove stops and begins again, and no line says that something lies in front
  through  one looks through somebody: nothing is painted along the armhole of a sleeve, a finger's breadth to either side of it, or along the bones of an arm that has a sleeve (the door shone between lapel and arm)
What it cannot see: heads, necks (neckcheck.py), legs, things on tables, a joint that nobody drew with the shared functions; a joint in the wrong place (limbcheck.py, scripts/stage/limits.py of the main skill); a hook that other folds cross. A figure from head to foot hides small faults: ask it nearer, too (nearer()).
Here it asks pictures. In a film film/seamfilm.py asks it about every pose that stands, while the shot is filmed."""
import math
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE, os.path.join(os.path.dirname(HERE), 'kit')) if p not in sys.path]; sys.dont_write_bytecode = True
if __name__ == '__main__': import where; where.python()
import cv2, numpy as np

LIMIT = dict(across=.55, hook=70, step_px=1.6, double_px=(2.6, 7.), corner=52, gap_px=8, light_px=16, hole_px=5, through_px=4)      # share of the limb's width; degrees; points of the frame
SURE = dict(bite=1.5, end=6, hook=6, step=5, cut=12, double=6, corner=64, gap=12, light=20, hole=6, through=7)      # so long, in points of a film picture 1920 wide (corner: degrees), it is clearly seen and refuses the shot; shorter ones are noted under `near`
SEWN = {'cuff', 'plain_cuff', 'open_cuff', 'red_cuff', 'puff_', 'gloved', 'in_front', 'seam', 'gilt', 'twisted', 'cord', 'epaulette', 'branch', 'neckpiece', 'collar'}      # these draw what is sewn: their lines may cross a limb
ARM = {'contour', 'paint', 'paint_folded', 'behind', 'pulls', 'pulls_', 'fold', 'folds', 'forearm', 'bare_arm_', 'crease'}
FOLDS = {'fold', 'pulls', 'pulls_', 'folds', 'crease', 'forearm', 'paint', 'paint_folded'}
OURS = {'cravat.py', 'figures.py', 'coats.py', 'wear.py', 'behind.py', 'dress.py', 'hands.py', 'handwork.py', 'inked.py', 'grasp.py', 'grown.py', 'body.py'}      # the shared drawing: heads, hair, hats and furniture have checks of their own
HAND = {'draw', 'inked', 'outline', 'rim_', 'finger', 'thumb', 'lay', 'piece', 'body'}


def _rgb(c):
    if isinstance(c, (tuple, list)): return np.array(c[:3], float)
    c = c.lstrip('#'); return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


class Lines(list):
    holes = ()                                                                                                         # what the sleeves said about themselves (sewn.NOTES): body, side, armhole
    glow = ()                                                                                                          # the strips of light along people who stand against the light (behind.edge_light): (so many lines were drawn before it, matrix, its arguments)


class Ear:
    """with Ear() as E: draw; E.S are the lines."""
    base = None                                                                                                                     # how the canvas lies on which a figure is being painted (film/seamfilm.py)
    plant, wrong = None, None                                                                                                       # proof() puts a fault in here: plant(ear, canvas, line as noted, points, width, colour) -> the points to draw instead, or None
    def __enter__(s):
        import pen
        s.S, s.was = Lines(), pen.ink; s.S.glow = []; import wear, sewn; s.sewn = sewn; s.old = getattr(s.sewn, 'NOTES', None); s.n0 = len(s.old or ())
        if s.sewn is not None and s.old is None: s.sewn.NOTES = []
        s.at = []; behind = sys.modules.get('behind'); light = getattr(behind, 'edge_light', None)

        def ink(c, P, w=5, colour='#24121f', *a, **k):
            d = s.heard(c, P, w, colour, a, k) if w < 5.01 else None
            if d is not None and Ear.plant is not None: P = Ear.plant(s, c, d, P, w, colour)
            return s.was(c, P, w, colour, *a, **k)

        def glow(c, *a, **k): s.S.glow.append((len(s.S), c.getTotalMatrix(), light, a, k)); return light(c, *a, **k)
        s.at = [(m, n, f) for m in list(sys.modules.values()) if (getattr(m, '__file__', None) or '').endswith('.py') for n, f in list(vars(m).items()) if f is s.was or light is not None and f is light]
        for m, n, f in s.at: setattr(m, n, ink if f is s.was else glow)
        return s

    def __exit__(s, *a):
        for m, n, f in s.at: setattr(m, n, f)
        if s.sewn is not None: N = s.sewn.NOTES or []; s.S.holes = N[s.n0:] if len(N) >= s.n0 else N[:]; s.sewn.NOTES = s.old

    def heard(s, c, P, w, colour, a, k):
        """Is it a line of the shared drawing at all? Heads, hair and furniture are two thirds of all lines. And whatever goes wrong here, the drawing goes on."""
        f = sys._getframe(2)
        while f is not None and f.f_code.co_name in ('con', 'inn', 'ink', '<listcomp>', '<lambda>'): f = f.f_back
        if f is None or os.path.basename(f.f_code.co_filename) not in OURS and f.f_code.co_name not in ARM | SEWN: return
        try: return s.note(c, P, w, colour, a, k)
        except Exception as e: s.wrong = repr(e)[:160]

    def note(s, c, P, w, colour, a, k):
        import pen
        names, b, side, pal, f, bit, round_, file, hole = [], None, None, None, sys._getframe(3), None, False, None, False
        for _ in range(14):
            if f is None: break
            n = f.f_code.co_name; L = f.f_locals; hole |= n == '_sewn_line'; n in ('con', 'inn', 'ink', '_sewn_line', '<listcomp>', '<lambda>') or names.append(n); file = file or (names and os.path.basename(f.f_code.co_filename)) or None
            for v in ('b', 's', 'q', 'self'):
                o = L.get(v)
                if o is None or isinstance(o, (str, float, int, np.ndarray)): continue
                if b is None and hasattr(o, 'J') and hasattr(o, 'm1'): b = o
                round_ |= bool(getattr(o, 'round_', False)) and n == 'contour'
                if hasattr(o, 'side') and hasattr(o, 'b') and hasattr(o.b, 'J'): b = b or o.b; side = side or o.side
            for v in ('side', 's'):
                if side is None and isinstance(L.get(v), str) and L[v] in ('left', 'right'): side = L[v]
            if pal is None and hasattr(L.get('P'), 'keys'): pal = L['P']
            if n == 'bare_arm' and 'rest' not in names: bit = L.get('bit')
            if n in ('paint_figure', 'people'): break
            f = f.f_back
        if b is None or not names: return
        closed = bool(k.get('closed')); q = pen.line(P, closed) if not isinstance(P, np.ndarray) else P
        if len(q) < 3: return
        # gone: that bit of the arm is left to the hand (whole.last_bit)
        q = np.asarray(pen.bent(q), float)[:, :2]; gone = np.array([bit.contains(*map(float, p)) for p in q]) if bit is not None else np.zeros(len(q), bool); m = c.getTotalMatrix()
        if Ear.base is not None and m.isIdentity() and not Ear.base.isIdentity(): return                                  # drawn once on an empty canvas beside the picture, to take its measure: it is not in the picture, and its arm was looked for where nobody stands
        M = np.array([[m.getScaleX(), m.getSkewX(), m.getTranslateX()], [m.getSkewY(), m.getScaleY(), m.getTranslateY()]]); z = abs(np.linalg.det(M[:, :2])) ** .5; pr = k.get('press'); fine = np.interp(np.linspace(0, 1, len(q)), *zip(*pr)) * w < 2. if pr else np.zeros(len(q), bool)      # fine: here the pen is lifted to a thin line. The outline of an arm runs out as the seam of the armhole: at the armpit of a lifted arm that is no seam that shows
        r_ = c.getDeviceClipBounds(); s.S.append(dict(clip=(r_.left(), r_.top(), r_.right(), r_.bottom()), fine=fine, hole=hole, q=q @ M[:, :2].T + M[:, 2], w=(pen.onpaper(c, w) if pen.PAPER else w) * z, ink=_rgb(colour), names=names, b=b, side=side, P=pal, M=M, z=z, a=a[0] if a else .2, e=a[1] if len(a) > 1 else .2, closed=closed, heavy=w >= 2.0, gone=gone, round=round_, file=file)); return s.S[-1]


def dev(s, p): return s['M'][:, :2] @ np.asarray(p, float)[:2] + s['M'][:, 2]


# hole: the one line that runs from the seam of a coat round the armpit into the arm. At the shoulder shouldercheck.py asks it how thick it is and how far up it goes (a full contour round the sleeve is refused there); of a lifted arm it turns at the armpit, as in real frames
def fine_(st, a, e):
    """Is this piece of a line, points a to e, mostly drawn with the thin pen?"""
    F = st.get('fine'); return F is not None and len(F) == len(st['q']) and e > a and float(np.mean(F[a:e])) > .5


def unit(v): v = np.asarray(v, float); return v / max(1e-9, float(np.hypot(*v)))


def beside(K, p):
    """How far the point p lies from the line K, not from its nearest point."""
    v = np.diff(K, axis=0); t = np.clip(((p - K[:-1]) * v).sum(1) / np.maximum(1e-9, (v * v).sum(1)), 0, 1); return float(np.hypot(*(K[:-1] + v * t[:, None] - p).T).min())


def tones(X, C):
    """Is it one of these colours, or one of them under a cast shadow (darker, nearly the same tint)?"""
    out = (np.abs(X[:, None] - C[None]).max(-1) < 13).any(1)
    for B in sorted(C, key=lambda v: -v.sum())[:2]: r = X / np.maximum(B, 8.); out |= (r.max(1) < .92) & (r.min(1) > .33) & (r.max(1) / np.maximum(1e-6, r.min(1)) < 1.32)
    return out


def runs(on, least=3):
    """[(from, to)] of the stretches in which `on` is true."""
    d = np.flatnonzero(np.diff(np.r_[0, np.asarray(on, int), 0])); return [(a, z) for a, z in zip(d[::2], d[1::2]) if z - a >= least]


WALL = np.array((153, 135, 128), np.float32)             # a wall of this style, as in kit/demo_people.py


class Picture:
    def __init__(s, im, S):
        """In a film a figure is a layer on nothing, and nothing reads as black, nearly the colour of the ink: a sleeve that did not reach its line, all along the arm, passed. So there is always a wall behind it."""
        s.S = S; s.A = im[..., 3]; a = im[..., 3:].astype(np.float32) / 255; s.im = (im[..., :3] * a + WALL * (1 - a) + .5).astype(np.uint8); s.H, s.W = im.shape[:2]; s.fam = {}; s.found = []; s.glow = None

    def lights(s):
        """[(lines before it, where)] of every strip of light, painted once more in white on nothing; s.glow: all of them, a little wider."""
        import skia
        out = []
        for n, m, f, a, k in getattr(s.S, 'glow', ()):
            z = skia.Surface(s.W, s.H); c = z.getCanvas(); c.setMatrix(m)
            try: f(c, a[0], '#ffffff', *a[2:], **k); w = cv2.dilate((z.toarray()[..., 3] > 8).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            except Exception: continue
            out.append((n, w)); s.glow = w if s.glow is None else s.glow | w
        return out

    def col(s, p):
        p = np.asarray(p); x, y = np.clip(np.round(p[..., 0]).astype(int), 0, s.W - 1), np.clip(np.round(p[..., 1]).astype(int), 0, s.H - 1); return s.im[y, x].astype(float)

    def alpha(s, p): x, y = np.clip(np.round(p[..., 0]).astype(int), 0, s.W - 1), np.clip(np.round(p[..., 1]).astype(int), 0, s.H - 1); return s.A[y, x]

    def inside(s, p): return (p[..., 0] > 1) & (p[..., 1] > 1) & (p[..., 0] < s.W - 2) & (p[..., 1] < s.H - 2)

    def families(s, P):
        """The surfaces of a palette: every material with its light, its shadow and its dark."""
        if id(P) not in s.fam:
            F = {}
            for k in list(P.keys()):
                base = k.rstrip('23+')                                                                             # 'coat+': what the light still catches of a coat that stands against it
                if k.endswith('_') or base not in P: continue
                try: F.setdefault(base, []).append(_rgb(P[k]))
                except Exception: pass
            s.fam[id(P)] = F
        return s.fam[id(P)]

    def inks(s, P):
        k_ = ('ink', id(P))
        if k_ not in s.fam:
            s.fam[k_] = []
            for k in list(P.keys()):
                if not k.endswith('_'): continue
                try: s.fam[k_].append(_rgb(P[k]))
                except Exception: pass
        return s.fam[k_]

    def of(s, st, p):
        """Do these points lie on the surface whose line this is (its ink is the material's ink)? Where nothing is painted there is no surface, whatever colour the wall has."""
        X = s.col(p); out = np.zeros(len(X), bool)
        if st['P'] is None: return out
        for m, C in s.families(st['P']).items():
            try: own = np.abs(_rgb(st['P'][m + '_']) - st['ink']).max() < 6
            except Exception: own = False
            if own:
                out |= tones(X, np.array(C))
        return out & (s.alpha(p) > 127)

    def look(s):
        S = s.S
        if not S: return s.found
        n = np.array([len(st['q']) for st in S]); at = np.r_[0, np.cumsum(n)]; each = lambda v: np.repeat(np.asarray(v, float), n, axis=0); Q = np.concatenate([st['q'] for st in S]); D = np.concatenate([np.gradient(st['q'], axis=0) for st in S]); D /= np.maximum(1e-6, np.hypot(*D.T))[:, None]; N = np.stack([-D[:, 1], D[:, 0]], 1); h = each([st['w'] / 2 for st in S])[:, None]; INK = each([st['ink'] for st in S])
        off = lambda o: np.abs(s.col(Q + N * o) - INK).max(-1); ground = np.max([off(o) for o in (h * 1.2 + 2.5, -h * 1.2 - 2.5)], 0); seen = (np.min([off(o) for o in (-.8, 0, .8)], 0) < np.where(h[:, 0] > .95, 29, np.maximum(46, np.where(h[:, 0] < .85, .45, 0) * ground))) & s.inside(Q) & (s.alpha(Q) > 60) & ~np.concatenate([st['gone'] for st in S]) & np.any([(off(o) > 20) | (s.alpha(Q + N * o) < 128) for o in (h * 1.2 + 2.5, -h * 1.2 - 2.5)], 0)      # nobody sees a line on a ground as dark as itself: that is a chair in front of it
        X = np.stack([s.col(Q + N * o) for o in (-.8, 0, .8)]); here = X[np.abs(X - INK).max(-1).argmin(0), np.arange(len(Q))]; seen &= np.any([(np.abs(s.col(Q + N * o) - here).max(-1) > 8) | (s.alpha(Q + N * o) < 128) for o in (h * 1.2 + 2.5, -h * 1.2 - 2.5)], 0)      # a dark coat over a dark line is no line: it must stand out from what lies beside it
        for k, w in s.lights(): x, y = np.clip(np.round(Q[:at[k], 0]).astype(int), 0, s.W - 1), np.clip(np.round(Q[:at[k], 1]).astype(int), 0, s.H - 1); seen[:at[k]] &= ~w[y, x]      # light that was painted over a line hides it: the edge of the strip is no line
        # is it one surface on both sides? One material of the palette in light or shadow, or simply one colour
        i = np.flatnonzero(seen & (each([st['side'] is not None and st['names'][0] not in SEWN for st in S]) > 0)); one = np.zeros(len(Q), bool); L, R = s.col(Q[i] + N[i] * (h[i] * 1.2 + 2.)), s.col(Q[i] - N[i] * (h[i] * 1.2 + 2.)); o_ = np.abs(L - R).max(-1) < 9
        for P in {id(st['P']): st['P'] for st in S if st['P'] is not None}.values():
            k = np.flatnonzero(each([st['P'] is P for st in S])[i] > 0)
            for C in s.families(P).values() if len(k) else (): C = np.array(C); near = lambda X: (np.abs(X[:, None] - C[None]).max(-1) < 13).any(1); o_[k] |= near(L[k]) & near(R[k])
        one[i] = o_
        for a, e, st in zip(at[:-1], at[1:], S): st.update(n=N[a:e], d=D[a:e], seen=seen[a:e], one=one[a:e], len=np.r_[0, np.cumsum(np.hypot(*np.diff(st['q'], axis=0).T))])
        s.gaps([st for st in S if st['heavy'] and st['file'] in OURS and not (st['P'] is not None and 'gold_' in st['P'] and np.abs(_rgb(st['P']['gold_']) - st['ink']).max() < 6)])      # a gold thread lies on the cloth, it is no outline
        for b in {id(st['b']): st['b'] for st in S}.values():
            for side in ('left', 'right'):
                T = [st for st in S if st['b'] is b and st['side'] == side and st['names'][0] in ARM | HAND | SEWN]
                if T: s.limb(b, side, T); s.hole(b, side, T)
        for q in S.holes if isinstance(S, Lines) else (): s.through(q)
        return s.found

    def say(s, kind, st, joint, p, px, cm, by=None, side=None): s.found.append(dict(kind=kind, who=getattr(st['b'], 'who', '?'), joint=f"{st['side'] if side is None else side} {joint}".strip(), at=(float(p[0]), float(p[1])), px=float(px), cm=round(float(px / cm), 1), by=by or ' < '.join(st['names'][:3])))

    def gaps(s, S):
        """Paint that does not reach its line, anywhere on a figure: a stripe of something else between the line and the surface to which it belongs."""
        if not S: return
        n = np.array([len(st['q']) for st in S]); at = np.r_[0, np.cumsum(n)]; Q, N, seen = (np.concatenate([st[k] for st in S]) for k in ('q', 'n', 'seen')); h, half = (np.repeat([f(st['w']) for st in S], n)[:, None] for f in (lambda w: w / 2 * 1.25 + .9, lambda w: w / 2)); INK = np.repeat([st['ink'] for st in S], n, axis=0); C = lambda o: s.col(Q + N * o); air = lambda o: s.alpha(Q + N * o) < 128; F = lambda a, b: np.abs(a - b).max(-1); J = {}

        def report(st, a, e, by):
            b = st['b']; cm = b.m1 / 100 * st['z']; l = float(st['len'][e - 1] - st['len'][a])
            if l < max(LIMIT['gap_px'] * (2 if by else 1), .7 * cm): return
            m = st['q'][(a + e) // 2]; near = {j: dev(st, p) for j, p in b.J.items() if j.split()[-1] in ('shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'neck')}; s.say('gap', st, min(near, key=lambda x: float(np.hypot(*(m - near[x])))), m, l, cm, st['names'][0] + by, side='')
        # a line that has left its paint: air on either side, and some of its own close by
        on = seen & air(h + 2.) & air(-h - 2.) & (F(C(h + 1.), C(h + 3.)) < 16) & (F(C(-h - 1.), C(-h - 3.)) < 16)
        for k, st in enumerate(S):
            if len(runs(on[at[k]:at[k + 1]], 4)) == 0: continue
            q, v, h_ = st['q'], st['n'], st['w'] / 2 * 1.25 + .9; own = lambda o: s.of(st, q + v * o); bare = on[at[k]:at[k + 1]] & ~own(h_ + 1.) & ~own(-h_ - 1.) & ~own(h_ + 2.) & ~own(-h_ - 2.) & np.any([own(o) & s.inside(q + v * o) for o in (h_ + 6., h_ + 10., h_ + 14., -h_ - 6., -h_ - 10., -h_ - 14.)], 0)
            for a, e in runs(bare, 4): report(st, a, e, ', loose')
        for g in (1, -1):
            c1, c2 = C(g * (h + .8)), C(g * (h + 5.)); v = c2 - INK; t = np.clip(((c1 - INK) * v).sum(1) / np.maximum(1e-6, (v * v).sum(1)), 0, 1)      # a blend of ink and paint is the soft edge of the line
            on = seen & ~air(g * (h + .8)) & (F(c1, INK + v * t[:, None]) > 34) & (F(c2, C(g * (h + 8.))) < 16) & np.all([F(C(g * (h + o)), INK) > 40 for o in (.8, 1.8, 2.8, 3.8)], 0) & s.inside(Q + N * g * (h + 5.))      # the soft edge of something behind is no paint
            void = seen & air(g * (half + 1.)) & air(g * 3 * half) & ~air(g * (h + 5.)) & s.inside(Q + N * g * (h + 5.)); on |= void      # where nothing is painted no colour is asked (a brown wall lies between brown ink and skin like the soft edge of a line, and looks like skin in the shade): there it counts how wide the nothing is, at least as wide as the line. A dark coat from behind, its paint two points short of the ink, is seen by nobody
            for k, st in enumerate(S):
                w = slice(at[k], at[k + 1])
                if len(runs(on[w], 4)) == 0: continue
                gold = s.families(st['P']).get('gold', []) if st['P'] is not None else []; sewn = np.any([np.abs(c1[w] - x).max(-1) < 16 for x in gold], 0) if gold else np.zeros(n[k], bool)      # embroidery that runs along an edge
                own = lambda o: s.of(st, st['q'] + st['n'] * g * o); h_ = st['w'] / 2 * 1.25 + .9; ground = own(-h_ - 1.5)      # its own surface lies on the other side: then this is the ground behind it
                for a, e in runs(on[w] & ~sewn & ~ground & own(h_ + 5.) & ~own(h_ + .8), 4): report(st, a, e, '')

    def through(s, q):
        """Nobody can be looked through. Asked of the armhole from below the top of the shoulder to above the armpit (further down air between arm and body is right), and of the bones."""
        b, side = q['b'], q['side']; T = [st for st in s.S if st['b'] is b and st['side'] == side]; K = q.get('hole')
        if not T or K is None or len(K) < 4: return
        st = T[0]; cm = b.m1 / 100 * st['z']; J = [np.asarray(b.J[f'{side} {j}'][:2], float) for j in ('shoulder', 'elbow', 'wrist')]; frame = np.array([st['clip'] for st in s.S if st['b'] is b]); x0, y0 = frame[:, :2].min(0) + 2; x1, y1 = frame[:, 2:].max(0) - 2      # the frame of a looking-glass cuts the lady off, and the table stands below it: asked only where she could have been painted at all
        me = next((x for x in T if q['kind'] == 'coat' and x['P'] is not None and ('pulls' in x['names'] or 'contour' in x['names'] or x['hole'])), None); cloth = lambda p, joint: s.alpha(p) > 128 if me is None or joint != 'shoulder' else s.of(me, p)      # at the armhole of a coat the coat itself lies on both sides; between neck and hair, between chin and hand one sees the room
        def under(P):
            """On the body's side of the drawn shoulder, by more than half a centimetre. The armhole of a lifted arm touches the outline, and above it brown hair looks like brown cloth."""
            if len(q.get('line', ())) < 4: return np.ones(len(P), bool)      # also for a coat of which no stroke of its own is left: a far sleeve that goes back is bounded by the ONE line of shoulder and breast, and air above that line is the room
            L = np.array([dev(st, p) for p in q['line']]); D = np.gradient(L, axis=0); D /= np.maximum(1e-6, np.hypot(*D.T))[:, None]; near = lambda p: int(np.hypot(*(L - p).T).argmin()); out = lambda p: (lambda i: float(D[i][0] * (p - L[i])[1] - D[i][1] * (p - L[i])[0]))(near(p)); pit = max((dev(st, k) for k in (K[0], K[-1])), key=lambda p: float(np.hypot(*(L - p).T).min())); own = 1 if out(pit) > 0 else -1; return np.array([out(p) * own > .5 * cm for p in P])
        for joint, L, a, e, off in (('shoulder', K, .12, .75, (-1.2, -.4, .4, 1.2)), ('elbow', np.array(J), .10, .92, (0.,))):
            L = np.array([dev(st, p) for p in L]); x = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]
            if x[-1] < 12: continue
            t = np.arange(a * x[-1], e * x[-1]); P = np.stack([np.interp(t, x, L[:, i]) for i in (0, 1)], 1); d = np.gradient(P, axis=0); d /= np.maximum(1e-6, np.hypot(*d.T))[:, None]; n = np.stack([-d[:, 1], d[:, 0]], 1); there = lambda p: s.inside(p) & (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)
            air = np.any([(s.alpha(P + n * o * cm) < 100) & there(P + n * o * cm) & (joint != 'shoulder' or under(P + n * o * cm)) for o in off], 0); air &= np.all([np.any([cloth(P + n * g * o * cm, joint) for o in (2, 3, 4.5, 6, 8)], 0) for g in (1, -1)], 0)      # a hole has cloth on both sides; over the outline of the shoulder there is none on one of them
            for i, j in runs(air, 3):
                if j - i >= LIMIT['through_px']: s.say('through', st, joint, P[(i + j) // 2], j - i, cm, 'nothing is painted there', side=side)

    def hole(s, b, side, T):
        """From the elbow over the wrist into the palm: one skin (or glove) without an interruption that has no line round it."""
        st = next((t for t in T if t['heavy'] and t['P'] is not None and 'bare_arm_' in t['names']), None)                # only a bare arm or a glove goes on into the hand
        if st is None: return
        J = {j: dev(st, b.J[f'{side} {j}']) for j in ('elbow', 'wrist')}; cm = b.m1 / 100 * st['z']; v = J['wrist'] - J['elbow']; hand = unit(v)
        try: a_ = math.radians(b.hand_turn(side)); h_ = st['M'][:, :2] @ np.array([math.sin(a_), -math.cos(a_)]); hand = unit(h_)
        except Exception: pass
        K = [J['elbow'] + v * .30, J['wrist'], J['wrist'] + hand * 4. * cm]; q = np.concatenate([p + (e - p) * np.linspace(0, 1, max(2, int(np.hypot(*(e - p)))), endpoint=False)[:, None] for p, e in zip(K[:-1], K[1:])]); q = q[s.inside(q)]
        if len(q) < 12: return
        X = s.col(q); y, x = np.round(q[:, 1]).astype(int), np.round(q[:, 0]).astype(int); clear = s.A[y, x] < 128
        def surface(m):
            """Where along the way it is this material, in light, in shadow or on the soft edge between them (along such an edge the middle of the arm ran)."""
            C = np.array(s.families(st['P'])[m]); on = tones(X, C)
            for i in range(len(C)):
                for v in C[i + 1:] - C[i]: u = ((X - C[i]) @ v) / max(1e-6, float(v @ v)); on |= (np.abs(X - (C[i] + v * u[:, None])).max(1) < 7) & (u > 0) & (u < 1)
            return on
        M_ = {m: surface(m) for m in ('skin', 'glove') if m in st['P'] and m + '_' in st['P']}
        for m, own in [max(M_.items(), key=lambda q: int((q[1] & ~clear).sum()))] if M_ else ():                           # an arm is of one material: in the red light of one shot a glove looked like a hole in the skin
            own &= ~clear; ink = np.any([np.abs(X - i).max(-1) < 40 for i in s.inks(st['P'])], 0) & ~clear; other = ~own & ~ink
            if own.sum() < 12: continue
            lum = X.mean(-1); lined = lambda i: lum[max(0, i - 5):i + 5].min() < min(lum[max(0, i - 7)], lum[min(len(lum) - 1, i + 7)]) - 22      # a line of any colour: a fan with inks of its own
            for a, e in runs(other, LIMIT['hole_px']):
                if own[:a].sum() > 5 and own[e:].sum() > 5 and not ink[max(0, a - 5):a + 2].any() and not ink[e - 2:e + 5].any() and not lined(a) and not lined(e): s.say('hole', st, 'wrist', q[(a + e) // 2], e - a, cm, m)

    def bare_end(s, st, back, wide, cm):
        """The outline of a hand is open where the arm goes on. Between its two ends the paint must go on too: another colour behind that place, and no line between, is a cut end (the hand on the brow, laid over the bun that hides the arm). back: the way to the elbow."""
        q = st['q']; a, z = q[0], q[-1]
        if st['closed'] or min(st['seen'][:9].mean(), st['seen'][-9:].mean()) < .7 or not .35 * wide < np.hypot(*(z - a)) < 2.2 * wide: return
        if np.hypot(*np.diff(q, axis=0).T).sum() < 1.8 * np.hypot(*(z - a)): return                                      # it runs round nothing: a piece of the edge of a hand, the side of a thumb
        o = np.linspace(-2.2 * cm, 2.2 * cm, max(24, int(4.4 * cm))); G = (a + (z - a) * np.linspace(.15, .85, 9)[:, None])[:, None] + back * o[None, :, None]
        if not s.inside(G).all(): return
        X = s.col(G); X[s.alpha(G) < 128] = -99.; hand = X[:, o < -.7 * cm].reshape(-1, 3); hand = np.unique(np.round(hand / 12) * 12, axis=0); d = np.abs(X[:, :, None] - hand[None, None]).max(-1).min(-1) > 34; lum = X.mean(-1); n = 0
        for k in range(9):
            r = d[k, o > .8 * cm].mean() > .7; i = int(np.argmax(d[k])) if d[k].any() else 0; n += bool(r and lum[k, max(0, i - 3):i + 5].min() > min(np.median(lum[k, o < -.7 * cm]), np.median(lum[k, o > .8 * cm])) - 14)
        if n >= 6: s.say('cut', st, 'wrist', (a + z) / 2, float(np.hypot(*(z - a))), cm)

    def jog(s, st, far, cm):
        """A square step in one outline near the wrist: two corners the other way round, less than 1.2 cm apart, and the line goes on as before (the thumb began with a flat end behind a frill)."""
        q, l = st['q'], st['len']; at = lambda v: np.stack([np.interp(v, l, q[:, x]) for x in (0, 1)], -1); see = lambda v: np.interp(v, l, st['seen'].astype(float)) > .6; best = None
        for h in (.35, .5, .7, .9, 1.1):
            h_, r0, r1 = h * cm, max(1.2, .09 * cm), .7 * cm
            if h_ < 4: continue
            X = l[(far < 5.5 * cm) & (l > r1) & (l < l[-1] - h_ - r1)]; X = X[see(X - r1) & see(X) & see(X + h_) & see(X + h_ + r1)]
            if not len(X): continue
            d = [at(X - r0) - at(X - r1), at(X + h_ * .9) - at(X + h_ * .1), at(X + h_ + r1) - at(X + h_ + r0)]; a = [np.arctan2(v[:, 1], v[:, 0]) for v in d]; turn = lambda p, r: np.degrees((r - p + np.pi) % (2 * np.pi) - np.pi); t1, t2 = turn(a[0], a[1]), turn(a[1], a[2])
            r = max(2.5, .22 * cm); sharp = lambda Y: np.abs(turn(*(np.arctan2(v[:, 1], v[:, 0]) for v in (at(Y) - at(Y - r), at(Y + r) - at(Y))))); near_ = lambda Y: np.max([sharp(Y + k * r / 2) for k in (-1, 0, 1)], 0)      # a fingertip turns on a round of its own, a step on the spot
            on = (np.minimum(np.abs(t1), np.abs(t2)) > 58) & (t1 * t2 < 0) & (np.abs(turn(a[0], a[2])) < 32) & np.all([(near_(Y) > 74) & (near_(Y) < 126) for Y in (X, X + h_)], 0)      # measured: the step has corners of 88 to 111 degrees, a fingertip 38 to 63, the web of two fingers turns back by 160
            if on.any(): i = int(np.where(on, np.minimum(np.abs(t1), np.abs(t2)), 0).argmax()); best = (h_, at(X[i:i + 1] + h_ / 2)[0])
        if best: s.say('step', st, 'wrist', best[1], best[0], cm, by=st['names'][0] + ', in one line')

    def bite(s, st, others, up, cm):
        """The line of the arm is painted over at the joint, and the line of the hand has not begun yet: for a few points the outline has less than .55 of its width, or none. Where an arm goes under a gown the line does not come back: that is no hole. up: the way to the elbow."""
        if st['closed']: return
        for end in (0, -1):
            e = st['q'][end]
            for o in others if s.inside(e) else ():
                q = o['q']; L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; K = np.stack([np.interp(np.arange(0, L[-1], .5), L, q[:, x]) for x in (0, 1)], 1); d = np.hypot(*(K - e).T)
                if len(K) < 30 or d.min() > 1.6: continue                                                              # this end lies on the way of that line
                i = int(d.argmin()); R = K[max(0, i - 12):i + 28] if (K[min(i + 8, len(K) - 1)] - K[max(0, i - 8)]) @ up > 0 else K[max(0, i - 28):i + 13][::-1]      # from six points inside the hand to fourteen up the arm
                if len(R) < 12 or not s.inside(R).all(): continue
                v = np.gradient(R, axis=0); v /= np.maximum(1e-6, np.hypot(*v.T))[:, None]; n = np.stack([-v[:, 1], v[:, 0]], 1); wide = np.sum([np.abs(s.col(R + n * w) - st['ink']).max(-1) < 60 for w in np.arange(-2.5, 2.51, .25)], 0) * .25; wide = np.convolve(np.pad(wide, 1, 'edge'), np.ones(3) / 3, 'valid')
                m = float(np.median(wide[wide > 1.])) if (wide > 1.).sum() > 8 else 0.
                for a, z in runs(wide < .55 * m, 3):
                    if a and z < len(R) and min(wide[:a].max(), wide[z:].max()) > .8 * m and (z - a) * .5 < 12: s.say('bite', st, 'wrist', R[(a + z) // 2], (z - a) * .5, cm)

    def limb(s, b, side, T):
        k = side + ' arm'; J = {j: np.asarray(b.J[f'{side} {j}'], float)[:2] for j in ('shoulder', 'elbow', 'wrist')}; width = lambda t: float(np.hypot(*(lambda e: np.asarray(e[1], float)[:2] - np.asarray(e[0], float)[:2])(b.ends(k, t))))
        try: w = dict(shoulder=width(.35), elbow=width(1.), wrist=width(1.9))
        except Exception: return
        hand = None
        try: a_ = math.radians(b.hand_turn(side)); hand = np.array([math.sin(a_), -math.cos(a_)])
        except Exception: pass
        fore = unit(J['wrist'] - J['elbow']); bend = math.degrees(math.acos(float(np.clip(fore @ hand, -1, 1)))) if hand is not None else 0.
        for st in T:
            if st['names'][0] in SEWN: continue
            z, cm = st['z'], b.m1 / 100 * st['z']; q = st['q']; D = {j: dev(st, p) for j, p in J.items()}; dist = {j: np.hypot(*(q - p).T) for j, p in D.items()}; coat = st['names'][0] in ('contour', 'paint', 'paint_folded', 'behind', 'pulls', 'pulls_', 'fold', 'folds', 'forearm') and 3. * cm or 0.
            near = min(D, key=lambda j: float(dist[j].min())); W_ = {j: v * z + coat for j, v in w.items()}
            # ---- a closed end, a hook
            fu = unit(D['wrist'] - D['elbow']); past = (q - D['wrist']) @ fu > .35 * W_['wrist']; on = st['one'] & ~past if st['names'][0] in HAND else st['one']
            for a, e in runs(on, 5):
                K = q[a:e]; m = K[len(K) // 2]; long_ = float(st['len'][e - 1] - st['len'][a]); j = min(D, key=lambda x: float(np.hypot(*(m - D[x])))); W0 = W_[j]
                if long_ < .45 * W0 or np.hypot(*(m - D[j])) > 1.5 * W0: continue
                best = None
                for u, v in (('shoulder', 'elbow'), ('elbow', 'wrist')):
                    ax = D[v] - D[u]; l = float(np.hypot(*ax)); ax = ax / max(l, 1e-6); t = float((m - D[u]) @ ax) / max(l, 1e-6); o = abs(float((m - D[u]) @ np.array([-ax[1], ax[0]])))
                    if l < 1.1 * W0 or not -.2 < t < 1.2 or o > .9 * W0: continue
                    c = np.ptp(K @ np.array([-ax[1], ax[0]])), np.ptp(K @ ax); r = c[0] / max(1e-6, c[1])
                    if best is None or r < best[1]: best = (c[0], r)
                if best and best[0] > (LIMIT['across'] if j != 'wrist' or bend < 55 else .85) * W0 and best[1] > 1.6 and st['heavy'] and not fine_(st, a, e) and not (j == 'shoulder' and st.get('hole')) and not st['round'] and st['names'][0] not in ('pulls', 'pulls_', 'fold', 'folds', 'crease'): s.say('end', st, j, m, long_, cm); continue
                g = K[::max(1, len(K) // 24)]; v = np.diff(g, axis=0); a_ = np.degrees(np.arctan2(v[:, 1], v[:, 0])); turn = np.abs((np.diff(a_) + 180) % 360 - 180); size = np.ptp(K, axis=0)
                if len(turn) and 40 < turn.sum() and np.abs(((np.diff(a_) + 180) % 360 - 180).sum()) > LIMIT['hook'] and size.max() < 1.2 * W0 and size.min() > .16 * W0 and st['names'][0] in FOLDS: s.say('hook', st, j, m, long_, cm)
        # ---- the wrist: arm and hand must be one outline
        bare_ = any('bare_arm_' in st['names'] for st in T); W0_ = w['wrist'] * T[0]['z']
        L = [st for st in T if st['heavy'] and st['names'][0] in ARM | HAND and st['names'][0] not in ('fold', 'pulls', 'pulls_', 'folds', 'crease', 'finger', 'thumb', 'piece', 'lay')]
        for st in L:
            if st['names'][0] not in HAND | {'bare_arm_'}: continue                                                    # a sleeve ends at its cuff
            z, cm = st['z'], b.m1 / 100 * st['z']; Wp = dev(st, J['wrist']); q = st['q']; far = np.hypot(*(q - Wp).T); others = [o for o in L if o is not st and o['seen'].any()]
            for i, taper, way in ((0, st['a'], 1), (len(q) - 1, st['e'], -1)):
                others = [o for o in L if o is not st and o['seen'].any() and np.abs(o['ink'] - st['ink']).max() < 8]      # one skin has one ink: a sleeve that ends at its cuff meets no hand
                if st['closed'] or taper > .06 or st['seen'][:9 if way > 0 else None][-9 if way < 0 else None:].mean() < .7 or far[i] > min(9 * cm, float(np.hypot(*(q[i] - dev(st, J['elbow']))))) or not others: continue      # nearer to the elbow it is the crook of the arm, no wrist
                O = np.concatenate([o['q'][o['seen']] for o in others]); d = np.hypot(*(O - q[i]).T); g = float(d.min())
                near_ = min(beside(o['q'], q[i]) for o in others)                               # the other line goes on beneath the paint: only its visible part ends here
                if max(LIMIT['step_px'], .15 * cm, 1.35 * st['w'] if cm < 5 else 0) < g < 1.1 * cm and near_ > .8: s.say('step', st, 'wrist', q[i], g, cm)
            s.jog(st, far, cm); st['names'][0] in HAND and s.bite(st, [o for o in L if o is not st and np.abs(o['ink'] - st['ink']).max() < 8], unit(dev(st, J['elbow']) - Wp), cm)
            if bare_ and st['names'][0] in HAND: s.bare_end(st, unit(dev(st, J['elbow']) - Wp), W0_, cm)
            if st['names'][0] in HAND:                                                                                 # beyond the wrist the root of the thumb makes a corner of its own
                fore_ = unit(dev(st, J['wrist']) - dev(st, J['elbow'])); l = st['len']; r0, r1 = .25 * cm, 1.05 * cm; at = lambda v: np.stack([np.interp(v, l, q[:, x]) for x in (0, 1)], -1); see = lambda v: np.interp(v, l, st['seen'].astype(float)) > .6; X = l[(far < 3.0 * cm) & st['seen'] & ((q - Wp) @ fore_ < 1.0 * cm)]; X = X[see(X - r1) & see(X + r1) & see(X - r1 / 2) & see(X + r1 / 2)]; X = X[(X > r1 * 1.1) & (X < l[-1] - r1 * 1.1)]
                if len(X):
                    u, v = at(X - r0) - at(X - r1), at(X + r1) - at(X + r0); t = np.degrees(np.arccos(np.clip((u * v).sum(1) / np.maximum(1e-6, np.hypot(*u.T) * np.hypot(*v.T)), -1, 1))); i = int(t.argmax())
                    if LIMIT['corner'] + .9 * min(bend, 90) < t[i] < 150: s.say('corner', st, 'wrist', at(X[i]), t[i], 1.)
            for o in others:
                if id(o) < id(st): continue
                on = st['seen'] & (far < 5 * cm); K = q[on]
                if len(K) < 6: continue
                D_ = np.hypot(K[:, None, 0] - o['q'][None, :, 0], K[:, None, 1] - o['q'][None, :, 1]); i = D_.argmin(1); g = D_[np.arange(len(K)), i]; par = np.abs((st['d'][on] * o['d'][i]).sum(1)) > .93; two = (g > LIMIT['double_px'][0]) & (g < LIMIT['double_px'][1]) & par & o['seen'][i] & (i > 0) & (i < len(o['q']) - 1)
                for a, e in runs(two, 5):
                    l = float(np.hypot(*np.diff(K[a:e], axis=0).T).sum())
                    if l > 2.0 * cm: s.say('double', st, 'wrist', K[(a + e) // 2], l, cm)
        # ---- a hair of light between two shadows
        try: A, B = b.limb(k, .15, 2.0, off=.022, n=24); arm = np.concatenate([A, B[::-1]])
        except Exception: return
        st = T[0]; z, cm = st['z'], b.m1 / 100 * st['z']; P = st['P']
        for m in ('skin', 'glove', 'coat', 'dress') if P is not None else ():
            if m not in P or m + '2' not in P: continue
            lit, sh = _rgb(P[m]), _rgb(P[m + '2']); v = lit - sh
            if np.abs(v).max() < 30: continue                                                                          # two dark tones 22 steps apart: nobody sees a hair between them, but their soft edge looks like one
            for j, r in (('wrist', 4.5), ('elbow', 7.)):
                x, y = dev(st, J[j]); r = int(r * cm); x0, y0, x1, y1 = (int(np.clip(a, 0, n)) for a, n in ((x - r, s.W), (y - r, s.H), (x + r, s.W), (y + r, s.H)))
                if x1 - x0 < 12 or y1 - y0 < 12: continue
                Z = s.im[y0:y1, x0:x1].astype(np.float32); dark = (np.abs(Z - sh).max(-1) < 9).astype(np.uint8)
                if not dark.any(): continue
                t = ((Z - sh) @ v) / (v @ v); on_ = (np.abs(Z - (sh + v * t[..., None])).max(-1) < 12) & (t > .12) & (t < 1.1); thin = (cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) > 0) & (dark == 0) & on_
                on_arm = np.zeros(dark.shape, np.uint8); cv2.fillPoly(on_arm, [np.round(np.array([dev(st, p) for p in arm]) - (x0, y0)).astype(np.int32)], 1); j == 'wrist' and cv2.circle(on_arm, (int(x - x0), int(y - y0)), int(4.5 * cm), 1, -1); thin &= (on_arm > 0) & (cv2.erode((s.A[y0:y1, x0:x1] > 250).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0)      # the soft outer edge of the figure is no hair between two shadows
                if s.glow is not None: thin &= ~s.glow[y0:y1, x0:x1]
                sh_ = lambda x, y: np.roll(dark, (y, x), (0, 1)); thin &= np.any([(sh_(*a) | sh_(*[k * 2 // 1 for k in a])) & (sh_(-a[0], -a[1]) | sh_(-a[0] * 2, -a[1] * 2)) for a in ((2, 0), (0, 2), (2, 2), (2, -2))], 0)      # the shadow lies on both sides of it
                try: thin &= cv2.dilate((np.abs(Z - _rgb(P[m + '_'])).max(-1) < 26).astype(np.uint8), np.ones((5, 5), np.uint8)) == 0      # and no line beside it: else it is a finger, a fold
                except Exception: pass
                n, Q, sta, ce = cv2.connectedComponentsWithStats(cv2.dilate(thin.astype(np.uint8), np.ones((3, 3), np.uint8)), connectivity=8)      # a dashed hair is one hair
                for i in range(1, n):
                    l = float(np.hypot(sta[i, 2] - 2, sta[i, 3] - 2)); k = int((thin & (Q == i)).sum())
                    if l >= LIMIT['light_px'] and k / l < 2.2 and k > .4 * l: s.say('light', st, j, (x0 + ce[i][0], y0 + ce[i][1]), l, cm, m); s.found[-1]['box'] = [float(v) for v in (x0 + sta[i, 0] + 1, y0 + sta[i, 1] + 1, x0 + sta[i, 0] + sta[i, 2] - 1, y0 + sta[i, 1] + sta[i, 3] - 1)]


def verdict(im, S, wrong=None):
    """What look.py asks of one picture. im: the drawing as red, green, blue, alpha, without a ground; S: the lines that the Ear noted. Two faults of the same kind at the same joint are one, the longest."""
    arms = {(str(getattr(q['b'], 'who', '?')), q['side']) for q in S if q['side']}; W = {}
    if wrong or not arms: return {'pass': None, 'asked': 0, 'found': [], 'near': [], 'missing': f'the ear went wrong: {wrong}' if wrong else 'no arm was drawn with the shared functions'}
    f_ = 1920 / im.shape[1]
    for f in Picture(im, S).look():
        (x, y), l = f.pop('at'), f.pop('px'); f.pop('box', None); x, y = x * f_, y * f_; l = round(l if f['kind'] == 'corner' else l * f_, 1); k = (f['who'], f['joint'], f['kind'])
        if 0 <= x < 1920 and 0 <= y < 1080 and (k not in W or l > W[k]['length']): W[k] = dict(f, x=round(x), y=round(y), length=l, what=f"{f['joint']}: {f['kind']}, {l:.0f} {'degrees' if f['kind'] == 'corner' else 'points'} at {x:.0f},{y:.0f} ({f['by']})")
    L = sorted(W.values(), key=lambda w: -w['length']); sure = lambda w: w['length'] >= SURE[w['kind']]
    return {'pass': not any(map(sure, L)), 'asked': len(arms), 'limit': dict(longer_than=SURE, **LIMIT), 'found': [w for w in L if sure(w)], 'near': [w for w in L if not sure(w)]}


def planted(kind, side):
    """A fault that somebody could draw tomorrow, put into a clean picture through the pen itself."""
    import pen
    done = set()

    def more(s, c, d, K, w, colour, **k):      # one line more, drawn and noted like its neighbour
        K = np.asarray(K, float); s.was(c, [(*p, 0) for p in K], w, colour, .02, .02); q = np.asarray(pen.line([(*p, 0) for p in K]), float)[:, :2]; M = d['M']; s.S.append(dict(d, q=q @ M[:, :2].T + M[:, 2], gone=np.zeros(len(q), bool), closed=False, a=.02, e=.02, **k))

    def plant(s, c, d, P, w, colour):
        b, n = d['b'], d['names'][0]
        if d['side'] != side or b is None: return P
        cm = b.m1 / 100; arm = side + ' arm'; R0 = lambda P: [(float(p[0]), float(p[1]), int(p[2]) if len(p) > 2 else 0) for p in P]
        if kind == 'end' and n in ('outline', 'draw') and d['heavy']: A, B = b.limb(arm, 1.84, 1.92, n=2); more(s, c, d, [A[1] * (1 - v) + B[1] * v for v in (.03, .35, .65, .97)], w, colour)
        if kind == 'double' and n in ('outline', 'draw') and d['heavy'] and not d['closed'] and 'x' not in done: done.add('x'); q = d['q']; back = lambda p: np.linalg.solve(d['M'][:, :2], np.asarray(p, float) - d['M'][:, 2]); v = np.gradient(q, axis=0); v /= np.maximum(1e-6, np.hypot(*v.T))[:, None]; more(s, c, d, [back(p) for p in (q + np.stack([-v[:, 1], v[:, 0]], 1) * 4.5)[::6]], w, colour)
        if kind == 'hole' and n == 'bare_arm_' and d['heavy'] and 'x' not in done:      # a stripe of something green across the forearm, without a line
            import skia
            done.add('x'); A, B = b.limb(arm, 1.50, 1.66, n=2); k = skia.Paint(Color=skia.ColorSetARGB(255, 60, 120, 70)); q = skia.Path().addPoly([skia.Point(*map(float, np.asarray(p, float)[:2])) for p in (A[0] * .9 + B[0] * .1, A[-1] * .9 + B[-1] * .1, A[-1] * .1 + B[-1] * .9, A[0] * .1 + B[0] * .9)], True); c.drawPath(q, k)
        if kind == 'step' and n in ('outline', 'draw') and d['heavy'] and not d['closed']: v = unit(np.asarray(b.J[side + ' wrist'], float)[:2] - np.asarray(b.J[side + ' elbow'], float)[:2]) * .75 * cm; P = [(x - v[1], y + v[0], k) for x, y, k in R0(P)]; d['q'] = d['q'] + d['M'][:, :2] @ np.array([-v[1], v[0]])      # three quarters of a centimetre beside the arm
        if kind in ('gap', 'hair') and n == 'contour' and d['heavy']: far = cm if kind == 'gap' else (d['w'] / 2 + 1.8) / d['z']; X = np.concatenate([np.linspace(b.J[f'{side} {u}'][:2], b.J[f'{side} {v}'][:2], 40) for u, v in (('shoulder', 'elbow'), ('elbow', 'wrist'))]); off = lambda p: np.asarray(p, float) + unit(np.asarray(p, float) - X[int(np.hypot(*(X - np.asarray(p, float)).T).argmin())]) * far; P = [(*off((x, y)), k) for x, y, k in R0(P)]; M = d['M']; d['q'] = np.array([M[:, :2] @ off(np.linalg.solve(M[:, :2], p - M[:, 2])) + M[:, 2] for p in d['q']])
        if kind == 'hook' and n in FOLDS and 'pulls' in d['names'] and 'x' not in done: done.add('x'); E = (np.asarray(b.J[side + ' elbow'], float)[:2] + np.asarray(b.J[side + ' wrist'], float)[:2]) / 2; r = .34 * float(np.hypot(*(lambda e: np.asarray(e[1], float)[:2] - np.asarray(e[0], float)[:2])(b.ends(arm, 1.)))); more(s, c, d, [E + r * np.array([math.cos(math.radians(a)), 1.4 * math.sin(math.radians(a))]) for a in range(200, 431, 23)], w, colour, names=['fold'] + d['names'], heavy=False)
        return P
    return plant


# kind, and places for it in kit/demo_people.py, the next one if somebody has posed the first anew
PLANTED = (('hole', ('lady, three-quarter view', 'left'), ('lady, a gesture', 'left')), ('end', ('lady, sitting', 'left'), ('lady, three-quarter view', 'left')), ('step', ('lady, three-quarter view', 'left'), ('lady, sitting', 'left')), ('double', ('lady, three-quarter view', 'left'), ('lady, a gesture', 'left')),
           ('gap', ('gentleman, sitting', 'left'), ('gentleman, a gesture', 'left')), ('hook', ('gentleman, sitting', 'right'), ('gentleman, three-quarter view', 'left')))
QUIET = 'gentleman, from behind', 'right', ['#23402f', '#17291f', '#101c16', '#090f0c']      # a right arm in a dark coat, and its paint ends a hair before the ink. Such a coat stood in a film, the ruler cried, and nobody could see anything. He stands here as he stood there (answer=0)
NEARER = 2.4          # a figure from head to foot hides small faults: the proof looks at one arm, so many times as large, the way a closer shot shows it


def nearer(n, side, k=NEARER):
    """A picture of the demo, enlarged round one elbow."""
    import demo_people as D
    x, y = map(float, D.body_of(n).J[side + ' elbow'][:2])
    def paint(c): c.translate(960 - k * x, 540 - k * y); c.scale(k, k); D.PICTURES[n](c)
    return paint


def proof():
    """Does it find what is wrong, and does it keep quiet where nothing is? Every fault is put into a clean picture through the pen itself."""
    import look; me = sys.modules.get('seamcheck') or __import__('seamcheck')
    bad, seen = 0, {}; ask = lambda n, side: look.ask(n, nearer(n, side), ('seams',))[0]['seams']; say = lambda F: ', '.join(f"{f['kind']} {f['joint']} {f['length']:.0f}" for f in F)
    for kind, *places in PLANTED:
        for n, side in places:
            if (n, side) not in seen: q = seen[n, side] = ask(n, side); ok = q['pass'] is True; bad += not ok; print(f"{'right ' if ok else 'ALARM '}  {n}, {side} arm: nothing planted, {'nothing found' if ok else say(q['found'])}", flush=True)
            before = {(f['kind'], f['joint']) for f in seen[n, side]['found']}; me.Ear.plant = planted(kind, side)
            try: F = [f for f in ask(n, side)['found'] if f['joint'].startswith(side) and (f['kind'], f['joint']) not in before]
            finally: me.Ear.plant = None
            print(f"{'found ' if F else 'not at'}  {n}, {side} arm: {kind}, planted  [{say(F)}]", flush=True)
            if F: break
        else: bad += 1; print(f'MISSED  {kind}, planted')
    import demo_people as D; n, side, dark = QUIET; was, stood = D.COLOURS['gentleman'], D.POSES[n]; D.COLOURS['gentleman'] = dict(was, coat=dark, collar=dark); D.POSES[n] = stood[0], {**stood[1], 'answer': 0}, stood[2]; me.Ear.plant = planted('hair', side)
    try: F = [f for k in (1., NEARER) for f in look.ask(n, nearer(n, side, k), ('seams',))[0]['seams']['found']]
    finally: me.Ear.plant = None; D.COLOURS['gentleman'], D.POSES[n] = was, stood
    bad += bool(F); print(f"{'quiet ' if not F else 'ALARM '}  {n}, {side} arm in a dark coat: its paint ends a hair before the ink  {say(F)}")
    print('PROOF OK' if not bad else f'PROOF FAILED: {bad} wrong'); return 1 if bad else 0


if __name__ == '__main__': import look; sys.exit(look.one(('seams',), proof, __doc__))
