#!/usr/bin/env python3
"""hand_over.py: hands the film over to the line of the main plugin (scripts/line.py), in the plugin's own words. No rule stands here and none is copied: only what this film knows about itself.

  hand_over.py [ID ...] [all]                  joins the newest piece of film of every shot, without the labels of a rough cut, to FILM/film.mp4, and writes about.json, shots.csv, line.json, register/ID.json, joints.json. Three shots at once, and only what has changed; all: everything anew
  hand_over.py show ID ...                     what is written about these shots, in words
  hand_over.py draw OUT.jpg ID ... | ID_PIC    the same, drawn into the pictures of the film: to look at once before anybody is asked
  hand_over.py grid OUT.jpg ID_PIC [DRAWING]   the picture with the units of its whole drawings, to write down where an arm begins, bends and ends (FILM/cast/arms.json)
  Then:  cel line round . free                 the programs of the line; without `free` its checkers are asked, too. Every arm, hand and neck once for each drawing: which pictures show the same one stands in joints.json (`same`)
  hand_over.py took                            what the checkers have really looked at -> FILM/looked.json, which coverage.py reads. Nobody has to call it: whoever asks for it next does (`took_new`)

Where it comes from: times, words and scenes from the table (cut.py); a portrait's chin, eyes, throat from its M and neckfit.py; a posed body's joints from its pose file; hands from the kit that draws them, their small pictures from the gate (handform.py); who is in a whole drawing from cast/who_is_in.json, where its arms are from
cast/arms.json; how large and how much of somebody one sees from the camera that draws in names (coverage.py). At which pictures of a shot: wherever a drawing changes (moments.py), and exactly in the middle, for that is the one the plugin asks for.
From style.json: "voices" (who speaks with the letter of a line), "same" (one person under two names), "also" (whose voice comes out of somebody who is drawn under another name), "looks" {"lady": "a green gown, brown hair pinned up"} (what a checker is told). What is meant and could look like a fault, for the judge: about.json, "special": ["the paper figures have no faces"]."""
import csv, glob, hashlib, json, math, os, re, subprocess, sys, time, types
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'kit')); sys.dont_write_bytecode = True
import where
if __name__ == '__main__': where.python()
FILM = LINE = where.film()
import cv2, numpy as np
FPS = 24; KEPT = LINE + '/out/line/kept'
AT_ONCE = 3                                                     # drawing jobs side by side
# ---- the finished film ----------------------------------------------------------------------------------------------------------
def frames(f): r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().strip(','); return int(r or 0)


def joined():
    """The newest piece of film of every shot, one after the other, with its sound -> {shot: pictures}. No label of a rough cut lies in these pictures, and nobody has to join a film before the line can look at it. Nothing is done as long as nothing has changed"""
    import cut as M; P = {i: f'{FILM}/out/proof/{i}.mp4' for i in M.ORDER}; c, kept = LINE + '/film.mp4', LINE + '/out/line/copy.json'; of = lambda f: [os.stat(f).st_size, int(os.stat(f).st_mtime)]
    if miss := [i for i, f in P.items() if not os.path.exists(f)]: sys.exit('CANNOT RUN: not filmed yet: ' + ' '.join(miss) + '. cel cut proof all')
    heard = {f: of(f) for f in sorted(glob.glob(FILM + '/sounds/**/*', recursive=True) + glob.glob(FILM + '/scene*.py') + [FILM + '/script.md', FILM + '/style.json']) if os.path.isfile(f)}; now = {'pieces': {i: of(f) for i, f in P.items()}, 'heard': hashlib.md5(json.dumps(heard).encode()).hexdigest()}
    old = json.load(open(kept)) if os.path.exists(kept) and os.path.exists(c) else {}
    if old.get('film') == now: return old['n']
    with ThreadPoolExecutor(4) as pool: n = dict(zip(P, pool.map(frames, P.values())))
    if bad := [i for i, k in n.items() if not k]: sys.exit('CANNOT RUN: these pieces are being written: ' + ' '.join(bad))
    os.makedirs(LINE + '/out/line', exist_ok=True); snd, l = LINE + '/out/line/sound.wav', LINE + '/out/line/pieces.txt'; open(l, 'w').write(''.join(f"file '{f}'\n" for f in P.values())); subprocess.run([sys.executable, '-B', where.source('sound'), snd], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([M.FFMPEG, '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', l, '-i', snd, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-f', 'mp4', c + '.new'], check=True); os.remove(l); os.remove(snd)
    if (k := frames(c + '.new')) != sum(n.values()): sys.exit(f'CANNOT RUN: joined {k} pictures out of pieces with {sum(n.values())}')
    os.replace(c + '.new', c); keep('/out/line/copy.json', dict(film=now, n=n)); return n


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
            s.H.__enter__, s.H.body, s.H.finger, s.H.thumb = enter, body, finger, thumb; s.put = []
            import inked as IN, grown as GN                     # hands that are drawn over the joints of a posed body: the body says where the wrist and the fingers are, also if nothing else of it is painted
            for f in (IN.inked, GN.grown):
                def g(c, b, P, side, *a, _f=f, **k):
                    if not me.deep and hasattr(b, 'J'): m = c.getTotalMatrix(); q = Outline(round(x, 3) for x in (m.getScaleX(), m.getSkewX(), m.getTranslateX(), m.getSkewY(), m.getScaleY(), m.getTranslateY())); J = lambda n: np.asarray(b.J[f'{side} {n}'], float); q.hand = types.SimpleNamespace(wrist_=J('wrist'), tips_=[J('middle 3')], roots_=[J('middle 1')], all=None, posed=True); me.hands.append(q)
                    return _f(c, b, P, side, *a, **k)
                for m_ in list(sys.modules.values()):
                    for n_ in [n_ for n_, v in list(getattr(m_, '__dict__', {}).items()) if v is f]: setattr(m_, n_, g); s.put.append((m_, n_, f))
            return s
        def __exit__(s, *a): s.H.body, s.H.finger, s.H.thumb = s.kit; [setattr(m_, n_, f) for m_, n_, f in s.put]; super().__exit__(*a)
    return Shapes()


def painted(hh, A, shape):
    """The points of the picture that this hand covers; None if it was not drawn with the class Hand"""
    import skia
    h = getattr(hh, 'hand', None)
    if h is None or h.all is None or h.all.isEmpty(): return None
    s = skia.Surface(shape[1], shape[0]); c = s.getCanvas(); c.clear(0); c.concat(skia.Matrix.MakeAll(*map(float, A[0]), *map(float, A[1]), 0, 0, 1)); c.concat(skia.Matrix.MakeAll(*hh, 0, 0, 1)); c.drawPath(h.all, skia.Paint(Color=0xffffffff)); return s.toarray()[..., 3] > 127


# ---- who is where on one picture ----------------------------------------------------------------------------------------------------
def same(n): import cut as M; return M.STYLE.get('same', {}).get(n, n)


def person_of(Q, st, T_):
    """The name of whoever a portrait shows: tim_wet is Tim (style.json, "same")"""
    import coverage as V; w = V.row(V.source(Q)[0], st, T_); n = next(iter(w)) if w and len(w) == 1 else Q['who']; return same(n)


def over_name(Q): import coverage as V; return V.source(Q)[0]
def box_of(m, k): ys, xs = np.nonzero(m); return [int(xs.min() * k), int(ys.min() * k), int((xs.max() + 1) * k), int((ys.max() + 1) * k)] if len(xs) else None


def one_name(got, name, r_, V, place, face=None):
    """A body that is posed only to measure something has a name of its own ("caller"). A second body on the neck and the shoulders of another one is the same person, by the name that the table, the drawing or the list of who speaks knows.
    place(b, m): the function that says where a joint of this body lies. If the table names one person whom no body is called after, and one body is left over whom the table does not name, those two are one as well."""
    import cut as M; out, speaks, rows = [], set(M.STYLE.get('voices', {}).values()), {same(a) for a in r_}; known = lambda w: (w in rows, w in (name, name.split('_')[0]), w in speaks)
    for b, m in got:
        J = getattr(b, 'J', None); at = place(b, m) if J else None; N = [np.asarray(at(J[n]), float) for n in ('neck', 'left shoulder', 'right shoulder')] if J else None
        k = next((k for k, (*_, O) in enumerate(out) if N and O and max(V.far(a, z) for a, z in zip(N, O)) < max(2., (.6 if same(b.who) == out[k][2] else .1) * V.far(O[1], O[2]))), None); w = same(getattr(b, 'who', None))      # the same name twice, nearly in the same place: a head that is posed for itself
        if k is None: out.append((b, m, w, N))
        elif known(w) > known(out[k][2]): out[k] = (b, m, w, N)
    left, free = [a for a in {same(a) for a, v in r_.items() if not isinstance(v, dict)} if a not in {q[2] for q in out}], [k for k, q in enumerate(out) if q[3] and q[2] not in rows]
    if len(left) == 1 and len(free) == 1 and rows: out[free[0]] = (*out[free[0]][:2], left[0], out[free[0]][3])
    for a, v in r_.items():
        if not isinstance(v, dict) or 'face' not in v or same(a) in {q[2] for q in out} or face is None: continue
        k = min((k for k, q in enumerate(out) if q[3] and q[2] not in rows), key=lambda k: V.far(place(*out[k][:2])(out[k][0].top), face(v['face'])), default=None)
        if k is not None and V.far(place(*out[k][:2])(out[k][0].top) * .5 + place(*out[k][:2])(out[k][0].foot) * .5, face(v['face'])) < 1.1 * V.far(place(*out[k][:2])(out[k][0].top), place(*out[k][:2])(out[k][0].foot)): out[k] = (*out[k][:2], same(a), out[k][3])
    return out


def people(cam, t, T_):
    """{who: {'box', 'hair_top', 'chin', 'right', 'left', 'seen', 'share', 'by', 'covered', 'touches', 'how'}} on picture t, in points of a picture 1920 wide"""
    import coverage as V, labels as L, cut as M
    K, own, D = cam.names(t); k = 1 / V.SIZE; H, W = K.shape; out = {}; pt = lambda p: [round(float(p[0]) * k, 1), round(float(p[1]) * k, 1)]; over = {i: V.source(Q)[0] for i, Q, *_ in D}
    def under(a, z, r): m = np.zeros((H, W), np.uint8); p = lambda v: tuple(int(np.clip(x, -4000, 4000)) for x in v); cv2.line(m, p(a), p(z), 1, max(1, int(2 * r))); return m > 0
    def put(who, i, mine, face=None, **q):
        """mine: everything of this person before anything else is laid over it"""
        see = mine & (own == i); n = int(mine.sum()); q['blur'] = float(M._v(T_layers[i].get('blur', 0), t) or 0)
        if not n: return
        old = out.get(who); one = [x for x in ('left', 'right') if q.get(x)]
        if old and not q.get('hair_top') and len(one) == 1 and old['hair_top'] and not old[one[0]]: old[one[0]] = q[one[0]]; b_ = box_of(see if see.any() else mine, k); old['box'] = [min(old['box'][0], b_[0]), min(old['box'][1], b_[1]), max(old['box'][2], b_[2]), max(old['box'][3], b_[3])]; return
        if old and q.get('hair_top') and old['hair_top'] and V.far(q['hair_top'], old['hair_top']) < 14 and V.far(q['chin'], old['chin']) < 14: return      # the same person once more in the same place: a second layer of the same drawing
        who = who if old is None else next(f'{who}+{j}' for j in range(2, 99) if f'{who}+{j}' not in out)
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
            to = V.onto(cam, Q, src, A, t); place = lambda b, m: V.through(A, m) if m is not None else lambda p, b=b: to((1920 - p[0] if b.mirror else p[0]) - 960, p[1] - 540); got = one_name(got, name, r_, V, place, lambda p: np.asarray(to(*p), float))
            faces_ = [(b, under(place(b, m)(b.foot), place(b, m)(b.top), .40 * V.far(place(b, m)(b.foot), place(b, m)(b.top)))) for b, m, _, bones in got if bones]
            mid_ = lambda hh: (hh.hand.wrist_ + np.mean(hh.hand.tips_, 0)) / 2 if getattr(getattr(hh, 'hand', None), 'wrist_', None) is not None and hh.hand.tips_ else (0, -60)
            near_, pairs = {}, []                                   # which hand of the kit is whose? Each belongs to one arm, the nearest one
            for g, (b, m, _, bones) in enumerate(got):
                if not bones: continue
                at = place(b, m)
                for x in ('right', 'left'):
                    a, z = at(b.J[f'{x} wrist']), at(b.J.get(f'{x} middle 3', b.J[f'{x} wrist'])); pairs += [(V.far(V.through(A, hh)(mid_(hh)), (a + z) / 2) / max(1., V.far(a, z)), g, x, h) for h, hh in enumerate(hands)]
            for d, g, x, h in sorted(pairs):
                if d < 1.5 and (g, x) not in near_ and h not in near_.values(): near_[g, x] = h
            for g, (b, m, who, bones) in enumerate(got):
                if not bones: continue
                if not any(-20 < q[0] < W + 20 and -20 < q[1] < H + 20 for q in [place(b, m)(b.foot), place(b, m)(b.top), *(place(b, m)(b.J[f'{x} {n}']) for x in ('right', 'left') for n in ('shoulder', 'elbow', 'wrist'))]): continue      # he stands beside the picture
                told = next((list(v) for a, v in r_.items() if same(a) == who), None)      # the table names the parts of a posed body as well: a hand that it leaves out is not painted here
                heads = np.any([f for c, f in faces_ if c is not b], 0) if len(faces_) > 1 else np.zeros((H, W), bool)      # the skin of another face under his bones is no hand of his, unless the kit has drawn one there
                J, at, mine = b.J, place(b, m), np.zeros((H, W), bool)
                for q in [q for q in P if q[0] == b.who]: mine |= under(*q[2], q[3])
                k_ = V.far(at((0, 0)), at((100, 0))) / 100; met = lambda n: k_ * float(b.metre(b.J3[n]))
                for a, z, r in (('neck', 'hips middle', .20), ('left hip', 'left knee', .11), ('right hip', 'right knee', .11), ('left knee', 'left ankle', .09), ('right knee', 'right ankle', .09)): mine |= under(at(J[a]), at(J[z]), r * met(a))
                mine &= on; h = b.d['film_head']; c_, crown = (b.flip(np.array(h[k][:2], float) + b.m) if k in h else np.array(getattr(b, z), float) for k, z in (('chin', 'foot'), ('crown', 'top'))); turn = abs(float(b.d['head']['right'])); arms = {}
                for x in ('right', 'left'):
                    a = {j: at(J[f'{x} {n}']) for j, n in (('shoulder', 'shoulder'), ('elbow', 'elbow'), ('wrist', 'wrist'))}; a['tips'] = at(J.get(f'{x} middle 3', J[f'{x} wrist'])); inside = any(0 < a[j][0] < W and 0 < a[j][1] < H for j in ('elbow', 'wrist', 'tips'))
                    arm = under(a['elbow'], a['wrist'], .05 * met(f'{x} wrist')) | under(a['wrist'], a['tips'], .05 * met(f'{x} wrist')) if inside else None; seen = arm is not None and (arm & (own == i)).sum() > .30 * max(1, arm.sum())
                    if told is not None and f'{x} hand' not in told: seen = False
                    if seen and (palm := under(a['wrist'], a['tips'], .045 * met(f'{x} wrist'))).any(): mine_ = (g, x) in near_; bare = (palm & skin & (True if mine_ else ~heads)).sum() / max(1, palm.sum()) * (1 if mine_ or not hands else .5); glove = mine_ and (palm & (w == L.N['cloth'])).sum() > .6 * palm.sum(); seen = bare > .22 or glove      # several people in one drawing: somebody else may stand before this hand, and only its colour tells. A hand below the edge of the picture tells nothing, and its elbow is still to be seen
                    arms[x] = {j: pt(v) for j, v in a.items()} if seen else None
                put(who, i, mine, skin & under(at(b.foot), at(b.top), .40 * V.far(at(b.foot), at(b.top))), how='posed', hair_top=pt(at(crown)), chin=pt(at(c_)), **arms, seen='back' if turn > 95 else 'side' if turn > 60 else 'front', shoulders={f'{x} shoulder': pt(at(J[f'{x} shoulder'])) for x in ('right', 'left')},
                    whole=all(0 < at(J[f'{x} ankle'])[1] < H for x in ('right', 'left')))
            more = {a: p for a, p in r_.items() if same(a) not in {q[2] for q in got}}
            if more: whole(more, i, on, skin, w, pt, put, V.onto(cam, Q, src, A, t), V, L, (), A, own == i, arms_of(name, st))
            continue
        h = V.portrait(cam, Q, src, A, t) if not any(isinstance(p, dict) and 'face' in p for p in r_.values()) else None
        if h:
            face, neck, (c, e, E, man) = h; to = V.onto(cam, Q, src, A, t); who = person_of(Q, st, T_); hair = np.argwhere((w == L.N['hair']) & cv2.dilate(face.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)); top = to(0, -98); top = (top[0], min(top[1], hair[:, 0].min())) if len(hair) else top; q = {}
            if neck_ := throat(Q, st): q = {'neck_l': pt(min((to(*p) for p in neck_[:2]), key=lambda p: p[0])), 'neck_r': pt(max((to(*p) for p in neck_[:2]), key=lambda p: p[0]))}
            q['dress'] = dress(Q, st); arms = {'right': None, 'left': None}; sides = [p.split()[0] for p in r_.get(who, ()) if p.endswith('hand')]
            real = [h for h in hands if getattr(getattr(h, 'hand', None), 'wrist_', None) is not None or getattr(getattr(h, 'hand', None), 'tips_', None)]
            for x, hh in zip(sides, real): arms[x] = grip_of(hh, A, on, w, L, pt, own == i)
            rest = skin & ~face & ~neck if sides and not real else np.zeros((H, W), bool); n_, lab = cv2.connectedComponents(cv2.dilate(rest.astype(np.uint8), np.ones((3, 3), np.uint8)))      # the kit has not drawn it: the largest skin that is neither face nor neck
            for x, big in zip(sides, sorted(((lab == j) & rest for j in range(1, n_)), key=lambda q: -q.sum())):
                if big.sum() > 150 and (j := hand_joints(big, on, w, L)): arms[x] = {'shoulder': None, 'elbow': None, 'wrist': pt(j[0]), 'tips': pt(j[1])}
            put(who, i, on, skin & face, how='portrait', hair_top=pt(top), chin=pt(to(*c)), **arms, seen={'side': 'side', 'back': 'back'}.get(Q['view'], 'front'), whole=False, neckline='open' if not man else None, **q); continue
        whole(r_, i, on, skin, w, pt, put, V.onto(cam, Q, src, A, t), V, L, hands, A, own == i, arms_of(name, st))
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


def arms_of(name, st):
    """{who: {'right': [shoulder, elbow, wrist], ...}} of a whole drawing out of cast/arms.json, in the units of the drawing; a word instead of a point: outside, covered. A posed body knows this by itself"""
    if 'T' not in ARMS: ARMS['T'] = T = {}; [T.update(json.load(open(f, encoding='utf-8'))) for d in reversed(where.FOLDERS) if os.path.exists(f := d + '/arms.json')]
    st = {k: f'{v:g}' if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v) for k, v in (st or {}).items() if v is not None}; fits = lambda w: w[0] == name and all(st.get(k) == v if e else k in st for k, e, v in (x.partition('=') for x in w[1:])); K = [k for k in ARMS['T'] if k and fits(k.split())]; r = ARMS['T'][max(K, key=lambda k: len(k.split()))] if K else None      # the row that says most about this state
    return {same(a): v for a, v in (r or {}).items()}


ARMS = {}


def whole(r_, i, on, skin, w, pt, put, to, V, L, hands=(), A=None, see=None, arms={}):
    """The people of a whole drawing. Do they have places in the table? Then everybody gets his own box, chin and hands; else, and alone in it, everything is his."""
    hands = [h for h in hands if getattr(getattr(h, 'hand', None), 'wrist_', None) is not None or getattr(getattr(h, 'hand', None), 'tips_', None)]      # a sleeve that was drawn with the kit is no hand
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
        if (T := arms.get(same(who))) and to:
            P_ = {x: [v if isinstance(v, str) else pt(to(*v)) for v in T[x]] if T.get(x) else None for x in ('right', 'left')}; q['arms'] = P_
            for x, v in P_.items():
                if v and len(v) > 3 and not isinstance(v[2], str): q[x] = {'shoulder': None if isinstance(v[0], str) else v[0], 'elbow': None if isinstance(v[1], str) else v[1], 'wrist': v[2], 'tips': v[3]}; P_[x] = v[:3]; continue
                if not v or any(isinstance(a, str) for a in v): continue
                h_ = q.get(x) or {}; own_ = not h_.get('wrist') or V.far(h_['wrist'], v[2]) < .6 * max(40., V.far(v[1], v[2]))      # the nearest hand may be somebody else's: then his own is hidden behind them
                q[x] = {'shoulder': v[0], 'elbow': v[1], 'wrist': h_.get('wrist') if own_ and h_.get('wrist') else v[2], 'tips': h_.get('tips') if own_ and h_.get('tips') else v[2]}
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
def hands_of(id):
    """What the gate has laid down about the hands of this shot (handform.py), as long as it has been asked about this piece of film"""
    f = f'{FILM}/out/gate/parts/{id}-hands.json'; return json.load(open(f)) if os.path.exists(f) else []


def fingerprint(id, n):
    """Changes when a drawing, the length or what its author says about it changes, or the program that writes it: then this shot is written anew"""
    import coverage as V, cut as M, depends; names = {V.source(Q)[0] for Q in M.table(id).layers}; T = V.table(); arms_of('', {}); mine = lambda T: {k: v for k, v in T.items() if k.split(' ')[0] in names or k.rpartition(' ')[0] in names}; return hashlib.md5(json.dumps([depends.sign('hand_over.py:one'), V.stamp(id), n, mine(T), mine(ARMS['T']), hands_of(id)]).encode()).hexdigest()[:12]


def one(id, n):
    """register/ID.json and the joints: wherever a drawing changes (moments.py), and exactly in the middle, the picture that the plugin asks for"""
    import cut as M, coverage as V, moments, labels as L
    T_ = V.table(); place, view = rooms_of(id); rows, J = [{'id': place or f'shot-{id}', 'kind': 'place', 'by': view, 'where': {'place': place, 'painting': view}}], {}
    with watch() as w, L.named():
        T = M.table(id); scale = (T.n - 1) / max(1, n - 1); at = sorted({n // 2, *(min(n - 1, round(t / scale)) for t in moments.of(T))}); cam = V.camera(T, w); got = {f: people(cam, min(T.n - 1, round(f * scale)), T_) for f in at}; worlds = {}
        for Q in T.layers:
            name, st, of = V.source(Q)
            fig = Q['kind'] == 'figure'
            if fig: st = {a: M._v(v, (Q['start'] + min(Q['end'], T.n)) // 2) for a, v in Q['state'].items()}
            for who, parts in (V.row(name, st, T_, of) or {}).items():
                who = same(who)
                if not any(who in g for g in got.values()): worlds[who] = (name, parts, Q['start'], min(Q['end'], T.n))      # painted in colours of its own, or somebody whose place nobody has written down: that they are there is known, and nothing else
    back = lambda t: int(round(t / max(1e-9, scale))); names = list(dict.fromkeys(a for f in at for a in got[f]))
    for who in names:
        F = [f for f in at if who in got[f]]; b = max(F, key=lambda f: (round(got[f][who]['share'], 1) * (got[f][who]['area'] > 0), -abs(f - n / 2))); q = got[b][who]; L_ = [Q for Q in T.layers if Q['kind'] == 'figure' and V.source(Q)[0] == q['by']]; a, z = min([back(Q['start']) for Q in L_] or [0]), max([min(n, back(min(Q['end'], T.n))) for Q in L_] or [n]); B = q['box'] or [0, 0, 0, 0]; good = [f for f in F if got[f][who]['share'] >= .25 and got[f][who]['area'] > 0]
        on = lambda p: 0 <= p[0] <= 1920 and 0 <= p[1] <= 1080; arm = lambda x: dict(zip(('begins', 'bends', 'ends'), (p if on(p) else 'outside' for p in (x['shoulder'], x['elbow'], x['wrist'])))) if x and x['shoulder'] and x['elbow'] and x['wrist'] else None
        seen = {x: q[x] or next((got[f][who][x] for f in sorted(F, key=lambda f: -got[f][who]['area']) if got[f][who][x]), None) for x in ('left', 'right')}; halves = [x for x in seen if seen[x] and not arm(seen[x])]      # an arm that is raised for one second is known from that second
        parts = {f'{x} arm': (dict(zip(('begins', 'bends', 'ends'), q['arms'][x])) if q['arms'][x] else None) for x in ('left', 'right')} if q.get('arms') else {f'{x} arm': arm(seen[x]) for x in ('left', 'right')} if q['how'] == 'posed' else {} if q['how'] == 'portrait' and not halves or q['how'] == 'whole' and not any('hand' in p or 'arm' in p for p in q['parts']) else None      # posed: every arm is known, also that one does not see it. A bust: there are none in the picture. A hand whose arm nobody has written down: nobody knows
        mine = {}; [mine.setdefault(h['side'] if h['side'] in seen else next((x for x in seen if seen[x] and x not in mine), '?'), h) for h in hands_of(id) if same(h['who']) == who]
        for x in ('left', 'right'):                             # every hand, as a small picture, for the plugin's ruler; of one that hangs below the picture one sees nothing
            if x in mine: parts = {**(parts or {}), f'{x} hand': {k: v for k, v in mine[x].items() if k not in ('who', 'side', 'picture')}}
            elif parts and (a_ := parts.get(f'{x} arm')) and a_['ends'] == 'outside': parts[f'{x} hand'] = {'large': 0}
        rows.append({'id': who, 'kind': 'person', 'by': q['by'], 'there': [max(0, a), z], 'row': {}, 'rows': 1, 'held': [], 'parts': parts, 'how': q['how'], 'where': {'place': place, 'painting': view, 'at': None},
                     'seen': {'share': q['share'], 'at': b, 'large': round(max(B[2] - B[0], B[3] - B[1]) / 1080, 3), 'first': (0 if good and good[0] == at[0] else good[0] if good else None), 'stop': (z if good and good[-1] == at[-1] else good[-1] + 1 if good else 0), 'box': B, 'by': q['covered'], 'cut': 0.}, 'touches': [{**x, 'at': f} for f in F for x in got[f][who]['touches']][:3]})
    for who, (name, parts, a, z) in worlds.items(): rows.append({'id': who, 'kind': 'person', 'by': name, 'there': [back(a), back(z)], 'row': {}, 'rows': 1, 'held': [], 'parts': None if parts else {}, 'how': 'only named', 'where': {'place': place, 'painting': view, 'at': None}, 'seen': {} if parts else {'share': 0.}})      # an empty list in the table: a shadow, an animal, paper. There is nothing of a person to ask about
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
def write(W):
    import cut as M; t0 = time.time(); M.load(); n = joined(); S, at, old = scenes(), 0, M.stale('proof'); f = LINE + '/about.json'
    about = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {'title': os.path.basename(FILM)}; keep('/about.json', {**about, 'movie': 'film.mp4', 'fps': FPS}, indent=1); how()
    want = [w for w in W if w in M.ORDER] or M.ORDER; there = lambda i: os.path.exists(f'{LINE}/register/{i}.json') and os.path.exists(f'{KEPT}/{i}.json'); todo = [i for i in want if 'all' in W or not there(i) or json.load(open(f'{KEPT}/{i}.json'))['print'] != fingerprint(i, n[i])]
    if todo:
        keep('/out/line/n.json', n); P = [subprocess.Popen([sys.executable, '-B', os.path.abspath(__file__), '_part', *todo[k::AT_ONCE]]) for k in range(min(AT_ONCE, len(todo)))]; [p.wait() for p in P]
    J = {}; people_ = {}; also = M.STYLE.get('also', {})
    for i in M.ORDER:
        if there(i): people_[i] = [r['id'].split('+')[0] for r in json.load(open(f'{LINE}/register/{i}.json')) if r['kind'] == 'person']; J.update(json.load(open(f'{KEPT}/{i}.json'))['joints'])
    keep('/joints.json', same_drawings({k: {who: {a: v for a, v in q.items() if v is not None or a in ('left', 'right')} for who, q in P.items()} for k, P in J.items()}), indent=0)      # a head that nobody sees has no place: the word is left out; an arm that nobody sees is None
    with open(LINE + '/shots.csv.new', 'w', encoding='utf-8', newline='') as h:
        c = csv.writer(h); c.writerow(['shot', 'first', 'stop', 'scene', 'who', 'says', 'what', 'place'])
        for i in M.ORDER: c.writerow([i, at, at + n[i], S.get(i[0], i[0]), ' '.join(dict.fromkeys(x for a in people_.get(i, []) for x in (a, *([also[a]] if a in also else [])))) or '-', ' | '.join(f'{a}: {t}' for a, t in words_of(i)), M.CUTS[i]['words'].replace('\n', ' '), rooms_of(i)[0]]); at += n[i]
    os.replace(LINE + '/shots.csv.new', LINE + '/shots.csv'); print(f"OK {LINE}: {len(M.ORDER)} shots ({at} pictures), {len(todo)} written anew in {time.time() - t0:.0f} s" + (f"\n   {len(old)} are not filmed as they stand in the table now, the line sees their old drawing (cel cut proof all): {' '.join(old)}" if old else ''))
    miss = [i for i in M.ORDER if not there(i)]
    if miss: print('   NO REGISTER, so nobody can ask about: ' + ' '.join(miss))
    return int(bool(miss))


def keep(name, d, **k): f = LINE + name; os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(d, open(f + '.new', 'w', encoding='utf-8'), ensure_ascii=False, **k); os.replace(f + '.new', f)


def meant():
    """What this film has said is meant so, with its reason (FILM/meant.json), in the plugin's words: a cut to the same picture, a figure that slides as one piece. There is one place for it: whoever wants to excuse something writes it there"""
    import cutfit; return {k: why for a, why in cutfit.meant().items() if len(str(why).split()) > 3 for k in ([f"samecut {a.replace('>', '-')}"] if re.fullmatch(r'\w+>\w+', a) else [f'slide {a}', f'pushed {a}'] if re.fullmatch(r'\d{3}\w?', a) else ())}


def how():
    """How a repair goes in a film of this kit: these steps stand in the plugin's orders instead of its own. What somebody has written into line.json stays."""
    f = LINE + '/line.json'; old = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}; kit = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    head = [f"A shot is a function with its number in {{film}}/scene*.py (the first digit is the scene). It names its drawings: C.figure('lady', ...) is {{film}}/cast/lady.py, place('salon', ...) is {{film}}/places/salon.py, posed people stand in posed.SHOTS. The pages: {kit}/film/README.md and {kit}/kit/README.md."]
    tail = ['Look at the place large: {cel} cut still {shots}:PICTURE writes {film}/out/still/. Look at the neighbours too, and at every other shot that uses the same drawing ({cel} wants NAME): a repair there is a change here.',
            'Film the shots anew: {cel} cut proof {shots} . The gate of this film looks on while it paints and refuses by itself; never go round it and sign nothing: no answer, no exception, no limit.', 'Whoever has drawn does not judge: hand in with what you changed, and what you are not sure of.']
    hands = ['Repair the cause in the drawing, never on top: a wrong arm is posed anew (posed.SHOTS; the words of a pose: {skill}/scripts/stage/Stage.md), a wrong neck in the file of the portrait, measured by {cel} neckfit -v .', 'Is somebody or a hand new in a whole drawing, or gone? Say it in {film}/cast/who_is_in.json.']
    waive = {**{k: v for k, v in old.get('waive', {}).items() if k.split()[0] not in ('samecut', 'slide', 'pushed')}, **meant()}
    keep('/line.json', {**old, **({'waive': waive} if waive or 'waive' in old else {}), 'how': {'all': [*head, *tail], 'drawing': [*head, *hands, *tail], 'people': [*head, hands[0], *tail], 'place': [*head, 'Paint only the room: people are drawn by somebody else at the same time.', *tail], 'plan': [*head, 'The words of the shot, its length and its lines stand in the same place; the story in {film}/script.md.', *tail],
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


def grid(out, A):
    """Lines every 50 units of each whole drawing on the picture itself"""
    import cut as M, coverage as V, labels as L; M.load(); id, _, p = A[0].rpartition('_'); p = int(p)
    with watch() as w, L.named():
        T = M.table(id); cam = V.camera(T, w); K, own, D = cam.names(min(p, T.n - 1)); to = [(V.source(Q)[0], V.onto(cam, Q, src, A_, p)) for i, Q, src, A_, *_ in D if Q['kind'] == 'figure']
    S = next(r for r in csv.DictReader(open(LINE + '/shots.csv', encoding='utf-8')) if r['shot'] == id); v = cv2.VideoCapture(LINE + '/film.mp4'); v.set(1, int(S['first']) + p); ok, im = v.read(); im = cv2.resize(im, (1920, 1080), interpolation=cv2.INTER_CUBIC); k = 1 / V.SIZE
    for name, f in to[:1] if len(A) < 2 else [q for q in to if q[0] == A[1]]:
        for u in range(-950, 951, 50):
            for a, z, t in (((u, -540), (u, 540), u % 100 == 0), ((-960, u), (960, u), u % 100 == 0)): a, z = (tuple(int(c * k) for c in f(*q)) for q in (a, z)); cv2.line(im, a, z, (255, 255, 255) if t else (170, 170, 170), 1, cv2.LINE_AA)
        for u in range(-900, 901, 100):
            for v_ in range(-500, 501, 100): x, y = (int(c * k) for c in f(u, v_)); 0 < x < 1900 and 10 < y < 1080 and [cv2.putText(im, f'{u},{v_}', (x + 2, y - 3), 0, .36, c, n, cv2.LINE_AA) for c, n in (((0, 0, 0), 3), ((255, 255, 255), 1))]
        print(name)
    cv2.imwrite(out, im, [1, 90]); print(out)


def other(a, b):
    """Is this another drawing of the same hand? It points at least 30 degrees elsewhere, it is a third longer or shorter, or it has gone by its own length, seen from the head or the shoulder"""
    (u, l, p), (v, m, q) = a, b; turn = abs((u - v + 180) % 360 - 180); return turn > 30 or not .75 < l / max(m, 1e-6) < 1.34 or (p is not None and q is not None and math.dist(p, q) > max(l, m))


def same_drawings(J):
    """Every arm, hand and neck of this film is to be asked about once, in the picture where it is largest and least covered. The machine of this film knows better than a comparison of points which drawings are the same: a throat belongs to a portrait in a dress, not to a shot; a hand that does two things in one shot is two drawings.
    J: joints.json. Writes into every person {"same": {"right": the picture on which this drawing is asked about, "left": None: nobody is asked, one sees too little of it}}; what is not named there is asked about on its own picture"""
    import coverage as V
    T_ = V.table(); best = {}
    def throat_of(q, i, who):                                   # which neck is it? None: this drawing shows none (its author has named face and hands only)
        if q['how'] == 'portrait' and q.get('dress'): return q['dress']
        return (i, who) if q['how'] != 'whole' or any('neck' in r[a] for k, r in T_.items() if k == q['by'] or k.startswith(q['by'] + ' ') for a in r if a == who) else None
    def add(key, score, k, shape): L = best.setdefault(key, []); s = next((s for s in L if not other(s[0], shape)), None); s[1].append((score, k)) if s else L.append((shape, [(score, k)]))
    mid = {}; [mid.setdefault(k.rpartition('_')[0], []).append(int(k.rpartition('_')[2])) for k in J]
    for k, P in J.items():
        i, _, f = k.rpartition('_'); first = 1.25 if int(f) == sorted(mid[i])[len(mid[i]) // 2] else 1
        for who, q in P.items():
            q['same'] = dict(right=None, left=None, neck=None)
            if q.get('blur', 0) > 2.5: continue
            for x in ('right', 'left'):
                a = q.get(x)
                if not (a and a.get('wrist') and a.get('tips')): continue
                l = math.dist(a['wrist'], a['tips']); n = l * (1.6 if a.get('elbow') else 1); inside = all(20 < v < w - 20 for p in (a['wrist'], a['tips']) for v, w in zip(p, (1920, 1080))); at = a.get('shoulder') or q.get('chin')
                if n >= LEAST: add((i, who, x), n * first * (1 if inside else .4), k, (math.degrees(math.atan2(a['tips'][1] - a['wrist'][1], a['tips'][0] - a['wrist'][0])), l, tuple(np.subtract(a['wrist'], at)) if at else None))
            if q.get('hair_top') and q.get('chin') and (of := throat_of(q, i, who)) and (n := math.dist(q['hair_top'], q['chin'])) >= NECK:
                inside = 0 < q['chin'][0] < 1920 and 0 < q['chin'][1] < 1080 - .3 * n; add((of, who, 'neck'), min(n, 700) * q.get('share', 1) * first * (1 if inside else .2), k, (0., 1., None))
    for (_, who, x), drawings in best.items():
        for _, L in drawings:
            top = max(L)[1]; J[top][who]['same'].pop(x); [J[k][who]['same'].__setitem__(x, top) for _, k in L if k != top]
    return J


def took_new():
    """Have the checkers of the line answered since somebody has last written down what they have looked at? Then it is written down now, in a program of its own"""
    f, c = LINE + '/out/swarm/faults.csv', LINE + '/out/line/claims.json'
    if os.path.exists(f) and not (os.path.exists(c) and os.path.getmtime(c) >= os.path.getmtime(f)): subprocess.run([sys.executable, '-B', os.path.abspath(__file__), 'took'], check=True, stdout=subprocess.DEVNULL)


def took():
    """After a round with checkers: what somebody has really looked at and found right counts as asked from now on, for this drawing as it is; what they claim is a list, worst first. -> FILM/looked.json, FILM/out/line/claims.json"""
    import cut as M, coverage as V; M.load(); d = LINE + '/out/swarm'; rd = lambda f, o=None: json.load(open(f)) if os.path.exists(f) else o
    J, book, F = rd(LINE + '/joints.json', {}), rd(d + '/asked.json', []), list(csv.DictReader(open(d + '/faults.csv', encoding='utf-8'))); form = json.load(open(where.skill() / 'assets/swarm-form.json'))['pages']; first = lambda q, words: {chr(65 + n) for n, (a, _) in enumerate(q['answers']) if a.startswith(words)}; hidden, none = first(form['neck']['ask'][0], form['neck']['ask'][0]['covered']), first(form['hand']['ask'][0], ('no hand', 'cannot')); seen, un = set(), {}
    for b in book:
        for g in b['pages']:
            a = (rd(f'{d}/answers/{g}.json') or {}).get(f"{b['key']}-{b['kind']}")
            for k in (b['picture'], *b['also']):
                key = k, b['person'], b['side']
                if not isinstance(a, list) or len(a) < 2: un[key] = 'no answer'
                elif b['kind'] == 'neck' and str(a[1])[:1].upper() in hidden: un[key] = 'the neck is covered in this drawing: ' + str(a[0])
                elif b['kind'] == 'hand' and str(a[1])[:1].upper() in none: un[key] = 'no hand to be seen there: ' + str(a[0])
                elif b['kind'] in ('hand', 'neck'): seen.add(key)
    un = {k: w for k, w in un.items() if k not in seen}; bad = {(k, r['person'], r['side']) for r in F if r['state'] in ('FAULT', 'look') for k in (r['picture'], *r['also'].split())}; parts, asked = {}, {k for k, *_ in seen | set(un)}; now = {k.rpartition('_')[0] for k in asked}
    for k, P in J.items():                                      # a hand with two drawings in one shot has been looked at when both have; what is too small in one picture was seen in another
        for who, q in P.items(): [parts.setdefault((k.rpartition('_')[0], who, x), []).append((k, who, x)) for x in ('right', 'left', 'neck') if q.get('same', {}).get(x, k)]
    L, n = {}, [0, 0, 0]; st = {i: V.stamp(i) for i in M.ORDER if i in now}; name = lambda x: x if x == 'neck' else x + ' hand'
    for (i, who, x), K in parts.items():
        if any(k in bad for k in K): n[1] += 1
        elif i in st and all(k in seen for k in K): L.setdefault(i, {})[f'{who} {name(x)}'] = st[i]; n[0] += 1
        else: n[2] += 1
    for i, q in rd(LINE + '/looked.json', {}).items():          # what was looked at in an earlier round and is still the same drawing, or what somebody has said by hand
        for a, x in q.items(): L.setdefault(i, {}).setdefault(a, x)
    keep('/looked.json', L, indent=0); rank, O = {'FAULT': 0, 'look': 1}, []
    for r in sorted((r for r in F if r['state'] in rank), key=lambda r: (rank[r['state']], -float(r['checkers'] or 0))):
        me = r['picture'], r['person'], r['side']; shots = sorted({k.rpartition('_')[0] for k in (r['picture'], *r['also'].split())}); f = [f"{d}/cuts/{b['file']}" for b in reversed(book) if (b['picture'], b['person'], b['side']) == me]
        O.append(dict(state=r['state'], shots=shots, picture=r['picture'], who=r['person'], part='neck' if r['side'] == 'neck' else r['side'] + ' arm and hand', says=r['signs'], judge=r.get('judge', ''), look_at=f[:3], prints={i: (rd(f'{KEPT}/{i}.json') or {}).get('print') for i in shots}))
    was = rd(LINE + '/out/line/claims.json') or {}; O += [q for q in was.get('claims', ()) if not now & set(q['shots'])]; O.sort(key=lambda q: rank[q['state']])      # what was said about the other shots stays
    keep('/out/line/claims.json', dict(claims=O, nobody_has_seen=[dict(picture=k, who=w, part=name(x), why=y) for (k, w, x), y in un.items()] + [q for q in was.get('nobody_has_seen', ()) if q['picture'].rpartition('_')[0] not in now]), indent=1)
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
    elif A[:1] == ['grid']: grid(A[1], A[2:])
    elif A[:1] == ['took']: took()
    else: sys.exit(write(A))
