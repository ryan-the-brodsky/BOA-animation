#!/usr/bin/env python3
"""hand_over.py: hands the film over to the line of the main plugin (scripts/line.py), in the plugin's own words. No rule stands here and none is copied: only what this film knows about itself.

  hand_over.py [ID ...] [movie=FILE] [all]     writes into FILM: about.json, shots.csv, line.json, register/ID.json, joints.json, and a copy of the joined film. Three shots at once, and only what has changed; all: everything anew
  hand_over.py show ID ...                     what is written about these shots, in words
  hand_over.py draw OUT.jpg ID ... | ID_PIC    the same, drawn into the pictures of the film: to look at once before anybody is asked
  hand_over.py ask [without=114,117]           chooses which arms, hands and necks the checkers of the plugin are asked about, every drawing once -> FILM/out/swarm
  hand_over.py took                            after a round with checkers: what they have really looked at -> FILM/looked.json, which coverage.py reads
  Then:  cel line round . free                 the programs of the line; without `free` its checkers are asked, too

Where it comes from: times, words and scenes from the table (cut.py); a portrait's chin, eyes, throat from its M and neckfit.py; a posed body's joints from its pose file; hands from the kit that draws them; who is in a whole drawing from cast/who_is_in.json; how large and how much of somebody one sees from the camera
that draws in names (coverage.py). From style.json: "voices" (who speaks with the letter of a line), "same" (one person under two names), "also" (whose voice comes out of somebody who is drawn under another name), "looks" {"lady": "a green gown, brown hair pinned up"} (what a checker is told). What is meant and could
look like a fault, for the judge: about.json, "special": ["the paper figures have no faces"].
A joined film is older than its table: the lengths of its shots are those of the moment at which it was joined (reel.py writes them down); a shot whose drawings have changed since is named as `newer`, because the line looks at the film file."""
import csv, glob, hashlib, json, math, os, re, subprocess, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = LINE = where.film()
import cv2, numpy as np
FPS = 24; KEPT = LINE + '/out/line/kept'
AT_ONCE, VERSION = 3, 13                                         # drawing jobs side by side; a new version of what is written opens every shot again
# ---- the finished film ----------------------------------------------------------------------------------------------------------
def movie(W=()):
    """The newest joined film."""
    if given := next((w[6:] for w in W if w.startswith('movie=')), None): return os.path.abspath(given)
    F = [f for f in glob.glob(FILM + '/out/*.mp4') if os.path.exists(f[:-4] + '-open.json')]
    if not F: sys.exit(f'CANNOT RUN: there is no joined film in {FILM}/out. cel reel proof {FILM}/out/film.mp4')
    return max(F, key=os.path.getmtime)


def own_copy(f):
    """The film may be joined anew while the line looks at it: the line gets a copy of its own (on this disk a clone, it costs neither time nor space), and only of a file that is finished"""
    c = LINE + '/film.mp4'; mark = lambda: (os.stat(f).st_size, int(os.stat(f).st_mtime)); kept = LINE + '/out/line/copy.json'; old = json.load(open(kept)) if os.path.exists(kept) and os.path.exists(c) else {}
    for _ in range(90):
        if [os.path.basename(f), *mark()] == old.get('film'): return c
        a = mark(); time.sleep(3)
        if a == mark() and frames(f) > 0:
            os.makedirs(LINE + '/out/line', exist_ok=True); subprocess.run(['cp', '-c', f, c + '.new'], capture_output=True).returncode and subprocess.run(['cp', f, c + '.new'], check=True); os.replace(c + '.new', c); json.dump({'film': [os.path.basename(f), *a]}, open(kept, 'w')); return c
    sys.exit(f'CANNOT RUN: {f} is being written and does not come to an end')


def frames(f): r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().strip(','); return int(r or 0)


def lengths(f):
    """{shot: pictures in this film file}: reel.py has written it down when it joined them. The table changes every hour, a film that was joined does not."""
    n = json.load(open(os.path.splitext(f)[0] + '-open.json')).get('n') or {}; total = frames(f)
    if abs(sum(n.values()) - total) > 1: sys.exit(f'CANNOT RUN: {os.path.basename(f)} has {total} pictures, its list {sum(n.values())}. Join the film again: cel reel proof {f}')
    return n


# ---- what the table says ----------------------------------------------------------------------------------------------------------
def scenes():
    """{'1': '1-a-marriage'}: the first words of each scene file"""
    out = {}
    for f in sorted(glob.glob(FILM + '/scene*.py')): t = re.search(r'"""(.*?)[.:"]', open(f, encoding='utf-8').read(), re.S); n = re.search(r'scene(\w+)\.py', f)[1]; out[n] = f'{n}-' + '-'.join(re.findall(r'[a-z0-9]+', (t[1] if t else 'scene').lower())[:4])
    return out


def rooms_of(id):
    """(the real place, the painted view of it) of a shot: place('salon', 'window_left') is one view of the salon"""
    import cutfit, coverage as V, cut as M
    for w in cutfit.seen(id)['walls']: a, v = w.split(' ', 1); return f"{a}-{v.split('_')[0]}", f'{a}-{v}'
    names = [V.closure(Q['src']).get('name') for Q in M.table(id).layers if Q['kind'] == 'ground']; return next(((f'idea-{n}',) * 2 for n in names if isinstance(n, str)), ('', ''))


def words_of(id):
    import cut as M; who = M.STYLE.get('voices', {}); L = []
    for l, at in M.CUTS[id]['lines']:
        k = M.LINES[l]['who']
        if k not in who: sys.exit(f'CANNOT RUN: nobody has said who speaks with the letter {k}: style.json, "voices"')
        L.append((who[k], M.LINES[l]['text']))
    return L


# ---- the outline of every hand --------------------------------------------------------------------------------------------------------
class Outline(tuple):
    """Where a hand lies on the canvas, and the hand itself: when it has been drawn, its `all` is its outline"""


def watch():
    """coverage.Watch, and every hand keeps its outline, its wrist (the palm is a row from one side of the wrist round the hand to the other) and the tips of its fingers"""
    import coverage as V, hands as HA
    class Shapes(V.Watch):
        def __enter__(s):
            super().__enter__(); me, s.kit = s, (HA.Hand.body, HA.Hand.finger, HA.Hand.thumb)
            def enter(h):
                me.old[3](h); h.wrist_, h.tips_, h.roots_, h.thumb_ = None, [], [], False
                if not me.deep: m = h.c.getTotalMatrix(); q = Outline(round(x, 3) for x in (m.getScaleX(), m.getSkewX(), m.getTranslateX(), m.getSkewY(), m.getScaleY(), m.getTranslateY())); q.hand = h; me.hands.append(q)
                return h
            def body(h, R, *a, **k): r = HA.row(R); h.wrist_ = np.mean([r[0][:2], r[-1][:2]], 0) if getattr(h, 'wrist_', None) is None else h.wrist_; return me.kit[0](h, R, *a, **k)
            def finger(h, J, *a, **k): getattr(h, 'thumb_', True) or (h.tips_.append(HA.pts(J)[-1]), h.roots_.append(HA.pts(J)[0])); return me.kit[1](h, J, *a, **k)
            def thumb(h, *a, **k):
                was, h.thumb_ = getattr(h, 'thumb_', False), True
                try: return me.kit[2](h, *a, **k)
                finally: h.thumb_ = was
            s.H.__enter__, s.H.body, s.H.finger, s.H.thumb = enter, body, finger, thumb; return s
        def __exit__(s, *a): s.H.body, s.H.finger, s.H.thumb = s.kit; super().__exit__(*a)
    return Shapes()


def painted(hh, A, shape):
    """The points of the picture that this hand covers; None if it was not drawn with the class Hand"""
    import skia
    h = getattr(hh, 'hand', None)
    if h is None or h.all.isEmpty(): return None
    s = skia.Surface(shape[1], shape[0]); c = s.getCanvas(); c.clear(0); c.concat(skia.Matrix.MakeAll(*map(float, A[0]), *map(float, A[1]), 0, 0, 1)); c.concat(skia.Matrix.MakeAll(*hh, 0, 0, 1)); c.drawPath(h.all, skia.Paint(Color=0xffffffff)); return s.toarray()[..., 3] > 127


# ---- who is where on one picture ----------------------------------------------------------------------------------------------------
def same(n): import cut as M; return M.STYLE.get('same', {}).get(n, n)


def person_of(Q, st, T_):
    """The name of whoever a portrait shows: tim_wet is Tim (style.json, "same")"""
    import coverage as V; w = V.row(V.source(Q)[0], st, T_); n = next(iter(w)) if w and len(w) == 1 else Q['who']; return same(n)


def over_name(Q): import coverage as V; return V.source(Q)[0]
def box_of(m, k): ys, xs = np.nonzero(m); return [int(xs.min() * k), int(ys.min() * k), int((xs.max() + 1) * k), int((ys.max() + 1) * k)] if len(xs) else None


def people(cam, t, T_):
    """{who: {'box', 'hair_top', 'chin', 'right', 'left', 'seen', 'share', 'by', 'covered', 'touches', 'how'}} on picture t, in points of a picture 1920 wide"""
    import coverage as V, labels as L, cut as M
    K, own, D = cam.names(t); k = 1 / V.SIZE; H, W = K.shape; out = {}; pt = lambda p: [round(float(p[0]) * k, 1), round(float(p[1]) * k, 1)]; over = {i: V.source(Q)[0] for i, Q, *_ in D}
    def under(a, z, r): m = np.zeros((H, W), np.uint8); p = lambda v: tuple(int(np.clip(x, -4000, 4000)) for x in v); cv2.line(m, p(a), p(z), 1, max(1, int(2 * r))); return m > 0
    def put(who, i, mine, face=None, **q):
        """mine: everything of this person before anything else is laid over it"""
        see = mine & (own == i); n = int(mine.sum()); q['blur'] = float(M._v(T_layers[i].get('blur', 0), t) or 0)
        if not n: return
        old = out.get(who); who = who if old is None else next(f'{who}+{j}' for j in range(2, 99) if f'{who}+{j}' not in out)
        hid = {over[j]: round(float((own[mine] == j).mean()), 3) for j in np.unique(own[mine]) if j != i and j in over}; tch = []
        if face is not None and face.sum() > 60:                # whose edge lies just on the face?
            for j in np.unique(own[face]):
                s = float((own[face] == j).mean())
                if j != i and j in over and .002 < s < .10: tch.append({'what': over[j], 'share': round(s, 4), 'at': t, 'weight': 1})
        out[who] = dict(box=box_of(see if see.any() else mine, k), share=round(float(see.sum() / n), 3), area=int(see.sum() * k * k), covered={a: v for a, v in hid.items() if v > .04}, touches=tch, by=over[i], **q)
    import neckfit as NF; T_layers = cam.T.layers
    dress = lambda Q, st: ' '.join([over_name(Q), *(f'{a}={round(v, 2) if isinstance(v, float) else v}' for a, v in sorted(st.items()) if a not in NF.ACT and isinstance(v, (int, float, str, bool)))])
    for i, Q, src, A, got, hands, w in D:
        if w is None: continue
        if Q['kind'] != 'figure':                               # a sheet that somebody has painted by hand: the cup that is put down, a miniature
            name, st, of = V.source(Q); skin = w == L.N['skin']; r_ = V.row(name, st, T_, of) or {}
            if r_ and skin.sum() > 60: whole({a: list(p) for a, p in r_.items()}, i, skin | (w == L.N['face']) | (w == L.N['hair']) | (w == L.N['eye']), skin, w, pt, put, None, V, L, hands, A, own == i)
            continue
        on = w > 0; st = {a: M._v(v, t) for a, v in Q['state'].items()}
        if not on.any(): continue
        name = over[i]; skin = w == L.N['skin']; r_ = V.row(name, st, T_, V.source(Q)[2]) or {}
        if got:                                                 # posed bodies: every joint is known
            P = V.bodies_on(cam, Q, src, A, t, got); near = {}
            for b, m in got:
                try: J, who = b.J, same(b.who)
                except AttributeError: continue
                to = V.onto(cam, Q, src, A, t); at = V.through(A, m) if m is not None else lambda p, b=b: to((1920 - p[0] if b.mirror else p[0]) - 960, p[1] - 540); mine = np.zeros((H, W), bool)
                for q in [q for q in P if q[0] == b.who]: mine |= under(*q[2], q[3])
                k_ = V.far(at((0, 0)), at((100, 0))) / 100; met = lambda n: k_ * float(b.metre(b.J3[n]))
                for a, z, r in (('neck', 'hips middle', .20), ('left hip', 'left knee', .11), ('right hip', 'right knee', .11), ('left knee', 'left ankle', .09), ('right knee', 'right ankle', .09)): mine |= under(at(J[a]), at(J[z]), r * met(a))
                mine &= on; h = b.d['film_head']; c_ = b.flip(np.array(h['chin'][:2], float) + b.m); crown = b.flip(np.array(h['crown'][:2], float) + b.m); turn = abs(float(b.d['head']['right'])); arms = {}
                for x in ('right', 'left'):
                    a = {j: at(J[f'{x} {n}']) for j, n in (('shoulder', 'shoulder'), ('elbow', 'elbow'), ('wrist', 'wrist'))}; a['tips'] = at(J.get(f'{x} middle 3', J[f'{x} wrist'])); inside = any(0 < a[j][0] < W and 0 < a[j][1] < H for j in ('elbow', 'wrist'))
                    arm = under(a['elbow'], a['wrist'], .05 * met(f'{x} wrist')) | under(a['wrist'], a['tips'], .05 * met(f'{x} wrist')) if inside else None; seen = arm is not None and (arm & (own == i)).sum() > .30 * max(1, arm.sum())
                    palm = under(a['wrist'], a['tips'], .045 * met(f'{x} wrist')) if seen else None
                    if seen and palm.any(): bare = (palm & skin).sum() / max(1, palm.sum()); glove = any(V.far(V.through(A, hh)((0, -60)), (a['wrist'] + a['tips']) / 2) < 1.5 * V.far(a['wrist'], a['tips']) for hh in hands) and (palm & (w == L.N['cloth'])).sum() > .6 * palm.sum(); seen = bare > .22 or glove      # several people in one drawing: somebody else may stand before this hand, and only its colour tells. A hand below the edge of the picture tells nothing, and its elbow is still to be seen
                    arms[x] = {j: pt(v) for j, v in a.items()} if seen else None
                put(who, i, mine, skin & under(at(b.foot), at(b.top), .40 * V.far(at(b.foot), at(b.top))), how='posed', hair_top=pt(at(crown)), chin=pt(at(c_)), **arms, seen='back' if turn > 95 else 'side' if turn > 60 else 'front', shoulders={f'{x} shoulder': pt(at(J[f'{x} shoulder'])) for x in ('right', 'left')},
                    whole=all(0 < at(J[f'{x} ankle'])[1] < H for x in ('right', 'left')))
            more = {a: p for a, p in r_.items() if a not in {same(b.who) for b, _ in got if hasattr(b, 'who')}}
            if more: whole(more, i, on, skin, w, pt, put, V.onto(cam, Q, src, A, t), V, L, (), A, own == i)
            continue
        h = V.portrait(cam, Q, src, A, t) if not any(isinstance(p, dict) and 'face' in p for p in r_.values()) else None
        if h:
            face, neck, (c, e, E, man) = h; to = V.onto(cam, Q, src, A, t); who = person_of(Q, st, T_); hair = np.argwhere((w == L.N['hair']) & cv2.dilate(face.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)); top = to(0, -98); top = (top[0], min(top[1], hair[:, 0].min())) if len(hair) else top; q = {}
            if neck_ := throat(Q, st): q = {'neck_l': pt(min((to(*p) for p in neck_[:2]), key=lambda p: p[0])), 'neck_r': pt(max((to(*p) for p in neck_[:2]), key=lambda p: p[0]))}
            q['dress'] = dress(Q, st); arms = {'right': None, 'left': None}; sides = [p.split()[0] for p in r_.get(who, ()) if p.endswith('hand')]
            for x, hh in zip(sides, hands): arms[x] = grip_of(hh, A, on, w, L, pt, own == i)
            put(who, i, on, skin & face, how='portrait', hair_top=pt(top), chin=pt(to(*c)), **arms, seen={'side': 'side', 'back': 'back'}.get(Q['view'], 'front'), whole=False, neckline='open' if not man else None, **q); continue
        whole(r_, i, on, skin, w, pt, put, V.onto(cam, Q, src, A, t), V, L, hands, A, own == i)
        if not r_: put(name if isinstance(Q['who'], str) else '?', i, on, how='nobody has said who it is', hair_top=None, chin=None, right=None, left=None, seen='front', whole=False, unknown=True)
    return out


def grip_of(hh, A, on, w, L, pt, see=None):
    """Wrist and finger tips of one hand of the kit on the picture. The kit knows both; a hand without a palm of its own (fingers round a glass) begins where its outline borders on the cuff. None: something else lies over it"""
    import coverage as V
    f, h = V.through(A, hh), getattr(hh, 'hand', None); m = painted(hh, A, on.shape); m = m & on if m is not None else None
    if see is not None and m is not None and m.any() and (m & see).sum() < .35 * m.sum(): return None
    r = f(h.wrist_) if h is not None and h.wrist_ is not None else None; T = np.array([f(q) for q in h.tips_]) if h is not None and h.tips_ else None; j = None
    if r is None and T is not None and m is not None and m.sum() > 40:      # fingers round a glass: the painted hand they belong to, and of that the end that is farthest from their tips
        n, lab = cv2.connectedComponents(cv2.dilate(((w == L.N['skin']) & on).astype(np.uint8), np.ones((3, 3), np.uint8))); k = np.bincount(lab[m], minlength=n); k[0] = 0
        if k.max() > 0: xy = np.argwhere(lab == int(k.argmax()))[:, ::-1]; v = xy - T.mean(0); d = np.hypot(*v.T); b = np.mean([f(q) for q in h.roots_], 0) - T.mean(0); ys, xs = np.nonzero(m); ok = (d < 1.25 * np.hypot(np.ptp(xs), np.ptp(ys))) & (v @ b > .8 * d * np.hypot(*b)); xy, d = (xy[ok], d[ok]) if ok.any() else (xy, d); r = xy[d >= np.percentile(d, 96)].mean(0)      # not further than a hand is long, and on the side of the knuckles: a glass before an open collar
    if r is None: j = hand_joints(m, on, w, L) if m is not None and m.sum() > 40 else None; r = j[0] if j else f((0, 0))
    if T is not None: d = np.hypot(*(T - r).T); t = T[np.argsort(d)[-2:]].mean(0)
    elif j: t = j[1]
    else: t = f((0, -150))
    return {'shoulder': None, 'elbow': None, 'wrist': pt(r), 'tips': pt(t)}


def hand_joints(m, on, w, L, kind=('neckwear', 'cloth')):
    """wrist and finger tips of a hand of which only its painted points are known: the wrist is where skin borders on cuff or sleeve, the tips are the points farthest from it"""
    q = np.argwhere(m)[:, ::-1]
    if len(q) < 12: return None
    c = np.isin(w, [L.N[k] for k in kind]).astype(np.uint8); b = m & (cv2.dilate(c, np.ones((7, 7), np.uint8)) > 0); e = np.argwhere(b)[:, ::-1]
    if len(e) < 3: return None
    r = np.median(e, 0); d = np.hypot(*(q - r).T); return r, q[int(np.argsort(d)[int(.985 * (len(d) - 1))])]


def whole(r_, i, on, skin, w, pt, put, to, V, L, hands=(), A=None, see=None):
    """The people of a whole drawing. Do they have places in the table? Then everybody gets his own box, chin and hands; else, and alone in it, everything is his."""
    P = V.placed(r_); S = V.shared(on, skin, P, to) if P else {}
    for who, parts in r_.items():
        base = dict(how='whole', right=None, left=None, seen='front', whole=False, parts=list(parts))
        if who not in S:
            if P: continue
            sides = [p.split()[0] for p in parts if p.endswith('hand')]
            if len(r_) == 1 and len(sides) == 1:                # one hand and nothing else: the kit has its outline, or it is the largest piece of skin
                big = max(((lab == k) & skin for n, lab in [cv2.connectedComponents(cv2.dilate(skin.astype(np.uint8), np.ones((3, 3), np.uint8)))] for k in range(1, n)), key=lambda q: q.sum(), default=None) if not any(p in ('face', 'neck') for p in parts) else None
                if hands: base[sides[0]] = grip_of(max(hands, key=lambda h: (getattr(getattr(h, 'hand', None), 'wrist_', None) is not None, abs(h[0]) + abs(h[1]))), A, on, w, L, pt, see)
                elif big is not None and (j := hand_joints(big, on, w, L)): base[sides[0]] = {'shoulder': None, 'elbow': None, 'wrist': pt(j[0]), 'tips': pt(j[1])}
            put(same(who), i, on, hair_top=None, chin=None, **base); continue
        mine, F = S[who]; face = F.get('face'); q = dict(base)
        for x in ('right', 'left'):
            if (h := F.get(f'{x} hand')) is None: continue
            if see is not None and (h & see).sum() < .35 * max(1, h.sum()): continue
            mid = np.median(np.argwhere(h)[:, ::-1], 0) if h.any() else to(*P[who][f'{x} hand']); K = [(float(np.hypot(*(m[1] - mid))), m[0]) for hh in hands if getattr(getattr(hh, 'hand', None), 'wrist_', None) is not None for m in [(hh, V.through(A, hh)((hh.hand.wrist_ + np.mean(hh.hand.tips_, 0)) / 2 if hh.hand.tips_ else hh.hand.wrist_))]]
            if K and min(K, key=lambda k: k[0])[0] < 1.2 * math.sqrt(max(1, h.sum())): q[x] = grip_of(min(K, key=lambda k: k[0])[1], A, on, w, L, pt); continue      # the kit has drawn this hand
            if j := hand_joints(h, on, w, L): q[x] = {'shoulder': None, 'elbow': None, 'wrist': pt(j[0]), 'tips': pt(j[1])}
        if face is not None and face.sum() > 12:
            ys, xs = np.nonzero(face); hair = np.argwhere(mine & (w == L.N['hair'])); top = min(ys.min(), hair[:, 0].min()) if len(hair) else ys.min(); low = ys.max(); x = float(np.median(xs)); q.update(hair_top=pt((x, top)), chin=pt((float(np.median(xs[ys > low - .12 * (low - top) - 1])), low)))
        put(same(who), i, mine, face, **{'hair_top': None, 'chin': None, **q})


def throat(Q, st):
    """Both edges of the throat under the chin, in the units of the portrait, as neckfit.py has measured them"""
    import neckfit as NF
    if not isinstance(Q['who'], str): return None
    k = {a: v for a, v in st.items() if a not in NF.ACT and isinstance(v, (int, float, str, bool))}; key = Q['who'], Q['view'], tuple(sorted((a, round(v, 2) if isinstance(v, float) else v) for a, v in k.items()))
    if key not in THROATS:
        try: q, why = NF.measure(Q['who'], Q['view'], **k); h = NF.head(Q['who'], Q['view'])
        except Exception: q, why, h = None, 'cannot be drawn', None
        THROATS[key] = None if why or not q or q.get('far') is None or not h else [(h[0][0] + q['far'] * h[2], h[0][1] + q['at'] * h[2]), (h[0][0] + q['near'] * h[2], h[0][1] + q['at'] * h[2])]
    return THROATS[key]


THROATS = {}


# ---- one shot -----------------------------------------------------------------------------------------------------------------------
def fingerprint(id, n):
    """Changes when a drawing, the length or what its author says about it changes: then this shot is written anew"""
    import coverage as V, cut as M; T = V.table(); D = {V.source(Q)[0] for Q in M.table(id).layers}; return hashlib.md5(json.dumps([VERSION, V.stamp(id), n, {k: v for k, v in T.items() if k and (k in D or k.rpartition(' ')[0] in D)}]).encode()).hexdigest()[:12]


def one(id, n):
    """register/ID.json and the joints of three pictures: near the beginning, exactly the middle (the one the plugin asks for), near the end"""
    import cut as M, coverage as V, labels as L
    T_ = V.table(); place, view = rooms_of(id); rows, J = [{'id': place or f'shot-{id}', 'kind': 'place', 'by': view, 'where': {'place': place, 'painting': view}}], {}
    with watch() as w, L.named():
        T = M.table(id); scale = (T.n - 1) / max(1, n - 1); part_ = [round((Q['start'] + min(Q['end'], T.n)) / 2 / scale) for Q in T.layers if Q['kind'] == 'figure' and min(Q['end'], T.n) - Q['start'] < .8 * T.n]; at = sorted({min(n - 1, 3), round((n - 1) * .5), max(0, n - 4), *[f for f in part_ if 0 <= f < n]}); cam = V.camera(T, w); got = {f: people(cam, min(T.n - 1, round(f * scale)), T_) for f in at}; worlds = {}
        for Q in T.layers:
            name, st, of = V.source(Q)
            fig = Q['kind'] == 'figure'
            if fig: st = {a: M._v(v, (Q['start'] + min(Q['end'], T.n)) // 2) for a, v in Q['state'].items()}
            for who, parts in (V.row(name, st, T_, of) or {}).items():
                if not any(who in g or same(who) in g for g in got.values()): worlds[who] = (name, parts, Q['start'], min(Q['end'], T.n))      # painted in colours of its own, or somebody whose place nobody has written down: that they are there is known, and nothing else
    back = lambda t: int(round(t / max(1e-9, scale))); names = list(dict.fromkeys(a for f in at for a in got[f]))
    for who in names:
        F = [f for f in at if who in got[f]]; b = max(F, key=lambda f: (round(got[f][who]['share'], 1) * (got[f][who]['area'] > 0), -abs(f - n / 2))); q = got[b][who]; L_ = [Q for Q in T.layers if Q['kind'] == 'figure' and V.source(Q)[0] == q['by']]; a, z = min([back(Q['start']) for Q in L_] or [0]), max([min(n, back(min(Q['end'], T.n))) for Q in L_] or [n]); B = q['box'] or [0, 0, 0, 0]; good = [f for f in F if got[f][who]['share'] >= .25 and got[f][who]['area'] > 0]
        arm = lambda x: {'begins': x['shoulder'], 'bends': x['elbow'], 'ends': x['wrist']} if x and x['shoulder'] and x['elbow'] and x['wrist'] else None
        halves = [x for x in ('left', 'right') if q[x] and not arm(q[x])]
        parts = {f'{x} arm': arm(q[x]) for x in ('left', 'right')} if q['how'] == 'posed' else {} if q['how'] == 'portrait' and not halves or q['how'] == 'whole' and not any('hand' in p or 'arm' in p for p in q['parts']) else None      # posed: every arm is known, also that one does not see it. A bust: there are none in the picture. A hand whose arm nobody has written down: nobody knows
        rows.append({'id': who, 'kind': 'person', 'by': q['by'], 'there': [max(0, a), z], 'row': {}, 'rows': 1, 'held': [], 'parts': parts, 'how': q['how'], 'where': {'place': place, 'painting': view, 'at': None},
                     'seen': {'share': q['share'], 'at': b, 'large': round(max(B[2] - B[0], B[3] - B[1]) / 1080, 3), 'first': (0 if good and good[0] == at[0] else good[0] if good else None), 'stop': (z if good and good[-1] == at[-1] else good[-1] + 1 if good else 0), 'box': B, 'by': q['covered'], 'cut': 0.}, 'touches': [{**x, 'at': f} for f in F for x in got[f][who]['touches']][:3]})
    for who, (name, parts, a, z) in worlds.items(): rows.append({'id': who, 'kind': 'person', 'by': name, 'there': [back(a), back(z)], 'row': {}, 'rows': 1, 'held': [], 'parts': {} if not any('hand' in p for p in parts) else None, 'how': 'only named', 'where': {'place': place, 'painting': view, 'at': None}, 'seen': {}})
    looks = M.STYLE.get('looks', {})
    for f in at:
        J[f'{id}_{f:03d}'] = {who: {'box': q['box'], 'hair_top': q['hair_top'], 'chin': q['chin'], 'right': q['right'], 'left': q['left'], 'wears': looks.get(who.split('+')[0], who.split('+')[0]), 'seen': q['seen'], 'whole': q['whole'], **{a: q[a] for a in ('neck_l', 'neck_r') if q.get(a)}, **({'neckline': q['neckline']} if q.get('neckline') else {}), **({'neck': q['shoulders']} if q.get('shoulders') else {}), 'by': q['by'], 'how': q['how'], 'share': q['share'], 'blur': q.get('blur', 0), **({'dress': q['dress']} if q.get('dress') else {})}
                              for who, q in got[f].items() if q['box'] and (q['hair_top'] and q['chin'] or q['right'] or q['left']) and q['area'] > 400}
    return dict(rows=rows, joints=J, missing=sorted(M.MISSING))


def part(ids, n):
    """Some shots, in a process of their own: drawings in names must not meet drawings in colours"""
    where.general('wait_turn').here('a place to look'); import cut as M; M.load(); os.makedirs(LINE + '/register', exist_ok=True); os.makedirs(KEPT, exist_ok=True)
    for id in ids:
        t0 = time.time(); f = f'{KEPT}/{id}.json'; p = fingerprint(id, n[id]); M.MISSING.clear()
        try: r = one(id, n[id])
        except Exception as x: print(f'{id} CANNOT RUN: {type(x).__name__}: {str(x)[:200]}', flush=True); '-v' in sys.argv and __import__('traceback').print_exc(); continue
        json.dump(r['rows'], open(f'{LINE}/register/{id}.json.new', 'w'), indent=1); os.replace(f'{LINE}/register/{id}.json.new', f'{LINE}/register/{id}.json'); json.dump(dict(print=p, joints=r['joints'], missing=r['missing']), open(f + '.new', 'w')); os.replace(f + '.new', f)
        print(f"{id} {time.time() - t0:.1f} s: {', '.join(x['id'] for x in r['rows'] if x['kind'] == 'person') or 'nobody'}", flush=True)


# ---- the whole episode --------------------------------------------------------------------------------------------------------------
def newer(film_file, n):
    """Shots whose piece of film is not the one in the joined film any more: what the line sees there is an older drawing."""
    import cut as M; d = FILM + '/out/proof'; t = os.path.getmtime(film_file); small, out, at = f'{LINE}/out/line/movie.npy', [], 0; small = np.load(small, mmap_mode='r') if os.path.exists(small) else None      # the plugin keeps every picture of the film as 32 x 18 grey points
    for i, k in n.items():
        f = f'{d}/{i}.mp4'; a, at = at, at + k
        if M.CUTS.get(i, {}).get('n') != k: out.append(i); continue
        if not os.path.exists(f) or os.path.getmtime(f) <= t: continue
        if small is not None and len(small) == sum(n.values()):
            v = cv2.VideoCapture(f); v.set(1, k // 2); ok, im = v.read()
            if ok and np.abs(cv2.cvtColor(cv2.resize(im, (64, 36), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)[::2, ::2].reshape(9, 2, 16, 2).astype(np.float32).mean((1, 3)) - np.asarray(small[a + k // 2]).reshape(9, 2, 16, 2).astype(np.float32).mean((1, 3))).max() < 6: continue      # filmed once more, and it looks the same
        out.append(i)
    return out


def write(W):
    import cut as M; t0 = time.time(); M.load(); f = movie(W); c = own_copy(f); n = lengths(f); ids = [i for i in M.ORDER if i in n]; S, at = scenes(), 0; lost = [i for i in n if i not in M.CUTS] + [i for i in M.ORDER if i not in n]; new = newer(f, n)
    old = json.load(open(LINE + '/about.json', encoding='utf-8')) if os.path.exists(LINE + '/about.json') else {'title': os.path.basename(FILM)}
    keep('/about.json', {**old, 'movie': 'film.mp4', 'copy of': os.path.basename(f), 'fps': FPS}, indent=1); how()
    want = [i for i in ids if not (some := [w for w in W if w in M.ORDER]) or i in some]; todo = [i for i in want if 'all' in W or not os.path.exists(f'{LINE}/register/{i}.json') or not os.path.exists(f'{KEPT}/{i}.json') or json.load(open(f'{KEPT}/{i}.json'))['print'] != fingerprint(i, n[i])]
    if todo:
        keep('/out/line/n.json', n); P = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), '_part', *todo[k::AT_ONCE]]) for k in range(min(AT_ONCE, len(todo)))]; [p.wait() for p in P]
    J = {}; people_ = {}; also = M.STYLE.get('also', {})
    for i in ids:
        if os.path.exists(f'{LINE}/register/{i}.json'): people_[i] = [r['id'].split('+')[0] for r in json.load(open(f'{LINE}/register/{i}.json')) if r['kind'] == 'person']; J.update(json.load(open(f'{KEPT}/{i}.json'))['joints'])
    keep('/joints.json', J, indent=0)
    with open(LINE + '/shots.csv.new', 'w', encoding='utf-8', newline='') as h:
        c = csv.writer(h); c.writerow(['shot', 'first', 'stop', 'scene', 'who', 'says', 'what', 'place'])
        for i in n:
            if i not in M.CUTS: c.writerow([i, at, at + n[i], S.get(i[0], i[0]), '', '', 'a shot that the table no longer has', '']); at += n[i]; continue
            c.writerow([i, at, at + n[i], S.get(i[0], i[0]), ' '.join(dict.fromkeys(x for a in people_.get(i, []) for x in (a, *([also[a]] if a in also else [])))) or '-', ' | '.join(f'{a}: {t}' for a, t in words_of(i)), M.CUTS[i]['words'].replace('\n', ' '), rooms_of(i)[0]]); at += n[i]
    os.replace(LINE + '/shots.csv.new', LINE + '/shots.csv'); keep('/out/line/newer.json', dict(film=os.path.basename(f), newer=new, lost=lost))
    print(f"OK {LINE}: {len(ids)} shots of {os.path.basename(f)} ({at} pictures), {len(todo)} written anew in {time.time() - t0:.0f} s" + (f'\n   {len(new)} shots have been drawn anew since this film was joined, the line sees their old drawing: {" ".join(new)}' if new else '') + (f'\n   not in both: {" ".join(lost)}' if lost else ''))
    miss = [i for i in ids if not os.path.exists(f'{LINE}/register/{i}.json')]
    if miss: print('   NO REGISTER, so nobody can ask about: ' + ' '.join(miss))
    return int(bool(miss))


def keep(name, d, **k): f = LINE + name; os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(d, open(f + '.new', 'w', encoding='utf-8'), ensure_ascii=False, **k); os.replace(f + '.new', f)


def how():
    """How a repair goes in a film of this kit: these steps stand in the plugin's orders instead of its own. What somebody has written into line.json stays."""
    f = LINE + '/line.json'; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    head = [f"A shot is a function with its number in {{film}}/scene*.py (the first digit is the scene). It names its drawings: C.figure('lady', ...) is {{film}}/cast/lady.py, place('salon', ...) is {{film}}/places/salon.py, posed people stand in posed.SHOTS. The pages: {kit}/film/README.md and {kit}/kit/README.md."]
    tail = ['Look at the place large: {cel} cut still {shots}:PICTURE writes {film}/out/still/. Look at the neighbours too, and at every other shot that uses the same drawing ({cel} wants NAME): a repair there is a change here.',
            'Film the shots anew: {cel} cut proof {shots} . The gate of this film looks on while it paints and refuses by itself; never go round it and sign nothing: no answer, no exception, no limit.', 'Whoever has drawn does not judge: hand in with what you changed, and what you are not sure of.']
    hands = ['Repair the cause in the drawing, never on top: a wrong arm is posed anew (posed.SHOTS; the words of a pose: {skill}/scripts/stage/Stage.md), a wrong neck in the file of the portrait, measured by {cel} neckfit -v .', 'Is somebody or a hand new in a whole drawing, or gone? Say it in {film}/cast/who_is_in.json.']
    keep('/line.json', {**old, 'how': {'all': [*head, *tail], 'drawing': [*head, *hands, *tail], 'people': [*head, hands[0], *tail], 'place': [*head, 'Paint only the room: people are drawn by somebody else at the same time.', *tail], 'plan': [*head, 'The words of the shot, its length and its lines stand in the same place; the story in {film}/script.md.', *tail],
         'motion': [*head, "Movement: keys(...) in the shot, or the 'moves' of posed people. Movement needs a reason, stillness needs none.", *tail], 'sound': ['Voices, rooms, noises and music: {film}/sounds; {cel} track, {cel} mix, {cel} sound. Change nothing in the pictures.', 'Join only the sound and measure it; say that nobody has listened to it.']}}, indent=1)


def draw(out, A):
    """The film with what the line is told about it: to look at once, before anybody is asked. white: hair and chin, blue: the throat, yellow: shoulder and elbow, red: wrist, green: finger tips; sides in the person's own words"""
    J = json.load(open(LINE + '/joints.json')); S = {r['shot']: int(r['first']) for r in csv.DictReader(open(LINE + '/shots.csv', encoding='utf-8'))}; I = []; v = cv2.VideoCapture(LINE + '/film.mp4')
    for k in [k for a in A for k in J if k == a or k.rpartition('_')[0] == a and (len(A) > 12 or True)]:
        i, _, t = k.rpartition('_')
        if not J[k]: continue
        v.set(1, S[i] + int(t)); ok, im = v.read(); im = cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA); p = lambda q: (int(q[0] / 2), int(q[1] / 2)); cv2.putText(im, k, (6, 20), 0, .6, (0, 0, 0), 4); cv2.putText(im, k, (6, 20), 0, .6, (255, 255, 255), 1)
        for who, q in J[k].items():
            b = [int(x / 2) for x in q['box']]; cv2.rectangle(im, tuple(b[:2]), tuple(b[2:]), (200, 200, 200), 1); cv2.putText(im, who, (max(2, b[0] + 3), max(34, b[1] + 13)), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
            for a, c in (('hair_top', (255, 255, 255)), ('chin', (255, 255, 255)), ('neck_l', (255, 120, 0)), ('neck_r', (255, 120, 0))): q.get(a) and cv2.circle(im, p(q[a]), 4, c, -1)
            for x in ('right', 'left'):
                a = q.get(x) or {}; P = [a.get(j) for j in ('shoulder', 'elbow', 'wrist', 'tips')]; [cv2.line(im, p(m), p(n), (0, 255, 255), 1, cv2.LINE_AA) for m, n in zip(P, P[1:]) if m and n]; [cv2.circle(im, p(m), 4, c, -1) for m, c in zip(P, ((0, 255, 255), (0, 255, 255), (0, 0, 255), (0, 200, 0))) if m]; a.get('wrist') and cv2.putText(im, x[0].upper(), (p(a['wrist'])[0] + 6, p(a['wrist'])[1] - 4), 0, .5, (0, 0, 255), 2, cv2.LINE_AA)
        I.append(im)
    n = min(3, max(1, len(I))); I += [I[0] * 0] * (-len(I) % n); cv2.imwrite(out, np.vstack([np.hstack(I[k:k + n]) for k in range(0, len(I), n)]), [1, 86]); print(out, len(I), 'pictures')


# ---- the checkers of the plugin -------------------------------------------------------------------------------------------------------
LEAST, NECK = 44, 90                                            # points of a picture 1920 wide: a hand shorter than this, a head lower than this shows a checker nothing (the film has 1280)


def choose(without=()):
    """Which arms, hands and necks of this episode are to be asked about: every drawing once, where it is largest and least covered. The machine of this film knows better than a comparison of points which drawings are the same:
    a throat belongs to a portrait in a dress, not to a shot. -> {(picture, who): {'right', 'left', 'neck'}}, [(shot, who, part, picture it stands for)], [(shot, who, part, why nobody is asked)]"""
    import coverage as V
    J = json.load(open(LINE + '/joints.json')); T_ = V.table(); far = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]); best, like, no = {}, [], []; mid = {}
    def throat_of(q, i, who):                                   # which neck is it? None: this drawing shows none (its author has named face and hands only)
        if q['how'] == 'portrait' and q.get('dress'): d = dict(x.split('=') for x in q['dress'].split()[1:]); return q['by'], d.get('home', ''), float(d.get('drunk', 0)) >= .4      # what he holds, how drunk he looks and where his eyes are does not change his neck; from .4 on his cravat is undone
        return (i, who) if q['how'] != 'whole' or any('neck' in r[a] for k, r in T_.items() if k and (k == q['by'] or k.startswith(q['by'] + ' ')) for a in r if a == who) else None
    for k in J: mid.setdefault(k.rpartition('_')[0], []).append(int(k.rpartition('_')[2]))
    for k, P in J.items():
        i, _, f = k.rpartition('_'); m = sorted(mid[i])[len(mid[i]) // 2]
        for who, q in P.items():
            if q.get('blur', 0) > 2.5: no += [(i, who, p, 'out of focus here') for p in ('right hand', 'left hand', 'neck') if q.get(p.split()[0])]; continue
            for x in ('right', 'left'):
                a = q.get(x)
                if a and a.get('wrist') and a.get('tips'): n = far(a['wrist'], a['tips']) * (1.6 if a.get('elbow') else 1); inside = all(20 < v < w - 20 for p in (a['wrist'], a['tips']) for v, w in zip(p, (1920, 1080))); best.setdefault(('hand', i, who, x), []).append((n * (1.25 if int(f) == m else 1) * (1 if inside else .4), n, k))
            if q.get('hair_top') and q.get('chin') and (of := throat_of(q, i, who)):
                n = far(q['hair_top'], q['chin']); key = 'neck', of, who, 'neck'; inside = 0 < q['chin'][0] < 1920 and 0 < q['chin'][1] < 1080 - .3 * n; best.setdefault(key, []).append((min(n, 700) * q.get('share', 1) * (1.25 if int(f) == m else 1) * (1 if inside else .2), n, k))
    want = {}
    for (kind, of, who, x), L in best.items():
        if kind == 'hand' and of in without: no.append((of, who, f'{x} hand', 'is being drawn anew')); continue
        _, n, k = max(L); shots = sorted({b[2].rpartition('_')[0] for b in L})
        if n < (LEAST if kind == 'hand' else NECK): no += [(i, who, 'neck' if kind == 'neck' else f'{x} hand', f'only {n:.0f} points large')  for i in shots]; continue
        want.setdefault((k, who), set()).add(x); like += [(i, who, 'neck' if kind == 'neck' else f'{x} hand', k) for i in shots]
    return want, like, no


def ask(without=()):
    """Fills film*/line/out/swarm (scripts/swarm.py: "Your own program knows them? Then write FOLDER/joints.json"): pictures out of the film, people.csv, joints.json. What was asked before and has not changed stays asked."""
    want, like, no = choose(without); d = LINE + '/out/swarm'; J = json.load(open(LINE + '/joints.json')); S = {r['shot']: r for r in csv.DictReader(open(LINE + '/shots.csv', encoding='utf-8'))}; v = cv2.VideoCapture(LINE + '/film.mp4'); os.makedirs(d + '/pictures', exist_ok=True); K, R = {}, []
    for (k, who), X in sorted(want.items()):
        i, _, f = k.rpartition('_'); q = J[k][who]; p = f'{d}/pictures/{k}.png'; x0, y0, x1, y1 = q['box']; e = .06 * (y1 - y0)
        if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(LINE + '/film.mp4'): v.set(1, int(S[i]['first']) + int(f)); ok, im = v.read(); cv2.imwrite(p, cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_CUBIC))
        K.setdefault(k, {})[who] = {**{a: q[a] for a in ('hair_top', 'chin', *(('neck_l', 'neck_r', 'neckline') if 'neck' in X else ())) if q.get(a)}, 'right': q['right'] if 'right' in X else None, 'left': q['left'] if 'left' in X else None, 'neck': q.get('neck', {}) if 'neck' in X else None}
        R.append(dict(picture=k, person=who, wears=q['wears'], x0=round(max(0, x0 - e)), y0=round(max(0, y0 - e)), x1=round(min(1920, x1 + e)), y1=round(min(1080, y1 + e)), seen='back' if q['seen'] == 'back' else 'front', stands=int(S[i]['stop']) - int(S[i]['first']), why='', follow=''))
    for p in glob.glob(d + '/pictures/*.png'): os.path.basename(p)[:-4] in K or os.remove(p)
    with open(d + '/people.csv', 'w', encoding='utf-8', newline='') as h: c = csv.DictWriter(h, ['picture', 'person', 'wears', 'x0', 'y0', 'x1', 'y1', 'seen', 'stands', 'why', 'follow']); c.writeheader(); c.writerows(R)
    json.dump(K, open(d + '/joints.json', 'w')); json.dump(dict(stands_for=like, too_small=no), open(d + '/chosen.json', 'w'), indent=0)
    H = [x for X in want.values() for x in X]; print(f"OK {d}: {len(K)} pictures, {len(R)} people, {sum(x != 'neck' for x in H)} hands with their arms, {H.count('neck')} necks. They stand for {len(like)} in the film; {len(no)} are left out (too small, out of focus, or being drawn anew: chosen.json)\n   Then: cel swarm make {d} light tokens=..., run, judge; and cel hand_over took")


def took():
    """After run and judge: what somebody has really looked at and found right counts as asked from now on, for this drawing as it is; what they claim is a list, worst first. -> film*/line/looked.json, film*/line/claims.json"""
    import cut as M, coverage as V; M.load(); d = LINE + '/out/swarm'; rd = lambda f, o=None: json.load(open(f)) if os.path.exists(f) else o
    book, C, F = rd(d + '/asked.json', []), rd(d + '/chosen.json'), list(csv.DictReader(open(d + '/faults.csv', encoding='utf-8'))); form = json.load(open(where.skill() / 'assets/swarm-form.json'))['pages']; hidden = form['neck']['ask'][0]; cov = {chr(65 + n) for n, (a, _) in enumerate(hidden['answers']) if a.startswith(hidden['covered'])}; none = {chr(65 + n) for q in form['hand']['ask'][:1] for n, (a, _) in enumerate(q['answers']) if a.startswith(('no hand', 'cannot'))}; seen, un = {}, {}
    for b in book:
        for g in b['pages']:
            a = (rd(f'{d}/answers/{g}.json') or {}).get(f"{b['key']}-{b['kind']}")
            for k in (b['picture'], *b['also']):
                key = k, b['person'], b['side']
                if not isinstance(a, list) or len(a) < 2: un[key] = 'no answer'; continue
                if b['kind'] == 'neck' and str(a[1])[:1].upper() in cov: un[key] = 'the neck is covered in this drawing: ' + str(a[0]); continue
                if b['kind'] == 'hand' and str(a[1])[:1].upper() in none: un[key] = 'no hand to be seen there: ' + str(a[0]); continue
                if b['kind'] in ('hand', 'neck'): seen[key] = g
    bad = {}
    for r in F:
        if r['state'] in ('FAULT', 'look'):
            for k in (r['picture'], *r['also'].split()): bad[k, r['person'], r['side']] = r
    L, old, n = {}, rd(LINE + '/looked.json', {}), [0, 0, 0]; st = {}
    for i, who, part_, k in C['stands_for']:
        key = k, who, 'neck' if part_ == 'neck' else part_.split()[0]
        if key in bad: n[1] += 1
        elif key in seen: st.setdefault(i, V.stamp(i)); L.setdefault(i, {})[f'{who} {part_}'] = st[i]; n[0] += 1
        else: n[2] += 1
    for i, q in old.items():                                    # what was looked at in an earlier round and is still the same drawing
        for a, x in q.items(): L.setdefault(i, {}).setdefault(a, x)
    json.dump(L, open(LINE + '/looked.json.new', 'w'), indent=0, ensure_ascii=False); os.replace(LINE + '/looked.json.new', LINE + '/looked.json')
    where = {}; [where.setdefault((k, who, 'neck' if p == 'neck' else p.split()[0]), []).append(i) for i, who, p, k in C['stands_for']]; rank = {'FAULT': 0, 'look': 1}; O = []
    for r in sorted((r for r in F if r['state'] in rank), key=lambda r: (rank[r['state']], -float(r['checkers'] or 0))):
        f = [f"{d}/cuts/{b['file']}" for b in reversed(book) if (b['person'], b['side'], b['picture']) == (r['person'], r['side'], r['picture'])]; O.append(dict(state=r['state'], shots=where.get((r['picture'], r['person'], r['side']), [r['picture'].rpartition('_')[0]]), picture=r['picture'], who=r['person'], part='neck' if r['side'] == 'neck' else r['side'] + ' arm and hand', says=r['signs'], judge=r.get('judge', ''), look_at=f[:3]))
    keep('/out/line/claims.json', dict(claims=O, nobody_has_seen=[dict(picture=k, who=w, part=x, why=y) for (k, w, x), y in un.items()], too_small=C['too_small']), indent=1)
    print(f"OK {n[0]} hands and necks of the film were looked at and found right ({LINE}/looked.json), {n[1]} are claimed to be wrong ({len(O)} claims, {LINE}/out/line/claims.json), {n[2]} have not been seen by anybody")


def show(ids):
    for i in ids:
        R = json.load(open(f'{LINE}/register/{i}.json')); print(f"\n{i}  {R[0]['by'] or 'no place'}")
        for r in R[1:]:
            q = r['seen']; print(f"  {r['id']:14} {r['how']:9} {r['by']:22} pictures {r['there'][0]} to {r['there'][1]}" + (f", seen {100 * q['share']:.0f} %, {100 * q['large']:.0f} % large, box {q['box']}" if q else '') + ('' if not q or not q['by'] else f", under {q['by']}") + ('' if r['parts'] == {} else ', NOBODY KNOWS THE ARMS' if r['parts'] is None else ', arms: ' + ', '.join(a for a, v in r['parts'].items() if v)) + (f", TOUCHED {r['touches']}" if r.get('touches') else ''))


if __name__ == '__main__':
    A = sys.argv[1:]
    if A[:1] == ['help']: sys.exit(print(__doc__) or 2)
    if A[:1] == ['_part']: part([a for a in A[1:] if a != '-v'], json.load(open(LINE + '/out/line/n.json')))
    elif A[:1] == ['show']: show(A[1:])
    elif A[:1] == ['draw']: draw(A[1], A[2:])
    elif A[:1] == ['ask']: ask([x for a in A if a.startswith('without=') for x in a[8:].split(',')])
    elif A[:1] == ['took']: took()
    else: sys.exit(write(A))
